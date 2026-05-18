import logging
import re
from collections import Counter
from pathlib import Path
from typing import Any

from bs4 import BeautifulSoup
from docx import Document as DocxDocument

from .exceptions import DocumentParsingError
from .schemas import DocumentSection, SourceDescriptor, SourceDocument, SourceType
from .utils.text import normalize_text


HEADING_RE = re.compile(r"^(\d+(\.\d+){0,5}\s+.+|[A-ZÀ-Ý0-9][A-ZÀ-Ý0-9\s\-]{5,})$")


class DocumentParser:
    def __init__(self):
        self.logger = logging.getLogger(self.__class__.__name__)

    def parse(self, descriptor: SourceDescriptor) -> SourceDocument:
        path = Path(descriptor.location)
        if descriptor.source_type == SourceType.PDF:
            text, sections, metadata = self._parse_pdf(path)
        elif descriptor.source_type == SourceType.DOCX:
            text, sections, metadata = self._parse_docx(path)
        elif descriptor.source_type == SourceType.TXT:
            text, sections, metadata = self._parse_txt(path)
        elif descriptor.source_type == SourceType.HTML:
            text, sections, metadata = self._parse_html(path)
        else:
            raise DocumentParsingError(f"Unsupported source type for parser: {descriptor.source_type}")

        return SourceDocument(
            source_id=descriptor.source_id,
            source_name=descriptor.source_name,
            source_type=descriptor.source_type,
            raw_text=text,
            sections=sections,
            metadata=metadata,
        )

    def _parse_pdf(
        self, path: Path
    ) -> tuple[str, list[DocumentSection], dict[str, Any]]:
        page_lines: list[list[str]] = []
        text_collected = ""
        loader = "pdfplumber"

        try:
            import pdfplumber

            with pdfplumber.open(path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text() or ""
                    lines = [normalize_text(line) for line in page_text.splitlines() if normalize_text(line)]
                    page_lines.append(lines)
        except Exception as first_exc:
            self.logger.warning("pdfplumber failed for %s (%s), trying PyMuPDF.", path, first_exc)
            loader = "pymupdf"
            try:
                import fitz

                with fitz.open(path) as doc:
                    for page in doc:
                        page_text = page.get_text("text")
                        lines = [normalize_text(line) for line in page_text.splitlines() if normalize_text(line)]
                        page_lines.append(lines)
            except Exception as second_exc:
                raise DocumentParsingError(f"Failed to parse PDF {path}: {second_exc}") from second_exc

        cleaned_pages = self._remove_repeated_page_artifacts(page_lines)
        lines_flat = [line for page in cleaned_pages for line in page]
        text_collected = "\n".join(lines_flat)
        sections = self._lines_to_sections(lines_flat)
        return (
            text_collected,
            sections,
            {
                "parser": loader,
                "file_path": str(path),
                "pages": len(page_lines),
            },
        )

    @staticmethod
    def _remove_repeated_page_artifacts(page_lines: list[list[str]]) -> list[list[str]]:
        if not page_lines:
            return []
        first_counter = Counter(page[0] for page in page_lines if page)
        last_counter = Counter(page[-1] for page in page_lines if page)
        cleaned: list[list[str]] = []
        for page in page_lines:
            adjusted = list(page)
            if adjusted and first_counter.get(adjusted[0], 0) > 1:
                adjusted = adjusted[1:]
            if adjusted and last_counter.get(adjusted[-1], 0) > 1:
                adjusted = adjusted[:-1]
            cleaned.append(adjusted)
        return cleaned

    def _parse_docx(
        self, path: Path
    ) -> tuple[str, list[DocumentSection], dict[str, Any]]:
        try:
            doc = DocxDocument(path)
        except Exception as exc:
            raise DocumentParsingError(f"Failed to parse DOCX {path}: {exc}") from exc

        sections: list[DocumentSection] = []
        current_heading = "Conteúdo principal"
        current_level = 1
        buffer: list[str] = []
        position = 0

        for paragraph in doc.paragraphs:
            text = normalize_text(paragraph.text)
            if not text:
                continue
            style_name = (paragraph.style.name or "").lower() if paragraph.style else ""
            if "heading" in style_name or "título" in style_name or "titulo" in style_name:
                if buffer:
                    sections.append(
                        DocumentSection(
                            heading=current_heading,
                            level=current_level,
                            content="\n".join(buffer),
                            position=position,
                        )
                    )
                    position += 1
                current_heading = text
                match = re.search(r"(\d+)", style_name)
                current_level = int(match.group(1)) if match else 1
                buffer = []
            else:
                buffer.append(text)

        if buffer:
            sections.append(
                DocumentSection(
                    heading=current_heading,
                    level=current_level,
                    content="\n".join(buffer),
                    position=position,
                )
            )

        text_collected = "\n\n".join(
            normalize_text(f"{section.heading}\n{section.content}") for section in sections if section.content
        )
        return (
            text_collected,
            sections,
            {
                "parser": "python-docx",
                "file_path": str(path),
                "paragraphs": len(doc.paragraphs),
            },
        )

    def _parse_txt(
        self, path: Path
    ) -> tuple[str, list[DocumentSection], dict[str, Any]]:
        text = self._read_text_file(path)
        lines = [normalize_text(line) for line in text.splitlines() if normalize_text(line)]
        sections = self._lines_to_sections(lines)
        text_collected = "\n".join(lines)
        return (
            text_collected,
            sections,
            {
                "parser": "text",
                "file_path": str(path),
                "lines": len(lines),
            },
        )

    def _parse_html(
        self, path: Path
    ) -> tuple[str, list[DocumentSection], dict[str, Any]]:
        html_text = self._read_text_file(path)
        soup = BeautifulSoup(html_text, "html.parser")
        for tag in soup.select("script,style,noscript,nav,footer,header,aside,form,iframe"):
            tag.decompose()
        main = soup.find("main") or soup.find("article") or soup.body or soup

        sections: list[DocumentSection] = []
        heading = "Conteúdo principal"
        level = 1
        buffer: list[str] = []
        position = 0

        for element in main.find_all(["h1", "h2", "h3", "h4", "p", "li"]):
            text = normalize_text(element.get_text(" ", strip=True))
            if not text:
                continue
            if element.name in {"h1", "h2", "h3", "h4"}:
                if buffer:
                    sections.append(
                        DocumentSection(
                            heading=heading,
                            level=level,
                            content="\n".join(buffer),
                            position=position,
                        )
                    )
                    position += 1
                heading = text
                level = int(element.name[1])
                buffer = []
            else:
                buffer.append(text)

        if buffer:
            sections.append(
                DocumentSection(
                    heading=heading,
                    level=level,
                    content="\n".join(buffer),
                    position=position,
                )
            )

        text_collected = "\n\n".join(
            normalize_text(f"{section.heading}\n{section.content}") for section in sections if section.content
        )
        return (
            text_collected,
            sections,
            {"parser": "beautifulsoup", "file_path": str(path)},
        )

    @staticmethod
    def _read_text_file(path: Path) -> str:
        for encoding in ("utf-8", "latin-1", "cp1252"):
            try:
                return path.read_text(encoding=encoding)
            except UnicodeDecodeError:
                continue
        return path.read_text(errors="ignore")

    def _lines_to_sections(self, lines: list[str]) -> list[DocumentSection]:
        sections: list[DocumentSection] = []
        current_heading = "Conteúdo principal"
        current_level = 1
        buffer: list[str] = []
        position = 0

        for line in lines:
            if self._is_heading(line):
                if buffer:
                    sections.append(
                        DocumentSection(
                            heading=current_heading,
                            level=current_level,
                            content="\n".join(buffer),
                            position=position,
                        )
                    )
                    position += 1
                current_heading = line
                current_level = 1
                buffer = []
            else:
                buffer.append(line)

        if buffer:
            sections.append(
                DocumentSection(
                    heading=current_heading,
                    level=current_level,
                    content="\n".join(buffer),
                    position=position,
                )
            )

        if not sections:
            sections = [
                DocumentSection(
                    heading="Conteúdo principal",
                    level=1,
                    content="\n".join(lines),
                    position=0,
                )
            ]
        return sections

    @staticmethod
    def _is_heading(line: str) -> bool:
        if len(line) > 140:
            return False
        if line.endswith("."):
            return False
        return bool(HEADING_RE.match(line))

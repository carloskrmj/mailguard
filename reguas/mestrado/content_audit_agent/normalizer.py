from __future__ import annotations

from typing import Iterable

from .schemas import DocumentSection, SourceDocument
from .utils.text import dedupe_lines, normalize_text

try:
    from ftfy import fix_text
except Exception:  # pragma: no cover
    fix_text = None


class Normalizer:
    def normalize_documents(self, docs: Iterable[SourceDocument]) -> list[SourceDocument]:
        return [self.normalize_document(doc) for doc in docs]

    def normalize_document(self, doc: SourceDocument) -> SourceDocument:
        cleaned_text = self._normalize_block(doc.raw_text)
        normalized_sections: list[DocumentSection] = []
        seen = set()
        for section in doc.sections:
            heading = self._normalize_block(section.heading)
            content = self._normalize_block(section.content)
            key = (heading.lower(), content.lower())
            if not content or key in seen:
                continue
            seen.add(key)
            normalized_sections.append(
                DocumentSection(
                    heading=heading,
                    level=section.level,
                    content=content,
                    position=len(normalized_sections),
                )
            )

        if not normalized_sections and cleaned_text:
            normalized_sections = [
                DocumentSection(
                    heading="Conteúdo principal",
                    level=1,
                    content=cleaned_text,
                    position=0,
                )
            ]

        merged_text = "\n\n".join(
            self._normalize_block(f"{section.heading}\n{section.content}") for section in normalized_sections
        )
        return doc.model_copy(
            update={
                "cleaned_text": merged_text or cleaned_text,
                "sections": normalized_sections,
            }
        )

    @staticmethod
    def _normalize_block(text: str) -> str:
        value = fix_text(text) if fix_text is not None else text
        value = normalize_text(value)
        if len(value) > 250:
            return dedupe_lines(value, min_chars=2) or value
        return value

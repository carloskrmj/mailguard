from pathlib import Path

from .exceptions import InputValidationError
from .schemas import AuditRequest, SourceDescriptor, SourceType


class InputHandler:
    EXTENSION_MAP = {
        ".pdf": SourceType.PDF,
        ".docx": SourceType.DOCX,
        ".txt": SourceType.TXT,
        ".html": SourceType.HTML,
        ".htm": SourceType.HTML,
    }

    def build_source_descriptors(self, request: AuditRequest) -> list[SourceDescriptor]:
        descriptors: list[SourceDescriptor] = []

        for idx, url in enumerate(request.urls, start=1):
            descriptors.append(
                SourceDescriptor(
                    source_id=f"url_{idx}",
                    source_name=url,
                    source_type=SourceType.URL,
                    location=url,
                )
            )

        for idx, file_path in enumerate(request.file_paths, start=1):
            path_obj = Path(file_path)
            if not path_obj.exists():
                raise InputValidationError(f"File path does not exist: {file_path}")
            source_type = self.EXTENSION_MAP.get(path_obj.suffix.lower())
            if source_type is None:
                raise InputValidationError(
                    f"Unsupported file extension '{path_obj.suffix}' for file: {file_path}"
                )
            descriptors.append(
                SourceDescriptor(
                    source_id=f"file_{idx}",
                    source_name=path_obj.name,
                    source_type=source_type,
                    location=str(path_obj.resolve()),
                )
            )

        for idx, inline in enumerate(request.inline_texts, start=1):
            descriptors.append(
                SourceDescriptor(
                    source_id=f"inline_{idx}",
                    source_name=inline.name,
                    source_type=SourceType.INLINE,
                    location=inline.content,
                )
            )

        if not descriptors:
            raise InputValidationError("No valid sources were provided.")
        return descriptors

from dataclasses import dataclass


@dataclass(frozen=True)
class TextChunk:
    source_id: str
    chunk_id: str
    text: str
    start: int
    end: int


def chunk_text(
    source_id: str,
    text: str,
    chunk_size_chars: int,
    chunk_overlap_chars: int,
    max_chunks: int,
) -> list[TextChunk]:
    if not text.strip():
        return []
    if chunk_size_chars <= 0:
        raise ValueError("chunk_size_chars must be > 0")
    if chunk_overlap_chars >= chunk_size_chars:
        raise ValueError("chunk_overlap_chars must be < chunk_size_chars")

    chunks: list[TextChunk] = []
    step = chunk_size_chars - chunk_overlap_chars
    start = 0
    index = 0
    while start < len(text) and len(chunks) < max_chunks:
        end = min(len(text), start + chunk_size_chars)
        chunk_text_value = text[start:end].strip()
        if chunk_text_value:
            chunks.append(
                TextChunk(
                    source_id=source_id,
                    chunk_id=f"{source_id}_chunk_{index:04d}",
                    text=chunk_text_value,
                    start=start,
                    end=end,
                )
            )
            index += 1
        if end == len(text):
            break
        start += step
    return chunks

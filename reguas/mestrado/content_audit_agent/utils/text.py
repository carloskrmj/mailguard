import re
import unicodedata
from collections import OrderedDict


_CTRL_RE = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]")
_SPACE_RE = re.compile(r"[ \t]+")
_MULTI_NL_RE = re.compile(r"\n{3,}")


def clean_encoding(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text)
    return _CTRL_RE.sub("", normalized)


def normalize_whitespace(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _SPACE_RE.sub(" ", text)
    text = _MULTI_NL_RE.sub("\n\n", text)
    return text.strip()


def dedupe_lines(text: str, min_chars: int = 2) -> str:
    seen = OrderedDict()
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if len(line) < min_chars:
            continue
        seen.setdefault(line, None)
    return "\n".join(seen.keys())


def normalize_text(text: str) -> str:
    return normalize_whitespace(clean_encoding(text))


def short_excerpt(text: str, max_chars: int = 400) -> str:
    clean = normalize_text(text)
    if len(clean) <= max_chars:
        return clean
    return clean[: max_chars - 3].rstrip() + "..."

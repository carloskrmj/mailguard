import os
from dataclasses import dataclass
from pathlib import Path


def _to_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _to_int(value: str | None, default: int) -> int:
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _load_openai_api_key() -> str | None:
    direct = os.getenv("OPENAI_API_KEY")
    if direct and direct.strip():
        return direct.strip()

    key_file_path = Path(os.getenv("OPENAI_API_KEY_FILE", "Chave_openAI.txt"))
    if key_file_path.exists():
        for encoding in ("utf-8", "latin-1", "cp1252"):
            try:
                value = key_file_path.read_text(encoding=encoding).strip()
                if value:
                    return value
            except Exception:
                continue
        return None
    return None


@dataclass(frozen=True)
class AppConfig:
    app_name: str
    app_version: str
    default_llm_model: str
    default_embedding_model: str
    openai_api_key: str | None
    log_level: str
    cache_dir: Path
    debug_default: bool
    default_timeout_seconds: int
    default_cache_ttl_seconds: int

    @staticmethod
    def from_env() -> "AppConfig":
        cache_dir = Path(os.getenv("AUDIT_AGENT_CACHE_DIR", ".audit_cache"))
        cache_dir.mkdir(parents=True, exist_ok=True)
        return AppConfig(
            app_name=os.getenv("AUDIT_AGENT_APP_NAME", "Content Audit Agent"),
            app_version=os.getenv("AUDIT_AGENT_APP_VERSION", "1.0.0"),
            default_llm_model=os.getenv("AUDIT_AGENT_LLM_MODEL", "gpt-4.1-mini"),
            default_embedding_model=os.getenv(
                "AUDIT_AGENT_EMBEDDING_MODEL", "text-embedding-3-small"
            ),
            openai_api_key=_load_openai_api_key(),
            log_level=os.getenv("AUDIT_AGENT_LOG_LEVEL", "INFO"),
            cache_dir=cache_dir,
            debug_default=_to_bool(os.getenv("AUDIT_AGENT_DEBUG"), False),
            default_timeout_seconds=_to_int(os.getenv("AUDIT_AGENT_TIMEOUT", "30"), 30),
            default_cache_ttl_seconds=_to_int(
                os.getenv("AUDIT_AGENT_CACHE_TTL_SECONDS", "86400"), 86400
            ),
        )

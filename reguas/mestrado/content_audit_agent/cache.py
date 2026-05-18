import hashlib
import json
import pickle
import time
from pathlib import Path
from typing import Any


class FileCache:
    """Simple filesystem cache for JSON and pickle payloads."""

    def __init__(self, root_dir: Path):
        self.root_dir = root_dir
        self.root_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def make_key(namespace: str, payload: Any) -> str:
        serialized = payload if isinstance(payload, str) else json.dumps(payload, sort_keys=True)
        digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
        return f"{namespace}_{digest}"

    def _path(self, key: str, ext: str) -> Path:
        safe_key = key.replace("/", "_").replace("\\", "_")
        return self.root_dir / f"{safe_key}.{ext}"

    def _is_valid(self, path: Path, ttl_seconds: int | None) -> bool:
        if not path.exists():
            return False
        if ttl_seconds is None:
            return True
        age = time.time() - path.stat().st_mtime
        return age <= ttl_seconds

    def get_json(self, key: str, ttl_seconds: int | None = None) -> Any | None:
        path = self._path(key, "json")
        if not self._is_valid(path, ttl_seconds):
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None

    def set_json(self, key: str, value: Any) -> None:
        path = self._path(key, "json")
        path.write_text(
            json.dumps(value, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def get_pickle(self, key: str, ttl_seconds: int | None = None) -> Any | None:
        path = self._path(key, "pkl")
        if not self._is_valid(path, ttl_seconds):
            return None
        try:
            with path.open("rb") as handle:
                return pickle.load(handle)
        except Exception:
            return None

    def set_pickle(self, key: str, value: Any) -> None:
        path = self._path(key, "pkl")
        with path.open("wb") as handle:
            pickle.dump(value, handle)

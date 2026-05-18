import json
import os
from copy import deepcopy
from pathlib import Path
from typing import Any


def _resolve_project_root() -> Path:
    configured = os.getenv("MAIL_GUARD_ROOT", "").strip()
    if configured:
        return Path(configured)

    current = Path(__file__).resolve()
    for parent in current.parents:
        if (parent / "config").exists() or (parent / "ui-streamlit").exists():
            return parent
    return current.parents[1]


PROJECT_ROOT = _resolve_project_root()
DEFAULT_REGUA_ID = "ide"


DEFAULT_CONFIG: dict[str, Any] = {
    "version": 1,
    "reguas": {
        "ide": {
            "label": "IDE",
            "status": "ready",
            "flow": {
                "mode": "native_mail_guard",
                "service_url": "",
            },
            "storage": {
                "root": "data/reguas/ide",
            },
            "sfmc": {
                "enabled": True,
                "asset_type": "htmlemail",
                "default_folder": {
                    "path": ["MBA", "2026"],
                    "folder_id": None,
                },
                "folder_mappings": {},
            },
        },
        "html": {
            "label": "Mestrado e Doutorado",
            "status": "planned",
            "flow": {
                "mode": "external_service",
                "service_url": "http://127.0.0.1:8010",
                "project_path": "C:/Users/PTK/Documents/FGV/PROJETOS/HTML",
            },
            "storage": {
                "root": "data/reguas/html",
            },
            "sfmc": {
                "enabled": True,
                "asset_type": "htmlemail",
                "default_folder": {
                    "path": ["MU", "MU 2026", "Nivel 3"],
                    "folder_id": None,
                },
                "folder_mappings": {
                    "HTML_NIVEL0_AVISEME": {
                        "path": ["MU", "MU 2026", "Nivel 0"],
                        "folder_id": None,
                    },
                    "HTML_NIVEL1_HUB": {
                        "path": ["MU", "MU 2026", "Nivel 1"],
                        "folder_id": None,
                    },
                    "HTML_MOMENTO1_CADASTRADOS": {
                        "path": ["MU", "MU 2026", "Nivel 3", "M1"],
                        "folder_id": None,
                    },
                    "HTML_MOMENTO3_CADASTRADOS": {
                        "path": ["MU", "MU 2026", "Nivel 3", "M3"],
                        "folder_id": None,
                    },
                },
            },
        },
        "html_vestibular": {
            "label": "Vestibular",
            "status": "planned",
            "flow": {
                "mode": "external_service",
                "service_url": "http://127.0.0.1:8020",
                "project_path": "C:/Users/PTK/Documents/FGV/PROJETOS/HTML_VESTIBULAR",
            },
            "storage": {
                "root": "data/reguas/html_vestibular",
            },
            "sfmc": {
                "enabled": True,
                "asset_type": "htmlemail",
                "default_folder": {
                    "path": ["DICOM", "Vestibular", "26.2"],
                    "folder_id": None,
                },
                "folder_mappings": {
                    "HTML_VEST_GERAL": {
                        "path": ["DICOM", "Vestibular", "26.2", "Geral"],
                        "folder_id": None,
                    },
                    "HTML_VEST_ENGAJADOS": {
                        "path": ["DICOM", "Vestibular", "26.2", "Engajados"],
                        "folder_id": None,
                    },
                    "HTML_VEST_CADASTRADOS": {
                        "path": ["DICOM", "Vestibular", "26.2", "Cadastrados"],
                        "folder_id": None,
                    },
                    "HTML_VEST_BOLETOS": {
                        "path": ["DICOM", "Vestibular", "26.2", "Cadastrados"],
                        "folder_id": None,
                    },
                },
            },
        },
    },
}


def config_path() -> Path:
    configured = os.getenv("REGUA_CONFIG_PATH", "").strip()
    if configured:
        return Path(configured)
    return PROJECT_ROOT / "config" / "reguas.json"


def _merge_defaults(loaded: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(DEFAULT_CONFIG)
    loaded_reguas = loaded.get("reguas", {}) if isinstance(loaded, dict) else {}
    for regua_id, regua_data in loaded_reguas.items():
        if not isinstance(regua_data, dict):
            continue
        base = merged["reguas"].setdefault(regua_id, {})
        for key, value in regua_data.items():
            if isinstance(value, dict) and isinstance(base.get(key), dict):
                base[key].update(value)
            else:
                base[key] = value
    if isinstance(loaded, dict):
        merged["version"] = loaded.get("version", merged["version"])
    return merged


def load_regua_config() -> dict[str, Any]:
    path = config_path()
    if not path.exists():
        save_regua_config(DEFAULT_CONFIG)
        return deepcopy(DEFAULT_CONFIG)
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return deepcopy(DEFAULT_CONFIG)
    return _merge_defaults(loaded)


def save_regua_config(config: dict[str, Any]) -> None:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(
        json.dumps(config, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    tmp_path.replace(path)


def list_reguas(config: dict[str, Any]) -> list[str]:
    return list((config.get("reguas") or {}).keys())


def get_regua(config: dict[str, Any], regua_id: str) -> dict[str, Any]:
    reguas = config.get("reguas") or {}
    return reguas.get(regua_id) or reguas[DEFAULT_REGUA_ID]


def parse_content_builder_path(value: str) -> list[str]:
    parts = [part.strip() for part in str(value or "").split(">")]
    parts = [part for part in parts if part]
    if parts and parts[0].lower() == "content builder":
        parts = parts[1:]
    return parts


def format_content_builder_path(parts: list[str]) -> str:
    clean = [str(part).strip() for part in parts or [] if str(part).strip()]
    if not clean:
        return "Content Builder"
    return "Content Builder > " + " > ".join(clean)


def resolve_regua_storage_root(regua: dict[str, Any]) -> Path:
    configured = (regua.get("storage") or {}).get("root", "")
    storage_root = Path(configured or "data/reguas/ide")
    if not storage_root.is_absolute():
        storage_root = PROJECT_ROOT / storage_root
    storage_root.mkdir(parents=True, exist_ok=True)
    return storage_root


def resolve_phases_path(regua: dict[str, Any]) -> Path:
    return resolve_regua_storage_root(regua) / "fases_geradas.md"

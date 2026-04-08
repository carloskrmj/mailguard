import json
import re
from datetime import datetime
from pathlib import Path


def save_result_as_markdown(result: dict, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    content = (
        "# Fases Geradas\n\n"
        f"Atualizado em: {datetime.now().isoformat(timespec='seconds')}\n\n"
        "```json\n"
        f"{json.dumps(result, ensure_ascii=False, indent=2)}\n"
        "```\n"
    )
    output_path.write_text(content, encoding="utf-8")


def load_result_from_markdown(path: Path) -> dict | None:
    if not path.exists():
        return None

    content = path.read_text(encoding="utf-8").strip()
    if not content:
        return None

    match = re.search(r"```json\s*(\{.*\})\s*```", content, flags=re.DOTALL)
    json_payload = match.group(1) if match else content

    try:
        loaded = json.loads(json_payload)
    except json.JSONDecodeError:
        return None

    if isinstance(loaded, dict):
        return loaded
    return None


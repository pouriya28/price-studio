"""Named rule sets, stored locally as JSON."""
import json
import os
from pathlib import Path


def _path() -> Path:
    return Path(os.getenv("APPDATA") or Path.home()) / "PriceStudio" / "scenarios.json"


def load_all() -> dict:
    try:
        data = json.loads(_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save(name: str, states: dict) -> None:
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({**load_all(), name: states}, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)

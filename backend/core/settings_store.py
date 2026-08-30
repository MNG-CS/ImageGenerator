"""
settings.json — small key/value store for user preferences.
Not for secrets (API key lives in .env via env_store.py).
"""
import json
from typing import Any
from backend.config import SETTINGS_FILE, OUTPUT_DIR

_DEFAULTS: dict[str, Any] = {
    "last_model": None,
    "output_folder": str(OUTPUT_DIR),
    "custom_models": [],       # list of {"id": str, "label": str} user typed in manually
    "lan_access": False,       # bind server to 0.0.0.0 instead of 127.0.0.1
    "theme": "cs19-dark",
}


def _load() -> dict[str, Any]:
    if not SETTINGS_FILE.exists():
        return dict(_DEFAULTS)
    try:
        data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return dict(_DEFAULTS)
    merged = dict(_DEFAULTS)
    merged.update(data)
    return merged


def _save(data: dict[str, Any]) -> None:
    SETTINGS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def get_all() -> dict[str, Any]:
    return _load()


def get(key: str, default: Any = None) -> Any:
    return _load().get(key, default)


def set(key: str, value: Any) -> None:
    data = _load()
    data[key] = value
    _save(data)


def update(patch: dict[str, Any]) -> dict[str, Any]:
    data = _load()
    data.update(patch)
    _save(data)
    return data


def add_custom_model(model_id: str, label: str | None = None) -> list[dict]:
    data = _load()
    models = data.get("custom_models", [])
    if not any(m["id"] == model_id for m in models):
        models.append({"id": model_id, "label": label or model_id})
    data["custom_models"] = models
    _save(data)
    return models


def remove_custom_model(model_id: str) -> list[dict]:
    data = _load()
    models = [m for m in data.get("custom_models", []) if m["id"] != model_id]
    data["custom_models"] = models
    _save(data)
    return models

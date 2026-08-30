"""
Cache the OpenRouter model catalog on disk so app startup is instant and
doesn't burn a network round-trip every time the UI opens.
"""
import json
import time
from typing import Any

from backend.config import MODEL_CACHE_FILE, MODEL_CACHE_TTL


def read_cache() -> list[dict[str, Any]] | None:
    if not MODEL_CACHE_FILE.exists():
        return None
    try:
        payload = json.loads(MODEL_CACHE_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    if time.time() - payload.get("fetched_at", 0) > MODEL_CACHE_TTL:
        return None
    return payload.get("models")


def write_cache(models: list[dict[str, Any]]) -> None:
    MODEL_CACHE_FILE.write_text(
        json.dumps({"fetched_at": time.time(), "models": models}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def cache_age_seconds() -> float | None:
    if not MODEL_CACHE_FILE.exists():
        return None
    try:
        payload = json.loads(MODEL_CACHE_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    return time.time() - payload.get("fetched_at", 0)

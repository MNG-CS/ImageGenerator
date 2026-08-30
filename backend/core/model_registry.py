"""
Combines:
  - the live model list from OpenRouter (cached on disk)
  - models the user typed in manually (settings.json -> custom_models)
and resolves, for any given model id, which generation parameters it
realistically supports (aspect_ratio, size, steps, seed, n, quality...).
"""
from typing import Any

from backend.config import FALLBACK_PARAMS, GENERIC_PARAMS
from backend.core import openrouter_client, pricing_cache, settings_store


def list_models(force_refresh: bool = False) -> list[dict[str, Any]]:
    cached = None if force_refresh else pricing_cache.read_cache()
    if cached is None:
        models = openrouter_client.fetch_image_models()
        pricing_cache.write_cache(models)
    else:
        models = cached

    custom = settings_store.get("custom_models", [])
    known_ids = {m["id"] for m in models}
    for c in custom:
        if c["id"] not in known_ids:
            models.append(
                {
                    "id": c["id"],
                    "name": c.get("label", c["id"]),
                    "description": "โมเดลที่เพิ่มเองโดยผู้ใช้",
                    "context_length": None,
                    "price_per_image": None,
                    "supported_params": [],
                    "is_custom": True,
                }
            )
    return models


def resolve_param_spec(model_id: str) -> dict[str, Any]:
    """Pick the best-known param spec for a model id via substring match, else generic fallback."""
    for prefix, spec in FALLBACK_PARAMS.items():
        if model_id.startswith(prefix) or prefix in model_id:
            return spec
    return GENERIC_PARAMS


def get_model(model_id: str) -> dict[str, Any] | None:
    for m in list_models():
        if m["id"] == model_id:
            return m
    return None

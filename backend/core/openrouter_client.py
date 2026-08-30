"""
Thin wrapper around the OpenRouter HTTP API.
No tkinter/FastAPI imports here — this module only knows about HTTP + JSON,
so it's usable from the server, a CLI, or a test file equally.
"""
import base64
import time
from typing import Any

import requests

from backend.config import OPENROUTER_IMAGE_URL, OPENROUTER_KEY_URL, OPENROUTER_MODELS_URL
from backend.core import env_store

TIMEOUT = 120


class OpenRouterError(RuntimeError):
    """Raised for any non-2xx response or network failure, with a Thai-friendly message."""


def _headers() -> dict[str, str]:
    key = env_store.get_api_key()
    if not key:
        raise OpenRouterError("ยังไม่ได้ตั้งค่า API key — ไปที่เมนูตั้งค่าก่อน")
    return {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://queueos.local/image-generator",
        "X-Title": "Thai AI Image Generator",
    }


def test_key() -> dict[str, Any]:
    """Validate the current API key and return remaining credit info."""
    try:
        resp = requests.get(OPENROUTER_KEY_URL, headers=_headers(), timeout=TIMEOUT)
    except requests.RequestException as e:
        raise OpenRouterError(f"เชื่อมต่อ OpenRouter ไม่ได้: {e}") from e
    if resp.status_code == 401:
        raise OpenRouterError("API key ไม่ถูกต้องหรือหมดอายุ")
    if not resp.ok:
        raise OpenRouterError(f"OpenRouter ตอบกลับผิดพลาด ({resp.status_code}): {resp.text[:200]}")
    data = resp.json().get("data", {})
    return {
        "valid": True,
        "label": data.get("label"),
        "limit": data.get("limit"),
        "usage": data.get("usage"),
        "is_free_tier": data.get("is_free_tier"),
    }


def fetch_image_models() -> list[dict[str, Any]]:
    """
    Fetch the live catalog of models from OpenRouter and keep only ones that
    support image generation (output_modalities includes "image").
    """
    try:
        resp = requests.get(OPENROUTER_MODELS_URL, headers=_headers(), timeout=TIMEOUT)
    except requests.RequestException as e:
        raise OpenRouterError(f"ดึงรายการโมเดลไม่สำเร็จ: {e}") from e
    if not resp.ok:
        raise OpenRouterError(f"ดึงรายการโมเดลไม่สำเร็จ ({resp.status_code})")
    all_models = resp.json().get("data", [])

    image_models = []
    for m in all_models:
        arch = m.get("architecture", {})
        modalities = arch.get("output_modalities") or arch.get("modality", "")
        is_image = (
            (isinstance(modalities, list) and "image" in modalities)
            or (isinstance(modalities, str) and "image" in modalities)
        )
        if not is_image:
            continue
        pricing = m.get("pricing", {})
        image_models.append(
            {
                "id": m["id"],
                "name": m.get("name", m["id"]),
                "description": m.get("description", ""),
                "context_length": m.get("context_length"),
                "price_per_image": pricing.get("image"),  # USD string, may be None
                "supported_params": m.get("supported_parameters", []),
            }
        )
    return image_models


def generate_image(
    *, model_id: str, prompt: str, params: dict[str, Any]
) -> list[dict[str, Any]]:
    """
    Call the images/generations endpoint.
    Returns a list of {"b64": str, "revised_prompt": str|None} — one per image (n).
    """
    payload = {"model": model_id, "prompt": prompt, **params}
    try:
        resp = requests.post(OPENROUTER_IMAGE_URL, headers=_headers(), json=payload, timeout=TIMEOUT)
    except requests.RequestException as e:
        raise OpenRouterError(f"เรียก API สร้างภาพไม่สำเร็จ: {e}") from e
    if not resp.ok:
        raise OpenRouterError(f"สร้างภาพไม่สำเร็จ ({resp.status_code}): {resp.text[:300]}")
    data = resp.json()
    items = data.get("data", [])
    if not items:
        raise OpenRouterError("โมเดลไม่ส่งภาพกลับมา (ผลลัพธ์ว่างเปล่า)")

    results = []
    for item in items:
        b64 = item.get("b64_json")
        if not b64 and item.get("url"):
            # some models return a hosted URL instead of base64 — fetch and re-encode
            img_resp = requests.get(item["url"], timeout=TIMEOUT)
            img_resp.raise_for_status()
            b64 = base64.b64encode(img_resp.content).decode("utf-8")
        results.append({"b64": b64, "revised_prompt": item.get("revised_prompt")})
    return results


def estimate_cost(model_id: str, n: int, price_per_image: str | float | None) -> float | None:
    if price_per_image is None:
        return None
    try:
        return round(float(price_per_image) * n, 6)
    except (TypeError, ValueError):
        return None

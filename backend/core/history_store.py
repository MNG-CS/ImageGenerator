"""
history.json — one record per generated image (or per batch-item).
Also handles thumbnail creation and CSV export for the cost dashboard.
"""
import csv
import io
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.config import HISTORY_FILE, THUMB_DIR

THUMB_SIZE = (256, 256)


def _load() -> list[dict[str, Any]]:
    if not HISTORY_FILE.exists():
        return []
    try:
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def _save(records: list[dict[str, Any]]) -> None:
    HISTORY_FILE.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")


def make_thumbnail(image_path: Path) -> str | None:
    """Create a small thumbnail next to the original image. Returns thumb path (str) or None."""
    try:
        from PIL import Image
    except ImportError:
        return None  # Pillow not installed — dashboard just shows the full image instead.
    try:
        thumb_path = THUMB_DIR / f"{image_path.stem}_thumb.jpg"
        with Image.open(image_path) as img:
            img = img.convert("RGB")
            img.thumbnail(THUMB_SIZE)
            img.save(thumb_path, "JPEG", quality=85)
        return str(thumb_path)
    except Exception:
        return None


def add_record(
    *,
    model_id: str,
    prompt: str,
    params: dict[str, Any],
    image_path: str,
    cost: float | None,
    currency: str = "USD",
) -> dict[str, Any]:
    records = _load()
    thumb = make_thumbnail(Path(image_path))
    record = {
        "id": str(uuid.uuid4()),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "model_id": model_id,
        "prompt": prompt,
        "params": params,
        "image_path": image_path,
        "thumb_path": thumb,
        "cost": cost,
        "currency": currency,
    }
    records.insert(0, record)  # newest first
    _save(records)
    return record


def list_records(
    *, model_id: str | None = None, date_from: str | None = None, date_to: str | None = None
) -> list[dict[str, Any]]:
    records = _load()
    if model_id:
        records = [r for r in records if r["model_id"] == model_id]
    if date_from:
        records = [r for r in records if r["created_at"][:10] >= date_from]
    if date_to:
        records = [r for r in records if r["created_at"][:10] <= date_to]
    return records


def get_record(record_id: str) -> dict[str, Any] | None:
    for r in _load():
        if r["id"] == record_id:
            return r
    return None


def delete_record(record_id: str) -> bool:
    records = _load()
    new_records = [r for r in records if r["id"] != record_id]
    if len(new_records) == len(records):
        return False
    _save(new_records)
    return True


def summarize_cost(records: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    records = records if records is not None else _load()
    total = 0.0
    by_model: dict[str, float] = {}
    for r in records:
        cost = r.get("cost") or 0.0
        total += cost
        by_model[r["model_id"]] = by_model.get(r["model_id"], 0.0) + cost
    return {
        "total_cost": round(total, 6),
        "total_images": len(records),
        "by_model": {k: round(v, 6) for k, v in sorted(by_model.items(), key=lambda kv: -kv[1])},
    }


def export_csv(records: list[dict[str, Any]] | None = None) -> str:
    records = records if records is not None else _load()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["created_at", "model_id", "prompt", "cost", "currency", "image_path", "params"])
    for r in records:
        writer.writerow(
            [
                r["created_at"],
                r["model_id"],
                r["prompt"],
                r.get("cost", ""),
                r.get("currency", ""),
                r["image_path"],
                json.dumps(r.get("params", {}), ensure_ascii=False),
            ]
        )
    return buf.getvalue()

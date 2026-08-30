"""
FastAPI app — the single backend used both by the pywebview desktop window
and by any browser on the LAN (when lan_access is enabled in settings).
"""
import base64
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.config import APP_ROOT, OUTPUT_DIR
from backend.core import env_store, history_store, model_registry, openrouter_client, settings_store

app = FastAPI(title="Thai AI Image Generator")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # local tool; tighten if you deploy this publicly
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------- schemas
class ApiKeyIn(BaseModel):
    api_key: str


class GenerateIn(BaseModel):
    model_id: str
    prompt: str
    params: dict[str, Any] = {}


class CustomModelIn(BaseModel):
    model_id: str
    label: str | None = None


class SettingsPatch(BaseModel):
    last_model: str | None = None
    output_folder: str | None = None
    lan_access: bool | None = None
    theme: str | None = None


# ---------------------------------------------------------------- health
@app.get("/api/health")
def health():
    return {"ok": True, "has_api_key": env_store.has_api_key()}


# ---------------------------------------------------------------- settings / key
@app.get("/api/settings")
def get_settings():
    data = settings_store.get_all()
    data["masked_api_key"] = env_store.masked_api_key()
    return data


@app.patch("/api/settings")
def patch_settings(patch: SettingsPatch):
    clean = {k: v for k, v in patch.model_dump().items() if v is not None}
    return settings_store.update(clean)


@app.post("/api/settings/api-key")
def set_api_key(body: ApiKeyIn):
    env_store.set_api_key(body.api_key)
    return {"ok": True, "masked_api_key": env_store.masked_api_key()}


@app.post("/api/settings/api-key/test")
def test_api_key():
    try:
        return openrouter_client.test_key()
    except openrouter_client.OpenRouterError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.post("/api/settings/custom-model")
def add_custom_model(body: CustomModelIn):
    return {"custom_models": settings_store.add_custom_model(body.model_id, body.label)}


@app.delete("/api/settings/custom-model/{model_id:path}")
def remove_custom_model(model_id: str):
    return {"custom_models": settings_store.remove_custom_model(model_id)}


# ---------------------------------------------------------------- models
@app.get("/api/models")
def get_models(refresh: bool = False):
    try:
        models = model_registry.list_models(force_refresh=refresh)
    except openrouter_client.OpenRouterError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return {"models": models}


@app.get("/api/models/{model_id:path}/params")
def get_model_params(model_id: str):
    return {"model_id": model_id, "params": model_registry.resolve_param_spec(model_id)}


# ---------------------------------------------------------------- generate
@app.post("/api/generate")
def generate(body: GenerateIn):
    if not body.prompt.strip():
        raise HTTPException(status_code=422, detail="กรุณาใส่ prompt ก่อนสร้างภาพ")
    try:
        results = openrouter_client.generate_image(
            model_id=body.model_id, prompt=body.prompt, params=body.params
        )
    except openrouter_client.OpenRouterError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    model_info = model_registry.get_model(body.model_id) or {}
    n = body.params.get("n", 1)
    cost = openrouter_client.estimate_cost(body.model_id, n, model_info.get("price_per_image"))
    per_image_cost = round(cost / len(results), 6) if cost and results else cost

    saved = []
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    for i, item in enumerate(results):
        if not item["b64"]:
            continue
        filename = f"{ts}_{uuid.uuid4().hex[:8]}_{i}.png"
        path = OUTPUT_DIR / filename
        path.write_bytes(base64.b64decode(item["b64"]))
        record = history_store.add_record(
            model_id=body.model_id,
            prompt=body.prompt,
            params=body.params,
            image_path=str(path),
            cost=per_image_cost,
        )
        saved.append(record)

    settings_store.set("last_model", body.model_id)
    return {"images": saved}


# ---------------------------------------------------------------- history / dashboard
@app.get("/api/history")
def get_history(model_id: str | None = None, date_from: str | None = None, date_to: str | None = None):
    return {"records": history_store.list_records(model_id=model_id, date_from=date_from, date_to=date_to)}


@app.delete("/api/history/{record_id}")
def delete_history(record_id: str):
    ok = history_store.delete_record(record_id)
    if not ok:
        raise HTTPException(status_code=404, detail="ไม่พบรายการนี้")
    return {"ok": True}


@app.get("/api/dashboard/summary")
def dashboard_summary(model_id: str | None = None, date_from: str | None = None, date_to: str | None = None):
    records = history_store.list_records(model_id=model_id, date_from=date_from, date_to=date_to)
    return history_store.summarize_cost(records)


@app.get("/api/dashboard/export.csv")
def dashboard_export(model_id: str | None = None, date_from: str | None = None, date_to: str | None = None):
    records = history_store.list_records(model_id=model_id, date_from=date_from, date_to=date_to)
    csv_text = history_store.export_csv(records)
    return PlainTextResponse(
        csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=cost_history.csv"},
    )


# ---------------------------------------------------------------- image files
@app.get("/api/image/{record_id}")
def get_image(record_id: str, thumb: bool = False):
    record = history_store.get_record(record_id)
    if not record:
        raise HTTPException(status_code=404, detail="ไม่พบภาพนี้")
    path = record.get("thumb_path") if thumb and record.get("thumb_path") else record["image_path"]
    if not Path(path).exists():
        raise HTTPException(status_code=404, detail="ไฟล์ภาพถูกย้ายหรือลบไปแล้ว")
    return FileResponse(path)


# ---------------------------------------------------------------- static frontend (must be last)
FRONTEND_DIR = APP_ROOT / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")

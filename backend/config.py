"""
Central config: paths and default values.
Keep this the single source of truth for "where things live on disk".
"""
from pathlib import Path

# --- Base paths -------------------------------------------------------
APP_ROOT = Path(__file__).resolve().parent.parent   # project root (contains backend/, frontend/)
DATA_DIR = APP_ROOT / "data"
OUTPUT_DIR = APP_ROOT / "outputs"
THUMB_DIR = DATA_DIR / "thumbs"
ENV_FILE = APP_ROOT / ".env"

SETTINGS_FILE = DATA_DIR / "settings.json"
HISTORY_FILE = DATA_DIR / "history.json"
MODEL_CACHE_FILE = DATA_DIR / "model_cache.json"
PRICING_CACHE_FILE = DATA_DIR / "pricing_cache.json"

for d in (DATA_DIR, OUTPUT_DIR, THUMB_DIR):
    d.mkdir(parents=True, exist_ok=True)

# --- OpenRouter -------------------------------------------------------
OPENROUTER_BASE = "https://openrouter.ai/api/v1"
OPENROUTER_MODELS_URL = f"{OPENROUTER_BASE}/models"
OPENROUTER_IMAGE_URL = f"{OPENROUTER_BASE}/images/generations"
OPENROUTER_KEY_URL = f"{OPENROUTER_BASE}/key"

# How long the model list / pricing cache stays valid before refetching (seconds)
MODEL_CACHE_TTL = 6 * 60 * 60          # 6 hours
PRICING_CACHE_TTL = 6 * 60 * 60

# --- Server -------------------------------------------------------
DEFAULT_PORT = 8765
# Bind to 0.0.0.0 only when the user explicitly enables LAN access in settings.
LAN_HOST = "0.0.0.0"
LOCAL_HOST = "127.0.0.1"

# --- Known-model parameter specs -------------------------------------
# Used as a fallback for models whose /models metadata doesn't fully describe
# supported params. Keyed by a substring match against the model id.
# Each entry lists which generation params the model realistically supports.
FALLBACK_PARAMS = {
    "black-forest-labs/flux": {
        "aspect_ratio": ["1:1", "16:9", "9:16", "4:3", "3:4", "3:2", "2:3"],
        "steps": {"min": 1, "max": 50, "default": 28},
        "seed": True,
        "n": {"min": 1, "max": 4, "default": 1},
    },
    "bytedance/seedream": {
        "aspect_ratio": ["1:1", "16:9", "9:16", "4:3", "3:4"],
        "size": ["1024x1024", "1024x1792", "1792x1024"],
        "seed": True,
        "n": {"min": 1, "max": 4, "default": 1},
    },
    "xai/grok": {
        "aspect_ratio": ["1:1", "16:9", "9:16"],
        "seed": False,
        "n": {"min": 1, "max": 4, "default": 1},
    },
    "google/gemini": {  # Nano Banana family
        "aspect_ratio": ["1:1", "16:9", "9:16", "4:3", "3:4"],
        "seed": False,
        "n": {"min": 1, "max": 4, "default": 1},
    },
    "openai/gpt-image": {
        "size": ["1024x1024", "1024x1536", "1536x1024"],
        "quality": ["low", "medium", "high"],
        "seed": False,
        "n": {"min": 1, "max": 4, "default": 1},
    },
}

# Generic fallback if a model doesn't match any known family above.
GENERIC_PARAMS = {
    "aspect_ratio": ["1:1", "16:9", "9:16"],
    "seed": True,
    "n": {"min": 1, "max": 4, "default": 1},
}

# Human-readable Thai labels for parameters (used by the frontend form builder)
PARAM_LABELS = {
    "aspect_ratio": "อัตราส่วนภาพ",
    "size": "ขนาดภาพ",
    "steps": "จำนวนขั้นตอน (steps)",
    "seed": "Seed",
    "n": "จำนวนภาพ",
    "quality": "คุณภาพ",
}

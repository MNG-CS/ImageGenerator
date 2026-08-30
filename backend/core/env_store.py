"""
Tiny .env reader/writer, dependency-free.
We don't pull in python-dotenv here so this module has zero import cost
and stays trivially testable.
"""
from pathlib import Path
from backend.config import ENV_FILE

_KEY_NAME = "OPENROUTER_API_KEY"


def _read_lines() -> list[str]:
    if not ENV_FILE.exists():
        return []
    return ENV_FILE.read_text(encoding="utf-8").splitlines()


def get_api_key() -> str | None:
    for line in _read_lines():
        line = line.strip()
        if line.startswith(f"{_KEY_NAME}=") and not line.startswith("#"):
            return line.split("=", 1)[1].strip().strip('"').strip("'") or None
    return None


def set_api_key(value: str) -> None:
    value = (value or "").strip()
    lines = _read_lines()
    found = False
    for i, line in enumerate(lines):
        if line.strip().startswith(f"{_KEY_NAME}="):
            lines[i] = f"{_KEY_NAME}={value}"
            found = True
            break
    if not found:
        lines.append(f"{_KEY_NAME}={value}")
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def has_api_key() -> bool:
    return bool(get_api_key())


def masked_api_key() -> str:
    key = get_api_key()
    if not key:
        return ""
    if len(key) <= 8:
        return "*" * len(key)
    return f"{key[:4]}{'*' * (len(key) - 8)}{key[-4:]}"

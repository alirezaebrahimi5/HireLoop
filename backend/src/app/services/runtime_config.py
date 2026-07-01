"""Runtime-editable AI provider settings (keys, models, voices).

Lets operators set API keys from the Settings UI without rebuilding. Overrides
are persisted to a JSON file and applied to the cached Settings singleton, so the
running app uses them immediately.

Security note: keys are stored in plaintext (same trust level as env vars).
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from app.core.config import get_settings

logger = logging.getLogger(__name__)

# Fields editable from the Settings UI. secret=True values are masked on read.
EDITABLE_FIELDS: dict[str, bool] = {
    "ai_provider": False,
    "gemini_api_key": True,
    "gemini_model": False,
    "openai_api_key": True,
    "openai_model": False,
    "elevenlabs_api_key": True,
    "elevenlabs_voice_id": False,
    "did_api_key": True,
    "did_tts_voice": False,
    "recruiter_avatar": False,
    "recruiter_tts_provider": False,
}

SECRET_FIELDS = {name for name, secret in EDITABLE_FIELDS.items() if secret}


def _store_path() -> Path:
    # appuser's home is writable in the Docker image and locally.
    base = Path.home() / ".hireloop"
    base.mkdir(parents=True, exist_ok=True)
    return base / "runtime_settings.json"


def _read_file() -> dict[str, str]:
    path = _store_path()
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text())
        return data if isinstance(data, dict) else {}
    except Exception as exc:  # pragma: no cover - corrupt file
        logger.warning("could not read runtime settings: %s", exc)
        return {}


def _apply(data: dict[str, str]) -> None:
    settings = get_settings()
    for key, value in data.items():
        if key in EDITABLE_FIELDS:
            setattr(settings, key, value)


def load_overrides() -> None:
    """Apply any persisted overrides to the cached settings (call on startup)."""
    _apply(_read_file())


def save_overrides(updates: dict[str, str | None]) -> dict[str, str]:
    """Merge non-empty updates, persist, and apply. Empty/None = no change."""
    current = _read_file()
    for key, value in updates.items():
        if key not in EDITABLE_FIELDS:
            continue
        if value is None:
            continue
        cleaned = value.strip()
        if not cleaned:
            # Blank input means "leave unchanged" (so users don't wipe a saved key).
            continue
        current[key] = cleaned
    _store_path().write_text(json.dumps(current, indent=2))
    _apply(current)
    return current


def clear_override(field: str) -> None:
    """Remove a single override and reset that field from the environment value."""
    if field not in EDITABLE_FIELDS:
        return
    current = _read_file()
    current.pop(field, None)
    _store_path().write_text(json.dumps(current, indent=2))
    # Reset the live value to the original environment-backed default.
    from app.core.config import Settings

    env_value = getattr(Settings(), field, None)
    setattr(get_settings(), field, env_value)

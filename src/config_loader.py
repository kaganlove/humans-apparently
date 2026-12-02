"""Central configuration, path resolution, and secret redaction utilities."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict

import yaml
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def load_env() -> None:
    """Load local .env file without overriding existing explicit environment variables."""
    env_path = PROJECT_ROOT / ".env"
    if env_path.exists():
        load_dotenv(env_path, override=False)


def redact_secrets(text: str) -> str:
    """Redact API keys or bearer tokens from any log, error message, or exported text."""
    if not text:
        return text
    api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    redacted = text
    if api_key and len(api_key) >= 6:
        redacted = redacted.replace(api_key, "[REDACTED_ELEVENLABS_KEY]")
    redacted = re.sub(r"\bsk_[A-Za-z0-9_\-]{16,}\b", "[REDACTED_SK_TOKEN]", redacted)
    return redacted


def load_yaml(rel_or_abs: str | Path) -> Dict[str, Any]:
    path = Path(rel_or_abs)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_json(rel_or_abs: str | Path) -> Dict[str, Any]:
    path = Path(rel_or_abs)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(rel_or_abs: str | Path, payload: Any) -> Path:
    path = Path(rel_or_abs)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = redact_secrets(json.dumps(payload, indent=2, ensure_ascii=False))
    path.write_text(serialized + "\n", encoding="utf-8")
    return path


def episode_dir(episode_id: str) -> Path:
    ep_path = PROJECT_ROOT / "episodes" / episode_id
    if not ep_path.exists():
        raise FileNotFoundError(f"Episode directory not found: {ep_path}")
    return ep_path

"""Audio caching, deterministic hashing, and ledger tracking for ElevenLabs TTS."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from src.config_loader import PROJECT_ROOT, load_json, save_json

CACHE_DIR = PROJECT_ROOT / "cache" / "audio"
MANIFEST_PATH = CACHE_DIR / "manifest.json"


def normalize_narration_text(text: str) -> str:
    lines = [line.strip() for line in text.strip().splitlines()]
    paragraphs = []
    buf = []
    for ln in lines:
        if ln == "":
            if buf:
                paragraphs.append(" ".join(buf))
                buf = []
        else:
            buf.append(" ".join(ln.split()))
    if buf:
        paragraphs.append(" ".join(buf))
    return "\n\n".join(paragraphs)


def compute_cache_key(
    text: str,
    voice_id: str,
    model_id: str,
    voice_settings: Dict[str, Any],
    pronunciation_config: Dict[str, Any],
    output_format: str,
) -> str:
    canonical = {
        "text": normalize_narration_text(text),
        "voice_id": voice_id,
        "model_id": model_id,
        "voice_settings": {k: voice_settings[k] for k in sorted(voice_settings)},
        "pronunciation_config": pronunciation_config,
        "output_format": output_format,
    }
    digest = hashlib.sha256(
        json.dumps(canonical, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return digest


def load_cache_manifest() -> Dict[str, Any]:
    if not MANIFEST_PATH.exists():
        return {"entries": {}, "total_billed_characters": 0, "total_billed_credits": 0.0, "total_api_requests": 0, "total_cache_hits": 0}
    return load_json(MANIFEST_PATH)


def lookup_cached_audio(cache_key: str) -> Optional[Dict[str, Any]]:
    manifest = load_cache_manifest()
    entry = manifest.get("entries", {}).get(cache_key)
    if not entry:
        return None
    audio_path = PROJECT_ROOT / entry["audio_rel_path"]
    if not audio_path.exists() or audio_path.stat().st_size == 0:
        return None
    manifest["total_cache_hits"] = int(manifest.get("total_cache_hits", 0)) + 1
    save_json(MANIFEST_PATH, manifest)
    return {**entry, "cache_hit": True}


def record_cached_audio(
    cache_key: str,
    segment_id: str,
    text: str,
    voice_id: str,
    model_id: str,
    voice_settings: Dict[str, Any],
    output_format: str,
    audio_rel_path: str,
    wav_rel_path: str,
    measured_duration_sec: float,
    estimated_credits: float,
    estimated_cost_usd: float,
    request_id: Optional[str] = None,
    actual_credits: Optional[float] = None,
) -> Dict[str, Any]:
    manifest = load_cache_manifest()
    norm_text = normalize_narration_text(text)
    char_count = len(norm_text)
    entry = {
        "cache_key": cache_key,
        "segment_id": segment_id,
        "text": norm_text,
        "character_count": char_count,
        "voice_id": voice_id,
        "model_id": model_id,
        "voice_settings": voice_settings,
        "output_format": output_format,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "audio_rel_path": audio_rel_path,
        "wav_rel_path": wav_rel_path,
        "measured_duration_sec": round(measured_duration_sec, 3),
        "request_id": request_id,
        "estimated_credits": round(estimated_credits, 2),
        "actual_credits": actual_credits,
        "estimated_cost_usd": round(estimated_cost_usd, 4),
        "cache_hit": False,
    }
    manifest.setdefault("entries", {})[cache_key] = entry
    manifest["total_billed_characters"] = int(manifest.get("total_billed_characters", 0)) + char_count
    manifest["total_billed_credits"] = round(
        float(manifest.get("total_billed_credits", 0.0)) + (actual_credits if actual_credits is not None else estimated_credits),
        2,
    )
    manifest["total_api_requests"] = int(manifest.get("total_api_requests", 0)) + 1
    save_json(MANIFEST_PATH, manifest)
    return entry

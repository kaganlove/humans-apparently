"""Official ElevenLabs SDK wrapper with strict budget enforcement, British narrator selection, and caching."""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from elevenlabs import VoiceSettings
from elevenlabs.client import ElevenLabs

from src.audio.cache import (
    CACHE_DIR,
    compute_cache_key,
    load_cache_manifest,
    lookup_cached_audio,
    normalize_narration_text,
    record_cached_audio,
)
from src.audio.mastering import convert_to_working_wav, normalize_to_broadcast_wav, probe_audio_duration
from src.config_loader import PROJECT_ROOT, load_env, load_yaml, redact_secrets

# Priority order of deep/mature/dry British male premade voices in ElevenLabs catalog when custom Voice Design IDs aren't preset
PREFERRED_BRITISH_MALE_NAMES = ["daniel", "george", "archer", "arthur", "joseph", "lewis", "callum", "charlie"]


class BudgetExceededError(RuntimeError):
    """Raised before making a paid request that would exceed the approved credit cap or subscription quota."""


class ElevenLabsManager:
    def __init__(self) -> None:
        load_env()
        self.voice_cfg = load_yaml("config/voice.yaml")
        self.budget_cfg = load_yaml("config/budgets.yaml")
        self.api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
        self.model_id = os.environ.get(
            "ELEVENLABS_MODEL_ID",
            self.voice_cfg["narrator"]["model_id_default"],
        ).strip()
        self.max_credits = float(
            os.environ.get(
                "ELEVENLABS_MAX_PILOT_CREDITS",
                self.budget_cfg["elevenlabs"]["max_pilot_credits"],
            )
        )
        self.output_format = self.voice_cfg["narrator"]["output_format_preferred"]

    def has_api_key(self) -> bool:
        return bool(self.api_key)

    def _client(self) -> ElevenLabs:
        if not self.api_key:
            raise RuntimeError(
                "ELEVENLABS_API_KEY is not set in environment or .env. "
                "Complete `npx -y @elevenlabs/cli@latest onboard init` or set .env."
            )
        return ElevenLabs(api_key=self.api_key)

    def credits_per_char(self, model_id: Optional[str] = None) -> float:
        mid = model_id or self.model_id
        if "flash" in mid or "turbo" in mid:
            return float(self.budget_cfg["elevenlabs"]["credits_per_char_flash_v2_5"])
        return float(self.budget_cfg["elevenlabs"]["credits_per_char_multilingual_v2"])

    def estimate_cost(self, text: str, model_id: Optional[str] = None) -> Dict[str, float]:
        norm = normalize_narration_text(text)
        chars = len(norm)
        cpc = self.credits_per_char(model_id)
        credits = chars * cpc
        usd_per_1k = float(self.budget_cfg["elevenlabs"]["api_list_price_per_1k_chars_usd"])
        if cpc < 1.0:
            usd_per_1k *= 0.5
        return {
            "characters": chars,
            "estimated_credits": round(credits, 2),
            "estimated_api_usd": round((chars / 1000.0) * usd_per_1k, 4),
        }

    def check_budget_allowance(self, needed_credits: float, account_remaining_credits: Optional[float] = None) -> Dict[str, float]:
        manifest = load_cache_manifest()
        spent = float(manifest.get("total_billed_credits", 0.0))
        projected = spent + needed_credits
        if projected > self.max_credits:
            raise BudgetExceededError(
                f"Refusing paid TTS generation: spent={spent:.1f} + needed={needed_credits:.1f} "
                f"= {projected:.1f} exceeds max_pilot_credits={self.max_credits:.1f}."
            )
        if account_remaining_credits is not None and needed_credits > account_remaining_credits:
            raise BudgetExceededError(
                f"Refusing TTS generation to prevent overage billing: needed={needed_credits:.1f} "
                f"exceeds remaining subscription credits={account_remaining_credits:.1f}."
            )
        return {
            "spent_credits": spent,
            "needed_credits": needed_credits,
            "remaining_pilot_cap_after": self.max_credits - projected,
        }

    def validate_account(self) -> Dict[str, Any]:
        """Zero-charge authentication and existing subscription credit verification."""
        if not self.has_api_key():
            return {
                "configured": False,
                "authenticated": False,
                "message": "ELEVENLABS_API_KEY not found in environment or .env.",
            }
        client = self._client()
        result: Dict[str, Any] = {"configured": True, "authenticated": False}
        try:
            voices_resp = client.voices.get_all()
            voices = getattr(voices_resp, "voices", []) or []
            result["authenticated"] = True
            result["available_voice_count"] = len(voices)
        except Exception as exc:
            result["error"] = redact_secrets(str(exc))
            return result

        try:
            sub = client.user.subscription.get()
            tier = getattr(sub, "tier", "unknown")
            char_count = getattr(sub, "character_count", None)
            char_limit = getattr(sub, "character_limit", None)
            rem = (char_limit - char_count) if (char_limit is not None and char_count is not None) else None
            result["subscription"] = {
                "tier": tier,
                "character_count": char_count,
                "character_limit": char_limit,
                "remaining_account_credits": rem,
                "commercial_license_likely": str(tier).lower() not in ("free", "unknown", ""),
            }
        except Exception as sub_exc:
            result["subscription"] = {
                "note": "API key validated via voices.get_all(); user_read scope omitted or restricted.",
                "detail": redact_secrets(str(sub_exc))[:160],
            }
        return result

    def list_voices(self) -> List[Dict[str, Any]]:
        client = self._client()
        resp = client.voices.get_all()
        items = []
        for v in getattr(resp, "voices", []) or []:
            items.append(
                {
                    "voice_id": getattr(v, "voice_id", ""),
                    "name": getattr(v, "name", ""),
                    "category": getattr(v, "category", ""),
                    "labels": dict(getattr(v, "labels", {}) or {}),
                }
            )
        return items

    def select_british_archivist_candidates(
        self, target_ids: Optional[List[str]] = None
    ) -> Dict[str, Dict[str, Any]]:
        """Ensure distinct original British masculine vocal identities via ElevenLabs Voice Design (cached)."""
        registry_path = CACHE_DIR / "voice_design_registry.json"
        from src.config_loader import load_json, save_json

        registry = load_json(registry_path) if registry_path.exists() else {}
        existing_voices = {v["voice_id"]: v for v in self.list_voices()}
        existing_by_name = {v["name"]: v for v in existing_voices.values()}
        client = self._client()

        cids = target_ids if target_ids is not None else list(self.voice_cfg["candidates"].keys())
        chosen: Dict[str, Dict[str, Any]] = {}
        used_ids: set[str] = {
            v["voice_id"] for k, v in registry.items() if isinstance(v, dict) and v.get("voice_id") and k not in cids
        }

        for cid in cids:
            cinfo = self.voice_cfg["candidates"][cid]
            excerpt_key = cinfo.get("excerpt_key", "audition_excerpt")
            excerpt = normalize_narration_text(self.voice_cfg[excerpt_key])
            env_key = cinfo["voice_id_env"]
            explicit_id = os.environ.get(env_key, "").strip()
            if explicit_id and explicit_id in existing_voices and explicit_id not in used_ids:
                chosen[cid] = existing_voices[explicit_id]
                used_ids.add(explicit_id)
                continue

            vname = cinfo["voice_name"]
            # 1. Reuse if already created in registry or ElevenLabs account
            reg_id = (registry.get(cid) or {}).get("voice_id")
            if reg_id and reg_id in existing_voices and reg_id not in used_ids:
                chosen[cid] = existing_voices[reg_id]
                used_ids.add(reg_id)
                continue
            if vname in existing_by_name and existing_by_name[vname]["voice_id"] not in used_ids:
                vobj = existing_by_name[vname]
                chosen[cid] = vobj
                used_ids.add(vobj["voice_id"])
                registry[cid] = vobj
                save_json(registry_path, registry)
                continue

            # 2. Generate original commercially owned voice via ElevenLabs Voice Design API
            desc = " ".join(cinfo["voice_design_variant"].split())
            design_resp = client.text_to_voice.design(
                voice_description=desc,
                model_id="eleven_ttv_v3",
                text=excerpt[:950],
                seed=int(cinfo.get("seed", 10101)),
                guidance_scale=4.2,
            )
            previews = getattr(design_resp, "previews", []) or []
            if not previews:
                raise RuntimeError(f"Voice Design returned no previews for Candidate {cid}.")
            gen_id = previews[0].generated_voice_id
            created = client.text_to_voice.create(
                voice_name=vname,
                voice_description=desc,
                generated_voice_id=gen_id,
                labels={"accent": "british", "gender": "male", "role": f"archivist_candidate_{cid.lower()}"},
            )
            vmeta = {
                "voice_id": created.voice_id,
                "name": vname,
                "category": "generated_voice_design",
                "labels": {"accent": "british", "gender": "male", "candidate": cid},
            }
            chosen[cid] = vmeta
            used_ids.add(created.voice_id)
            registry[cid] = vmeta
            save_json(registry_path, registry)

        if len({v["voice_id"] for v in chosen.values()}) != len(chosen):
            raise RuntimeError("Selected voice candidates must have distinct voice IDs.")
        return chosen

    def synthesize_segment(
        self,
        segment_id: str,
        text: str,
        voice_id: str,
        voice_settings_dict: Dict[str, Any],
        dst_wav_path: Path,
        previous_text: Optional[str] = None,
        next_text: Optional[str] = None,
        normalize_loudness: bool = True,
        account_remaining_credits: Optional[float] = None,
    ) -> Dict[str, Any]:
        norm_text = normalize_narration_text(text)
        pron_cfg = self.voice_cfg.get("pronunciation_guide", {})
        cache_key = compute_cache_key(
            text=norm_text,
            voice_id=voice_id,
            model_id=self.model_id,
            voice_settings=voice_settings_dict,
            pronunciation_config=pron_cfg,
            output_format=self.output_format,
        )

        cached = lookup_cached_audio(cache_key)
        if cached is not None:
            cached_wav = PROJECT_ROOT / cached["wav_rel_path"]
            dst_wav_path.parent.mkdir(parents=True, exist_ok=True)
            if normalize_loudness:
                normalize_to_broadcast_wav(cached_wav, dst_wav_path)
            else:
                convert_to_working_wav(cached_wav, dst_wav_path)
            return cached

        est = self.estimate_cost(norm_text, self.model_id)
        self.check_budget_allowance(est["estimated_credits"], account_remaining_credits=account_remaining_credits)

        client = self._client()
        settings_obj = VoiceSettings(
            stability=float(voice_settings_dict.get("stability", 0.78)),
            similarity_boost=float(voice_settings_dict.get("similarity_boost", 0.75)),
            style=float(voice_settings_dict.get("style", 0.05)),
            use_speaker_boost=bool(voice_settings_dict.get("use_speaker_boost", True)),
            speed=float(voice_settings_dict.get("speed", 0.95)),
        )

        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        ext = "mp3" if self.output_format.startswith("mp3") else "bin"
        raw_cache_path = CACHE_DIR / f"{cache_key}.{ext}"
        wav_cache_path = CACHE_DIR / f"{cache_key}_48k.wav"

        backoffs = self.budget_cfg["elevenlabs"].get("backoff_seconds", [1.5, 4.0])
        max_retries = int(self.budget_cfg["elevenlabs"].get("max_retries_paid_request", 2))
        request_id: Optional[str] = None
        audio_bytes = b""

        for attempt in range(max_retries + 1):
            try:
                with client.text_to_speech.with_raw_response.convert(
                    voice_id,
                    text=norm_text,
                    model_id=self.model_id,
                    output_format=self.output_format,
                    voice_settings=settings_obj,
                    previous_text=previous_text,
                    next_text=next_text,
                ) as raw_resp:
                    headers = getattr(raw_resp, "headers", {}) or {}
                    request_id = headers.get("request-id") or headers.get("x-request-id")
                    chunks = list(raw_resp.data)
                    audio_bytes = b"".join(chunks)
                if not audio_bytes:
                    raise RuntimeError("Empty audio response received from ElevenLabs.")
                break
            except Exception as exc:
                msg = redact_secrets(str(exc))
                if attempt >= max_retries or any(code in msg for code in ("401", "403", "422")):
                    raise RuntimeError(f"ElevenLabs synthesis failed on {segment_id}: {msg}") from exc
                time.sleep(float(backoffs[min(attempt, len(backoffs) - 1)]))

        raw_cache_path.write_bytes(audio_bytes)
        convert_to_working_wav(raw_cache_path, wav_cache_path, sample_rate=48000)
        measured_dur = probe_audio_duration(wav_cache_path)

        dst_wav_path.parent.mkdir(parents=True, exist_ok=True)
        if normalize_loudness:
            normalize_to_broadcast_wav(wav_cache_path, dst_wav_path)
        else:
            convert_to_working_wav(wav_cache_path, dst_wav_path)

        return record_cached_audio(
            cache_key=cache_key,
            segment_id=segment_id,
            text=norm_text,
            voice_id=voice_id,
            model_id=self.model_id,
            voice_settings=voice_settings_dict,
            output_format=self.output_format,
            audio_rel_path=str(raw_cache_path.relative_to(PROJECT_ROOT)),
            wav_rel_path=str(wav_cache_path.relative_to(PROJECT_ROOT)),
            measured_duration_sec=measured_dur,
            estimated_credits=est["estimated_credits"],
            estimated_cost_usd=est["estimated_api_usd"],
            request_id=request_id,
        )

    def synthesize_segment_with_timestamps(
        self,
        segment_id: str,
        text: str,
        voice_id: str,
        voice_settings_dict: Dict[str, Any],
        dst_wav_path: Path,
        previous_text: Optional[str] = None,
        next_text: Optional[str] = None,
        account_remaining_credits: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Synthesize narration with exact character-level alignment timestamps (cached deterministically)."""
        import base64
        import json as _json

        norm_text = normalize_narration_text(text)
        pron_cfg = self.voice_cfg.get("pronunciation_guide", {})
        settings_with_ctx = {
            **voice_settings_dict,
            "_prev_ctx": (previous_text or "")[:80],
            "_next_ctx": (next_text or "")[:80],
        }
        cache_key = compute_cache_key(
            text=norm_text,
            voice_id=voice_id,
            model_id=self.model_id,
            voice_settings=settings_with_ctx,
            pronunciation_config=pron_cfg,
            output_format=self.output_format,
        )
        align_cache_path = CACHE_DIR / f"{cache_key}_alignment.json"
        cached = lookup_cached_audio(cache_key)
        if cached is not None and align_cache_path.exists():
            cached_wav = PROJECT_ROOT / cached["wav_rel_path"]
            convert_to_working_wav(cached_wav, dst_wav_path, sample_rate=48000)
            alignment = _json.loads(align_cache_path.read_text(encoding="utf-8"))
            return {**cached, "alignment": alignment}

        est = self.estimate_cost(norm_text, self.model_id)
        self.check_budget_allowance(est["estimated_credits"], account_remaining_credits=account_remaining_credits)

        client = self._client()
        settings_obj = VoiceSettings(
            stability=float(voice_settings_dict.get("stability", 0.38)),
            similarity_boost=float(voice_settings_dict.get("similarity_boost", 0.85)),
            style=float(voice_settings_dict.get("style", 0.24)),
            use_speaker_boost=bool(voice_settings_dict.get("use_speaker_boost", True)),
            speed=float(voice_settings_dict.get("speed", 1.00)),
        )

        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        raw_cache_path = CACHE_DIR / f"{cache_key}.mp3"
        wav_cache_path = CACHE_DIR / f"{cache_key}_48k.wav"

        resp = client.text_to_speech.convert_with_timestamps(
            voice_id,
            text=norm_text,
            model_id=self.model_id,
            output_format=self.output_format,
            voice_settings=settings_obj,
            previous_text=previous_text,
            next_text=next_text,
        )
        audio_bytes = base64.b64decode(resp.audio_base_64)
        raw_cache_path.write_bytes(audio_bytes)
        convert_to_working_wav(raw_cache_path, wav_cache_path, sample_rate=48000)
        measured_dur = probe_audio_duration(wav_cache_path)

        align_obj = resp.alignment or resp.normalized_alignment
        alignment = {
            "characters": list(getattr(align_obj, "characters", []) or []),
            "character_start_times_seconds": [float(x) for x in (getattr(align_obj, "character_start_times_seconds", []) or [])],
            "character_end_times_seconds": [float(x) for x in (getattr(align_obj, "character_end_times_seconds", []) or [])],
        }
        align_cache_path.write_text(_json.dumps(alignment), encoding="utf-8")
        convert_to_working_wav(wav_cache_path, dst_wav_path, sample_rate=48000)

        rec = record_cached_audio(
            cache_key=cache_key,
            segment_id=segment_id,
            text=norm_text,
            voice_id=voice_id,
            model_id=self.model_id,
            voice_settings=settings_with_ctx,
            output_format=self.output_format,
            audio_rel_path=str(raw_cache_path.relative_to(PROJECT_ROOT)),
            wav_rel_path=str(wav_cache_path.relative_to(PROJECT_ROOT)),
            measured_duration_sec=measured_dur,
            estimated_credits=est["estimated_credits"],
            estimated_cost_usd=est["estimated_api_usd"],
        )
        return {**rec, "alignment": alignment}


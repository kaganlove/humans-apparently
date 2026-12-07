"""Isolated, Channel-Guarded YouTube Data API v3 Publisher for *Humans, Apparently*.

Safety Guarantees:
1. Completely isolated OAuth client secrets & token storage (`.secrets/humans_apparently_youtube_*.json`),
   never sharing credentials with Vector Crash, Math Mishaps, or any other channel.
2. Mandatory pre-upload channel identity check (`channels.list(mine=True)`): verifies authenticated channel name
   is `Humans, Apparently` (and never Vector Crash / Math Mishaps) and checks pinned Channel ID when configured.
3. Duplicate-upload prevention: inspects local `upload_state.json` AND queries recent channel uploads before starting
   a resumable upload.
4. Two-phase visibility workflow: always uploads initially as `unlisted`, applies Thumbnail Option A, English `.srt`
   captions, playlist `The Human Archive`, `categoryId=24` (Entertainment), `selfDeclaredMadeForKids=False`, and
   `containsSyntheticMedia=True`, waits for HD processing, and only switches to `public` upon explicit user command.
"""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse

from src.config_loader import PROJECT_ROOT, load_yaml, save_json

REDIRECT_URI_LOCAL = "http://localhost:8765/"


class DestinationChannelSafetyError(RuntimeError):
    """Raised when the authenticated YouTube account is NOT 'Humans, Apparently'."""


def load_youtube_config() -> Dict[str, Any]:
    return load_yaml("config/youtube.yaml")


def resolve_oauth_paths(yt_cfg: Optional[Dict[str, Any]] = None) -> Dict[str, Path]:
    cfg = yt_cfg or load_youtube_config()
    oa = cfg["oauth"]
    cs_rel = os.environ.get(oa["client_secrets_env"]) or oa["default_client_secrets_path"]
    tk_rel = os.environ.get(oa["token_env"]) or oa["default_token_path"]
    cs_p = Path(cs_rel) if Path(cs_rel).is_absolute() else (PROJECT_ROOT / cs_rel)
    tk_p = Path(tk_rel) if Path(tk_rel).is_absolute() else (PROJECT_ROOT / tk_rel)
    return {"client_secrets": cs_p, "token": tk_p}


def validate_destination_channel_payload(
    channel_item: Dict[str, Any],
    yt_cfg: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Pure validation helper (unit-testable offline) ensuring the authenticated YouTube channel
    is exclusively `Humans, Apparently` and NEVER Vector Crash, Math Mishaps, or another channel.
    """
    cfg = yt_cfg or load_youtube_config()
    dest = cfg["destination_channel"]
    req_name = dest["required_channel_name"].strip()
    pinned_id = os.environ.get("HUMANS_APPARENTLY_YT_EXPECTED_CHANNEL_ID", "").strip() or dest.get("pinned_channel_id")

    ch_id = str(channel_item.get("id", "")).strip()
    snippet = channel_item.get("snippet") or {}
    status = channel_item.get("status") or {}
    cdetails = channel_item.get("contentDetails") or {}

    title = str(snippet.get("title", "")).strip()
    handle = str(snippet.get("customUrl", "")).strip()

    forbidden_names = {n.strip().lower() for n in dest.get("forbidden_channel_names", [])}
    forbidden_handles = {h.strip().lower() for h in dest.get("forbidden_handles", [])}

    if title.lower() in forbidden_names or handle.lower() in forbidden_handles:
        raise DestinationChannelSafetyError(
            f"SAFETY BLOCK: Authenticated channel '{title}' ({handle or ch_id}) belongs to a forbidden sibling channel! "
            f"Refusing to upload Episode 001. Re-authenticate selecting the '{req_name}' Brand Account."
        )

    if title.lower() != req_name.lower():
        raise DestinationChannelSafetyError(
            f"SAFETY BLOCK: Authenticated channel title is '{title}' (handle: {handle or 'none'}, id: {ch_id}), "
            f"which does not match required destination '{req_name}'."
        )

    if pinned_id and ch_id != pinned_id:
        raise DestinationChannelSafetyError(
            f"SAFETY BLOCK: Authenticated channel ID '{ch_id}' does not match pinned channel ID '{pinned_id}'."
        )

    uploads_playlist = ((cdetails.get("relatedPlaylists") or {}).get("uploads")) or ""
    return {
        "verified": True,
        "channel_id": ch_id,
        "channel_title": title,
        "channel_handle": handle or None,
        "uploads_playlist_id": uploads_playlist,
        "is_linked": bool(status.get("isLinked", True)),
        "long_uploads_status": status.get("longUploadsStatus", "unknown"),
        "privacy_status": status.get("privacyStatus", "public"),
        "verified_at": datetime.now(timezone.utc).isoformat(),
    }


def _save_credentials_securely(creds: Any, token_path: Path) -> None:
    token_path.parent.mkdir(parents=True, exist_ok=True)
    token_path.write_text(creds.to_json(), encoding="utf-8")
    os.chmod(token_path, 0o600)


def load_authenticated_youtube_client(yt_cfg: Optional[Dict[str, Any]] = None) -> Any:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    cfg = yt_cfg or load_youtube_config()
    paths = resolve_oauth_paths(cfg)
    tk_p = paths["token"]
    if not tk_p.exists():
        raise FileNotFoundError(
            f"No YouTube OAuth token found at {tk_p.relative_to(PROJECT_ROOT)}. "
            "Run `scripts/youtube_auth_and_publish.py --auth-url` (or `--auth-local`) after creating the channel."
        )

    creds = Credentials.from_authorized_user_file(str(tk_p), cfg["oauth"]["scopes"])
    if not creds.valid:
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            _save_credentials_securely(creds, tk_p)
        else:
            raise RuntimeError("Stored YouTube OAuth token is invalid and lacks a refresh token; please re-authenticate.")

    return build("youtube", "v3", credentials=creds)


def generate_headless_auth_url(yt_cfg: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
    """Generate a phone/remote-friendly OAuth 2.0 consent URL forcing channel/account selection."""
    from google_auth_oauthlib.flow import InstalledAppFlow

    cfg = yt_cfg or load_youtube_config()
    paths = resolve_oauth_paths(cfg)
    cs_p = paths["client_secrets"]
    if not cs_p.exists():
        raise FileNotFoundError(
            f"Missing Google OAuth Desktop client secrets file at {cs_p.relative_to(PROJECT_ROOT)}."
        )

    flow = InstalledAppFlow.from_client_secrets_file(str(cs_p), scopes=cfg["oauth"]["scopes"])
    flow.redirect_uri = REDIRECT_URI_LOCAL
    auth_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="false",
        prompt="select_account consent",
    )
    # Save PKCE code_verifier locally inside .secrets/ (chmod 600, never exposed) so --exchange-code succeeds
    pkce_state_path = cs_p.parent / "_pending_oauth_pkce.json"
    pkce_payload = {"state": state, "code_verifier": getattr(flow, "code_verifier", None)}
    pkce_state_path.write_text(json.dumps(pkce_payload), encoding="utf-8")
    os.chmod(pkce_state_path, 0o600)
    return {"authorization_url": auth_url, "redirect_uri": REDIRECT_URI_LOCAL}


def exchange_code_or_redirect_url(code_or_url: str, yt_cfg: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Exchange either a raw OAuth authorization code or a pasted `http://localhost:8765/?code=...` URL."""
    from google_auth_oauthlib.flow import InstalledAppFlow

    cfg = yt_cfg or load_youtube_config()
    paths = resolve_oauth_paths(cfg)
    cs_p = paths["client_secrets"]
    tk_p = paths["token"]

    raw = code_or_url.strip()
    if raw.startswith("http://") or raw.startswith("https://"):
        parsed = urlparse(raw)
        qs = parse_qs(parsed.query)
        if "code" not in qs or not qs["code"]:
            raise ValueError("No `code=` query parameter found in pasted redirect URL.")
        code = qs["code"][0]
    else:
        code = raw

    flow = InstalledAppFlow.from_client_secrets_file(str(cs_p), scopes=cfg["oauth"]["scopes"])
    flow.redirect_uri = REDIRECT_URI_LOCAL
    pkce_state_path = cs_p.parent / "_pending_oauth_pkce.json"
    if pkce_state_path.exists():
        pkce = json.loads(pkce_state_path.read_text(encoding="utf-8"))
        if pkce.get("code_verifier"):
            flow.code_verifier = pkce["code_verifier"]

    flow.fetch_token(code=code)
    _save_credentials_securely(flow.credentials, tk_p)
    pkce_state_path.unlink(missing_ok=True)
    return check_channel_connection_status(cfg)


def check_channel_connection_status(yt_cfg: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Non-destructive pre-flight check returning sanitized channel connection & permission status."""
    cfg = yt_cfg or load_youtube_config()
    paths = resolve_oauth_paths(cfg)
    cs_exists = paths["client_secrets"].exists()
    tk_exists = paths["token"].exists()

    base_status: Dict[str, Any] = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "required_destination_channel": cfg["destination_channel"]["required_channel_name"],
        "preferred_handle": cfg["destination_channel"]["preferred_handle"],
        "client_secrets_configured": cs_exists,
        "oauth_token_present": tk_exists,
        "connected": False,
        "destination_verified": False,
        "verified_channel_id": None,
        "verified_channel_title": None,
        "verified_channel_handle": None,
        "upload_ready": False,
    }

    if not cs_exists:
        base_status["status_code"] = "AWAITING_YOUTUBE_CHANNEL_AND_OAUTH_CLIENT_SECRET"
        base_status["message"] = (
            "Awaiting manual YouTube channel creation ('Humans, Apparently' / @HumansApparently) and placement of "
            "isolated OAuth Desktop client secrets JSON at .secrets/humans_apparently_youtube_client_secret.json."
        )
        return base_status

    if not tk_exists:
        base_status["status_code"] = "AWAITING_OAUTH_AUTHORIZATION"
        base_status["message"] = (
            "OAuth client secrets found, but channel token not yet authorized. Run "
            "`scripts/youtube_auth_and_publish.py --auth-url` and select the 'Humans, Apparently' channel."
        )
        return base_status

    try:
        yt = load_authenticated_youtube_client(cfg)
        resp = yt.channels().list(part="snippet,status,contentDetails", mine=True).execute()
        items = resp.get("items") or []
        if not items:
            base_status["status_code"] = "NO_YOUTUBE_CHANNEL_ON_ACCOUNT"
            base_status["message"] = "Authenticated Google account does not have an active YouTube channel."
            return base_status

        verified = validate_destination_channel_payload(items[0], cfg)
        base_status.update({
            "connected": True,
            "destination_verified": True,
            "verified_channel_id": verified["channel_id"],
            "verified_channel_title": verified["channel_title"],
            "verified_channel_handle": verified["channel_handle"],
            "long_uploads_status": verified["long_uploads_status"],
            "upload_ready": True,
            "status_code": "VERIFIED_HUMANS_APPARENTLY_READY_TO_UPLOAD",
            "message": f"Verified destination channel '{verified['channel_title']}' ({verified['channel_handle'] or verified['channel_id']}).",
        })
        return base_status
    except DestinationChannelSafetyError as exc:
        base_status["connected"] = True
        base_status["status_code"] = "BLOCKED_WRONG_DESTINATION_CHANNEL"
        base_status["message"] = str(exc)
        return base_status
    except Exception as exc:
        base_status["status_code"] = "OAUTH_VERIFICATION_ERROR"
        base_status["message"] = f"{type(exc).__name__}: {str(exc)[:240]}"
        return base_status


def _find_existing_upload_on_channel(yt: Any, uploads_playlist_id: str, title: str) -> Optional[str]:
    if not uploads_playlist_id:
        return None
    resp = yt.playlistItems().list(part="snippet,contentDetails", playlistId=uploads_playlist_id, maxResults=15).execute()
    for it in resp.get("items") or []:
        sn = it.get("snippet") or {}
        if str(sn.get("title", "")).strip().lower() == title.strip().lower():
            return (it.get("contentDetails") or {}).get("videoId")
    return None


def _ensure_playlist(yt: Any, title: str, description: str, privacy_status: str = "unlisted") -> str:
    resp = yt.playlists().list(part="snippet,status", mine=True, maxResults=50).execute()
    for pl in resp.get("items") or []:
        if str((pl.get("snippet") or {}).get("title", "")).strip().lower() == title.strip().lower():
            return str(pl["id"])
    created = yt.playlists().insert(
        part="snippet,status",
        body={
            "snippet": {"title": title, "description": description, "defaultLanguage": "en"},
            "status": {"privacyStatus": privacy_status},
        },
    ).execute()
    return str(created["id"])


def upload_episode_unlisted(
    pub_dir: Path,
    wait_for_hd: bool = True,
    yt_cfg: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Upload the approved Episode publication package initially as `unlisted`, after hard-verifying
    that the authenticated channel is `Humans, Apparently` and checking for prior uploads.
    """
    from googleapiclient.http import MediaFileUpload

    cfg = yt_cfg or load_youtube_config()
    yt = load_authenticated_youtube_client(cfg)

    ch_resp = yt.channels().list(part="snippet,status,contentDetails", mine=True).execute()
    items = ch_resp.get("items") or []
    if not items:
        raise DestinationChannelSafetyError("No YouTube channel found on the authenticated account.")
    verified_ch = validate_destination_channel_payload(items[0], cfg)

    meta = json.loads((pub_dir / "publication_metadata.json").read_text(encoding="utf-8"))
    state_path = pub_dir / "upload_state.json"

    # 1. Duplicate prevention check (local ledger + remote channel uploads)
    if state_path.exists():
        prior = json.loads(state_path.read_text(encoding="utf-8"))
        if prior.get("video_id") and prior.get("channel_id") == verified_ch["channel_id"]:
            return {**prior, "reused_existing_upload": True}

    existing_vid = _find_existing_upload_on_channel(yt, verified_ch["uploads_playlist_id"], meta["title"])
    if existing_vid:
        recovered = {
            "status": "EXISTING_UPLOAD_DETECTED_NO_DUPLICATE_CREATED",
            "video_id": existing_vid,
            "video_url": f"https://youtu.be/{existing_vid}",
            "studio_url": f"https://studio.youtube.com/video/{existing_vid}/edit",
            "channel_id": verified_ch["channel_id"],
            "channel_title": verified_ch["channel_title"],
            "channel_handle": verified_ch["channel_handle"],
        }
        save_json(state_path, recovered)
        return recovered

    video_path = pub_dir / meta["files"]["master_video"]
    thumb_path = pub_dir / meta["files"]["thumbnail"]
    srt_path = pub_dir / meta["files"]["subtitles_srt"]
    desc_text = (pub_dir / meta["files"]["description"]).read_text(encoding="utf-8")

    body = {
        "snippet": {
            "title": meta["title"],
            "description": desc_text,
            "tags": meta["tags"],
            "categoryId": str(meta["category_id"]),
            "defaultLanguage": meta["default_language"],
            "defaultAudioLanguage": meta["default_audio_language"],
        },
        "status": {
            "privacyStatus": "unlisted",
            "license": meta["license"],
            "selfDeclaredMadeForKids": bool(meta["self_declared_made_for_kids"]),
            "containsSyntheticMedia": bool(meta["contains_synthetic_media"]),
            "embeddable": True,
            "publicStatsViewable": True,
        },
    }

    media = MediaFileUpload(str(video_path), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        _, response = req.next_chunk()

    video_id = str(response["id"])
    state: Dict[str, Any] = {
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
        "video_id": video_id,
        "video_url": f"https://youtu.be/{video_id}",
        "studio_url": f"https://studio.youtube.com/video/{video_id}/edit",
        "privacy_status": "unlisted",
        "channel_id": verified_ch["channel_id"],
        "channel_title": verified_ch["channel_title"],
        "channel_handle": verified_ch["channel_handle"],
    }
    save_json(state_path, state)

    # 2. Custom Thumbnail Option A
    yt.thumbnails().set(
        videoId=video_id,
        media_body=MediaFileUpload(str(thumb_path), mimetype="image/jpeg"),
    ).execute()
    state["thumbnail_applied"] = True

    # 3. English Subtitles (.srt)
    yt.captions().insert(
        part="snippet",
        body={"snippet": {"videoId": video_id, "language": "en", "name": "English", "isDraft": False}},
        media_body=MediaFileUpload(str(srt_path), mimetype="application/x-subrip"),
    ).execute()
    state["english_captions_uploaded"] = True

    # 4. Playlist: "The Human Archive"
    pl_cfg = cfg["upload_defaults"]
    pl_id = _ensure_playlist(yt, pl_cfg["default_playlist_title"], pl_cfg["default_playlist_description"], "unlisted")
    yt.playlistItems().insert(
        part="snippet",
        body={"snippet": {"playlistId": pl_id, "resourceId": {"kind": "youtube#video", "videoId": video_id}}},
    ).execute()
    state["playlist_id"] = pl_id
    state["playlist_title"] = pl_cfg["default_playlist_title"]
    save_json(state_path, state)

    # 5. Poll YouTube processing & verify HD availability
    if wait_for_hd:
        deadline = time.time() + 480.0
        while time.time() < deadline:
            v_info = yt.videos().list(part="status,processingDetails,contentDetails", id=video_id).execute()
            v_items = v_info.get("items") or []
            if v_items:
                p_det = v_items[0].get("processingDetails") or {}
                c_det = v_items[0].get("contentDetails") or {}
                p_stat = p_det.get("processingStatus")
                defn = c_det.get("definition")
                state["processing_status"] = p_stat
                state["video_definition"] = defn
                if p_stat == "succeeded" and defn == "hd":
                    break
            time.sleep(10.0)
        save_json(state_path, state)

    return state


def promote_video_to_public(video_id: str, pub_dir: Path, yt_cfg: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Promote an already-verified unlisted upload to `public` after explicit human confirmation."""
    cfg = yt_cfg or load_youtube_config()
    yt = load_authenticated_youtube_client(cfg)

    ch_resp = yt.channels().list(part="snippet,status,contentDetails", mine=True).execute()
    verified_ch = validate_destination_channel_payload((ch_resp.get("items") or [{}])[0], cfg)

    v_resp = yt.videos().list(part="status", id=video_id).execute()
    v_items = v_resp.get("items") or []
    if not v_items:
        raise ValueError(f"Video ID {video_id} not found on verified channel {verified_ch['channel_title']}.")

    st = v_items[0]["status"]
    st["privacyStatus"] = "public"
    yt.videos().update(part="status", body={"id": video_id, "status": st}).execute()

    state_path = pub_dir / "upload_state.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {"video_id": video_id}
    if state.get("playlist_id"):
        pl_resp = yt.playlists().list(part="snippet,status", id=state["playlist_id"]).execute()
        if pl_resp.get("items"):
            pl_item = pl_resp["items"][0]
            pl_item["status"]["privacyStatus"] = "public"
            yt.playlists().update(part="snippet,status", body={"id": state["playlist_id"], "snippet": pl_item["snippet"], "status": pl_item["status"]}).execute()

    state["privacy_status"] = "public"
    state["promoted_to_public_at"] = datetime.now(timezone.utc).isoformat()
    save_json(state_path, state)
    return state

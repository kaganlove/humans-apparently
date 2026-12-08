"""Core YouTube Data API v3 Resumable Uploader, Native `publishAt` Scheduler & Auto-Refreshing Token Manager
for *Humans, Apparently* (`@HumansApparently`).

Adapted from the live ChaosEngine reference architecture with strict studio & channel isolation:
- NEVER reads or writes `ChaosEngine/data/chaos_engine.db` or `ChaosEngine/data/youtube_token.json`
  (Vector Crash `@vectorcrashsims`, channel ID `UCrTBf1fGTLcK3pEQtM7Et1A`).
- Uses isolated `data/youtube_token.json` and `data/oauth_verifier.txt` (+ `.bak` backup) inside `humans-apparently`.
- Hard-verifies `channels().list(part="snippet,statistics", mine=True)` matches `Humans, Apparently` and
  explicitly blocks `UCrTBf1fGTLcK3pEQtM7Et1A` (Vector Crash) and Math Mishaps before any upload.
"""
from __future__ import annotations

import json
import os
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

DEFAULT_CLIENT_SECRET_CANDIDATES = [
    PROJECT_ROOT / "client_secret.json",
    PROJECT_ROOT / ".secrets" / "humans_apparently_youtube_client_secret.json",
]
WINDOWS_CHAOS_ENGINE_CLIENT_SECRET = Path(r"C:\Users\Kagan Love\Documents\Projects\ChaosEngine\client_secret.json")

TOKEN_PATH = DATA_DIR / "youtube_token.json"
VERIFIER_PATH = DATA_DIR / "oauth_verifier.txt"
VERIFIER_BACKUP_PATH = DATA_DIR / "oauth_verifier.bak.txt"
REDIRECT_URI = "http://localhost:8889/"

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]

# Hard channel isolation constants
OFFICIAL_CHANNEL_ID = "UCuqaAujB-Rg-5e9X5BhfEGQ"
VECTOR_CRASH_CHANNEL_ID = "UCrTBf1fGTLcK3pEQtM7Et1A"
MATH_MISHAPS_CHANNEL_ID = "UCWdXSnfg3q3kZF65FmXYWsw"
FORBIDDEN_CHANNEL_IDS = {VECTOR_CRASH_CHANNEL_ID, MATH_MISHAPS_CHANNEL_ID}
FORBIDDEN_CHANNEL_NAMES = {"vector crash", "math mishaps", "math mayhem", "math with love"}
FORBIDDEN_HANDLES = {"@vectorcrashsims", "@vectorcrash", "@mathmishaps", "@mathmayhem"}
REQUIRED_CHANNEL_NAME = "Humans, Apparently"


class ChannelIsolationError(RuntimeError):
    """Raised when an OAuth token belongs to Vector Crash, Math Mishaps, or any non-Humans, Apparently channel."""


def sanitize_youtube_text(text: str, max_len: Optional[int] = None) -> str:
    """YouTube Data API v3 rejects `<` and `>` angle brackets in titles and descriptions."""
    cleaned = (text or "").replace("<", "‹").replace(">", "›").strip()
    if max_len is not None and len(cleaned) > max_len:
        cleaned = cleaned[:max_len].rstrip()
    return cleaned


def ensure_isolated_client_secret() -> Path:
    """
    Locate `client_secret.json` in `humans-apparently` (or if running on the owner's Windows workstation
    and local `client_secret.json` is absent, copy `ChaosEngine\\client_secret.json` READ-ONLY without
    ever touching `ChaosEngine\\data\\youtube_token.json` or `ChaosEngine\\data\\chaos_engine.db`).
    """
    env_override = os.environ.get("HUMANS_APPARENTLY_YT_CLIENT_SECRETS", "").strip()
    if env_override:
        p = Path(env_override) if Path(env_override).is_absolute() else (PROJECT_ROOT / env_override)
        if p.exists():
            return p

    for cand in DEFAULT_CLIENT_SECRET_CANDIDATES:
        if cand.exists():
            return cand

    if os.name == "nt" and WINDOWS_CHAOS_ENGINE_CLIENT_SECRET.exists():
        dst = PROJECT_ROOT / "client_secret.json"
        shutil.copy2(WINDOWS_CHAOS_ENGINE_CLIENT_SECRET, dst)
        return dst

    raise FileNotFoundError(
        "Missing Google Cloud Desktop OAuth `client_secret.json` in `humans-apparently/`. "
        "Place `client_secret.json` in the project root (or attach it in chat on the cloud VM; "
        "on Windows, `tools/publish_and_sync_queue.py` auto-copies it read-only from `ChaosEngine\\client_secret.json`)."
    )


def verify_isolated_channel_payload(channel_item: Dict[str, Any]) -> Dict[str, Any]:
    """Verify authenticated YouTube channel is `Humans, Apparently` and NEVER Vector Crash / Math Mishaps."""
    ch_id = str(channel_item.get("id", "")).strip()
    snippet = channel_item.get("snippet") or {}
    stats = channel_item.get("statistics") or {}
    cdetails = channel_item.get("contentDetails") or {}

    title = str(snippet.get("title", "")).strip()
    handle = str(snippet.get("customUrl", "")).strip()
    pinned_id = os.environ.get("HUMANS_APPARENTLY_YT_EXPECTED_CHANNEL_ID", "").strip()

    if (
        ch_id in FORBIDDEN_CHANNEL_IDS
        or title.lower() in FORBIDDEN_CHANNEL_NAMES
        or handle.lower() in FORBIDDEN_HANDLES
    ):
        raise ChannelIsolationError(
            f"ISOLATION BLOCK: Token is authenticated to forbidden sibling channel '{title}' "
            f"({handle or 'no-handle'}, ID={ch_id}). Refusing to proceed! Delete data/youtube_token.json "
            f"and re-authorize selecting '{REQUIRED_CHANNEL_NAME}' (@HumansApparently)."
        )

    norm_title = " ".join(title.lower().replace(",", " ").split())
    norm_req = " ".join(REQUIRED_CHANNEL_NAME.lower().replace(",", " ").split())
    if norm_title != norm_req and handle.lower() != "@humansapparently":
        raise ChannelIsolationError(
            f"ISOLATION BLOCK: Authenticated channel title '{title}' (handle={handle or 'none'}, ID={ch_id}) "
            f"does not match required studio channel '{REQUIRED_CHANNEL_NAME}'."
        )

    if pinned_id and ch_id != pinned_id:
        raise ChannelIsolationError(
            f"ISOLATION BLOCK: Authenticated channel ID '{ch_id}' does not match pinned ID '{pinned_id}'."
        )

    return {
        "channel_id": ch_id,
        "title": title,
        "handle": handle or None,
        "subscriber_count": int(stats.get("subscriberCount", 0) or 0),
        "video_count": int(stats.get("videoCount", 0) or 0),
        "view_count": int(stats.get("viewCount", 0) or 0),
        "uploads_playlist_id": ((cdetails.get("relatedPlaylists") or {}).get("uploads")) or "",
        "verified_at": datetime.now(timezone.utc).isoformat(),
    }


def _write_secure_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def create_pkce_authorization_url(redirect_uri: str = REDIRECT_URI) -> Dict[str, str]:
    """
    Generate PKCE OAuth2 authorization URL (`http://localhost:8889/`) forcing Brand Account selection,
    backing up any prior `data/oauth_verifier.txt` so an earlier phone browser tab isn't invalidated.
    """
    from google_auth_oauthlib.flow import InstalledAppFlow

    cs_path = ensure_isolated_client_secret()
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if VERIFIER_PATH.exists():
        shutil.copy2(VERIFIER_PATH, VERIFIER_BACKUP_PATH)

    flow = InstalledAppFlow.from_client_secrets_file(str(cs_path), scopes=SCOPES)
    flow.redirect_uri = redirect_uri
    auth_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="false",
        prompt="select_account consent",
    )
    verifier = getattr(flow, "code_verifier", None) or ""
    _write_secure_file(VERIFIER_PATH, verifier)
    return {"authorization_url": auth_url, "state": state, "redirect_uri": redirect_uri}


def extract_code_from_input(code_or_url: str) -> str:
    raw = code_or_url.strip()
    if raw.startswith("localhost:") or raw.startswith("127.0.0.1:") or raw.startswith("[::1]:"):
        raw = "http://" + raw
    if raw.startswith("http://") or raw.startswith("https://"):
        parsed = urlparse(raw)
        if "accounts.google.com" in (parsed.netloc or "") and "code=" not in raw:
            raise ValueError(
                "Received an accounts.google.com URL without `code=`. Open the auth link in full Chrome "
                "(not an in-app WebView), tap Allow, and copy the full `http://localhost:8889/?state=...&code=...` "
                "URL from the 'This site can't be reached' address bar."
            )
        qs = parse_qs(parsed.query)
        if "code" not in qs or not qs["code"]:
            raise ValueError("No `code=` parameter found in the provided redirect URL.")
        return qs["code"][0]
    return raw


def exchange_authorization_code(
    code_or_url: str,
    redirect_uri: str = REDIRECT_URI,
    token_path: Path = TOKEN_PATH,
) -> Dict[str, Any]:
    """
    Exchange authorization code using current `oauth_verifier.txt` (falling back automatically to
    `oauth_verifier.bak.txt` if a second link was generated), immediately verify destination channel ==
    `Humans, Apparently`, and persist `data/youtube_token.json` ONLY if channel isolation passes!
    """
    os.environ.setdefault("OAUTHLIB_RELAX_TOKEN_SCOPE", "1")
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    cs_path = ensure_isolated_client_secret()
    code = extract_code_from_input(code_or_url)

    verifiers_to_try: List[Optional[str]] = []
    if VERIFIER_PATH.exists():
        v = VERIFIER_PATH.read_text(encoding="utf-8").strip()
        if v:
            verifiers_to_try.append(v)
    if VERIFIER_BACKUP_PATH.exists():
        vb = VERIFIER_BACKUP_PATH.read_text(encoding="utf-8").strip()
        if vb and vb not in verifiers_to_try:
            verifiers_to_try.append(vb)
    verifiers_to_try.append(None)

    last_err: Optional[Exception] = None
    creds = None
    for ver in verifiers_to_try:
        try:
            flow = InstalledAppFlow.from_client_secrets_file(str(cs_path), scopes=SCOPES)
            flow.redirect_uri = redirect_uri
            if ver:
                flow.code_verifier = ver
            flow.fetch_token(code=code)
            creds = flow.credentials
            break
        except Exception as exc:
            last_err = exc

    if creds is None:
        raise RuntimeError(f"OAuth token exchange failed: {last_err}")

    # Mandatory channel verification BEFORE writing data/youtube_token.json!
    yt = build("youtube", "v3", credentials=creds)
    resp = yt.channels().list(part="snippet,statistics,contentDetails", mine=True).execute()
    items = resp.get("items") or []
    if not items:
        raise ChannelIsolationError("Authenticated Google account has no active YouTube channel.")

    verified_info = verify_isolated_channel_payload(items[0])
    _write_secure_file(token_path, creds.to_json())
    # Also mirror into .secrets/ so legacy helper stays in sync
    _write_secure_file(PROJECT_ROOT / ".secrets" / "humans_apparently_youtube_token.json", creds.to_json())
    return verified_info


class YouTubeUploader:
    """Resumable 2 MB chunk uploader, native `publishAt` scheduler, and auto-refreshing token manager."""

    def __init__(self, token_path: Path = TOKEN_PATH) -> None:
        self.token_path = token_path
        self._service: Any = None
        self._verified_channel: Optional[Dict[str, Any]] = None

    def get_service(self) -> Any:
        if self._service is not None:
            return self._service

        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        if not self.token_path.exists():
            alt = PROJECT_ROOT / ".secrets" / "humans_apparently_youtube_token.json"
            if alt.exists():
                self.token_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(alt, self.token_path)
            else:
                raise FileNotFoundError(
                    f"Missing isolated YouTube OAuth token at {self.token_path.relative_to(PROJECT_ROOT)}. "
                    "Run `tools/publish_and_sync_queue.py --auth-url` (or `--auth-and-run`)."
                )

        creds = Credentials.from_authorized_user_file(str(self.token_path))
        if not creds.valid:
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                _write_secure_file(self.token_path, creds.to_json())
            else:
                raise RuntimeError(
                    "YouTube OAuth token expired or revoked (`invalid_grant`). Note: if the Google Cloud "
                    "OAuth Consent Screen is in 'Testing' mode, tokens expire every 7 days—set it to 'In Production'."
                )

        self._service = build("youtube", "v3", credentials=creds)
        return self._service

    def verify_channel(self) -> Dict[str, Any]:
        yt = self.get_service()
        resp = yt.channels().list(part="snippet,statistics,contentDetails", mine=True).execute()
        items = resp.get("items") or []
        if not items:
            raise ChannelIsolationError("No YouTube channel found on authenticated account.")
        verified = verify_isolated_channel_payload(items[0])
        expected_id = os.environ.get("HUMANS_APPARENTLY_YT_EXPECTED_CHANNEL_ID", OFFICIAL_CHANNEL_ID).strip()
        if expected_id and verified["channel_id"] != expected_id:
            raise ChannelIsolationError(
                f"ISOLATION BLOCK: Live channel ID '{verified['channel_id']}' does not match pinned "
                f"Humans, Apparently channel ID '{expected_id}'!"
            )
        self._verified_channel = verified
        return self._verified_channel

    def find_existing_video_by_title(self, title: str) -> Optional[str]:
        ch = self._verified_channel or self.verify_channel()
        uploads_pl = ch.get("uploads_playlist_id")
        if not uploads_pl:
            return None
        clean_title = sanitize_youtube_text(title, max_len=100).lower()
        try:
            resp = self.get_service().playlistItems().list(
                part="snippet,contentDetails", playlistId=uploads_pl, maxResults=25
            ).execute()
        except Exception:
            return None
        for it in resp.get("items") or []:
            t = str((it.get("snippet") or {}).get("title", "")).strip().lower()
            if t == clean_title:
                return (it.get("contentDetails") or {}).get("videoId")
        return None

    def ensure_playlist(self, title: str, description: str, privacy_status: str = "unlisted") -> str:
        yt = self.get_service()
        resp = yt.playlists().list(part="snippet,status", mine=True, maxResults=50).execute()
        for pl in resp.get("items") or []:
            if str((pl.get("snippet") or {}).get("title", "")).strip().lower() == title.strip().lower():
                return str(pl["id"])
        created = yt.playlists().insert(
            part="snippet,status",
            body={
                "snippet": {
                    "title": sanitize_youtube_text(title, 150),
                    "description": sanitize_youtube_text(description, 5000),
                    "defaultLanguage": "en",
                },
                "status": {"privacyStatus": privacy_status},
            },
        ).execute()
        return str(created["id"])

    def upload_video(
        self,
        master_mp4_path: Path,
        title: str,
        description: str,
        tags: List[str],
        privacy_status: str = "private",
        publish_at_utc: Optional[str] = None,
        category_id: str = "24",
        default_language: str = "en",
        default_audio_language: str = "en-GB",
        contains_synthetic_media: bool = True,
        thumbnail_path: Optional[Path] = None,
        subtitles_srt_path: Optional[Path] = None,
        playlist_title: Optional[str] = None,
        wait_for_hd: bool = False,
    ) -> Dict[str, Any]:
        """
        Resumable 2 MB chunk upload supporting:
        - Immediate live publish: `privacy_status="public"`, `publish_at_utc=None`
        - Initial unlisted review upload: `privacy_status="unlisted"`, `publish_at_utc=None`
        - Native server-side YouTube scheduling: `privacy_status="private"`, `publish_at_utc="YYYY-MM-DDTHH:MM:SSZ"`
        """
        from googleapiclient.http import MediaFileUpload

        ch = self.verify_channel()
        yt = self.get_service()

        if not master_mp4_path.exists():
            raise FileNotFoundError(f"Master MP4 not found: {master_mp4_path}")

        clean_title = sanitize_youtube_text(title, max_len=100)
        clean_desc = sanitize_youtube_text(description, max_len=5000)
        clean_tags = [sanitize_youtube_text(t, max_len=30) for t in tags if sanitize_youtube_text(t)]

        # Duplicate upload safeguard on retry/timeout
        existing_id = self.find_existing_video_by_title(clean_title)
        if existing_id:
            return {
                "video_id": existing_id,
                "video_url": f"https://youtu.be/{existing_id}",
                "channel_id": ch["channel_id"],
                "channel_title": ch["title"],
                "reused_existing_upload": True,
            }

        status_body: Dict[str, Any] = {
            "privacyStatus": "private" if publish_at_utc else privacy_status,
            "license": "youtube",
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": bool(contains_synthetic_media),
            "embeddable": True,
            "publicStatsViewable": True,
        }
        if publish_at_utc:
            status_body["publishAt"] = publish_at_utc

        body = {
            "snippet": {
                "title": clean_title,
                "description": clean_desc,
                "tags": clean_tags,
                "categoryId": str(category_id),
                "defaultLanguage": default_language,
                "defaultAudioLanguage": default_audio_language,
            },
            "status": status_body,
        }

        media = MediaFileUpload(
            str(master_mp4_path),
            mimetype="video/mp4",
            chunksize=2 * 1024 * 1024,  # Exact 2 MB resumable chunks per ChaosEngine spec
            resumable=True,
        )
        req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
        response = None
        while response is None:
            _, response = req.next_chunk()

        video_id = str(response["id"])
        result: Dict[str, Any] = {
            "video_id": video_id,
            "video_url": f"https://youtu.be/{video_id}",
            "studio_url": f"https://studio.youtube.com/video/{video_id}/edit",
            "channel_id": ch["channel_id"],
            "channel_title": ch["title"],
            "channel_handle": ch["handle"],
            "privacy_status": status_body["privacyStatus"],
            "publish_at": publish_at_utc,
        }

        if thumbnail_path and thumbnail_path.exists():
            try:
                yt.thumbnails().set(
                    videoId=video_id,
                    media_body=MediaFileUpload(str(thumbnail_path), mimetype="image/jpeg"),
                ).execute()
                result["thumbnail_applied"] = True
            except Exception as exc:
                result["thumbnail_applied"] = False
                result["thumbnail_warning"] = str(exc)[:300]

        if subtitles_srt_path and subtitles_srt_path.exists():
            try:
                yt.captions().insert(
                    part="snippet",
                    body={"snippet": {"videoId": video_id, "language": "en", "name": "English", "isDraft": False}},
                    media_body=MediaFileUpload(str(subtitles_srt_path), mimetype="application/x-subrip"),
                ).execute()
                result["captions_uploaded"] = True
            except Exception as exc:
                result["captions_uploaded"] = False
                result["captions_warning"] = str(exc)[:300]

        if playlist_title:
            try:
                pl_priv = "public" if status_body["privacyStatus"] == "public" else "unlisted"
                pl_id = self.ensure_playlist(
                    playlist_title,
                    "Chronological archive entries investigating human history, engineering ingenuity, and questionable decisions. Humanity remains under observation.",
                    privacy_status=pl_priv,
                )
                yt.playlistItems().insert(
                    part="snippet",
                    body={"snippet": {"playlistId": pl_id, "resourceId": {"kind": "youtube#video", "videoId": video_id}}},
                ).execute()
                result["playlist_id"] = pl_id
            except Exception as exc:
                result["playlist_warning"] = str(exc)[:300]

        if wait_for_hd:
            deadline = time.time() + 60.0
            while time.time() < deadline:
                try:
                    v_info = yt.videos().list(part="status,processingDetails,contentDetails", id=video_id).execute()
                    v_items = v_info.get("items") or []
                    if v_items:
                        p_stat = (v_items[0].get("processingDetails") or {}).get("processingStatus")
                        defn = (v_items[0].get("contentDetails") or {}).get("definition")
                        result["processing_status"] = p_stat
                        result["video_definition"] = defn
                        if p_stat == "succeeded" and defn == "hd":
                            break
                except Exception:
                    break
                time.sleep(8.0)

        return result

    def set_video_privacy(self, video_id: str, privacy_status: str = "public") -> Dict[str, Any]:
        self.verify_channel()
        yt = self.get_service()
        v_resp = yt.videos().list(part="status", id=video_id).execute()
        items = v_resp.get("items") or []
        if not items:
            raise ValueError(f"Video {video_id} not found on channel.")
        st = items[0]["status"]
        st["privacyStatus"] = privacy_status
        st.pop("publishAt", None)
        return yt.videos().update(part="status", body={"id": video_id, "status": st}).execute()

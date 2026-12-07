#!/usr/bin/env python3
"""CLI for isolated Humans, Apparently YouTube authentication, destination channel verification,
unlisted upload, and post-confirmation promotion to Public."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import episode_dir, save_json  # noqa: E402
from src.publishing.youtube_publisher import (  # noqa: E402
    REDIRECT_URI_LOCAL,
     _save_credentials_securely,
    check_channel_connection_status,
    exchange_code_or_redirect_url,
    generate_headless_auth_url,
    load_youtube_config,
    promote_video_to_public,
    resolve_oauth_paths,
    upload_episode_unlisted,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Humans, Apparently — Channel-Guarded YouTube Publisher")
    parser.add_argument("--episode", default="ep001_derinkuyu")
    parser.add_argument("--check-status", action="store_true", help="Verify OAuth & destination channel status")
    parser.add_argument("--auth-url", action="store_true", help="Generate phone/remote-friendly OAuth consent URL")
    parser.add_argument("--exchange-code", type=str, help="Exchange pasted authorization code or localhost redirect URL")
    parser.add_argument("--auth-local", action="store_true", help="Run local browser loopback OAuth server on port 8765")
    parser.add_argument("--upload-unlisted", action="store_true", help="Upload approved episode package as UNLISTED")
    parser.add_argument("--make-public", action="store_true", help="Promote verified unlisted video to PUBLIC")
    parser.add_argument("--video-id", type=str, help="Video ID for --make-public")
    args = parser.parse_args()

    pub_dir = episode_dir(args.episode) / "publication"
    pub_dir.mkdir(parents=True, exist_ok=True)

    if args.auth_url:
        info = generate_headless_auth_url()
        print(json.dumps(info, indent=2))
        return

    if args.exchange_code:
        status = exchange_code_or_redirect_url(args.exchange_code)
        save_json(pub_dir / "channel_connection_status.json", status)
        print(json.dumps(status, indent=2))
        return

    if args.auth_local:
        from google_auth_oauthlib.flow import InstalledAppFlow

        cfg = load_youtube_config()
        paths = resolve_oauth_paths(cfg)
        flow = InstalledAppFlow.from_client_secrets_file(str(paths["client_secrets"]), scopes=cfg["oauth"]["scopes"])
        creds = flow.run_local_server(port=8765, prompt="select_account consent", access_type="offline")
        _save_credentials_securely(creds, paths["token"])
        status = check_channel_connection_status(cfg)
        save_json(pub_dir / "channel_connection_status.json", status)
        print(json.dumps(status, indent=2))
        return

    if args.upload_unlisted:
        res = upload_episode_unlisted(pub_dir, wait_for_hd=True)
        print(json.dumps(res, indent=2))
        return

    if args.make_public:
        if not args.video_id:
            raise SystemExit("--make-public requires --video-id <VIDEO_ID>")
        res = promote_video_to_public(args.video_id, pub_dir)
        print(json.dumps(res, indent=2))
        return

    # Default or --check-status
    status = check_channel_connection_status()
    save_json(pub_dir / "channel_connection_status.json", status)
    print(json.dumps(status, indent=2))


if __name__ == "__main__":
    main()

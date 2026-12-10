#!/usr/bin/env python3
"""Scan review_portal/ for secrets/private data and sync to standalone humans-apparently-qa GitHub Pages repo."""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config_loader import PROJECT_ROOT  # noqa: E402

QA_REPO_URL = "https://github.com/kaganlove/humans-apparently-qa.git"
QA_PUBLIC_URL = "https://kaganlove.github.io/humans-apparently-qa/"

SECRET_PATTERNS = [
    (re.compile(r"\bsk_[A-Za-z0-9_\-]{16,}\b"), "ElevenLabs sk_ API key"),
    (re.compile(r"ELEVENLABS_API_KEY\s*=\s*[^\s\"'<]+"), "Populated ELEVENLABS_API_KEY assignment"),
    (re.compile(r"xi-api-key\s*[:=]\s*[A-Za-z0-9_\-]{12,}", re.I), "xi-api-key header value"),
    (re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"), "GitHub personal access token"),
    (re.compile(r"GOCSPX-[A-Za-z0-9_\-]{16,}"), "Google OAuth client secret"),
    (re.compile(r"\bya29\.[A-Za-z0-9_\-\.]{20,}\b"), "Google OAuth access token"),
    (re.compile(r"\"refresh_token\"\s*:\s*\"1//[A-Za-z0-9_\-]{20,}\""), "Google OAuth refresh token"),
]


def scan_directory_for_secrets(portal_dir: Path) -> list[str]:
    hits: list[str] = []
    for p in portal_dir.rglob("*"):
        if not p.is_file():
            continue
        if p.name.startswith(".env"):
            hits.append(f"Forbidden env file in portal: {p.relative_to(portal_dir)}")
            continue
        if p.suffix.lower() in (".html", ".json", ".txt", ".js", ".css", ".md", ".xml", ".svg", ".srt"):
            content = p.read_text(encoding="utf-8", errors="ignore")
            for pat, desc in SECRET_PATTERNS:
                if pat.search(content):
                    hits.append(f"{desc} matched in {p.relative_to(portal_dir)}")
    return hits


def stage_qa_repo(
    target_dir: Path,
    push: bool = False,
    commit_message: str = "Publish Archive Entry 002: The Great Emu War QA Dashboard (ep002.html + index.html, 8 vertical 1080x1920 Shorts, preserved Ep001 pages)",
) -> dict:
    portal_dir = PROJECT_ROOT / "review_portal"
    if not (portal_dir / "index.html").exists():
        raise RuntimeError("review_portal/index.html missing; run build_review.py first.")

    violations = scan_directory_for_secrets(portal_dir)
    if violations:
        raise RuntimeError("ABORTED QA PORTAL PUBLISH — Secret scan failed:\n" + "\n".join(violations))

    # Verify required stable endpoints matching Vector Crash & Math Mishaps conventions
    stable_endpoints = [
        "index.html",
        "latest.jpg",
        "storyboard.jpg",
        "contact_sheet.jpg",
        "timeline.json",
        "manifest.json",
        "health.txt",
        "qa-report.json",
    ]
    missing = [ep for ep in stable_endpoints if not (portal_dir / ep).exists()]
    if missing:
        raise RuntimeError(f"Missing required stable QA endpoints in review_portal/: {missing}")

    if not (target_dir / ".git").exists():
        if push and not target_dir.exists():
            clone_proc = subprocess.run(["git", "clone", QA_REPO_URL, str(target_dir)], capture_output=True, text=True)
            if clone_proc.returncode != 0:
                target_dir.mkdir(parents=True, exist_ok=True)
        if not (target_dir / ".git").exists():
            target_dir.mkdir(parents=True, exist_ok=True)
            subprocess.run(["git", "init", "-b", "main"], cwd=str(target_dir), check=True)
            subprocess.run(["git", "config", "user.name", "The Archivist QA Bot"], cwd=str(target_dir), check=True)
            subprocess.run(["git", "config", "user.email", "qa@humans-apparently.local"], cwd=str(target_dir), check=True)

    remotes = subprocess.check_output(["git", "remote"], cwd=str(target_dir), text=True).split()
    if "origin" not in remotes:
        subprocess.run(["git", "remote", "add", "origin", QA_REPO_URL], cwd=str(target_dir), check=True)
    else:
        subprocess.run(["git", "remote", "set-url", "origin", QA_REPO_URL], cwd=str(target_dir), check=True)

    # Mirror sanitized review_portal/ contents into target_dir (preserving .git)
    for child in target_dir.iterdir():
        if child.name == ".git":
            continue
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()

    for item in portal_dir.iterdir():
        dst = target_dir / item.name
        if item.is_dir():
            shutil.copytree(item, dst)
        else:
            shutil.copy2(item, dst)

    pushed, push_note = _commit_and_push_qa(target_dir, push=push, commit_message=commit_message)
    return {
        "secret_scan_passed": True,
        "staged_repo_path": str(target_dir),
        "remote_url": QA_REPO_URL,
        "expected_pages_url": QA_PUBLIC_URL,
        "stable_endpoints_verified": stable_endpoints,
        "pushed": pushed,
        "note": push_note,
    }


def _commit_and_push_qa(target_dir: Path, push: bool, commit_message: str) -> tuple[bool, str]:
    subprocess.run(["git", "add", "."], cwd=str(target_dir), check=True)
    status = subprocess.check_output(["git", "status", "--porcelain"], cwd=str(target_dir), text=True).strip()
    if status:
        subprocess.run(
            ["git", "commit", "-m", commit_message],
            cwd=str(target_dir),
            check=True,
        )

    pushed = False
    push_note = "Staged locally; connect GitHub plugin or run git push to publish."
    if push:
        proc = subprocess.run(["git", "push", "-u", "origin", "main"], cwd=str(target_dir), capture_output=True, text=True)
        if proc.returncode == 0:
            pushed = True
            push_note = f"Pushed to {QA_REPO_URL} -> {QA_PUBLIC_URL}"
        else:
            push_note = f"Push blocked pending GitHub auth/repo creation: {proc.stderr.strip()[:200]}"
    return pushed, push_note


def main() -> int:
    sibling_qa = PROJECT_ROOT.parent / "humans-apparently-qa"
    default_qa = str(sibling_qa)
    parser = argparse.ArgumentParser(description="Secret-scan and stage/publish humans-apparently-qa GitHub Pages repo.")
    parser.add_argument("--episode", default="ep002_great_emu_war")
    parser.add_argument("--target-dir", default=default_qa)
    parser.add_argument("--push", action="store_true")
    parser.add_argument(
        "--message",
        default="Publish Archive Entry 002: The Great Emu War QA Dashboard (ep002.html + index.html, 8 vertical 1080x1920 Shorts, preserved Ep001 pages)",
    )
    args = parser.parse_args()

    res = stage_qa_repo(Path(args.target_dir), push=args.push, commit_message=args.message)
    import json
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

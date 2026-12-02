"""Deterministic editorial lint checking scripts against Section 8 anti-slop rules."""
from __future__ import annotations

import re
from typing import Any, Dict, List

PROHIBITED_PHRASES = [
    "imagine a world where",
    "little did they know",
    "but here's the thing",
    "what happened next changed everything",
    "the answer may surprise you",
    "let that sink in",
    "a testament to human ingenuity",
    "a fascinating tapestry",
    "a journey through time",
    "throughout the annals of history",
    "in the realm of",
    "delve into",
    "unlock the secrets",
    "hidden beneath the surface",
    "against all odds",
    "this remarkable achievement",
    "a silent reminder",
    "whispers of the past",
    "the echoes of history",
    "a stark reminder",
    "in a world increasingly",
    "at its core",
    "it's worth noting",
    "more than meets the eye",
]

STRUCTURAL_PATTERNS = [
    (r"\bthis wasn['’]t just\b", "Cliché contrast construction ('This wasn't just X')"),
    (r"\bit was never about\b", "Cliché contrast construction ('It was never about X')"),
    (r"\.\.\.|…", "Suspense ellipsis prohibited by editorial bible"),
]


def lint_narration_segments(segments: List[Dict[str, Any]]) -> Dict[str, Any]:
    findings: List[Dict[str, Any]] = []
    total_words = 0
    total_chars = 0
    humor_beat_count = 0

    for seg in segments:
        seg_id = seg["segment_id"]
        text = seg["text"]
        lower = text.lower()
        words = text.split()
        total_words += len(words)
        total_chars += len(text)
        humor_beat_count += len(seg.get("humor_beats", []))

        # Ensure metadata headings didn't leak into spoken text
        if re.search(r"^\s*segment\s+\d+", lower, re.M):
            findings.append(
                {
                    "severity": "critical",
                    "sequence": seg_id,
                    "evidence": text[:80],
                    "recommendation": "Remove production heading metadata from spoken text.",
                    "status": "open",
                }
            )

        for phrase in PROHIBITED_PHRASES:
            if phrase in lower:
                findings.append(
                    {
                        "severity": "major",
                        "sequence": seg_id,
                        "evidence": phrase,
                        "recommendation": f"Replace generic AI filler phrase '{phrase}' with concrete physical or historical detail.",
                        "status": "open",
                    }
                )

        for pattern, desc in STRUCTURAL_PATTERNS:
            m = re.search(pattern, lower)
            if m:
                findings.append(
                    {
                        "severity": "minor",
                        "sequence": seg_id,
                        "evidence": m.group(0),
                        "recommendation": desc,
                        "status": "open",
                    }
                )

    est_minutes_130wpm = total_words / 130.0
    return {
        "passed": not any(f["severity"] in ("critical", "major") for f in findings),
        "total_segments": len(segments),
        "total_words": total_words,
        "total_characters": total_chars,
        "estimated_duration_minutes_at_130wpm": round(est_minutes_130wpm, 2),
        "documented_humor_beats": humor_beat_count,
        "findings": findings,
    }

"""Deterministic SRT subtitle generation and line-wrap validation."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List


def format_srt_timestamp(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000.0)))
    hrs = ms_total // 3_600_000
    rem = ms_total % 3_600_000
    mins = rem // 60_000
    rem %= 60_000
    secs = rem // 1000
    ms = rem % 1000
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def wrap_caption_lines(text: str, max_chars_per_line: int = 42, max_lines: int = 2) -> List[str]:
    words = text.split()
    lines: List[str] = []
    cur: List[str] = []
    for w in words:
        candidate = " ".join(cur + [w])
        if len(candidate) <= max_chars_per_line or not cur:
            cur.append(w)
        else:
            lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))
    if len(lines) <= max_lines:
        return ["\n".join(lines)]

    # Split into multiple cues of at most max_lines lines
    cues = []
    for i in range(0, len(lines), max_lines):
        cues.append("\n".join(lines[i : i + max_lines]))
    return cues


def generate_srt_from_segments(
    segments: List[Dict[str, Any]],
    segment_timings: List[Dict[str, float]],
    dst_srt: Path,
    max_chars_per_line: int = 42,
) -> Path:
    """Generate sample-proportional sentence/cue SRT subtitles from measured segment timings."""
    dst_srt.parent.mkdir(parents=True, exist_ok=True)
    cues_out: List[str] = []
    cue_idx = 1

    for seg, timing in zip(segments, segment_timings):
        seg_start = float(timing["start_sec"])
        seg_dur = float(timing["duration_sec"])
        raw_sentences = [
            s.strip()
            for s in re.split(r"(?<=[.!?])\s+", seg["text"].replace("\n", " "))
            if s.strip()
        ]
        cue_texts: List[str] = []
        for sent in raw_sentences:
            cue_texts.extend(wrap_caption_lines(sent, max_chars_per_line=max_chars_per_line, max_lines=2))

        total_weight = sum(max(len(c), 8) for c in cue_texts) or 1
        cursor = seg_start
        for i, cue_text in enumerate(cue_texts):
            weight = max(len(cue_text), 8)
            dur = seg_dur * (weight / total_weight)
            start_t = cursor
            end_t = (seg_start + seg_dur) if i == len(cue_texts) - 1 else (cursor + dur - 0.04)
            end_t = max(start_t + 0.5, end_t)
            cues_out.append(
                f"{cue_idx}\n{format_srt_timestamp(start_t)} --> {format_srt_timestamp(end_t)}\n{cue_text}\n"
            )
            cue_idx += 1
            cursor += dur

    dst_srt.write_text("\n".join(cues_out), encoding="utf-8")
    return dst_srt


def export_srt_and_vtt_from_cues(
    cues: List[Dict[str, Any]],
    dst_srt: Path,
    dst_vtt: Path,
    max_chars_per_line: int = 42,
) -> int:
    """Write exact character-aligned SRT and WebVTT subtitle files with clean 2-line wrapping."""
    dst_srt.parent.mkdir(parents=True, exist_ok=True)
    srt_blocks: List[str] = []
    vtt_blocks: List[str] = ["WEBVTT\n"]
    idx = 1
    for c in cues:
        s0 = float(c["start_sec"])
        s1 = max(s0 + 0.45, float(c["end_sec"]))
        wrapped = wrap_caption_lines(str(c["text"]).strip(), max_chars_per_line=max_chars_per_line, max_lines=2)
        sub_dur = (s1 - s0) / max(1, len(wrapped))
        for wi, block_txt in enumerate(wrapped):
            t0 = s0 + wi * sub_dur
            t1 = s1 if wi == len(wrapped) - 1 else (t0 + sub_dur - 0.02)
            t0_s = format_srt_timestamp(t0)
            t1_s = format_srt_timestamp(t1)
            srt_blocks.append(f"{idx}\n{t0_s} --> {t1_s}\n{block_txt}\n")
            vtt_blocks.append(f"{idx}\n{t0_s.replace(',', '.')} --> {t1_s.replace(',', '.')}\n{block_txt}\n")
            idx += 1
    dst_srt.write_text("\n".join(srt_blocks), encoding="utf-8")
    dst_vtt.write_text("\n".join(vtt_blocks), encoding="utf-8")
    return idx - 1


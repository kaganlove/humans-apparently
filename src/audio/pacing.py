"""Reusable, configurable Intelligent Narration-Pacing Module (V7.2+).

Separates intra-sentence articulation speed (kept 100% intact with zero pitch or speed alteration)
from inter-clause, inter-sentence, distinct-thought, punchline, and major-transition spacing.

Uses character/word alignment timestamps + waveform minimum-RMS valley & zero-crossing analysis to:
1. Measure existing natural pauses accurately.
2. Extend ONLY pauses that are shorter than context-appropriate organic targets.
3. Never clip trailing consonants, breaths, or vocal tails.
4. Fill added breathing room with phase-continuous ambient floor + 20 ms raised-cosine crossfades
   so edits are completely inaudible.
"""
from __future__ import annotations

import hashlib
import math
import re
import statistics
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

SAMPLE_RATE = 48000


@dataclass
class PacingConfig:
    within_sentence_ms: Tuple[float, float] = (100.0, 250.0)
    ordinary_sentence_ms: Tuple[float, float] = (350.0, 550.0)
    distinct_thought_ms: Tuple[float, float] = (600.0, 850.0)
    pre_punchline_ms: Tuple[float, float] = (400.0, 700.0)
    post_punchline_ms: Tuple[float, float] = (800.0, 1200.0)
    major_transition_ms: Tuple[float, float] = (900.0, 1300.0)
    crossfade_ms: float = 20.0
    extend_insufficient_only: bool = True

    @classmethod
    def from_dict(cls, cfg: Dict[str, Any]) -> "PacingConfig":
        t = cfg.get("targets_ms", {})
        return cls(
            within_sentence_ms=tuple(t.get("within_sentence", [100.0, 250.0])),      # type: ignore[arg-type]
            ordinary_sentence_ms=tuple(t.get("ordinary_sentence", [350.0, 550.0])),  # type: ignore[arg-type]
            distinct_thought_ms=tuple(t.get("distinct_thought", [600.0, 850.0])),    # type: ignore[arg-type]
            pre_punchline_ms=tuple(t.get("pre_punchline", [400.0, 700.0])),          # type: ignore[arg-type]
            post_punchline_ms=tuple(t.get("post_punchline", [800.0, 1200.0])),       # type: ignore[arg-type]
            major_transition_ms=tuple(t.get("major_transition", [900.0, 1300.0])),   # type: ignore[arg-type]
            crossfade_ms=float(cfg.get("crossfade_ms", 20.0)),
            extend_insufficient_only=bool(cfg.get("extend_insufficient_only", True)),
        )


def _organic_target_ms(
    bounds_ms: Tuple[float, float],
    seed_key: str,
    preceding_words: int = 12,
) -> float:
    """Compute non-mechanical, context-sensitive target duration inside [low_ms, high_ms]."""
    lo, hi = float(bounds_ms[0]), float(bounds_ms[1])
    h = hashlib.sha256(seed_key.encode("utf-8")).digest()
    u_hash = int.from_bytes(h[:4], "big") / float(0xFFFFFFFF)
    u_len = min(1.0, max(0.0, (preceding_words - 5) / 20.0))
    u = 0.62 * u_hash + 0.38 * u_len
    return round(lo + u * (hi - lo), 1)


def _estimate_noise_floor_rms(mono: np.ndarray) -> float:
    win = int(0.020 * SAMPLE_RATE)
    hop = int(0.010 * SAMPLE_RATE)
    if len(mono) < win * 2:
        return 0.0004
    vals = [
        float(np.sqrt(np.mean(mono[p : p + win] ** 2) + 1e-12))
        for p in range(0, len(mono) - win, hop)
    ]
    return max(0.00015, min(0.0025, float(np.percentile(vals, 8))))


def _find_safe_insertion_sample_and_measured_gap(
    mono: np.ndarray,
    t_prev_end: float,
    t_next_start: float,
    floor_rms: float,
) -> Tuple[int, float]:
    """
    Locate the safest zero-crossing inside the minimum-RMS energy valley between two tokens,
    protecting trailing consonants (+22ms guard) and leading breath intakes (-18ms guard),
    and measure the actual acoustic quiet duration across that boundary.
    """
    n = len(mono)
    mid_t = 0.5 * (t_prev_end + t_next_start)

    # Search window for minimum-energy valley
    s_lo = max(int(0.04 * SAMPLE_RATE), int(round((min(t_prev_end + 0.022, mid_t - 0.025)) * SAMPLE_RATE)))
    s_hi = min(n - int(0.04 * SAMPLE_RATE), int(round((max(t_next_start - 0.018, mid_t + 0.025)) * SAMPLE_RATE)))
    if s_hi <= s_lo + 64:
        s_lo = max(128, int(round((mid_t - 0.035) * SAMPLE_RATE)))
        s_hi = min(n - 128, int(round((mid_t + 0.035) * SAMPLE_RATE)))

    win = int(0.008 * SAMPLE_RATE)  # 8 ms fine energy window
    step = int(0.002 * SAMPLE_RATE)  # 2 ms step
    best_i = (s_lo + s_hi) // 2
    best_rms = 999.0
    for idx in range(s_lo, max(s_lo + 1, s_hi - win), step):
        r = float(np.sqrt(np.mean(mono[idx : idx + win] ** 2) + 1e-12))
        if r < best_rms:
            best_rms = r
            best_i = idx + win // 2

    # Snap best_i to nearest zero-crossing within ±2ms
    zc_rad = int(0.002 * SAMPLE_RATE)
    z_lo = max(1, best_i - zc_rad)
    z_hi = min(n - 2, best_i + zc_rad)
    zc_idx = best_i
    min_abs = abs(float(mono[best_i]))
    for zi in range(z_lo, z_hi):
        if mono[zi] * mono[zi + 1] <= 0.0:
            zc_idx = zi
            break
        if abs(float(mono[zi])) < min_abs:
            min_abs = abs(float(mono[zi]))
            zc_idx = zi

    # Measure actual contiguous low-energy pause surrounding zc_idx (combined with alignment span)
    quiet_thresh = max(0.011, floor_rms * 4.5)
    q_win = int(0.010 * SAMPLE_RATE)
    left_i = zc_idx
    while left_i > q_win and float(np.sqrt(np.mean(mono[left_i - q_win : left_i] ** 2))) < quiet_thresh:
        left_i -= q_win // 2
    right_i = zc_idx
    while right_i + q_win < n and float(np.sqrt(np.mean(mono[right_i : right_i + q_win] ** 2))) < quiet_thresh:
        right_i += q_win // 2

    acoustic_gap_ms = ((right_i - left_i) / float(SAMPLE_RATE)) * 1000.0
    align_gap_ms = max(0.0, (t_next_start - t_prev_end) * 1000.0)
    measured_ms = max(acoustic_gap_ms, align_gap_ms * 0.85)
    return zc_idx, round(measured_ms, 1)


def _synth_matched_room_fill(n_samples: int, floor_rms: float, seed: int) -> np.ndarray:
    """Synthesize ultra-quiet matched room-floor air so pause extensions have zero digital dropout."""
    if n_samples <= 0:
        return np.zeros(0, dtype=np.float32)
    rng = np.random.default_rng(seed)
    w = rng.standard_normal(n_samples + 256).astype(np.float32)
    kern = np.ones(64, dtype=np.float32) / 64.0
    smooth = np.convolve(w, kern, mode="same")[128 : 128 + n_samples]
    cur_rms = float(np.sqrt(np.mean(smooth * smooth) + 1e-12))
    return (smooth * (min(0.0009, floor_rms * 0.85) / cur_rms)).astype(np.float32)


def _splice_room_fill_with_crossfade(
    left: np.ndarray,
    fill: np.ndarray,
    right: np.ndarray,
    xfade_ms: float = 20.0,
) -> np.ndarray:
    xf = int(round((xfade_ms / 1000.0) * SAMPLE_RATE))
    if len(fill) < xf * 2 + 8 or len(left) <= xf or len(right) <= xf:
        return np.concatenate([left, fill, right])

    t = np.linspace(0.0, 1.0, xf, dtype=np.float32)
    w_out = 0.5 * (1.0 + np.cos(math.pi * t))
    w_in = 1.0 - w_out

    # Smoothly taper left vocal tail into room fill, and room fill into right breath/onset
    b1 = left[-xf:] * w_out + fill[:xf] * w_in
    b2 = fill[-xf:] * w_out + right[:xf] * w_in
    return np.concatenate([left[:-xf], b1, fill[xf:-xf], b2, right[xf:]])


def extract_boundaries_from_alignment(
    text: str,
    alignment: Dict[str, Any],
    pre_punchline_triggers: Optional[List[str]] = None,
    post_punchline_triggers: Optional[List[str]] = None,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Parse ElevenLabs character alignment arrays into:
    1. Sentence timing spans (for exact SRT subtitles & visual sync).
    2. Internal pause boundaries classified into `within_sentence`, `ordinary_sentence`,
       `distinct_thought`, `pre_punchline`, or `post_punchline`.
    """
    chars: List[str] = alignment["characters"]
    starts: List[float] = alignment["character_start_times_seconds"]
    ends: List[float] = alignment["character_end_times_seconds"]
    n_c = min(len(chars), len(starts), len(ends))
    full_str = "".join(chars[:n_c])

    pre_trigs = [x.lower().strip() for x in (pre_punchline_triggers or []) if x.strip()]
    post_trigs = [x.lower().strip() for x in (post_punchline_triggers or []) if x.strip()]

    # 1. Extract sentence spans
    sentences: List[Dict[str, Any]] = []
    sent_start_ci = 0
    for ci in range(n_c):
        ch = chars[ci]
        is_end_punct = ch in ".?!" and (ci == n_c - 1 or chars[ci + 1] in (" ", "\n", '"', "'"))
        if is_end_punct or ci == n_c - 1:
            # Find first non-whitespace char in [sent_start_ci .. ci]
            s_i = sent_start_ci
            while s_i < ci and chars[s_i].isspace():
                s_i += 1
            sent_txt = "".join(chars[s_i : ci + 1]).strip()
            if sent_txt:
                sentences.append({
                    "text": re.sub(r"\s+", " ", sent_txt),
                    "char_start_idx": s_i,
                    "char_end_idx": ci,
                    "orig_start_sec": round(float(starts[s_i]), 4),
                    "orig_end_sec": round(float(ends[ci]), 4),
                })
            sent_start_ci = ci + 1

    # 2. Extract internal boundaries between consecutive sentences (and pre-punchline clauses!)
    boundaries: List[Dict[str, Any]] = []
    for si in range(len(sentences) - 1):
        cur_s = sentences[si]
        nxt_s = sentences[si + 1]
        between_str = full_str[cur_s["char_end_idx"] + 1 : nxt_s["char_start_idx"]]
        has_para_break = "\n\n" in between_str or between_str.count("\n") >= 2

        cur_low = cur_s["text"].lower()
        nxt_low = nxt_s["text"].lower()

        if any(trig in cur_low for trig in post_trigs):
            b_type = "post_punchline"
        elif any(trig in nxt_low for trig in pre_trigs):
            b_type = "pre_punchline"
        elif has_para_break:
            b_type = "distinct_thought"
        else:
            b_type = "ordinary_sentence"

        boundaries.append({
            "boundary_type": b_type,
            "prev_text": cur_s["text"],
            "next_text": nxt_s["text"],
            "word_count_prev": len(cur_s["text"].split()),
            "orig_prev_end_sec": cur_s["orig_end_sec"],
            "orig_next_start_sec": nxt_s["orig_start_sec"],
        })

    # Also check within-sentence clause breaks (commas / dashes) that precede a comedic twist clause
    for m in re.finditer(r"[,;—]\s+", full_str):
        punct_ci = m.start()
        nxt_ci = m.end()
        if nxt_ci >= n_c or punct_ci <= 2:
            continue
        after_sub = re.sub(r"\s+", " ", full_str[nxt_ci : min(n_c, nxt_ci + 65)]).lower()
        before_sub = re.sub(r"\s+", " ", full_str[max(0, punct_ci - 50) : punct_ci + 1])
        is_pre_joke_clause = any(trig in after_sub for trig in pre_trigs)
        gap_ms = max(0.0, (starts[nxt_ci] - ends[punct_ci]) * 1000.0)
        # Extend pre-punchline twist clauses to 400-700ms, or rushed major clauses (<95ms) to 100-250ms
        if is_pre_joke_clause or (chars[punct_ci] in ";—" and gap_ms < 110.0):
            boundaries.append({
                "boundary_type": "pre_punchline" if is_pre_joke_clause else "within_sentence",
                "prev_text": before_sub,
                "next_text": after_sub[:48],
                "word_count_prev": len(before_sub.split()),
                "orig_prev_end_sec": round(float(ends[punct_ci]), 4),
                "orig_next_start_sec": round(float(starts[nxt_ci]), 4),
            })

    boundaries.sort(key=lambda b: b["orig_prev_end_sec"])
    return sentences, boundaries


def apply_intelligent_pacing_to_segment(
    segment_id: str,
    mono_48k: np.ndarray,
    sentences: List[Dict[str, Any]],
    boundaries: List[Dict[str, Any]],
    config: PacingConfig,
) -> Tuple[np.ndarray, List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Measure every internal pause in `mono_48k`, extend ONLY insufficient pauses using zero-crossing
    room-floor splices, and return `(paced_mono_48k, paced_sentences, boundary_telemetry)`.
    """
    floor_rms = _estimate_noise_floor_rms(mono_48k)

    range_map = {
        "within_sentence": config.within_sentence_ms,
        "ordinary_sentence": config.ordinary_sentence_ms,
        "distinct_thought": config.distinct_thought_ms,
        "pre_punchline": config.pre_punchline_ms,
        "post_punchline": config.post_punchline_ms,
    }

    insertions: List[Tuple[int, int, Dict[str, Any]]] = []  # (sample_idx_orig, add_samples, log_entry)
    telemetry: List[Dict[str, Any]] = []

    for bi, b in enumerate(boundaries):
        btype = b["boundary_type"]
        t_range = range_map.get(btype, config.ordinary_sentence_ms)
        target_ms = _organic_target_ms(t_range, f"{segment_id}_b{bi}_{b['prev_text'][-18:]}", b.get("word_count_prev", 12))

        zc_idx, measured_ms = _find_safe_insertion_sample_and_measured_gap(
            mono_48k, b["orig_prev_end_sec"], b["orig_next_start_sec"], floor_rms
        )

        # Extend ONLY if existing pause is below the minimum natural threshold (or >25ms shy of target when below floor)
        min_acceptable_ms = float(t_range[0])
        if config.extend_insufficient_only and measured_ms >= min_acceptable_ms:
            add_ms = 0.0
        else:
            add_ms = max(0.0, target_ms - measured_ms)

        add_samples = int(round((add_ms / 1000.0) * SAMPLE_RATE)) if add_ms >= 25.0 else 0
        actual_added_ms = round((add_samples / float(SAMPLE_RATE)) * 1000.0, 1)

        entry = {
            "segment_id": segment_id,
            "boundary_index": bi,
            "boundary_type": btype,
            "target_range_ms": list(t_range),
            "selected_target_ms": target_ms,
            "measured_existing_ms": measured_ms,
            "added_ms": actual_added_ms,
            "final_pause_ms": round(measured_ms + actual_added_ms, 1),
            "extended": add_samples > 0,
            "insertion_orig_sec": round(zc_idx / float(SAMPLE_RATE), 4),
            "prev_excerpt": b["prev_text"][-45:],
            "next_excerpt": b["next_text"][:45],
        }
        telemetry.append(entry)
        if add_samples > 0:
            insertions.append((zc_idx, add_samples, entry))

    # Apply insertions in reverse sample order (or forward accumulator) with 20ms crossfades
    out = mono_48k.copy()
    # Keep track of net sample delta added at each splice (note: _splice_room_fill_with_crossfade overlaps 2*xf samples!)
    xf_n = int(round((config.crossfade_ms / 1000.0) * SAMPLE_RATE))
    offset_samples = 0
    shift_ledger: List[Tuple[float, float]] = []  # (orig_sec, net_added_sec)

    for si_idx, (orig_zc, want_net_add, entry) in enumerate(sorted(insertions, key=lambda x: x[0])):
        cur_zc = orig_zc + offset_samples
        # Because _splice overlaps 2 * xf_n samples, make fill length = want_net_add + 2 * xf_n so net length increase == want_net_add!
        fill_len = want_net_add + 2 * xf_n
        fill = _synth_matched_room_fill(fill_len, floor_rms, seed=9000 + si_idx * 17)
        prev_len = len(out)
        out = _splice_room_fill_with_crossfade(out[:cur_zc], fill, out[cur_zc:], xfade_ms=config.crossfade_ms)
        net_delta = len(out) - prev_len
        offset_samples += net_delta
        shift_ledger.append((orig_zc / float(SAMPLE_RATE), net_delta / float(SAMPLE_RATE)))

    def _map_time(t_orig: float) -> float:
        acc = 0.0
        for t_ins, dt in shift_ledger:
            if t_orig > t_ins:
                acc += dt
        return round(t_orig + acc, 4)

    paced_sentences = [
        {
            **s,
            "start_sec": _map_time(s["orig_start_sec"]),
            "end_sec": _map_time(s["orig_end_sec"]),
        }
        for s in sentences
    ]
    return out, paced_sentences, telemetry


def summarize_pacing_telemetry(
    segment_telemetries: List[Dict[str, Any]],
    inter_segment_transitions_ms: List[float],
    total_words: int,
    raw_spoken_sum_sec: float,
    paced_total_duration_sec: float,
) -> Dict[str, Any]:
    """Build the comprehensive V7.2 Narration Pacing Report."""
    sent_bounds = [t for t in segment_telemetries if t["boundary_type"] != "within_sentence"]
    raw_gaps = [t["measured_existing_ms"] for t in sent_bounds]
    fin_gaps = [t["final_pause_ms"] for t in sent_bounds]
    added_internal_ms = sum(t["added_ms"] for t in segment_telemetries)
    added_transitions_ms = sum(inter_segment_transitions_ms)

    by_type: Dict[str, Any] = {}
    for btype in ("within_sentence", "ordinary_sentence", "distinct_thought", "pre_punchline", "post_punchline"):
        sub = [t for t in segment_telemetries if t["boundary_type"] == btype]
        if sub:
            by_type[btype] = {
                "count": len(sub),
                "extended_count": sum(1 for t in sub if t["extended"]),
                "raw_mean_ms": round(statistics.mean(t["measured_existing_ms"] for t in sub), 1),
                "final_min_ms": round(min(t["final_pause_ms"] for t in sub), 1),
                "final_median_ms": round(statistics.median(t["final_pause_ms"] for t in sub), 1),
                "final_mean_ms": round(statistics.mean(t["final_pause_ms"] for t in sub), 1),
                "final_max_ms": round(max(t["final_pause_ms"] for t in sub), 1),
            }

    # Estimate pure intra-sentence articulation rate (subtracting internal pauses from raw spoken sum)
    raw_internal_pause_sec = sum(t["measured_existing_ms"] for t in segment_telemetries) / 1000.0
    pure_articulation_sec = max(10.0, raw_spoken_sum_sec - raw_internal_pause_sec)

    return {
        "intra_sentence_articulation_wpm": round(total_words / (pure_articulation_sec / 60.0), 1),
        "raw_unpaced_active_wpm": round(total_words / (raw_spoken_sum_sec / 60.0), 1),
        "paced_overall_episode_wpm": round(total_words / (paced_total_duration_sec / 60.0), 1),
        "sentence_gap_stats_before_ms": {
            "count": len(raw_gaps),
            "min_ms": round(min(raw_gaps), 1) if raw_gaps else 0.0,
            "median_ms": round(statistics.median(raw_gaps), 1) if raw_gaps else 0.0,
            "mean_ms": round(statistics.mean(raw_gaps), 1) if raw_gaps else 0.0,
            "max_ms": round(max(raw_gaps), 1) if raw_gaps else 0.0,
            "rushed_under_300ms_count": sum(1 for g in raw_gaps if g < 300.0),
        },
        "sentence_gap_stats_after_ms": {
            "count": len(fin_gaps),
            "min_ms": round(min(fin_gaps), 1) if fin_gaps else 0.0,
            "median_ms": round(statistics.median(fin_gaps), 1) if fin_gaps else 0.0,
            "mean_ms": round(statistics.mean(fin_gaps), 1) if fin_gaps else 0.0,
            "max_ms": round(max(fin_gaps), 1) if fin_gaps else 0.0,
            "rushed_under_300ms_count": sum(1 for g in fin_gaps if g < 300.0),
        },
        "major_transitions_stats_ms": {
            "count": len(inter_segment_transitions_ms),
            "min_ms": round(min(inter_segment_transitions_ms), 1) if inter_segment_transitions_ms else 0.0,
            "mean_ms": round(statistics.mean(inter_segment_transitions_ms), 1) if inter_segment_transitions_ms else 0.0,
            "max_ms": round(max(inter_segment_transitions_ms), 1) if inter_segment_transitions_ms else 0.0,
        },
        "by_boundary_category": by_type,
        "total_internal_pause_added_sec": round(added_internal_ms / 1000.0, 2),
        "total_major_transition_pause_sec": round(added_transitions_ms / 1000.0, 2),
        "total_added_pause_duration_sec": round((added_internal_ms + added_transitions_ms) / 1000.0, 2),
        "final_runtime_sec": round(paced_total_duration_sec, 3),
    }

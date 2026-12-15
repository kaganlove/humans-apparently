# Permanent Token & Compute Efficiency Standard (`Humans, Apparently`)

This specialist reference defines the deterministic automation, caching, asset-retrieval, and context-budget rules used across Episode 003+ so every episode reduces avoidable agent and compute effort without compromising historical accuracy, Paper Archive artistic richness, security, or calibrated QA.

---

## 1. Deterministic Code Over Repeated AI Reasoning

Always delegate repeatable episode operations to `src/production_pipeline.py`, `src/assets/asset_index.py`, and `src/editing/subtitles.py`:

| Task | Deterministic Module / Function |
|---|---|
| Resumable episode checkpoints | `src.production_pipeline.update_production_state` (`episodes/<ep>/production_state.json`) |
| Script parsing, word/char count, 5-gram & duplicate audit, cache-aware ElevenLabs credit estimate | `src.production_pipeline.audit_script_and_estimate_credits` |
| Content-addressed E6 synthesis + character alignment | `src.audio.elevenlabs_client.ElevenLabsManager.synthesize_segment_with_timestamps` |
| Minimum-RMS zero-crossing organic pause extension | `src.audio.pacing.apply_intelligent_pacing_to_segment` |
| EBU R128 `-16.0 LUFS` + `< -1.0 dBTP` mastering | `src.production_pipeline.master_broadcast_and_tp_safe` |
| Sentence-window storyboard shot synchronization | `src.production_pipeline.align_shots_to_sentence_windows` |
| Pre-render manifest & shot-distribution validation | `src.production_pipeline.validate_timeline_manifest` |
| Asset index rebuild & period-filtered lookup | `src.assets.asset_index.build_asset_index`, `search_assets` |
| Content-hashed per-segment H.264 checkpoint rendering + storyboard & contact sheet | `src.production_pipeline.render_segments_checkpointed` |
| Aligned `.srt` & `.vtt` subtitle generation | `src.editing.subtitles.export_srt_and_vtt_from_cues` |
| Secret scan & standalone GitHub Pages QA sync | `scripts/publish_qa_portal.py` |

---

## 2. Content-Addressed Caching & Selective Invalidation

1. **Narration Audio (`cache/elevenlabs_manifest.json`)**:
   - Keyed by SHA-256 of `(normalized_text, voice_id, model_id, voice_settings + context, pronunciation_guide, output_format)`.
   - Reusing permanent `intro_permanent_e6_48k.wav` and `outro_permanent_e6_48k.wav` saves ~160 credits per episode.
   - Fixing a single segment resynthesizes **only** that segment (`0` credits for all unchanged segments and Shorts).
2. **Rendered Video Segments (`episodes/<ep>/renders/segments/`)**:
   - Each segment stores `telemetry_<seg_id>.json` with `segment_cache_key = sha256(scene_code_hashes + seg_id + seg_shots)`.
   - Local visual defect fixes re-render only affected segments; metadata or subtitle updates trigger **zero** video renders.
3. **Sprite & Plate Memoization**:
   - Quantized pose parameters (`_q(...)`) + `@lru_cache` avoid redundant SVG rasterization across adjacent frames.

---

## 3. Asset Retrieval Before Authoring (`assets/asset_index.json`)

1. Run `search_assets(period=..., category=...)` before creating new visual or audio modules.
2. Always reuse generic textures (`textures.py`), compatible foreground framing overlays (`cinematography.py`), procedural foley primitives (`foley.py`), and channel branding (`branding.py`).
3. **Historical Guardrail**: Never reuse anachronistic costumes, vehicles, or landmarks across eras merely to save tokens.

---

## 4. Context & VM Execution Hygiene

- Keep `AGENTS.md` under ~1,000 words; load specialist docs/skills only for the active stage.
- Use targeted `view_file` line ranges and `grep` rather than reading whole episode scripts or printing large JSON manifests.
- Run multi-minute renders sequentially (`-threads 1` / 1 worker) under `nice -n 10` on 2-vCPU VMs so background tasks never starve RPC health checks.
- Keep `review_portal/` under ~750 MB (prune only unreferenced orphan assets while preserving all live episode HTML pages) so GitHub Pages never returns 404.

---

## 5. Normalized Efficiency Accounting (`metrics/`)

Record measured metrics in `metrics/production_history.json` and `metrics/efficiency_history.json`:
- Clearly distinguish **measured** values (ElevenLabs credits, wall-clock stage times, render FPS, cache hit rates, asset reuse counts), **observable proxies** (tool calls / failed attempts), and **unavailable** platform counters (internal token/quota counters not exposed in VM `env` or `procfs`).
- Normalize metrics per **finished documentary minute**, **number of Shorts**, and **new asset packs** so shorter episodes are never falsely reported as efficiency gains.

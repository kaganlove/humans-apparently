---
name: episode-production
description: End-to-end deterministic workflow for producing a Humans, Apparently long-form animated historical documentary (Stages A-D) using E6 narration, Paper Archive V2 storybook composition, asset index lookup, and checkpointed segment rendering.
---

# Episode Production Skill (`Humans, Apparently`)

Use this skill when producing or revising a full-length `Humans, Apparently` documentary (`1920x1080 @ 24 fps`).

## Stage Sequence

1. **Stage A — Preflight & Asset Lookup**:
   - Check `episodes/<ep>/production_state.json` if resuming.
   - Query `src.assets.asset_index.search_assets()` to reuse generic Paper Archive textures, branding, foley, and compatible foreground overlays (`cinematography.py`). Never reuse anachronistic clothing or architecture.
   - Run `audit_script_and_estimate_credits()` (`src/production_pipeline.py`) to verify zero accidental duplicate sentences/5-grams and check ElevenLabs credit allowance (`ElevenLabsManager.validate_account()`).
   - Verify all historical claims and safeguards against the episode source ledger (`fact_check.json`).

2. **Stage B — Content-Addressed E6 Narration & Timeline**:
   - Reuse cached `assets/channel_branding/audio/intro_permanent_e6_48k.wav` and `outro_permanent_e6_48k.wav` at `0` credits; synthesize only `"Archive entry [N]: [Subject]."` and uncached segments via `synthesize_segment_with_timestamps`.
   - Apply `apply_intelligent_pacing_to_segment` (`src/audio/pacing.py`) and mix restrained procedural foley (`-28` to `-42 dBFS`).
   - Master `narration.wav` and `audio/episode_mix_master_48k.wav` via `master_broadcast_and_tp_safe` (`-16.0 LUFS`, `< -1.0 dBTP`).
   - Synchronize storyboard cuts to spoken sentence timestamps with `align_shots_to_sentence_windows` and validate with `validate_timeline_manifest`.

3. **Stage C — Visual Preflight (Before Full Render)**:
   - Follow Paper Archive V2 composition targets: `~25%` wide, `~45%` medium (`585–685 px` character height), `~30%` close-up/detail (`1080 px` rig, upper-third eye line `y ~ 365–405`).
   - Open frame 0 with an immediate character-driven cold-open hook (no slow panorama or branded intro first).
   - Render a 9-panel representative preflight grid (`--preflight-only`) and visually inspect with `view_file` for face/desk overlap, eye-line height, and historical accuracy before launching the full render.

4. **Stage D — Checkpointed Master Render**:
   - Run `render_segments_checkpointed` under `nice -n 10` (`-threads 1` on 2-vCPU VMs to prevent RPC starvation).
   - Unchanged segments reuse their content-addressed `.mp4` checkpoints automatically.

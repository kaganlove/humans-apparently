# Production Workflow & Approval Gates

## Resumable Six-Stage Pipeline

All stages save deterministic state to `episodes/<episode_id>/review/production_state.json` and `PROJECT_STATUS.md`.

### Stage 0 — Setup & Preflight
1. Verify Python `.venv`, Blender 4.0.2 background execution, FFmpeg/FFprobe 6.1.1, fonts, and available compute devices (`python scripts/doctor.py`).
2. Validate ElevenLabs configuration and budget guardrails (`python scripts/generate_audio.py --mode validate`).
3. Validate historical sources and claim coverage (`python scripts/run_qa.py --stage 0`).
4. Produce preflight cost report.

### Stage 1 — Auditions & Visual Look-Dev (**STOP FOR HUMAN APPROVAL**)
1. Generate 3 narrator voice audition candidates (A, B, C) using the identical 499-character audition excerpt normalized to `-16 LUFS` (`python scripts/generate_audio.py --mode audition`). If `ELEVENLABS_API_KEY` is not yet configured, run `--mode dry-run` and prepare exact commands + deterministic acoustic timing placeholders without incurring charges.
2. Render 3 representative 1920×1080 Cycles stills (`python scripts/render_scene.py --episode ep001_derinkuyu --mode audition-stills`):
   - **Still 1**: Atmospheric underground chamber (excavated volcanic tuff, storage amphorae, quiet amber lamplight).
   - **Still 2**: Architectural underground cutaway (surface village above multi-level chambers, 55 m ventilation/water shaft, deeper ~85 m well extent clearly distinguished, muted teal annotations).
   - **Still 3**: Historical inhabitant beside circular rolling stone door (earth-toned silhouette for human scale, carved corridor, tiny parcel visual gag).
3. Build the static HTML review dashboard (`python scripts/build_review.py --episode ep001_derinkuyu`) and pause for user sign-off.

### Stage 2 — Full Narration & Timing Lock
1. After voice approval, synthesize the 10 narration segments (`python scripts/generate_audio.py --episode ep001_derinkuyu --mode generate-all`) with deterministic SHA-256 content caching.
2. Convert segments to 48 kHz PCM WAV, measure exact durations via `ffprobe`, assemble `narration.wav` normalized to `-16 LUFS` / `< -1.0 dBTP`, update `timeline.json`, and generate `subtitles.srt` (`python scripts/generate_subtitles.py --episode ep001_derinkuyu`).

### Stage 3 — Full-Episode Animatic (**STOP FOR HUMAN APPROVAL**)
1. Conform all 35 storyboard shots in `shot_list.json` to measured segment durations.
2. Render low-resolution (960×540, 30 FPS) animatic sequences (`python scripts/render_scene.py --episode ep001_derinkuyu --mode animatic`) and assemble `episode_review.mp4` (`python scripts/assemble_video.py --episode ep001_derinkuyu --mode animatic`).
3. Pause for pacing, comprehension, and comedic timing approval.

### Stage 4 — Final Resumable Rendering
1. Render 1920×1080 30 FPS PNG frame sequences per shot (`python scripts/render_scene.py --episode ep001_derinkuyu --mode final`). Existing valid frames are automatically skipped on resume.

### Stage 5 — Final Assembly, Thumbnails, Metadata & Automated QA
1. Mix subtle procedural/CC0 subterranean room tone + gentle air movement beneath narration, master to `-16 LUFS` / `< -1 dBTP`, encode `episode_master.mp4` and `episode_review.mp4` (`python scripts/assemble_video.py --episode ep001_derinkuyu --mode final`).
2. Render 1280×720 thumbnail candidates A, B, C with and without text (`python scripts/generate_thumbnails.py --episode ep001_derinkuyu`).
3. Generate `youtube_metadata.json`, `storyboard.jpg`, `contact_sheet.jpg`, `qa_report.json`, and updated `review_portal/index.html`.

### Stage 6 — Final Human Review (**STOP BEFORE PUBLICATION**)
1. Present completed deliverables, QA findings, pilot scorecard framework, and measured production metrics. Never auto-publish.

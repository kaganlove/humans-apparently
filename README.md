# Humans, Apparently — Animated Documentary Production System

> *Documenting humanity. With reservations.*

Local, deterministic, resource-conserving animated documentary production pipeline built on **Python 3.12**, **Blender 4.0 (Cycles / Eevee)**, **FFmpeg 6.1**, and **ElevenLabs TTS**, initialized for **Episode 001: Derinkuyu (*The City Humans Built Beneath Their Own City*)**.

## Quick Commands

All commands run from `/home/antigravity/humans-apparently` using `.venv/bin/python`:

```bash
# 1. Environment & dependency health check + smoke test
.venv/bin/python scripts/doctor.py --smoke-test

# 2. ElevenLabs account validation, dry-run cost check, & auditions
.venv/bin/python scripts/generate_audio.py --mode validate
.venv/bin/python scripts/generate_audio.py --mode dry-run --episode ep001_derinkuyu
.venv/bin/python scripts/generate_audio.py --mode list-voices
.venv/bin/python scripts/generate_audio.py --mode audition --episode ep001_derinkuyu

# 3. Render Stage 1 representative 1920x1080 Cycles stills
.venv/bin/python scripts/render_scene.py --episode ep001_derinkuyu --mode audition-stills

# 4. Run deterministic QA checks (editorial, sources, audio, visuals, secret scan)
.venv/bin/python scripts/run_qa.py --episode ep001_derinkuyu --stage 1

# 5. Build local static HTML review portal
.venv/bin/python scripts/build_review.py --episode ep001_derinkuyu

# 6. Full pipeline orchestrator (respects Stage 1, 3, and 6 approval gates)
.venv/bin/python scripts/production.py --episode ep001_derinkuyu --status
```

## Documentation Index

- [`AGENTS.md`](AGENTS.md) — Concise instructions for future AI sessions.
- [`PROJECT_STATUS.md`](PROJECT_STATUS.md) — Compact live production state, approvals, and cost/render metrics.
- [`docs/editorial_bible.md`](docs/editorial_bible.md) — *The Archivist* persona, performance rules, and anti-slop writing standards.
- [`docs/visual_bible.md`](docs/visual_bible.md) — Palette, IBM Plex typography, character guidelines, and visual humor rules.
- [`docs/historical_standards.md`](docs/historical_standards.md) — Claim classification taxonomy and source standards.
- [`docs/production_workflow.md`](docs/production_workflow.md) — Stages 0–6 and mandatory approval gates.
- [`docs/elevenlabs_setup.md`](docs/elevenlabs_setup.md) — Commercial licensing, Starter plan setup, caching, and 15,000-credit cap.
- [`docs/qa_standards.md`](docs/qa_standards.md) — Automated QA checks and 100-point pilot scorecard.

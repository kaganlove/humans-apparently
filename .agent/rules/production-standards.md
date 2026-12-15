# Workspace Production Standards — Humans, Apparently

Always load [`AGENTS.md`](../../AGENTS.md) as the authoritative concise (`< 800` words) entry point for `Humans, Apparently` (`@humansapparentlyarchive`, `UCuqaAujB-Rg-5e9X5BhfEGQ`).

- Consult `episodes/<active_episode>/production_state.json` to resume checkpoints without reconstructing chat history.
- Query `assets/asset_index.json` (`src.assets.asset_index.search_assets`) before generating new assets.
- Load specialist skills on demand via `lookup_skill`: `episode-production`, `shorts-production`, `production-qa`.
- Delegate script audits, cache-aware ElevenLabs estimates, sentence-window shot alignment, manifest validation, and content-addressed segment rendering to `src/production_pipeline.py`.

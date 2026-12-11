# AGENTS.md — Permanent Operating & Production Standards for *Humans, Apparently*

**Official Channel Name**: `Humans, Apparently` (`@humansapparentlyarchive` · `UCuqaAujB-Rg-5e9X5BhfEGQ`)  
**Tagline**: *Documenting humanity. With reservations.*  
**Signature Closing**: *Humanity remains under observation.*  
**Primary Category**: `Entertainment` (`categoryId = 24`) · **Default Playlist**: `The Human Archive` (`PLfQuJbR85-PE`)

> **CRITICAL DIRECTIVE FOR EPISODE 002+**: Prototype and look-development phases are **permanently complete** (locked at V7.3). Do **not** restart voice auditions, visual style prototypes, 3D human experiments, or artistic redesigns for future episodes. Every subsequent episode inherits the locked creative, technical, and publishing pipeline below automatically.

---

## 1. Authoritative Reference Documents (Read Before Starting Any Episode)

1. [`PROJECT_STATUS.md`](PROJECT_STATUS.md) — Active episode state, cumulative ElevenLabs credit ledger, and publication status.
2. [`docs/paper_archive_style_guide.md`](docs/paper_archive_style_guide.md) — Permanent **Paper Archive** visual identity (`src/paper_archive/`), five-family historical palette (`palette.py`), modular 1:3.55 cutout character rig with micro-expressions (`characters.py`), four shot scales, calm camera speeds, and animated dossier intro / stamped end-screen outro (`branding.py`).
3. [`docs/editorial_bible.md`](docs/editorial_bible.md) — Entertainment-first storytelling (`~60%` character comedy, `~25%` environment, `~10%` kinetic cutaways, `~5%` minimal text; `>=75%` reduction in on-screen text vs. lecture slides; zero persistent headers), anti-slop writing rules, and 3-part opening/closing grammar.
4. [`docs/historical_standards.md`](docs/historical_standards.md) & [`docs/qa_standards.md`](docs/qa_standards.md) — Mandatory source validation (`HTTP 200` reachable URLs only), explicit spoken + description qualification of disputed figures and unverified folklore, `5-gram` zero-repetition audit, and weighted `30/20/20/15/10/5` QA rubric.
5. [`docs/production_workflow.md`](docs/production_workflow.md) & [`docs/youtube_publishing_runbook.md`](docs/youtube_publishing_runbook.md) — Repeatable episode production & channel-guarded YouTube publishing workflow.

---

## 2. Locked Permanent Channel Standards (Inherited Automatically by Episode 002+)

- **Narrator (`E6` Locked in [`config/voice.yaml`](config/voice.yaml))**:
  - Voice ID `UBLHUGM5TXUP5zyPBpdS`, `model_id: eleven_multilingual_v2`, `stability: 0.38`, `style: 0.24`, `similarity_boost: 0.85`, `speed: 1.00`, `use_speaker_boost: true`.
  - Synthesize exclusively via `ElevenLabsManager.synthesize_segment_with_timestamps` (`src/audio/elevenlabs_client.py`) so every segment has exact character-level alignment (never slice multi-paragraph unaligned audio manually).
- **Intelligent Narration Pacing ([`src/audio/pacing.py`](src/audio/pacing.py))**:
  - Keep intra-sentence speaking speed (`~145–152 WPM`) and vocal pitch 100% intact; measure existing pauses at minimum-RMS zero-crossings and extend **only** insufficient pauses (`100–250 ms` intra-sentence, `350–550 ms` ordinary sentences, `600–850 ms` distinct thoughts, `400–700 ms` pre-punchline, `800–1200 ms` post-punchline, `900–1300 ms` major transitions) using `20 ms` raised-cosine room-air crossfades.
- **Permanent Channel Branding ([`src/paper_archive/branding.py`](src/paper_archive/branding.py) & [`assets/channel_branding/`](assets/channel_branding/manifest.json))**:
  - **Cold Open (`8–15s`)** -> **Recurring Archive Intro** (reuse cached `assets/channel_branding/audio/intro_permanent_e6_48k.wav` at `0` credits; synthesize only `"Archive entry [N]: [Subject]."`) -> **Seamless Dissolve into Body** -> **Episode Closing Observation** -> **Signature Outro & End Screen (`10–15s`)** (reuse cached `assets/channel_branding/audio/outro_permanent_e6_48k.wav` at `0` credits + restrained `ARCHIVED` stamp + unobstructed YouTube end-screen mat; never add spoken *"like and subscribe"* prompts).
- **Cinematic Composition, Storybook Richness & Character Scale Defaults ([`src/paper_archive/cinematography.py`](src/paper_archive/cinematography.py))**:
  - **Shot-Scale Distribution**: Target `~25%` wide establishing, `~45%` medium character (`40–65%` of `1080p` frame height, `430–700 px`), and `~30%` close-ups & detail shots (upper-third eye line `y ~ 360–420`, readable `3/4` faces, asymmetrical eyebrow motion, blinking, hand/object interactions). Always rasterize vector/procedural rigs directly at target pixel height — **never** magnify low-res bitmaps.
  - **3-Plane Storybook Richness & Comedy Payoffs**: Populate every environment with foreground framing overlays (`build_foreground_frame_overlay`), detailed mid-ground architecture/furnishings/props, and layered horizons. Synchronize shot cuts to exact sentence timestamps (`align_shots_to_sentence_windows`) so every major spoken joke receives a dedicated visual setup and close-up/medium reaction payoff.
  - **High-Polish Editorial Thumbnails & Calibrated QA**: Author bespoke thumbnails substantially richer than standard documentary frames (oversized expressive characters, zero visual clutter, minimal large lettering verified at `160×90`). Calibrate QA scores honestly across artistic composition, comedy framing, and narrative pacing — never award inflated scores based solely on automated technical checks.
- **Video, Audio & Shorts Technical Specs**:
  - Main documentary: Native `1920×1080 @ 24 fps` (`optical_flow_interpolation: false`), subtle procedural foley (`src/audio/foley.py`), broadcast loudness `-16.0 LUFS` / `< -1.0 dBTP`, synchronized `.srt`/`.vtt` captions, mobile-verified `1280×720` Paper Archive thumbnail.
  - Promotional Discovery Shorts: **5–8 distinct standalone `1080×1920 @ 24 fps` vertical Shorts (`20–45s` each, `<2.0s` immediate hook)** per documentary (`2` documentaries/week target), composed with **intentional 9:16 vertical staging** (medium/close-up `3/4` character scale, never blind widescreen crops) and restrained safe-zone Paper Archive captions, reusing the episode's approved `E6` audio, characters, and foley. See [`docs/shorts_and_growth_playbook.md`](docs/shorts_and_growth_playbook.md).
- **Isolated, Channel-Guarded YouTube Publishing & Analytics ([`distribution/youtube_uploader.py`](distribution/youtube_uploader.py), [`tools/publish_and_sync_queue.py`](tools/publish_and_sync_queue.py), [`analytics/youtube_channel_tracker.py`](analytics/youtube_channel_tracker.py))**:
  - Maintain strict OAuth & SQLite isolation (`data/youtube_token.json`, `data/humans_apparently.db`).
  - Always verify `channels().list(mine=True)` matches **`Humans, Apparently`** (`UCuqaAujB-Rg-5e9X5BhfEGQ` / `@humansapparentlyarchive`) — hard-blocking Vector Crash (`UCrTBf1fGTLcK3pEQtM7Et1A`) and Math Mishaps (`UCWdXSnfg3q3kZF65FmXYWsw`).
  - Upload full documentaries initially as **`unlisted`**, verify HD + captions + thumbnail + playlist (`The Human Archive`, `PLfQuJbR85-PE`) + `containsSyntheticMedia: true`, and promote to **`public`** after owner confirmation.
  - Stage all Shorts for owner review before publication (`STAGED_AWAITING_OWNER_APPROVAL`), schedule experimentally at **2 Shorts/day (`12:00 PM Central` & `7:00 PM Central`)**, flag manual **YouTube Studio → Related video** attachment to the parent documentary, track `24h / 72h / 7d` Shorts & Long-Form KPIs, and **never delete or reupload underperforming content simply because initial views are low**.
- **Secret Hygiene**: Never print, log, commit, or expose `ELEVENLABS_API_KEY`, `.env`, or Google OAuth client secrets / tokens.

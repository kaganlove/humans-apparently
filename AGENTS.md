# AGENTS.md — Permanent Operating & Production Standards for *Humans, Apparently*

**Official Channel Name**: `Humans, Apparently` (`@HumansApparently`)  
**Tagline**: *Documenting humanity. With reservations.*  
**Signature Closing**: *Humanity remains under observation.*  
**Primary Category**: `Entertainment` (`categoryId = 24`) · **Default Playlist**: `The Human Archive`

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
- **Video, Audio & Shorts Technical Specs**:
  - Main documentary: Native `1920×1080 @ 24 fps` (`optical_flow_interpolation: false`), subtle procedural foley (`src/audio/foley.py`), broadcast loudness `-16.0 LUFS` / `< -1.0 dBTP`, synchronized `.srt`/`.vtt` captions, mobile-verified `1280×720` Paper Archive thumbnail.
  - Promotional Shorts: 3 vertical `1080×1920 @ 24 fps` clips per episode composed with **intentional vertical reframing** (never blind widescreen center-crops) and minimal safe-zone Paper Archive captions, reusing the episode's approved E6 audio (`0` extra credits).
- **Isolated, Channel-Guarded YouTube Publishing ([`src/publishing/youtube_publisher.py`](src/publishing/youtube_publisher.py))**:
  - Maintain strict OAuth credential isolation (`.secrets/humans_apparently_youtube_*.json`).
  - Always verify `channels.list(mine=True)` matches **`Humans, Apparently`** (`@HumansApparently`) before uploading—**never** upload to `Vector Crash`, `Math Mishaps`, or any other channel.
  - Upload initially as **`unlisted`**, verify HD processing + captions + thumbnail + playlist (`The Human Archive`) + synthetic-media disclosure (`containsSyntheticMedia: true`), and promote to **`public`** only after human confirmation. Never auto-publish Shorts without explicit approval.
- **Secret Hygiene**: Never print, log, commit, or expose `ELEVENLABS_API_KEY`, `.env`, or Google OAuth client secrets / tokens.

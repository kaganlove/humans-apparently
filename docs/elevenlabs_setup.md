# ElevenLabs Setup, Licensing & Budget Controls

## 1. Verified Pricing & Commercial Licensing (Checked 2026-12-02)

Per official ElevenLabs documentation (`https://elevenlabs.io/pricing`, `https://elevenlabs.io/pricing/api`, `https://elevenlabs.io/docs/overview/capabilities/text-to-speech`):

- **Free Tier (`$0/mo`, 10,000 credits)**: Does **not** include commercial usage rights or API access to Voice Library community voices.
- **Starter Plan (`$6/mo` standard, `$1` first-month promo; `$60/yr` annual)**:
  - Includes **Commercial License** for generated audio.
  - Includes **30,000 shared credits/month** (~30 minutes of TTS on `eleven_multilingual_v2` at **1 credit per character**).
  - Includes Voice Design, Instant Voice Cloning, up to 10 custom voice slots, and `mp3_44100_128` output (note: `mp3_44100_192` requires Creator+ and raw `pcm_44100` via API requires Pro+).
- **API Metered Equivalent (`ElevenAPI`)**: `eleven_multilingual_v2` is billed at **1 credit/character** on subscription plans (or `$0.08` per 1,000 characters on metered API billing; `eleven_flash_v2_5` is 0.5 credits/character or `$0.04`/1K chars).

## 2. Pilot Character & Credit Budget

| Allocation | Exact / Planned Characters | Credits (`eleven_multilingual_v2`) | Max Cap |
|---|---:|---:|---:|
| Voice Audition Excerpt (×3 candidates A/B/C) | 419 chars × 3 = **1,257 chars** | **1,257 credits** | 5,000 credits |
| Complete Episode 001 Narration (10 segments) | **3,424 chars** | **3,424 credits** | 5,000 credits |
| Pronunciation micro-tests & segment revisions | Buffer | Up to **10,319 credits** | Remaining balance |
| **Total Pilot Budget** | **~4,681 chars baseline** | **~4,681 credits (~$0.37 API eq.)** | **15,000 credits HARD CAP** |

The baseline pilot (3 auditions + full 10-segment narration) consumes **4,681 credits** — under one-third of our 15,000-credit cap and ~15.6% of a monthly Starter 30,000-credit quota.

## 3. Secure Connection Procedure

1. Sign in at `https://elevenlabs.io/` and ensure an active **Starter** (or higher) commercial-use plan with automatic overage **disabled**.
2. Create a Voice Design voice (or 3 candidate voices A/B/C) in **Voices -> My Voices -> Add a new voice -> Voice Design** using the prompts in `config/voice.yaml`, or permit the Voice Design API on your key.
3. Open **Developers -> API Keys** and create a restricted API key enabling:
   - `Text to Speech` (Access)
   - `Voices` (Read — and Write only if generating Voice Design voices via API)
   - `User` (Read — optional, allows exact remaining credit quota inspection without paid synthesis)
4. Copy `.env.example` to `.env` in `/home/antigravity/humans-apparently/.env` (ignored by Git) and populate:
   ```ini
   ELEVENLABS_API_KEY=sk_...
   ELEVENLABS_VOICE_CANDIDATE_A_ID=...
   ELEVENLABS_VOICE_CANDIDATE_B_ID=...
   ELEVENLABS_VOICE_CANDIDATE_C_ID=...
   ELEVENLABS_MODEL_ID=eleven_multilingual_v2
   ELEVENLABS_MAX_PILOT_CREDITS=15000
   ```
   *(Optional CLI alternative if authorized on your workstation: `npx -y @elevenlabs/cli@latest onboard init`, verifying permissions before saving.)*
5. Validate connectivity with zero TTS charges:
   ```bash
   .venv/bin/python scripts/generate_audio.py --mode validate
   .venv/bin/python scripts/generate_audio.py --mode dry-run --episode ep001_derinkuyu
   ```

## 4. Caching & Audio Handling Rules

- Every synthesis request computes a deterministic SHA-256 key over `(normalized_text, voice_id, model_id, voice_settings, pronunciation_dictionary_id, output_format)`.
- Raw generated files (`mp3` or `pcm`) are archived permanently under `cache/audio/` alongside `cache/audio/manifest.json`.
- Working editorial masters are converted via `ffmpeg` to **48 kHz 16-bit stereo PCM WAV** for sample-accurate frame sync and loudness mastering (note: transcoding compressed MP3 to PCM WAV standardizes editing workflow and prevents generation-loss re-encoding, without restoring frequencies discarded by lossy source compression).

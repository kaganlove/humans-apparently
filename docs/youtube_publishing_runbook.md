# YouTube Channel Setup, Isolated OAuth Connection & Upload Runbook — *Humans, Apparently*

> **SAFETY RULE**: *Humans, Apparently* uses **completely separate OAuth credentials and tokens** from *Vector Crash*, *Math Mishaps*, and all other channels. `src/publishing/youtube_publisher.py` hard-verifies `channels.list(mine=True)` before any upload and refuses to proceed unless the authenticated channel is **`Humans, Apparently`**.

---

## 1. One-Time Channel & Isolated Google Cloud OAuth Setup

1. **Create the YouTube Channel (Brand Account Recommended)**:
   - Sign in to YouTube and create the new channel:
     - **Name**: `Humans, Apparently`
     - **Handle**: `@HumansApparently`
   - In **YouTube Studio → Settings → Channel → Feature eligibility**, complete phone verification for **Intermediate features** (required by YouTube for custom thumbnails and videos over 15 minutes).
2. **Download Isolated Desktop OAuth Client Secrets JSON (`$0` Google Cloud Console)**:
   - Open [Google Cloud Console](https://console.cloud.google.com/), create (or select) a dedicated project `humans-apparently-youtube`, enable **YouTube Data API v3**, and create an **OAuth 2.0 Client ID** of type **Desktop app** (`Humans Apparently Uploader`).
   - Add your Google account under **OAuth consent screen → Test users** (if the app is in Testing mode).
   - Save the downloaded JSON strictly inside this repo's gitignored `.secrets/` folder:
     ```
     /home/antigravity/humans-apparently/.secrets/humans_apparently_youtube_client_secret.json
     ```
     *(Never commit this file; `.gitignore` and `publish_qa_portal.py` block it automatically.)*

---

## 2. Authorize & Verify Destination Channel Identity (Desktop or Phone/Remote)

### Option A — Phone / Remote Browser Friendly Flow (Works From Any Device!)
1. Generate the authorization URL:
   ```bash
   .venv/bin/python scripts/youtube_auth_and_publish.py --auth-url
   ```
2. Open the printed `authorization_url` in your browser. **When Google prompts you to choose an account/channel, explicitly select the `Humans, Apparently` (`@HumansApparently`) channel** (do *not* select *Vector Crash* or *Math Mishaps*).
3. After clicking **Allow**, your browser will redirect to `http://localhost:8765/?code=...` (even if your phone says "site can't be reached", simply copy the full URL from the address bar!).
4. Exchange the URL/code and verify the destination channel:
   ```bash
   .venv/bin/python scripts/youtube_auth_and_publish.py --exchange-code "PASTE_FULL_REDIRECT_URL_OR_CODE_HERE"
   ```

### Option B — Local Desktop Browser Loopback
```bash
.venv/bin/python scripts/youtube_auth_and_publish.py --auth-local
```

### Confirm Destination Verification
Run:
```bash
.venv/bin/python scripts/youtube_auth_and_publish.py --check-status
```
Verify the output shows:
- `"status_code": "VERIFIED_HUMANS_APPARENTLY_READY_TO_UPLOAD"`
- `"verified_channel_title": "Humans, Apparently"`
- `"verified_channel_handle": "@humansapparently"`
- Optional extra lock: copy `"verified_channel_id"` (`UC...`) into `HUMANS_APPARENTLY_YT_EXPECTED_CHANNEL_ID` in `.env` or `pinned_channel_id` in `config/youtube.yaml`.

---

## 3. Two-Phase Episode 001 Upload Procedure (`Unlisted` → Verify → `Public`)

1. **Step 1 — Upload Initially as `Unlisted`**:
   ```bash
   .venv/bin/python scripts/youtube_auth_and_publish.py --episode ep001_derinkuyu --upload-unlisted
   ```
   This single idempotent command automatically:
   - Re-verifies destination channel == `Humans, Apparently` and checks for any existing upload to prevent duplicates on timeout.
   - Uploads `episodes/ep001_derinkuyu/publication/ep001_derinkuyu_master_1080p24.mp4` as **`unlisted`** with title **`Why Humans Built an Entire City Underground`**, full description, tags, category `Entertainment` (`24`), language `en` / `en-GB`, Standard YouTube License, `selfDeclaredMadeForKids: false`, and `containsSyntheticMedia: true`.
   - Applies **Thumbnail Option A** (`thumbnail_ep001_derinkuyu.jpg`).
   - Uploads synchronized **English subtitles** (`subtitles_en.srt`).
   - Creates/selects playlist **`The Human Archive`** and adds Episode 001.
   - Waits for YouTube HD processing to succeed and prints the unlisted `https://youtu.be/<VIDEO_ID>` URL.

2. **Step 2 — Quick YouTube Studio Manual Items (Not Exposed by YouTube Data API v3)**:
   Open `https://studio.youtube.com/video/<VIDEO_ID>/edit` and verify:
   - **End Screen (`05:11–05:23`)**: Click **End screen**, place a **Video / Playlist** element inside the upper-right archival mat frame (`RECOMMENDED ARCHIVE RECORD`) and a **Subscribe** button inside the lower-right mat frame (`CONTINUING OBSERVATION`).
   - **Altered / Synthetic Content & Comments**: Confirm YouTube Studio reflects the API's `Altered content: Yes` flag and that **Comments** are set to **On**.

3. **Step 3 — Promote to `Public` After Human Sign-Off**:
   ```bash
   .venv/bin/python scripts/youtube_auth_and_publish.py --episode ep001_derinkuyu --make-public --video-id <VIDEO_ID>
   ```

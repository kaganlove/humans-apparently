# Automated YouTube Publishing, Native `publishAt` Scheduling & OAuth2 Runbook — *Humans, Apparently*

> **PROJECT & CHANNEL ISOLATION RULE (CRITICAL)**
> - *Humans, Apparently* (`@HumansApparently`) uses the proven `ChaosEngine` publishing architecture in **100% isolated local state**:
>   - Database: `data/humans_apparently.db` (`publishing_schedules`)
>   - OAuth2 Token: `data/youtube_token.json` + `data/oauth_verifier.txt` (+ `.bak` backup)
>   - Windows Scheduled Task: `HumansApparently_DailyYouTubeQueueSync`
> - **NEVER** copy or reuse `ChaosEngine\data\chaos_engine.db` or `ChaosEngine\data\youtube_token.json` (which belongs to *Vector Crash* `@vectorcrashsims`, channel ID `UCrTBf1fGTLcK3pEQtM7Et1A`).
> - Reusing the Google Cloud Desktop OAuth `client_secret.json` **read-only** is safe and supported; `distribution/youtube_uploader.py` hard-verifies `channels().list(mine=True)` == **`Humans, Apparently`** and explicitly blocks `UCrTBf1fGTLcK3pEQtM7Et1A` (*Vector Crash*) and *Math Mishaps* before saving `data/youtube_token.json` or uploading any bytes.

---

## 1. Stage & Verify the Launch Queue (`EP001` + 3 Vertical Shorts)

1. Populate `renders/packages/{EP001,EP001_S01,EP001_S02,EP001_S03}_package.json` and `data/humans_apparently.db`:
   ```bash
   .venv/bin/python tools/schedule_ep001_launch.py
   ```
   - Queues **`EP001`** (*Why Humans Built an Entire City Underground*, V7.3 master) as `APPROVED_QUEUED_FOR_UPLOAD` with `initial_privacy_override="unlisted"`, Thumbnail Option A, English `.srt` captions, and playlist **`The Human Archive`**.
   - Stages **`EP001_S01..S03`** (3 vertical `1080×1920` Shorts) as `STAGED_AWAITING_OWNER_APPROVAL` (so Shorts never auto-publish until explicitly approved via `--approve-shorts`).
2. Verify all package manifests and MP4 files on disk:
   ```bash
   .venv/bin/python tools/publish_and_sync_queue.py --verify
   ```

---

## 2. Authenticate *Humans, Apparently* (`@HumansApparently`) — Two Easy Flows

### Flow A — Mobile Phone / Remote Chat Flow (Works From Anywhere)
1. Place `client_secret.json` in the repo root (or attach it in chat) and generate the PKCE URL (`http://localhost:8889/`):
   ```bash
   .venv/bin/python tools/publish_and_sync_queue.py --auth-url
   ```
2. Open the printed URL in **full Chrome** (not an in-app WebView) -> sign in -> **select the `Humans, Apparently` (`@HumansApparently`) Brand Account** -> tap **Continue / Allow**.
3. When Chrome lands on **"This site can't be reached"** (`localhost` refused to connect), tap the address bar, copy the **entire** `http://localhost:8889/?state=...&code=...` URL, and run:
   ```bash
   .venv/bin/python tools/publish_and_sync_queue.py --exchange-code "PASTE_FULL_LOCALHOST_8889_URL_HERE" --run-after-exchange
   ```
   This verifies the channel is **`Humans, Apparently`**, writes `data/youtube_token.json`, and immediately uploads **`EP001`** as **`unlisted`**!

### Flow B — Local Windows Workstation (`ChaosEngine` Companion Setup)
1. Pull the repo on Windows and run the isolated setup & Task Scheduler registration script:
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\register_windows_youtube_task.ps1
   ```
   - Automatically copies `C:\Users\Kagan Love\Documents\Projects\ChaosEngine\client_secret.json` **read-only** into `humans-apparently\client_secret.json` (never touching `ChaosEngine\data\*`).
   - Registers **`HumansApparently_DailyYouTubeQueueSync`** (`02:30AM`, `12:30PM`, `02:20PM`, `09:05PM`) completely separate from `VectorCrash_DailyYouTubeQueueSync`.
2. Run the dual-stack (`127.0.0.1:8889` + `[::1]:8889`) loopback authenticator & immediate uploader:
   ```powershell
   .venv\Scripts\python.exe tools\publish_and_sync_queue.py --auth-and-run
   ```

---

## 3. Promote `EP001` to Public, Schedule Shorts & Audit Live Status

1. **Inspect Unlisted `EP001` in YouTube Studio**:
   - Check `1080p24` HD playback, Thumbnail Option A, English captions, and add End-Screen elements (`05:11–05:23`) in YouTube Studio.
2. **Promote `EP001` from `unlisted` to `public`**:
   ```bash
   .venv/bin/python tools/publish_and_sync_queue.py --promote-public EP001
   ```
3. **Approve & Native-Schedule the 3 Vertical Shorts (`private` + `publishAt` ISO-8601 UTC)**:
   ```bash
   .venv/bin/python tools/schedule_ep001_launch.py --approve-shorts --shorts-start-utc 2026-12-09T17:00:00Z --execute-live
   ```
4. **Cross-Verify Local SQLite Queue Against Live YouTube API & Collect Analytics**:
   ```bash
   .venv/bin/python tools/verify_full_live_schedule.py
   .venv/bin/python analytics/youtube_channel_tracker.py
   ```

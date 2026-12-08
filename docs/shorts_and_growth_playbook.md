# Shorts Discovery & Long-Form Channel Growth Playbook — *Humans, Apparently*

**Primary Objective**: Drive qualified viewers, long-form watch hours, and high-retention subscribers toward full-length *Humans, Apparently* documentaries (`The Human Archive`) through entertaining, standalone miniature episodes—**never** optimizing blindly for raw Shorts views or clickbait churn.

---

## 1. Creative & Editorial Standards for *Humans, Apparently* Shorts

1. **Miniature Episodes, Not Trailers**:
   - Every Short (`20–45 seconds`, native `1080×1920 @ 24 fps`) delivers a complete, satisfying historical micro-story or dry comedic payoff while naturally sparking curiosity for the full documentary.
   - **Immediate `<2.0s` Curiosity Hook**: Speech begins within `0.12–0.20s` with a concrete human predicament, absurd architectural choice, or historical anomaly—zero archive folder intros, zero channel bumpers, zero throat-clearing.
2. **Native `1080×1920` Vertical Paper Archive Staging**:
   - Recompose environments specifically for `9:16` vertical viewing (e.g., surface village above / subterranean rock chambers below; stacked two-tier underground cutaways; centered portrait character stages)—**never** blindly center-crop the `16:9` master.
   - Restrained high-contrast Paper Archive captions (`y ≈ 1440`, clear of YouTube Shorts right-side action icons and bottom title/Related Video bar).
   - **Strict Anti-Slop Guardrails**: No static educational presentation slides, no generic stock footage, no frantic camera shake, no loud background music, and no meme sound effects.
3. **Historical Rigor & Reuse Efficiency**:
   - Every factual claim in a Short must map to `fact_check.json` and preserve spoken + written uncertainty qualifications (`~40–50 m` floors vs `~85 m` deepest well; `1963` chickens explicitly qualified as unverified folklore; `20,000` popular claim vs Davide Tanasi's `~2,000` room estimate).
   - Reuse the parent documentary's characters, SVG strata, subtle foley, and approved `E6` narration wherever possible, synthesizing only single-sentence `<2s` standalone opening hooks when needed to remove dangling pronouns (`~100` credits per hook, `\$0.00` additional software cost).

---

## 2. Experimental Publishing Cadence & Related Video Linking

### Initial Experimental Cadence (`2 Shorts / Day`)
- **Daily Windows (Central Time, `America/Chicago`)**:
  - **Slot A**: `12:00 PM Central` (`18:00 UTC` during CST / `17:00 UTC` during CDT)
  - **Slot B**: `7:00 PM Central` (`01:00 UTC` next UTC day during CST / `00:00 UTC` during CDT)
- *Treat `12:00 PM` and `7:00 PM Central` strictly as initial experimental hypotheses to evaluate across `24h`, `72h`, and `7d` cohorts—not permanently proven optimal times.*
- **Channel Isolation Verification**: Before every upload, `YouTubeUploader.verify_channel()` verifies `channels().list(mine=True)` == **`UCuqaAujB-Rg-5e9X5BhfEGQ`** (`Humans, Apparently`).

### Mandatory YouTube Studio "Related Video" Linking Procedure
> **API Limitation Flag**: Google's public YouTube Data API v3 (`videos.insert` / `videos.update`) **does not expose** the Shorts `relatedVideo` field. Every Short in `publishing_schedules` and the QA Portal Dashboard is automatically flagged `ACTION_REQUIRED_IN_YOUTUBE_STUDIO_AFTER_UPLOAD`.

**Exact 4-Click Manual Linking Steps (Takes ~15 Seconds per Batch in YouTube Studio)**:
1. Open **YouTube Studio** (`https://studio.youtube.com`) signed into **`Humans, Apparently`** (`@humansapparentlyarchive`).
2. Click **Content** → **Shorts** tab → click the uploaded/scheduled Short to open **Video details**.
3. In the right-hand panel, scroll to **Related video** and click the **pencil (`Edit`)** icon.
4. Select **`Why Humans Built an Entire City Underground`** (`5J8mSKvTwhs`) and click **Save**.
*(On the **YouTube Studio Mobile App**: tap **Content** → **Shorts** → tap `⋮` next to the Short → **Edit** → **Related video** → select the full documentary → **Save**.)*

---

## 3. Growth & Attribution Analytics (`24h`, `72h`, `7d` Checkpoints)

Run `analytics/youtube_channel_tracker.py` (and `--import-studio-csv <Table data.csv>` for Studio-only Reach columns):

| Format | Tracked Metrics | Primary Success Signal |
| :--- | :--- | :--- |
| **Shorts** | Views & Engaged views · Shown in feed · Stayed to watch % vs Swiped away % · Avg view duration (`s`) · Avg percentage viewed (`%`) · Subscriber conversion | `Stayed to watch >= 65%`, `Avg % viewed >= 85%`, and measurable click-through into the linked Long-Form documentary |
| **Long-Form** | Impressions · Impression CTR (`%`) · Avg view duration · First 30-second retention (`%`) · Traffic sources · Watch hours · Subscriber conversion · **Traffic attributable to Shorts** | Sustained `First 30s retention >= 65%`, growing `Shorts -> Long-form` bridge watch hours, and net subscribers per 1,000 views |

- **Reporting Cadence**: Evaluate performance at **`24 hours`**, **`72 hours`**, and **`7 days`** post-publish as YouTube Analytics data matures.
- **Strict Anti-Churn Rule**: **Never delete or reupload underperforming Shorts or documentaries simply because initial views are low.** Early discovery Channels often experience delayed algorithmic indexing; preserve the archive catalog intact and apply lessons forward to subsequent hooks and topics.

---

## 4. Sustainable Weekly Production Cadence (`2 Full Documentaries + 10–14 Shorts / Week`)

| Weekly Cycle | Documentary Track (`1920×1080p24`) | Discovery Shorts Track (`1080×1920p24`, `5–7 Shorts / Episode`) |
| :--- | :--- | :--- |
| **Doc A (Mon–Tue)** | Research, `fact_check.json`, entertainment-first script, `E6` synthesis + pacing, Paper Archive render, Unlisted QA -> **Tue Publish** | Extract `5–7` standalone micro-stories during scripting; synthesize `<2s` hooks alongside main `E6` session; render vertical batch -> **Wed–Fri (`12 PM` & `7 PM Central`)** |
| **Doc B (Thu–Fri)** | Research, `fact_check.json`, entertainment-first script, `E6` synthesis + pacing, Paper Archive render, Unlisted QA -> **Fri/Sat Publish** | Extract `5–7` standalone micro-stories; render vertical batch reusing Doc B plates & `E6` audio -> **Sat–Tue (`12 PM` & `7 PM Central`)** |

### Curated High-Appeal Episode Backlog (Extraordinary Human Behavior, Engineering, Mysteries & Absurd Decisions)
1. **Archive Entry 002 — The Great Emu War of 1932**: How Australia deployed Royal Artillery machine-gunners against 20,000 flightless birds—and lost on logistics.
2. **Archive Entry 003 — Kowloon Walled City**: How an accidental diplomatic loophole produced Earth's densest ungoverned vertical metropolis (dentists, noodle factories, and mailmen who memorized 33,000 rooftop ladders).
3. **Archive Entry 004 — The 1904 Olympic Marathon**: Possibly the most chaotic sporting event ever organized (rat poison, dusty roads, stolen peaches, and a hitchhiking "winner").
4. **Archive Entry 005 — The London Beer Flood of 1814**: When a three-story wooden porter vat ruptured in St Giles, turning industrial brewing ambition into a 15-foot tidal wave.
5. **Archive Entry 006 — Venice's Upside-Down Forest**: Why humans built a marble maritime superpower on millions of underwater wooden tree trunks driven into mud—and why the wood petrified instead of rotting.
6. **Archive Entry 007 — The Dancing Plague of 1518**: When hundreds of citizens in Strasbourg danced uncontrollably for weeks—and the city council's disastrous first solution was hiring professional musicians and building them a stage.
7. **Archive Entry 008 — Operation Acoustic Kitty & Cold War Espionage Gadgetry**: The declassified history of extraordinarily expensive, deeply overengineered intelligence ideas vetoed by ordinary animal behavior.
8. **Archive Entry 009 — How Chicago Literally Jacked Up an Entire City With Screwjacks**: Raising brick hotels—with guests still eating dinner inside—out of Lake Michigan mud to install America's first modern sewer system.

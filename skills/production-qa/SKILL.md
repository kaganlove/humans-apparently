---
name: production-qa
description: Calibrated technical + artistic QA auditing, normalized efficiency reporting, and GitHub Pages QA portal publishing for Humans, Apparently episodes.
---

# Production QA & Portal Publishing Skill (`Humans, Apparently`)

Use this skill for Stages F, G, and H after episode and Shorts rendering complete.

## 1. Weighted Calibrated QA Rubric (`>= 85/100`, `0` Critical Defects)

Score honestly across:
- Entertainment & storytelling: `30%`
- Narrator performance (`E6` pacing & inflection): `20%`
- Visual storytelling & comedy (shot variety, readable mobile faces, deliberate punchline payoffs): `20%`
- Historical accuracy & safeguards: `15%`
- Artistic & technical quality (`1920x1080@24`, `-16 LUFS`, `< -1 dBTP`, 0 black/torn frames, aligned subtitles): `10%`
- Production efficiency (cache reuse, asset reuse, normalized metrics): `5%`

**Rule**: Never assign an inflated artistic score based solely on automated technical checks. Inspect rendered frames/contact sheet visually and fix local defects selectively without rerendering unaffected segments.

## 2. Efficiency Retrospective & Metrics (`metrics/`)

- Update `efficiency_report.json`, `production_metrics.json`, `metrics/production_history.json`, and `metrics/efficiency_history.json`.
- Separate **measured** metrics, **estimated** projections, **unavailable** internal token counters, and **subjective** artistic scores.
- Normalize effort by finished documentary minutes, Shorts count, and new asset packs.

## 3. Standalone QA Portal (`scripts/publish_qa_portal.py`)

- Write a revision-specific review page (`review_portal/ep003.html`), preserve all prior episode pages, and update `review_portal/index.html` + stable endpoints (`latest.jpg`, `storyboard.jpg`, `contact_sheet.jpg`, `timeline.json`, `manifest.json`, `qa-report.json`, `health.txt`).
- Keep `review_portal/` total size `< 760 MB` (prune only unreferenced orphan blobs) and run `scripts/publish_qa_portal.py --push` (enforces secret regex scan). Never publish publicly to YouTube without explicit owner approval.

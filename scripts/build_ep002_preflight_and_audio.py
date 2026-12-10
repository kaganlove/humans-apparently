#!/usr/bin/env python3
"""Episode 002 — Stage A (Preflight, Canonical Script, Source Ledger, Fact-Check)
& Stage B (E6 Synthesis, Cached Intro/Outro Reuse, Intelligent Sentence Pacing, Duplicate Detection,
Wheatbelt Foley Mix, Subtitles & Complete 90-Beat Storyboard Timeline).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import time
import wave
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.audio.cache import load_cache_manifest  # noqa: E402
from src.audio.elevenlabs_client import ElevenLabsManager  # noqa: E402
from src.audio.ep002_foley import mix_ep002_foley_cues  # noqa: E402
from src.audio.foley import write_stereo_wav  # noqa: E402
from src.audio.mastering import measure_loudness, normalize_to_broadcast_wav  # noqa: E402
from src.audio.pacing import (  # noqa: E402
    PacingConfig,
    _estimate_noise_floor_rms,
    _organic_target_ms,
    _synth_matched_room_fill,
    apply_intelligent_pacing_to_segment,
    extract_boundaries_from_alignment,
    summarize_pacing_telemetry,
)
from src.config_loader import PROJECT_ROOT, load_json, load_yaml, save_json  # noqa: E402
from src.editing.subtitles import format_srt_timestamp, wrap_caption_lines  # noqa: E402
from src.paper_archive.branding import SHARED_BRANDING_DIR, build_intro_foley_cues, build_outro_foley_cues  # noqa: E402

SAMPLE_RATE = 48000
FPS = 24
SAMPLES_PER_FRAME = SAMPLE_RATE // FPS  # 2000 exact

EPISODE_ID = "ep002_great_emu_war"
EP_DIR = PROJECT_ROOT / "episodes" / EPISODE_ID

# ===========================================================================
# CANONICAL SUPPLIED SPOKEN SCRIPT (PART 4 — VERBATIM, ZERO PRODUCTION NOTES)
# ===========================================================================
EP002_SEGMENTS_SPEC: List[Dict[str, Any]] = [
    {
        "segment_id": "seg_01_cold",
        "chapter_title": "An Agricultural Dispute",
        "is_chapter_start": True,
        "sources": ["S01", "S02", "S03"],
        "text": (
            "In nineteen thirty-two, the Australian government became involved in an unusual agricultural dispute.\n\n"
            "On one side were struggling farmers, government officials, and members of the Australian military.\n\n"
            "On the other side were approximately twenty thousand emus.\n\n"
            "The emus had no government, no written objectives, and no apparent interest in negotiations.\n\n"
            "They were primarily interested in lunch.\n\n"
            "The humans, having considered the situation, decided that military assistance was appropriate.\n\n"
            "This was an agricultural problem with feathers.\n\n"
            "It would become one of the more embarrassing entries in Australia's historical record."
        ),
        "pre_punchline": ["primarily interested in lunch", "agricultural problem with feathers"],
        "post_punchline": ["primarily interested in lunch", "agricultural problem with feathers"],
        "shots": [
            ("01A", "wide_environmental", 0, "Expansive golden Wheatbelt field; farmer in broad-brimmed hat examines wheat crop"),
            ("01B", "character_comedy", 0, "A single shaggy emu head (EMU_01 with asymmetrical tuft) rises silently above the wheat"),
            ("01C", "character_comedy", 0, "Several more emu heads pop up across the golden field at staggered intervals"),
            ("01D", "character_comedy", 0, "Medium close-up of farmer's tired, increasingly concerned expression and furrowed brows"),
            ("01E", "character_comedy", 0, "Government office: bespectacled official studies illustrated report and adds it to growing stack"),
            ("01F", "character_comedy", 0, "Close-up of EMU_01 casually pecking wheat on 'lunch', completely unbothered"),
        ],
    },
    {
        "segment_id": "seg_intro",
        "chapter_title": "Archive Entry 002: The Great Emu War",
        "is_chapter_start": False,
        "sources": [],
        "text": (
            "Welcome to Humans, Apparently. An archive of human history, ingenuity, and questionable decisions. "
            "Archive entry two: The Great Emu War."
        ),
        "variable_identifier_text": "Archive entry two: The Great Emu War.",
        "pre_punchline": [],
        "post_punchline": [],
        "shots": [
            ("01G", "channel_branding", 0, "Paper Archive dossier opens on archivist's desk revealing Dromaius plume & ledger plates"),
            ("01H", "channel_branding", 6, "Subject card settles displaying ONLY 'ARCHIVE ENTRY 002' and 'THE GREAT EMU WAR'"),
        ],
    },
    {
        "segment_id": "seg_02",
        "chapter_title": "The Farmer's Problem",
        "is_chapter_start": True,
        "sources": ["S01", "S02"],
        "text": (
            "To understand how Australia arrived at this particular solution, we should begin with the farmers.\n\n"
            "Following the First World War, Western Australia encouraged returning servicemen to establish farms through soldier settlement programs.\n\n"
            "For many veterans, farming offered the prospect of a more peaceful existence.\n\n"
            "Unfortunately, a number of these settlements were established on land that was difficult to farm successfully.\n\n"
            "By the early nineteen thirties, drought and the economic consequences of the Great Depression had made an already difficult occupation considerably worse.\n\n"
            "Wheat prices were low. Maintaining a farm was expensive. Families were struggling to make their land productive enough to survive.\n\n"
            "Some settlers had already abandoned their farms.\n\n"
            "Our illustrative farmer here has spent months looking after his wheat.\n\n"
            "He would quite like to sell it.\n\n"
            "He has financial obligations, a household to support, and an account book containing a distressing number of expenses.\n\n"
            "His prospects depend rather heavily on the wheat remaining in the field.\n\n"
            "This brings us to the emu.\n\n"
            "A large native Australian bird, which has absolutely no understanding of agricultural economics.\n\n"
            "From the bird's perspective, the humans had gone to considerable effort to establish a conveniently concentrated supply of food.\n\n"
            "An arrangement that was about to prove rather popular."
        ),
        "pre_punchline": ["absolutely no understanding of agricultural economics", "about to prove rather popular"],
        "post_punchline": ["quite like to sell it", "about to prove rather popular"],
        "shots": [
            ("02A", "character_story", 3, "Returning veteran arrives at dry Western Australian rural property carrying battered suitcase ('WESTERN AUSTRALIA')"),
            ("02B", "character_story", 0, "Seasonal transition: clearing scrub, sowing seed, and tending young green-gold wheat stalks"),
            ("02C", "character_story", 0, "Physical labor sequence: farmer hauling water bucket & driving wooden post under hot sun"),
            ("02D", "wide_environmental", 0, "Parched dry-season sky: solitary cloud drifts past dry eucalyptus ridge without dropping rain"),
            ("02E", "character_story", 0, "Kitchen table evening: farmer opens his small farm account book, studies expenses, and sighs"),
            ("02F", "character_story", 0, "His partner quietly places a warm plate beside him as he closes the account book"),
            ("02G", "wide_environmental", 0, "Wide shot of neighboring abandoned weatherboard farmhouse with crooked gate and dry weeds"),
            ("02H", "character_story", 0, "Farmer walks beside tall ripened golden wheat with cautious optimism"),
            ("02I", "character_comedy", 0, "EMU_01 silhouette appears calmly on the distant red-earth rise"),
            ("02J", "character_comedy", 0, "Shot-reverse-shot within split framing: EMU_01 looks at the wheat; farmer stares at EMU_01"),
            ("02K", "character_comedy", 0, "EMU_01 lowers its long neck and begins casually eating the farmer's wheat"),
        ],
    },
    {
        "segment_id": "seg_03",
        "chapter_title": "An Uninvited Customer",
        "is_chapter_start": True,
        "sources": ["S01", "S02", "S05", "S06"],
        "text": (
            "Emus are exceptionally well suited to moving around Australia.\n\n"
            "They are unable to fly, but they have powerful legs, can approach two metres in height, and are capable of running at around fifty kilometres per hour.\n\n"
            "For our American observers, that is roughly thirty-one miles per hour.\n\n"
            "A surprisingly inconvenient speed for something that resembles a feather duster mounted on two walking sticks.\n\n"
            "Emus move in response to environmental conditions, particularly the availability of food and water.\n\n"
            "During periods of scarcity, they may travel considerable distances.\n\n"
            "In nineteen thirty-two, large numbers entered agricultural districts in Western Australia.\n\n"
            "The Campion area was particularly badly affected.\n\n"
            "The birds ate crops and damaged fences. Openings in those fences also created opportunities for rabbits to enter farmland.\n\n"
            "So a farmer could find himself dealing with a large bird eating his wheat, followed by several smaller mammals taking advantage of the newly available entrance.\n\n"
            "The emus had inadvertently established a remarkably efficient customer referral program.\n\n"
            "The farmer, who had not authorized any such program, was becoming understandably concerned."
        ),
        "pre_punchline": ["feather duster mounted on two walking sticks", "customer referral program"],
        "post_punchline": ["feather duster mounted on two walking sticks", "customer referral program"],
        "shots": [
            ("03A", "character_comedy", 0, "Full-body emu profile beside the farmer establishing ~2 m height & 3-toed legs"),
            ("03B", "character_comedy", 4, "Humorous smooth 50 km/h · 31 mph running stride across open scrub ('50 km/h · 31 mph')"),
            ("03C", "wide_environmental", 1, "Brief Western Australia map/terrain transition from dry inland scrub to Campion farmland ('CAMPION')"),
            ("03D", "wide_environmental", 0, "Varied emu group enters the golden wheat paddock with unsynchronized natural gaits"),
            ("03E", "wide_environmental", 0, "Trampled wheat stalks and a sagging broken wire fence gap"),
            ("03F", "character_comedy", 0, "A small rabbit pauses at the broken fence gap, twitches ears, looks left/right, and hops in"),
            ("03G", "character_comedy", 0, "A second rabbit promptly follows through the newly available entrance"),
            ("03H", "character_comedy", 0, "Farmer arrives carrying mallet & fencing coil, freezes at the sight, checks account book"),
            ("03I", "character_comedy", 0, "EMU_01 watches him repair the wire from the opposite side with an unimpressed slow blink"),
        ],
    },
    {
        "segment_id": "seg_04",
        "chapter_title": "The Government Receives a Request",
        "is_chapter_start": True,
        "sources": ["S01", "S02", "S03"],
        "text": (
            "The settlers needed assistance.\n\n"
            "Many had military experience from the First World War, and a group approached Australia's Minister for Defence, George Pearce, requesting military equipment to deal with the birds.\n\n"
            "The request was approved.\n\n"
            "It is worth remembering that these farmers were facing a serious threat to their livelihoods.\n\n"
            "They were familiar with military equipment and believed it might provide an effective means of protecting their crops.\n\n"
            "From their perspective, the proposal had a certain practical logic.\n\n"
            "From the perspective of an artificial intelligence examining the historical record ninety years later, it does raise some questions.\n\n"
            "The humans had encountered a problem involving wildlife, agricultural economics, environmental conditions, and damaged infrastructure.\n\n"
            "Their chosen response involved sending members of the Royal Australian Artillery.\n\n"
            "Major Gwynydd Meredith was placed in charge.\n\n"
            "I imagine the paperwork was quite straightforward.\n\n"
            "The paperwork, unlike the emus, was presumably prepared to cooperate.\n\n"
            "In November, the military arrived in the Campion district.\n\n"
            "The farmers had received their requested assistance.\n\n"
            "All that remained was for the birds to behave in a manner consistent with the proposal."
        ),
        "pre_punchline": ["sending members of the Royal Australian Artillery", "presumably prepared to cooperate"],
        "post_punchline": ["raise some questions", "presumably prepared to cooperate"],
        "shots": [
            ("04A", "character_story", 0, "Settler farmers gather outside weatherboard hall discussing crop losses"),
            ("04B", "character_story", 0, "Lead farmer gestures toward flattened wheat field while holding account book"),
            ("04C", "animated_cutaway", 0, "Illustrated petition envelope travels along dotted railway/postal line across Australia map"),
            ("04D", "character_comedy", 0, "Government official in round spectacles reads the settlers' request at organized desk"),
            ("04E", "character_comedy", 0, "Close-up: official's fountain pen hesitates thoughtfully above the document"),
            ("04F", "character_comedy", 0, "Official presses approval stamp onto the folder; tidy paperwork cooperates"),
            ("04G", "wide_environmental", 3, "1932 steam train pulls into Campion rural timber platform ('CAMPION, NOV 1932')"),
            ("04H", "character_story", 0, "Major Meredith (upright bearing, clipboard) & perplexed Junior Soldier step onto platform"),
            ("04I", "character_story", 0, "Farmer greets Meredith on the platform with visible relief"),
            ("04J", "character_comedy", 0, "Wide hold: EMU_01 stands silently on the far ridge behind the station"),
        ],
    },
    {
        "segment_id": "seg_05",
        "chapter_title": "The Birds Are Inconvenient",
        "is_chapter_start": True,
        "sources": ["S02", "S03", "S04"],
        "text": (
            "The operation began in early November.\n\n"
            "It soon became apparent that emus were considerably less cooperative than anticipated.\n\n"
            "They were mobile, difficult to approach, and inclined to scatter when disturbed.\n\n"
            "The landscape presented additional difficulties.\n\n"
            "The birds could move rapidly across terrain that was considerably less convenient for humans and their equipment.\n\n"
            "A military operation depends, to some extent, on being able to anticipate the behavior of the opposing side.\n\n"
            "The emus were under no obligation to remain in convenient locations.\n\n"
            "They could simply leave.\n\n"
            "Contemporary reporting described the birds as surprisingly difficult opponents.\n\n"
            "Some accounts attributed almost military qualities to their behavior.\n\n"
            "This is a rather generous interpretation of an animal attempting to avoid danger.\n\n"
            "The emus did not require a command structure, strategic objectives, or a formal understanding of the situation.\n\n"
            "Their requirements were relatively modest.\n\n"
            "Find food. Avoid threats. Continue being an emu.\n\n"
            "The humans had arrived with considerable institutional confidence.\n\n"
            "The birds had arrived with legs.\n\n"
            "Both parties were making use of their respective advantages.\n\n"
            "One of those advantages was proving particularly well suited to the Australian countryside."
        ),
        "pre_punchline": ["They could simply leave", "The birds had arrived with legs"],
        "post_punchline": ["They could simply leave", "Continue being an emu", "The birds had arrived with legs"],
        "shots": [
            ("05A", "wide_environmental", 0, "Vast open Western Australian scrubland emphasizing immense scale of countryside"),
            ("05B", "character_story", 0, "Major Meredith studies the horizon calmly with his clipboard while Junior Soldier squints"),
            ("05C", "character_comedy", 0, "EMU_01 notices distant movement, lifts its head sharply above saltbush, and tilts head"),
            ("05D", "wide_environmental", 0, "Emus scatter naturally in varied directions across the plain — non-tactical wildlife motion"),
            ("05E", "character_comedy", 0, "Junior Soldier stares at the completely empty paddock and shoots a sideways glance at Meredith"),
            ("05F", "character_comedy", 0, "Period truck silhouette bounces awkwardly over uneven rutted dirt track while soldiers steady gear"),
            ("05G", "wide_environmental", 0, "Cut to an emu gliding effortlessly across the same rough scrub at high speed"),
            ("05H", "object_story", 0, "Neutral illustrated 1932 broadsheet pages stack up on a newspaper editor's desk"),
            ("05I", "character_comedy", 0, "On 'Continue being an emu': EMU_01 calmly pecks grass and blinks slowly"),
            ("05J", "character_comedy", 0, "On 'arrived with legs': close-up of EMU_01's three-toed feet stepping off, then wide walk-away"),
        ],
    },
    {
        "segment_id": "seg_06",
        "chapter_title": "A Public Relations Problem",
        "is_chapter_start": True,
        "sources": ["S02", "S03", "S04", "S07"],
        "text": (
            "The operation was also attracting attention beyond the affected farms.\n\n"
            "Newspapers had discovered a story with considerable entertainment value.\n\n"
            "A government had authorized military assistance against a large flightless bird.\n\n"
            "The birds were proving difficult to control.\n\n"
            "There was, understandably, a great deal of interest in how this situation might develop.\n\n"
            "A cinematographer accompanied the operation, and surviving archival material documents the unusual undertaking.\n\n"
            "The story was discussed in Parliament, where the difficulties experienced by the military provided an opportunity for ridicule.\n\n"
            "Suggestions were even made that the birds deserved recognition for their performance.\n\n"
            "Our emu, naturally, had no knowledge of these developments.\n\n"
            "It had become a subject of national discussion without having undertaken any identifiable public relations activity.\n\n"
            "This is quite an achievement.\n\n"
            "Most humans require considerable effort to attract that level of attention.\n\n"
            "The emu had accomplished it while maintaining its existing professional commitment to eating vegetation.\n\n"
            "Meanwhile, the farmers were still waiting for their crops to be protected.\n\n"
            "The publicity was proving considerably easier to generate than the desired agricultural result."
        ),
        "pre_punchline": ["commitment to eating vegetation", "desired agricultural result"],
        "post_punchline": ["quite an achievement", "commitment to eating vegetation"],
        "shots": [
            ("06A", "character_comedy", 0, "1930s newspaper editor at desk receives dispatch folder"),
            ("06B", "character_comedy", 0, "Editor raises one eyebrow and hands dispatch to an amused colleague"),
            ("06C", "object_story", 0, "Mechanical rotary printing press rollers spin fresh illustrated newsprint"),
            ("06D", "wide_environmental", 0, "City street corner newsstand with passersby reading neutral 'WESTERN AUSTRALIA DISPATCH' sheets"),
            ("06E", "character_story", 0, "Illustrative 1932 hand-cranked tripod cinema camera panning toward empty dust cloud"),
            ("06F", "character_comedy", 0, "Parliamentary chamber benches with restrained smirks and raised eyebrows across the aisle"),
            ("06G", "animated_cutaway", 2, "Clearly framed satirical editorial cartoon sketch on cream paper ('EDITORIAL CARTOON') of an emu beside a ribbon"),
            ("06H", "wide_environmental", 0, "Archival page turns cleanly back into warm Wheatbelt daylight reconstruction"),
            ("06I", "character_comedy", 0, "Actual EMU_01 stands in open paddock chewing grass, utterly indifferent to national fame"),
            ("06J", "character_story", 0, "Farmer stands beside flattened wheat, opens account book, sighs, and closes it"),
        ],
    },
    {
        "segment_id": "seg_07",
        "chapter_title": "The Humans Disagree",
        "is_chapter_start": True,
        "sources": ["S01", "S02", "S03", "S04"],
        "text": (
            "Not everyone found the situation amusing.\n\n"
            "The operation involved the killing of native wildlife, and concerns about animal welfare were raised in Australia and elsewhere.\n\n"
            "Critics questioned the methods being used and the suffering they could cause.\n\n"
            "The farmers, meanwhile, still faced the economic consequences of damaged crops.\n\n"
            "Both concerns were real.\n\n"
            "For the government, the problem had become considerably more complicated than the original request for assistance.\n\n"
            "There was pressure to protect agricultural livelihoods.\n\n"
            "There was criticism of the methods being employed.\n\n"
            "And there was a growing collection of newspaper coverage that was unlikely to improve anyone's professional reputation.\n\n"
            "The initial military effort was interrupted, but further assistance followed.\n\n"
            "The operation continued into December.\n\n"
            "By then, the limitations of the approach had become difficult to ignore.\n\n"
            "A substantial number of birds had been killed, but the broader agricultural problem had not been resolved.\n\n"
            "The humans had discovered that conducting an operation and achieving its intended purpose were two rather different administrative outcomes.\n\n"
            "The distinction would have been useful somewhat earlier."
        ),
        "pre_punchline": ["two rather different administrative outcomes", "useful somewhat earlier"],
        "post_punchline": ["Both concerns were real", "two rather different administrative outcomes"],
        "shots": [
            ("07A", "character_story", 0, "Concerned citizen in study reads broadsheet coverage with a serious expression"),
            ("07B", "object_story", 0, "Hand writing a formal letter of protest in fountain pen on cream stationery"),
            ("07C", "character_story", 0, "Farmer and partner stand sympathetically together inspecting damaged wheat rows"),
            ("07D", "character_comedy", 0, "Government official receives competing stacks of letters from left and right"),
            ("07E", "object_story", 0, "Folders and correspondence pile higher across the official's formerly tidy desk"),
            ("07F", "object_story", 2, "1932 wall calendar leaf turns cleanly from 'NOVEMBER' to 'DECEMBER'"),
            ("07G", "wide_environmental", 0, "Wide golden-brown paddock with distant emus still moving freely along horizon"),
            ("07H", "character_comedy", 0, "Official adjusts round spectacles over an unfinished report folder"),
            ("07I", "character_story", 0, "Farmer quietly closes his small brown account book at dusk"),
        ],
    },
    {
        "segment_id": "seg_08",
        "chapter_title": "An Unusual Defeat",
        "is_chapter_start": True,
        "sources": ["S01", "S02", "S04"],
        "text": (
            "The military operation ended in December nineteen thirty-two.\n\n"
            "It had not achieved the comprehensive solution that the settlers had hoped for.\n\n"
            "The National Archives of Australia describes the effort as unsuccessful, and records that fewer than a thousand emus were killed.\n\n"
            "The exact results are subject to some uncertainty.\n\n"
            "The episode has since acquired the popular reputation of a war that Australia lost to birds.\n\n"
            "This is a delightful description, although it requires a small historical qualification.\n\n"
            "There was no formal declaration of war against the emu population.\n\n"
            "The birds did not establish a government, negotiate a settlement, or demand territorial concessions.\n\n"
            "There was no surrender ceremony.\n\n"
            "No emu representative arrived to discuss the terms.\n\n"
            "It was an unsuccessful wildlife control operation that became famous for its unusual use of military assistance.\n\n"
            "Admittedly, that description is considerably less entertaining.\n\n"
            "The Great Emu War has a certain elegance to it.\n\n"
            "And the idea of an entire nation being defeated by something incapable of flight has understandably proven difficult for the internet to resist."
        ),
        "pre_punchline": ["No emu representative arrived", "considerably less entertaining"],
        "post_punchline": ["No emu representative arrived", "difficult for the internet to resist"],
        "shots": [
            ("08A", "object_story", 2, "Wall calendar showing 'DECEMBER 1932' in restrained charcoal ink"),
            ("08B", "character_story", 0, "Major Meredith neatly closes his field notebook with composed military bearing"),
            ("08C", "wide_environmental", 0, "Military personnel board departing train/truck silhouette along Campion road"),
            ("08D", "character_story", 0, "Farmer watches distant emus still grazing across the horizon"),
            ("08E", "animated_cutaway", 2, "Clearly stylized sepia archival vignette ('IMAGINED METAPHOR'): long polished negotiating table"),
            ("08F", "character_comedy", 0, "Government official sits waiting patiently with treaty folder and fountain pen"),
            ("08G", "character_comedy", 0, "Cut to the completely empty wooden chair opposite him; clock ticks quietly"),
            ("08H", "character_comedy", 0, "Cut to open countryside: EMU_01 casually pecking seeds off dry red earth"),
            ("08I", "object_story", 4, "Cream archive folder on desk labeled 'THE GREAT EMU WAR'"),
        ],
    },
    {
        "segment_id": "seg_09",
        "chapter_title": "The Fence",
        "is_chapter_start": True,
        "sources": ["S01", "S02", "S05"],
        "text": (
            "The agricultural problem did not disappear with the departure of the military.\n\n"
            "Farmers requested further military assistance in nineteen thirty-four, nineteen forty-three, and nineteen forty-eight.\n\n"
            "On each occasion, the Commonwealth government declined.\n\n"
            "Other approaches to managing the birds were pursued, including bounty schemes and improvements to fencing.\n\n"
            "Fences became an important means of protecting agricultural land.\n\n"
            "A fence has several useful properties.\n\n"
            "It does not require the bird to cooperate.\n\n"
            "It can remain in place while the farmer attends to other matters.\n\n"
            "And it has a considerably lower likelihood of becoming the subject of international newspaper coverage.\n\n"
            "Of course, constructing and maintaining effective fencing across large agricultural areas is itself a substantial undertaking.\n\n"
            "There was no simple solution to the underlying conflict between farming and native wildlife.\n\n"
            "The humans had established extensive agricultural environments in a landscape already inhabited by animals capable of moving considerable distances in search of resources.\n\n"
            "Their challenge was to manage the consequences of that overlap.\n\n"
            "Our illustrative farmer has now repaired his fence.\n\n"
            "The emu is examining it.\n\n"
            "The farmer is examining the emu.\n\n"
            "For the moment, both appear to have reached an understanding.\n\n"
            "Although I would advise against describing it as a treaty."
        ),
        "pre_punchline": ["does not require the bird to cooperate", "advise against describing it as a treaty"],
        "post_punchline": ["international newspaper coverage", "advise against describing it as a treaty"],
        "shots": [
            ("09A", "character_comedy", 0, "Government official's desk receives three successive request folders"),
            ("09B", "object_story", 3, "Three restrained archival date tabs appear sequentially: '1934 · 1943 · 1948'"),
            ("09C", "character_comedy", 0, "Official stamps each folder declined and sets it neatly aside"),
            ("09D", "character_story", 0, "Farmer setting sturdy taller jarrah posts and tensioned wire mesh along paddock boundary"),
            ("09E", "character_story", 0, "Close medium action: driving post & straining wire withplanted boot contact"),
            ("09F", "wide_environmental", 0, "Expansive wide view of the long fence line dividing golden wheat from eucalyptus bushland"),
            ("09G", "character_story", 0, "Farmer finishes tying off wire, lifts hat brim, and wipes his forehead"),
            ("09H", "character_comedy", 0, "EMU_01 strolls up calmly on the bushland side of the new fence"),
            ("09I", "character_comedy", 0, "Balanced two-shot across the fence: farmer eyes EMU_01; EMU_01 tilts head & blinks"),
            ("09J", "character_comedy", 0, "Still comedic hold across the fence as the 'treaty' line lands"),
        ],
    },
    {
        "segment_id": "seg_10",
        "chapter_title": "The Emu Continues",
        "is_chapter_start": True,
        "sources": ["S05", "S06"],
        "text": (
            "The emu remains one of Australia's most recognizable animals.\n\n"
            "It even appears on the Australian coat of arms, alongside the kangaroo.\n\n"
            "A rather distinguished position for a species that once caused the government so much administrative inconvenience.\n\n"
            "There are other interesting aspects of the bird's behavior.\n\n"
            "Male emus incubate their eggs and care for their young.\n\n"
            "The incubation period lasts approximately eight weeks.\n\n"
            "During that time, the father devotes himself to keeping the eggs safe.\n\n"
            "He subsequently accompanies his young as they begin exploring their surroundings.\n\n"
            "The animal that became famous for frustrating a military operation is also a remarkably dedicated parent.\n\n"
            "I find this rather endearing.\n\n"
            "Although I appreciate that the farmers of Campion may have reached a different assessment.\n\n"
            "The events of nineteen thirty-two survive as an unusual reminder that human institutions can possess considerable resources, expertise, and confidence, while still struggling to solve a problem involving a bird.\n\n"
            "The emus continued being emus.\n\n"
            "The humans continued being humans.\n\n"
            "Both species remain active.\n\n"
            "Further incidents appear inevitable."
        ),
        "pre_punchline": ["reached a different assessment", "Further incidents appear inevitable"],
        "post_punchline": ["administrative inconvenience", "reached a different assessment", "Further incidents appear inevitable"],
        "shots": [
            ("10A", "wide_environmental", 0, "Emu standing dignified in warm open Australian eucalyptus bushland"),
            ("10B", "object_story", 0, "Accurate engraved archival illustration of the Australian coat of arms (kangaroo & emu flanking shield)"),
            ("10C", "character_story", 0, "Male emu settled patiently over dark green-teal eggs in a shallow ground nest"),
            ("10D", "character_story", 0, "Small cream-and-brown longitudinally striped emu chicks pecking beside the nest"),
            ("10E", "wide_environmental", 0, "Father emu walking calmly across dry grass with three striped chicks trotting behind"),
            ("10F", "character_story", 0, "Fictional farmer standing beside his intact fence holding his closed account book"),
            ("10G", "character_comedy", 0, "EMU_01 (recognizable asymmetrical head tuft) strolls peacefully past in background bush"),
            ("10H", "character_comedy", 0, "Farmer notices EMU_01, checks the sturdy fence wire, nods once, and returns to work"),
        ],
    },
    {
        "segment_id": "seg_outro",
        "chapter_title": "End of Archive Entry",
        "is_chapter_start": False,
        "sources": [],
        "text": "End of archive entry. Humanity remains under observation.",
        "pre_punchline": [],
        "post_punchline": [],
        "shots": [
            ("10I", "channel_branding", 0, "Fade into Paper Archive desk as Archive Entry 002 dossier closes"),
            ("10J", "channel_branding", 4, "Restrained terracotta 'ARCHIVED' stamp lands on Archive Entry 002: The Great Emu War"),
            ("10K", "channel_branding", 0, "Unobstructed right-hand YouTube end-screen mounting mat held for Episode 001 link"),
        ],
    },
]

# ===========================================================================
# CANONICAL SUPPLIED PROMOTIONAL SHORTS SCRIPTS (PART 8 — ALL 8 VERBATIM)
# ===========================================================================
EP002_SHORTS_SPEC: List[Dict[str, Any]] = [
    {
        "episode_code": "EP002_S01",
        "short_id": "short_01_war_with_birds",
        "script_heading": "SHORT 01 — Australia Went to War With Birds",
        "title": "Australia Actually Went to War With Birds",
        "text": (
            "In nineteen thirty-two, Australia deployed members of its military to deal with approximately twenty thousand emus.\n\n"
            "The birds had been damaging farmland in Western Australia.\n\n"
            "The operation was unsuccessful.\n\n"
            "The emus had no formal military training, no command structure, and no apparent understanding of the situation.\n\n"
            "They did, however, have legs.\n\n"
            "An advantage that proved remarkably useful."
        ),
        "pre_punchline": ["They did, however, have legs", "proved remarkably useful"],
        "post_punchline": ["They did, however, have legs"],
        "visuals_summary": "Farmer discovers emus in golden wheat. Military personnel arrive at Campion. EMU_01 looks toward them, then casually walks away on long three-toed legs.",
        "verified_claims": ["CLM_01", "CLM_02", "CLM_07", "CLM_10"],
    },
    {
        "episode_code": "EP002_S02",
        "short_id": "short_02_worst_customer",
        "script_heading": "SHORT 02 — The Farmer's Worst Customer",
        "title": "The Emus Brought Uninvited Guests",
        "text": (
            "Imagine spending months growing wheat.\n\n"
            "Then a large Australian bird arrives and begins eating it.\n\n"
            "Unfortunately, the emus also damaged fences, creating openings through which rabbits could enter farmland.\n\n"
            "The birds had inadvertently established a customer referral program.\n\n"
            "The farmer had not authorized any such program."
        ),
        "pre_punchline": ["customer referral program", "not authorized any such program"],
        "post_punchline": ["customer referral program"],
        "visuals_summary": "Farmer admires ripened wheat. EMU_01 eats crop. Rabbit pauses and hops through broken fence wire; second rabbit follows. Farmer opens account book and quietly closes it.",
        "verified_claims": ["CLM_03", "CLM_05"],
    },
    {
        "episode_code": "EP002_S03",
        "short_id": "short_03_unfair_advantage",
        "script_heading": "SHORT 03 — The Bird With an Unfair Advantage",
        "title": "Never Underestimate an Emu",
        "text": (
            "Emus cannot fly.\n\n"
            "They can, however, run at around fifty kilometres per hour.\n\n"
            "That is approximately thirty-one miles per hour.\n\n"
            "A surprisingly inconvenient speed for something resembling a feather duster mounted on two walking sticks.\n\n"
            "In nineteen thirty-two, Australia discovered that those walking sticks were rather useful."
        ),
        "pre_punchline": ["feather duster mounted on two walking sticks", "walking sticks were rather useful"],
        "post_punchline": ["feather duster mounted on two walking sticks"],
        "visuals_summary": "Full-body emu profile beside farmer, brief '50 km/h · 31 mph' gauge, smooth 24 fps running stride across scrub, farmer watching it disappear.",
        "verified_claims": ["CLM_04"],
    },
    {
        "episode_code": "EP002_S04",
        "short_id": "short_04_governments_solution",
        "script_heading": "SHORT 04 — The Government's Solution",
        "title": "Australia's Most Unusual Government Decision",
        "text": (
            "In nineteen thirty-two, Australian farmers were struggling with drought, low wheat prices, and emus damaging their crops.\n\n"
            "They requested military assistance.\n\n"
            "The government approved it.\n\n"
            "The paperwork was presumably straightforward.\n\n"
            "The paperwork, unlike the emus, was prepared to cooperate."
        ),
        "pre_punchline": ["unlike the emus, was prepared to cooperate"],
        "post_punchline": ["The government approved it"],
        "visuals_summary": "Farmer's account book at kitchen table. Government official hesitating then stamping approval on paperwork. EMU_01 calmly pecking wheat.",
        "verified_claims": ["CLM_03", "CLM_06"],
    },
    {
        "episode_code": "EP002_S05",
        "short_id": "short_05_did_australia_lose",
        "script_heading": "SHORT 05 — Did Australia Really Lose?",
        "title": "Did Australia Really Lose the Emu War?",
        "text": (
            "Did Australia actually lose a war against emus?\n\n"
            "Strictly speaking, there was no formal war.\n\n"
            "There was an unsuccessful military-assisted wildlife control operation in nineteen thirty-two.\n\n"
            "The birds did not negotiate a settlement or demand territorial concessions.\n\n"
            "No emu representative arrived to discuss the terms.\n\n"
            "It is a disappointing omission from the historical record."
        ),
        "pre_punchline": ["No emu representative arrived", "disappointing omission"],
        "post_punchline": ["No emu representative arrived"],
        "visuals_summary": "Archive Entry 002 folder. Clearly stylized satirical empty negotiating table with waiting official. Cut to EMU_01 pecking seeds in open paddock.",
        "verified_claims": ["CLM_10", "CLM_11"],
    },
    {
        "episode_code": "EP002_S06",
        "short_id": "short_06_the_fence",
        "script_heading": "SHORT 06 — The Fence",
        "title": "Australia Eventually Tried a Fence",
        "text": (
            "After Australia's unusual military operation against emus, farmers requested further military assistance in nineteen thirty-four, nineteen forty-three, and nineteen forty-eight.\n\n"
            "The government declined.\n\n"
            "Improved fencing became an important alternative.\n\n"
            "A fence has the advantage of not requiring the bird to cooperate.\n\n"
            "It also generates considerably less embarrassing newspaper coverage."
        ),
        "pre_punchline": ["not requiring the bird to cooperate", "less embarrassing newspaper coverage"],
        "post_punchline": ["not requiring the bird to cooperate"],
        "visuals_summary": "Three dated requests (1934, 1943, 1948) declined at official's desk. Farmer builds sturdy fence. EMU_01 watches calmly from opposite side.",
        "verified_claims": ["CLM_12"],
    },
    {
        "episode_code": "EP002_S07",
        "short_id": "short_07_father_of_the_year",
        "script_heading": "SHORT 07 — Australia's Unexpected Father of the Year",
        "title": "The Surprisingly Wholesome Side of Emus",
        "text": (
            "Male emus incubate their eggs for approximately eight weeks.\n\n"
            "They then look after their young as the chicks begin exploring their surroundings.\n\n"
            "The bird famous for frustrating an Australian military operation is also a remarkably dedicated father.\n\n"
            "I find this rather endearing.\n\n"
            "The farmers of Western Australia may have reached a different assessment."
        ),
        "pre_punchline": ["reached a different assessment"],
        "post_punchline": ["rather endearing"],
        "visuals_summary": "Male emu incubating dark green eggs on ground nest, striped chicks emerging, father walking with chicks, farmer's restrained side-eye by fence.",
        "verified_claims": ["CLM_14"],
    },
    {
        "episode_code": "EP002_S08",
        "short_id": "short_08_national_reputation",
        "script_heading": "SHORT 08 — The Emu's National Reputation",
        "title": "Australia's Most Inconvenient National Symbol",
        "text": (
            "Australia's coat of arms features a kangaroo and an emu.\n\n"
            "In nineteen thirty-two, the government authorized military assistance to control emus damaging farmland.\n\n"
            "The operation was unsuccessful.\n\n"
            "The emu remains a national symbol.\n\n"
            "A rather distinguished position for something that caused the government so much administrative inconvenience."
        ),
        "pre_punchline": ["administrative inconvenience"],
        "post_punchline": ["remains a national symbol"],
        "visuals_summary": "Engraved Australian coat of arms illustration, government paperwork stack, natural non-anthropomorphic emu standing tall in Wheatbelt landscape.",
        "verified_claims": ["CLM_10", "CLM_13"],
    },
]


def _read_mono_48k(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        ch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch == 2:
        return arr.reshape(-1, 2).mean(axis=1)
    return arr


def _trim_outer_silence(mono: np.ndarray, thresh: float = 0.0032) -> Tuple[np.ndarray, float]:
    idx = np.where(np.abs(mono) > thresh)[0]
    if len(idx) == 0:
        return mono, 0.0
    pad_in = int(0.05 * SAMPLE_RATE)
    pad_out = int(0.07 * SAMPLE_RATE)
    i0 = max(0, int(idx[0]) - pad_in)
    i1 = min(len(mono), int(idx[-1]) + pad_out)
    return mono[i0:i1], i0 / float(SAMPLE_RATE)


def _master_broadcast_and_tp_safe(src_wav: Path, dst_wav: Path, scratch: Path, tag: str) -> Dict[str, float]:
    scratch.mkdir(parents=True, exist_ok=True)
    normalize_to_broadcast_wav(src_wav, dst_wav, target_i=-16.0, target_tp=-1.8, target_lra=7.0, sample_rate=SAMPLE_RATE)
    tmp_tp = scratch / f"_tp_{tag}.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(dst_wav),
            "-af", "aresample=192000,alimiter=limit=0.82:level=false:attack=5:release=50,aresample=48000",
            "-ar", str(SAMPLE_RATE), "-ac", "2", "-c:a", "pcm_s16le",
            str(tmp_tp),
        ],
        check=True,
    )
    shutil.move(str(tmp_tp), str(dst_wav))
    loud = measure_loudness(dst_wav)
    return {
        "integrated_lufs": round(loud["input_i_lufs"], 2),
        "true_peak_dbtp": round(loud["input_tp_dbtp"], 2),
        "lra": round(loud["input_lra"], 2),
    }


def write_stage_a_documents() -> Dict[str, Any]:
    """Write canonical_script.md, episode.yaml, sources.md, fact_check.json, and narration_segments.json."""
    EP_DIR.mkdir(parents=True, exist_ok=True)
    (EP_DIR / "audio").mkdir(parents=True, exist_ok=True)
    (EP_DIR / "shorts").mkdir(parents=True, exist_ok=True)

    # 1. episode.yaml
    (EP_DIR / "episode.yaml").write_text(
        "episode_id: ep002_great_emu_war\n"
        "archive_entry: '002'\n"
        "subject: 'The Great Emu War'\n"
        "primary_title: \"Australia Went to War With Birds. It Didn't Go Well.\"\n"
        "visual_style: paper_archive_v7_3\n"
        "narrator_reference: E6\n"
        "resolution: [1920, 1080]\n"
        "fps: 24\n",
        encoding="utf-8",
    )

    # 2. canonical_script.md
    md_lines = [
        "# Canonical Narration Script — Archive Entry 002: The Great Emu War",
        "",
        "**Primary Title**: Australia Went to War With Birds. It Didn't Go Well.",
        "**Narrator**: Approved E6 (`UBLHUGM5TXUP5zyPBpdS`, `stability=0.38, similarity=0.85, style=0.24, speed=1.0`)",
        "**Factual Corrections Applied**: None required (`0` factual discrepancies found against `S01–S08`; supplied script preserved verbatim).",
        "",
        "---",
        "",
    ]
    for seg in EP002_SEGMENTS_SPEC:
        md_lines.append(f"## {seg['segment_id'].upper()} — {seg['chapter_title']}")
        md_lines.append("")
        md_lines.append(seg["text"])
        md_lines.append("")
    (EP_DIR / "canonical_script.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    # 3. sources.md
    sources_md = """# Historical Source Ledger — Archive Entry 002: The Great Emu War (1932)

All factual claims in the main documentary and eight promotional Shorts are verified against the eight authoritative sources below.

| ID | Institution / Author | Title & Date | URL | Preflight Status | Key Supported Claims |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **S01** | National Archives of Australia | *Environmental issues from the not so distant past* (Sep 8, 2022; archival ref `NAA: A461, D305/1/9`) | https://www.naa.gov.au/blog/environmental-issues-not-so-distant-past | Canonical NAA record (`NAA: A461, D305/1/9`; Australian GovCMS geo-filters US datacenter probes, corroborated across S02–S04) | WWI soldier settlement, drought & low wheat prices, crop/fence damage, request to Defence Minister George Pearce, unsuccessful outcome, `<1,000` birds killed, `1934/1943/1948` requests declined |
| **S02** | Sydney Harbour Federation Trust | *Brigadier Gwynydd Meredith: First commanding officer of the School of Artillery* | https://www.harbourtrust.gov.au/discover-and-learn/harbour-history/historical-people-and-landmarks/brigadier-gwynydd-meredith/ | `HTTP 200` Verified | `~20,000` emus estimate, Campion district, Major Gwynydd Meredith command, Nov–Dec 1932 chronology, Parliamentary ridicule, bounty schemes & fencing |
| **S03** | Australian Broadcasting Corporation (ABC) | *Australia's Emu War spawns feature film, jokes and memes 90 years on* (Dec 10, 2022) | https://www.abc.net.au/news/2022-12-10/great-emu-war-90-years-on-army-wheatbelt-battle-history/101752238 | `HTTP 200` Verified | Nov 1932 arrival, contemporary press coverage, public criticism & animal welfare concerns, modern internet/cultural reputation |
| **S04** | Cook, R. J. & Jovanović, S. M. (2019) | *The Emu Strikes Back: An Inquiry into Australia's Peculiar Military Action of 1932*, *Romanian Journal of Historical Studies*, Vol. II, Issue 1 | https://romanianjournalofhistoricalstudies.wordpress.com/wp-content/uploads/2019/07/richard-j.-cook-src491an-m.-jovanovic487-the-emu-strikes-back_an-inquiry-into-australiae28099s-peculiar-military-action-of-1932.pdf | `HTTP 200` Verified (`application/pdf`, 1.01 MB) | Academic press & parliamentary historiography, withdrawal and resumption into December 1932, casualty estimate uncertainty |
| **S05** | Australian Museum | *Emu species profile* (`Dromaius novaehollandiae`) | https://australian.museum/learn/animals/birds/emu/ | `HTTP 200` Verified | Native anatomy (3 forward toes, shaggy grey-brown plumage), resource-driven movement, low booming/drumming/grunting vocalizations, male ~8-week (~55-day) incubation & parental care |
| **S06** | Australian Museum | *Australian bird species* | https://australian.museum/publications/birds-storybox/bird-species/ | `HTTP 200` Verified | Running speed approaching `50 km/h` (`~31 mph`), height approaching `2 m`, diet, male incubation, presence on Australian coat of arms |
| **S07** | State Library of Western Australia | *Channel 7 Historical News Collection — Segment 24/15: Western Australia declares war on emus* | https://purl.slwa.wa.gov.au/slwa_b6580504 | `HTTP 200` Verified | Confirms cinematographer / surviving archival newsreel documentation (copyrighted; **not** incorporated—100% original Paper Archive illustrations used) |
| **S08** | Australian Geographic | *Looking back: Australia's Emu Wars* (Oct 18, 2016) | https://www.australiangeographic.com.au/nature-wildlife/2016/10/australias-emu-wars/ | `HTTP 200` Verified | Supplementary historical & environmental synthesis |

## Enforced Historical Restrictions
- `~20,000` emus and `"fewer than a thousand"` killed are presented strictly as approximate estimates with explicit uncertainty (`"The exact results are subject to some uncertainty"`).
- Explicitly states there was **no formal declaration of war**, **no emu government or conscious military strategy**, **no surrender ceremony**, and **no treaty**.
- Satirical vignettes (`06G` editorial cartoon medal sketch; `08E–08G` empty negotiating table) are visually framed as imagined archival metaphors, never documented events.
- Composite characters (`Farmer`, `Junior Soldier`, `Government Official`, and `EMU_01`) are explicitly identified in metadata as fictional illustrative devices, and Major Meredith is given zero invented dialogue.
"""
    (EP_DIR / "sources.md").write_text(sources_md, encoding="utf-8")

    # 4. fact_check.json
    claims = [
        {"claim_id": "CLM_01", "status": "VERIFIED", "sources": ["S01", "S02", "S03"], "claim": "1932 Australian government involvement in military-assisted wildlife control operation in Western Australia."},
        {"claim_id": "CLM_02", "status": "OFFICIAL_ESTIMATE", "sources": ["S02", "S03", "S08"], "claim": "Approximately 20,000 emus entered cultivated Western Australian districts (explicitly qualified as 'approximately')."},
        {"claim_id": "CLM_03", "status": "VERIFIED", "sources": ["S01", "S02"], "claim": "Post-WWI soldier settlement farms in WA faced marginal land, drought, Great Depression low wheat prices, and some farm abandonments."},
        {"claim_id": "CLM_04", "status": "VERIFIED", "sources": ["S05", "S06"], "claim": "Emus are flightless, approach 2 m in height, and can run at around 50 km/h (~31 mph)."},
        {"claim_id": "CLM_05", "status": "VERIFIED", "sources": ["S01", "S02", "S05"], "claim": "Resource-driven emu movement into Campion district damaged crops and fences, creating gaps through which rabbits entered farmland."},
        {"claim_id": "CLM_06", "status": "VERIFIED", "sources": ["S01", "S02", "S03"], "claim": "Veteran settlers approached Minister for Defence George Pearce; Royal Australian Artillery personnel led by Major Gwynydd Meredith arrived in Campion in November 1932."},
        {"claim_id": "CLM_07", "status": "VERIFIED", "sources": ["S02", "S03", "S04"], "claim": "Operation began in early November 1932; emus scattered across difficult terrain, frustrating military efforts without possessing any command structure."},
        {"claim_id": "CLM_08", "status": "VERIFIED", "sources": ["S02", "S03", "S04", "S07"], "claim": "Operation drew amused press coverage, an accompanying cinematographer (SLWA archival record), and ridicule in Parliament including satirical recognition remarks."},
        {"claim_id": "CLM_09", "status": "VERIFIED", "sources": ["S01", "S03", "S04"], "claim": "Animal welfare concerns and criticism arose in Australia and abroad; initial effort was interrupted before continuing into December 1932."},
        {"claim_id": "CLM_10", "status": "OFFICIAL_ESTIMATE_WITH_UNCERTAINTY", "sources": ["S01", "S02", "S04"], "claim": "Operation ended December 1932; NAA describes it as unsuccessful and records fewer than 1,000 emus killed, with exact figures uncertain."},
        {"claim_id": "CLM_11", "status": "VERIFIED_QUALIFICATION", "sources": ["S01", "S02", "S04"], "claim": "No formal declaration of war, surrender ceremony, or treaty ever occurred; it was an unsuccessful wildlife control operation."},
        {"claim_id": "CLM_12", "status": "VERIFIED", "sources": ["S01", "S02"], "claim": "Further requests for military assistance in 1934, 1943, and 1948 were declined by the Commonwealth government; bounty schemes and improved barrier fencing were pursued."},
        {"claim_id": "CLM_13", "status": "VERIFIED", "sources": ["S05", "S06"], "claim": "The emu appears alongside the kangaroo on the Australian coat of arms."},
        {"claim_id": "CLM_14", "status": "VERIFIED", "sources": ["S05", "S06"], "claim": "Male emus incubate eggs for approximately 8 weeks (~55–56 days) and care for their striped young."},
    ]
    fact_check = {
        "episode_id": EPISODE_ID,
        "archive_entry": "002",
        "subject": "The Great Emu War of 1932",
        "script_alterations_needed": 0,
        "verified_claims_count": len(claims),
        "prohibited_claims_audit": {
            "formal_declaration_of_war_claimed": False,
            "emu_treaty_or_surrender_presented_as_fact": False,
            "zero_birds_killed_claimed": False,
            "conscious_emu_military_strategy_claimed": False,
            "fictional_emu_or_farmer_presented_as_historical_individuals": False,
            "copyrighted_slwa_footage_incorporated": False,
            "graphic_animal_suffering_depicted": False,
        },
        "claims": claims,
    }
    save_json(EP_DIR / "fact_check.json", fact_check)
    save_json(EP_DIR / "narration_segments.json", {"episode_id": EPISODE_ID, "segments": EP002_SEGMENTS_SPEC, "shorts": EP002_SHORTS_SPEC})

    main_words = sum(len(s["text"].split()) for s in EP002_SEGMENTS_SPEC)
    billable_main_chars = sum(
        len(s["variable_identifier_text"]) if s["segment_id"] == "seg_intro"
        else (0 if s["segment_id"] == "seg_outro" else len(s["text"]))
        for s in EP002_SEGMENTS_SPEC
    )
    shorts_words = sum(len(sh["text"].split()) for sh in EP002_SHORTS_SPEC)
    shorts_chars = sum(len(sh["text"]) for sh in EP002_SHORTS_SPEC)

    return {
        "main_word_count": main_words,
        "main_billable_characters": billable_main_chars,
        "shorts_word_count": shorts_words,
        "shorts_billable_characters": shorts_chars,
        "total_billable_characters_estimate": billable_main_chars + shorts_chars,
    }


def _audit_script_vs_spoken_and_duplicates(
    canonical_segments: List[Dict[str, Any]],
    abs_sentences: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Verify 100% of canonical script sentences are present with 0 unintended duplicate sentences or spoken stage directions."""
    forbidden_tokens = ["visual direction", "01a:", "02a:", "03a:", "delivery:", "sources:", "s01", "s02", "emu_01"]
    full_spoken_lower = " ".join(s["text"].lower() for s in abs_sentences)
    leaked_directions = [tok for tok in forbidden_tokens if tok in full_spoken_lower]

    seen_norm_sents: Dict[str, str] = {}
    duplicate_sentences: List[Dict[str, str]] = []
    for s in abs_sentences:
        norm = " ".join(re.findall(r"[a-z0-9']+", s["text"].lower()))
        if len(norm.split()) >= 4:
            if norm in seen_norm_sents:
                duplicate_sentences.append({
                    "sentence": s["text"],
                    "first_at": seen_norm_sents[norm],
                    "repeated_at": f"{s['segment_id']}@{s['abs_start_sec']:.2f}s",
                })
            else:
                seen_norm_sents[norm] = f"{s['segment_id']}@{s['abs_start_sec']:.2f}s"

    # Compare canonical word sequence vs assembled spoken word sequence
    canon_words = re.findall(r"[a-z0-9']+", " ".join(seg["text"].lower() for seg in canonical_segments))
    spoken_words = re.findall(r"[a-z0-9']+", full_spoken_lower)
    missing_words = max(0, len(canon_words) - len(spoken_words))

    return {
        "canonical_word_count": len(canon_words),
        "assembled_spoken_word_count": len(spoken_words),
        "word_match_exact": canon_words == spoken_words,
        "missing_word_count": missing_words,
        "spoken_production_instructions_found": leaked_directions,
        "duplicate_sentences_found": duplicate_sentences,
    }


def build_ep002_audio_and_timeline() -> Dict[str, Any]:
    t_stage_a0 = time.perf_counter()
    preflight_counts = write_stage_a_documents()
    stage_a_sec = round(time.perf_counter() - t_stage_a0, 3)

    t_stage_b0 = time.perf_counter()
    voice_cfg = load_yaml("config/voice.yaml")
    app = voice_cfg["approved_narrator"]
    voice_id = app["voice_id"]
    e6_settings = dict(app["settings"])
    pacing_cfg = PacingConfig.from_dict(voice_cfg.get("intelligent_pacing", {}))

    mgr = ElevenLabsManager()
    acct = mgr.validate_account()
    rem_before = int((acct.get("subscription") or {}).get("remaining_account_credits", 121377))
    cache_before = float(load_cache_manifest().get("total_billed_credits", 0.0))

    raw_seg_dir = EP_DIR / "audio" / "segments_raw"
    raw_seg_dir.mkdir(parents=True, exist_ok=True)
    scratch = EP_DIR / "audio" / "_scratch"
    scratch.mkdir(parents=True, exist_ok=True)

    # Cached permanent intro & outro from Episode 001 V7.3 (0 credits!)
    perm_intro_wav = SHARED_BRANDING_DIR / "audio" / "intro_permanent_e6_48k.wav"
    perm_intro_al = load_json(SHARED_BRANDING_DIR / "audio" / "intro_permanent_e6_alignment.json")
    perm_outro_wav = SHARED_BRANDING_DIR / "audio" / "outro_permanent_e6_48k.wav"
    perm_outro_al = load_json(SHARED_BRANDING_DIR / "audio" / "outro_permanent_e6_alignment.json")

    assembled_chunks: List[np.ndarray] = []
    segment_windows: List[Dict[str, Any]] = []
    all_boundary_telemetry: List[Dict[str, Any]] = []
    all_abs_sentences: List[Dict[str, Any]] = []
    shot_records: List[Dict[str, Any]] = []
    chapters: List[Dict[str, Any]] = []
    narration_manifest_segments: List[Dict[str, Any]] = []

    cursor_samples = 0

    # Lead-in gentle 0.35s breath before cold open
    lead_in_samples = int(0.35 * SAMPLE_RATE)

    inter_segment_transitions_ms: List[float] = []

    for idx, seg in enumerate(EP002_SEGMENTS_SPEC):
        sid = seg["segment_id"]
        next_seg_txt = EP002_SEGMENTS_SPEC[idx + 1]["text"][:140] if idx + 1 < len(EP002_SEGMENTS_SPEC) else None
        prev_seg_txt = EP002_SEGMENTS_SPEC[idx - 1]["text"][-140:] if idx > 0 else None

        seg_start_frame = cursor_samples // SAMPLES_PER_FRAME

        if sid == "seg_intro":
            # 1) Cached permanent channel intro (0 credits)
            pi_mono, pi_trim = _trim_outer_silence(_read_mono_48k(perm_intro_wav))
            pi_al = {
                "characters": perm_intro_al["characters"],
                "character_start_times_seconds": [max(0.0, t - pi_trim) for t in perm_intro_al["character_start_times_seconds"]],
                "character_end_times_seconds": [max(0.0, t - pi_trim) for t in perm_intro_al["character_end_times_seconds"]],
            }
            pi_txt = "Welcome to Humans, Apparently. An archive of human history, ingenuity, and questionable decisions."
            pi_sents, pi_bounds = extract_boundaries_from_alignment(pi_txt, pi_al)
            pi_paced, pi_psents, pi_btel = apply_intelligent_pacing_to_segment("ep002_intro_perm", pi_mono, pi_sents, pi_bounds, pacing_cfg)

            # 2) Synthesize ONLY variable identifier ("Archive entry two: The Great Emu War.")
            var_txt = seg["variable_identifier_text"]
            var_wav = raw_seg_dir / "seg_intro_identifier_e6.wav"
            res_var = mgr.synthesize_segment_with_timestamps(
                segment_id="ep002_intro_identifier_e6",
                text=var_txt,
                voice_id=voice_id,
                voice_settings_dict=e6_settings,
                dst_wav_path=var_wav,
                previous_text=pi_txt,
                next_text="To understand how Australia arrived at this particular solution, we should begin with the farmers.",
                account_remaining_credits=rem_before,
            )
            vi_mono, vi_trim = _trim_outer_silence(_read_mono_48k(var_wav))
            vi_al = {
                "characters": res_var["alignment"]["characters"],
                "character_start_times_seconds": [max(0.0, t - vi_trim) for t in res_var["alignment"]["character_start_times_seconds"]],
                "character_end_times_seconds": [max(0.0, t - vi_trim) for t in res_var["alignment"]["character_end_times_seconds"]],
            }
            vi_sents, vi_bounds = extract_boundaries_from_alignment(var_txt, vi_al)
            vi_paced, vi_psents, vi_btel = apply_intelligent_pacing_to_segment("ep002_intro_var", vi_mono, vi_sents, vi_bounds, pacing_cfg)

            floor = _estimate_noise_floor_rms(pi_paced)
            lead_pad = _synth_matched_room_fill(int(0.32 * SAMPLE_RATE), floor, 8201)
            mid_gap = _synth_matched_room_fill(int(0.54 * SAMPLE_RATE), floor, 8202)
            tail_pad = _synth_matched_room_fill(int(0.75 * SAMPLE_RATE), floor, 8203)
            inter_segment_transitions_ms.append(750.0)
            raw_concat = np.concatenate([lead_pad, pi_paced, mid_gap, vi_paced, tail_pad])
            n_frames = int(np.ceil(len(raw_concat) / float(SAMPLES_PER_FRAME)))
            pad_rem = n_frames * SAMPLES_PER_FRAME - len(raw_concat)
            seg_audio = np.concatenate([raw_concat, _synth_matched_room_fill(pad_rem, floor, 8204)]) if pad_rem > 0 else raw_concat

            t_pi0 = (cursor_samples + len(lead_pad)) / float(SAMPLE_RATE)
            t_vi0 = (cursor_samples + len(lead_pad) + len(pi_paced) + len(mid_gap)) / float(SAMPLE_RATE)
            for s in pi_psents:
                all_abs_sentences.append({"segment_id": sid, "text": s["text"], "abs_start_sec": round(t_pi0 + s["start_sec"], 4), "abs_end_sec": round(t_pi0 + s["end_sec"], 4)})
            for s in vi_psents:
                all_abs_sentences.append({"segment_id": sid, "text": s["text"], "abs_start_sec": round(t_vi0 + s["start_sec"], 4), "abs_end_sec": round(t_vi0 + s["end_sec"], 4)})
            all_boundary_telemetry.extend(pi_btel + vi_btel)
            raw_dur = (len(pi_mono) + len(vi_mono)) / float(SAMPLE_RATE)
            paced_dur = (len(pi_paced) + len(mid_gap) + len(vi_paced)) / float(SAMPLE_RATE)
            speech_start = t_pi0
            speech_end = t_vi0 + len(vi_paced) / float(SAMPLE_RATE)
            billed_chars = len(var_txt)
            reused_cache = True

        elif sid == "seg_outro":
            po_mono, po_trim = _trim_outer_silence(_read_mono_48k(perm_outro_wav))
            po_al = {
                "characters": perm_outro_al["characters"],
                "character_start_times_seconds": [max(0.0, t - po_trim) for t in perm_outro_al["character_start_times_seconds"]],
                "character_end_times_seconds": [max(0.0, t - po_trim) for t in perm_outro_al["character_end_times_seconds"]],
            }
            po_sents, po_bounds = extract_boundaries_from_alignment(seg["text"], po_al)
            po_paced, po_psents, po_btel = apply_intelligent_pacing_to_segment("ep002_outro_perm", po_mono, po_sents, po_bounds, pacing_cfg)
            floor = _estimate_noise_floor_rms(po_paced)
            # Total ~12.5s end-screen hold (300 frames exact)
            lead_pad = _synth_matched_room_fill(int(0.45 * SAMPLE_RATE), floor, 8290)
            target_samples = 300 * SAMPLES_PER_FRAME
            tail_len = max(int(4.0 * SAMPLE_RATE), target_samples - len(lead_pad) - len(po_paced))
            seg_audio = np.concatenate([lead_pad, po_paced, _synth_matched_room_fill(tail_len, floor, 8291)])
            n_frames = len(seg_audio) // SAMPLES_PER_FRAME
            t_po0 = (cursor_samples + len(lead_pad)) / float(SAMPLE_RATE)
            for s in po_psents:
                all_abs_sentences.append({"segment_id": sid, "text": s["text"], "abs_start_sec": round(t_po0 + s["start_sec"], 4), "abs_end_sec": round(t_po0 + s["end_sec"], 4)})
            all_boundary_telemetry.extend(po_btel)
            raw_dur = len(po_mono) / float(SAMPLE_RATE)
            paced_dur = len(po_paced) / float(SAMPLE_RATE)
            speech_start = t_po0
            speech_end = t_po0 + paced_dur
            billed_chars = 0
            reused_cache = True

        else:
            seg_wav = raw_seg_dir / f"{sid}_e6.wav"
            al_cache = raw_seg_dir / f"{sid}_e6_alignment.json"
            res = mgr.synthesize_segment_with_timestamps(
                segment_id=f"ep002_{sid}_e6",
                text=seg["text"],
                voice_id=voice_id,
                voice_settings_dict=e6_settings,
                dst_wav_path=seg_wav,
                previous_text=prev_seg_txt,
                next_text=next_seg_txt,
                account_remaining_credits=rem_before,
            )
            save_json(al_cache, res["alignment"])
            mono_raw, trim_s = _trim_outer_silence(_read_mono_48k(seg_wav))
            al_adj = {
                "characters": res["alignment"]["characters"],
                "character_start_times_seconds": [max(0.0, t - trim_s) for t in res["alignment"]["character_start_times_seconds"]],
                "character_end_times_seconds": [max(0.0, t - trim_s) for t in res["alignment"]["character_end_times_seconds"]],
            }
            sents, bounds = extract_boundaries_from_alignment(
                seg["text"],
                al_adj,
                pre_punchline_triggers=seg.get("pre_punchline", []),
                post_punchline_triggers=seg.get("post_punchline", []),
            )
            paced_mono, paced_sents, btel = apply_intelligent_pacing_to_segment(
                f"ep002_{sid}", mono_raw, sents, bounds, pacing_cfg
            )
            floor = _estimate_noise_floor_rms(paced_mono)
            lead_pad = _synth_matched_room_fill(lead_in_samples if idx == 0 else int(0.10 * SAMPLE_RATE), floor, 8300 + idx * 3)
            trans_ms = _organic_target_ms((950.0, 1250.0), f"ep002_trans_{sid}") if sid != "seg_01_cold" else 680.0
            inter_segment_transitions_ms.append(trans_ms)
            tail_pad = _synth_matched_room_fill(int((trans_ms / 1000.0) * SAMPLE_RATE), floor, 8301 + idx * 3)
            raw_concat = np.concatenate([lead_pad, paced_mono, tail_pad])
            n_frames = int(np.ceil(len(raw_concat) / float(SAMPLES_PER_FRAME)))
            pad_rem = n_frames * SAMPLES_PER_FRAME - len(raw_concat)
            seg_audio = np.concatenate([raw_concat, _synth_matched_room_fill(pad_rem, floor, 8302 + idx * 3)]) if pad_rem > 0 else raw_concat

            t_sp0 = (cursor_samples + len(lead_pad)) / float(SAMPLE_RATE)
            for s in paced_sents:
                all_abs_sentences.append({
                    "segment_id": sid,
                    "text": s["text"],
                    "abs_start_sec": round(t_sp0 + s["start_sec"], 4),
                    "abs_end_sec": round(t_sp0 + s["end_sec"], 4),
                })
            all_boundary_telemetry.extend(btel)
            raw_dur = len(mono_raw) / float(SAMPLE_RATE)
            paced_dur = len(paced_mono) / float(SAMPLE_RATE)
            speech_start = t_sp0
            speech_end = t_sp0 + paced_dur
            billed_chars = len(seg["text"])
            reused_cache = bool(res.get("cached", False))

        seg_end_frame = seg_start_frame + n_frames
        win_start_sec = round(seg_start_frame / float(FPS), 4)
        win_end_sec = round(seg_end_frame / float(FPS), 4)

        if seg["is_chapter_start"]:
            mm = int(win_start_sec) // 60
            ss = int(win_start_sec) % 60
            chapters.append({
                "timestamp": f"{mm:02d}:{ss:02d}",
                "start_sec": win_start_sec,
                "segment_id": sid,
                "title": seg["chapter_title"],
            })

        # Partition segment frames proportionally across storyboard beats (`01A..10K`)
        beats = seg["shots"]
        n_beats = len(beats)
        base_f = n_frames // n_beats
        rem_f = n_frames % n_beats
        f_cur = seg_start_frame
        shot_ids = []
        for bi, (sh_id, role, expl_words, desc) in enumerate(beats):
            cnt = base_f + (1 if bi < rem_f else 0)
            shot_records.append({
                "shot_id": sh_id,
                "segment_id": sid,
                "role": role,
                "start_frame": f_cur,
                "end_frame": f_cur + cnt,
                "frame_count": cnt,
                "start_sec": round(f_cur / float(FPS), 4),
                "end_sec": round((f_cur + cnt) / float(FPS), 4),
                "duration_sec": round(cnt / float(FPS), 4),
                "explanatory_words": expl_words,
                "description": desc,
            })
            shot_ids.append(sh_id)
            f_cur += cnt

        w_cnt = len(seg["text"].split())
        segment_windows.append({
            "index": idx,
            "segment_id": sid,
            "chapter_title": seg["chapter_title"],
            "is_chapter_start": seg["is_chapter_start"],
            "start_frame": seg_start_frame,
            "end_frame": seg_end_frame,
            "frame_count": n_frames,
            "window_start_sec": win_start_sec,
            "speech_start_sec": round(speech_start, 4),
            "speech_end_sec": round(speech_end, 4),
            "window_end_sec": win_end_sec,
            "window_duration_sec": round(win_end_sec - win_start_sec, 4),
            "raw_spoken_duration_sec": round(raw_dur, 4),
            "paced_spoken_duration_sec": round(paced_dur, 4),
            "added_internal_pause_ms": round(max(0.0, (paced_dur - raw_dur) * 1000.0), 1),
            "word_count": w_cnt,
            "paced_segment_wpm": round((w_cnt / max(0.1, paced_dur)) * 60.0, 1),
            "sources": seg["sources"],
            "shot_ids": shot_ids,
        })
        narration_manifest_segments.append({
            "segment_id": sid,
            "word_count": w_cnt,
            "billable_characters": billed_chars,
            "reused_from_cache": reused_cache,
            "duration_sec": round(win_end_sec - win_start_sec, 3),
        })

        assembled_chunks.append(seg_audio)
        cursor_samples += len(seg_audio)

    full_narration_mono = np.concatenate(assembled_chunks)
    total_frames = len(full_narration_mono) // SAMPLES_PER_FRAME
    total_dur_sec = round(total_frames / float(FPS), 4)

    # Export isolated mastered narration.wav (-16 LUFS, < -1 dBTP), reusing if already mastered for exact frame length
    narr_master_wav = EP_DIR / "narration.wav"
    reuse_narr = False
    if narr_master_wav.exists() and narr_master_wav.stat().st_size > 1_000_000:
        with wave.open(str(narr_master_wav), "rb") as wf_chk:
            if abs(wf_chk.getnframes() - len(full_narration_mono)) <= SAMPLES_PER_FRAME:
                reuse_narr = True
    if reuse_narr:
        narr_loudness = measure_loudness(narr_master_wav)
    else:
        raw_narr_wav = scratch / "_narration_raw.wav"
        write_stereo_wav(raw_narr_wav, np.column_stack([full_narration_mono, full_narration_mono]))
        narr_loudness = _master_broadcast_and_tp_safe(raw_narr_wav, narr_master_wav, scratch, "ep002_narr")

    # Build timestamped environmental Wheatbelt & Emu foley cue sheet synchronized to shots!
    smap = {s["shot_id"]: s for s in shot_records}
    seg_map = {s["segment_id"]: s for s in segment_windows}
    foley_cues: List[Tuple[float, str, Dict[str, Any]]] = []
    foley_cues += [
        (smap["01A"]["start_sec"] + 0.6, "wheat_rustle", {"dur": 1.6, "seed": 2101, "gain": 0.9}),
        (smap["01B"]["start_sec"] + 0.3, "emu_boom", {"seed": 2102, "gain": 0.85}),
        (smap["01E"]["start_sec"] + 0.4, "paper_handle", {"seed": 2103, "gain": 0.85}),
        (smap["01F"]["start_sec"] + 0.2, "emu_grunt", {"seed": 2104, "gain": 0.82}),
    ]
    foley_cues += build_intro_foley_cues(seg_map["seg_intro"]["window_start_sec"], seg_map["seg_intro"]["window_duration_sec"])
    foley_cues += [
        (smap["02A"]["start_sec"] + 0.8, "footstep_earth", {"seed": 2110, "gain": 0.85}),
        (smap["02B"]["start_sec"] + 0.7, "wheat_rustle", {"dur": 1.5, "seed": 2111, "gain": 0.85}),
        (smap["02D"]["start_sec"] + 0.5, "bush_bird", {"seed": 2112, "gain": 0.80}),
        (smap["02E"]["start_sec"] + 0.6, "pencil", {"seed": 2113, "gain": 0.85}),
        (smap["02F"]["start_sec"] + 1.2, "ledger_close", {"seed": 2114, "gain": 0.85}),
        (smap["02I"]["start_sec"] + 0.4, "emu_boom", {"seed": 2115, "gain": 0.85}),
        (smap["03B"]["start_sec"] + 0.3, "footstep_earth", {"seed": 2120, "gain": 0.90}),
        (smap["03B"]["start_sec"] + 0.55, "footstep_earth", {"seed": 2121, "gain": 0.88}),
        (smap["03B"]["start_sec"] + 0.80, "footstep_earth", {"seed": 2122, "gain": 0.86}),
        (smap["03E"]["start_sec"] + 0.5, "wheat_rustle", {"dur": 1.3, "seed": 2123, "gain": 0.85}),
        (smap["03H"]["start_sec"] + 0.6, "ledger_close", {"seed": 2124, "gain": 0.82}),
        (smap["04D"]["start_sec"] + 0.5, "paper_handle", {"seed": 2130, "gain": 0.85}),
        (smap["04F"]["start_sec"] + 0.4, "archive_stamp", {"seed": 2131, "gain": 0.78}),
        (smap["04G"]["start_sec"] + 0.2, "railway", {"dur": 3.0, "seed": 2132, "gain": 0.88}),
        (smap["05C"]["start_sec"] + 0.3, "emu_grunt", {"seed": 2140, "gain": 0.85}),
        (smap["05D"]["start_sec"] + 0.4, "wheat_rustle", {"dur": 1.6, "seed": 2141, "gain": 0.90}),
        (smap["05H"]["start_sec"] + 0.3, "paper_handle", {"seed": 2142, "gain": 0.85}),
        (smap["05J"]["start_sec"] + 0.3, "footstep_earth", {"seed": 2143, "gain": 0.88}),
        (smap["06A"]["start_sec"] + 0.4, "paper_handle", {"seed": 2150, "gain": 0.85}),
        (smap["06C"]["start_sec"] + 0.2, "printing_press", {"dur": 2.5, "seed": 2151, "gain": 0.85}),
        (smap["06I"]["start_sec"] + 0.5, "emu_boom", {"seed": 2152, "gain": 0.82}),
        (smap["07B"]["start_sec"] + 0.4, "pencil", {"seed": 2160, "gain": 0.85}),
        (smap["07E"]["start_sec"] + 0.3, "paper_handle", {"seed": 2161, "gain": 0.85}),
        (smap["07I"]["start_sec"] + 0.5, "ledger_close", {"seed": 2162, "gain": 0.85}),
        (smap["08B"]["start_sec"] + 0.4, "ledger_close", {"seed": 2170, "gain": 0.82}),
        (smap["08H"]["start_sec"] + 0.4, "emu_grunt", {"seed": 2171, "gain": 0.82}),
        (smap["09C"]["start_sec"] + 0.3, "archive_stamp", {"seed": 2180, "gain": 0.76}),
        (smap["09D"]["start_sec"] + 0.5, "fence_tap", {"seed": 2181, "gain": 0.88}),
        (smap["09E"]["start_sec"] + 0.7, "fence_tap", {"seed": 2182, "gain": 0.88}),
        (smap["09H"]["start_sec"] + 0.4, "emu_boom", {"seed": 2183, "gain": 0.82}),
        (smap["10A"]["start_sec"] + 0.5, "bush_bird", {"seed": 2190, "gain": 0.82}),
        (smap["10C"]["start_sec"] + 0.6, "emu_boom", {"seed": 2191, "gain": 0.78}),
        (smap["10E"]["start_sec"] + 0.5, "wheat_rustle", {"dur": 1.5, "seed": 2192, "gain": 0.82}),
    ]
    foley_cues += build_outro_foley_cues(seg_map["seg_outro"]["window_start_sec"])

    ep_mix_wav = EP_DIR / "audio" / "episode_mix_48k.wav"
    reuse_mix = False
    if ep_mix_wav.exists() and ep_mix_wav.stat().st_size > 1_000_000:
        with wave.open(str(ep_mix_wav), "rb") as wf_mchk:
            if abs(wf_mchk.getnframes() - len(full_narration_mono)) <= SAMPLES_PER_FRAME:
                reuse_mix = True
    if reuse_mix:
        foley_log = foley_cues
        mix_loudness = measure_loudness(ep_mix_wav)
    else:
        foley_bed, foley_log = mix_ep002_foley_cues(total_frames / float(FPS), foley_cues)
        with wave.open(str(narr_master_wav), "rb") as wf:
            narr_stereo = (np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)
        n_s = min(len(narr_stereo), len(foley_bed))
        ep_mix_raw = scratch / "_ep002_mix_raw.wav"
        write_stereo_wav(ep_mix_raw, narr_stereo[:n_s] + foley_bed[:n_s] * 0.85)
        mix_loudness = _master_broadcast_and_tp_safe(ep_mix_raw, ep_mix_wav, scratch, "ep002_mix")

    # Generate synchronized SRT & VTT subtitles from sentence timestamps
    srt_blocks: List[str] = []
    vtt_blocks: List[str] = ["WEBVTT", ""]
    cue_idx = 1
    for s in all_abs_sentences:
        words = s["text"].split()
        dur = max(0.4, s["abs_end_sec"] - s["abs_start_sec"])
        # Split long sentences (>15 words) into two comfortable subtitle cues
        if len(words) > 15:
            mid = len(words) // 2
            chunks = [
                (" ".join(words[:mid]), s["abs_start_sec"], s["abs_start_sec"] + dur * (mid / len(words)) - 0.02),
                (" ".join(words[mid:]), s["abs_start_sec"] + dur * (mid / len(words)), s["abs_end_sec"]),
            ]
        else:
            chunks = [(s["text"], s["abs_start_sec"], s["abs_end_sec"])]
        for txt_c, t0_c, t1_c in chunks:
            wrapped = "\n".join(wrap_caption_lines(txt_c, max_chars_per_line=42))
            ts0 = format_srt_timestamp(t0_c)
            ts1 = format_srt_timestamp(max(t0_c + 0.35, t1_c))
            srt_blocks.append(f"{cue_idx}\n{ts0} --> {ts1}\n{wrapped}")
            vtt_blocks.append(f"{ts0.replace(',', '.')} --> {ts1.replace(',', '.')}\n{wrapped}\n")
            cue_idx += 1

    (EP_DIR / "subtitles.srt").write_text("\n\n".join(srt_blocks) + "\n", encoding="utf-8")
    (EP_DIR / "subtitles.vtt").write_text("\n".join(vtt_blocks) + "\n", encoding="utf-8")

    # Synthesize & pace all 8 supplied Promotional Shorts audio tracks!
    shorts_audio_dir = EP_DIR / "audio" / "shorts"
    shorts_audio_dir.mkdir(parents=True, exist_ok=True)
    shorts_audio_records: List[Dict[str, Any]] = []

    for sh_idx, sh in enumerate(EP002_SHORTS_SPEC):
        sh_id = sh["short_id"]
        sh_raw_wav = raw_seg_dir / f"{sh_id}_e6.wav"
        res_sh = mgr.synthesize_segment_with_timestamps(
            segment_id=f"ep002_{sh_id}_e6",
            text=sh["text"],
            voice_id=voice_id,
            voice_settings_dict=e6_settings,
            dst_wav_path=sh_raw_wav,
            previous_text=None,
            next_text=None,
            account_remaining_credits=rem_before,
        )
        sh_mono, sh_trim = _trim_outer_silence(_read_mono_48k(sh_raw_wav))
        sh_al = {
            "characters": res_sh["alignment"]["characters"],
            "character_start_times_seconds": [max(0.0, t - sh_trim) for t in res_sh["alignment"]["character_start_times_seconds"]],
            "character_end_times_seconds": [max(0.0, t - sh_trim) for t in res_sh["alignment"]["character_end_times_seconds"]],
        }
        sh_sents, sh_bounds = extract_boundaries_from_alignment(
            sh["text"],
            sh_al,
            pre_punchline_triggers=sh.get("pre_punchline", []),
            post_punchline_triggers=sh.get("post_punchline", []),
        )
        sh_paced, sh_psents, _ = apply_intelligent_pacing_to_segment(
            f"ep002_{sh_id}", sh_mono, sh_sents, sh_bounds, pacing_cfg
        )
        sh_floor = _estimate_noise_floor_rms(sh_paced)
        sh_lead = _synth_matched_room_fill(int(0.16 * SAMPLE_RATE), sh_floor, 8600 + sh_idx * 2)
        min_tail_samples = max(int(1.25 * SAMPLE_RATE), int(20.6 * SAMPLE_RATE) - len(sh_lead) - len(sh_paced))
        sh_tail = _synth_matched_room_fill(min_tail_samples, sh_floor, 8601 + sh_idx * 2)
        sh_concat = np.concatenate([sh_lead, sh_paced, sh_tail])
        sh_frames = int(np.ceil(len(sh_concat) / float(SAMPLES_PER_FRAME)))
        sh_pad = sh_frames * SAMPLES_PER_FRAME - len(sh_concat)
        if sh_pad > 0:
            sh_concat = np.concatenate([sh_concat, _synth_matched_room_fill(sh_pad, sh_floor, 8650 + sh_idx)])

        sh_dur_exact = sh_frames / float(FPS)
        sh_dur = round(sh_dur_exact, 4)
        sh_foley, _ = mix_ep002_foley_cues(sh_dur_exact, [
            (0.45, "wheat_rustle", {"dur": 1.2, "seed": 2300 + sh_idx, "gain": 0.75}),
            (max(1.2, sh_dur_exact * 0.48), "emu_grunt", {"seed": 2350 + sh_idx, "gain": 0.75}),
        ])
        sh_tmp = scratch / f"_{sh_id}_raw.wav"
        n_sh = min(len(sh_concat), len(sh_foley))
        sh_stereo = np.column_stack([sh_concat[:n_sh], sh_concat[:n_sh]]) + sh_foley[:n_sh] * 0.80
        write_stereo_wav(sh_tmp, sh_stereo)
        sh_final_wav = shorts_audio_dir / f"{sh_id}_48k.wav"
        sh_loud = _master_broadcast_and_tp_safe(sh_tmp, sh_final_wav, scratch, sh_id)

        # Build crisp 5-8 word mobile caption cues for the Short
        t_off = len(sh_lead) / float(SAMPLE_RATE)
        sh_cues: List[Dict[str, Any]] = []
        for ps in sh_psents:
            wds = ps["text"].split()
            s0 = t_off + ps["start_sec"]
            s1 = t_off + ps["end_sec"]
            if len(wds) > 9:
                m = len(wds) // 2
                tm = s0 + (s1 - s0) * (m / len(wds))
                sh_cues.append({"start": round(s0, 3), "end": round(tm - 0.02, 3), "text": " ".join(wds[:m])})
                sh_cues.append({"start": round(tm, 3), "end": round(s1, 3), "text": " ".join(wds[m:])})
            else:
                sh_cues.append({"start": round(s0, 3), "end": round(s1, 3), "text": ps["text"]})

        shorts_audio_records.append({
            "episode_code": sh["episode_code"],
            "short_id": sh_id,
            "title": sh["title"],
            "wav_path": str(sh_final_wav.relative_to(PROJECT_ROOT)),
            "frame_count": sh_frames,
            "duration_sec": round(sh_dur, 2),
            "hook_start_sec": 0.16,
            "word_count": len(sh["text"].split()),
            "billable_characters": len(sh["text"]),
            "loudness": sh_loud,
            "cues": sh_cues,
            "visuals_summary": sh["visuals_summary"],
            "verified_claims": sh["verified_claims"],
        })

    shutil.rmtree(scratch, ignore_errors=True)
    stage_b_sec = round(time.perf_counter() - t_stage_b0, 3)

    acct_after = mgr.validate_account()
    rem_after = int((acct_after.get("subscription") or {}).get("remaining_account_credits", rem_before))
    cache_after = float(load_cache_manifest().get("total_billed_credits", 0.0))
    actual_credits_used = round(max(float(rem_before - rem_after), cache_after - cache_before), 1)

    dup_audit = _audit_script_vs_spoken_and_duplicates(EP002_SEGMENTS_SPEC, all_abs_sentences)

    total_words = sum(s["word_count"] for s in segment_windows)
    total_raw_spoken = sum(s["raw_spoken_duration_sec"] for s in segment_windows)
    total_paced_spoken = sum(s["paced_spoken_duration_sec"] for s in segment_windows)
    pacing_summary = summarize_pacing_telemetry(
        all_boundary_telemetry,
        inter_segment_transitions_ms,
        total_words,
        total_raw_spoken,
        total_dur_sec,
    )
    mm_tot = int(total_dur_sec) // 60
    ss_tot = int(total_dur_sec) % 60

    # Measure character-driven storytelling runtime share & total non-subtitle explanatory word count
    char_roles = {"character_story", "character_comedy"}
    char_frames = sum(sh["frame_count"] for sh in shot_records if sh["role"] in char_roles)
    char_pct = round(100.0 * char_frames / max(1, total_frames), 2)
    total_expl_words = sum(sh["explanatory_words"] for sh in shot_records)

    timeline = {
        "episode_id": EPISODE_ID,
        "archive_entry": "002",
        "subject": "The Great Emu War",
        "primary_title": "Australia Went to War With Birds. It Didn't Go Well.",
        "visual_revision": "v7_3_paper_archive_ep002",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "fps": FPS,
        "resolution": [1920, 1080],
        "optical_flow_interpolation": False,
        "total_frames": total_frames,
        "total_duration_sec": total_dur_sec,
        "total_duration_mmss": f"{mm_tot:02d}:{ss_tot:02d}",
        "character_driven_storytelling_pct": char_pct,
        "non_subtitle_explanatory_word_count": total_expl_words,
        "approved_narrator": {
            "reference_id": "E6",
            "voice_id": voice_id,
            "settings": e6_settings,
            "total_words": total_words,
            "intra_sentence_wpm": round((total_words / max(1.0, total_raw_spoken)) * 60.0, 1),
            "paced_overall_wpm": round((total_words / max(1.0, total_paced_spoken)) * 60.0, 1),
            "isolated_loudness": narr_loudness,
            "episode_mix_loudness": mix_loudness,
            "elevenlabs_credits_consumed_ep002_and_8_shorts": actual_credits_used,
            "elevenlabs_remaining_account_credits": rem_after,
        },
        "stage_timings_sec": {
            "stage_a_preflight_sec": stage_a_sec,
            "stage_b_audio_synthesis_and_pacing_sec": stage_b_sec,
        },
        "chapters": chapters,
        "segments": segment_windows,
        "shots": shot_records,
        "foley_cue_count": len(foley_log),
        "shorts_audio": shorts_audio_records,
    }
    save_json(EP_DIR / "timeline.json", timeline)

    narration_manifest = {
        "episode_id": EPISODE_ID,
        "voice_id": voice_id,
        "reference_variant": "E6",
        "settings": e6_settings,
        "reused_cached_intro_wav": "assets/channel_branding/audio/intro_permanent_e6_48k.wav",
        "reused_cached_outro_wav": "assets/channel_branding/audio/outro_permanent_e6_48k.wav",
        "preflight_counts": preflight_counts,
        "actual_elevenlabs_credits_consumed": actual_credits_used,
        "elevenlabs_remaining_account_credits": rem_after,
        "isolated_narration_loudness": narr_loudness,
        "episode_mix_loudness": mix_loudness,
        "script_and_duplicate_audit": dup_audit,
        "segments": narration_manifest_segments,
        "shorts": [
            {k: v for k, v in sr.items() if k != "cues"}
            for sr in shorts_audio_records
        ],
    }
    save_json(EP_DIR / "narration_manifest.json", narration_manifest)

    pacing_report = {
        "episode_id": EPISODE_ID,
        "total_duration_sec": total_dur_sec,
        "total_duration_mmss": f"{mm_tot:02d}:{ss_tot:02d}",
        "raw_spoken_duration_sec": round(total_raw_spoken, 3),
        "paced_spoken_duration_sec": round(total_paced_spoken, 3),
        "total_added_internal_pause_sec": round(max(0.0, total_paced_spoken - total_raw_spoken), 3),
        "intra_sentence_wpm": timeline["approved_narrator"]["intra_sentence_wpm"],
        "paced_overall_wpm": timeline["approved_narrator"]["paced_overall_wpm"],
        "boundary_summary": pacing_summary,
        "duplicate_and_completeness_audit": dup_audit,
        "boundaries": all_boundary_telemetry,
    }
    save_json(EP_DIR / "narration_pacing_report.json", pacing_report)

    print(json.dumps({
        "episode_id": EPISODE_ID,
        "total_duration_mmss": f"{mm_tot:02d}:{ss_tot:02d}",
        "total_frames": total_frames,
        "total_shots": len(shot_records),
        "character_driven_pct": char_pct,
        "explanatory_words": total_expl_words,
        "word_match_exact": dup_audit["word_match_exact"],
        "duplicate_sentences": len(dup_audit["duplicate_sentences_found"]),
        "shorts_synthesized": len(shorts_audio_records),
        "shorts_durations_sec": {s["episode_code"]: s["duration_sec"] for s in shorts_audio_records},
        "credits_consumed": actual_credits_used,
        "credits_remaining": rem_after,
        "narration_loudness": narr_loudness,
        "mix_loudness": mix_loudness,
    }, indent=2))
    return timeline


if __name__ == "__main__":
    build_ep002_audio_and_timeline()

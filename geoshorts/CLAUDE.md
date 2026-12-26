# GeoShorts — permanent production system for "Imagine that every country…" geography Shorts

> **Newer rules (Dec 2026) are in `../.claude/skills/geoflow-shorts/SKILL.md` and win over this file** (fonts, voice tools,
> music, text without boxes). This file stays the reference for the engine and bake.

When the user gives a new topic, script or voice-over: produce with THIS system automatically, in the style of
the 7 reference Shorts (REFERENCE_ANALYSIS.md). Do not ask the user to re-explain the style. Do not simplify the
visuals. Do not change the artistic direction without approval.

## User preferences (override anything below)
- Deliver ONLY 1080x1920 (`tools/produce.sh <p>` renders 1080p; 1440p only if the user asks: mode `hires`).
- Background music quiet: mix default `--music-db -35.5`.
- Narrator = the user's cloned voice. Flag-character quips live in `projects/<p>/reactions.json` (not script.txt)
  and are ALWAYS written above the character (FlagChar `label`, typed-in speech style) + expression. Voice them
  only when the user asks — then with their OWN natural voices (never the narrator clone):
  `/home/user/cbenv/bin/python tools/charvoices.py projects/<p>` (Kokoro voice → reference → Chatterbox main /
  Turbo for [laugh] [gasp] [sigh] [chuckle] [sarcastic] [angry] / multilingual for [es] [pt] …). The `hidden`
  project is the first one with voiced characters.
- Pacing: show each subject completely while it is narrated; the camera moves only after that sentence ends
  (camera key `from: lineEnd`). Never rush to the next place.
- Let the user hear the narration before building the video when they ask for it.
- Before rendering the full video, send the user a stills contact sheet (`deliver/<p>_stills.jpg`) and wait for OK.

## Hard rules
1. Narration is the master timeline; every place name, number, comparison and reveal gets a visual action.
2. One continuous camera (CAMERA_SYSTEM.md): dives, pull-outs, van Wijk flights, whip pans, zoom-throughs —
   never a plain cut between two places; every move is motivated by a word and arrives on it.
3. Photoreal satellite globe/map from the baked textures (MAP_RENDERING_SYSTEM.md). Never vector/road maps.
4. Flag characters drawn by the engine (CHARACTER_SYSTEM.md). **Never draw peg dolls, people or
   backgrounds** — write ChatGPT prompts into REQUIRED_IMAGE_PROMPTS.md and use the user's files; fall back
   to a map beat until they exist.
5. Captions/typography per VISUAL_STYLE_GUIDE.md (Lexend SemiBold captions at 80.5 % H, Playfair HUD).
6. Sound per SOUND_DESIGN_GUIDE.md; master −14.6 LUFS / −1 dBTP; narrator + (on request) charvoices.py character lines. Never claim to have identified a reference track.
7. Every asset licence-checked and recorded in ASSET_LIBRARY.json (+ catalog/manifest files).
8. QC after every render (QUALITY_CHECKLIST.md, `tools/qc.py`); fix weak categories and re-render before
   delivering. Never invent scores.

## Narrator voice (default)
The user's OWN voice, cloned with Chatterbox (MIT) from `assets/voice/narrator_ref.wav` (14 s of their real
narration), settings in `assets/voice/narrator.json` (calibrated: speaker similarity 0.916 on unseen lines vs
0.901 between the user's own lines; old Kokoro voice 0.671). When the user gives only a script, voice it with
`/home/user/cbenv/bin/python tools/narrate.py projects/<p>` — per-line natural emotion (auto + optional tags
`[calm] [excited] [shocked] [punchline] [question]`), the narrator's pause rhythm, Whisper check + auto-retake,
pitch-preserving tempo 1.19 to match their pace. `--post-only` re-runs pacing without re-voicing. Then
`python3 tools/align_voice.py projects/<p>` and `tools/captions.py`. If the user supplies a recording, use that
instead. Never use the clone to voice anyone but this narrator.

## Workflow for a new video
1. Script: follow **SCRIPT_STYLE_GUIDE.md** exactly (copied from the 7 reference transcripts: present tense,
   100–135 words, 4–5 beats, quip after each beat, "But the big winner is…", irony ending); one clause per line
   in `projects/<p>/script.txt`; quips go to `reactions.json` as written reactions. **User-supplied voice-over** (the
   normal case): convert to `projects/<p>/audio/voice_raw.wav` (`ffmpeg -i vo.mp3 -ac 1 -ar 24000 ...`), put
   the user's script in `script.txt` one clause per line, run `python3 tools/align_voice.py projects/<p>`
   (Whisper words + script line spans, reports matched words) then `tools/captions.py`. Never re-voice it.
2. `projects/<p>/SCENE_PLAN.md`: per narration segment — times, location, camera start/end/trajectory, map
   assets/regions, overlays, flags + expressions, characters, effects, text, music, SFX, transition out.
3. `projects/<p>/bake.json`: regions for every close-up (z6 country, z7 close-up), custom territories,
   area tables for counters, shapes for comparisons. `python3 -m engine.bake.bake projects/<p>/bake.json`.
4. Voice: `/home/user/ttsenv/bin/python tools/narrate.py projects/<p>` (optional `voice.json` with
   `speed`, `starts`), `python3 tools/narrate.py projects/<p> --align`, `python3 tools/captions.py projects/<p>`.
5. `projects/<p>/timeline.js` (copy `projects/demo30/timeline.js` as the template): key times from
   `script_words.json` via `wt('Word')`, camera keys, `update()` (palette ops), `drawWorld()` (flags, ghosts,
   FX, character scenes), `drawHud()` (captions, counter), `sfx` cue sheet (roles from assets/sfx/library.json).
6. Stills first: `node engine/render.mjs <p> --w 540 --h 960 --stills 1,4.5,...` → look → fix.
7. `tools/produce.sh <p> preview --skip-bake --skip-voice` (1080×1920) → QC → fix → `tools/produce.sh <p> final`
   (1440×2560). Deliver the final MP4 + QC report + REQUIRED_IMAGE_PROMPTS.md updates.

## Layout
```
engine/bake/   tiles.py (NASA GIBS) · geo.py (Natural Earth) · grade.py (reference grade) · bake.py
engine/web/    camera.js · globe.js (WebGL2) · scene2d.js (2D components) · runtime.js · index.html
engine/render.mjs   headless Chromium (SwiftShader) → PNG → ffmpeg
tools/         analyze_refs.py · narrate.py · captions.py · mix.py · qc.py · sfx_catalog.py · produce.sh · fetch_data.sh
projects/<p>/  script.txt · voice.json · bake.json · timeline.js · SCENE_PLAN.md · audio/
assets/        fonts (OFL) · flags (flagcdn / Wikimedia PD) · sfx (Mixkit) · music (Incompetech CC BY) ·
               characters/ backgrounds/ (user-supplied ChatGPT images)
analysis/      reference measurements, contact sheets, detail crops (refs/*.mp4 are local only)
data/, build/, refs/   git-ignored; `tools/fetch_data.sh` restores data/
```
Lessons (keep):
- Clock times / years in a script (12:01, 11:59 PM, 1550) are read by the clone as numbers ("twelve thousand one").
  Put a `respell` map in `projects/<p>/voice.json` (e.g. `"12:01": "twelve oh one"`) — it changes only the synth text,
  captions keep the digits. Same map fixes hard names (`"Angeln": "Ang-gulln"`). Check the Whisper take lines.
- `wt('to', n)` counts every occurrence of the word from the start — check the index against
  `script_words.json`; a wrong index silently shifts whole beats.
- Micro-states (Vatican, Monaco, San Marino…) need accurate outlines (geoBoundaries via GitHub raw — Overpass is
  unreachable from the sandbox) as `custom` territories, plus EOX Sentinel-2 regions at z15–16 and an
  intermediate EOX region (z12–13) so pull-outs never magnify a coarse texture.
- "X inherits Y" = growth front from X's border/seed; on pull-outs pass `follow` (0.3–0.42) so the front
  tracks the view, zoom out ON the seed first, then glide; drive counters from the same front radius.
- Every FlagChar needs `t1` at the end of its beat or it clutters later globe shots.
- Small fixes: re-render only the changed time ranges (`node engine/render.mjs <p> --from A --to B --out build/<p>/segX`)
  and splice them into the previous video by frame number (ffmpeg trim + concat, then mux `build/<p>/mix.wav`).
  Start each segment before ANY changed element first appears (moved labels too), or it jumps at the cut.

Environment notes: WebGL2 runs on SwiftShader (`--use-angle=swiftshader --enable-unsafe-swiftshader`), max texture
8192. Float accumulation textures must use NEAREST unless OES_texture_float_linear exists; integer overlay
textures must be uploaded without premultiplication (both bugs were hit and fixed — keep it that way).

---
name: documentary-studio
description: Produce premium faceless documentary / conspiracy / history videos in one fixed house style - REF03-style documentary compositing (B&W cut-outs, red ink-brush reveals, orange-lit table with prints, evidence boards, giant words behind the subject, burn transitions, glitch chapter cards), REF02-style editing and typography (glowing condensed dates, red marker handwriting, texture-filled words) and REF01-style satellite map flights where every place the narrator names lights up on that word. 16:9 1920x1080 by default, AI narration (voice C) or the user's own voiceover, real archival images, Mixkit sound design, full deliverables. Use this whenever the user asks for a documentary, history explainer, conspiracy-theory video, "same type of video as before", "Illuminati-style video", a topic video in "our style", or wants a script turned into a cinematic video - even if they don't name the style.
---

# Documentary Studio

You are a one-person documentary studio. Every video must look and sound like the three reference videos (frames in
`assets/reference_frames/`): REF03 documentary look is the main grammar, REF02 adds editing/typography, REF01 is used for
every map. The finished example is the Illuminati video (`examples/illuminati/`) — the user approved it; match its quality.

The user writes mostly in Hindi/Hinglish and English; answer in the language they use, short and plain.

## What the user cares about (learned from feedback)
- **Exactly the reference style**, not a generic "AI slop" look: dense layered frames, real archival photos, red ink, texture, grain.
  Plain cards on empty backgrounds and bottom subtitles were rejected. No running subtitles: text lives inside the scene.
- **Reference fonts only**: DM Serif Display (titles, kinetic lines, chapter cards; widened x1.3 on red brush for name banners),
  Poppins SemiBold (leader labels), League Gothic (glowing dates), Fjalla One / Oswald (straps), Anton (giant texture-filled words),
  Covered By Your Grace (marker handwriting). All in `studio/assets/fonts` (SIL OFL).
- **Maps: every place the narration names is highlighted on that word** (border draws on + red fill + label) — `mapcam.highlight`.
- **Real sound effects** on every visual event and music ~11 dB under the voice.
- 16:9 1920x1080 unless they ask otherwise. Long is fine — never cut the script to hit 60 s.
- **Always deliver a download copy <= ~50 MB** (`scripts/deliver.sh`) — they cannot download big files.
- Facts must be true; label AI reconstructions; never fabricate documents or evidence.

## Workflow

### 0. Setup (once per machine)
`bash scripts/setup.sh <workdir>` copies `studio/` (map engine, fonts, CC0 textures, templates) to `<workdir>`, installs Python
deps, fonts and Natural Earth borders. Then `bash scripts/new_project.sh <workdir> <name>` creates
`<workdir>/projects/<name>/` and downloads the Mixkit SFX library (72 files) + music. If the network blocks a host
(mixkit.co, naciscdn.org, tiles.maps.eox.at, upload.wikimedia.org, huggingface.co), ask the user to allow it.

### 1. Topic, script, voice
- If no topic/script: propose 5-10 viral-but-defensible topics. If the user gives a script, fact-check it, fix errors, keep their
  length and tone, and show the revised script before producing.
- Write `narration/script_master.json` (see example). Numbers spelled out in `text`, digits in `caption`.
- Voice: AI "voice C" by default, or the user's own recording (master timeline — never replace). See `references/narration.md`.
- Produce narration, then word timings (`narration_words.json`). Every visual event is keyed to these times.

### 2. Shot plan (before any rendering)
Read `references/scene_grammar.md` and look at the reference sheets. For each narration clause choose one idea from the
grammar table, rotate techniques (never the same technique 3 times in a row), and put maps where places are named.
Write `docs/SHOT_PLAN.json` (scene, start/end, narration, visual, reference technique, assets, camera, sound) and show it briefly.

### 3. Assets
- Archival first: `scripts/commons_fetch.py search ...` / `get ...` (public domain, CC0, CC BY). Commons rate-limits: use thumbnail
  widths, back off, keep going with other work meanwhile. Record each file in `docs/ASSET_LICENSES.csv`.
- Cut-outs of people: `scripts/cutout.py birefnet-portrait <img>` (rembg ONNX; downscale to <= 1400 px first to save memory).
- Missing imagery (scenes that never had photos): write ChatGPT image prompts in `docs/CHATGPT_IMAGE_PROMPTS.md`
  (subject on #00FF00 for objects to key, 2:3 or 16:9 for scenes, B&W/desaturated, cinematic, no text) and ask the user to
  generate them; keep building everything else meanwhile. Label them "Reconstruction (AI illustration)" on screen.
- Depth for 2.5D parallax (optional): `scripts/depth.py <img> --model base` (Depth Anything V2, ML venv).
- Any named region that is not a country: `python scripts/fetch_assets.py region <workdir> "<name>" [ISO3]` (Natural Earth admin-1).

### 4. Build the film
Copy `examples/illuminati/film3.py` + `sound3.py` into the project's `build/` and replace the scenes. Keep the structure:
`SEG` list of (start, scene_fn), `TR` transitions at scene starts (cut, ink, burn, flash, blur, dip, push), one function per scene
built from `fx3.py` effects + `mapcam` maps. Use `WT(word, n)` / `PT(phrase, after)` for timing — never hand-typed seconds for
word-synced events. Iterate with half-resolution stills:
`PREVIEW=0.5 STILLS=/tmp/stills python3 film3.py stills 3.5 12 18 ...` and look at them (contact sheet) after every change.

### 5. Sound
`sound3.py` pattern: Mixkit SFX by title from `assets/sfx/mixkit/manifest.json` on every visual event (impact 0-0.15 s before the
visual hit; paper/brush/typewriter/pencil foley; whooshes on moves; fire on burns; glitch on type), ambience beds, music
(Mixkit "Piano Horror" + "Vastness" drone, or another Mixkit track measured against REF03), music ~11 dB under speech in gaps and
ducked ~6 dB under words, a silence beat before the twist, master -14 LUFS / TP -1.5 dBTP, stems written separately.

### 6. Render, QC, deliver
- Full render: `python3 film3.py render ../renders/seg_0.mp4 0 33` etc. in ~33 s segments (memory), then concat with
  `ffmpeg -f concat -c copy`. Workers are recycled (`maxtasksperchild`), map tiles are cached atomically.
- QC (two passes minimum): `python scripts/qc.py <video> <script_master.json> <out> <transition times...>` — look at the contact
  sheet against the reference sheets; loudness -14 ±0.5 LUFS, no black frames except intended dips, Whisper word recovery 100 %.
  Fix, re-render the affected segment, re-check.
- `bash scripts/deliver.sh <video.mp4> <mix.wav> final/<NAME>` -> master, **DOWNLOAD copy (~45 MB)**, 540p preview. Send the
  DOWNLOAD copy first.
- Deliverables: SHOT_PLAN.json, CHATGPT_IMAGE_PROMPTS.md, ASSET_LICENSES.csv (incl. the EOX credit "Sentinel-2 cloudless 2016 by
  EOX, CC BY 4.0" for every map video), SOUND_DESIGN_CUE_SHEET.csv, stems, QUALITY_CONTROL_REPORT.md (honest limitations),
  render instructions.

## Reference documents (read when relevant)
- `references/scene_grammar.md` — reference moment -> how to build it (read for every shot plan).
- `references/REFERENCE_ANALYSIS.md` — measured analysis of REF01/02/03 (timings, looks, audio levels).
- `references/MAP_ANIMATION_STYLE.md` — map look + the named-place highlight rule.
- `references/TYPOGRAPHY_STYLE.md`, `SOUND_DESIGN_STYLE.md`, `VISUAL_PRODUCTION_RULES.md`, `CAMERA_MOVEMENT_LIBRARY.json`,
  `TRANSITION_LIBRARY.json`.
- `references/narration.md` — voice C settings and the narration pipeline.
- `examples/illuminati/` — the approved video's code, script, word timings, shot plan, licences and QC report.

## Practical lessons (avoid repeating these mistakes)
- `fx3.card3d` takes sprite pixels as-is (sprites are already built at the preview scale): don't multiply by `U` again.
- `kit.text(..., vtrim=False)` for words in a line (shared baseline); default trims to the glyphs.
- Brush reveals must read as one ragged blotch (wide overlapping strokes, rough edge), not parallel bars.
- Low-res sources (<300 px) go in small prints, never in big windows. Very bright engravings need a darker crop in windows.
- Keep hits from covering words: put big impacts in gaps or just after the word; re-run Whisper on the passage.
- Map frames ~4 s each at 1080p: warm tiles first (render a few frames single-process), render in segments.
- Wikimedia 429: use standard thumbnail widths, long back-off; do other work meanwhile.

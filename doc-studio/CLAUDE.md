# DOC-STUDIO — cinematic documentary production system

Benchmarks (permanent): `references/REF01_maps.mp4` (maps), `REF02_editing.mp4` (editing/typography/objects),
`REF03_documentary.mp4` (documentary production; real footage = crop 124,506,476,268). Not committed (mp4 ignored):
re-copy from the user's uploads if a new session starts.

Read before any production: `documentation/` — REFERENCE_ANALYSIS.md, CAMERA_MOVEMENT_LIBRARY.json, TRANSITION_LIBRARY.json,
MAP_ANIMATION_STYLE.md, TYPOGRAPHY_STYLE.md, SOUND_DESIGN_STYLE.md, VISUAL_PRODUCTION_RULES.md.

## Tools in this repo
- `scripts/analyze_reference.py`, `scripts/analyze_transitions.py` — reference/QC analysis (shots, camera motion, audio).
- `scripts/presets.py` — easing (cubic-bezier) + camera presets read from the library JSON.
- `scripts/maps/mapcam.py` — REF01-style map renderer: EOX Sentinel-2 cloudless 2016 tiles (CC BY 4.0, attribute EOX),
  Natural Earth 10m borders, perspective camera (lon, lat, zoom, roll, pitch) with near-plane clipping, territory fills,
  dashed glowing borders, routes, labels, sea labels, 3D stat cards, grain. ~3 s/frame at 960x540 on 4 CPUs (cached tiles).
- Shared compositing engine: `../cinematic-storytelling/src/engine` (linear-light compositing, parallax, keying, clip cache,
  renderer, captions); narration tools: `../cinematic-storytelling/src/audio` (Chatterbox/Kokoro, assembly, alignment, mixer).
- 3D: Blender 4.0.2 (`apt-get install blender`), headless Cycles (`use_denoising=False`) or Eevee with
  `EGL_PLATFORM=surfaceless` + `libegl-mesa0 libgl1-mesa-dri`. Three.js possible via Playwright Chromium (WebGL2/SwiftShader).
- Fonts in `assets/fonts` (register with `cp assets/fonts/* ~/.fonts && fc-cache -f` for cairo).

## Per-video deliverables
SHOT_PLAN.json · CHATGPT_IMAGE_PROMPTS.md · ASSET_LICENSES.csv · SOUND_DESIGN_CUE_SHEET.csv · audio stems ·
QUALITY_CONTROL_REPORT.md · final MP4 + low-res preview · render instructions.
Always also send a download-friendly copy (H.264 1080p, target <= ~50 MB, 2-pass bitrate) - the user cannot download very large files.

## Rules
Every place the narration names is highlighted on the map on that word (see MAP_ANIMATION_STYLE.md, `mapcam.highlight`).
User's recorded voiceover = master timeline (never replaced without permission). No fabricated evidence; reconstructions
labelled. Licences verified per asset. Two QC passes minimum on rendered frames, compared with reference frames.

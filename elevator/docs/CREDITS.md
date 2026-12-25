# The Elevator — credits & production notes

Vertical short (1080x1920, 30 fps, 31.6 s). Script #1 from `fridge-light/docs/SCRIPTS_v3.md`.
Channel branding: **freakclips** (corner watermark, "FREAKCLIPS TOWER" lobby sign, "The Freakclips Times" newspaper,
coffee-cup sleeve, pink neon street signs, logo end card).

## Pipeline
- three.js r187, rendered headless (Chromium/SwiftShader) frame by frame → ffmpeg.
- Lighting: physically based raster — RectAreaLights (ceiling panels, cab, glass entrance), soft spot key placed from the
  camera side, HDRI environment, GTAO ambient occlusion, mild bloom, ACES tone mapping, display grade.
  (three-gpu-pathtracer was benchmarked: ~15 s per sample at 1080p on this CPU-only machine, so per-frame path tracing
  was not feasible here; it can be swapped in on a GPU machine.)
- Motion: real motion capture (CMU), retargeted onto both characters (`src/anim/mocap.js`) with world-rotation transfer,
  root motion scaled to leg length, per-clip ground contact, clip cross-fades, 2-bone arm IK (door, button, cup),
  head aim, and face bones (blinks, eyes, brows, mouth) for Eric (`src/anim/face.js`).
- Narration: the user's own cloned voice (voicekit, Chatterbox) — `voice/gen_takes.py`, `voice/assemble.py`
  (per-line takes, Whisper QC, authored pauses). Mix: `audio/mix.py`.

## Motion capture
The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.
(GLB conversion: Hugging Face dataset `codepawl/cmu-mocap-glb`.) Clips: 105_29, 77_10, 104_56, 113_21, 104_35, 132_45,
115_06, 79_41, 114_05, 104_55, 104_01, 137_28.

## 3D models (Sketchfab, CC-BY 4.0)
| Model | Author | Sketchfab id |
|---|---|---|
| Xander (main character) | xander.dice | ae935d7b05b943b3809c72a781cb074c |
| Eric Rigged 001 (door holder) | Renderpeople | — |
| Old Caffee Vending Machine | gorzi90 | eb605bea59574e43a6abc4109798d36d |
| Classic Park Bench (Low Poly) | berkgedik | 01a5b64427984632bb44242da3813bb1 |
| Folded Newspaper | abdillaamy | 4fc14ea5129b4ea3b34a22844a6f1b3f |
| Monstera Deliciosa Potted Mid-Century plant | ChubbyPanda | 1ab9bf841df04c07b1819be596327629 |
| Antique Wall Clock | 3DGunsmith | 174a3fc826414bfc9693d9b00f43fe57 |
| Tree Animate | Node_Art | f0f9eb5e6c104bbb8e1f41c97019e6f2 |
| Low-Poly Lamp Post | Memorie | c466684e819a4428b6d8ed50537615e4 |
| Low Poly classical New York City homes | 99.Miles | 449d873dcca0409bb73b6b801ff36bed |

## Textures, HDRI, fonts
- PBR textures: ambientCG (CC0) — Tiles074, Marble006, Wood066, Wood049, Plaster001, Metal009, PavingStones070, Concrete034, Fabric026.
- HDRI: Poly Haven "hotel_room" (CC0).
- Fonts (SIL OFL): Anton, Bebas Neue, Pacifico.

## Audio (Mixkit free licence)
- Music: Mixkit track 613 "Kidding Around", kept ~22 dB under the narration and ducked under speech.
- SFX: 2863 elevator tone, 2151 funny fail low tone, 1830 metal button push, 2826 pouring, 3207 soft slurp,
  2379 papers moving, 1534 metallic door sliding, 1492 cinematic whoosh, 1274 fast walking loop, 1227 crickets.

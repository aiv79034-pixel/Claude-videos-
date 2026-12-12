# VISUAL PRODUCTION RULES

## Shot design
1. Every narration clause gets one deliberate visual idea; visual events land within ±0.3 s of their keyword (word-level timestamps).
2. Choose technique per shot: **map** (REF01), **2D/2.5D composite** of archival photos/cut-outs (REF03), **3D/object**
   scene (REF02 vault, dials, models), **typographic statement** (REF02/03). Never the same technique 3 times in a row.
3. Continuous motion: camera drift or object animation in every frame; no static frame > 2 s.
4. Depth in every composite: foreground occluder or contact shadow, subject, mid, background, atmosphere (fog/particles/grain).
5. One accent colour (red) for danger/revelation; gold only for money; other hues only to code map territories.
6. Authentic first: archival photos/footage (public domain / licensed) for real people and events; generated imagery only
   when nothing authentic exists, and never presented as a document or photograph of the real event (label "RECONSTRUCTION"
   when it could be mistaken for evidence).

## Look (grade)
- Base: desaturated (sat 0.25-0.40), mean luma 0.15-0.35, deep blacks, controlled highlights (soft clip at 0.9).
- Grain on everything (σ ≈ 2-3 % in display space), vignette 25-45 %, halftone screen on maps.
- Archival B&W inside colour environments (REF03); red ink, torn paper, wood, metal, paper textures as grounding materials.
- No heavy bloom, no lens flares, chromatic aberration ≤ 1 px, no neon.
- Mobile readability: text contrast ≥ 4.5:1 against its local background; minimum text height 0.022 H (16:9) / 0.018 H (9:16).

## Pacing (measured)
- Map chapters: 7-12 s continuous flights per place, cards every 2-4 s.
- Cut sequences: 1.3-5 s per shot (median 2.8 s); fast inserts 0.2-0.5 s only at climaxes.
- Composited documentary: moves of 1-4 s chained without cuts.

## Technology & hardware (this machine, inspected)
- 4 CPU cores, 15 GB RAM, **no GPU**. Blender 4.0.2 headless works: **Cycles (CPU, no OIDN denoiser → more samples / clamp)**
  and **Eevee** via Mesa software EGL (`EGL_PLATFORM=surfaceless`). Headless Chromium has **WebGL 2** (SwiftShader) for
  Three.js. Python: numpy, OpenCV, scipy, skia-python, cairo, Pillow; faster-whisper; FFmpeg/libx264.
  ML venv (CPU torch): Chatterbox TTS, Kokoro, Depth Anything V2, Real-ESRGAN.
- Pipeline per shot type:
  - Maps → Python map renderer (tiles + GeoJSON + perspective plane + overlay layers), 2D GPU-free.
  - 3D environments/objects (vault, building cross-section, mechanical objects) → Blender Python (Eevee for speed,
    Cycles for hero frames), rendered as EXR/PNG passes with alpha + depth for compositing.
  - 2.5D photo composites → Python compositor (depth maps, inpainting, cut-outs, ink masks).
  - Typography/overlays → skia/cairo/PIL layers composited in linear light.
  - Assembly, grade, grain, encode → Python + FFmpeg (H.264 High, yuv420p, Rec.709 tags, CRF 16-18, AAC 48 kHz).
- Previews at 50 % resolution; finals only after QC stills pass.

## Network / sourcing reality (this environment)
- Reachable: Internet Archive (with allowed storage hosts), Wikimedia Commons (API rate-limited; downloads may 429),
  Mixkit, Natural Earth CDN, NASA GIBS, EOX tiles, Hugging Face, PyPI, Google Fonts (raw GitHub).
- Not reachable: Pexels, Pixabay, Unsplash, Freesound, Poly Haven, ambientCG, NASA images API, LoC, YouTube, Pinterest.
  → request specific hosts when a concrete asset needs them, or provide ChatGPT prompts / ask the user to supply files.

## QC gates (must pass before final)
- Stills of every shot start/middle/end and every transition reviewed; side-by-side with the matching reference frame.
- No placeholder, watermark, black frame, unintended jump, unreadable text, wrong border, unlicensed media.
- Audio: −14 LUFS ±0.5, TP ≤ −1 dBTP, no clipping, Whisper word recovery 100 %.
- Two improvement passes minimum; QUALITY_CONTROL_REPORT.md states remaining limitations honestly.

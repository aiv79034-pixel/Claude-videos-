# Cinematic Storytelling Engine

Reusable production system for premium faceless vertical shorts (1080×1920 by default, 1440×2560 supported; 30 fps, H.264 Rec.709, AAC 48 kHz).
First production: `DREAMS_ALTERNATE_REALITIES_TEST_V1.mp4` ("What If Dreams Are Alternate Realities?").

## Layout
```
CLAUDE.md            production rules + creator decisions (read first)
STYLE_GUIDE.md       visual / typographic / sound standards
STORYBOARD.md        shot-by-shot plan locked to word timings
SHOT_LIST.md         technical shot list (sources, technique, camera, VFX, SFX)
ASSET_REQUESTS.md    ChatGPT image prompts (consolidated)
ASSET_MANIFEST.json  every asset with source URL and licence
QUALITY_REPORT.md    honest QC report of the delivered render
assets/  fonts/ (OFL) · generated/{original,processed,references}/ · footage/original/ · sfx/original/
         fetch_footage.sh / fetch_sfx.sh re-download licensed stock (not committed)
voiceover/ script/ (lines, narration plan, caption phrases) · takes/ · narration.wav · narration_words.json
src/engine/      core (time, easing, Track) · img (linear-light compositing, grade, blur, grain) · clip (footage
                 cache + optical-flow retiming) · parallax (depth 2.5D) · key (chroma) · procedural (fog,
                 particles, light leaks, neural pulses) · render (Shot/Film, motion blur, parallel encode)
src/transitions/ portal.py (zoom_through, light_wipe)
src/captions/    captions.py (phrase-planned word-synced captions, integrated titles)
src/audio/       kokoro_reference_voices · chatterbox_generate · make_narration · assemble_narration ·
                 align_words · mixer
src/tools/       prepare_assets.py (Real-ESRGAN x2, A016 registration) · depth.py (Depth Anything V2)
src/scenes/      dreams.py (the film) · dreams_config.json (placements) · dreams_sfx.json (cue sheet) · assets.py
```

## Environments
- System Python 3.13: numpy, opencv-python-headless, scipy, pillow, faster-whisper (render, mix, alignment).
- ML venv (Python 3.11): torch (CPU), chatterbox-tts, kokoro, transformers, spandrel, opencv-contrib, `setuptools<81`
  (narration, depth, upscaling). Create with `uv venv -p 3.11` and `uv pip install ...`.
- FFmpeg with libx264.

## Producing a video
1. Script → `voiceover/script/<name>.json` (lines). Narration: `make_narration.py` (3 takes/line, Whisper QC) →
   pick takes + pauses in `narration_plan.json` → `assemble_narration.py` → `align_words.py`.
2. Storyboard against word timings; caption phrase plan.
3. Search licensed footage (check licence tier per clip!); write ChatGPT prompts for everything else.
4. Creator images → `assets/generated/original/<ID>_*.png` → `prepare_assets.py` → `depth.py --model base`.
5. Scene file (`src/scenes/<name>.py`) + config + SFX cue sheet.
6. Preview: `RENDER_SCALE=0.5 python3 src/render_film.py <scene> --preview`; inspect stills of every shot and transition.
7. Mix: `python3 src/audio/mixer.py voiceover/narration.wav src/scenes/<name>_sfx.json renders/<name>_mix.wav`.
8. Final: `python3 src/render_film.py <scene> --final` → `output/`.

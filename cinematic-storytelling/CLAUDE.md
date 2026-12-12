# Cinematic Storytelling Engine: production rules (project level)

## Creator decisions (override the original master brief where they conflict)
- **Narration:** Chatterbox TTS male narrator (creator replaced the uploaded recording; that file is not used).
  Voice timbre from Kokoro's synthetic built-in voices used as a Chatterbox prompt, so no real person is cloned.
  Generators: `src/audio/kokoro_reference_voices.py`, `src/audio/chatterbox_generate.py`. Keep the Perth watermark on.
- **No background music (BGM) in the render.** The creator adds music inside Instagram/Shorts.
  The final mix = narration + sound design (SFX, ambience, risers, heartbeat) only.
  Do not duck or leave gaps for music; keep the voice dominant and leave the mix clean so platform music sits under it.
- Captions follow the generated narration's word timings (Whisper word-level alignment).
- **Output resolution: 1080x1920 (1080p vertical)**, creator's choice (overrides the brief's 1440x2560).
  Final renders use RENDER_SCALE=0.75; geometry is resolution independent. Half-res previews: RENDER_SCALE=0.5.
- **No AI upscaling**: generated images are used at their native size (creator's choice). `prepare_assets.py` only
  converts originals to PNG; `--esrgan` exists but is off by default.

## Locked narration (Dreams test)
- Voice: #12 "young British" = Kokoro `bm_fable` reference, Chatterbox exaggeration 0.65, cfg_weight 0.4, temperature 0.75.
- Pipeline: `make_narration.py` (3 takes/line + Whisper QC) -> `narration_plan.json` (take choice + pauses)
  -> `assemble_narration.py` (30.000 s stem, -16 LUFS) -> `align_words.py` (word timings + frames).
- Line spans: `voiceover/narration_lines.json`; word timings: `voiceover/narration_words.json`.
  Change timing only by editing `narration_plan.json` and re-running the last two steps.

## Production rules (every video)
1. Quality over speed. Never ship a placeholder: `scenes/assets.py` stamps missing generated assets as PENDING.
2. Narration first: lock the voice, assemble to the target length without speeding up speech, align words.
   All visual timing reads word times through `WT(word, n)`; never hard-code a time that belongs to a word.
3. Licensing: every asset goes in `ASSET_MANIFEST.json` with source URL and licence. Check the licence TIER per item
   (Mixkit: plain "Free Download" = commercial OK; "720p Personal Use only" = excluded). Stock mp4/mp3 are not committed;
   `assets/fetch_*.sh` re-downloads them.
4. Missing visuals: write consolidated ChatGPT prompts (ASSET_REQUESTS.md format: ID, file, scene, time, purpose,
   prompt, animation plan, dependencies, priority). Ask for green #00FF00 openings / magenta #FF00FF isolation
   when something must be inserted or animated separately. Provide reference frames when continuity matters.
5. Generated stills: `src/tools/prepare_assets.py` (native size, no upscaling) then `src/tools/depth.py --model base`.
   Record measured placements (pupil, vanishing points, door targets) in `src/scenes/<name>_config.json`.
6. Each shot has a motivated camera move and an object-based transition (see STYLE_GUIDE.md §2–3).
7. Honesty: label speculation and illustrations on screen at the moment of the claim; no invented data.
8. Sound: no BGM; cue sheet with an event per cue; −14 LUFS / −1.5 dBTP; Whisper must recover every word from the mix.
9. QC loop: render stills of every shot + every transition at half res, inspect, fix, repeat; then full preview;
   then final. Write QUALITY_REPORT.md honestly (strongest/weakest shots, limitations, compromises).
10. Output spec: 1080x1920 (creator choice; engine also supports 1440x2560), 30 fps, 900 frames for 30 s, H.264 High yuv420p CRF 17, Rec.709 tags, AAC 48 kHz,
    `+faststart`. Captions within the centre 80% width, at ~65% height; nothing important in the bottom 18% or the right 12%.

## Machine notes (this cloud container)
- No GPU: ML runs on CPU (Chatterbox ~30 s/line, ESRGAN ~1–2 min/image, Depth Anything Base ~10 s/image).
- Network: Mixkit, Wikimedia, Hugging Face, PyPI reachable; Pexels/Pixabay/Unsplash/Poly Haven/NASA/Freesound blocked.
- ML venv lives in the session scratchpad (recreate per README if the session restarts).

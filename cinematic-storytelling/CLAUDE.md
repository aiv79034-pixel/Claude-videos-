# Cinematic Storytelling Engine: production rules (project level)

## Creator decisions (override the original master brief where they conflict)
- **Narration:** Chatterbox TTS male narrator (creator replaced the uploaded recording; that file is not used).
  Voice timbre from Kokoro's synthetic built-in voices used as a Chatterbox prompt, so no real person is cloned.
  Generators: `src/audio/kokoro_reference_voices.py`, `src/audio/chatterbox_generate.py`. Keep the Perth watermark on.
- **No background music (BGM) in the render.** The creator adds music inside Instagram/Shorts.
  The final mix = narration + sound design (SFX, ambience, risers, heartbeat) only.
  Do not duck or leave gaps for music; keep the voice dominant and leave the mix clean so platform music sits under it.
- Captions follow the generated narration's word timings (Whisper word-level alignment).

## Locked narration (Dreams test)
- Voice: #12 "young British" = Kokoro `bm_fable` reference, Chatterbox exaggeration 0.65, cfg_weight 0.4, temperature 0.75.
- Pipeline: `make_narration.py` (3 takes/line + Whisper QC) -> `narration_plan.json` (take choice + pauses)
  -> `assemble_narration.py` (30.000 s stem, -16 LUFS) -> `align_words.py` (word timings + frames).
- Line spans: `voiceover/narration_lines.json`; word timings: `voiceover/narration_words.json`.
  Change timing only by editing `narration_plan.json` and re-running the last two steps.

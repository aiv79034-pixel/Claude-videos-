# Cinematic Storytelling Engine: production rules (project level)

## Creator decisions (override the original master brief where they conflict)
- **Narration:** Chatterbox TTS male narrator (creator replaced the uploaded recording; that file is not used).
  Voice timbre from Kokoro's synthetic built-in voices used as a Chatterbox prompt, so no real person is cloned.
  Generators: `src/audio/kokoro_reference_voices.py`, `src/audio/chatterbox_generate.py`. Keep the Perth watermark on.
- **No background music (BGM) in the render.** The creator adds music inside Instagram/Shorts.
  The final mix = narration + sound design (SFX, ambience, risers, heartbeat) only.
  Do not duck or leave gaps for music; keep the voice dominant and leave the mix clean so platform music sits under it.
- Captions follow the generated narration's word timings (Whisper word-level alignment).

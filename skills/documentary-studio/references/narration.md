# Narration (AI voice, "voice C") and word timing

The user chose **voice C**: cold, close British true-crime narrator. It is synthetic: Chatterbox TTS (MIT) prompted with the
Kokoro built-in voice `bm_lewis` (Apache-2.0) as reference, so no real person's voice is cloned.

| Setting | Value |
|---|---|
| reference voice | Kokoro `bm_lewis` (make with `scripts/kokoro_reference_voices.py` -> voices/ref/bm_lewis.wav) |
| exaggeration | 0.30 |
| cfg_weight | 0.38 |
| temperature | 0.70 |
| takes per line | 3 (best = fewest Whisper word errors, then closest to median length) |
| pace | 136-146 wpm (references); gaps 0.25-0.8 s between lines, longer before a twist |
| loudness | stem at -16 LUFS; final mix -14 LUFS |

(Other voices offered earlier: A = deeper US, B = `bm_lewis` with exaggeration 0.45 / cfg 0.32. Ask the user if unsure.)

## Pipeline (ML venv, Python 3.11: `uv venv -p 3.11 && uv pip install chatterbox-tts kokoro soundfile "setuptools<81" faster-whisper`)
1. Script JSON like `examples/illuminati/script_master.json`: `{"title","voice":{ref,exaggeration,cfg_weight,temperature},"lines":[{"id","text","caption"?}]}`.
   Write numbers as words in `text` (the TTS says them right) and as digits in `caption` (used for on-screen text + alignment).
2. `python scripts/make_narration.py script.json voices/ref narration/takes 3`
3. Pick takes + gaps in `narration_plan.json` (see example), then `python scripts/assemble_narration.py narration/narration_plan.json narration/narration`
4. `python scripts/align_words.py narration/narration.wav script.json narration/narration_words.json narration/narration_lines.json`
   -> every word with start/end seconds. **All picture events are placed on these word times** (`WT(word, n)` / `PT(phrase, after)` in film3.py).

If the user supplies their own recorded voiceover, it is the master timeline: never replace it; just align it (step 4).

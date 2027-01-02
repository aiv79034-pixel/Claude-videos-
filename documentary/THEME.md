# UNSEALED — series theme (apply to every episode)

**Format:** 9:16, 1080×1920, 30 fps, ~30 s, H.264 + AAC 48 kHz. No background music (added on the platform).
**Voice:** deep, calm documentary narrator (Chatterbox, Kokoro `bm_lewis` reference, exaggeration 0.5, cfg 0.42).
Tempo lift allowed up to 1.05 to fit 30 s. Every word verified with Whisper; numbers fact-checked in the script JSON.

## Identity
| Element | Rule |
|---|---|
| Palette | archival black `#0A0A0A`, paper `#EDE6D6`, signal red `#D7263D` (only red: claims, redaction accents, brand rule) |
| Title font | Bebas Neue — title card, big statements, numbers |
| Label font | Courier Prime (Bold for stamps) — sources, dates, case lines, photo IDs |
| Caption font | Inter Display Bold, paper colour, red on key words, at 80% height over a lower-third scrim |
| Brand | top-left bug "▌UNSEALED"; title card = UNSEALED + red rule + typed "CASE ### · NAME"; end slate typed |

## Structure (30 s)
1. **Cold open (0–7 s):** strongest motion shot on frame 0 (full bleed), then archive windows; a typed date and one typed number.
2. **Title card (~2 s)** with film-burn in, on the line that turns to the mystery.
3. **Claims (~8 s):** each claim = one shot + red `CLAIM #n` stamp on the key word. Use graphics that *show* the claim (construction lines etc.).
4. **Reframe (~3 s):** redaction-bar statement of the theory in the believers' words.
5. **Evidence (~7 s):** paper-white `EVIDENCE #n` stamps, counters, simple diagram graphics (beam, arrows).
6. **Question (~3 s):** big Bebas question word-by-word, darkened portrait behind; captions hidden; end slate typed.

## Archival rules
- Archival video always in the **archive window** (source label top-left, true date top-right, running timecode, red ARCHIVE dot,
  blurred ambient copy behind). High-res stills go **full bleed** with Ken Burns.
- Every label states the true source/date. Never pass footage off as something else (e.g. training footage is labelled
  "ASTRONAUT TRAINING · EARTH · REAL NASA FOOTAGE"; launch spectators carry the launch date, not the landing date).
- Film treatment on everything: gate weave, flicker, dust, grain (`unsealed.film`). Flash frame on hard cuts; film burn on chapter turns.
- Only public domain / openly licensed material; record every file in `ASSET_MANIFEST.json`.

## Honesty
Present theories as claims ("some believe", CLAIM stamps), then show the documented evidence. No invented quotes, data or documents.

## Pipeline
`voice/script/<case>.json` → `make_narration.py` (3 takes/line) → `<case>_plan.json` → `assemble_narration.py` → `align_words.py`
→ `src/<case>.py` (edit) → `src/<case>_sfx.py` (cue sheet + mix) → `python3 src/render.py <case> --final`.
Archive.org files need their storage hosts allowed in the environment; `src/rangeproxy.py` lets FFmpeg seek inside remote HD masters.

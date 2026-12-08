# Sound design guide (`engine/audio.py`, `voice/narrate.py`)

## Narrator (cloned voice)
- Source: `voice/narrator_source.mp3` (director's clip). Reference prompt: `voice/ref_open.wav` (first 10.2 s, raw).
- Chain (chosen by `voice/voice_lab.py` measurements): Chatterbox **Turbo** -> Chatterbox **voice conversion** to
  the same reference (similarity 0.96) -> ffmpeg **atempo** (WSOLA) to the reference pace -> comma pauses
  -> long-term spectrum EQ match to the source clip. Rubberband/PSOLA pitch shifting was tested and rejected
  (similarity drops to 0.75-0.84).
- Pace targets (measured on the 7 references): 3.2 words/s inside a sentence, 0.52 s between sentences,
  0.30 s at commas -> ~2.6-2.75 words/s overall (refs 2.38-2.77). Approved by the director.
- Captions and word anchors use the SCRIPT text; Whisper only supplies timing (`narration.align_to_script`),
  because Whisper sometimes mishears ("of Central and" -> "substantial in").
- Each line: up to 3 takes, Whisper transcript must match (WER 0), keep the most similar take
  (`lines/report.json`). Write numbers as words, one sentence (or clause ending in a comma) per line.

## Music
- Bed: light playful track around 117 BPM (reference estimate 117.5 BPM, music spectral centroid ~2.6 kHz).
  Default: Mixkit "Happy and All That" (#514, cartoons tag): 117.5 BPM, centroid 2.65 kHz.
- Sits ~7-9 dB under the voice, ducked a further ~6 dB while the narrator speaks; stops dead on
  dramatic turns ("But there's a problem" -> record scratch), re-enters softly.

## SFX (synthesised, original; every cue tied to a visual event)
| event | cue |
|---|---|
| globe -> map dive | `dive` (rising whoosh into a soft thump) |
| map -> globe pull-out | `pullout` (falling whoosh) |
| globe spin / travel | `whoosh` 0.5-0.8 s |
| flag pops in | `pop` (pitch-varied when several) |
| many countries in sequence | `blip` per country, rising pitch |
| territory grows | `grow` for the growth duration |
| counter rolling | `counter` ticks accelerating |
| reveal / punchline | `boom` (+ tiny camera shake) |
| suspense line | `riser` into the reveal |
| comedic stop | `scratch`; comedic bounce `boing`; flag-texture reveal `flap`; achievement `ding` |

## Mix / master
Voice: HPF 75 Hz, -1.5 dB @200 Hz, +2 dB @3.2 kHz, de-esser, 3:1 compressor. Near-mono (tiny side from
music/SFX only, like the references). Two-pass loudnorm to **-14.6 LUFS**, true peak **-1 dBTP**, limiter.

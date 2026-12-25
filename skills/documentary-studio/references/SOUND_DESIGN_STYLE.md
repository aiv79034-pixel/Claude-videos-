# SOUND DESIGN STYLE (benchmarks: all three references)

## Measured from the references
- **Music under every second of narration**; median level in narration gaps is **10.5-11.4 dB below** the median speech level.
- Narration rate 136-146 words/min, dry, close, compressed; no reverb.
- **Impacts:** low-frequency (<90 Hz) hits land **0-0.15 s before** the visual change (REF01 flights/cards), on transition
  frames (REF02 vault reveal 7.9-8.8 s), and on title/chapter reveals (REF03 68-79 s). Clusters (3-6 hits) = a rhythmic
  stinger, not repeated identical booms.
- **Mechanical foley** on object animation (REF02 dial clicks 12.3-12.9 s).
- Music character per mood: REF01 driving hybrid pulse (~88/176 BPM), REF02 sparse tension (~42 BPM pulse),
  REF03 low drone-heavy bed (40 % of energy <150 Hz) with a ~118 BPM pulse. All three avoid melodies that compete with speech.
- Silence/near-silence before revelations: REF03 dips the bed at 63.8 s before the chapter card; REF02 thins out before "the heist of the century".

## Layers (separate stems, always)
1. `narration` — EQ: HPF 80 Hz, −2 dB @ 250 Hz, +2 dB @ 3.5 kHz; de-ess; 3:1 compression; target speech peaks −6 dBFS pre-master.
2. `music` — one licensed score cue per video (or 2 with a deliberate switch at a chapter), ducked 6-9 dB under speech
   via sidechain envelope (attack 30 ms, release 300 ms); automation up in narration gaps, down further on key numbers.
3. `ambience` — room tone / wind / city per location (−30 to −24 dBFS), crossfaded with the picture.
4. `foley` — paper, typewriter, mechanical clicks, metal, footsteps: synced to the frame of the action.
5. `transitions` — whooshes/swishes per camera move (vary samples; never the same whoosh twice in a row).
6. `impacts` — sub hits/booms/risers for revelations, chapters, hero numbers (max 1 per 4-5 s).
7. `textures` — drones, electrical hum, pulses for tension.

## Master
- Integrated **−14 LUFS** (±0.5), true peak ≤ **−1.0 dBTP** (we target −1.5), LRA 4-8 LU.
- Intelligibility check: Whisper must recover every narration word from the final mix (automated in QC).

## Map-specific accents (REF01)
- Flight start: whoosh with low tail; arrival: soft thump. Border draw-on: short airy "scan"/swish. Card swing-in: swish +
  tick. Route draw: rising tone or tape-sweep. Counter: fast digital ticks fading with the ease-out. Dots: soft blips.

## Sources (license-checked per file; record in SOUND_DESIGN_CUE_SHEET.csv + ASSET_LICENSES.csv)
- Reachable from this machine: **Mixkit** SFX & music (Mixkit Free License — commercial OK, no attribution; music tracks
  are under the Mixkit *Stock Music Free License*). Pixabay, Freesound, ZapSplat, YouTube Audio Library are **not reachable**
  from this environment's network policy; when needed, the user downloads them or the hosts are added.
- Never Content-ID-registered music. Synthesised elements (drones, sub hits, risers) can be generated in-house
  (numpy/scipy synthesis) — zero licensing risk, documented in the cue sheet as "generated".

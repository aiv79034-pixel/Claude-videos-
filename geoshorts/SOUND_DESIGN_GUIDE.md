# SOUND_DESIGN_GUIDE.md

## Measured reference master (all 7 identical)
Integrated −14.6 LUFS · true peak −0.5…−1.0 dBTP · LRA 1.8–3.9 LU · near-mono (side −24 dB vs mid) ·
spectrum: sub(<60 Hz) −22…−25 dB, 60–250 Hz −6…−8, 250 Hz–4 kHz −1.6…−2.4, 4–16 kHz −7…−9 (relative band energy).
Speech gaps only 2–5 dB below the overall RMS (music + SFX fill them). Voice: energetic male, F0 median ≈ 160 Hz
with wide variation, 2.4–2.8 words/s.

## Our targets (tools/mix.py)
−14.6 LUFS integrated (the references' value, instead of the initial −14), true peak ≤ −1.0 dBTP, LRA 3–4 LU,
music bed narrowed to 35 % side, voice centred, SFX panned within ±0.3.
Demo30 measured: −14.6 LUFS, −1.0 dBTP, LRA 3.7 LU, gap 4.8 dB below overall.

## Voice chain
Kokoro-82M TTS (Apache-2.0) blend 70 % am_eric + 30 % am_fenrir (pitch-matched: 159 Hz), speed 0.96, lines
anchored to scene windows (`voice.json` → `starts`). Chain: HPF 85 Hz → −2 dB @220 Hz → +2.5 dB @3.2 kHz →
+1.5 dB shelf 9 kHz → de-esser → compressor −21 dB 3.2:1 (4/70 ms, +4 dB) → peak compressor −10 dB 6:1.
Only the narrator speaks (character lines are on-screen text) unless the user asks for character voices.

## SFX — user preference (overrides the table below)
SFX must be subtle and few. Default palette only: `whoosh_soft` (dives / long moves), `whoosh_light` (short moves),
`pop_soft` (first flag of a beat), `boom_soft` (real battles / big events). No cartoon, comedy, tick, riser or trailer-hit
sounds unless the user asks. Mixer: SFX bus low-passed at 7 kHz, dipped 4 dB under the voice, bus loudness −31 LUFS
(voice −17) — `tools/mix.py --sfx-lufs`. About one cue per camera move, ~20–25 cues per minute.

## Music
**User preference (overrides the reference measurement): background music must be quiet — default bed level
`--music-db -35.5` (15 dB lower than the first delivery, music stem ≈ −41 LUFS under a −17 LUFS voice).**

Licensed alternative chosen by measurement (the reference tracks are not identified): **"Local Forecast –
Elevator", Kevin MacLeod (incompetech.com), CC BY 4.0** — chroma correlation 0.98 with the reference bed,
centroid 2584 Hz (ref 2593), 4.7 onsets/s (ref 4.9), 108 BPM. Bed level −23.5 dB re. voice-normalised mix,
ducked −6.5 dB under speech (peak follower 15 ms/300 ms), 2.5 kHz dip −2.5 dB to clear the voice, 0.25 s fade in,
0.9 s fade out, starts at 12 s into the track. Alternatives ranked in `analysis/audio/` notes: Pixel Peeker
Polka (faster) 0.92, Funkorama 0.69, Quirky Dog 0.69. Attribution required in the video description:
`"Local Forecast - Elevator" Kevin MacLeod (incompetech.com) Licensed under Creative Commons: By Attribution 4.0 http://creativecommons.org/licenses/by/4.0/`

## SFX library — `assets/sfx/library.json` (roles → Mixkit files, Mixkit Free License)
globe_air, pop, fill, dive, zoomout, travel, arrive, slide, splash, sparkle, cheer, fall, tick, shock, ghost, land,
meh, riser, final, impact, fire, water_amb, wind_amb, bubble, boing. 575 more catalogued in
`assets/sfx/mixkit/catalog.json` (`tools/sfx_catalog.py <category>` adds more).

## Placement rules (from the references)
| visual event | role | level (dB, cue `g`) | timing |
|---|---|---|---|
| globe→map dive / zoom-through | dive | −6…−7 | whoosh peak on the fastest frame (`lead` −0.25) |
| pull-out to globe | zoomout | −7 | starts with the move |
| long flight | travel | −5 | starts with the move; `arrive` −11 at landing |
| flag / prop appears | pop | −12…−16 | on the pop frame, staggered with the pops |
| country flash → fill | fill | −10 | on the flash |
| reaction (shock, celebrate, unimpressed) | shock / cheer / meh | −12 | on the expression change |
| counter steps | tick | −17 | every visible change, ≤ 3 per second |
| water / ice / fire | splash / sparkle / fire | −9…−14 | on contact |
| reveal / ending | riser → final | −10…−12 | riser ends on the reveal frame |
Never stack more than 2 SFX within 0.15 s, never cover a stressed word with a loud SFX, no SFX just to fill
silence. Cues are declared in the timeline (`sfx` array) so they move with the picture.

## Run
```
python3 tools/mix.py projects/<p> build/<p>/cues.json build/<p>/mix.wav [--music-db -23.5 --duck-db -6.5]
```

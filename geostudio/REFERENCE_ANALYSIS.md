# Reference analysis: the 7 benchmark Shorts

Source: 7 vertical "Imagine that every country on Earth..." Shorts supplied by the director
(480x854, 30 fps, H.264 + AAC 44.1 kHz stereo, 41-51 s). Local copies live in `geostudio/refs/` (gitignored).

Method (all reproducible; scripts in `analysis/`):
- frames extracted every 0.2 s (`refs/fN/`), 1 fps contact sheets, full-res stills around transitions
- `analysis/analyze_video.py`: ORB features + RANSAC similarity transform between frames sampled at 10 fps:
  zoom (ln-scale/s), pan (frame widths/s), roll (deg/s), cut detection (histogram correlation < 0.45),
  globe-vs-map classification (space-gradient corners)
- `analysis/audio_analysis.py`: EBU R128 loudness, true peak, tempo, onsets, spectrum bands, stereo width,
  Whisper word timings, speech vs. gap (music/SFX) levels
- `analysis/timelines.py`: per-video event timeline -> `analysis/out/timelines.md`

## 1. Measured numbers

| ref | dur s | globe share | hard cuts | camera moving | zoom p95 ln/s | zoom max | pan p95 fw/s | roll p95 deg/s | longest still s |
|---|---|---|---|---|---|---|---|---|---|
| r1 flags merge | 49.5 | 0.69 | 1 (to Nepal card) | 0.54 | 1.11 | 10.4 | 0.62 | 15.5 | 9.2* |
| r2 national dish | 43.7 | 0.37 | 1 (to diner) | 0.47 | 1.48 | 6.0 | 0.34 | 7.6 | 3.4 |
| r3 shrink 10 km | 45.5 | 0.32 | 2 (pub) | 0.47 | 0.70 | 4.8 | 0.47 | 9.6 | 3.5 |
| r4 name says | 50.3 | 0.11 | 2 (dinner) | 0.41 | 0.85 | 7.7 | 0.55 | 5.3 | 3.8 |
| r5 seas owned | 44.6 | 0.38 | 2 (beach) | 0.61 | 0.92 | 7.3 | 0.44 | 16.9 | 3.1 |
| r6 stole place | 41.1 | 0.10 | 3 (desert) | 0.70 | 1.77 | 8.1 | 0.79 | 10.8 | 0.6 |
| r7 named after | 50.8 | 0.57 | 1 (Vatican) | 0.40 | 0.62 | 6.2 | 0.47 | 22.5 | 6.6* |

`*` long "still" spans are globe holds where the globe still rotates slowly (feature tracker sees little motion).
Hard cuts are used ONLY to enter/leave the illustrated character scene near the end (and a radial-blur
"zoom-through" hides most of them). Everything else is one continuous camera.

Audio (all 7 are mastered identically):

| | value |
|---|---|
| integrated loudness | -14.5 to -14.6 LUFS (all 7) |
| true peak | -1.0 to -0.5 dBTP (one at +0.3) |
| loudness range | 1.7-3.9 LU (very compressed) |
| stereo | near-mono, side/mid RMS ratio 0.056-0.067 |
| narration pace | 2.38-2.77 words/s overall (mean 2.58); 3.18 words/s inside a sentence |
| pauses | sentence gap median 0.48 s, comma gap 0.34 s; first word at 0.0 s; last word ends 0.3-0.9 s before the end |
| speech vs bed | speech RMS ~-18 dB, gaps (music+SFX) -23.5 to -27.4 dB -> bed ~7-9 dB under the voice |
| music | light playful bed, tempo estimate 117.5 BPM (5 of 7), spectral centroid of the music-only gaps ~2.6 kHz |
| SFX | whooshes on dives/pull-outs (broadband 4-16 kHz bursts), low thumps on landings, pops on flag entries |

## 2. Visual language (frame-by-frame findings)

- **Format/story**: hook line "Imagine that every country on Earth ..." at 0.0 s over a globe; 3-5 "episodes" each
  on one country pair; character-scene punchline at the end (final 4-7 s) with a hard/zoom-blur cut; ends on the last word.
- **Globe**: photoreal Blue-Marble-style Earth, shaded relief + bathymetry, no clouds, slight limb darkening,
  thin cyan atmospheric rim + soft cyan halo. Background: vertical gradient, top (0,67,52) dark teal ->
  bottom (0,28,56) navy, faint sparkle. Globe diameter 80-100 % of frame width, centre ~45 % of height.
- **Map**: same imagery seen top-down ("map" = camera close to the globe). Teal water (39,123,147), shelves lighter,
  deep ocean (0,58,87) with visible ridges; land (95,104,57) natural green, cream deserts, white snow.
  No roads, no labels except story labels.
- **Territories**: flat semi-transparent fills (~80-90 %) that keep the relief visible (pastel purple/mustard/green
  in r3, flag-textured territories in r1/r5/r7, themed textures in r2), thin white outlines; changes start with a
  white/grey silhouette flash; growths are progressive (r3 erosion, r7 Sweden flag spreading over Russia).
- **Flag characters**: 3:2 flags with cloth wave + shading, thin dark outline, soft shadow, googly eyes (white,
  black outline, black pupils), small mouth + brows; small (10-15 % of width), hero shots up to ~35 %;
  pop in with overshoot; speech text above them (white heavy rounded font, black outline, short pointer line).
- **Captions**: white Roboto-like bold, 22 px at 480 w (4.6 %), centre at 80.3 % of height, soft dark shadow,
  2-4 words per chunk, no plate, no word-by-word bounce.
- **Counters (r3)**: serif (Playfair-like) "DAY n / 00:00 / 198 / countries left" stack at top centre, white with shadow.
- **Character scenes**: chibi pawn-shaped dolls (big round head, bell body, thick dark outline, soft cel shading,
  national costume + flag badge) over a real photo background (pub, diner, beach, desert, cathedral, dining room);
  2 characters, waist-up/full-body, bottom-anchored with contact shadows; expressions change per line.

Per-video timelines with every dive/pull-out/cut and the full transcripts: `analysis/out/timelines.md`.

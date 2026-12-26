# QC report

Video: `build/demo30/demo30_1440x2560.mp4`

## Measured categories (score = 100·(1 − err/tol))

| Category | Score |
|---|---|
| Map realism / colour grade | 74 |
| Globe appearance | 75 |
| Typography (captions) | 84 |
| Camera fluidity / rhythm | 92 |
| Audio mix (loudness/peak/LRA/width) | 98 |
| Narration sync (captions) | 88 |

## Measurements

| Probe | Result | Tolerance |
|---|---|---|
| Map colour 15.6s vs R3 11.4s | ocean [ 25.  96. 121.] vs [ 19.  84. 111.] (Δ 9.2); vegetation [78. 97. 48.] vs [73. 90. 37.] (Δ 8.0) | tol 30 |
| Map colour 15.9s vs R3 11.6s | ocean [ 26.  96. 121.] vs [ 20.  84. 111.] (Δ 9.3); vegetation [78. 97. 48.] vs [73. 90. 37.] (Δ 7.7) | tol 30 |
| Map colour 4.75s vs R1 0.0s | ocean [ 37. 117. 143.] vs [ 33. 111. 135.] (Δ 6.1); vegetation [87. 99. 54.] vs [ 99. 105.  58.] (Δ 7.0) | tol 30 |
| Globe | halo-disc R/w 0.526 (ref 0.552), cy/h 0.499 (ref 0.503), bg top [ 0. 64. 50.] (ref [0 66 51]), bottom [ 0. 28. 55.] (ref [0 29 57]) | tol 25 |
| Captions | text band y 677-697 (ref 677-695), centre x 240 (ref 240) | tol 20 px |
| Camera | moving 44% (ref 24-42), moves/10s 5.0 (ref 2.6-6.1), median move 0.60s (ref 0.43-1.03), longest still 5.0s | tol: 1.5 range-widths |
| Audio | -14.5 LUFS (ref -14.6), TP -1.1 dBTP (ref -0.5..-1.0), LRA 2.9 (ref 1.8-3.9), side-mid -24.5 dB (ref -23..-25) | tol 40 pts |
| Caption sync | mean |caption start - word start| = 30 ms | tol 250 ms |

## Visual review (judged against `qc/compare.jpg`, not auto-scored)

Verdicts from `qc_compare.jpg` (ours vs equivalent reference frames) and playback — no numbers invented:

| Category | Verdict |
|---|---|
| Flag appearance | Matches the reference construction (3:2 outlined flag, googly eyes, brows, noodle arms, wave, shadow, pops, speech labels). Ours are kept smaller on wide views; the references use larger flags on close-ups (0.4 w). |
| Character consistency | Not testable yet — painted characters/backgrounds are pending from ChatGPT (REQUIRED_IMAGE_PROMPTS.md). 24–27 s uses the map fallback. |
| Transition quality | Globe→map dive and map→globe pull-outs show real sphere curvature + radial blur like R2 40.5; the Genoa→Japan flight is one continuous van Wijk move over the globe. No plain cuts. |
| Music similarity | Licensed bed chosen by measurement (chroma 0.98, centroid 2584 vs 2593 Hz). Not the original track (not identified). |
| Sound design | Whoosh on every dive/pull-out, pops on every flag, fill/tick/splash/fall/shock accents on the matching frames; voice stays dominant. |
| Weakest point | The true-size comparison (20–24 s) reads but is small: Japan's remnant and Switzerland occupy little of the frame and the camera is still moving at 22.6 s. Next iteration: hold closer (span ~900 km) for 0.8 s. |

Iteration log: pass 1 → map colour 47, audio 55 (maps lit like a globe; stereo too wide); pass 2 (flat-lit maps, softer fills, stronger zoom blur, near-mono master) → 54 / 98; pass 3 (content-matched colour probe, ocean grade +, exposure 1.04) → map colour 74.

# QC report

Video: `build/smallest/smallest_1440x2560.mp4`

## Measured categories (score = 100·(1 − err/tol))

| Category | Score |
|---|---|
| Map realism / colour grade | 85 |
| Globe appearance | 88 |
| Typography (captions) | 76 |
| Camera fluidity / rhythm | 100 |
| Audio mix (loudness/peak/LRA/width) | 100 |
| Narration sync (captions) | 87 |

## Measurements

| Probe | Result | Tolerance |
|---|---|---|
| Map colour 17.0s vs R3 7.4s | ocean [ 24.  97. 122.] vs [ 26.  93. 115.] (Δ 4.4); vegetation [ 87. 103.  55.] vs [ 96. 104.  52.] (Δ 4.4) | tol 30 |
| Globe | halo-disc R/w 0.543 (ref 0.552), cy/h 0.499 (ref 0.503), bg top [ 0. 64. 50.] (ref [0 66 51]), bottom [ 0. 28. 55.] (ref [0 29 57]) | tol 25 |
| Captions | text band y 677-698 (ref 677-695), centre x 240 (ref 240) | tol 20 px |
| Camera | moving 38% (ref 24-42), moves/10s 4.7 (ref 2.6-6.1), median move 0.72s (ref 0.43-1.03), longest still 4.8s | tol: 1.5 range-widths |
| Audio | -14.6 LUFS (ref -14.6), TP -1.2 dBTP (ref -0.5..-1.0), LRA 2.1 (ref 1.8-3.9), side-mid -23.6 dB (ref -23..-25) | tol 40 pts |
| Caption sync | mean |caption start - word start| = 33 ms | tol 250 ms |

## Visual review (judged against `qc/compare.jpg`, not auto-scored)

Flag appearance, character consistency, transition quality, music similarity, sound design, overall quality.

## Visual review (review_sheet.jpg, judged — no invented numbers)
| Item | Verdict |
|---|---|
| Story beats | Every named country gets flash → fill and a growth front from the smaller neighbour; counters follow the visible fronts. |
| Micro-states | Monaco and Vatican shown at real outline (geoBoundaries) on 10 m Sentinel-2 imagery; Central Park true-size comparison. |
| Transitions | Dives, pull-outs anchored on the seed, continuous flights; no plain cuts. |
| Known minor issues | Missile arcs read small on the globe framing; the Italy region's land is slightly darker than the surrounding imagery (visible as a faint rectangle at ~47.6 s); the ending character scene is pending ChatGPT art (map fallback used). |

Iteration log: render 1 map colour 3 (oceans over-bright after the seam fix) → global ocean mapping fitted to three reference seas → 85.

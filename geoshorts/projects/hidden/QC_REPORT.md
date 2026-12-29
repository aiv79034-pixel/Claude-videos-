# QC report

Video: `build/hidden/hidden_1080x1920.mp4`

## Measured categories (score = 100·(1 − err/tol))

| Category | Score |
|---|---|
| Map realism / colour grade (unmatched content) | 65 |
| Globe appearance | 80 |
| Typography (captions) | 76 |
| Camera fluidity / rhythm | 100 |
| Audio mix (loudness/peak/LRA/width) | 100 |
| Narration sync (captions) | 85 |

## Measurements

| Probe | Result | Tolerance |
|---|---|---|
| Map colour (unmatched) | ocean [ 22.  87. 112.] vs ref [ 31. 108. 132.] (Δ 16.9); vegetation [ 89. 102.  55.] vs ref [ 97. 104.  57.] (Δ 4.4) | tol 30 |
| Globe | halo-disc R/w 0.572 (ref 0.552), cy/h 0.499 (ref 0.503), bg top [ 0. 64. 50.] (ref [0 66 51]), bottom [ 0. 28. 55.] (ref [0 29 57]) | tol 25 |
| Captions | text band y 677-698 (ref 677-695), centre x 240 (ref 240) | tol 20 px |
| Camera | moving 33% (ref 24-42), moves/10s 4.4 (ref 2.6-6.1), median move 0.62s (ref 0.43-1.03), longest still 3.2s | tol: 1.5 range-widths |
| Audio | -14.6 LUFS (ref -14.6), TP -1.1 dBTP (ref -0.5..-1.0), LRA 3.4 (ref 1.8-3.9), side-mid -45.1 dB (ref -23..-25) | tol 40 pts |
| Caption sync | mean |caption start - word start| = 38 ms | tol 250 ms |

## Visual review (judged against `qc/compare.jpg`, not auto-scored)

Flag appearance, character consistency, transition quality, music similarity, sound design, overall quality.

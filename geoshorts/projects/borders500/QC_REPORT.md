# QC report

Video: `build/borders500/borders500_1080x1920.mp4`

## Measured categories (score = 100·(1 − err/tol))

| Category | Score |
|---|---|
| Map realism / colour grade | 57 |
| Globe appearance | 88 |
| Typography (captions) | 76 |
| Camera fluidity / rhythm | 100 |
| Audio mix (loudness/peak/LRA/width) | 100 |
| Narration sync (captions) | 87 |

## Measurements

| Probe | Result | Tolerance |
|---|---|---|
| Map colour 15.6s vs R1 0.0s | ocean [ 19.  81. 106.] vs [ 33. 111. 135.] (Δ 24.4); vegetation [ 96. 105.  60.] vs [ 99. 105.  58.] (Δ 1.5) | tol 30 |
| Globe | halo-disc R/w 0.543 (ref 0.552), cy/h 0.499 (ref 0.503), bg top [ 0. 64. 50.] (ref [0 66 51]), bottom [ 0. 28. 55.] (ref [0 29 57]) | tol 25 |
| Captions | text band y 677-698 (ref 677-695), centre x 240 (ref 240) | tol 20 px |
| Camera | moving 32% (ref 24-42), moves/10s 4.8 (ref 2.6-6.1), median move 0.57s (ref 0.43-1.03), longest still 5.7s | tol: 1.5 range-widths |
| Audio | -14.6 LUFS (ref -14.6), TP -1.0 dBTP (ref -0.5..-1.0), LRA 2.3 (ref 1.8-3.9), side-mid -23.0 dB (ref -23..-25) | tol 40 pts |
| Caption sync | mean |caption start - word start| = 33 ms | tol 250 ms |

## Visual review (judged against `qc/compare.jpg`, not auto-scored)

Flag appearance, character consistency, transition quality, music similarity, sound design, overall quality.

# QC report

Video: `build/borders500b/borders500b_1080x1920.mp4`

## Measured categories (score = 100·(1 − err/tol))

| Category | Score |
|---|---|
| Map realism / colour grade (unmatched content) | 70 |
| Globe appearance | 81 |
| Typography (captions) | 0 |
| Camera fluidity / rhythm | 97 |
| Audio mix (loudness/peak/LRA/width) | 100 |
| Narration sync (captions) | 86 |

## Measurements

| Probe | Result | Tolerance |
|---|---|---|
| Map colour (unmatched) | ocean [ 23.  90. 115.] vs ref [ 31. 108. 132.] (Δ 14.4); vegetation [ 90. 102.  56.] vs ref [ 97. 104.  57.] (Δ 3.8) | tol 30 |
| Globe | halo-disc R/w 0.533 (ref 0.552), cy/h 0.500 (ref 0.503), bg top [ 0. 64. 50.] (ref [0 66 51]), bottom [ 0. 28. 55.] (ref [0 29 57]) | tol 25 |
| Captions | text band y 658-718 (ref 677-695), centre x 240 (ref 240) | tol 20 px |
| Camera | moving 25% (ref 24-42), moves/10s 3.9 (ref 2.6-6.1), median move 0.40s (ref 0.43-1.03), longest still 4.9s | tol: 1.5 range-widths |
| Audio | -14.6 LUFS (ref -14.6), TP -1.2 dBTP (ref -0.5..-1.0), LRA 2.6 (ref 1.8-3.9), side-mid -46.8 dB (ref -23..-25) | tol 40 pts |
| Caption sync | mean |caption start - word start| = 34 ms | tol 250 ms |

## Visual review (judged against `qc/compare.jpg`, not auto-scored)

Flag appearance, character consistency, transition quality, music similarity, sound design, overall quality.

## Notes (manual review)
- Typography 0 is a probe artefact: the probe counts every near-white pixel in rows 640-740 (of 854) as caption text.
  From 6 s to 30 s the white parts of the Cross of Burgundy, Polish, Danish and Swedish fills, Alpine snow and
  desert sit in that band (measured per second: band 640-739). Frames with only the caption measure 677-698,
  i.e. the same placement as the earlier videos (score 76-84). Caption crops at 7.5/15.5/21/25.5/28.5 s checked: readable.
- Fixed after the first render: BELARUS and MADRID PRISON labels were white-on-white; moved onto red / sea.

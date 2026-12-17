# langworld QC (1920x1080, 3:30)

| Category | Score |
|---|---|
| Map realism / colour grade (unmatched content) | 37 |
| Globe appearance | 30 |
| Typography (captions) | 0 |
| Camera fluidity / rhythm | 64 |
| Audio mix (loudness/peak/LRA/width) | 100 |
| Narration sync (captions) | 87 |
| Probe | Result | Tolerance |
|---|---|---|
| Map colour (unmatched) | ocean [18. 72. 95.] vs ref [ 31. 108. 132.] (Δ 28.6); vegetation [85. 94. 52.] vs ref [ 97. 104.  57.] (Δ 9.2) | tol 30 |
| Globe | halo-disc R/w 0.516 (ref 0.552), cy/h 0.491 (ref 0.503), bg top [ 6. 70. 67.] (ref [0 66 51]), bottom [ 6. 42. 70.] (ref [0 29 57]) | tol 25 |
| Captions | text band y 640-729 (ref 677-695), centre x 240 (ref 240) | tol 20 px |
| Camera | moving 16% (ref 24-42), moves/10s 2.3 (ref 2.6-6.1), median move 0.43s (ref 0.43-1.03), longest still 11.3s | tol: 1.5 range-widths |
| Audio | -14.6 LUFS (ref -14.6), TP -1.1 dBTP (ref -0.5..-1.0), LRA 2.1 (ref 1.8-3.9), side-mid -46.1 dB (ref -23..-25) | tol 40 pts |
| Caption sync | mean |caption start - word start| = 33 ms | tol 250 ms |

Notes (honest):
- qc.py is calibrated on the 9:16 reference Shorts: its caption-band, globe-size and background probes measure fixed
  portrait positions, so Typography 0 / Globe 30 are format mismatches (16:9 captions sit at 88.5 % H by design), not defects.
- Camera: first full render had a 20.7 s near-still cold open + 5 s still on the Spanish-speakers chart; added push-in/rotation
  drift and re-rendered only 0–23.5 s and 65–80 s (spliced by frame). Longest still now 11.3 s (globe slow-drift beats).
- Audio: voice -17 LUFS, SFX -31 LUFS, music bed (Kevin MacLeod, CC BY) -35.5 dB → -40 LUFS; master -14.6 LUFS / -1.1 dBTP.
- Manual review of ~70 stills: flags fitted per country, Romansh valleys (bake fix), Vatican EOX close-up, reaction framing.

## v2 (2026-12-17) — narration fix
User: times were spoken as numbers ("twelve thousand one"). Added `respell` in voice.json (12:01 → "twelve oh one",
11:59 PM → "eleven fifty-nine P.M.", 1550 → "fifteen fifty"), re-voiced lines 0, 6, 10, 11, 18, 35, 51, 58 only,
re-assembled reactions, re-aligned, full re-render (all timings shifted). Duration 3:28.
| Camera fluidity / rhythm | 65 |

| Audio mix (loudness/peak/LRA/width) | 100 |

| Narration sync (captions) | 87 |

| Camera | moving 16% (ref 24-42), moves/10s 2.3 (ref 2.6-6.1), median move 0.43s (ref 0.43-1.03), longest still 20.5s | tol: 1.5 range-widths |

| Audio | -14.6 LUFS (ref -14.6), TP -1.1 dBTP (ref -0.5..-1.0), LRA 2.1 (ref 1.8-3.9), side-mid -46.6 dB (ref -23..-25) | tol 40 pts |

| Caption sync | mean |caption start - word start| = 33 ms | tol 250 ms |

Camera probe reports longest still 20.5 s; a frame-difference scan (4 fps, threshold 1.2) finds no still run >= 3 s —
the probe counts the slow globe drift as still.

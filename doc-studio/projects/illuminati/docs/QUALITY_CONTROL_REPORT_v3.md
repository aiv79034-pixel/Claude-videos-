# QC REPORT — The Illuminati v3 (16:9, 1920x1080, 30 fps, 98.0 s)

Deliverables: `final/ILLUMINATI_v3_16x9_1080p.mp4` (H.264 High CRF 18, Rec.709; AAC 256k) + `final/ILLUMINATI_v3_preview_540p.mp4`.
Rebuilt after user feedback ("must look exactly like the references"): REF03 documentary grammar + REF02 editing/type, REF01 maps.

## Re-analysis of the references (this pass)
- REF03 (1 fps contact sheets, 0-81 s) and REF02 (2 fps, 0-30 s) re-inspected frame by frame; fonts identified from zoomed crops
  (DM Serif Display, widened DM Serif on red brush, Poppins leader labels; League Gothic glowing dates, Fjalla/Oswald straps,
  Anton texture-filled words, rough marker handwriting). REF03 has no subtitles -> v3 has none; text lives in the scene.
- Talking-head examples (REF04/REF05) excluded as references, per the user.
- Music: REF03's music-only tail (64-81 s) measured (78 % energy < 150 Hz, centroid 752 Hz); Mixkit 'Piano Horror' was the closest
  of 20 candidates, layered over the 'Vastness' drone.

## Technical checks
| Check | Result |
|---|---|
| Duration / frames | 98.000 s, 2940 frames, video = audio |
| Loudness | -14.2 LUFS integrated, true peak -1.3 dBFS (AAC), WAV master -1.5 dBTP |
| Music vs speech | 11.2 dB under speech in gaps, ducked a further ~6 dB under words |
| Intelligibility (Whisper small.en) | 227/228 on the full mix; the one miss ('ranks') fixed by moving the impact after the word, re-verified on the passage |
| Black frames | only the final fade (97.6-98.0 s) |

## Improvement passes
1. Effects test frame: brush strokes read as parallel bars -> merged into one ragged blotch; glowing date letter-spacing fixed; serif baseline fixed.
2. Stills 0-23 s: kinetic words missing (timing lookup) -> phrase-based timing; pixelated emblem window -> print card; washed-out church window -> real image; satellite close-up replaced by Merian's 1632 Ingolstadt engraving (REF02 city-map look).
3. Stills 25-55 s: prints/sheet at half size (double scale) fixed; blinds softened; rank labels kept in frame; Knigge print cropped.
4. Stills 56-96 s: magnifier now tracks the pyramid's eye; book prints moved clear of the kinetic line; church window uses the Pius VI portrait.
5. Full-res render: tile-cache race and network reset fixed in mapcam (atomic writes + retries); worker memory leak fixed (worker recycling); 0.5 s dark gap at 20.1 s reduced.

## Honest limitations
- Owl medallion and forest meeting are AI illustrations (labelled "Reconstruction" where it could be mistaken for evidence).
- The 18th-century owl emblem exists online only at 180 px, so it is used as a small print.
- The Bavaria slab in the opening is the modern state outline, used as a stylised shape (no 1776 border is claimed).

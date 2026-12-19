# QUALITY CONTROL REPORT — "The Illuminati" (9:16, 98.0 s)

Deliverable: `final/ILLUMINATI_9x16_1080p.mp4` (H.264 High, 1080×1920, 30 fps, yuv420p, Rec.709 tags, CRF 18;
AAC 256 kb/s 48 kHz) + `final/ILLUMINATI_preview_540p.mp4`.

## Technical checks (final file)
| Check | Target | Result |
|---|---|---|
| Resolution / fps / duration | 1080×1920, 30 fps, = narration (98.0 s) | 1080×1920, 30/1, 2940 frames, 98.000 s video = 98.000 s audio |
| Integrated loudness | −14 LUFS ±0.5 | −14.1 LUFS |
| True peak | ≤ −1 dBTP | −1.5 dBTP in the WAV master; −1.3 dBFS after AAC encode |
| Loudness range | 4–8 LU (shorts tolerate less) | 2.8 LU (dense, speech-led mix; intentional for phone playback) |
| Music vs speech | ~11 dB under speech in gaps, ducked under speech | music median 11.7 dB under speech in gaps, 14.4 dB under while speaking |
| Intelligibility | Whisper recovers 100 % of words | small.en recovers **228 / 228 (100 %)** narration words from the final mix |
| Black frames | only intended dips | intended only: 33.0 dip, 55.5 silence beat, 81.9 dip, 97.5 fade-out (v1 had an unintended 0.97 s near-black at 28.5 — fixed in v2) |
| Watermarks / placeholders | none | none |
| Licences | every asset verified | see ASSET_LICENSES.csv (all PD / CC0 / CC BY 4.0 / OFL / Mixkit / original) |

## Factual / ethical checks
- Every claim matches the verified research: founded 1 May 1776 in Ingolstadt (Bavaria) by Adam Weishaupt, professor of
  (canon) law; code names Spartacus / Philo (Knigge) / Cato (Zwackh); owl of Minerva emblem; membership est. 2,000–4,000
  (shown as "2,000+ · est. 2,000–4,000"); Goethe shown as "REPORTEDLY"; bans by Elector Karl Theodor (edicts 22 June 1784,
  2 March 1785, typed on screen); Barruel and Robison 1797; Great Seal 1782, on the $1 bill since 1935.
- AI images are labelled on screen ("ILLUSTRATION", "RECONSTRUCTION · AI ILLUSTRATION"); the code-name sheet is labelled
  "Illustration — not an original document". The Barruel scan is the 1803 Hamburg edition and is credited as such.
- Map: modern borders are NOT drawn as 1776 territories — only pins and labels ("Electorate of Bavaria") are used.
- Dollar bill shown in B&W, rotated and cropped (not a faithful reproduction).

## Improvement passes (on rendered frames)
**Pass 1 — 540×960 stills of every shot (0–57 s):** banner sublines collided with the captions → straps moved up (0.672 H);
forest 2.5D showed a blue edge strip at the bottom during the dolly → zoom 1.1 and re-centred; "→" glyph missing in
Courier Prime (rendered as a box) → em-dash; "Spartacus" ran off the sheet → re-laid; MYTH/FACT stamps overlapped
captions → raised; duplicate on-screen text in the silence beat removed.
**Pass 2 — stills 57–98 s:** Barruel/Robison labels were covered by the other book → smaller cards, new layout; red
"ALMOST EVERYTHING" unreadable over Greenland → top scrim on all map shots; THE MUSIC INDUSTRY sat on top of the owl and the
captions → now behind the medallion, owl raised; "THE IDEA" was mostly hidden by the owl → moved above it; dollar strap
subline unreadable → shadowed sublines; "NOT ILLUMINATI" stamp lost on the green bill → solid red strap; global caption
scrim added for readability; music was 17 dB under speech in gaps → raised 6 dB (now 11.7 dB), SFX −2 dB.
**Pass 3 — full-resolution final (v1), frames at every transition + black-frame detection:** 0.97 s near-black at the
start of the ranks shot → brighter planks + tiers start earlier (28.45 s); empty table for 0.27 s at 41.0 → card lands
earlier; sound cues moved with the picture. Re-rendered as v2.

## Comparison with the references
- REF03 (main style): red ink-brush reveals, archival prints dropped on wood, red name straps, serif chapter titles,
  giant words behind the subject (ILLUMINATI / REVOLUTIONS / THE IDEA), B&W archival inside a warm dark grade — all present.
- REF01 (maps): desaturated satellite plane with halftone, perspective camera, settle-eased flights (world → Bavaria,
  Bavaria → Paris), pulsing pins, 3D swinging stat card, dashed route — all present.
- REF02: typed and handwritten document, stamps, macro push into an object (the dollar's eye).

## Known limitations (honest)
- Only one authentic owl emblem source exists online at low resolution (180 px); it is shown small as an engraving card.
- Robison's title page could not be fetched (Wikimedia rate limit); the authentic signed dedication page (1797) is used.
- The ChatGPT forest image is 1024×1536; at 1080×1920 with parallax it is slightly soft (acceptable at night exposure).
- Music is original synthesis (drone/pulse/pad) — safe and on-style, but simpler than a composed score. A licensed
  dark-ambient track can be dropped into `stem_music` and re-mixed with `build/sound.py`.
- Map frames are rendered without motion blur (camera moves are slow enough; whip transitions carry their own blur).

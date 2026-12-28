---
name: landmap-shorts
description: Clubs or countries that own land Shorts (9:16), matched frame by frame to the user's reference "Only Two NFL Teams Still Own America" (Stalemate State, asked 2026-12-28) - dark teal satellite map, coloured lands with real logos in white circles, score cards, light sweeps when land changes owner, one smooth GeoGlobeTales camera without any cut, night map, real kits, 118 BPM pulse music with full stops. Use for land map, territory, "team loses its land", football or league map videos, or when the user says "UCL wali video jaisi".
---

# Land map Shorts

Work inside `geoshorts/`. Copy `projects/uclmap` (timeline, `data.py`, `caps.py`, `tighten.py`, `bake.json`). Kit: `engine/web/turf.js`.
Reply in simple Hinglish, scripts in English. Upload text goes to the channel GEOVEXIA (`projects/uclmap/YOUTUBE.md` is the pattern).

## User's rules for this style (2026-12-28)
- "GeoGlobeTales wali hi videos banani hain, bas visuals thode is reference jaise": VISUALS (coloured land, logos, score cards, sweeps, night map) from the reference,
  CAMERA and TRANSITIONS from `../globetales-shorts/SKILL.md`. One unbroken camera from first to last frame: NO cuts, no blur rushes, no opening in a stadium,
  no 3D scenes (user, 2026-12-28).
- The stadium dives DO belong in the middle ("closest to its stadium", "they don't have Barcelona"; the user asked for them back): GeoGlobeTales zoom with tilt 21, 1.25-1.75 s
  in, 1.25-1.6 s out to the next place, no cut, no blur, high quality. That needs photos for every height: eox z11 + z13, aerial z16 + z18 + z19 (`projects/uclmap/bake2.json`). Start of the video: Open straight on the map with the action running.
- Real logos and REAL kits: never draw a shirt. Take the current season's kit photo and cut it out (`G.kit`). Check the season and home/away in the article.
- Name big clubs in the narration. Script order and rhythm follow the reference; every fact comes from the results data, never from memory.
- Render in 4 parts at once (about 1.1 s per frame each, 10 GB memory). Nothing heavy beside it (a bake at the same time killed 2 parts), and only 3 at once when stadium photos are loaded.
- Never commit logos, kit photos or the voice recording (public repo): `assets/logos/` and `projects/uclmap/audio/*.wav` are git-ignored.

## Narrator voice (user, 2026-12-28: "A sahi h")
Cloned UCL narrator with Chatterbox: `geoshorts/tools/voiceclone/README.md`, one command `say.py`. Never stretch it. Script first, then let the user hear the voice, then the video.

## Measured on the reference
- Camera: `G.glide(keys, rolls, END)` = 65 deg lens, tilt 6 on the whole map and 14-20 on close views, flights of 1.3 s, roll a separate curve that never stops (-10 to +9).
  The reference itself is flat and has 4 hard cuts; the user does not want them.
- Lands: one list of phases `PH` with 0.6 s blends (`layer`), so land never blinks out between two beats. Never draw a beat's land in its own if-block.
- Land: own colour with the ground showing through, white edge. New owner = white light band from left to right, 0.4 s; the badge swaps in the middle.
- Order of a beat: card (date, logo, winner yellow, loser white, logo) -> sweep -> "N territories". Lands that do not matter fade to 28 %.
- Text: Montserrat 800/900, letters fade in one by one, tilt -2.6 deg, slight arch. Captions Roboto 600, 54 px at 0.7125 H, 2-4 words.
- Dark blue at the top and the bottom (`G.shade`), Night map (city lights) for "has nothing" moments.
- A name on the map must stay at least 0.9 s, so start it before its word if the next move comes early.

## Sound (measured with the voice removed)
- Music about 20 dB under the voice, 118 BPM: soft bass pulse, plucks, light ticks. Full stop of 0.4-0.7 s before each punch line, then the beat returns on the first word: `tools/bed_stops.py`. Closest free track of 138 compared: Mixkit 364 at speed 0.913.
- Long soft whoosh only on big camera moves, quiet clicks for logos, hits only on 4-5 punch lines.
- `tools/mix.py P build/P/cues.json out.wav --music bed.wav --music-offset 0 --music-db -35 --duck-db -1.5 --sfx-lufs -33`

## Checks
Owners after the last game must equal `own` (the timeline throws if not). Contact sheet at 2 frames a second, odd/dark/still frame check, short labels, captions against the script.

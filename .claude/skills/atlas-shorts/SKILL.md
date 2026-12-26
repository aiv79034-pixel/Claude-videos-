---
name: atlas-shorts
description: Map-puzzle Shorts (9:16) in the look the user asked to match on 2026-12-26 (their reference channel "Stalemate State", e.g. "I Bet You Can't Color Europe With Just 4 Pencils") - pencil-hatched paper map that opens into a teal satellite map, a real hand with a pencil drawing the route, red/blue countries with white glowing edges, yellow numbers, one gliding camera. Use for "I bet you can't..." map puzzles, "pencil wali video", or when the user names Stalemate State or the atlas style. The older geoflow-shorts style stays available and unchanged.
---

# Atlas Shorts (map puzzle style)

Work inside `geoshorts/`. Copy `projects/oneline` (first video of this style). Kit: `engine/web/atlas.js`.
Voice, mixing and rendering tools are the same as in `../geoflow-shorts/SKILL.md`. Reply in simple Hinglish; scripts in English.

## What is measured and what is not
YouTube served only 3 still frames per video (99 frames, 33 videos). MEASURED from them: map imagery and colours, tilt, roll,
fonts, sizes, caption position, fill/edge/shadow look, and that fills wipe in with a soft edge and text fades in place.
NOT measured: camera speed and easing, animation durations, SFX, music. Those are our own choices. If the user uploads the real
clips, measure them frame by frame and update this file. Never tell the user the motion is a 100% match before that.

## Look (measured)
- Map: NASA GIBS Blue Marble (`source` default) through `"grade": {"lut": "assets/grade/mapclean.json"}` in bake.json.
  It is the same imagery as the reference; the transform was fitted on two frames (median error 3.6-5/255 sea, 7-8/255 land).
- Projection flat Mercator (`flat: true`), tilt about 14 deg, roll between -4.5 and +4.5 deg.
- Vignette `vigTB [0.54, 0.83]`; borders thin blue-white. `params.dim` 0.22 darkens the rest of the map on close-ups.
- Paper map (`params.paper`): sea (139,197,211) with diagonal pencil hatching, land (224,216,194), dark thin borders, faint grid.
- Highlight: colour floods from one point (soft edge), white edge, glow in the fill colour, drop shadow. Now = red #d5101f,
  already done = blue #0b7fb8. Change colour in place with a `[[time, colour], ...]` list, so a country never goes bare.
- Names: Title Case, Libre Franklin 800, white, dark drop shadow, turned with the map. Numbers: Montserrat 900 yellow #ffea00.
  Stat = yellow number + white word + hand-drawn yellow underline ("1 line").
- Route stops: navy disc, white ring, yellow digit. Routes: yellow tube with dark edge, or cream line with orange glow and bright head.
- Shared borders: yellow line growing from its middle to both ends (`grow2`).
- Captions: Roboto 600, 52 px at 1920, centred at 0.7125 H, chunk fades in. No boxes behind text.
- Never copy the channel's name, watermark, scripts or clips.

## The user's rules for this style
- No hard cuts at all: one smooth camera (`A.camera`, key list, low-pass filtered).
- Script shape: "I bet you can't ..." -> two simple rules -> you try it and get stuck -> "You see, ..." why -> the solution, step by step ->
  "But here's the funniest part" twist -> ironic last line. The puzzle must be PROVED by computer first (adjacency graph, all paths)
  and the drawn line must cross only real neighbours (check the curve with shapely, see `projects/oneline/routes.json`).
- Voice: the user's clone, Fish model s1, no emotion tags, one take. Tags like [laugh] on s2-pro gave a loud 2.4 s laugh and choppy
  speech, which the user rejected. Write lists as flowing speech ("then Ecuador, then ..."). Make 3 takes and keep the one with no
  pause inside a sentence: `tools/fishvoice_whole.py P --file chosen.wav`.
- Save the script without "Narrator: " as `audio/script_clean.txt` before aligning, or captions show the prefix.
- Hand: `assets/props/oneline/hand_pencil.png` (the user's Gemini image, keyed). The cut wrist must always be outside the right edge;
  the timeline prints "arm end visible" if it is not.

## Checks before sending
Stills every 1-2 s, at most 2-3 renderers at once (6 ran out of memory). Look for: names hidden by the hand or by each other, text cut at
the edge, a word matched too early (`at('Brazil')` finds the first one after the given time).

---
name: globetales-shorts
description: The user's DEFAULT style since 2026-12-26 for every new map / geography Short (9:16), matched to the channel GeoGlobeTales (Chile 36M views) - dark teal satellite map with a wide lens, short camera moves with a roll that never stops, big Franklin words flying out of the lens, countries with cartoon faces that speak, yellow karaoke captions. Use for any new map, country, border, "why..." or "pick any country" video unless the user names an older style (atlas pencil puzzles, geoflow, geoshorts).
---

# GlobeTales Shorts (default style)

Work inside `geoshorts/`. Copy `projects/oneborder`. Kit: `engine/web/globetales.js` (built on atlas.js + flow.js).
Voice, bake, mix and render commands: `../geoflow-shorts/SKILL.md`. Simple Hinglish with the user; scripts in English.

## Sources of the numbers
9 full clips of this channel are local and git-ignored (`refs/new5/f1-f9`; f7 = Chile, 36M), so motion was MEASURED with
`tools/camtrack.py`. The 48 newest Shorts were checked from stills, titles and descriptions. Newest look wins over the old clips.

## Camera (measured)
- After Effects 50 mm lens: `CAM.fovY = 65`, tilt 0 on world views, 18-24 on countries.
- Short moves, then hold: fly to another place 1.3 s (cubic in-out); zoom pop 0.65-0.85 s (fast start, long settle). Hardly any zoom while holding.
- Roll is a SEPARATE curve that never stops, 3-12 deg per second, swinging between about -16 and +17 (up to 40 in the clips).
- No motion blur on the camera (`sharp: true`), no hard cuts between map shots. Moves may start only when the sentence is finished.

## Look (measured)
- Map grade `assets/grade/globetales.json` (sea error 2/255). High-detail close-ups: `source: eox, match_gibs`, z8-z11.
- Fills: colour over terrain, alpha 0.8, thin white edge, soft glow. Red = subject, blue = neighbours, yellow = many.
- Words: Libre Franklin 800-900, white (yellow #ffe21a for the key number), start inside the lens, land in 0.45 s, leave through the lens.
- Captions (new since Dec 2026): Rubik 550, 58 px, y 0.703, the spoken word turns yellow. Quips in italics.
- Faces: eyes, brows, small mouth on the country; they look at what is being said. Dashed yellow arrows, 3D emoji props (Fluent, MIT).
- History beats in the reference use a parchment map with teal sea and peg dolls. Dolls and painted scenes: write Gemini prompts, never draw them.

## Map library (reuse, never rebuild)
- bake.json: `{"project": "P", "regions": [], "shared": ["europe", "africa", "west_asia", "east_asia", "north_america", "south_america", "oceania"], "grade": {"lut": "assets/grade/globetales.json"}}`.
  `shared` pieces (z6, 1-1.7 km per pixel, whole inhabited world) and the globe are baked once into `build/_world_globetales/` (about 8 minutes on a new
  computer) and then load in seconds. List only the pieces the video needs. Add normal `regions` (eox, z8-z11) for close-ups. Not possible together
  with `custom` territories (they repaint the ids): then bake normal regions.
- The map is endless: longitude wraps, so the camera can cross the date line or show the Pacific. Fill the frame, the subject about 60-80 % of the width.
- Looks, all measured from the reference stills: `G.look(st, name, k)` inside `update()`; k fades it in.
  `satellite` present day | `parchment` history (tan land, teal sea, black coast, strong fills) | `dark` 19th-century politics and wars |
  `white` comparing regions, split panels | `sheet` the whole world as a printed sheet on a blueprint table, to dive in from (span ~34000, roll 9).
- City close-ups (Manhattan type): eox z13-z14 region. Demo of every look: `projects/maplib`.

## Script (from 9 transcripts, 48 descriptions)
- About 3 words per second, 60-65 s. Question or claim about something visible on the map, then "Umm, not this Chile, this Chile" style jokes.
- Connectors he uses: "You see", "Look", "But why is that?", "Actually", "And just like that". One idea per sentence.
- 2-4 quips by countries, dry and short, reacting to the narrator; the last one is the joke ending. Quips: `reactions.json` + `tools/quipvoice.py`.
- Best topics: why is this border / shape / name like this, strange islands, who owns what, A versus B. Do not copy his scripts or jokes.
- The user liked "Pick any country..." and one-idea puzzles, and rejected list quizzes and the front-door story.

## Traps
- Flat map: a border whose country is more than 180 degrees from the camera draws a line across the screen during long flights. Draw an edge only when the camera is within 85 degrees (see `E` in `projects/uslaw`).
- Countries as actors (cut-outs with faces that talk, flip flags, walk out): `projects/uslaw`, `B.piece` + `G.face`. No more than about 8 s on one map view: fly to the real country instead.
- Under 100 km the shader's circular fill is too coarse: paint the shape in 2D (`paint` in an edge entry).
- India: use the soft fill without an outline, so no disputed border is drawn (the user is in India).
- A quip under 0.7 s sounds rushed: take another take. Face or word above the caption line must not touch y 0.68-0.73.
- `at('word', line)` needs the line number, or it finds an earlier word.

## What works for the reference (Oct-Dec 2026)
Timely explainers: clock change 2.8M, midterms "House vs Senate" 3.2M, Christmas map 2.3M in one day. "The difference between..." 3.2M. Odd islands: Nauru 2.6M.
World's longest fence 5.3M. Weaker: local US history (Florida 0.7M) and the Halifax tree 0.25M. Post timely topics 1-5 days before the date.

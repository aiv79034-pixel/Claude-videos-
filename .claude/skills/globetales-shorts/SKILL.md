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
- Words: Libre Franklin 700-900. See "How words come on": the word out of the lens is ONLY for the opening title (the user complained on 2026-12-27 that every word flew out of the camera).
- Captions (new since Dec 2026): Rubik 550, 58 px, y 0.703, the spoken word turns yellow. Quips in italics.
- Faces: eyes, brows, small mouth on the country; they look at what is being said. Dashed yellow arrows, 3D emoji props (Fluent, MIT).
- History beats in the reference use a parchment map with teal sea and peg dolls. Dolls and painted scenes: write Gemini prompts, never draw them.

## How words come on (frame-by-frame study of f1-f9, kit `engine/web/tales_text.js`, demo `projects/texttest`)
Text is written ON the map at the map angle, small (country name about 10-40 % of the width), and stays there while the camera moves. Use at least 5 different ways per video:
`track` country names, letters spread out then close up | `blur` seas and distances, word by word from blurred to sharp | `plate` white strip that wipes open and types (black strip + ping
circle for cities) | `stem` flag + name on a thin line from a dot | `curve` letters along a coast | `neon` one glowing word per video | `strike` red marker, a letter crossed out and replaced |
`loop` + `arrow` hand-drawn ellipse and arrow. Country fill: white flash that settles into the colour in 0.45 s (`st.flash`), or it grows from a square.
## How he uses things
- Photo-real objects ON the map, in the size of the country (a chili lies exactly on Chile), falling in from above with a real shadow; a real hand reaches in from the edge and takes them away.
- The object IS the joke or the proof: an umbrella on Britain, a calendar page with 250, a signpost, swords stuck to flags, a paper map that rolls up. No emoji unless the line is a joke.
- Two countries talk: a light beam or a dashed line between them, the camera follows it. Comparing: a border line down the middle, big names left and right.
- Every sentence has a new action on the map. Between actions the camera moves 1 s and then rests, the roll goes on.

## Several countries at once: split screen (`engine/web/panels.js`, example `projects/usjoin`)
**REJECTED by the user on 2026-12-27 ("visuals bilkul pasand nahi aaye", and the script too). Do not use split screen, the passed form or this look unless the user asks for it by name. Default = GeoGlobeTales visuals: one full-screen map, one camera, text written on the map, photo-real props, flags and pawns on the map.**
Never show 2-3 countries tiny on one wide map or as floating cut-outs. Give each country its own map panel with its own camera and a thin white line between:
- 2 that talk: left | right (panel of the speaker gets wider, `S.way`), or top / bottom for a phone call. 3: three strips that slide in from alternating sides, "?" on the outline until the name is said.
- A panel sliding over the old one is also the scene change (no hard cut, no long flight). The timeline returns `panels(t)`; `drawWorld` gets the panel as its last argument.
- ONE prop carries the story through the scene (`S.form`: a paper form handed from panel to panel, a real hand writes on it, `S.stamp` slams IN / OUT). It grows when it matters.
- Speech: italic Rubik above the speaker, no box (`S.bubble`). Narrator: normal captions.
- Colours and characters stay OURS (dark teal map, `G.face` on the country). The user said on 2026-12-27: take only the method from other channels, not their map colours or characters.
- A script the user calls his own is used word for word: no added, removed or changed lines.

## Who may speak (user, 2026-12-27)
Default: only the narrator speaks. Countries do NOT talk back and forth. Peg dolls on the map may have a line, and at most one country may have one short line in a video when the joke needs it.
Long 16:9 list videos ("like Glore"): narrator only, number badge with a countdown, straight to the map: where it is, what is odd, why, one last fact; about 30-40 s each, small to big.

## 3D scenes between the map shots (user, 2026-12-27; example `projects/crazyborders`)
"three.js, Blender-like quality, use ready-made assets, build nothing in three.js; only if something cannot be found, build it so that it looks real."
- Models: `python3 tools/fetch_models.py name=<sketchfab uid>` (licence CC-BY, credits go to `assets/models/CREDITS.json` AND the video description). Best: photo scans. Look at thumbnails first.
- Characters that walk or move (user, 2026-12-27): only models that come WITH the animation (Sketchfab search `animated=true`), played with `kit.loadAnimated`. Never move limbs by hand, never slide a stiff figure.
- Light + backdrop: Poly Haven HDRI (CC0) `https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/<name>_4k.hdr` into `build/hdri/`. Overcast ones look best.
- Scene file `projects/<p>/3d/<scene>.js` (`kit.Film`, `film.sky`, `kit.place` with real heights in metres), render frames with `node engine/render3d.mjs <p>/<scene> --w 1600 --h 900` (2-4 s per
  frame), the timeline draws them full screen (`SC`, `scene()`).
  SWITCHES, measured on f2, f5, f6 (never round windows, never cross-fades: the user rejected both on 2026-12-27; never show anything else in between):
  `zoom` (map <-> scene): the picture rushes into the place for 0.32 s with radial blur, cut, the new picture comes out of a radial blur in 0.32 s (`DIVE`, `LAND`, `rush`).
  `shut` (scene -> scene, change of map): a soft black shadow, 0.9 screens wide, sweeps from right to left in 0.34 s; the old picture is before it, the new one behind it.
  Mix both. The new scene starts on the first word of its sentence with its action already running; the map already stands at the next subject.
- Long narration pauses: section gap 0.62 s, line gap 0.4 s, pauses inside a line at most 0.32 s (`max_inner`): the user heard 1.3 s before "Number twelve" as a hole.
- Things that move on the map must face the way they go: `tools/prop3d.mjs` makes 36 pictures of a model, the timeline picks one by the direction of the road (the user noticed a bus that did not turn).
- 16:9: sizes in `u` (H / 1920) are about 1.8 times the 9:16 numbers. Close-ups from z11: `match_gibs: "town"`. White country flash at most 0.38 for big countries.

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

## Long 16:9 list videos: how crazyborders was built (2026-12-27, 7:31 min, copy this)
- Split the narration into projects (`crazyborders`, `cb2`..`cb5`), all on the ABSOLUTE time of one narration; each timeline uses `engine/web/longkit.js` (`K.w(chunk, 'word', n)`, `K.scene`, `K.camera` with `dive`/`land`, `K.area/line/prop/label/badge`). 3D scenes: `engine/web/scene_bits.js` (`sea`, `flagPole`, `paint`, `border`, `path`), rooms from a panorama: `F.sky(name, {height, room: [+x, -x, +z, -z, ceiling]})` gives straight walls.
- Close-ups: official aerial photos in bake.json (`source`: pnoa, ign, swiss, pdok, vcgi, usgs, or "ign+swiss"); views below ~60 km use exact offsets, so they stay sharp down to 200 m.
- Every jump between two far places: `dive` + `land` (rush zoom), never a flight over empty sea. No map without anything on it for more than ~2 s. White flash of a screen-filling area at most 0.28.
- Countries never "say" anything, not even as written quotes: use name + flag, colours, arrows.
- Render: 3D scenes first, then map pieces with `--from/--to` (2 renderers at once, not more: memory), then `tools/join_long.py` with `projects/<p>/pieces.txt`, one mix over all cues. Pieces rendered before their 3D frames existed must be made again (check the last/first frames at scene edges).
- Check: contact sheet every 3.5 s, frame-difference list for odd single frames and jumps, labels cut at the picture edge. Files over 400 MB cannot be sent in the chat: use crf 20.
- Thumbnails for long videos (user pointed at Glore's "Craziest Borders", 2026-12-27): real aerial photo in red and blue, ONE very thick white line or shape that tells the idea, black bar with 2 words (first yellow, second white, soft glow). No arrows, flags or houses. Tool: `projects/crazyborders/thumbs/make2.py`. Always an own shape, never his drawing.

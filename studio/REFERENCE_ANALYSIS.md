# Reference analysis (fresh pass, 7 Dec 2026)

Source: the 16 uploaded Shorts (two files are byte-identical, so 15 unique videos, 60-101 s each,
720x1280 or 480x854, 30 fps). Method: 2 fps contact sheets of every video, full-resolution frame grabs
of every character shot, automatic hard-cut detection (ffmpeg `scdet`), per-frame camera tracking
(ORB features + RANSAC similarity transform between consecutive frames: zoom, pan and roll for every
frame), and audio loudness and pause measurement. Tools: `studio/tools/camtrack.py`.

| # | topic | map look | characters |
|---|---|---|---|
| v01 | Governments tell you to keep cash | satellite | emoji/sticker props, small dolls |
| v02 | E-4B "Doomsday plane" | satellite + cloud deck | plane sprites |
| v03 | Why British weather is unpredictable | satellite + weather FX | gentleman doll with umbrella |
| v04 | Nauru, rich to broke | satellite + dark island spotlight | **many peg dolls, office and beach B-roll** |
| v05 | Why Denmark owns Greenland | satellite to **parchment** | **Greenland with a face**, Inuit and Viking dolls |
| v06 | Why Brazil speaks Portuguese | satellite to parchment + clouds | ships, pope, a hand drawing the line |
| v07 | How the UK was formed | satellite | hex icons, a country with a face |
| v08 | Louisiana Purchase | **parchment** + satellite | **Jefferson's envoys, Napoleon, George III, slaves, soldiers** |
| v09 | Why the Koreas are enemies | satellite | flags, badges, walls |
| v10 | Why planes take one path over the Atlantic | satellite, radar, globe | planes |
| v11/v03 | (duplicate of the British weather video) | | |
| v12 | US "wall of trees" (shelterbelt) | satellite | emoji faces |
| v13 | Why Chile is so long | satellite to parchment | hand, chilli prop |
| v14 | US population line | satellite | pictograms |
| v15 | North American time zones | satellite | clock prop |

---

## 1. "The camera never cuts": measured, not guessed
- **Hard cuts: 0** in all 15 videos (scene-change detector at threshold 18, the only "breaks" are
  transition devices that are themselves continuous motion, see section 3).
- **Static frames are rare.** Longest run with no camera motion at all: 0.43 s (Korea), 1.4 s (Louisiana),
  1.9 s (UK), 2.4 s (Greenland). Across a video, only 2-31 % of frames are truly still, and those sit
  inside a slow drift.
- **Between moves the camera drifts**: median zoom drift 1.3-8.5 % per second, median pan 3-7 % of
  screen width per second. It is never locked off.
- **Move rate:** 18-32 distinct camera moves per minute, i.e. a new framing every 2-3 s, nearly one per
  sentence and often one per clause.
- **Move length:** median 19-32 frames (0.6-1.1 s), range 6-77 frames. Big journeys (continent to
  island) take 1.5-2.5 s and do zoom x6 to x9 in one move.
- **Easing curve (measured on 18 moves):** progress at 25 / 50 / 75 % of the move time
  = **0.23 / 0.60 / 0.87**. Compared with a symmetric ease-in-out (0.16 / 0.50 / 0.84) the refs accelerate
  a bit harder and spend longer settling: "fast start, long soft landing". Zoom is interpolated in
  log space (every doubling takes the same time).
- **Roll:** the map is not always north-up. Small rotations of 2-6 deg come and go during moves, and
  whip transitions spin up to 35-140 deg while blurred.
- **Opening frame is already moving:** every video starts in the middle of a zoom-in (usually from a
  continent-scale view down to the subject in 0.5-2.5 s). No title card and no logo.
- **Ending:** hard stop on the last word, often pulled back out to the opening framing.

## 2. How the camera travels around the map
1. **Push-in onto a subject** as it is named (country highlight + label pop on the noun).
2. **Glide** (pan with a small zoom-out-and-in) to a neighbouring place for "meanwhile...".
3. **Fly** for far places: zoom out to continent scale, pan, zoom back in. The route arrow and the
   traveller (ship, plane, doll) are drawn during the fly.
4. **Whip**: very fast move (6-10 frames) with strong motion blur, used to change topic or skin.
5. **Pull-back reveal**: zoom out to show scale ("twice the size of Texas"), objects stay pinned.
6. **Dive**: zoom so far into the sea or a dark island halo that the frame goes nearly black/blue,
   which hides the switch into a B-roll scene.

Everything that belongs to the map (fills, labels, dolls, ships, arrows) is **pinned to the map** and
moves with it. Only captions and big "headline" words are screen-space.

## 3. Transitions (devices that replace cuts)
- Radial or directional **zoom blur punch** (5-8 frames) from map into an illustrated scene and back
  (Nauru office, Haiti plantation, Viking shore, beach).
- **Blur-dissolve while moving**: the new picture fades in underneath the motion blur, so it reads as
  one motion.
- **Rewind chevrons** "<<<" on screen with a backward whip, "let's start from the beginning".
- **Year card**: big serif year ("1802", "1490s") that grows in on the map while it changes skin.
- **Clouds**: parallax cloud banks fly past the camera; the map behind is now parchment or "the past".
- **Thought bubble**: a circular inset of another map region inside a cartoon cloud above a doll's
  head (Napoleon's dream of a French Americas).
- **Paper page / slab** sweeping across for satellite to parchment.

## 4. The two map skins
**Satellite ("today")**: true-colour cloud-free imagery, gently boosted saturation, sea a deep teal with
visible shelves and trenches, soft vignette. Countries are highlighted with semi-opaque saturated fills
(85-90 %) so the terrain still shows through, a thin light outline, and a white flash on change.

**Parchment ("history")**: tan land (#d6bf8e to #c9ad79) with grey hillshade relief, slate-teal sea
(#5f8f99 to #4e7f8c) with faint paper fibres, a darker band along every coast, no modern borders.
Countries are flat saturated colours (Britain red, France blue, USA teal, Spain orange) with a dark
outline and a soft drop shadow. They look like paper cut-outs lying on the map. Labels are
**serif** (Old Standard, Garamond-like), cream or dark ink, rotated to follow the land, sometimes
italic. The year is a huge serif number.

## 5. Characters (the part most worth copying)
**Peg doll anatomy** (Louisiana, Nauru, Greenland and weather videos, full-res grabs):
- One piece: big round head (about 40-45 % of height) on a bell or pawn body. No neck, no legs, no
  feet. The base is flat and the body is often slightly wider at the bottom.
- **Painted, not flat**: soft cel shading with the light from the upper left, fabric folds,
  buttons, epaulettes, sashes and textured hair. It looks like a hand-painted illustration with a
  dark-brown outline 2-3 px at 720 p, not vector-flat.
- **Face** is minimal and drawn separately: two solid black oval eyes (about 7 % of head width, set wide
  and a bit below the centre), a tiny dash mouth, no nose. Eyebrows appear only for emotion. Beards
  and moustaches are part of the painting. The face changes: a *gag shock* mouth stretches down as a
  long open oval (Louisiana envoys), a smile curve, a frown, worried brows.
- **Arms** are thin black "noodle" strokes (about 3 px at 720 p) from the shoulders, ending in
  **white cartoon glove hands**. They wave, point, shake hands, and hold props (sword, baguette,
  money).
- **Animation**: pop in (scale 0 to 1.1 to 1 in about 6 frames), idle breathing and small sway,
  blinks, a little hop when they speak, fall over when defeated, slide out with blur.
- **Shadow**: a soft dark ellipse under the base; on maps, a faint drop shadow.
- **Scale**: on the map, 6-15 % of frame height, standing exactly on their country. In B-roll,
  close-ups of 50-80 % of frame height, with two to four dolls in a row.
- **Dialogue**: a doll's line is shown as white heavy text above them (Nauru: "Sir... I want a
  house") or the caption switches to italics.

**Country characters**: the country polygon itself gets big white eyes with pupils, black brows, a
mouth and noodle arms (Greenland "I'm kinda wondering", Norway/Sweden/Denmark arguing).

**B-roll scenes**: photo-real or painted backgrounds (sugar-cane field, tropical beach, office with
flag, snowy fjord) with shallow depth of field. The dolls stand in the sharp mid-ground on the floor.
The camera keeps drifting or pushing there too.

## 6. Props and graphics
Glossy sticker props with a hard cut-out edge and a soft shadow: ships, planes, money stacks,
megaphone, bags, banks, flags. **Round flag badges**, glass hexagon icons, map pins with ripple rings,
**white curved hand-drawn arrows**, **yellow hand-drawn ellipses** around areas, dashed route
lines that draw on (green or orange), handwritten neon words with glow ("Doomsday Plane",
"Why???"), red rubber stamps ("BRIBED"), counters and odometers, magnifying glass.
Every prop pops with overshoot, staggered by about 3 frames, landing on the spoken keyword (±3 frames).

## 7. Text
- **Captions**: 1-4 words, white medium sans with a soft dark shadow, no box, centred at about 71 %
  of the height. They change with every phrase, italic for doll dialogue.
- **Headline words**: huge bold sans, white or red with a coloured glow ("ENEMIES", "Unpredictable",
  "RAINIEST place on Earth?"). They fly in from oversize (3-4x) and land in about 12 frames, letters
  sometimes staggered, then fly out through the camera.
- **Place labels**: white rounded tags (satellite) or dark plates with flags; serif words on
  parchment.
- **Years**: big serif numerals with an odometer-style count-up (450 to 1481 to 1493).

## 8. Narration
- English male, warm and fast, conversational. Loudness -14 to -17 LUFS. Almost no silence: pauses
  are 0.2-0.7 s (longest 0.71 s) and music fills them.
- About 3.3-3.8 words per second. One idea per clause, and the picture changes on the key noun.
- Structure: **hook question or paradox** in the first 2 s ("Why does one of the smallest countries in
  Europe own the largest island on Earth?") then **"But let's start from the beginning"** (rewind),
  then 4-6 escalating beats, comic doll lines ("Yeah", "Nah, I'm out", "Wait... that was an option?!"),
  and a **twist or irony** as the last line, cut hard.
- Connectors: "You see,", "Well,", "Now,", "But here's the thing", "Just days before...".

## 9. Sound
Narration on top, a light plucky music bed well under it, a whoosh on every big move, pop or click on
every prop, a thump on stamps and headlines, ambience in B-roll (wind, crowd).

## 10. What to beat (where we can be better)
- Their satellite imagery goes soft when zoomed in, so use sharper multi-resolution tiles.
- Some captions collide with props. Keep a protected caption band.
- Parchment maps in v05/v08 have a constant texture scale while zooming. Use multi-scale paper so the
  texture never stretches.
- Their dolls never cast light onto the map. Add a contact shadow and a slight ambient tint per scene.

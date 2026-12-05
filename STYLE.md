# House style v2 (from the 16 reference Shorts, analysed frame by frame)

Per-video breakdowns: `docs/ref_analysis/nXX.md` (sections A-J), narration texts `docs/ref_analysis/nXX_script.txt`.
Everything before this file (v1 fact/what-if styles) is retired.

## 1. Camera: ONE continuous virtual camera (the most important rule)
- No hard cuts. A video is a single camera flying over a map plane. Every 1-2 s the framing is re-composed with an
  ease-in-out move of 25-40 frames (zoom 1.2-10x, pans), there is never a static frame for more than ~2 s.
- The map is a PLANE in 3D: it is shown with perspective pitch (top edge far away) of 0-55 deg; pitch changes
  during moves (tilted when wide, closer to top-down when zoomed in), plus a slow roll/orbit drift of +-5 deg on holds.
- Openers: either the camera is already moving at frame 0 (fast zoom from ocean scale to the subject, ~50 f ease-out),
  or a tilted world plane over a navy void that swings in with decreasing roll (1-1.4 s).
- Motion blur only on fast moves (directional for pans, radial for big zooms).
- Overlays (labels, icons, fills, routes) live ON the plane: they move, scale and skew in perspective with it.
- Ending: hard stop on the last word, no outro; often frames back to the opening framing (loop).

## 2. Transitions (devices, never plain cuts)
- whip-pan with directional blur (dissolve inside the blur) — also used to switch map skins
- radial zoom-blur punch-in/out between map and illustrated/photo B-roll scenes (5-6 f)
- black soft-edged blob/circle wipe (right->left) to swap map style (satellite <-> parchment / thermal)
- dive into the ocean (zoom until only dark water) / whole-earth dive with cloud layers flying past (parallax)
- zoom-through an icon until it fills the screen -> different art style; magnifier-lens zoom-through
- 3D paper flip / page curl into a vintage parchment map; white slab passing the camera; rewind chevrons
- fog / white-out gust, cloud banks with parallax

## 3. Map skins
- "Now": top-down NASA-style satellite relief (teal ocean, soft contrast, no borders/labels), light vignette, no grain.
- "History": parchment (tan land, teal-blue sea, black ink outlines, italic serif labels following the territory).
- Specials: false-colour thermal, dark radar, island-on-black spotlight (satellite disc with feathered dark halo).

## 4. Highlights
- Every polygon change: white silhouette flash (3-4 f pure white) -> colour over 10-16 f.
- Fills semi-transparent (85-90 %) so terrain shows, thin 1-1.5 px white outline; or neon style: hard core line +
  8-12 % blurred glow, zero fill. Hatched diagonal stripes = conflict/tension.
- Growth instead of cuts: radial noise-edged grow masks, irregular fronts (colonisation, invasion, ice).
- Flag-textured countries with cloth ripple; focus by greying out the other countries.

## 5. Text systems
- Big title: word starts ~4-5x too big (passing the camera), lands in 12-18 f with ease-out, coloured glow ramps in
  (red/cyan/orange); slight -6 deg tilt OR per-letter pop (ENEMIES: letters pop in staggered, red neon glow); holds
  with slow push; exits by letter-spacing spreading (tracking expand) or by zooming through the camera.
- Secondary text: per-letter typed pop (1 letter / frame); "tracking collapse" (wide -> normal spacing).
- Handwriting: neon yellow/green or white marker handwriting with two-layer glow, typed glyph by glyph, plus
  hand-drawn wobbly ellipses, arrows, underlines, strike-throughs (drawn in ~8 f).
- Labels: billboard plates (flag + dark plate), white speech-labels, glossy stickers with arrows (pop overshoot),
  ribbon banners, yellow heavy-sans labels (scale 1.4 -> 1).
- Numbers: odometer count-ups that tick through random values, serif year numerals blurred in with glow,
  rubber-stamp slams (3-4x -> 1 in 5 f, -2..-8 deg, distressed red).

## 6. Captions
White Roboto (medium), ~3.1 % of height, centred at 71 % height (some videos 80-83 %), soft black shadow, no plate,
2-4 words per chunk, each chunk fades in over 3 frames, hard swap; italics for character dialogue.

## 7. Characters & props
- Peg dolls: pill/pawn body, black outline, offset shadow, minimal face (dot eyes, angled brows, tiny mouth only when
  needed), black noodle arms (glove hands sometimes); enter with scale pop 0 -> 1.12 -> 1 in 6 f, exit by blurred slide.
- Country polygons / flags as characters: googly eyes, brows, noodle arms.
- Props: flat 3D-clay sticker icons locked to the map, popping with overshoot (0 -> 1.12-1.15 -> 1 in 6-9 f),
  staggered 3 f, landing within +-3 f of the spoken keyword. Glass hexagon icons, round badges with neon rings,
  pins with ripple rings, pawn pictograms, emoji-like props.
- B-roll: dolls standing on photo / illustrated backgrounds (Ken-Burns moves, parallax, whip-pans).

## 8. Narration
- Hook = a surprising question or claim in the first sentence ("Why does...", "Did you know...", "If you ever see
  this plane in the sky, something has gone very, very wrong.").
- Conversational connectors: "Look,", "You see,", "Well,", "But here's the part...", "Actually, ...".
- Short comic character lines in between (dolls/flags talk), self-aware jokes.
- 3.0-3.5 words/s, no dead air; one fact per visual beat; ends hard on a punchline / twist.
- Loudness about -14.5 LUFS, compressed VO, quiet music bed, SFX on pops/whooshes.

# REFERENCE_STYLE_BIBLE.md: "CineShorts" (cinematic 9:16 geography/history explainers)

The source of truth is the 10 reference Shorts the user uploaded on 2026-12-16 (the brief said 9; 10 were attached, and all 10
are analysed). They are kept locally as `refs/cine/C1..C10.mp4` (git-ignored). Analysis data: `refs/cine/analysis/`
(`motion_raw.json`, `motion_summary.json`, `asr.json`), contact sheets `refs/cine/sheets/`, and frames `refs/cine/frames/`.

The previous GeoShorts style ("Imagine that every country…", `geoshorts/`, skill `.claude/skills/geoshorts`) is
**kept unchanged**. CineShorts is a separate, second house style.

| Ref | Topic | Length | Map look | Notable technique |
|---|---|---|---|---|
| C1 | Why Greenland belongs to Denmark | 80.8 s | satellite → beige "atlas" → satellite | country faces (cartoon eyes on the shape), year titles in serif (1261), crowns, peg-doll Vikings on a photo backplate |
| C2 | Why British weather is unpredictable | 64.1 s | satellite (Blue-Marble style) | 3D extruded red-glow words, rain/cloud overlays, 3D tilted world-map card on a blueprint grid, air-mass labels + dashed arrows |
| C3 | Why Brazil speaks Portuguese | 79.7 s | vintage beige land / teal sea | volumetric cloud wipes between eras, 3D ship sprite on dashed routes, "1490s" floating serif year, pope peg doll, hand drawing a line |
| C4 | Why the UK is 4 countries | 83.3 s | satellite | giant serif words flying past the camera, numbered countries (1-4), crown/flag icons, castle icons, whip-zoom motion blur |
| C5 | Louisiana Purchase | 100.9 s | vintage atlas + satellite | peg-doll diplomats in front of a framed map, AI-photo backplates, lightning-edge borders, "FOR SALE" sign gag |
| C6 | Why North & South Korea | 88.0 s | satellite, dark sea | hatched (diagonal-stripe) country fills, tilted 3D flag cards, red/blue glow rings, 38th-parallel light beam, 3D wall prop |
| C7 | Why planes fly the North Atlantic Tracks | 60.0 s | satellite + dark flight-radar map | yellow plane swarms, 3D globe in space, chevron jet-stream ribbon, neon green track lines, big "NAT" kinetic type |
| C8 | USA–Russia 2 miles apart (Diomede) | 60.0 s | satellite + stylised neon (cyan/red) | lens flare bridge, dip-to-black, real-imagery island zoom, dashed ice walk path, date-line split screen |
| C9 | Great Plains Shelterbelt (Dust Bowl) | 94.3 s | satellite | dust storm takeover, cut-away soil cross-section, 3D paper map card, counters (≈10,000 / 2.5 M), green tree belt |
| C10 | Why Chile is so long | 80.5 s | satellite → vintage → satellite | real hand placing a chilli (photo cut-out), length comparison overlaid on Europe, old parchment map, peg-doll conquistadors, country faces |

---

## 1. Camera movement rules (measured)

Method: ORB features + RANSAC similarity transform between consecutive frames, sampled at 15 fps on 240×427
(`analysis/motion.py`, `summarize.py`).

| Ref | Hard cuts* | Median shot | Time camera moving | Of which slow drift | Moves | Median move | Zoom-in / out moves | |zoom| p90 (ln/s) | pan p90 (frame-w/s) | roll p95 (°/s) | velocity peak at |
|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 | 7 | 8.8 s | 62 % | 17 % | 39 | 1.00 s | 14 / 18 | 1.05 | 1.30 | 11 | 36 % of move |
| C2 | 11 | 4.1 s | 86 % | 17 % | 34 | 1.00 s | 11 / 14 | 1.11 | 1.27 | 10 | 27 % |
| C3 | 3 | 12.8 s | 77 % | 20 % | 42 | 1.30 s | 13 / 19 | 0.90 | 1.16 | 17 | 39 % |
| C4 | 20 | 3.2 s | 79 % | 23 % | 55 | 0.87 s | 15 / 21 | 0.54 | 0.69 | 14 | 30 % |
| C5 | 4 | 14.9 s | 75 % | 18 % | 49 | 1.00 s | 17 / 27 | 1.12 | 1.39 | 17 | 45 % |
| C6 | 2 | 30.2 s | 85 % | 27 % | 28 | 1.70 s | 7 / 11 | 0.61 | 0.66 | 9 | 39 % |
| C7 | 5 | 6.8 s | 84 % | 21 % | 29 | 1.27 s | 12 / 12 | 0.65 | 0.79 | 24 | 44 % |
| C8 | 19 | 1.6 s | 92 % | 25 % | 27 | 1.53 s | 12 / 12 | 0.73 | 1.04 | 22 | 42 % |
| C9 | 5 | 14.0 s | 86 % | 26 % | 28 | 1.63 s | 10 / 7 | 0.75 | 0.76 | 18 | 28 % |
| C10 | 6 | 7.9 s | 69 % | 17 % | 27 | 0.80 s | 11 / 11 | 0.85 | 0.99 | 11 | 30 % |

\*"Cut" = frame histogram correlation < 0.55. Inspecting every flagged event (`frames/cuts.jpg`) shows that most are not
real cuts. They are colour flips of a country fill, full-frame text flying past the lens, dust or cloud takeovers,
or a 1–3-frame dip to black (C8, C9). Real picture cuts are rare and almost always land on a new full-screen element
(photo backplate, cross-section, flight-radar map).

**Rules derived from the data**
1. **The camera is almost never still.** It moves 62–92 % of the time. When nothing else happens, a slow drift continues
   (17–27 % of all frames show a zoom of 0.5–3 %/s). A fully static frame lasts at most ~1 s, usually under a big text hit.
2. **Moves are short and punchy, ~1.0–1.7 s** (median 1.0 s), timed to a word. Median zoom speed during a move is
   |ln scale| ≈ 0.6–1.1 per second (1.8–3× magnification per second); pans run up to ~1–1.4 screen widths per second.
3. **The ease is asymmetric: fast start, long settle.** The velocity peak sits at 27–45 % of the move (median ≈ 36 %).
   This is not a symmetric ease-in-out. The closest standard curve is **easeOutCubic with a short 15 % ease-in**,
   implemented as a custom cubic-bezier **(0.30, 0.00, 0.15, 1.00)**. The "punch" variant for hits is (0.45, 0, 0.1, 1).
4. **Zoom-outs outnumber zoom-ins about 1.3 : 1.** The story pattern is: dive in on a place, hold or drift, then pull back to
   reveal context or the next place.
5. **Rolling the camera is part of the language.** The 95th percentile of roll is 9–24 °/s. Moves often add a 3–12° roll
   that settles back to 0, and type is set at an angle (C2, C4, C6 headings tilt 5–12°).
6. **Travel between places** is never a cut. It is either (a) pull out → pan → push in in one move (van Wijk-like,
   1.0–1.7 s), or (b) a cloud/fog/dust wipe that covers the old place while the camera re-targets underneath, or (c) a
   whip zoom with strong directional motion blur (C4 "it all started").
7. **3D perspective** shows up as (a) a tilted map card floating in 3D space over a grid or blueprint background (C2, C9), (b)
   a true 3D globe in space with atmosphere (C7), and (c) perspective-tilted headline text. Plain map shots are
   top-down orthographic with no tilt.
8. **Parallax layers:** clouds (fore), map (mid), and dark vignette or space (back). Clouds move about 1.3–1.6× the map
   speed during wipes.

**Camera easing presets** (CineShorts engine):

| Preset | Bezier | Use |
|---|---|---|
| `cine` | (0.30, 0.00, 0.15, 1.00) | default move |
| `punch` | (0.45, 0.00, 0.10, 1.00) | move that hits a word or number |
| `glide` | (0.40, 0.00, 0.30, 1.00) | long establishing pull-outs |
| `drift` | linear 0.5–3 %/s zoom | idle |
| `whip` | (0.70, 0.00, 0.20, 1.00) + 8–14 px directional blur | fast travel |

## 2–3. Typography

**Subtitle captions** (every reference):
- **Position:** centre x. The baseline band sits at **0.71 H** (measured 600–615 px of 854 in C1, C3 and C7). C5 and C9
  sometimes move it to ~0.50 H when the lower frame is busy.
- **Size:** x-height ≈ 10–15 px at 854 H, which is a font size of **≈ 0.026 H** (50 px at 1920). Small and unobtrusive.
- **Font:** a humanist sans that looks like **Roboto Medium/SemiBold**, white, with a soft dark drop shadow (no outline).
  Asides switch to *italic* ("I swear", "scammed", "Yeah").
- **Animation:** 2–4 words at a time, synced to the narration. Each chunk fades in over about 4 frames with a slight 2–3 %
  scale settle and is replaced in place; there is no karaoke highlight.

**Headline / kinetic type** (the expressive layer):

| Style | Look | Motion | Seen in |
|---|---|---|---|
| **Glow word** | heavy grotesque (Arial Black / Archivo Black-like), white, 3D extrusion, hot red or pink outer glow | flies in from behind the camera (scale ~3 → 1 in 8–12 frames, punch ease) with a 5–10° tilt, then drifts with the camera; exits by flying past the lens | C2 "Unpredictable", "RAINIEST place", C6 "ENEMIES" |
| **Serif map title** | Playfair/Libre Caslon-like serif, white or dark brown, slight drop shadow | glides along the map tilted to the land's direction, tracking-in (letter-spacing 0.3 → 0.05 em); sometimes a giant word passes through the camera (C4 "United Kingdom") | C1 "Kalmar Union", C4, C10 |
| **Year stamp** | large thin serif numerals (1261, 1490s, 1500s) | fades in on the map with a slow push and 2° tilt, as if printed on the land | C1, C3 |
| **Label chip** | white rounded rect with dark text, or a coloured pill with white bold text (Arctic Maritime); a small hand-drawn arrow points to the place | pops 0 → 110 → 100 % in 6 frames; arrows draw on | C1, C2, C6, C7 |
| **Number/counter** | very bold sans in yellow/white (≈10,000, 2.5 Million, 8h, 320 km/h) with dark shadow | counts up with a scale bounce | C2, C7, C9 |
| **Handwritten note** | Caveat-like script plus a white hand-drawn arrow or circle | strokes draw on in about 0.4 s | C2 "RAINIEST place" circle, C4 "Great Britain" |
| **Big centre word** | huge yellow/white bold caps over the map ("NAT", "Stream") | letters land one by one, with a spring and a small rotation | C2, C7 |

Typography is **world-anchored** wherever it names a place. It moves, scales and rotates with the map, because it is
projected through the camera. Only captions and counters are screen-anchored.

## 4. Transition library (observed)

1. **Volumetric cloud wipe** (C3 most, also C1, C2, C5). Dense blue-grey cumulus fills the frame from the edges in about
   0.6–0.9 s with parallax. The camera re-targets underneath, then the clouds part from the centre outward (about 0.8 s).
   The clouds are soft, lit from the top-left, and their shadows darken the map.
2. **Weather overlay** (C2): fog, rain streaks and snow particles drift over the map while the camera pushes in.
3. **Dust takeover** (C9): a brown dust volume rolls across the map and becomes a full-frame dust wall (scene change).
4. **Map-style morph** (C1, C3, C10): satellite cross-dissolves into the beige/teal "old atlas" when the story goes back in
   time, and back again. A sepia parchment map version is also used (C10).
5. **Fly-through text** (C4): a giant serif word comes at the camera, fills the frame, and the next shot is revealed behind it.
6. **Whip zoom** with directional blur (C4).
7. **Dip to black or iris** for 2–4 frames (C8 flare-to-black, C9 round iris).
8. **3D card flip/tilt**: the whole map becomes a tilted card floating over a grid, then flattens back (C2, C9).
9. **Lens flare bridge** (C8): a bright flare blooms at the meeting point, then the scene changes.
10. **Colour-flip match cut**: same framing, all fills change colour on the beat (C4 "4 countries → 1").

## 5. Map rendering style

- **Satellite mode:** NASA Blue-Marble-like textures with a teal-blue ocean (≈ #2a6e86 / #1e5368) and terrain relief visible. A
  soft dark vignette sits at the frame edges. Borders are thin white, about 1 px at 854 H.
- **Old-atlas mode:** flat beige land (≈ #d8c08f) with a subtle relief texture, flat teal sea (≈ #6da3ad), no borders, and a paper
  grain.
- **Neon mode (C8):** dark navy sea (#12212b) with countries as glowing cyan/red shapes.
- **Country fills:** saturated flat colours at ~85–95 % opacity, with terrain multiplied through (red #c8323a, blue #2f5fb5,
  orange #e07b22, green #5fd13a). They are often **hatched** with diagonal stripes (C6) or carry a soft inner glow and an
  outer glow ring.
- **Shape characters:** a country gets cartoon eyes, brows and mouth plus stick arms (C1 Greenland, C10 Chile/Bolivia).
- **Flags:** waving cards with a white border and a small drop shadow, tilted 3D (C6), or masked into the land (C8 Diomede).
- **Routes:** dashed lines (orange/green/red) that draw on with a moving head (ship, plane) and drop shadows. Chevron
  ribbons show flows (C7 jet stream).
- **Icons:** semi-3D props (ship, wall, castle, crown, sign) with soft shadows, plus peg-doll characters (user-supplied images).

## 6. Lighting, effects and composition

- Global light comes from the top-left. Props and type carry soft drop shadows (offset ~2 % of the size, ~40 % opacity).
- Glow is used for emphasis only: text, borders under attack, rings, and the 38th-parallel beam.
- Depth of field is used only on 3D card and globe shots (background blurred). There is mild motion blur on fast moves.
- Composition: the subject sits in the upper-middle (0.35–0.55 H), and the caption has the clear band at 0.71 H. Big type
  is allowed to bleed off the frame edges.
- Pacing: a new visual event arrives every **1.0–1.5 s** (one per 3–5 words). Explanatory passages hold slow drifts.
  Punchlines get a sudden punch-zoom plus a sound effect.

## 7. Audio (measured)

| Ref | Integrated | LRA | Peak | Narration pace | Bed under voice (gaps vs speech) |
|---|---|---|---|---|---|
| C1 | −14.7 LUFS | 2.3 | +0.4 dBFS | 2.80 w/s | −6 dB* |
| C2 | −14.6 | 1.5 | +0.4 | 3.13 | −10 dB |
| C3 | −15.2 | 1.9 | 0.0 | 3.48 | −12 dB |
| C4 | −14.5 | 1.9 | 0.0 | 3.00 | −11 dB |
| C5 | −14.5 | 2.1 | +0.2 | 3.22 | −9 dB |
| C6 | −17.4 | 4.3 | 0.0 | 3.06 | −13 dB |
| C7 | −18.9 | 3.6 | −1.8 | 2.98 | −15 dB |
| C8 | −18.9 | 3.2 | −1.6 | 3.50 | −16 dB |
| C9 | −16.9 | 2.3 | +0.1 | 3.25 | −10 dB |
| C10 | −14.6 | 3.4 | +3.2 | 2.89 | −8 dB |

\*The gap level also includes SFX and reverb tails, so the music bed is an upper bound. **Finding:** the references keep
music and SFX clearly audible, roughly 8–15 dB under the voice. **This conflicts with the user's standing rule (music
−35.5 dB, few, soft SFX).** CineShorts defaults to the user's rule, with an optional `--ref-mix` preset (−12 dB bed) to use
only if the user asks.

- **Narration:** one male narrator voice, conversational, 2.8–3.5 words per second (faster than GeoShorts' 2.4–2.8).
  Present tense. "Why…?" hook, then storytelling, then a punchline.
- **SFX vocabulary** (audible in the gaps): whooshes on camera moves, pops on label/icon appearances, a rising swell before
  reveals, impacts on big words, ambience (rain, wind, sea, crowd) under weather or scene beats, and a camera-shutter or
  stamp on year titles. I did not identify specific tracks and will not claim to.
- **Sync:** every visual hit is on a word onset (±2 frames), and SFX lead the hit by 0–2 frames.

## 8. Consistency rules

1. Pick one map mode per era (satellite = present, old atlas = past) and use the same colour per country for the whole video.
2. Use one caption style for the whole video. Kinetic type is limited to the 7 styles above.
3. Never cut between two map places. Use one continuous camera, or a cloud/whip/fly-through transition.
4. Every camera move is tied to a word and uses the `cine`/`punch` ease. Idle time is a drift, never a freeze.
5. Never draw people myself. Peg dolls and photo backplates come from the user as ChatGPT images (see REQUIRED_IMAGE_PROMPTS).
   Props (ship, wall, crown, arrow, sign, cloud, dust, rain) are drawn by the engine.
6. Output is 1080×1920 at 30 fps (the references are 480×854 at 30 fps), plus a copy under 20 MB.

## 9. What I could not determine (honest limits)

- **Exact fonts:** the references are 480p, so names are closest matches: Roboto (captions), Archivo Black / Arial Black
  (glow words), Playfair Display / Libre Caslon (serif titles), Caveat (handwriting).
- **Separate music and SFX stems:** these cannot be extracted cleanly without a source-separation model, which is not
  installed. Bed levels are estimated from narration gaps.
- **Peg dolls, AI-photo backplates (C5, C10) and the real-hand shot (C10):** these are generated or filmed assets, so they
  need user-supplied images. The engine will not imitate them with code.

# CineShorts — STYLE BIBLE v2 (re-analysis from scratch, 2026-12-19)

The v1 bible (REFERENCE_STYLE_BIBLE.md) is superseded: the user found too many gaps. v2 is built from dense frame
sequences (6–15 fps) and a measured camera track, not from impressions.

References: refs/cine2/C1..C10.mp4 (480x854, 30 fps, local only). Topics: C1 Diomede/Bering, C2 UK weather,
C3 North Atlantic Tracks, C4 Greenland/Denmark, C5 Louisiana Purchase, C6 Korea, C7 UK = 4 countries,
C8 Brazil/Tordesillas, C9 Chile, C10 Shelterbelt.

## 1. Look (all ten)
- Base: flat satellite map (Mercator-like, NOT a visible globe) — vivid, high-contrast grade: deep sea dark navy,
  shelf seas bright cyan/teal, land saturated green / ochre deserts, snow white. Parchment map variant (beige land,
  teal sea, paper texture) for historical beats (C4, C5, C8, C9). Night/dark data-map variant (C3).
- Country fills: flat, mostly opaque colours (red #d1121b, blue #2c6fd6, orange #ef8a1d, purple #7b2df2, green
  #3fd23c), thin white outline, optional **diagonal hatch** (fine white stripes, ~45°) for emphasis; fills grow by
  a wipe (C6 purple Korea grows south→north) or cross-fade (purple→orange).
- **2.5D**: the map plane is tilted/rotated in perspective; flags, labels, chips lie IN the map plane (same
  perspective), while props (walls, barbed wire, white flag, pins, people icons) stand up from it as billboards.
- Characters: peg dolls in C4/C5/C9 (not in the C6 test); faces on country shapes (C4, C7, C9).

## 2. Camera (measured, C6 0–29.3 s, ORB+RANSAC similarity per frame: analysis_v2/camtrack.py)
- The camera **never stops**: continuous zoom + rotation; holds still drift (zoom 1.00–1.02/0.5 s, rotation
  1–2.5°/0.5 s).
- Moves: 0–3.0 s push-in ~×10 (zoom per 0.5 s: 1.24, 2.40, 1.87, 1.37, 1.19, 1.08 — fast start, long settle),
  rotating clockwise ~4°/s. 4.5–6.0 s push-in ×1.6 with rotation reversing to −4°/s (perspective tilt grows).
  7.5–9.0 s pull-out ×0.5. 9.5–11.5 s pull-out ×0.55 with +5.5°/s rotation. 16–17 s pull-out ×0.8.
  18–19 s push-in ×1.3. 20–22 s slow push with rotation −9°/s peak (“swing”). 25.5–26.5 s push ×1.28 + pan.
  27.5–28.5 s pull-out ×0.43 with −10°/s rotation.
- Rotation direction alternates move to move (±2–10°/s), magnitude grows with the move speed.
- Hard cuts only at big topic jumps (14.0 s → Japan, 23.0 s → Japan close-up); each cut lands **mid-move** (the
  new shot is already zooming out fast: ×0.50/0.5 s) — a "smash zoom" feel.
- Motion blur on fast moves (visible streaking at 0.5–1.5 s and after cuts).

## 3. Typography
- Captions: Roboto Medium, white, ~2.6 % H cap height, soft dark shadow, centred at ~71 % H, 1–4 words per chunk,
  fade-in ~0.1 s.
- Country labels: **rectangular chip** (no rounding), dark tint of the country colour (#6e0b0b on red, #0b1f6e on
  blue, #4b1a8c purple, #8a4a0c on orange, #8b0000 USSR, navy USA), white heavy sans (Roboto Black), lying in the
  map plane (rotated/perspective with it). Chips TYPE ON letter by letter while the box widens (≈12 letters/0.6 s).
- Flags: flat cards in the map plane with a soft drop shadow (NK flag rectangle; SK flag on white card).
- Emphasis words ("ENEMIES"): heavy white sans with strong red glow; IN = letters pop one by one L→R (~0.25 s);
  OUT = tracking explodes (letters spread ×3 along a slightly curved baseline), shrink + fade over ~0.6 s.
- Year stamps ("1910"): heavy white, 3D extruded (grey sides, shadow), fly **out of the camera** (starts larger than
  the frame, settles in ~0.5 s with motion blur); OUT = tracking explode like ENEMIES.
- Timeline bar: yellow bold years ("1910", "1945"), white dotted line with end ticks, map-anchored.
- Badges: round emblems (hammer & sickle on red, US flag disc) with dark ring + drop shadow, move across the map.
- Arrows: white dotted arrows growing outward from a country (expansion).

## 4. C6 0–29.3 s shot list (the v2 test target)
| t (s) | narration | picture |
|---|---|---|
| 0.0–2.0 | Do you know why North and South Korea are enemies? | wide East Asia; NK red + SK blue appear; push-in ×10 with cw rotation |
| 1.2–2.0 | — | NK flag + "North Korea" chip, SK flag + "South Korea" chip (map plane) |
| 2.0–4.6 | are enemies? They have no diplomatic relations | "ENEMIES" letter-pop in, red glow, hold; tracking-explode out 4.5–5.0 |
| 4.9–7.5 | divided by walls and barbed wire | push-in + tilt; hatch on both; big flags/chips; 3D concrete wall segments + barbed wire coils along the DMZ |
| 7.5–9.3 | and have technically been at war for decades | pull-out; mini flags fighting over the border (smoke puffs, motion lines) |
| 9.5–11.3 | Even though just 100 years ago | hatch off; purple wipe grows over both Koreas (S→N) |
| 11.3–13.5 | they were one country known as the Korean Empire | "Korean Empire" purple chip types on |
| 14.0–15.4 | But in 1910, | CUT → Japan orange close-up, fast pull-out; "1910" flies out of the camera |
| 15.4–17.6 | Japan, seeking to expand its empire, | "Empire of Japan" chip types on; white dotted arrows grow outward |
| 17.6–19.0 | annexed the Korean peninsula, | Korea purple → orange; orange grows over Manchuria |
| 19.0–22.7 | and Korea remained under Japanese control until the end of WWII | timeline bar 1910 —— 1945; slow swing |
| 23.0–24.6 | Just days before Japan's surrender, | CUT → Japan close-up; white flag waving (hand + cloth) |
| 24.6–27.3 | Soviet troops entered the peninsula from the north, | USSR red; "USSR" chip; hammer-&-sickle badges slide into N Korea |
| 27.4–29.3 | while the U.S. advanced from the south. | pull-out; US badges come up from the south; "USA" chip; "Japan" chip |

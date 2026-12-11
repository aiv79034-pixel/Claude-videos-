# CAMERA_SYSTEM.md — highest-priority system

Code: `engine/web/camera.js` (math, easing, paths, track), used by `runtime.js` (motion blur) and every 2D
component (`project()` pins overlays to lon/lat). Numbers come from REFERENCE_ANALYSIS.md §1.

## Model
- Earth is a unit sphere; the camera is a real perspective camera (vertical FOV 26°). A **state** is
  `{lon, lat, span, tilt, heading, roll}`: the ground point at frame centre, the visible width in km,
  tilt from nadir, heading (0 = north up), roll.
- One zoom parameter for everything: `span`. Globe framings are given as `globe: rFrac` (globe radius as a
  fraction of frame width) and converted to the equivalent span, so globe ↔ map is one continuous variable.
  Reference framings: globe hold `globe: 0.48`, opening globe `0.39–0.40`, continent ~2500–3500 km,
  country 800–1500 km, close-up 250–500 km.
- The 3D shader ray-casts this camera, so dives show real spherical perspective (limb curving past the frame).

## Keyframe track
```js
api.camera([
  { t: 0,    lon: -30, lat: 18, globe: 0.40 },                                     // arrive times
  { t: 3.5,  lon: 7,   lat: 38, globe: 0.50, ease: 'soft', path: 'direct' },        // rotate + grow
  { t: 4.6,  lon: 9.2, lat: 46, span: 2500, ease: 'dive', hold: 0.25, drift: {zoom: 1.5} },
  { t: 15.3, lon: 137.6, lat: 37.2, span: 1850, ease: 'ref', rho: 1.45 },           // long flight
])
```
- `t` = arrival time. A move starts at `previous.t + previous.hold`, so holds are explicit.
- `drift` keeps a held camera alive: `{zoom: %/s, pan: [dlon, dlat]/s, heading: °/s, roll: °/s}`.
  Map holds use 1.2–3 %/s push-in; globe holds use pan 0.5–5 °/s (rotation). The camera is never frozen.
- `path`: default **van Wijk–Nuij optimal zoom-pan** on the sphere (`rho` 1.3–1.5). It is the reference's
  curved trajectory: travelling far automatically climbs (zooms out) and dives back in; travelling near
  stays low. `path: 'direct'` = great-circle slerp + log-span lerp (rotations, small reframes).
- `tiltArc`, `rollArc`: add a sine arc to tilt/roll during a move (banking on long flights, ±2–4°).
- `overshoot: 0.03` adds a damped settle past the target (use on punch-ins only).

## Easing (fitted to the references)
Velocity profile v(x) ∝ x^A (1−x)^B, integrated:
| name | A, B | peak | use |
|---|---|---|---|
| `ref` | 1.6, 2.6 | 38 % | default moves, flights (measured dive profile) |
| `dive` | 2.2, 2.4 | 48 % | globe↔map dives/pull-outs: fast middle hidden by blur |
| `soft` | 1.4, 1.4 | 50 % | globe rotations, reframes |
| `out` | 0.6, 2.4 | early | punch-in that starts at frame 0 |
| `in` | 2.4, 0.8 | late | accelerate into a zoom-through |

## Durations (measured)
- Dive globe→country: 0.9–1.3 s. Pull-out map→globe: 1.0–1.4 s. Opening globe grow: 1.5–3.5 s.
- Country→country (same region): 0.6–1.0 s; continent→continent: van Wijk flight 2.5–3.8 s or
  pull-out + rotate + dive (≈ 2.2 s total).
- Holds: 0.4–1.4 s typical between moves, ≤ 4 s on maps, longer only on a rotating globe.
- 3–6 moves per 10 s. Every move must be motivated by a word in the narration: start the move 0.3–0.9 s
  BEFORE the place name so the camera arrives on it.

## Motion blur (automatic)
`runtime.js` measures screen motion between t±½ frame (pan px, zoom px at the frame diagonal, rotation px),
uses a 180° shutter and renders `ceil(px / (W/360))` sub-frames (1–16), accumulated in a float buffer. Zooms
therefore get true radial streaks, pans directional blur — exactly the reference look — while the HUD
(captions, counter) stays sharp. Timelines can force extra blur (`st.blur = n`) and a radial post blur
(`st.radial`, `st.radialC`) for zoom-throughs into character scenes.

## Transition grammar (never a plain cut between places)
1. **Dive** globe→map (`ease: 'dive'`) — default entry to a region.
2. **Pull-out** map→globe, rotate, **dive** — moving between continents.
3. **Flight** (van Wijk) — continuous travel when the narrator says "Meanwhile…", "X km east".
4. **Whip pan** — short lateral `path: 'direct'` move 0.3–0.5 s (heavy directional blur).
5. **Zoom-through** a flag/prop → character scene with radial blur (≈ 0.5 s), and back.

## Rules
- **NEVER leave a place while its sentence is still being spoken** (user feedback, borders500 v1: the camera drifted
  to China during the India line and the Mughal Empire was never shown properly). Give every key a `from` = end of
  the previous place's line (`lines.json` t1) and arrive just after the new place's name. Every transformation must
  finish on screen before the camera moves on.
- Subject at frame centre ±10 % (captions occupy 76–85 % height, counter 8–20 %: keep subjects in 25–72 %).
- No random zooms. No camera stops longer than one sentence on a map. Camera always arrives on the noun.

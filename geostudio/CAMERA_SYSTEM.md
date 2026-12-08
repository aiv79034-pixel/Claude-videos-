# Camera system (`engine/camera.py`, `engine/earth.py`)

One continuous virtual camera orbits a unit-sphere Earth. A shot is a `Key(t, lat, lon, alt, ease, roll, tilt, sx, sy, arc)`:
the camera aims at (lat, lon) from `alt` Earth radii, the aim point offset on screen by (sx, sy).
Between keys the aim point travels on the great circle (slerp), altitude interpolates in log space and rises
in an automatic arc (`peak >= 1.25 x angular distance`) so both ends stay in frame. A "map" is simply a low
altitude, so globe <-> map moves are real flights, never scaled pictures.

## Calibrated moves (from `analysis/out/timelines.md`)
| move | duration | easing | measured on refs |
|---|---|---|---|
| globe drift / push-in | whole line | linear | slow rotation + 2-4 %/s push; globe never fully static |
| dive globe -> map | 0.65-0.8 s | inout cubic | peak zoom 3.6-4.3 ln/s, heavy radial blur |
| pull-out map -> globe | 0.6-0.9 s | inout | peak 3.4-6.5 ln/s |
| globe spin to next region | 0.8-1.2 s | inout | directional blur, roll p95 5-22 deg/s |
| nearby pan (country to country) | 0.8-1.4 s | inout + small arc | pan p95 0.34-0.79 frame widths/s |
| hit / impact | 0.35-0.5 s | shake | tiny screen shake on booms |

Altitudes: wide globe 8.6; globe framing a continent 4.5-6; country group map 1.2-2.6; one country 0.5-0.9;
small country 0.3-0.5.

## Motion blur
`render.motion_blur` reprojects every pixel's 3D hit point with the previous frame's camera, giving a true
per-pixel flow field (radial during dives, directional during spins). 0.55 shutter, up to 14 taps, only when
flow > 1.5 px. Flag characters are composited before the blur so they smear with the ground; captions/counters after.

## Rules
- Every move must have a narrative reason (a new place is named, a reveal, a comparison).
- Prefer a continuous flight over a cut; cut only into an illustrated character scene (with zoom blur).
- Land a move on the stressed word (keys are placed with `at("word")`).

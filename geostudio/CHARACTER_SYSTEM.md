# Character system

## A. Flag characters (built in code, `engine/flagart.py`, `render.FlagActor`)
`FlagActor(code, path=[(t, lat, lon)], t_in, t_out, size, alt_ref, zoom_exp, emotions=[(t, emo)], poses=[(t, pose)],
says=[(t0, t1, text)], bounces=[t], shakes=[(t0, t1)], screen=(x, y), grow=[(t, mult)])`
- glued to a place (projected each frame, fades at the globe limb), or pinned in screen space for hero shots
- size scales with camera altitude by `(alt_ref/alt) ** zoom_exp` (0 = constant on screen)
- emotions / poses switch on narration words; `says` = silent speech text
- moving between countries: give `path` several entries (eased)

## B. Illustrated doll scenes (ChatGPT artwork + our animation)
The reference punchline scenes use chibi "pawn" dolls on a photographic background. The director generates the
artwork in ChatGPT from `REQUIRED_IMAGE_PROMPTS.md`; the engine animates it:
- dolls are delivered WITHOUT mouth and WITHOUT arms (plain skin area where the mouth goes); we draw an
  animated mouth (talking/emotions), arms and hands, blinks are drawn over the eyes
- each doll PNG gets a sidecar JSON with anchor points: `mouth`, `eyes` (left/right centres + radius),
  `shoulder_l`, `shoulder_r`, `feet_y`, `skin_rgb`
- background: vertical 9:16 photo-real or semi-real scene with empty floor in the lower 45 % for the dolls
- animation: gentle idle bob (1-2 % height), squash on beats, contact shadow ellipse, look direction,
  mouth shapes (closed smile, open talk, O, frown, grit), arms (down, wave, point, hips, shrug)
- entry: zoom-blur punch-in from the map; exit: hard stop on the last word or zoom-blur back to the globe

### Lessons from the first delivery (languages video)
- ChatGPT may return dolls with NO eyes as well as no mouth: set `"draw_eyes": true` in the sidecar JSON; the engine
  draws reference-style black oval eyes with a highlight, blinks, emotion brows (`DOLL_EMOTIONS`).
- Layout that matches the references: doll height 0.33 H, feet at 0.78 H (captions stay below the dolls),
  speech labels at ~0.415 H above each head, dolls at x = 0.29 / 0.71 W facing each other (`flip=True`, `point_dir`).
- Measure anchors by sampling the face skin mask (see the JSON files) and check with a still before rendering.

---
name: cineshorts-v2
description: Make a 9:16 geography/history explainer Short in the user's APPROVED CineShorts v2 style (approved 2026-12-19 on the Korea test) - flat 2.5D satellite map with a camera that never stops (push-ins, roll, smash-zoom cuts, perspective tilt beats), hatched country fills that wipe/grow, flags and dark label chips lying in the map plane and typing on, red-glow emphasis words that pop and explode, 3D numbers flying out of the lens, stand-up 3D props (walls, barbed wire, surrender flag, badges), dotted arrows, yellow year timeline, Roboto captions at 0.71 H. Use for any "why ..." / history / geopolitics explainer short, "cinematic" or "new style" requests, or when the user says CineShorts. The older v1 look stays available in the cineshorts skill (only on request). Not for "Imagine that every country..." GeoShorts (use geoshorts).
---

# CineShorts v2 (default CineShorts style from 2026-12-19)

The user approved this look after a 1:1 test recreation of reference C6 (Korea). Rule from the user: do NOT copy one
video - apply the same VISUAL STYLE to every new topic. The old v1 style (skill `cineshorts`, `engine/web/cine.js`
glow words / cloud wipes / serif titles) is kept and used only when the user asks for it.

## Read first
- `cineshorts/STYLE_BIBLE_V2.md` - measured look, camera, typography, element timings (section 5 = element rules).
- Template project: `geoshorts/projects/cinekorea/` (`timeline.js` is written with the library and doubles as the
  template; `shapes_spec.json`, `bake.json` grade block, `voice.json` with `fit_times`).

## Library: `geoshorts/engine/web/cine2.js`
`const C = makeCine2(api, { shapes, images })` then, in `drawWorld(t, ctx, cam)`:
| element | call | notes |
|---|---|---|
| camera | `C.camera(keys, [{t0, t1, deg: 22}])` -> `{camera}` | keys = api.camera keys; tilt beats for 3D props |
| country fill | `C.fill(ctx, cam, ['PRK'], {color: COL.red, hatch: 0.72, clip})` | flat or hatched, white hairline; `outline: 0` for merged areas |
| wipe / grow | `clip: C.circlePath(cam, lon, lat, r, 72, 0.35)` / `C.halfPlanePath(cam, latFront)` | organic grow from a seed, S->N wipe |
| label chip | `C.chip(ctx, cam, t, {text, lon, lat, km, bg: COL.chipRed, t0, t1, upright, tiltShrink})` | dark tint of fill colour, Roboto Black, types on |
| flag card | `C.flagCard(ctx, cam, t, {img, lon, lat, km, t0, t1})` | lies in the map plane, drop shadow |
| emphasis word | `C.popWord(ctx, cam, t, {text, t0, t1, lon, lat, size: 0.125})` | letters pop L->R, red glow, explode out |
| year / number | `C.flyNumber(ctx, t, {text, t0, t1})` | extruded white, flies from the lens, explodes out |
| arrows | `C.dottedArrow(ctx, cam, t, {from, to, t0, t1})` | thick white dashes, big head |
| year timeline | `C.timelineBar(ctx, cam, t, {t0, t1, from, to, labels: ['1910','1945']})` | yellow years, dotted bar |
| badges | `C.badge(ctx, cam, t, {kind: 'sickle' or 'flag', img, from, to, t0, dur, km})` | round emblems sliding in |
| 3D wall + wire | `C.wall(ctx, cam, t, {line, t0, t1, height: 125, panel: 62})` | concrete panels, posts, coils |
| flag fight | `C.fight(ctx, cam, t, {t0, t1, center, flags: [...], puffs: {...}})` | wobbling flags, smoke, motion lines |
| surrender | `C.surrenderFlag(ctx, cam, t, {t0, t1, lon, lat, km: 640})` | arm rises out of the map |
| captions | `C.captions(chunks).draw(ctx, t, W, H)` in drawHud | Roboto Medium 0.026 H at 0.71 H |
New prop types follow the same rules: drawn in the map plane or stood up with `project(cam, lon, lat, altKm / R_KM)`,
km-sized, soft drop shadow, pop/ease in with `C.punch` / `C.ease`. No peg dolls or people drawn here unless the user asks.

## Workflow
1. Script in the reference voice: a hook question, 1-4-word caption chunks, about 3 words/s. The user hears the
   narration first (Fish Audio clone of their voice, `tools/fishvoice.py`).
2. Shapes: write `projects/<p>/shapes_spec.json` (countries, admin-1 unions, hand-drawn historic polygons, box clips,
   minus) -> `python3 tools/cine2_shapes.py projects/<p>`.
3. `bake.json`: copy the `grade` block from `projects/cinekorea/bake.json` (calibrated to the references). Add regions
   for each close-up. Then `python3 -m engine.bake.bake projects/<p>/bake.json`.
4. `timeline.js`: copy `projects/cinekorea/timeline.js` and return `{flat: true, camera, shutter, ...}`.
   - Camera: never static. Push-ins with roll ±2-10°, a cut only at big topic jumps, landing mid-move (smash zoom-out).
     Use one tilt beat (about 22°) when a stand-up prop appears.
   - Each sentence gets a visual action on its key word. Hold the subject until its sentence ends.
   - Shutter: 1 on the opening push and after cuts, 0.3 elsewhere.
5. Stills first: `node engine/render.mjs <p> --w 480 --h 854 --stills ...`. Run a Sonnet QC agent on them (the Agent
   tool with model "sonnet"), comparing with the matching reference frames and scoring every element. Fix until it
   scores about 8 or more, then send the user a stills sheet and WAIT for OK.
6. Render: 4 parallel segments (`--from/--to/--out build/<p>/seg/sN`), concat, mix, mux. Deliver 1080x1920 plus a copy
   under 20 MB. Run QC (`tools/qc.py`). Commit and push.

## Sound
- SFX and music come only from professional libraries (Mixkit), never generated.
- The user wants the references' exact sounds. A fingerprint search (2026-12-19) of all 3,400 Mixkit SFX and 1,400
  Mixkit music tracks against C6, C7, C9 and C2 found NO exact match: the references do not use Mixkit audio. See
  `cineshorts/analysis_v2/AUDIO_MATCH.md` for the method and its positive controls.
- Never extract sound from the reference videos themselves, because that audio belongs to someone else.
- The user then said (2026-12-19): add the sound yourself, as before. So by default use the Mixkit SFX library roles
  (`whoosh_soft`, `whoosh_light`, `pop_soft`, `impact`, `boom_soft`, `land`, `tick`): few, soft, on cuts, chips and
  key words. Add quiet Kevin MacLeod music via `tools/mix.py --music assets/music/Investigations.mp3 --music-offset 0`
  (default −35.5 dB; never Local Forecast). Credit the music (CC BY) in the description.

# "Fridge Light" — production breakdown

49 s vertical 3D comedy short. 1080x1920, 30 fps, H.264 + AAC 48 kHz.
Everything (world, character, camera, light, sound) is built in code in this folder and renders
deterministically offline: the same frame number always gives the same image.

## 1. Reference analysis (visual reference only; not copied)
What we took from the style reference — the *look*, not its story, characters or shots:

| Aspect | Reference | Our implementation |
|---|---|---|
| Look | Clay/toy-like 3D, soft rounded forms, saturated but warm palette, dark ink outlines | Rounded primitives + PBR textures, screen-space ink outlines (`render/outline.js`) |
| Proportions | Big head, small body, stick-ish limbs, expressive eyes/brows | Pip: ~3 head-heights, big eyes with lids/brows, procedural mouth |
| Sets | Dollhouse cut-away rooms, then exterior street / town at night | Cut-away house (bedroom + kitchen), street with lamps, valley town |
| Camera | Continuous gliding camera, slow push-ins, travels between locations instead of cutting | One unbroken camera spline for the whole film (`camera/rig.js`) |
| Light | Warm interior practicals vs. cool moonlight, glowing windows, soft shadows | Bulb 2700 K, fridge 7000 K, moon key, HDRI fill, GTAO, bloom |
| Grade | Filmic, gentle contrast, teal shadows / warm highlights, vignette | ACES Filmic + split-tone grade shader |

The three comedy references were studied only for pacing: a short absurd premise, escalation in
3–4 beats, a pause before the punchline, a dry callback ending.

## 2. Script (original)
See `voice/script.txt`. Structure: hook (light dies) → absurd solution (fridge light) → problem
(door) → escalation 1 (drag the fridge) → escalation 2 (meter) → escalation 3 (all the street
lamps, whole town dark) → silence → snap (the switch was off) → callback (the fridge stays).

## 3. Assets & tech
- three.js 0.170, EffectComposer: GTAO → Bokeh DOF → Unreal bloom → ACES output → grade.
- Textures: ambientCG (CC0). HDRI: Poly Haven (CC0). Models: all procedural (free photoreal
  models clashed with the toy style, so props were modelled in code to stay consistent).
- Character: one reusable rig (`characters/character.js`) — joint hierarchy, analytic two-bone IK
  for hands/feet with FK blending, face rig (eyes, lids, brows, mouth), pose library and
  distance-driven walk cycle (no foot sliding, `characters/poses.js`).
- Camera: centripetal Catmull-Rom position + look-at splines, time re-parameterised with a
  monotone cubic so speed is continuous (no jumps, no hard cuts); FOV, roll and focus keyed.
- Story timing: every action is keyed to word timestamps of the narration (`story/cues.js`).

## 4. Voice
Cloned "Ethan" voice from the repo voice kit (`../voice/`), Chatterbox TTS, two seeds per line,
best take chosen by Whisper match, then assembled with comic pauses (`voice/assemble.py`).

## 5. Sound
All SFX and music are synthesized (no samples, no licensing): `audio/sfx.py`, `audio/music.py`.
Score sections follow the beats: warm lullaby → cut at the click → sneaky pizzicato → march →
heavy drag → accelerating groove under the meter → three rising stingers ("Still. Not. Bright
enough.") → heist → drone + choir on "very confident bedroom" → silence for the switch reveal →
music-box lullaby to the end. Beds: fridge hum when the fridge is lit, room tone inside, crickets
outside (follows the camera). Music ducks under speech. See `audio/cues.md`.

## 6. Render
`npm run build`, then `node tools/render.cjs video out/x.mp4 <f0> <f1> 1080 1920` in parallel
chunks, concat, mux with `audio/mix.wav`.

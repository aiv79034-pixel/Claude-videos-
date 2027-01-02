# Style rules learned from three reference recordings (2026-12-27)

The main rule: **every topic gets its own visual world**. Pick it before drawing anything.

| Reference | World | Type and labels | People | Colour |
|---|---|---|---|---|
| Whatnot (app scandal) | app screens, phone strips, glowing cards | humanist sans, name cards with blue glow | faceted dark figures with white rim light | teal and navy, neon outlines |
| Dark web case | desk scenes, macro shots of a pixelated screen, thin line icons | typewriter font in thin blue or red boxes that glitch in | realistic 3D people, the same room turns from neutral to red | near-black, one red, one blue |
| Diamond heist | CCTV look, evidence board, torn paper | tape labels, date and place stamps | white statue-like figures in real clothes | orange against teal, red rim light |

Constant in all three:
- 2:1 picture, 25 fps. No burnt-in subtitles.
- Cuts in the first minute: one every 1.3 to 2.3 s. After that every 1.7 to 3.8 s.
- Opening order: a person or an event in 3D, then real footage, then "it is not what it seems", then the source credit.
- Real footage, documents and 3D are mixed; the same look rarely lasts more than three shots.
- Tiny source line bottom-left on every shot. "Illustrative example" or "Abstract visualization" top-right where something is not real.
- Documents are tilted, blurred at the edges, with one highlighted phrase that appears in time with the voice.
- The camera never stands still: slow push, drift or rotation in every shot.
- Narrator: plain, calm, short sentences. No laughs, no sighs. Real people supply the emotion.

## World chosen for Hansa

Red is the market, blue is the police. The film starts neutral, turns red with AlphaBay and Hansa, and turns blue as the police take over. Typewriter font in glitching boxes, a macro screen look, one office room that changes colour, rim-lit figures.

## 3D scenes: how they are made (user's rule, 2026-12-27)

- three.js (or C++), not Blender, because it renders faster here. It must still look as real as Blender.
- Use assets that already carry real recorded movement. `film/retarget.js` moves a recorded motion from one character to another and keeps the hands on the keyboard.
- `film/s3d.js` averages 12 passes per frame with a moved lens, key light and ceiling light. That gives soft shadows, contact shading and camera blur.
- Before rendering, look at every seated figure from the side, behind and above: seat under the hips, back against the chair, feet on the floor, hands on the keys.

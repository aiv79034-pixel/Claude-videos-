# ChatGPT image prompts: peg dolls and scene backgrounds

Paste these prompts into ChatGPT's image generator. Save each result as a PNG in `assets/dolls/`, for example `assets/dolls/napoleon.png`.

The engine adds the face (eyes, eyebrows, mouth and expressions) and the black stick arms itself. So every doll must come with a blank face and no arms.

---

## 1. Master doll prompt (copy it and change only the [CHARACTER] line)

```
Create a single cute "peg doll" cartoon character, full body, front view, centered, on a plain flat pure WHITE background (#FFFFFF) with NO glow, NO vignette, NO shadow and NO border around the character.

STYLE (very important, keep identical for every character):
- Hand-drawn 2D cartoon illustration, like a modern YouTube history-explainer channel.
- Shape: a wooden peg doll. A big perfectly ROUND head (about 45% of total height) sits directly on a smooth bell-shaped body (like a chess pawn). The body flares gently and evenly, is about 1.3x as wide as the head at the bottom, and ends in a flat base with softly rounded bottom corners. Both sides of the body are symmetrical smooth curves with nothing sticking out. No neck, no legs, no feet.
- Thick dark-brown/black outline (uniform weight), clean vector-like lines.
- Soft cel shading: light comes from the upper-left, and the right side of the body and head is a bit darker. Subtle paper texture, no gradients that look 3D/plastic.
- Muted, slightly desaturated historical colours.

FACE: completely BLANK. Plain smooth skin-coloured face, with NO eyes, NO eyebrows, NO mouth, NO nose, NO cheeks/blush. Hair, beard, moustache and hats are allowed. Keep the centre of the face empty and evenly lit.

ARMS: NO arms and NO hands at all. The costume is painted onto the body like on a peg doll.

[CHARACTER]: <describe here: who, era, clothes, hat, hair, beard, colours, any badge/sash/medal>

Output: one character only, no text, no shadow on the ground, plain white background, PNG, 1024x1536, character fills about 90% of the height.
```

> Tip: if ChatGPT draws eyes or arms anyway, reply: **"Same image, but remove the eyes, eyebrows, mouth and arms completely. Leave a blank face."**
> The engine cuts the white background out automatically (`python3 -m engine.cutout raw.png assets/dolls/name.png`). A black background also works, but white gives the cleanest edges.

---

## 2. Ready-made [CHARACTER] lines (examples)

| File name | [CHARACTER] line |
|---|---|
| `napoleon.png` | Napoleon Bonaparte, 1800s: dark-blue French general's coat with gold buttons and epaulettes, white waistcoat, red sash, black bicorne hat worn sideways with a tricolour cockade, short dark-brown hair |
| `us_diplomat_1946.png` | 1940s American diplomat: charcoal-grey double-breasted suit, white shirt, dark-red tie, grey fedora hat, short neat brown hair |
| `danish_official.png` | 1940s Danish government official: navy suit, white shirt, small Danish flag pin on the lapel, round glasses drawn ONLY as frames (no eyes visible) on the blank face, light blond combed hair |
| `us_airman.png` | 1950s US Air Force airman: olive-green flight jacket with a fur collar, US Air Force patch, garrison cap |
| `inuit_hunter.png` | Greenlandic Inuit hunter: white and grey fur parka with the hood up framing the face, patterned trim, black hair visible at the fringe |
| `viking.png` | Norse Viking: green wool tunic, brown leather belt, fur-trimmed cloak, iron helmet with two horns (cartoon style), big braided ginger beard (mouth area left blank and covered by the beard) |
| `british_redcoat.png` | 18th-century British soldier: bright red coat with white crossbelts, brass buttons, black tricorne hat, powdered white hair tied back |
| `king_generic.png` | European king: purple robe with an ermine (white fur, black spots) collar, red cape, golden crown, brown hair |
| `american_founding_father.png` | 1800s American statesman: black coat, white cravat, powdered white hair tied back |
| `modern_tourist.png` | Modern American tourist: Hawaiian shirt, camera strap across the body, baseball cap |
| `scientist.png` | Scientist: white lab coat over a blue shirt, messy grey hair |
| `pirate.png` | Golden-age pirate: long brown coat, striped shirt, red bandana, black tricorne with a skull, black beard |

Keep the same **master prompt** every time and change only the [CHARACTER] line, so all dolls match.

---

## 3. Background scenes (for the scenes where the dolls are "inside a room")

The references sometimes cut from the map to a full-screen illustrated scene with 2-3 dolls standing in it (a pub, a president's office, a beach, a snowy shore).

```
Vertical 9:16 illustration (1080x1920) of [PLACE], in a soft semi-realistic illustrated style like a cozy animated explainer: warm lighting, slight depth-of-field blur on the far background, eye-level camera, EMPTY floor area in the lower 40% of the image where characters will stand later. No people, no characters, no text.
[PLACE] examples:
- a 1940s government office in Washington with a wooden desk, an American flag, a window with daylight
- a cozy British pub interior with a wooden bar and bottles on shelves
- a tropical beach with palm trees and turquoise water
- a cold Greenland rocky shore with snowy mountains and a glacier in the distance
- a royal throne room with red carpets and golden pillars
```

Save these as `assets/scenes/<name>.png`.

---

## 4. Props (optional)

```
A single [PROP], cartoon illustration, thick dark outline, soft cel shading lit from the upper-left, isolated on a transparent background, PNG, no text.
[PROP]: a wooden sailing ship with white sails / a stack of gold bars / a rolled paper scroll with a red wax seal / a stone castle / a cartoon explosion / a sack of money with a $ sign / a military cargo plane seen from above
```

Save these as `assets/props/<name>.png`.

---

## 5. What the engine adds on top of a doll
- **Face:** dot eyes, eyebrows and mouth. Expressions: `neutral, happy, joy, smug, angry, furious, sad, cry, shock, surprised, worried, confused, determined, suspicious, sleepy`. It also blinks on its own and moves the mouth while talking.
- **Stick arms:** thin black curved lines. Poses: `rest, hips, wave, raise, cheer, point, present, shrug, think, facepalm, cross, hold, fist, shock`. It can also add props in the hand: `pointer, sword, glove`.
- **Movement:** the doll pops in, breathes and bobs gently, and has a soft shadow on the map. A defeated doll turns grey and tilts.

If the engine puts a face in the wrong place on a ChatGPT doll, create `assets/dolls/<name>.json` like this (values are fractions of the image size):
```json
{"face": [0.5, 0.30], "head_r": 0.22, "shoulders": [[0.22, 0.6], [0.78, 0.6]]}
```

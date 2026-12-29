# STORY_STYLE_ANALYSIS.md — cartoon storytelling style (16:9)

User brief (story videos): copy the **storytelling, narration, visual representation, backgrounds, lighting,
colour grading, SFX and music** of the reference video (`refs/tmb/ref.mov`, 6:35, Greek-myth cartoon, local only);
**characters** must instead look like the three user images (`refs/tmb/*-image.jpg`: stick-figure cast — big white
round head, very thick black outline, heavy brows + half-lidded eyes, black stick limbs, coloured tunics, beards,
helmets, crowns, shields). Map animations stay our own globe engine. Narrator = the user's cloned voice; side
characters get separate natural voices later. Output **1920×1080 (16:9)**. Backgrounds are made **in code**
(user decision), with realistic, mood-driven lighting and grading like the reference.
Analysis data: `analysis/tmb/` (contact sheets every 2 s, transcript, CLAP audio tags on the Demucs music+SFX stem).

## 1. Narration & storytelling
- Fairy-tale opener, past tense: *"Once upon a time, long before men wrote history on paper, the Mediterranean was
  ruled not by heroes, but by monsters and the kings who made them."* Big promise in the first sentence.
- Classic dramatic storyteller voice, **punctured by deadpan modern asides** every 15–30 s:
  *"But since daddy Zeus is a horrible father…"*, *"…probably the reason nobody ever made this into a Disney movie."*,
  *"…understandably less than thrilled to learn…"*, *"after a brief discussion over whose fault this entire mess
  actually was…"*. Understatement is the main joke device.
- Short, vivid, cinematic sentences; concrete sensory images (*"white as bone, its coat glowing like moonlight on
  water"*). Rule of three (*"sunk his ships, destroyed his palace, or simply taken back the crown"*).
- Story beats: setup → conflict → ironic twist → consequence → cliff-hanger ending (*"Somewhere with no way out."*).
- Narration ~2.5 words/s, with long **narration-free stretches** where characters act and speak in short lines
  (subtitled), and silent visual gags carry the beat (music + SFX only).
- Character dialogue: short, modern-sounding, funny (*"Open the door!" "At this hour?"*, *"Again?"*).

## 2. Shot grammar & visual representation
- 16:9, slow continuous camera: push-ins on faces, gentle pans along sets, occasional top-down shot, whip/blur
  transitions, fades through black, title cards ("9 MONTHS LATER").
- **Parchment flashback mode**: sepia ink drawings on aged paper (map of the Mediterranean, figures as brown ink
  silhouettes with a soft glow, hand-lettered labels "CRETE", "MINOS"), candle-lit desk framing at the start.
- **Full colour mode**: characters in detailed painted sets; lots of close-ups (head fills frame), two-shots,
  over-the-shoulder; foreground objects out of focus (depth of field).
- Expressions drive the comedy: deadpan half-lidded eyes, angry brows, shouting mouths, sweat, blush, tears.
- Names appear as small labels over characters on first appearance; dialogue as small subtitles with the speaker
  name in a coloured tag.
- FX: lightning, fog banks, glowing magic auras, light shafts, fire, motion streaks, camera shake on impacts.

## 3. Backgrounds, lighting, grading (to reproduce in code)
- Painted, detailed environments with soft cel shading and darker outlines than the characters: palace halls
  with ornamental bands (circles, meanders), columns, doors, beds, torches; exteriors with layered mountains,
  hazy distance, trees, grass, sea.
- Lighting is **motivated and realistic**: window light shafts, torch/candle pools with warm falloff, moonlight rim,
  sunset back-light with bloom, lightning flashes.
- Grades by mood (measured on the sheets):
  - **warm day / sunset**: golden highlights, teal-ish shadows, soft bloom.
  - **night**: deep blue-teal (#1d3346 → #4a6f86), cool rim light, high contrast.
  - **parchment flashback**: sepia (#b98a5a paper, #5a3a22 ink), vignette, paper texture, grain.
  - **anger / danger**: red-orange wash over the scene (#c8483a).
  - **interior torch-lit**: amber key (#ffb35a) + magenta/teal walls.
- Always: vignette, slight film grain, soft focus on far layers, bloom on light sources.

## 4. Sound (CLAP tags on the Demucs music+SFX stem, `analysis/tmb/clap_novocals.json`)
- **Music** sits low under the voice (stem −30…−40 dBFS while the narrator talks): whimsical storybook underscore —
  gentle harp/lyre, light comedic orchestra (pizzicato), soft "lo-fi" pads — switching to **dark ambient drones and
  rumbles** for dramatic scenes (58–80 s: ocean turns black, the bull appears), and choir/drone swells for reveals.
- **SFX palette**: cartoon accents (boing, squeak, slide whistle, comedic stings) on gags; cinematic (rumble,
  ominous boom, thud, riser, heartbeat, thunder) on drama; foley (paper rustle, quill, footsteps, door creak, clock).
- Never claim to have identified the reference tracks; use licensed music/SFX of the **same type and mood**.

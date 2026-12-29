---
name: berry-shorts
description: Imagine-every-country Shorts (9:16) in the look of the user's reference channel Geoberry (asked 2026-12-27) - satellite map, big flag characters with black frames and thin arms, Fredoka One speech, chunky 3D country names, and a DIFFERENT visual idea for every topic. Use when the user asks for an imagine or what-if-every-country Short, names Geoberry, or says is channel jaisa. The other styles (globetales, atlas, geoflow, geoshorts) stay unchanged.
---

# Berry Shorts

Kit: `engine/web/berry.js` (flag, speech, name, tag, cap). Proof: `projects/berrytest`. Map: `"shared": [...]`, grade `assets/grade/geoberry.json`
(fitted on 10 stills, sea error 3-17 of 255). Voice, mix, render commands: `../geoflow-shorts/SKILL.md`. Simple Hinglish with the user, scripts in English.
Studied: 144 stills of the 48 newest Shorts, plus 8 full clips that are local only (`refs/R1-R7`, `refs/oneletter`), transcripts in `analysis/transcripts/`.

## Rule 1: every topic gets its own visual (the user's main complaint, 2026-12-27)
Never just tint or flag-fill the countries. Before the timeline, write one line: "In this video a country turns into ___, and you see it as ___."
| Topic type | What the reference shows |
|---|---|
| food, dessert, dish | the country shape is filled with a photo texture of the food, or a real object sits on it (oven, pan) |
| flag topics | the flag is painted inside the borders, big emblems stand up |
| letters lost, added, mixed | 3D letters fall, break, are lassoed; the changed letters get another colour |
| autocorrect | keyboard keys instead of letters; internet endings: a blue web link sticker |
| words come true | the thing itself: lava, mould with fuzzy edges, pests, a plane, a hole in the coast |
| growing, insults, comments | the country swells like a balloon, with a number |
| stolen, made in | cut-out objects fly between countries |
| quarrel or punch line | 1-3 s cut to a photo place with two peg dolls in national dress |
Peg dolls, photo places and object cut-outs come from Gemini prompts in `REQUIRED_IMAGE_PROMPTS.md`; never draw people.
Peg dolls: use the recipe in `REQUIRED_IMAGE_PROMPTS.md` (chubby, head = half of the height, bell body, NOT wooden cones). Compare faces side by side with `projects/facetest` after any change.
Memory: at most 5 map regions and 2 renderers at once; the renderer now stops when the GL context is lost.
Peg doll prompts must ask for a completely blank face and no arms: the engine draws and animates eyes, brows, mouth and arms. Give the user all prompts together in ONE copyable block in chat.

## Look
- Camera straight from above, whole globe on a green-to-navy sky for openings and finals, one subject centred at 0.45-0.5 H.
- Tints rose, mustard, purple, orange, brick, pink at 0.62 over the terrain, thin white border. Only the countries in the story are tinted.
- Flags 0.11-0.20 W in a crowd, 0.22-0.40 W when talking. No cloth wave. Speech: 1-6 words, max two lines, word by word, no box.
- Names Archivo Black, cream, extrusion in a dark shade of the tint; important letters gold. Captions Roboto Bold 44 px at 0.803 H, 1-4 words.

## Script (7 transcripts)
"Imagine that every country on Earth ..." then 4-5 beats, about 85-135 words, 41-51 s. Each beat: place change ("Meanwhile, way up north"), what happens, what it does to
the neighbour, a 1-6 word quip. The last beat turns the rule against the winner. Own jokes and own ideas only; do not copy a script or remake a video just published.

## Voice
Reference narrator: 2.7-2.8 words per second at the start, 147-184 Hz, pitch spread 5-6.7 semitones.
NEVER set `prosody.speed` or stretch a take: the user heard it at once as robotic (2026-12-27). Take pauses from punctuation and shorter sentences instead.
The user likes the quality of the library character voices (Jasphina e9b134e4..., Verity 711cf3ed..., s1, untouched speed) and wants that quality everywhere.
Narrator candidates sent 2026-12-27 (`deliver/narrator_1..5.mp3`): 1 own clone 3.2 w/s, 2 Ethan 536d3a5e..., 3 Adrian bf322df2..., 4 Dynamic Male Storyteller
2d3034bc66024ce3aaf6aac610aa3f7f (2.6 w/s, 165 Hz, spread 5.4: closest numbers to the reference), 5 Warm Storyteller 5c8dc6a6.... Use the one the user picks.
Never clone the channel's narrator or characters without written permission of the speaker.

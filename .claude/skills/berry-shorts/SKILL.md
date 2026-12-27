---
name: berry-shorts
description: "Imagine / What if every country..." Shorts (9:16) in the look of the user's reference channel Geoberry (asked 2026-12-27) - green-brown satellite map, big flag characters with black frames and thin arms, Fredoka One speech, chunky 3D country names, and a DIFFERENT visual idea for every topic. Use when the user asks for an "imagine" or "what if every country" Short, names Geoberry, or says "is channel jaisa". The other styles (globetales, atlas, geoflow, geoshorts) stay unchanged.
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

## Look
- Camera straight from above, whole globe on a green-to-navy sky for openings and finals, one subject centred at 0.45-0.5 H.
- Tints rose, mustard, purple, orange, brick, pink at 0.62 over the terrain, thin white border. Only the countries in the story are tinted.
- Flags 0.11-0.20 W in a crowd, 0.22-0.40 W when talking. No cloth wave. Speech: 1-6 words, max two lines, word by word, no box.
- Names Archivo Black, cream, extrusion in a dark shade of the tint; important letters gold. Captions Roboto Bold 44 px at 0.803 H, 1-4 words.

## Script (7 transcripts)
"Imagine that every country on Earth ..." then 4-5 beats, about 85-135 words, 41-51 s. Each beat: place change ("Meanwhile, way up north"), what happens, what it does to
the neighbour, a 1-6 word quip. The last beat turns the rule against the winner. Own jokes and own ideas only; do not copy a script or remake a video just published.

## Voice
Reference narrator: 2.7-2.8 words per second at the start, pitch spread 5-6.7 semitones. Our older takes: 3.7 and 4.1. Use the user's own clone (s1) with
`prosody.speed` 0.84, temperature 0.8-0.92, and pick the take with the widest pitch. Never clone the channel's narrator or characters (no permission);
characters use generic library voices.

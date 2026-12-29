---
name: countryball-shorts
description: Make a vertical countryball dialogue Short (flat colour Europe/world map, flag balls with half-moon eyes, helmets/hats/rifles, voiced lines popping in as big red/white text above the speaker, music-only fight/face-off ending, "WHO WINS?") in the style of the user's 3 countryball references of 2026-12-20 (refs/new3/v1-v3, local only). Use when the user asks for a countryball / polandball-style map video, "gend wali video", or names those references.
---

# Countryball Shorts

## Format (measured on refs/new3/v1-v3, 24-32 s each)
- 0-16 s: 6-8 short voiced lines (taunt -> answer -> twist -> "w-wait..." -> punchline). One line per speaker turn.
- 16 s-end: music only, fights/face-offs (swords in v1/v3, rifles in v2), losers bounce off; v1/v3 end on "WHO WINS?".
- Music: one driving electro beat ~129 BPM under everything (we use Mixkit "Karma" from 96 s; never rip the reference track).
- Script: same STRUCTURE and timing as the reference, our OWN wording (never copy lines). No Nazi symbols (use Imperial
  tricolour + steel helmet for WW2 Germany).

## Visual spec (engine/web/cball.js holds it in code - always use it)
- Ball: squashed oval rx 1.08 r / ry 0.94 r, flag straight inside, black outline 0.075 r, inner rim shadow, soft drop shadow down-right.
- Eyes: small, LOW (centre +0.2 r), close (+-0.27 r); white half-moons (flat lid on top, round bottom), black outline 0.05 r,
  grey gradient at the bottom. Modes open / angry (lids slope down to the centre) / half (sleepy) / smug / closed (arc) / wide (O).
- Props: user images in assets/props/cb/ (white bg removed): helmets sit ABOVE the eyes, rifles across the bottom (below the eyes),
  sunglasses over the eyes, crown small on top. Prompts template: projects/wakegermany/PROPS_PROMPTS.md.
- Text: uppercase Roboto 900, ~0.095 W; v2 = red #ff1d43 with black outline, v1/v3 = white with black outline; words pop in
  one by one across the voice line; placed above the speaker (with hats) and clamped on screen.
- Map: flat colours, no satellite, ocean slate #5b6987, neutral land #dcdfe5, faint borders; colours change per era with staggered
  spreads; camera = smooth eased pans/zooms onto the speaker + slow drift + short shakes on hits (cam keys in the timeline).

## Pipeline
1. `projects/<p>/lines.json` (id, who, text, say with Fish emotion tags, fish voice id). Voices: Fish library generic voices
   with the right accent (German/French/Russian native voices speaking English), never real-person/celebrity models.
   `/home/user/cbenv/bin/python tools/cbvoice.py projects/<p>` (3 takes, keeps the most expressive one Whisper understands).
   Tags that a voice reads aloud (e.g. "(anxious)") -> remove and re-run with `--only id`.
2. `europe.json` from Natural Earth 50m (see the wakegermany build), `bake.json` with no regions, bake.
3. Timeline: copy projects/wakegermany/timeline.js (AT = line start times, phases, cam keys, colour(), cast()).
4. Stills 540x960 -> look -> send stills + audio preview (voice_raw.wav + music_bed.wav via tools/mix.py, music-db ~-27,
   music -7 dB under dialogue, full in the music-only ending) -> on OK render 1080x1920 (+ small copy <20 MB).

## Voice flow (user feedback 2026-12-21: no stop-start delivery)
- Write each line to be said in ONE breath: commas instead of full stops/"!" between clauses, contractions ("won't", "you're").
- Do NOT put Fish emotion tags in `say` for these voices (German/Polish/French voices read "(panicked)" etc. aloud); plain text only.
- `tools/cbvoice.py projects/<p> --takes 5` picks the take Whisper understands (>=0.85) with the best expressiveness minus the longest pause.
- Then `python3 tools/tightvoice.py projects/<p>`: every internal pause >90 ms becomes 50 ms, then cartoon pitch +3 st / x1.25 -> audio/dlgfx.
- Gap between lines 0.03 s; a hard-to-say word can be respelled only in `say` (e.g. "Rusha" for Russia with the Polish voice).
- Vivid style (reference v4 "Germany's hand"): engine/web/cball4.js + projects/germanyhand/timeline.js as the template.

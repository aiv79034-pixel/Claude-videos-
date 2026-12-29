---
name: geoshorts
description: Make a 9:16 geography/history YouTube Short in the user's approved GeoShorts style - "Imagine that every country on Earth..." / "What if every country went back to its borders from 500 years ago" - photoreal satellite globe, flags flowing INTO the country being talked about, flag characters with written reactions, the user's cloned narrator voice, quiet music, 1080x1920 + a <20 MB copy. Use whenever the user asks for a geo short, map short, "flag wali video", "borders video", "part 2", a new topic in "hamari shorts style", or gives a geography script/voice-over - even if they don't name the style.
---

# GeoShorts (9:16 geography Shorts) - the approved house style

Everything lives in `geoshorts/`. **Read `geoshorts/CLAUDE.md` first and follow it exactly**; it is the full
production manual (engine, bake, voice, QC, lessons). This skill is the short checklist so the style is never lost.
Long 16:9 videos are a different pipeline - do not mix them with this one.

## Non-negotiable user rules
- Output **1080x1920 only** + a 2-pass copy **under 20 MB** (`vb = 18.5*8*1024/dur - 128` kbps); the user cannot
  download files over 20 MB. Keep the CRF-22 HQ copy in `geoshorts/deliver/` too.
- Narrator = the user's own cloned voice (Chatterbox, `tools/narrate.py`, tempo 1.19). Emotion tags allowed
  (`[curious] [excited] [question] [punchline]`, Turbo `[chuckle] [sigh] [gasp] [sarcastic]`). No cough.
- Music quiet (-35.5 dB); SFX few, soft, quiet.
- Flag/image goes **inside the country being talked about** (R5 look: flows in from a seed, waves, ~80 % alpha,
  terrain visible). Nothing floating over other countries. Use real historical flags when available
  (Wikimedia/flagcdn, licence recorded in `ASSET_LIBRARY.json`).
- People (kings, princes...): show a **framed portrait poster** (gold frame + name plate, HUD, pops in, sways),
  using public-domain paintings - NOT masked inside the country.
- Flag-character reactions are **written above the character** (dark pill label), in `reactions.json`; voiced only
  if the user asks (then their own Kokoro->Chatterbox voices via `tools/charvoices.py`, never the narrator clone).
- Camera stays on a subject until its sentence ends; short motivated moves on words.
- Never draw peg dolls/people/backgrounds yourself - write ChatGPT prompts in `REQUIRED_IMAGE_PROMPTS.md`.

## Order of work (always)
1. Script per `geoshorts/SCRIPT_STYLE_GUIDE.md` (hook "Imagine that every country on Earth...", present tense,
   100-135 words, 40-50 s, 4-5 beats, "But the big winner is...", irony ending). Fact-check every claim.
   **Show the script, wait for OK.**
2. Narration -> send `deliver/<p>_narration.m4a`, wait for OK.
3. `bake.json` (custom territories: admin1 / poly / except), `timeline.js` (copy `projects/borders500b/timeline.js`
   or `projects/oldest/timeline.js`), stills contact sheet `deliver/<p>_stills.jpg`. **Self-check overlaps,
   cut labels, white-on-white text, wrong flag framing (one bbox per country), then send stills, wait for OK.**
4. `tools/produce.sh <p> final --skip-bake --skip-voice` -> QC -> fix -> compress -> send small copy + SEO
   title/description/tags (+ any CC BY credits).
5. Small fixes later: re-render only the changed ranges (`render.mjs --from/--to`) and splice (see CLAUDE.md).

## Reference projects
`borders500` (Part 1), `borders500b` (Part 2, posters), `oldest` (historical flags), `hidden` (props, voiced
characters), `flags`, `allies`, `smallest`. Commit and push every step on the session branch.

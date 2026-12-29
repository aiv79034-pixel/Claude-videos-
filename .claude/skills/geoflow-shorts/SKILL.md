---
name: geoflow-shorts
description: The user's CURRENT style (Dec 2026) for 9:16 map Shorts, in two formats - (A) facts/explainer videos like "USA facts" and "Strait of Hormuz", (B) "What if every country..." videos like "namewrong". Use for any new map, country, geography or what-if Short unless the user names an older style. Where it differs from geoshorts/CLAUDE.md or the older skills, this file wins.
---

# GeoFlow Shorts: the current house style

Work inside `geoshorts/`. On a Mac, do `geoshorts/MAC_SETUP.md` first. Engine background: `geoshorts/CLAUDE.md`.
Talk to the user in simple Hinglish. They are not a programmer: do the work yourself, never hand them code.

## Two formats
| | A. Facts / explainer | B. "What if every country..." |
|---|---|---|
| Copy from | `projects/usafacts`, `projects/hormuz` | `projects/namewrong` |
| Opening and ending | Straight on the map. NEVER show the Earth from outside | Globe view is fine |
| Camera | One continuous move, no cuts, always drifting, roll + 3D tilt, wide shots `span` <= about 4200 with tilt 0 | GeoShorts camera: dive in, stay until the sentence and quips end, then fly on |
| Script | Hook question, "Look,", "You see,", real checked facts, about 170 words | Copy the tone of `analysis/transcripts/R1-R7.txt`: one absurd rule, physical jokes, "But the big winner is...", ironic last line. No dates, no statistics |
| Countries | As the topic needs | Only big, famous countries an international audience knows |
| Characters | None | Flag characters with short quips, written AND voiced |

## Rules the user has set (do not break)
**Text**
- Main words, facts, numbers: Roboto Black / Poppins, glowing, flying out of the camera (`F.flyWord`, `F.typeWord`, `F.stat`).
- Place names only: pencil font Gochi Hand in highlighter colours (`F.pencilText`), never white.
- Never a box, chip or dark background behind any text. In format B set `S2.SPEECH.style = 'flow'`.
- Circles look drawn by pencil, in a highlighter colour (`F.handCircle`).
- Words stay on screen as long as the narrator is talking about them.

**Picture**
- Show literally what the narrator says. "Sits on Belgium" = lift the country and put it on Belgium (`F.liftShape`).
- Exception: when a country takes over its real neighbours (England over the UK, USA over the Americas), let its flag
  flow over them (`st.flagFill` + `st.grow`), do not stretch its shape.
- Vivid highlight colours; high-resolution satellite detail on close-ups (`"source": "eox", "match_gibs": true`, z9-z12,
  with a generous bbox so a tilted view never shows the region's edge).
- No overlaps: labels, quips, characters and big words must not cover each other or leave the frame.
- Do not draw props yourself. Write Gemini prompts for the user, then clean their images with `tools/clean_props.py`.
- Build on `engine/web/flow.js`. Do not take anything from `engine/web/cine2.js`; the user rejected its words.

**Voice**
- Narrator = the user's own cloned voice, the whole script in ONE take: `tools/fishvoice_whole.py`. Never line by line,
  never squeeze pauses.
- Characters = generic Fish library voices, best of 4 takes: `tools/quipvoice.py`. Never real people. Plain text, no
  "(angry)" tags, because the voices read them aloud.

**Sound:** Mixkit only, never generated. BGM is Mixkit #667, start at 3 s, -28 dB. Few, soft SFX (roles in `assets/sfx/library.json`).

**Never:** other creators' scripts, clips or sounds; real-person voices; Marvel/DC characters; Nazi symbols; invented facts or QC scores.

## Order of work (P = project name)
1. Script first. Show it and wait for the OK. Fact-check format A with a web search.
2. Create `projects/P/`: `script.txt` (each line starts `Narrator: `), `voice.json` (copy namewrong's, edit `respell` for
   hard names), `flow_shapes.json`, `bake.json`, and for format B `reactions.json` (`after_line`, `country`, `text`, `fish`, `mood`).
3. Voice:
   ```
   python3 tools/fishvoice_whole.py projects/P
   python3 tools/quipvoice.py projects/P            # format B only; for format A: echo '[]' > projects/P/audio/reactions_voiced.json
   python3 tools/assemble_voice.py projects/P
   python3 tools/align_voice.py projects/P
   python3 tools/captions.py projects/P
   ```
   Send the audio and wait for the OK.
4. Maps: `python3 tools/flow_shapes.py projects/P` and `python3 -m engine.bake.bake projects/P/bake.json`.
5. `timeline.js`: copy the closest project above. Take every time from the spoken words (`at('word')`), never hard-code seconds.
6. Self-check BEFORE showing anything: `node engine/render.mjs P --w 432 --h 768 --stills 0.5,1.5,2.5,...` (one per second),
   join them into contact sheets, look at every frame, fix overlaps, hidden labels, cut-off words, empty frames.
7. Stills: the user's latest preference is to see a stills sheet first for a new format B video. If they say not to send stills, skip it.
8. `bash tools/render_final.sh P`, then check a contact sheet of the finished file. Deliver `deliver/P_small.mp4` (under 20 MB).
9. When asked: title, description, tags, pinned comment (copy `projects/namewrong/YOUTUBE.md`; keep the EOX CC BY credit if EOX imagery is used).

## Lessons
- GIBS tiles fail at z8 and above: use `eox` there.
- Leave clear space around flag characters. They are wide, and labels placed near their anchor end up hidden.
- When the camera zooms out, words pinned to the map move closer together. Check the zoomed-out frame too.
- `assemble_voice.py` cuts the narrator only in real silence. Keep it that way.

---
name: longmap-video
description: Long 16:9 YouTube map videos (5-10 minutes) in the style of the user's finished "The Craziest Borders on Earth" (reference channel Glore, approved 2026-12-27) - countdown list, satellite map, real aerial close-ups, ready-made 3D scenes between the map shots, narrator only. Use for "long video", "10 craziest ...", "Glore jaisa", countdown or list videos in 16:9. Not for Shorts.
---

# Long map video (16:9)

Work inside `geoshorts/`. Copy the structure of `projects/crazyborders`. Kits: `engine/web/longkit.js`, `tales_text.js`, `globetales.js`, `three_kit.js`.
Read these parts of `../globetales-shorts/SKILL.md` first; they hold the user's rules and all measured numbers: "Who may speak", "3D scenes between the map shots", "Map library", "Traps".

## Order of work
1. Topic list, then the full script (narrator only, about 30-40 s per number, small to big). Wait for the OK. Check every fact on the web and keep the sources.
2. Voice, wait for the OK. Pauses: section gap 0.62 s, line gap 0.4 s, inside a line at most 0.32 s.
3. Maps (`bake.json`, close-ups `eox` or national aerial photos), ready-made 3D models only, one part per 2-3 numbers.
4. Contact sheet of each part, fix everything, then render in parts and join with `tools/join_long.py`; mix with `tools/mix.py`.
5. Check: no dark, odd or frozen frames, no view without something happening for more than 2 s, props face the way they move.
6. Deliver the full file plus a copy under 20 MB, 3 thumbnails (`projects/crazyborders/thumbs/make2.py`), title, description, tags, chapters, credits (`projects/crazyborders/YOUTUBE.md`).

# Claude-videos

## Start here
- Command list for the user: `VIDEO_COMMANDS.md`. New session, account or computer: run the `video-setup` skill before the first video.
- The user makes YouTube / Instagram videos (channel GEOVEXIA) and is not a programmer. Reply in simple Hinglish (Roman letters), scripts in English.
- Order: script -> user's OK -> voice -> user's OK -> video with title, description, tags, pinned comment and credits. Fix bugs yourself. Deliver 1080p plus a copy under 20 MB.
- Narrator: the approved clone "A", `geoshorts/tools/voiceclone/README.md`, unless the user uploads a voice-over. Never stretch the voice.
- Camera: one smooth GeoGlobeTales camera, no cuts, no split screens, no part of the map vanishing between two beats (only `cineshorts*` and `countryball-shorts` keep their own camera).
- Real logos, kits and photos, never drawn ones. Only ready-made 3D models. Never copy another creator's script, clips, sounds, name or watermark. Never invent a fact.
- This repository is PUBLIC: never commit voice recordings, club logos, kit photos, reference videos or keys.

## CURRENT style for all new map Shorts (since 26 Dec 2026)
Default: `.claude/skills/globetales-shorts/SKILL.md`. Read it first; it wins over everything below.
Only when the user asks for them: `longmap-video` (16:9, 5-10 min), `landmap-shorts` (clubs/countries own land, UCL video), `atlas-shorts` ("I bet you can't..." pencil puzzles), `geoflow-shorts` (its voice, mix and render
commands are still used by every style). New computer: `geoshorts/MAC_SETUP.md`.

## Geography Shorts ("Imagine that every country on Earth…", satellite globe + flag characters)
Use the GeoShorts production system: **read `geoshorts/CLAUDE.md` first** and follow it automatically for any
new geography topic, script or voice-over. Style benchmark: the 7 reference Shorts analysed in
`geoshorts/REFERENCE_ANALYSIS.md`. Never draw peg dolls/characters/backgrounds — write ChatGPT prompts in
`geoshorts/REQUIRED_IMAGE_PROMPTS.md` instead.

Other folders (`engine/`, `doc-studio/`, `documentary/`, `cinematic-storytelling/`, …) are earlier, separate
pipelines with their own docs.

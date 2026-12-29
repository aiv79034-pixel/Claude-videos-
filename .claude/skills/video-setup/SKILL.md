---
name: video-setup
description: Makes a new Claude account, session or computer ready to produce the user's videos (map data, sounds, narrator voice, logos) and tests it. Use when the user types /video-setup, says "setup karo", connects the repository in another account, or when any video command fails because data, sounds, logos or the narrator voice are missing.
---

# Video setup (run once per new session)

A cloud session starts empty except for this repository, so run this before the first video of a session. Talk to the user in simple Hinglish.

1. `bash geoshorts/tools/setup_cloud.sh voice` in the background (about 2-5 minutes). It prints `ok` / `MISSING` lines and ends with READY. On a Mac: `geoshorts/MAC_SETUP.md`.
   "blocked" lines: the user must set the environment's network access to Full and start a new session. Say only that, in one line.
2. Narrator recording: if the script says "ask user Ucl.mp3", ask the user to attach that file, then convert it as printed. It is the user's own recording: NEVER commit it (public repo).
   Without it everything works except the narrator; the user can also upload a ready voice-over for each video.
3. Only for `landmap-shorts` with football clubs, from `geoshorts/`:
   `python3 tools/fetch_logos.py uefa.champions assets/logos/ucl projects/uclmap/clubs.json` and `python3 tools/night_lights.py <project>`; kits: `tools/cut_kit.py`.
4. Only when a style asks for them: Fish Audio key (host api.fish.audio, old narrator and character voices) and Sketchfab token (host api.sketchfab.com, 3D models).
   Ask with the secure `request_credential` form. Never in the chat, never in a file of the repository.
5. Test: from `geoshorts/`, `python3 -m engine.bake.bake projects/oneborder/bake.json` (first time about 3 minutes), then
   `node engine/render.mjs oneborder --w 432 --h 768 --stills 5,20,40` and look at the pictures.
6. Tell the user in 3-4 lines what works, what is missing, and show the command list from `VIDEO_COMMANDS.md`.

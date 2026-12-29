# Worked example: "The Illuminati" (approved by the user)
Run it to see the house style, or copy film3.py/sound3.py as the starting point for a new topic.
1. `bash scripts/setup.sh <work>`; `bash scripts/new_project.sh <work> illuminati`
2. Copy `film3.py`, `sound3.py` to `<work>/projects/illuminati/build/`, `assets/*` to `.../assets/`,
   `script_master.json narration_*.json narration_plan.json` to `.../narration/`.
3. `bash scripts/fetch_assets.py` is called by new_project (Mixkit SFX + music). Narration audio is not bundled: regenerate it
   (references/narration.md) - word timings in narration_words.json match the original take.
4. `cd .../build && PREVIEW=0.5 STILLS=/tmp/s python3 film3.py stills 1 11.3 13 39.5 59.9` (quick look), then render in segments.
Files: archival = public domain / CC0 (see ASSET_LICENSES.csv); generated = the user's ChatGPT images; cut = rembg cut-outs.

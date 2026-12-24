# Working in the cloud and coming back to the Mac

**In a cloud session:** `bash geoshorts/tools/setup_cloud.sh` (add `--voice` to make new voices). The project needs downloads from
raw.githubusercontent.com, assets.mixkit.co, gibs.earthdata.nasa.gov, tiles.maps.eox.at, PyPI, npm and, for voices,
download.pytorch.org and huggingface.co. If one is blocked, the environment's network access has to allow it.
The script was written on the Mac and has not run in a cloud session yet: fix problems in it, then commit.

**Not in git (rebuilt on demand):** `data/`, `build/`, `deliver/`, `.venv*`, `node_modules/`. Finished videos never go through git:
send them to the user. A project can be rendered again with
`python3 -m engine.bake.bake projects/P/bake.json` and `bash tools/render_final.sh P`.
`tinyeats` also needs `python3 tools/clean_city_tex.py tinyeats manhattan nyc monaco riviera` after its bake.
Voices are in git (`projects/P/audio/`), so a render does not need `--voice`.

**Back on the Mac:** commit and push in the cloud when the user agrees, then on the Mac `git fetch` and `git pull` this branch.
`.venv`, `.venv-cb`, `data/` and `build/` are still there. On the Mac use `export GS_ANGLE=metal` (much faster).

## State on 2026-12-24
| Project | State |
|---|---|
| newplaces, moveaway, tinyeats | finished and delivered (`YOUTUBE.md` holds the upload text) |
| blocked | script written, nothing else |
| animalwar, nosegrow | scripts the user rejected |
| _brand | approved Geovexia logo, banner and channel text in `final/` (`compose.py`, `brand.html`: rejected designs) |

- Current look = `projects/tinyeats/timeline.js`: one flat colour per country, small flag characters. Start new videos from it.
- Free local voices: `voice.json` with `"engine": "chatterbox"`, `reactions.json` with `cb` (see tinyeats). Words in CAPITALS are
  spelled out letter by letter: give the voice a lower-case `say`.
- Checks before delivering: `tools/stills_sheet.sh`, `tools/check_motion.mjs` + `check_motion.py`, `tools/check_jumps.py`, a Whisper transcript.
- Talk to the user in simple Hinglish. Push to GitHub only when they say so. On YouTube leave "Made for kids" and the AI setting alone.

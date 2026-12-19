#!/usr/bin/env bash
# Create a project from the template. Usage: bash new_project.sh <workdir> <project-name>
set -e
WORK=$1; NAME=$2; SKILL=$(cd "$(dirname "$0")/.." && pwd)
P="$WORK/projects/$NAME"; mkdir -p "$P"/{build,narration,docs,renders,final,audio3,assets/{archival,cut,generated,music,sfx/mixkit,textures}}
cp -n "$WORK/projects/_template/build/"*.py "$P/build/"
cp -n "$WORK/assets/textures/"* "$P/assets/textures/"
python3 "$SKILL/scripts/fetch_assets.py" sfx "$P"
echo "Project at $P. Start from $SKILL/examples/illuminati/film3.py + sound3.py (copy into $P/build and rewrite the scenes)."

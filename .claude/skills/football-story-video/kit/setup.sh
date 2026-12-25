#!/usr/bin/env bash
# Prepare a working folder for football videos (Linux or Mac). Safe to run again.   bash setup.sh [folder, default football-studio]
set -e; K=$(cd "$(dirname "$0")" && pwd); W=${1:-football-studio}; mkdir -p "$W"; W=$(cd "$W" && pwd)
[ -f "$W/football/test.py" ] || cp -R "$K/football" "$K/real" "$K/assets" "$K/STYLE.md" "$W/"            # never overwrites your own work
command -v uv >/dev/null || python3 -m pip install -q uv || python3 -m pip install -q --user --break-system-packages uv
if [ "$(uname)" = Linux ]; then
  need() { ldconfig -p | grep -q libEGL.so.1 && command -v ffmpeg >/dev/null; }
  if ! need; then R=; [ "$(id -u)" = 0 ] || R=sudo; $R apt-get update -qq; $R apt-get install -y -qq ffmpeg libegl1 libgl1 libgl1-mesa-dri libxkbcommon0 libxi6 libxxf86vm1 libxfixes3 libxrender1 libsm6; fi
elif ! command -v ffmpeg >/dev/null; then echo "ffmpeg is missing: install it (for example: brew install ffmpeg)"; exit 1; fi
cd "$W"; [ -d .venv ] || uv venv -q --python 3.13 .venv
uv pip install -q --python .venv/bin/python bpy==5.2.6 numpy pillow opencv-python-headless scipy soundfile
cd football; mkdir -p tex out; [ -f tex/ready ] || { ../.venv/bin/python -c "import art; art.pitch()"; ../.venv/bin/python kits.py; ../.venv/bin/python faces.py; touch tex/ready; }
../.venv/bin/python -c "import bpy; print('Blender', bpy.app.version_string, 'ready')"; echo "Working folder: $W"

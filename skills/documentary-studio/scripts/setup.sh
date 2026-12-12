#!/usr/bin/env bash
# One-time environment setup for the documentary studio (Linux, Debian/Ubuntu). Usage: bash setup.sh <workdir>
set -e
WORK=${1:-$PWD/doc-studio}; SKILL=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$WORK"; cp -rn "$SKILL/studio/." "$WORK/"
apt-get install -y -q ffmpeg libcairo2-dev pkg-config fonts-dejavu >/dev/null 2>&1 || echo "apt not available: install ffmpeg + cairo manually"
pip install -q numpy opencv-python-headless pycairo shapely pyshp scipy pillow faster-whisper "rembg[cpu]" 2>&1 | tail -1
mkdir -p ~/.fonts && cp "$WORK"/assets/fonts/* ~/.fonts/ && fc-cache -f >/dev/null
python3 "$SKILL/scripts/fetch_assets.py" maps "$WORK"
echo "Studio ready at $WORK. Narration/depth need an ML venv (python 3.11): see references/narration.md"

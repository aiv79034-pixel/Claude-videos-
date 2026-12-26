#!/usr/bin/env bash
# One-time setup on a Mac (Apple Silicon). Safe to run again. usage: bash tools/setup_mac.sh
set -euo pipefail
cd "$(dirname "$0")/.."
if [ "$(uname)" = Darwin ]; then
  command -v brew >/dev/null || { echo "Homebrew is missing. Install it from https://brew.sh, then run this again."; exit 1; }
  for p in node ffmpeg python@3.13; do brew list "$p" >/dev/null 2>&1 || brew install "$p"; done
fi
PY=$(command -v python3.13 || command -v python3)
[ -x .venv/bin/python ] || "$PY" -m venv .venv
.venv/bin/pip install -q --disable-pip-version-check -r requirements.txt
npm install --no-audit --no-fund --silent
[ -n "${SKIP_BROWSER:-}" ] || npx playwright install chromium
mkdir -p data/ne deliver
for n in ne_10m_admin_0_countries ne_10m_admin_1_states_provinces ne_10m_land ne_10m_lakes ne_10m_geography_marine_polys; do
  f=data/ne/$n.geojson
  [ -f "$f" ] || { curl -sfL -o "$f.part" "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/$n.geojson" && mv "$f.part" "$f"; }
done
.venv/bin/python tools/fetch_sounds.py
echo; echo "== still needed from you =="
[ -f assets/voice/fish_ref.wav ] && echo "ok       narrator voice sample" || echo "MISSING  assets/voice/fish_ref.wav (your voice sample)"
if [ -n "${FISH_API_KEY:-}" ] || [ -s "$HOME/.secrets/fish_key" ]; then echo "ok       Fish Audio key"; else echo "MISSING  ~/.secrets/fish_key (your Fish Audio API key)"; fi
echo "Setup finished. In every new terminal: cd geoshorts && source .venv/bin/activate"

#!/usr/bin/env bash
# One-time setup in a Linux cloud session. Safe to run again. usage: bash tools/setup_cloud.sh [--voice]
# --voice also installs Chatterbox (needs Python 3.11 and about 3 GB); only needed when new voices are made.
set -euo pipefail
cd "$(dirname "$0")/.."
SUDO=; [ "$(id -u)" = 0 ] || SUDO=sudo
command -v ffmpeg >/dev/null || { $SUDO apt-get update -q; $SUDO apt-get install -y -q ffmpeg; }
command -v node >/dev/null || { echo "Node is missing in this environment"; exit 1; }
SKIP_BROWSER=1 bash tools/setup_mac.sh      # the Python environment, npm packages, map data and sounds are the same on both
npx playwright install --with-deps chromium || npx playwright install chromium
if [ "${1:-}" = --voice ]; then
  PY=$(command -v python3.11) || { echo "Chatterbox needs python3.11"; exit 1; }
  [ -x .venv-cb/bin/python ] || "$PY" -m venv .venv-cb
  .venv-cb/bin/pip install -q "setuptools<81"
  .venv-cb/bin/pip install -q --index-url https://download.pytorch.org/whl/cpu torch==2.6.0 torchaudio==2.6.0
  .venv-cb/bin/pip install -q chatterbox-tts==0.1.7
fi
echo "Cloud setup finished. source .venv/bin/activate ; do not set GS_ANGLE here (software rendering, slower than the Mac)."

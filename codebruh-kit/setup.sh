#!/usr/bin/env bash
# One time on a new machine: page tools, browser, voice tools. Safe to run again.
set -e; cd "$(dirname "$0")"
have(){ command -v "$1" >/dev/null 2>&1; }
SUDO=; have sudo && SUDO=sudo
have ffmpeg || { $SUDO apt-get update -qq && $SUDO apt-get install -y -qq ffmpeg; }
npm install --silent --no-audit --no-fund
node -e "require('playwright')" 2>/dev/null || { npm install --silent --no-save playwright && npx playwright install --with-deps chromium; }
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/python -c "import qwen_tts,faster_whisper,librosa,soundfile,PIL,av; assert av.__version__.startswith('18.')" 2>/dev/null || { .venv/bin/pip install -q --index-url https://download.pytorch.org/whl/cpu torch==2.16.0 torchaudio; .venv/bin/pip install -q "qwen-tts==0.1.1" "faster-whisper==1.2.1" "av==18.1.1" "librosa==1.1.0" soundfile pillow; }
node tools/check.cjs
echo "Setup complete."

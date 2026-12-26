#!/usr/bin/env bash
# One-time setup for my cloned voice (CPU is fine; GPU used automatically if present).
# Creates ./voiceenv next to this folder and installs Chatterbox + deps.
set -e
cd "$(dirname "$0")"
command -v ffmpeg >/dev/null || { (sudo apt-get update -y && sudo apt-get install -y ffmpeg) || (apt-get update -y && apt-get install -y ffmpeg); }
python3 -m venv ../voiceenv
../voiceenv/bin/pip install -q --upgrade pip
../voiceenv/bin/pip install -q torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cpu
../voiceenv/bin/pip install -q chatterbox-tts==0.1.7 "numpy<2" "pillow<12" soundfile
../voiceenv/bin/python -c "import chatterbox, soundfile; print('voicekit ready')"
echo 'use:  voiceenv/bin/python voicekit/say.py --text "Hello there." -o out.wav'

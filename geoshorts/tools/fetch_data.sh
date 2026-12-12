#!/usr/bin/env bash
# Re-creates the git-ignored data/ folder (public-domain sources) + the TTS model. Idempotent.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p data/ne data/tts
for n in ne_10m_admin_0_countries ne_10m_land ne_10m_lakes ne_10m_geography_marine_polys; do
  [ -f data/ne/$n.geojson ] || curl -sfL -o data/ne/$n.geojson https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/$n.geojson
done
[ -f data/tts/kokoro-v1.0.onnx ] || curl -sfL -o data/tts/kokoro-v1.0.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
[ -f data/tts/voices-v1.0.bin ] || curl -sfL -o data/tts/voices-v1.0.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
# python deps (system python) + TTS venv
python3 -c "import cv2, skia, shapely, scipy, pyloudnorm, librosa, faster_whisper" 2>/dev/null || \
  pip install -q opencv-python-headless shapely scipy pyloudnorm librosa soundfile faster-whisper
[ -x /home/user/ttsenv/bin/python ] || { python3 -m venv /home/user/ttsenv && /home/user/ttsenv/bin/pip install -q kokoro-onnx soundfile; }
# Chatterbox (narrator voice clone) needs Python 3.11
[ -x /home/user/cbenv/bin/python ] || { /usr/bin/python3.11 -m venv /home/user/cbenv && /home/user/cbenv/bin/pip install -q "setuptools<81" && /home/user/cbenv/bin/pip install -q --index-url https://download.pytorch.org/whl/cpu torch==2.6.0 torchaudio==2.6.0 && /home/user/cbenv/bin/pip install -q chatterbox-tts faster-whisper resemblyzer; }
command -v espeak-ng >/dev/null || apt-get install -y -q espeak-ng >/dev/null 2>&1 || true
echo "data ready (GIBS tiles are fetched on demand into data/cache/gibs)"

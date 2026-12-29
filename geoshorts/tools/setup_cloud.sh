#!/usr/bin/env bash
# One command that makes a fresh Claude cloud session ready for every video style. Safe to run again (finished parts are skipped).
# usage: bash geoshorts/tools/setup_cloud.sh          everything except the narrator voice (about 3-6 minutes)
#        bash geoshorts/tools/setup_cloud.sh voice    also the Chatterbox narrator (about 3 GB more)
set -uo pipefail
cd "$(dirname "$0")/.."; BAD=0; ok(){ echo "ok       $1"; }; no(){ echo "MISSING  $1"; BAD=1; }
need=""; for p in ffmpeg:ffmpeg convert:imagemagick; do command -v "${p%%:*}" >/dev/null || need="$need ${p##*:}"; done
[ -z "$need" ] || { apt-get update -qq && apt-get install -y -qq $need; } >/tmp/setup_apt.log 2>&1 || cat /tmp/setup_apt.log | tail -5
python3 -c "import numpy,scipy,librosa,soundfile,pyloudnorm,msgpack,PIL,shapely,cv2,faster_whisper" 2>/dev/null || python3 -m pip install -q --disable-pip-version-check --break-system-packages numpy scipy librosa soundfile pyloudnorm msgpack pillow shapely opencv-python-headless faster-whisper 2>&1 | tail -3
node -e "require('playwright')" 2>/dev/null || npm install --no-audit --no-fund --silent
mkdir -p data/ne deliver build
for n in ne_10m_admin_0_countries ne_10m_admin_1_states_provinces ne_10m_land ne_10m_lakes ne_10m_geography_marine_polys ne_50m_admin_0_countries; do
  f=data/ne/$n.geojson; [ -s "$f" ] || { curl -sfL --retry 3 -o "$f.part" "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/$n.geojson" && mv "$f.part" "$f"; } &
done; wait
python3 tools/fetch_sounds.py
if [ "${1:-}" = voice ] && [ ! -x /home/user/cbenv/bin/python ]; then
  if command -v python3.11 >/dev/null; then python3.11 -m venv /home/user/cbenv; else python3 -m pip install -q --break-system-packages uv && uv venv -q --seed --python 3.11 /home/user/cbenv; fi
  /home/user/cbenv/bin/pip install -q --disable-pip-version-check "setuptools<81" && /home/user/cbenv/bin/pip install -q --index-url https://download.pytorch.org/whl/cpu torch==2.6.0 torchaudio==2.6.0 && /home/user/cbenv/bin/pip install -q chatterbox-tts==0.1.7 resemblyzer==0.1.4 faster-whisper pyloudnorm 2>&1 | tail -3
fi
echo; echo "== check =="
for c in ffmpeg convert node; do command -v $c >/dev/null && ok $c || no $c; done
python3 -c "import numpy,scipy,librosa,soundfile,pyloudnorm,msgpack,PIL,shapely,cv2,faster_whisper" 2>/dev/null && ok "python packages" || no "python packages"
node -e "require('playwright')" 2>/dev/null && ok "browser driver" || no "browser driver (playwright)"
[ "$(ls data/ne/*.geojson 2>/dev/null | wc -l)" -ge 6 ] && ok "map data" || no "map data (network access of the environment must be Full)"
for u in https://gibs.earthdata.nasa.gov https://tiles.maps.eox.at https://assets.mixkit.co; do c=$(curl -s -o /dev/null -m 15 -w '%{http_code}' "$u"); [ "$c" = 000 ] && no "$u is blocked: set the environment's network access to Full" || ok "reach $u"; done
[ -f projects/uclmap/audio/voice_src.wav ] && ok "narrator recording" || echo "ask user  Ucl.mp3 (narrator recording), then: ffmpeg -i Ucl.mp3 -ac 1 -ar 44100 projects/uclmap/audio/voice_src.wav"
[ -x /home/user/cbenv/bin/python ] && ok "narrator engine" || echo "later     narrator engine: bash tools/setup_cloud.sh voice"
[ $BAD = 0 ] && echo "READY" || { echo "NOT READY: see MISSING above"; exit 1; }

#!/usr/bin/env bash
# One-command production: bake -> narration -> captions -> render -> mix -> mux -> QC.
# usage: tools/produce.sh <project> [preview|final] [--skip-bake] [--skip-voice]
set -euo pipefail
cd "$(dirname "$0")/.."
P=$1; shift || true
MODE=final
if [ $# -gt 0 ] && [ "${1#--}" = "$1" ]; then MODE=$1; shift; fi   # optional mode (final|hires); flags may follow directly
SKIP_BAKE=0; SKIP_VOICE=0
for a in "$@"; do [ "$a" = --skip-bake ] && SKIP_BAKE=1; [ "$a" = --skip-voice ] && SKIP_VOICE=1; done
# USER PREFERENCE: deliver 1080x1920 only. 1440x2560 only when explicitly asked (mode "hires").
if [ "$MODE" = hires ]; then W=1440; H=2560; else W=1080; H=1920; fi
OUT=build/$P/${P}_${W}x${H}
[ -f data/ne/ne_10m_admin_0_countries.geojson ] || tools/fetch_data.sh
[ $SKIP_BAKE = 1 ] || python3 -m engine.bake.bake projects/$P/bake.json
if [ $SKIP_VOICE = 0 ]; then
  ENGINE=$(python3 -c "import json,os;f='projects/$P/voice.json';print(json.load(open(f)).get('engine','chatterbox') if os.path.exists(f) else 'chatterbox')")
  if [ "$ENGINE" = kokoro ]; then /home/user/ttsenv/bin/python tools/narrate.py projects/$P; else /home/user/cbenv/bin/python tools/narrate.py projects/$P; fi
  python3 tools/narrate.py projects/$P --align
  python3 tools/captions.py projects/$P
fi
node engine/render.mjs $P --w $W --h $H --out $OUT
python3 tools/mix.py projects/$P build/$P/cues.json build/$P/mix.wav
ffmpeg -v error -y -i $OUT.video.mp4 -i build/$P/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -ar 48000 \
  -shortest -movflags +faststart $OUT.mp4
python3 tools/qc.py $OUT.mp4 projects/$P --pairs "${QC_PAIRS:-}" --colour-pairs "${QC_COLOUR_PAIRS:-}"
echo "DONE $OUT.mp4"

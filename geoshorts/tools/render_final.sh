#!/usr/bin/env bash
# Full render: parallel segments -> join -> mix -> deliver/<p>_final.mp4 + deliver/<p>_small.mp4 (< 20 MB).
# usage: bash tools/render_final.sh <project>     (bake, voice and stills must be done first)
# env: JOBS=4 (fewer on Linux when memory is short: one part needs up to 5 GB)  W=1080 H=1920  END=<sec, short test>  MUSIC=assets/music/mixkit_667.mp3 MUSIC_OFFSET=3 MUSIC_DB=-28
set -euo pipefail
cd "$(dirname "$0")/.."
P=$1
if [ -z "${JOBS:-}" ]; then
  JOBS=4
  [ -r /proc/meminfo ] && JOBS=$(awk '/^MemTotal/{n=int($2/5000000); print n<1?1:(n>4?4:n)}' /proc/meminfo)
fi
W=${W:-1080}; H=${H:-1920}; B=build/$P; S=$B/seg
[ -f "$B/tex/manifest.json" ] || python3 -m engine.bake.bake "projects/$P/bake.json"
mkdir -p "$S" deliver; rm -f "$S"/s*.mp4.video.mp4
# duration comes from the timeline itself (cues.json is written when the renderer boots)
node engine/render.mjs "$P" --w 270 --h 480 --stills 0 >/dev/null
DUR=$(python3 -c "import json;print(json.load(open('$B/cues.json'))['duration'])")
END=${END:-$DUR}; echo "duration $DUR s, rendering $END s in $JOBS parts"
pids=(); : > "$B/list.txt"
for ((i=0;i<JOBS;i++)); do
  read -r a b < <(python3 -c "f=round($END*30);n=$JOBS;print(round(f*$i/n)/30, round(f*($i+1)/n)/30)")
  node engine/render.mjs "$P" --w "$W" --h "$H" --from "$a" --to "$b" --out "$S/s$i.mp4" > "$S/log$i.txt" 2>&1 & pids+=($!)
  echo "file 'seg/s$i.mp4.video.mp4'" >> "$B/list.txt"
done
for i in "${!pids[@]}"; do wait "${pids[$i]}" || { echo "part $i failed:"; tail -5 "$S/log$i.txt"; exit 1; }; done
python3 tools/mix.py "projects/$P" "$B/cues.json" "$B/mix.wav" --music "${MUSIC:-assets/music/mixkit_667.mp3}" --music-offset "${MUSIC_OFFSET:-3}" --music-db "${MUSIC_DB:--28}"
ffmpeg -v error -y -f concat -safe 0 -i "$B/list.txt" -i "$B/mix.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart "deliver/${P}_final.mp4"
VB=$(python3 -c "print(max(600,min(3000,int(18.0*8*1024/$END-140))))")
ffmpeg -v error -y -i "deliver/${P}_final.mp4" -c:v libx264 -preset slow -b:v "${VB}k" -maxrate "$((VB*5/4))k" -bufsize "$((VB*2))k" -c:a aac -b:a 128k -movflags +faststart "deliver/${P}_small.mp4"
ls -lh "deliver/${P}_final.mp4" "deliver/${P}_small.mp4"

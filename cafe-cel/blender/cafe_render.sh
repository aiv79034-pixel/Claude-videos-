#!/bin/bash
# Render de "Coffee, Now" em "dois" (só os quadros pares), 4 Blenders em paralelo.
# uso (de dentro de blender/): bash cafe_render.sh <pct> [render|mascara]
K="$(cd "$(dirname "$0")" && pwd)"
BL=${BLENDER:-blender}
G=cafe_agora; PCT=${1:-40}; MODO=${2:-render}; N=720
cd $K
mkdir -p render_tripo/cafe/$G/logs
for i in 0 1 2 3; do
  L=$(python3 -c "print(','.join(str(q) for q in range(0, $N, 2) if (q // 2) % 4 == $i))")
  if [ "$MODO" = mascara ]; then
    L=$(python3 -c "
import cafe_linha as T
fx=T.GRUPOS['$G']['desfoque']
print(','.join(q for q in '$L'.split(',') if any(a<=int(q)<b for a,b,*_ in fx)))")
  fi
  $BL --factory-startup -b -P cafe_filme.py -- $G $MODO $L $PCT > render_tripo/cafe/$G/logs/${MODO}_$i.log 2>&1 &
done
wait
grep -h -E "Traceback" -A4 render_tripo/cafe/$G/logs/${MODO}_*.log | head -10
echo "[render] $G $MODO: $(ls render_tripo/cafe/$G/q*.png 2>/dev/null | wc -l) quadros, $(ls render_tripo/cafe/$G/mascara/m*.png 2>/dev/null | wc -l) máscaras"

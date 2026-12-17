#!/bin/bash
# Renderiza (em "dois") os quadros pares que faltam, em lotes de 12 por Blender (a memória do Blender cresce a cada
# quadro com o traço do Freestyle), com P Blenders ao mesmo tempo.  uso: bash cafe_lotes.sh [render|mascara] [P]
cd "$(dirname "$0")"
MODO=${1:-render}; P=${2:-3}
python3 - "$MODO" > render_tripo/cafe/cafe_agora/lotes_$MODO.txt <<'PY'
import os, sys
import cafe_linha as T
modo = sys.argv[1]
p = 'render_tripo/cafe/cafe_agora'
qs = [q for q in range(0, 720, 2)]
if modo == 'mascara':
    fx = T.GRUPOS['cafe_agora']['desfoque']
    qs = [q for q in qs if any(a <= q < b for a, b, *_ in fx) and not os.path.exists(f'{p}/mascara/m{q:03d}.png')]
else:
    qs = [q for q in qs if not os.path.exists(f'{p}/q{q:03d}.png')]
for i in range(0, len(qs), 12):
    lote = qs[i:i + 12]
    print(','.join(map(str, lote)) if len(lote) > 1 else f'{lote[0]}:{lote[0] + 1}')
PY
echo "[lotes] $MODO: $(wc -l < render_tripo/cafe/cafe_agora/lotes_$MODO.txt) lotes"
mkdir -p render_tripo/cafe/cafe_agora/logs
xargs -P $P -I{} sh -c "blender --factory-startup -b -P cafe_filme.py -- cafe_agora $MODO {} 40 > render_tripo/cafe/cafe_agora/logs/lote_\$(echo {} | cut -c1-12 | tr ',:' '__').log 2>&1" < render_tripo/cafe/cafe_agora/lotes_$MODO.txt
echo "[lotes] quadros $(ls render_tripo/cafe/cafe_agora/q*.png | wc -l), máscaras $(ls render_tripo/cafe/cafe_agora/mascara/m*.png 2>/dev/null | wc -l)"

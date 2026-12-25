#!/bin/bash
# Renderiza os quadros pares que faltam de um pedaço (i de 0..3), num Blender só.
cd "$(dirname "$0")"
i=$1
L=$(python3 -c "
import os
p='render_tripo/cafe/cafe_agora'
print(','.join(str(q) for q in range(0,720,2) if (q//2)%4==$i and not os.path.exists(f'{p}/q{q:03d}.png')))")
[ -z "$L" ] && exit 0
case "$L" in *,*) ;; *) L="$L:$((L+1))";; esac
blender --factory-startup -b -P cafe_filme.py -- cafe_agora render $L 40 > render_tripo/cafe/cafe_agora/logs/faltam_$i.log 2>&1

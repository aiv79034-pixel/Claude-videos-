#!/bin/bash
# Conferência completa (preparar com a revisão) e render a 100% em pedaços paralelos de qualquer grupo de um motor.
# uso: bash render_cena.sh <motor.py> <grupo> <n_quadros> [pedaços=4]
# ex.: bash render_cena.sh testes_filme.py micro 240 4
set -e
BL=/Applications/Blender.app/Contents/MacOS/Blender
MOTOR=$1; G=$2; N=$3; P=${4:-4}
cd "${DESENHO_BLENDER:-$(dirname "$0")/../blender}"
mkdir -p render_tripo/logs
$BL --factory-startup -b -P $MOTOR -- $G preparar 100 > render_tripo/logs/${G}_preparar.log 2>&1
passo=$(( (N + P - 1) / P ))
for ((a=0; a<N; a+=passo)); do
  b=$((a + passo)); [ $b -gt $N ] && b=$N
  $BL --factory-startup -b -P $MOTOR -- $G render $a:$b 100 > render_tripo/logs/${G}_render_$a.log 2>&1 &
done
wait
echo "[render_cena] $G pronto"

#!/bin/bash
# Passo 3 do elenco (depois da pose A e do Tripo H3.1): baixa o GLB, reduz para 60 mil faces, vira de frente e
# faz a prévia toon de frente, 3/4 e perfil.
# uso: bash elenco_tripo.sh <nome> <url_do_glb>        (nome com o prefixo da história, ex.: picole_frank)
set -e
B="${DESENHO_BLENDER:-$(cd "$(dirname "$0")/../blender" && pwd)}"
BL=/Applications/Blender.app/Contents/MacOS/Blender
N=$1; URL=$2
cd $B
curl -s -o tripo_recebidos/${N}_h31.glb "$URL"
$BL --factory-startup -b -P reduzir_glb.py -- tripo_recebidos/${N}_h31.glb tripo_recebidos/${N}_leve.glb 60000 -90 > /dev/null 2>&1
$BL --factory-startup -b -P tripo_toon.py -- tripo_recebidos/${N}_leve.glb render_tripo/${N} 80000 frente,tres_quartos,perfil > /dev/null 2>&1
ls -la tripo_recebidos/${N}_leve.glb render_tripo/${N}/ | tail -5

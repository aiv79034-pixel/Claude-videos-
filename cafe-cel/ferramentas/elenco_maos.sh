#!/bin/bash
# Passo 4 do elenco (depois do rig automático do Higgsfield, "3d_rigging"): baixa o GLB riggado, faz as vistas das
# mãos e marca as juntas dos dedos sozinho (marcar_maos.py). OLHAR base_anim/<nome>_maos_conferir.png depois.
# uso: bash elenco_maos.sh <nome> <url_do_rig> [saia]
set -e
B="${DESENHO_BLENDER:-$(cd "$(dirname "$0")/../blender" && pwd)}"
F="$(cd "$(dirname "$0")" && pwd)"
BL=/Applications/Blender.app/Contents/MacOS/Blender
N=$1; URL=$2; SAIA=$3
cd $B
curl -s -o tripo_recebidos/${N}_rig.glb "$URL"
$BL --factory-startup -b -P rig_base.py -- folha tripo_recebidos/${N}_rig.glb base_anim ${N} > /dev/null 2>&1
python3 $F/marcar_maos.py ${N} $SAIA 2>&1 | grep -v Warning | grep -v "proj =\|larga_\|ang_ante"

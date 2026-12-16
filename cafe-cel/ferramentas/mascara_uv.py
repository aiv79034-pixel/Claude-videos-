"""Polígonos UV de uma região do corpo de um personagem da base (para corrigir a textura só ali).

    blender --factory-startup -b -P mascara_uv.py -- <nome> <saida.json> nuca
Regiões:
  pescoco o pescoço inteiro abaixo da mandíbula (lados e embaixo do queixo), v8b
  nuca   parte de trás do pescoço e da cabeça abaixo da linha do cabelo (onde a projeção de frente do desenho
         jogou a sombra de baixo do queixo: a "nuca preta" do picole_frank, revisor 04/12, regra 149)
Sai um JSON com a lista de polígonos (coordenadas UV de 0 a 1, origem embaixo à esquerda, como no Blender);
`chapar_textura.py --nuca <json>` rasteriza e repinta.
"""
import json
import os
import sys

import bpy
from mathutils import Vector

BL = os.environ.get("DESENHO_BLENDER", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
sys.path.insert(0, BL)
import kit_blender as K  # noqa: E402
import rig_base as RB  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
nome, saida, regiao = args[0], args[1], args[2]
cena = K.limpar()
arm, me, col = RB.carregar(cena, os.path.join(BL, "base_anim", f"{nome}.blend"))
bpy.context.view_layer.update()
mw = me.matrix_world
ossos = arm.data.bones
pesc = arm.matrix_world @ ossos["Neck"].head_local if "Neck" in ossos else None
cab = arm.matrix_world @ ossos["Head"].head_local
z0 = (pesc.z - 0.04) if pesc else cab.z - 0.12
z1 = cab.z + 0.035                                   # um pouco acima da base do crânio (abaixo da linha do cabelo)
frente = (mw.to_3x3() @ Vector((0, -1, 0))).normalized()
uv = me.data.uv_layers.active.data
polis = []
for p in me.data.polygons:
    c = mw @ p.center
    n = (mw.to_3x3() @ p.normal).normalized()
    if regiao == "nuca" and z0 <= c.z <= z1 and n.dot(frente) < -0.15 and abs(c.x - cab.x) < 0.11:
        polis.append([list(uv[i].uv) for i in p.loop_indices])
    # (v8b) o pescoço inteiro abaixo da mandíbula, dos lados e embaixo do queixo: a sombra do queixo projetada pelo
    # desenho de frente ficava como mancha preta serrilhada embaixo da orelha (revisor v8, regra 151 de novo)
    if regiao == "pescoco":
        eixo = pesc if pesc is not None else cab            # (o rig do Frank não tem osso Neck: o eixo é o da cabeça)
        zb = (pesc.z - 0.02) if pesc is not None else (cab.z - 0.10)
        if zb <= c.z <= (cab.z + 0.015) and (c.xy - eixo.xy).length < 0.085:
            polis.append([list(uv[i].uv) for i in p.loop_indices])
json.dump({"nome": nome, "regiao": regiao, "z": [z0, z1], "poligonos": polis}, open(saida, "w"))
print(f"[mascara] {nome} {regiao}: {len(polis)} faces entre z {z0:.3f} e {z1:.3f} -> {saida}")

"""Prévia do cenário com os dois parados nas marcas (portão do workflow, passo 3).

    blender --factory-startup -b -P opus_previa.py -- <tarde|dourada> <pasta> [pct]
"""
import os
import sys

import bpy
from mathutils import Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import cena_base as CB  # noqa: E402
import kit_blender as K  # noqa: E402
import opus_cenario as OC  # noqa: E402
import personagem as PG  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
hora, saida = args[0], args[1]
pct = int(args[2]) if len(args) > 2 else 40
cena = K.limpar()
col, pers, cam, info = OC.laboratorio_paris(cena, pct, hora=hora)
mk = info["marcas"]
ed = PG.Personagem(cena, pers, "opus_edouard")
ed.colocar(mk["edouard"], rumo=0)
ed.pose("parado")
he = PG.Personagem(cena, pers, "opus_henri")
he.colocar(mk["henri"], rumo=-55)
he.pose("parado")
CB.P.PCT = pct
CB.P.ESP_CENARIO = 3.0
CB.P.MIN_COMPRIMENTO = 8.0
CB.tinta(cena, pers, col)
os.makedirs(saida, exist_ok=True)
vistas = [("geral", (1.9, -1.6, 1.75), (0.15, 2.0, 1.15), 24),
          ("medio", (0.55, 0.35, 1.45), (0.12, 2.15, 1.40), 32),
          ("perfil", (0.70, 0.20, 1.40), (0.75, 2.6, 1.45), 26),
          ("janela", (-1.2, 0.6, 1.5), (-2.5, 0.6, 1.6), 22)]
for nome, pos, olha, lente in vistas:
    CB.por_camera(cam, Vector(pos), Vector(olha), lente)
    cena.render.filepath = os.path.join(saida, f"{hora}_{nome}.png")
    bpy.ops.render.render(write_still=True)
print("[previa] ok", hora)

import os
import sys, os
sys.path.insert(0, os.environ.get("DESENHO_BLENDER", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender")))
import bpy
from mathutils import Vector
import kit_blender as K
import cenario_testes as CT
import cena_base as CB
import personagem as PG
args = sys.argv[sys.argv.index("--") + 1:]
qual, saida = args[0], args[1]   # uso: blender -b -P previa_cenario.py -- varanda_noite|varanda_manha|laboratorio <pasta>
cena = K.limpar()
if qual.startswith("varanda"):
    col, pers, cam, info = CT.varanda(cena, 50, hora=qual.split("_")[1])
    elenco = [("picole_frank", info["marcas"]["frank"], 0), ("picole_mae", info["marcas"]["mae"], 0)]
    vistas = [("geral", (0.6, -4.2, 1.15), (0.4, 1.0, 1.35), 28), ("perto", (1.8, -1.0, 1.25), (0.95, 0.9, 1.15), 35)]
else:
    col, pers, cam, info = CT.laboratorio(cena, 50)
    elenco = [("micro_percy", info["marcas"]["percy"], 0), ("micro_assistente", info["marcas"]["assistente"], 25)]
    vistas = [("geral", (1.2, -1.6, 1.25), (-0.4, 2.2, 1.2), 26), ("perto", (0.3, 0.3, 1.45), (-0.5, 2.3, 1.2), 32)]
ps = []
for nome, xy, rumo in elenco:
    p = PG.Personagem(cena, pers, nome)
    p.colocar(xy, rumo=rumo)          # rumo 0 = de frente para -Y (para a câmera do quintal)
    p.pose("parado") if "parado" in __import__("poses_prontas").POSES else None
    ps.append(p)
CB.tinta(cena, pers, col)
os.makedirs(saida, exist_ok=True)
for nome, pos, olha, lente in vistas:
    CB.por_camera(cam, Vector(pos), Vector(olha), lente)
    cena.render.filepath = os.path.join(saida, f"{qual}_{nome}.png")
    bpy.ops.render.render(write_still=True)
print("[cenario] ok", qual)

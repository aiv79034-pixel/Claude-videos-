"""Imagens de entrada para a Tripo: o Matarazzo em pose A, ortográfico, fundo claro, frente/esquerda/costas/direita.
/Applications/Blender.app/Contents/MacOS/Blender -b -P entrada_tripo.py -- <pasta>"""
import math
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import kit_blender as K  # noqa: E402
import matarazzo_bl as MB  # noqa: E402

pasta = sys.argv[sys.argv.index("--") + 1]
os.makedirs(pasta, exist_ok=True)
cena = K.limpar()
arm = MB.construir()
K.posar(arm, {"braco.E": (0, 0, 40), "braco.D": (0, 0, -40), "ante.E": (0, 0, 6), "ante.D": (0, 0, -6),
              "coxa.E": (0, 0, 0), "coxa.D": (0, 0, 0)})
K.mover_osso(arm, "pescoco", (0, -0.18, 0))
K.luz_sol(cena, rot=(50, 0, -40))
K.tinta(cena, fora=5.0, dentro=2.6, vinco=140)
K.fundo(cena, "#ececec")
K.configurar_render(cena, w=1024, h=1024, pct=100)
cam = K.camera(cena, alvo=(0, 0, -3.55), guinada=0, dist=40, lente=50)
cam.data.type = "ORTHO"
cam.data.ortho_scale = 10.6
for nome, g in (("frente", 0.0), ("esquerda", -math.pi / 2), ("costas", math.pi), ("direita", math.pi / 2)):
    K.camera(cena, alvo=(0, 0, -3.55), guinada=g, dist=40, lente=50)
    K.renderizar(cena, os.path.join(pasta, f"{nome}.png"))
print("OK", pasta)

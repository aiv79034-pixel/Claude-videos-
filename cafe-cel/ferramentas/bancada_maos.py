"""Bancada das mãos: um personagem, a mão direita em cada pegada pronta, close de frente e de lado (com traço).

blender -b --factory-startup -P bancada_maos.py -- <personagem> <saida> [pegada,pegada,...]
"""
import math
import os
import sys

_BL = os.environ.get("DESENHO_BLENDER", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
sys.path.insert(0, _BL)
os.chdir(_BL)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import cena_base as CB  # noqa: E402
import kit_blender as K  # noqa: E402
import personagem as PG  # noqa: E402
import pose_quadro as PQ  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
nome = args[0]
saida = args[1]
pegadas = args[2].split(",") if len(args) > 2 else list(PQ.PEGADAS)
os.makedirs(saida, exist_ok=True)

cena = K.limpar()
K.configurar_render(cena, 640, 640, 100)
pers = bpy.data.collections.new("pers")
cena.collection.children.link(pers)
sala = bpy.data.collections.new("sala")
cena.collection.children.link(sala)
K.luz_sol(cena, rot=(50, 0, -35), energia=3.0)
K.fundo(cena, "#41569a")
p = PG.Personagem(cena, pers, nome)
p.colocar((0.0, 0.0), rumo=0)
CB.P.PCT = 100
CB.P.MIN_COMPRIMENTO = 8.0
CB.tinta(cena, pers, sala)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cena.collection.objects.link(cam)
cena.camera = cam

import poses_prontas as PP  # noqa: E402
PP.POSES["bancada_D"] = {"descricao": "bancada", "juntas": dict(PP.POSES["parado"]["juntas"]),
                         "maos": dict(PP.POSES["parado"].get("maos", {})),
                         "alcance": {"D": {"local": [-0.10, -0.34, 1.02], "normal": "dentro", "peso_normal": 0.8}}}
base = p.resolvida("bancada_D")
for pg in pegadas:
    pose = dict(base)
    pose["juntas"] = dict(base.get("juntas", {}))
    pose["maos"] = {"E": {"pega": "relaxada"}, "D": {"pega": pg}}
    p.atual = pose
    p.ator.aplicar(pose)
    bpy.context.view_layer.update()
    arm = p.arm
    b = arm.pose.bones["RightHand"]
    m = arm.pose.bones.get("RightHandMiddle1")
    alvo = arm.matrix_world @ ((b.head + (m.tail if m else b.tail)) / 2)
    for vista, desl in (("frente", Vector((-0.06, -0.40, 0.08))), ("lado", Vector((-0.40, -0.10, 0.05))),
                        ("cima", Vector((-0.10, -0.12, 0.40))), ("dentro", Vector((0.30, -0.28, 0.02))),
                        ("baixo", Vector((-0.04, -0.10, -0.40)))):
        CB.por_camera(cam, alvo + desl, alvo, 50.0)
        cena.render.filepath = os.path.join(saida, f"{pg}_{vista}.png")
        bpy.ops.render.render(write_still=True)
    print(f"[bancada] {nome} {pg}")

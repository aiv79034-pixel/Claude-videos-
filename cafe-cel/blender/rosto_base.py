"""Rosto 2D dos personagens da base (passo 1): renderiza a cara de frente, chapada (só a textura), no quadrado
da projeção "rosto" (o mesmo de rosto_mapa.py), para marcar olhos, sobrancelhas e boca.

    blender -b -P rosto_base.py -- <nome> [lado_m]       # nome = levi_jacob; sai rosto/levi_jacob_frente.png

O lado do quadrado sai do tamanho da cabeça (1,15 x o osso da cabeça) se não for dado; fica gravado em
rosto/<nome>_quadro.json para o instalar usar o mesmo.
"""
import json
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_blender as K  # noqa: E402
import rig_base as RB  # noqa: E402
import rosto_mapa  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
PASTA = os.path.join(AQUI, "rosto")


def lado_da_cabeca(arm):
    b = arm.data.bones["Head"]
    fim = arm.data.bones.get("head_end")
    a = arm.matrix_world @ b.head_local
    z = arm.matrix_world @ (fim.head_local if fim else b.tail_local)
    return round(1.15 * (z - a).length, 3)


def folha(nome, lado=None):
    cena = K.limpar()
    arm, me, col = RB.carregar(cena, os.path.join(AQUI, "base_anim", f"{nome}.blend"))
    import textura_chapada
    textura_chapada.trocar(me, nome)                 # as camadas saem da mesma pele que vai para o render
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    lado = lado or lado_da_cabeca(arm)
    c = rosto_mapa.projetar_rosto(me, arm, lado)
    for slot in me.material_slots:
        nt = slot.material.node_tree
        tex = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
        emi = next(n for n in nt.nodes if n.type == "EMISSION")
        for l in list(emi.inputs[0].links):
            nt.links.remove(l)
        nt.links.new(tex.outputs[0], emi.inputs[0])
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        nt.links.new(emi.outputs[0], out.inputs[0])
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cena.collection.objects.link(cam)
    cena.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = lado
    cam.location = c + Vector((0, -3, 0))
    cam.rotation_euler = (1.5707963, 0, 0)
    K.fundo(cena, "#808080")
    r = cena.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_x = r.resolution_y = 1024
    r.resolution_percentage = 100
    r.use_freestyle = False
    cena.view_settings.view_transform = "Standard"
    r.filepath = os.path.join(PASTA, f"{nome}_frente.png")
    bpy.ops.render.render(write_still=True)
    json.dump({"lado": lado, "centro": list(c)}, open(os.path.join(PASTA, f"{nome}_quadro.json"), "w"))
    print(f"[rosto] {nome}: lado {lado} m, centro {tuple(round(x, 3) for x in c)}")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    folha(args[0], float(args[1]) if len(args) > 1 else None)

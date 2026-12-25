"""Rosto 2D sobre a cabeça 3D, passo 1: cria a projeção de frente da cabeça (UV "rosto") na pose de descanso
e renderiza a cara de frente, chapada, com grade, para marcar onde ficam olhos, sobrancelhas e boca.
blender -b -P rosto_mapa.py -- <rig.glb> <saida.png> [lado_m=0.34]"""
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_blender as K  # noqa: E402
import plano_policial as P  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB, SAIDA = (args + ["", ""])[:2]
try:
    LADO = float(args[2]) if len(args) > 2 else 0.34
except ValueError:                     # importado por outro plano, com outros argumentos
    LADO = 0.34


def centro_cabeca(arm):
    b = arm.data.bones["Head"]
    fim = arm.data.bones.get("head_end")
    a = arm.matrix_world @ b.head_local
    z = arm.matrix_world @ (fim.head_local if fim else b.tail_local)
    return (a + z) / 2


def projetar_rosto(me, arm, lado=LADO):
    """UV 'rosto' = projeção de frente (x, z) em volta do centro da cabeça; só nas faces viradas para a frente."""
    c = centro_cabeca(arm)
    mw = me.matrix_world
    uv = me.data.uv_layers.get("rosto") or me.data.uv_layers.new(name="rosto")
    for poly in me.data.polygons:
        n = (mw.to_3x3() @ poly.normal).normalized()
        perto = (mw @ poly.center - c).length < lado * 0.9
        for li in poly.loop_indices:
            co = mw @ me.data.vertices[me.data.loops[li].vertex_index].co
            if n.y < -0.15 and perto:
                uv.data[li].uv = ((co.x - c.x) / lado + 0.5, (co.z - c.z) / lado + 0.5)
            else:
                uv.data[li].uv = (-4.0, -4.0)
    return c


if __name__ == "__main__":
    cena = K.limpar()
    raiz, arm, acao, col, malhas = P.trazer_policial(cena, GLB)
    if arm.animation_data:
        arm.animation_data.action = None
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    c = projetar_rosto(malhas[0], arm)
    print(f"[rosto] centro da cabeça {tuple(round(x, 3) for x in c)}")
    # material chapado (só a textura), câmera ortográfica de frente cobrindo o quadrado da projeção
    for slot in malhas[0].material_slots:
        nt = slot.material.node_tree
        tex = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
        emi = nt.nodes.get("Emission") or next(n for n in nt.nodes if n.type == "EMISSION")
        for l in list(emi.inputs[0].links):
            nt.links.remove(l)
        nt.links.new(tex.outputs[0], emi.inputs[0])
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cena.collection.objects.link(cam)
    cena.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = LADO
    cam.location = c + Vector((0, -3, 0))
    cam.rotation_euler = (1.5707963, 0, 0)
    K.fundo(cena, "#808080")
    r = cena.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_x = r.resolution_y = 1024
    cena.view_settings.view_transform = "Standard"
    r.filepath = SAIDA
    bpy.ops.render.render(write_still=True)

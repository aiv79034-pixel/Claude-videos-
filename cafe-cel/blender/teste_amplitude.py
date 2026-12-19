"""Teste de amplitude do rig (base de animação): leva cada junta até perto do limite, renderiza e mede quanto a pele
estica ou encolhe em cada pose. Rig que rasga aqui não vai para plano nenhum.

    blender -b -P teste_amplitude.py -- <base_anim/x.blend> <pasta>

Sai: <pasta>/p00.png ... (uma pose por imagem) e <pasta>/medidas.json (estica máx, p99,9, arestas > 1,6x ou < 0,5x,
"rasgo" = arestas > 2,5x ou < 0,3x, a mesma régua da conferência por quadro). Reprova com mais de 40 arestas de rasgo:
pose extrema estica a pele de verdade (axila no braço para cima) e algumas lascas soltas da malha do Tripo sempre esticam.
A folha com os rótulos sai com `python3 folha_amplitude.py <pasta>`.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_blender as K  # noqa: E402
import pose_quadro as PQ  # noqa: E402
import rig_base as RB  # noqa: E402

BAIXO = {"braco.E": [0, -38, 0], "braco.D": [0, -38, 0], "antebraco.E": [12, 0, 0], "antebraco.D": [12, 0, 0]}
POSES = [
    ("descanso (pose A)", {}, "corpo"),
    ("braços baixados", {"juntas": BAIXO}, "corpo"),
    ("braços à frente 90°", {"juntas": {"braco.E": [90, -38, 0], "braco.D": [90, -38, 0]}}, "corpo"),
    ("braços para cima", {"juntas": {"braco.E": [0, 120, 0], "braco.D": [0, 120, 0],
                                     "clavicula.E": [0, 25, 0], "clavicula.D": [0, 25, 0]}}, "corpo"),
    ("cotovelos 130°", {"juntas": {"braco.E": [25, -30, 0], "antebraco.E": [130, 0, 0],
                                   "braco.D": [25, -30, 0], "antebraco.D": [130, 0, 0]}}, "corpo"),
    ("giro do braço ±60°", {"juntas": {"braco.E": [0, 0, 60], "braco.D": [0, 0, -60],
                                       "antebraco.E": [90, 0, 0], "antebraco.D": [90, 0, 0]}}, "corpo"),
    ("mão fechada (dir.)", {"juntas": {}, "maos": {"D": {"fecha": 1.0}}}, "mao.D"),
    ("mão aberta (esq.)", {"juntas": {}, "maos": {"E": {"fecha": -0.1, "abre": 1.0}}}, "mao.E"),
    ("pega (dir.)", {"juntas": {"mao.D": [-25, 0, 0]}, "maos": {"D": {"fecha": 0.65, "polegar": 0.9}}}, "mao.D"),
    ("punho dobra ±60°", {"juntas": {"mao.E": [60, 0, 0], "mao.D": [-60, 0, 0]}}, "corpo"),
    ("agachado", {"juntas": {"coxa.E": [100, 12, 0], "coxa.D": [100, 12, 0], "canela.E": [115, 0, 0],
                             "canela.D": [115, 0, 0], "pe.E": [20, 0, 0], "pe.D": [20, 0, 0],
                             "coluna1": [20, 0, 0]}, "quadril_pos": [0, 0, -0.33]}, "corpo"),
    ("perna: abre / chuta", {"juntas": {"coxa.E": [0, 40, 0], "coxa.D": [75, 0, 0], "canela.D": [60, 0, 0]}},
     "corpo"),
    ("tronco dobra e gira", {"juntas": {"coluna1": [15, 0, 15], "coluna2": [15, 8, 15], "peito": [10, 8, 10]}},
     "corpo"),
    ("cabeça vira e sobe", {"juntas": {"pescoco": [-15, 0, 25], "cabeca": [-15, 0, 25]}}, "corpo"),
    ("cabeça desce e inclina", {"juntas": {"pescoco": [25, 15, 0], "cabeca": [20, 10, 0]}}, "corpo"),
]


def comprimentos(malha, dg):
    ev = malha.evaluated_get(dg)
    me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    ed = np.empty(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get("vertices", ed)
    ed = ed.reshape(-1, 2)
    ev.to_mesh_clear()
    return np.linalg.norm(co[ed[:, 0]] - co[ed[:, 1]], axis=1), ed


def osso_dominante(malha, vi):
    v = malha.data.vertices[int(vi)]
    if not v.groups:
        return "-"
    g = max(v.groups, key=lambda g: g.weight)
    return malha.vertex_groups[g.group].name


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    BLEND, SAIDA = args[0], args[1]
    os.makedirs(SAIDA, exist_ok=True)
    cena = K.limpar()
    arm, malha, col = RB.carregar(cena, os.path.abspath(BLEND))
    r = cena.render
    r.engine = "BLENDER_WORKBENCH"
    cena.display.shading.light = "STUDIO"
    cena.display.shading.color_type = "TEXTURE"
    r.resolution_x, r.resolution_y = 520, 720
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cena.collection.objects.link(cam)
    cena.camera = cam
    dg = bpy.context.evaluated_depsgraph_get()
    arm.data.pose_position = "REST"
    dg.update()
    L0, ed = comprimentos(malha, dg)
    arm.data.pose_position = "POSE"
    ok = L0 > 0.001
    medidas = []
    for i, (nome, pose, vista) in enumerate(POSES):
        if arm.data.get("auto_clavicula"):     # o rig sobe o ombro sozinho: a clavícula escrita na pose sairia dobrada
            pose = dict(pose, juntas={k: v for k, v in pose.get("juntas", {}).items() if not k.startswith("clavicula")})
        PQ.aplicar(arm, pose)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        L, _ = comprimentos(malha, dg)
        razao = np.where(ok, L / np.maximum(L0, 1e-9), 1.0)
        pior = int(np.argmax(np.abs(np.log(np.maximum(razao, 1e-6)))))
        m = {"pose": nome, "estica_max": float(razao.max()), "encolhe_min": float(razao[ok].min()),
             "p999": float(np.percentile(razao[ok], 99.9)), "acima_1_6": int((razao > 1.6).sum()),
             "rasgo": int((razao > 2.5).sum() + (razao[ok] < 0.3).sum()),
             "abaixo_0_5": int((razao[ok] < 0.5).sum()),
             "pior_osso": osso_dominante(malha, ed[pior][0]), "limite": PQ.fora_do_limite(pose)}
        medidas.append(m)
        print(f"[amplitude] {nome}: estica máx {m['estica_max']:.2f}, encolhe {m['encolhe_min']:.2f}, "
              f">1,6x {m['acima_1_6']}, <0,5x {m['abaixo_0_5']} (pior perto de {m['pior_osso']})")
        if vista == "corpo":
            alvo = arm.matrix_world @ arm.pose.bones["Spine02"].head + Vector((0, 0, 0.12))
            ang = math.radians(-30)
            cam.data.type = "PERSP"
            cam.data.lens = 38
            cam.location = alvo + Vector((math.sin(ang) * 3.6, -math.cos(ang) * 3.6, 0.25))
        else:
            lado = vista.split(".")[1]
            pb = arm.pose.bones[("Left" if lado == "E" else "Right") + "Hand"]
            alvo = arm.matrix_world @ ((pb.head + pb.tail) / 2)
            cam.data.type = "ORTHO"
            cam.data.ortho_scale = 0.42
            cam.location = alvo + Vector((0.6 if lado == "E" else -0.6, -1.4, 0.35))
        cam.rotation_euler = (alvo - cam.location).to_track_quat("-Z", "Y").to_euler()
        r.filepath = os.path.join(SAIDA, f"p{i:02d}.png")
        bpy.ops.render.render(write_still=True)
    json.dump(medidas, open(os.path.join(SAIDA, "medidas.json"), "w"), indent=1, ensure_ascii=False)

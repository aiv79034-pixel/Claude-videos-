"""Bancada do polegar do martelo (revisor v5 do T11, regra 518): acha os ângulos do polegar direito que deitam a ponta
por cima do indicador e do médio, no punho fechado em volta do cabo, sem entrar no cabo nem nos dedos.

    blender --factory-startup -b -P opus_bancada_polegar.py

Mede pela cinemática dos ossos (rápido), imprime os melhores e renderiza a mão de perto com os 3 melhores, vista
pelo dorso (como a câmera do T11 vê) em render_tripo/opus/bancada_polegar_<k>.png.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import pegada as PGd  # noqa: E402
import personagem as PG  # noqa: E402
import pose_quadro as PQ  # noqa: E402

cena = bpy.context.scene
for o in list(cena.objects):
    bpy.data.objects.remove(o, do_unlink=True)
col = bpy.data.collections.new("bancada")
cena.collection.children.link(col)
ed = PG.Personagem(cena, col, "opus_edouard")
ed.colocar((0.0, 0.0), rumo=0.0)
ed.pose({"juntas": {}, "maos": {"D": {"pega": "punho"}}})
bpy.context.view_layer.update()
arm = ed.arm
mw = arm.matrix_world

# o cabo passa pelo furo do punho, do mínimo para o indicador
furo = PGd.furo_punho(arm, "D")
pb = arm.pose.bones
eixo = ((mw @ pb["RightHandIndex1"].head) - (mw @ pb["RightHandPinky1"].head)).normalized()
R_CABO = 0.0115 + 0.009                                    # raio do cabo + meia grossura do polegar


def meio(nome):
    b = pb[nome]
    return mw @ ((b.head + b.tail) / 2)


alvo_x = (meio("RightHandIndex2") + meio("RightHandMiddle2")) / 2
# (2ª busca) o polegar deitado AO LONGO do cabo, para o lado da cabeça (além do nó do indicador)
alvo = furo + eixo * 0.075 if os.environ.get("AO_LONGO") else alvo_x
dedos = [(mw @ pb[f"RightHand{d}{k}"].head, mw @ pb[f"RightHand{d}{k}"].tail)
         for d in ("Index", "Middle") for k in (1, 2, 3)]


def dist_seg(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-12)))
    return (a + ab * t - p).length


def dist_reta(p, o, d):
    v = p - o
    return (v - d * v.dot(d)).length


M_mao = pb["RightHand"].matrix.copy()
nomes = [("polegar1", "RightHandThumb1"), ("polegar2", "RightHandThumb2"), ("polegar3", "RightHandThumb3")]


def fk(angs):
    M = M_mao
    pai = arm.data.bones["RightHand"]
    pts = []
    for (nm, osso), a in zip(nomes, angs):
        b = arm.data.bones[osso]
        q = PQ.rotacao_local(arm, f"{nm}.D", a)
        M = M @ (pai.matrix_local.inverted() @ b.matrix_local) @ q.to_matrix().to_4x4()
        pts.append((mw @ M.translation, mw @ (M @ Vector((0, b.length, 0)))))
        pai = b
    return pts


def nota(angs):
    pts = fk(angs)
    ponta = pts[2][1]
    c = (ponta - alvo).length
    for a_, b_ in pts[1:]:
        for t in (0.0, 0.5, 1.0):
            p = a_ + (b_ - a_) * t
            dc = dist_reta(p, furo, eixo) if (p - furo).dot(eixo) > -0.01 else 1.0
            if dc < R_CABO:
                c += 4.0 * (R_CABO - dc)
            for fa, fb in dedos:
                dd = dist_seg(p, fa, fb)
                if dd < 0.016:
                    c += 2.0 * (0.016 - dd)
    return c, ponta


lim = PQ.LIMITES["polegar"]
res = []
for f1 in range(-10, 81, 10):
    for l1 in range(-35, 36, 10):
        for g1 in range(-30, 31, 15):
            for f2 in range(0, 81, 20):
                for f3 in range(0, 81, 20):
                    angs = [[f1, l1, g1], [f2, 0, 0], [f3, 0, 0]]
                    c, ponta = nota(angs)
                    res.append((c, angs, (ponta - alvo).length))
res.sort(key=lambda r: r[0])
print(f"[polegar] alvo (meio do indicador e do médio) a {(alvo - furo).length * 100:.1f} cm do furo")
print("[polegar] pegada 'punho' de hoje:", round(nota([[44, -32, 0], [40, 0, 0], [36, 0, 0]])[0], 4),
      " | v5 (60,-45/55/45):", round(nota([[60, -35, 0], [55, 0, 0], [45, 0, 0]])[0], 4))
for c, angs, d in res[:12]:
    print(f"[polegar] nota {c:.4f}  ponta a {d * 100:.1f} cm  {angs}")

# os 3 melhores, de perto, vistos pelo dorso da mão
cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
cena.collection.objects.link(cam)
cena.camera = cam
cam_d.lens = 60
sol = bpy.data.lights.new("sol", "SUN")
so = bpy.data.objects.new("sol", sol)
cena.collection.objects.link(so)
so.rotation_euler = (0.6, 0.2, 0.4)
cena.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in
                                                                     bpy.types.RenderSettings.bl_rna.properties[
                                                                         "engine"].enum_items] else "BLENDER_EEVEE"
cena.render.resolution_x = cena.render.resolution_y = 600
dorso = (mw.to_3x3() @ (M_mao.to_3x3() @ Vector((0, 0, 1)))).normalized()
saida = os.path.join(AQUI, "render_tripo", "opus")
for k, (c, angs, d) in enumerate([(0, [[44, -32, 0], [40, 0, 0], [36, 0, 0]], 0)] + res[:3]):
    j = {f"polegar{i + 1}.D": a for i, a in enumerate(angs)}
    ed.pose({"juntas": j, "maos": {"D": {"pega": "punho"}}})
    bpy.context.view_layer.update()
    for lado, sinal in (("dorso", 1), ("palma", -1)):
        cam.location = furo + dorso * 0.22 * sinal + Vector((0, 0, 0.05))
        cam.rotation_euler = (furo - cam.location).to_track_quat("-Z", "Y").to_euler()
        cena.render.filepath = os.path.join(saida, f"bancada_polegar{'_longo' if os.environ.get('AO_LONGO') else ''}_{k}_{lado}.png")
        bpy.ops.render.render(write_still=True)
print("[polegar] renders em", saida)

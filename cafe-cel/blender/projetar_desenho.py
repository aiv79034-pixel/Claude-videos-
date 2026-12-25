"""Deixa o 3D igual ao desenho aprovado: projeta o desenho de frente sobre o modelo e assa numa textura nova.

O Tripo gera o modelo a partir do desenho, mas a textura sai mais escura, com manchas e o rosto borrado. Aqui:
  1. vistas  (Blender)  renderiza o modelo de frente, ortográfico, na pose de descanso (silhueta + textura chapada)
                        e salva a textura original em disco.
  2. parear  (python3, parear_desenho.py)  acha a transformação desenho -> vista (silhueta, depois ECC na imagem),
                        estende as cores do desenho para fora da silhueta e limpa a textura original com a paleta
                        do desenho (lados e costas ficam com as mesmas cores da frente).
  3. assar   (Blender)  UV "desenho" = projeção de frente; peso = virado para a frente E visível de frente (raio);
                        assa mistura(textura limpa, desenho, peso) na UV original e troca a textura do personagem.
                        O .blend antigo fica em base_anim/v1/.

    blender -b -P projetar_desenho.py -- vistas levi_jacob
    python3 parear_desenho.py levi_jacob ../levi/elenco/apose_jacob.png
    blender -b -P projetar_desenho.py -- assar levi_jacob
"""
import json
import os
import shutil
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_blender as K  # noqa: E402
import rig_base as RB  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
PASTA = os.path.join(AQUI, "base_anim", "desenho")
RES = (1760, 2352)                       # o mesmo tamanho dos desenhos de pose A


def _carregar(nome):
    cena = K.limpar()
    arm, me, col = RB.carregar(cena, os.path.join(AQUI, "base_anim", f"{nome}.blend"))
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    return cena, arm, me


def _pontos(me):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = me.evaluated_get(dg)
    m = ev.to_mesh()
    mw = ev.matrix_world
    vs = [mw @ v.co for v in m.vertices]
    ns = [(mw.to_3x3() @ v.normal).normalized() for v in m.vertices]
    tris = [tuple(p.vertices) for p in m.polygons]
    ev.to_mesh_clear()
    return vs, ns, tris


def _imagem_do_personagem(me):
    for slot in me.material_slots:
        for n in slot.material.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image is not None:
                return slot.material, n
    raise RuntimeError("personagem sem textura")


def vistas(nome):
    os.makedirs(PASTA, exist_ok=True)
    cena, arm, me = _carregar(nome)
    vs, _, _ = _pontos(me)
    xs = [v.x for v in vs]
    zs = [v.z for v in vs]
    ys = [v.y for v in vs]
    cx, cz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
    esc = max(max(zs) - min(zs), (max(xs) - min(xs)) * RES[1] / RES[0]) * 1.06
    mat, tex = _imagem_do_personagem(me)
    tex.image.save(filepath=os.path.join(PASTA, f"{nome}_textura.png"))
    # material chapado: só a cor da textura
    nt = mat.node_tree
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
    cam.data.sensor_fit = "VERTICAL"
    cam.data.ortho_scale = esc
    cam.location = (cx, min(ys) - 3.0, cz)
    cam.rotation_euler = (1.5707963, 0, 0)
    r = cena.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_x, r.resolution_y, r.resolution_percentage = RES[0], RES[1], 100
    r.film_transparent = True
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    cena.view_settings.view_transform = "Standard"
    r.use_freestyle = False
    r.filepath = os.path.join(PASTA, f"{nome}_vista.png")
    bpy.ops.render.render(write_still=True)
    json.dump({"cx": cx, "cz": cz, "escala": esc, "res": RES}, open(os.path.join(PASTA, f"{nome}_vista.json"), "w"))
    print(f"[desenho] vista de {nome}: centro ({cx:.3f}, {cz:.3f}) escala {esc:.3f}")


def _suave(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


# quanto do modelo recebe o desenho (pelo quanto a superfície olha para a frente). O velho tem a barba branca
# virada para baixo: com a faixa normal ela vinha da textura original (cinza)
FAIXAS = {"levi_velho": (0.02, 0.45)}


def assar(nome, res_tex=4096):
    global FAIXA
    FAIXA = FAIXAS.get(nome, (0.22, 0.70))
    cena, arm, me = _carregar(nome)
    vista = json.load(open(os.path.join(PASTA, f"{nome}_vista.json")))
    par = json.load(open(os.path.join(PASTA, f"{nome}_par.json")))
    W, H = vista["res"]
    esc, cx, cz = vista["escala"], vista["cx"], vista["cz"]
    A = par["vista_para_desenho"]              # 2x3: pixel da vista -> pixel do desenho
    DW, DH = par["tamanho_desenho"]
    import numpy as np
    fluxo = np.load(os.path.join(PASTA, par["fluxo"])).astype(np.float32) if par.get("fluxo") else None
    vs, ns, tris = _pontos(me)
    bvh = BVHTree.FromPolygons(vs, tris)
    frente = Vector((0, -1, 0))
    # peso por vértice: virado para a frente e sem nada na frente dele
    pesos = []
    for v, n in zip(vs, ns):
        w = _suave(FAIXA[0], FAIXA[1], n.dot(frente))
        if w > 0:
            hit = bvh.ray_cast(v + frente * 0.004 + n * 0.001, frente, 5.0)
            if hit[0] is not None:
                w = 0.0
        pesos.append(w)
    # suaviza o peso pelos vizinhos (2 passadas) para a costura entre desenho e textura não ficar dura
    viz = [[] for _ in vs]
    for t in tris:
        for i in t:
            for j in t:
                if i != j:
                    viz[i].append(j)
    for _ in range(2):
        pesos = [0.5 * pesos[i] + 0.5 * (sum(pesos[j] for j in viz[i]) / len(viz[i]) if viz[i] else pesos[i])
                 for i in range(len(vs))]
    m = me.data
    at = m.color_attributes.get("frente") or m.color_attributes.new("frente", "FLOAT_COLOR", "POINT")
    for i, w in enumerate(pesos):
        at.data[i].color = (w, w, w, 1.0)
    uvd = m.uv_layers.get("desenho") or m.uv_layers.new(name="desenho")
    uv_orig = m.uv_layers[0].name
    mw = me.matrix_world
    for li, loop in enumerate(m.loops):
        p = mw @ m.vertices[loop.vertex_index].co
        px = (p.x - cx) / esc * H + W / 2
        py = H / 2 - (p.z - cz) / esc * H
        if fluxo is not None:                  # ajuste fino ponto a ponto (fluxo óptico da vista para o desenho)
            fx, fy = fluxo[min(max(int(py), 0), H - 1), min(max(int(px), 0), W - 1)]
            px, py = px + float(fx), py + float(fy)
        dx = A[0][0] * px + A[0][1] * py + A[0][2]
        dy = A[1][0] * px + A[1][1] * py + A[1][2]
        uvd.data[li].uv = (dx / DW, 1.0 - dy / DH)
    # material de assar
    mat_toon, tex_toon = _imagem_do_personagem(me)
    limpa = bpy.data.images.load(os.path.join(PASTA, f"{nome}_limpa.png"))
    desenho = bpy.data.images.load(os.path.join(PASTA, f"{nome}_desenho_ext.png"))
    alvo = bpy.data.images.new(f"{nome}_desenho", res_tex, res_tex, alpha=False)
    mb = bpy.data.materials.new("assar")
    mb.use_nodes = True
    nt = mb.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    uv0 = nt.nodes.new("ShaderNodeUVMap")
    uv0.uv_map = uv_orig
    uv1 = nt.nodes.new("ShaderNodeUVMap")
    uv1.uv_map = "desenho"
    t0 = nt.nodes.new("ShaderNodeTexImage")
    t0.image = limpa
    t1 = nt.nodes.new("ShaderNodeTexImage")
    t1.image = desenho
    t1.extension = "EXTEND"
    nt.links.new(uv0.outputs[0], t0.inputs[0])
    nt.links.new(uv1.outputs[0], t1.inputs[0])
    peso = nt.nodes.new("ShaderNodeAttribute")
    peso.attribute_name = "frente"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(peso.outputs["Fac"], mix.inputs[0])
    nt.links.new(t0.outputs[0], mix.inputs[6])
    nt.links.new(t1.outputs[0], mix.inputs[7])
    emi = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix.outputs[2], emi.inputs[0])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(emi.outputs[0], out.inputs[0])
    talvo = nt.nodes.new("ShaderNodeTexImage")
    talvo.image = alvo
    nt.links.new(uv0.outputs[0], talvo.inputs[0])
    nt.nodes.active = talvo
    antes = [s.material for s in me.material_slots]
    for s in me.material_slots:
        s.material = mb
    cena.render.engine = "CYCLES"
    cena.cycles.samples = 4
    cena.cycles.device = "CPU"
    cena.render.bake.margin = 24
    cena.render.bake.use_clear = True
    cena.view_settings.view_transform = "Standard"
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    me.select_set(True)
    bpy.context.view_layer.objects.active = me
    bpy.ops.object.bake(type="EMIT")
    caminho = os.path.join(PASTA, f"{nome}_assada.png")
    alvo.save(filepath=caminho)
    # troca a textura do personagem pela assada (embutida no .blend)
    for s, mt in zip(me.material_slots, antes):
        s.material = mt
    nova = bpy.data.images.load(caminho)
    nova.pack()
    tex_toon.image = nova
    bpy.data.materials.remove(mb)
    m.uv_layers.active_index = 0
    for uvl in m.uv_layers:
        uvl.active_render = uvl.name == uv_orig
    arm.data.pose_position = "POSE"
    destino = os.path.join(AQUI, "base_anim", f"{nome}.blend")
    v1 = os.path.join(AQUI, "base_anim", "v1")
    os.makedirs(v1, exist_ok=True)
    if not os.path.exists(os.path.join(v1, f"{nome}.blend")):
        shutil.copy2(destino, os.path.join(v1, f"{nome}.blend"))
    for o in list(bpy.data.objects):
        if o not in (arm, me):
            bpy.data.objects.remove(o)
    for lib in list(bpy.data.libraries):
        bpy.data.libraries.remove(lib)
    tmp = destino + ".novo.blend"
    RB.salvar(tmp)
    shutil.move(tmp, destino)
    print(f"[desenho] {nome}: textura assada em {caminho}; {destino} atualizado (antigo em base_anim/v1/)")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    {"vistas": vistas, "assar": assar}[args[0]](args[1])

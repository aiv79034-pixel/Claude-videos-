"""Pelo branco do velho como no desenho: barba, bigode, cabelo do lado e sobrancelha saíam cinza-escuros e
espetados (a textura assada misturou cinza, marrom e preto, e cada ponta da malha virava um risco de tinta).

    blender -b -P pelo_branco.py -- exportar levi_velho   # base_anim/volume/levi_velho_pelo_in.npz
    python3 pelo_selecionar.py levi_velho                 # escolhe o pelo pelo desenho -> _pelo.npz
    blender -b -P pelo_branco.py -- ver levi_velho        # renderiza a seleção em verde (conferir)
    blender -b -P pelo_branco.py -- aplicar levi_velho    # cor, pontas e marca de traço; grava com cópia

"aplicar":
  1. cor: no pedaço da textura das faces do pelo, o claro-escuro vira branco-creme com sombra cinza clara (a luz do
     desenho), em vez de preto e marrom
  2. pontas: só com ALISAR=1 (alisar recolhe as pontas e mostra o lado de dentro da barba, escuro); sem isso a
     ponta branca e sem risco por dentro lê como o pelo fofo do desenho
  3. traço: marca as faces do pelo (atributo "freestyle_face"); o conjunto "personagem_dentro" não desenha risco
     nelas (plano_policial.tinta_por_colecao), só o contorno de fora do personagem
O .blend de antes fica em base_anim/v3_antes_pelo/. Depois: rosto_base.py e rosto_expressoes.py do personagem (a
sobrancelha da cara de frente mudou de cor).
"""
import json
import math
import os
import shutil
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import repesar_volume as RV  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
VOL = os.path.join(AQUI, "base_anim", "volume")
BRANCO = np.array([0.95, 0.93, 0.89])      # creme do pelo no desenho (sRGB 0-1)
SOMBRA = np.array([0.76, 0.75, 0.74])      # cinza claro das sombras do pelo no desenho


def abrir(nome):
    f = os.path.join(AQUI, "base_anim", f"{nome}.blend")
    bpy.ops.wm.open_mainfile(filepath=f)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    me_o = next(o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers))
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    return f, me_o, arm


def topologia(me):
    nf = len(me.polygons)
    tot = np.empty(nf, np.int64)
    me.polygons.foreach_get("loop_total", tot)
    vi = np.empty(len(me.loops), np.int64)
    me.loops.foreach_get("vertex_index", vi)
    return vi, np.repeat(np.arange(nf), tot), tot


def posicoes(me_o):
    me = me_o.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    mw = np.array(me_o.matrix_world)
    return co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]


def exportar(nome):
    f, me_o, arm = abrir(nome)
    vi, fl, tot = topologia(me_o.data)
    nrm = np.empty(len(me_o.data.vertices) * 3)
    me_o.data.vertices.foreach_get("normal", nrm)
    R = np.array(me_o.matrix_world.to_3x3().normalized())
    nrm = nrm.reshape(-1, 3) @ R.T
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
    np.savez_compressed(os.path.join(VOL, f"{nome}_pelo_in.npz"), V=posicoes(me_o), cor=RV.cor_por_vertice(me_o),
                        N=nrm, vi=vi, face_de_loop=fl, tot=tot)
    print(f"[pelo] exportado {nome}: {len(me_o.data.vertices)} vértices")


def carregar_sel(nome):
    d = np.load(os.path.join(VOL, f"{nome}_pelo.npz"))
    return d["sel"], d["fsel"], d["alisar"]


def ver(nome, pasta=None, so_render=False):
    f, me_o, arm = abrir(nome)
    me = me_o.data
    if not so_render:
        sel, fsel, alisar = carregar_sel(nome)
        verde = bpy.data.materials.new("sel_verde")
        verde.diffuse_color = (0.1, 1.0, 0.2, 1.0)
        me.materials.append(verde)
        k = len(me.materials) - 1
        for p in me.polygons:
            if fsel[p.index]:
                p.material_index = k
    cena = bpy.context.scene
    r = cena.render
    r.engine = "BLENDER_WORKBENCH"
    cena.display.shading.light = "FLAT"
    cena.display.shading.color_type = "MATERIAL" if not so_render else "TEXTURE"
    r.resolution_x, r.resolution_y = 600, 600
    cam = bpy.data.objects.new("cam_ver", bpy.data.cameras.new("cam_ver"))
    cena.collection.objects.link(cam)
    cena.camera = cam
    q = json.load(open(os.path.join(AQUI, "rosto", f"{nome}_quadro.json")))
    alvo = Vector(q["centro"]) - Vector((0, 0, 0.08))
    pasta = pasta or os.path.join(AQUI, "render_tripo", f"pelo_{nome}")
    os.makedirs(pasta, exist_ok=True)
    for nm, ang in (("frente", 0), ("tres_quartos", 35), ("lado", 90)):
        a = math.radians(ang)
        cam.data.lens = 85
        cam.location = alvo + Vector((math.sin(a) * 1.4, -math.cos(a) * 1.4, 0.05))
        cam.rotation_euler = (alvo - cam.location).to_track_quat("-Z", "Y").to_euler()
        r.filepath = os.path.join(pasta, f"{'tex' if so_render else 'sel'}_{nm}.png")
        bpy.ops.render.render(write_still=True)
    print(f"[pelo] renderizado em {pasta}")


def mascara_uv(me, fsel, uv, W, H):
    """Rasteriza os triângulos (no UV da textura) das faces escolhidas: máscara H x W (linha 0 = v 0)."""
    m = np.zeros((H, W), bool)
    for p in me.polygons:
        if not fsel[p.index]:
            continue
        ls = list(p.loop_indices)
        pts = uv[ls] * np.array([W, H])
        for k in range(1, len(ls) - 1):
            tri = np.array([pts[0], pts[k], pts[k + 1]])
            x0, y0 = np.floor(tri.min(0)).astype(int) - 1
            x1, y1 = np.ceil(tri.max(0)).astype(int) + 1
            x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W - 1), min(y1, H - 1)
            if x1 < x0 or y1 < y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            (ax, ay), (bx, by), (cx, cy) = tri
            d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(d) < 1e-9:
                continue
            l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / d
            l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / d
            m[y0:y1 + 1, x0:x1 + 1] |= (l1 >= -0.05) & (l2 >= -0.05) & (1 - l1 - l2 >= -0.05)
    return m


def _dilatar(m, it):
    for _ in range(it):
        n = m.copy()
        n[1:] |= m[:-1]
        n[:-1] |= m[1:]
        n[:, 1:] |= m[:, :-1]
        n[:, :-1] |= m[:, 1:]
        m = n
    return m


def aplicar(nome):
    f, me_o, arm = abrir(nome)
    me = me_o.data
    sel, fsel, alisar = carregar_sel(nome)
    # 1) cor
    img = next(n.image for m in me.materials if m and m.node_tree for n in m.node_tree.nodes
               if n.type == "TEX_IMAGE" and n.image)
    W, H = img.size
    px = np.empty(W * H * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(H, W, 4)
    camada = next((u for u in me.uv_layers if u.active_render), me.uv_layers.active)
    uv = np.empty(len(me.loops) * 2, np.float32)
    camada.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2) % 1.0
    m = _dilatar(mascara_uv(me, fsel, uv, W, H), 2)
    lum = px[..., :3].mean(2)
    lo, hi = np.percentile(lum[m], 5), np.percentile(lum[m], 95)
    t = np.clip((lum - lo) / max(hi - lo, 1e-3), 0, 1) ** 0.55          # quase tudo claro, o escuro vira cinza
    novo = SOMBRA[None, None, :] + (BRANCO - SOMBRA)[None, None, :] * t[..., None]
    px[..., :3] = np.where(m[..., None], novo, px[..., :3])
    img.pixels.foreach_set(px.ravel())
    img.update()
    img.pack()
    print(f"[pelo] textura: {int(m.sum())} texels do pelo viraram branco-creme (claro {lo:.2f}-{hi:.2f})")
    # 2) pontas: desligado por padrão (ALISAR=1 liga). Alisar recolhia as pontas e mostrava a superfície de dentro
    #    da barba (sem a cor nova): riscos escuros. Branca e sem risco de tinta por dentro, a ponta lê como o pelo
    #    fofo da borda do desenho.
    if os.environ.get("ALISAR") != "1":
        alisar = np.zeros_like(alisar)
    ed = np.empty(len(me.edges) * 2, np.int64)
    me.edges.foreach_get("vertices", ed)
    ed = ed.reshape(-1, 2)
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    borda = np.zeros(len(co), bool)
    fora = ~alisar
    borda[ed[fora[ed[:, 0]] & alisar[ed[:, 1]], 1]] = True
    borda[ed[fora[ed[:, 1]] & alisar[ed[:, 0]], 0]] = True
    mexe = alisar & ~borda
    viz_n = np.bincount(ed.ravel(), minlength=len(co)).astype(float)
    for _ in range(6):
        soma = np.zeros_like(co)
        np.add.at(soma, ed[:, 0], co[ed[:, 1]])
        np.add.at(soma, ed[:, 1], co[ed[:, 0]])
        media = soma / np.maximum(viz_n, 1)[:, None]
        co = np.where(mexe[:, None], 0.5 * co + 0.5 * media, co)
    me.vertices.foreach_set("co", co.ravel())
    me.update()
    print(f"[pelo] pontas: {int(mexe.sum())} vértices alisados ({int(borda.sum())} da borda presos)")
    # 3) marca de face do Freestyle
    att = me.attributes.get("freestyle_face") or me.attributes.new("freestyle_face", "BOOLEAN", "FACE")
    att.data.foreach_set("value", fsel.astype(bool))
    print(f"[pelo] traço: {int(fsel.sum())} faces marcadas (sem risco de dentro)")
    # grava (cópia do antes)
    antes = os.path.join(AQUI, "base_anim", "v3_antes_pelo")
    os.makedirs(antes, exist_ok=True)
    if not os.path.exists(os.path.join(antes, f"{nome}.blend")):
        shutil.copy2(f, os.path.join(antes, f"{nome}.blend"))
    arm.data.pose_position = "POSE"
    tmp = f + ".novo.blend"
    bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
    shutil.move(tmp, f)
    # a textura solta (fora do .blend) também, para quem ler o arquivo
    solta = os.path.join(AQUI, "base_anim", "desenho", f"{nome}_assada.png")
    if os.path.exists(solta):
        if not os.path.exists(os.path.join(antes, f"{nome}_assada.png")):
            shutil.copy2(solta, os.path.join(antes, f"{nome}_assada.png"))
        copia = bpy.data.images.new("pelo_copia", W, H, alpha=True)
        copia.colorspace_settings.name = img.colorspace_settings.name
        copia.pixels.foreach_set(px.ravel())
        copia.filepath_raw = solta
        copia.file_format = "PNG"
        copia.save()
    print(f"[pelo] {nome} gravado; antes em {antes}")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    acao, nome = args[0], args[1]
    if acao == "textura":
        ver(nome, so_render=True)
    else:
        {"exportar": exportar, "ver": ver, "aplicar": aplicar}[acao](nome)

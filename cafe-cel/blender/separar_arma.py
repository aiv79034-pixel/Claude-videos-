"""Separa a espingarda da malha do menino (o Tripo fundiu a arma nas mãos): escolhe as faces pela cor da textura
(cinza-azulado da arma e o traço preto em volta) dentro de um tubo em volta do eixo coronha -> cano.

    faces = faces_da_arma(cena, malha, arm)
    arma = copiar_faces(malha, faces, "espingarda")         # objeto rígido, posto como está agora
    sem = malha_sem_faces(malha, faces)                     # dados de malha do menino sem a arma (para trocar)
"""
import colorsys

import bmesh
import bpy
import numpy as np
from mathutils import Vector


def _imagem(malha):
    for slot in malha.material_slots:
        for nd in slot.material.node_tree.nodes:
            if nd.type == "TEX_IMAGE" and nd.image is not None and nd.image.size[0] > 64:
                return nd.image
    return None


def _cor_por_face(malha):
    img = _imagem(malha)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, img.channels)
    me = malha.data
    uv = me.uv_layers.active.data if me.uv_layers.active.name != "rosto" else me.uv_layers[0].data
    for lay in me.uv_layers:
        if lay.name != "rosto":
            uv = lay.data
            break
    cores = []
    for p in me.polygons:
        u = sum(uv[i].uv[0] for i in p.loop_indices) / p.loop_total
        v = sum(uv[i].uv[1] for i in p.loop_indices) / p.loop_total
        x = min(max(int(u % 1.0 * w), 0), w - 1)
        y = min(max(int(v % 1.0 * h), 0), h - 1)
        c = px[y, x, :3]
        cores.append(colorsys.rgb_to_hsv(*[float(k) for k in c]))
    return cores


def faces_da_arma(cena, malha, arm, raio=0.062, crescer=4):
    """Faces da arma: cor cinza-azulada à frente do peito; o eixo sai da análise de componentes dessas faces
    (os ossos da mão do rig não ficam nas mãos desenhadas, então não servem de guia)."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = malha.evaluated_get(dg)
    me_ev = ev.to_mesh()
    mw = ev.matrix_world
    centros = [mw @ p.center for p in me_ev.polygons]
    ev.to_mesh_clear()
    amw = arm.matrix_world
    quadril = amw @ arm.pose.bones["Hips"].head
    cab = amw @ arm.pose.bones["Head"].head
    frente = (amw @ arm.pose.bones["headfront"].head) - cab
    frente.z = 0
    frente.normalize()
    cores = _cor_por_face(malha)

    def cinza_azul(c):
        hh, ss, vv = c
        return 0.48 < hh < 0.72 and ss < 0.45 and 0.05 < vv < 0.65

    cand = [i for i, c in enumerate(centros)
            if cinza_azul(cores[i]) and 1.05 < c.z < 1.55 and (c - quadril).dot(frente) > 0.10]
    P = np.array([centros[i][:] for i in cand])
    centro = P.mean(axis=0)
    _, _, vt = np.linalg.svd(P - centro)
    eixo = Vector(vt[0]).normalized()
    if eixo.dot(frente) < 0:
        eixo = -eixo                                   # aponta para a boca do cano
    c0 = Vector(centro)
    proj = [(centros[i] - c0).dot(eixo) for i in cand]
    t_cano, t_coronha = max(proj), min(proj)
    sel, escuros = set(), set()

    def pele_ou_verde(c):
        hh, ss, vv = c
        pele = (hh < 0.12 or hh > 0.93) and ss > 0.18 and vv > 0.12
        verde = 0.13 < hh < 0.40 and ss > 0.30 and vv > 0.10
        return pele or verde

    for i, c in enumerate(centros):
        d = c - c0
        t = d.dot(eixo)
        if t < t_coronha - 0.16 or t > t_cano + 0.02:
            continue
        r = (d - eixo * t).length
        if t >= t_coronha:
            perto_coronha = t < t_coronha + 0.30 * (t_cano - t_coronha)
            lim = raio * (1.9 if perto_coronha else 1.0)
            if r <= lim and not pele_ou_verde(cores[i]):
                sel.add(i)
            elif r <= lim + 0.02 and cores[i][2] <= 0.06:
                escuros.add(i)
        else:                                          # a coronha, encostada no peito
            if r <= 0.11 and cinza_azul(cores[i]):
                sel.add(i)
            elif r <= 0.11 and cores[i][2] <= 0.06:
                escuros.add(i)
    cano = c0 + eixo * t_cano
    print(f"[arma] {len(cand)} candidatas; eixo {tuple(round(x, 2) for x in eixo)}, "
          f"comprimento {t_cano - t_coronha:.2f} m")
    # o traço preto da arma entra se encosta em face já escolhida
    me = malha.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bm.verts.ensure_lookup_table()
    # vizinhança por posição (a malha vem cortada nas costuras de UV)
    chave = {}
    for v in bm.verts:
        chave.setdefault(tuple(round(x, 4) for x in v.co), []).append(v.index)
    vert_faces = {}
    for f in bm.faces:
        for v in f.verts:
            for vi in chave[tuple(round(x, 4) for x in v.co)]:
                vert_faces.setdefault(vi, set()).add(f.index)
    for _ in range(crescer):
        novos = set()
        for fi in list(sel):
            for v in bm.faces[fi].verts:
                for vi in chave[tuple(round(x, 4) for x in v.co)]:
                    for g in vert_faces.get(vi, ()):
                        if g in escuros and g not in sel:
                            novos.add(g)
        sel |= novos
    bm.free()
    print(f"[arma] {len(sel)} faces na arma; boca do cano em {tuple(round(x, 3) for x in cano)}")
    return sel, cano, eixo


def copiar_faces(malha, faces, nome, col=None):
    """Objeto novo, rígido, com as faces escolhidas na posição de agora (malha avaliada)."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = malha.evaluated_get(dg)
    novo_me = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
    bm = bmesh.new()
    bm.from_mesh(novo_me)
    bm.faces.ensure_lookup_table()
    fora = [f for f in bm.faces if f.index not in faces]
    bmesh.ops.delete(bm, geom=fora, context="FACES")
    bm.to_mesh(novo_me)
    bm.free()
    obj = bpy.data.objects.new(nome, novo_me)
    obj.matrix_world = malha.matrix_world.copy()
    (col or malha.users_collection[0]).objects.link(obj)
    for i, slot in enumerate(malha.material_slots):
        if i < len(obj.material_slots):
            obj.material_slots[i].material = slot.material
    return obj


def malha_sem_faces(malha, faces):
    me = malha.data.copy()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in faces], context="FACES")
    bm.to_mesh(me)
    bm.free()
    return me


def corrigir_pesos_maos(malha, arm, raio_cabeca=0.17):
    """O rig automático deu as mãos do menino (encostadas no rosto, mirando) ao osso 'headfront': a cabeça mexia
    as mãos. Passa esse peso, fora da cabeça, para o antebraço do lado certo (que está no cotovelo)."""
    mw = malha.matrix_world
    amw = arm.matrix_world
    cab = amw @ arm.data.bones["Head"].head_local
    centro_x = (amw @ arm.data.bones["Hips"].head_local).x
    vg = malha.vertex_groups
    hf = vg.get("headfront")
    if hf is None:
        return 0
    esq, dir_ = vg["LeftForeArm"], vg["RightForeArm"]
    n = 0
    for v in malha.data.vertices:
        w = 0.0
        for g in v.groups:
            if g.group == hf.index:
                w = g.weight
        if w <= 0:
            continue
        p = mw @ v.co
        if (p - cab).length < raio_cabeca and p.z > cab.z - 0.06:
            continue                                   # é rosto mesmo
        alvo = esq if p.x > centro_x else dir_
        hf.remove([v.index])
        alvo.add([v.index], w, "ADD")
        n += 1
    print(f"[arma] pesos das mãos: {n} vértices passaram de headfront para os antebraços")
    return n


def espingarda_simples(nome, cano, eixo, comprimento, col, sombra="#3a455e", luz="#6b7b97"):
    """Espingarda limpa, feita de caixas e cilindros no lugar da arma do menino (boca do cano em `cano`, apontando
    para `eixo`). A cópia recortada da malha do Tripo fica cheia de buracos e, lá no alto, vira um caco."""
    import math
    from mathutils import Matrix
    import plano_policial as P
    s = comprimento / 0.56
    bm = bmesh.new()

    def caixa(x0, x1, zc, h, w, h1=None, zc1=None):
        """Prisma de x0 a x1; altura h (e h1 na ponta x1, para afinar), centro em zc (zc1 na ponta)."""
        h1 = h if h1 is None else h1
        zc1 = zc if zc1 is None else zc1
        vs = []
        for x, hh, zz in ((x0, h, zc), (x1, h1, zc1)):
            for y in (-w / 2, w / 2):
                for z in (zz - hh / 2, zz + hh / 2):
                    vs.append(bm.verts.new((x * s, y * s, z * s)))
        a = vs                                           # ordem: x0 (y-,z-)(y-,z+)(y+,z-)(y+,z+), x1 idem
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)):
            bm.faces.new([a[k] for k in f])

    def tubo(x0, x1, zc, r, lados=10):
        anel0, anel1 = [], []
        for k in range(lados):
            t = 2 * math.pi * k / lados
            y, z = r * math.cos(t), zc + r * math.sin(t)
            anel0.append(bm.verts.new((x0 * s, y * s, z * s)))
            anel1.append(bm.verts.new((x1 * s, y * s, z * s)))
        for k in range(lados):
            bm.faces.new((anel0[k], anel0[(k + 1) % lados], anel1[(k + 1) % lados], anel1[k]))
        bm.faces.new(list(reversed(anel0)))
        bm.faces.new(anel1)

    tubo(0.27, 0.56, 0.012, 0.011)                       # cano
    tubo(0.24, 0.50, -0.012, 0.010)                      # tubo do carregador
    caixa(0.28, 0.41, -0.012, 0.034, 0.036)              # telha (a mão de cima pega aqui)
    caixa(0.13, 0.285, 0.0, 0.056, 0.036)                # caixa da culatra
    caixa(0.16, 0.215, -0.038, 0.016, 0.010)             # guarda-mato
    caixa(0.06, 0.14, -0.020, 0.040, 0.030, 0.048, -0.006)   # punho
    caixa(0.0, 0.07, -0.030, 0.105, 0.036, 0.060, -0.022)    # coronha
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(nome, me)
    col.objects.link(obj)
    me.materials.append(P.mat_chapado(nome, sombra, luz))
    x = eixo.normalized()
    z = (Vector((0, 0, 1)) - x * x.z).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = cano - x * comprimento
    obj.matrix_world = m
    return obj

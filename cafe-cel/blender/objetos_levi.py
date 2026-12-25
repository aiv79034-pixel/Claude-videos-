"""Objetos de cena e animações de objeto dos insertos de "O rebite" (levi/planos.md: 10, 11, 15, 17, 19, 24, 29),
no traço da linha: cor chapada com luz e sombra, contorno de tinta (Freestyle) só no que está em "cenario".

    import objetos_levi as OL
    b = OL.bolso(col, "lona", origem, giro)          # canto do bolso da calça deitada na mesa (+ rebite)
    m = OL.martelo(col); OL.martelar(m, b["rebite_topo"], q_bate=46)
    s = OL.brilho(efeitos); OL.brilhar(s, ponto, q0, camera_pos)   # brilho de desenho (estrela) sem tinta
    cx = OL.caixa_dinheiro(col, origem, giro); OL.moeda_girando(cx["moeda"], cx["fundo"], q0, q1)
    c = OL.carta(col, textos, origem, giro); OL.escrever(c, q0, q1); OL.dobrar(c, q0)
    p = OL.patente(col, textos, origem, giro); OL.carimbar(p, q_bate)
    OL.calca_vitrine(col, centro)                    # a calça copiada na vitrine da loja em frente
    OL.bolso(col, "jeans", ...)                      # a calça jeans de hoje (plano 29)

Texto que se escreve na hora fica na coleção `textos` (fora das linhas de tinta: a letra ainda não escrita é
transparente e não pode ganhar contorno).
"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector

import kit_blender as K
import plano_policial as P

FONTES = os.environ.get("DESENHO_FONTES", "/System/Library/Fonts/Supplemental/")   # macOS; no Windows/Linux, aponte para a pasta de fontes
TINTA = "#1b1d33"


def _m(nome, sombra, luz=None, **kw):
    return P.mat_chapado(nome, sombra, luz, **kw)


def _para(o, col):
    for c in list(o.users_collection):
        c.objects.unlink(o)
    col.objects.link(o)
    return o


def _fonte(arquivo):
    return bpy.data.fonts.load(FONTES + arquivo, check_existing=True)


def malha(nome, verts, faces, mat, col):
    me = bpy.data.meshes.new(nome)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    o = bpy.data.objects.new(nome, me)
    col.objects.link(o)
    if mat:
        o.data.materials.append(mat)
    return o


def placa(nome, contorno, espessura, mat, col, chanfro=0.0):
    """Polígono 2D (x, y) extrudado para cima (z de 0 a `espessura`), borda com chanfro opcional."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, 0.0)) for x, y in contorno]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    topo = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, 0, espessura), verts=topo)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(nome, me)
    col.objects.link(o)
    o.data.materials.append(mat)
    if chanfro:
        bv = o.modifiers.new("chanfro", "BEVEL")
        bv.width = chanfro
        bv.segments = 2
        bv.limit_method = "ANGLE"
    return o


def texto(nome, txt, tam, mat, col, fonte="Times New Roman.ttf", alinhar="LEFT", extrude=0.0, espaco=1.0,
          alinhar_y="CENTER"):
    cu = bpy.data.curves.new(nome, "FONT")
    cu.body = txt
    cu.align_x = alinhar
    cu.align_y = alinhar_y
    cu.size = tam
    cu.extrude = extrude
    cu.space_line = espaco
    cu.font = _fonte(fonte)
    o = bpy.data.objects.new(nome, cu)
    col.objects.link(o)
    o.data.materials.append(mat)
    return o


def _arco(c, rx, ry, a0, a1, n):
    return [(c[0] + rx * math.cos(math.radians(a0 + (a1 - a0) * k / (n - 1))),
             c[1] + ry * math.sin(math.radians(a0 + (a1 - a0) * k / (n - 1)))) for k in range(n)]


def _pontos_ao_longo(pts, passo):
    """Pontos igualmente espaçados ao longo de uma polilinha, com a direção de cada um."""
    out = []
    seg = [(Vector(a), Vector(b)) for a, b in zip(pts, pts[1:])]
    resto = 0.0
    for a, b in seg:
        d = b - a
        L = d.length
        if L < 1e-9:
            continue
        t = resto
        while t < L:
            out.append((a + d * (t / L), d.normalized()))
            t += passo
        resto = t - L
    return out


def pesponto(nome, pts, mat, col, z, passo=0.005, comp=0.0031, larg=0.00075, alt=0.0002):
    """Costura tracejada ao longo da polilinha `pts` (x, y), na altura z (um objeto só)."""
    verts, faces = [], []
    for p, d in _pontos_ao_longo(pts, passo):
        n = Vector((-d.y, d.x))
        a = p - d * (comp / 2)
        b = p + d * (comp / 2)
        base = len(verts)
        for q in (a - n * larg / 2, b - n * larg / 2, b + n * larg / 2, a + n * larg / 2):
            verts.append((q.x, q.y, z))
        for q in (a - n * larg / 2, b - n * larg / 2, b + n * larg / 2, a + n * larg / 2):
            verts.append((q.x, q.y, z + alt))
        faces += [(base + 4, base + 5, base + 6, base + 7), (base, base + 1, base + 5, base + 4),
                  (base + 1, base + 2, base + 6, base + 5), (base + 2, base + 3, base + 7, base + 6),
                  (base + 3, base, base + 4, base + 7)]
    return malha(nome, verts, faces, mat, col)


def _cil(nome, a, b, r, mat, col, n=32):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=(b - a).length, location=(a + b) / 2, vertices=n)
    o = bpy.context.active_object
    o.name = nome
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    o.data.materials.append(mat)
    _para(o, col)
    return o


def _assar(o):
    """Põe a transformação do objeto dentro da malha (a origem fica onde está o pai): o objeto pode ser girado
    por quaternion inteiro, ou ser filho sem inversa, sem perder o giro que o deitou."""
    o.data.transform(o.matrix_basis)
    o.matrix_basis = Matrix.Identity(4)


def _liso_malha(o):
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    o.data.update()


def _sem_sombra(*objs):
    for o in objs:
        o.visible_shadow = False


# ------------------------------------------------------------------ rebite e bolso

ESTILOS = {
    # lona crua de 1873 (quase branca), linha cor de palha, rebite de cobre novo
    "lona": {"tecido": ("#c9b994", "#f1e6cc"), "trama": "#e9dfc4", "trama_sombra": "#c3b28d",
             "forro": ("#bba983", "#e0d2ae"), "linha": ("#a0702c", "#cf933c"), "cobre": ("#a85a32", "#f2a56c"),
             "trama_escala": 190.0, "diagonal": False},
    # brim azul de hoje (sem marca: sem arco no bolso de trás, sem etiqueta), costura dourada, rebite envelhecido
    "jeans": {"tecido": ("#1d3357", "#3c6194"), "trama": "#4569a0", "trama_sombra": "#24406a",
              "forro": ("#1a2f52", "#34598c"), "linha": ("#a76a20", "#dca04a"), "cobre": ("#6a3420", "#d98a52"),
              "trama_escala": 360.0, "diagonal": True},
}


def mat_tecido(nome, estilo, forro=False):
    """Tecido com a trama aparecendo só de perto: fios finos nos dois sentidos (lona) ou na diagonal (sarja do
    brim), com cor quase igual à do tecido (na luz um tom mais claro, na sombra um tom mais escuro)."""
    e = ESTILOS[estilo]
    cores = e["forro"] if forro else e["tecido"]
    mat, nt, emi = P._base(nome)
    ramp = P._luz_ramp(nt, [(0.0, cores[0]), (0.45, cores[1])])
    fio = P._luz_ramp(nt, [(0.0, e["trama_sombra"]), (0.45, e["trama"])])
    tc = nt.nodes.new("ShaderNodeTexCoord")

    def bandas(direcao, limiar):
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type = "BANDS"
        wv.bands_direction = direcao
        wv.inputs["Scale"].default_value = e["trama_escala"]      # período = 0,314 / escala
        wv.inputs["Distortion"].default_value = 0.0
        nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
        gt = nt.nodes.new("ShaderNodeMath")
        gt.operation = "GREATER_THAN"
        gt.inputs[1].default_value = limiar
        nt.links.new(wv.outputs["Fac"], gt.inputs[0])
        return gt.outputs[0]
    if e["diagonal"]:
        cor = P._mix(nt, ramp.outputs[0], fio.outputs[0], bandas("DIAGONAL", 0.72))
        if estilo == "jeans" and not forro:
            # (v9) a trama branca aparecendo em pontinhos entre as diagonais (sarja de brim: o azul por cima, o fio
            # cru por baixo); sem ela o brim de perto era um azul liso com riscas
            ns = nt.nodes.new("ShaderNodeTexNoise")
            ns.inputs["Scale"].default_value = e["trama_escala"] * 2.4          # (v9b: x0,55 dava manchas de 5 mm)
            ns.inputs["Detail"].default_value = 1.0
            nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
            gt = nt.nodes.new("ShaderNodeMath")
            gt.operation = "GREATER_THAN"
            gt.inputs[1].default_value = 0.68
            nt.links.new(ns.outputs["Fac"], gt.inputs[0])
            claro = P._luz_ramp(nt, [(0.0, "#4e668e"), (0.45, "#8ea4c6")])
            cor = P._mix(nt, cor, claro.outputs[0], gt.outputs[0])
    else:
        cor = P._mix(nt, ramp.outputs[0], fio.outputs[0], bandas("X", 0.86))
        cor = P._mix(nt, cor, fio.outputs[0], bandas("Y", 0.9))
    nt.links.new(cor, emi.inputs[0])
    return mat


def rebite(nome, col, mat, raio=0.0052, solto=False, brilho_col=None, escuro=None, luz_dir=(-0.6, -0.3, 0.75)):
    """Rebite: a cabeça em domo sobre o anel (a arruela mais escura) e um brilho pequeno do lado da luz.
    `solto`: antes da martelada (mais alto, o domo inteiro)."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=raio, segments=32, ring_count=16)
    cab = bpy.context.active_object
    cab.name = nome
    cab.scale = (1.0, 1.0, 0.95 if solto else 0.48)
    cab.data.materials.append(mat)
    _para(cab, col)
    _liso_malha(cab)
    bpy.ops.mesh.primitive_cylinder_add(radius=raio * 1.22, depth=raio * 0.26, vertices=32,
                                        location=(0, 0, -raio * 0.04))
    anel = bpy.context.active_object
    anel.name = nome + "_anel"
    anel.data.materials.append(escuro or mat)
    _para(anel, col)
    anel.parent = cab
    anel.matrix_parent_inverse = Matrix.Identity(4)
    if brilho_col is not None:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=raio * 0.3, segments=16, ring_count=8)
        bl = bpy.context.active_object
        bl.name = nome + "_brilho"
        mb, nt, emi = P._base(nome + "_brilho_mat")
        emi.inputs[0].default_value = K.lin("#ffe2c4")
        bl.data.materials.append(mb)
        _para(bl, brilho_col)
        d = Vector(luz_dir).normalized()
        bl.location = (d.x * raio * 0.42, d.y * raio * 0.42, raio * 0.82)
        bl.scale = (1.0, 0.7, 0.35)
        bl.visible_shadow = False
        bl.parent = cab
        bl.matrix_parent_inverse = Matrix.Identity(4)
    return cab


def bolso(col, estilo, origem, giro=0.0, nome=None, rebite_solto=False, sem_tinta=None):
    """Canto do bolso da frente de uma calça deitada (o painel da frente com a abertura curva, o cós, a costura
    lateral, o pesponto duplo e o rebite no canto de baixo, onde a abertura encontra a costura). Origem = canto de
    baixo-esquerdo do painel (costura lateral), no tampo. Painel de 30 x 26 cm."""
    nome = nome or f"bolso_{estilo}"
    e = ESTILOS[estilo]
    tec = mat_tecido(nome + "_tecido", estilo)
    forro = mat_tecido(nome + "_forro", estilo, forro=True)
    linha = _m(nome + "_linha", *e["linha"])
    cobre = _m(nome + "_cobre", *e["cobre"])
    cobre_esc = _m(nome + "_cobre_esc", "#4a2214", "#8e4a2a")
    col_costura = sem_tinta or col                 # costura de linha não tem contorno de tinta
    W, H, CB = 0.30, 0.26, 0.22                     # largura, altura, onde começa o cós
    esp = 0.0028
    pai = bpy.data.objects.new(nome, None)
    col.objects.link(pai)
    # forro do bolso (o que aparece dentro da abertura) e o painel de baixo
    fundo = placa(nome + "_fundo", [(0, 0), (W, 0), (W, CB), (0, CB)], esp, forro, col, chanfro=0.0012)
    fundo.parent = pai
    # painel da frente com a abertura em quarto de elipse (do cós até a costura lateral)
    arco = _arco((0.0, CB), 0.115, 0.125, 0, -90, 24)            # de A (0,115; 0,22) a B (0; 0,095)
    cont = [(0.0, 0.0), (W, 0.0), (W, CB)] + arco[:-1] + [arco[-1]]
    frente = placa(nome + "_frente", cont, esp, tec, col, chanfro=0.0015)
    frente.location.z = esp
    frente.parent = pai
    # cós
    cos = placa(nome + "_cos", [(0, CB), (W, CB), (W, H), (0, H)], esp * 1.6, tec, col, chanfro=0.0018)
    cos.location.z = esp * 0.6
    cos.parent = pai
    z_topo = esp * 2
    # pesponto duplo acompanhando a abertura (5 e 10 mm para dentro do painel), o do cós e o da costura lateral
    for k, dd in enumerate((0.006, 0.0115)):
        pts = _arco((0.0, CB), 0.115 + dd, 0.125 + dd, -2, -88, 30)
        pe = pesponto(f"{nome}_pesp_bolso{k}", pts, linha, col_costura, z_topo + 0.00005)
        pe.parent = pai
    pe = pesponto(f"{nome}_pesp_cos", [(0.004, CB + 0.006), (W - 0.004, CB + 0.006)], linha, col_costura,
                  esp * 0.6 + esp * 1.6 + 0.00005)
    pe.parent = pai
    pe = pesponto(f"{nome}_pesp_lado", [(0.007, 0.004), (0.007, 0.095 - 0.022)], linha, col_costura,
                  z_topo + 0.00005)
    pe.parent = pai
    # rebite no canto de baixo da abertura (encostado na costura lateral)
    rb = rebite(nome + "_rebite", col, cobre, solto=rebite_solto, brilho_col=sem_tinta, escuro=cobre_esc)
    rb.location = (0.0135, 0.095 + 0.004, z_topo + (0.0032 if rebite_solto else 0.0006))
    rb.parent = pai
    # o outro rebite, no canto de cima (no cós), já batido
    rb2 = rebite(nome + "_rebite_cima", col, cobre, brilho_col=sem_tinta, escuro=cobre_esc)
    rb2.location = (0.115 - 0.004, CB - 0.0105, z_topo + 0.0006)
    rb2.parent = pai
    pai.location = origem
    pai.rotation_euler = (0, 0, math.radians(giro))
    bpy.context.view_layer.update()
    return {"pai": pai, "rebite": rb, "topo": z_topo, "rebite_cima": rb2,
            "rebite_mundo": lambda: rb.matrix_world.translation.copy()}


def bater_rebite(rb, q_bate, z_topo):
    """O rebite solto achata na martelada (domo alto -> baixo) e assenta."""
    for q, sz, dz in ((q_bate - 1, 0.95, 0.0032), (q_bate, 0.42, 0.0004), (q_bate + 2, 0.55, 0.0007),
                      (q_bate + 4, 0.5, 0.0006)):
        rb.scale = (1.0, 1.0, sz)
        rb.location.z = z_topo + dz
        rb.keyframe_insert("scale", frame=q)
        rb.keyframe_insert("location", frame=q)


# ------------------------------------------------------------------ martelo

def martelo(col, nome="martelo_anim"):
    """Martelo de alfaiate/seleiro: cabo de madeira e cabeça de ferro. O pivô (o punho, fora do quadro) é a
    origem; o cabo vai para -X e a face de bater da cabeça olha para -Z."""
    madeira = _m(nome + "_madeira", "#7d5440", "#c08a60")
    ferro = _m(nome + "_ferro", "#3a4258", "#9aa4ba")
    piv = bpy.data.objects.new(nome, None)
    col.objects.link(piv)
    cabo = P.cilindro(nome + "_cabo", (-0.02, 0, 0), (-0.29, 0, 0), 0.0115, madeira, col)
    cabo.parent = piv
    cab = P.caixa(nome + "_cabeca", (-0.30, 0, -0.02), (0.032, 0.03, 0.11), ferro, col)
    cab.parent = piv
    face = P.cilindro(nome + "_face", (-0.30, 0, -0.072), (-0.30, 0, -0.082), 0.017, ferro, col)
    face.parent = piv
    for o in (cabo, cab, face):
        o.data.polygons.foreach_set("use_smooth", [False] * len(o.data.polygons))
    return {"pivo": piv, "face_local": Vector((-0.30, 0, -0.082))}


def martelar(m, alvo, q_bate, rumo=0.0, sai_q=7, batidinha=None):
    """Martelada: o martelo já está no quadro, em cima do rebite (mirando); `batidinha` (quadro): uma batida leve
    para acertar o rebite; depois sobe para fora do quadro (antecipação), desce rápido (3 quadros), bate em
    `q_bate` (a face no alvo), quica e sai levantando. `rumo`: de onde vem (graus em Z)."""
    piv = m["pivo"]
    piv.rotation_mode = "XYZ"
    rz = math.radians(rumo)
    # com o giro 0 a face fica 0,082 abaixo e 0,30 à esquerda do pivô: o pivô fica em cima e à direita do alvo
    off = Matrix.Rotation(rz, 4, "Z") @ Vector((0.30, 0.0, 0.082))
    base = Vector(alvo) + off
    chaves = [(0, 10, 0.0), (8, 12, 0.0)]           # (quadro, giro do punho em graus (+ = cabeça para cima), sobe)
    if batidinha:
        b = batidinha
        chaves += [(b - 6, 18, 0.0), (b, 0, 0.0), (b + 3, 7, 0.0), (b + 8, 12, 0.0)]
    chaves += [(q_bate - 14, 55, 0.02), (q_bate - 5, 60, 0.012),       # sobe para fora do quadro e antecipa
               (q_bate - 2, 30, 0.004), (q_bate, 0, 0.0),             # desce rápido e bate
               (q_bate + 2, 9, 0.0), (q_bate + 4, 3, 0.0),            # quica
               (q_bate + 6, 10, 0.01), (q_bate + 6 + sai_q, 72, 0.18)]
    for q, g, sobe in chaves:
        piv.location = base + Vector((0, 0, sobe))
        piv.rotation_euler = (0, math.radians(g), rz)
        piv.keyframe_insert("location", frame=q)
        piv.keyframe_insert("rotation_euler", frame=q)
    for fc in _fcurves(piv):
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.easing = "AUTO"
            if q_bate - 2 <= kp.co.x < q_bate or (batidinha and batidinha - 2 <= kp.co.x < batidinha):
                kp.interpolation = "LINEAR"                            # o golpe desce reto


def _fcurves(o):
    ad = o.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])):
        return list(act.fcurves)
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for cb in strip.channelbags:
                out += list(cb.fcurves)
    return out


# ------------------------------------------------------------------ brilho de desenho

def brilho(col, nome="brilho", tam=0.02, cor="#fffbea"):
    """Brilho de desenho: estrela de oito pontas (quatro raios longos e finos, quatro curtos na diagonal), chapada,
    sem tinta e sem sombra; `brilhar` vira para a câmera e anima."""
    pts = []
    for k in range(16):
        a = math.radians(22.5 * k + 90)
        if k % 4 == 0:
            r = tam
        elif k % 4 == 2:
            r = tam * 0.42
        else:
            r = tam * 0.075
        pts.append((r * math.cos(a), r * math.sin(a), 0.0))
    mat, nt, emi = P._base(nome + "_mat")
    emi.inputs[0].default_value = K.lin(cor)
    emi.inputs[1].default_value = 1.0
    o = malha(nome, [(0, 0, 0)] + pts, [(0, 1 + k, 1 + (k + 1) % 16) for k in range(16)], mat, col)
    o.visible_shadow = False
    o.hide_render = True
    o.keyframe_insert("hide_render", frame=0)
    return o


def brilhar(o, ponto, q0, cam_pos, dur=12, pico=1.25, giro=40):
    """O brilho acende em `q0`, cresce até `pico` em 3 quadros, gira e some em `dur`."""
    o.location = Vector(ponto)
    o.rotation_mode = "QUATERNION"
    d = (Vector(cam_pos) - Vector(ponto)).normalized()
    base_q = d.to_track_quat("Z", "Y")
    for q, s, g, oculto in ((q0 - 1, 0.0, 0, True), (q0, 0.2, 0, False), (q0 + 3, pico, giro * 0.4, False),
                            (q0 + dur * 0.55, 1.0, giro * 0.75, False), (q0 + dur, 0.0, giro, False),
                            (q0 + dur + 1, 0.0, giro, True)):
        o.scale = (s, s, s)
        o.rotation_quaternion = base_q @ Matrix.Rotation(math.radians(g), 4, "Z").to_quaternion()
        o.hide_render = oculto
        o.keyframe_insert("scale", frame=int(round(q)))
        o.keyframe_insert("rotation_quaternion", frame=int(round(q)))
        o.keyframe_insert("hide_render", frame=int(round(q)))


# ------------------------------------------------------------------ caixa do dinheiro

def caixa_dinheiro(col, origem, giro=0.0, nome="caixa_dinheiro"):
    """Caixa de madeira com a tampa aberta para trás, três divisões e uma moeda só no fundo da do meio."""
    mad = _m(nome + "_mad", "#4e3020", "#86563a")
    dentro = _m(nome + "_dentro", "#2f1d16", "#5a3a2a")
    latao = _m(nome + "_latao", "#9a6a28", "#e0ad4c")
    prata = _m(nome + "_prata", "#7d8698", "#e3e7ef")
    face_m = _m(nome + "_prata_face", "#9aa3b4", "#f4f6fa")
    pai = bpy.data.objects.new(nome, None)
    col.objects.link(pai)
    L, F, A, e = 0.28, 0.18, 0.075, 0.011
    pecas = [P.caixa(nome + "_fundo", (0, 0, e / 2), (L, F, e), dentro, col),
             P.caixa(nome + "_frente", (0, -F / 2 + e / 2, A / 2), (L, e, A), mad, col),
             P.caixa(nome + "_tras", (0, F / 2 - e / 2, A / 2), (L, e, A), mad, col),
             P.caixa(nome + "_esq", (-L / 2 + e / 2, 0, A / 2), (e, F, A), mad, col),
             P.caixa(nome + "_dir", (L / 2 - e / 2, 0, A / 2), (e, F, A), mad, col)]
    for dx in (-L / 6, L / 6):
        pecas.append(P.caixa(nome + f"_div{dx:.2f}", (dx, 0, A * 0.42), (0.006, F - 2 * e, A * 0.84), mad, col))
    for p in pecas:
        p.parent = pai
    # tampa aberta (dobradiça na borda de trás), um pouco além de 90°
    tampa_piv = bpy.data.objects.new(nome + "_tampa_piv", None)
    col.objects.link(tampa_piv)
    tampa_piv.parent = pai
    tampa_piv.location = (0, F / 2, A)
    tampa = P.caixa(nome + "_tampa", (0, -F / 2, e / 2), (L, F, e), mad, col)
    tampa.parent = tampa_piv
    fecho = P.caixa(nome + "_fecho", (0, -F + 0.004, -0.004), (0.03, 0.006, 0.02), latao, col)
    fecho.parent = tampa_piv
    tampa_piv.rotation_euler = (math.radians(-104), 0, 0)
    # a moeda (com a face em relevo), no fundo da divisão do meio
    bpy.ops.mesh.primitive_cylinder_add(radius=0.019, depth=0.0026, vertices=32)
    mo = bpy.context.active_object
    mo.name = nome + "_moeda"
    mo.data.materials.append(prata)
    _para(mo, col)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.0145, depth=0.0006, vertices=32, location=(0, 0, 0.0015))
    mf = bpy.context.active_object
    mf.name = nome + "_moeda_face"
    mf.data.materials.append(face_m)
    _para(mf, col)
    mf.parent = mo
    mo.parent = pai
    mo.location = (0.0, -0.01, e + 0.0013)
    pai.location = origem
    pai.rotation_euler = (0, 0, math.radians(giro))
    bpy.context.view_layer.update()
    return {"pai": pai, "moeda": mo, "z_fundo": e, "centro_moeda": Vector((0.0, -0.01))}


def moeda_girando(mo, z_fundo, centro, q0, q1, raio=0.019, esp=0.0026, inclina0=28.0):
    """A moeda que gira sozinha até deitar (disco de Euler): a inclinação cai, a precessão acelera e no fim ela
    bate deitada (um tremidinho). Tudo no referencial do pai (a caixa)."""
    mo.rotation_mode = "XYZ"
    n = q1 - q0
    fase = 0.0
    for k in range(n + 6):
        q = q0 + k
        t = min(k / n, 1.0)
        a = inclina0 * (1 - t) ** 1.6
        if k >= n:                                     # deitada: tremidinho de 2° que some
            a = 2.0 * math.exp(-(k - n) / 1.5) * (1 if (k - n) % 2 == 0 else -1)
        w = 0.55 + 2.6 * t ** 1.8                      # radianos por quadro (precessão acelerando)
        fase += w
        rot = Matrix.Rotation(fase, 4, "Z") @ Matrix.Rotation(math.radians(abs(a)), 4, "X")
        # o ponto mais baixo da borda fica no fundo: sobe raio x seno + meia espessura x cosseno
        h = raio * math.sin(math.radians(abs(a))) + esp / 2 * math.cos(math.radians(a))
        # o centro anda num círculo pequeno (a borda rola)
        rr = raio * 0.35 * math.sin(math.radians(abs(a)))
        pos = Vector((centro[0] + rr * math.cos(fase), centro[1] + rr * math.sin(fase), z_fundo + h))
        mo.location = pos
        mo.rotation_euler = rot.to_euler("XYZ")
        mo.keyframe_insert("location", frame=q)
        mo.keyframe_insert("rotation_euler", frame=q)


# ------------------------------------------------------------------ carta

def mat_escrita(nome, cor=TINTA):
    """Tinta que aparece da esquerda para a direita: x do objeto < "revela" é tinta; o resto é transparente."""
    mat = bpy.data.materials.new(nome)
    mat.use_nodes = True
    nt = mat.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emi = nt.nodes.new("ShaderNodeEmission")
    emi.inputs[0].default_value = K.lin(cor)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    val = nt.nodes.new("ShaderNodeValue")
    val.name = "revela"
    val.outputs[0].default_value = 99.0
    lt = nt.nodes.new("ShaderNodeMath")
    lt.operation = "LESS_THAN"
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    nt.links.new(sep.outputs[0], lt.inputs[0])
    nt.links.new(val.outputs[0], lt.inputs[1])
    nt.links.new(lt.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(emi.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    return mat, val


def carta(col, textos, origem, giro=0.0, nome="carta", eixo_local=(0.5, -0.35, 0.75)):
    """Folha de carta (duas metades: a de cima dobra sobre a de baixo), as linhas que a pena escreve, a pena e o
    tinteiro. Origem = centro da folha, no tampo; a folha tem 21 x 27 cm, o vinco no meio."""
    papel = _m(nome + "_papel", "#d8c8a4", "#f3e9d0")
    madeira = _m(nome + "_pena_cabo", "#3a2418", "#7a4a2e")
    metal = _m(nome + "_pena_bico", "#3a4258", "#aab2c4")
    vidro = _m(nome + "_tinteiro", "#1c2236", "#3a4668")
    Wp, Hp, e = 0.21, 0.27, 0.0004
    pai = bpy.data.objects.new(nome, None)
    col.objects.link(pai)
    baixo = P.caixa(nome + "_baixo", (0, -Hp / 4, e / 2), (Wp, Hp / 2, e), papel, col)
    baixo.parent = pai
    dob = bpy.data.objects.new(nome + "_dobra", None)        # o vinco: a metade de cima gira em volta dele
    col.objects.link(dob)
    dob.parent = pai
    dob.location = (0, 0, e)
    cima = P.caixa(nome + "_cima", (0, Hp / 4, e / 2 + 0.0001), (Wp, Hp / 2, e), papel, col)
    cima.parent = dob
    # as linhas (Snell Roundhand: a letra inglesa redonda das cartas da época), na metade de cima
    linhas = []
    for k, (txt, tam, x, y) in enumerate((("Reno, 1872", 0.015, 0.03, 0.112),
                                         ("Mr. Levi Strauss,", 0.031, -0.075, 0.074),
                                         ("San Francisco", 0.031, -0.05, 0.034))):
        mt, val = mat_escrita(f"{nome}_tinta{k}")
        t = texto(f"{nome}_linha{k}", txt, tam, mt, textos, fonte="SnellRoundhand.ttc")
        t.parent = dob
        t.location = (x, y, e * 2 + 0.0002)
        linhas.append({"obj": t, "val": val, "txt": txt})
    # a data já está escrita quando o plano começa
    linhas[0]["val"].outputs[0].default_value = 99.0
    # pena: cabo de madeira, virola e bico; o bico (ponta) é a origem do objeto "pena"
    pena = bpy.data.objects.new(nome + "_pena", None)
    col.objects.link(pena)
    # da ponta para cima, para a direita de quem escreve e para o lado dele (a mão fica fora do quadro)
    eixo = (Matrix.Rotation(math.radians(giro), 3, "Z") @ Vector(eixo_local)).normalized()
    bpy.ops.mesh.primitive_cone_add(radius1=0.0002, radius2=0.0019, depth=0.022, vertices=12,
                                    location=tuple(eixo * 0.011))
    bico = bpy.context.active_object
    bico.name = nome + "_bico"
    bico.rotation_euler = eixo.to_track_quat("Z", "Y").to_euler()
    bico.data.materials.append(metal)
    _para(bico, col)
    virola = P.cilindro(nome + "_virola", tuple(eixo * 0.021), tuple(eixo * 0.034), 0.0029, metal, col)
    bpy.ops.mesh.primitive_cone_add(radius1=0.0033, radius2=0.0021, depth=0.15, vertices=12,
                                    location=tuple(eixo * (0.033 + 0.075)))
    cabo = bpy.context.active_object
    cabo.name = nome + "_cabo"
    cabo.rotation_euler = eixo.to_track_quat("Z", "Y").to_euler()
    cabo.data.materials.append(madeira)
    _para(cabo, col)
    for o in (bico, virola, cabo):
        o.parent = pena
    tint = P.cilindro(nome + "_tinteiro", (0.21, 0.19, 0.0), (0.21, 0.19, 0.045), 0.026, vidro, col)
    tint.parent = pai
    pai.location = origem
    pai.rotation_euler = (0, 0, math.radians(giro))
    bpy.context.view_layer.update()
    for ln in linhas:
        ln["largura"] = ln["obj"].dimensions.x
    return {"pai": pai, "dobra": dob, "cima": cima, "linhas": linhas, "pena": pena,
            "eixo_pena": eixo}


def escrever(c, trechos, sai_q):
    """`trechos`: [(índice da linha, q0, q1)] — a linha aparece da esquerda para a direita e o bico da pena
    acompanha (sobe e desce nas letras); entre as linhas a pena volta levantada; em `sai_q` sai pela direita."""
    pena = c["pena"]
    for ln in c["linhas"][1:]:
        ln["val"].outputs[0].default_value = -1.0
        ln["val"].outputs[0].keyframe_insert("default_value", frame=0)
    ultimo = None
    for (i, q0, q1) in trechos:
        ln = c["linhas"][i]
        t, val, Lx = ln["obj"], ln["val"], ln["largura"]
        x0 = -0.004
        for q in range(q0, q1 + 1):
            u = (q - q0) / max(q1 - q0, 1)
            x = x0 + (Lx + 0.006) * u
            val.outputs[0].default_value = x if q < q1 else 99.0
            val.outputs[0].keyframe_insert("default_value", frame=q)
            onda = 0.0045 * math.sin(q * 2.3) + 0.002 * math.sin(q * 5.1)
            ponta = t.matrix_world @ Vector((x, onda, 0.0004))
            pena.location = ponta
            pena.keyframe_insert("location", frame=q)
        if ultimo is not None:
            pass
        ultimo = (i, q1)
    # sai: levanta e vai embora pelo próprio eixo (para a mão, fora do quadro)
    p_fim = pena.location.copy()
    eixo = c["eixo_pena"]
    for q, dv in ((sai_q, Vector((0, 0, 0.012))), (sai_q + 8, eixo * 0.32 + Vector((0, 0, 0.02)))):
        pena.location = p_fim + dv
        pena.keyframe_insert("location", frame=q)
    pena.rotation_mode = "QUATERNION"
    pena.rotation_quaternion = (1, 0, 0, 0)


def dobrar(c, q0, dur=14):
    """A metade de cima dobra sobre a de baixo (180° em volta do vinco) e termina por cima dela; as linhas escritas
    somem quando a metade passa de 90° (ficam viradas para baixo)."""
    dob = c["dobra"]
    dob.rotation_mode = "XYZ"
    for q in range(q0, q0 + dur + 1):
        u = (q - q0) / dur
        u = u * u * (3 - 2 * u)
        dob.rotation_euler = (math.radians(180 * u * 0.996), 0, 0)
        dob.location.z = 0.0004 + 0.0009 * u + 0.003 * math.sin(math.pi * u)
        dob.keyframe_insert("rotation_euler", frame=q)
        dob.keyframe_insert("location", frame=q)
    meio = q0 + dur // 2
    for ln in c["linhas"]:
        o = ln["obj"]
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=meio - 1)
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=meio)


# ------------------------------------------------------------------ patente

def patente(col, textos, origem, giro=0.0, nome="patente"):
    """A carta-patente como era (em inglês, as linhas do cabeçalho legíveis, o resto do texto em linhas), com a
    moldura fina, e o carimbo (cabo e base) que desce e deixa o selo vermelho."""
    papel = _m(nome + "_papel", "#d9c9a2", "#f4ead0")
    tinta = _m(nome + "_tinta", "#1c1a26", "#2a2734")
    cinza = _m(nome + "_linhas", "#8f8673", "#b3a98f")
    verm = _m(nome + "_selo", "#8e1f1c", "#c8332b")
    madeira = _m(nome + "_carimbo_mad", "#4e3020", "#8e5c3c")
    borr = _m(nome + "_carimbo_borracha", "#3a1414", "#6e2420")
    Wd, Hd, e = 0.22, 0.42, 0.0005
    pai = bpy.data.objects.new(nome, None)
    col.objects.link(pai)
    folha = P.caixa(nome + "_folha", (0, 0, e / 2), (Wd, Hd, e), papel, col)
    folha.parent = pai
    z = e + 0.0002
    # moldura dupla
    for k, m in enumerate((0.012, 0.017)):
        th = 0.0012 if k == 0 else 0.0006
        for (cx, cy, sx, sy) in ((0, Hd / 2 - m, Wd - 2 * m, th), (0, -Hd / 2 + m, Wd - 2 * m, th),
                                 (Wd / 2 - m, 0, th, Hd - 2 * m), (-Wd / 2 + m, 0, th, Hd - 2 * m)):
            o = P.caixa(f"{nome}_moldura{k}_{cx:.2f}_{cy:.2f}", (cx, cy, z), (sx, sy, 0.0002), tinta, col)
            o.parent = pai
    # linhas curtas: no quadro vertical a folha inteira não cabe na largura; o cabeçalho é o da carta-patente
    # impressa (Google Patents US139121A; DocsTeach, Arquivo Nacional dos EUA)
    linhas = [("UNITED STATES", 0.0118, 0.170, "Times New Roman Bold.ttf"),
              ("PATENT OFFICE.", 0.0118, 0.154, "Times New Roman Bold.ttf"),
              ("JACOB W. DAVIS, OF RENO, NEVADA,", 0.0071, 0.131, "Times New Roman.ttf"),
              ("ASSIGNOR TO HIMSELF AND", 0.0071, 0.120, "Times New Roman.ttf"),
              ("LEVI STRAUSS & COMPANY,", 0.0088, 0.107, "Times New Roman Bold.ttf"),
              ("OF SAN FRANCISCO, CALIFORNIA.", 0.0071, 0.094, "Times New Roman.ttf"),
              ("IMPROVEMENT IN FASTENING", 0.0078, 0.074, "Times New Roman Bold.ttf"),
              ("POCKET-OPENINGS.", 0.0078, 0.063, "Times New Roman Bold.ttf"),
              ("Letters Patent No. 139,121,", 0.0072, 0.044, "Times New Roman Italic.ttf"),
              ("dated May 20, 1873.", 0.0072, 0.033, "Times New Roman Italic.ttf")]
    objs_t = []
    for k, (txt, tam, y, fonte) in enumerate(linhas):
        t = texto(f"{nome}_t{k}", txt, tam, tinta, textos, fonte=fonte, alinhar="CENTER")
        t.parent = pai
        t.location = (0, y, z + 0.0001)
        objs_t.append(t)
    bpy.context.view_layer.update()
    for t in objs_t:                                   # nenhuma linha passa de 12,5 cm
        if t.dimensions.x > 0.125:
            s_ = 0.125 / t.dimensions.x
            t.scale = (s_, s_, s_)
    # o resto do texto: linhas cinza (ilegíveis, como texto pequeno visto de longe)
    y = 0.016
    k = 0
    while y > -0.17:
        larg = 0.165 if (k % 7) != 6 else 0.09
        o = P.caixa(f"{nome}_corpo{k}", (-0.0825 + larg / 2, y, z), (larg, 0.0016, 0.0002), cinza, col)
        o.parent = pai
        y -= 0.0068 if (k % 7) != 6 else 0.0105
        k += 1
    # selo (aparece na batida): dois anéis e o texto
    selo = bpy.data.objects.new(nome + "_selo", None)
    col.objects.link(selo)
    selo.parent = pai
    selo.location = (0.0, 0.022, z + 0.0003)            # no número, por cima da data (a legenda fica embaixo)
    pecas_selo = []
    for r0, r1 in ((0.0235, 0.026), (0.0185, 0.0195)):
        n = 48
        vs = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), 0.0) for r in (r0, r1)
              for i in range(n)]
        fs = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        anel = malha(f"{nome}_selo_anel{r1:.3f}", vs, fs, verm, col)
        anel.parent = selo
        pecas_selo.append(anel)
    for txt, tam, yy in (("PATENTED", 0.0062, 0.003), ("MAY 20, 1873", 0.0038, -0.0065)):
        t = texto(f"{nome}_selo_{txt[:3]}", txt, tam, verm, textos, fonte="Times New Roman Bold.ttf", alinhar="CENTER")
        t.parent = selo
        t.location = (0, yy, 0.0001)
        pecas_selo.append(t)
    selo.rotation_euler = (0, 0, math.radians(-8))
    # carimbo: base com borracha e o cabo (sai por cima do quadro)
    car = bpy.data.objects.new(nome + "_carimbo", None)
    col.objects.link(car)
    base = _cil(nome + "_carimbo_base", (0, 0, 0.004), (0, 0, 0.02), 0.029, madeira, col)
    borracha = _cil(nome + "_carimbo_borracha", (0, 0, 0.0), (0, 0, 0.0045), 0.0275, borr, col)
    # (v9e, leitura cega: "o pegador redondo atravessa as costas da mão") o cabo 2 cm mais alto: a bola (antes a
    # 10,7-14,1 cm) ficava na altura do alto do punho fechado (~12,5 cm) e aparecia nas costas da mão
    # (2ª: com o cabo até 13 cm a ponta ficava rente ao alto do punho e, vista de cima, lia como rodela nas costas da
    # mão) o cabo sai 3-4 cm acima do punho fechado
    # (3ª, revisor 4ª passada, regra 337: saindo 3-4 cm acima do punho, a ponta lia como pino nas costas da mão vista
    # de cima) o cabo termina dentro do punho fechado (~4,5-12,5 cm acima do papel na batida)
    cabo = _cil(nome + "_carimbo_cabo", (0, 0, 0.02), (0, 0, 0.115), 0.009, madeira, col, 20)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.017, segments=24, ring_count=12, location=(0, 0, 0.129))
    bola = bpy.context.active_object
    bola.name = nome + "_carimbo_bola"
    bola.data.materials.append(madeira)
    _para(bola, col)
    _liso_malha(bola)
    for o in (base, borracha, cabo, bola):
        o.parent = car
    car.parent = pai
    pai.location = origem
    pai.rotation_euler = (0, 0, math.radians(giro))
    bpy.context.view_layer.update()
    return {"pai": pai, "selo": selo, "pecas_selo": pecas_selo, "carimbo": car, "z": z}


def carimbar(p, q_bate, entra=10, sai=4):
    """O carimbo desce rápido, bate em `q_bate` (o selo aparece nesse quadro) e sobe."""
    car, selo = p["carimbo"], p["selo"]
    alvo = selo.location.copy()
    car.rotation_mode = "XYZ"
    # entra e sai pela borda de cima do quadro, de lado para a lente (subindo reto ia na direção da câmera de cima
    # e virava um bloco enorme por 1 quadro)
    for q, dz, rot, fundo in ((q_bate - entra - 4, 0.20, 0, 0.35), (q_bate - 4, 0.07, -6, 0.06),
                              (q_bate - 1, 0.012, -8, 0.0), (q_bate, 0.0, -8, 0.0), (q_bate + 1, 0.003, -8, 0.0),
                              (q_bate + 2, 0.02, -8, 0.01), (q_bate + 2 + sai, 0.18, -4, 0.35)):
        car.location = alvo + Vector((0.004, fundo, dz))
        car.rotation_euler = (0, 0, math.radians(rot))
        car.keyframe_insert("location", frame=q)
        car.keyframe_insert("rotation_euler", frame=q)
    for o in p["pecas_selo"]:
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=0)
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=q_bate)


# ------------------------------------------------------------------ calça da vitrine (a copiada)

def calca_vitrine(col, centro, nome="calca_vitrine", virada=180.0):
    """Calça de lona pendurada na vitrine da loja em frente (vista de frente): silhueta com o quadril e as pernas
    afinando, a barra dobrada, o cós com os botões do suspensório, a braguilha, a abertura dos bolsos e os rebites
    de cobre nos cantos — igual à do Jacob. Pendurada num cabide de barra."""
    tec = mat_tecido(nome + "_tecido", "lona")
    sombra = _m(nome + "_sombra", "#a8966e", "#cdbb94")
    linha_m = _m(nome + "_vinco", "#7a6a4a", "#9a8862")
    cobre = _m(nome + "_cobre", *ESTILOS["lona"]["cobre"])
    cobre_esc = _m(nome + "_cobre_esc", "#4a2214", "#8e4a2a")
    metal = _m(nome + "_barra", "#3a4258", "#8892a8")
    osso = _m(nome + "_botao", "#4a3a2a", "#7a6448")
    pai = bpy.data.objects.new(nome, None)
    col.objects.link(pai)
    W2, Hc, G = 0.22, 1.0, 0.31
    # (x, z) com a cintura em cima; quadril um pouco mais largo, perna afinando até a barra
    cont = [(-W2, 0.0), (W2, 0.0), (W2 + 0.012, -0.16), (W2 + 0.006, -0.36), (W2 - 0.03, -Hc), (0.035, -Hc),
            (0.016, -G), (-0.016, -G), (-0.035, -Hc), (-W2 + 0.03, -Hc), (-W2 - 0.006, -0.36), (-W2 - 0.012, -0.16)]
    painel = placa(nome + "_painel", cont, 0.022, tec, col, chanfro=0.004)
    painel.rotation_euler = (math.radians(90), 0, 0)
    painel.parent = pai
    frente = -0.024                                   # a face da frente do painel (y local)
    cos = P.caixa(nome + "_cos", (0, frente + 0.003, -0.028), (2 * W2 + 0.012, 0.008, 0.056), tec, col)
    cos.parent = pai
    for s_, x0, x1 in ((-1, -W2 + 0.03, -0.035), (1, 0.035, W2 - 0.03)):
        barra = P.caixa(f"{nome}_barra{s_}", ((x0 + x1) / 2 + s_ * 0.004, frente + 0.002, -Hc + 0.045),
                        (abs(x1 - x0) + 0.014, 0.008, 0.07), sombra, col)
        barra.parent = pai
        # vinco de dentro da perna (sombra comprida)
        vz = P.caixa(f"{nome}_vinco_perna{s_}", (s_ * 0.06, frente + 0.001, -0.62), (0.006, 0.004, 0.5), linha_m,
                     col, rot=(0, s_ * 3.5, 0))
        vz.parent = pai
    brag = P.caixa(nome + "_braguilha", (0.012, frente, -0.15), (0.005, 0.004, 0.19), linha_m, col)
    brag.parent = pai
    for (x, z, r) in ((-0.15, -0.026, 0.009), (0.15, -0.026, 0.009), (0.0, -0.026, 0.008)):
        b = P.cilindro(f"{nome}_botao{x:.2f}", (x, frente + 0.001, z), (x, frente - 0.004, z), r, osso, col)
        b.parent = pai
    for s_ in (-1, 1):
        pts = _arco((s_ * W2, -0.056), 0.105, 0.115, 180 if s_ > 0 else 0, 270 if s_ > 0 else -90, 10)
        for i, (p_, q_) in enumerate(zip(pts, pts[1:])):
            c = ((p_[0] + q_[0]) / 2, frente, (p_[1] + q_[1]) / 2)
            L = math.hypot(q_[0] - p_[0], q_[1] - p_[1])
            ang = math.degrees(math.atan2(q_[1] - p_[1], q_[0] - p_[0]))
            o = P.caixa(f"{nome}_bolso{s_}_{i}", c, (L + 0.002, 0.004, 0.006), linha_m, col, rot=(0, -ang, 0))
            o.parent = pai
        for (x, z) in ((s_ * (W2 - 0.105), -0.066), (s_ * (W2 - 0.008), -0.168)):
            r = rebite(f"{nome}_rebite{s_}_{z:.2f}", col, cobre, raio=0.0095, escuro=cobre_esc)
            r.rotation_euler = (math.radians(90), 0, 0)
            r.location = (x, frente - 0.003, z)
            r.parent = pai
    barra = P.cilindro(nome + "_barra", (-0.30, 0, 0.03), (0.30, 0, 0.03), 0.006, metal, col)
    barra.parent = pai
    for s_ in (-1, 1):
        f = P.cilindro(f"{nome}_fio{s_}", (s_ * 0.2, 0, 0.03), (s_ * 0.2, 0, 0.0), 0.002, metal, col)
        f.parent = pai
    pai.location = centro
    pai.rotation_euler = (0, 0, math.radians(virada))
    return pai


# ------------------------------------------------------------------ refino v2: rolo de lona, calça rasgada, moedas

def rolo_lona(col, inicio, direcao, z_tampo, raio=0.08, largura=0.50, nome="rolo_lona", origem_faixa=None):
    """Rolo de lona crua deitado no balcão (eixo perpendicular a `direcao`, centro em `inicio`) e a faixa de pano
    já desenrolada, de `origem_faixa` até embaixo do rolo. `rolo_em(r, s)` põe o rolo a `s` metros do início (gira
    como roda, sem escorregar, e a faixa acompanha); a ponta do rolo mostra a espiral do pano (anéis)."""
    tec = mat_tecido(nome + "_tecido", "lona")
    lado = _m(nome + "_lado", "#b3a27e", "#e3d6b4")
    d = Vector((direcao[0], direcao[1], 0.0)).normalized()
    eixo = Vector((-d.y, d.x, 0.0))
    pai = bpy.data.objects.new(nome, None)
    col.objects.link(pai)
    rolo = _cil(nome + "_rolo", tuple(-eixo * largura / 2), tuple(eixo * largura / 2), raio, tec, col, 40)
    _liso_malha(rolo)
    # o giro do _cil (que deita o cilindro no eixo) vai para dentro da malha: o rolo_em escreve o quaternion
    # inteiro, e com o giro fora da malha o rolo ficava em pé e os anéis (filhos sem inversa) boiavam
    # (revisão do refino v2, achado 102)
    _assar(rolo)
    for s in (-1, 1):                                  # anéis da espiral nas duas pontas
        for k, r in enumerate((raio * 0.82, raio * 0.6, raio * 0.38, raio * 0.18)):
            p = eixo * (s * (largura / 2 + 0.0008 + 0.0006 * k))      # cada anel um pouco para fora (sem z-fighting)
            an = _cil(f"{nome}_anel{s}{k}", tuple(p - eixo * 0.0004), tuple(p + eixo * 0.0004), r,
                      lado if k % 2 == 0 else tec, col, 40)
            _assar(an)
            an.parent = rolo
    rolo.parent = pai
    rolo.rotation_mode = "QUATERNION"
    ini = Vector((inicio[0], inicio[1], 0.0))
    orig = Vector((origem_faixa[0], origem_faixa[1], 0.0)) if origem_faixa else ini.copy()
    # a faixa que fica no balcão: um plano fino com a origem no começo do pano (cresce ao longo de d até o rolo)
    me = bpy.data.meshes.new(nome + "_faixa")
    w2 = largura / 2 - 0.005
    vs = [(0, -w2, 0), (1, -w2, 0), (1, w2, 0), (0, w2, 0)]
    me.from_pydata(vs, [], [(0, 1, 2, 3)])
    faixa = bpy.data.objects.new(nome + "_faixa", me)
    col.objects.link(faixa)
    faixa.data.materials.append(tec)
    faixa.rotation_euler = (0, 0, math.atan2(d.y, d.x))
    faixa.location = Vector((orig.x, orig.y, z_tampo + 0.0015))
    r = {"pai": pai, "rolo": rolo, "faixa": faixa, "dir": d, "eixo": eixo, "raio": raio, "inicio": ini,
         "z": z_tampo + raio, "l0": max((ini - orig).dot(d), 0.0)}
    rolo_em(r, 0.0)
    return r


def rolo_em(r, s):
    """O rolo a `s` metros do início ao longo da direção, girado como roda (s / raio), a faixa até embaixo dele."""
    r["pai"].location = Vector((r["inicio"].x, r["inicio"].y, r["z"])) + r["dir"] * s
    r["rolo"].rotation_quaternion = Quaternion(r["eixo"], s / r["raio"])
    r["faixa"].scale = (max(0.0005, r["l0"] + s), 1.0, 1.0)


def desenrolar(r, q0, q1, distancia):
    """Com chaves: o rolo anda `distancia` de q0 a q1 (começa e para devagar)."""
    for q in range(q0 - 1, q1 + 2):
        u = min(max((q - q0) / max(q1 - q0, 1), 0.0), 1.0)
        rolo_em(r, distancia * u * u * (3 - 2 * u))
        r["pai"].keyframe_insert("location", frame=q)
        r["rolo"].keyframe_insert("rotation_quaternion", frame=q)
        r["faixa"].keyframe_insert("scale", frame=q)


def rolo_empurrado(s_mao, total, ate=None):
    """Distância do rolo em cada quadro quando a mão o empurra e solta: `s_mao[q]` é quanto a palma andou na direção
    do rolo. O rolo vai junto (nunca volta) até o quadro em que a mão anda mais rápido (ali a mão começa a frear e o
    rolo sai dela) e depois rola sozinho, freando por igual, até parar em `total`. Devolve a lista por quadro."""
    n = len(s_mao) if ate is None else ate
    vel = [0.0] + [s_mao[q] - s_mao[q - 1] for q in range(1, n)]
    q_sol = max(range(1, n), key=lambda q: vel[q])
    out, s = [], 0.0
    for q in range(q_sol + 1):
        s = max(s, s_mao[q])
        out.append(s)
    v0 = max(vel[q_sol], 1e-4)
    resto = max(total - s, 0.0)
    t_para = 2 * resto / v0 if resto > 0 else 0.0
    a = v0 / t_para if t_para > 0 else 0.0
    for q in range(q_sol + 1, len(s_mao)):
        t = min(q - q_sol, t_para)
        out.append(s + v0 * t - 0.5 * a * t * t)
    return out, q_sol, t_para


def _x_fora(z, W2, Hc):
    """A beira de fora da calça (lado direito) na altura z: quadril um pouco mais largo, perna afinando."""
    pts = [(W2, 0.0), (W2 + 0.015, -0.18), (W2 + 0.008, -0.40), (W2 - 0.04, -Hc)]
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        if z1 <= z <= z0:
            return x0 + (x1 - x0) * (z0 - z) / (z0 - z1)
    return pts[-1][0]


def _painel_calca(nome, W2, Hc, G, esp, mat, col, abaulado):
    """A calça como malha de quadradinhos (não um polígono só): o quadril abaulado para a frente (-Y) leva luz e
    sombra como pano; as pernas separam no gancho (z = -G). A frente em y = -esp - abaulado, as costas atrás."""
    n1, n2, M = 14, 28, 9
    zs = [-G * k / n1 for k in range(n1 + 1)] + [-G - (Hc - G) * k / n2 for k in range(1, n2 + 1)]
    bm = bmesh.new()
    V = {}
    for k, z in enumerate(zs):
        xo = _x_fora(z, W2, Hc)
        xi = 0.02 if k <= n1 else 0.02 + 0.02 * (-z - G) / (Hc - G)
        for j in range(-M, M + 1):
            if j == 0 and k > n1:
                continue
            x = 0.0 if j == 0 else math.copysign(xi + (abs(j) - 1) / (M - 1) * (xo - xi), j)
            V[k, j] = bm.verts.new((x, -esp - abaulado(x, z), z))
    faces = []
    for k in range(len(zs) - 1):
        for j in range(-M, M):
            if k >= n1 and j in (-1, 0):                 # abaixo do gancho nenhuma face encosta na coluna do meio
                continue
            q4 = (V.get((k, j)), V.get((k + 1, j)), V.get((k + 1, j + 1)), V.get((k, j + 1)))
            if None not in q4:
                faces.append(bm.faces.new(q4))           # nessa ordem a normal olha para -Y (a frente)
    r = bmesh.ops.extrude_face_region(bm, geom=faces)
    novos = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, esp, 0), verts=novos)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:                                   # a borda do pano fica viva (sem sombra borrada na quina)
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(50):
            e.smooth = False
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(nome, me)
    col.objects.link(o)
    o.data.materials.append(mat)
    return o


def _seguir_pano(o, abaulado, passo=0.025):
    """Peça costurada na calça (cós, passador, bolso, rasgo): a transformação vai para a malha, as arestas longas
    ganham cortes e cada vértice anda para a frente com o abaulado do pano (senão o pano atravessava o cós)."""
    _assar(o)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    longas = [e for e in bm.edges if e.calc_length() > 0.06]
    if longas:
        cortes = int(max(e.calc_length() for e in longas) / passo)
        bmesh.ops.subdivide_edges(bm, edges=longas, cuts=max(1, cortes), use_grid_fill=True)
    for v in bm.verts:
        v.co.y -= abaulado(v.co.x, v.co.z)
    bm.to_mesh(o.data)
    bm.free()


def calca_rasgada(col, nome="calca_rasgada"):
    """A calça velha do marido (cáqui gasto, enorme: 1,05 m). O estrago que importa é o BOLSO: o canto do bolso
    da frente (do lado esquerdo dela) arrebentado, um buraco escuro com o forro claro do bolso pendurado para fora
    e fiapos; é exatamente o canto que o rebite vai segurar (planos 10 e 28), e fica acima do balcão quando ela
    mostra a calça ao Jacob (o joelho ficava escondido atrás do balcão). Também tem um buraco no joelho, passadores,
    braguilha e manchas. Malha de pano abaulada (não placa), 1,2 cm de espessura. Origem no meio do cós; pendurada
    para -Z; a frente olha para -Y local; +X local é o lado esquerdo de quem veste."""
    tec = _m(nome + "_tecido", "#7a5a3a", "#b8925f", linhas=(1.0 / 0.007, 0.10, "#9a7850", "XZ"))   # trama na face de pé
    escuro = _m(nome + "_buraco", "#140c0a", "#2a1a14")
    fiapo = _m(nome + "_fiapo", "#bfa47c", "#dcc8a0")          # fio do próprio pano (o branco parecia prego)
    forro = _m(nome + "_forro", "#bdb193", "#f4ecd8")
    mancha = _m(nome + "_mancha", "#6a5038", "#9c7a52")
    cosm = _m(nome + "_cos", "#5a4230", "#8c6c4a")
    risco = _m(nome + "_risco", "#3e2c1e", "#5a4230")
    pai = bpy.data.objects.new(nome, None)
    col.objects.link(pai)
    W2, Hc, G, esp, B = 0.29, 1.05, 0.34, 0.012, 0.035

    def abaulado(x, z):
        xo = _x_fora(z, W2, Hc)
        s = 1.0 if z >= -0.16 else (0.0 if z <= -G else _liso_simples((z + G) / (G - 0.16)))
        return B * max(0.0, 1.0 - (x / xo) ** 2) * s

    painel = _painel_calca(nome + "_painel", W2, Hc, G, esp, tec, col, abaulado)
    painel.parent = pai
    pecas = []
    frente, tras = -esp - 0.0015, 0.0015
    for yy, sg in ((frente, -1), (tras, 1)):
        pecas.append(P.caixa(f"{nome}_cos{sg}", (0, yy + sg * 0.004, -0.03), (2 * W2 + 0.016, 0.01, 0.06), cosm, col))
        for k, x in enumerate((-0.24, -0.12, 0.12, 0.24)):          # passadores do cinto
            pecas.append(P.caixa(f"{nome}_pass{sg}{k}", (x, yy + sg * 0.010, -0.035), (0.018, 0.006, 0.075), cosm,
                                 col))
    # (v8b) vincos de pano nas duas pernas, na frente (a calça chapada lia "papelão", leitura cega e revisor v8)
    for sg in (-1, 1):
        for k, (dx, z0, comp, ang) in enumerate(((0.10, -0.42, 0.30, 4), (0.19, -0.58, 0.34, -3), (0.14, -0.86, 0.18, 6))):
            pecas.append(P.caixa(f"{nome}_vinco{sg}{k}", (sg * dx, frente - 0.002, z0 - comp / 2),
                                 (0.004, 0.003, comp), risco, col, rot=(0, sg * ang, 0)))
    # braguilha e a boca dos bolsos (riscos escuros): do cós, perto do meio, descendo até a costura do lado
    pecas.append(P.caixa(nome + "_braguilha", (0.018, frente - 0.002, -0.17), (0.006, 0.003, 0.20), risco, col))
    a_bolso, b_bolso = Vector((0.14, -0.065)), Vector((0.287, -0.20))
    meio, d = (a_bolso + b_bolso) / 2, (b_bolso - a_bolso)
    ang = math.degrees(math.atan2(-d.y, d.x))
    for sg in (-1, 1):
        pecas.append(P.caixa(f"{nome}_bolso{sg}", (sg * meio.x, frente - 0.002, meio.y), (d.length, 0.003, 0.006),
                             risco, col, rot=(0, sg * ang, 0)))
    # o canto do bolso esquerdo (dela) arrebentado: buraco escuro irregular embaixo da boca do bolso, até a costura
    buraco = [(0.175, -0.10), (0.205, -0.115), (0.232, -0.138), (0.262, -0.158), (0.293, -0.19), (0.299, -0.225),
              (0.289, -0.248), (0.296, -0.275), (0.281, -0.305), (0.262, -0.29), (0.247, -0.262), (0.229, -0.255),
              (0.214, -0.222), (0.2, -0.205), (0.193, -0.168), (0.176, -0.142)]
    bu = placa(nome + "_bolso_rasgo", buraco, 0.003, escuro, col)
    bu.rotation_euler = (math.radians(90), 0, 0)
    bu.location = (0, frente + 0.0005, 0)
    pecas.append(bu)
    # o forro do bolso (claro) pendurado para fora do buraco, a ponta de baixo um pouco para a frente
    fo = placa(nome + "_bolso_forro", [(0.206, -0.19), (0.268, -0.205), (0.281, -0.312), (0.258, -0.338),
                                       (0.228, -0.33), (0.214, -0.295)], 0.003, forro, col)
    fo.rotation_euler = (math.radians(90 - 9), 0, 0)          # inclinado 9°: a ponta de baixo 2,4 cm para a frente
    fo.location = (0, frente + 0.0284, -0.0023)               # (a beira de cima encostada no buraco, em z -0,195)
    pecas.append(fo)
    for k in range(10):                                          # fiapos soltos na beira do rasgo
        x, z = buraco[(k * 3 + 1) % len(buraco)]
        cx, cz = 0.238, -0.205
        a = math.atan2(z - cz, x - cx)
        pecas.append(P.caixa(f"{nome}_fiapo_bolso{k}", (x + 0.005 * math.cos(a), frente - 0.003, z + 0.005 * math.sin(a)),
                             (0.0025, 0.002, 0.014 + 0.004 * (k % 3)), fiapo, col, rot=(0, 90 - math.degrees(a), 0)))
    # o rasgo no joelho da perna direita (dela), nas duas faces
    cx, cz = -0.155, -0.62
    pts = []
    for k in range(18):
        a = 2 * math.pi * k / 18
        r = 0.06 * (1 + 0.28 * math.sin(3 * a + 0.7) + 0.18 * math.sin(7 * a))
        pts.append((cx + r * math.cos(a) * 1.15, cz + r * math.sin(a)))
    for yy, sg in ((frente, -1), (tras, 1)):
        bur = placa(f"{nome}_rasgo{sg}", pts, 0.003, escuro, col)
        bur.rotation_euler = (math.radians(90), 0, 0)
        bur.location = (0, yy + 0.0005 if sg < 0 else yy + 0.0035, 0)
        pecas.append(bur)
        for k in range(9):                                        # fiapos em volta do buraco
            a = 2 * math.pi * (k + 0.3) / 9
            r = 0.067 * (1 + 0.28 * math.sin(3 * a + 0.7))
            x, z = cx + r * math.cos(a) * 1.15, cz + r * math.sin(a)
            pecas.append(P.caixa(f"{nome}_fiapo{sg}{k}", (x, yy + sg * 0.003, z), (0.003, 0.002, 0.018 + 0.005 * (k % 2)),
                                 fiapo, col, rot=(0, math.degrees(a) + 90, 0)))
    # manchas: borrões irregulares (retângulo parecia etiqueta colada; refino v2c)
    for j, (x0, z0, w, h) in enumerate(((0.16, -0.70, 0.09, 0.07), (-0.12, -0.25, 0.06, 0.05), (-0.18, -0.95, 0.07, 0.04))):
        borrao = []
        for k in range(14):
            a = 2 * math.pi * k / 14
            r = 1 + 0.22 * math.sin(2 * a + 1.3 * j) + 0.12 * math.sin(5 * a + 0.4 * j)
            borrao.append((x0 + 0.5 * w * r * math.cos(a), z0 + 0.5 * h * r * math.sin(a)))
        ma = placa(f"{nome}_mancha{j}", borrao, 0.002, mancha, col)
        ma.rotation_euler = (math.radians(90), 0, 0)
        ma.location = (0, frente + 0.0003, 0)
        pecas.append(ma)
    for o in pecas:
        o.parent = pai
        _seguir_pano(o, abaulado)
    return {"pai": pai, "largura": 2 * W2, "altura": Hc, "bolso": Vector((0.245, frente - 0.01, -0.21))}


def _liso_simples(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def trouxa(col, nome="trouxa", tam=(0.27, 0.18, 0.12), semente=3):
    """A calça embolada: bolos achatados de pano cáqui (os contornos entre eles leem como dobras), uma perna
    saindo e o rasgo escuro com fiapos por cima. Origem embaixo, no meio; o comprimento ao longo de X local."""
    import random
    rnd = random.Random(semente)
    tec = _m(nome + "_tecido", "#7a5a3a", "#b8925f", linhas=(1.0 / 0.007, 0.10, "#9a7850"))   # deitada: grade em X e Y
    escuro = _m(nome + "_buraco", "#140c0a", "#2a1a14")
    fiapo = _m(nome + "_fiapo", "#bfa47c", "#dcc8a0")          # fio do próprio pano (o branco parecia prego)
    pai = bpy.data.objects.new(nome, None)
    col.objects.link(pai)
    L, W, H = tam
    bolos = [(0.0, 0.0, 0.55, 0.62, 1.0), (-0.28, 0.12, 0.42, 0.45, 0.78), (0.27, -0.10, 0.40, 0.48, 0.74),
             (0.05, 0.30, 0.36, 0.34, 0.62), (-0.10, -0.30, 0.34, 0.36, 0.6)]
    topo = 0.0
    for k, (fx, fy, sx, sy, sz) in enumerate(bolos):
        me = bpy.data.meshes.new(f"{nome}_bolo{k}")
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=1.0)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(f"{nome}_bolo{k}", me)
        col.objects.link(o)
        o.data.materials.append(tec)
        for pol in o.data.polygons:
            pol.use_smooth = True
        o.scale = (L * sx, W * sy, H * sz * 0.5)
        o.location = (L * fx, W * fy, H * sz * 0.5)
        o.rotation_euler = (0, 0, math.radians(rnd.uniform(-20, 20)))
        o.parent = pai
        topo = max(topo, H * sz)
    # uma perna saindo de lado (a barra da calça): tubo achatado de pontas redondas (v2h, regra 139: a caixa chata
    # com a grade do pano virava tábua de madeira de lado)
    me = bpy.data.meshes.new(nome + "_perna")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=1.0)
    bm.to_mesh(me)
    bm.free()
    perna = bpy.data.objects.new(nome + "_perna", me)
    col.objects.link(perna)
    perna.data.materials.append(tec)
    for pol in perna.data.polygons:
        pol.use_smooth = True
    perna.scale = (0.11, 0.032, 0.026)
    perna.location = (L * 0.50, W * 0.05, 0.03)
    perna.rotation_euler = (0, math.radians(-6), math.radians(14))
    perna.parent = pai
    # o rasgo no alto do bolo maior, com fiapos
    pts = []
    for k in range(16):
        a = 2 * math.pi * k / 16
        r = 0.045 * (1 + 0.3 * math.sin(3 * a + 0.4) + 0.15 * math.sin(7 * a))
        pts.append((r * math.cos(a) * 1.2, r * math.sin(a)))
    bur = placa(nome + "_rasgo", pts, 0.003, escuro, col)
    bur.location = (-L * 0.08, W * 0.02, topo - 0.004)
    bur.rotation_euler = (math.radians(-8), math.radians(6), 0)
    bur.parent = pai
    # v2h (regra 139): sem os fiapos em volta do rasgo (de cima liam como palitos espetados)
    return {"pai": pai, "tam": tam, "topo": topo}


def moedas_detalhe(col, n=3, nome="moeda_v2"):
    """Moedas de prata com aro e a face em relevo (estrela no meio e pontos em volta): de perto parecem moeda, não
    arruela. Cada uma é um objeto com filhos; a origem no centro."""
    # (v8, 04/12) de ouro: prata com estrela lia "botão ou medalha" (leitura cega); três dólares de ouro existiam
    prata = _m(nome + "_ouro", "#8a5a12", "#f2c24a")
    aro = _m(nome + "_aro", "#6a4410", "#d8a63a")
    relevo = _m(nome + "_relevo", "#a87420", "#ffe08a")
    out = []
    for i in range(n):
        base = _cil(f"{nome}{i}", (0, 0, -0.0013), (0, 0, 0.0013), 0.019, prata, col, 40)
        _liso_malha(base)
        # aro (anel)
        vs, fs = [], []
        m = 40
        for k in range(m):
            a = 2 * math.pi * k / m
            for r in (0.0165, 0.019):
                vs.append((r * math.cos(a), r * math.sin(a), 0.0015))
        for k in range(m):
            i0, i1 = 2 * k, 2 * ((k + 1) % m)
            fs.append((i0, i1, i1 + 1, i0 + 1))
        ar = malha(f"{nome}{i}_aro", vs, fs, aro, col)
        ar.parent = base
        # estrela de cinco pontas em relevo e 13 pontinhos em volta
        est = []
        for k in range(10):
            a = math.radians(90 + 36 * k)
            r = 0.0075 if k % 2 == 0 else 0.0031
            est.append((r * math.cos(a), r * math.sin(a)))
        st = placa(f"{nome}{i}_estrela", est, 0.0004, relevo, col)
        st.location = (0, 0, 0.0013)
        st.parent = base
        for k in range(13):
            a = 2 * math.pi * k / 13
            dp = _cil(f"{nome}{i}_ponto{k}", (0.0128 * math.cos(a), 0.0128 * math.sin(a), 0.0013),
                      (0.0128 * math.cos(a), 0.0128 * math.sin(a), 0.0017), 0.0009, relevo, col, 8)
            dp.parent = base
        base.rotation_mode = "XYZ"
        out.append(base)
    return out


def soltar_moedas(moedas, inicio, alvos, q_solta, giros=(8, -14, 25)):
    """As moedas ficam escondidas na mão até `q_solta` (no ponto `inicio`, a palma) e caem em `alvos` (no tampo),
    uma depois da outra (2 quadros de diferença), batem, quicam baixo e deitam."""
    for k, (mo, alvo) in enumerate(zip(moedas, alvos)):
        q0 = q_solta + 2 * k
        r = 0.019
        h0 = lambda t: r * abs(math.sin(math.radians(t))) + 0.0014
        topo = Vector(inicio) + Vector((0.006 * k, -0.004 * k, -0.01 * k))
        alvo = Vector(alvo)
        chaves = [(q0 - 1, topo, 0, True), (q0, topo, 20, False),
                  (q0 + 5, alvo + Vector((0, 0, h0(14))), 14, False),
                  (q0 + 7, alvo + Vector((0, 0, 0.012)), -8, False),
                  (q0 + 9, alvo + Vector((0, 0, h0(4))), 4, False),
                  (q0 + 12, alvo + Vector((0, 0, 0.0014)), 0, False)]
        for q, p, tilt, oculta in chaves:
            mo.location = p
            mo.rotation_euler = (math.radians(tilt), math.radians(tilt * 0.6), math.radians(giros[k % len(giros)]))
            mo.keyframe_insert("location", frame=q)
            mo.keyframe_insert("rotation_euler", frame=q)
            for ob in [mo] + list(mo.children):
                ob.hide_render = oculta
                ob.keyframe_insert("hide_render", frame=q)


def moedas_no_quadro(moedas, q, inicio, alvos, q_solta, giros=(8, -14, 25), raio=0.019):
    """O mesmo de `soltar_moedas`, calculado para o quadro `q` (sem chaves: serve para render em pedaços
    paralelos). Escondidas na mão até `q_solta`; caem uma depois da outra (2 quadros), aceleram na queda, batem,
    quicam baixo e deitam."""
    def h0(t):
        return raio * abs(math.sin(math.radians(t))) + 0.0014
    for k, (mo, alvo) in enumerate(zip(moedas, alvos)):
        q0 = q_solta + 2 * k
        topo = Vector(inicio) + Vector((0.006 * k, -0.004 * k, -0.01 * k))
        alvo = Vector(alvo)
        chaves = [(q0, topo, 20.0), (q0 + 5, alvo + Vector((0, 0, h0(14))), 14.0),
                  (q0 + 7, alvo + Vector((0, 0, 0.012)), -8.0), (q0 + 9, alvo + Vector((0, 0, h0(4))), 4.0),
                  (q0 + 12, alvo + Vector((0, 0, 0.0014)), 0.0)]
        oculta = q < q0
        if q <= q0:
            p, tilt = topo, 20.0
        elif q >= chaves[-1][0]:
            p, tilt = chaves[-1][1], 0.0
        else:
            for (qa, pa, ta), (qb, pb, tb) in zip(chaves, chaves[1:]):
                if qa <= q < qb:
                    u = (q - qa) / (qb - qa)
                    if qa == q0:                                  # a queda: z acelera (gravidade), xy anda reto
                        p = Vector((pa.x + (pb.x - pa.x) * u, pa.y + (pb.y - pa.y) * u, pa.z + (pb.z - pa.z) * u * u))
                    else:
                        w = math.sin(math.pi * u) if qa == q0 + 5 else u      # o quique sobe e desce
                        p = pa.lerp(pb, u)
                        if qa == q0 + 5:
                            p.z = alvo.z + h0(14) * (1 - u) + 0.012 * u + 0.004 * w
                    tilt = ta + (tb - ta) * u
                    break
        mo.location = p
        mo.rotation_mode = "XYZ"
        mo.rotation_euler = (math.radians(tilt), math.radians(tilt * 0.6), math.radians(giros[k % len(giros)]))
        for ob in [mo] + list(mo.children):
            ob.hide_render = oculta


# ------------------------------------------------------------------ v9 (planos 9-29): calça deitada e pilha de calças

def calca_deitada(col, origem, giro=0.0, nome="calca_deitada", estilo="lona", rebite_solto=True, sem_tinta=None,
                  raio_rebite=0.006):
    """Calça de lona deitada de frente num tampo (a do plano 10: o Jacob prende o canto do bolso com o rebite).
    Referencial: x na largura (a costura lateral do bolso de perto em x = -W2), y no comprimento (o cós em y = 0, a
    barra em y = -1,0), z para cima a partir do tampo. O bolso de perto tem a abertura cortada (aparece o forro) e o
    rebite de baixo solto (`bater_rebite` achata); o de longe é só pesponto e rebites batidos."""
    e = ESTILOS[estilo]
    tec = mat_tecido(nome + "_tecido", estilo)
    forro = mat_tecido(nome + "_forro", estilo, forro=True)
    linha = _m(nome + "_linha", *e["linha"])
    cobre = _m(nome + "_cobre", *e["cobre"])
    cobre_esc = _m(nome + "_cobre_esc", "#4a2214", "#8e4a2a")
    vinco = _m(nome + "_vinco", "#a8966e", "#cdbb94")
    col_costura = sem_tinta or col
    W2, L, G, CB = 0.22, 1.0, 0.31, -0.056          # meia largura, comprimento, gancho, a beira de baixo do cós
    rx, ry = 0.105, 0.115                            # a abertura do bolso (quarto de elipse a partir do canto)
    esp = 0.0032
    pai = bpy.data.objects.new(nome, None)
    col.objects.link(pai)
    # forro embaixo da abertura
    fr = placa(nome + "_forro", [(-W2 + 0.002, CB - ry - 0.01), (-W2 + rx + 0.01, CB - ry - 0.01),
                                 (-W2 + rx + 0.01, CB), (-W2 + 0.002, CB)], esp * 0.6, forro, col)
    fr.parent = pai
    # a frente da calça com a abertura do bolso de perto cortada
    arco = _arco((-W2, CB), rx, ry, 0, -90, 20)      # de (-W2+rx, CB) a (-W2, CB-ry)
    cont = [(W2, CB), (W2 + 0.012, -0.20), (W2 + 0.006, -0.38), (W2 - 0.03, -L), (0.035, -L), (0.016, -G),
            (-0.016, -G), (-0.035, -L), (-W2 + 0.03, -L), (-W2 - 0.006, -0.38), (-W2 - 0.012, -0.20)]
    cont += list(reversed(arco))                     # sobe a costura lateral até o fim do arco e volta pelo arco
    frente = placa(nome + "_frente", cont, esp, tec, col, chanfro=0.0012)
    frente.parent = pai
    cos = placa(nome + "_cos", [(-W2, CB), (W2, CB), (W2, 0.0), (-W2, 0.0)], esp * 1.5, tec, col, chanfro=0.0015)
    cos.location.z = esp * 0.5
    cos.parent = pai
    z_topo = esp
    zc = z_topo + 0.00005
    # pespontos: a abertura de perto (duplo), a de longe, o cós, a costura lateral, a braguilha e as barras
    for k, dd in enumerate((0.006, 0.0115)):
        pe = pesponto(f"{nome}_pesp_bolso{k}", _arco((-W2, CB), rx + dd, ry + dd, -2, -88, 24), linha, col_costura, zc)
        pe.parent = pai
        pe = pesponto(f"{nome}_pesp_bolso_longe{k}", _arco((W2, CB), rx + dd, ry + dd, 182, 268, 24), linha,
                      col_costura, zc)
        pe.parent = pai
    pe = pesponto(f"{nome}_pesp_cos", [(-W2 + 0.004, CB + 0.006), (W2 - 0.004, CB + 0.006)], linha, col_costura,
                  esp * 0.5 + esp * 1.5 + 0.00005)
    pe.parent = pai
    pe = pesponto(f"{nome}_pesp_lado", [(-W2 + 0.007, CB - ry - 0.004), (-W2 + 0.002, -0.36)], linha, col_costura, zc)
    pe.parent = pai
    brag = [(0.03, CB - 0.004), (0.03, -0.17), (0.022, -0.19), (0.004, -0.2)]
    pe = pesponto(f"{nome}_pesp_braguilha", brag, linha, col_costura, zc)
    pe.parent = pai
    for s_ in (-1, 1):
        x0, x1 = (-W2 + 0.04, -0.045) if s_ < 0 else (0.045, W2 - 0.04)
        pe = pesponto(f"{nome}_pesp_barra{s_}", [(x0, -L + 0.045), (x1, -L + 0.045)], linha, col_costura, zc)
        pe.parent = pai
        vz = P.caixa(f"{nome}_vinco{s_}", (s_ * 0.075, -0.66, zc), (0.006, 0.52, 0.0006), vinco, col,
                     rot=(0, 0, -s_ * 1.6))
        vz.parent = pai
    # rebites: o de baixo do bolso de perto (o da martelada), o de cima e os dois do bolso de longe
    rb = rebite(nome + "_rebite", col, cobre, raio=raio_rebite, solto=rebite_solto, brilho_col=sem_tinta,
                escuro=cobre_esc)
    rb.location = (-W2 + 0.0135, CB - ry + 0.004, z_topo + (0.0032 if rebite_solto else 0.0006))
    rb.parent = pai
    outros = []
    for k, (x, y) in enumerate(((-W2 + rx - 0.004, CB - 0.0105), (W2 - rx + 0.004, CB - 0.0105),
                                (W2 - 0.0135, CB - ry + 0.004))):
        r2 = rebite(f"{nome}_rebite{k}", col, cobre, raio=raio_rebite, brilho_col=sem_tinta, escuro=cobre_esc)
        r2.location = (x, y, z_topo + 0.0006)
        r2.parent = pai
        outros.append(r2)
    pai.location = origem
    pai.rotation_euler = (0, 0, math.radians(giro))
    bpy.context.view_layer.update()
    return {"pai": pai, "rebite": rb, "topo": z_topo, "outros": outros,
            "rebite_local": Vector((-W2 + 0.0135, CB - ry + 0.004, 0.0))}


def calca_dobrada(col, origem, giro=0.0, nome="calca_dobrada", estilo="lona", sem_tinta=None):
    """Calça de lona dobrada como na pilha de uma loja: uma perna por cima da outra e dobrada no joelho. Vista de
    cima é uma perna larga (22 cm no cós, 17 no joelho, 42 de comprido) com o cós e os dois botões na ponta de +y, a
    abertura do bolso e o rebite no canto, a costura da lateral e a dobra redonda do joelho na ponta de -y.
    (v9b: o pacote retangular do v9a parecia tábua.) Origem no meio, embaixo."""
    e = ESTILOS[estilo]
    tec = mat_tecido(nome + "_tecido", estilo)
    sombra = _m(nome + "_sombra", "#a8966e", "#cdbb94")
    linha = _m(nome + "_linha", *e["linha"])
    cobre = _m(nome + "_cobre", *e["cobre"])
    cobre_esc = _m(nome + "_cobre_esc", "#4a2214", "#8e4a2a")
    osso = _m(nome + "_botao", "#4a3a2a", "#7a6448")
    col_costura = sem_tinta or col
    Wc, Wj, Lp, H = 0.22, 0.17, 0.42, 0.028
    pai = bpy.data.objects.new(nome, None)
    col.objects.link(pai)
    cont = [(-Wc / 2, Lp / 2), (-Wj / 2, -Lp / 2), (Wj / 2, -Lp / 2), (Wc / 2, Lp / 2)]
    corpo = placa(nome + "_corpo", cont, H, tec, col, chanfro=0.009)
    corpo.parent = pai
    # a dobra do joelho: um meio cilindro deitado na ponta de -y (a borda redonda do pano dobrado)
    dob = P.cilindro(nome + "_dobra", (-Wj / 2 + 0.004, -Lp / 2 + 0.004, H / 2), (Wj / 2 - 0.004, -Lp / 2 + 0.004, H / 2),
                     H / 2, tec, col)
    dob.parent = pai
    cos = placa(nome + "_cos", [(-Wc / 2 + 0.004, Lp / 2 - 0.038), (Wc / 2 - 0.004, Lp / 2 - 0.038),
                                (Wc / 2 - 0.004, Lp / 2 - 0.003), (-Wc / 2 + 0.004, Lp / 2 - 0.003)], 0.003, tec, col,
                chanfro=0.001)
    cos.location.z = H
    cos.parent = pai
    zc = H + 0.00005
    pe = pesponto(nome + "_pesp_cos", [(-Wc / 2 + 0.008, Lp / 2 - 0.033), (Wc / 2 - 0.008, Lp / 2 - 0.033)], linha,
                  col_costura, H + 0.003 + 0.00005)
    pe.parent = pai
    for k, x in enumerate((-0.035, 0.05)):
        bt = P.cilindro(f"{nome}_botao{k}", (x, Lp / 2 - 0.02, H + 0.003), (x, Lp / 2 - 0.02, H + 0.0062), 0.0065, osso,
                        col)
        bt.parent = pai
    # a abertura do bolso (no canto de -x do cós) com o pesponto e os dois rebites
    pe = pesponto(nome + "_pesp_bolso", _arco((-Wc / 2, Lp / 2 - 0.038), 0.075, 0.085, -2, -88, 18), linha,
                  col_costura, zc)
    pe.parent = pai
    arco = _arco((-Wc / 2, Lp / 2 - 0.038), 0.068, 0.078, -2, -88, 18)
    for i, (p_, q_) in enumerate(zip(arco, arco[1:])):
        c = ((p_[0] + q_[0]) / 2, (p_[1] + q_[1]) / 2, zc)
        L = math.hypot(q_[0] - p_[0], q_[1] - p_[1])
        ang = math.degrees(math.atan2(q_[1] - p_[1], q_[0] - p_[0]))
        o = P.caixa(f"{nome}_abertura{i}", c, (L + 0.001, 0.0035, 0.0004), sombra, col, rot=(0, 0, ang))
        o.parent = pai
    for k, (x, y) in enumerate(((-Wc / 2 + 0.072, Lp / 2 - 0.046), (-Wc / 2 + 0.011, Lp / 2 - 0.118))):
        r = rebite(f"{nome}_rebite{k}", col, cobre, raio=0.0058, brilho_col=sem_tinta, escuro=cobre_esc)
        r.location = (x, y, H + 0.0006)
        r.parent = pai
    # a costura da lateral (perto da beira de -x) e a sombra do vinco no meio
    pe = pesponto(nome + "_pesp_lado", [(-Wc / 2 + 0.010, Lp / 2 - 0.13), (-Wj / 2 + 0.010, -Lp / 2 + 0.02)], linha,
                  col_costura, zc)
    pe.parent = pai
    vz = P.caixa(nome + "_vinco", (0.03, -0.03, zc), (0.004, Lp * 0.62, 0.0004), sombra, col, rot=(0, 0, 2.0))
    vz.parent = pai
    pai.location = origem
    pai.rotation_euler = (0, 0, math.radians(giro))
    return {"pai": pai, "altura": H, "comprimento": Lp}


def formulario(col, nome="formulario"):
    """(v9, plano 16) O pedido de patente em branco: papel de 20 x 28 cm com o cabeçalho impresso ("APPLICATION FOR
    LETTERS PATENT"), o selo redondo, as linhas para preencher e a assinatura — sem valor escrito. Origem no meio da
    folha; o texto se lê olhando de +Z com o topo em +Y."""
    papel = _m(nome + "_papel", "#d9c9a2", "#f4ead0")
    tinta = _m(nome + "_tinta", "#1c1a26", "#2a2734")
    cinza = _m(nome + "_linhas", "#8f8673", "#b3a98f")
    W, H, e = 0.20, 0.28, 0.0006
    pai = bpy.data.objects.new(nome, None)
    col.objects.link(pai)
    folha = P.caixa(nome + "_folha", (0, 0, 0), (W, H, e), papel, col)
    folha.parent = pai
    z = e / 2 + 0.0002
    for k, (txt, tam, y, fonte) in enumerate((("APPLICATION FOR", 0.013, 0.105, "Times New Roman Bold.ttf"),
                                              ("LETTERS PATENT", 0.016, 0.085, "Times New Roman Bold.ttf"))):
        t = texto(f"{nome}_titulo{k}", txt, tam, tinta, col, fonte=fonte, alinhar="CENTER")
        t.location = (0, y, z)
        t.parent = pai
    # o selo (dois anéis e a estrela)
    for k, (r0, r1) in enumerate(((0.020, 0.023), (0.012, 0.0135))):
        n = 40
        vs = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), 0.0) for r in (r1, r0)
              for i in range(n)]
        fs = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        anel = malha(f"{nome}_selo{k}", vs, fs, tinta, col)
        anel.location = (0, 0.045, z)
        anel.parent = pai
    est = placa(nome + "_estrela", [(0.009 * math.cos(math.radians(90 + 36 * i)) * (1.0 if i % 2 == 0 else 0.42),
                                     0.009 * math.sin(math.radians(90 + 36 * i)) * (1.0 if i % 2 == 0 else 0.42))
                                    for i in range(10)], 0.0002, tinta, col)
    est.location = (0, 0.045, z - 0.0001)
    est.parent = pai
    # linhas para preencher (curtas e longas) e a da assinatura
    for k, (x0, x1, y) in enumerate(((-0.08, 0.08, 0.012), (-0.08, 0.05, -0.004), (-0.08, 0.08, -0.020),
                                     (-0.08, 0.02, -0.036), (-0.08, 0.08, -0.052), (-0.08, 0.06, -0.068),
                                     (0.01, 0.08, -0.105))):
        o = P.caixa(f"{nome}_linha{k}", ((x0 + x1) / 2, y, z), (x1 - x0, 0.0012, 0.0002), cinza, col)
        o.parent = pai
    for k, y in enumerate((0.012, -0.020, -0.052)):        # rótulos impressos antes das linhas (traços escuros)
        o = P.caixa(f"{nome}_rotulo{k}", (-0.072, y + 0.004, z + 0.0001), (0.016, 0.0024, 0.0002), tinta, col)
        o.parent = pai
    return {"pai": pai, "W": W, "H": H}


def mala(col, nome="mala"):
    """(v9, plano 23) Mala de couro de viagem: caixa de 46 x 15 x 32 cm com os cantos arredondados, duas correias
    com fivela, a alça de couro em cima. Origem no meio da alça (onde a mão segura); a mala pendura para -Z, a
    largura em X."""
    couro = _m(nome + "_couro", "#4a2a1c", "#8a5434")
    escuro = _m(nome + "_correia", "#2a1812", "#5a3424")
    metal = _m(nome + "_fivela", "#8a6a28", "#e0b85a")
    pai = bpy.data.objects.new(nome, None)
    col.objects.link(pai)
    W, D, H = 0.46, 0.15, 0.32
    corpo = placa(nome + "_corpo", [(-W / 2, -D / 2), (W / 2, -D / 2), (W / 2, D / 2), (-W / 2, D / 2)], H, couro, col,
                  chanfro=0.03)
    corpo.location.z = -0.045 - H
    corpo.parent = pai
    for x in (-0.12, 0.12):
        for (cy, sy, cz, sz) in ((-D / 2 - 0.002, 0.006, -0.045 - H / 2, H), (D / 2 + 0.002, 0.006, -0.045 - H / 2, H),
                                 (0.0, D + 0.008, -0.043, 0.006)):
            o = P.caixa(f"{nome}_correia{x:.2f}_{cy:.2f}_{cz:.2f}", (x, cy, cz), (0.035, sy, sz), escuro, col)
            o.parent = pai
        fv = P.caixa(f"{nome}_fivela{x:.2f}", (x, -D / 2 - 0.006, -0.045 - H * 0.72), (0.04, 0.006, 0.03), metal, col)
        fv.parent = pai
    # a alça: arco de couro com as duas presilhas
    for x in (-0.07, 0.07):
        o = P.caixa(f"{nome}_presilha{x:.2f}", (x, 0, -0.04), (0.03, 0.03, 0.012), metal, col)
        o.parent = pai
    pts = [(-0.07 + 0.14 * t, 0.0, -0.035 + 0.04 * math.sin(math.pi * t)) for t in [i / 10 for i in range(11)]]
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        o = P.cilindro(f"{nome}_alca{k}", a, b, 0.009, escuro, col)
        o.parent = pai
    return {"pai": pai}


def fardo(col, origem, giro=0.0, nome="fardo", estilo="lona", tam=(0.62, 0.42, 0.40), texto_frente=True):
    """(v9, plano 27) Fardo de tecido amarrado como sai do armazém: o pano dobrado em bloco de cantos redondos, duas
    cordas em volta e o cartão estampado "LEVI STRAUSS & CO. / SAN FRANCISCO" na frente (-y local)."""
    tec = mat_tecido(nome + "_tec", estilo)
    corda = _m(nome + "_corda", "#6a5232", "#a88a58")
    cartao = _m(nome + "_cartao", "#d8c8a0", "#f6ecd0")
    tinta = _m(nome + "_tinta", "#1c1a26", "#2a2734")
    W, D, H = tam
    pai = bpy.data.objects.new(nome, None)
    col.objects.link(pai)
    corpo = placa(nome + "_corpo", [(-W / 2, -D / 2), (W / 2, -D / 2), (W / 2, D / 2), (-W / 2, D / 2)], H, tec, col,
                  chanfro=0.045)
    corpo.parent = pai
    for x in (-W * 0.27, W * 0.27):
        for (cy, cz, sy, sz) in ((0, H + 0.003, D + 0.012, 0.008), (-D / 2 - 0.004, H / 2, 0.008, H),
                                 (D / 2 + 0.004, H / 2, 0.008, H)):
            o = P.caixa(f"{nome}_corda{x:.2f}_{cy:.2f}_{cz:.2f}", (x, cy, cz), (0.022, sy, sz), corda, col)
            o.parent = pai
    if texto_frente:
        c = P.caixa(nome + "_cartao", (0, -D / 2 - 0.004, H * 0.52), (W * 0.42, 0.003, H * 0.36), cartao, col)
        c.parent = pai
        for k, (txt, tam_t, z) in enumerate((("LEVI STRAUSS & CO.", W * 0.036, H * 0.60), ("SAN FRANCISCO", W * 0.028,
                                                                                           H * 0.44))):
            t = texto(f"{nome}_t{k}", txt, tam_t, tinta, col, fonte="Copperplate.ttc", alinhar="CENTER")
            t.rotation_euler = (math.radians(90), 0, 0)
            t.location = (0, -D / 2 - 0.0062, z)
            t.parent = pai
    pai.location = origem
    pai.rotation_euler = (0, 0, math.radians(giro))
    return {"pai": pai}

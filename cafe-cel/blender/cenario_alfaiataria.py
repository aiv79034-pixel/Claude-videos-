"""Alfaiataria do Jacob Davis em Reno (~1870), no traço da linha: cores chapadas (sombra azulada, luz quente), sol de
fim de tarde entrando pela janela grande da esquerda (em cima da mesa de trabalho) e riscando o chão em faixas.

    import cenario_alfaiataria as CA
    sala, col, cam, M = CA.montar(cena, pct=40)     # M: marcas (posições) e objetos animáveis (porta, sino)

Planta (metros; x para a direita, y para o fundo, z para cima; a frente da loja é y = 0):
  - balcão de x -2,3 a 0,35, y 3,55 a 4,15 (o Jacob fica atrás dele, a freguesa na ponta da direita, fora dele)
  - prateleiras com rolos e peças de tecido na parede do fundo (y 6,6), placa "J. DAVIS · TAILOR" em cima
  - janela grande na parede da esquerda (y 2,2 a 4,8) e a mesa de trabalho embaixo dela: cobertor de cavalo com
    correias rebitadas, caixinha de rebites de cobre e o martelo
  - porta da rua na parede da direita (y 0,9 a 1,9), com o sininho; vitrine na parede da frente, com a rua e a
    loja em frente (a vitrine da calça copiada, plano 15 do roteiro)
Câmera: fica dentro de LIMITES (as paredes não fazem sombra; quem recorta o sol é o anteparo da janela).
"""
import math

import bpy
from mathutils import Matrix, Vector

import kit_blender as K
import plano_policial as P

L0, L1 = -3.7, 3.7          # paredes da esquerda e da direita
F0, F1 = 0.0, 6.6           # frente e fundo
ALTURA = 3.4
LIMITES = ((-3.35, 3.35), (0.35, 6.0), (0.4, 2.9))
SOL = Vector((0.963, 0.128, -0.236))          # sol baixo de fim de tarde, entrando pela janela da esquerda
JANELA = (2.2, 4.8, 0.95, 2.8)                # y0, y1, z0, z1 na parede da esquerda
PORTA = (0.8, 2.0, 2.2)                       # y0, y1, altura (parede da direita): 1,2 m, ela passa no meio
VITRINE = (-2.8, 1.2, 0.75, 2.6)              # x0, x1, z0, z1 na parede da frente

MARCAS = {
    "jacob": (-0.05, 4.70),
    "cliente_fora": (4.15, 1.10),               # do lado de fora; a reta até a marca passa no meio da porta
    "cliente": (1.20, 3.05),                    # na ponta do balcão, fora dele, no sol da janela
    "lona": Vector((-0.22, 3.86, 0.96)),        # a lona dobrada em cima do balcão (o Jacob olha para ela)
    "moedas": Vector((0.12, 3.74, 0.93)),       # onde caem as três moedas (ponta do balcão, do lado dela)
    "porta": Vector((3.65, 1.4, 1.6)),
    "frente_olhar": Vector((0.2, 1.6, 1.62)),   # para onde ele olha no plano 2 (para fora do quadro, à frente)
    "mesa_trabalho": Vector((-3.0, 4.5, 0.95)),
}


def _m(nome, sombra, luz, **kw):
    return P.mat_chapado(nome, sombra, luz, **kw)



def mat_assoalho():
    """Tábuas ao longo do fundo: sombra roxa-marrom, faixa de sol pêssego com o filete vermelho na borda."""
    mat, nt, emi = P._base("assoalho")
    # a faixa vermelha da borda do sol ia de 0,05 a 0,42 e pintava quase toda a mancha de laranja ("adesivo"):
    # agora é um filete (0,03-0,10) e o resto da mancha é a luz pêssego
    # (v8) a sombra um tom mais clara: a saia escura da cliente se misturava com o chão (leitura cega)
    ramp = P._luz_ramp(nt, [(0.0, "#5e4c62"), (0.03, "#d8653f"), (0.10, "#f2b585")])
    linha = P._luz_ramp(nt, [(0.0, "#46374a"), (0.03, "#c05530"), (0.10, "#d9926a")])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 1.0 / 0.19                 # tábua de 19 cm
    nt.links.new(sep.outputs[0], mul.inputs[0])
    fr = nt.nodes.new("ShaderNodeMath")
    fr.operation = "FRACT"
    nt.links.new(mul.outputs[0], fr.inputs[0])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "LESS_THAN"
    gt.inputs[1].default_value = 0.07
    nt.links.new(fr.outputs[0], gt.inputs[0])
    cor = P._mix(nt, ramp.outputs[0], linha.outputs[0], gt.outputs[0])
    if P.PINCEL:
        cor = P.pincel(nt, cor, escala=1.6, forca=1.3)
    nt.links.new(cor, emi.inputs[0])
    return mat


def _sem_sombra(*objs):
    for o in objs:
        o.visible_shadow = False


def _texto(nome, txt, centro, tam, mat, col, rot=(90, 0, 0), alinhar="CENTER"):
    cu = bpy.data.curves.new(nome, "FONT")
    cu.body = txt
    cu.align_x = alinhar
    cu.align_y = "CENTER"
    cu.size = tam
    cu.extrude = 0.006
    o = bpy.data.objects.new(nome, cu)
    o.location = centro
    o.rotation_euler = [math.radians(r) for r in rot]
    o.data.materials.append(mat)
    col.objects.link(o)
    return o


def _cilindro(nome, a, b, r, mat, col, vertices=24):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=(b - a).length, location=(a + b) / 2, vertices=vertices)
    o = bpy.context.active_object
    o.name = nome
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    o.data.materials.append(mat)
    for c in o.users_collection:
        c.objects.unlink(o)
    col.objects.link(o)
    return o


def montar(cena, pct=40):
    col = bpy.data.collections.new("cenario")
    cena.collection.children.link(col)
    paredes = bpy.data.collections.new("paredes_sem_traco")     # as emendas das paredes viravam "fios" de tinta
    cena.collection.children.link(paredes)
    m = {
        "parede": _m("parede", "#2b4a5e", "#4d7489", listra=(1.0 / 0.14, 0.18, "#355a70")),
        "lambri": _m("lambri", "#5a3c30", "#8e6650", linhas=(1.0 / 0.16, 0.05, "#3f2a22")),
        "teto": _m("teto", "#2a3048", "#3a4262"),
        "viga": _m("viga", "#3c2a24", "#5e4232"),
        "madeira": _m("madeira", "#5a3b2c", "#8a5f45"),
        "madeira_clara": _m("madeira_clara", "#7d5440", "#b07c58"),
        "batente": _m("batente", "#6e5038", "#c9a57a"),
        "vidro_luz": _m("vidro_luz", "#f3dcb0", "#f3dcb0"),
        "rua": _m("rua", "#e9c79a", "#f7dcb4"),
        "rua_sombra": _m("rua_sombra", "#b98d6e", "#d8a983"),
        "rua_casa": _m("rua_casa", "#9a6a52", "#c48a66", linhas=(1.0 / 0.2, 0.04, "#7a4e3c")),
        "ceu": _m("ceu", "#f6e3c2", "#f6e3c2"),
        "lona": _m("lona", "#d9c9a6", "#f4e8cc"),
        "latao": _m("latao", "#9a6a28", "#e0ad4c"),
        "cobre": _m("cobre", "#8e4a2c", "#e08e5a"),
        "metal": _m("metal", "#3a4258", "#8892a8"),
        "creme": _m("creme", "#cdbf9f", "#efe2c4"),
        "escuro": _m("escuro", "#1f1a22", "#2c2530"),
        "cobertor": _m("cobertor", "#6e2a28", "#a8423a", linhas=(1.0 / 0.22, 0.12, "#2f4e38")),
        "couro": _m("couro", "#4a2c1e", "#7a4a30"),
        "manequim": _m("manequim", "#8a7a6a", "#c8b49a"),
        "chao": mat_assoalho(),
    }
    tecidos = [("lona_crua", "#d3c19c", "#efe0bf"), ("marrom", "#5e3c28", "#8c5a3c"), ("anil", "#22355e", "#3b5a92"),
               ("cinza", "#5c606c", "#9aa0ac"), ("mostarda", "#9a7428", "#d6a84a"), ("vinho", "#5e2828", "#934040"),
               ("oliva", "#4a5032", "#7a8450")]
    mt = {n: _m("tecido_" + n, s, l) for n, s, l in tecidos}

    # ---- chão, teto, vigas
    P.plano("chao", (0, (F0 + F1) / 2, 0), (L1 - L0 + 0.4, F1 - F0 + 0.4), (0, 0, 0), m["chao"], col)
    teto = P.plano("teto", (0, (F0 + F1) / 2, ALTURA), (L1 - L0 + 0.4, F1 - F0 + 0.4), (180, 0, 0), m["teto"], col)
    vigas = [P.caixa(f"viga{k}", (0, 0.6 + k * 1.35, ALTURA - 0.09), (L1 - L0, 0.16, 0.18), m["viga"], col)
             for k in range(5)]
    _sem_sombra(teto, *vigas)

    # ---- paredes (com os vãos), lambri até 1 m
    def parede_x(nome, x, vaos):
        """Parede no plano x (de F0 a F1), com vãos (y0, y1, z0, z1)."""
        pecas = []
        ys = sorted({F0, F1} | {v[0] for v in vaos} | {v[1] for v in vaos})
        for a, b in zip(ys, ys[1:]):
            vao = next((v for v in vaos if v[0] <= a and b <= v[1]), None)
            if vao is None:
                pecas.append(P.caixa(f"{nome}_{a:.1f}", (x, (a + b) / 2, ALTURA / 2), (0.16, b - a, ALTURA),
                                     m["parede"], col))
            else:
                if vao[2] > 0:
                    pecas.append(P.caixa(f"{nome}_b{a:.1f}", (x, (a + b) / 2, vao[2] / 2), (0.16, b - a, vao[2]),
                                         m["parede"], col))
                pecas.append(P.caixa(f"{nome}_t{a:.1f}", (x, (a + b) / 2, (vao[3] + ALTURA) / 2),
                                     (0.16, b - a, ALTURA - vao[3]), m["parede"], col))
        return pecas

    pe = parede_x("parede_esq", L0, [(JANELA[0], JANELA[1], JANELA[2], JANELA[3])])
    pd = parede_x("parede_dir", L1, [(PORTA[0], PORTA[1], 0.0, PORTA[2])])
    # fundo e frente (no plano y)
    pf = [P.caixa("parede_fundo", (0, F1, ALTURA / 2), (L1 - L0, 0.16, ALTURA), m["parede"], col)]
    x0, x1, z0, z1 = VITRINE
    pfr = [P.caixa("frente_esq", ((L0 + x0) / 2, F0, ALTURA / 2), (x0 - L0, 0.16, ALTURA), m["parede"], col),
           P.caixa("frente_dir", ((x1 + L1) / 2, F0, ALTURA / 2), (L1 - x1, 0.16, ALTURA), m["parede"], col),
           P.caixa("frente_baixo", ((x0 + x1) / 2, F0, z0 / 2), (x1 - x0, 0.16, z0), m["parede"], col),
           P.caixa("frente_cima", ((x0 + x1) / 2, F0, (z1 + ALTURA) / 2), (x1 - x0, 0.16, ALTURA - z1), m["parede"], col)]
    _sem_sombra(*pe, *pd, *pf, *pfr)
    for o in (*pe, *pd, *pf, *pfr):
        col.objects.unlink(o)
        paredes.objects.link(o)
    lam = [P.caixa("lambri_fundo", (0, F1 - 0.09, 0.5), (L1 - L0, 0.03, 1.0), m["lambri"], col),
           P.caixa("lambri_esq_a", (L0 + 0.09, (F0 + JANELA[0]) / 2, 0.5), (0.03, JANELA[0] - F0, 1.0), m["lambri"], col),
           P.caixa("lambri_esq_b", (L0 + 0.09, (JANELA[0] + F1) / 2, 0.5), (0.03, F1 - JANELA[0], 1.0), m["lambri"], col),
           P.caixa("lambri_dir", (L1 - 0.09, (PORTA[1] + F1) / 2, 0.5), (0.03, F1 - PORTA[1], 1.0), m["lambri"], col)]
    _sem_sombra(*lam)
    for o in lam:
        col.objects.unlink(o)
        paredes.objects.link(o)

    # ---- janela da esquerda: caixilho, travessas e o vidro claro (lá fora é dia)
    y0, y1, jz0, jz1 = JANELA
    jan = [P.caixa("janela_vidro", (L0 - 0.05, (y0 + y1) / 2, (jz0 + jz1) / 2), (0.02, y1 - y0, jz1 - jz0), m["vidro_luz"], col)]
    for k in range(4):
        y = y0 + k * (y1 - y0) / 3
        jan.append(P.caixa(f"janela_m{k}", (L0 + 0.02, y, (jz0 + jz1) / 2), (0.08, 0.07, jz1 - jz0), m["batente"], col))
    for z in (jz0, (jz0 + jz1) / 2, jz1):
        jan.append(P.caixa(f"janela_t{z:.2f}", (L0 + 0.02, (y0 + y1) / 2, z), (0.08, y1 - y0 + 0.07, 0.07), m["batente"], col))
    jan.append(P.caixa("janela_peitoril", (L0 + 0.12, (y0 + y1) / 2, jz0 - 0.03), (0.2, y1 - y0 + 0.2, 0.05), m["batente"], col))
    _sem_sombra(*jan)
    P.janelas_de_sol(cena, SOL, x_parede=L0 + 0.12, y_ini=-1.0, comp=9.0,
                     vidracas=[(y0 + 0.04, y0 + (y1 - y0) / 3 - 0.04, jz0 + 0.04, (jz0 + jz1) / 2 - 0.04),
                               (y0 + (y1 - y0) / 3 + 0.04, y0 + 2 * (y1 - y0) / 3 - 0.04, jz0 + 0.04, (jz0 + jz1) / 2 - 0.04),
                               (y0 + 2 * (y1 - y0) / 3 + 0.04, y1 - 0.04, jz0 + 0.04, (jz0 + jz1) / 2 - 0.04),
                               (y0 + 0.04, y0 + (y1 - y0) / 3 - 0.04, (jz0 + jz1) / 2 + 0.04, jz1 - 0.04),
                               (y0 + (y1 - y0) / 3 + 0.04, y0 + 2 * (y1 - y0) / 3 - 0.04, (jz0 + jz1) / 2 + 0.04, jz1 - 0.04),
                               (y0 + 2 * (y1 - y0) / 3 + 0.04, y1 - 0.04, (jz0 + jz1) / 2 + 0.04, jz1 - 0.04)])

    # ---- porta da rua (direita): batente, folha com vidro (dobradiça no fundo, abre para dentro), sininho, rua
    py0, py1, ph = PORTA
    bat = [P.caixa("porta_bat_a", (L1 - 0.02, py0 - 0.04, ph / 2), (0.14, 0.08, ph), m["batente"], col),
           P.caixa("porta_bat_b", (L1 - 0.02, py1 + 0.04, ph / 2), (0.14, 0.08, ph), m["batente"], col),
           P.caixa("porta_bat_t", (L1 - 0.02, (py0 + py1) / 2, ph + 0.04), (0.14, py1 - py0 + 0.16, 0.08), m["batente"], col)]
    _sem_sombra(*bat)
    # dobradiça do lado da frente (y0): aberta, a folha fica encostada na frente da porta, fora do caminho dela
    folha = P.caixa("porta_folha", (0, 0, 0), (0.05, py1 - py0 - 0.02, ph - 0.02), m["madeira"], col)
    folha.data.transform(Matrix.Translation((0, (py1 - py0) / 2, (ph - 0.02) / 2)))
    folha.location = (L1 - 0.06, py0, 0.0)
    vid = P.caixa("porta_vidro", (-0.03, (py1 - py0) / 2, ph * 0.68), (0.012, (py1 - py0) * 0.62, ph * 0.38), m["vidro_luz"], col)
    vid.parent = folha
    mac = P.cilindro("porta_macaneta", (-0.04, (py1 - py0) - 0.1, 1.0), (-0.1, (py1 - py0) - 0.1, 1.0), 0.02, m["latao"], col)
    mac.parent = folha
    _sem_sombra(folha, vid, mac)
    braco = P.caixa("sino_braco", (L1 - 0.12, (py0 + py1) / 2 - 0.15, ph + 0.18), (0.22, 0.02, 0.02), m["metal"], col)
    bpy.ops.mesh.primitive_cone_add(radius1=0.045, radius2=0.012, depth=0.07, vertices=12)
    sino = bpy.context.active_object
    sino.name = "sino"
    sino.data.transform(Matrix.Translation((0, 0, -0.06)))
    sino.location = (L1 - 0.22, (py0 + py1) / 2 - 0.15, ph + 0.17)
    sino.data.materials.append(m["latao"])
    for c in sino.users_collection:
        c.objects.unlink(sino)
    col.objects.link(sino)
    _sem_sombra(braco, sino)
    # lá fora: calçada de tábuas, a rua clara e as casas em frente
    # (a fachada a 3 m, alta e sem céu, fazia a porta parecer dar num armário)
    # largos: a câmera que olha a porta de lado (r13) via o preto do mundo além da fachada estreita
    P.plano("calcada", (L1 + 1.6, (F0 + F1) / 2, 0.0), (3.2, F1 - F0 + 40), (0, 0, 0), m["rua"], col)
    P.plano("rua_terra", (L1 + 5.0, (F0 + F1) / 2, -0.01), (4.0, F1 - F0 + 50), (0, 0, 0), m["rua_sombra"], col)
    fach = P.plano("rua_fundo", (L1 + 7.0, (F0 + F1) / 2, 1.2), (F1 - F0 + 40, 2.4), (90, 0, 90), m["rua_casa"], col)
    ceu = P.plano("rua_ceu_porta", (L1 + 9.0, (F0 + F1) / 2, 4.0), (F1 - F0 + 50, 8.0), (90, 0, 90), m["ceu"], col)
    _sem_sombra(fach, ceu)
    luz = P.plano("luz_da_porta", (L1 - 0.7, (py0 + py1) / 2 + 0.1, 0.004), (1.4, py1 - py0 - 0.1), (0, 0, 0),
                  _m("luz_porta", "#b8826c", "#d99a76"), col)
    luz.visible_shadow = False

    # ---- vitrine da frente e a rua com a loja em frente (a calça copiada na vitrine dela, plano 15)
    vit = [P.caixa("vitrine_vidro", ((x0 + x1) / 2, F0 - 0.05, (z0 + z1) / 2), (x1 - x0, 0.02, z1 - z0), m["vidro_luz"], col)]
    for xx in (x0, (x0 + x1) / 2, x1):
        vit.append(P.caixa(f"vitrine_m{xx:.1f}", (xx, F0 + 0.02, (z0 + z1) / 2), (0.08, 0.08, z1 - z0), m["batente"], col))
    for zz in (z0, z1):
        vit.append(P.caixa(f"vitrine_t{zz:.2f}", ((x0 + x1) / 2, F0 + 0.02, zz), (x1 - x0 + 0.08, 0.08, 0.08), m["batente"], col))
    _sem_sombra(*vit)
    for o in vit:
        if o.name == "vitrine_vidro":
            o.hide_render = True                  # vidro sem cor: a rua aparece pela vitrine
    P.plano("rua_chao", (0, -3.0, 0.0), (14, 6), (0, 0, 0), m["rua"], col)
    P.plano("rua_ceu", (0, -7.0, 3.0), (16, 6), (90, 0, 0), m["ceu"], col)
    casa = P.caixa("casa_em_frente", (-0.6, -5.2, 1.7), (6.0, 0.3, 3.4), m["rua_casa"], col)
    P.caixa("casa_em_frente_vitrine", (-0.6, -5.03, 1.45), (2.4, 0.04, 1.5), m["escuro"], col)
    P.caixa("casa_em_frente_placa", (-0.6, -5.02, 2.75), (2.6, 0.04, 0.4), m["creme"], col)
    _texto("casa_em_frente_letreiro", "TAILOR & CLOTHIER", (-0.6, -4.99, 2.75), 0.22, m["escuro"], col,
           rot=(90, 0, 180))                      # virada para a loja do Jacob
    calca_cop = P.caixa("calca_copiada", (-0.6, -4.99, 1.3), (0.42, 0.03, 0.9), m["lona"], col)
    _sem_sombra(casa, calca_cop)

    # ---- balcão (o Jacob atrás; a ponta da direita fica livre para a freguesa)
    P.caixa("balcao_corpo", (-0.975, 3.85, 0.44), (2.65, 0.6, 0.88), m["madeira"], col)
    P.caixa("balcao_tampo", (-0.975, 3.85, 0.905), (2.75, 0.7, 0.05), m["madeira_clara"], col)
    for k in range(5):
        P.caixa(f"balcao_painel{k}", (-2.05 + k * 0.53, 3.54, 0.46), (0.42, 0.02, 0.62), m["madeira_clara"], col)
    # em cima do balcão: a lona dobrada, a tesoura
    for k in range(3):                            # dobras com a borda arredondada (lisa, parecia caixa)
        lo = P.caixa(f"lona{k}", (-0.22 + 0.01 * k, 3.86, 0.945 + k * 0.034), (0.44, 0.32, 0.032), m["lona"], col,
                     rot=(0, 0, 4 - 3 * k))
        bv = lo.modifiers.new("dobra", "BEVEL")
        bv.width = 0.012
        bv.segments = 4
        lo.scale = (1.0, 1.0 + 0.04 * (k % 2), 1.0)
    P.caixa("tesoura_a", (-0.75, 3.8, 0.937), (0.22, 0.02, 0.012), m["metal"], col, rot=(0, 0, 18))
    P.caixa("tesoura_b", (-0.75, 3.8, 0.94), (0.22, 0.02, 0.012), m["metal"], col, rot=(0, 0, -10))

    # ---- prateleiras do fundo com rolos e peças de tecido; a placa em cima
    px0, px1 = -3.45, 2.9
    for xx in (px0, -1.3, 0.85, px1):
        P.caixa(f"estante_lado{xx:.1f}", (xx, F1 - 0.3, 1.35), (0.06, 0.42, 2.7), m["madeira"], col)
    for k, zz in enumerate((0.3, 0.95, 1.6, 2.25)):
        P.caixa(f"estante_tabua{k}", ((px0 + px1) / 2, F1 - 0.3, zz), (px1 - px0, 0.44, 0.04), m["madeira"], col)
    nomes = list(mt)
    i = 0
    for k, zz in enumerate((0.3, 0.95, 1.6, 2.25)):
        x = px0 + 0.14
        while x < px1 - 0.2:
            tec = mt[nomes[(i * 3 + k) % len(nomes)]]
            if k >= 2:                                    # em cima: rolos com a ponta para fora
                r = 0.1 + 0.025 * ((i * 7) % 3)
                _cilindro(f"rolo{k}_{i}", (x + r, F1 - 0.5, zz + 0.02 + r), (x + r, F1 - 0.1, zz + 0.02 + r), r, tec, col)
                x += 2 * r + 0.035
            else:                                         # embaixo: peças dobradas empilhadas
                w = 0.36
                for e in range(3 + (i % 2)):
                    P.caixa(f"peca{k}_{i}_{e}", (x + w / 2, F1 - 0.3, zz + 0.04 + 0.06 * e + 0.03), (w, 0.36, 0.055),
                            tec, col)
                x += w + 0.05
            if (x > -1.38 and x < -1.2) or (x > 0.77 and x < 0.93):
                x += 0.12
            i += 1
    P.caixa("placa", (-0.3, F1 - 0.12, 2.92), (2.6, 0.05, 0.42), m["escuro"], col)
    _texto("placa_letreiro", "J. DAVIS  ·  TAILOR", (-0.3, F1 - 0.15, 2.92), 0.24, m["creme"], col)

    # ---- mesa de trabalho embaixo da janela: cobertor de cavalo com correias rebitadas, rebites e martelo
    P.caixa("mesa_tampo", (-3.05, 4.6, 0.84), (0.95, 1.7, 0.05), m["madeira_clara"], col)
    for dx in (-0.4, 0.4):
        for dy in (-0.75, 0.75):
            P.caixa(f"mesa_perna{dx}{dy}", (-3.05 + dx, 4.6 + dy, 0.41), (0.06, 0.06, 0.82), m["madeira"], col)
    P.caixa("cobertor", (-3.05, 4.75, 0.89), (0.78, 1.05, 0.05), m["cobertor"], col, rot=(0, 0, 3))
    for k, yy in enumerate((4.45, 5.0)):
        P.caixa(f"correia{k}", (-2.85, yy, 0.92), (0.5, 0.06, 0.012), m["couro"], col)
        for dx in (-0.12, 0.08, 0.2):
            P.cilindro(f"rebite_correia{k}{dx}", (-2.85 + dx, yy, 0.925), (-2.85 + dx, yy, 0.934), 0.009, m["cobre"], col)
    P.caixa("caixinha", (-2.85, 3.98, 0.885), (0.15, 0.11, 0.045), m["madeira"], col)
    for k in range(6):
        P.cilindro(f"rebite_solto{k}", (-2.9 + 0.022 * k, 3.97 + 0.01 * (k % 2), 0.905), (-2.9 + 0.022 * k, 3.97 + 0.01 * (k % 2), 0.913), 0.008, m["cobre"], col)
    P.cilindro("martelo_cabo", (-3.2, 4.0, 0.875), (-3.2, 4.3, 0.875), 0.012, m["madeira_clara"], col)
    P.caixa("martelo_cabeca", (-3.2, 4.31, 0.88), (0.1, 0.035, 0.035), m["metal"], col)

    # ---- relógio na parede da esquerda, manequim de alfaiate na frente, lampião
    rel = _cilindro("relogio", (L0 + 0.1, 5.75, 2.25), (L0 + 0.14, 5.75, 2.25), 0.17, m["creme"], col, 32)
    _cilindro("relogio_aro", (L0 + 0.09, 5.75, 2.25), (L0 + 0.12, 5.75, 2.25), 0.19, m["madeira"], col, 32)
    P.caixa("relogio_ponteiro_h", (L0 + 0.15, 5.75, 2.25 - 0.04), (0.005, 0.016, 0.09), m["escuro"], col, rot=(-120, 0, 0))
    P.caixa("relogio_ponteiro_m", (L0 + 0.15, 5.75, 2.25 + 0.05), (0.005, 0.012, 0.13), m["escuro"], col)
    _sem_sombra(rel)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=16, ring_count=10)
    tronco = bpy.context.active_object
    tronco.name = "manequim_tronco"
    tronco.scale = (0.2, 0.13, 0.32)
    tronco.location = (-2.6, 1.7, 1.25)
    bpy.ops.object.transform_apply(scale=True)
    tronco.data.materials.append(m["manequim"])
    for c in tronco.users_collection:
        c.objects.unlink(tronco)
    col.objects.link(tronco)
    P.cilindro("manequim_haste", (-2.6, 1.7, 0.05), (-2.6, 1.7, 0.95), 0.018, m["madeira"], col)
    P.cilindro("manequim_pe", (-2.6, 1.7, 0.0), (-2.6, 1.7, 0.04), 0.2, m["madeira"], col)
    P.cilindro("lampiao_haste", (-0.9, 3.3, ALTURA), (-0.9, 3.3, 2.55), 0.008, m["metal"], col)
    P.cilindro("lampiao", (-0.9, 3.3, 2.55), (-0.9, 3.3, 2.32), 0.07, m["vidro_luz"], col)

    # ---- sol, mundo, câmera, render
    sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
    sol.data.energy = 4.0
    sol.data.angle = math.radians(2.5)
    sol.rotation_euler = SOL.to_track_quat("-Z", "Y").to_euler()
    cena.collection.objects.link(sol)
    mundo = bpy.data.worlds.new("mundo")
    mundo.use_nodes = True
    mundo.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
    cena.world = mundo
    pers = bpy.data.collections.new("personagens")
    cena.collection.children.link(pers)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cena.collection.objects.link(cam)
    cena.camera = cam
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 36
    cam.data.clip_start = 0.03
    r = cena.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, pct
    cena.view_settings.view_transform = "Standard"
    cena.eevee.taa_render_samples = 16
    r.image_settings.file_format = "PNG"
    r.use_freestyle = True
    return col, pers, cam, {"marcas": MARCAS, "porta": folha, "sino": sino}


def animar_porta(folha, abre, fecha=None, graus=80):
    """A folha gira para dentro da loja (encosta do lado da frente) em 10 quadros; volta em 12 se `fecha`."""
    folha.rotation_mode = "XYZ"
    for q, a in ((abre - 1, 0), (abre + 10, graus)) + (((fecha, graus), (fecha + 12, 0)) if fecha else ()):
        folha.rotation_euler = (0, 0, math.radians(a))
        folha.keyframe_insert("rotation_euler", frame=q)


def animar_sino(sino, q0, dur=24, amp=24):
    """O sininho balança e para (mola amortecida)."""
    sino.rotation_mode = "XYZ"
    for k in range(dur + 1):
        a = amp * math.exp(-k / (dur / 3.5)) * math.sin(k * 0.9)
        sino.rotation_euler = (math.radians(a), 0, 0)
        sino.keyframe_insert("rotation_euler", frame=q0 + k)

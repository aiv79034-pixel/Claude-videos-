"""Cenário de "O vidro que não estilhaça" (Opus): o laboratório de Bénédictus em Paris, 1903.

Feito com os ajudantes do projeto (cenario_testes: `_base`, `_m3`, `_tabuas`, `_emissao`, `_telhado`, `_subdividir`;
plano_policial: `caixa`, `plano`; objetos_levi: `_cil`), na paleta da régua da referência: ambiente em azuis-jeans,
UMA luz motivada (o sol baixo entrando pela janela da esquerda em manchas pêssego de borda dura), pouco marrom.

    import opus_cenario as OC
    col, pers, cam, info = OC.laboratorio_paris(cena, pct, hora="tarde")     # ou hora="dourada" (a cena do teste)

Planta (metros): x para a direita, y para o fundo, z para cima; chão em z = 0. A parede do fundo (y = 3,0) tem as
prateleiras de vidraria à esquerda, uma janela no meio (os telhados de Paris) e o quadro-negro à direita. A janela
grande da esquerda (x = -2,5) é a luz. A bancada é uma ilha no meio (tampo a 0,92 m, de x -1,05 a 0,95 e y 1,08 a
1,82): os personagens ficam ATRÁS dela (y ~2,1, de frente para -Y = rumo 0) e todas as câmeras ficam do lado da sala
(-Y), do mesmo lado da linha entre os dois. O frasco cai pela ponta direita da bancada, no chão livre (x ~1,1).
"""
import math

import bpy
from mathutils import Vector

import cenario_testes as CT
import objetos_levi as OL
import plano_policial as P

_m = CT._m

ALT = 3.1
ESQ, DIR, FUNDO, FRENTE = -2.5, 2.7, 3.0, -2.2
JAN_ESQ = (-0.7, 1.7, 0.70, 2.70)            # y0, y1, z0, z1 da janela grande da parede da esquerda
JAN_FUNDO = (-0.25, 0.90, 0.95, 2.80)        # x0, x1, z0, z1 da janela do fundo (juiz v2: maior, menos parede lisa)
BANCADA = {"x": (-1.05, 0.95), "y": (1.08, 1.82), "z": 0.92}
SOL = {"tarde": (0.85, 0.30, -0.28),         # sol baixo da tarde (~17°): entra pela janela e acende o rosto de quem
       "dourada": (0.88, 0.32, -0.20)}       # fica atrás da bancada; a hora dourada é mais baixa (~12°) e mais laranja
LUZ = {"tarde": "#f2b688", "dourada": "#f4a46c"}
CEU = {"tarde": "#f6dcc0", "dourada": "#f8c890"}
LIMITES = ((-2.3, 2.5), (-2.0, 2.8), (0.05, 2.9))


def _mundo_ceu(cena, cor):
    import kit_blender as K
    nt = cena.world.node_tree
    bg = nt.nodes["Background"]
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (0, 0, 0, 1)
    mix.inputs[7].default_value = K.lin(cor)
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(mix.outputs[2], bg.inputs[0])


def laboratorio_paris(cena, pct=40, hora="tarde"):
    col, paredes, textos, efeitos, pers, cam, sol = CT._base(cena, pct, SOL[hora], energia=4.0)
    luz = LUZ[hora]
    m = {
        "parede": CT._m3("op_parede", "#34497a", "#f0b48a" if hora == "tarde" else "#f2a878"),
        "lambri": CT._m3("op_lambri", "#26365c", "#d99a72"),
        "rodape": _m("op_rodape", "#1a2644", "#b88262"),
        "chao": CT._tabuas("op_chao", "#33456c", luz, larg=0.14, esp=0.045),
        "teto": _m("op_teto", "#34446c", "#44567f", linhas=(1.0 / 0.7, 0.02, "#1e2a48"), pontos=(50, 0.17, "#25335a")),
        "bancada": CT._m3("op_bancada", "#2f4170", "#d8a07a"),
        "tampo": CT._m3("op_tampo", "#4a5c84", luz),
        "gaveta": _m("op_gaveta", "#26385f", "#c08c6c"),
        "puxador": _m("op_puxador", "#121a2e", "#3a4462"),
        "madeira": _m("op_madeira", "#3a3f5c", "#c8946e"),        # madeira cinza-azulada (pouco marrom)
        "ferro": _m("op_ferro", "#1c2438", "#4a5674"),
        "livro_a": _m("op_livro_a", "#5a2e36", "#b8605a"),
        "livro_b": _m("op_livro_b", "#24406a", "#6a8cc0"),
        "livro_c": _m("op_livro_c", "#4a5a3a", "#9aae7a"),
        "quadro": CT._m3("op_quadro", "#3f5a45", "#8fa66a"),     # (juiz v1) verde-oliva, V >= 0,35 (E48)
        "giz": _m("op_giz", "#c8d0cc", "#eef2ee"),
        "mostrador": _m("op_mostrador", "#d8d0bc", "#f6f0e2"),
        "telhado": _m("op_telhado", "#55627e", "#9aa6c4"),
        "fachada": _m("op_fachada", "#8a90a8", "#e8cdb0"),
    }
    m["ceu"] = CT._emissao("op_ceu", CEU[hora])
    m["lampada"] = CT._emissao("op_lampada", "#fff2d6", 1.0)
    # ---- chão, teto e paredes (as paredes ficam sem traço nas emendas: coleção paredes_sem_traco)
    P.plano("chao", (0.1, 0.4, 0), (ESQ * -1 + DIR + 0.4, FUNDO - FRENTE + 0.4), (0, 0, 0), m["chao"], col)
    teto = P.plano("teto", (0.1, 0.4, ALT), (DIR - ESQ + 0.4, FUNDO - FRENTE + 0.4), (180, 0, 0), m["teto"], col)
    # (prévia 1) o teto faz sombra: sem ele, o sol baixo passava por cima das paredes e acendia a parede do fundo
    # inteira acima de 2,6 m (a mancha pêssego deve vir só pela janela)
    teto.visible_shadow = True
    jx0, jx1, jz0, jz1 = JAN_FUNDO
    pf = [P.caixa("parede_fundo_a", ((ESQ + jx0) / 2, FUNDO, ALT / 2), (jx0 - ESQ, 0.16, ALT), m["parede"], col),
          P.caixa("parede_fundo_b", ((jx1 + DIR) / 2, FUNDO, ALT / 2), (DIR - jx1, 0.16, ALT), m["parede"], col),
          P.caixa("parede_fundo_c", ((jx0 + jx1) / 2, FUNDO, jz0 / 2), (jx1 - jx0, 0.16, jz0), m["parede"], col),
          P.caixa("parede_fundo_d", ((jx0 + jx1) / 2, FUNDO, (jz1 + ALT) / 2), (jx1 - jx0, 0.16, ALT - jz1),
                  m["parede"], col),
          P.caixa("parede_dir", (DIR, 0.4, ALT / 2), (0.16, FUNDO - FRENTE, ALT), m["parede"], col),
          P.caixa("parede_frente", (0.1, FRENTE, ALT / 2), (DIR - ESQ, 0.16, ALT), m["parede"], col)]
    y0, y1, z0, z1 = JAN_ESQ
    pe = [P.caixa("parede_esq_a", (ESQ, (FRENTE + y0) / 2, ALT / 2), (0.16, y0 - FRENTE, ALT), m["parede"], col),
          P.caixa("parede_esq_b", (ESQ, (y1 + FUNDO) / 2, ALT / 2), (0.16, FUNDO - y1, ALT), m["parede"], col),
          P.caixa("parede_esq_baixo", (ESQ, (y0 + y1) / 2, z0 / 2), (0.16, y1 - y0, z0), m["parede"], col),
          P.caixa("parede_esq_cima", (ESQ, (y0 + y1) / 2, (z1 + ALT) / 2), (0.16, y1 - y0, ALT - z1), m["parede"],
                  col)]
    CT._para_paredes(pf + pe, col, paredes)
    # lambri baixo (madeira pintada) nas paredes do fundo e da direita: quebra a parede lisa como na referência
    for nome_, (cx, cy, sx, sy, fx, fy) in {
            "lambri_fundo_a": ((ESQ + jx0) / 2, FUNDO - 0.09, jx0 - ESQ, 0.02, 0.0, -0.015),
            "lambri_fundo_b": ((jx1 + DIR) / 2, FUNDO - 0.09, DIR - jx1, 0.02, 0.0, -0.015),
            "lambri_dir": (DIR - 0.09, 0.4, 0.02, FUNDO - FRENTE, -0.015, 0.0)}.items():
        P.caixa(nome_, (cx, cy, 0.45), (sx, sy, 0.9), m["lambri"], col)
        P.caixa(nome_ + "_friso", (cx + fx, cy + fy, 0.91), (max(sx, 0.03), max(sy, 0.03), 0.03), m["rodape"], col)
    # ---- a janela grande da esquerda: caixilho de ferro (6 vidros), céu claro e os telhados de Paris lá fora
    # (juiz v1) caixilho mais grosso: a cruz recorta a mancha de luz no chão e na parede
    for k in range(3):
        y = y0 + k * (y1 - y0) / 2
        P.caixa(f"jan_esq_m{k}", (ESQ + 0.02, y, (z0 + z1) / 2), (0.12, 0.10, z1 - z0), m["ferro"], col)
    for z in (z0, z0 + (z1 - z0) / 3, z0 + 2 * (z1 - z0) / 3, z1):
        P.caixa(f"jan_esq_t{z:.2f}", (ESQ + 0.02, (y0 + y1) / 2, z), (0.12, y1 - y0 + 0.05, 0.10), m["ferro"], col)
    P.caixa("jan_esq_peitoril", (ESQ + 0.10, (y0 + y1) / 2, z0 - 0.02), (0.24, y1 - y0 + 0.2, 0.04), m["madeira"], col)
    ceu = P.plano("ceu_esq", (ESQ - 4.0, 0.5, 5.0), (34, 20), (90, 0, 90), m["ceu"], col)
    ceu.visible_shadow = False
    for k, (yy, alt_, larg) in enumerate(((-0.6, 0.9, 1.6), (0.9, 1.4, 1.2), (2.2, 0.7, 1.8))):
        CT._telhado(f"telhado_esq{k}", (ESQ - 2.6, yy, 0.3 + alt_), 1.0, larg, 0.6, m["telhado"], col)
        P.caixa(f"fachada_esq{k}", (ESQ - 2.6, yy, (0.3 + alt_) / 2), (0.9, larg, 0.3 + alt_), m["fachada"], col)
    # ---- a janela do fundo (vista atrás dos dois no perfil do T13): caixilho, céu e telhados
    for k in range(3):
        x = jx0 + k * (jx1 - jx0) / 2
        P.caixa(f"jan_fundo_m{k}", (x, FUNDO - 0.02, (jz0 + jz1) / 2), (0.05, 0.07, jz1 - jz0), m["ferro"], col)
    for z in (jz0, (jz0 + jz1) / 2, jz1):
        P.caixa(f"jan_fundo_t{z:.2f}", ((jx0 + jx1) / 2, FUNDO - 0.02, z), (jx1 - jx0 + 0.05, 0.07, 0.05), m["ferro"],
                col)
    P.caixa("jan_fundo_peitoril", ((jx0 + jx1) / 2, FUNDO - 0.10, jz0 - 0.02), (jx1 - jx0 + 0.2, 0.22, 0.04),
            m["madeira"], col)
    ceu2 = P.plano("ceu_fundo", (0.3, FUNDO + 5.0, 5.0), (34, 20), (90, 0, 0), m["ceu"], col)
    ceu2.visible_shadow = False
    # (juiz v2) os telhados mais longe (a 7 m) e maiores, com janelinhas e duas copas de outono
    janelinha = _m("op_janelinha", "#3c4a6c", "#f6dcb4")
    for k, (xx, alt_, larg) in enumerate(((-1.6, 1.8, 2.4), (0.6, 2.8, 2.0), (2.6, 1.5, 2.4))):
        y_ = FUNDO + 7.0
        CT._telhado(f"telhado_fundo{k}", (xx, y_, 0.6 + alt_), larg, 1.6, 1.1, m["telhado"], col)
        P.caixa(f"fachada_fundo{k}", (xx, y_, (0.6 + alt_) / 2), (larg, 1.5, 0.6 + alt_), m["fachada"], col)
        for c in range(2):                                     # chaminés de Paris
            P.caixa(f"chamine_fundo{k}{c}", (xx - 0.55 + 1.1 * c, y_ + 0.1, 0.6 + alt_ + 0.7),
                    (0.18, 0.18, 0.55), m["telhado"], col)
        for jx in range(3):
            for jz in range(2):
                P.caixa(f"janelinha_fundo{k}{jx}{jz}", (xx - larg * 0.3 + larg * 0.3 * jx, y_ - 0.76,
                                                        0.9 + jz * 0.8), (0.22, 0.02, 0.34), janelinha, col)
    # (as copas de outono pela janela liam como bolas laranja: fora)
    # ---- prateleiras de vidraria à esquerda do fundo
    PX0, PX1 = -2.15, -0.35
    for k, z in enumerate((1.25, 1.70, 2.15)):
        P.caixa(f"prateleira{k}", ((PX0 + PX1) / 2, FUNDO - 0.20, z), (PX1 - PX0, 0.28, 0.035), m["madeira"], col)
    for x in (PX0 + 0.02, PX1 - 0.02):
        P.caixa(f"prateleira_lado{x:.2f}", (x, FUNDO - 0.20, 1.55), (0.035, 0.28, 1.25), m["madeira"], col)
    P.caixa("armario_baixo", ((PX0 + PX1) / 2, FUNDO - 0.25, 0.42), (PX1 - PX0, 0.40, 0.84), m["bancada"], col)
    P.caixa("armario_baixo_tampo", ((PX0 + PX1) / 2, FUNDO - 0.25, 0.855), (PX1 - PX0 + 0.04, 0.44, 0.03), m["tampo"],
            col)
    for k in range(3):
        P.caixa(f"armario_porta{k}", (PX0 + 0.3 + 0.6 * k, FUNDO - 0.452, 0.42), (0.52, 0.01, 0.70), m["gaveta"], col)
    # livros em pé na prateleira de cima
    cores = ("livro_a", "livro_b", "livro_c", "livro_b", "livro_a")
    for k in range(9):
        h = 0.22 + 0.04 * ((k * 7) % 3)
        P.caixa(f"livro{k}", (PX0 + 0.12 + 0.055 * k, FUNDO - 0.22, 2.17 + h / 2), (0.045, 0.20, h),
                m[cores[k % 5]], col)
    # ---- quadro-negro à direita do fundo (contas em giz, sem letra legível) e o relógio
    QX = 1.75
    P.caixa("quadro_negro", (QX, FUNDO - 0.10, 1.55), (1.5, 0.03, 0.95), m["quadro"], col)
    P.caixa("quadro_moldura", (QX, FUNDO - 0.09, 1.55), (1.58, 0.02, 1.03), m["madeira"], col)
    for k in range(5):
        P.caixa(f"giz_conta{k}", (QX - 0.45 + 0.04 * (k % 2), FUNDO - 0.115, 1.88 - 0.13 * k),
                (0.42 - 0.06 * (k % 3), 0.004, 0.012), m["giz"], col)
    for k in range(3):
        P.caixa(f"giz_contb{k}", (QX + 0.30, FUNDO - 0.115, 1.80 - 0.15 * k), (0.36 - 0.05 * k, 0.004, 0.012),
                m["giz"], col)
    OL._cil("giz_balao", (QX + 0.30, FUNDO - 0.117, 1.25), (QX + 0.30, FUNDO - 0.113, 1.25), 0.07, m["giz"], col, 24)
    OL._cil("giz_balao_furo", (QX + 0.30, FUNDO - 0.119, 1.25), (QX + 0.30, FUNDO - 0.111, 1.25), 0.058,
            m["quadro"], col, 24)
    OL._cil("relogio", (QX, FUNDO - 0.11, 2.42), (QX, FUNDO - 0.08, 2.42), 0.15, m["mostrador"], col, 32)
    OL._cil("relogio_aro", (QX, FUNDO - 0.115, 2.42), (QX, FUNDO - 0.10, 2.42), 0.165, m["madeira"], col, 32)
    for k, ang in enumerate((60, 180)):
        a = math.radians(ang)
        P.caixa(f"relogio_ponteiro{k}", (QX + 0.05 * math.sin(a), FUNDO - 0.122, 2.42 + 0.05 * math.cos(a)),
                (0.008, 0.004, 0.10 - 0.03 * k), m["ferro"], col, rot=(0, -ang, 0))
    # ---- a bancada (ilha): tampo, corpo com gavetas na frente (o lado das câmeras) e pés
    bx0, bx1 = BANCADA["x"]
    by0, by1 = BANCADA["y"]
    bz = BANCADA["z"]
    bxc, byc = (bx0 + bx1) / 2, (by0 + by1) / 2
    P.caixa("bancada_tampo", (bxc, byc, bz - 0.025), (bx1 - bx0, by1 - by0, 0.05), m["tampo"], col)
    P.caixa("bancada_corpo", (bxc, byc, (bz - 0.05) / 2 + 0.06), (bx1 - bx0 - 0.08, by1 - by0 - 0.10, bz - 0.17),
            m["bancada"], col)
    P.caixa("bancada_base", (bxc, byc, 0.04), (bx1 - bx0 - 0.04, by1 - by0 - 0.06, 0.08), m["rodape"], col)
    for k in range(3):
        gx = bx0 + 0.36 + 0.64 * k
        P.caixa(f"gaveta{k}", (gx, by0 + 0.045, 0.70), (0.56, 0.02, 0.20), m["gaveta"], col)
        P.caixa(f"gaveta_baixo{k}", (gx, by0 + 0.045, 0.38), (0.56, 0.02, 0.36), m["gaveta"], col)
        P.caixa(f"puxador{k}", (gx, by0 + 0.03, 0.72), (0.12, 0.02, 0.025), m["puxador"], col)
        P.caixa(f"puxador_baixo{k}", (gx, by0 + 0.03, 0.46), (0.12, 0.02, 0.025), m["puxador"], col)
    # ---- luminária pendente (apagada de dia) e um banco alto do lado de cá
    OL._cil("pendente_fio", (bxc, byc, ALT), (bxc, byc, 2.45), 0.006, m["ferro"], col, 8)
    OL._cil("pendente", (bxc, byc, 2.45), (bxc, byc, 2.33), 0.17, m["ferro"], col, 32)
    lamp = CT._disco("lampada", (bxc, byc, 2.325), 0.11, CT._emissao("op_lampada_apagada", "#c8c0b0"), col,
                     normal=(0, 0, -1))
    lamp.visible_shadow = False
    CT._subdividir("bancada_tampo", "bancada_corpo", "armario_baixo")
    # (juiz v1, E47) nenhum preto do mundo pela janela: o mundo é céu só para a câmera (a luz continua preta)
    _mundo_ceu(cena, CEU[hora])
    marcas = {"edouard": (0.10, 2.18), "henri": (1.42, 1.78), "bancada_z": bz, "bancada_x": (bx0, bx1),
              "bancada_y": (by0, by1), "janela_esq": Vector((ESQ, (y0 + y1) / 2, (z0 + z1) / 2)),
              "sol": Vector(SOL[hora]).normalized()}
    return col, pers, cam, {"marcas": marcas, "limites": LIMITES, "textos": textos, "efeitos": efeitos, "sol": sol,
                            "materiais": m, "hora": hora}

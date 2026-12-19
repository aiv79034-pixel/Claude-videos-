"""Plano de teste: o policial entra agachado na sala de aula, vindo na direção da câmera baixa
(refazendo o plano de 43,7–45,2 s da referência). Personagem do Tripo riggado e animado, cenário montado aqui.

blender -b -P plano_policial.py -- <policial_animado.glb> <pasta_saida> [pct=50] [quadros=72] [so_quadro=-1]
so_quadro >= 0 renderiza só aquele quadro (para conferir)."""
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_blender as K  # noqa: E402

GLB, SAIDA, PCT, QUADROS, SO = None, None, 50, 72, -1


def _ler_args():
    global GLB, SAIDA, PCT, QUADROS, SO
    args = sys.argv[sys.argv.index("--") + 1:]
    GLB, SAIDA = args[0], args[1]
    PCT = int(args[2]) if len(args) > 2 else 50
    QUADROS = int(args[3]) if len(args) > 3 else 72
    SO = int(args[4]) if len(args) > 4 else -1
    os.makedirs(SAIDA, exist_ok=True)

# cores medidas no quadro 44,3 s da referência
C = {
    "parede": "#29447c", "parede_luz": "#3d5a94",
    "teto": "#415283", "teto_linha": "#27335e",
    "lambri": "#8f7f7c", "lambri_linha": "#5b4f52",
    "porta": "#b39577", "batente": "#8a6f5c", "vidro": "#3b5a8f",
    "corredor": "#7088ba", "corredor_luz": "#b4c9ef",
    "chao": "#2c4677", "chao_linha": "#22386a", "chao_luz": "#f5b982", "chao_luz_linha": "#e89a6a",
    "borda": "#e0603e",
    "mesa": "#6d7f5a", "metal": "#3a4a6e",
}
SOMBRA_PERSONAGEM = "#b9bfdc"


# ------------------------------------------------------------ materiais

def _base(nome):
    mat = bpy.data.materials.new(nome)
    mat.use_nodes = True
    nt = mat.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emi = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(emi.outputs[0], out.inputs[0])
    return mat, nt, emi


def _luz_ramp(nt, paradas):
    """Diffuse -> Shader to RGB -> rampa constante com (posição, cor) dadas."""
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse")
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    els = ramp.color_ramp.elements
    while len(els) < len(paradas):
        els.new(0.5)
    for el, (pos, cor) in zip(els, paradas):
        el.position = pos
        el.color = K.lin(cor) if isinstance(cor, str) else cor
    nt.links.new(dif.outputs[0], s2r.inputs[0])
    nt.links.new(s2r.outputs[0], ramp.inputs[0])
    return ramp


def _mix(nt, a, b, fac, tipo="MIX"):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = tipo
    for sock, val in ((m.inputs[0], fac), (m.inputs[6], a), (m.inputs[7], b)):
        if isinstance(val, bpy.types.NodeSocket):
            nt.links.new(val, sock)
        elif isinstance(val, str):
            sock.default_value = K.lin(val)
        else:
            sock.default_value = val
    return m.outputs[2]


def _grade(nt, escala, espessura, coords="Object", plano="XY"):
    """Máscara de linhas de grade (1 na linha) a partir das coordenadas do objeto. A textura de tijolo só lê X e Y:
    `plano="XZ"` gira as coordenadas para a grade ficar na face que olha para Y (pano de pé, como a calça). Sem isso,
    numa malha abaulada em Y as linhas viravam curvas de nível do abaulado (a calça do refino v2 parecia madeira)."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = 0.0
    br.squash = 1.0
    br.inputs["Scale"].default_value = escala
    br.inputs["Mortar Size"].default_value = espessura
    br.inputs["Brick Width"].default_value = 1.0
    br.inputs["Row Height"].default_value = 1.0
    vet = tc.outputs[coords]
    if plano == "XZ":
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (math.radians(90.0), 0.0, 0.0)      # (x, y, z) -> (x, -z, y)
        nt.links.new(vet, mp.inputs["Vector"])
        vet = mp.outputs["Vector"]
    nt.links.new(vet, br.inputs["Vector"])
    return br.outputs["Fac"]


def _pontos(nt, escala, limiar):
    """Pontilhado (1 no ponto) por Voronoi: os pontinhos do forro e da parede da referência."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vo = nt.nodes.new("ShaderNodeTexVoronoi")
    vo.feature = "F1"
    vo.inputs["Scale"].default_value = escala
    vo.inputs["Randomness"].default_value = 1.0
    nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
    lt = nt.nodes.new("ShaderNodeMath")
    lt.operation = "LESS_THAN"
    lt.inputs[1].default_value = limiar
    nt.links.new(vo.outputs["Distance"], lt.inputs[0])
    return lt.outputs[0]


PINCEL = os.environ.get("LEVI_PINCEL", "1") == "1"


def pincel(nt, cor, escala=3.2, forca=1.0):
    """Variação de pincel por cima da cor chapada: manchas largas (±6%) e grão fino de tinta (±2%), em coordenadas
    do objeto. O cenário liso e chapado parecia "videogame simples" ao lado dos rostos pintados (refino v2)."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    fator = None
    for esc, amp in ((escala, 0.06 * forca), (escala * 14.0, 0.02 * forca)):
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = esc
        nz.inputs["Detail"].default_value = 3.0
        nz.inputs["Roughness"].default_value = 0.55
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs[1].default_value = 0.35
        mr.inputs[2].default_value = 0.65
        mr.inputs[3].default_value = 1.0 - amp
        mr.inputs[4].default_value = 1.0 + amp
        nt.links.new(nz.outputs["Fac"], mr.inputs[0])
        if fator is None:
            fator = mr.outputs[0]
        else:
            mul = nt.nodes.new("ShaderNodeMath")
            mul.operation = "MULTIPLY"
            nt.links.new(fator, mul.inputs[0])
            nt.links.new(mr.outputs[0], mul.inputs[1])
            fator = mul.outputs[0]
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = "MULTIPLY"
    m.inputs[0].default_value = 1.0
    nt.links.new(cor, m.inputs[6])
    cmb = nt.nodes.new("ShaderNodeCombineXYZ")
    for i in range(3):
        nt.links.new(fator, cmb.inputs[i])
    nt.links.new(cmb.outputs[0], m.inputs[7])
    return m.outputs[2]


MADEIRA = ("madeira", "batente", "lambri", "viga", "_mad", "estante", "balcao", "mesa_", "cadeira")
PAREDE = ("parede",)


def veio(nt, cor, escala=6.0, tom=0.82):
    """Veio de madeira: faixas finas e tortas ao longo de X (onda com distorção), um tom mais escuro."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.25, 1.0, 1.0)          # alonga ao longo de X
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = "BANDS"
    wv.bands_direction = "Y"
    wv.inputs["Scale"].default_value = escala
    wv.inputs["Distortion"].default_value = 6.0
    wv.inputs["Detail"].default_value = 2.0
    nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.88
    nt.links.new(wv.outputs["Fac"], gt.inputs[0])
    esc = nt.nodes.new("ShaderNodeMix")
    esc.data_type = "RGBA"
    esc.blend_type = "MULTIPLY"
    esc.inputs[0].default_value = 1.0
    nt.links.new(cor, esc.inputs[6])
    esc.inputs[7].default_value = (tom, tom, tom, 1.0)
    return _mix(nt, cor, esc.outputs[2], gt.outputs[0])


def degrade_vertical(nt, cor, z0=0.6, z1=3.2, baixo=1.04, alto=0.86):
    """Parede mais clara perto do chão e da luz e mais escura em cima (fundo pintado, não liso)."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs[1].default_value = 0.0
    mr.inputs[2].default_value = 1.0
    mr.inputs[3].default_value = baixo
    mr.inputs[4].default_value = alto
    nt.links.new(sep.outputs[2], mr.inputs[0])
    cmb = nt.nodes.new("ShaderNodeCombineXYZ")
    for i in range(3):
        nt.links.new(mr.outputs[0], cmb.inputs[i])
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = "MULTIPLY"
    m.inputs[0].default_value = 1.0
    nt.links.new(cor, m.inputs[6])
    nt.links.new(cmb.outputs[0], m.inputs[7])
    return m.outputs[2]


def listras(nt, cor, escala, espessura, cor_listra):
    """Papel de parede listrado na vertical (faixas ao longo de Z, coordenadas do objeto)."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    soma = nt.nodes.new("ShaderNodeMath")
    soma.operation = "ADD"
    nt.links.new(sep.outputs[0], soma.inputs[0])
    nt.links.new(sep.outputs[1], soma.inputs[1])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = escala
    nt.links.new(soma.outputs[0], mul.inputs[0])
    fr = nt.nodes.new("ShaderNodeMath")
    fr.operation = "FRACT"
    nt.links.new(mul.outputs[0], fr.inputs[0])
    lt = nt.nodes.new("ShaderNodeMath")
    lt.operation = "LESS_THAN"
    lt.inputs[1].default_value = espessura
    nt.links.new(fr.outputs[0], lt.inputs[0])
    return _mix(nt, cor, cor_listra, lt.outputs[0])


def mat_chapado(nome, sombra, luz=None, linhas=None, pontos=None, pincel_forca=1.0, listra=None):
    """Sombra / luz chapadas; opcional: grade (escala, espessura, cor), pontilhado (escala, limiar, cor) e listras
    verticais. Com PINCEL (padrão), a cor ganha variação de pincel; madeira ganha veio e parede ganha degradê
    vertical (pelo nome do material)."""
    mat, nt, emi = _base(nome)
    ramp = _luz_ramp(nt, [(0.0, sombra), (0.45, luz or sombra)])
    cor = ramp.outputs[0]
    if linhas:
        cor = _mix(nt, cor, linhas[2], _grade(nt, linhas[0], linhas[1], plano=linhas[3] if len(linhas) > 3 else "XY"))
    if pontos:
        cor = _mix(nt, cor, pontos[2], _pontos(nt, pontos[0], pontos[1]))
    if listra:
        cor = listras(nt, cor, *listra)
    if PINCEL and pincel_forca > 0:
        n = nome.lower()
        if any(k in n for k in MADEIRA):
            cor = veio(nt, cor)
        if any(k in n for k in PAREDE):
            cor = degrade_vertical(nt, cor)
            pincel_forca *= 1.6
        cor = pincel(nt, cor, forca=pincel_forca)
    nt.links.new(cor, emi.inputs[0])
    return mat


def mat_chao():
    """Chão: azul na sombra, pêssego na luz do sol, filete vermelho na borda da mancha de luz, grade de lajotas."""
    mat, nt, emi = _base("chao")
    ramp = _luz_ramp(nt, [(0.0, C["chao"]), (0.05, C["borda"]), (0.42, C["chao_luz"])])
    linha_luz = _luz_ramp(nt, [(0.0, C["chao_linha"]), (0.05, C["borda"]), (0.42, C["chao_luz_linha"])])
    cor = _mix(nt, ramp.outputs[0], linha_luz.outputs[0], _grade(nt, 1.0 / 0.6, 0.015))
    nt.links.new(cor, emi.inputs[0])
    return mat


def mat_corredor():
    """Corredor iluminado atrás da porta: claro, com as faixas das luminárias do teto."""
    mat, nt, emi = _base("corredor")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = "BANDS"
    wv.bands_direction = "Z"
    wv.inputs["Scale"].default_value = 3.0
    wv.inputs["Distortion"].default_value = 0.0
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.86
    nt.links.new(wv.outputs["Fac"], gt.inputs[0])
    cor = _mix(nt, C["corredor"], C["corredor_luz"], gt.outputs[0])
    nt.links.new(cor, emi.inputs[0])
    return mat


def mat_toon_textura(mat_original):
    img = None
    if mat_original and mat_original.use_nodes:
        for nd in mat_original.node_tree.nodes:
            if nd.type == "TEX_IMAGE" and nd.image is not None:
                img = nd.image
    mat, nt, emi = _base("toon_personagem")
    ramp = _luz_ramp(nt, [(0.0, SOMBRA_PERSONAGEM), (0.30, (1, 1, 1, 1))])
    if img is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        base = tex.outputs[0]
    else:
        base = (0.8, 0.8, 0.8, 1)
    cor = _mix(nt, base, ramp.outputs[0], 1.0, "MULTIPLY")
    nt.links.new(cor, emi.inputs[0])
    return mat


# ------------------------------------------------------------ geometria

def caixa(nome, centro, tam, mat, col, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=centro, rotation=[math.radians(r) for r in rot])
    o = bpy.context.active_object
    o.name = nome
    o.scale = tam
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat)
    for c in o.users_collection:
        c.objects.unlink(o)
    col.objects.link(o)
    return o


def plano(nome, centro, tam, rot, mat, col):
    bpy.ops.mesh.primitive_plane_add(size=1, location=centro, rotation=[math.radians(r) for r in rot])
    o = bpy.context.active_object
    o.name = nome
    o.scale = (tam[0], tam[1], 1)
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat)
    for c in o.users_collection:
        c.objects.unlink(o)
    col.objects.link(o)
    return o


def cilindro(nome, a, b, r, mat, col):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=(b - a).length, location=(a + b) / 2, vertices=10)
    o = bpy.context.active_object
    o.name = nome
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    o.data.materials.append(mat)
    for c in o.users_collection:
        c.objects.unlink(o)
    col.objects.link(o)
    return o


def montar_sala(cena, fundo=7.0, carteiras=None):
    col = bpy.data.collections.new("cenario")
    cena.collection.children.link(col)
    m = {
        "parede": mat_chapado("parede", C["parede"], C["parede_luz"], pontos=(150, 0.085, "#1f3466")),
        "teto": mat_chapado("teto", C["teto"], linhas=(1.0 / 0.6, 0.02, C["teto_linha"]), pontos=(90, 0.07, "#33426f")),
        "lambri": mat_chapado("lambri", C["lambri"], "#b9a79a", linhas=(1.0 / 0.25, 0.04, C["lambri_linha"])),
        "porta": mat_chapado("porta", C["porta"], "#d1b493"),
        "batente": mat_chapado("batente", C["batente"], "#a8896f"),
        "vidro": mat_chapado("vidro", C["vidro"]),
        "corredor": mat_corredor(),
        "mesa": mat_chapado("mesa", C["mesa"], "#93a676"),
        "metal": mat_chapado("metal", C["metal"]),
        "chao": mat_chao(),
    }
    L, P, A = 7.0, fundo, 3.0        # largura (x), fundo da parede (y), altura do forro
    plano("chao", (0, P / 2 - 1, 0), (L, P + 2), (0, 0, 0), m["chao"], col)
    plano("teto", (0, P / 2 - 1, A), (L, P + 2), (180, 0, 0), m["teto"], col)
    # parede do fundo com o vão da porta (porta à direita do eixo, como na referência)
    px, pl, ph = 0.75, 0.95, 2.05     # centro x, largura e altura do vão
    esq = (px - pl / 2 + L / 2)
    caixa("parede_esq", (-L / 2 + esq / 2, P, A / 2), (esq, 0.2, A), m["parede"], col)
    dir_ = L / 2 - (px + pl / 2)
    caixa("parede_dir", (L / 2 - dir_ / 2, P, A / 2), (dir_, 0.2, A), m["parede"], col)
    caixa("parede_sobre_porta", (px, P, ph + (A - ph) / 2), (pl, 0.2, A - ph), m["parede"], col)
    # lambri até 1,05 m, interrompido na porta
    caixa("lambri_esq", (-L / 2 + esq / 2, P - 0.12, 0.525), (esq, 0.05, 1.05), m["lambri"], col)
    caixa("lambri_dir", (L / 2 - dir_ / 2, P - 0.12, 0.525), (dir_, 0.05, 1.05), m["lambri"], col)
    caixa("lambri_topo", (0, P - 0.15, 1.06), (L, 0.09, 0.04), m["batente"], col)
    # batente
    caixa("batente_e", (px - pl / 2 - 0.04, P - 0.12, ph / 2), (0.08, 0.08, ph), m["batente"], col)
    caixa("batente_d", (px + pl / 2 + 0.04, P - 0.12, ph / 2), (0.08, 0.08, ph), m["batente"], col)
    caixa("batente_t", (px, P - 0.12, ph + 0.04), (pl + 0.16, 0.08, 0.08), m["batente"], col)
    # folha da porta aberta para dentro da sala (dobradiça no lado direito), com visor de vidro e maçaneta
    folha = caixa("porta", (0, 0, 0), (pl * 0.96, 0.05, ph * 0.98), m["porta"], col)
    folha.data.transform(__import__("mathutils").Matrix.Translation((-pl * 0.48, 0, ph * 0.49)))
    folha.location = (px + pl / 2, P - 0.15, 0.0)
    folha.rotation_euler = (0, 0, math.radians(-68))
    visor = caixa("visor", (-pl * 0.28, -0.03, ph * 0.66), (0.22, 0.01, 0.55), m["vidro"], col)
    visor.parent = folha
    cilindro("macaneta", (-pl * 0.86, -0.03, 1.0), (-pl * 0.86, -0.11, 1.0), 0.025, m["metal"], col).parent = folha
    # corredor de verdade atrás da porta: chão, paredes, forro com luminárias acesas
    cl, cp, ca = 2.2, 5.0, 2.6
    m["corr_parede"] = mat_chapado("corr_parede", "#7088ba", linhas=(1.0 / 0.3, 0.03, "#5f77aa"))
    m["corr_chao"] = mat_chapado("corr_chao", "#5a6f9e", linhas=(1.0 / 0.5, 0.02, "#4a5e8c"))
    m["corr_teto"] = mat_chapado("corr_teto", "#8aa1cf")
    m["luminaria"] = mat_chapado("luminaria", "#dce8ff")
    plano("corredor_chao", (px, P + cp / 2, 0.0), (cl, cp), (0, 0, 0), m["corr_chao"], col)
    plano("corredor_teto", (px, P + cp / 2, ca), (cl, cp), (180, 0, 0), m["corr_teto"], col)
    caixa("corredor_pe", (px - cl / 2, P + cp / 2, ca / 2), (0.05, cp, ca), m["corr_parede"], col)
    caixa("corredor_pd", (px + cl / 2, P + cp / 2, ca / 2), (0.05, cp, ca), m["corr_parede"], col)
    caixa("corredor_fundo", (px, P + cp, ca / 2), (cl, 0.05, ca), m["corr_parede"], col)
    for k in range(4):
        caixa(f"corredor_luz{k}", (px, P + 0.6 + k * 1.15, ca - 0.02), (0.5, 0.9, 0.03), m["luminaria"], col)
    caixa("parede_e", (-L / 2, P / 2 - 1, A / 2), (0.2, P + 2, A), m["parede"], col)
    caixa("parede_d", (L / 2, P / 2 - 1, A / 2), (0.2, P + 2, A), m["parede"], col)
    # duas carteiras ao fundo, à esquerda
    if carteiras is None:
        carteiras = ((-1.25, P - 1.1), (-2.2, P - 1.1), (-1.3, P - 2.4), (-2.25, P - 2.4))
    for i, (x, y) in enumerate(carteiras):
        caixa(f"mesa{i}", (x, y, 0.74), (0.7, 0.5, 0.04), m["mesa"], col)
        for dx in (-0.3, 0.3):
            for dy in (-0.2, 0.2):
                cilindro(f"perna{i}{dx}{dy}", (x + dx, y + dy, 0), (x + dx, y + dy, 0.72), 0.015, m["metal"], col)
        caixa(f"assento{i}", (x, y - 0.5, 0.44), (0.42, 0.4, 0.03), m["mesa"], col)
        caixa(f"encosto{i}", (x, y - 0.72, 0.68), (0.42, 0.03, 0.28), m["mesa"], col)
        for dx in (-0.18, 0.18):
            for dy in (-0.32, -0.68):
                cilindro(f"pc{i}{dx}{dy}", (x + dx, y + dy, 0), (x + dx, y + dy, 0.43), 0.012, m["metal"], col)
    for o in col.objects:                     # o cenário não faz sombra: quem recorta o sol é o anteparo
        if o.name.startswith(("teto", "parede", "lambri", "batente", "porta", "visor", "macaneta", "corredor")):
            o.visible_shadow = False
    return col


def janelas_de_sol(cena, sol_dir, x_parede=1.6, vidracas=None, y_ini=-4.0, comp=14.0):
    """Parede de janelas invisível para a câmera, à direita e fora de quadro: o sol passa pelas vidraças
    e cai no chão em manchas inclinadas, perto da câmera, como na referência."""
    import bmesh
    col = bpy.data.collections.new("anteparo")
    cena.collection.children.link(col)
    bm = bmesh.new()
    passo = 0.05
    # (y0, y1, z0, z1): com o sol de sol_dir, a mancha cai entre 1,3 e 3,2 m da câmera, com o caixilho no meio
    if vidracas is None:
        vidracas = [(1.05, 1.85, 0.9, 2.5), (2.0, 3.3, 0.9, 2.5)]
    verts = {}

    def v(y, z):
        k = (round(y, 3), round(z, 3))
        if k not in verts:
            verts[k] = bm.verts.new((x_parede, y, z))
        return verts[k]

    ny, nz = int(comp / passo), int(8.0 / passo)        # alto: o sol baixo não pode passar por cima do anteparo
    for i in range(ny):
        for j in range(nz):
            y, z = y_ini + i * passo, j * passo
            cy, cz = y + passo / 2, z + passo / 2
            if any(y0 <= cy <= y1 and z0 <= cz <= z1 for y0, y1, z0, z1 in vidracas):
                continue
            bm.faces.new((v(y, z), v(y + passo, z), v(y + passo, z + passo), v(y, z + passo)))
    me = bpy.data.meshes.new("anteparo")
    bm.to_mesh(me)
    o = bpy.data.objects.new("anteparo", me)
    col.objects.link(o)
    o.visible_camera = False
    o.visible_shadow = True
    return o


# ------------------------------------------------------------ personagem

def trazer_policial(cena, caminho=None, col=None):
    antes = set(cena.objects)
    bpy.ops.import_scene.gltf(filepath=caminho or GLB)
    novos = [o for o in cena.objects if o not in antes]
    if col is None:
        col = bpy.data.collections.new("personagem")
        cena.collection.children.link(col)
    for o in novos:
        for c in o.users_collection:
            c.objects.unlink(o)
        col.objects.link(o)
    arm = next((o for o in novos if o.type == "ARMATURE"), None)
    for o in [o for o in novos if o.type == "MESH" and o.parent is None and not o.data.materials]:
        novos.remove(o)                                   # esfera auxiliar que vem no GLB do rig
        bpy.data.objects.remove(o)
    malhas = [o for o in novos if o.type == "MESH"]
    for me in malhas:
        novos_mats = {}
        for slot in me.material_slots:
            if slot.material not in novos_mats:
                novos_mats[slot.material] = mat_toon_textura(slot.material)
            slot.material = novos_mats[slot.material]
        n = len(me.data.polygons)
        print(f"[plano] malha {me.name}: {n} faces")
    acao = None
    if arm and arm.animation_data and arm.animation_data.action:
        acao = arm.animation_data.action
    elif arm:
        acoes = list(bpy.data.actions)
        if acoes:
            arm.animation_data_create()
            arm.animation_data.action = acoes[0]
            acao = acoes[0]
    raiz = next((o for o in novos if o.parent is None), arm)
    if os.environ.get("REPESAR") and arm:
        repesar(arm, malhas)
    return raiz, arm, acao, col, malhas


def repesar(arm, malhas):
    """Refaz os pesos da pele pelo calor dos ossos do Blender (o peso do rig automático deixa a mão presa na coxa)."""
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    for me in malhas:
        mw = me.matrix_world.copy()
        for md in list(me.modifiers):
            if md.type == "ARMATURE":
                me.modifiers.remove(md)
        me.vertex_groups.clear()
        me.parent = None
        me.matrix_world = mw
        bpy.ops.object.select_all(action="DESELECT")
        me.select_set(True)
        arm.select_set(True)
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
        print("[plano] repesado", me.name, "grupos", len(me.vertex_groups))
    arm.data.pose_position = "POSE"


def quadril(arm):
    for pb in arm.pose.bones:
        if "hip" in pb.name.lower() or "pelvis" in pb.name.lower():
            return pb
    return arm.pose.bones[0]


def _osso(arm, *nomes):
    for n in nomes:
        for b in arm.data.bones:
            if b.name.lower() == n.lower():
                return b
    return None


def _pe_mais_baixo(cena, malhas):
    dg = bpy.context.evaluated_depsgraph_get()
    zmin = 1e9
    for me in malhas:
        ev = me.evaluated_get(dg)
        m = ev.to_mesh()
        mw = ev.matrix_world
        zmin = min(zmin, min((mw @ v.co).z for v in m.vertices))
        ev.to_mesh_clear()
    return zmin


BAIXA_BRACO = float(os.environ.get("BAIXA_BRACO", "45"))   # graus: braço mais junto do corpo que no Sneaky_Walk
EIXO_BRACO = os.environ.get("EIXO_BRACO", "X")
SINAL_DIREITO = float(os.environ.get("SINAL_DIREITO", "-1"))
INICIO_Y = float(os.environ.get("INICIO_Y", "5.0"))
VELOCIDADE = float(os.environ.get("VELOCIDADE", "1.5"))      # a referência anda a mesma distância em ~1,5 s
LARGURA = float(os.environ.get("LARGURA", "1.12"))           # o policial da referência é mais largo que o redesenhado


def baixar_bracos(acao, arm=None, graus=BAIXA_BRACO):
    """Junta os braços ao corpo: gira cada braço em volta do eixo frente-trás do personagem, no sentido que
    abaixa a mão, aplicado antes da rotação da animação (relativo ao ombro), em todas as chaves."""
    from mathutils import Matrix, Quaternion
    if arm is None or abs(graus) < 0.01:
        return
    ossos = arm.data.bones
    cab, frente = _osso(arm, "Head"), _osso(arm, "headfront")
    eixo = (frente.head_local - cab.head_local).normalized() if cab and frente else Vector((0, -1, 0))
    for nome in ("LeftArm", "RightArm"):
        b = ossos.get(nome)
        if b is None:
            continue
        rest = b.matrix_local.to_3x3()
        v = (b.tail_local - b.head_local).normalized()
        melhor = None
        for sinal in (1, -1):
            R = Matrix.Rotation(math.radians(graus * sinal), 3, eixo)
            z = (R @ v).z
            if melhor is None or z < melhor[0]:
                melhor = (z, R)
        R_local = (rest.inverted() @ melhor[1] @ rest).to_quaternion()
        caminho = f'pose.bones["{nome}"].rotation_quaternion'
        curvas = {fc.array_index: fc for fc in _fcurves(acao) if fc.data_path == caminho}
        if len(curvas) < 4:
            print("[plano] sem curvas de", nome)
            continue
        for i in range(len(curvas[0].keyframe_points)):
            q = Quaternion([curvas[k].keyframe_points[i].co[1] for k in range(4)])
            q2 = R_local @ q
            for k in range(4):
                kp = curvas[k].keyframe_points[i]
                kp.co[1] = q2[k]
                kp.handle_left[1] = q2[k]
                kp.handle_right[1] = q2[k]
        for fc in curvas.values():
            fc.update()
        print(f"[plano] {nome}: {graus:.0f} graus para baixo")


def _fcurves(acao):
    if hasattr(acao, "fcurves") and len(acao.fcurves):
        return list(acao.fcurves)
    out = []                                   # ações em camadas (Blender 4.4+)
    for layer in getattr(acao, "layers", []):
        for strip in layer.strips:
            for bag in getattr(strip, "channelbags", []):
                out.extend(bag.fcurves)
    return out


def orientar_caminhada(cena, raiz, arm, acao, malhas, inicio_y=None):
    inicio_y = INICIO_Y if inicio_y is None else inicio_y
    """Vira o rosto do personagem para a câmera (-y), põe os pés no chão e o começo da caminhada em y = inicio_y."""
    f0, f1 = int(acao.frame_range[0]), int(acao.frame_range[1])
    cena.frame_set(f0)
    bpy.context.view_layer.update()
    cab, frente = _osso(arm, "Head"), _osso(arm, "headfront")
    if cab and frente:
        v = (arm.matrix_world @ frente.head_local) - (arm.matrix_world @ cab.head_local)
        ang = math.atan2(v.y, v.x) - math.atan2(-1.0, 0.0)
        raiz.rotation_euler.z -= ang
        bpy.context.view_layer.update()
    hb = quadril(arm)

    def pos(f):
        cena.frame_set(f)
        bpy.context.view_layer.update()
        return arm.matrix_world @ hb.head

    p0, p1 = pos(f0), pos(f1)
    d = p1 - p0
    print(f"[plano] ação {acao.name}: quadros {f0}-{f1}, quadril anda ({d.x:.2f}, {d.y:.2f}) m (câmera em -y)")
    cena.frame_set(f0)
    bpy.context.view_layer.update()
    raiz.location += Vector((-p0.x, inicio_y - p0.y, 0))
    bpy.context.view_layer.update()
    raiz.location.z -= _pe_mais_baixo(cena, malhas)
    return f0, f1, d.length


ESP_CENARIO = 2.6          # traço do cenário (px a 100%); os testes usam 3,0 (juiz 04/12: o cenário da referência
#                            tem mais traço)
MIN_COMPRIMENTO = 0.0      # px a 100%: traço de dentro do personagem mais curto que isso some (pintas que piscam)


def tinta_por_colecao(cena, personagem, cenario):
    r = cena.render
    r.use_freestyle = True
    r.line_thickness_mode = "ABSOLUTE"
    fs = cena.view_layers[0].freestyle_settings
    fs.crease_angle = math.radians(120)
    while fs.linesets:
        fs.linesets.remove(fs.linesets[0])
    escala = PCT / 100

    def conjunto(nome, col, esp, tipos, minimo, sem_marcadas=False):
        ls = fs.linesets.new(nome)
        ls.select_by_visibility = True
        ls.select_by_edge_types = True
        ls.select_by_collection = True
        ls.collection = col
        if sem_marcadas:
            # faces marcadas (atributo "freestyle_face", ex.: a barba do velho, pelo_branco.py) não ganham risco
            # por dentro: as pontas da malha virariam rabiscos escuros
            ls.select_by_face_marks = True
            ls.face_mark_negation = "EXCLUSIVE"
            ls.face_mark_condition = "ONE"
        for t in ("silhouette", "border", "crease", "contour", "external_contour"):
            setattr(ls, "select_" + t, t in tipos)
        ls.linestyle = bpy.data.linestyles.new("tinta_" + nome)
        ls.linestyle.color = K.lin("#141016")[:3]
        ls.linestyle.thickness = esp * escala
        ls.linestyle.caps = "ROUND"
        K._ponta(ls.linestyle, minimo)
        if MIN_COMPRIMENTO > 0 and nome.startswith("personagem"):
            ls.linestyle.use_length_min = True
            ls.linestyle.length_min = MIN_COMPRIMENTO * escala

    conjunto("personagem_fora", personagem, 6.0, ("contour",), 0.4)
    conjunto("personagem_dentro", personagem, 2.6, ("silhouette",), 0.15, sem_marcadas=True)
    conjunto("cenario", cenario, ESP_CENARIO, ("silhouette", "border", "crease", "contour"), 0.5)


VIVO = os.environ.get("VIVO", "1") == "1"      # trava do pé, volume nas juntas, molas e rosto vivo


def main():
    import molas
    import plano_movimento_base as BASE
    import rosto
    cena = K.limpar()
    sol_dir = Vector((-0.70, 0.25, -0.67))       # o sol entra pela direita, vindo do lado da câmera
    sala = montar_sala(cena)
    raiz, arm, acao, pers, malhas = trazer_policial(cena)
    ctrl = None
    if VIVO:
        for me in malhas:
            for md in me.modifiers:
                if md.type == "ARMATURE":
                    md.use_deform_preserve_volume = True      # joelho e cotovelo não murcham
        ctrl = rosto.instalar(malhas[0], arm, "policial", 0.40)
    cena.render.fps, cena.render.fps_base = 24, 1.0
    raiz.scale = (raiz.scale.x * LARGURA, raiz.scale.y * (1 + (LARGURA - 1) * 0.6), raiz.scale.z * 0.97)
    bpy.context.view_layer.update()
    if acao:
        baixar_bracos(acao, arm)
        f0, f1, desloc = orientar_caminhada(cena, raiz, arm, acao, malhas)
    else:
        f0, f1, desloc = 1, QUADROS, 0.0
        raiz.location = (0, 3.0, 0)
    janelas_de_sol(cena, sol_dir)
    sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
    sol.data.energy = 4.0
    sol.data.angle = math.radians(3.5)            # penumbra estreita: vira o filete vermelho na borda da luz
    sol.rotation_euler = sol_dir.to_track_quat("-Z", "Y").to_euler()
    cena.collection.objects.link(sol)
    mundo = bpy.data.worlds.new("mundo")
    mundo.use_nodes = True
    mundo.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
    cena.world = mundo
    # câmera baixa, olhando um pouco para cima, grande-angular; empurra devagar
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cena.collection.objects.link(cam)
    cena.camera = cam
    cam.data.lens = 48                           # medido no quadro: lente quase normal, câmera a 30 cm, 5 graus para cima
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 36

    def camera_em(i, n):
        """Empurra 65 cm devagar (com suavização) e balança pouco, como câmera na mão, sem tremer."""
        p = i / max(n - 1, 1)
        p = p * p * (3 - 2 * p)
        t = i / 24.0
        dx = 0.008 * math.sin(2 * math.pi * 0.7 * t + 0.3) + 0.004 * math.sin(2 * math.pi * 1.9 * t)
        dz = 0.006 * math.sin(2 * math.pi * 0.9 * t + 1.1)
        cam.location = (0.05 + dx, -0.05 + 0.65 * p, 0.30 + dz)
        inc = 5.0 + 0.9 * p + 0.15 * math.sin(2 * math.pi * 0.6 * t)
        rolo = 0.35 * math.sin(2 * math.pi * 0.45 * t + 0.7)
        guinada = 0.25 * math.sin(2 * math.pi * 0.35 * t)
        cam.rotation_euler = (math.radians(90 + inc), math.radians(rolo), math.radians(guinada))
    tinta_por_colecao(cena, pers, sala)
    r = cena.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, PCT
    cena.view_settings.view_transform = "Standard"
    cena.eevee.taa_render_samples = 16
    try:
        cena.eevee.use_shadows = True
        cena.eevee.shadow_resolution_scale = 1.0
    except AttributeError:
        pass
    r.image_settings.file_format = "PNG"
    n = min(QUADROS, int((f1 - f0) / VELOCIDADE) + 1)
    print(f"[plano] {n} quadros de saída ({n / 24:.2f} s), animação a {VELOCIDADE}x")
    tempos = [f0 + i * VELOCIDADE for i in range(n)]
    trilha, tab_molas, piscas = None, None, []
    if VIVO:
        # caminhada no lugar + avanço pelo pé plantado: o pé não escorrega na velocidade nova
        base = raiz.location.copy()
        BASE.no_lugar(acao)
        trilha = [base + d for d in BASE.trilha_pela_trava(cena, arm, f0, VELOCIDADE, n, Vector((0, -1, 0)), raiz)]
        tab_molas = molas.simular(cena, arm, tempos, raiz=raiz, trilha=trilha)
        piscas = rosto.piscadas(n, inicio=16, media=60, semente=4)
        print(f"[plano] trava do pé: anda {(trilha[-1] - trilha[0]).length:.2f} m; piscadas em {piscas}")
    quadros = [SO] if SO >= 0 else range(n)
    if os.environ.get("FAIXA"):                       # FAIXA=a:b renderiza só os quadros a..b-1 (para dividir em processos)
        ia, ib = (int(x) for x in os.environ["FAIXA"].split(":"))
        quadros = range(ia, min(ib, n))
    for i in quadros:
        t = f0 + i * VELOCIDADE
        if trilha is not None:
            raiz.location = trilha[i]
        cena.frame_set(int(t), subframe=t - int(t))
        if tab_molas is not None:
            molas.aplicar(arm, tab_molas[i])
        if ctrl is not None:
            fechado = any(p <= i < p + 2 for p in piscas)
            rosto.pose(ctrl, olhar=rosto.olhar_passeia(i, semente=3, alcance=6), piscar=1 if fechado else 0)
        camera_em(i, n)
        r.filepath = os.path.join(SAIDA, f"q{i:03d}.png")
        bpy.ops.render.render(write_still=True)
        print("[plano] quadro", i)


if __name__ == "__main__":
    _ler_args()
    main()

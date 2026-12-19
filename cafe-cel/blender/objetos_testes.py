"""Objetos de cena dos dois testes de 10 s (desenho_em_codigo/testes/), no traço da linha: cor chapada de dois tons,
um brilho por objeto (regra do prompt original: "cada lâmpada, moeda ou lâmina ganha um brilho"), tinta Freestyle.

    import objetos_testes as OT
    c = OT.copo_refresco(col)      # copo de vidro com refresco vermelho e o palito; c["geada"] cresce com geada_em
    p = OT.picole(col)             # o bloco congelado no palito (sai do copo de manhã)
    b = OT.barra_derretida(col)    # a barra de doce mole no papel, pingando (não é chocolate: "o doce")
    s = OT.saco_milho(col)         # o saco de papel com o milho de pipoca
    pp = OT.pipocas(col, n=40)     # pipocas para o estouro (pipoca_em põe cada uma no quadro)
Origem de cada objeto: o ponto por onde a mão segura (copo: o meio do vidro; palito: a ponta de cima; barra: o meio;
saco: o fundo, no meio). Medidas em metros.
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

import objetos_levi as OL
import plano_policial as P

_m = OL._m


def _esfera(nome, raio, mat, col, seg=16, anel=10):
    me = bpy.data.meshes.new(nome)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=anel, radius=raio)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(nome, me)
    col.objects.link(o)
    o.data.materials.append(mat)
    for pol in o.data.polygons:
        pol.use_smooth = True
    return o


def _vazio(nome, col):
    o = bpy.data.objects.new(nome, None)
    col.objects.link(o)
    return o


def _transparente(nome, cor, alfa, padrao=None):
    """Material chapado e transparente (vidro, geada): a cor como está (não recebe luz), com `alfa` de cobertura.
    `padrao` = (escala, espessura, cor) desenha a rede de cristais da geada (Voronoi pela borda das células, em
    coordenadas do mundo: não estica quando a geada cresce). Sem sombra projetada (quem usar põe visible_shadow)."""
    mat = bpy.data.materials.new(nome)
    mat.use_nodes = True
    nt = mat.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emi = nt.nodes.new("ShaderNodeEmission")
    emi.inputs[0].default_value = P.K.lin(cor)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    if padrao:
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "DISTANCE_TO_EDGE"
        vor.inputs["Scale"].default_value = padrao[0]
        nt.links.new(geo.outputs["Position"], vor.inputs["Vector"])
        lim = nt.nodes.new("ShaderNodeMath")
        lim.operation = "LESS_THAN"
        lim.inputs[1].default_value = padrao[1]
        nt.links.new(vor.outputs["Distance"], lim.inputs[0])
        cor_mix = nt.nodes.new("ShaderNodeMix")
        cor_mix.data_type = "RGBA"
        cor_mix.inputs[6].default_value = P.K.lin(cor)
        cor_mix.inputs[7].default_value = P.K.lin(padrao[2])
        nt.links.new(lim.outputs[0], cor_mix.inputs[0])
        nt.links.new(cor_mix.outputs[2], emi.inputs[0])
        a = nt.nodes.new("ShaderNodeMath")
        a.operation = "MAXIMUM"
        a.inputs[1].default_value = alfa
        nt.links.new(lim.outputs[0], a.inputs[0])
        fo = nt.nodes.new("ShaderNodeMath")            # (v8b) "forca": a geada inteira aparece aos poucos
        fo.operation = "MULTIPLY"
        fo.name = "forca"
        fo.inputs[1].default_value = 1.0
        nt.links.new(a.outputs[0], fo.inputs[0])
        nt.links.new(fo.outputs[0], mix.inputs[0])
    else:
        mix.inputs[0].default_value = alfa
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(emi.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    try:
        mat.surface_render_method = "BLENDED"
    except Exception:
        mat.blend_method = "BLEND"
    return mat


def copo_refresco(col, nome="copo"):
    """Copo de vidro baixo (7 cm de largura, 11 de altura) com refresco vermelho até 8 cm e o palito de madeira
    em pé dentro dele; a geada (branca, com a rede de cristais) cresce de baixo para cima por fora do vidro.
    (v3, revisor e juiz 04/12: o vidro era um cilindro azul opaco e o refresco nunca aparecia; agora o vidro é
    transparente e o vermelho se vê, o mesmo vermelho do picolé da manhã. A geada parava no meio do copo porque o
    `OL._cil` põe a origem no meio: a malha da geada vai para cima da origem, que fica na base.)"""
    vidro = _transparente(nome + "_vidro", "#dfeaf8", 0.12)         # (v8) mais limpo: o vermelho se vê
    refresco = _m(nome + "_refresco", "#a8243a", "#f0465e")       # (v8) o mesmo do picolé
    palito_m = _m(nome + "_palito", "#9a8466", "#e2cfa6")
    brilho = OL._m(nome + "_brilho", "#ffffff", "#ffffff")
    # (v8) geada rala: dá para ver se o copo está cheio ou vazio (opaca, lia "copo de leite"); (v8b) chapada, sem a
    # rede de cristais (o mosaico, juiz)
    geada_m = _transparente(nome + "_geada", "#eef4fc", 0.26)
    pai = _vazio(nome, col)
    r, h = 0.035, 0.11
    v = OL._cil(nome + "_vidro", (0, 0, -h / 2), (0, 0, h / 2), r, vidro, col, 32)
    v.parent = pai
    v.visible_shadow = False
    fundo = OL._cil(nome + "_fundo", (0, 0, -h / 2), (0, 0, -h / 2 + 0.008), r * 0.98, vidro, col, 32)
    fundo.parent = pai
    fundo.visible_shadow = False
    liq = OL._cil(nome + "_liquido", (0, 0, -h / 2 + 0.008), (0, 0, -h / 2 + 0.08), r * 0.93, refresco, col, 32)
    liq.parent = pai
    # (v8) o palito com a malha centrada na origem e reto (o P.caixa assa posição e giro na malha: com o 6° e o
    # deslocamento assados, o palito posto por quadro saía torto e fora do eixo); a pose do palito vem do roteiro
    pal = P.caixa(nome + "_palito", (0.0, 0.0, 0.0), (0.012, 0.004, 0.19), palito_m, col)
    pal.parent = pai
    pal.matrix_basis = Matrix.Translation((0.0, 0.0, 0.05))
    for k, (ang, alt, comp) in enumerate(((-40, 0.015, 0.06), (-25, 0.0, 0.035))):
        a = math.radians(ang - 90)
        b = P.caixa(f"{nome}_brilho{k}", (r * 1.01 * math.cos(a), r * 1.01 * math.sin(a), alt),
                    (0.003, 0.0015, comp), brilho, col, rot=(0, 0, ang))
        b.parent = pai
        b.visible_shadow = False
    geada = OL._cil(nome + "_geada", (0, 0, 0), (0, 0, h), r * 1.012, geada_m, col, 32)
    geada.data.transform(Matrix.Translation((0, 0, h / 2)))     # a origem na base: cresce de baixo para cima
    geada.location = (0, 0, -h / 2)
    geada.parent = pai
    geada.scale = (1, 1, 0.001)
    geada.visible_shadow = False
    return {"pai": pai, "geada": geada, "liquido": liq, "palito": pal, "altura": h, "raio": r, "palito_comp": 0.19}


def geada_em(c, f):
    """A geada cobre de 0 (nada) a 1 (o copo inteiro), de baixo para cima."""
    c["geada"].scale = (1, 1, max(0.001, min(1.0, f)))
    c["geada"].hide_render = f <= 0.01


def picole(col, nome="picole"):
    """O refresco congelado no formato do copo, preso no palito (origem na ponta de cima do palito): ~5 cm de palito
    à vista entre o punho e o gelo. (v3: sem as pintas brancas e com a quina arredondada; com pintas e quina viva lia
    como salame ou lata.)"""
    gelo = _m(nome + "_gelo", "#a8243a", "#f0465e")             # (v8) o mesmo vermelho do refresco da noite
    palito_m = _m(nome + "_palito", "#9a8466", "#e2cfa6")
    geada_m = _transparente(nome + "_geada", "#f6e4ea", 0.0, padrao=(220.0, 0.05, "#ffffff"))
    pai = _vazio(nome, col)
    pal = P.caixa(nome + "_palito", (0, 0, -0.078), (0.014, 0.0045, 0.156), palito_m, col)
    pal.parent = pai
    bl = OL._cil(nome + "_bloco", (0, 0, -0.170), (0, 0, -0.092), 0.0315, gelo, col, 32)     # dentro do copo até sair
    bv = bl.modifiers.new("quina", "BEVEL")
    bv.width = 0.008
    bv.segments = 3
    bv.limit_method = "ANGLE"
    for pol in bl.data.polygons:
        pol.use_smooth = True
    bl.parent = pai
    # (v8) sem os riscos de brilho (o "[" lia como símbolo ou rasgo); (v8b) sem a rede de cristais por cima (lia
    # "cilindro de mosaico", juiz): o gelo é o vermelho chapado do refresco
    return {"pai": pai, "bloco": bl}


def barra_derretida(col, nome="barra"):
    """Barra de doce de 12 cm no papel de embrulho aberto, mole: as duas pontas caem 25° e pingam (dois pingos
    pendurados). Sem marca (papel creme com uma faixa vermelha lisa)."""
    papel = _m(nome + "_papel", "#c9b48e", "#f2e6c8")
    faixa = _m(nome + "_faixa", "#8a3a34", "#c85a4a")
    doce = _m(nome + "_doce", "#4a2a20", "#8a5238")
    pai = _vazio(nome, col)
    pai.scale = (1.3, 1.3, 1.3)              # maior que a real: no plano médio a de 12 cm sumia na mão
    # três pedaços: o meio reto e as pontas caídas (a barra amolecida dobra no meio da mão)
    for k, (dx, ang) in enumerate(((-0.045, 25), (0.0, 0), (0.045, -25))):
        seg = P.caixa(f"{nome}_doce{k}", (0, 0, 0), (0.045, 0.034, 0.012), doce, col)
        seg.rotation_euler = (0, math.radians(ang), 0)
        seg.location = (dx, 0, -0.004 - abs(dx) * 0.35)
        seg.parent = pai
        pp = P.caixa(f"{nome}_papel{k}", (0, 0, 0), (0.047, 0.04, 0.004), papel, col)
        pp.rotation_euler = (0, math.radians(ang), 0)
        pp.location = (dx, 0, -0.012 - abs(dx) * 0.35)
        pp.parent = pai
    fx = P.caixa(nome + "_faixa", (0, 0, -0.0115), (0.03, 0.041, 0.005), faixa, col)
    fx.parent = pai
    for k, (x, comp) in enumerate(((-0.064, 0.022), (0.061, 0.03))):
        pg = _esfera(f"{nome}_pingo{k}", 0.006, doce, col)
        pg.scale = (1, 1, comp / 0.012)
        pg.location = (x, 0.004, -0.03 - comp * 0.4)
        pg.parent = pai
    return {"pai": pai}


def barra_pendurada(col, nome="barra"):
    """Barra de doce mole pendurada pela ponta do papel (origem = onde os dedos beliscam): o papel claro com a faixa
    vermelha em cima e o doce caindo mole, curvando para o lado, com dois pingos na ponta (13 cm, 30% maior que a
    real para ler no plano médio). (v3: deitada na palma ela ficava atrás da mão, porque a palma não vira para a
    câmera — o antebraço para em +90° — e lia como palitinho; pendurada, lê de frente.)"""
    papel = _m(nome + "_papel", "#d8cfbf", "#fbf6ea")
    faixa = _m(nome + "_faixa", "#9a2e2a", "#d8483c")
    doce = _m(nome + "_doce", "#4a2a20", "#8a5238")
    pai = _vazio(nome, col)
    pp = P.caixa(nome + "_papel", (0, 0, -0.022), (0.05, 0.008, 0.044), papel, col)
    pp.parent = pai
    fx = P.caixa(nome + "_faixa", (0, 0, -0.03), (0.052, 0.0095, 0.012), faixa, col)
    fx.parent = pai
    x, z, ang = 0.0, -0.044, 0.0
    for k, (comp, dang, larg) in enumerate(((0.03, 5, 0.046), (0.028, 9, 0.044), (0.026, 13, 0.040),
                                            (0.022, 18, 0.034))):
        a0 = math.radians(ang)
        ang += dang
        am = (a0 + math.radians(ang)) / 2
        seg = P.caixa(f"{nome}_doce{k}", (0, 0, 0), (larg, 0.012, comp + 0.004), doce, col)
        seg.rotation_euler = (0, -am, 0)
        seg.location = (x + math.sin(am) * comp / 2, 0, z - math.cos(am) * comp / 2)
        seg.parent = pai
        x += math.sin(am) * comp
        z -= math.cos(am) * comp
    for j, (dx, L) in enumerate(((-0.008, 0.03), (0.009, 0.022))):
        pg = _esfera(f"{nome}_pingo{j}", 0.006, doce, col)
        pg.scale = (1, 1, L / 0.012)
        pg.location = (x + dx, 0, z - L * 0.45)
        pg.parent = pai
    return {"pai": pai}


def saco_milho(col, nome="saco"):
    """Saco de papel (12 x 8 x 16 cm) com as laterais dobradas para dentro em V (o vinco vira traço) e a boca
    aberta, a barra virada para fora; o milho aparece lá dentro (a pipoca sai pela boca, não atravessa tampa).
    (v3: era uma caixa fechada e lia como caixote ou tijolo; o revisor viu a pipoca atravessando a tampa.)"""
    papel = _m(nome + "_papel", "#9a8a78", "#e4d2b4")
    dentro = _m(nome + "_dentro", "#5a4c40", "#8a7860")
    milho = _m(nome + "_milho", "#a8781e", "#f2c24a")
    pai = _vazio(nome, col)
    w, d, h, v = 0.06, 0.04, 0.16, 0.028           # meia largura, meia fundura, altura, fundura do V da lateral
    perfil = [(-w, -d), (w, -d), (w - v, 0.0), (w, d), (-w, d), (-w + v, 0.0)]
    bm = bmesh.new()
    baixo = [bm.verts.new((x, y, 0.0)) for x, y in perfil]
    cima = [bm.verts.new((x, y, h)) for x, y in perfil]
    bm.faces.new(list(reversed(baixo)))
    n = len(perfil)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([baixo[i], baixo[j], cima[j], cima[i]])
    me = bpy.data.meshes.new(nome + "_corpo")
    bm.to_mesh(me)
    bm.free()
    corpo = bpy.data.objects.new(nome + "_corpo", me)
    col.objects.link(corpo)
    corpo.data.materials.append(papel)
    corpo.data.materials.append(dentro)
    sol = corpo.modifiers.new("espessura", "SOLIDIFY")
    sol.thickness = 0.0025
    sol.offset = -1
    sol.material_offset = 1                         # o lado de dentro mais escuro (a boca lê como abertura)
    corpo.parent = pai
    # a barra da boca virada para fora (uma tira em volta, 2 cm), um pouco torta
    bm = bmesh.new()
    k = 1.07
    anel_b = [bm.verts.new((x * k, y * k, h - 0.022)) for x, y in perfil]
    anel_c = [bm.verts.new((x * k, y * k, h + 0.002)) for x, y in perfil]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([anel_b[i], anel_b[j], anel_c[j], anel_c[i]])
    me2 = bpy.data.meshes.new(nome + "_barra")
    bm.to_mesh(me2)
    bm.free()
    barra = bpy.data.objects.new(nome + "_barra", me2)
    col.objects.link(barra)
    barra.data.materials.append(papel)
    barra.modifiers.new("espessura", "SOLIDIFY").thickness = 0.002
    barra.rotation_euler = (math.radians(2.5), math.radians(-1.5), 0)
    barra.parent = pai
    rnd = random.Random(4)
    for kk in range(11):
        g = _esfera(f"{nome}_grao{kk}", 0.008, milho, col, 8, 6)
        g.location = (rnd.uniform(-0.035, 0.035), rnd.uniform(-0.025, 0.025), h - 0.03 + rnd.uniform(0, 0.012))
        g.parent = pai
    return {"pai": pai, "altura": h + 0.002}


def pipocas(col, n=40, nome="pipoca", semente=7):
    """Pipocas (bolinhas de 3 a 4 cm feitas de quatro gomos brancos) para o estouro: pipoca_em(lista, q, ...) põe cada
    uma num arco balístico a partir da boca do saco."""
    branco = _m(nome + "_branco", "#d8cdb8", "#fbf6ea")
    miolo = _m(nome + "_miolo", "#c99a3a", "#f0c860")
    rnd = random.Random(semente)
    out = []
    for i in range(n):
        pai = _vazio(f"{nome}{i}", col)
        for k in range(4):
            g = _esfera(f"{nome}{i}_{k}", rnd.uniform(0.008, 0.012), branco, col, 20, 12)
            a = 2 * math.pi * k / 4 + rnd.uniform(-0.4, 0.4)
            g.location = (0.007 * math.cos(a), 0.007 * math.sin(a), rnd.uniform(-0.004, 0.006))
            g.parent = pai
        c = _esfera(f"{nome}{i}_c", 0.005, miolo, col, 12, 8)
        c.location = (0, 0, -0.006)
        c.parent = pai
        # (v3: v.y para o lado da câmera, longe do Percy; com v.y negativo metade voava para o rosto e o colete dele)
        # (v5) mais baixas (até ~25 cm acima da boca): altas, passavam na linha da lente até a boca dos dois no T5
        dados = {"pai": pai, "t0": rnd.uniform(0, 1), "v": Vector((rnd.uniform(-0.45, 0.45), rnd.uniform(0.05, 0.5),
                                                                    rnd.uniform(1.2, 2.0))),
                 "giro": Vector((rnd.uniform(-9, 9), rnd.uniform(-9, 9), rnd.uniform(-9, 9)))}
        out.append(dados)
    return out


def pipoca_em(lista, q, q0, dur, boca, chao_z, g=9.8, fps=24, tampo=None):
    """Cada pipoca sai da boca do saco no quadro q0 + t0*dur e voa em arco (gravidade) e para onde bate: no tampo
    (`tampo` = (x0, x1, y0, y1) do retângulo, na altura `chao_z`) ou, se cair fora dele, no chão (z = 0); antes de
    sair fica escondida. (v3: pousava no ar, na altura do tampo, fora da bancada.)"""
    for d in lista:
        qs = q0 + d["t0"] * dur
        o = d["pai"]
        if q < qs:
            for x in [o] + list(o.children):
                x.hide_render = True
            continue
        for x in [o] + list(o.children):
            x.hide_render = False
        t = (q - qs) / fps
        v = d["v"]

        def tempo_ate(z_alvo):
            a, b, c = -0.5 * g, v.z, boca.z - z_alvo
            return (-b - math.sqrt(max(b * b - 4 * a * c, 0.0))) / (2 * a)

        ti = tempo_ate(chao_z + 0.012)
        pi = boca + Vector((v.x * ti, v.y * ti, 0.0))
        no_tampo = tampo is None or (tampo[0] <= pi.x <= tampo[1] and tampo[2] <= pi.y <= tampo[3])
        if not no_tampo:
            ti = tempo_ate(0.012)
        if t >= ti:
            p = boca + Vector((v.x * ti, v.y * ti, 0.0))
            p.z = (chao_z if no_tampo else 0.0) + 0.012
            t = ti
        else:
            p = boca + Vector((v.x * t, v.y * t, v.z * t - 0.5 * g * t * t))
        o.location = p
        o.rotation_euler = (d["giro"].x * t, d["giro"].y * t, d["giro"].z * t)


# ===================================================================== v8 (04/12): objetos que contam sozinhos
# (leitura cega da v7: a máquina azul sumia na parede azul, o doce surgia do nada e sumia da mão, o saco lia como caixa
# dura e não reagia ao estouro; o autor: "não está claro que ferramenta ela está utilizando")

def ondas(col, n=4, nome="onda"):
    """Ondas do radar no traço de desenho: arcos amarelo-claros "(((" que saem do prato e crescem até sumir. Cada arco
    é uma fita plana num arco de ±42° em volta do eixo local +X, no plano XZ (ondas_em vira o plano para a câmera)."""
    out = []
    seg = 24
    for i in range(n):
        mat = _transparente(f"{nome}{i}_mat", "#fff3b8", 1.0)
        bm = bmesh.new()
        dentro, fora = [], []
        for k in range(seg + 1):
            a = math.radians(-48 + 96 * k / seg)
            for (lista, r) in ((dentro, 0.94), (fora, 1.06)):
                lista.append(bm.verts.new((r * math.cos(a), 0.0, r * math.sin(a))))
        for k in range(seg):
            bm.faces.new((dentro[k], dentro[k + 1], fora[k + 1], fora[k]))
        me = bpy.data.meshes.new(f"{nome}{i}")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(f"{nome}{i}", me)
        col.objects.link(o)
        o.data.materials.append(mat)
        o.visible_shadow = False
        o["sem_traco"] = True
        out.append(o)
    return {"arcos": out}


def ondas_em(ond, q, q0, origem, eixo, cam_pos, periodo=14, alcance=0.40, r0=0.06, r1=0.15, larg=0.010,
             ligado=True):
    """Cada arco nasce no prato a cada `periodo` quadros (defasados), cresce de r0 até `alcance` e afina no fim; o
    plano do arco contém o eixo e fica de frente para a câmera (lê como "(((" de qualquer ângulo)."""
    eixo = Vector(eixo).normalized()
    vis = (Vector(cam_pos) - Vector(origem))
    lado = eixo.cross(vis)
    if lado.length < 1e-6:
        lado = eixo.orthogonal()
    lado.normalize()
    para_cam = eixo.cross(lado).normalized()          # perpendicular ao eixo, na direção da câmera: a normal do arco
    # o arco abre em `lado` (de frente para a lente); v8: abrindo para a câmera, ele aparecia de perfil, um risco
    R = Matrix((eixo, para_cam, -lado)).transposed()  # colunas: x = eixo, y = normal (câmera), z = abertura
    n = len(ond["arcos"])
    for i, o in enumerate(ond["arcos"]):
        if not ligado or q < q0:
            o.hide_render = True
            continue
        u = ((q - q0) / periodo + i / n) % 1.0
        if q - q0 < (i / n) * periodo:               # o primeiro ciclo de cada arco só depois de ligar
            o.hide_render = True
            continue
        # (v8) a frente de onda viaja: o topo do arco vai da boca até `alcance` e o raio cresce pouco (r0 -> r1);
        # crescendo a partir da boca até 0,78 m, os arcos viravam faixas enormes cruzando o Percy
        r = r0 + (r1 - r0) * u
        topo = alcance * u
        o.hide_render = u > 0.95
        M = R.to_4x4()
        M.translation = Vector(origem) + eixo * (topo - r)
        o.matrix_world = M @ Matrix.Diagonal((r, r, r, 1.0))
        mt = o.data.materials[0]
        for nd in mt.node_tree.nodes:                 # some aos poucos (o arco grande é o mais fraco)
            if nd.type == "MIX_SHADER":
                nd.inputs[0].default_value = max(0.0, 1.0 - u * u) * 0.95


def alavanca(col, nome="alavanca"):
    """Alavanca de ligar na lateral da máquina: placa preta com a fenda, a haste de metal e a bola vermelha. A origem
    é o pivô; a haste gira em volta do X local (0° = desligada, para baixo e para a frente; 110° = ligada, para cima)."""
    preto = _m(nome + "_preto", "#141016", "#2e2c36")
    metal = _m(nome + "_metal", "#7a7c88", "#e8e8f0")
    verm = _m(nome + "_vermelho", "#8a1c1c", "#f04a3a")
    brilho = OL._m(nome + "_brilho", "#ffffff", "#ffffff")
    base = _vazio(nome, col)
    placa = P.caixa(nome + "_placa", (0, 0, 0), (0.012, 0.09, 0.26), preto, col)
    placa.parent = base
    piv = _vazio(nome + "_pivo", col)
    piv.parent = base
    haste = OL._cil(nome + "_haste", (0.016, 0, 0), (0.016, 0, 0.20), 0.011, metal, col, 12)
    haste.parent = piv
    bola = _esfera(nome + "_bola", 0.038, verm, col, 24, 14)
    bola.location = (0.016, 0, 0.215)
    bola.parent = piv
    br = _esfera(nome + "_brilho", 0.009, brilho, col, 8, 6)
    br.location = (0.04, -0.016, 0.232)
    br.parent = piv
    return {"pai": base, "pivo": piv, "bola": bola}


def barra_embrulhada(col, nome="barra"):
    """O doce no papel: a metade de baixo no papel vermelho com a faixa creme (sem marca), a de cima de doce marrom à
    mostra. `mole` (0 a 1, por barra_mole) dobra a parte de doce para o lado e solta dois pingos. Origem = onde os
    dedos beliscam (o meio do papel). 13 cm (30% maior que a real, para ler no plano médio)."""
    papel = _m(nome + "_papel", "#8e1f22", "#e2463c")
    faixa = _m(nome + "_faixa", "#c8b48e", "#fbf0d6")
    doce = _m(nome + "_doce", "#6a3a1e", "#c88452")          # (v8b) chocolate ao leite: contra o colete marrom
    pai = _vazio(nome, col)
    pp = P.caixa(nome + "_papel", (0, 0, -0.005), (0.052, 0.014, 0.07), papel, col)
    pp.parent = pai
    fx = P.caixa(nome + "_faixa", (0, 0, 0.004), (0.054, 0.0155, 0.018), faixa, col)
    fx.parent = pai
    segs = []
    for k in range(4):
        piv = _vazio(f"{nome}_dobra{k}", col)
        piv.parent = pai if k == 0 else segs[-1]["piv"]
        piv.location = (0, 0, 0.03) if k == 0 else (0, 0, 0.018)
        s = P.caixa(f"{nome}_doce{k}", (0, 0, 0.009), (0.048 - 0.003 * k, 0.012, 0.020), doce, col)
        s.parent = piv
        segs.append({"piv": piv, "seg": s})
    pingos = []
    for j, dx in enumerate((0.004,)):                         # (v8b) um pingo só (juiz: "uma gota")
        pg = _esfera(f"{nome}_pingo{j}", 0.007, doce, col, 12, 8)
        pg.parent = segs[-1]["piv"]
        pg.location = (dx, 0, 0.022)
        pingos.append(pg)
    return {"pai": pai, "segs": segs, "pingos": pingos}


def barra_mole(b, mole, q=0):
    """Amolece o doce: cada gomo dobra mole*22° para o lado (+X local) e os pingos descem e esticam."""
    for k, s in enumerate(b["segs"]):
        if k > 0:
            s["piv"].rotation_euler = (0, math.radians(22 * mole), 0)
    for j, pg in enumerate(b["pingos"]):
        estica = 1.0 + 2.2 * mole * (0.8 + 0.2 * math.sin(q * 0.3 + j))
        pg.scale = (1, 1, estica)
        pg.location.z = 0.022 + 0.004 * estica
        pg.hide_render = mole < 0.15


def saco_espiga(col, nome="saco"):
    """Saco de papel pardo com a boca enrolada para baixo (fechado, como saco de milho de pipoca) e uma espiga de milho
    desenhada na frente (amarela, com as folhas verdes): lê "milho" sem texto. O corpo é uma malha com as laterais em
    V; `estufa` (por saco_estufa) incha o meio e abre a boca no estouro. Origem = o fundo, no meio."""
    papel = _m(nome + "_papel", "#8a6a44", "#e8c48e")
    rolo_m = _m(nome + "_rolo", "#7a5a38", "#d8b07c")
    amarelo = _m(nome + "_espiga", "#b8861a", "#ffd24a")
    verde = _m(nome + "_folha", "#2e6a34", "#7cc46a")
    dentro = _m(nome + "_dentro", "#4a3a2c", "#7a6048")
    pai = _vazio(nome, col)
    w, d, h = 0.07, 0.045, 0.17
    me = bpy.data.meshes.new(nome + "_corpo")
    bm = bmesh.new()
    nz, nx = 8, 6
    aneis = []
    for iz in range(nz + 1):
        z = h * iz / nz
        anel = []
        # retângulo arredondado (o saco cheio tem os lados um pouco abaulados)
        for k in range(4 * nx):
            t = 2 * math.pi * k / (4 * nx)
            c, s_ = math.cos(t), math.sin(t)
            x = w * math.copysign(abs(c) ** 0.22, c)       # (v8b) lados retos, quina redonda (lia barril)
            y = d * math.copysign(abs(s_) ** 0.22, s_)
            anel.append(bm.verts.new((x, y, z)))
        aneis.append(anel)
    for a, b2 in zip(aneis[:-1], aneis[1:]):
        m_ = len(a)
        for k in range(m_):
            bm.faces.new((a[k], a[(k + 1) % m_], b2[(k + 1) % m_], b2[k]))
    bm.faces.new(list(reversed(aneis[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)      # normais para fora (a casca do Solidify vai para dentro)
    bm.to_mesh(me)
    bm.free()
    corpo = bpy.data.objects.new(nome + "_corpo", me)
    col.objects.link(corpo)
    corpo.data.materials.append(papel)
    corpo.data.materials.append(dentro)
    sol = corpo.modifiers.new("espessura", "SOLIDIFY")
    sol.thickness = 0.0025
    sol.offset = -1
    sol.material_offset = 1
    corpo.parent = pai
    base_co = [v.co.copy() for v in me.vertices]
    # o rolo da boca (dobrada para fora duas vezes): um tubo achatado em volta
    rolo = OL._cil(nome + "_rolo", (-w * 1.06, 0, 0), (w * 1.06, 0, 0), 0.016, rolo_m, col, 16)
    rolo.scale = (1, 1, 0.75)
    rolo.location = (0, 0, h - 0.004)
    rolo.parent = pai
    rolo2 = OL._cil(nome + "_rolo2", (0, -d * 1.08, 0), (0, d * 1.08, 0), 0.015, rolo_m, col, 16)
    rolo2.scale = (1, 1, 0.75)
    rolo2.location = (0, 0, h - 0.004)
    rolo2.parent = pai
    # a espiga desenhada nas duas faces largas (a câmera de trás da bancada vê a +Y, o inserto vê a -Y): grãos em
    # grade numa gota amarela, com duas folhas verdes
    grao_m = _m(nome + "_grao", "#8a5a10", "#d89a28")
    deco_pai = _vazio(nome + "_deco", col)
    deco_pai.parent = pai
    deco = []
    for lado_f, sy in (("f", -1), ("t", 1)):
        frente = sy * (d * 1.0 + 0.0035)
        # (v8b) espiga grande e de espiga (lia "prediozinho ou bateria com um check verde"): gota alta e arredondada,
        # grãos em fileiras desencontradas, duas folhas de palha compridas subindo pelos lados
        esp = P.caixa(f"{nome}_espiga_{lado_f}", (0, frente, 0.088), (0.046, 0.003, 0.112), amarelo, col)
        bv = esp.modifiers.new("quina", "BEVEL")
        bv.width = 0.021
        bv.segments = 6
        esp.parent = deco_pai
        deco.append(esp)
        for iz in range(7):
            for ix in range(4):
                xg = (ix - 1.5) * 0.0095 + (0.0047 if iz % 2 else 0.0)
                if abs(xg) > 0.017:
                    continue
                g = P.caixa(f"{nome}_g{lado_f}{iz}{ix}", (xg, frente + sy * 0.0020, 0.050 + iz * 0.0118),
                            (0.0062, 0.001, 0.0078), grao_m, col)
                bvg = g.modifiers.new("quina", "BEVEL")
                bvg.width = 0.0025
                bvg.segments = 2
                g.parent = deco_pai
                deco.append(g)
        for j, (sx, ang) in enumerate(((-1, -12), (1, 12))):
            f = P.caixa(f"{nome}_folha{lado_f}{j}", (sx * 0.024, frente + sy * 0.0042, 0.062), (0.014, 0.002, 0.10),
                        verde, col, rot=(0, ang, 0))
            bv = f.modifiers.new("quina", "BEVEL")
            bv.width = 0.0065
            bv.segments = 3
            f.parent = deco_pai
            deco.append(f)
    return {"pai": pai, "corpo": corpo, "base_co": base_co, "rolos": [rolo, rolo2], "altura": h, "w": w, "d": d,
            "deco": deco, "deco_pai": deco_pai}


def saco_estufa(s, f, abre=0.0):
    """Incha o saco (f de 0 a 1: o meio cresce até 18%) e, com `abre` > 0, o rolo da boca desenrola (sobe e some)."""
    me = s["corpo"].data
    h = s["altura"]
    for v, co in zip(me.vertices, s["base_co"]):
        u = co.z / h
        k = 1.0 + 0.14 * f * math.sin(math.pi * min(max(u, 0.0), 1.0))
        v.co = Vector((co.x * k, co.y * k, co.z))
    me.update()
    k_meio = 1.0 + 0.18 * f
    if s.get("deco_pai"):                            # o desenho da espiga acompanha a face que estufa
        s["deco_pai"].scale = (1.0 + 0.12 * f, k_meio, 1.0)
    for rl in s["rolos"]:
        rl.location.z = h - 0.004 + 0.03 * abre
        rl.scale = (1, 1, 0.75 * (1.0 - 0.85 * abre))
        rl.hide_render = abre > 0.9


def flocos(col, n=36, nome="floco", semente=3):
    """Flocos de neve (discos brancos de 5 a 8 mm, chapados, sem traço) para a noite que gela: flocos_em põe cada um
    caindo devagar, balançando de lado, dentro de uma caixa (volta ao alto quando chega embaixo)."""
    mat = _transparente(nome + "_mat", "#f4f8ff", 0.95)
    rnd = random.Random(semente)
    out = []
    for i in range(n):
        o = _esfera(f"{nome}{i}", rnd.uniform(0.0035, 0.0055), mat, col, 8, 6)
        o.visible_shadow = False
        out.append({"o": o, "u": Vector((rnd.random(), rnd.random(), rnd.random())), "fase": rnd.uniform(0, 6.28),
                    "v": rnd.uniform(0.16, 0.28)})
    return out


def flocos_em(lista, q, q0, caixa, fps=24, q1=None):
    """Cada floco cai na caixa (x0, x1, y0, y1, z0, z1) a partir do quadro q0 (antes, e depois de q1, escondido)."""
    x0, x1, y0, y1, z0, z1 = caixa
    for d in lista:
        o = d["o"]
        if q < q0 or (q1 is not None and q >= q1):
            o.hide_render = True
            continue
        o.hide_render = False
        t = (q - q0) / fps
        u = d["u"]
        z = z1 - ((u.z * (z1 - z0) + d["v"] * t) % (z1 - z0))
        x = x0 + u.x * (x1 - x0) + 0.02 * math.sin(d["fase"] + 2.2 * t)
        y = y0 + u.y * (y1 - y0) + 0.015 * math.cos(d["fase"] + 1.7 * t)
        o.location = (x, y, z)


def geada_corrimao(col, centro, comp=0.9, larg=0.11, nome="geada_trilho"):
    """Geada branca em cima do corrimão (cresce do copo para os lados com geada_corrimao_em): o frio da noite visto
    sem precisar de termômetro."""
    mat = _transparente(nome + "_mat", "#f2f6fe", 0.85)          # (v8b) branco chapado, sem mosaico (juiz)
    o = P.caixa(nome, (0, 0, 0), (comp, larg * 1.02, 0.006), mat, col)
    o.location = Vector(centro)
    o.visible_shadow = False
    o.scale = (0.001, 1, 1)
    return o


def geada_corrimao_em(o, f, teto=1.0):
    """(v8b) a geada do corrimão inteira aparece aos poucos (crescendo do copo ela nascia como um retângulo branco
    embaixo dele, "um descanso de copo"); `teto` limita a força (de manhã, mais fraca: o copo branco sumia nela)."""
    o.scale = (1, 1, 1)
    f = max(0.0, min(1.0, f)) * teto
    for nd in o.data.materials[0].node_tree.nodes:
        if nd.name == "forca":
            nd.inputs[1].default_value = f
        elif nd.type == "MIX_SHADER" and not nd.inputs[0].is_linked:
            nd.inputs[0].default_value = 0.85 * f
    o.hide_render = f <= 0.01


def frasco(col, nome="frasco", rachaduras=True):
    """(vidro, 06/12) Balão de vidro de laboratório (corpo redondo de 9 cm e gargalo de 7 cm), transparente, com a
    película seca por dentro (o colódio que deixou o vidro rachar sem se despedaçar: um véu âmbar fino) e, se
    `rachaduras`, as rachaduras em estrela do lado de fora (escondidas até o impacto; o roteiro mostra).
    Origem no centro do corpo; +Z = o gargalo."""
    vidro = _transparente(nome + "_vidro", "#dfeaf8", 0.14)
    veu = _transparente(nome + "_pelicula", "#e8c890", 0.20)
    brilho = OL._m(nome + "_brilho", "#ffffff", "#ffffff")
    pai = _vazio(nome, col)
    r = 0.045
    corpo = _esfera(nome + "_corpo", r, vidro, col, seg=28, anel=18)
    corpo.parent = pai
    corpo.visible_shadow = False
    gargalo = OL._cil(nome + "_gargalo", (0, 0, r * 0.82), (0, 0, r * 0.82 + 0.07), 0.014, vidro, col, 20)
    gargalo.parent = pai
    gargalo.visible_shadow = False
    boca = OL._cil(nome + "_boca", (0, 0, r * 0.82 + 0.066), (0, 0, r * 0.82 + 0.074), 0.017, vidro, col, 20)
    boca.parent = pai
    boca.visible_shadow = False
    pel = _esfera(nome + "_pelicula", r * 0.96, veu, col, seg=24, anel=14)
    pel.parent = pai
    pel.visible_shadow = False
    # o brilho: dois riscos curvos (elipsoides deitados na casca) no alto, à esquerda e na frente (o lado das câmeras,
    # -Y). (1º teste: caixas de 3 mm rodavam junto com o balão e, com ele deitado no chão, viravam dois tracinhos
    # brancos soltos no piso.) `brilhos` guarda a matriz local de cada um: o roteiro mantém o brilho virado para o
    # mundo (só anda com o balão, não gira) — o reflexo é da luz, não do vidro.
    brilhos = []
    # (leitura cega 06/12: o risco comprido com o ponto embaixo lia um "!"; o segundo vai para o lado, pequeno e redondo)
    for k, (d, esc) in enumerate((((-0.52, -0.55, 0.65), (0.0042, 0.0016, 0.0125)),
                                  ((-0.22, -0.72, 0.62), (0.0024, 0.0014, 0.0030)))):
        n = Vector(d).normalized()
        b = _esfera(f"{nome}_brilho{k}", 1.0, brilho, col, seg=12, anel=8)
        q = n.to_track_quat("Y", "Z")
        b.matrix_basis = Matrix.Translation(n * r * 1.004) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((*esc, 1.0))
        b.parent = pai
        b.visible_shadow = False
        brilhos.append((b, b.matrix_basis.copy()))
    rach = []
    if rachaduras:
        tinta = OL._m(nome + "_racha", "#1e2232", "#2a3044")
        # uma estrela de 7 traços quebrados a partir de um ponto do lado (o que bate no chão), cobrindo o meio do corpo
        centro = Vector((r, 0.0, -0.005))
        for k in range(7):
            ang = math.radians(-70 + k * 22)
            comp = 0.022 + 0.008 * ((k * 5) % 3)
            pts = [centro]
            for s in range(1, 4):
                t = s / 3.0
                d = Vector((-0.55 * t, math.cos(ang) * t, math.sin(ang) * t)).normalized()
                p = d * r * 1.004
                p = centro.lerp(p, t) if s < 3 else p
                pts.append((centro + (p - centro) * (comp / r) * 1.6).normalized() * r * 1.006)
            for s in range(len(pts) - 1):
                a_, b_ = pts[s], pts[s + 1]
                seg = OL._cil(f"{nome}_racha{k}_{s}", tuple(a_), tuple(b_), 0.0009, tinta, col, 6)
                seg.parent = pai
                seg.visible_shadow = False
                seg.hide_render = True
                rach.append(seg)
    return {"pai": pai, "raio": r, "rachaduras": rach, "brilhos": brilhos}

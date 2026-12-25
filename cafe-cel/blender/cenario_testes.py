"""Cenários dos dois testes de 10 s da biblioteca do estilo (desenho_em_codigo/testes/), feitos para bater com a régua
da referência (estilo/referencia/regua.md), não com o Levi:
  - ambiente em azuis-jeans dessaturados (#34497b, #293b5d, #61729c, #7b98c9), sombra azul-marinho (#141c2f);
  - UMA luz motivada (janela, porta, sol baixo) que entra em manchas pêssego (#f3b186) de borda dura;
  - pouco marrom (a madeira puxa para o cinza-azulado; no Levi o marrom tomava 31% do quadro e a régua tem ~1%).

    import cenario_testes as CT
    col, pers, cam, info = CT.varanda(cena, pct, hora="noite")    # 1905: varanda da casa (noite ou "manha")
    col, pers, cam, info = CT.laboratorio(cena, pct)               # 1945: laboratório de radar com o magnetron
info["marcas"]: posições no chão e pontos de olhar; info["limites"]: caixa da câmera.

Planta da varanda (metros): x para a direita, y para o fundo (a fachada da casa em y = 2,0), z para cima. O piso da
varanda fica a 0,45 m do quintal, de y 0 a 2; a escada desce no meio da frente; o guarda-corpo corre na frente.
Planta do laboratório: parede do fundo em y = 3,2, janela grande na parede da esquerda (x = -2,4); a bancada com o
magnetron fica encostada no fundo, do lado esquerdo; o chão é de ladrilho.
"""
import math

import bpy
from mathutils import Matrix, Vector

import cenario_alfaiataria as CA
import objetos_levi as OL
import plano_policial as P

_m = CA._m
PISO = 0.0                                    # o piso da varanda é o chão (os pés travam em z = 0)
QUINTAL = -0.45                               # o quintal fica 45 cm abaixo do piso da varanda


FILETE_ANG = 0.0            # borda dura e limpa (com 1,5° a penumbra do Eevee sai pontilhada); o filete é
#                             desenhado na montagem pela máscara de luz (testes_filme "luz", régua E3)


def _base(cena, pct, sol, energia=4.0, angulo=None, nome_sol="sol"):
    angulo = FILETE_ANG if angulo is None else angulo
    col = bpy.data.collections.new("cenario")
    cena.collection.children.link(col)
    paredes = bpy.data.collections.new("paredes_sem_traco")
    cena.collection.children.link(paredes)
    textos = bpy.data.collections.new("textos")
    cena.collection.children.link(textos)
    efeitos = bpy.data.collections.new("efeitos")
    cena.collection.children.link(efeitos)
    s = bpy.data.objects.new(nome_sol, bpy.data.lights.new(nome_sol, "SUN"))
    s.data.energy = energia
    s.data.angle = math.radians(angulo)               # 0 = mancha de borda dura (régua E3)
    if hasattr(s.data, "shadow_filter_radius"):
        s.data.shadow_filter_radius = 0.0
    if hasattr(s.data, "shadow_jitter"):
        s.data.shadow_jitter = False
    if hasattr(s.data, "shadow_maximum_resolution"):
        s.data.shadow_maximum_resolution = 0.0004          # borda dura sem degrau de serrilhado (v3, inserto do saco)
    if hasattr(cena.eevee, "shadow_resolution_scale"):
        cena.eevee.shadow_resolution_scale = 1.0
    s.rotation_euler = Vector(sol).normalized().to_track_quat("-Z", "Y").to_euler()
    cena.collection.objects.link(s)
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
    cam.data.clip_start = 0.02
    cam.data.clip_end = 300
    r = cena.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, pct
    cena.view_settings.view_transform = "Standard"
    cena.eevee.taa_render_samples = 16
    r.image_settings.file_format = "PNG"
    r.use_freestyle = True
    return col, paredes, textos, efeitos, pers, cam, s


def _para_paredes(objs, col, paredes):
    for o in objs:
        o.visible_shadow = True
        if o.name in col.objects:
            col.objects.unlink(o)
        paredes.objects.link(o)


def _emissao(nome, cor, forca=1.0):
    """Material que não recebe luz (céu, lua, vidro aceso): a cor como está."""
    import kit_blender as K
    mat = bpy.data.materials.new(nome)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    emi = nt.nodes.new("ShaderNodeEmission")
    emi.inputs[0].default_value = K.lin(cor)
    emi.inputs[1].default_value = forca
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(emi.outputs[0], out.inputs[0])
    return mat


def _m3(nome, sombra, luz, linhas=None, pontos=None, filete="#e0603e"):
    """Material de dois tons com o filete laranja-avermelhado na borda da mancha de luz (como o chão da referência e o
    `mat_chao` do kit): sombra até 0,42, filete de 0,42 a 0,47, luz depois."""
    mat, nt, emi = P._base(nome)
    # (v4, juiz: com a sombra dura o valor pulava de 0 para a luz cheia e nunca passava pela faixa 0,42-0,47; o chão da
    # manhã, com luz cheia de 0,46, saiu todo vermelho) faixa no pé da rampa + penumbra estreita do sol (FILETE_ANG)
    ramp = P._luz_ramp(nt, [(0.0, sombra), (0.03, filete), (0.10, luz)])
    cor = ramp.outputs[0]
    if linhas:
        cor = P._mix(nt, cor, linhas[2], P._grade(nt, linhas[0], linhas[1]))
    if pontos:
        cor = P._mix(nt, cor, pontos[2], P._pontos(nt, pontos[0], pontos[1]))
    if getattr(P, "PINCEL", False):
        cor = P.pincel(nt, cor, forca=1.0)
    nt.links.new(cor, emi.inputs[0])
    return mat


def _tabuas(nome, sombra, luz, larg=0.11, esp=0.05, cor_linha="#1a2442"):
    """Tábuas de piso ao longo de Y (as frestas seguem X): o "linhas" do kit é grade nos dois sentidos (virava
    ladrilho) e o "listra" soma X+Y (diagonal no chão)."""
    mat, nt, emi = P._base(nome)
    ramp = P._luz_ramp(nt, [(0.0, sombra), (0.03, "#e0603e"), (0.10, luz)])      # (o filete de verdade: montagem)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 1.0 / larg
    nt.links.new(sep.outputs[0], mul.inputs[0])
    fr = nt.nodes.new("ShaderNodeMath")
    fr.operation = "FRACT"
    nt.links.new(mul.outputs[0], fr.inputs[0])
    lt = nt.nodes.new("ShaderNodeMath")
    lt.operation = "LESS_THAN"
    lt.inputs[1].default_value = esp
    nt.links.new(fr.outputs[0], lt.inputs[0])
    cor = P._mix(nt, ramp.outputs[0], cor_linha, lt.outputs[0])
    if getattr(P, "PINCEL", False):
        cor = P.pincel(nt, cor, forca=1.0)
    nt.links.new(cor, emi.inputs[0])
    return mat


def _disco(nome, centro, raio, mat, col, normal=(0, -1, 0), seg=48):
    import bmesh
    me = bpy.data.meshes.new(nome)
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, radius=raio, segments=seg)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(nome, me)
    col.objects.link(o)
    o.data.materials.append(mat)
    o.location = centro
    o.rotation_euler = Vector(normal).to_track_quat("Z", "Y").to_euler()
    return o


def _subdividir(*prefixos, niveis=5):
    """Subdivisão simples (sem mudar a forma) nas peças de face comprida: o Freestyle erra a visibilidade atrás de face
    comprida e desenha por cima dela o traço do que está atrás (corrimão, bancada; achado e testado pelo revisor, v5)."""
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith(prefixos):
            md = o.modifiers.new("faces_curtas", "SUBSURF")
            md.subdivision_type = "SIMPLE"
            md.levels = niveis
            md.render_levels = niveis


def _telhado(nome, base_c, larg, fund, alt, mat, col):
    """Telhado de duas águas (prisma triangular) com a cumeeira ao longo de X, a base em `base_c` (meio)."""
    import bmesh
    x, y, z = base_c
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((-larg / 2, -fund / 2, 0), (larg / 2, -fund / 2, 0), (larg / 2, fund / 2, 0),
                                   (-larg / 2, fund / 2, 0), (-larg / 2 + 0.2, 0, alt), (larg / 2 - 0.2, 0, alt))]
    for f in ((0, 1, 2, 3), (0, 4, 5, 1), (3, 2, 5, 4), (0, 3, 4), (1, 5, 2)):
        bm.faces.new([v[i] for i in f])
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(nome, me)
    col.objects.link(o)
    o.data.materials.append(mat)
    o.location = (x, y, z)
    return o


def _halo(nome, cor, alfa):
    """Halo da lua: a cor clara no meio indo a transparente na borda do disco (degradê radial), sem receber luz."""
    import kit_blender as K
    mat = bpy.data.materials.new(nome)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], ln.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.4
    mr.inputs["From Max"].default_value = 2.2
    mr.inputs["To Min"].default_value = alfa
    mr.inputs["To Max"].default_value = 0.0
    nt.links.new(ln.outputs["Value"], mr.inputs["Value"])
    emi = nt.nodes.new("ShaderNodeEmission")
    emi.inputs[0].default_value = K.lin(cor)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mr.outputs["Result"], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(emi.outputs[0], mix.inputs[2])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(mix.outputs[0], out.inputs[0])
    try:
        mat.surface_render_method = "BLENDED"
    except Exception:
        mat.blend_method = "BLEND"
    return mat


# ===================================================================== 1905: a varanda (o picolé)
VAR_SOL_NOITE = (0.30, -0.95, -0.55)        # a luz de dentro da casa sai pela porta e pela janela para o quintal
VAR_SOL_MANHA = (0.55, 0.62, -0.42)         # sol baixo da manhã, vindo da esquerda-frente
VAR_LIMITES = ((-2.8, 2.8), (-5.0, 1.7), (-0.2, 2.6))


def varanda(cena, pct=40, hora="noite"):
    noite = hora == "noite"
    col, paredes, textos, efeitos, pers, cam, sol = _base(cena, pct, VAR_SOL_NOITE if noite else VAR_SOL_MANHA,
                                                          energia=4.0)
    if noite:
        # noite cobalto (o prompt original: luz salmão/pêssego contra sombra cobalto, lua clara com halo); no
        # primeiro teste a noite azul-marinho dava valor 0,3 (a régua da referência é ~0,5)
        # (juiz 04/12: a noite cobalto da v2 era um azul royal só, saturação 0,60-0,66; a referência usa azul-jeans em
        # três valores, ~0,5)
        pal = {"fachada": ("#3a4c7e", "#e19a70"), "tabua": ("#2f3e66", "#f3b486"), "corrimao": ("#55689a", "#eca878"),
               "quintal": ("#2c3a5e", "#3a4a70"), "escada": ("#34446e", "#e9a676"), "batente": ("#2a3860", "#d89068"),
               "telhado": ("#26324f", "#3a4a72"), "ceu": "#3e5182", "ceu_baixo": "#7486b4", "dentro": "#f5c492",
               "dentro2": "#eaa876", "cerca": ("#26345a", "#34446e")}
    else:
        pal = {"fachada": ("#4a6496", "#a9bfe0"), "tabua": ("#4c5f8c", "#f3c6a0"), "corrimao": ("#3e5282", "#e9c4a4"),
               "quintal": ("#4e6a80", "#9db4a6"), "escada": ("#4a5c88", "#efc29c"), "batente": ("#3c4e7c", "#dfbd9e"),
               "telhado": ("#3e4c74", "#56688f"), "ceu": "#b7cde8", "ceu_baixo": "#e8d8c8", "dentro": "#2a3352",
               "dentro2": "#36406a", "cerca": ("#4a5e74", "#8aa0a8")}
    m = {k: _m("var_" + k, *v) for k, v in pal.items() if isinstance(v, tuple)}
    import kit_blender as K
    # o fundo do mundo é o céu só para a câmera (no chicote ela sobe além do plano do céu e via preto); para a luz o
    # mundo continua preto: céu claro como luz ambiente apagava as sombras da manhã (v3)
    nt = cena.world.node_tree
    lp = nt.nodes.new("ShaderNodeLightPath")
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.inputs[6].default_value = (0, 0, 0, 1)
    mx.inputs[7].default_value = K.lin(pal["ceu"])
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
    nt.links.new(mx.outputs[2], nt.nodes["Background"].inputs[0])
    m["tabua"] = _tabuas("var_tabua", *pal["tabua"], cor_linha="#1a2442" if noite else "#3a4a74")
    m["fachada"] = _m3("var_fachada", *pal["fachada"], linhas=(1.0 / 0.16, 0.035, "#1e2a4e" if noite else "#3c527e"))
    m["telhado"] = _tabuas("var_telhado", *pal["telhado"], larg=0.14, esp=0.07,
                           cor_linha="#18223e" if noite else "#33426a")       # ripas num sentido só (a grade lia malha)
    m["ceu"] = _emissao("var_ceu", pal["ceu"])
    m["ceu_baixo"] = _emissao("var_ceu_baixo", pal["ceu_baixo"])
    m["dentro"] = _emissao("var_dentro", pal["dentro"])
    m["dentro2"] = _emissao("var_dentro2", pal["dentro2"])
    m["lua"] = _emissao("var_lua", "#f4eedb")
    m["halo"] = _emissao("var_halo", "#3e5490")
    m["vidro"] = _m("var_vidro", "#9fb6d8", "#e8f0fa")
    # ---- quintal e céu
    P.plano("quintal", (0, -6, QUINTAL), (40, 20), (0, 0, 0), m["quintal"], col)
    ceu = P.plano("ceu", (0, 16, 8), (60, 30), (90, 0, 0), m["ceu"], col)
    ceu.visible_shadow = False
    baixo = P.plano("ceu_baixo", (0, 15.9, 1.2), (60, 4.0), (90, 0, 0), m["ceu_baixo"], col)
    baixo.visible_shadow = False
    # o céu do lado do quintal (para onde olha quem está na varanda) com a lua e o halo; ao longe, a linha de casas
    # e árvores do outro lado da rua em silhueta (dá o horizonte e a profundidade)
    ceu_f = P.plano("ceu_frente", (0, -16.5, 6), (60, 26), (90, 0, 180), m["ceu"], col)
    ceu_f.visible_shadow = False
    longe = _emissao("var_longe", "#2a3a64" if noite else "#7f97bf")
    longe2 = _emissao("var_longe2", "#24325a" if noite else "#6f88b2")
    acesa = _emissao("var_janela_longe", "#f3b880" if noite else "#9fb2d4")
    # (v3, juiz: as casas eram caixas lisas) casas em silhueta com telhado de duas águas, chaminé e janelinhas acesas,
    # e árvores de copa recortada entre elas
    for k, (x, w_, h_) in enumerate(((-9, 3.0, 2.2), (-5.5, 2.4, 3.0), (-2.2, 3.4, 1.8), (1.4, 2.6, 2.6),
                                     (4.6, 3.2, 2.0), (8.0, 2.8, 2.9))):
        yv = -15.0
        cs = P.caixa(f"casa_longe{k}", (x, yv, QUINTAL + h_ / 2), (w_, 0.3, h_), longe, col)
        tel = _telhado(f"telhado_longe{k}", (x, yv, QUINTAL + h_), w_ + 0.3, 0.34, 0.45 * w_ / 2.5, longe, col)
        ch = P.caixa(f"chamine{k}", (x + w_ * 0.22, yv, QUINTAL + h_ + 0.55), (0.24, 0.24, 0.7), longe, col)
        for o in (cs, tel, ch):
            o.visible_shadow = False
        for j in range(2 if w_ > 2.7 else 1):
            jx = x + (j - 0.5) * w_ * 0.45 if w_ > 2.7 else x - w_ * 0.15
            jw = P.caixa(f"janela_longe{k}{j}", (jx, yv + 0.16, QUINTAL + h_ * 0.55), (0.32, 0.01, 0.42), acesa, col)
            jw.visible_shadow = False
    for k, (x, h_) in enumerate(((-7.2, 2.6), (-3.9, 3.3), (2.9, 2.9), (6.4, 3.6))):
        tr = P.caixa(f"tronco_longe{k}", (x, -14.6, QUINTAL + h_ * 0.3), (0.16, 0.16, h_ * 0.6), longe2, col)
        tr.visible_shadow = False
        for j, (dx, dz, r) in enumerate(((0, 0.75, 0.7), (-0.45, 0.45, 0.5), (0.45, 0.5, 0.55))):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=r * h_ / 3.0, segments=12, ring_count=8,
                                                 location=(x + dx, -14.6, QUINTAL + h_ * dz + h_ * 0.35))
            cp = bpy.context.active_object
            cp.name = f"copa_longe{k}{j}"
            cp.data.materials.append(longe2)
            for c in list(cp.users_collection):
                c.objects.unlink(cp)
            col.objects.link(cp)
            cp.visible_shadow = False
    if noite:
        # sem traço (coleção "efeitos"): a lua chapada clara e o halo em degradê, transparente (juiz: dois discos com
        # contorno não liam como luar)
        lua = _disco("lua", (1.0, -16.2, 3.0), 0.55, m["lua"], efeitos, normal=(0, 1, 0))
        halo = _disco("halo", (1.0, -16.3, 3.0), 2.2, _halo("var_halo", "#9fb0dc", 0.75), efeitos, normal=(0, 1, 0))
        for o in (lua, halo):
            o.visible_shadow = False
    # cerca do vizinho ao fundo dos lados (dá profundidade nos planos abertos)
    for k in range(18):
        x = -7.0 + k * 0.8
        if -3.2 < x < 3.2:
            continue
        P.caixa(f"cerca{k}", (x, 1.0, QUINTAL + 0.6), (0.09, 0.05, 1.2), m["cerca"], col)
    P.caixa("cerca_trav_e", (-5.2, 1.0, QUINTAL + 0.9), (4.0, 0.04, 0.07), m["cerca"], col)
    P.caixa("cerca_trav_d", (5.2, 1.0, QUINTAL + 0.9), (4.0, 0.04, 0.07), m["cerca"], col)
    # ---- a casa: fachada com a porta (x -0,55 a 0,45) e a janela (x 1,0 a 1,9)
    Y = 2.0
    H = 2.95                                  # topo da fachada visível (acima, o telhado da varanda)
    Z0 = QUINTAL
    porta = (-0.55, 0.45, PISO, PISO + 2.1)
    jan = (0.95, 2.05, PISO + 0.8, PISO + 2.05)            # maior: mais luz pêssego no quadro (juiz)
    pecas = []
    pecas.append(P.caixa("fach_esq", ((-3.0 + porta[0]) / 2, Y, (Z0 + H) / 2), (porta[0] + 3.0, 0.2, H - Z0),
                         m["fachada"], col))
    pecas.append(P.caixa("fach_meio_t", ((porta[0] + porta[1]) / 2, Y, (porta[3] + H) / 2),
                         (porta[1] - porta[0], 0.2, H - porta[3]), m["fachada"], col))
    pecas.append(P.caixa("fach_meio_b", ((porta[0] + porta[1]) / 2, Y, (Z0 + PISO) / 2),
                         (porta[1] - porta[0], 0.2, PISO - Z0), m["fachada"], col))
    pecas.append(P.caixa("fach_entre", ((porta[1] + jan[0]) / 2, Y, (Z0 + H) / 2), (jan[0] - porta[1], 0.2, H - Z0),
                         m["fachada"], col))
    pecas.append(P.caixa("fach_jan_b", ((jan[0] + jan[1]) / 2, Y, (Z0 + jan[2]) / 2), (jan[1] - jan[0], 0.2, jan[2] - Z0),
                         m["fachada"], col))
    pecas.append(P.caixa("fach_jan_t", ((jan[0] + jan[1]) / 2, Y, (jan[3] + H) / 2), (jan[1] - jan[0], 0.2, H - jan[3]),
                         m["fachada"], col))
    pecas.append(P.caixa("fach_dir", ((jan[1] + 3.0) / 2, Y, (Z0 + H) / 2), (3.0 - jan[1], 0.2, H - Z0),
                         m["fachada"], col))
    _para_paredes(pecas, col, paredes)
    # dentro da casa: a sala acesa (o que se vê pela porta e pela janela); de manhã, escura (contra o sol de fora)
    dentro = P.caixa("dentro_fundo", (0.6, Y + 2.4, 1.6), (5.0, 0.1, 3.2), m["dentro"], col)
    dentro2 = P.caixa("dentro_chao", (0.6, Y + 1.2, PISO - 0.01), (5.0, 2.4, 0.02), m["dentro2"], col)
    for o in (dentro, dentro2):
        o.visible_shadow = False
    # a folha da porta, aberta para dentro
    folha = P.caixa("porta_folha", (porta[0] + 0.03, Y + 0.5, (porta[2] + porta[3]) / 2), (0.05, 0.98, 2.08),
                    m["batente"], col)                # aberta a 90° (para dentro): o vão inteiro aceso
    for k, (x0, x1) in enumerate(((porta[0], porta[0]), (porta[1], porta[1]))):
        P.caixa(f"batente{k}", (x0, Y - 0.11, (porta[2] + porta[3]) / 2), (0.1, 0.06, porta[3] - porta[2]),
                m["batente"], col)
    P.caixa("batente_t", ((porta[0] + porta[1]) / 2, Y - 0.11, porta[3]), (porta[1] - porta[0] + 0.1, 0.06, 0.1),
            m["batente"], col)
    # janela: caixilho e cruz
    P.caixa("jan_caix_t", ((jan[0] + jan[1]) / 2, Y - 0.11, jan[3]), (jan[1] - jan[0] + 0.1, 0.07, 0.08),
            m["batente"], col)
    P.caixa("jan_caix_b", ((jan[0] + jan[1]) / 2, Y - 0.13, jan[2]), (jan[1] - jan[0] + 0.16, 0.12, 0.06),
            m["batente"], col)
    for x in (jan[0], (jan[0] + jan[1]) / 2, jan[1]):
        P.caixa(f"jan_mon{x:.2f}", (x, Y - 0.11, (jan[2] + jan[3]) / 2), (0.05, 0.05, jan[3] - jan[2]), m["batente"], col)
    P.caixa("jan_trav", ((jan[0] + jan[1]) / 2, Y - 0.11, (jan[2] + jan[3]) / 2), (jan[1] - jan[0], 0.05, 0.05),
            m["batente"], col)
    # ---- o piso da varanda, a escada e o guarda-corpo
    P.caixa("piso", (0, Y / 2, (QUINTAL + PISO) / 2), (6.0, Y + 0.1, PISO - QUINTAL), m["tabua"], col)
    for k in range(2):                                         # 2 degraus, no meio da frente (x -0,55 a 0,55)
        topo_d = PISO - (k + 1) * (PISO - QUINTAL) / 3
        P.caixa(f"degrau{k}", (0, -0.16 - 0.28 * k, (QUINTAL + topo_d) / 2), (1.1, 0.28, topo_d - QUINTAL),
                m["escada"], col)
    trilho_z = PISO + 0.82
    for x in [-2.9 + 0.32 * k for k in range(19)]:
        if -0.62 < x < 0.62:
            continue
        # (v5) termina embaixo do corrimão, sem entrar nele (peças que se cruzam confundem a visibilidade do traço)
        P.caixa(f"balaustre{x:.2f}", (x, 0.06, PISO + 0.39), (0.05, 0.05, 0.78), m["corrimao"], col)
    for s in (-1, 1):
        P.caixa(f"corrimao{s}", (s * 1.78, 0.06, trilho_z), (2.3, 0.11, 0.07), m["corrimao"], col)
        P.caixa(f"poste{s}", (s * 0.63, 0.06, (PISO + 2.3) / 2), (0.12, 0.12, 2.3 - PISO + 0.02), m["corrimao"], col)
        P.caixa(f"poste_canto{s}", (s * 2.9, 0.06, (PISO + 2.3) / 2), (0.12, 0.12, 2.3 - PISO + 0.02),
                m["corrimao"], col)
    teto = P.caixa("teto_varanda", (0, 1.0, 2.35), (6.2, 2.4, 0.1), m["telhado"], col)
    viga = P.caixa("viga_varanda", (0, 0.06, 2.27), (6.0, 0.14, 0.14), m["corrimao"], col)
    teto.visible_shadow = True
    viga.visible_shadow = True
    _subdividir("corrimao", "balaustre", "poste", "piso", "viga")
    marcas = {"frank": (0.95, 0.75), "mae": (-0.05, 1.72), "corrimao_copo": Vector((1.45, 0.06, trilho_z + 0.035)),
              "porta": Vector((-0.05, Y, PISO + 1.3)), "lua": Vector((2.6, 15.6, 7.2))}
    return col, pers, cam, {"marcas": marcas, "limites": VAR_LIMITES, "textos": textos, "efeitos": efeitos,
                            "piso": PISO, "trilho_z": trilho_z, "porta_folha": folha, "sol": sol}


# ===================================================================== 1945: o laboratório (o micro-ondas)
LAB_SOL = (0.62, -0.35, -0.70)              # sol mais alto pela janela da esquerda (juiz 04/12), para a frente da sala:
#                                             acende o rosto de quem olha a bancada (a câmera fica atrás dela)
LAB_LIMITES = ((-2.2, 2.6), (-1.2, 3.0), (0.4, 2.8))


def laboratorio(cena, pct=40):
    col, paredes, textos, efeitos, pers, cam, sol = _base(cena, pct, LAB_SOL, energia=4.0)
    m = {
        "parede": _m3("lab_parede", "#34497a", "#f0b48a"),
        "rodape": _m("lab_rodape", "#1e2c4c", "#c98e6a"),
        "chao": _m3("lab_chao", "#34466e", "#f2b688", linhas=(1.0 / 0.3, 0.025, "#1c2848")),
        "teto": _m("lab_teto", "#3a4a72", "#4a5a86", linhas=(1.0 / 0.6, 0.02, "#1e2a48"), pontos=(50, 0.17, "#25335a")),     # (pontos de ~5 px a 2 m, como no 030.5s)
        "metal": _m("lab_metal", "#4a5a7c", "#d9c2b0"),
        "metal_escuro": _m("lab_metal_esc", "#1c2438", "#4a5674"),
        "bancada": _m3("lab_bancada", "#3e507a", "#e8b896"),
        "tampo": _m3("lab_tampo", "#46587f", "#efc09a"),
        "cobre": _m("lab_cobre", "#7a3e2a", "#e08a5a"),
        "papel": _m("lab_papel", "#c9b89a", "#f4e8d0"),
        "vidro": _m("lab_vidro", "#9fb6d8", "#e8f0fa"),
        "mostrador": _m("lab_mostrador", "#d8d0bc", "#f6f0e2"),
        "fio": _m("lab_fio", "#141c30", "#232c44"),
        "caixa": _m("lab_caixa", "#3c4c74", "#cfae96"),
    }
    m["ceu"] = _emissao("lab_ceu", "#f6dcc0")
    m["tubo"] = _emissao("lab_tubo", "#ff9a52", 1.0)
    m["lampada"] = _emissao("lab_lampada", "#fff2d6", 1.0)
    ALT = 3.0
    FUNDO = 3.2
    ESQ = -2.4
    DIR = 2.8
    JAN = (0.2, 2.2, 0.9, 2.3)                # y0, y1, z0, z1 na parede da esquerda
    P.plano("chao", (0.2, 0.5, 0), (5.6, 6.0), (0, 0, 0), m["chao"], col)
    teto = P.plano("teto", (0.2, 0.5, ALT), (5.6, 6.0), (180, 0, 0), m["teto"], col)
    teto.visible_shadow = False
    pf = [P.caixa("parede_fundo", (0.2, FUNDO, ALT / 2), (DIR - ESQ, 0.16, ALT), m["parede"], col),
          P.caixa("parede_dir", (DIR, 0.5, ALT / 2), (0.16, 6.0, ALT), m["parede"], col)]
    y0, y1, z0, z1 = JAN
    pe = [P.caixa("parede_esq_a", (ESQ, (-2.5 + y0) / 2, ALT / 2), (0.16, y0 + 2.5, ALT), m["parede"], col),
          P.caixa("parede_esq_b", (ESQ, (y1 + FUNDO) / 2, ALT / 2), (0.16, FUNDO - y1, ALT), m["parede"], col),
          P.caixa("parede_esq_baixo", (ESQ, (y0 + y1) / 2, z0 / 2), (0.16, y1 - y0, z0), m["parede"], col),
          P.caixa("parede_esq_cima", (ESQ, (y0 + y1) / 2, (z1 + ALT) / 2), (0.16, y1 - y0, ALT - z1), m["parede"], col)]
    # parede da frente (a câmera atrás da bancada olha para ela): porta, quadro-negro com o desenho do radar, relógio
    FRENTE = -1.35
    PORTA_X = (1.55, 2.45)
    pfr = [P.caixa("parede_frente_a", ((ESQ + PORTA_X[0]) / 2, FRENTE, ALT / 2), (PORTA_X[0] - ESQ, 0.16, ALT),
                   m["parede"], col),
           P.caixa("parede_frente_b", ((PORTA_X[1] + DIR) / 2, FRENTE, ALT / 2), (DIR - PORTA_X[1], 0.16, ALT),
                   m["parede"], col),
           P.caixa("parede_frente_c", (sum(PORTA_X) / 2, FRENTE, (2.2 + ALT) / 2), (PORTA_X[1] - PORTA_X[0], 0.16,
                                                                                   ALT - 2.2), m["parede"], col)]
    _para_paredes(pf + pe + pfr, col, paredes)
    P.caixa("porta_lab", (sum(PORTA_X) / 2, FRENTE + 0.02, 1.1), (PORTA_X[1] - PORTA_X[0] - 0.04, 0.05, 2.18),
            m["metal_escuro"], col)
    P.caixa("porta_lab_vidro", (sum(PORTA_X) / 2, FRENTE + 0.05, 1.55), (0.45, 0.02, 0.5), m["vidro"], col)
    quadro_m = _m("lab_quadro", "#1e3a34", "#2e5248")
    giz = _m("lab_giz", "#c8d0cc", "#eef2ee")
    P.caixa("quadro_negro", (-0.55, FRENTE + 0.09, 1.55), (1.7, 0.03, 0.95), quadro_m, col)
    P.caixa("quadro_moldura", (-0.55, FRENTE + 0.08, 1.55), (1.78, 0.02, 1.03), m["metal_escuro"], col)
    # (v8) sem as ondas em giz: confundiam com as ondas da máquina (o "(((" de verdade); só contas e um esquema
    for k in range(6):
        P.caixa(f"giz_conta_e{k}", (-1.05 + 0.05 * (k % 2), FRENTE + 0.11, 1.85 - 0.11 * k), (0.34 - 0.04 * (k % 3), 0.005,
                0.012), giz, col)
    for k, (x, z) in enumerate(((-0.15, 1.85), (0.05, 1.7), (-0.05, 1.45), (0.15, 1.3))):
        P.caixa(f"giz_conta{k}", (x, FRENTE + 0.11, z), (0.22 - 0.03 * k, 0.005, 0.012), giz, col)
    OL._cil("relogio_lab", (1.0, FRENTE + 0.09, 2.3), (1.0, FRENTE + 0.12, 2.3), 0.16, m["mostrador"], col, 32)
    OL._cil("relogio_lab_aro", (1.0, FRENTE + 0.085, 2.3), (1.0, FRENTE + 0.1, 2.3), 0.18, m["metal_escuro"], col, 32)
    ceu = P.plano("ceu_lab", (ESQ - 3.0, 1.2, 1.6), (8, 6), (90, 0, 90), m["ceu"], col)
    ceu.visible_shadow = False
    for k in range(4):                                           # caixilho da janela
        y = y0 + k * (y1 - y0) / 3
        P.caixa(f"lab_jan_m{k}", (ESQ + 0.02, y, (z0 + z1) / 2), (0.06, 0.05, z1 - z0), m["metal_escuro"], col)
    for z in (z0, (z0 + z1) / 2, z1):
        P.caixa(f"lab_jan_t{z:.2f}", (ESQ + 0.02, (y0 + y1) / 2, z), (0.06, y1 - y0 + 0.05, 0.05), m["metal_escuro"], col)
    for nome_, (cx, cy, sx, sy) in {"rod_fundo": (0.2, FUNDO - 0.09, DIR - ESQ, 0.02),
                                    "rod_dir": (DIR - 0.09, 0.5, 0.02, 6.0)}.items():
        P.caixa(nome_, (cx, cy, 0.06), (sx, sy, 0.12), m["rodape"], col)
    # ---- a bancada é uma ilha no meio da sala (a câmera pode ficar atrás dela e ver o rosto de quem olha o
    # magnetron); o gabinete na ponta esquerda, a corneta apontando para a direita ao longo do tampo, e o lugar do
    # saco de milho na frente da boca dela, perto da beira de quem fica em pé
    BX, BY, BZ = -0.3, 1.75, 0.92             # meio da bancada (tampo a 0,92 m), de y 1,35 a 2,15
    P.caixa("bancada_tampo", (BX, BY, BZ - 0.025), (2.4, 0.8, 0.05), m["tampo"], col)
    P.caixa("bancada_corpo", (BX, BY, (BZ - 0.05) / 2), (2.3, 0.7, BZ - 0.05), m["bancada"], col)
    for k in range(3):
        for lado in (-1, 1):
            yy = BY + lado * 0.36
            P.caixa(f"gaveta{k}{lado}", (BX - 0.75 + 0.75 * k, yy, 0.62), (0.62, 0.02, 0.22), m["metal"], col)
    # (v8, 04/12) a máquina do radar redesenhada para ler sozinha (leitura cega da v7: azul na parede azul, "não sei o
    # que ela é nem se está ligada"): gabinete creme com frisos pretos, prato de antena creme com a corneta de cobre no
    # meio, válvula laranja em cima que acende, alavanca de bola vermelha na lateral e a placa amarela de aviso. O prato
    # aponta para a frente e para a direita, para o lugar do saco na frente do Percy (as ondas passam por ele também).
    import objetos_testes as OT
    creme = _m("lab_creme", "#b3a283", "#f8eed6")
    preto = _m("lab_preto", "#141016", "#34323e")
    cobre = _m("lab_cobre2", "#8a4a22", "#f2a05a")
    amarelo = _m("lab_aviso", "#b88a10", "#ffd23a")
    GX, GY = BX - 0.75, BY + 0.10             # o gabinete (frente em y 1,60; lateral +X em x -0,65)
    P.caixa("gabinete", (GX, GY, BZ + 0.45), (0.8, 0.5, 0.9), creme, col)
    P.caixa("gabinete_topo", (GX, GY, BZ + 0.92), (0.85, 0.55, 0.05), preto, col)
    P.caixa("gabinete_pe", (GX, GY, BZ + 0.025), (0.83, 0.53, 0.05), preto, col)
    for k in range(4):                         # grade de ventilação na frente
        P.caixa(f"grade{k}", (GX - 0.12, GY - 0.252, BZ + 0.58 + 0.05 * k), (0.40, 0.008, 0.018), preto, col)
    # painel de trás (o que a câmera atrás da bancada vê): janelinha acesa e dois mostradores
    yp = GY + 0.255
    P.caixa("janelinha1", (GX - 0.15, yp + 0.003, BZ + 0.62), (0.26, 0.01, 0.16), m["tubo"], col)
    P.caixa("janelinha_aro1", (GX - 0.15, yp, BZ + 0.62), (0.3, 0.008, 0.2), preto, col)
    for k, dx in enumerate((0.10, 0.27)):
        OL._cil(f"mostrador1{k}", (GX + dx, yp, BZ + 0.62), (GX + dx, yp + 0.012, BZ + 0.62), 0.065, m["mostrador"],
                col, 32)
        OL._cil(f"mostrador1{k}_aro", (GX + dx, yp - 0.002, BZ + 0.62), (GX + dx, yp + 0.008, BZ + 0.62), 0.075, preto,
                col, 32)
        P.caixa(f"ponteiro1{k}", (GX + dx, yp + 0.016, BZ + 0.63), (0.004, 0.004, 0.055), m["fio"], col,
                rot=(0, 25 - 50 * k, 0))
    for k in range(5):
        P.caixa(f"botao1{k}", (GX - 0.28 + 0.12 * k, yp + 0.004, BZ + 0.3), (0.05, 0.02, 0.05), preto, col)
    # lateral +X: janelinha acesa em cima, a placa de aviso e a alavanca na parte da frente
    xp = GX + 0.40
    P.caixa("janelinha_x", (xp + 0.006, GY + 0.12, BZ + 0.74), (0.01, 0.20, 0.12), m["tubo"], col)
    P.caixa("janelinha_x_aro", (xp + 0.003, GY + 0.12, BZ + 0.74), (0.008, 0.24, 0.16), preto, col)
    av = P.caixa("aviso", (xp + 0.004, GY - 0.10, BZ + 0.74), (0.006, 0.11, 0.11), amarelo, col, rot=(45, 0, 0))
    P.caixa("aviso_aro", (xp + 0.002, GY - 0.10, BZ + 0.74), (0.005, 0.13, 0.13), preto, col, rot=(45, 0, 0))
    for k, (dy, dz, ang) in enumerate(((0.008, 0.016, 25), (-0.006, -0.014, 25))):      # o raio do aviso
        P.caixa(f"aviso_raio{k}", (xp + 0.009, GY - 0.10 + dy, BZ + 0.74 + dz), (0.004, 0.012, 0.036), preto, col,
                rot=(ang, 0, 0))
    alav = OT.alavanca(col)
    PIVO = Vector((xp, GY - 0.13, BZ + 0.42))
    alav["pai"].location = PIVO
    # a válvula em cima (vidro com o filamento laranja, que acende com a alavanca)
    OL._cil("valvula_base", (GX - 0.18, GY, BZ + 0.945), (GX - 0.18, GY, BZ + 0.99), 0.075, preto, col, 24)
    vid = OL._cil("valvula_vidro", (GX - 0.18, GY, BZ + 0.99), (GX - 0.18, GY, BZ + 1.17), 0.06, m["vidro"], col, 24)
    vid.visible_shadow = False
    OL._cil("valvula_filamento", (GX - 0.18, GY, BZ + 1.00), (GX - 0.18, GY, BZ + 1.15), 0.035, m["tubo"], col, 16)
    # o prato da antena: parabolóide creme (por dentro um tom mais escuro), aro preto, braço até a lateral e a corneta
    # de cobre na frente do centro
    PRATO = Vector((xp + 0.16, GY + 0.15, BZ + 0.22))     # (v8b) mais baixo e atrás: não esconde a mão na alavanca
    ALVO_SACO = Vector((BX + 0.10, BY - 0.25, BZ))          # na frente do Percy, ao alcance da mão direita
    eixo = (ALVO_SACO + Vector((0, 0, 0.085)) - PRATO).normalized()
    import bmesh
    me = bpy.data.meshes.new("prato")
    bm = bmesh.new()
    R_, F_ = 0.17, 0.06
    aneis = []
    for i in range(9):
        r = R_ * i / 8
        z = F_ * (r / R_) ** 2
        if i == 0:
            aneis.append([bm.verts.new((0, 0, 0))])
            continue
        aneis.append([bm.verts.new((r * math.cos(2 * math.pi * k / 40), r * math.sin(2 * math.pi * k / 40), z))
                      for k in range(40)])
    for k in range(40):
        bm.faces.new((aneis[0][0], aneis[1][k], aneis[1][(k + 1) % 40]))
    for a_, b_ in zip(aneis[1:-1], aneis[2:]):
        for k in range(40):
            bm.faces.new((a_[k], b_[k], b_[(k + 1) % 40], a_[(k + 1) % 40]))
    bm.to_mesh(me)
    bm.free()
    prato = bpy.data.objects.new("prato", me)
    col.objects.link(prato)
    # por dentro (a concha, virada para o saco) um tom mais escuro e frio: lê como côncavo; por fora, creme
    prato.data.materials.append(_m("lab_prato_dentro", "#8f877a", "#e2d8c4"))   # (v8b) menos escuro: "mudou de cor"
    prato.data.materials.append(creme)
    sp = prato.modifiers.new("espessura", "SOLIDIFY")
    sp.thickness = 0.012
    sp.material_offset = 1
    sp.material_offset_rim = 1
    for pl in prato.data.polygons:
        pl.use_smooth = True
    # +Z do prato = o eixo (a boca do parabolóide abre para +Z)
    q_ = Vector((0, 0, 1)).rotation_difference(eixo)
    prato.matrix_world = Matrix.Translation(PRATO) @ q_.to_matrix().to_4x4()
    # o aro é um anel (v8: o cilindro fechado tampava a boca do prato e ele lia como um disco preto)
    bpy.ops.mesh.primitive_torus_add(major_radius=R_ + 0.004, minor_radius=0.011, major_segments=48, minor_segments=10,
                                     location=PRATO + eixo * F_)
    aro = bpy.context.active_object
    aro.name = "prato_aro"
    aro.rotation_mode = "QUATERNION"
    aro.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(eixo)
    aro.data.materials.append(preto)
    OL._para(aro, col)
    OL._cil("prato_cubo", PRATO - eixo * 0.06, PRATO + eixo * 0.01, 0.05, preto, col, 20)
    OL._cil("prato_braco", PRATO - eixo * 0.03, Vector((xp + 0.005, PRATO.y, PRATO.z)), 0.022, preto, col, 12)
    for k in range(3):                         # três hastes seguram a corneta na frente do centro
        a_ = 2 * math.pi * k / 3
        u = eixo.orthogonal().normalized()
        v_ = eixo.cross(u).normalized()
        borda = PRATO + eixo * (F_ * 0.9) + (u * math.cos(a_) + v_ * math.sin(a_)) * (R_ * 0.92)
        OL._cil(f"prato_haste{k}", borda, PRATO + eixo * 0.16, 0.005, preto, col, 8)
    OL._cil("corneta2", PRATO + eixo * 0.14, PRATO + eixo * 0.20, 0.03, cobre, col, 16)
    OL._cil("corneta2_boca", PRATO + eixo * 0.19, PRATO + eixo * 0.205, 0.042, cobre, col, 16)
    BOCA_ONDA = PRATO + eixo * 0.21
    alvo_milho = ALVO_SACO
    # (v8b) sem os cabos: na câmera de trás eles cruzavam os mostradores (juiz)
    # ---- prateleira na parede do fundo com caixas e válvulas; um quadro de avisos; luminária pendente
    P.caixa("prateleira", (0.9, FUNDO - 0.2, 1.75), (1.6, 0.3, 0.04), m["metal"], col)
    for k in range(5):
        P.caixa(f"pcaixa{k}", (0.3 + 0.3 * k, FUNDO - 0.2, 1.77 + 0.09 + 0.03 * (k % 2)), (0.22, 0.22, 0.18 + 0.06 * (k % 2)),
                m["caixa"], col)
    for k in range(3):
        OL._cil(f"valvula{k}", (0.35 + 0.5 * k, FUNDO - 0.2, 1.77), (0.35 + 0.5 * k, FUNDO - 0.2, 1.97), 0.05,
                m["vidro"], col, 24)
    P.caixa("quadro_avisos", (1.6, FUNDO - 0.09, 1.25), (0.8, 0.02, 0.55), m["papel"], col)
    for k in range(4):
        P.caixa(f"aviso{k}", (1.35 + 0.18 * k, FUNDO - 0.1, 1.3 - 0.06 * (k % 2)), (0.14, 0.01, 0.2), m["mostrador"], col)
    OL._cil("pendente_fio", (0.2, 1.4, ALT), (0.2, 1.4, 2.35), 0.006, m["fio"], col, 8)
    OL._cil("pendente", (0.2, 1.4, 2.35), (0.2, 1.4, 2.22), 0.16, m["metal_escuro"], col, 32)
    lamp = _disco("lampada", (0.2, 1.4, 2.215), 0.1, m["lampada"], col, normal=(0, 0, -1))
    lamp.visible_shadow = False
    _subdividir("bancada_tampo", "bancada_corpo")
    # (v8) o Percy 4 cm mais longe da quina do gabinete e 3 cm do tampo (os dedos entravam nos dois)
    marcas = {"percy": (BX - 0.06, 1.17), "milho": alvo_milho, "prato": PRATO, "prato_eixo": eixo,
              "boca_onda": BOCA_ONDA, "alavanca": PIVO, "janelinha": Vector((xp, GY + 0.12, BZ + 0.74)),
              "valvula": Vector((GX - 0.18, GY, BZ + 1.08)),
              "bancada_z": BZ, "bancada_y": (BY - 0.4, BY + 0.4), "bancada_x": (BX - 1.2, BX + 1.2)}
    return col, pers, cam, {"marcas": marcas, "limites": LAB_LIMITES, "textos": textos, "efeitos": efeitos,
                            "sol": sol, "alavanca": alav, "tubo_mat": m["tubo"]}

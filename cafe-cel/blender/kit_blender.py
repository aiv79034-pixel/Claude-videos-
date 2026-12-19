"""Kit de modelagem e desenho no Blender (rodar dentro do Blender, sem interface).

Técnica
- Modelagem por blocos: primitivas (elipsoides, cápsulas) viram UMA malha por remesh de voxel e são alisadas,
  o que funde as junções como argila (pescoço com mandíbula, nariz com o rosto). Detalhe (olho, sobrancelha,
  bigode, boca) entra como peça própria com material próprio.
- Material de desenho: duas cores de borda dura (luz e sombra) pelo Shader to RGB + rampa constante.
- Tinta: Freestyle com dois conjuntos de linha — contorno de fora grosso, linhas de dentro finas — e ponta fina.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector


def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c] + [1.0]


def limpar():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


# ------------------------------------------------------------ blocos

def _elipsoide(bm, centro, escala, rot=(0, 0, 0), seg=40):
    M = Matrix.Translation(Vector(centro)) @ (Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") @
                                              Matrix.Rotation(rot[0], 4, "X")) @ Matrix.Diagonal((*escala, 1.0))
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1.0, matrix=M)


def _capsula(bm, a, b, r1, r2=None, seg=32):
    a, b = Vector(a), Vector(b)
    r2 = r1 if r2 is None else r2
    eixo = b - a
    L = eixo.length
    q = Vector((0, 0, 1)).rotation_difference(eixo.normalized())
    M = Matrix.Translation((a + b) / 2) @ q.to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=L, matrix=M)
    for c, r in ((a, r1), (b, r2)):
        bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r, matrix=Matrix.Translation(c))


def esculpir(nome, blocos, voxel=0.018, alisar=0.6, passos=24, sub=1, cena=None):
    """blocos: lista de ('e', centro, escala, rot) ou ('c', a, b, r1, r2). Devolve um objeto de malha única,
    fundida e alisada (as junções viram curvas suaves, como argila)."""
    cena = cena or bpy.context.scene
    bm = bmesh.new()
    for b in blocos:
        if b[0] == "e":
            _elipsoide(bm, b[1], b[2], b[3] if len(b) > 3 else (0, 0, 0))
        else:
            _capsula(bm, b[1], b[2], b[3], b[4] if len(b) > 4 else None)
    me = bpy.data.meshes.new(nome + "_bruto")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(nome, me)
    cena.collection.objects.link(obj)
    rem = obj.modifiers.new("remesh", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = voxel
    if alisar > 0:
        lis = obj.modifiers.new("alisa", "SMOOTH")
        lis.factor = alisar
        lis.iterations = passos
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    novo = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    obj.modifiers.clear()
    velho = obj.data
    obj.data = novo
    bpy.data.meshes.remove(velho)
    for p in novo.polygons:
        p.use_smooth = True
    if sub:
        s = obj.modifiers.new("sub", "SUBSURF")
        s.levels = s.render_levels = sub
    return obj


def peca(nome, blocos, cena=None, sub=1):
    """Peça de detalhe sem fundir (olho, sobrancelha, bigode): primitivas juntas numa malha só."""
    cena = cena or bpy.context.scene
    bm = bmesh.new()
    for b in blocos:
        if b[0] == "e":
            _elipsoide(bm, b[1], b[2], b[3] if len(b) > 3 else (0, 0, 0), seg=28)
        else:
            _capsula(bm, b[1], b[2], b[3], b[4] if len(b) > 4 else None, seg=20)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(nome, me)
    cena.collection.objects.link(obj)
    if sub:
        s = obj.modifiers.new("sub", "SUBSURF")
        s.levels = s.render_levels = sub
    return obj


# ------------------------------------------------------------ material e tinta

def material_desenho(nome, cor_luz, cor_sombra=None, limite=0.45):
    """Duas cores chapadas com borda dura. Sem cor de sombra = uma cor só (chapado)."""
    mat = bpy.data.materials.new(nome)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    emi = nt.nodes.new("ShaderNodeEmission")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if cor_sombra:
        dif = nt.nodes.new("ShaderNodeBsdfDiffuse")
        s2r = nt.nodes.new("ShaderNodeShaderToRGB")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "CONSTANT"
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = lin(cor_sombra)
        ramp.color_ramp.elements[1].position = limite
        ramp.color_ramp.elements[1].color = lin(cor_luz)
        nt.links.new(dif.outputs[0], s2r.inputs[0])
        nt.links.new(s2r.outputs[0], ramp.inputs[0])
        nt.links.new(ramp.outputs[0], emi.inputs[0])
    else:
        emi.inputs[0].default_value = lin(cor_luz)
    nt.links.new(emi.outputs[0], out.inputs[0])
    return mat


def vestir(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


def _ponta(estilo, minimo=0.25):
    mod = estilo.thickness_modifiers.new("ponta", "ALONG_STROKE")
    mod.mapping = "CURVE"
    mod.blend = "MULTIPLY"
    c = mod.curve.curves[0]
    c.points[0].location = (0.0, minimo)
    c.points[1].location = (1.0, minimo)
    c.points.new(0.12, 1.0)
    c.points.new(0.88, 1.0)
    mod.curve.update()


def tinta(cena, cor="#141016", fora=6.0, dentro=3.2, vinco=135.0):
    """Freestyle: contorno de fora grosso, silhueta interna e vincos finos, as duas com ponta fina."""
    r = cena.render
    r.use_freestyle = True
    r.line_thickness_mode = "ABSOLUTE"
    vl = cena.view_layers[0]
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(vinco)
    while fs.linesets:
        fs.linesets.remove(fs.linesets[0])
    for nome, esp, sel in (("fora", fora, "fora"), ("dentro", dentro, "dentro")):
        ls = fs.linesets.new(nome)
        ls.select_by_visibility = True
        ls.select_by_edge_types = True
        ls.select_silhouette = sel == "dentro"
        ls.select_border = sel == "dentro"
        ls.select_crease = sel == "dentro"
        ls.select_external_contour = sel == "fora"
        ls.linestyle = bpy.data.linestyles.new("tinta_" + nome)
        ls.linestyle.color = lin(cor)[:3]
        ls.linestyle.thickness = esp
        ls.linestyle.caps = "ROUND"
        _ponta(ls.linestyle, 0.35 if sel == "fora" else 0.15)


def camera(cena, alvo=(0, 0, 0), guinada=0.0, inclinacao=0.0, dist=10.0, lente=85.0, altura=0.0):
    """Câmera em volta do alvo. guinada 0 = de frente (o modelo olha para -y), positiva = gira para a direita."""
    cam = cena.camera
    if cam is None:
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        cena.collection.objects.link(cam)
        cena.camera = cam
    cam.data.lens = lente
    a = Vector(alvo)
    d = Vector((math.sin(guinada) * math.cos(inclinacao), -math.cos(guinada) * math.cos(inclinacao), math.sin(inclinacao)))
    cam.location = a + d * dist + Vector((0, 0, altura))
    direcao = a - cam.location
    cam.rotation_euler = direcao.to_track_quat("-Z", "Y").to_euler()
    return cam


def luz_sol(cena, rot=(55, 0, -45), energia=3.0):
    sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
    sol.data.energy = energia
    sol.rotation_euler = tuple(math.radians(x) for x in rot)
    cena.collection.objects.link(sol)
    return sol


def fundo(cena, cor):
    m = bpy.data.worlds.new("mundo")
    m.use_nodes = True
    m.node_tree.nodes["Background"].inputs[0].default_value = lin(cor)
    cena.world = m


def configurar_render(cena, w=1080, h=1920, pct=100, transparente=False):
    r = cena.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, pct
    r.film_transparent = transparente
    cena.view_settings.view_transform = "Standard"
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA" if transparente else "RGB"


def renderizar(cena, caminho):
    cena.render.filepath = caminho
    bpy.ops.render.render(write_still=True)


# ------------------------------------------------------------ detalhe grudado na pele

def na_pele(obj, x, z, recuo=0.0):
    """Lança um raio de frente (de -y para +y) na malha avaliada e devolve (ponto, normal) na pele, em
    coordenadas do mundo. recuo afasta o ponto ao longo da normal (negativo = afunda)."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    inv = ev.matrix_world.inverted()
    o = inv @ Vector((x, -10.0, z))
    d = (inv.to_3x3() @ Vector((0, 1, 0))).normalized()
    ok, loc, nor, _ = ev.ray_cast(o, d)
    if not ok:
        return None, None
    p = ev.matrix_world @ loc
    n = (ev.matrix_world.to_3x3() @ nor).normalized()
    return p + n * recuo, n


def grudar(nome, obj, x, z, escala, mat, recuo=0.0, giro=0.0, sobe=0.0, cena=None, sub=1):
    """Elipsoide de detalhe preso na pele em (x, z), virado para a normal (o eixo -y do detalhe olha para fora)."""
    p, n = na_pele(obj, x, z, recuo)
    if p is None:
        return None
    q = Vector((0, -1, 0)).rotation_difference(n)
    M = Matrix.Translation(p + Vector((0, 0, sobe))) @ q.to_matrix().to_4x4() @ Matrix.Rotation(giro, 4, "Y") @ \
        Matrix.Diagonal((*escala, 1.0))
    cena = cena or bpy.context.scene
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=14, radius=1.0, matrix=M)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    for f in me.polygons:
        f.use_smooth = True
    o = bpy.data.objects.new(nome, me)
    cena.collection.objects.link(o)
    if sub:
        s = o.modifiers.new("sub", "SUBSURF")
        s.levels = s.render_levels = sub
    return vestir(o, mat)


# ------------------------------------------------------------ textura de marcas (barba, rubor, raspado)

def uv_frente(obj, ext=1.2, nome="frente"):
    """Projeção de frente: u, v = x, z do objeto em [-ext, ext]."""
    me = obj.data
    uv = me.uv_layers.new(name=nome)
    for lp in me.loops:
        v = me.vertices[lp.vertex_index].co
        uv.data[lp.index].uv = ((v.x + ext) / (2 * ext), (v.z + ext) / (2 * ext))


def uv_cilindro(obj, z0=-0.6, z1=1.5, nome="cilindro", centro=(0.0, 0.0)):
    """Projeção cilíndrica em volta de um eixo vertical em `centro` (x, y): u = ângulo (0,5 = de frente), v = altura."""
    me = obj.data
    uv = me.uv_layers.new(name=nome)
    cx, cy = centro
    for p in me.polygons:
        us = []
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            us.append(math.atan2(v.x - cx, -(v.y - cy)) / (2 * math.pi) + 0.5)
        ref = us[0]
        for li, u in zip(p.loop_indices, us):       # não deixa o polígono atravessar a costura das costas
            if u - ref > 0.5:
                u -= 1
            elif ref - u > 0.5:
                u += 1
            v = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (u, (v.z - z0) / (z1 - z0))


def material_marcado(nome, cor_luz, cor_sombra, camadas, limite=0.45):
    """Material de desenho de dois tons com camadas de marca por cima (cada camada: caminho da imagem,
    nome do mapa UV, só_frente). A marca não sofre luz: fica escura/laranja igual na luz e na sombra."""
    mat = material_desenho(nome, cor_luz, cor_sombra, limite)
    nt = mat.node_tree
    emi = next(n for n in nt.nodes if n.type == "EMISSION")
    ramp = next(n for n in nt.nodes if n.type == "VALTORGB")
    atual = ramp.outputs[0]
    coords = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(coords.outputs["Object"], sep.inputs[0])
    for caminho, mapa, so_frente in camadas:
        uvn = nt.nodes.new("ShaderNodeUVMap")
        uvn.uv_map = mapa
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(caminho, check_existing=True)
        tex.interpolation = "Smart"
        nt.links.new(uvn.outputs[0], tex.inputs[0])
        fator = tex.outputs["Alpha"]
        if so_frente:                                # a projeção de frente não pode vazar para a nuca
            menor = nt.nodes.new("ShaderNodeMath")
            menor.operation = "LESS_THAN"
            menor.inputs[1].default_value = -0.05
            nt.links.new(sep.outputs["Y"], menor.inputs[0])
            mult = nt.nodes.new("ShaderNodeMath")
            mult.operation = "MULTIPLY"
            nt.links.new(fator, mult.inputs[0])
            nt.links.new(menor.outputs[0], mult.inputs[1])
            fator = mult.outputs[0]
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        nt.links.new(fator, mix.inputs["Factor"])
        nt.links.new(atual, mix.inputs[6])
        nt.links.new(tex.outputs["Color"], mix.inputs[7])
        atual = mix.outputs[2]
    nt.links.new(atual, emi.inputs[0])
    return mat


# ------------------------------------------------------------ esqueleto (partes rígidas presas nos ossos)

def esqueleto(nome, ossos, cena=None):
    """ossos: lista de (nome, cabeça, cauda, pai). Devolve o objeto armature."""
    cena = cena or bpy.context.scene
    arm = bpy.data.armatures.new(nome)
    obj = bpy.data.objects.new(nome, arm)
    cena.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for n, h, t, pai in ossos:
        b = arm.edit_bones.new(n)
        b.head, b.tail = Vector(h), Vector(t)
        if pai:
            b.parent = arm.edit_bones[pai]
            b.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    return obj


def prender(obj, arm, osso):
    mw = obj.matrix_world.copy()
    obj.parent = arm
    obj.parent_type = "BONE"
    obj.parent_bone = osso
    bpy.context.view_layer.update()
    obj.matrix_world = mw


def posar(arm, rotacoes):
    """rotacoes: {osso: (rx, ry, rz) em graus}."""
    for n, r in rotacoes.items():
        pb = arm.pose.bones[n]
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = tuple(math.radians(a) for a in r)
    bpy.context.view_layer.update()


def casca(nome, base, dentro, mat, espessura=0.025, alisar_borda=8, cena=None):
    """Roupa por cima (colete, avental): copia as faces da malha base onde dentro(x, y, z) é verdade,
    alisa a borda (tira o degrau do voxel) e dá espessura para fora. A borda ganha tinta no Freestyle."""
    cena = cena or bpy.context.scene
    bm = bmesh.new()
    bm.from_mesh(base.data)
    fora = [f for f in bm.faces if not dentro(*f.calc_center_median())]
    bmesh.ops.delete(bm, geom=fora, context="FACES")
    borda = {v for e in bm.edges if e.is_boundary for v in e.verts}
    for _ in range(alisar_borda):
        novo = {}
        for v in borda:
            viz = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(viz) == 2:
                novo[v] = (v.co * 2 + viz[0].co + viz[1].co) / 4
        for v, co in novo.items():
            v.co = co
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(nome, me)
    o.matrix_world = base.matrix_world.copy()
    cena.collection.objects.link(o)
    sol = o.modifiers.new("espessura", "SOLIDIFY")
    sol.thickness = espessura
    sol.offset = 1.0
    sub = o.modifiers.new("sub", "SUBSURF")
    sub.levels = sub.render_levels = 1
    return vestir(o, mat)


def cone(nome, base_co, ponta_co, raio, achatar=(1.0, 0.25), mat=None, cena=None):
    """Triângulo de pano caído (lenço): cone achatado da base até a ponta."""
    cena = cena or bpy.context.scene
    a, b = Vector(base_co), Vector(ponta_co)
    eixo = b - a
    q = Vector((0, 0, 1)).rotation_difference(eixo.normalized())
    M = Matrix.Translation((a + b) / 2) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((achatar[0], achatar[1], 1.0, 1.0))
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=raio, radius2=raio * 0.12, depth=eixo.length, matrix=M)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(nome, me)
    cena.collection.objects.link(o)
    s = o.modifiers.new("sub", "SUBSURF")
    s.levels = s.render_levels = 1
    return vestir(o, mat) if mat else o


def mover_osso(arm, nome, delta):
    pb = arm.pose.bones[nome]
    pb.location = Vector(delta)
    bpy.context.view_layer.update()

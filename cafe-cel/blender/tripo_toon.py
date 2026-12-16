"""Modelo do Tripo (GLB com textura) no estilo da referência: cor da textura chapada, uma sombra de borda dura
puxada para o azul e tinta Freestyle (contorno grosso, linhas de dentro finas com ponta fina).

blender -b -P tripo_toon.py -- <modelo.glb> <pasta_saida> [faces=80000] [vistas=frente,tres_quartos,perfil]
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_blender as K  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
GLB, SAIDA = args[0], args[1]
FACES = int(args[2]) if len(args) > 2 else 80000
VISTAS = args[3].split(",") if len(args) > 3 else ["frente", "tres_quartos", "perfil"]
GIRO = float(args[4]) if len(args) > 4 else -90.0   # o GLB do Tripo vem olhando para +x; -90 graus põe de frente (-y)
os.makedirs(SAIDA, exist_ok=True)

SOMBRA = "#b9bfdc"        # multiplica a cor da textura: sombra fria, como na referência (pele rosa vira rosa-lilás)
LIMITE = 0.42             # onde a luz vira sombra no Shader to RGB


def importar():
    cena = K.limpar()
    bpy.ops.import_scene.gltf(filepath=GLB)
    malhas = [o for o in cena.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in malhas:
        o.select_set(True)
    bpy.context.view_layer.objects.active = malhas[0]
    if len(malhas) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.parent = None
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    obj.data.transform(Matrix.Rotation(math.radians(GIRO), 4, "Z"))
    obj.data.update()
    # solda as costuras de UV (vértices duplicados): sem isso o Freestyle desenha cada costura como borda
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.0001)
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in list(cena.objects):                       # vazios do glTF
        if o.type != "MESH":
            bpy.data.objects.remove(o)
    # altura 2,0; centro no meio
    cantos = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    lo = Vector([min(c[i] for c in cantos) for i in range(3)])
    hi = Vector([max(c[i] for c in cantos) for i in range(3)])
    s = 2.0 / (hi.z - lo.z)
    obj.scale = (s, s, s)
    bpy.ops.object.transform_apply(scale=True)
    centro = (lo + hi) / 2 * s
    obj.location = -centro
    bpy.ops.object.transform_apply(location=True)
    n = len(obj.data.polygons)
    print(f"[toon] faces originais {n}")
    if n > FACES:
        dec = obj.modifiers.new("menos", "DECIMATE")
        dec.ratio = FACES / n
        bpy.ops.object.modifier_apply(modifier=dec.name)
    bpy.ops.object.shade_smooth()
    print(f"[toon] faces depois {len(obj.data.polygons)}  medida {[round(x, 3) for x in obj.dimensions]}")
    return cena, obj


def material_toon(mat_original):
    """Pega a imagem de cor do material do glTF e monta: cor da imagem x (branco na luz | SOMBRA na sombra), sem brilho."""
    img = None
    if mat_original and mat_original.use_nodes:
        for nd in mat_original.node_tree.nodes:
            if nd.type == "TEX_IMAGE" and nd.image is not None:
                ligado = [l.to_socket.name for s in nd.outputs for l in s.links]
                if img is None or "Base Color" in ligado:
                    img = nd.image
    mat = bpy.data.materials.new("toon")
    mat.use_nodes = True
    nt = mat.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emi = nt.nodes.new("ShaderNodeEmission")
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse")
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = K.lin(SOMBRA)
    ramp.color_ramp.elements[1].position = LIMITE
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    nt.links.new(dif.outputs[0], s2r.inputs[0])
    nt.links.new(s2r.outputs[0], ramp.inputs[0])
    if img is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nt.links.new(tex.outputs[0], mix.inputs[6])
    else:
        mix.inputs[6].default_value = (0.8, 0.8, 0.8, 1)
    nt.links.new(ramp.outputs[0], mix.inputs[7])
    nt.links.new(mix.outputs[2], emi.inputs[0])
    nt.links.new(emi.outputs[0], out.inputs[0])
    return mat


def vestir_toon(obj):
    novos = {}
    for i, slot in enumerate(obj.material_slots):
        orig = slot.material
        if orig not in novos:
            novos[orig] = material_toon(orig)
        slot.material = novos[orig]
    if not obj.material_slots:
        obj.data.materials.append(material_toon(None))


def main():
    cena, obj = importar()
    vestir_toon(obj)
    K.tinta(cena, fora=6.0, dentro=2.6, vinco=125)
    for ls in cena.view_layers[0].freestyle_settings.linesets:   # dentro: só silhueta (a textura já traz as dobras)
        if ls.name == "dentro":
            ls.select_border = False
            ls.select_crease = False
    K.luz_sol(cena, rot=(50, 0, -35), energia=3.0)     # de cima, da esquerda do quadro, como na referência
    K.configurar_render(cena, 1160, 1500, 100, transparente=True)
    cena.eevee.taa_render_samples = 16
    larg, alt = obj.dimensions.x, obj.dimensions.z
    angulos = {"frente": 0.0, "tres_quartos": math.radians(-35), "tres_quartos_d": math.radians(35),
               "perfil": math.radians(-90), "costas": math.radians(180)}
    if VISTAS == ["volta"]:                       # uma volta inteira, 72 quadros, para virar vídeo
        r = cena.render
        r.resolution_x, r.resolution_y = 720, 930
        r.film_transparent = False
        K.fundo(cena, "#34497b")
        pasta = os.path.join(SAIDA, "volta")
        os.makedirs(pasta, exist_ok=True)
        meia_alt = max(alt / 2, max(larg, obj.dimensions.y) / 2 * r.resolution_y / r.resolution_x)
        for i in range(72):
            cam = K.camera(cena, alvo=(0, 0, 0), guinada=math.radians(i * 5), inclinacao=math.radians(2), dist=14.0)
            cam.data.sensor_fit = "VERTICAL"
            cam.data.sensor_height = 2 * 85.0 * (meia_alt * 1.04 / 14.0)
            K.renderizar(cena, os.path.join(pasta, f"q{i:03d}.png"))
        print("[toon] volta pronta")
        return
    for nome in VISTAS:
        cam = K.camera(cena, alvo=(0, 0, 0), guinada=angulos[nome], inclinacao=math.radians(2), dist=14.0, lente=85.0)
        cam.data.sensor_fit = "VERTICAL"
        # enquadra a altura com folga de 4 %
        cam.data.lens = 85.0
        prof = obj.dimensions.y
        meia_larg = max(abs(math.cos(angulos[nome])) * larg, abs(math.sin(angulos[nome])) * prof, 0.5 * larg) / 2
        r = cena.render
        meia_alt = max(alt / 2, meia_larg * r.resolution_y / r.resolution_x)   # cabe na altura e na largura
        vfov = 2 * math.atan(meia_alt * 1.06 / 14.0)
        cam.data.sensor_height = 2 * 85.0 * math.tan(vfov / 2)
        K.renderizar(cena, os.path.join(SAIDA, f"{nome}.png"))
        print("[toon] render", nome)


main()

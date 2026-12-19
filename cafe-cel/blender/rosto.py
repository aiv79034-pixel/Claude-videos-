"""Rosto 2D sobre a cabeça 3D, passo 3: instala as camadas (rosto_camadas.py) no material do personagem e controla
quadro a quadro: para onde as pupilas olham, o piscar e a boca.

    ctrl = rosto.instalar(malha, esqueleto, "policial", lado=0.40)
    rosto.pose(ctrl, olhar=(dx, dy), piscar=0..1, boca=0..1)
    rosto.vida(ctrl, i, alvo=..., piscadas=[...])   # olhar que passeia, piscadas de 3 quadros

O UV "rosto" é a projeção de frente feita na pose de descanso, então as camadas acompanham a cabeça quando ela gira.
"""
import math
import os

import bpy

import rosto_mapa

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rosto")


def _img(nome):
    caminho = os.path.join(PASTA, nome)
    if not os.path.exists(caminho):
        return None
    return bpy.data.images.load(caminho, check_existing=True)


def _camada(nt, uv, img, deslocar=False):
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"
    tex.interpolation = "Linear"
    mapa = None
    if deslocar:
        mapa = nt.nodes.new("ShaderNodeMapping")
        nt.links.new(uv.outputs[0], mapa.inputs[0])
        nt.links.new(mapa.outputs[0], tex.inputs[0])
    else:
        nt.links.new(uv.outputs[0], tex.inputs[0])
    return tex, mapa


def _sobre(nt, base_cor, cor, alfa, fator=None):
    """Põe cor por cima de base_cor pela alfa (vezes um fator opcional, controlado por quadro)."""
    if fator is not None:
        mult = nt.nodes.new("ShaderNodeMath")
        mult.operation = "MULTIPLY"
        nt.links.new(alfa, mult.inputs[0])
        mult.inputs[1].default_value = 0.0
        alfa = mult.outputs[0]
        fator.append(mult.inputs[1])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(alfa, mix.inputs[0])
    nt.links.new(base_cor, mix.inputs[6])
    nt.links.new(cor, mix.inputs[7])
    return mix.outputs[2]


def instalar(me, arm, nome, lado=0.40):
    if tem_camadas(nome):
        return instalar_camadas(me, arm, nome, lado)
    pose_antes = arm.data.pose_position
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    rosto_mapa.projetar_rosto(me, arm, lado)
    arm.data.pose_position = pose_antes
    bpy.context.view_layer.update()
    ctrl = {"mapa": None, "piscar": [], "boca": [], "olhos": []}
    for slot in me.material_slots:
        mat = slot.material
        nt = mat.node_tree
        tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
        if tex is None:
            continue
        destinos = [l.to_socket for l in tex.outputs[0].links]
        uv = nt.nodes.new("ShaderNodeUVMap")
        uv.uv_map = "rosto"
        cor = tex.outputs[0]
        olhos, branco, pupilas = _img(f"{nome}_olhos.png"), _img(f"{nome}_branco.png"), _img(f"{nome}_pupilas.png")
        if olhos:
            t, _ = _camada(nt, uv, olhos)
            cor = _sobre(nt, cor, t.outputs[0], t.outputs[1], ctrl["olhos"])
            for s in ctrl["olhos"]:
                s.default_value = 1.0
        if pupilas and branco:
            tp, mapa = _camada(nt, uv, pupilas, deslocar=True)
            tb, _ = _camada(nt, uv, branco)
            dentro = nt.nodes.new("ShaderNodeMath")
            dentro.operation = "MULTIPLY"
            nt.links.new(tp.outputs[1], dentro.inputs[0])
            nt.links.new(tb.outputs[1], dentro.inputs[1])
            cor = _sobre(nt, cor, tp.outputs[0], dentro.outputs[0])
            ctrl["mapa"] = mapa
        fechado = _img(f"{nome}_fechado.png")
        if fechado:
            t, _ = _camada(nt, uv, fechado)
            cor = _sobre(nt, cor, t.outputs[0], t.outputs[1], ctrl["piscar"])
        boca = _img(f"{nome}_boca.png")
        if boca:
            t, _ = _camada(nt, uv, boca)
            cor = _sobre(nt, cor, t.outputs[0], t.outputs[1], ctrl["boca"])
        for d in destinos:
            nt.links.new(cor, d)
    return ctrl


def pose(ctrl, olhar=(0.0, 0.0), piscar=0.0, boca=0.0, sobrancelha=0, palpebra=None):
    """olhar em pixels da projeção (1024 = largura do rosto); piscar e boca de 0 a 1 (rostos novos: também
    boca/sobrancelha/palpebra por nome)."""
    if ctrl.get("novo"):
        return pose_nova(ctrl, olhar, piscar, boca, sobrancelha, palpebra)
    if ctrl.get("mapa") is not None:
        ctrl["mapa"].inputs["Location"].default_value = (-olhar[0] / 1024.0, olhar[1] / 1024.0, 0.0)
    for s in ctrl["piscar"]:
        s.default_value = 1.0 if piscar >= 0.5 else 0.0
    for s in ctrl["boca"]:
        s.default_value = 1.0 if boca >= 0.5 else 0.0


def piscadas(n, inicio=10, media=70, semente=1):
    """Quadros em que começa uma piscada (cada uma fecha 2 quadros): intervalos de 2 a 4 s, irregulares."""
    import random
    rnd = random.Random(semente)
    out, f = [], inicio
    while f < n:
        out.append(f)
        f += int(media * rnd.uniform(0.6, 1.4))
    return out


def olhar_passeia(i, semente=0, alcance=10.0):
    """Olhar vivo: segura e salta (sacada em 2 quadros), nunca deriva devagar como peixe."""
    import random
    rnd = random.Random(semente)
    pontos, f = [(0, (0.0, 0.0))], 0
    while f < i + 60:
        f += rnd.randint(14, 40)
        pontos.append((f, (rnd.uniform(-alcance, alcance), rnd.uniform(-alcance * 0.4, alcance * 0.4))))
    for k in range(len(pontos) - 1):
        f0, p0 = pontos[k]
        f1, p1 = pontos[k + 1]
        if f0 <= i < f1:
            if i >= f1 - 2:                                  # salta nos 2 últimos quadros
                t = (i - (f1 - 2) + 1) / 2
                return (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)
            return p0
    return (0.0, 0.0)


# ------------------------------------------------------------------ rostos novos: camadas de expressão
BOCAS = ["", "a", "o", "sorriso", "triste", "riso", "neutra", "sorriso_fechado", "sorriso_coberto"]  # (0 = a do desenho; v9e: "riso" 420, "neutra"/"sorriso_fechado" 435)
SOBRANCELHAS = ["", "brava", "triste", "surpresa", "contente", "contente_alta"]  # (v9e: "contente" 389; "contente_alta", a que sobe na decisão, 435)
PALPEBRAS = ["", "meio", "feliz"]                   # índice da propriedade "palpebra" (v9e: "feliz", olhos fechados em arco, regra 391)
PROPS = {"olhar_x": 0.0, "olhar_y": 0.0, "piscar": 0.0, "palpebra": 0, "boca": 0, "sobrancelha": 0}


def tem_camadas(nome):
    return os.path.exists(os.path.join(PASTA, f"{nome}_camadas.json"))


def _dirigir(socket, dono, prop, expr, caminho_valor="default_value", indice=-1):
    """Driver: o valor do socket sai da propriedade `prop` do osso de controle (pose bone) por uma expressão
    simples (sem Python: roda mesmo com scripts desligados)."""
    fc = socket.driver_add(caminho_valor) if indice < 0 else socket.driver_add(caminho_valor, indice)
    drv = fc.driver
    drv.type = "SCRIPTED"
    v = drv.variables.new()
    v.name = "p"
    v.type = "SINGLE_PROP"
    v.targets[0].id_type = "OBJECT"
    v.targets[0].id = dono[0]
    v.targets[0].data_path = f'pose.bones["{dono[1]}"]["{prop}"]'
    drv.expression = expr
    return fc


def preparar_controle(arm, nome_osso="controle_rosto"):
    """Osso de controle do rosto (não deforma, filho da cabeça) com as propriedades da expressão."""
    if nome_osso not in arm.data.bones:
        bpy.context.view_layer.objects.active = arm
        for o in bpy.context.view_layer.objects:
            o.select_set(o == arm)
        modo = arm.mode
        bpy.ops.object.mode_set(mode="EDIT")
        eb = arm.data.edit_bones
        cab = eb["Head"]
        b = eb.new(nome_osso)
        frente = cab.head + (cab.tail - cab.head) * 0.45
        comp = (cab.tail - cab.head).length
        # na frente do rosto (o personagem olha para -Y no mundo; no espaço do esqueleto, pela matriz)
        inv = arm.matrix_world.to_3x3().inverted()
        from mathutils import Vector
        d = inv @ Vector((0, -1, 0))
        d.normalize()
        b.head = frente + d * comp * 0.9
        b.tail = b.head + (cab.tail - cab.head).normalized() * comp * 0.25
        b.parent = cab
        b.use_deform = False
        bpy.ops.object.mode_set(mode=modo if modo != "EDIT" else "OBJECT")
    pb = arm.pose.bones[nome_osso]
    for k, v in PROPS.items():
        if k not in pb:
            pb[k] = v
    ui = pb.id_properties_ui
    ui("olhar_x").update(min=-30.0, max=30.0, description="+ = pupila para a esquerda do personagem (px)")
    ui("olhar_y").update(min=-20.0, max=20.0, description="+ = pupila para baixo (px)")
    ui("piscar").update(min=0.0, max=1.0, description="olho fechado")
    ui("palpebra").update(min=0, max=len(PALPEBRAS) - 1, description="0 aberto, 1 meio (desconfiado), 2 feliz (olhos fechados em arco)")
    ui("boca").update(min=0, max=len(BOCAS) - 1, description="0 desenho, 1 A, 2 O, 3 sorriso, 4 triste, 5 riso, 6 neutra, 7 sorriso fechado, 8 sorriso coberto")
    ui("sobrancelha").update(min=0, max=len(SOBRANCELHAS) - 1, description="0 desenho, 1 brava, 2 triste, 3 surpresa, 4 contente, 5 contente alta")
    return pb


def instalar_camadas(me, arm, nome, lado):
    """Camadas de rosto_expressoes.py no material, todas controladas pelo osso `controle_rosto`."""
    import json
    cfg = json.load(open(os.path.join(PASTA, f"{nome}_camadas.json")))
    pose_antes = arm.data.pose_position
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    rosto_mapa.projetar_rosto(me, arm, lado)
    arm.data.pose_position = pose_antes
    bpy.context.view_layer.update()
    preparar_controle(arm)
    dono = (arm, "controle_rosto")
    ctrl = {"arm": arm, "novo": True, "palpebra_neutra": cfg.get("palpebra_neutra"), "diretos": [], "arvores": []}
    for slot in me.material_slots:
        mat = slot.material
        nt = mat.node_tree
        tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
        if tex is None:
            continue
        destinos = [l.to_socket for l in tex.outputs[0].links]
        uv = nt.nodes.new("ShaderNodeUVMap")
        uv.uv_map = "rosto"
        cor = tex.outputs[0]
        for nm in cfg["camadas"]:
            img = _img(f"{nome}_{nm}.png")
            if img is None:
                continue
            if nm == "pupilas":
                tp, mapa = _camada(nt, uv, img, deslocar=True)
                tb, _ = _camada(nt, uv, _img(f"{nome}_branco.png"))
                dentro = nt.nodes.new("ShaderNodeMath")
                dentro.operation = "MULTIPLY"
                nt.links.new(tp.outputs[1], dentro.inputs[0])
                nt.links.new(tb.outputs[1], dentro.inputs[1])
                cor = _sobre(nt, cor, tp.outputs[0], dentro.outputs[0])
                loc = mapa.inputs["Location"]
                _dirigir(loc, dono, "olhar_x", "-p/1024", indice=0)
                _dirigir(loc, dono, "olhar_y", "p/1024", indice=1)
                ctrl["diretos"].append((loc, "olhar", None))
                continue
            t, _ = _camada(nt, uv, img)
            fat = []
            cor = _sobre(nt, cor, t.outputs[0], t.outputs[1], fat)
            if nm == "olhos":
                fat[0].default_value = 1.0
            elif nm == "fechado":
                _dirigir(fat[0], dono, "piscar", "min(max((p-0.5)*1000,0),1)")
                ctrl["diretos"].append((fat[0], "piscar", None))
            elif nm == "meio":
                _dirigir(fat[0], dono, "palpebra", "1-min(abs(p-1),1)")
                ctrl["diretos"].append((fat[0], "palpebra", 1))
            elif nm == "feliz":                                  # (v9e, regra 391) o sorriso de olhos
                _dirigir(fat[0], dono, "palpebra", "1-min(abs(p-2),1)")
                ctrl["diretos"].append((fat[0], "palpebra", 2))
            elif nm.startswith("sobr_"):
                k = SOBRANCELHAS.index(nm[5:])
                _dirigir(fat[0], dono, "sobrancelha", f"1-min(abs(p-{k}),1)")
                ctrl["diretos"].append((fat[0], "sobrancelha", k))
            elif nm.startswith("boca_"):
                k = BOCAS.index(nm[5:])
                _dirigir(fat[0], dono, "boca", f"1-min(abs(p-{k}),1)")
                ctrl["diretos"].append((fat[0], "boca", k))
        for d in destinos:
            nt.links.new(cor, d)
        ctrl["arvores"].append(nt)
    revalidar(ctrl)
    if cfg.get("palpebra_neutra") == "meio":
        arm.pose.bones["controle_rosto"]["palpebra"] = 1
    return ctrl


def pose_nova(ctrl, olhar=(0.0, 0.0), piscar=0.0, boca=0, sobrancelha=0, palpebra=None):
    """Rostos novos: grava a expressão nas propriedades do osso de controle (os drivers levam para o material).
    boca/sobrancelha/palpebra aceitam o nome ("a", "sorriso", "brava", "meio") ou o índice."""
    pb = ctrl["arm"].pose.bones["controle_rosto"]
    if isinstance(boca, float) and not isinstance(boca, bool):
        boca = 1 if boca >= 0.5 else 0
    if isinstance(boca, str):
        boca = BOCAS.index(boca) if boca in BOCAS else 0
    if isinstance(sobrancelha, str):
        sobrancelha = SOBRANCELHAS.index(sobrancelha) if sobrancelha in SOBRANCELHAS else 0
    if sobrancelha is None:                          # "sem expressão" (a do desenho); None quebrava o int() abaixo
        sobrancelha = 0
    if boca is None:
        boca = 0
    if palpebra is None:
        palpebra = 1 if ctrl.get("palpebra_neutra") == "meio" else 0
    elif isinstance(palpebra, str):
        palpebra = PALPEBRAS.index(palpebra) if palpebra in PALPEBRAS else 0
    pb["olhar_x"], pb["olhar_y"] = float(olhar[0]), float(olhar[1])
    pb["piscar"] = float(piscar)
    pb["boca"], pb["sobrancelha"], pb["palpebra"] = int(boca), int(sobrancelha), int(palpebra)
    # também direto no material: o render mostra a expressão mesmo se um driver ficar inválido (acontecia com o
    # segundo personagem da cena: o Blender marca o driver inválido numa avaliação antiga e não tenta de novo)
    vals = {"boca": int(boca), "sobrancelha": int(sobrancelha), "palpebra": int(palpebra)}
    for sock, tipo, k in ctrl.get("diretos", []):
        if tipo == "olhar":
            sock.default_value = (-float(olhar[0]) / 1024.0, float(olhar[1]) / 1024.0, 0.0)
        elif tipo == "piscar":
            sock.default_value = 1.0 if float(piscar) >= 0.5 else 0.0
        else:
            sock.default_value = 1.0 if vals[tipo] == k else 0.0
    revalidar(ctrl)
    ctrl["arm"].update_tag()


def revalidar(ctrl):
    """Pede ao Blender para tentar de novo os drivers do rosto (o aviso de inválido fica preso)."""
    for nt in ctrl.get("arvores", []):
        ad = nt.animation_data
        if ad is None:
            continue
        for fc in ad.drivers:
            fc.driver.is_valid = True

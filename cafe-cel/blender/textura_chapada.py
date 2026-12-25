"""Troca a textura assada de um personagem pela chapada (estilo/ferramentas/chapar_textura.py), quando ela existe:
cor em blocos, pele rosa lisa, rubor em pontinhos (régua E2). Usada pelo personagem.py (elenco novo) e pelo
rosto_base.py (para as camadas do rosto saírem da mesma pele e não deixarem anel em volta do olho).
Para voltar à assada: CHAPADA=0 no ambiente."""
import os

import bpy

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "base_anim", "desenho")


def trocar(malha, nome):
    caminho = os.path.join(PASTA, f"{nome}_chapada.png")
    if os.environ.get("CHAPADA", "1") != "1":
        return False
    if not os.path.exists(caminho):
        # (regra 549) sem aviso, o exemplo da 1.0 renderizava com a textura assada (pele pêssego, rubor em disco)
        # porque o pacote não levava base_anim/desenho/<nome>_chapada.png
        print(f"[textura] AVISO {nome}: sem {os.path.relpath(caminho)}; usando a textura assada (pele e rubor do "
              f"gerador). Rode ferramentas/chapar_textura.py ou copie a chapada do projeto de origem.")
        return False
    img = bpy.data.images.load(caminho, check_existing=True)
    trocou = 0
    for slot in malha.material_slots:
        if not slot.material or not slot.material.node_tree:
            continue
        for n in slot.material.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image and max(n.image.size) >= 2048 and n.image != img:
                n.image = img
                trocou += 1
    return trocou > 0


def contraluz(malha, cor="#f3b186", limiar=0.80, forca=0.85, aceso_min=0.15):   # (juiz v2: a 0,68 virou mancha amarela; volta ao padrão)
    """Contraluz pêssego na borda (régua E4): faixa fina na silhueta do lado aceso pela luz motivada (Layer Weight
    "Facing" acima do limiar vezes o difuso aceso), por cima da cor do toon. Liga com CONTRALUZ=1 (em teste)."""
    import kit_blender as K
    for slot in malha.material_slots:
        mat = slot.material
        if not mat or not mat.node_tree or "contraluz" in mat:
            continue
        nt = mat.node_tree
        emi = next((n for n in nt.nodes if n.type == "EMISSION"), None)
        s2r = next((n for n in nt.nodes if n.type == "SHADERTORGB"), None)
        if not emi or not s2r or not emi.inputs[0].is_linked:
            continue
        origem = emi.inputs[0].links[0].from_socket
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.5
        borda = nt.nodes.new("ShaderNodeMath")
        borda.operation = "GREATER_THAN"
        borda.inputs[1].default_value = limiar
        nt.links.new(lw.outputs["Facing"], borda.inputs[0])
        bw = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(s2r.outputs[0], bw.inputs[0])
        aceso = nt.nodes.new("ShaderNodeMath")
        aceso.operation = "GREATER_THAN"
        aceso.inputs[1].default_value = aceso_min      # (juiz v3: com 0,45 a borda rasante quase nunca acendia)
        nt.links.new(bw.outputs[0], aceso.inputs[0])
        vez = nt.nodes.new("ShaderNodeMath")
        vez.operation = "MULTIPLY"
        nt.links.new(borda.outputs[0], vez.inputs[0])
        nt.links.new(aceso.outputs[0], vez.inputs[1])
        f = nt.nodes.new("ShaderNodeMath")
        f.operation = "MULTIPLY"
        f.inputs[1].default_value = forca
        nt.links.new(vez.outputs[0], f.inputs[0])
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        nt.links.new(f.outputs[0], mx.inputs[0])
        nt.links.new(origem, mx.inputs[6])
        mx.inputs[7].default_value = K.lin(cor)
        nt.links.new(mx.outputs[2], emi.inputs[0])
        mat["contraluz"] = True

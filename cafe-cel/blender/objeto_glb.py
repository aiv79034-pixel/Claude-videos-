"""Objeto de cena modelado fora do Blender (Sculta, ou qualquer .glb) entrando no estilo do kit: cada material do
arquivo vira o material chapado da casa (luz e sombra com borda dura, o mesmo dos objetos do vidro) ou o vidro
transparente, e o objeto ganha um pai vazio com a origem na base, pronto para OO.mostrar / por_quadro.

    import objeto_glb as OG
    r = OG.importar("objetos/reagente.glb", col, "reagente",
                    cores={"vidro": ("vidro", "#a8622a", 0.78), "rolha": ("#5a4a50", "#c8a07a"),
                           "rotulo": ("#c9b89a", "#f4e8d0")})
    r["pai"].location = (x, y, z)

`cores`: nome do material no .glb -> (sombra, luz) para o chapado, ou ("vidro", cor, alfa) para o transparente.
Material sem entrada em `cores` usa a cor-base do .glb como luz e a mesma cor 38% mais escura e um pouco mais azul
como sombra (alfa < 1 vira vidro). O traço (Freestyle) pega o objeto como qualquer outro.

Por que fora do Blender: o Sculta (pure-Rust, 1,6 MB pelo npm) modela por texto com perfil de revolução, casca,
chanfro e booleana em ~0,1 s e exporta .glb estanque; no Blender o mesmo frasco era cinco cilindros empilhados
(objetos_testes / opus_objetos). Ver references/objetos-com-sculta.md.
"""
import bpy
from mathutils import Vector

import kit_blender as K
import plano_policial as P


def _hex(rgb):
    return "#" + "".join(f"{max(0, min(255, round(c * 255))):02x}" for c in rgb[:3])


def _srgb(c):
    """Linear (glTF) -> sRGB (as cores hex do kit são sRGB)."""
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def _cor_base(mat):
    """(rgb sRGB, alfa) da cor-base do material importado (Principled BSDF do importador glTF)."""
    if mat is None or not mat.use_nodes:
        return (0.8, 0.8, 0.8), 1.0
    for nd in mat.node_tree.nodes:
        if nd.type == "BSDF_PRINCIPLED":
            c = nd.inputs["Base Color"].default_value
            a = nd.inputs["Alpha"].default_value
            return tuple(_srgb(x) for x in c[:3]), float(a)
    return (0.8, 0.8, 0.8), 1.0


def _transparente(nome, cor, alfa):
    import objetos_testes as OT
    return OT._transparente(nome, cor, alfa)


def importar(caminho, col, nome, cores=None, escala=1.0, sombra_vidro=False):
    """Importa o .glb, troca os materiais e devolve {"pai", "partes": {nome_do_objeto: obj}, "altura"}."""
    cores = cores or {}
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(caminho))
    novos = [o for o in bpy.data.objects if o not in antes]
    pai = bpy.data.objects.new(nome, None)
    col.objects.link(pai)
    feitos = {}
    partes = {}
    zmin = min((min((o.matrix_world @ Vector(v)).z for v in o.bound_box) for o in novos if o.type == "MESH"),
               default=0.0)
    for o in novos:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
        if o.type != "MESH":
            continue
        mw = o.matrix_world.copy()
        o.parent = pai
        o.matrix_world = mw
        o.location.z -= zmin                          # origem do pai na base do objeto
        partes[o.name] = o
        for sl in o.material_slots:
            orig = sl.material
            chave = (orig.name.split(".")[0] if orig else "sem_material")
            if chave not in feitos:
                pedido = cores.get(chave)
                if pedido is None:
                    rgb, alfa = _cor_base(orig)
                    luz = _hex(rgb)
                    sombra = _hex((rgb[0] * 0.58, rgb[1] * 0.60, rgb[2] * 0.68))
                    pedido = ("vidro", luz, alfa) if alfa < 0.99 else (sombra, luz)
                if pedido[0] == "vidro":
                    feitos[chave] = _transparente(f"{nome}_{chave}", pedido[1], pedido[2])
                    o.visible_shadow = sombra_vidro
                else:
                    feitos[chave] = P.mat_chapado(f"{nome}_{chave}", pedido[0], pedido[1])
            sl.material = feitos[chave]
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    # vazios que o importador cria (a raiz da cena glTF) saem: o pai é o nosso
    for o in novos:
        if o.type == "EMPTY":
            for f in list(o.children):
                mw = f.matrix_world.copy()
                f.parent = pai
                f.matrix_world = mw
            bpy.data.objects.remove(o, do_unlink=True)
    pai.scale = (escala,) * 3
    altura = max((max((o.matrix_world @ Vector(v)).z for v in o.bound_box) for o in partes.values()), default=0.0)
    return {"pai": pai, "partes": partes, "altura": altura}


def importar_varios(pasta, col, pedidos):
    """pedidos: {nome: {"arquivo": "x.glb", "cores": {...}, "escala": 1.0}} -> {nome: resultado de importar}."""
    import os
    return {nome: importar(os.path.join(pasta, p["arquivo"]), col, nome, p.get("cores"), p.get("escala", 1.0))
            for nome, p in pedidos.items()}


__all__ = ["importar", "importar_varios", "K"]

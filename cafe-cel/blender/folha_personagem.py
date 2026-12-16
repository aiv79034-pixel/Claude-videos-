"""Folha de um personagem da base, no traço do filme: frente, três quartos, perfil e costas (de corpo inteiro) e o
rosto de perto, com a pose parada (braços baixos) ou a pose A.

    blender -b -P folha_personagem.py -- <base_anim/x.blend> <saida.png> [altura=1.75] [pose=parado|A] [pct=50]

Cada vista sai num PNG separado (<saida>_<vista>.png); o python junta a folha depois (juntar()).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acoes as A  # noqa: E402
import cena_base as CB  # noqa: E402
import kit_blender as K  # noqa: E402
import plano_policial as P  # noqa: E402

VISTAS = [("frente", 0), ("tres_quartos", -35), ("perfil", -90), ("costas", 180)]


def render(blend, saida, altura=1.75, pose="parado", pct=50, rosto_nome=None, rosto_lado=None):
    cena = K.limpar()
    col = bpy.data.collections.new("personagens")
    cena.collection.children.link(col)
    vazio = bpy.data.collections.new("vazio")
    cena.collection.children.link(vazio)
    a = CB.Ator(cena, col, blend, "x", rosto_lado=rosto_lado, rosto_nome=rosto_nome, altura=altura)
    a.colocar(Vector((0, 0, 0)), 0.0)
    if pose == "parado":
        a.aplicar(A.parado(10, semente=1)(3))
    a.aterrar()
    K.luz_sol(cena, rot=(55, 0, -35), energia=3.0)
    K.fundo(cena, "#34497b")
    P.tinta_por_colecao(cena, col, vazio)
    r = cena.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, pct
    cena.view_settings.view_transform = "Standard"
    r.use_freestyle = True
    r.image_settings.file_format = "PNG"
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cena.collection.objects.link(cam)
    cena.camera = cam
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 36
    base = os.path.splitext(saida)[0]
    alvo = Vector((0, 0, altura * 0.52))
    for nome, ang in VISTAS:
        cam.data.lens = 50
        d = altura * 1.18 / (2 * math.tan(math.atan(18 / 50))) * 1.0
        t = math.radians(ang)
        cam.location = alvo + Vector((math.sin(t) * d, -math.cos(t) * d, 0.05))
        cam.rotation_euler = (alvo - cam.location).to_track_quat("-Z", "Y").to_euler()
        r.filepath = f"{base}_{nome}.png"
        bpy.ops.render.render(write_still=True)
    # rosto de perto, de frente e a três quartos
    cab = a.ponto("Head") * 0.4 + a.ponto("head_end") * 0.6 if "head_end" in a.arm.pose.bones else a.ponto("Head", 0.1)
    for nome, ang in (("rosto", 0), ("rosto_34", -35)):
        cam.data.lens = 85
        t = math.radians(ang)
        d = altura * 0.30 / (2 * math.tan(math.atan(18 / 85)))
        cam.location = cab + Vector((math.sin(t) * d, -math.cos(t) * d, 0.0))
        cam.rotation_euler = (cab - cam.location).to_track_quat("-Z", "Y").to_euler()
        r.filepath = f"{base}_{nome}.png"
        bpy.ops.render.render(write_still=True)


def juntar(base, titulo_lado=None):
    from PIL import Image
    nomes = [v for v, _ in VISTAS] + ["rosto", "rosto_34"]
    ims = [Image.open(f"{base}_{n}.png").convert("RGB") for n in nomes]
    h = 900
    ims = [im.resize((int(im.width * h / im.height), h)) for im in ims]
    corpo = ims[:4]
    rosto = [im.crop((0, (im.height - im.width) // 2, im.width, (im.height + im.width) // 2)).resize((h // 2, h // 2))
             for im in ims[4:]]
    W = sum(im.width for im in corpo) + h // 2
    o = Image.new("RGB", (W, h), (52, 73, 123))
    x = 0
    for im in corpo:
        o.paste(im, (x, 0))
        x += im.width
    o.paste(rosto[0], (x, 0))
    o.paste(rosto[1], (x, h // 2))
    o.save(f"{base}.png")
    return f"{base}.png"


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    blend, saida = args[0], args[1]
    altura = float(args[2]) if len(args) > 2 else 1.75
    pose = args[3] if len(args) > 3 else "parado"
    pct = int(args[4]) if len(args) > 4 else 50
    render(blend, saida, altura, pose, pct)

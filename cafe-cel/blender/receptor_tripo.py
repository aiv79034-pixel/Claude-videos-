"""Receptor da ponte Tripo: roda dentro do Blender aberto (com interface).
Toda vez que a ponte importa um modelo novo, espera ele assentar e salva em GLB na pasta tripo_recebidos/,
para o pipeline sem interface usar depois.
open -a Blender --args --python receptor_tripo.py"""
import os
import time

import bpy

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tripo_recebidos")
os.makedirs(PASTA, exist_ok=True)
_vistos = {o.name for o in bpy.data.objects}
_estado = {"pendentes": set(), "contagem": -1, "estavel": 0}


def _vigia():
    novos = {o.name for o in bpy.data.objects} - _vistos
    if not novos:
        return 2.0
    n = len(novos)
    if n == _estado["contagem"]:
        _estado["estavel"] += 1
    else:
        _estado["contagem"], _estado["estavel"] = n, 0
    if _estado["estavel"] < 2:            # espera a importação terminar (contagem parada por ~4 s)
        return 2.0
    try:
        bpy.ops.object.select_all(action="DESELECT")
    except Exception:
        pass
    for nome in novos:
        o = bpy.data.objects.get(nome)
        if o is not None:
            o.select_set(True)
    caminho = os.path.join(PASTA, time.strftime("tripo_%Y%m%d_%H%M%S.glb"))
    try:
        bpy.ops.export_scene.gltf(filepath=caminho, use_selection=True, export_format="GLB")
        print("[receptor] salvo", caminho)
        with open(os.path.join(PASTA, "ultimo.txt"), "w") as f:
            f.write(caminho)
    except Exception as e:
        print("[receptor] falhou:", e)
    _vistos.update(novos)
    _estado["contagem"], _estado["estavel"] = -1, 0
    return 2.0


bpy.app.timers.register(_vigia, first_interval=3.0, persistent=True)
print("[receptor] vigiando importações da ponte Tripo ->", PASTA)

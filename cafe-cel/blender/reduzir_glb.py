"""Reduz um GLB do Tripo para N faces e o vira de frente (para o rig automático, que recusa malha pesada e
encaixa o esqueleto achando que o modelo olha para a frente; o Tripo entrega olhando para o lado).
blender -b -P reduzir_glb.py -- <entrada.glb> <saida.glb> [faces=60000] [giro=-90]"""
import math
import sys

import bpy

args = sys.argv[sys.argv.index("--") + 1:]
ENTRADA, SAIDA = args[0], args[1]
FACES = int(args[2]) if len(args) > 2 else 60000
GIRO = float(args[3]) if len(args) > 3 else -90.0

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=ENTRADA)
malhas = [o for o in bpy.context.scene.objects if o.type == "MESH"]
bpy.ops.object.select_all(action="DESELECT")
for o in malhas:
    o.select_set(True)
bpy.context.view_layer.objects.active = malhas[0]
if len(malhas) > 1:
    bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
obj.parent = None
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
from mathutils import Matrix  # noqa: E402
obj.data.transform(Matrix.Rotation(math.radians(GIRO), 4, "Z"))
obj.data.update()
n = len(obj.data.polygons)
if n > FACES:
    dec = obj.modifiers.new("menos", "DECIMATE")
    dec.ratio = FACES / n
    bpy.ops.object.modifier_apply(modifier=dec.name)
print(f"[reduzir] {n} -> {len(obj.data.polygons)} faces")
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
bpy.ops.export_scene.gltf(filepath=SAIDA, use_selection=True, export_format="GLB", export_image_format="JPEG",
                          export_jpeg_quality=92)
print("[reduzir] salvo", SAIDA)

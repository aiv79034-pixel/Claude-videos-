"""quick look at the bodies: turnaround and bent poses"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math; bpy.ops.wm.read_factory_settings(use_empty=True)
from body import *
import subprocess
S = bpy.context.scene; S.render.engine = "BLENDER_EEVEE"; S.eevee.taa_render_samples = 16; S.render.resolution_x, S.render.resolution_y = 1900, 1420; S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"
w = D.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.35, .45, .62, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .55
from cast import CAST
N_ = ["boy", "cr03", "cr04", "cr06", "rm09", "cr10", "rm13", "cr14", "cr16", "rm18", "cr18", "mu22", "cr22", "cr26", "na26", "leo", "d24", "d19"]
for i, n in enumerate(N_):
    c = CAST[n]; row, k = divmod(i, 6); a = make(n, c["kit"], c["skin"], dict(trim=c["trim"]), c["style"], c["hair"], f"{T}/f_{n}", boots=c["boots"], earr=c["earr"], seed=i + 3)
    if n == "boy": a.scale = (.78,) * 3
    key(a, 1, dict(armR=6, elbR=14, armL=3, elbL=10, raiseR=4, raiseL=4, nod=3), ((k - 2.5) * 4.75, 0), 180 + 22, 7.4 - row * 6.9)
def light(t, loc, e, size, col): l = D.lights.new("l", t); l.energy = e; l.color = col; o = D.objects.new("l", l); S.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector((0, 0, 2.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); setattr(l, "size", size) if t == "AREA" else None
light("AREA", (-9, -13, 12), 3200, 5, (1, .93, .82)); light("AREA", (12, 9, 9), 2600, 5, (.7, .84, 1)); light("AREA", (8, -12, 4), 500, 7, (1, 1, 1))
c = D.cameras.new("c"); co = D.objects.new("c", c); S.collection.objects.link(co); S.camera = co; c.type = "ORTHO"; c.ortho_scale = 29; co.location = (0, -30, 4.2); co.rotation_euler = (Vector((0, 0, 3.4)) - co.location).to_track_quat("-Z", "Y").to_euler(); S.render.filepath = H + "/out/look.png"; bpy.ops.render.render(write_still=True)

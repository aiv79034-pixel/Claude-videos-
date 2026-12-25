"""Night stadium: striped pitch with real blades, curved stands with thousands of people, lamp string on the roof edge, boards, goals, ball, confetti. Studs, pitch along x."""
import bpy, math, numpy as np
from mathutils import Vector, Matrix
from body import D, T, H, lin, mat
PX, PY = 150.0, 97.5
def new(name, V, F, mats=(), mi=None, col=None, smooth=False, uv=None):
    me = D.meshes.new(name); V = np.asarray(V, np.float32); F = np.asarray(F, np.int32); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.reshape(-1)); n, k = F.shape; me.loops.add(n * k); me.loops.foreach_set("vertex_index", F.reshape(-1)); me.polygons.add(n); me.polygons.foreach_set("loop_start", np.arange(n) * k)
    [me.materials.append(m) for m in mats]
    if mi is not None: me.polygons.foreach_set("material_index", np.asarray(mi, np.int32))
    me.polygons.foreach_set("use_smooth", np.full(n, smooth))
    if col is not None: a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.concatenate([col, np.ones((len(col), 1))], 1).astype(np.float32).reshape(-1))
    if uv is not None: u = me.uv_layers.new(name="uv"); u.data.foreach_set("uv", np.asarray(uv, np.float32)[F.reshape(-1)].reshape(-1))
    me.update(calc_edges=True); o = D.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def vcol(name, rough=.8, emit=0.0):
    m = D.materials.new(name); m.use_nodes = True; n, L = m.node_tree.nodes, m.node_tree.links.new; a = n.new("ShaderNodeVertexColor"); a.layer_name = "Col"; p = n["Principled BSDF"]; L(a.outputs[0], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = rough
    if emit: L(a.outputs[0], p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value = emit
    return m
def ring(a, dx, dy, p=3.2):
    c, s = np.cos(a), np.sin(a); r = (np.abs(c) ** p + np.abs(s) ** p) ** (-1 / p); return np.stack([dx * c * r, dy * s * r], -1)
def grass(center=(0, 0), size=(90, 60), n=260000, h=.20, seed=1):
    r = np.random.RandomState(seed); q = np.stack([r.normal(0, .5, n).clip(-1, 1) * size[0] / 2 * 1.3 + center[0], r.normal(0, .5, n).clip(-1, 1) * size[1] / 2 * 1.3 + center[1]], 1); a = r.rand(n) * 6.283; w = r.uniform(.022, .042, n); hh = h * r.uniform(.5, 1.15, n); d = np.stack([np.cos(a), np.sin(a)], 1) * w[:, None]; b = r.normal(0, .06, (n, 2))
    V = np.zeros((n * 3, 3), np.float32); V[0::3, :2] = q - d; V[1::3, :2] = q + d; V[2::3, :2] = q + b; V[2::3, 2] = hh
    s = (np.sin((q[:, 0] + PX * 1.045) / (2 * PX * 1.045) * math.pi * 18) > 0)[:, None]; c = np.where(s, [[.105, .33, .035]], [[.045, .20, .018]]) * r.uniform(.75, 1.3, n)[:, None]; k = (PX * 2) / 105.; x, y = q[:, 0] / k, q[:, 1] / k; lw = .18
    ln = (np.abs(x) < lw / 1.5) | (np.abs(np.hypot(x, y) - 9.15) < lw / 1.5) | (np.abs(np.abs(y) - 34.1) < lw / 1.5) | ((np.abs(np.abs(x) - 36) < lw / 1.5) & (np.abs(y) < 20.15)) | ((np.abs(np.abs(x) - 47) < lw / 1.5) & (np.abs(y) < 9.16)) | ((np.abs(np.abs(y) - 20.15) < lw / 1.5) & (np.abs(x) > 36)); c = np.where(ln[:, None], .72, c); C = np.repeat(c, 3, 0); C[0::3] *= .55; C[1::3] *= .55
    return new("blades", V, np.arange(n * 3).reshape(-1, 3), [vcol("blade", .7)], col=C)
def people(pos, face, rng, pal, up=.18):
    """boxes for thousands of seated / cheering people: legs, body, arms, head, hair"""
    n = len(pos); cube = np.array([(x, y, z) for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)], np.float32); Q = np.array([(0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5), (4, 5, 7, 6)]); arms = rng.rand(n) < up; pal = np.array([lin(c)[:3] for c in pal]); sk = np.array([lin(c)[:3] for c in ("#e8b993", "#c98d63", "#8f5b3a", "#5a3826", "#f0c7a4")])[rng.randint(0, 5, n)]; hr = np.array([lin(c)[:3] for c in ("#17100c", "#2a180e", "#5b3219", "#a8763d", "#111111", "#8c8c90")])[rng.randint(0, 6, n)]; sh = pal[rng.randint(0, len(pal), n)]; cs, sn = np.cos(face), np.sin(face); VV, FF, CC = [], [], []; off = 0; sc = rng.uniform(.9, 1.1, n)
    for (sx, sy, sz), (x, y, z), c in (((.50, .28, .52), (0, 0, 1.45), sh), ((.31, .30, .30), (0, .02, 2.28), sk), ((.34, .33, .12), (0, -.03, 2.60), hr), ((.17, .20, .42), (.70, .02, 1.45), sh), ((.17, .20, .42), (-.70, .02, 1.45), sh), ((.46, .46, .40), (0, .15, .55), sh * .25)):
        L = cube * np.array([sx, sy, sz]); P = np.broadcast_to(L + np.array([x, y, z]), (n, 8, 3)).copy()
        if abs(x) > .5: P[arms] += np.array([0, .05, 1.02])
        P *= sc[:, None, None]; X = P[..., 0] * cs[:, None] - P[..., 1] * sn[:, None]; Y = P[..., 0] * sn[:, None] + P[..., 1] * cs[:, None]; VV.append(np.stack([X + pos[:, None, 0], Y + pos[:, None, 1], P[..., 2] + pos[:, None, 2]], -1).reshape(-1, 3)); FF.append((np.arange(n)[:, None, None] * 8 + Q[None] + off).reshape(-1, 4)); CC.append(np.repeat(c, 8, 0)); off += n * 8
    return np.concatenate(VV), np.concatenate(FF), np.concatenate(CC)
def sheet(prof, a, name, m, smooth=True, p=3.2):
    """sweep a profile [(dx, dy, z)...] round the bowl"""
    n = len(a); V = np.concatenate([np.concatenate([ring(a, PX + d, PY + d, p), np.full((n, 1), z)], 1) for d, z in prof]); F = [(k * n + i, k * n + i + 1, (k + 1) * n + i + 1, (k + 1) * n + i) for k in range(len(prof) - 1) for i in range(n - 1)]; u = np.concatenate([np.stack([np.linspace(0, 1, n), np.full(n, k / (len(prof) - 1))], 1) for k in range(len(prof))]); return new(name, V, F, [m], smooth=smooth, uv=u)
def emis(name, c, s): m = D.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]; p.inputs["Base Color"].default_value = lin(c); p.inputs["Emission Color"].default_value = lin(c); p.inputs["Emission Strength"].default_value = s; return m
def boards(a, words, c1, c2):
    from subprocess import run
    f = f"{T}/boards.png"; code = f"from PIL import Image,ImageDraw,ImageFont\nim=Image.new('RGB',(4096,96),'{c1}');d=ImageDraw.Draw(im);f=ImageFont.truetype(r'{H}/../assets/fonts/Montserrat-900.ttf',58);x=30\nw={words!r};i=0\nwhile x<4096:\n  s=w[i%len(w)];d.text((x,48),s,font=f,fill='{c2}',anchor='lm');x+=d.textlength(s,font=f)+90;i+=1\nimport os;t=r'{f}'+f'.{{os.getpid()}}.png';im.save(t);os.replace(t,r'{f}')"; run([H + "/../.venv/bin/python", "-c", code], check=True)
    m = D.materials.new("boards"); m.use_nodes = True; n, L = m.node_tree.nodes, m.node_tree.links.new; i = n.new("ShaderNodeTexImage"); i.image = D.images.load(f, check_existing=False); u = n.new("ShaderNodeUVMap"); u.uv_map = "uv"; s = n.new("ShaderNodeMapping"); s.inputs["Scale"].default_value = (-9, 1, 1); L(u.outputs[0], s.inputs[0]); L(s.outputs[0], i.inputs[0]); p = n["Principled BSDF"]; L(i.outputs[0], p.inputs["Base Color"]); L(i.outputs[0], p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value = .75; return sheet([(13, .1), (13, 3.0)], a, "boards", m)
def goal(x, s):
    m = mat("post", col="#f4f4f2", rough=.35, space="obj"); W, Z, dp = 11.2, 7.4, 6.0
    def tube(P, r, m_): c = D.curves.new("t", "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 3; q = c.splines.new("POLY"); q.points.add(len(P) - 1); [setattr(q.points[i], "co", (*p, 1)) for i, p in enumerate(P)]; o = D.objects.new("t", c); c.materials.append(m_); bpy.context.scene.collection.objects.link(o); return o
    tube([(x, -W, 0), (x, -W, Z), (x, W, Z), (x, W, 0)], .22, m); net = mat("net", col="#e9edf2", rough=.6, space="obj"); c = D.curves.new("net", "CURVE"); c.dimensions = "3D"; c.bevel_depth = .028; c.bevel_resolution = 0
    def ln(P): q = c.splines.new("POLY"); q.points.add(len(P) - 1); [setattr(q.points[i], "co", (*p, 1)) for i, p in enumerate(P)]
    prof = lambda t: (x + s * (min(t, .35) / .35 * 3.0 + max(0, t - .35) / .65 * (dp - 3.0)), Z - max(0, t - .35) / .65 * Z - .25 * math.sin(min(1, t / .35) * math.pi))
    for i in range(33): y = -W + i * 2 * W / 32; ln([(prof(t)[0], y, max(.02, prof(t)[1])) for t in np.linspace(0, 1, 16)])
    for t in np.linspace(0, 1, 20): ln([(prof(t)[0], -W, max(.02, prof(t)[1])), (prof(t)[0], W, max(.02, prof(t)[1]))])
    for y in (-W, W):
        for z in np.linspace(.3, Z, 11): e = 3.0 + (dp - 3.0) * (1 - z / Z); ln([(x, y, z), (x + s * e, y, z)])
        for k in np.linspace(0, dp, 9): ln([(x + s * k, y, 0), (x + s * k, y, Z if k <= 3 else Z * (1 - (k - 3) / (dp - 3)))])
    o = D.objects.new("net", c); c.materials.append(net); bpy.context.scene.collection.objects.link(o); return o
def ball(r=.46):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7, radius=1); o = bpy.context.object; o.name = "ball"; me = o.data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); co /= np.linalg.norm(co, axis=1)[:, None]; g = (1 + 5 ** .5) / 2
    I = np.array([p for a in (-1, 1) for b in (-g, g) for p in ((0, a, b), (a, b, 0), (b, 0, a))], float); I /= np.linalg.norm(I[0]); X = []
    for i in range(12):
        for j in range(i):
            for k in range(j):
                if min(I[i] @ I[j], I[j] @ I[k], I[i] @ I[k]) > .4: v = I[i] + I[j] + I[k]; X.append(v / np.linalg.norm(v))
    S = np.concatenate([co @ I.T / 2.32744, co @ np.array(X).T / 2.26728], 1); w = S.argmax(1); t = np.sort(S, 1); gap = (t[:, -1] - t[:, -2]) * 2.3; seam = np.clip(1 - gap / .035, 0, 1); co *= (r * (1 + .018 * (1 - np.exp(-gap / .05)) - .012 * seam))[:, None]; me.vertices.foreach_set("co", co.reshape(-1).astype(np.float32)); c = np.where((w < 12)[:, None], .018, .82) * (1 - .75 * seam[:, None]); a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.concatenate([np.repeat(c, 3, 1), np.ones((n, 1))], 1).astype(np.float32).reshape(-1)); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.materials.append(vcol("ballm", .33)); me.update(); o.rotation_mode = "QUATERNION"; return o
def stadium(pal=("#a51220", "#c4161c", "#0f6b3a", "#efece4", "#7d1420", "#23282f", "#e6c34a"), seed=3, crowd=1.0):
    r = np.random.RandomState(seed); S = bpy.context.scene; a = np.linspace(0, 2 * math.pi, 361)
    k = 1.045; o = new("pitch", [(-PX * k, -PY * k * 1.0, 0), (PX * k, -PY * k, 0), (PX * k, PY * k, 0), (-PX * k, PY * k, 0)], [(0, 1, 2, 3)], uv=[(0, 0), (1, 0), (1, 1), (0, 1)]); m = D.materials.new("pitch"); m.use_nodes = True; n, L = m.node_tree.nodes, m.node_tree.links.new; i = n.new("ShaderNodeTexImage"); i.image = D.images.load(T + "/pitch.png"); i.interpolation = "Cubic"; p = n["Principled BSDF"]; hs = n.new("ShaderNodeHueSaturation"); hs.inputs["Value"].default_value = .72; L(i.outputs[0], hs.inputs["Color"]); L(hs.outputs[0], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = .85; p.inputs["Specular IOR Level"].default_value = .15; g = n.new("ShaderNodeTexCoord"); q = n.new("ShaderNodeTexNoise"); q.inputs["Scale"].default_value = 7; q.inputs["Detail"].default_value = 6; L(g.outputs["Object"], q.inputs["Vector"]); b = n.new("ShaderNodeBump"); b.inputs["Strength"].default_value = .5; b.inputs["Distance"].default_value = .12; L(q.outputs[0], b.inputs["Height"]); L(b.outputs[0], p.inputs["Normal"]); o.data.materials.append(m)
    out = new("track", [(-700, -700, -.05), (700, -700, -.05), (700, 700, -.05), (-700, 700, -.05)], [(0, 1, 2, 3)], [mat("outer", col="#2f6b28", rough=.9, space="obj")]); con, dark = mat("concrete", col="#6d7078", rough=.9, space="obj"), mat("darkc", col="#23262e", rough=.8, space="obj"); boards(a, ["FOOTBALL", "THE FINAL", "EVERY NIGHT", "NEVER STOP"], "#101a3c", "#f4f1e6")
    rows, P, A = [], [], []
    def tier(d0, z0, n, dd, dz):
        prof = [(d0, z0 - 3.5)]
        for j in range(n): prof += [(d0 + j * dd, z0 + j * dz), (d0 + (j + 1) * dd, z0 + j * dz)]; rows.append((d0 + j * dd + dd * .55, z0 + j * dz))
        sheet(prof, a, "tier", con, False); return d0 + n * dd, z0 + n * dz
    d, z = tier(20, 4, 17, 2.7, 1.45); sheet([(d - 1, z - 1), (d - 1, z + 3.8)], a, "wall", dark); sheet([(d - 3, z + 3.8), (d - 3, z + 6.6)], a, "ledge", emis("band", "#1b2f7a", .9)); d2, z2 = tier(d - 3, z + 8, 16, 2.5, 1.9)
    for d_, z_ in rows:
        per = 2 * math.pi * math.hypot(PX + d_, PY + d_) / 2 ** .5; n = int(per / 2.0 * crowd); t = np.sort(r.rand(n)) * 2 * math.pi if crowd < 1 else (np.arange(n) + r.uniform(-.22, .22, n)) / n * 2 * math.pi; xy = ring(t, PX + d_, PY + d_); xy2 = ring(t + 1e-3, PX + d_, PY + d_); keep = (r.rand(n) > .05) & (np.abs(((t * 26 / 6.283) % 1) - .5) < .46); P.append(np.concatenate([xy, np.full((n, 1), z_)], 1)[keep]); tg = xy2 - xy; A.append(np.arctan2(tg[:, 1], tg[:, 0])[keep])
    P, A = np.concatenate(P), np.concatenate(A); g = r.randint(0, 3, len(P)); objs = []; m = vcol("crowd", .85)
    for q in range(3): V, F, C = people(P[g == q], A[g == q], r, pal); o = new(f"crowd{q}", V, F, [m], col=C); objs.append(o)
    roof = mat("roof", col="#4d515b", rough=.6, space="obj"); sheet([(d2 + 10, z2 + 12), (d2 - 30, z2 + 20), (d2 - 46, z2 + 21.5), (d2 - 46, z2 + 20), (d2 - 30, z2 + 18.6), (d2 + 10, z2 + 10)], a, "roof", roof); sheet([(d2 + 10, 0), (d2 + 10, z2 + 12)], a, "back", dark)
    for t in np.linspace(0, 2 * math.pi, 73)[:-1]:              # roof ribs
        x0, x1 = ring(np.array([t]), PX + d2 + 8, PY + d2 + 8)[0], ring(np.array([t]), PX + d2 - 46, PY + d2 - 46)[0]; c = D.curves.new("rib", "CURVE"); c.dimensions = "3D"; c.bevel_depth = .5; q = c.splines.new("POLY"); q.points.add(2); mid = (x0 * .74 + x1 * .26); q.points[0].co = (*x0, z2 + 9.5, 1); q.points[1].co = (*mid, z2 + 14.6, 1); q.points[2].co = (*x1, z2 + 19.4, 1); c.materials.append(roof); o = D.objects.new("rib", c); S.collection.objects.link(o)
    lampm = emis("lamp", "#f3f7ff", 32); t = np.linspace(0, 2 * math.pi, 151)[:-1]; xy = ring(t, PX + d2 - 46.4, PY + d2 - 46.4); cube = np.array([(x, y, w) for w in (-1, 1) for y in (-1, 1) for x in (-1, 1)], np.float32) * np.array([1.0, 1.0, .75]); Q = np.array([(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]); V = (cube[None] + np.concatenate([xy, np.full((len(t), 1), z2 + 20)], 1)[:, None]).reshape(-1, 3); new("lamps", V, (np.arange(len(t))[:, None, None] * 8 + Q[None]).reshape(-1, 4), [lampm])
    goal(PX * .9999, 1); goal(-PX * .9999, -1); return objs
def lights(key=(-.5, -.75, 1.0), k=3.6, rim=2.6, amb=.55):
    S = bpy.context.scene; w = D.worlds.new("night"); S.world = w; w.use_nodes = True; n, L = w.node_tree.nodes, w.node_tree.links.new; g = n.new("ShaderNodeTexCoord"); z = n.new("ShaderNodeSeparateXYZ"); L(g.outputs["Generated"], z.inputs[0]); c = n.new("ShaderNodeValToRGB"); e = c.color_ramp.elements; e[0].position, e[0].color = .0, (.034, .050, .115, 1); e[1].position, e[1].color = .75, (.003, .007, .030, 1); L(z.outputs[2], c.inputs[0]); b = n["Background"]; L(c.outputs[0], b.inputs[0]); lp = n.new("ShaderNodeLightPath"); mx = n.new("ShaderNodeMapRange"); mx.inputs[3].default_value = amb * 7; mx.inputs[4].default_value = 1.0; L(lp.outputs["Is Camera Ray"], mx.inputs[0]); L(mx.outputs[0], b.inputs[1])
    def sun(d, e, c, ang): l = D.lights.new("sun", "SUN"); l.energy = e; l.color = c; l.angle = math.radians(ang); o = D.objects.new("sun", l); S.collection.objects.link(o); o.rotation_euler = (-Vector(d)).to_track_quat("-Z", "Y").to_euler(); return o
    return [sun(key, k, (1, .965, .90), 2.5), sun((-key[0] * 1.2, -key[1] * 1.2, .75), rim, (.78, .88, 1), 3), sun((key[1], -key[0], 1.1), k * .28, (1, 1, 1), 8)]
def confetti(n, box, f0, f1, seed=2, cols=("#e6c34a", "#c4161c", "#0f6b3a", "#f4f1e6", "#4a86d8")):
    r = np.random.RandomState(seed); ms = [emis("cf" + c, c, .35) for c in cols]; me = []
    for m in ms: q = D.meshes.new("cf"); q.from_pydata([(-.13, -.08, 0), (.13, -.08, 0), (.13, .08, .02), (-.13, .08, .02)], [], [(0, 1, 2, 3)]); q.materials.append(m); me.append(q)
    from body import linear
    for i in range(n):
        o = D.objects.new("cf", me[i % len(me)]); bpy.context.scene.collection.objects.link(o); p = np.array([r.uniform(box[k], box[k + 1]) for k in (0, 2, 4)]); v = np.array([r.normal(0, .8), r.normal(0, .8), -r.uniform(2.6, 4.6)]); w = r.normal(0, 5, 3); s = r.uniform(.7, 1.4); o.scale = (s,) * 3
        for f in range(f0, f1 + 1, 4): t = (f - f0) / 24; o.location = p + v * t + np.array([math.sin(t * 3 + i) * .4, math.cos(t * 2.3 + i) * .4, 0]); o.rotation_euler = w * t; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        linear(o)

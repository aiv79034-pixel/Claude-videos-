"""Jointed blocky footballer: thigh/shin, upper arm/forearm, waist, neck. Studs, z up, front +y, right hand +x. 'Swing forward' = +rx, knee bend = -rx, lean forward = -rx."""
import bpy, os, math, random, numpy as np
from mathutils import Matrix, Vector, Quaternion, Euler
H = os.path.dirname(os.path.abspath(__file__)); T = H + "/tex"; D = bpy.data
def lin(h): h = h.lstrip("#"); f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4; return tuple(f(int(h[i:i+2], 16) / 255) for i in (0, 2, 4)) + (1,)
_M = {}
def mat(name, img=None, col="#888888", rough=.75, sss=0.0, bump=.35, spec=.35, sheen=0.0, seq=None, under=None, alpha=False, coat=0.0, noise=0.0, nscale=40, emit=0.0, fade=None, space="rest"):
    if name in _M: return _M[name]
    m = D.materials.new(name); m.use_nodes = True; t = m.node_tree; n, L = t.nodes, t.links.new; p = n["Principled BSDF"]; p.inputs["Roughness"].default_value = rough; p.inputs["Specular IOR Level"].default_value = spec
    p.inputs["Subsurface Weight"].default_value = sss; p.inputs["Subsurface Radius"].default_value = (.12, .05, .03); p.inputs["Sheen Weight"].default_value = sheen; p.inputs["Coat Weight"].default_value = coat; base = None
    if img:
        i = n.new("ShaderNodeTexImage"); i.image = D.images.load(f"{T}/{img}.png", check_existing=True); i.interpolation = "Cubic"; i.extension = "EXTEND"; L(i.outputs[0], p.inputs["Base Color"])
        h = n.new("ShaderNodeTexImage"); h.image = D.images.load(f"{T}/{img}_h.png", check_existing=True); h.image.colorspace_settings.name = "Non-Color"; h.interpolation = "Cubic"; h.extension = "EXTEND"; b = n.new("ShaderNodeBump"); b.inputs["Strength"].default_value = bump; b.inputs["Distance"].default_value = .10; L(h.outputs[0], b.inputs["Height"]); L(b.outputs[0], p.inputs["Normal"])
    else:
        g = n.new("ShaderNodeAttribute") if space == "rest" else n.new("ShaderNodeTexCoord"); vec = "Vector" if space == "rest" else "Object"; setattr(g, "attribute_name", "rest") if space == "rest" else None; a = n.new("ShaderNodeTexNoise"); a.inputs["Scale"].default_value = 2.2; a.inputs["Detail"].default_value = 3; L(g.outputs[vec], a.inputs["Vector"]); x = n.new("ShaderNodeMix"); x.data_type = "RGBA"; c = lin(col); x.inputs[6].default_value = tuple(v * (.86 if k else .96) for k, v in enumerate(c[:3])) + (1,); x.inputs[7].default_value = tuple(min(1, v * 1.05) for v in c[:3]) + (1,); L(a.outputs[0], x.inputs[0]); base = x.outputs[2]
        if noise: q = n.new("ShaderNodeTexNoise"); q.inputs["Scale"].default_value = nscale; q.inputs["Detail"].default_value = 4; L(g.outputs[vec], q.inputs["Vector"]); b = n.new("ShaderNodeBump"); b.inputs["Strength"].default_value = noise; b.inputs["Distance"].default_value = .03; L(q.outputs[0], b.inputs["Height"]); L(b.outputs[0], p.inputs["Normal"])
        if fade:                                       # skin -> hair going up the head
            z = n.new("ShaderNodeSeparateXYZ"); L(g.outputs[vec], z.inputs[0]); mr = n.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; L(z.outputs[2], mr.inputs[0]); mr.inputs[1].default_value, mr.inputs[2].default_value = fade[1], fade[2]
            k = n.new("ShaderNodeTexNoise"); k.inputs["Scale"].default_value = 38; L(g.outputs[vec], k.inputs["Vector"]); ma = n.new("ShaderNodeMath"); ma.operation = "MULTIPLY_ADD"; ma.use_clamp = True; L(k.outputs[0], ma.inputs[0]); ma.inputs[1].default_value = .55; mb = n.new("ShaderNodeMath"); mb.operation = "MULTIPLY_ADD"; mb.use_clamp = True; L(mr.outputs[0], mb.inputs[0]); mb.inputs[1].default_value = 1.5; mb.inputs[2].default_value = -.28; ma.inputs[2].default_value = -.28; ad_ = n.new("ShaderNodeMath"); ad_.use_clamp = True; L(mb.outputs[0], ad_.inputs[0]); sc = n.new("ShaderNodeMath"); sc.operation = "MULTIPLY"; L(mb.outputs[0], sc.inputs[0]); L(ma.outputs[0], sc.inputs[1]); L(sc.outputs[0], ad_.inputs[1])
            w = n.new("ShaderNodeMix"); w.data_type = "RGBA"; L(ad_.outputs[0], w.inputs[0]); w.inputs[6].default_value = lin(fade[0]); L(base, w.inputs[7]); base = w.outputs[2]
        if seq:
            i = n.new("ShaderNodeTexImage"); im = D.images.load(seq, check_existing=False); i.image = im; im["face"] = os.path.dirname(seq) if os.path.exists(seq.replace("0001.png", "0002.png")) else ""; i.interpolation = "Cubic"; i.extension = "CLIP"; y = n.new("ShaderNodeMix"); y.data_type = "RGBA"; L(i.outputs["Alpha"], y.inputs[0]); L(base, y.inputs[6]); L(i.outputs["Color"], y.inputs[7]); base = y.outputs[2]
        L(base, p.inputs["Base Color"])
        if emit: p.inputs["Emission Color"].default_value = lin(col); p.inputs["Emission Strength"].default_value = emit
    _M[name] = m; return m
LOD = [1.0]
def box(size, loc=(0, 0, 0), r=.12, step=.085, flare=0.0, uvm="wrap", waist=0.0):
    """rounded box with a fine grid. uvm: wrap = 4 sides in a strip (front, back, right, left), jersey = front, back, sides, front = one square on the front"""
    sx, sy, sz = size; V, F, UV, idx = [], [], [], {}; step = step * LOD[0]
    def ax(L): n = max(2, int(round(L / step))); a = np.linspace(-1, 1, n + 1); return a
    X, Y, Z = ax(sx), ax(sy), ax(sz); hs = np.array([sx, sy, sz]) / 2
    def vid(p):
        k = tuple(np.round(p, 5))
        if k not in idx:
            q = np.array(p) * hs; c = np.clip(q, -(hs - r), hs - r); d = q - c; l = np.linalg.norm(d)
            if l > 1e-9: m = np.abs(d).max(); q = c + d / l * r * min(1, m / r) if np.count_nonzero(np.abs(d) > 1e-9) > 1 else q
            if flare: f = 1 + flare * max(0, -p[2]) ** 2; q[0] *= f; q[1] *= f
            if waist: f = 1 - waist * math.exp(-((p[2] + .35) / .45) ** 2); q[0] *= f
            idx[k] = len(V); V.append(q + np.array(loc))
        return idx[k]
    def side(A, B, make, uv):
        for i in range(len(A) - 1):
            for j in range(len(B) - 1):
                c = [(A[i], B[j]), (A[i+1], B[j]), (A[i+1], B[j+1]), (A[i], B[j+1])]; F.append([vid(make(*q)) for q in c]); UV.append([uv(*q) for q in c])
    n = {"wrap": 4, "jersey": 3, "front": 1}[uvm]; S = lambda k, u, v: ((k + (u + 1) / 2) / n, (v + 1) / 2); off = lambda u, v: (-5.0, -5.0)
    side(X[::-1], Z, lambda a, b: (a, 1, b), lambda a, b: S(0, -a, b))                                     # front (seen from +y, +x is on the left)
    side(X, Z, lambda a, b: (a, -1, b), (lambda a, b: S(1, a, b)) if n > 1 else off)                       # back
    side(Y, Z, lambda a, b: (1, a, b), (lambda a, b: S(2, a, b)) if n > 1 else off)                        # right
    side(Y[::-1], Z, lambda a, b: (-1, a, b), (lambda a, b: S(3 if n == 4 else 2, -a, b)) if n > 1 else off)   # left
    lo = (lambda a, b: S(0, a * .9, -.98)) if n > 1 else off; hi = (lambda a, b: S(n - 1, a * .3 - .65, .3)) if n > 1 else off
    side(X, Y, lambda a, b: (a, b, 1), hi); side(X[::-1], Y, lambda a, b: (a, b, -1), lo); return np.array(V), F, UV
def lock(p0, p1, p2, w, th, up=(0, 0, 1), n=9, m=8, tip=.05):
    """one thick lock of hair: tapered curved blade with a ridge"""
    P = [np.array(p, float) for p in (p0, p1, p2)]; V, F = [], []; up = np.array(up, float)
    for i in range(n + 1):
        t = i / n; c = (1-t)**2*P[0] + 2*t*(1-t)*P[1] + t*t*P[2]; d = 2*(1-t)*(P[1]-P[0]) + 2*t*(P[2]-P[1]); d /= np.linalg.norm(d) + 1e-9; s = np.cross(d, up); s /= np.linalg.norm(s) + 1e-9; q = np.cross(s, d); k = (math.sin(min(1, t * 1.7 + .42) * math.pi / 2) if t < .4 else 1) * (1 - ((t - .25) / .75) ** 1.7 if t > .25 else 1); k = max(k, tip)
        for j in range(m): a = j / m * 2 * math.pi; e = 1 + .22 * math.cos(3 * a); V.append(c + s * math.cos(a) * w / 2 * k * e + q * math.sin(a) * th / 2 * k * e)
    for i in range(n):
        for j in range(m): F.append([i*m+j, i*m+(j+1) % m, (i+1)*m+(j+1) % m, (i+1)*m+j])
    F.append(list(range(m))[::-1]); F.append([n*m+j for j in range(m)]); return np.array(V), F, [[(0, 0)] * len(f) for f in F]
class Mesh:
    def __init__(s): s.V, s.F, s.UV, s.MI, s.M, s.n, s.W = [], [], [], [], [], 0, []
    def add(s, g, m, bone):
        """bone = name, or (lower, upper, z joint, half band) for a smooth joint"""
        V, F, UV = g
        if m not in s.M: s.M.append(m)
        s.V.append(V); s.F += [[i + s.n for i in f] for f in F]; s.UV += UV; s.MI += [s.M.index(m)] * len(F)
        if isinstance(bone, str): s.W.append((bone, s.n, np.ones(len(V))))
        else: lo, hi, z, b = bone; t = np.clip((V[:, 2] - (z - b)) / (2 * b), 0, 1); t = t * t * (3 - 2 * t); s.W.append((hi, s.n, t)); s.W.append((lo, s.n, 1 - t))
        s.n += len(V)
    def build(s, name, arm, col):
        me = D.meshes.new(name); me.from_pydata(np.concatenate(s.V).tolist(), [], s.F); [me.materials.append(m) for m in s.M]; me.polygons.foreach_set("material_index", s.MI); me.polygons.foreach_set("use_smooth", [True] * len(s.F))
        at = me.attributes.new("rest", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", np.concatenate(s.V).astype(np.float32).reshape(-1)); uv = me.uv_layers.new(name="uv"); uv.data.foreach_set("uv", np.array([c for f in s.UV for c in f], np.float32).reshape(-1)); me.update(); o = D.objects.new(name, me); col.objects.link(o)
        for b, off, w in s.W:
            g = o.vertex_groups.get(b) or o.vertex_groups.new(name=b)
            for v in np.unique(np.round(w, 3)):
                if v > 0: g.add((np.nonzero(np.round(w, 3) == v)[0] + off).tolist(), float(v), "REPLACE")
        a = o.modifiers.new("arm", "ARMATURE"); a.object = arm; a.use_deform_preserve_volume = True; o.parent = arm; return o
JO = dict(Hips=(None, (0, 0, 2.0)), Spine=("Hips", (0, 0, 2.55)), Head=("Spine", (0, 0, 4.0)), ArmR=("Spine", (1.36, 0, 3.62)), ForeR=("ArmR", (1.5, 0, 2.98)), ArmL=("Spine", (-1.36, 0, 3.62)), ForeL=("ArmL", (-1.5, 0, 2.98)),
    LegR=("Hips", (.5, 0, 1.98)), ShinR=("LegR", (.5, 0, 1.02)), LegL=("Hips", (-.5, 0, 1.98)), ShinL=("LegL", (-.5, 0, 1.02)))
def hair(ms, style, col, z0, rng, skin="#c98d63"):
    """styles by name; every real player gets the one worn in that year"""
    m = mat("hair" + col, col=col, rough=.55, spec=.35, coat=.0, noise=.25, nscale=16); wet = mat("wet" + col, col=col, rough=.52, spec=.28, coat=.0, noise=.2, nscale=16); T_ = z0 + 1.20; B = "Head"; U = rng.uniform
    def shell(lo, hi, side_h=.78, mm=None):             # clipped sides: skin at lo, full hair at hi
        f = mat(f"fade{col}{skin}{lo}{hi}", col=col, rough=.75, noise=.55, nscale=70, fade=(skin, z0 + lo, z0 + hi)) if mm is None else mm
        ms.add(box((1.295, 1.02, side_h), (0, -.125, T_ - side_h / 2 + .03), .20), f, B); ms.add(box((1.24, .26, side_h + .22), (0, -.505, T_ - side_h / 2 - .08), .12), f, B)
    def top(rows, cols, fn, mm, y0=.56, dy=.16, w=1.18, vol=1.5):
        for i in range(rows):
            for j in range(cols):
                x = -w / 2 + (j + .5 * (i % 2)) * w / (cols - .5) + U(-.05, .05); y = y0 - i * dy + U(-.05, .05); g = list(fn(x, y, i / max(1, rows - 1))); up = lambda q: (q[0], q[1], T_ + (q[2] - T_) * vol); g[0] = (g[0][0], g[0][1], T_ - .10); g[1], g[2], g[3], g[4] = up(g[1]), up(g[2]), g[3] * 1.22, g[4] * 1.3; ms.add(lock(*g), mm, B)
    cap = lambda mm, h=.24: (ms.add(box((1.23, 1.10, h + .06), (0, -.035, T_ + .01), .14), mm, B), [ms.add(lock((x + U(-.03, .03), .555, T_ - .17 + .05 * abs(x) + U(-.03, .03)), (x * 1.02, .70 + U(-.02, .04), T_ + .02), (x * 1.0 + U(-.05, .10), .46, T_ + .24 + U(-.04, .06)), .25, .13, (0, 1, .2)), mm, B) for x in np.linspace(-.56, .56, 9)])
    if style == "now26":                                # neat fade, top combed up and to the side
        shell(.26, .72); cap(m); top(7, 8, lambda x, y, k: ((x, y, T_ + .02), (x + .02, y + .10 * (1 - k), T_ + .30 - .10 * k + U(-.02, .03)), (x + .17 + U(-.03, .05), y - .12 + U(-.04, .04), T_ + .33 - .14 * k + U(-.04, .05)), U(.25, .33), .15, (0, 1, .3)), m)
    elif style == "fade22":                             # very short sides, short textured top lying forward
        shell(.28, .80); cap(m, .20); top(8, 8, lambda x, y, k: ((x, y - .06, T_ + .02), (x + U(-.05, .05), y + .02, T_ + .20 + U(-.02, .04)), (x + U(-.12, .12), y + .13, T_ + .15 + U(-.04, .06)), U(.20, .27), .13, (0, 0, 1)), m, dy=.14)
    elif style == "goatee18":                           # tight fade, short top with a small swept front
        shell(.42, .90); cap(m, .20); top(7, 8, lambda x, y, k: ((x, y, T_ + .02), (x, y + .09, T_ + .20 - .05 * k), (x - .10 + U(-.03, .03), y + .02, T_ + .26 - .10 * k + U(-.03, .03)), U(.23, .30), .13, (0, 1, .4)), m)
    elif style == "line14":                             # clipped sides with the shaved zigzag, quiff to one side
        shell(.30, .66); cap(m); top(7, 8, lambda x, y, k: ((x, y, T_ + .02), (x - .02, y + .12 * (1 - k), T_ + .32 - .14 * k), (x - .20 + U(-.04, .03), y - .10, T_ + .37 - .20 * k + U(-.03, .05)), U(.26, .34), .15, (0, 1, .3)), wet)
        sk = mat("line", col="#e3b48c", rough=.6); Q = [(.36, .98), (.05, .86), (.17, .70), (-.30, .60)]
        for (y0, a), (y1, b) in zip(Q, Q[1:]):
            L_ = math.hypot(y1 - y0, b - a); g = box((.022, L_ + .03, .048), (0, 0, 0), .010, .06); t = math.atan2(b - a, y1 - y0); c, q = math.cos(t), math.sin(t); V = g[0]; V = np.stack([V[:, 0] + .652, V[:, 1] * c - V[:, 2] * q + (y0 + y1) / 2, V[:, 1] * q + V[:, 2] * c + z0 + (a + b) / 2], 1); ms.add((V, g[1], g[2]), sk, B)
    elif style == "slick16":                            # side parting, combed back
        shell(.10, .50); cap(wet); top(7, 9, lambda x, y, k: ((x, y + .02, T_ + .02), (x + .05, y + .04, T_ + .24 - .06 * k), (x + .20, y - .24, T_ + .20 - .08 * k + U(-.02, .02)), U(.22, .28), .11, (0, 0, 1)), wet)
    elif style == "spiky10":                            # short wet spikes
        shell(.22, .52); cap(wet); top(7, 8, lambda x, y, k: ((x, y, T_), (x * 1.04, y + .05, T_ + .19), (x * 1.10 + U(-.08, .08), y + (.12 if k < .2 else U(-.10, .08)), T_ + U(.30, .46) - .10 * k), U(.18, .24), .14, (0, 1, .2)), wet)
        for sx in (-1, 1):
            for k in range(5): y = .36 - k * .19; ms.add(lock((sx * .56, y, T_ + .04), (sx * .70, y, T_ - .02), (sx * .655, y - .05, T_ - .26), .20, .07, (sx, 0, 0)), wet, B)
    elif style == "wet06":                              # long wet waves, off the forehead, over the ears and neck
        shell(0, 0, .74, wet); cap(wet, .28); top(8, 8, lambda x, y, k: ((x, y + .04, T_ + .04), (x + U(-.05, .05), y + .02, T_ + .30 - .08 * k), (x * 1.08 + U(-.10, .10), y - .30, T_ + .22 - .12 * k + U(-.05, .05)), U(.20, .27), .13, (0, 0, 1)), wet)
        for sx in (-1, 1):
            for k in range(7):
                y = .42 - k * .155; ms.add(lock((sx * .56, y + .05, T_ + .10), (sx * (.76 + U(0, .05)), y, T_ - .16), (sx * (.64 + U(0, .06)), y - .16, T_ - .56 - .06 * (k % 3) - .03 * k), .24, .12, (sx, 0, 0)), wet, B)
        for k in range(9): x = -.58 + k * .145; ms.add(lock((x, -.58, T_ - .1), (x + U(-.05, .05), -.80, T_ - .55), (x * 1.05 + U(-.06, .06), -.68, T_ - 1.10 - U(0, .16)), .22, .12, (0, -1, 0)), wet, B)
        for x in (-.32, .12, .40): ms.add(lock((x, .50, T_ + .12), (x + .05, .72, T_ + .10), (x + .10, .645, T_ - .22), .11, .06, (0, 1, 0)), wet, B)
    elif style in ("curls03", "curls04", "boy", "curls", "longcurls"):
        hi = mat("streak" + style, col={"curls03": "#c89a55", "curls04": "#a8763d"}.get(style, col), rough=.45, noise=.25, nscale=16); long = style == "longcurls"
        shell(.02, .30, .82 if not long else .95); cap(m, .26); n = {"boy": 105, "curls": 110, "longcurls": 230}.get(style, 120); mix_ = {"curls03": .45, "curls04": .26}.get(style, 0)
        for i in range(n):
            a = U(0, 6.283); e = U(.02, 1.45); dx = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)]); p = np.array([0, -.05, T_ - .10]) + dx * np.array([.64, .60, .24]); fr = p[1] > .30
            if long and not fr: p[2] -= U(0, .95); p[:2] *= 1.08
            elif not fr: p[2] -= U(0, .34)
            q = np.cross(dx, [U(-1, 1), U(-1, 1), .3]); q /= np.linalg.norm(q) + 1e-9; z = .16 if style == "boy" else .13; out = dx * z + np.array([0, .05 if fr else 0, .03]); w = U(.17, .23) * (1.15 if style == "boy" else 1)
            ms.add(lock(p, p + out * 1.5 + q * .12, p + out * .7 + q * (.27 if style == "boy" else .21) + np.array([0, 0, -.06 if (fr or style == "boy") else 0]), w, .12, dx, n=7), hi if rng.random() < mix_ else m, B)
    elif style == "noodle18":                           # Madrid 2017-18: dark clipped sides, loose curls with bleached tips
        shell(.34, .74); cap(m, .26); tip = mat("tip", col="#c4924a", rough=.42, noise=.2, nscale=16); mid = mat("tipm", col="#8a5f33", rough=.42, noise=.2, nscale=16)
        for i in range(190):
            x, y = U(-.60, .60), U(-.56, .58); p = np.array([x, y, T_ + U(.02, .14) - .10 * (y > .45)]); a = U(0, 6.283); s_ = np.array([math.cos(a), math.sin(a), 0]) * U(.08, .14); h = U(.24, .44) * (1.12 if y > .1 else .85); q = p + np.array([x * .10, .05 + (.10 if y > .3 else 0), h * .55]); e = p + np.array([x * .16, .08, h])
            ms.add(lock(p, p + s_ + [0, 0, h * .3], q, .13, .11, (0, 1, .2), n=6, tip=.9), m, B); ms.add(lock(q, q - s_ * 1.3 + [0, 0, h * .38], e + s_ * .5, .115, .095, (0, 1, .2), n=7, tip=.25), tip if rng.random() < .52 else (mid if rng.random() < .5 else m), B)
    elif style == "afro":                               # big loose curls all round
        cap(m, .3); ms.add(box((1.34, 1.06, 1.0), (0, -.16, T_ - .42), .25), m, B)
        for i in range(300):
            a = U(0, 6.283); e = U(-.55, 1.5); dx = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)]); 
            if dx[1] > .45 and dx[2] < .30: continue
            p = np.array([0, -.12, T_ - .22]) + dx * np.array([.74, .72, .52]); q = np.cross(dx, [U(-1, 1), U(-1, 1), .3]); q /= np.linalg.norm(q) + 1e-9; ms.add(lock(p, p + dx * .26 + q * .14, p + dx * .10 + q * .28, .23, .17, dx, n=6, m=6), m, B)
    elif style == "long":                               # straight hair to the jaw, parted
        ms.add(box((1.34, 1.10, .80), (0, -.10, T_ - .30), .24), m, B); ms.add(box((1.28, .34, 1.25), (0, -.54, T_ - .62), .16), m, B)
        for sx in (-1, 1):
            for k in range(8): y = .56 - k * .15; ms.add(lock((sx * .06, y, T_ + .14), (sx * .74, y + .02, T_ + .16), (sx * (.70 + U(0, .05)), y - .04, T_ - .95 - U(0, .15) if k > 1 else T_ - .55), .27, .14, (sx, 0, .3)), m, B)
        for k in range(8): x = -.56 + k * .16; ms.add(lock((x, -.5, T_ + .08), (x, -.86, T_ - .3), (x, -.70, T_ - 1.28), .26, .14, (0, -1, 0)), m, B)
    elif style == "bun":                                # pulled back into a small knot
        shell(.05, .34); cap(wet); top(6, 9, lambda x, y, k: ((x, y + .05, T_ + .02), (x, y - .10, T_ + .13), (x * .92, y - .36, T_ + .10), .20, .09, (0, 0, 1)), wet, vol=1.0); ms.add(box((.36, .30, .32), (0, -.72, T_ + .02), .14), wet, B)
    elif style == "bald": pass
    elif style == "leo26":                              # brown, short sides, top brushed to the side
        shell(.36, .80); cap(m); top(7, 9, lambda x, y, k: ((x, y, T_ + .02), (x + .03, y + .10 * (1 - k), T_ + .26 - .08 * k), (x + .22 + U(-.03, .05), y - .02 + U(-.05, .05), T_ + .24 - .12 * k + U(-.03, .04)), U(.21, .28), .13, (0, 1, .5)), m)
    elif style == "buzz": shell(.34, .72, .86); ms.add(box((1.20, 1.08, .17), (0, -.04, T_ + .0), .08), mat("buzz" + col, col=col, rough=.85, noise=.7, nscale=80), B)
def make(name, kit, skin, look, style, hcol, facedir=None, boots="#e8482a", earr=False, fat=0.0, seed=1, lod=1.0, pants=None, long=None, camera=False, vest=None):
    """returns the armature object; faces come from facedir/0001.png ..."""
    LOD[0] = lod; rng = random.Random(seed); col = D.collections.new(name); bpy.context.scene.collection.children.link(col); ad = D.armatures.new(name); arm = D.objects.new(name, ad); col.objects.link(arm); bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
    for b, (par, p) in JO.items():
        e = ad.edit_bones.new(b); e.head = p; e.tail = (p[0], p[1], p[2] + .3); e.roll = 0
        if par: e.parent = ad.edit_bones[par]
    bpy.ops.object.mode_set(mode="OBJECT"); arm["B"] = [x for r in ad.bones["Hips"].matrix_local.to_3x3() for x in r]
    for pb in arm.pose.bones: pb.rotation_mode = "QUATERNION"
    sk = mat("skin" + skin, col=skin, rough=.52, sss=.12, noise=.06, nscale=30); ms = Mesh(); k = kit; f = 1 + fat
    cl = lambda n, img: mat(n, img=img, rough=.86, sheen=.06, bump=.30)
    ms.add(box((2.06, 1.04 * f, 2.04), (0, 0, 3.0), .13, flare=.035, uvm="jersey", waist=.015), cl(k + "_j", k + "_jersey"), ("Hips", "Spine", 2.55, .42)); ms.add(box((.62, .60, .16), (0, 0, 4.03), .07), sk, "Spine")
    trim = mat(k + "_trim", col=look["trim"], rough=.8, noise=.3, nscale=70)
    for i in range(28):                                   # sewn collar
        a = i / 28 * 2 * math.pi; ms.add(box((.12, .10, .10), (math.cos(a) * .42, math.sin(a) * .40, 4.02 - (.07 if math.sin(a) > .3 else 0)), .045, .06), trim, "Spine")
    for s, S in ((1, "R"), (-1, "L")):
        x = 1.52 * s; ms.add(box((.92, .92, 1.98), (x, 0, 2.99), .13), sk, ("Fore" + S, "Arm" + S, 2.98, .24))
        if long: ms.add(box((.99, .99, 1.30), (x, 0, 3.02), .13), mat("long" + long, col=long, rough=.85, noise=.4, nscale=9), ("Fore" + S, "Arm" + S, 2.98, .24))
        ms.add(box((1.05, 1.07, 1.06), (x, 0, 3.51), .15, flare=.05), cl(k + "_sl", k + "_sleeve"), ("Fore" + S, "Arm" + S, 2.94, .16))
        x = .505 * s; ms.add(box((.93, .92, 1.62), (x, 0, 1.18), .11), mat("pants" + pants, col=pants, rough=.85, noise=.4, nscale=9) if pants else sk, ("Shin" + S, "Leg" + S, 1.02, .24))
        ms.add(box((1.02, 1.06, 1.12), (x, 0, 1.56), .12, flare=.05), cl(k + "_sh" + S, f"{k}_shorts{S}"), ("Shin" + S, "Leg" + S, .96, .16))
        ms.add(box((.985, .985, .62), (x, 0, .56), .11), cl(k + "_so", k + "_sock"), "Shin" + S)
        bt, so = mat("boot" + boots, col=boots, rough=.38, coat=.25, spec=.45, noise=.12, nscale=45), mat("sole", col="#f1efe9", rough=.45)
        ms.add(box((1.02, 1.12, .34), (x, .03, .25), .13), bt, "Shin" + S); ms.add(box((1.04, 1.16, .11), (x, .03, .085), .05), so, "Shin" + S); ms.add(box((.40, .05, .16), (x, .585, .26), .02), so, "Shin" + S)
        for i in range(3): ms.add(box((.34, .04, .035), (x, .575 - .02 * i, .35 + i * .055), .015, .06), so, "Shin" + S)
        for a in (-.3, .3):
            for b in (-.36, 0, .40): ms.add(box((.15, .15, .10), (x + a, b, .015), .04, .06), mat("stud", col="#20242c", rough=.4), "Shin" + S)
    ms.build(name + "_body", arm, col); hd = Mesh(); hm = mat("face_" + name, col=skin, rough=.50, sss=.12, noise=.05, nscale=30, seq=facedir + "/0001.png") if facedir else sk
    hd.add(box((1.26, 1.20, 1.20), (0, 0, 4.66), .27, .06, uvm="front"), hm, "Head")
    if earr:
        for s in (-1, 1): hd.add(box((.07, .09, .09), (s * .635, .02, 4.45), .035, .03), mat("gem", col="#ffffff", rough=.08, spec=1.0, coat=1.0), "Head")
    if camera:
        cb, gl = mat("cam", col="#17181c", rough=.45), mat("glass", col="#1c2c4a", rough=.05, coat=1.0)
        hd.add(box((.74, .42, .52), (0, .86, 4.60), .06), cb, "Head"); hd.add(box((.40, .72, .40), (0, 1.36, 4.60), .16), cb, "Head"); hd.add(box((.32, .05, .32), (0, 1.73, 4.60), .02), gl, "Head"); hd.add(box((.26, .30, .16), (0, .86, 4.92), .03), cb, "Head")
    if style: hair(hd, style, hcol, 4.06, rng, skin)
    hd.build(name + "_head", arm, col); return arm
# ------------------------------------------------------------------ pose maths (numpy, also used to keep the boots on the grass)
def R(ax, a): a = math.radians(a); c, s = math.cos(a), math.sin(a); return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])
def rots(p):
    """p: named angles in degrees -> local rotation per bone"""
    g = lambda k: p.get(k, 0.0); o = {"Hips": R("z", g("yaw_h")) @ R("y", g("roll")) @ R("x", -g("lean")), "Spine": R("z", g("twist")) @ R("y", g("side")) @ R("x", -g("bend")), "Head": R("z", g("turn")) @ R("y", g("tilt")) @ R("x", -g("nod"))}
    for S, s in (("R", 1), ("L", -1)):
        o["Arm" + S] = R("y", -s * g("raise" + S)) @ R("x", g("arm" + S)) @ R("z", s * g("atw" + S)); o["Fore" + S] = R("x", g("elb" + S)); o["Leg" + S] = R("y", -s * g("splay" + S)) @ R("x", g("leg" + S)) @ R("z", -s * g("toe" + S)); o["Shin" + S] = R("x", -g("knee" + S))
    return o
FOOT = np.array([(sx * .5 + c, .03 + d, -.04 - 1.02 + .0) for sx in (0,) for c in (-.42, .42) for d in (-.5, .55)])
def fk(o):
    W, P = {}, {}
    for b, (par, h) in JO.items():
        h = np.array(h)
        if par is None: W[b], P[b] = o[b], h
        else: W[b] = W[par] @ o[b]; P[b] = P[par] + W[par] @ (h - np.array(JO[par][1]))
    return W, P
def low(o):
    W, P = fk(o); z = []
    for S in "RL": z.append((P["Shin" + S] + (W["Shin" + S] @ FOOT.T).T)[:, 2].min()); z.append(P["Shin" + S][2] - .50)
    z.append(P["Hips"][2] - .52); z.append(P["Head"][2] - .3); return min(z), W, P
def key(arm, fr, p, xy, yaw, lift=0.0, scale=None):
    """pose at a frame. xy = place on the ground, yaw = heading (0 = +y), lift = height of the lowest boot"""
    o = p if "Hips" in p else rots(p); B = np.array(arm["B"]).reshape(3, 3); z, W, P = low(o)
    for b, r in o.items():
        q = Matrix((B.T @ r @ B).tolist()).to_quaternion(); pb = arm.pose.bones[b]; l = arm.get("q_" + b)
        if l is not None and Quaternion(l).dot(q) < 0: q.negate()
        arm["q_" + b] = list(q); pb.rotation_quaternion = q; pb.keyframe_insert("rotation_quaternion", frame=fr)
    s = arm.scale[0]; arm.location = (xy[0], xy[1], (lift - z) * s); y = math.radians(yaw); l = arm.get("yaw"); y = y if l is None else l + (y - l + math.pi) % (2 * math.pi) - math.pi; arm["yaw"] = y; arm.rotation_euler = (0, 0, y); arm.keyframe_insert("location", frame=fr); arm.keyframe_insert("rotation_euler", frame=fr); return W, P
def linear(ob):
    ac = ob.animation_data and ob.animation_data.action
    if ac:
        for l in ac.layers:
            for st in l.strips:
                for b in st.channelbags:
                    for fc in b.fcurves:
                        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"

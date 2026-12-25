"""blender -b --python test.py -- <shot> <w>x<h> <samples> [frames a,b,c]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, random, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
from body import *; import body; from motion import *; import stadium as st, shots; from cast import CAST
a = sys.argv[sys.argv.index("--") + 1:]; SH, RES, SMP = a[0], tuple(map(int, a[1].split("x"))), int(a[2]); ONLY = [int(x) for x in a[3].split(",")] if len(a) > 3 else None
S = bpy.context.scene; n = shots.SHOTS[SH]["n"]; FPS = 24; S.render.fps = FPS; S.frame_start, S.frame_end = 1, n
who = {w: make(w, CAST[w]["kit"], CAST[w]["skin"], dict(trim=CAST[w]["trim"]), CAST[w]["style"], CAST[w]["hair"], f"{T}/{SH}_{w}", boots=CAST[w]["boots"], earr=CAST[w]["earr"], seed=5) for w in shots.SHOTS[SH]["cast"]}
for nm, w, ex in shots.BG[SH]:
    c = CAST[w]; who[nm] = make(nm, c["kit"], c["skin"], dict(trim=c["trim"]), c["style"], c["hair"], f"{T}/bg_{w}_{ex}", boots=c["boots"], seed=sum(map(ord, nm)), lod=2.0, **{k: c[k] for k in ("pants", "long", "camera") if k in c})
    if w == "kid": who[nm].scale = (.74,) * 3
body.LOD[0] = 1.0
def everyone(nm, fn, step=1):
    for i in range(0, n + step, step): t = i / FPS; p, xy, yaw, lift = fn(t); key(who[nm], i + 1, p, xy, yaw, lift)
def jog(x, y, yaw, v, ph, amp=1.0, lean=22, extra=None):
    a = math.radians(yaw); d = (-math.sin(a), math.cos(a))
    def f(t): p, l = run(t * (1.6 + v * .045) + ph, amp=amp, lean=lean); p.update(extra(t) if extra else {}); return p, (x + d[0] * v * t, y + d[1] * v * t), yaw, l
    return f
def look(x, y, yaw, pose, sway=1.0, ph=0.0):
    def f(t): s = math.sin(t * 2.2 + ph); q = dict(pose); q["side"] = q.get("side", 0) + 1.6 * s * sway; q["bend"] = q.get("bend", 0) + 1.4 * math.sin(t * 3.1 + ph) * sway; q["turn"] = q.get("turn", 0) + 5 * math.sin(t * 1.1 + ph) * sway; return q, (x, y), yaw, 0
    return f
def cheer(x, y, yaw, ph=0.0, h=1.3, f_=2.3, one=False):
    def f(t):
        u = (t * f_ + ph) % 1.0; a = max(0, math.sin(math.pi * min(1, u / .62))); s = math.sin(t * 9 + ph); p = dict(lean=6 * (1 - a), bend=-7 * a + 8 * (1 - a), nod=-12 * a, legR=20 + 22 * a, kneeR=44 - 10 * a, legL=20 + 6 * a, kneeL=44 + 16 * a, armR=158 + 10 * s, elbR=16 + 14 * (1 - a), armL=(158 - 10 * s) if not one else 20, elbL=16 + 14 * (1 - a), raiseR=16, raiseL=16, splayR=7, splayL=7); return p, (x, y), yaw + 8 * s, h * a
    return f
READY = dict(lean=10, bend=10, nod=-10, legR=28, kneeR=44, legL=28, kneeL=44, armR=18, elbR=48, armL=18, elbL=48, raiseR=26, raiseL=26, splayR=12, splayL=12); HEADS = dict(bend=-5, nod=-4, armR=146, elbR=112, armL=146, elbL=112, raiseR=26, raiseL=26, legR=4, legL=-4, kneeR=6, splayR=6, splayL=6); HIPS = dict(bend=6, nod=20, armR=-12, elbR=62, armL=-12, elbL=62, raiseR=40, raiseL=40, atwR=60, atwL=60, splayR=7, splayL=7); IDLE = dict(armR=5, elbR=16, armL=3, elbL=14, raiseR=7, raiseL=7, splayR=5, splayL=5); SHOOT = dict(lean=8, bend=14, nod=-6, legR=92, kneeR=112, legL=4, kneeL=88, armR=74, elbR=98, armL=74, elbL=98, raiseR=-8, raiseL=-8); SIT = dict(lean=-6, bend=30, nod=30, legR=96, kneeR=84, legL=92, kneeL=70, armR=62, elbR=40, armL=58, elbL=46, raiseR=6, raiseL=6, splayR=10, splayL=10); YELL = dict(bend=-6, nod=-10, armR=132, elbR=34, armL=60, elbL=80, raiseR=30, raiseL=20, splayR=9, splayL=9)
def flashes(pts, seed=1, rate=.10):
    r = random.Random(seed); m = st.emis("flash", "#eaf3ff", 60); me = D.meshes.new("fl"); me.from_pydata([(-.22, 0, -.14), (.22, 0, -.14), (.22, 0, .14), (-.22, 0, .14)], [], [(0, 1, 2, 3)]); me.materials.append(m)
    for p in pts:
        o = D.objects.new("fl", me); S.collection.objects.link(o); o.location = p[:3]; o.rotation_euler = (0, 0, p[3])
        for f in range(1, n + 2): on = r.random() < rate; o.scale = (1.0,) * 3 if on else (.001,) * 3; o.keyframe_insert("scale", frame=f)
        [setattr(kp, "interpolation", "CONSTANT") for l in o.animation_data.action.layers for z in l.strips for b in z.channelbags for fc in b.fcurves for kp in fc.keyframe_points]
cd = D.cameras.new("cam"); cam = D.objects.new("cam", cd); S.collection.objects.link(cam); S.camera = cam; cd.clip_end = 2000; cd.clip_start = .05; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36
def shoot(fr, pos, tgt, lens=30, roll=0.0, focus=None, f=4.0):
    cam.location = pos; q = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y"); e = (q @ Quaternion((0, 0, 1), math.radians(roll))); l = cam.get("q"); cam.rotation_mode = "QUATERNION"
    if l is not None and Quaternion(l).dot(e) < 0: e.negate()
    cam["q"] = list(e); cam.rotation_quaternion = e; cd.lens = lens; cam.keyframe_insert("location", frame=fr); cam.keyframe_insert("rotation_quaternion", frame=fr); cd.keyframe_insert("lens", frame=fr)
    if focus: cd.dof.use_dof = True; cd.dof.aperture_fstop = f; cd.dof.focus_distance = focus; cd.dof.keyframe_insert("focus_distance", frame=fr)
hand = lambda t, k=1.0: np.array([math.sin(t * 5.1) + .5 * math.sin(t * 11.3 + 1), math.cos(t * 4.3) + .5 * math.sin(t * 9.7), math.sin(t * 6.2 + 2)]) * .035 * k
L_ = lambda a, b, t: a + (b - a) * t
def head(dx, dy): return math.degrees(math.atan2(-dx, dy))
def roll(b, P, r=.46):
    q = Quaternion(); last = None
    for i, p in enumerate(P):
        p = np.array(p, float)
        if last is not None:
            d = p - last; h = math.hypot(d[0], d[1])
            if h > 1e-5: q = Quaternion(Vector((-d[1], d[0], 0)).normalized(), h / r * .8) @ q
        o = q.copy(); b.location = p; b.rotation_quaternion = o; b.keyframe_insert("location", frame=i + 1); b.keyframe_insert("rotation_quaternion", frame=i + 1); last = p
    linear(b)
crowd = st.stadium(pal=("#f2f0ea", "#e6e4dc", "#3a57a8", "#e2b53c", "#c4161c", "#23282f", "#7a4fb0") if SH == "siu" else ("#a51220", "#c4161c", "#0f6b3a", "#efece4", "#7d1420", "#23282f", "#e6c34a"))
for i, o in enumerate(crowd):                                  # the stands breathe and jump
    for f in range(1, n + 2, 2): t = f / FPS; k = {"siu": .55, "sad": .06}.get(SH, .28); o.location.z = k * abs(math.sin(t * 6.0 + i * 2.1)); o.keyframe_insert("location", index=2, frame=f)
if SH == "run":
    st.lights(key=(-.45, -.8, .95)); C = who["cr26"]; V_ = 16.5; x0 = 8.0; path = lambda t: (x0 + V_ * t, 3.2 * smooth((t - .55) / .45) - 5.2 * smooth((t - 1.15) / .5)); BP = []
    st.grass((x0 + V_ * 1.1, -3), (74, 34), 300000)
    for i in range(n):
        t = i / FPS; ph = t * 2.35 + .1; p, lift = run(ph); x, y = path(t); x1, y1 = path(t + .04); yaw = head(x1 - x, y1 - y); cut = math.sin(math.pi * min(1, max(0, (t - .5) / .55))) - math.sin(math.pi * min(1, max(0, (t - 1.1) / .55))); p["roll"] += -9 * cut; p["turn"] += 8 * cut; p["raiseR"] += 12 * abs(cut); p["raiseL"] += 12 * abs(cut); key(C, i + 1, p, (x, y), yaw, lift)
        k = (t * 2.35 * 2 + .25) % 1.0; bx, by = path(t + .115 + .055 * (1 - (1 - k) ** 2)); BP.append((bx + .5, by + .25 * math.sin(t * 9) - .35, .46 + .10 * abs(math.sin(math.pi * k))))
        # 24 comes across and slides past; 19 chases
        q = who["e24"]; s = smooth((t - .42) / .28); up = smooth((t - 1.35) / .5); X = x0 + 25.6 - 13.5 * min(t, .62) - 6.2 * (1 - math.exp(-2.6 * max(0, t - .62))); Y = -2.2 + 1.5 * min(t, .8); ru, li = run(t * 2.3 + .4); sl = dict(lean=-58, bend=26, nod=30, twist=14, legR=74, kneeR=8, splayR=6, legL=42, kneeL=96, armR=-58, elbR=26, raiseR=34, armL=30, elbL=58, raiseL=58, turn=20, roll=-10); sl["turn"] = 20 + 46 * smooth((t - .85) / .35); key(q, i + 1, blend(ru, sl, s), (X, Y), 90 - 8, li * (1 - s))
        q = who["e19"]; ru, li = run(t * 2.4 + .62, lean=30); X = x0 - 6.4 + (V_ + 1.2 * math.cos(t * 1.5)) * t; ru["armL"] = L_(ru["armL"], 72, smooth((t - .9) / .3) * (1 - smooth((t - 1.6) / .3))); ru["raiseL"] = 26; key(q, i + 1, ru, (X, 4.6 - 1.2 * t), head(1, -.06), li)
        # low camera running beside him, drifting from the front to the side, whip at the end
        e = smooth(t / 1.9); w = smooth((t - 1.92) / .24) ** 1.5; off = np.array([L_(10.5, 3.5, e), L_(-7.2, -11.2, e), L_(1.15, 1.9, e)]); pos = np.array([x, y * .5, 0]) + off + hand(t, 1.6); tg = np.array([x + L_(.6, 1.6, e), y * .8, 2.55]); d = tg - pos; an = -math.radians(105) * w; d = np.array([d[0] * math.cos(an) - d[1] * math.sin(an), d[0] * math.sin(an) + d[1] * math.cos(an), d[2] + 1.5 * w]); shoot(i + 1, pos, pos + d, L_(24, 27, e), roll=-3.5 * math.sin(t * 2.2) - 5 * w)
    roll(st.ball(), BP)
    everyone("p8", jog(26, 14.5, -90, 15.2, .3, extra=lambda t: dict(armL=150 + 14 * math.sin(t * 8), elbL=20, raiseL=18))); everyone("p17", jog(12, 27, -88, 16.0, .7)); everyone("e16", jog(47, 9.0, -86, 11.0, .1, extra=lambda t: dict(turn=62))); everyone("e22", jog(58, -1.5, -92, 9.5, .55, extra=lambda t: dict(turn=-50))); everyone("e8", jog(-4, 12.5, -91, 17.0, .9)); everyone("p25", jog(30, 46, -90, 15.0, .2)); everyone("ref", jog(8, 21, -90, 14.0, .45, lean=14))
    everyone("p3", look(66, 34, 90, READY)); everyone("co", cheer(38, 101.5, 180, .2, 1.0, 2.0)); everyone("st1", look(27, 105.5, 180, IDLE)); everyone("st2", look(52, 106, 180, SHOOT)); everyone("k1", cheer(46, 105, 180, .6, .9)); who["st1"].scale = who["st2"].scale = (1.0,) * 3
if SH == "kick":
    st.lights(key=(.35, -.8, .95)); C = who["cr26"]; name = "11_01"; hit = 101 / 30.; tm = lambda t: hit + (t - .92) * 1.12; m = rec(name); Z = np.diag([-1., -1., 1.]); J = m["J"]; v = Z @ (m["P"][103, J["RightFoot"]] - m["P"][98, J["RightFoot"]]); th = -math.degrees(math.atan2(v[1], v[0])); Rz = R("z", th); X0 = 112.0; o, p, leg = recorded(name, hit); ft = Rz @ ((Z @ m["P"][101, J["RightFoot"]]) * 2.0 / leg * 1.12); BP = []; B0 = np.array([X0, 0.0]); base = B0 - ft[:2] - np.array([.55, -.12]); st.grass((X0 + 4, 0), (60, 34), 300000)
    for i in range(n):
        t = i / FPS; o, p, _ = recorded(name, tm(t)); p = Rz @ p; run_in = max(0, .55 - t) * 6.0; dirn = Rz @ np.array([0, 1, 0]); key(C, i + 1, o, (p[0] + base[0] - run_in, p[1] + base[1]), th, .05); C.location.z += 0
        k = max(0, t - .93); fx = min(1, k / .52); b = np.array([X0 + 42.2 * fx, 8.6 * fx ** 1.25, .46 + 13.5 * fx * (1 - fx * .56)]); 
        if k > .52: u = k - .52; b = np.array([X0 + 42.2 + 1.2 * math.exp(-9 * u) * math.sin(9 * u), 8.6, max(.46, 6.4 - 13 * u * u)])
        BP.append(b)
        g = smooth((t - .86) / .62); w0 = 1 - smooth(t / .22); pos = np.array([X0 - 12.5 + 5.5 * smooth(t / 1.2) + 22 * g, -5.2 + 2.4 * smooth(t / 1.2) + 6.0 * g, 1.2 + .5 * t + 1.6 * g + 1.0 * math.sin(math.pi * min(1, g * 1.15)) ** 2 * (g < .87)]) + hand(t, 1.4 + 5 * math.exp(-8 * max(0, t - .93)) * (t > .93)); tg = np.array([X0 - 1.2, .0, 2.4]) * (1 - g) + np.array([b[0], b[1], b[2] * .9 + .5]) * g; d = tg - pos; an = math.radians(95) * w0 ** 1.4; d = np.array([d[0] * math.cos(an) - d[1] * math.sin(an), d[0] * math.sin(an) + d[1] * math.cos(an), d[2] + 1.2 * w0]); shoot(i + 1, pos, pos + d, L_(25, 30, g), roll=4 * w0 + 2.5 * math.sin(t * 2))
    roll(st.ball(), BP)
    def keeper(t):
        k = smooth((t - 1.02) / .34); d = smooth((t - 1.62) / .30); p = blend(READY, dict(lean=4, bend=-12, nod=-8, roll=74, side=10, legR=-6, kneeR=18, legL=36, kneeL=66, armR=168, elbR=6, armL=160, elbL=14, raiseR=10, raiseL=-6, splayL=20, turn=-16), k); hop = .35 * abs(math.sin(t * 7)) * (1 - k); return p, (146.8, .6 * math.sin(t * 3) * (1 - k) + 6.4 * smooth((t - 1.04) / .50)), 90, hop + 3.6 * math.sin(math.pi * min(1, max(0, (t - 1.04) / .62))) * (1 - d)
    everyone("gk", keeper)
    def block(t): k = smooth((t - .42) / .30); ru, l = run(t * 2.3); sl = dict(lean=-50, bend=26, nod=26, twist=-12, legL=78, kneeL=8, splayL=8, legR=40, kneeR=96, armL=-52, elbL=28, raiseL=36, armR=40, elbR=60, raiseR=60); return blend(ru, sl, k), (X0 + 16.5 - 9.5 * (1 - math.exp(-2.0 * t)), -3.2 - .9 * t), 90 - 14, l * (1 - k)
    everyone("e16", block); everyone("e24", jog(X0 + 13, 11.5, -84, 10.5, .3, extra=lambda t: dict(turn=40))); everyone("e22", jog(X0 + 22, -8.0, -58, 7.0, .7)); everyone("p8", lambda t: look(X0 + 12, -10.5, -74, READY)(t) if t < 1.45 else cheer(X0 + 12, -10.5, -74, 0, 1.4)(t)); everyone("p17", jog(X0 + 6, 17, -86, 13, .5)); everyone("ref", jog(X0 + 2, -19, -76, 8, .2, lean=12))
    for i in range(7): everyone(f"ph{i}", look(159.4 + (i % 2) * .9, (-25, -18.5, -14.4, 14.2, 18.2, 22.8, 28.5)[i], 90 + (i - 3) * 3, SHOOT, .5, i))
    everyone("k1", lambda t: look(158.5, -21.8, 90, IDLE)(t) if t < 1.5 else cheer(158.5, -21.8, 90, 0, 1.0)(t)); everyone("st1", look(161.5, 33, 90, IDLE)); flashes([(158.4, y, 4.35 - 1.05, math.pi / 2) for y in (-25, -18.5, -14.4, 14.2, 18.2, 22.8, 28.5)], 4, .16)
if SH == "siu":
    st.lights(key=(-.5, .85, .95), k=3.9); C = who["rm13"]; st.grass((0, 60), (64, 44), 300000); J0, L0 = .86, 1.42; land = np.array([0, 66.0]); st.confetti(200, (-26, 26, 42, 96, 3, 34), 1, n + 2)
    crouch = dict(lean=30, bend=16, nod=-8, legR=66, kneeR=96, legL=54, kneeL=88, armR=-62, elbR=28, armL=-62, elbL=28, raiseR=18, raiseL=18); air = dict(lean=-6, bend=-10, nod=-10, legR=34, kneeR=62, legL=18, kneeL=74, armR=150, elbR=26, armL=150, elbL=26, raiseR=16, raiseL=16, splayR=8, splayL=8)
    hang = dict(lean=2, bend=4, nod=0, legR=10, kneeR=20, legL=6, kneeL=24, armR=120, elbR=30, armL=120, elbL=30, raiseR=34, raiseL=34, splayR=18, splayL=18); hitp = dict(lean=20, bend=16, nod=8, legR=44, kneeR=62, legL=44, kneeL=62, armR=-46, elbR=10, armL=-46, elbL=10, raiseR=34, raiseL=34, splayR=25, splayL=25)
    proud = dict(lean=-4, bend=-13, nod=-3, legR=4, kneeR=5, legL=4, kneeL=5, armR=-26, elbR=7, armL=-26, elbL=7, raiseR=37, raiseL=37, splayR=23, splayL=23)
    keys = [(J0 - .15, crouch), (J0, crouch), (J0 + .17, air), (L0 - .10, hang), (L0 + .05, hitp), (L0 + .24, proud), (3.2, proud)]
    for i in range(n):
        t = i / FPS; ru, li = run(t * 2.35 + .2, lean=20, nod=-14); y = land[1] - 3.0 - 14.5 * max(0, J0 - t) ** 1.0; k = smooth((t - (J0 - .17)) / .15); p = blend(ru, track(keys, t), k); u = min(1, max(0, (t - J0) / (L0 - J0))); y = L_(y, land[1], u) if t > J0 else y; h = 4 * 3.5 * u * (1 - u); yaw = 180 * smooth(u * 1.06) ; w = wob(t, L0 + .1, 1.0); p["bend"] += 7 * w; p["raiseR"] += 11 * w; p["raiseL"] += 11 * w; p["nod"] += 6 * w; tr = .5 * math.sin(t * 52) * (t > L0 + .1) * math.exp(-1.2 * max(0, t - L0)); p["nod"] += 1.6 * tr; p["turn"] = p.get("turn", 0) * (1 - k) + 1.2 * tr; key(C, i + 1, p, (0.0, y), yaw, li * (1 - k) + h)
        e = smooth(t / 1.4); g = smooth((t - L0 - .02) / .95); sh = math.exp(-7 * max(0, t - L0)) * (t > L0); pos = np.array([L_(4.8, -2.4, e) + 2.0 * g, land[1] - L_(17.5, 12.6, e) + 1.6 * g, L_(1.5, 1.1, e) + 2.3 * g]) + hand(t, 1.2 + 10 * sh); tg = np.array([0, y, 2.9 + h * .75 + .55 * g]); shoot(i + 1, pos, tg, L_(26, 25, e) + 1.0 * g, roll=4 * math.sin(t * 1.7) + 5 * sh * math.sin(t * 60), focus=float(np.linalg.norm(tg - pos)), f=5.0)
    def mate(x0, y0, x1, y1, a, b, ph):               # sprint in, then jump on the spot next to him
        yw = head(x1 - x0, y1 - y0)
        def f(t):
            u = min(1, max(0, (t - a) / (b - a))); k = smooth((t - b + .12) / .22); r_, l = run(t * 2.4 + ph, lean=20); c, _, y2, h = cheer(x1, y1, 0, ph, 1.5)(t); fy = head(-x1, 60 - y1); dy = (fy - yw + 180) % 360 - 180; return blend(r_, c, k), (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u), yw + dy * k, l * (1 - k) + h * k
        return f
    everyone("m12", mate(-24, 82, -4.3, 70.4, .1, 1.75, .1)); everyone("m19", mate(-22, 72, -5.6, 67.6, .5, 1.95, .5)); everyone("m11", mate(26, 84, 4.2, 71.4, .1, 1.8, .3)); everyone("m9", mate(23, 70, 5.4, 68.0, .5, 2.0, .8)); everyone("m4", mate(10, 98, .9, 76.5, .3, 2.0, .6))
    xs = (-24, -17.5, -12.6, -7.2, 4.6, 10.8, 16.4, 23.6)
    for i, x in enumerate(xs): everyone(f"ph{i}", look(x, 103.5 + (i % 2) * .8, 180 + x * .5, SHOOT, .5, i))
    everyone("k1", cheer(-2.0, 102.5, 180, .3, 1.2)); everyone("k2", cheer(19.8, 102.8, 180, .7, 1.3)); everyone("st1", look(-29.5, 105, 180, IDLE)); flashes([(x, 101.9, 3.3, 0) for x in xs], 7, .22)
if SH == "sad":
    ls = st.lights(key=(-.62, -.62, .62), k=2.7, rim=2.6, amb=.50); C = who["cr22"]; st.grass((0, -6), (40, 60), 300000)
    for i in range(n):
        t = i / FPS; ph = t * .92; k = .25 + .75 * smooth(t / 1.6); p, _ = walk(ph, sad=k); y = 8 - 4.1 * t; lift = smooth((t - 1.9) / .7); p["nod"] -= 13 * lift; p["turn"] += 6 * smooth((t - .4) / .8) - 6 * lift; key(C, i + 1, p, (0, y), 180, 0)
        e = smooth(t / 3.1); pos = np.array([L_(3.4, .75, e), y - L_(12.5, 3.55, e), L_(1.5, 3.75, e)]) + hand(t, .9); hz = C.location.z + 4.45; tg = np.array([L_(0, .0, e), y - .25 * e, L_(2.7, hz + .05, e)]); shoot(i + 1, pos, tg, L_(28, 34, e), roll=1.8 * math.sin(t), focus=float(np.linalg.norm(tg - pos)) - .5, f=2.6)
    for nm, x, y, ph, h in (("a2", -9.6, 23, .1, 1.5), ("a7", -6.6, 26, .5, 1.4), ("a4", -13.0, 27, .8, 1.2), ("a8", 10.2, 27, .3, 1.5), ("a19", 13.6, 24.5, .7, 1.4), ("co", -10.0, 30, .4, 1.0)): everyone(nm, cheer(x, y, 180 + (30 if x < -9.8 else -25) if x < 0 else 180 + (25 if x > 12 else -20), ph, h, 2.0))
    everyone("q8", look(-5.6, 13.0, 205, SIT, .6)); everyone("q3", look(6.0, 15.5, 195, HEADS, .8, 1)); everyone("ref", look(3.4, 40, 170, IDLE)); everyone("ph0", look(17.5, 19, 128, SHOOT, .5)); everyone("st1", look(-17.5, 22, 200, IDLE, .5)); st.confetti(120, (-30, 30, 20, 60, 3, 30), 1, n + 2, cols=("#c4161f", "#0f6b3a", "#f4f1e6")); flashes([(16.6, 18.2, 3.3, math.radians(-50))], 3, .14)
[linear(o) for o in (cam, cd)]; [linear(o) for o in who.values()]
S.render.engine = "BLENDER_EEVEE"; S.render.resolution_x, S.render.resolution_y = RES; e = S.eevee; e.taa_render_samples = SMP; e.use_shadows = True; e.use_raytracing = RES[0] > 700; e.use_fast_gi = True; e.shadow_ray_count = 1; e.shadow_step_count = 6
S.render.use_motion_blur = True; S.render.motion_blur_shutter = .5; e.motion_blur_steps = 1; e.motion_blur_max = 64; S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - High Contrast"; S.view_settings.exposure = .35
g = D.node_groups.new("comp", "CompositorNodeTree"); g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); N, L = g.nodes, g.links.new; rl = N.new("CompositorNodeRLayers"); b = N.new("CompositorNodeGlare"); b.inputs["Type"].default_value = "Bloom"; b.inputs["Threshold"].default_value = 1.4; b.inputs["Strength"].default_value = .22; b.inputs["Size"].default_value = .45; o = N.new("NodeGroupOutput"); L(rl.outputs["Image"], b.inputs["Image"]); L(b.outputs["Image"], o.inputs[0]); S.compositing_node_group = g
S.render.image_settings.file_format = "PNG"; S.render.image_settings.compression = 20; out = f"{H}/out/{os.environ.get('OUTSET') or ('st' if ONLY else 'fr')}_{SH}_{RES[0]}"; os.makedirs(out, exist_ok=True)
for f in (ONLY or range(1, n + 1)): S.frame_set(f); [(setattr(im, "filepath", f"{im['face']}/{f:04d}.png"), im.reload()) for im in D.images if im.get("face")]; S.render.filepath = f"{out}/{f:04d}.png"; bpy.ops.render.render(write_still=True)
print("DONE", SH)

"""Movement: run, walk, recorded kick, celebration. Same joints as the reference (neck, shoulders, elbows, waist, hips, knees)."""
import math, numpy as np, sys, os
from body import rots, R, fk, JO
def per(xs, ys):                                       # smooth loop through key values
    xs = np.array(xs, float); ys = np.array(ys, float); X = np.concatenate([xs - 1, xs, xs + 1]); Y = np.tile(ys, 3); m = np.gradient(Y, X)
    def f(p):
        p %= 1.0; i = np.searchsorted(X, p, "right") - 1; h = X[i+1] - X[i]; t = (p - X[i]) / h; return (2*t**3-3*t**2+1)*Y[i] + (t**3-2*t**2+t)*h*m[i] + (-2*t**3+3*t**2)*Y[i+1] + (t**3-t**2)*h*m[i+1]
    return f
RT = [0, .14, .34, .48, .64, .80, .92]; RL, RK = per(RT, [44, 14, -40, -24, 34, 78, 62]), per(RT, [26, 46, 14, 82, 116, 84, 34])
WT = [0, .15, .32, .50, .62, .78, .92]; WL, WK = per(WT, [26, 14, -4, -24, -14, 18, 28]), per(WT, [6, 16, 6, 14, 46, 38, 6])
def run(ph, amp=1.0, lean=27, nod=-20):
    s = math.sin(2 * math.pi * (ph + .06)); c2 = math.cos(4 * math.pi * (ph - .06)); q = ph + .5
    return dict(lean=lean + 2.5 * c2, bend=8 + 3 * c2, nod=nod - 3 * c2, twist=-13 * s * amp, yaw_h=8 * s * amp, roll=5 * s, side=-4 * s, turn=5 * s, tilt=-3 * s, legR=RL(ph) * amp, kneeR=RK(ph) * amp, legL=RL(q) * amp, kneeL=RK(q) * amp,
                armR=-6 - 54 * s * amp, armL=-6 + 54 * s * amp, elbR=88 - 18 * s, elbL=88 + 18 * s, raiseR=14 + 6 * s, raiseL=14 - 6 * s, atwR=14, atwL=14), .30 * max(0, math.sin(4 * math.pi * (ph - .30))) ** 1.2
def walk(ph, sad=0.0, amp=1.0):
    s = math.sin(2 * math.pi * (ph + .10)); q = ph + .5; c2 = math.cos(4 * math.pi * ph); k = 1 - .35 * sad
    return dict(lean=3 + 5 * sad, bend=2 + 11 * sad + 1.5 * c2, nod=2 + 24 * sad - 2 * c2, twist=-8 * s * k, yaw_h=5 * s, roll=3.2 * s, side=-4.2 * s, turn=3 * s, tilt=-2.5 * s, legR=WL(ph) * amp, kneeR=WK(ph) * amp, legL=WL(q) * amp, kneeL=WK(q) * amp, armR=4 - 25 * s * k, armL=4 + 25 * s * k, elbR=20 - 10 * s, elbL=20 + 10 * s, raiseR=8, raiseL=8), 0.0
def blend(a, b, t): return {k: a.get(k, 0) * (1 - t) + b.get(k, 0) * t for k in set(a) | set(b)}
def smooth(t): t = min(1, max(0, t)); return t * t * (3 - 2 * t)
def track(keys, t):
    """keys = [(time, value or dict)], monotone smooth curve"""
    ts = [k[0] for k in keys]; names = sorted({n for k in keys for n in k[1]}); o = {}
    for n in names:
        y = np.array([k[1].get(n, 0) for k in keys], float); x = np.array(ts, float); h = np.diff(x); d = np.diff(y) / h; m = np.zeros(len(x)); m[1:-1] = np.where(d[:-1] * d[1:] > 0, 2 * d[:-1] * d[1:] / (d[:-1] + d[1:] + 1e-12), 0)
        if t <= x[0]: o[n] = y[0]; continue
        if t >= x[-1]: o[n] = y[-1]; continue
        i = np.searchsorted(x, t, "right") - 1; u = (t - x[i]) / h[i]; o[n] = (2*u**3-3*u**2+1)*y[i] + (u**3-2*u**2+u)*h[i]*m[i] + (-2*u**3+3*u**2)*y[i+1] + (u**3-u**2)*h[i]*m[i+1]
    return o
def wob(t, t0, amp, f=3.2, z=5.5): return 0 if t < t0 else amp * math.exp(-z * (t - t0)) * math.sin(2 * math.pi * f * (t - t0))
_c = {}
def rec(name):
    if name not in _c:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "real")); import mocap; mocap.HERE = os.path.dirname(os.path.abspath(__file__)); _c[name] = mocap.load(name)
    return _c[name]
def recorded(name, t, gain=1.12):
    """one moment of a recorded motion on our joints: returns (rotations, place, hip height)"""
    m = rec(name); f = min(max(t * m["fps"], 0), len(m["G"]) - 1.001); i = int(f); u = f - i; J = m["J"]; Z = np.diag([-1., -1., 1.])
    def G(n):
        a = m["G"][i, J[n]] * (1 - u) + m["G"][i + 1, J[n]] * u; U, _, Vt = np.linalg.svd(a); return Z @ U @ Vt @ Z.T
    fixR, fixL = R("y", -90), R("y", 90); W = {"Hips": G("Hips"), "Spine": G("Spine1"), "Head": G("Head")}
    for S, s in (("R", "Right"), ("L", "Left")): fx = fixR if S == "R" else fixL; W["Arm" + S] = G(s + "Arm") @ fx.T; W["Fore" + S] = G(s + "ForeArm") @ fx.T; W["Leg" + S] = G(s + "UpLeg"); W["Shin" + S] = G(s + "Leg")
    o = {b: (W[b] if par is None else W[par].T @ W[b]) for b, (par, _) in JO.items()}; p = m["P"][i, 0] * (1 - u) + m["P"][i + 1, 0] * u; return o, (Z @ p) * 2.0 / m["leg"] * gain, m["leg"]

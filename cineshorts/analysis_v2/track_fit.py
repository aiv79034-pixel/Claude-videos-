"""Dense camera track through registered anchors: measured per-frame similarity motion (camtrack.py) is chained
forward from each anchor and backward from the next one, and the two are blended over time, so the track passes
exactly through every anchor while keeping the reference's motion profile between them. Flat-map camera (tilt 0).
usage: python3 track_fit.py cam.json anchors.json cuts.json out.json"""
import sys, json, math, numpy as np
from scipy.optimize import least_squares
D2R = math.pi / 180; RK = 6371.0; W, H = 480, 854; f = (H / 2) / math.tan(13 * D2R)
merc = lambda la: math.log(math.tan(math.pi / 4 + la * D2R / 2))
def norm(v): return v / np.linalg.norm(v)
def basis(st):
    lo0, la0, span, roll = st
    T = np.array([lo0 * D2R, merc(la0), 0.]); P = T + np.array([0, 0, 1.]) * (span / RK) * f / W / math.cos(la0 * D2R)
    fv = norm(T - P); N = np.array([0, 1., 0]); r = norm(np.cross(fv, N)); u = np.cross(r, fv); rl = roll * D2R
    return P, fv, r * math.cos(rl) + u * math.sin(rl), u * math.cos(rl) - r * math.sin(rl)
def proj(st, lo, la):
    P, fv, r, u = basis(st); v = np.array([lo * D2R, merc(la), 0.]) - P; z = v @ fv
    return np.array([W / 2 + f * (v @ r) / z, H / 2 - f * (v @ u) / z])
def unproj(st, px):
    g = least_squares(lambda x: proj(st, x[0], x[1]) - px, [st[0], st[1]]).x; return g
cam, anchors, cuts, out = [json.load(open(a)) for a in sys.argv[1:4]] + [sys.argv[4]]
times = [r['t'] for r in cam]
def M_of(r):
    if 's' not in r or r.get('inl', 0) < 60: return np.eye(3)
    a = math.radians(r['rot']); return np.array([[r['s'] * math.cos(a), -r['s'] * math.sin(a), r['tx']], [r['s'] * math.sin(a), r['s'] * math.cos(a), r['ty']], [0, 0, 1]])
C = np.array([W / 2, H / 2, 1.0])
def chain(anchor, t):
    """state at time t chained from an anchor (forward or backward) within one segment"""
    ta = anchor['t']; T = np.eye(3)
    if t >= ta:
        for r in cam:
            if ta < r['t'] <= t: T = M_of(r) @ T
    else:
        for r in cam:
            if t < r['t'] <= ta: T = M_of(r) @ T
        T = np.linalg.inv(T)
    sc = math.hypot(T[0, 0], T[1, 0]); rot = math.degrees(math.atan2(T[1, 0], T[0, 0]))
    c = np.linalg.inv(T) @ C; st = [anchor['lon'], anchor['lat'], anchor['span'], anchor['roll']]
    lo, la = unproj(st, c[:2]); return [lo, la, anchor['span'] / sc, anchor['roll'] + rot]
seg_of = lambda t: sum(1 for c in cuts if t >= c)
track = []
for r in cam[::1]:
    t = r['t']; seg = seg_of(t)
    A = sorted([a for a in anchors if seg_of(a['t']) == seg], key=lambda a: a['t'])
    prev = [a for a in A if a['t'] <= t]; nxt = [a for a in A if a['t'] > t]
    if prev and nxt:
        a, b = prev[-1], nxt[0]; w = (t - a['t']) / (b['t'] - a['t']); w = w * w * (3 - 2 * w)
        sa, sb = chain(a, t), chain(b, t)
        st = [sa[0] * (1 - w) + sb[0] * w, sa[1] * (1 - w) + sb[1] * w, math.exp(math.log(sa[2]) * (1 - w) + math.log(sb[2]) * w), sa[3] * (1 - w) + sb[3] * w]
    else:
        st = chain(prev[-1] if prev else nxt[0], t)
    track.append({'t': round(t, 3), 'lon': round(st[0], 4), 'lat': round(st[1], 4), 'span': round(st[2], 1), 'roll': round(st[3], 2)})
json.dump(track, open(out, 'w'))
for k in track[::30]: print(k)

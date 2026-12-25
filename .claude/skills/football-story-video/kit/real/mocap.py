"""Real recorded human motion (CMU) as rest-axis rotations. load(name) -> dict(fps, names, G[t][joint] 3x3 in our axes, hip[t] metres, z up, facing -Y at rest)"""
import numpy as np, os
HERE = os.path.dirname(os.path.abspath(__file__)); _c = {}
CV = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
def rot(ax, a):
    c, s = np.cos(a), np.sin(a); z, o = np.zeros_like(a), np.ones_like(a)
    m = {"X": [[o, z, z], [z, c, -s], [z, s, c]], "Y": [[c, z, s], [z, o, z], [-s, z, c]], "Z": [[c, -s, z], [s, c, z], [z, z, o]]}[ax]; return np.moveaxis(np.array(m), -1, 0)
def load(name, fps=30):
    if name in _c: return _c[name]
    T = open(f"{HERE}/assets/mocap/{name}.bvh").read().split("MOTION"); J, par, off, ch, st = [], [], [], [], []
    for ln in T[0].splitlines():
        w = ln.split()
        if not w: continue
        if w[0] in ("ROOT", "JOINT"): J.append(w[1]); par.append(st[-1] if st else -1); cur = len(J) - 1; ch.append([]); off.append(None); end = 0
        elif w[0] == "End": end = 1
        elif w[0] == "{": st.append(-9 if end else cur)
        elif w[0] == "}": st.pop(); end = 0
        elif w[0] == "OFFSET" and not end: off[cur] = [float(x) for x in w[1:4]]
        elif w[0] == "CHANNELS": ch[cur] = w[2:]
    L = T[1].strip().splitlines(); dt = float(L[1].split(":")[1]); M = np.array([l.split() for l in L[2:]], float); step = max(1, round(1 / fps / dt)); M = np.vstack([M[:1], M[1::step]]); G = np.zeros((len(M), len(J), 3, 3)); P = np.zeros((len(M), len(J), 3)); k = 0
    for j, c in enumerate(ch):
        R_ = np.tile(np.eye(3), (len(M), 1, 1)); t = np.tile(np.array(off[j], float), (len(M), 1))
        for q in c:
            v = M[:, k]; k += 1
            if q.endswith("position"): t[:, "XYZ".index(q[0])] = v
            else: R_ = R_ @ rot(q[0], np.radians(v))
        if par[j] < 0: G[:, j] = R_; P[:, j] = t
        else: G[:, j] = G[:, par[j]] @ R_; P[:, j] = P[:, par[j]] + np.einsum("tij,tj->ti", G[:, par[j]], t)
    D_ = G @ np.swapaxes(G[:1], -1, -2); D_ = CV @ D_ @ CV.T; P = P @ CV.T * .056444; hp = P[:, 0]
    i = {n: q for q, n in enumerate(J)}; r = dict(fps=1 / dt / step, J=i, G=D_[1:], P=P[1:], rest=P[0], leg=abs(P[0, i["LeftUpLeg"], 2] - P[0, i["LeftFoot"], 2])); _c[name] = r; return r
if __name__ == "__main__":
    import glob
    for f in sorted(glob.glob(HERE + "/assets/mocap/*.bvh")):
        n = os.path.basename(f)[:-4]; m = load(n); h = m["P"][:, 0]; q = lambda a: np.round(a[::max(1, len(a) // 14)], 2).tolist(); lh, rh = m["P"][:, m["J"]["LeftHand"], 2] - m["P"][:, m["J"]["Head"], 2], m["P"][:, m["J"]["RightHand"], 2] - m["P"][:, m["J"]["Head"], 2]
        print(n, f"{len(h)/m['fps']:.1f}s fps{m['fps']:.0f} leg{m['leg']:.2f} hipz", q(h[:, 2]), "go", round(float(np.linalg.norm(h[-1, :2] - h[0, :2])), 1), "Rhand-head", q(rh) if n[:2] in ("13", "14") else "")

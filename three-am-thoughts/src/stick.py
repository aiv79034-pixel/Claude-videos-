"""Stickman rig: hand-drawn wobbly line style, 2-bone IK for arms and legs, pose library, smooth pose blending.

A pose is a dict of targets relative to the shoulder point S (panel units, +y down) plus head tilt / body lean.
Characters differ only by head accessories and face style (ZEEK: beanie + sleepy lids, MO: spiky hair + glasses).
"""
import math, numpy as np
from toon import Pen, bez, chain, ellipse, mouth, INK

R_HEAD = 92            # head radius (panel units, panel = 1080 x 640)
L_UP, L_LO = 92, 88    # upper arm / forearm
T_LEN = 230            # neck -> hip
LEG_UP, LEG_LO = 120, 115
W_LINE = 6.0

POSES = {
    "idle":     dict(lh=(-62, 205), rh=(62, 205), tilt=0.0, lean=0.0),
    "chin":     dict(rh=("chin", 28, 6), lh=(48, 132), tilt=-0.06, lean=0.02),    # hand on chin, other arm under elbow
    "crossed":  dict(lh=(30, 84), rh=(-30, 96), fixed=dict(l_el=(-68, 62), l_ha=(52, 96), r_el=(70, 70), r_ha=(-50, 84)), tilt=0.0, lean=-0.02),
    "shrug":    dict(lh=(-150, 20), rh=(150, 20), tilt=0.08, lean=0.0, palms=True),
    "point":    dict(rh=(175, -95), rb=-1.0, lh=(-55, 205), tilt=-0.05, lean=0.03),
    "head":     dict(lh=("head", -0.9, -0.35), rh=("head", 0.9, -0.35), lb=-1.0, rb=1.0, tilt=0.0, lean=0.0),
    "facepalm": dict(rh=("head", 0.1, 0.15), lh=(-55, 200), tilt=0.12, lean=0.04, hand_front=True),
    "phone":    dict(rh=("head", 1.0, 0.1), rb=1.0, lh=(-55, 200), tilt=-0.1, lean=0.0, prop="phone"),
    "guilty":   dict(lh=(20, 175), rh=(-20, 178), tilt=0.22, lean=0.04),          # hands together, head down
    "wave":     dict(rh=(165, -60), rb=-1.0, lh=(-55, 205), tilt=0.05, lean=0.0),
}


def ik2(s, t, a, b, bend=1.0):
    """Two-bone IK: shoulder s, target t, bone lengths a, b. bend = +1/-1 picks elbow side. Returns elbow, hand."""
    s, t = np.float64(s), np.float64(t); d = t - s; L = np.linalg.norm(d)
    L = min(max(L, abs(a - b) + 1e-3), a + b - 1e-3)
    u = d / (np.linalg.norm(d) + 1e-9); hand = s + u * L
    x = (a * a - b * b + L * L) / (2 * L); h = math.sqrt(max(0.0, a * a - x * x))
    n = np.array([-u[1], u[0]]) * bend
    return s + u * x + n * h, hand


class Stickman:
    def __init__(self, kind):
        self.kind = kind  # "zeek" | "mo"

    def joints(self, x, y, pose, t=0.0):
        """x: hip x; y: hip y (panel units). Returns dict of joint positions."""
        lean, tilt = pose.get("lean", 0.0), pose.get("tilt", 0.0)
        breathe = 2.5 * math.sin(t * 2.2)
        hip = np.array([x, y]); up = np.array([math.sin(lean), -math.cos(lean)])
        neck = hip + up * (T_LEN + breathe)
        head = neck + np.array([math.sin(lean + tilt * 0.5), -math.cos(lean + tilt * 0.5)]) * (R_HEAD * 0.98)
        sh = neck + (hip - neck) * 0.14
        J = dict(hip=hip, neck=neck, head=head, sh=sh, tilt=tilt)

        def target(v):
            if isinstance(v[0], str):
                if v[0] == "chin": return head + np.array([v[1], R_HEAD * 0.92 + v[2]])
                if v[0] == "head": return head + np.array([v[1] * R_HEAD, v[2] * R_HEAD])
            return sh + np.array(v)
        for side, key, bend in (("l", "lh", 1.0), ("r", "rh", -1.0)):
            tgt = target(pose[key])
            b = pose.get(side + "b", bend)  # explicit elbow side per pose, else elbows point outward-down
            if pose.get("palms"): b = -bend
            if key == "rh" and isinstance(pose[key][0], str) and pose[key][0] == "chin": b = 1.0
            J[side + "_el"], J[side + "_ha"] = ik2(sh, tgt, L_UP, L_LO, b)
        for k, v in pose.get("fixed", {}).items():  # hand-placed joints for poses IK can't express (crossed arms)
            J[k] = sh + np.array(v, np.float64)
        for side, dx, bend in (("l", -48, -1.0), ("r", 48, 1.0)):
            J[side + "_kn"], J[side + "_ft"] = ik2(hip, hip + [dx, LEG_UP + LEG_LO - 6], LEG_UP, LEG_LO, bend * 0.4)
        return J

    def draw(self, pen, J, face):
        ln = lambda pts, w=W_LINE: pen.ink(np.array(pts, np.float64), width=w, wobble=0.8)
        for s in ("l", "r"):  # legs (run out of the bottom of the panel)
            ln([J["hip"], J[s + "_kn"], J[s + "_ft"]])
        ln([J["neck"], J["hip"]])
        self.head(pen, J, face)           # arms are drawn after the head so gestures near the face stay visible
        for s in ("l", "r"):
            ln([J["sh"], J[s + "_el"], J[s + "_ha"]])
        if face.get("prop") == "phone":
            hx, hy = J["r_ha"]; pen.shape(np.array([[hx - 14, hy - 34], [hx + 12, hy - 36], [hx + 14, hy + 30], [hx - 12, hy + 32]]), (0.2, 0.22, 0.28), width=3)
        for s in ("l", "r"):
            pen.shape(ellipse(*J[s + "_ha"], 11, 11), (1, 1, 1), width=4)

    # ---------------------------------------------------------------- heads
    def head(self, pen, J, f):
        c = pen.c; hx, hy = J["head"]; c.save(); c.translate(hx, hy); c.rotate(J["tilt"]); c.translate(-hx, -hy)
        pen.shape(ellipse(hx, hy, R_HEAD, R_HEAD * 1.02), (1, 1, 1), width=W_LINE)
        if self.kind == "zeek": self.zeek_face(pen, hx, hy, f)
        else: self.mo_face(pen, hx, hy, f)
        c.restore()

    def zeek_face(self, pen, x, y, f):
        R = R_HEAD
        beanie = chain(bez((x - R * 1.02, y - R * .35), (x - R * 1.0, y - R * 1.45), (x + R * 1.0, y - R * 1.5), (x + R * 1.04, y - R * .38)),
                       bez((x + R * 1.04, y - R * .38), (x + R * .4, y - R * .5), (x - R * .4, y - R * .5), (x - R * 1.02, y - R * .35)))
        pen.shape(beanie, (0.30, 0.52, 0.38), width=5)
        band = chain(bez((x - R * 1.06, y - R * .40), (x - R * .4, y - R * .62), (x + R * .4, y - R * .62), (x + R * 1.08, y - R * .42)),
                     bez((x + R * 1.08, y - R * .42), (x + R * 1.1, y - R * .25), (x + R * 1.08, y - R * .22), (x + R * 1.04, y - R * .2)),
                     bez((x + R * 1.04, y - R * .2), (x + R * .4, y - R * .38), (x - R * .4, y - R * .38), (x - R * 1.02, y - R * .18)),
                     bez((x - R * 1.02, y - R * .18), (x - R * 1.06, y - R * .26), (x - R * 1.07, y - R * .33), (x - R * 1.06, y - R * .40)))
        pen.shape(band, (0.24, 0.43, 0.31), width=4)
        lid, wide = f.get("lid", 0.55), f.get("wide", False)
        px, py = f.get("pupil", (0, 0))
        for ex in (x - R * .36, x + R * .38):
            ey = y + R * .05; rx, ry = (R * .27, R * .29) if wide else (R * .25, R * .21)
            pen.shape(ellipse(ex, ey, rx, ry), (1, 1, 1), width=3.6)
            pen.fill(ellipse(ex + px * 6, ey + 3 + py * 5, 5.5, 5.5), INK)
            lk = 0.05 if wide else lid
            if f.get("blink", 0) > 0: lk = max(lk, f["blink"])
            if lk > 0.03:
                ly = ey - ry + 2 * ry * lk
                lidp = chain(ellipse(ex, ey, rx + 1.5, ry + 1.5, 30, math.pi, 2 * math.pi), np.array([[ex + rx + 1.5, ly]]),
                             bez((ex + rx + 1.5, ly), (ex + rx * .4, ly + 3), (ex - rx * .4, ly + 3), (ex - rx - 1.5, ly)))
                pen.fill(lidp, (0.95, 0.86, 0.88))
                pen.ink(bez((ex - rx - 1.5, ly), (ex - rx * .4, ly + 3), (ex + rx * .4, ly + 3), (ex + rx + 1.5, ly)), width=3.6)
            pen.ink(bez((ex - 14, ey + ry + 7), (ex - 5, ey + ry + 12), (ex + 5, ey + ry + 12), (ex + 14, ey + ry + 7)), width=1.8, color=(0.6, 0.5, 0.6))
        mouth(pen, x + 4, y + R * .58, 1.15, f.get("mouth", "rest"))

    def mo_face(self, pen, x, y, f):
        R = R_HEAD
        pts = [(x - R * 1.0, y - R * .25)]
        for k in range(9):
            a = math.pi * (1.0 + (k + 0.5) / 9.0); a2 = math.pi * (1.0 + (k + 1) / 9.0)
            ro = R * (1.38 + 0.12 * ((k * 7) % 3) / 2)
            pts.append((x + math.cos(a) * ro, y - R * .05 + math.sin(a) * ro))
            pts.append((x + math.cos(a2) * R * 1.02, y - R * .1 + math.sin(a2) * R * .98))
        pts += [(x + R * 1.0, y - R * .25), (x + R * .55, y - R * .52), (x, y - R * .44), (x - R * .55, y - R * .55)]
        pen.shape(np.array(pts), (0.11, 0.11, 0.13), width=4, wobble=0.5)
        eye, brow, bt = f.get("eye", 1.0), f.get("brow", 0.0), f.get("brow_tilt", 0.0)
        px, py = f.get("pupil", (0, 0))
        for k, ex in enumerate((x - R * .38, x + R * .38)):
            ey = y + R * .08; side = -1 if k == 0 else 1
            pen.shape(ellipse(ex, ey, R * .3, R * .29), (0.95, 0.97, 1.0), width=4.2)
            pr = 6 * eye
            if f.get("blink", 0) > 0.6: pen.ink(np.array([[ex - 12, ey], [ex + 12, ey]]), width=3)
            else: pen.fill(ellipse(ex + px * 7, ey + py * 6, max(2.2, pr), max(2.2, pr)), INK)
            by = ey - R * .48 - brow * 7
            pen.ink(np.array([[ex - 20, by + side * bt * 6], [ex + 20, by - side * bt * 6]]), width=4.6)
        pen.ink(np.array([[x - R * .08, y + R * .08], [x + R * .08, y + R * .08]]), width=4)
        if f.get("sweat"):
            sx, sy = x + R * .95, y - R * .35
            pen.shape(chain(bez((sx, sy - 22), (sx - 9, sy - 6), (sx - 9, sy + 6), (sx, sy + 8)), bez((sx, sy + 8), (sx + 9, sy + 6), (sx + 9, sy - 6), (sx, sy - 22))),
                      (0.7, 0.88, 1.0), width=2.4)
        mouth(pen, x, y + R * .62, 1.2, f.get("mouth", "rest"))


def blend(p, q, u):
    """Blend two poses (targets in absolute coords after resolving) — done on joint dicts."""
    out = {}
    for k in p:
        out[k] = p[k] * (1 - u) + q[k] * u if isinstance(p[k], np.ndarray) else p[k] * (1 - u) + q[k] * u
    return out

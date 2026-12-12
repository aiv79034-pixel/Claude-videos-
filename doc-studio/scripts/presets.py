"""Animation presets derived from the reference analysis (documentation/CAMERA_MOVEMENT_LIBRARY.json).

    from presets import ease, camera
    u = ease("settle", t)                      # 0..1 eased progress
    cam = camera("map_flight_settle", t, t0, t1, start=dict(zoom=1, x=0, y=0, roll=0, pitch=0),
                 end=dict(zoom=8.5, x=.3, y=-.1, roll=12, pitch=25))
Zoom interpolates in log space; everything else linearly on the eased progress.
"""
import json, math, os
from functools import lru_cache

LIB = json.load(open(os.path.join(os.path.dirname(__file__), "..", "documentation", "CAMERA_MOVEMENT_LIBRARY.json")))


@lru_cache(None)
def _bezier(x1, y1, x2, y2):
    """Return f(t) for a CSS cubic-bezier, solved by Newton + bisection on x."""
    def bx(s): return 3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s * s * x2 + s ** 3
    def by(s): return 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s * s * y2 + s ** 3
    def dbx(s): return 3 * (1 - s) ** 2 * x1 + 6 * (1 - s) * s * (x2 - x1) + 3 * s * s * (1 - x2)

    def f(t):
        if t <= 0: return 0.0
        if t >= 1: return 1.0
        s = t
        for _ in range(8):
            d = dbx(s)
            if abs(d) < 1e-6: break
            s2 = s - (bx(s) - t) / d
            if not 0 <= s2 <= 1: break
            s = s2
        lo, hi = 0.0, 1.0
        for _ in range(30):
            if abs(bx(s) - t) < 1e-6: break
            if bx(s) < t: lo = s
            else: hi = s
            s = (lo + hi) / 2
        return by(s)
    return f


def ease(name, t):
    return _bezier(*LIB["easings"][name]["bezier"])(min(1.0, max(0.0, t)))


def camera(preset, t, t0, t1, start, end, easing=None):
    """Sample a preset move between keyframes `start` and `end` (dicts with any of zoom, x, y, roll, pitch, yaw)."""
    p = LIB["presets"][preset]
    u = ease(easing or p.get("easing", "doc_inout"), (t - t0) / max(1e-6, t1 - t0))
    out = {}
    for k in set(start) | set(end):
        a, b = start.get(k, end.get(k)), end.get(k, start.get(k))
        out[k] = math.exp(math.log(a) + (math.log(b) - math.log(a)) * u) if k == "zoom" else a + (b - a) * u
    return out


def speed_profile(name, n=30):
    """For QC: normalised speed samples of an easing (compare with measured references)."""
    f = lambda t: ease(name, t)
    return [round((f((i + 1) / n) - f(i / n)) * n, 3) for i in range(n)]


if __name__ == "__main__":
    for e in LIB["easings"]:
        sp = speed_profile(e); pk = sp.index(max(sp)) / len(sp)
        print(f"{e:14s} peak speed at {pk:.2f}")

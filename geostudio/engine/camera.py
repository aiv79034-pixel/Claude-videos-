"""Continuous camera: keyframes connected by eased spherical flights.

Reference camera language (CAMERA_SYSTEM.md):
* one continuous camera; hard cuts only into B-roll/character scenes
* globe shots drift (slow push-in ~2-4 %/s and rotation); never static > ~3 s
* globe -> map 'dive': ~0.45-0.7 s, expo easing, heavy radial motion blur
* map -> globe 'pull-out': ~0.5-0.8 s, then the globe spins to the next region
  (~0.8-1.2 s, motion-blurred), then dives again
* medium moves between nearby countries: 0.8-1.4 s ease-in-out with a small altitude arc
"""
import math

import numpy as np

from .anim import ease
from .earth import View, ll2vec


class Key:
    def __init__(self, t, lat, lon, alt, ease="inout", roll=0.0, tilt=0.0, sx=0.0, sy=0.0, arc=None):
        self.t, self.lat, self.lon, self.alt = t, lat, lon, alt
        self.ease, self.roll, self.tilt, self.sx, self.sy, self.arc = ease, roll, tilt, sx, sy, arc


def slerp(a, b, p):
    d = float(np.clip(np.dot(a, b), -1, 1))
    om = math.acos(d)
    if om < 1e-6:
        return a
    return (math.sin((1 - p) * om) * a + math.sin(p * om) * b) / math.sin(om)


class Camera:
    def __init__(self, keys, shakes=()):
        self.keys = sorted(keys, key=lambda k: k.t)
        self.shakes = list(shakes)  # (t0, dur, amp_frac)

    def at(self, t):
        ks = self.keys
        if t <= ks[0].t:
            v = self._view(ks[0], ks[0], 0.0)
        elif t >= ks[-1].t:
            v = self._view(ks[-1], ks[-1], 0.0)
        else:
            i = max(j for j in range(len(ks)) if ks[j].t <= t)
            a, b = ks[i], ks[i + 1]
            p = ease((t - a.t) / max(1e-6, b.t - a.t), b.ease)
            v = self._view(a, b, p)
        for t0, dur, amp in self.shakes:
            if t0 <= t < t0 + dur:
                k = 1 - (t - t0) / dur
                v.sx += amp * k * math.sin(t * 97.0)
                v.sy += amp * k * math.cos(t * 83.0)
        return v

    @staticmethod
    def _view(a, b, p):
        va, vb = ll2vec(a.lat, a.lon), ll2vec(b.lat, b.lon)
        v = slerp(va, vb, p)
        lat = math.degrees(math.asin(np.clip(v[2], -1, 1)))
        lon = math.degrees(math.atan2(v[1], v[0]))
        ang = math.acos(float(np.clip(np.dot(va, vb), -1, 1)))
        la = math.log(a.alt) * (1 - p) + math.log(b.alt) * p
        arc = b.arc
        if arc is None:  # automatic arc: keep both ends in view while travelling
            peak = max(a.alt, b.alt, 1.25 * ang)
            arc = math.log(peak) - max(math.log(a.alt), math.log(b.alt)) if peak > max(a.alt, b.alt) else 0.0
        la += arc * math.sin(math.pi * p)
        lerp = lambda x, y: x * (1 - p) + y * p
        return View(lat, lon, math.exp(la), roll=lerp(a.roll, b.roll), tilt=lerp(a.tilt, b.tilt),
                    sx=lerp(a.sx, b.sx), sy=lerp(a.sy, b.sy))

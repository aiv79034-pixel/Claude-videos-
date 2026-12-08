"""Territory overlays composited onto the rendered Earth.

Reference look (measured): semi-transparent fills (~80-88 %) that keep the satellite
relief visible, thin white borders, a white silhouette flash when a territory changes
(3 frames pure white -> colour over ~12 frames), flag-textured territories with a
slow cloth ripple, and growth fronts for expansions.
"""
import math

import cv2
import numpy as np

from . import geo
from .anim import ease, smoothstep
from .flagart import flag_image

FPS = 30


class Layer:
    def __init__(self, region, color=None, flag=None, opacity=0.84, border=1.0, reveal=None, hide=None,
                 hatch=None, pulse=(), flag_bbox=None, flash=True, z=0, front_glow=True):
        """region  : geo.Region
        color      : (r, g, b) solid tint, or None
        flag       : ISO2 code -> territory textured with that flag (cloth ripple)
        reveal     : dict(t0, t1, mode='fade'|'grow', origin=(lat, lon), radius_km, noise_km)
        hide       : dict(t0, t1) fade-out
        hatch      : dict(t0, color) diagonal dispute stripes
        pulse      : list of times for a bright highlight pulse
        flag_bbox  : lon0, lat0, lon1, lat1 the flag is stretched over (default: region bbox)"""
        self.region, self.color, self.flag, self.opacity = region, color, flag, opacity
        self.border, self.reveal, self.hide, self.hatch, self.pulse = border, reveal, hide, hatch, pulse
        self.flag_bbox = flag_bbox or region.bbox
        self.flash, self.z, self.front_glow = flash, z, front_glow
        self._flag = flag_image(flag, 1200) if flag else None

    def active(self, t):
        if self.reveal and t < self.reveal["t0"]:
            return False
        if self.hide and t > self.hide["t1"]:
            return False
        return True

    def alpha(self, frame, t):
        a = self.region.coverage(frame)
        front = None
        if self.reveal:
            r = self.reveal
            p = ease((t - r["t0"]) / max(1e-3, r["t1"] - r["t0"]), r.get("ease", "inout"))
            if r.get("mode", "fade") == "grow" and (p < 0.999 or r.get("limit")) and a.max() > 0:
                lat0, lon0 = r["origin"]
                ys, xs = np.nonzero(a > 0.001)
                y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
                la, lo = frame["lat"][y0:y1, x0:x1], frame["lon"][y0:y1, x0:x1]
                d = geo.haversine_km(lat0, lon0, la, lo)
                d = d + geo.fbm(la, lo, r.get("noise_scale", 1.0), seed=sum(map(ord, self.region.key)) % 1000) * r.get("noise_km", 120)
                R = p * r["radius_km"]
                soft = r.get("soft_km", 60) + 0.002 * r["radius_km"]
                g = np.zeros_like(a)
                g[y0:y1, x0:x1] = np.clip((R - d) / soft, 0, 1)
                front = np.zeros_like(a)
                if p < 0.999:
                    front[y0:y1, x0:x1] = np.clip(1 - np.abs(R - d) / (soft * 1.5), 0, 1)
                a = a * g
            else:
                a = a * p
        if self.hide:
            a = a * (1 - ease((t - self.hide["t0"]) / max(1e-3, self.hide["t1"] - self.hide["t0"])))
        return a.astype(np.float32), front

    def fill(self, frame, t, base):
        """RGB float fill colour for every pixel (before alpha)."""
        L = (base[..., 0] * 0.3 + base[..., 1] * 0.55 + base[..., 2] * 0.15) / 255.0
        shade = np.clip(0.66 + 1.05 * (L - 0.36), 0.38, 1.28)[..., None]
        if self._flag is not None:
            lon0, lat0, lon1, lat1 = self.flag_bbox
            img = self._flag
            h, w = img.shape[:2]
            u = (frame["lon"] - lon0) / (lon1 - lon0)
            v = (lat1 - frame["lat"]) / (lat1 - lat0)
            ph = t * 2.2
            v2 = v + 0.012 * np.sin(u * 9.0 - ph)
            ripple = 1.0 + 0.10 * np.cos(u * 9.0 - ph + 0.6)
            col = cv2.remap(img, np.clip(u * (w - 1), 0, w - 1).astype(np.float32),
                            np.clip(v2 * (h - 1), 0, h - 1).astype(np.float32), cv2.INTER_LINEAR).astype(np.float32)
            col = 24 + col * 0.9  # lift pure blacks so the relief stays readable
            return col * shade * ripple[..., None]
        return np.array(self.color, np.float32)[None, None, :] * shade

    def composite(self, frame, t, img, W):
        if not self.active(t):
            return img
        a, front = self.alpha(frame, t)
        if a.max() < 0.003:
            return img
        # work only inside the territory's screen bounding box (big speed-up for small countries)
        ys, xs = np.nonzero(a > 0.002)
        m = 8
        y0, y1 = max(0, ys.min() - m), min(a.shape[0], ys.max() + m + 1)
        x0, x1 = max(0, xs.min() - m), min(a.shape[1], xs.max() + m + 1)
        sub = {k: (v[y0:y1, x0:x1] if isinstance(v, np.ndarray) and v.ndim >= 2 else v) for k, v in frame.items()}
        sub["_off"] = (y0, x0)
        img[y0:y1, x0:x1] = self._composite(sub, t, img[y0:y1, x0:x1], W, a[y0:y1, x0:x1],
                                            None if front is None else front[y0:y1, x0:x1])
        return img

    def _composite(self, frame, t, img, W, a, front):
        col = self.fill(frame, t, img)
        # white silhouette flash at reveal
        if self.flash and self.reveal:
            dt = (t - self.reveal["t0"]) * FPS
            wf = 1.0 if dt < 3 else max(0.0, 1 - (dt - 3) / 12.0)
            if wf > 0:
                col = col * (1 - wf * 0.85) + 255 * wf * 0.85
        if self.hatch and t >= self.hatch["t0"]:
            yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
            oy, ox = frame.get("_off", (0, 0))
            yy, xx = yy + oy, xx + ox
            k = max(6, W // 60)
            stripes = (((xx + yy + int(t * 40)) // k) % 2).astype(np.float32)
            hp = min(1.0, (t - self.hatch["t0"]) * 4)
            hc = np.array(self.hatch.get("color", (230, 40, 40)), np.float32)
            col = col * (1 - 0.55 * hp * stripes[..., None]) + hc * 0.55 * hp * stripes[..., None]
        op = self.opacity
        for tp in self.pulse:
            if 0 <= t - tp < 0.7:
                q = math.sin(math.pi * (t - tp) / 0.7)
                col = col + 70 * q
        out = img * (1 - (a * op)[..., None]) + col * (a * op)[..., None]
        if front is not None and self.front_glow:
            fr = (front * self.region.coverage(frame) * (a > 0.001))[..., None]
            out = out + fr * 120
        if self.border > 0:
            out = draw_border(out, a, W, self.border)
        return out


def draw_border(img, a, W, strength=1.0):
    k = max(1, int(round(W / 1080 * 1.4)))
    m = (a > 0.5).astype(np.float32)
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))
    edge = cv2.dilate(m, ker) - cv2.erode(m, np.ones((3, 3), np.uint8))
    edge = cv2.GaussianBlur(np.clip(edge, 0, 1), (0, 0), 0.7) * strength
    # soft dark shadow just outside, then white line (reference: thin white outline)
    sh = cv2.GaussianBlur(cv2.dilate(m, ker, iterations=2) - m, (0, 0), 1.5) * 0.25 * strength
    img = img * (1 - sh[..., None])
    return img * (1 - edge[..., None]) + 245 * edge[..., None]

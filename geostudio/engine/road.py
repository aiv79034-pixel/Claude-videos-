"""Roads, bridges and a car driving on the globe.

Route      : waypoints (lat, lon) densified along great circles; every sample knows its distance (km) and whether
             it is over water (-> drawn as a bridge, detected from the Earth water mask).
RoadNet    : several routes, each with a build schedule [(t0, t1)] (progressive reveal), drawn in screen space:
             soft shadow, light kerb, dark asphalt, dashed yellow centre line; bridges are light concrete with a
             darker rail line, pillar dots and a shadow on the water. Width scales with camera altitude.
             Optional 'ghost' mode: a thin glowing line (opening teaser).
Car        : sprite that follows a route at s(t) km, rotated to the screen-space heading.
measure_arrow: two-headed arrow with a serif distance label between two places (e.g. Bering Strait '82 km').
"""
import math
import os

import cv2
import numpy as np
import skia
from PIL import Image

from . import config as C
from .anim import ease
from .earth import ll2vec, project


def _slerp_pts(a, b, step_km=15.0):
    va, vb = ll2vec(*a), ll2vec(*b)
    om = math.acos(float(np.clip(np.dot(va, vb), -1, 1)))
    n = max(2, int(om * 6371 / step_km) + 1)
    out = []
    for i in range(n):
        p = i / (n - 1)
        if om < 1e-9:
            v = va
        else:
            v = (math.sin((1 - p) * om) * va + math.sin(p * om) * vb) / math.sin(om)
        out.append((math.degrees(math.asin(np.clip(v[2], -1, 1))), math.degrees(math.atan2(v[1], v[0]))))
    return out


class Route:
    def __init__(self, waypoints, water_fn=None, step_km=15.0, wiggle=0.0, seed=0):
        pts = []
        for a, b in zip(waypoints, waypoints[1:]):
            seg = _slerp_pts(a, b, step_km)
            pts += seg if not pts else seg[1:]
        pts = np.array(pts, np.float64)
        if wiggle > 0:  # small natural bends so the road doesn't look ruler-straight
            rng = np.random.default_rng(seed)
            n = len(pts)
            k = np.arange(n)
            off = sum(np.sin(k / f + rng.uniform(0, 6.28)) / f ** 0.5 for f in (23.0, 61.0, 140.0))
            off[[0, -1]] = 0
            pts[:, 0] += off * wiggle
        self.lat, self.lon = pts[:, 0], pts[:, 1]
        d = [0.0]
        for i in range(1, len(pts)):
            la1, lo1, la2, lo2 = map(math.radians, (pts[i - 1, 0], pts[i - 1, 1], pts[i, 0], pts[i, 1]))
            h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
            d.append(d[-1] + 2 * 6371 * math.asin(math.sqrt(min(1, h))))
        self.dist = np.array(d)
        self.length = d[-1]
        self.bridge = np.zeros(len(pts), bool)
        if water_fn is not None:
            w = water_fn(self.lon.astype(np.float32)[None, :], self.lat.astype(np.float32)[None, :])[0]
            self.bridge = w > 0.5
            # bridges need ramps: close tiny gaps, drop 1-sample specks
            b = self.bridge.astype(np.uint8)
            b = cv2.morphologyEx(b[None, :], cv2.MORPH_CLOSE, np.ones((1, 5), np.uint8))[0]
            self.bridge = b.astype(bool)
        self.bridge_km = float(np.sum(np.diff(self.dist) * self.bridge[1:]))

    def at(self, s_km):
        s = float(np.clip(s_km, 0, self.length))
        i = int(np.searchsorted(self.dist, s))
        i = min(max(i, 1), len(self.dist) - 1)
        f = (s - self.dist[i - 1]) / max(1e-9, self.dist[i] - self.dist[i - 1])
        return (self.lat[i - 1] + (self.lat[i] - self.lat[i - 1]) * f,
                self.lon[i - 1] + (self.lon[i] - self.lon[i - 1]) * f)


def _paint(rgb, w=None, a=255, cap=True, blur=0):
    p = skia.Paint(AntiAlias=True, Color=skia.Color(*rgb, a))
    if w is not None:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(w)
        p.setStrokeCap(skia.Paint.kRound_Cap if cap else skia.Paint.kButt_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


class RoadNet:
    def __init__(self, routes):
        """routes: list of (Route, schedule) where schedule = [(t0, t1, s0_km, s1_km)] build segments,
        or dict(ghost=(t0, t1)) extras via add_ghost."""
        self.routes = routes
        self.ghosts = []  # (route, t0, t1)

    def add_ghost(self, route, t0, t1):
        self.ghosts.append((route, t0, t1))

    @staticmethod
    def built_km(schedule, t):
        s = 0.0
        for t0, t1, s0, s1 in schedule:
            if t >= t1:
                s = max(s, s1)
            elif t >= t0:
                s = max(s, s0 + (s1 - s0) * ease((t - t0) / (t1 - t0), "inout"))
        return s

    def _screen(self, route, view, W, H, s_max):
        n = int(np.searchsorted(route.dist, s_max)) + 1
        n = min(n, len(route.dist))
        if n < 2:
            return None
        x, y, vis = project(view, route.lat[:n], route.lon[:n], W, H)
        return np.stack([x, y], 1), vis, route.bridge[:n]

    def draw(self, img, view, t, W, H):
        alt = view.alt
        w = float(np.clip(0.020 * W * (0.55 / max(alt, 0.05)) ** 0.6, 0.0035 * W, 0.045 * W))
        arr = np.zeros((H, W, 4), np.uint8)
        surf = skia.Surface(arr, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)
        cv = surf.getCanvas()
        drew = False
        for route, t0, t1 in self.ghosts:
            if not (t0 <= t <= t1 + 0.6):
                continue
            p = ease((t - t0) / max(1e-3, t1 - t0), "inout")
            fade = 1 - max(0.0, (t - t1) / 0.6)
            sc = self._screen(route, view, W, H, p * route.length)
            if sc is None:
                continue
            for run in _runs(*sc[:2]):
                path = _path(run)
                gw = max(0.009 * W, w * 1.6)
                cv.drawPath(path, _paint((255, 200, 70), gw * 2.2, int(120 * fade), blur=gw * 0.9))
                cv.drawPath(path, _paint((255, 214, 90), gw, int(200 * fade)))
                cv.drawPath(path, _paint((255, 250, 220), max(2.0, gw * 0.35), int(255 * fade)))
                drew = True
        for route, sched in self.routes:
            s = self.built_km(sched, t)
            if s <= 0:
                continue
            sc = self._screen(route, view, W, H, s)
            if sc is None:
                continue
            pts, vis, br = sc
            runs = _runs(pts, vis, br)
            if w < 9:  # far away: add a soft warm halo so the road reads like the references' highlighted routes
                for run, is_br in runs:
                    cv.drawPath(_path(run), _paint((255, 214, 120), max(0.007 * W, w * 2.6), 150, blur=max(2.0, w)))
            # pass 1: shadows
            for run, is_br in runs:
                off = w * (0.9 if is_br else 0.25)
                path = _path(run + np.array([off * 0.6, off]))
                cv.drawPath(path, _paint((0, 0, 0), w * (1.25 if is_br else 1.15), 90 if is_br else 70, blur=w * 0.35))
            # pass 2: bodies
            for run, is_br in runs:
                path = _path(run)
                if is_br:
                    cv.drawPath(path, _paint((120, 120, 118), w * 1.32))
                    cv.drawPath(path, _paint((214, 210, 200), w * 1.12))
                    cv.drawPath(path, _paint((92, 96, 102), w * 0.82))
                else:
                    cv.drawPath(path, _paint((236, 236, 230), w * 1.18))
                    cv.drawPath(path, _paint((64, 67, 72), w * 0.98))
                drew = True
            # pass 3: centre dashes + bridge pillars
            for run, is_br in runs:
                path = _path(run)
                if w > 3.5:
                    dash = skia.Paint(AntiAlias=True, Color=skia.Color(250, 205, 60), Style=skia.Paint.kStroke_Style,
                                      StrokeWidth=max(1.0, w * 0.09))
                    dash.setPathEffect(skia.DashPathEffect.Make([w * 0.9, w * 0.8], -t * w * 6))
                    cv.drawPath(path, dash)
                if is_br and w > 2.5:
                    seglen = np.hypot(*np.diff(run, axis=0).T)
                    acc = 0.0
                    for i in range(1, len(run)):
                        acc += seglen[i - 1]
                        if acc > w * 2.2:
                            acc = 0.0
                            cv.drawCircle(run[i][0] + w * 0.35, run[i][1] + w * 0.7, w * 0.16, _paint((60, 62, 66), None, 170))
        if not drew:
            return img
        out = surf.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType).astype(np.float32)
        a = out[..., 3:4] / 255.0
        return img * (1 - a) + out[..., :3] * a


def _runs(pts, vis, br=None):
    """split a projected polyline into visible runs (and bridge/road sub-runs when br is given)."""
    out = []
    n = len(pts)
    i = 0
    while i < n:
        if not vis[i]:
            i += 1
            continue
        j = i
        kind = None if br is None else bool(br[i])
        while j + 1 < n and vis[j + 1] and (br is None or bool(br[j + 1]) == kind):
            j += 1
        if j > i:
            seg = pts[i:j + 2] if (j + 1 < n and vis[j + 1]) else pts[i:j + 1]
            out.append(seg if br is None else (seg, kind))
        i = j + 1
    return out


def _path(run):
    p = skia.Path()
    p.moveTo(float(run[0][0]), float(run[0][1]))
    for x, y in run[1:]:
        p.lineTo(float(x), float(y))
    return p


# ----------------------------------------------------------------------------- car
_car_cache = {}


def car_sprite(size):
    """RGBA car pointing up. Uses assets/props/car.png if present, else a drawn placeholder."""
    size = int(max(8, size))
    if size in _car_cache:
        return _car_cache[size]
    path = os.path.join(C.ROOT, "assets", "props", "car.png")
    if os.path.exists(path):
        from .dolls import load_rgba
        im = load_rgba(path)
        ys, xs = np.nonzero(im[..., 3] > 20)
        im = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        h = size
        w = int(im.shape[1] * h / im.shape[0])
        spr = cv2.resize(im, (max(4, w), h), interpolation=cv2.INTER_AREA)
    else:
        S = 4
        h, w = size * S, int(size * 0.55) * S
        arr = np.zeros((h + 8 * S, w + 8 * S, 4), np.uint8)
        surf = skia.Surface(arr, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)
        cv = surf.getCanvas()
        ox, oy = 4 * S, 4 * S
        ink = _paint((40, 28, 24), 1.6 * S)
        for yy in (0.2, 0.72):
            for xx in (-0.06, 0.88):
                r = skia.Rect.MakeXYWH(ox + w * xx, oy + h * yy, w * 0.18, h * 0.14)
                cv.drawRoundRect(r, 2 * S, 2 * S, _paint((30, 30, 32)))
        body = skia.Rect.MakeXYWH(ox + w * 0.04, oy, w * 0.92, h)
        cv.drawRoundRect(body, w * 0.32, w * 0.32, _paint((222, 46, 44)))
        cv.drawRoundRect(body, w * 0.32, w * 0.32, ink)
        cv.drawRoundRect(skia.Rect.MakeXYWH(ox + w * 0.18, oy + h * 0.2, w * 0.64, h * 0.17), w * 0.1, w * 0.1, _paint((160, 215, 240)))
        cv.drawRoundRect(skia.Rect.MakeXYWH(ox + w * 0.18, oy + h * 0.7, w * 0.64, h * 0.12), w * 0.1, w * 0.1, _paint((140, 200, 230)))
        cv.drawRoundRect(skia.Rect.MakeXYWH(ox + w * 0.2, oy + h * 0.4, w * 0.6, h * 0.27), w * 0.12, w * 0.12, _paint((240, 90, 86)))
        cv.drawCircle(ox + w * 0.25, oy + h * 0.04, w * 0.07, _paint((255, 236, 120)))
        cv.drawCircle(ox + w * 0.75, oy + h * 0.04, w * 0.07, _paint((255, 236, 120)))
        out = surf.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)
        spr = cv2.resize(out, (out.shape[1] // S, out.shape[0] // S), interpolation=cv2.INTER_AREA)
    _car_cache[size] = spr
    return spr


class Car:
    """Car following route at s(t): drive = [(t, s_km)] eased between entries."""

    def __init__(self, route, drive, t_in=0.0, t_out=1e9, size=0.055, alt_ref=1.0, zoom_exp=0.35, honk=()):
        self.route, self.drive, self.t_in, self.t_out = route, sorted(drive), t_in, t_out
        self.size, self.alt_ref, self.zoom_exp, self.honk = size, alt_ref, zoom_exp, honk

    def s(self, t):
        d = self.drive
        if t <= d[0][0]:
            return d[0][1]
        for a, b in zip(d, d[1:]):
            if a[0] <= t < b[0]:
                return a[1] + (b[1] - a[1]) * ease((t - a[0]) / (b[0] - a[0]), "inout")
        return d[-1][1]

    def draw(self, img, view, t, W, H):
        if not (self.t_in <= t <= self.t_out):
            return img
        s = self.s(t)
        la, lo = self.route.at(s)
        la2, lo2 = self.route.at(s + 25)
        x, y, vis = project(view, la, lo, W, H)
        x2, y2, _ = project(view, la2, lo2, W, H)
        if not bool(vis):
            return img
        ang = math.degrees(math.atan2(float(x2) - float(x), -(float(y2) - float(y))))
        size = self.size * W * float(np.clip((self.alt_ref / view.alt) ** self.zoom_exp, 0.45, 2.2))
        bounce = 1 + 0.08 * sum(math.sin(math.pi * min(1, (t - h) / 0.3)) for h in self.honk if 0 <= t - h < 0.3)
        spr = car_sprite(size * bounce)
        from .flagart import alpha_blit
        return alpha_blit(img, spr, float(x), float(y), 1.0, 1.0, ang)


def measure_arrow(img, view, t, W, H, a, b, label, t0, t1):
    """two-headed arrow between places a and b with a label (appears t0..t1)."""
    from .anim import env
    from .text import serif_label
    from .flagart import alpha_blit
    o = env(t, t0, t1, 0.15)
    if o <= 0:
        return img
    xa, ya, va = project(view, *a, W, H)
    xb, yb, vb = project(view, *b, W, H)
    if not (bool(va) and bool(vb)):
        return img
    p = ease((t - t0) / 0.4, "out")
    xa, ya, xb, yb = map(float, (xa, ya, xb, yb))
    # lift the arrow off the road: shift it perpendicular (towards the top of the screen)
    ang0 = math.atan2(yb - ya, xb - xa)
    nx0, ny0 = -math.sin(ang0), math.cos(ang0)
    if ny0 > 0:
        nx0, ny0 = -nx0, -ny0
    off = W * 0.07
    xa, ya, xb, yb = xa + nx0 * off, ya + ny0 * off, xb + nx0 * off, yb + ny0 * off
    mx, my = (xa + xb) / 2, (ya + yb) / 2
    xa2, ya2 = mx + (xa - mx) * p, my + (ya - my) * p
    xb2, yb2 = mx + (xb - mx) * p, my + (yb - my) * p
    arr = np.zeros((H, W, 4), np.uint8)
    surf = skia.Surface(arr, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)
    cv = surf.getCanvas()
    lw = W * 0.005
    for col, ww in (((20, 20, 24), lw * 2.2), ((255, 255, 255), lw)):
        cv.drawLine(xa2, ya2, xb2, yb2, _paint(col, ww))
        for (x0, y0, x1, y1) in ((xa2, ya2, xb2, yb2), (xb2, yb2, xa2, ya2)):
            ang = math.atan2(y1 - y0, x1 - x0)
            for s in (-1, 1):
                hx = x0 + math.cos(ang + s * 0.5) * W * 0.025
                hy = y0 + math.sin(ang + s * 0.5) * W * 0.025
                cv.drawLine(x0, y0, hx, hy, _paint(col, ww))
    out = surf.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType).astype(np.float32)
    a_ = out[..., 3:4] / 255.0 * o
    img = img * (1 - a_) + out[..., :3] * a_
    lab = serif_label(label, W * 0.06, italic=False)
    ang = math.atan2(yb - ya, xb - xa)
    return alpha_blit(img, lab, mx + nx0 * W * 0.06, my + ny0 * W * 0.06, 1.0, o * p)

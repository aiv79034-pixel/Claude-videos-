"""3D globe shots (v05 / v13 style): orthographic satellite globe with limb shading, atmosphere glow and a teal
radial background. Countries can be filled with colour or with their FLAG (clipped to the country shape),
and flag characters / labels can sit on the globe (positions follow the rotation, hidden on the far side).
"""
import math, os, functools
import numpy as np
import skia
from scipy import ndimage
from shapely.geometry import MultiPolygon, Polygon
from .render import Layer, W, H, rgba, clamp, smooth, ease_io, EASES, SAMP
from . import basemap, geo

CACHE = os.path.join(os.path.dirname(__file__), '..', 'cache')


@functools.lru_cache(None)
def texture(style='sat', z=4):
    """Equirectangular texture (2:1) built from the styled mercator tiles."""
    path = os.path.join(CACHE, f'globe_{style}_{z}.npy')
    if os.path.exists(path):
        return np.load(path)
    n = 2 ** z
    T = basemap.TS
    merc = np.zeros((n * T, n * T, 3), np.uint8)
    for ty in range(n):
        for tx in range(n):
            merc[ty * T:(ty + 1) * T, tx * T:(tx + 1) * T] = basemap.tile(style, z, tx, ty)
    Wt, Ht = n * T, n * T // 2
    lat = 90 - (np.arange(Ht) + 0.5) / Ht * 180
    _, wy = geo.lonlat_to_world(np.zeros_like(lat), np.clip(lat, -85, 85))
    rows = np.clip(wy * n * T, 0, n * T - 1).astype(np.int32)
    eq = merc[rows]                                   # (Ht, Wt, 3)
    # ice caps beyond mercator range
    eq[lat > 85] = eq[(lat <= 85).argmax()]
    eq[lat < -85] = np.array([235, 240, 243], np.uint8)
    np.save(path, eq)
    return eq


def rot_matrix(lon0, lat0):
    lo, la = math.radians(lon0), math.radians(lat0)
    # rotate so (lon0,lat0) faces the viewer (+z)
    Ry = np.array([[math.cos(-lo), 0, math.sin(-lo)], [0, 1, 0], [-math.sin(-lo), 0, math.cos(-lo)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(la), -math.sin(la)], [0, math.sin(la), math.cos(la)]])
    return Rx @ Ry


def ll_to_xyz(lon, lat):
    lo, la = np.radians(lon), np.radians(lat)
    return np.stack([np.cos(la) * np.sin(lo), np.sin(la), np.cos(la) * np.cos(lo)], -1)


class GlobeView:
    """View object for layers: ll2s() -> screen, visible() test. Exposes x, y, z, S for the motion blur."""

    def __init__(self, lon, lat, R, cx=W / 2, cy=H * 0.50):
        self.lon, self.lat, self.R, self.cx, self.cy = lon, lat, R, cx, cy
        self.M = rot_matrix(lon, lat)
        self.x, self.y = geo.W(lon, lat)
        self.S = R * 2 * math.pi
        self.z = math.log2(self.S / 256)
        self.sx = self.sy = 0.0

    def xyz(self, lon, lat):
        return ll_to_xyz(np.asarray(lon, float), np.asarray(lat, float)) @ self.M.T

    def ll2s(self, lon, lat):
        p = self.xyz(lon, lat)
        return self.cx + p[..., 0] * self.R, self.cy - p[..., 1] * self.R

    def depth(self, lon, lat):
        return float(self.xyz(lon, lat)[..., 2])


class GlobeCam:
    """keys: [dict(t, lon, lat, R, ease)] ; slow auto-spin `spin` deg/s on holds."""

    def __init__(self, keys, spin=2.0):
        self.keys = sorted(keys, key=lambda k: k['t'])
        for k in self.keys:
            k.setdefault('ease', 'glide')
            k.setdefault('dur', 1.0)
        self.spin = spin

    def at(self, t):
        ks = self.keys
        cur = dict(ks[0])
        tcur = ks[0]['t']
        for k in ks[1:]:
            if t < k['t']:
                break
            lon0 = cur['lon'] + self.spin * (k['t'] - tcur)
            x = (t - k['t']) / k['dur']
            if x < 1:
                e = EASES[k['ease']](x)
                dl = ((k['lon'] - lon0 + 180) % 360) - 180
                return GlobeView(lon0 + dl * e, cur['lat'] + (k['lat'] - cur['lat']) * e,
                                 cur['R'] + (k['R'] - cur['R']) * e)
            cur, tcur = dict(k), k['t'] + k['dur']
        return GlobeView(cur['lon'] + self.spin * (t - tcur), cur['lat'], cur['R'])


class GlobeShot:
    """A shot showing the 3D globe. intro like Shot ('cut'|'zoomblur'|'whipblur')."""

    def __init__(self, t0, t1, cam, style='bm', intro='zoomblur', intro_dur=0.3, intro_dir=(1, 0)):
        self.t0, self.t1, self.cam, self.style = t0, t1, cam, style
        self.intro, self.intro_dur, self.intro_dir = intro, intro_dur, intro_dir
        self._grid = None

    def draw_bg(self, c, t):
        v = self.cam.at(t)
        # teal radial background (v05/v13)
        bg = skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, H)],
                                            [rgba('#0b5a40').toColor(), rgba('#11505a').toColor(), rgba('#0c2b45').toColor()],
                                            [0.0, 0.45, 1.0])
        c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=bg))
        # atmosphere glow
        g = skia.Paint(AntiAlias=True, Color4f=rgba('#7fe3ff', 0.55))
        g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, v.R * 0.07))
        c.drawCircle(v.cx, v.cy, v.R * 1.02, g)
        img = self._render_sphere(v)
        c.drawImage(img, v.cx - v.R - 2, v.cy - v.R - 2)
        # limb highlight
        rim = skia.Paint(AntiAlias=True, Color4f=rgba('#bff3ff', 0.35), Style=skia.Paint.kStroke_Style,
                         StrokeWidth=max(2, v.R * 0.012))
        rim.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, v.R * 0.01))
        c.drawCircle(v.cx, v.cy, v.R, rim)

    def _render_sphere(self, v):
        tex = texture(self.style)
        Ht, Wt = tex.shape[:2]
        n = int(2 * v.R + 4)
        ys, xs = np.mgrid[0:n, 0:n].astype(np.float32)
        X = (xs - n / 2 + 0.5) / v.R
        Y = -(ys - n / 2 + 0.5) / v.R
        rr = X * X + Y * Y
        inside = rr <= 1.0
        Z = np.sqrt(np.clip(1 - rr, 0, 1))
        P = np.stack([X, Y, Z], -1) @ v.M          # back to globe coords (M is orthonormal: inverse = transpose)
        lat = np.degrees(np.arcsin(np.clip(P[..., 1], -1, 1)))
        lon = np.degrees(np.arctan2(P[..., 0], P[..., 2]))
        col = (lon + 180) / 360 * Wt - 0.5
        row = (90 - lat) / 180 * Ht - 0.5
        out = np.zeros((n, n, 4), np.float32)
        for ch in range(3):
            out[..., ch] = ndimage.map_coordinates(tex[..., ch].astype(np.float32), [row, col % Wt], order=1, mode='wrap')
        # shading: limb darkening + soft light from upper-left
        light = np.clip(0.35 + 0.75 * (Z * 0.7 + (-X * 0.35 + Y * 0.45) * 0.5), 0.25, 1.15)
        out[..., :3] *= light[..., None]
        edge = np.clip((1 - np.sqrt(np.clip(rr, 0, 1))) * v.R / 1.5, 0, 1)
        out[..., 3] = np.where(inside, 255 * edge, 0)
        out[..., :3] = np.clip(out[..., :3], 0, 255)
        return skia.Image.fromarray(np.ascontiguousarray(out.astype(np.uint8)), colorType=skia.ColorType.kRGBA_8888_ColorType)


def globe_path(geom, v, step=0.6):
    """skia path of a lon/lat geometry on the globe; far-side points are pushed to the limb."""
    path = skia.Path()
    polys = geom.geoms if isinstance(geom, MultiPolygon) else [geom]
    for p in polys:
        for ring in [p.exterior] + list(p.interiors):
            cs = np.asarray(ring.coords)
            if len(cs) < 3:
                continue
            P = v.xyz(cs[:, 0], cs[:, 1])
            if (P[:, 2] < 0).all():
                continue
            back = P[:, 2] < 0
            xy = P[:, :2].copy()
            nrm = np.linalg.norm(xy[back], axis=1, keepdims=True) + 1e-9
            xy[back] = xy[back] / nrm
            sx = v.cx + xy[:, 0] * v.R
            sy = v.cy - xy[:, 1] * v.R
            path.moveTo(sx[0], sy[0])
            for a, b in zip(sx[1:], sy[1:]):
                path.lineTo(a, b)
            path.close()
    return path


@functools.lru_cache(None)
def _ll_geom(name_tuple):
    """country (or union) geometry in lon/lat, simplified for the globe."""
    from shapely.ops import unary_union
    import json
    gs = [geo._countries()[n] if n in geo._countries() else None for n in name_tuple]
    g = unary_union([x for x in gs if x is not None])
    return g.simplify(0.15, preserve_topology=True)


class GlobeRegion(Layer):
    """Country/countries on the globe, filled with a colour or a flag image (clipped to the shape, like v13)."""
    z = 10

    def __init__(self, names, t0, t1=1e9, color='#c0392b', flag=None, dur=0.4, opacity=0.95, outline='#ffffff', geom=None):
        super().__init__(t0, t1)
        self.geom = geom
        self.names = tuple([names] if isinstance(names, str) else names) if names else ()
        self.color, self.flag, self.dur, self.opacity, self.outline = color, flag, dur, opacity, outline

    def draw(self, c, v, t):
        if not isinstance(v, GlobeView):
            return
        a = smooth((t - self.t0) / self.dur) * (clamp((self.t1 - t) / 0.3) if self.t1 < 1e8 else 1)
        if a <= 0:
            return
        g = self.geom if self.geom is not None else _ll_geom(self.names)
        path = globe_path(g, v)
        if path.isEmpty():
            return
        sp = skia.Paint(AntiAlias=True, Color4f=rgba('#000000', 0.35 * a))
        sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 4))
        c.save(); c.translate(3, 4); c.drawPath(path, sp); c.restore()
        if self.flag:
            from .flags import flag_image
            im = flag_image(self.flag)
            b = path.computeTightBounds()
            c.save()
            c.clipPath(path, doAntiAlias=True)
            p = skia.Paint(AntiAlias=True); p.setAlphaf(a * self.opacity)
            # cover the bounds keeping the flag's aspect
            sc = max(b.width() / im.width(), b.height() / im.height())
            wf, hf = im.width() * sc, im.height() * sc
            c.drawImageRect(im, skia.Rect(b.centerX() - wf / 2, b.centerY() - hf / 2, b.centerX() + wf / 2,
                                          b.centerY() + hf / 2), SAMP, p)
            c.restore()
        else:
            c.drawPath(path, skia.Paint(AntiAlias=True, Color4f=rgba(self.color, self.opacity * a)))
        c.drawPath(path, skia.Paint(AntiAlias=True, Color4f=rgba(self.outline, 0.85 * a), Style=skia.Paint.kStroke_Style,
                                    StrokeWidth=2.0, StrokeJoin=skia.Paint.kRound_Join))


class GlobeEyes(Layer):
    """Simple googly eyes + mouth sitting on a country on the globe (v13: flag-shaped countries with eyes)."""
    z = 63

    def __init__(self, pos, t0, t1=1e9, size=26, exprs='neutral', look=0.0):
        super().__init__(t0, t1)
        self.pos, self.size, self.exprs, self.look = pos, size, exprs, look

    def draw(self, c, v, t):
        if not isinstance(v, GlobeView) or v.depth(*self.pos) < 0.15:
            return
        from .dolls import _timeline
        from .flags import MOUTHS, BROWS
        k = clamp((t - self.t0) / 0.25) * (clamp((self.t1 - t) / 0.25) if self.t1 < 1e8 else 1)
        if k <= 0:
            return
        x, y = v.ll2s(*self.pos)
        s = self.size * (v.R / 480) * (0.6 + 0.4 * v.depth(*self.pos))
        expr, _, _ = _timeline(self.exprs, t, 'neutral')
        ol = skia.Paint(AntiAlias=True, Color4f=rgba('#111111', k), Style=skia.Paint.kStroke_Style, StrokeWidth=max(1.2, s * 0.12))
        look = math.sin(t * 1.3) if self.look == 'track' else float(self.look)
        blink = (t % 3.1) < 0.08
        for sgn in (-1, 1):
            ex = x + sgn * s * 0.62
            if blink:
                p = skia.Path(); p.moveTo(ex - s * 0.5, y); p.lineTo(ex + s * 0.5, y); c.drawPath(p, ol); continue
            c.drawCircle(ex, y, s * 0.5, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', k)))
            c.drawCircle(ex, y, s * 0.5, ol)
            c.drawCircle(ex + look * s * 0.18, y + s * 0.05, s * 0.22, skia.Paint(AntiAlias=True, Color4f=rgba('#111111', k)))
        if expr in BROWS:
            bi, bo = BROWS[expr]
            for sgn in (-1, 1):
                ex = x + sgn * s * 0.62
                p = skia.Path()
                p.moveTo(ex - sgn * s * 0.45, y - s * 0.75 + bi * s * 1.6)
                p.lineTo(ex + sgn * s * 0.45, y - s * 0.75 + bo * s * 1.6)
                c.drawPath(p, ol)
        m = MOUTHS.get(expr, 'line')
        my = y + s * 0.95
        p = skia.Path()
        if m == 'smile':
            p.moveTo(x - s * 0.35, my - s * 0.05); p.quadTo(x, my + s * 0.3, x + s * 0.35, my - s * 0.05)
        elif m == 'frown':
            p.moveTo(x - s * 0.35, my + s * 0.12); p.quadTo(x, my - s * 0.2, x + s * 0.35, my + s * 0.12)
        elif m == 'open':
            p.addOval(skia.Rect(x - s * 0.18, my - s * 0.15, x + s * 0.18, my + s * 0.25))
        else:
            p.moveTo(x - s * 0.25, my); p.lineTo(x + s * 0.25, my)
        c.drawPath(p, ol)


class GlobePoly(Layer):
    """A hand-drawn lon/lat polygon on the globe (e.g. a basin), with fill animation."""
    z = 14

    def __init__(self, pts, t0, t1=1e9, color='#2f86a6', dur=1.0, opacity=0.85, outline=None):
        super().__init__(t0, t1)
        self.geom = Polygon(pts)
        self.color, self.dur, self.opacity, self.outline = color, dur, opacity, outline

    def draw(self, c, v, t):
        if not isinstance(v, GlobeView):
            return
        a = smooth((t - self.t0) / self.dur) * (clamp((self.t1 - t) / 0.3) if self.t1 < 1e8 else 1)
        if a <= 0:
            return
        path = globe_path(self.geom, v)
        p = skia.Paint(AntiAlias=True, Color4f=rgba(self.color, self.opacity * a))
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 3))
        c.drawPath(path, p)
        if self.outline:
            c.drawPath(path, skia.Paint(AntiAlias=True, Color4f=rgba(self.outline, 0.8 * a), Style=skia.Paint.kStroke_Style, StrokeWidth=2))

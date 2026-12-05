"""True-size moves on a Mercator map (like thetruesize.com): a country is rotated on the sphere to a new
place (and spun about its own centre), then re-projected, so it shrinks / grows exactly as the map distorts it.

TrueSize(names, keys, ...): keys = [(t, (lon, lat) target centre, spin_deg, ease_dur)]; the first key's
target is usually the country's own centre (spin 0) = where it really is."""
import math, json, os, functools
import numpy as np
import skia
from shapely.geometry import Polygon, MultiPolygon, shape
from shapely.ops import unary_union
from .render import Layer, W, H, rgba, clamp, smooth, ease_io, mix, font
from . import geo

# ------------------------------------------------------------------ geometry (lon/lat)


@functools.lru_cache(None)
def _feats():
    fc = json.load(open(os.path.join(geo.DATA, 'countries10.geojson')))
    return [(f['properties'], shape(f['geometry'])) for f in fc['features']]


def _main_parts(g, keep=0.08, box=None):
    parts = list(g.geoms) if isinstance(g, MultiPolygon) else [g]
    if box is not None:
        parts = [p for p in parts if box[0] <= p.centroid.x <= box[2] and box[1] <= p.centroid.y <= box[3]]
    big = max(p.area for p in parts)
    parts = [p for p in parts if p.area >= keep * big]
    return MultiPolygon(parts) if len(parts) > 1 else parts[0]


@functools.lru_cache(None)
def shape_ll(names, keep=0.02, box=None, tol=0.05):
    """lon/lat shape for a country name (or tuple of names), small islands removed, simplified."""
    if isinstance(names, str):
        names = (names,)
    fs = _feats()
    gs = []
    for n in names:
        for p, g in fs:
            if n in (p.get('NAME'), p.get('ADMIN'), p.get('NAME_LONG'), p.get('ISO_A3')):
                gs.append(g)
                break
        else:
            raise KeyError(n)
    g = unary_union(gs).buffer(0.02).buffer(-0.02)
    return _main_parts(g, keep, box).simplify(tol, preserve_topology=True)


@functools.lru_cache(None)
def continent_ll(name='Africa', keep=0.01):
    g = unary_union([g for p, g in _feats() if p.get('CONTINENT') == name]).buffer(0.03).buffer(-0.03)
    return _main_parts(g, keep).simplify(0.05, preserve_topology=True)


def _vec(lon, lat):
    lo, la = np.radians(lon), np.radians(lat)
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1)


def _ll(v):
    return np.degrees(np.arctan2(v[..., 1], v[..., 0])), np.degrees(np.arcsin(np.clip(v[..., 2], -1, 1)))


def _rot(axis, ang):
    a = axis / (np.linalg.norm(axis) + 1e-12)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K


def move_matrix(src, dst, spin=0.0):
    a, b = _vec(*src), _vec(*dst)
    ang = math.acos(clamp(float(a @ b), -1, 1))
    R = _rot(np.cross(a, b), ang) if ang > 1e-9 else np.eye(3)
    return _rot(b, math.radians(spin)) @ R


def centroid_ll(g):
    """centre of mass on the sphere (mean of area-weighted unit vectors)."""
    parts = g.geoms if isinstance(g, MultiPolygon) else [g]
    acc = np.zeros(3)
    for p in parts:
        c = p.centroid
        acc += _vec(c.x, c.y) * p.area * math.cos(math.radians(c.y))
    return _ll(acc / np.linalg.norm(acc))


def moved_rings(g, src, dst, spin=0.0):
    """list of (lon, lat) arrays (exterior + holes) for g moved src->dst."""
    M = move_matrix(src, dst, spin)
    out = []
    for p in (g.geoms if isinstance(g, MultiPolygon) else [g]):
        for r in [p.exterior] + list(p.interiors):
            v = _vec(*np.asarray(r.coords).T)
            lon, lat = _ll(v @ M.T)
            # keep rings continuous across the antimeridian
            lon = np.degrees(np.unwrap(np.radians(lon)))
            out.append(np.stack([lon, lat], -1))
    return out


def laea(lon, lat, lon0=20.0, lat0=0.0):
    """Lambert azimuthal equal-area (km) -- for area/fit checks."""
    R = 6371.0
    lo, la, l0, p0 = map(np.radians, (lon, lat, lon0, lat0))
    k = np.sqrt(2 / (1 + np.sin(p0) * np.sin(la) + np.cos(p0) * np.cos(la) * np.cos(lo - l0)))
    return R * k * np.cos(la) * np.sin(lo - l0), R * k * (np.cos(p0) * np.sin(la) - np.sin(p0) * np.cos(la) * np.cos(lo - l0))


def ea_poly(rings_or_geom, lon0=20.0, lat0=0.0):
    if not isinstance(rings_or_geom, list):
        rings_or_geom = [np.asarray(r.coords) for p in (rings_or_geom.geoms if isinstance(rings_or_geom, MultiPolygon)
                                                         else [rings_or_geom]) for r in [p.exterior] + list(p.interiors)]
    polys = []
    for r in rings_or_geom:
        x, y = laea(r[:, 0], r[:, 1], lon0, lat0)
        polys.append(Polygon(np.stack([x, y], -1)).buffer(0))
    # even-odd assemble: big rings minus holes (holes rare after simplify; treat all as union)
    return unary_union(polys)


# ------------------------------------------------------------------ layer

class TrueSize(Layer):
    """A country cut-out that can slide across the Mercator map at its true size.
    keys: [(t, (lon,lat), spin, dur)]  -- at time t start moving to (lon,lat)/spin over dur s.
    drop=True: it falls in from above the camera (scale 1.5 -> 1 + shadow) at t0 (for 'stacking' shots)."""
    z = 14

    def __init__(self, names, keys, t0, t1=1e9, color='#e8b33a', label=None, label_size=64, label_dy=0,
                 drop=False, drop_dur=0.55, outline='#ffffff', opacity=0.9, box=None, keep=0.02, geom=None,
                 fade_in=0.3, label_t=None, colors=None):
        super().__init__(t0, t1)
        self.g = geom if geom is not None else shape_ll(names if isinstance(names, str) else tuple(names), keep, box)
        self.src = centroid_ll(self.g)
        self.keys = keys
        self.color, self.colors, self.label, self.label_size, self.label_dy = color, colors, label, label_size, label_dy
        self.drop, self.drop_dur, self.outline, self.opacity, self.fade_in = drop, drop_dur, outline, opacity, fade_in
        self.label_t = label_t

    def state(self, t):
        pos, spin = self.keys[0][1], self.keys[0][2]
        for (tk, p, s, d) in self.keys[1:]:
            if t >= tk:
                k = ease_io(clamp((t - tk) / max(1e-3, d)), 2)
                a, b = _vec(*pos), _vec(*p)
                ang = math.acos(clamp(float(a @ b), -1, 1))
                if ang > 1e-9:
                    v = (math.sin((1 - k) * ang) * a + math.sin(k * ang) * b) / math.sin(ang)
                    pos = tuple(float(x) for x in _ll(v))
                spin = spin + (s - spin) * k
        return pos, spin

    def color_at(self, t):
        if not self.colors:
            return self.color
        cur = self.colors[0][1]
        for tc, col in self.colors[1:]:
            if t >= tc:
                cur = mix(cur, col, smooth((t - tc) / 0.4))
        return cur

    def path(self, view, t):
        pos, spin = self.state(t)
        rings = moved_rings(self.g, self.src, pos, spin)
        S = view.S
        ox, oy = -view.x * S + W / 2 + view.sx, -view.y * S + H / 2 + view.sy
        path = skia.Path()
        path.setFillType(skia.PathFillType.kWinding)
        # shift whole shape by a whole world if its centre is far from the camera (wrap)
        cx = geo.lonlat_to_world(pos[0], pos[1])[0]
        shift = round(view.x - cx)
        for r in rings:
            x, y = geo.lonlat_to_world(r[:, 0], r[:, 1])
            xs, ys = (x + shift) * S + ox, y * S + oy
            path.moveTo(float(xs[0]), float(ys[0]))
            for i in range(1, len(xs)):
                path.lineTo(float(xs[i]), float(ys[i]))
            path.close()
        cxs, cys = geo.lonlat_to_world(pos[0], pos[1])
        return path, ((cxs + shift) * S + ox, cys * S + oy)

    def draw(self, c, view, t):
        a = smooth(clamp((t - self.t0) / self.fade_in)) if not self.drop else smooth(clamp((t - self.t0) / 0.18))
        if self.t1 < 1e8:
            a *= clamp((self.t1 - t) / 0.3)
        if a <= 0:
            return
        path, (cx, cy) = self.path(view, t)
        col = self.color_at(t)
        c.save()
        lift = 0.0
        if self.drop:
            x = clamp((t - self.t0) / self.drop_dur)
            s = 1 + 0.9 * (1 - x) ** 2.2
            if x >= 1:                                          # tiny landing squash
                y = clamp((t - self.t0 - self.drop_dur) / 0.25)
                s = 1 - 0.035 * math.sin(math.pi * y)
            lift = (1 - x) ** 2
            c.translate(cx, cy); c.scale(s, s); c.translate(-cx, -cy)
        # shadow (further away while falling)
        sp = skia.Paint(AntiAlias=True, Color4f=rgba('#000000', 0.42 * a * (1 - 0.4 * lift)))
        sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 5 + 30 * lift))
        c.save(); c.translate(4 + 40 * lift, 7 + 70 * lift); c.drawPath(path, sp); c.restore()
        gl = skia.Paint(AntiAlias=True, Color4f=rgba(col, 0.5 * a))
        gl.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kOuter_BlurStyle, 10))
        c.drawPath(path, gl)
        c.drawPath(path, skia.Paint(AntiAlias=True, Color4f=rgba(col, self.opacity * a)))
        b = path.computeTightBounds()
        c.save(); c.clipPath(path, doAntiAlias=True)
        sh = skia.GradientShader.MakeLinear([skia.Point(b.left(), b.top()), skia.Point(b.right(), b.bottom())],
                                            [rgba('#ffffff', 0.28 * a).toColor(), rgba('#ffffff', 0).toColor(),
                                             rgba('#000000', 0.22 * a).toColor()], [0, 0.5, 1])
        c.drawRect(b, skia.Paint(Shader=sh))
        rim = skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.5 * a), Style=skia.Paint.kStroke_Style, StrokeWidth=5)
        rim.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 3))
        c.save(); c.translate(1.5, 2); c.drawPath(path, rim); c.restore()
        c.restore()
        lp = skia.Paint(AntiAlias=True, Color4f=rgba(self.outline, 0.95 * a), Style=skia.Paint.kStroke_Style, StrokeWidth=2.6,
                        StrokeJoin=skia.Paint.kRound_Join)
        c.drawPath(path, lp)
        c.restore()
        # label (pencil handwriting) on the piece
        if self.label:
            lt = self.label_t if self.label_t is not None else self.t0 + (self.drop_dur if self.drop else 0.2)
            la = a * smooth(clamp((t - lt) / 0.25))
            if la > 0:
                f = font('GochiHand', self.label_size)
                y = cy + self.label_dy
                for i, line in enumerate(self.label.split('\n')):
                    tw = f.measureText(line)
                    yy = y + i * self.label_size * 0.95
                    shp = skia.Paint(AntiAlias=True, Color4f=rgba('#000000', 0.55 * la))
                    shp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 4))
                    c.drawString(line, cx - tw / 2 + 2, yy + 4, f, shp)
                    c.drawString(line, cx - tw / 2, yy, f, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', la)))


class Graticule(Layer):
    """Lat/lon grid lines drawn like pencil lines; lats in `lats` appear one by one from t0 (step s apart)."""
    z = 9

    def __init__(self, t0, t1=1e9, lats=(-60, -40, -20, 0, 20, 40, 60, 75), lons=range(-180, 181, 20), step=0.08,
                 color='#ffffff', alpha=0.55, width=2.2, highlight_eq=True):
        super().__init__(t0, t1)
        self.lats, self.lons, self.step, self.color, self.alpha, self.width = lats, list(lons), step, color, alpha, width
        self.hl = highlight_eq

    def draw(self, c, view, t):
        S = view.S
        ox, oy = -view.x * S + W / 2 + view.sx, -view.y * S + H / 2 + view.sy
        fa = clamp((self.t1 - t) / 0.3) if self.t1 < 1e8 else 1
        for i, la in enumerate(self.lats):
            k = smooth(clamp((t - self.t0 - i * self.step) / 0.4))
            if k <= 0:
                continue
            y = geo.lonlat_to_world(0, la)[1] * S + oy
            p = skia.Paint(AntiAlias=True, Color4f=rgba('#ffd84a' if (la == 0 and self.hl) else self.color,
                                                         self.alpha * fa * (1.4 if la == 0 else 1)),
                           Style=skia.Paint.kStroke_Style, StrokeWidth=self.width * (1.5 if la == 0 else 1))
            c.drawLine(W / 2 - W * 0.6 * k, y, W / 2 + W * 0.6 * k, y, p)
        k = smooth(clamp((t - self.t0) / 0.6))
        for lo in self.lons:
            x = geo.lonlat_to_world(lo, 0)[0]
            for sh in (-1, 0, 1):
                xs = (x + sh) * S + ox
                if -10 < xs < W + 10:
                    p = skia.Paint(AntiAlias=True, Color4f=rgba(self.color, self.alpha * 0.7 * k * fa),
                                   Style=skia.Paint.kStroke_Style, StrokeWidth=self.width * 0.8)
                    c.drawLine(xs, H / 2 - H * 0.6 * k, xs, H / 2 + H * 0.6 * k, p)


class Tissot(Layer):
    """Equal-size circles on the globe (radius_km) drawn on the Mercator map: they swell toward the poles."""
    z = 11

    def __init__(self, t0, t1=1e9, lats=(-60, -30, 0, 30, 60, 75), lons=range(-160, 181, 40), radius_km=650,
                 color='#ffd84a', stagger=0.10, order='equator_out'):
        super().__init__(t0, t1)
        self.pts = [(lo, la) for la in lats for lo in lons]
        if order == 'equator_out':
            self.pts.sort(key=lambda p: abs(p[1]))
        self.r, self.color, self.stagger = radius_km, color, stagger
        self.lats = sorted(set(abs(l) for l in lats))

    def draw(self, c, view, t):
        S = view.S
        ox, oy = -view.x * S + W / 2 + view.sx, -view.y * S + H / 2 + view.sy
        fa = clamp((self.t1 - t) / 0.3) if self.t1 < 1e8 else 1
        ang = np.linspace(0, 2 * math.pi, 64)
        d = self.r / 6371.0
        for (lo, la) in self.pts:
            row = self.lats.index(abs(la))
            k = clamp((t - self.t0 - row * self.stagger * 3) / 0.35)
            if k <= 0:
                continue
            kk = 1 + 0.25 * math.sin(math.pi * k) if k < 1 else 1
            # small circle of angular radius d around (lo, la)
            p0 = _vec(lo, la)
            e = np.cross([0, 0, 1], p0)
            e = e / (np.linalg.norm(e) + 1e-9)
            n = np.cross(p0, e)
            vs = (math.cos(d) * p0[None] + math.sin(d) * (np.cos(ang)[:, None] * e[None] + np.sin(ang)[:, None] * n[None]))
            lons, lats = _ll(vs)
            lons = lo + ((lons - lo + 180) % 360 - 180)
            x, y = geo.lonlat_to_world(lons, lats)
            cxw, cyw = geo.lonlat_to_world(lo, la)
            path = skia.Path()
            for sh in (-1, 0, 1):
                xs = (x + sh - cxw) * S * kk + (cxw + sh) * S + ox
                ys = (y - cyw) * S * kk + cyw * S + oy
                if xs.max() < -50 or xs.min() > W + 50:
                    continue
                path.moveTo(float(xs[0]), float(ys[0]))
                for i in range(1, len(xs)):
                    path.lineTo(float(xs[i]), float(ys[i]))
                path.close()
            a = smooth(k) * fa
            c.drawPath(path, skia.Paint(AntiAlias=True, Color4f=rgba(self.color, 0.42 * a)))
            c.drawPath(path, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.9 * a), Style=skia.Paint.kStroke_Style,
                                        StrokeWidth=2.5))

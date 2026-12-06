"""Core renderer: camera over styled mercator tiles + layered overlays, skia, 1080x1920.

A video = Video(duration, shots=[...], layers=[...], captions=[...]).
Every layer has absolute t0/t1 (seconds). Map layers live in world coords and
follow the camera; screen layers (captions, years, speech) are drawn on top.
"""
import math, os, sys, subprocess, functools, collections
import numpy as np
import skia
from . import basemap, geo

W, H, FPS = 1080, 1920, 30
ROOT = os.path.join(os.path.dirname(__file__), '..')
FONTS = os.path.join(ROOT, 'assets', 'fonts')


@functools.lru_cache(None)
def typeface(name):
    return skia.Typeface.MakeFromFile(os.path.join(FONTS, name + '.ttf'))


def font(name, size):
    f = skia.Font(typeface(name), size)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    f.setSubpixel(True)
    return f


def rgba(c, a=1.0):
    if isinstance(c, str):
        c = c.lstrip('#')
        r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    else:
        r, g, b = c[:3]
    return skia.Color4f(r / 255, g / 255, b / 255, max(0.0, min(1.0, a)))


def mix(c1, c2, t):
    a, b = c1.lstrip('#'), c2.lstrip('#')
    x = [int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t for i in (0, 2, 4)]
    return '#%02x%02x%02x' % tuple(int(round(v)) for v in x)

# ---------------------------------------------------------------- easing

def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_io(x, p=3):
    x = clamp(x)
    return 0.5 * (2 * x) ** p if x < .5 else 1 - 0.5 * (2 - 2 * x) ** p


def ease_out(x, p=3):
    x = clamp(x)
    return 1 - (1 - x) ** p


def pop(x):
    """0->1.12->1 overshoot (scale curve) for x in 0..1."""
    x = clamp(x)
    if x < 0.6:
        return 1.12 * ease_out(x / 0.6, 2)
    return 1.12 - 0.12 * smooth((x - 0.6) / 0.4)


def fade(t, t0, t1, fin=0.15, fout=0.15):
    if t < t0 or t > t1:
        return 0.0
    a = 1.0
    if fin > 0:
        a = min(a, (t - t0) / fin)
    if fout > 0:
        a = min(a, (t1 - t) / fout)
    return clamp(a)

EASES = {
    'glide': lambda x: ease_io(x, 3),
    'whip': lambda x: ease_io(x, 5),
    'fly': lambda x: ease_io(x, 4),
    'linear': lambda x: clamp(x),
    'cut': lambda x: 1.0 if x > 0 else 0.0,
}

# ---------------------------------------------------------------- camera

class Camera:
    """keys: list of dict(t, lon, lat, z, ease='glide', dur=None).
    z = zoom level: screen pixels per world unit = 256 * 2**z.
    Between keys we ease; on holds we keep drifting (slow push-in)."""

    def __init__(self, keys, drift=0.045):
        self.keys = sorted(keys, key=lambda k: k['t'])
        for k in self.keys:
            k['wx'], k['wy'] = geo.W(k['lon'], k['lat'])
            k.setdefault('ease', 'glide')
            k.setdefault('dur', 0.9 if k['ease'] != 'whip' else 0.55)
            if k['ease'] == 'cut':
                k['dur'] = 1e-3
        self.drift = drift
        self.shakes = []

    def tilt(self, t):
        """(pitch, roll) in degrees: keys may carry 'pitch'/'roll'; eased like the position move."""
        ks = self.keys
        p, r = ks[0].get('pitch', 0.0), ks[0].get('roll', 0.0)
        for k in ks[1:]:
            if t < k['t']:
                break
            kp, kr = k.get('pitch', p), k.get('roll', r)
            x = (t - k['t']) / k['dur']
            if x < 1:
                e = EASES[k['ease']](x)
                return p + (kp - p) * e, r + (kr - r) * e
            p, r = kp, kr
        return p, r

    def shake(self, t, dur=0.35, amp=14):
        self.shakes.append((t, dur, amp))
        return self

    def raw(self, t):
        ks = self.keys
        if t <= ks[0]['t']:
            k = ks[0]
            return k['wx'], k['wy'], k['z'] + self.drift * (t - k['t'])
        cur = ks[0]
        cx, cy, cz = cur['wx'], cur['wy'], cur['z']
        tcur = cur['t']
        for k in ks[1:]:
            if t < k['t']:
                break
            # state at moment the move toward k starts (with drift accumulated)
            sx, sy, sz = cx, cy, cz + self.drift * (k['t'] - tcur)
            x = (t - k['t']) / k['dur']
            if x < 1:
                e = EASES[k['ease']](x)
                if k['ease'] == 'fly':
                    # zoom out in the middle of long moves
                    dist = math.hypot(k['wx'] - sx, k['wy'] - sy) * 256 * 2 ** min(sz, k['z'])
                    hop = max(0.0, math.log2(max(dist, 1) / 900)) * 1.0
                    z = sz + (k['z'] - sz) * e - hop * math.sin(math.pi * e)
                else:
                    z = sz + (k['z'] - sz) * e
                # interpolate position in screen space of the zoom path (log-correct)
                return sx + (k['wx'] - sx) * e, sy + (k['wy'] - sy) * e, z
            cx, cy, cz, tcur = k['wx'], k['wy'], k['z'], k['t'] + k['dur']
        return cx, cy, cz + self.drift * (t - tcur)

    def at(self, t):
        x, y, z = self.raw(t)
        # never show the edge of the map: keep the view inside the mercator square
        z = max(z, math.log2(H / 256) + 0.02)
        S = 256 * 2 ** z
        y = min(max(y, H / 2 / S), 1 - H / 2 / S)
        sx = sy = 0.0
        for (ts, d, a) in self.shakes:
            if ts <= t < ts + d:
                k = 1 - (t - ts) / d
                sx += a * k * math.sin(t * 91.0)
                sy += a * k * math.cos(t * 77.0)
        return View(x, y, z, sx, sy)


class View:
    def __init__(self, x, y, z, sx=0.0, sy=0.0):
        self.x, self.y, self.z = x, y, z
        self.S = 256 * 2 ** z
        self.sx, self.sy = sx, sy

    def w2s(self, wx, wy):
        return (wx - self.x) * self.S + W / 2 + self.sx, (wy - self.y) * self.S + H / 2 + self.sy

    def ll2s(self, lon, lat):
        return self.w2s(*geo.W(lon, lat))

    def matrix(self):
        m = skia.Matrix()
        m.setScaleTranslate(self.S, self.S, -self.x * self.S + W / 2 + self.sx, -self.y * self.S + H / 2 + self.sy)
        return m

    ext = None      # (left, top, right, bottom) px around the centre when rendering an oversized (tilted) plane

    def bounds(self, pad=0):
        if self.ext:
            l, tp, r, b = self.ext
            return (self.x - (l + pad) / self.S, self.y - (tp + pad) / self.S,
                    self.x + (r + pad) / self.S, self.y + (b + pad) / self.S)
        hw, hh = (W / 2 + pad) / self.S, (H / 2 + pad) / self.S
        return self.x - hw, self.y - hh, self.x + hw, self.y + hh

# ---------------------------------------------------------------- tiles

_tile_cache = collections.OrderedDict()


def tile_image(style, z, tx, ty):
    key = (style, z, tx % (2 ** z), ty)
    im = _tile_cache.get(key)
    if im is None:
        arr = basemap.tile(style, z, tx, ty)
        a = np.dstack([arr, np.full(arr.shape[:2], 255, np.uint8)])
        im = skia.Image.fromarray(np.ascontiguousarray(a), colorType=skia.ColorType.kRGBA_8888_ColorType)
        _tile_cache[key] = im
        if len(_tile_cache) > 900:
            _tile_cache.popitem(last=False)
    else:
        _tile_cache.move_to_end(key)
    return im


def tiles_for(view, maxz=12, z=None):
    if z is None:
        z = int(clamp(math.ceil(view.z - 0.25), 0, maxz))
    n = 2 ** z
    x0, y0, x1, y1 = view.bounds(pad=8)
    out = []
    for ty in range(int(math.floor(y0 * n)), int(math.floor(y1 * n)) + 1):
        for tx in range(int(math.floor(x0 * n)), int(math.floor(x1 * n)) + 1):
            out.append((z, tx, ty))
    return out


SAMP = skia.SamplingOptions(skia.FilterMode.kLinear)


def _draw_level(canvas, view, style, z, alpha):
    paint = skia.Paint(AntiAlias=False)
    paint.setAlphaf(alpha)
    for (zz, tx, ty) in tiles_for(view, z=z):
        n = 2 ** zz
        im = tile_image(style, zz, tx, ty)
        x0, y0 = view.w2s(tx / n, ty / n)
        x1, y1 = view.w2s((tx + 1) / n, (ty + 1) / n)
        canvas.drawImageRect(im, skia.Rect(x0 - .35, y0 - .35, x1 + .35, y1 + .35), SAMP, paint)


def draw_base(canvas, view, style, alpha=1.0, maxz=12):
    """Smooth level-of-detail: the coarser tile level is always drawn and the finer one fades in as the
    camera zooms, so the map never 'pops' / blinks when the zoom crosses a tile level."""
    zf = clamp(view.z - 0.25, 0, maxz)
    z0 = int(math.floor(zf))
    frac = zf - z0
    _draw_level(canvas, view, style, z0, alpha)
    if z0 + 1 <= maxz and frac > 0.02:
        _draw_level(canvas, view, style, z0 + 1, alpha * smooth(frac))

# ---------------------------------------------------------------- layer base

class Layer:
    screen = False          # drawn after map post-fx (captions etc) if True
    z = 0

    def __init__(self, t0=0, t1=1e9):
        self.t0, self.t1 = t0, t1

    def active(self, t):
        return self.t0 <= t <= self.t1

    def draw(self, c, view, t):
        pass

# ---------------------------------------------------------------- shots

class Shot:
    """A map shot: base style + camera between t0 and t1.
    intro: 'cut' | 'zoomblur' (decaying radial blur) | 'whipblur' | 'fade'."""

    def __init__(self, t0, t1, cam, style='sat', intro='cut', intro_dur=0.3, intro_dir=(1, 0)):
        self.t0, self.t1, self.cam, self.style = t0, t1, cam, style
        self.intro, self.intro_dur, self.intro_dir = intro, intro_dur, intro_dir


class SceneShot:
    """Full-screen illustrated/photo background (e.g. a pub, office, beach)."""

    def __init__(self, t0, t1, image, push=0.03, blur_bg=0.0, intro='zoomblur', intro_dur=0.3):
        self.t0, self.t1 = t0, t1
        self.image = skia.Image.open(image) if isinstance(image, str) else image
        self.push, self.blur_bg = push, blur_bg
        self.intro, self.intro_dur = intro, intro_dur
        self.style = None
        self.cam = Camera([dict(t=t0, lon=0, lat=0, z=2)], drift=0)

    def draw_bg(self, c, t):
        im = self.image
        s = max(W / im.width(), H / im.height()) * (1 + self.push * clamp((t - self.t0) / max(.1, self.t1 - self.t0)))
        w, h = im.width() * s, im.height() * s
        p = skia.Paint()
        if self.blur_bg:
            p.setImageFilter(skia.ImageFilters.Blur(self.blur_bg, self.blur_bg))
        c.drawImageRect(im, skia.Rect((W - w) / 2, (H - h) / 2, (W + w) / 2, (H + h) / 2), SAMP, p)

# ---------------------------------------------------------------- 2.5D map plane

class PlaneWarp:
    """The map is a plane in 3D seen by a perspective camera: pitch tips the top of the plane away from the
    camera, roll turns the camera about its view axis. Map + map layers are rendered flat on an oversized canvas
    (only as big as the visible trapezoid needs) and then projected with one homography."""
    F = 2200.0

    def __init__(self, pitch, roll):
        self.th = math.radians(clamp(pitch, -60, 60))
        self.ro = math.radians(roll)

    def project(self, X, Y):
        c, s = math.cos(self.th), math.sin(self.th)
        d = self.F - Y * s
        x, y = self.F * X / d, self.F * Y * c / d
        cr, sr = math.cos(self.ro), math.sin(self.ro)
        return W / 2 + x * cr - y * sr, H / 2 + x * sr + y * cr

    def unproject(self, sx, sy):
        cr, sr = math.cos(self.ro), math.sin(self.ro)
        x, y = sx - W / 2, sy - H / 2
        x, y = x * cr + y * sr, -x * sr + y * cr
        c, s = math.cos(self.th), math.sin(self.th)
        Y = y * self.F / (self.F * c + y * s)
        X = x * (self.F - Y * s) / self.F
        return X, Y

    def extents(self, margin=60):
        pts = [self.unproject(x, y) for x, y in ((0, 0), (W, 0), (W, H), (0, H), (W / 2, 0), (0, H / 2), (W, H / 2))]
        l = max(-min(p[0] for p in pts), W / 2) + margin
        r = max(max(p[0] for p in pts), W / 2) + margin
        tp = max(-min(p[1] for p in pts), H / 2) + margin
        b = max(max(p[1] for p in pts), H / 2) + margin
        lim = 6500
        return min(l, lim), min(tp, lim), min(r, lim), min(b, lim)

    def warp(self, img, ext):
        l, tp, r, b = ext
        src = [skia.Point(0, 0), skia.Point(l + r, 0), skia.Point(l + r, tp + b), skia.Point(0, tp + b)]
        dst = [skia.Point(*self.project(X, Y)) for X, Y in ((-l, -tp), (r, -tp), (r, b), (-l, b))]
        m = skia.Matrix()
        m.setPolyToPoly(src, dst)
        # feather every edge of the oversized plane so a plane border can never show as a hard line
        fs = skia.Surface(int(l + r), int(tp + b))
        fc = fs.getCanvas()
        fc.drawImage(img, 0, 0)
        fw, fh = l + r, tp + b
        band = max(60.0, fh * 0.10)
        for (p0, p1) in (((0, 0), (0, band)), ((0, fh), (0, fh - band)), ((0, 0), (band, 0)), ((fw, 0), (fw - band, 0))):
            sh = skia.GradientShader.MakeLinear([skia.Point(*p0), skia.Point(*p1)],
                                                [skia.Color4f(0, 0, 0, 0).toColor(), skia.Color4f(0, 0, 0, 1).toColor()])
            fc.drawRect(skia.Rect(0, 0, fw, fh), skia.Paint(Shader=sh, BlendMode=skia.BlendMode.kDstIn))
        img = fs.makeImageSnapshot()
        surf = skia.Surface(W, H)
        c = surf.getCanvas()
        haze = skia.Color(58, 128, 148)
        c.drawPaint(skia.Paint(Color=haze))
        c.save()
        c.concat(m)
        mi = img.withDefaultMipmaps() if hasattr(img, 'withDefaultMipmaps') else img
        c.drawImage(mi, 0, 0, skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), skia.Paint())
        c.restore()
        # aerial perspective: the far part of the plane fades into a light atmospheric haze
        k = clamp(abs(math.degrees(self.th)) / 45.0)
        if k > 0.02:
            hz = skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, H * 0.30)],
                                                [skia.Color4f(58 / 255, 128 / 255, 148 / 255, 0.30 * k).toColor(),
                                                 skia.Color4f(58 / 255, 128 / 255, 148 / 255, 0).toColor()])
            c.drawRect(skia.Rect(-W, -H, 2 * W, H), skia.Paint(Shader=hz))
        return surf.makeImageSnapshot()

class SphereWarp:
    """The map lies on the real (curved) Earth. A perspective camera F px from the surface looks at the view centre,
    tipped by `pitch` (top of frame farther away) and turned by `roll`. Earth radius in px follows the zoom
    (R = S / (2 pi cos lat)), so wide shots become a globe with a curved horizon + atmosphere and close shots are
    almost flat. The map and all map layers are rendered flat (Mercator) on an oversized canvas covering every
    visible lon/lat, then sampled per pixel."""
    F = 2200.0
    STEP = 2              # ray grid at half resolution, coordinates upsampled (they are smooth)

    def __init__(self, view, pitch, roll, globe=False, Rmin=5200.0):
        self.view, self.globe = view, globe
        lon0, lat0 = geo.world_to_lonlat(view.x, view.y)
        self.lon0, self.lat0 = float(lon0), float(lat0)
        Rtrue = view.S / (2 * math.pi * max(0.05, math.cos(math.radians(self.lat0))))
        # default: the flat map is gently BENT over a big sphere (curved horizon, never a plane edge, no globe);
        # globe=True: real Earth geometry (wide shots become a globe)
        self.R = Rtrue if globe else max(Rtrue, Rmin)
        th, ro = math.radians(clamp(pitch, -70, 70)), math.radians(roll)
        # local frame at the tangent point: e (east), s (south), n (up)
        la, lo = math.radians(self.lat0), math.radians(self.lon0)
        n = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
        e = np.array([-math.sin(lo), math.cos(lo), 0.0])
        north = np.cross(n, e)
        sth = -north
        back = n * math.cos(th) + sth * math.sin(th)           # from target toward the camera
        cam = n * self.R + back * self.F                        # sphere centre at origin
        down = sth * math.cos(th) - n * math.sin(th)            # screen +y
        hs, ws = H // self.STEP, W // self.STEP
        ys, xs = np.mgrid[0:hs, 0:ws].astype(np.float32)
        u = (xs + 0.5) * self.STEP - W / 2
        v = (ys + 0.5) * self.STEP - H / 2
        cr, sr = math.cos(ro), math.sin(ro)
        u, v = u * cr + v * sr, -u * sr + v * cr
        d = (-back)[None, None] * self.F + e[None, None] * u[..., None] + down[None, None] * v[..., None]
        d /= np.linalg.norm(d, axis=-1, keepdims=True)
        bq = (d * cam).sum(-1)
        cq = float(cam @ cam) - self.R ** 2
        disc = bq * bq - cq
        hit = disc > 0
        tq = -bq - np.sqrt(np.maximum(disc, 0))
        hit &= tq > 0
        P = cam[None, None] + d * tq[..., None]
        P /= np.linalg.norm(P, axis=-1, keepdims=True)
        self.hit = hit
        # limb / atmosphere terms
        mu = np.clip(-(d * P).sum(-1), 0, 1)                       # cos of view angle on the surface
        self.rim = np.where(hit, (1 - mu) ** 3, 0.0)
        miss_d = np.sqrt(np.maximum(float(cam @ cam) - bq * bq, 0)) - self.R   # ray's closest approach above surface
        self.glow = np.where(hit, 0.0, np.exp(-np.maximum(miss_d, 0) / (self.R * 0.035 + 6)))
        if globe:
            lat = np.clip(np.degrees(np.arcsin(np.clip(P[..., 2], -1, 1))), -84.5, 84.5)
            lon = np.degrees(np.arctan2(P[..., 1], P[..., 0]))
            wx, wy = geo.lonlat_to_world(lon, lat)
            wx = view.x + ((wx - view.x + 0.5) % 1.0 - 0.5)
            self.cx = (wx - view.x) * view.S
            self.cy = (wy - view.y) * view.S
        else:
            # azimuthal-equidistant unbending: arc length from the tangent point = distance on the flat map
            cosc = np.clip((P * n).sum(-1), -1, 1)
            cang = np.arccos(cosc)
            tvec = P - n[None, None] * cosc[..., None]
            tn = np.linalg.norm(tvec, axis=-1)
            tn = np.where(tn < 1e-9, 1.0, tn)
            self.cx = self.R * cang * (tvec * e).sum(-1) / tn
            self.cy = self.R * cang * (tvec * sth).sum(-1) / tn

    def extents(self, margin=40, lim=7000):
        h = self.hit
        if not h.any():
            return W / 2, H / 2, W / 2, H / 2
        l = min(lim, max(W / 2, -self.cx[h].min() + margin))
        r = min(lim, max(W / 2, self.cx[h].max() + margin))
        tp = min(lim, max(H / 2, -self.cy[h].min() + margin))
        b = min(lim, max(H / 2, self.cy[h].max() + margin))
        return l, tp, r, b

    def warp(self, img, ext):
        from scipy import ndimage
        l, tp, r, b = ext
        arr = img.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3].astype(np.float32)
        px = np.clip(self.cx + l, 0, arr.shape[1] - 1)
        py = np.clip(self.cy + tp, 0, arr.shape[0] - 1)
        k = self.STEP
        px = ndimage.zoom(px, k, order=1)[:H, :W]
        py = ndimage.zoom(py, k, order=1)[:H, :W]
        out = np.empty((H, W, 3), np.float32)
        for ch in range(3):
            out[..., ch] = ndimage.map_coordinates(arr[..., ch], [py, px], order=1, mode='nearest')
        hit = ndimage.zoom(self.hit.astype(np.float32), k, order=1)[:H, :W]
        rim = ndimage.zoom(self.rim, k, order=1)[:H, :W]
        glow = ndimage.zoom(self.glow, k, order=1)[:H, :W]
        # space: deep navy vertical gradient + atmosphere glow hugging the limb
        yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        space = np.array([8, 22, 44], np.float32) * (1 - yy) + np.array([14, 40, 70], np.float32) * yy
        atm = np.array([120, 200, 235], np.float32)
        out = out * (1 - 0.55 * rim[..., None]) + atm * 0.55 * rim[..., None]
        bg = space + (atm - space) * (0.85 * glow[..., None])
        out = out * hit[..., None] + np.broadcast_to(bg, out.shape) * (1 - hit[..., None])
        out = np.dstack([np.clip(out, 0, 255).astype(np.uint8), np.full((H, W), 255, np.uint8)])
        return skia.Image.fromarray(np.ascontiguousarray(out), colorType=skia.kRGBA_8888_ColorType)

# ---------------------------------------------------------------- post fx

def radial_blur(img, amount, cx=W / 2, cy=H / 2, n=10):
    """Zoom blur: average of images scaled about (cx,cy) by up to (1+amount)."""
    surf = skia.Surface(W, H)
    c = surf.getCanvas()
    c.drawImage(img, 0, 0)
    for i in range(1, n):
        s = 1 + amount * i / (n - 1)
        p = skia.Paint()
        p.setAlphaf(1.0 / (i + 1))
        c.save()
        c.translate(cx, cy)
        c.scale(s, s)
        c.translate(-cx, -cy)
        c.drawImage(img, 0, 0, SAMP, p)
        c.restore()
    return surf.makeImageSnapshot()


def dir_blur(img, dx, dy, n=10):
    surf = skia.Surface(W, H)
    c = surf.getCanvas()
    c.drawImage(img, 0, 0)
    for i in range(1, n):
        f = i / (n - 1) - 0.5
        p = skia.Paint()
        p.setAlphaf(1.0 / (i + 1))
        c.drawImage(img, dx * f, dy * f, SAMP, p)
    return surf.makeImageSnapshot()


_vig = None


def vignette(c, strength=0.22):
    global _vig
    if _vig is None:
        shader = skia.GradientShader.MakeRadial(
            skia.Point(W / 2, H / 2), math.hypot(W, H) * 0.56,
            [skia.Color4f(0, 0, 0, 0).toColor(), skia.Color4f(0, 0, 0, 0).toColor(), skia.Color4f(0, 0, 0, 1).toColor()],
            [0.0, 0.55, 1.0])
        _vig = shader
    p = skia.Paint(Shader=_vig)
    p.setAlphaf(strength)
    c.drawRect(skia.Rect(0, 0, W, H), p)

# ---------------------------------------------------------------- video

class Video:
    def __init__(self, duration, shots, layers, vignette=0.22, grain=0.006):
        self.duration = duration
        self.shots = sorted(shots, key=lambda s: s.t0)
        self.layers = sorted(layers, key=lambda l: l.z)
        self.vig = vignette
        self.grain = grain
        self._rng = np.random.default_rng(7)

    def shot_at(self, t):
        cur = self.shots[0]
        for s in self.shots:
            if s.t0 <= t:
                cur = s
        return cur

    def view_at(self, t):
        return self.shot_at(t).cam.at(t)

    def frame(self, t):
        shot = self.shot_at(t)
        view = shot.cam.at(t)
        pitch, roll = (shot.cam.tilt(t) if isinstance(shot, Shot) and hasattr(shot.cam, 'tilt') else (0.0, 0.0))
        curved = isinstance(shot, Shot) and getattr(shot, 'curved', shot.style == 'ref')
        tilted = curved or abs(pitch) > 0.05 or abs(roll) > 0.05
        if tilted:
            if curved:
                globe = getattr(shot, 'globe', False)
                plane = SphereWarp(view, pitch, roll, globe=globe)
                if not globe:
                    # the map must ALWAYS fill the whole frame: no sky, no plane edge, nothing past the map's
                    # top/bottom -- ease the pitch down until it fits
                    for _ in range(12):
                        l_, tp_, r_, b_ = plane.extents(margin=0, lim=1e9)
                        ok = plane.hit.all() and tp_ < view.y * view.S - 4 and b_ < (1 - view.y) * view.S - 4
                        if ok or abs(pitch) < 0.5:
                            break
                        pitch *= 0.8
                        plane = SphereWarp(view, pitch, roll, globe=False)
            else:
                plane = PlaneWarp(pitch, roll)
            l, tp, r, b = plane.extents()
            view.ext = (l, tp, r, b)
            surf = skia.Surface(int(l + r), int(tp + b))
            c = surf.getCanvas()
            c.clear(skia.Color(12, 40, 60))
            c.translate(l - W / 2, tp - H / 2)
        else:
            surf = skia.Surface(W, H)
            c = surf.getCanvas()
            c.clear(skia.ColorBLACK)
        if hasattr(shot, 'draw_bg'):
            shot.draw_bg(c, t)
        else:
            draw_base(c, view, shot.style)
            if getattr(shot, 'lift', None) is not None:
                k = shot.lift(t)
                if k > 0.01:
                    from .terrain import terrain_warp
                    base = terrain_warp(surf.makeImageSnapshot(), view, k, getattr(shot, 'lift_mask', None))
                    c.drawImage(base, 0, 0)
            # cross-dissolve to the next shot's style if it changes style w/ 'fade'
        for l in self.layers:
            if not l.screen and l.active(t) and getattr(l, 'shot_ok', lambda s: True)(shot):
                l.draw(c, view, t)
        img = surf.makeImageSnapshot()
        if tilted:
            img = plane.warp(img, view.ext)

        # --- camera motion blur (velocity-driven) ---
        dt = 1 / FPS
        if not isinstance(shot, SceneShot) and t - dt >= shot.t0:
            v0 = shot.cam.at(t - dt * 0.5)
            v1 = shot.cam.at(t + dt * 0.5) if t + dt * 0.5 < shot.t1 else view
            dz = (v1.z - v0.z)
            dx = (v1.x - v0.x) * view.S
            dy = (v1.y - v0.y) * view.S
            zb = abs(2 ** dz - 1)
            if zb > 0.035:
                img = radial_blur(img, min(0.12, (zb - 0.03) * 0.8) * (1 if dz > 0 else -0.7))
            if math.hypot(dx, dy) > 40:
                k = 0.3
                img = dir_blur(img, clamp(dx * k, -70, 70), clamp(dy * k, -70, 70))
        # --- shot intro effects ---
        if shot.intro != 'cut' and t < shot.t0 + shot.intro_dur:
            x = 1 - (t - shot.t0) / shot.intro_dur
            if shot.intro == 'zoomblur':
                surf2 = skia.Surface(W, H)
                c2 = surf2.getCanvas()
                s = 1 + 0.25 * x * x
                c2.translate(W / 2, H / 2); c2.scale(s, s); c2.translate(-W / 2, -H / 2)
                c2.drawImage(img, 0, 0, SAMP, skia.Paint())
                img = radial_blur(surf2.makeImageSnapshot(), 0.22 * x * x)
            elif shot.intro == 'whipblur':
                dx, dy = shot.intro_dir
                img = dir_blur(img, -dx * 180 * x * x, -dy * 180 * x * x)
            elif shot.intro == 'fade':
                pass

        surf = skia.Surface(W, H)
        c = surf.getCanvas()
        c.drawImage(img, 0, 0)
        if shot.intro == 'fade' and t < shot.t0 + shot.intro_dur:
            p = skia.Paint(Color=skia.ColorBLACK)
            p.setAlphaf(1 - (t - shot.t0) / shot.intro_dur)
            c.drawRect(skia.Rect(0, 0, W, H), p)
        if self.vig:
            vignette(c, self.vig)
        for l in self.layers:
            if l.screen and l.active(t):
                l.draw(c, view, t)
        arr = surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]
        if self.grain:
            g = self._rng.normal(0, 255 * self.grain, (H // 2, W // 2, 1)).astype(np.float32)
            g = np.repeat(np.repeat(g, 2, 0), 2, 1)
            arr = np.clip(arr.astype(np.float32) + g, 0, 255).astype(np.uint8)
        return arr

    # ---------------- output
    def render(self, out, f0=0, f1=None, crf=17):
        f1 = int(self.duration * FPS) if f1 is None else f1
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                              '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf),
                              '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        for f in range(f0, f1):
            p.stdin.write(self.frame(f / FPS).tobytes())
            if f % 30 == 0:
                print(f'{out}: frame {f}/{f1}', flush=True)
        p.stdin.close()
        p.wait()

    def still(self, t, path, scale=0.5):
        from PIL import Image
        im = Image.fromarray(self.frame(t))
        if scale != 1:
            im = im.resize((int(W * scale), int(H * scale)), Image.LANCZOS)
        im.save(path)

    def prefetch(self, step=0.1):
        """Touch every tile the cameras will need (parallel), so rendering is not network bound."""
        import concurrent.futures as cf
        need = set()
        for s in self.shots:
            if hasattr(s, 'draw_bg'):
                continue
            t = s.t0
            while t <= s.t1:
                v = s.cam.at(t)
                for k in tiles_for(v):
                    need.add((s.style,) + k)
                t += step
        print('prefetch tiles:', len(need), flush=True)
        with cf.ThreadPoolExecutor(8) as ex:
            list(ex.map(lambda k: basemap.tile(*k), sorted(need)))


def main(video, argv=None):
    """CLI: python scene.py stills t1,t2,... | render out.mp4 [f0 f1] | prefetch"""
    argv = argv or sys.argv[1:]
    cmd = argv[0] if argv else 'stills'
    if cmd == 'prefetch':
        video.prefetch()
    elif cmd == 'stills':
        ts = [float(x) for x in argv[1].split(',')]
        out = argv[2] if len(argv) > 2 else 'stills'
        os.makedirs(out, exist_ok=True)
        for t in ts:
            video.still(t, os.path.join(out, f'{t:06.2f}.jpg'))
            print('still', t, flush=True)
    elif cmd == 'render':
        out = argv[1]
        f0 = int(argv[2]) if len(argv) > 2 else 0
        f1 = int(argv[3]) if len(argv) > 3 else None
        video.render(out, f0, f1)

"""2.5D clouds: volumetric-looking cloud sprites, clouds at altitude over the map (parallax, the
camera flies through them), storm-cloud frames around the map, and cloud-wipe transitions.

Depth model (After-Effects style 2.5D): the camera's distance to the ground is D = 2**-z.
An object at altitude A = 2**-z_alt is at distance D - A, so it is magnified by m = D / (D - A)
relative to the ground. When the camera zooms in (D shrinks toward A) the object grows faster
than the map and slides outward from the centre -> it rushes past the camera.
"""
import math, os, functools
import numpy as np
import skia
from scipy import ndimage
from .render import Layer, W, H, rgba, clamp, smooth, ease_io, SAMP
from . import geo

CACHE = os.path.join(os.path.dirname(__file__), '..', 'cache', 'clouds')

PALETTES = {
    # lit, mid, shadow
    'white': ('#ffffff', '#dfe6ec', '#8d9eac'),
    'storm': ('#7d8a96', '#56626e', '#262e37'),
    'grey':  ('#c9d2da', '#9aa6b1', '#56616c'),
}


def _fbm(n, seed, octaves=6, base=4):
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        k = base * 2 ** o
        g = rng.random((k + 3, k + 3)).astype(np.float32)
        up = ndimage.zoom(g, n / k, order=3)[:n, :n]
        out += amp * up
        tot += amp
        amp *= 0.5
    out /= tot
    return (out - out.min()) / (out.max() - out.min() + 1e-6)


def _shift(a, dx, dy):
    return ndimage.shift(a, (dy, dx), order=1, mode='constant', cval=0.0)


@functools.lru_cache(None)
def sprite(kind='white', seed=0, n=640):
    """Cumulus-like sprite: many soft puffs (cauliflower), fBm detail, wispy edges and
    multi-scale self-shadowing from a top-left sun. Cached as PNG, returned as skia.Image."""
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, f'v4_{kind}_{seed}_{n}.png')
    if not os.path.exists(path):
        from PIL import Image
        rng = np.random.default_rng(seed + 11)
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n
        D = np.zeros((n, n), np.float32)
        cores = [(0.5 + rng.normal(0, 0.08), 0.56 + rng.normal(0, 0.04)) for _ in range(rng.integers(2, 5))]
        for i in range(rng.integers(140, 220)):
            cx, cy = cores[i % len(cores)]
            r = float(np.clip(rng.lognormal(-2.9, 0.5), 0.015, 0.10))
            px = cx + rng.normal(0, 0.10)
            py = cy - abs(rng.normal(0, 0.09)) + r * 0.3       # puffs pile upward, flat-ish base
            d2 = ((xx - px) ** 2 + (yy - py) ** 2) / (r * r)
            D += np.exp(-d2 * 1.6) * (0.6 + 0.4 * rng.random())
        base = 0.68 + 0.06 * rng.normal()
        D *= np.clip(1 - (yy - base) / 0.10, 0, 1)            # flat-ish bottom
        D = D / (D.max() + 1e-6)
        f1 = _fbm(n, seed, 7, 6)
        f2 = _fbm(n, seed + 99, 6, 24)
        Dd = np.clip(D * (0.55 + 0.9 * f1) + (f2 - 0.5) * 0.45 * D, 0, None)
        alpha = np.clip((Dd - 0.16) / 0.35, 0, 1)
        alpha = alpha * alpha * (3 - 2 * alpha)
        # self-shadowing: compare density with density toward the sun at several scales
        sh = np.zeros_like(Dd)
        for r_, wgt in ((n / 220, 1.6), (n / 90, 1.2), (n / 35, 0.6)):
            b = ndimage.gaussian_filter(Dd, r_)
            sh += (b - _shift(b, r_ * 1.2, r_ * 1.6)) * wgt     # sun upper-left -> sample up-left
        light = np.clip(0.50 + sh * 3.0, 0, 1)
        light = light - 0.14 * np.clip((yy - 0.40) / 0.4, 0, 1) * alpha      # darker undersides
        light = np.clip(light + 0.18 * (1 - alpha), 0, 1)       # thin edges glow (backlit)
        light = np.clip(light + (f2 - 0.5) * 0.12, 0, 1)
        lit, mid, shc = [np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) for c in PALETTES[kind]]
        L = light[..., None]
        col = np.where(L > 0.5, mid + (lit - mid) * ((L - 0.5) * 2), shc + (mid - shc) * (L * 2))
        img = np.dstack([col, alpha * 255]).clip(0, 255).astype(np.uint8)
        ys, xs = np.nonzero(alpha > 0.01)
        img = img[max(0, ys.min() - 4):ys.max() + 5, max(0, xs.min() - 4):xs.max() + 5]
        Image.fromarray(img).save(path)
    return skia.Image.open(path)


def magnification(view_z, alt_z):
    D, A = 2.0 ** -view_z, 2.0 ** -alt_z
    if D <= A * 1.0001:
        return None
    return D / (D - A)


def project(view, wx, wy, alt_z):
    """screen position + magnification of a point at altitude alt_z above world (wx, wy)."""
    m = magnification(view.z, alt_z)
    if m is None:
        return None
    sx = (wx - view.x) * view.S * m + W / 2 + view.sx
    sy = (wy - view.y) * view.S * m + H / 2 + view.sy
    return sx, sy, m


class CloudField(Layer):
    """Clouds floating at altitude over a region of the map.
    region: (lon0, lon1, lat0, lat1); n clouds; size = cloud width in degrees of longitude;
    alt_z: altitude as a zoom level (camera at zoom > alt_z has passed through them).
    shadows: draw soft cloud shadows on the ground. wind: deg/s eastward drift."""
    z = 90

    def __init__(self, region, t0, t1=1e9, n=14, size=12.0, alt_z=(5.0, 6.5), kind='white', seed=1,
                 opacity=0.92, shadows=True, wind=0.25, fade=0.4):
        super().__init__(t0, t1)
        rng = np.random.default_rng(seed)
        lon0, lon1, lat0, lat1 = region
        self.clouds = []
        for i in range(n):
            lon, lat = rng.uniform(lon0, lon1), rng.uniform(lat0, lat1)
            wx, wy = geo.W(lon, lat)
            s = size * rng.uniform(0.6, 1.4) / 360.0
            az = rng.uniform(*alt_z) if isinstance(alt_z, tuple) else alt_z
            self.clouds.append(dict(wx=wx, wy=wy, s=s, az=az, seed=int(rng.integers(0, 8)),
                                    flip=bool(rng.integers(0, 2)), rot=rng.uniform(-8, 8)))
        self.clouds.sort(key=lambda c: -c['az'])     # far (high zoom alt = low) first
        self.kind, self.opacity, self.shadows, self.wind, self.fade = kind, opacity, shadows, wind, fade

    def draw(self, c, view, t):
        a0 = min(clamp((t - self.t0) / self.fade), clamp((self.t1 - t) / self.fade)) if self.fade else 1
        if a0 <= 0:
            return
        drift = (t - self.t0) * self.wind / 360.0
        if self.shadows:
            for cl in self.clouds:
                im = sprite(self.kind, cl['seed'])
                x, y = view.w2s(cl['wx'] + drift + 0.004 * cl['s'] * 50, cl['wy'] + 0.002)
                w = cl['s'] * view.S
                if w < 4 or w > 6 * W:
                    continue
                h = w * im.height() / im.width()
                p = skia.Paint(AntiAlias=True)
                p.setColorFilter(skia.ColorFilters.Blend(skia.Color4f(0, 0, 0, 1).toColor(), skia.BlendMode.kSrcIn))
                p.setAlphaf(0.18 * a0)
                p.setImageFilter(skia.ImageFilters.Blur(w * 0.03, w * 0.03))
                c.drawImageRect(im, skia.Rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2), SAMP, p)
        for cl in self.clouds:
            pr = project(view, cl['wx'] + drift, cl['wy'], cl['az'])
            if pr is None:
                continue
            x, y, m = pr
            # passing through the camera: fade out as it gets very close
            a = a0 * self.opacity * clamp((7.0 - m) / 3.0)
            if a <= 0.01:
                continue
            w = cl['s'] * view.S * m
            if w < 6:
                continue
            im = sprite(self.kind, cl['seed'])
            h = w * im.height() / im.width()
            if x + w / 2 < -50 or x - w / 2 > W + 50 or y + h / 2 < -50 or y - h / 2 > H + 50:
                continue
            p = skia.Paint(AntiAlias=True)
            p.setAlphaf(a)
            if m > 2.2:   # out-of-focus when very close to the lens
                b = (m - 2.2) * w * 0.004
                p.setImageFilter(skia.ImageFilters.Blur(b, b))
            c.save()
            c.translate(x, y)
            c.rotate(cl['rot'])
            if cl['flip']:
                c.scale(-1, 1)
            c.drawImageRect(im, skia.Rect(-w / 2, -h / 2, w / 2, h / 2), SAMP, p)
            c.restore()


class CloudFrame(Layer):
    """Ring of (storm) clouds around the screen edges, map visible in the middle (v07 style).
    Rolls in by scaling down from huge (camera rising out of them), churns slowly, rolls out."""
    screen = True
    z = 95

    def __init__(self, t0, t1, kind='storm', hole=(0.42, 0.36), center=(0.5, 0.42), n=26, seed=3, roll=0.7):
        super().__init__(t0, t1)
        rng = np.random.default_rng(seed)
        self.puffs = []
        for i in range(n):
            ang = 2 * math.pi * i / n + rng.normal(0, 0.12)
            rr = rng.uniform(1.05, 1.6)
            self.puffs.append(dict(ang=ang, rr=rr, s=rng.uniform(0.55, 0.95), seed=int(rng.integers(0, 8)),
                                   spin=rng.normal(0, 0.03), flip=bool(rng.integers(0, 2))))
        self.kind, self.hole, self.center, self.roll = kind, hole, center, roll

    def draw(self, c, view, t):
        k_in = ease_io((t - self.t0) / self.roll, 3)
        k_out = ease_io((self.t1 - t) / self.roll, 3)
        k = min(k_in, k_out)
        if k <= 0:
            return
        cx, cy = self.center[0] * W, self.center[1] * H
        hx, hy = self.hole[0] * W, self.hole[1] * H
        # dark haze behind the puffs
        haze = skia.Paint(AntiAlias=True)
        g = skia.GradientShader.MakeRadial(skia.Point(cx, cy), max(hx, hy) * 2.2,
                                           [skia.Color4f(0, 0, 0, 0).toColor(), skia.Color4f(0, 0, 0, 0).toColor(),
                                            rgba(PALETTES[self.kind][2], 0.85).toColor()], [0, 0.45, 1])
        haze.setShader(g)
        haze.setAlphaf(k)
        c.drawRect(skia.Rect(0, 0, W, H), haze)
        grow = 1 + 2.5 * (1 - k)           # rolling in from outside the camera
        for p in self.puffs:
            ang = p['ang'] + p['spin'] * (t - self.t0)
            r = p['rr'] * grow
            x = cx + math.cos(ang) * hx * r
            y = cy + math.sin(ang) * hy * r
            w = W * p['s'] * (1 + 0.6 * (1 - k))
            im = sprite(self.kind, p['seed'])
            h = w * im.height() / im.width()
            pp = skia.Paint(AntiAlias=True)
            pp.setAlphaf(0.95 * k)
            c.save(); c.translate(x, y)
            if p['flip']:
                c.scale(-1, 1)
            c.drawImageRect(im, skia.Rect(-w / 2, -h / 2, w / 2, h / 2), SAMP, pp)
            c.restore()


class CloudWipe(Layer):
    """Fly-through cloud transition: cloud banks rush toward the camera, fully cover the frame at
    t_mid (cut the shot there), then part and fly past to reveal the next shot."""
    screen = True
    z = 98

    def __init__(self, t_mid, dur=1.1, kind='white', seed=5, n=22):
        super().__init__(t_mid - dur / 2, t_mid + dur / 2)
        self.t_mid, self.dur, self.kind = t_mid, dur, kind
        rng = np.random.default_rng(seed)
        self.puffs = [dict(x=rng.uniform(-0.2, 1.2), y=rng.uniform(-0.1, 1.1), d=rng.uniform(0, 1),
                           seed=int(rng.integers(0, 8)), flip=bool(rng.integers(0, 2))) for _ in range(n)]

    def draw(self, c, view, t):
        u = (t - self.t0) / self.dur            # 0..1
        cover = math.sin(math.pi * clamp(u)) ** 0.7
        # each puff: depth d; it approaches the camera: scale grows exponentially over the transition
        for p in sorted(self.puffs, key=lambda p: p['d']):
            ph = clamp(u * 1.0 + p['d'] * 0.5 - 0.25)
            s = 0.5 * 2 ** (ph * 3.2)
            ox, oy = (p['x'] - 0.5) * W, (p['y'] - 0.5) * H
            x, y = W / 2 + ox * s, H / 2 + oy * s
            w = W * 0.9 * s
            im = sprite(self.kind, p['seed'])
            h = w * im.height() / im.width()
            a = cover * clamp((5.5 - s) / 2.5)
            if a <= 0.01:
                continue
            pp = skia.Paint(AntiAlias=True)
            pp.setAlphaf(a)
            if s > 2:
                pp.setImageFilter(skia.ImageFilters.Blur((s - 2) * 6, (s - 2) * 6))
            c.save(); c.translate(x, y)
            if p['flip']:
                c.scale(-1, 1)
            c.drawImageRect(im, skia.Rect(-w / 2, -h / 2, w / 2, h / 2), SAMP, pp)
            c.restore()
        # soft veil so the frame is fully covered at the midpoint (hides the cut)
        veil = smooth(1 - abs(u - 0.5) / 0.22)
        if veil > 0:
            col = PALETTES[self.kind][1]
            c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Color4f=rgba(col, veil)))

"""Earth cross-section (cut in half, showing crust / mantle / outer core / inner core) and a 2.5D tunnel
fly-through, for the "dig through the Earth" video. Both are shot classes with draw_bg()."""
import math, functools
import numpy as np
import skia
from scipy import ndimage
from .render import W, H, rgba, clamp, smooth, ease_io, Camera, SAMP
from . import geo

# radii as fraction of Earth radius (6371 km)
LAYERS = [  # (outer r, inner colour, outer colour, name)
    (1.000, '#7a5a3a', '#5e4630', 'Crust'),
    (0.985, '#d8542a', '#a8321e', 'Mantle'),
    (0.546, '#ffa12e', '#f0701e', 'Outer core'),
    (0.192, '#fff7c8', '#ffd24a', 'Inner core'),
]


@functools.lru_cache(None)
def _noise(n, seed):
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n), np.float32)
    for o, amp in ((8, 0.5), (32, 0.3), (128, 0.2)):
        g = rng.random((o, o)).astype(np.float32)
        out += amp * ndimage.zoom(g, n / o, order=3)[:n, :n]
    return (out - out.min()) / (out.max() - out.min())


@functools.lru_cache(None)
def cut_disc(R):
    """RGBA image of the cut face: concentric layers with radial gradients, molten texture and glow."""
    n = 2 * R + 4
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    r = np.hypot(xx - n / 2, yy - n / 2) / R
    nz = _noise(n, 3)
    img = np.zeros((n, n, 4), np.float32)
    bounds = [l[0] for l in LAYERS] + [0.0]
    for i, (ro, cin, cout, _) in enumerate(LAYERS):
        ri = bounds[i + 1]
        m = (r <= ro) & (r > ri)
        u = np.clip((r - ri) / max(1e-6, ro - ri), 0, 1)[..., None]
        c_in = np.array([int(cin[j:j + 2], 16) for j in (1, 3, 5)], np.float32)
        c_out = np.array([int(cout[j:j + 2], 16) for j in (1, 3, 5)], np.float32)
        col = c_in * (1 - u) + c_out * u
        col = col * (0.86 + 0.28 * nz[..., None])
        img[m, :3] = col[m]
        img[m, 3] = 255
    # thin bright boundaries
    for ro, *_ in LAYERS[1:]:
        edge = np.exp(-((r - ro) * R / 2.0) ** 2)
        img[..., :3] = np.clip(img[..., :3] + edge[..., None] * 40, 0, 255)
    # inner core glow
    glow = np.exp(-(r / 0.30) ** 2)
    img[..., :3] = np.clip(img[..., :3] + glow[..., None] * np.array([90, 70, 20]), 0, 255)
    aa = np.clip((1.0 - r) * R + 0.5, 0, 1)
    img[..., 3] = img[..., 3] * aa
    return skia.Image.fromarray(np.ascontiguousarray(img.astype(np.uint8)), colorType=skia.ColorType.kRGBA_8888_ColorType)


def _bg(c):
    bg = skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, H)],
                                        [rgba('#0b5a40').toColor(), rgba('#11505a').toColor(), rgba('#0c2b45').toColor()],
                                        [0.0, 0.45, 1.0])
    c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=bg))


class EarthCutShot:
    """Half-Earth cross-section. The hole runs along `angle` (deg, 90 = vertical) through the centre.
    cam keys: dict(t, zoom, cx, cy) -> magnification and focus point (screen fractions of the disc)."""

    def __init__(self, t0, t1, R=430, cy=H * 0.47, intro='zoomblur', intro_dur=0.3, keys=None, half=True, lonlat=(-74, 40)):
        self.t0, self.t1, self.R, self.cy = t0, t1, R, cy
        self.half, self.lonlat = half, lonlat
        self.intro, self.intro_dur, self.intro_dir = intro, intro_dur, (0, 1)
        self.keys = keys or [dict(t=t0, zoom=1.0, fx=0.0, fy=0.0)]
        self.style = None
        self.cam = Camera([dict(t=t0, lon=0, lat=0, z=2)], drift=0)

    def view_params(self, t):
        ks = self.keys
        cur = ks[0]
        for k in ks[1:]:
            if t < k['t']:
                break
            x = (t - k['t']) / k.get('dur', 1.0)
            if x < 1:
                e = ease_io(x, 3)
                return {q: cur[q] + (k[q] - cur[q]) * e for q in ('zoom', 'fx', 'fy')}
            cur = k
        return cur

    def to_screen(self, rx, ry, t):
        """disc coords (-1..1, y up) -> screen."""
        vp = self.view_params(t)
        z = vp['zoom']
        return (W / 2 + (rx - vp['fx']) * self.R * z, self.cy - (ry - vp['fy']) * self.R * z)

    def draw_bg(self, c, t):
        _bg(c)
        vp = self.view_params(t)
        z = vp['zoom']
        cx, cy = self.to_screen(0, 0, t)
        R = self.R * z
        # atmosphere glow + outer rim (the surface seen edge-on)
        g = skia.Paint(AntiAlias=True, Color4f=rgba('#7fe3ff', 0.5))
        g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, R * 0.06))
        c.drawCircle(cx, cy, R * 1.01, g)
        img = cut_disc(self.R)
        dst = skia.Rect(cx - R - 2 * z, cy - R - 2 * z, cx + R + 2 * z, cy + R + 2 * z)
        if self.half:
            # left half: the real satellite globe (3D), right half: the cut face showing the layers
            sph = _sphere(self.lonlat, self.R)
            c.save(); c.clipRect(skia.Rect(0, 0, cx, H)); c.drawImageRect(sph, dst, SAMP, skia.Paint(AntiAlias=True)); c.restore()
            c.save(); c.clipRect(skia.Rect(cx, 0, W, H)); c.drawImageRect(img, dst, SAMP, skia.Paint(AntiAlias=True)); c.restore()
            # thin shadow line along the cut
            sl = skia.Paint(AntiAlias=True, Color4f=rgba('#000000', 0.35), Style=skia.Paint.kStroke_Style, StrokeWidth=max(2, R * 0.012))
            sl.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, R * 0.01))
            pth = skia.Path(); pth.moveTo(cx, cy - R); pth.lineTo(cx, cy + R); c.drawPath(pth, sl)
        else:
            c.drawImageRect(img, dst, SAMP, skia.Paint(AntiAlias=True))
        # surface band (soil + grass) on the cut face rim
        band = skia.Paint(AntiAlias=True, Color4f=rgba('#5d8a3a'), Style=skia.Paint.kStroke_Style, StrokeWidth=max(2, R * 0.010))
        if self.half:
            c.save(); c.clipRect(skia.Rect(cx, 0, W, H))
        c.drawCircle(cx, cy, R * 0.995, band)
        if self.half:
            c.restore()
        if self.half:
            return
        # thin blue/green surface rim
        rim = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=max(3, R * 0.018))
        rim.setShader(skia.GradientShader.MakeSweep(cx, cy, [rgba('#2f7fa8').toColor(), rgba('#4c8f3a').toColor(),
                                                             rgba('#2f7fa8').toColor(), rgba('#c9b37a').toColor(),
                                                             rgba('#2f7fa8').toColor()]))
        c.drawCircle(cx, cy, R * 0.995, rim)


class Tunnel:
    """Screen layer drawn as a full-screen 2.5D tunnel through the Earth: rings rush toward the camera.
    progress(t) 0..1 = depth (surface -> core -> other side). Colour follows the layer at that depth."""

    def __init__(self, t0, t1):
        self.t0, self.t1 = t0, t1
        self.style = None
        self.intro, self.intro_dur, self.intro_dir = 'zoomblur', 0.25, (0, 1)
        self.cam = Camera([dict(t=t0, lon=0, lat=0, z=2)], drift=0)

    @staticmethod
    def depth_color(d):
        """d = distance from centre / R (1 surface .. 0 centre)."""
        d = abs(d)
        for i, (ro, cin, cout, _) in enumerate(LAYERS):
            ri = LAYERS[i + 1][0] if i + 1 < len(LAYERS) else 0
            if ri <= d <= ro:
                u = (d - ri) / max(1e-6, ro - ri)
                a = np.array([int(cin[j:j + 2], 16) for j in (1, 3, 5)]); b = np.array([int(cout[j:j + 2], 16) for j in (1, 3, 5)])
                col = a * (1 - u) + b * u
                return '#%02x%02x%02x' % tuple(int(v) for v in col)
        return '#fff7c8'

    def draw_bg(self, c, t):
        u = clamp((t - self.t0) / (self.t1 - self.t0))
        d_mid = 1 - 2 * u                         # surface (1) -> centre (0) -> other side (-1)
        c.clear(rgba(self.depth_color(d_mid)).toColor())
        speed = 7.0
        for i in range(1, 27):
            zz = (i - (t * speed) % 1) / 26.0      # 0 near .. 1 far (near drawn first, far on top)
            rr = 0.06 + 1.9 * (1 - zz) ** 2.4
            depth = d_mid - 0.06 * (1 - zz)
            col = self.depth_color(depth)
            shade = (0.35 + 0.65 * (1 - zz)) * (0.80 if (i + int(t * speed)) % 2 else 1.0)
            base = np.array([int(col[j:j + 2], 16) for j in (1, 3, 5)]) / 255 * shade
            p = skia.Paint(AntiAlias=True)
            p.setShader(skia.GradientShader.MakeRadial(skia.Point(W / 2, H * 0.46), max(1, rr * W),
                        [skia.Color4f(*(base * 0.55), 1).toColor(), skia.Color4f(*base, 1).toColor()], [0.55, 1.0]))
            c.drawCircle(W / 2, H * 0.46, rr * W, p)
            # rocky texture spots on each ring
            rng = np.random.default_rng(i + int(t * speed) * 31)
            for _ in range(14):
                ang = rng.uniform(0, 2 * np.pi)
                rad = rr * W * rng.uniform(0.75, 0.98)
                c.drawCircle(W / 2 + math.cos(ang) * rad, H * 0.46 + math.sin(ang) * rad,
                             max(2, rr * W * rng.uniform(0.02, 0.06)),
                             skia.Paint(AntiAlias=True, Color4f=skia.Color4f(*(base * 0.6), 0.7)))
            lp = skia.Paint(AntiAlias=True, Color4f=rgba('#000000', 0.18 * (1 - zz)), Style=skia.Paint.kStroke_Style,
                            StrokeWidth=3 + 10 * (1 - zz))
            c.drawCircle(W / 2, H * 0.46, rr * W, lp)
        # hot glow at the end of the tunnel near the core
        heat = clamp(1 - abs(d_mid) / 0.6)
        if heat > 0:
            gp = skia.Paint(AntiAlias=True, Color4f=rgba('#fff2b0', 0.8 * heat))
            gp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 90))
            c.drawCircle(W / 2, H * 0.46, 160, gp)
        # light at the end (other side) when nearly through
        if u > 0.8:
            lp = skia.Paint(AntiAlias=True, Color4f=rgba('#bfe9ff', (u - 0.8) / 0.2))
            lp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 60))
            c.drawCircle(W / 2, H * 0.46, 120 + 900 * (u - 0.8) ** 2, lp)


@functools.lru_cache(None)
def _sphere(lonlat, R):
    from .globe import GlobeShot, GlobeView
    gs = GlobeShot(0, 1, None)
    return gs._render_sphere(GlobeView(lonlat[0], lonlat[1], R))

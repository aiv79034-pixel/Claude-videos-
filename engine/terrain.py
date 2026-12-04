"""2.5D raised terrain: real elevation (public Terrarium tiles, Mapzen/AWS open data) lifts the map image so
mountains stand up from the map (oblique look, lit slopes, dark side walls). lift k animates: 0 = flat map.

Usage: give a Shot a `lift` callable: shot.lift = lambda t: k (pixels per km of height at zoom z_ref),
optionally shot.lift_zref. Video.frame applies terrain_warp() to the map layer image.
"""
import os, math, functools, urllib.request, threading
import numpy as np
from PIL import Image
from scipy import ndimage
import skia
from .render import W, H, clamp

CACHE = os.path.join(os.path.dirname(__file__), '..', 'cache', 'terrain')
URL = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'
_lock = threading.Lock()


@functools.lru_cache(maxsize=2048)
def height_tile(z, x, y):
    n = 2 ** z
    x %= n
    if y < 0 or y >= n:
        return np.zeros((256, 256), np.float32)
    p = os.path.join(CACHE, str(z), str(x), f'{y}.png')
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        for att in range(4):
            try:
                data = urllib.request.urlopen(URL.format(z=z, x=x, y=y), timeout=30).read()
                tmp = f'{p}.{os.getpid()}.{threading.get_ident()}.tmp'
                with open(tmp, 'wb') as f:
                    f.write(data)
                os.replace(tmp, p)
                break
            except Exception:
                if att == 3:
                    return np.zeros((256, 256), np.float32)
    a = np.asarray(Image.open(p).convert('RGB')).astype(np.float32)
    h = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
    return np.maximum(h, 0)          # sea = 0


def height_screen(view, scale=0.5, zmax=9, z=None):
    """height (m) for each screen pixel at `scale` resolution (z = fixed elevation tile level if given)."""
    w, h = int(W * scale), int(H * scale)
    if z is None:
        z = int(clamp(math.ceil(view.z - 0.5), 0, zmax))
    n = 2 ** z
    xs = (np.arange(w) + 0.5) / scale
    ys = (np.arange(h) + 0.5) / scale
    wx = (xs - W / 2 - view.sx) / view.S + view.x
    wy = (ys - H / 2 - view.sy) / view.S + view.y
    tx0, tx1 = int(math.floor(wx.min() * n)), int(math.floor(wx.max() * n))
    ty0, ty1 = int(math.floor(wy.min() * n)), int(math.floor(wy.max() * n))
    mosaic = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256), np.float32)
    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            mosaic[(ty - ty0) * 256:(ty - ty0 + 1) * 256, (tx - tx0) * 256:(tx - tx0 + 1) * 256] = height_tile(z, tx, ty)
    px = (wx * n - tx0) * 256 - 0.5
    py = (wy * n - ty0) * 256 - 0.5
    PY, PX = np.meshgrid(py, px, indexing='ij')
    return ndimage.map_coordinates(mosaic, [PY, PX], order=1, mode='nearest')


def terrain_warp(img, view, k, mask_fn=None, scale=0.5):
    """img: skia.Image (W x H). k = lift in screen px per 1000 m. Returns a new skia.Image."""
    if k <= 0.01:
        return img
    arr = img.toarray(colorType=skia.kRGBA_8888_ColorType).astype(np.float32)
    hs = height_screen(view, scale)
    hs = ndimage.gaussian_filter(hs, 2.2)
    if mask_fn is not None:
        hs = hs * mask_fn(view, hs.shape, scale)
    lift = hs / 1000.0 * k * scale          # lift in low-res pixels
    # keep it a height-field (no fold-over): limit how fast lift may grow toward the viewer (downward rows)
    for _ in range(2):
        g = np.diff(lift, axis=0, prepend=lift[:1])
        lift = np.where(g > 0.85, np.roll(lift, 1, axis=0) + 0.85, lift)
    hh, ww = lift.shape
    Y, X = np.mgrid[0:hh, 0:ww].astype(np.float32)
    # inverse warp by fixed-point iteration: a pixel at screen row y shows the ground at ys where ys - lift(ys) = y
    ys = Y.copy()
    for _ in range(6):
        ys = Y + ndimage.map_coordinates(lift, [np.clip(ys, 0, hh - 1), X], order=1, mode='nearest')
    ys = np.clip(ys, 0, hh - 1)
    # side walls: where the source row jumps a lot between neighbouring screen rows we are looking at a cliff face
    dys = np.diff(ys, axis=0, prepend=ys[:1])
    wall = np.clip((dys - 1.0) / 2.5, 0, 1)
    # slope lighting from the north-west, computed on the lifted surface
    lh = ndimage.map_coordinates(lift, [ys, X], order=1, mode='nearest')
    hsm = ndimage.gaussian_filter(hs, 1.2)
    px_m = 40075000 / (256 * 2 ** view.z) / scale      # metres per low-res pixel (equator approx)
    gy, gx = np.gradient(hsm / px_m)
    gx = ndimage.map_coordinates(gx, [ys, X], order=1, mode='nearest')
    gy = ndimage.map_coordinates(gy, [ys, X], order=1, mode='nearest')
    amt = clamp(k / 40.0, 0, 1)
    shade = 1.0 + amt * np.clip((-gx * 1.0 - gy * 1.3) * 3.0, -0.55, 0.45)
    shade = shade * (1 - 0.45 * wall) + 0.10 * np.clip(lh / max(1e-3, lift.max()), 0, 1)   # peaks a touch brighter
    # sample full-res image at the warped coordinates
    full_ys = ndimage.zoom(ys, (H / hh, W / ww), order=1) / scale + 0.5 / scale
    full_sh = ndimage.zoom(shade, (H / hh, W / ww), order=1)
    FX = np.broadcast_to(np.arange(W, dtype=np.float32)[None, :], (H, W))
    out = np.empty_like(arr)
    for ch in range(3):
        out[..., ch] = ndimage.map_coordinates(arr[..., ch], [np.clip(full_ys, 0, H - 1), FX], order=1, mode='nearest')
    out[..., :3] *= full_sh[..., None]
    out[..., 3] = 255
    out = np.clip(out, 0, 255).astype(np.uint8)
    im = skia.Image.fromarray(np.ascontiguousarray(out), colorType=skia.ColorType.kRGBA_8888_ColorType)
    # oblique camera tilt (perspective), stronger as the terrain rises
    tau = clamp(k / 45.0, 0, 1) * 0.30
    if tau > 0.005:
        surf = skia.Surface(W, H)
        c = surf.getCanvas()
        src = [skia.Point(0, 0), skia.Point(W, 0), skia.Point(W, H), skia.Point(0, H)]
        ext = W * tau
        dst = [skia.Point(-ext * 0.2, -H * 0.02 * tau), skia.Point(W + ext * 0.2, -H * 0.02 * tau),
               skia.Point(W + ext, H + H * 0.06 * tau), skia.Point(-ext, H + H * 0.06 * tau)]
        m = skia.Matrix()
        m.setPolyToPoly(src, dst)
        c.concat(m)
        c.drawImage(im, 0, 0, skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint())
        # atmospheric haze toward the far (top) edge
        hz = skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, H * 0.45)],
                        [skia.Color4f(0.75, 0.85, 0.95, 0.35 * tau / 0.3).toColor(), skia.Color4f(0.75, 0.85, 0.95, 0).toColor()]))
        c.resetMatrix()
        c.drawRect(skia.Rect(0, 0, W, H), hz)
        im = surf.makeImageSnapshot()
    return im


class WindFlow:
    """Glowing moisture/wind streamlines (a Layer-like object; imported in layers usage).
    Particles spawn along `source` (lon,lat segment), move with `vel` (deg/s); while `wall_until` > t they
    are turned sideways and fade when they reach the barrier polyline `wall` (lon/lat points)."""
    pass


# =============================================================================================
# Sea-level flood (real elevation): water spreads over every pixel below `level` metres that is connected
# to the ocean. Drawn as a map layer (works on any Shot).
from .render import Layer, rgba, smooth
import skia as _sk


def land_screen(view, shape, scale):
    """rasterised Natural Earth land (minus lakes) for the current view at low resolution."""
    from PIL import ImageDraw
    from . import geo
    from shapely.geometry import box as _box
    hh, ww = shape
    x0, y0, x1, y1 = view.bounds(pad=20)
    im = Image.new('L', (ww, hh), 0)
    d = ImageDraw.Draw(im)
    k = view.S * scale
    ox, oy = (-view.x * view.S + W / 2 + view.sx) * scale, (-view.y * view.S + H / 2 + view.sy) * scale
    for layer, val in ((geo.land, 255),):
        geoms, tree = layer()
        for i in tree.query(_box(x0, y0, x1, y1)):
            g = geoms[i]
            d.polygon([(x * k + ox, y * k + oy) for x, y in g.exterior.coords], fill=val)
            for r in g.interiors:
                d.polygon([(x * k + ox, y * k + oy) for x, y in r.coords], fill=255 - val)
    return np.asarray(im, np.float32) / 255


class Flood(Layer):
    """level_fn(t) -> sea level rise in metres. Water = connected-to-ocean land with height < level.
    colour: flood water tone; edge foam + slow ripple shimmer."""
    z = 12

    def __init__(self, level_fn, t0, t1=1e9, color='#1b5f78', scale=0.5, seeds=None):
        super().__init__(t0, t1)
        self.level_fn, self.color, self.scale, self.seeds = level_fn, color, scale, seeds
        self._cache = {}

    def draw(self, c, view, t):
        lev = self.level_fn(t)
        if lev <= 0.05:
            return
        if getattr(self, '_hz', None) is None:          # lock the elevation level for this layer -> no popping
            self._hz = int(clamp(math.ceil(view.z), 0, 10))
        hs = height_screen(view, self.scale, z=self._hz)
        land = land_screen(view, hs.shape, self.scale)
        ocean = land < 0.5
        low = hs < lev
        lab, n = ndimage.label(low)
        ids = np.unique(lab[ocean & low])
        ids = ids[ids > 0]
        flood = np.isin(lab, ids) & ~ocean
        if not flood.any():
            return
        soft = ndimage.gaussian_filter(flood.astype(np.float32), 0.8)
        hh, ww = soft.shape
        rgb = np.array([int(self.color[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
        # depth-based tint: shallow = lighter turquoise, deep = sea blue
        depth = np.clip((lev - hs) / max(5.0, lev), 0, 1)
        shallow = np.array([58, 150, 160], np.float32)
        col = shallow[None, None] * (1 - depth[..., None]) + rgb[None, None] * depth[..., None]
        # ripple shimmer
        yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
        rip = 0.02 * np.sin(xx * 0.18 + yy * 0.1 + t * 1.2) * np.sin(yy * 0.13 - t * 0.9)
        col = col * (1 + rip[..., None])
        # foam edge
        edge = soft * (1 - ndimage.gaussian_filter(soft, 2.0))
        edge = np.clip(edge * 4, 0, 1) ** 1.5
        col = col * (1 - edge[..., None] * 0.45) + 235 * edge[..., None] * 0.45
        alpha = np.clip(soft * 0.88 + edge * 0.12, 0, 1)
        img = np.dstack([np.clip(col, 0, 255), alpha * 255]).astype(np.uint8)
        im = _sk.Image.fromarray(np.ascontiguousarray(img), colorType=_sk.ColorType.kRGBA_8888_ColorType)
        c.drawImageRect(im, _sk.Rect(0, 0, W, H), _sk.SamplingOptions(_sk.FilterMode.kLinear), _sk.Paint(AntiAlias=True))

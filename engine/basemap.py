"""Styled Web-Mercator map tiles: 'sat' (graded satellite) and 'vintage' (parchment)."""
import os, io, math, functools, threading, urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
from shapely.geometry import box
from . import geo

Image.MAX_IMAGE_PIXELS = None
CACHE = os.environ.get('MAPCACHE', os.path.join(os.path.dirname(__file__), '..', 'cache'))
TS = 256
_lock = threading.Lock()

# ---------- source rasters (equirectangular, 21600x10800) ----------
@functools.lru_cache(None)
def _raster(name):
    path = os.path.join(geo.DATA, name)
    im = Image.open(path)
    if im.mode not in ('L',):
        im = im.convert('L')
    return np.asarray(im)

def _sample_equirect(arr, z, tx, ty, n=TS):
    H, Wd = arr.shape[:2]
    i = (np.arange(n) + 0.5) / n
    wx = (tx + i) / 2 ** z
    wy = (ty + i) / 2 ** z
    lon, lat = geo.world_to_lonlat(wx, wy)
    col = (lon + 180) / 360 * Wd - 0.5
    row = (90 - lat) / 180 * H - 0.5
    R, C = np.meshgrid(row, col, indexing='ij')
    return ndimage.map_coordinates(arr.astype(np.float32), [R, C], order=1, mode='nearest')

def _relief(z, tx, ty):
    return _sample_equirect(_raster('ob/GRAY_HR_SR_OB_DR.tif'), z, tx, ty)

def _relief_land(z, tx, ty):
    return _sample_equirect(_raster('sr/SR_HR.tif'), z, tx, ty)

# ---------- vector masks ----------
def _mask(z, tx, ty, layer, ss=2):
    n = TS * ss
    s = 2 ** z
    x0, y0 = tx / s, ty / s
    bb = box(x0, y0, x0 + 1 / s, y0 + 1 / s).buffer(2 / s / TS)
    geoms, tree = layer()
    im = Image.new('L', (n, n), 0)
    d = ImageDraw.Draw(im)
    k = s * n
    for idx in tree.query(bb):
        g = geoms[idx].intersection(bb)
        if g.is_empty:
            continue
        polys = getattr(g, 'geoms', [g])
        for p in polys:
            if p.geom_type != 'Polygon':
                continue
            ext = [((x - x0) * k, (y - y0) * k) for x, y in p.exterior.coords]
            if len(ext) > 2:
                d.polygon(ext, fill=255)
            for r in p.interiors:
                h = [((x - x0) * k, (y - y0) * k) for x, y in r.coords]
                if len(h) > 2:
                    d.polygon(h, fill=0)
    return im.resize((TS, TS), Image.LANCZOS)

def land_mask(z, tx, ty):
    lm = np.asarray(_mask(z, tx, ty, geo.land), np.float32) / 255
    lk = np.asarray(_mask(z, tx, ty, geo.lakes), np.float32) / 255
    return np.clip(lm - lk, 0, 1)

# ---------- satellite ----------
EOX = 'https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg'

def _eox(z, tx, ty, layer='s2cloudless_3857'):
    sub = 'eox' if layer == 's2cloudless_3857' else 'eox_' + layer.split('_')[0]
    p = os.path.join(CACHE, sub, str(z), str(tx), f'{ty}.jpg')
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        for attempt in range(4):
            try:
                data = urllib.request.urlopen(EOX.replace('s2cloudless_3857', layer).format(z=z, x=tx, y=ty), timeout=30).read()
                tmp = f'{p}.{os.getpid()}.{threading.get_ident()}.tmp'
                with open(tmp, 'wb') as f:
                    f.write(data)
                os.replace(tmp, p)
                break
            except Exception:
                if attempt == 3:
                    raise
    return np.asarray(Image.open(p).convert('RGB'), np.float32) / 255

@functools.lru_cache(None)
def _coastdist():
    """Global mercator raster (4096^2): 0..1 shelf factor (1 at coast, ->0 in deep ocean)."""
    path = os.path.join(CACHE, 'coastdist.npy')
    if os.path.exists(path):
        return np.load(path)
    N = 4096
    im = Image.new('L', (N, N), 0)
    d = ImageDraw.Draw(im)
    geoms, _ = geo.land()
    for g in geoms:
        if g.area < 4e-7:
            continue
        d.polygon([(x * N, y * N) for x, y in g.exterior.coords], fill=255)
    m = np.asarray(im) > 0
    dist = ndimage.distance_transform_edt(~m)
    lat = geo.world_to_lonlat(0, (np.arange(N) + .5) / N)[1]
    dist = dist * np.cos(np.radians(lat))[:, None]       # mercator -> true distance
    shelf = np.exp(-dist / 10.0) * 0.55 + np.exp(-dist / 70.0) * 0.45
    shelf = ndimage.gaussian_filter(shelf, 1.5).astype(np.float32)
    os.makedirs(CACHE, exist_ok=True)
    np.save(path, shelf)
    return shelf

def _shelf(z, tx, ty):
    arr = _coastdist()
    N = arr.shape[0]
    i = (np.arange(TS) + 0.5) / TS
    wx = (tx + i) / 2 ** z * N - .5
    wy = (ty + i) / 2 ** z * N - .5
    R, C = np.meshgrid(wy, wx, indexing='ij')
    return ndimage.map_coordinates(arr, [R, C], order=1, mode='nearest')

def _hex(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255

def _sat_tile(z, tx, ty):
    rgb = _eox(z, tx, ty)
    lmv = np.asarray(_mask(z, tx, ty, geo.land), np.float32) / 255
    score = rgb[..., 2] - np.maximum(rgb[..., 0], rgb[..., 1])
    wpix = np.clip((score - 0.004) / 0.03, 0, 1)
    wlake = np.clip((score - 0.03) / 0.03, 0, 1)
    k = 4
    lm_d = ndimage.maximum_filter(lmv, k * 2 + 1)
    lm_e = ndimage.minimum_filter(lmv, k * 2 + 1)
    water = np.where(lm_d < 0.5, 1.0, np.where(lm_e > 0.5, wlake, wpix))
    water = ndimage.gaussian_filter(water, 0.6)
    lm = (1 - water)[..., None]
    rel = _relief(z, tx, ty)[..., None] / 255.0
    land = np.clip(rgb, 0, 1) ** 0.68
    # warm olive grade like the references (less blue, a bit more red)
    land = land * np.array([1.12, 1.04, 0.80], np.float32)
    g = land.mean(-1, keepdims=True)
    sat = 1.55 - 0.7 * np.clip(g - 0.35, 0, 1)
    land = np.clip(g + (land - g) * sat, 0, 1)
    land = land * (1.05 + 0.9 * (rel - 0.72))
    lum_ = land.mean(-1, keepdims=True)
    land = np.where(lum_ > 0.62, 0.62 + (land - 0.62) * 0.45, land)      # tame bright deserts (no blow-out)
    land = np.minimum(land, 0.80 + 0.2 * np.tanh((land - 0.80) * 3) * 0.5)
    t = _shelf(z, tx, ty)[..., None]
    deep, shallow = _hex('#11506b'), _hex('#2b7c94')
    ocean = deep + (shallow - deep) * t
    ocean = ocean * (1.0 + 1.2 * (rel - 0.62))
    out = ocean * (1 - lm) + land * lm
    return np.clip(out, 0, 1)

# ---------- vintage parchment ----------
def _noise(z, tx, ty, scale, seed):
    """World-anchored value noise (continuous across tiles)."""
    rng_cell = 2 ** max(0, z) / scale
    i = (np.arange(TS) + 0.5) / TS
    X = (tx + i) / rng_cell
    Y = (ty + i) / rng_cell
    def h(a, b):
        v = np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453
        return v - np.floor(v)
    Xg, Yg = np.meshgrid(X, Y)
    xi, yi = np.floor(Xg), np.floor(Yg)
    xf, yf = Xg - xi, Yg - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    a, b, c, d = h(xi, yi), h(xi + 1, yi), h(xi, yi + 1), h(xi + 1, yi + 1)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v

def _paper(z, tx, ty):
    n = 0.0
    for k, (sc, amp) in enumerate([(1.0, .45), (3.0, .3), (9.0, .15), (27.0, .1)]):
        n = n + amp * _noise(z, tx, ty, 1 / sc, k + 1)
    fine = np.random.default_rng(z * 7919 + tx * 131 + ty).random((TS, TS))
    return n, fine

def _vintage_tile(z, tx, ty):
    lm = land_mask(z, tx, ty)
    rel = _relief_land(z, tx, ty) / 255.0
    n, fine = _paper(z, tx, ty)
    landc = _hex('#bfb38c')
    oceanc = _hex('#6290a0')
    # relief: emboss-like multiply, strong in mountains
    r = (rel - 0.80)
    land = landc[None, None] * (1 + 1.05 * r[..., None])
    land = land * (0.97 + 0.06 * n[..., None]) + 0.02 * (fine[..., None] - 0.5)
    ocean = oceanc[None, None] * (0.95 + 0.10 * n[..., None]) + 0.018 * (fine[..., None] - 0.5)
    # darker water halo just off the coast + shoreline ink
    px_world = 1.0 / (TS * 2 ** z)
    sig = 2.5
    blur = ndimage.gaussian_filter(lm, sig)
    halo = np.clip((blur - lm) * 2.0, 0, 1)
    ocean = ocean * (1 - 0.18 * halo[..., None])
    out = ocean * (1 - lm[..., None]) + land * lm[..., None]
    grad = np.hypot(ndimage.sobel(lm, 0), ndimage.sobel(lm, 1))
    ink = np.clip(grad / 2.5, 0, 1)
    out = out * (1 - 0.35 * ink[..., None]) + 0.35 * ink[..., None] * _hex('#5b5a4c')
    return np.clip(out, 0, 1)

def _bm_tile(z, tx, ty):
    """Blue Marble look (like the reference fact videos): seamless NASA Blue Marble land, hillshade punch,
    deep teal ocean with ocean-floor relief. Above z8 the Blue Marble is upsampled from z8."""
    zz = min(z, 8)
    if zz == z:
        rgb = _eox(z, tx, ty, 'bluemarble_3857')
    else:
        f = 2 ** (z - zz)
        big = _eox(zz, tx // f, ty // f, 'bluemarble_3857')
        n = TS // f
        ox, oy = (tx % f) * n, (ty % f) * n
        crop = big[oy:oy + n, ox:ox + n]
        rgb = np.asarray(Image.fromarray((crop * 255).astype(np.uint8)).resize((TS, TS), Image.BICUBIC), np.float32) / 255
    lm = land_mask(z, tx, ty)[..., None]
    lm = ndimage.gaussian_filter(lm[..., 0], 0.7)[..., None]
    relL = _relief_land(z, tx, ty)[..., None] / 255.0
    relO = _relief(z, tx, ty)[..., None] / 255.0
    land = np.clip(rgb, 0, 1) ** 0.85
    g = land.mean(-1, keepdims=True)
    land = np.clip(g + (land - g) * 1.25, 0, 1)
    land = land * (0.92 + 0.75 * (relL - 0.72))
    t = _shelf(z, tx, ty)[..., None]
    deep, shallow = _hex('#0c3a55'), _hex('#1f6f83')
    ocean = deep + (shallow - deep) * t
    ocean = ocean * (0.72 + 0.70 * relO)
    out = ocean * (1 - lm) + land * lm
    return np.clip(out, 0, 1)


GIBS = ('https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_ShadedRelief_Bathymetry/default/2004-08-01/'
        'GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg')


def _gibs(z, tx, ty):
    p = os.path.join(CACHE, 'gibs_bathy', str(z), str(tx), f'{ty}.jpg')
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        for attempt in range(4):
            try:
                data = urllib.request.urlopen(GIBS.format(z=z, x=tx, y=ty), timeout=30).read()
                tmp = f'{p}.{os.getpid()}.{threading.get_ident()}.tmp'
                with open(tmp, 'wb') as f:
                    f.write(data)
                os.replace(tmp, p)
                break
            except Exception:
                if attempt == 3:
                    raise
    return np.asarray(Image.open(p).convert('RGB'), np.float32) / 255


def _up(fetch, z, tx, ty, zmax):
    zz = min(z, zmax)
    if zz == z:
        return fetch(z, tx, ty)
    f = 2 ** (z - zz)
    big = fetch(zz, tx // f, ty // f)
    n = TS // f
    ox, oy = (tx % f) * n, (ty % f) * n
    crop = big[oy:oy + n, ox:ox + n]
    return np.asarray(Image.fromarray((np.clip(crop, 0, 1) * 255).astype(np.uint8)).resize((TS, TS), Image.BICUBIC),
                      np.float32) / 255


def _ref_tile(z, tx, ty):
    """Reference look (style v2): NASA Blue Marble shaded relief + BATHYMETRY (seafloor ridges, trenches,
    continental shelves) recoloured to the references' light teal sea; land = Blue Marble, a bit brighter and
    more saturated, with hillshade; from z9 the land blends into Sentinel-2 detail."""
    bathy = _up(_gibs, z, tx, ty, 8)
    land = _up(lambda a, b, c: _eox(a, b, c, 'bluemarble_3857'), z, tx, ty, 8)
    lm = ndimage.gaussian_filter(land_mask(z, tx, ty).astype(np.float32), 1.3)[..., None]
    # sea: luminance of the bathymetry image -> teal ramp (deep -> shelf), keep the relief texture
    L = (bathy * np.array([0.25, 0.35, 0.40], np.float32)).sum(-1, keepdims=True)
    L = np.clip((L - 0.04) / 0.42, 0, 1) ** 0.75
    deep, mid, shelf = _hex('#123f58'), _hex('#22677f'), _hex('#3f97a2')
    sea = np.where(L < 0.5, deep + (mid - deep) * (L / 0.5), mid + (shelf - mid) * ((L - 0.5) / 0.5))
    t = _shelf(z, tx, ty)[..., None]
    sea = sea * (1 - 0.35 * t) + shelf * 0.35 * t
    relO = _relief(z, tx, ty)[..., None] / 255.0
    sea = sea * (0.86 + 0.30 * relO)
    land = np.clip(land, 0, 1) ** 0.80
    g = land.mean(-1, keepdims=True)
    land = np.clip(g + (land - g) * 1.35, 0, 1)
    relL = _relief_land(z, tx, ty)[..., None] / 255.0
    land = land * (0.95 + 0.80 * (relL - 0.72))
    if z >= 7:
        try:                       # crisp Sentinel-2 detail on land when zoomed in (Blue Marble is only z8)
            s2 = _eox(z, tx, ty)
            s2 = np.clip(s2 * 1.12, 0, 1) ** 0.88
            g2 = s2.mean(-1, keepdims=True)
            s2 = np.clip(g2 + (s2 - g2) * 1.25, 0, 1)
            k = min(1.0, (z - 6.5) / 1.5) * 0.85
            land = land * (1 - k) + s2 * k
        except Exception:
            pass
    out = sea * (1 - lm) + land * lm
    out = np.clip(0.5 + (out - 0.5) * 1.12, 0, 1)        # +12 % contrast like the references
    return np.clip(out, 0, 1)


STYLES = {'sat': _sat_tile, 'vintage': _vintage_tile, 'bm': _bm_tile, 'ref': _ref_tile}

def tile(style, z, tx, ty):
    """Return uint8 RGB tile array (cached on disk)."""
    n = 2 ** z
    tx %= n
    if ty < 0 or ty >= n:
        c = '#1a5670' if style == 'ref' else ('#103f52' if style in ('sat', 'bm') else '#6698a7')
        return np.tile((_hex(c) * 255).astype(np.uint8), (TS, TS, 1))
    p = os.path.join(CACHE, style, str(z), str(tx), f'{ty}.png')
    if os.path.exists(p):
        try:
            return np.asarray(Image.open(p).convert('RGB'))
        except Exception:
            pass
    arr = (STYLES[style](z, tx, ty) * 255 + 0.5).astype(np.uint8)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f'{p}.{os.getpid()}.{threading.get_ident()}.tmp.png'
    Image.fromarray(arr).save(tmp)
    try:
        os.replace(tmp, p)
    except OSError:
        pass
    return arr

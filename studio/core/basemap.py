"""Base map rasters ("layers") in studio world coords.
style 'sat'  : EOX Sentinel-2 cloudless mosaic, graded to the reference look (teal sea, rich land).
style 'parch': vintage parchment built from Natural Earth land/lakes + SR_HR shaded relief.
A layer = (array HxWx3 uint8, bbox x0,y0,x1,y1 in world units). Cached as .npy in studio/cache."""
import os, math, io, concurrent.futures as cf, urllib.request, functools, json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from . import geo

EOX = 'https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2020_3857/default/g/{z}/{y}/{x}.jpg'
OFF = (geo.L0 + 180.0) / 360.0     # our x = standard X - OFF


GIBS = ('https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_ShadedRelief_Bathymetry/default/2004-08-01/'
        'GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg')


def _tile(z, x, y, src='eox'):
    n = 2 ** z
    x %= n
    p = os.path.join(geo.CACHE, src, str(z), str(x), f'{y}.jpg')
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        for a in range(5):
            try:
                d = urllib.request.urlopen((EOX if src == 'eox' else GIBS).format(z=z, x=x, y=y), timeout=40).read()
                open(p + '.tmp', 'wb').write(d); os.replace(p + '.tmp', p); break
            except Exception:
                if a == 4:
                    raise
    return np.asarray(Image.open(p).convert('RGB'))


def grid(x0, y0, x1, y1, z):
    """pixel grid aligned to zoom z tiles. returns (px0, py0, w, h, N) where N = px per world unit"""
    N = 256 * 2 ** z
    px0 = int(math.floor((x0) * N)); py0 = int(math.floor(y0 * N))
    w = int(math.ceil(x1 * N)) - px0; h = int(math.ceil(y1 * N)) - py0
    return px0, py0, w, h, N


def _sat_raw(px0, py0, w, h, z, src='eox'):
    if src == 'gibs' and z > 8:        # GIBS stops at z8: fetch z8 and upsample
        f = 2 ** (z - 8)
        small = _sat_raw(px0 // f, py0 // f, w // f + 2, h // f + 2, 8, 'gibs')
        big = np.asarray(Image.fromarray(small).resize((small.shape[1] * f, small.shape[0] * f), Image.BICUBIC))
        ox, oy = px0 - (px0 // f) * f, py0 - (py0 // f) * f
        return big[oy:oy + h, ox:ox + w]
    N = 256 * 2 ** z
    sx0 = px0 + int(round(OFF * N))            # standard-pixel start
    tx0, ty0 = sx0 // 256, py0 // 256
    tx1, ty1 = (sx0 + w - 1) // 256, (py0 + h - 1) // 256
    out = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256, 3), np.uint8)
    jobs = [(tx, ty) for ty in range(ty0, ty1 + 1) for tx in range(tx0, tx1 + 1)]
    with cf.ThreadPoolExecutor(24) as ex:
        for (tx, ty), im in zip(jobs, ex.map(lambda j: _tile(z, j[0], j[1], src), jobs)):
            out[(ty - ty0) * 256:(ty - ty0 + 1) * 256, (tx - tx0) * 256:(tx - tx0 + 1) * 256] = im
    ox, oy = sx0 - tx0 * 256, py0 - ty0 * 256
    return out[oy:oy + h, ox:ox + w]


def _rasterize(geoms, px0, py0, w, h, N, ss=1):
    im = Image.new('L', (w * ss, h * ss), 0)
    d = ImageDraw.Draw(im)
    for g in geoms:
        for p in geo.polys(g):
            for shift in (-1, 0, 1):
                ext = [((x + shift) * N * ss - px0 * ss, y * N * ss - py0 * ss) for x, y in p.exterior.coords]
                xs = [e[0] for e in ext]
                if max(xs) < 0 or min(xs) > w * ss:
                    continue
                d.polygon(ext, fill=255)
                for r in p.interiors:
                    d.polygon([((x + shift) * N * ss - px0 * ss, y * N * ss - py0 * ss) for x, y in r.coords], fill=0)
    a = np.asarray(im, np.float32) / 255
    if ss > 1:
        a = a.reshape(h, ss, w, ss).mean((1, 3))
    return a


@functools.lru_cache(None)
def _sr():
    Image.MAX_IMAGE_PIXELS = None
    return np.asarray(Image.open(os.path.join(geo.DATA, 'sr', 'SR_HR.tif')).convert('L'))


def _relief(px0, py0, w, h, N):
    sr = _sr(); H, Wd = sr.shape
    xs = (px0 + np.arange(w) + 0.5) / N
    ys = (py0 + np.arange(h) + 0.5) / N
    lon = (xs * 360 + geo.L0 + 180) % 360 - 180
    lat = np.degrees(np.arctan(np.sinh(math.pi * (1 - 2 * ys))))
    ci = (lon + 180) / 360 * Wd - 0.5
    ri = (90 - lat) / 180 * H - 0.5
    rr, cc = np.meshgrid(ri, ci, indexing='ij')
    return ndimage.map_coordinates(sr.astype(np.float32), [rr, cc], order=1, mode='wrap')


def _hex(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def _noise(h, w, scale, seed):
    rng = np.random.default_rng(seed)
    sh = (max(2, int(h / scale) + 2), max(2, int(w / scale) + 2))
    n = rng.standard_normal(sh).astype(np.float32)
    n = ndimage.zoom(n, (h / (sh[0] - 1), w / (sh[1] - 1)), order=3)[:h, :w]
    return n / (n.std() + 1e-6)


def _grade_sat(img, bathy, lm):
    a = img.astype(np.float32) / 255
    sea = 1 - ndimage.gaussian_filter(lm, 1.2)[..., None]
    g = a.mean(-1, keepdims=True)
    land = np.clip(g + (a - g) * 1.30, 0, 1) ** 0.88 * 1.06
    # sea: bathymetry luminance -> teal ramp (deep trench .. shelf), like the refs
    b = bathy.astype(np.float32) / 255
    L = (b * np.array([0.2, 0.35, 0.45], np.float32)).sum(-1, keepdims=True)
    L = np.clip((L - 0.05) / 0.45, 0, 1) ** 0.85
    deep, mid, shelf = _hex('#0d3550'), _hex('#1f6380'), _hex('#4aa3ad')
    seac = np.where(L < 0.5, deep + (mid - deep) * (L / 0.5), mid + (shelf - mid) * ((L - 0.5) / 0.5))
    # keep EOX's own turquoise shallows right at the coast
    near = np.exp(-ndimage.distance_transform_edt(lm < 0.5) / 3.0)[..., None] * 0.5
    seac = seac * (1 - near) + a * near
    out = land * (1 - sea) + seac * sea
    out = np.clip(0.5 + (out - 0.5) * 1.08, 0, 1)
    return (out * 255 + .5).astype(np.uint8)


def _parch(px0, py0, w, h, N, seed=7):
    lm = _rasterize(geo.land_geoms(), px0, py0, w, h, N, ss=2)
    lakes = []
    for ft in geo._fc('lakes10.geojson'):
        if (ft['properties'].get('scalerank') or 9) <= 2:
            from shapely.geometry import shape
            lakes.append(geo._proj(shape(ft['geometry']).buffer(0)))
    if lakes:
        lm = np.clip(lm - _rasterize(lakes, px0, py0, w, h, N, ss=2), 0, 1)
    rel = _relief(px0, py0, w, h, N) / 255.0
    scale = max(1.0, N / 8192)              # pixel scale relative to the world layer
    landb = (lm > 0.5)
    din = ndimage.distance_transform_edt(landb) / scale
    dout = ndimage.distance_transform_edt(~landb) / scale
    n1 = _noise(h, w, 180 * scale, seed); n2 = _noise(h, w, 30 * scale, seed + 1)
    # land
    base = _hex('#d8c08e')
    relc = np.clip((rel - 0.80) * 1.6, -0.9, 0.35)
    land = base[None, None] * (1 + relc[..., None] * 0.55) * (1 + 0.025 * n1[..., None] + 0.015 * n2[..., None])
    land = land * (1 - 0.18 * np.exp(-din / 2.2)[..., None])                # inked coast edge
    green = _hex('#b9b27f')
    land = land + (green - base) * np.clip(0.25 + 0.1 * n1, 0, 0.4)[..., None] * 0.35
    # sea
    deep, shal = _hex('#4c7f8b'), _hex('#6f9fa6')
    t = np.exp(-dout / 28.0)[..., None]
    sea = deep + (shal - deep) * t
    sea = sea * (1 + 0.035 * n1[..., None] + 0.02 * n2[..., None])
    ring = np.exp(-((dout - 6.0) ** 2) / 2.5)[..., None] * 0.10           # engraved line parallel to coast
    sea = sea * (1 - ring)
    sea = sea * (1 - 0.22 * np.exp(-dout / 1.6))[..., None]
    out = sea * (1 - lm[..., None]) + land * lm[..., None]
    return (np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)


def layer(style, x0, y0, x1, y1, z, name):
    """Build (or load) a layer. Returns dict(img, x0, y0, N)."""
    px0, py0, w, h, N = grid(x0, y0, x1, y1, z)
    p = os.path.join(geo.CACHE, 'layers', f'{name}_{style}_z{z}.npy')
    if os.path.exists(p):
        img = np.load(p, mmap_mode='r')
    else:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if style == 'sat':
            lm = _rasterize(geo.land_geoms(), px0, py0, w, h, N, ss=2)
            img = _grade_sat(_sat_raw(px0, py0, w, h, z), _sat_raw(px0, py0, w, h, z, 'gibs'), lm)
        else:
            img = _parch(px0, py0, w, h, N)
        np.save(p, img)
    return dict(img=np.ascontiguousarray(img), x0=px0 / N, y0=py0 / N, N=N, style=style, name=name)

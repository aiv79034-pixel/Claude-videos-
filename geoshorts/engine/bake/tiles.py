"""Satellite base textures from NASA GIBS (public domain imagery, NASA EOSDIS).

Layer: BlueMarble_ShadedRelief_Bathymetry (500 m, EPSG:4326). This is the closest match to the reference
look (relief-shaded land + visible bathymetry). Tiles are 512 px; level z covers 288/2^z degrees per tile.

    equirect(lon0, lon1, lat0, lat1, z) -> uint8 HxWx3 array (equirectangular, north up)
"""
import os, io, math, urllib.request, concurrent.futures as cf, time
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CACHE = os.path.join(ROOT, 'data', 'cache', 'gibs')
LAYER = 'BlueMarble_ShadedRelief_Bathymetry'
URL = 'https://gibs.earthdata.nasa.gov/wmts/epsg4326/best/{layer}/default/2004-08-01/500m/{z}/{r}/{c}.jpeg'
TS = 512


def tile_deg(z):
    return 288.0 / 2 ** z


def fetch(z, r, c, layer=LAYER):
    p = os.path.join(CACHE, layer, str(z), f'{r}_{c}.jpg')
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        for k in range(5):
            try:
                data = urllib.request.urlopen(URL.format(layer=layer, z=z, r=r, c=c), timeout=60).read()
                break
            except Exception:
                time.sleep(1.5 * (k + 1))
        else:
            raise RuntimeError(f'GIBS tile failed {z}/{r}/{c}')
        open(p, 'wb').write(data)
    return np.asarray(Image.open(p).convert('RGB'))


def equirect(lon0, lon1, lat0, lat1, z, layer=LAYER):
    d = tile_deg(z)
    c0, c1 = int(math.floor((lon0 + 180) / d)), int(math.ceil((lon1 + 180) / d)) - 1
    r0, r1 = int(math.floor((90 - lat1) / d)), int(math.ceil((90 - lat0) / d)) - 1
    ncol, nrow = int(math.ceil(360 / d)), int(math.ceil(180 / d))
    r0, r1 = max(r0, 0), min(r1, nrow - 1)
    jobs = [(r, c) for r in range(r0, r1 + 1) for c in range(c0, c1 + 1)]
    out = np.zeros(((r1 - r0 + 1) * TS, (c1 - c0 + 1) * TS, 3), np.uint8)
    with cf.ThreadPoolExecutor(16) as ex:
        futs = {ex.submit(fetch, z, r, c % ncol, layer): (r, c) for r, c in jobs}
        for f in cf.as_completed(futs):
            r, c = futs[f]
            t = f.result()
            out[(r - r0) * TS:(r - r0) * TS + t.shape[0], (c - c0) * TS:(c - c0) * TS + t.shape[1]] = t
    # crop to the exact bbox
    px = TS / d
    x0 = int(round((lon0 + 180 - c0 * d) * px)); x1 = int(round((lon1 + 180 - c0 * d) * px))
    y0 = int(round((90 - lat1 - r0 * d) * px)); y1 = int(round((90 - lat0 - r0 * d) * px))
    return out[y0:y1, x0:x1]

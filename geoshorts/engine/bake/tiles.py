import math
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


# ---------------- EOX Sentinel-2 cloudless 2016 (CC BY 4.0) for micro-scale close-ups ----------------
# Attribution: "Sentinel-2 cloudless - https://s2maps.eu by EOX IT Services GmbH (Contains modified Copernicus
# Sentinel data 2016)". Only the 2016 layer (s2cloudless_3857) is CC BY 4.0; later years are non-commercial.
EOX = 'https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg'
ETS = 256


def fetch_eox(z, y, x):
    p = os.path.join(CACHE, '..', 'eox', str(z), f'{y}_{x}.jpg')
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        for k in range(5):
            try:
                data = urllib.request.urlopen(EOX.format(z=z, y=y, x=x), timeout=60).read(); break
            except Exception:
                time.sleep(1.5 * (k + 1))
        else:
            raise RuntimeError(f'EOX tile failed {z}/{y}/{x}')
        open(p, 'wb').write(data)
    return np.asarray(Image.open(p).convert('RGB'))


def _merc_y(lat):
    return (1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2


def equirect_eox(lon0, lon1, lat0, lat1, z):
    """Web-Mercator tiles -> equirectangular crop (rows resampled by latitude)."""
    n = 2 ** z
    x0, x1 = int((lon0 + 180) / 360 * n), int((lon1 + 180) / 360 * n)
    y0, y1 = int(_merc_y(lat1) * n), int(_merc_y(lat0) * n)
    jobs = [(y, x) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
    merc = np.zeros(((y1 - y0 + 1) * ETS, (x1 - x0 + 1) * ETS, 3), np.uint8)
    with cf.ThreadPoolExecutor(12) as ex:
        futs = {ex.submit(fetch_eox, z, y, x): (y, x) for y, x in jobs}
        for f in cf.as_completed(futs):
            y, x = futs[f]; t = f.result()
            merc[(y - y0) * ETS:(y - y0 + 1) * ETS, (x - x0) * ETS:(x - x0 + 1) * ETS] = t
    W = int(round((lon1 - lon0) / 360 * n * ETS))
    H = int(round(W * (lat1 - lat0) / (lon1 - lon0) / math.cos(math.radians((lat0 + lat1) / 2))))
    cols = ((lon0 + 180) / 360 * n - x0) * ETS + (np.arange(W) + 0.5) * (lon1 - lon0) / 360 * n * ETS / W
    lats = lat1 - (np.arange(H) + 0.5) / H * (lat1 - lat0)
    rows = (_merc_y(lats) * n - y0) * ETS
    from scipy import ndimage
    R, C = np.meshgrid(rows, cols, indexing='ij')
    out = np.stack([ndimage.map_coordinates(merc[..., k].astype(np.float32), [R, C], order=1, mode='nearest') for k in range(3)], -1)
    return np.clip(out, 0, 255).astype(np.uint8)


# Official aerial photos (open licences, credit them): 10-30 cm per pixel, for places of a few hundred metres
AERIAL = {
    'pnoa': 'https://www.ign.es/wmts/pnoa-ma?service=WMTS&request=GetTile&version=1.0.0&layer=OI.OrthoimageCoverage&style=default&format=image/jpeg&tilematrixset=GoogleMapsCompatible&tilematrix={z}&tilerow={y}&tilecol={x}',   # Spain, PNOA CC BY 4.0 scne.es
    'ign': 'https://data.geopf.fr/wmts?SERVICE=WMTS&REQUEST=GetTile&VERSION=1.0.0&LAYER=ORTHOIMAGERY.ORTHOPHOTOS&STYLE=normal&FORMAT=image/jpeg&TILEMATRIXSET=PM&TILEMATRIX={z}&TILEROW={y}&TILECOL={x}',   # France, IGN, Licence Ouverte 2.0
    'swiss': 'https://wmts.geo.admin.ch/1.0.0/ch.swisstopo.swissimage/default/current/3857/{z}/{x}/{y}.jpeg',   # swisstopo, open data
    'pdok': 'https://service.pdok.nl/hwh/luchtfotorgb/wmts/v1_0/Actueel_orthoHR/EPSG:3857/{z}/{x}/{y}.jpeg',   # Netherlands, Beeldmateriaal.nl CC BY 4.0
    'pcn': 'http://wms.pcn.minambiente.it/ogc?map=/ms_ogc/WMS_v1.3/raster/ortofoto_colore_12.map&SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS=OI.ORTOIMMAGINI.2012.33&SRS=EPSG:4326&BBOX={bbox}&WIDTH=256&HEIGHT=256&FORMAT=image/jpeg&STYLES=',   # Italy, Geoportale Nazionale 2012, CC BY-SA 3.0 IT
    'vcgi': 'https://maps.vcgi.vermont.gov/arcgis/rest/services/EGC_services/IMG_VCGI_CLR_WM_CACHE/ImageServer/tile/{z}/{y}/{x}',   # Vermont, VCGI, public domain
    'usgs': 'https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}',   # USA, USGS, public domain
}


def _fetch_aerial(src):
    def f(z, y, x):
        p = os.path.join(CACHE, '..', 'aerial', src, str(z), f'{y}_{x}.jpg')
        if not os.path.exists(p):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            for k in range(4):
                try:
                    d = urllib.request.urlopen(urllib.request.Request(AERIAL[src].format(z=z, y=y, x=x, bbox=','.join(f'{v:.8f}' for v in (x / 2 ** z * 360 - 180, math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (y + 1) / 2 ** z)))), (x + 1) / 2 ** z * 360 - 180, math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / 2 ** z))))))), headers={'User-Agent': 'geo-shorts-tool'}), timeout=60).read(); Image.open(io.BytesIO(d)).convert('RGB'); break
                except Exception: time.sleep(1.2 * (k + 1))
            else: return np.full((ETS, ETS, 3), 128, np.uint8)
            open(p, 'wb').write(d)
        a = Image.open(p).convert('RGB'); return np.asarray(a if a.size == (ETS, ETS) else a.resize((ETS, ETS)))
    return f


def equirect_aerial(src, *box):
    global fetch_eox
    if '+' in src:   # 'ign+pnoa': the second photo fills the white part behind the border of the first one
        a, b = src.split('+'); A, B = equirect_aerial(a, *box), equirect_aerial(b, *box); from scipy import ndimage
        w = ndimage.gaussian_filter(ndimage.binary_dilation(ndimage.binary_opening(A.min(2) > 236, iterations=6), iterations=14).astype(np.float32), 5)[..., None]; w = np.clip(w * 2, 0, 1); return (A * (1 - w) + B * w).astype(np.uint8)
    keep = fetch_eox; fetch_eox = _fetch_aerial(src)
    try: return equirect_eox(*box)
    finally: fetch_eox = keep

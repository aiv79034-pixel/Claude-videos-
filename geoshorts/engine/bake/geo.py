"""Natural Earth vectors (public domain) -> rasters in equirectangular region space.

Countries: ne_10m_admin_0_countries (+ map units for a few splits), seas: ne_10m_geography_marine_polys.
"""
import os, json, functools, math
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NE = os.path.join(ROOT, 'data', 'ne')


@functools.lru_cache(None)
def _load(name):
    return json.load(open(os.path.join(NE, name + '.geojson')))['features']


def _rings(geom):
    if geom['type'] == 'Polygon':
        return [geom['coordinates']]
    if geom['type'] == 'MultiPolygon':
        return geom['coordinates']
    return []


@functools.lru_cache(None)
def countries():
    """dict code -> {name, polys} ; code = ADM0_A3 (e.g. CHE, ITA, JPN)."""
    out = {}
    for f in _load('ne_10m_admin_0_countries'):
        p = f['properties']
        code = p['ADM0_A3']
        out[code] = {'name': p['NAME'], 'iso2': (p.get('ISO_A2_EH') or p.get('ISO_A2') or '').lower(),
                     'polys': _rings(f['geometry']), 'label': (p.get('LABEL_X'), p.get('LABEL_Y'))}
    return out


@functools.lru_cache(None)
def seas():
    out = {}
    for f in _load('ne_10m_geography_marine_polys'):
        p = f['properties']
        if p.get('name'):
            out[p['name']] = {'name': p['name'], 'polys': out.get(p['name'], {}).get('polys', []) + _rings(f['geometry'])}
    return out


def land_polys():
    return [r for f in _load('ne_10m_land') for r in _rings(f['geometry'])]


class Grid:
    """Equirectangular raster grid for bbox at size (w,h)."""

    def __init__(self, lon0, lon1, lat0, lat1, w, h):
        self.lon0, self.lon1, self.lat0, self.lat1, self.w, self.h = lon0, lon1, lat0, lat1, w, h

    def xy(self, ring):
        a = np.asarray(ring, np.float64)[:, :2]
        x = (a[:, 0] - self.lon0) / (self.lon1 - self.lon0) * self.w
        y = (self.lat1 - a[:, 1]) / (self.lat1 - self.lat0) * self.h
        return list(map(tuple, np.stack([x, y], 1)))

    def km_per_px(self):
        latm = math.radians((self.lat0 + self.lat1) / 2)
        kx = (self.lon1 - self.lon0) / self.w * 111.32 * math.cos(latm)
        ky = (self.lat1 - self.lat0) / self.h * 110.57
        return kx, ky

    def raster(self, polys_list, values, size_mode='I', ss=1):
        """Paint each polygon set with its value (later entries win). Returns int32 array."""
        W, H = self.w * ss, self.h * ss
        im = Image.new('I', (W, H), 0)
        d = ImageDraw.Draw(im)
        for polys, v in zip(polys_list, values):
            for poly in polys:
                ext = self.xy(poly[0])
                bx = [p[0] for p in ext]
                if max(bx) < 0 or min(bx) > self.w:
                    continue
                d.polygon([(x * ss, y * ss) for x, y in ext], fill=int(v))
                for hole in poly[1:]:
                    d.polygon([(x * ss, y * ss) for x, y in self.xy(hole)], fill=0)
        a = np.array(im, np.int32)
        if ss > 1:
            a = a[::ss, ::ss]
        return a

    def mask(self, polys, ss=2):
        im = Image.new('L', (self.w * ss, self.h * ss), 0)
        d = ImageDraw.Draw(im)
        for poly in polys:
            ext = self.xy(poly[0])
            d.polygon([(x * ss, y * ss) for x, y in ext], fill=255)
            for hole in poly[1:]:
                d.polygon([(x * ss, y * ss) for x, y in self.xy(hole)], fill=0)
        if ss > 1:
            im = im.resize((self.w, self.h), Image.BOX)
        return np.asarray(im, np.float32) / 255.0

"""Geography helpers: Web-Mercator world coords (0..1) and Natural Earth shapes."""
import json, math, os, functools
import numpy as np
from shapely.geometry import shape, Polygon, MultiPolygon, box
from shapely.ops import transform, unary_union
from shapely.strtree import STRtree

DATA = os.environ.get('MAPDATA', os.path.join(os.path.dirname(__file__), '..', 'data'))
MAXLAT = 85.05

def lonlat_to_world(lon, lat):
    lat = np.clip(lat, -MAXLAT, MAXLAT)
    x = (np.asarray(lon) + 180.0) / 360.0
    s = np.sin(np.radians(lat))
    y = 0.5 - np.log((1 + s) / (1 - s)) / (4 * math.pi)
    return x, y

def world_to_lonlat(x, y):
    lon = np.asarray(x) * 360.0 - 180.0
    lat = np.degrees(np.arctan(np.sinh(math.pi * (1 - 2 * np.asarray(y)))))
    return lon, lat

def W(lon, lat):
    x, y = lonlat_to_world(lon, lat)
    return float(x), float(y)

def _proj(geom):
    return transform(lambda lon, lat, z=None: lonlat_to_world(np.asarray(lon), np.asarray(lat)), geom)

@functools.lru_cache(None)
def _countries():
    with open(os.path.join(DATA, 'countries10.geojson')) as f:
        fc = json.load(f)
    out = {}
    feats = [(ft['properties'], shape(ft['geometry'])) for ft in fc['features']]
    # key priority: a country's own name always wins over a territory's SOVEREIGNT (Anguilla -> 'United Kingdom')
    for k in ('NAME', 'ADMIN', 'NAME_LONG', 'NAME_EN', 'ISO_A3', 'ADM0_A3', 'SOVEREIGNT'):
        for p, g in feats:
            v = p.get(k)
            if v and v not in out:
                out[v] = g
    return out

@functools.lru_cache(None)
def country(name):
    """Country polygon in world (mercator 0..1) coords. name = English name or ISO3."""
    c = _countries()
    if name not in c:
        low = {k.lower(): k for k in c}
        if name.lower() in low:
            name = low[name.lower()]
        else:
            raise KeyError(name)
    return _proj(c[name])

def countries_union(*names):
    return unary_union([country(n) for n in names])

def poly_lonlat(pts):
    """Hand-drawn polygon from (lon,lat) points -> world coords."""
    return _proj(Polygon(pts))

@functools.lru_cache(None)
def _layer(fname):
    with open(os.path.join(DATA, fname)) as f:
        fc = json.load(f)
    geoms = []
    for ft in fc['features']:
        g = shape(ft['geometry'])
        g = g.intersection(box(-180, -MAXLAT, 180, MAXLAT))
        if g.is_empty:
            continue
        g = _proj(g)
        if isinstance(g, MultiPolygon):
            geoms.extend(g.geoms)
        elif isinstance(g, Polygon):
            geoms.append(g)
    return geoms, STRtree(geoms)

def land():
    return _layer('land10.geojson')

def lakes():
    return _layer('lakes10.geojson')

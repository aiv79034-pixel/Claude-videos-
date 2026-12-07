"""Projection + shapes. World coords: Web-Mercator, x,y in 0..1, but x starts at longitude L0
(so a story around the Pacific never crosses a seam). Everything else in studio uses world coords."""
import json, math, os, functools
import numpy as np
from shapely.geometry import shape, Polygon, MultiPolygon, Point
from shapely.ops import unary_union, transform

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(os.path.dirname(ROOT), 'data')
CACHE = os.path.join(ROOT, 'cache')
L0 = 20.0          # longitude at world x = 0 (Europe-east .. Pacific .. Americas .. Atlantic .. London)
MAXLAT = 84.0


def wx(lon):
    return (((np.asarray(lon, float) - L0) % 360.0) / 360.0)


def wy(lat):
    lat = np.clip(np.asarray(lat, float), -MAXLAT, MAXLAT)
    s = np.sin(np.radians(lat))
    return 0.5 - np.log((1 + s) / (1 - s)) / (4 * math.pi)


def W(lon, lat):
    return float(wx(lon)), float(wy(lat))


def lat_of(y):
    return float(np.degrees(np.arctan(np.sinh(math.pi * (1 - 2 * y)))))


def lon_of(x):
    return float((x * 360.0 + L0 + 180) % 360 - 180)


def _proj(geom):
    # split-safe: shift every ring so it stays continuous around its own first vertex
    def ring(coords):
        lon = np.array([c[0] for c in coords]); lat = np.array([c[1] for c in coords])
        x = wx(lon)
        d = np.diff(x); d = (d + 0.5) % 1.0 - 0.5          # unwrap across the seam vertex by vertex
        x = np.concatenate([[x[0]], x[0] + np.cumsum(d)])
        return list(zip(x, wy(lat)))

    def poly(p):
        return Polygon(ring(p.exterior.coords), [ring(i.coords) for i in p.interiors])
    if isinstance(geom, Polygon):
        return poly(geom)
    return MultiPolygon([poly(p) for p in geom.geoms])


@functools.lru_cache(None)
def _fc(name):
    with open(os.path.join(DATA, name)) as f:
        return json.load(f)['features']


@functools.lru_cache(None)
def country(name):
    for ft in _fc('countries10.geojson'):
        p = ft['properties']
        if name in (p.get('NAME'), p.get('ADMIN'), p.get('ISO_A3'), p.get('NAME_LONG')):
            return _proj(shape(ft['geometry']).buffer(0))
    raise KeyError(name)


@functools.lru_cache(None)
def state(name, admin='United States of America'):
    for ft in _fc('states50.geojson'):
        p = ft['properties']
        if p.get('name') == name and p.get('admin') == admin:
            return _proj(shape(ft['geometry']).buffer(0))
    raise KeyError(name)


def union(*geoms):
    return unary_union(list(geoms))


def lonlat_poly(pts):
    return _proj(Polygon(pts))


def polys(geom):
    if geom.is_empty:
        return []
    return [geom] if isinstance(geom, Polygon) else [g for g in geom.geoms if isinstance(g, Polygon)]


@functools.lru_cache(None)
def land_geoms():
    out = []
    for ft in _fc('land10.geojson'):
        g = shape(ft['geometry'])
        for p in polys(g):
            if p.bounds[3] < -58:        # Antarctica (wraps the whole globe)
                continue
            out.append(_proj(p))
    return out

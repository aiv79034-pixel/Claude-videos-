"""Geography: country polygons (Natural Earth 10m), anti-aliased raster masks attached
to the globe, and per-frame sampling of those masks through the camera's per-pixel
lat/lon (so overlays stay glued to the Earth while it rotates and zooms).

Every Natural Earth polygon becomes a 'Part' rasterised in its own lon/lat box
(NE already splits polygons at the antimeridian), cached on disk.
"""
import hashlib
import json
import math
import os
import pickle

import cv2
import numpy as np

from . import config as C

_COUNTRIES = None


def countries():
    """ADM0_A3 -> list of polygons; polygon = list of rings (Nx2 lon/lat arrays)."""
    global _COUNTRIES
    if _COUNTRIES is None:
        cache = os.path.join(C.CACHE, "countries_10m.pkl")
        if os.path.exists(cache):
            _COUNTRIES = pickle.load(open(cache, "rb"))
        else:
            d = json.load(open(os.path.join(C.DATA, "countries_10m.geojson")))
            out = {}
            for f in d["features"]:
                g = f["geometry"]
                polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
                out.setdefault(f["properties"]["ADM0_A3"], []).extend(
                    [[np.asarray(r, np.float64)[:, :2] for r in p] for p in polys])
            # France/Norway etc. have ISO -99 in NE; ADM0_A3 is always set.
            _COUNTRIES = out
            pickle.dump(out, open(cache, "wb"))
    return _COUNTRIES


def poly_area_km2(polys):
    tot = 0.0
    for p in polys:
        for k, r in enumerate(p):
            lat0 = math.radians(r[:, 1].mean())
            x = np.radians(r[:, 0]) * math.cos(lat0) * 6371
            y = np.radians(r[:, 1]) * 6371
            a = 0.5 * abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))
            tot += a if k == 0 else -a
    return tot


def centroid(polys):
    """Area-weighted centroid of the largest polygons (good anchor for flags)."""
    best = max(polys, key=lambda p: poly_area_km2([p]))
    r = best[0]
    return float(r[:, 1].mean()), float(r[:, 0].mean())


def clip_polys(polys, keep_poly):
    """Intersect polygons with a lon/lat polygon (e.g. German-speaking Switzerland)."""
    from shapely.geometry import Polygon, MultiPolygon
    k = Polygon(keep_poly)
    out = []
    for p in polys:
        g = Polygon(p[0], p[1:]).buffer(0).intersection(k)
        geoms = g.geoms if isinstance(g, MultiPolygon) else [g]
        for q in geoms:
            if q.is_empty or q.geom_type != "Polygon":
                continue
            out.append([np.asarray(q.exterior.coords)] + [np.asarray(i.coords) for i in q.interiors])
    return out


class Part:
    """One polygon rasterised (AA, uint8) over its own bbox."""

    def __init__(self, poly, max_px=2400, min_res=0.004):
        ext = poly[0]
        lon0, lat0 = ext.min(0)
        lon1, lat1 = ext.max(0)
        span = max(lon1 - lon0, lat1 - lat0, 1e-3)
        res = max(min_res, span / max_px)
        pad = 3 * res
        self.bbox = (lon0 - pad, lat0 - pad, lon1 + pad, lat1 + pad)
        self.res = res
        w = int(math.ceil((self.bbox[2] - self.bbox[0]) / res)) + 1
        h = int(math.ceil((self.bbox[3] - self.bbox[1]) / res)) + 1
        m = np.zeros((h, w), np.uint8)
        S = 16  # sub-pixel shift
        pts = [np.round(np.stack([(r[:, 0] - self.bbox[0]) / res, (self.bbox[3] - r[:, 1]) / res], 1) * S).astype(np.int32)
               for r in poly]
        cv2.fillPoly(m, pts[:1], 255, lineType=cv2.LINE_AA, shift=4)
        if len(pts) > 1:
            cv2.fillPoly(m, pts[1:], 0, lineType=cv2.LINE_AA, shift=4)
        self.mask = m

    def sample(self, lon, lat):
        mx = ((lon - self.bbox[0]) / self.res).astype(np.float32)
        my = ((self.bbox[3] - lat) / self.res).astype(np.float32)
        return cv2.remap(self.mask, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


class Region:
    """A set of polygons treated as one territory (one or many countries, or clipped pieces)."""

    def __init__(self, key, polys, min_area_km2=20.0):
        self.key = key
        hsh = hashlib.md5(key.encode())
        for p in polys:  # the shape itself is part of the cache key (renamed/edited polygons never go stale)
            for r in p:
                hsh.update(np.ascontiguousarray(np.round(r, 4)).tobytes())
        cache = os.path.join(C.CACHE, "region_" + hsh.hexdigest()[:16] + ".pkl")
        if os.path.exists(cache):
            self.parts = pickle.load(open(cache, "rb"))
        else:
            keep = [p for p in polys if poly_area_km2([p]) >= min_area_km2] or polys
            self.parts = [Part(p) for p in keep]
            pickle.dump(self.parts, open(cache, "wb"))
        self.area_km2 = sum(poly_area_km2([p]) for p in polys) if polys else 0
        self.bbox = (min(p.bbox[0] for p in self.parts), min(p.bbox[1] for p in self.parts),
                     max(p.bbox[2] for p in self.parts), max(p.bbox[3] for p in self.parts))

    @classmethod
    def of(cls, codes, clip=None):
        cs = countries()
        polys = []
        for c in codes:
            polys += cs[c]
        if clip is not None:
            polys = clip_polys(polys, clip)
        key = ",".join(codes) + ("|clip" + str(np.round(np.asarray(clip), 2).tolist()) if clip is not None else "")
        return cls(key, polys)

    def coverage(self, frame):
        """Alpha 0..1 (float32, HxW) of this region in a rendered frame."""
        lon, lat, hit = frame["lon"], frame["lat"], frame["hit"]
        H, W = lon.shape
        out = np.zeros((H, W), np.float32)
        # coarse grid for fast bbox rejection
        sl, sa, sh = lon[::8, ::8], lat[::8, ::8], hit[::8, ::8]
        for p in self.parts:
            b = p.bbox
            m = sh & (sl >= b[0] - 0.5) & (sl <= b[2] + 0.5) & (sa >= b[1] - 0.5) & (sa <= b[3] + 0.5)
            if not m.any():
                continue
            ys, xs = np.nonzero(m)
            y0, y1 = max(0, ys.min() * 8 - 8), min(H, ys.max() * 8 + 16)
            x0, x1 = max(0, xs.min() * 8 - 8), min(W, xs.max() * 8 + 16)
            a = p.sample(lon[y0:y1, x0:x1], lat[y0:y1, x0:x1]).astype(np.float32) / 255.0
            np.maximum(out[y0:y1, x0:x1], a, out=out[y0:y1, x0:x1])
        out *= hit
        return out


def haversine_km(lat0, lon0, lat, lon):
    la0, lo0 = math.radians(lat0), math.radians(lon0)
    la, lo = np.radians(lat), np.radians(lon)
    a = np.sin((la - la0) / 2) ** 2 + math.cos(la0) * np.cos(la) * np.sin((lo - lo0) / 2) ** 2
    return 2 * 6371 * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def fbm(lat, lon, scale=1.0, seed=0):
    """Cheap smooth noise on the sphere (sum of sines), used to wobble growth fronts."""
    rng = np.random.default_rng(seed)
    out = np.zeros_like(lat)
    for k in range(5):
        f = (1.6 ** k) * scale
        a, b, c = rng.uniform(0, 6.28, 3)
        out += (np.sin(np.radians(lat) * 7 * f + a) * np.cos(np.radians(lon) * 5 * f + b)
                + np.sin(np.radians(lat + lon) * 4 * f + c)) / (1.7 ** k)
    return out / 3.0

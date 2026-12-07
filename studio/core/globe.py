"""Orthographic 3-D globe on a teal-green radial background (refs' 'meanwhile' hops).
Texture = the world satellite layer (Mercator, lat 80..-60) + polar fill."""
import math, functools
import numpy as np
import cv2
from . import geo
from .stage import W, H, ease, lerp

CY = H * 0.47


class GlobeCam:
    """keys: [{t, at:(lon,lat), r: radius px, dur}] ; eased like the map camera, spin along the shortest way"""

    def __init__(self, keys):
        self.keys = [dict(dict(dur=0.9), **k) for k in keys]

    def at(self, t):
        ks = self.keys
        if t <= ks[0]['t']:
            k = ks[0]; return k['at'][0], k['at'][1], k['r']
        for a, b in zip(ks, ks[1:]):
            if t < b['t'] - b['dur']:
                return a['at'][0], a['at'][1], a['r']
            if t <= b['t']:
                u = ease((t - (b['t'] - b['dur'])) / b['dur'])
                dl = (b['at'][0] - a['at'][0] + 540) % 360 - 180
                return a['at'][0] + dl * u, lerp(a['at'][1], b['at'][1], u), lerp(a['r'], b['r'], u)
        k = ks[-1]; return k['at'][0], k['at'][1], k['r']


@functools.lru_cache(None)
def _bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.clip(np.hypot(xx - W / 2, yy - CY) / (H * 0.62), 0, 1)[..., None]
    c0 = np.array([31, 112, 92], np.float32); c1 = np.array([8, 52, 60], np.float32); c2 = np.array([6, 30, 44], np.float32)
    img = np.where(d < 0.6, c0 + (c1 - c0) * (d / 0.6), c1 + (c2 - c1) * ((d - 0.6) / 0.4))
    return img


def project(lon, lat, lon0, lat0, R):
    """-> x, y, visible(cos c > 0)"""
    l, p = math.radians(lon - lon0), math.radians(lat)
    p0 = math.radians(lat0)
    cosc = math.sin(p0) * math.sin(p) + math.cos(p0) * math.cos(p) * math.cos(l)
    x = R * math.cos(p) * math.sin(l)
    y = R * (math.cos(p0) * math.sin(p) - math.sin(p0) * math.cos(p) * math.cos(l))
    return W / 2 + x, CY - y, cosc


def project_np(lon, lat, lon0, lat0, R):
    l, p = np.radians(lon - lon0), np.radians(lat)
    p0 = math.radians(lat0)
    cosc = math.sin(p0) * np.sin(p) + math.cos(p0) * np.cos(p) * np.cos(l)
    x = R * np.cos(p) * np.sin(l)
    y = R * (math.cos(p0) * np.sin(p) - math.sin(p0) * np.cos(p) * np.cos(l))
    return W / 2 + x, CY - y, cosc


def render(world, lon0, lat0, R):
    """world: layer dict (img, x0, y0, N). Returns float32 RGB HxWx3."""
    out = _bg().copy()
    m = R * 0.16 + 4
    x0, x1 = int(max(0, W / 2 - R - m)), int(min(W, W / 2 + R + m))
    y0, y1 = int(max(0, CY - R - m)), int(min(H, CY + R + m))
    if x1 <= x0 or y1 <= y0:
        return out
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    X = (xx - W / 2) / R; Y = (CY - yy) / R
    rho2 = X * X + Y * Y
    inside = rho2 <= 1.0
    Z = np.sqrt(np.clip(1 - rho2, 0, 1))
    p0 = math.radians(lat0)
    lat = np.degrees(np.arcsin(np.clip(Z * math.sin(p0) + Y * math.cos(p0), -1, 1)))
    lon = lon0 + np.degrees(np.arctan2(X, Z * math.cos(p0) - Y * math.sin(p0)))
    img = world['img']; N = world['N']
    # pick a mip so we don't alias when the globe is small
    scale = 1
    px_per_deg = R * math.pi / 180
    src_per_deg = N / 360
    while src_per_deg / (scale * 2) >= px_per_deg * 1.2 and scale < 8:
        scale *= 2
    src = _mip(id(img), scale, img)
    u = (geo.wx(lon) * N - world['x0'] * N) / scale
    v = (geo.wy(np.clip(lat, -84, 84)) * N - world['y0'] * N) / scale
    tex = cv2.remap(src, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32)
    # outside the texture's latitude range: polar ice / southern ocean
    tex = np.where((lat > 79.5)[..., None], np.array([34, 92, 122], np.float32), tex)
    tex = np.where((lat < -60)[..., None] & (lat > -66)[..., None], np.array([18, 70, 100], np.float32), tex)
    tex = np.where((lat <= -66)[..., None], np.array([238, 243, 247], np.float32), tex)
    # shading: soft terminator from upper-left light + limb darkening + rim atmosphere
    L = np.array([-0.45, 0.45, 0.77]); L = L / np.linalg.norm(L)
    lam = np.clip(X * L[0] + Y * L[1] + Z * L[2], 0, 1)
    shade = (0.55 + 0.55 * lam) * (0.75 + 0.25 * Z)
    tex = tex * shade[..., None]
    rim = np.clip(1 - Z, 0, 1) ** 3
    tex = tex * (1 - rim[..., None] * 0.5) + np.array([120, 200, 230], np.float32) * rim[..., None] * 0.5
    a = np.clip((1.0 - np.sqrt(rho2)) * R * 0.8, 0, 1)[..., None]
    region = out[y0:y1, x0:x1]
    # outer glow
    glow = np.clip(1 - (np.sqrt(rho2) - 1) / 0.15, 0, 1) ** 2 * (rho2 > 1)
    region[:] = region + glow[..., None] * np.array([90, 190, 210], np.float32) * 0.35
    region[:] = region * (1 - a) + tex * a
    return out


_MIPS = {}


def _mip(key, scale, img):
    k = (key, scale)
    if k not in _MIPS:
        m = img
        s = 1
        while s < scale:
            m = cv2.resize(m, (m.shape[1] // 2, m.shape[0] // 2), interpolation=cv2.INTER_AREA); s *= 2
        _MIPS[k] = np.ascontiguousarray(m)
    return _MIPS[k]

"""Photoreal Earth renderer (CPU ray casting, numpy + OpenCV).

One unit sphere is ray-cast for every pixel. The same renderer produces the wide
globe shot and the close 'satellite map' shot, so globe <-> map transitions are a
real continuous camera flight, never a scaled flat picture.

Texture: NASA Blue Marble shaded relief + bathymetry, graded to the reference
palette, stored as a mip pyramid; regional high-res patches (~1 km/px) are
blended in automatically when the camera is close enough.
"""
import glob
import math
import os

import cv2
import numpy as np
from PIL import Image

from . import config as C

Image.MAX_IMAGE_PIXELS = None
PAD = 16


# ----------------------------------------------------------------------------- grading
def _curve(x, src_knots, dst_knots):
    return np.interp(x, src_knots, dst_knots)


def grade(img):
    """Map raw NASA colours to the reference palette (teal water, brighter natural land).
    Water and land are graded separately with quantile-matched tone curves and
    blended through a soft water mask so coastlines stay clean."""
    a = img.astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    water = np.clip(((b - r) - 18) / 20.0, 0, 1) * np.clip(((b - g) + 8) / 16.0, 0, 1)
    water = cv2.GaussianBlur(water, (0, 0), 1.2)
    out_w = np.empty_like(a)
    out_l = np.empty_like(a)
    # knots measured: NASA (p10, p50, p90) -> reference (p10, p50, p90)
    nasa_w = [(9, 26, 60), (22, 58, 110), (28, 71, 128)]
    nasa_l = [(17, 27, 7), (44, 54, 24), (143, 120, 82)]
    ref_w = [C.WATER_Q[10], C.WATER_Q[50], C.WATER_Q[90]]
    ref_l = [C.LAND_Q[10], C.LAND_Q[50], (205, 190, 140)]  # keep deserts cream, snow white
    for c in range(3):
        out_w[..., c] = _curve(a[..., c], [0, nasa_w[0][c], nasa_w[1][c], nasa_w[2][c], 200, 255],
                               [0, ref_w[0][c] * 0.55, ref_w[1][c], ref_w[2][c] * 1.06, 230, 255])
        out_l[..., c] = _curve(a[..., c], [0, nasa_l[0][c], nasa_l[1][c], nasa_l[2][c], 215, 255],
                               [0, ref_l[0][c], ref_l[1][c], ref_l[2][c], 246, 255])
    # slight extra teal shift in deep water so the ocean never reads flat navy
    out_w[..., 1] *= 1.0 + 0.10 * (1 - np.clip(a[..., 2] / 120.0, 0, 1))
    w = water[..., None]
    out = out_w * w + out_l * (1 - w)
    return np.clip(out, 0, 255).astype(np.uint8)


# ----------------------------------------------------------------------------- texture pyramid
class Source:
    """An equirectangular image covering bbox (lon0, lat0, lon1, lat1) with mip levels."""

    def __init__(self, name, path, bbox, wrap):
        self.name, self.bbox, self.wrap = name, bbox, wrap
        cache = os.path.join(C.CACHE, f"tex_{name}_L0.npy")
        if not os.path.exists(cache):
            img = grade(np.asarray(Image.open(path).convert("RGB")))
            lvl = 0
            while True:
                np.save(os.path.join(C.CACHE, f"tex_{name}_L{lvl}.npy"), img)
                if min(img.shape[:2]) < 256:
                    break
                img = cv2.resize(img, (img.shape[1] // 2, img.shape[0] // 2), interpolation=cv2.INTER_AREA)
                lvl += 1
        self.levels = []
        for f in sorted(glob.glob(os.path.join(C.CACHE, f"tex_{name}_L*.npy")), key=lambda p: int(p.rsplit("L", 1)[1][:-4])):
            img = np.load(f, mmap_mode="r")
            img = np.ascontiguousarray(img)
            if wrap:
                img = cv2.copyMakeBorder(img, PAD, PAD, PAD, PAD, cv2.BORDER_WRAP)
            else:
                img = cv2.copyMakeBorder(img, PAD, PAD, PAD, PAD, cv2.BORDER_REPLICATE)
            self.levels.append(img)
        h0, w0 = np.load(f"{C.CACHE}/tex_{name}_L0.npy", mmap_mode="r").shape[:2]
        self.deg_per_px0 = (bbox[2] - bbox[0]) / w0

    def sample(self, lon, lat, footprint_deg):
        """Trilinear sample at footprint (deg per screen pixel)."""
        lf = math.log2(max(footprint_deg / self.deg_per_px0, 1e-6))
        lf = min(max(lf, 0.0), len(self.levels) - 1.0)
        l0 = int(lf)
        l1 = min(l0 + 1, len(self.levels) - 1)
        fr = lf - l0
        out = self._sample_level(l0, lon, lat)
        if fr > 0.02 and l1 != l0:
            out = cv2.addWeighted(out, 1 - fr, self._sample_level(l1, lon, lat), fr, 0)
        return out

    def _sample_level(self, l, lon, lat):
        img = self.levels[l]
        h, w = img.shape[0] - 2 * PAD, img.shape[1] - 2 * PAD
        lon0, lat0, lon1, lat1 = self.bbox
        lo = lon
        if self.wrap:
            lo = (lon - lon0) % 360.0 + lon0
        mx = ((lo - lon0) / (lon1 - lon0) * w - 0.5 + PAD).astype(np.float32)
        my = ((lat1 - lat) / (lat1 - lat0) * h - 0.5 + PAD).astype(np.float32)
        return cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


class EarthTexture:
    def __init__(self):
        self.base = Source("base", os.path.join(C.DATA, "earth_base_10k.jpg"), (-180, -90, 180, 90), True)
        self.patches = []
        for p in sorted(glob.glob(os.path.join(C.DATA, "patch_*.jpg"))):
            name = os.path.basename(p)[6:-4]
            bbox = tuple(map(float, open(p[:-4] + ".bbox").read().split()))
            self.patches.append(Source(name, p, bbox, False))

    def water(self, lon, lat):
        """0..1 water mask (from the graded base texture), sampled per pixel."""
        if not hasattr(self, "_water"):
            path = os.path.join(C.CACHE, "water_mask.npy")
            if not os.path.exists(path):
                b = np.load(os.path.join(C.CACHE, "tex_base_L0.npy")).astype(np.float32)
                w = np.clip(((b[..., 2] - b[..., 0]) - 25) / 25.0, 0, 1)
                w = cv2.GaussianBlur(w, (0, 0), 1.0)
                np.save(path, (w * 255).astype(np.uint8))
            m = np.load(path)
            self._water = cv2.copyMakeBorder(m, PAD, PAD, PAD, PAD, cv2.BORDER_WRAP)
        h, w = self._water.shape[0] - 2 * PAD, self._water.shape[1] - 2 * PAD
        mx = ((lon + 180) / 360 * w - 0.5 + PAD).astype(np.float32)
        my = ((90 - lat) / 180 * h - 0.5 + PAD).astype(np.float32)
        return cv2.remap(self._water, mx, my, cv2.INTER_LINEAR).astype(np.float32) / 255.0

    def sample(self, lon, lat, footprint):
        col = self.base.sample(lon, lat, footprint)
        if footprint > self.base.deg_per_px0 * 1.6:
            return col
        for s in self.patches:
            lon0, lat0, lon1, lat1 = s.bbox
            inside = (lon > lon0) & (lon < lon1) & (lat > lat0) & (lat < lat1)
            if not inside.any():
                continue
            ys, xs = np.nonzero(inside)
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            sub_lon, sub_lat = lon[y0:y1, x0:x1], lat[y0:y1, x0:x1]
            pc = s.sample(sub_lon, sub_lat, footprint)
            feather = 1.2  # degrees
            m = np.minimum.reduce([sub_lon - lon0, lon1 - sub_lon, sub_lat - lat0, lat1 - sub_lat]) / feather
            # fade the patch in as the camera gets closer (no popping)
            closeness = np.clip((self.base.deg_per_px0 * 1.6 - footprint) / (self.base.deg_per_px0 * 0.8), 0, 1)
            m = (np.clip(m, 0, 1) * closeness).astype(np.float32)[..., None]
            region = col[y0:y1, x0:x1].astype(np.float32)
            col[y0:y1, x0:x1] = (region * (1 - m) + pc.astype(np.float32) * m).astype(np.uint8)
        return col


# ----------------------------------------------------------------------------- camera geometry
def ll2vec(lat, lon):
    la, lo = np.radians(lat), np.radians(lon)
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1)


class View:
    """Camera looking at the Earth.
    lat, lon : the surface point the camera is aimed at (screen centre)
    alt      : altitude above the surface in Earth radii
    roll     : screen rotation in degrees (positive = clockwise)
    tilt     : pitch away from straight-down in degrees (horizon-ward towards screen top)
    sx, sy   : screen offset of the aim point, fraction of width/height (globe framing)
    """

    def __init__(self, lat=0.0, lon=0.0, alt=C.GLOBE_ALT, roll=0.0, tilt=0.0, sx=0.0, sy=0.0):
        self.lat, self.lon, self.alt, self.roll, self.tilt, self.sx, self.sy = lat, lon, alt, roll, tilt, sx, sy

    def basis(self):
        n = ll2vec(self.lat, self.lon)
        z = np.array([0.0, 0.0, 1.0])
        east = np.cross(z, n)
        if np.linalg.norm(east) < 1e-6:
            east = np.array([0.0, 1.0, 0.0])
        east /= np.linalg.norm(east)
        north = np.cross(n, east)
        t = math.radians(self.tilt)
        # camera sits above aim point, pulled back toward the south when tilted
        D = 1.0 + self.alt
        pos = n + self.alt * (n * math.cos(t) - north * math.sin(t))
        fwd = n - pos
        fwd /= np.linalg.norm(fwd)
        up = north - fwd * np.dot(north, fwd)
        up /= np.linalg.norm(up)
        right = np.cross(fwd, up)
        r = math.radians(self.roll)
        up, right = up * math.cos(r) + right * math.sin(r), right * math.cos(r) - up * math.sin(r)
        return pos, fwd, up, right

    def footprint_deg(self, H):
        return math.degrees(self.alt * 2 * math.tan(math.radians(C.VFOV_DEG) / 2) / H)


def rays(view, W, H):
    pos, fwd, up, right = view.basis()
    th = math.tan(math.radians(C.VFOV_DEG) / 2)
    tw = th * W / H
    xs = ((np.arange(W, dtype=np.float32) + 0.5) / W * 2 - 1 - 2 * view.sx) * tw
    ys = (1 - (np.arange(H, dtype=np.float32) + 0.5) / H * 2 + 2 * view.sy) * th
    X, Y = np.meshgrid(xs, ys)
    d = fwd[None, None, :] + X[..., None] * right[None, None, :] + Y[..., None] * up[None, None, :]
    d = d / np.linalg.norm(d, axis=-1, keepdims=True)
    return pos.astype(np.float32), d.astype(np.float32)


def project(view, lat, lon, W, H):
    """World (lat, lon) -> screen (x, y, visible). Works on scalars or arrays."""
    pos, fwd, up, right = view.basis()
    p = ll2vec(np.asarray(lat, float), np.asarray(lon, float))
    v = p - pos
    z = v @ fwd
    th = math.tan(math.radians(C.VFOV_DEG) / 2)
    tw = th * W / H
    x = (v @ right) / z / tw
    y = (v @ up) / z / th
    sx = (x + 1 + 2 * view.sx) / 2 * W
    sy = (1 - y + 2 * view.sy) / 2 * H
    # visible if facing camera
    vis = (p * (pos - p)).sum(-1) > 0
    return sx, sy, vis


# ----------------------------------------------------------------------------- background
_bg_cache = {}


def space_background(W, H):
    key = (W, H)
    if key not in _bg_cache:
        y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        top, mid, bot = (np.array(c, np.float32) for c in (C.BG_TOP, C.BG_MID, C.BG_BOTTOM))
        g = np.where(y < 0.5, top + (mid - top) * (y / 0.5), mid + (bot - mid) * ((y - 0.5) / 0.5))
        g = np.broadcast_to(g, (H, W, 3)).copy()
        # subtle radial lift behind the globe
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.hypot((xx - W / 2) / W, (yy - H * 0.45) / W)
        g += (np.exp(-(r / 0.55) ** 2) * 14)[..., None] * np.array([0.2, 1.0, 0.9], np.float32)
        # faint star sparkle
        rng = np.random.default_rng(7)
        n = int(W * H / 9000)
        sx, sy = rng.integers(0, W, n), rng.integers(0, H, n)
        g[sy, sx] += rng.uniform(10, 45, (n, 1)).astype(np.float32)
        g = cv2.GaussianBlur(g, (0, 0), 0.6)
        _bg_cache[key] = g
    return _bg_cache[key]


# ----------------------------------------------------------------------------- render
class EarthRenderer:
    def __init__(self):
        self.tex = EarthTexture()

    def render(self, view, W, H, prev_view=None, rim_color=None, want_water=False):
        """Returns dict with rgb float32 image, lat/lon of every pixel, hit mask,
        per-pixel world points, and per-pixel motion (for motion blur)."""
        pos, d = rays(view, W, H)
        b = d @ pos
        c = float(pos @ pos) - 1.0
        disc = b * b - c
        hit = disc > 0
        t = -b - np.sqrt(np.maximum(disc, 0))
        P = pos[None, None, :] + d * t[..., None]
        lat = np.degrees(np.arcsin(np.clip(P[..., 2], -1, 1)))
        lon = np.degrees(np.arctan2(P[..., 1], P[..., 0]))
        foot = view.footprint_deg(H)
        col = self.tex.sample(lon.astype(np.float32), lat.astype(np.float32), foot).astype(np.float32)

        # crisp relief like the references (mild unsharp mask on the texture)
        col = col + 0.55 * (col - cv2.GaussianBlur(col, (0, 0), 1.3))
        # lighting: broad soft key from upper-left-front + gentle limb darkening
        N = P
        V = -d
        ndv = np.clip((N * V).sum(-1), 0, 1)
        _, fwd, up, right = view.basis()
        L = -fwd * 0.75 + up * 0.45 - right * 0.35
        L /= np.linalg.norm(L)
        ndl = np.clip((N * L).sum(-1), 0, 1)
        shade = 0.73 + 0.25 * ndl
        shade *= 0.55 + 0.45 * ndv ** 0.35
        col *= shade[..., None]
        rim = (1 - ndv) ** 3.2
        rimc = np.array(rim_color if rim_color is not None else C.ATMO_RIM, np.float32)
        col += rim[..., None] * rimc * 0.55

        bg = space_background(W, H)
        img = np.where(hit[..., None], col, bg)
        # atmosphere halo outside the limb
        perp = np.sqrt(np.maximum(c + 1 - b * b, 0))  # closest ray distance to centre
        sph_px = 1.0 / (view.alt + 1) / (2 * math.tan(math.radians(C.VFOV_DEG) / 2)) * H  # ~ globe radius px
        halo_w = max(0.012, 6.0 / max(sph_px, 1))
        halo = np.exp(-np.maximum(perp - 1, 0) / halo_w) * (~hit) * (b < 0)
        img += halo[..., None] * rimc * 0.42
        halo2 = np.exp(-np.maximum(perp - 1, 0) / (halo_w * 5)) * (~hit) * (b < 0)
        img += halo2[..., None] * np.array((40, 140, 140), np.float32) * 0.25

        flow = None
        if prev_view is not None:
            x0, y0, _ = project(prev_view, lat, lon, W, H)
            gx, gy = np.meshgrid(np.arange(W, dtype=np.float32) + 0.5, np.arange(H, dtype=np.float32) + 0.5)
            fx = np.where(hit, gx - x0, 0).astype(np.float32)
            fy = np.where(hit, gy - y0, 0).astype(np.float32)
            flow = (fx, fy)
        out = dict(rgb=img, lat=lat.astype(np.float32), lon=lon.astype(np.float32), hit=hit, flow=flow,
                   footprint=foot, alt=view.alt)
        if want_water:
            out["water"] = self.tex.water(out["lon"], out["lat"]) * hit
        return out

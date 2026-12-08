"""Food territories and food-world effects (reference r2 look: countries turned into food).

FoodLayer  : a territory filled with a food texture glued to the globe (lat/lon tiling, mip-mapped),
             with 3D thickness (side wall + drop shadow + rim light), bake-in growth, gloss, melt drips,
             animated offset (a piece breaking off), bubbles (curry).
SoupOcean  : oceans turn into soup (grow from origins), bubbles, floating food pieces.
heat_fx    : summer heat: warm grade, haze ripple, sun glare.
steam_fx   : steam wisps over the globe.
"""
import functools
import math
import os

import cv2
import numpy as np
from PIL import Image

from . import config as C
from . import geo
from .anim import ease, smoothstep
from .overlay import Layer

FOOD = os.path.join(C.ROOT, "assets", "food")


def make_seamless(img, feather=0.22):
    """Hide tile seams: cross-fade the image with a copy rolled by half its size, using a weight that is 1 in the
    middle of the tile and 0 at its borders (where the rolled copy is seam-free)."""
    h, w = img.shape[:2]
    ry = np.clip(np.minimum(np.arange(h), h - 1 - np.arange(h)) / (feather * h), 0, 1)
    rx = np.clip(np.minimum(np.arange(w), w - 1 - np.arange(w)) / (feather * w), 0, 1)
    wgt = (np.minimum(ry[:, None], rx[None, :]) ** 1.5)[..., None]
    rolled = np.roll(np.roll(img, h // 2, 0), w // 2, 1)
    return img * wgt + rolled * (1 - wgt)


@functools.lru_cache(maxsize=32)
def texture(name):
    img = np.asarray(Image.open(os.path.join(FOOD, name + ".jpg")).convert("RGB")).astype(np.float32)
    if name != "burger_edge":
        img = make_seamless(img)
    levels = [img]
    while min(levels[-1].shape[:2]) > 32:
        levels.append(cv2.pyrDown(levels[-1]))
    return levels


def sample_tiled(name, u, v, texels_per_px):
    """u, v in texture repeats (any real). Picks a mip level from the screen footprint."""
    levels = texture(name)
    lvl = int(np.clip(math.log2(max(texels_per_px, 1e-6)), 0, len(levels) - 1))
    img = levels[lvl]
    h, w = img.shape[:2]
    mx = ((u % 1.0) * w).astype(np.float32)
    my = ((v % 1.0) * h).astype(np.float32)
    return cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def _shift_down(m, k):
    if k <= 0:
        return m
    out = np.zeros_like(m)
    out[k:] = m[:-k]
    return out


class FoodLayer(Layer):
    def __init__(self, region, food, tile_deg=4.0, thickness=0.010, edge=None, gloss=0.0, bubbles=False,
                 offset=(), melt=None, opacity=0.98, relief=0.18, water_only=False, **kw):
        """food      : texture name in assets/food (pizza, sausage, ...)
        tile_deg     : size of one texture repeat in degrees (smaller = bigger pepperoni)
        thickness    : side-wall height as a fraction of frame height (scaled by zoom)
        edge         : texture for the side wall (e.g. 'burger_edge'); default darker food
        gloss        : moving specular sheen strength (syrup, chocolate, sausage)
        offset       : [(t, dlat, dlon)] eased translation (Sicily slice breaking off)
        melt         : dict(t0, t1, length) downhill drips in screen space"""
        kw.setdefault("border", 0.0)
        super().__init__(region, color=(255, 255, 255), opacity=opacity, **kw)
        self.food, self.tile_deg, self.thickness, self.edge = food, tile_deg, thickness, edge
        self.gloss, self.bubbles, self.offset, self.melt, self.relief = gloss, bubbles, sorted(offset), melt, relief
        self.water_only = water_only
        b = region.bbox
        self.lat0 = (b[1] + b[3]) / 2
        self.seed = sum(map(ord, region.key)) % 997

    # ---- helpers
    def _off(self, t):
        if not self.offset:
            return 0.0, 0.0
        o = self.offset
        if t <= o[0][0]:
            return o[0][1], o[0][2]
        for a, b in zip(o, o[1:]):
            if a[0] <= t < b[0]:
                q = ease((t - a[0]) / (b[0] - a[0]), "outback")
                return a[1] + (b[1] - a[1]) * q, a[2] + (b[2] - a[2]) * q
        return o[-1][1], o[-1][2]

    def _frame_off(self, frame, t):
        dla, dlo = self._off(t)
        if dla == 0 and dlo == 0:
            return frame
        f = dict(frame)
        f["lat"] = frame["lat"] - dla
        f["lon"] = frame["lon"] - dlo
        return f

    def fill(self, frame, t, base):
        lat, lon = frame["lat"], frame["lon"]
        k = math.cos(math.radians(self.lat0))
        u = lon * k / self.tile_deg
        v = -lat / self.tile_deg
        tex_px = texture(self.food)[0].shape[1]
        tpp = frame["footprint"] * k / self.tile_deg * tex_px
        col = sample_tiled(self.food, u, v, tpp)
        if self.relief:
            L = (base[..., 0] * 0.3 + base[..., 1] * 0.55 + base[..., 2] * 0.15) / 255.0
            col = col * (1 + self.relief * (L - 0.4))[..., None]
        if self.gloss:
            ph = (u + v) * 2.3 - t * 0.35
            sh = np.clip(np.sin(ph * 2 * math.pi), 0, 1) ** 8
            col = col + self.gloss * 120 * sh[..., None]
        return col

    def composite(self, frame, t, img, W):
        if not self.active(t):
            return img
        fo = self._frame_off(frame, t)
        a, front = self.alpha(fo, t)
        if a.max() < 0.003:
            return img
        H = img.shape[0]
        alt = frame.get("alt", 1.0)
        th = int(np.clip(self.thickness * H * (1.0 / max(alt, 0.05)) ** 0.35, 2, 0.05 * H))
        if self.reveal:  # rise while baking
            th = int(th * min(1.0, max(0.15, (t - self.reveal["t0"]) / 0.5)))
        mlen = 0
        if self.melt and t >= self.melt["t0"]:
            mlen = int(self.melt["length"] * H * ease((t - self.melt["t0"]) / (self.melt["t1"] - self.melt["t0"]), "inout"))
        ys, xs = np.nonzero(a > 0.002)
        m = th * 3 + mlen + 12
        y0, y1 = max(0, ys.min() - m), min(H, ys.max() + m + 1)
        x0, x1 = max(0, xs.min() - m), min(img.shape[1], xs.max() + m + 1)
        sub = {k: (v[y0:y1, x0:x1] if isinstance(v, np.ndarray) and v.ndim >= 2 else v) for k, v in fo.items()}
        A = a[y0:y1, x0:x1]
        if self.water_only and "water" in sub:
            A = A * np.clip(sub["water"] * 1.4, 0, 1)
        out = img[y0:y1, x0:x1]
        col = self.fill(sub, t, out)
        # melting drips (screen space, run downwards with per-column random length)
        if mlen > 1:
            rng = np.random.default_rng(self.seed)
            cols = A.shape[1]
            base_n = rng.uniform(0, 1, (1, max(2, cols // 6))).astype(np.float32) ** 3
            nz = cv2.resize(base_n, (cols, 1), interpolation=cv2.INTER_CUBIC)[0]
            nz = np.clip(0.12 + 0.88 * nz, 0.05, 1.0)
            lim = (nz * mlen).astype(np.int32)
            melted = A.copy()
            mcol = col.copy()
            step = max(1, mlen // 40)
            for k in range(step, mlen + 1, step):
                sh = _shift_down(A, k) * (k <= lim)[None, :]
                upd = sh > melted
                melted = np.maximum(melted, sh)
                if upd.any():
                    mcol[upd] = _shift_down(col, k)[upd]
            # rounded drip ends
            melted = cv2.GaussianBlur(melted, (0, 0), 2.5)
            melted = np.clip((melted - 0.42) * 2.6, 0, 1)
            A = np.maximum(A, melted)
            col = mcol * 0.92 + 20
        # drop shadow
        Ad = cv2.dilate(A, np.ones((3, 3), np.uint8))
        sh = cv2.GaussianBlur(np.roll(np.roll(Ad, th + 3, 0), th // 2 + 2, 1), (0, 0), th * 0.8 + 2) * 0.45
        out = out * (1 - (sh * (1 - A))[..., None])
        # side wall
        if th > 1:
            ker = np.ones((th + 1, 1), np.uint8)
            down = cv2.dilate(A, ker, anchor=(0, th))  # anchor at the bottom row -> extends DOWNWARDS
            wallm = np.clip(down - A, 0, 1)
            if self.edge:
                strip = texture(self.edge)[0]
                sh_, sw_ = strip.shape[:2]
                yy = np.arange(A.shape[0], dtype=np.float32)[:, None]
                # vertical position inside the wall: distance below the nearest top pixel
                dist = cv2.distanceTransform((A < 0.5).astype(np.uint8), cv2.DIST_L2, 3)
                vv = np.clip(dist / max(th, 1), 0, 0.999) * (sh_ - 1)
                xx = (np.arange(A.shape[1], dtype=np.float32)[None, :] * (sw_ / max(1, A.shape[1])) * 0.6 + 0 * yy) % (sw_ - 1)
                wcol = cv2.remap(strip, xx.astype(np.float32) + 0 * vv, vv.astype(np.float32), cv2.INTER_LINEAR)
            else:
                wcol = _shift_down(col, th // 2) * 0.62
            out = out * (1 - wallm[..., None]) + wcol * wallm[..., None]
            # dark contact line at the base of the wall
            k2 = max(1, th - 2)
            base_line = np.clip(down - cv2.dilate(A, np.ones((k2 + 1, 1), np.uint8), anchor=(0, k2)), 0, 1)
            out = out * (1 - 0.35 * base_line[..., None])
        # top surface + rim light on upper edges
        if self.flash and self.reveal:
            dt = (t - self.reveal["t0"]) * 30
            wf = 1.0 if dt < 3 else max(0.0, 1 - (dt - 3) / 12.0)
            if wf > 0:
                col = col * (1 - wf * 0.85) + 255 * wf * 0.85
        rim = np.clip(A - _shift_down(A, 2), 0, 1)
        col = col + 70 * rim[..., None]
        edge = np.clip(cv2.dilate(A, np.ones((3, 3), np.uint8)) - cv2.erode(A, np.ones((3, 3), np.uint8)), 0, 1)
        col = col * (1 - 0.35 * edge[..., None])
        out = out * (1 - (A * self.opacity)[..., None]) + col * (A * self.opacity)[..., None]
        if self.bubbles:
            out = self._bubbles(out, A, sub, t)
        if front is not None and self.front_glow:
            fr = front[y0:y1, x0:x1] * (A > 0.01)
            out = out + fr[..., None] * 90
        img[y0:y1, x0:x1] = out
        return img

    def _bubbles(self, out, A, sub, t):
        """curry bubbles: small rings that swell and pop, glued to lat/lon cells."""
        lat, lon = sub["lat"], sub["lon"]
        cell = self.tile_deg * 0.35
        gi, gj = np.floor(lat / cell), np.floor(lon / cell)
        h = (np.sin(gi * 12.9898 + gj * 78.233) * 43758.5453) % 1.0
        cx = (gj + 0.25 + 0.5 * ((h * 7.3) % 1)) * cell
        cy = (gi + 0.25 + 0.5 * ((h * 3.1) % 1)) * cell
        life = ((t * 0.9 + h * 5) % 1.0)
        r = cell * 0.22 * np.sin(np.pi * life) * (h > 0.45)
        d = np.hypot((lon - cx) * math.cos(math.radians(self.lat0)), lat - cy)
        ring = np.clip(1 - np.abs(d - r) / (cell * 0.03 + 1e-6), 0, 1) * (r > 0)
        fillb = np.clip(1 - d / (r + 1e-6), 0, 1) * (r > 0)
        out = out * (1 - 0.12 * fillb[..., None]) + 255 * (0.55 * ring * A)[..., None]
        return out


# ----------------------------------------------------------------------------- soup ocean
class SoupOcean:
    """Turns water pixels into soup, growing from origins; bubbles + floating food pieces."""

    def __init__(self, t0, t1, origins, pieces=(), tile_deg=9.0, radius_km=21000):
        self.t0, self.t1, self.origins, self.tile_deg, self.radius_km = t0, t1, origins, tile_deg, radius_km
        rng = np.random.default_rng(5)
        self.pieces = []  # (lat, lon, food, size_deg, phase)
        names = list(pieces) or ["pizza", "sushi", "sausage", "chocolate", "croissant", "dumpling", "pancake", "burger_bun"]
        for i in range(70):
            lat = float(rng.uniform(-55, 60))
            lon = float(rng.uniform(-180, 180))
            self.pieces.append((lat, lon, names[i % len(names)], float(rng.uniform(3.5, 6.0)), float(rng.uniform(0, 6.28))))

    def composite(self, frame, t, img, W):
        if t < self.t0:
            return img
        p = ease((t - self.t0) / max(1e-3, self.t1 - self.t0), "inout")
        lat, lon, water = frame["lat"], frame["lon"], frame.get("water")
        if water is None:
            return img
        grow = np.zeros_like(lat)
        for la, lo in self.origins:
            d = geo.haversine_km(la, lo, lat, lon) + geo.fbm(lat, lon, 1.0, seed=11) * 900
            grow = np.maximum(grow, np.clip((p * self.radius_km - d) / 700, 0, 1))
        a = (water * grow * frame["hit"]).astype(np.float32)
        if a.max() < 0.003:
            return img
        u = lon / self.tile_deg + 0.03 * t
        v = -lat / self.tile_deg + 0.02 * math.sin(t * 0.7)
        tpp = frame["footprint"] / self.tile_deg * texture("soup")[0].shape[1]
        col = sample_tiled("soup", u, v, tpp)
        L = img.mean(2, keepdims=True) / 255.0
        col = col * (0.75 + 0.5 * L)  # keep a hint of the sea-floor relief / globe shading
        # bubbles
        cell = 3.5
        gi, gj = np.floor(lat / cell), np.floor(lon / cell)
        h = (np.sin(gi * 12.9898 + gj * 78.233) * 43758.5453) % 1.0
        cx, cy = (gj + 0.3 + 0.4 * ((h * 7.3) % 1)) * cell, (gi + 0.3 + 0.4 * ((h * 3.1) % 1)) * cell
        life = (t * 0.8 + h * 7) % 1.0
        r = cell * 0.2 * np.sin(np.pi * life) * (h > 0.4)
        d = np.hypot((lon - cx) * np.cos(np.radians(lat)), lat - cy)
        ring = np.clip(1 - np.abs(d - r) / 0.12, 0, 1) * (r > 0)
        col = col + 120 * ring[..., None]
        img = img * (1 - a[..., None]) + col * a[..., None]
        return img

    def draw_pieces(self, img, view, t, W, H, project):
        p = ease((t - self.t0 - 0.6) / max(1e-3, self.t1 - self.t0), "inout")
        if p <= 0:
            return img
        for i, (la, lo, food, sz, ph) in enumerate(self.pieces):
            la2 = la + 0.6 * math.sin(t * 0.5 + ph)
            lo2 = lo + 0.9 * math.cos(t * 0.4 + ph)
            x, y, vis = project(view, la2, lo2, W, H)
            if not bool(vis):
                continue
            px = sz / max(view.footprint_deg(H), 1e-4)
            px *= min(1.0, p * 1.4 - (i % 7) * 0.05)
            if px < 4:
                continue
            img = _piece(img, food, float(x), float(y), px, t * 20 + ph * 57)
        return img


@functools.lru_cache(maxsize=16)
def _piece_sprite(food, size):
    s = int(size)
    tex = cv2.resize(texture(food)[0], (s, s), interpolation=cv2.INTER_AREA)
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    r = s * 0.46
    blob = np.hypot(xx - s / 2, (yy - s / 2) * 1.12) + 0.06 * s * np.sin(np.arctan2(yy - s / 2, xx - s / 2) * 5)
    a = np.clip((r - blob) / 1.5, 0, 1)
    edge = np.clip(1 - np.abs(r - blob) / 1.6, 0, 1)
    rgb = tex * (1 - 0.6 * edge[..., None]) + 20 * edge[..., None]
    return np.dstack([rgb, a * 255]).astype(np.float32)


def _piece(img, food, x, y, px, rot):
    from .flagart import alpha_blit
    spr = _piece_sprite(food, int(min(px, 160)) // 4 * 4 + 8).astype(np.uint8)
    sc = px / spr.shape[0]
    # small shadow
    H, W = img.shape[:2]
    return alpha_blit(img, spr, x, y, sc, 1.0, rot % 360)


# ----------------------------------------------------------------------------- screen fx
def heat_fx(img, t, strength):
    """summer heat: warm grade + vertical haze ripple + sun glare top-right."""
    if strength <= 0.001:
        return img
    H, W = img.shape[:2]
    img = img * np.array([1 + 0.10 * strength, 1 + 0.02 * strength, 1 - 0.12 * strength], np.float32)
    gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    dy = np.sin(gx * 0.035 + t * 9) * np.sin(gy * 0.02 - t * 4) * 3.0 * strength * (W / 1080)
    dx = np.sin(gy * 0.03 + t * 7) * 1.5 * strength * (W / 1080)
    img = cv2.remap(img, gx + dx, gy + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    r = np.hypot(gx - W * 0.92, gy - H * 0.04) / W
    glare = np.exp(-(r / 0.38) ** 2) * strength
    img = img + glare[..., None] * np.array([255, 190, 90], np.float32) * 0.55
    return img


def steam_fx(img, t, strength, seed=3, cx=0.5, top=0.25, width=0.75):
    """thin white steam wisps rising from the top of the globe (soup steam)."""
    if strength <= 0.001:
        return img
    H, W = img.shape[:2]
    rng = np.random.default_rng(seed)
    sw, shh = W // 4, H // 4
    layer = np.zeros((shh, sw), np.float32)
    for i in range(18):
        x0 = (cx + rng.uniform(-0.5, 0.5) * width) * sw
        sp = rng.uniform(0.25, 0.45)
        ph = rng.uniform(0, 1)
        life = (t * sp + ph) % 1.0
        y = (top + 0.02 - 0.16 * life) * shh
        x = x0 + math.sin(t * 1.7 + i * 1.3) * sw * 0.02 * (1 + life)
        ax = int(max(1, (3 + 10 * life) * W / 1080))
        ay = int(max(1, (8 + 22 * life) * W / 1080))
        cv2.ellipse(layer, (int(x), int(y)), (ax, ay), 0, 0, 360, float(math.sin(math.pi * life) * 0.5), -1)
    layer = cv2.GaussianBlur(layer, (0, 0), 3 * W / 1080)
    layer = cv2.resize(layer, (W, H), interpolation=cv2.INTER_LINEAR) * strength
    return img * (1 - layer[..., None] * 0.35) + 250 * layer[..., None] * 0.35

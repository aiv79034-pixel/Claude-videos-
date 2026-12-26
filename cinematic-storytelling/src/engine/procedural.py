"""Procedural atmosphere: fog, dust/firefly particles, light leaks, god rays, neural pulses.
All outputs are linear-light float32 and resolution independent (they read W, H from core)."""
import math, numpy as np, cv2
from .core import W, H, clamp
from . import img as I

_NOISE = {}


def noise_tex(seed=0, size=512, octaves=5, persistence=0.55):
    """Tileable fBm value-noise texture in 0..1 (cached)."""
    k = (seed, size, octaves)
    if k in _NOISE: return _NOISE[k]
    rng = np.random.default_rng(seed); acc = np.zeros((size, size), np.float32); amp, tot = 1.0, 0.0
    for o in range(octaves):
        n = 4 * 2 ** o
        g = rng.random((n, n)).astype(np.float32)
        g = np.tile(g, (3, 3))
        up = cv2.resize(g, (size * 3, size * 3), interpolation=cv2.INTER_CUBIC)[size:2 * size, size:2 * size]
        acc += up * amp; tot += amp; amp *= persistence
    acc /= tot; acc = (acc - acc.min()) / (acc.max() - acc.min())
    _NOISE[k] = acc
    return acc


def sample_noise(tex, scale, ox, oy, size=None, stretch=1.0):
    """Sample a tileable texture over the frame: scale = texture repeats per frame height."""
    w, h = size or (W, H); n = tex.shape[0]
    s = n * scale / h
    M = np.float32([[s / stretch, 0, ox * n], [0, s, oy * n]])
    return cv2.warpAffine(tex, M, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_WRAP)


def fog(t, color=(0.20, 0.30, 0.38), density=0.35, scale=1.2, speed=(0.012, 0.003), seed=1, low=0.35, high=0.85,
        vertical=None, size=None):
    """Drifting volumetric-looking fog as (rgb, alpha). vertical: (y0, y1) frame fractions where fog is densest."""
    w, h = size or (W, H)
    a = sample_noise(noise_tex(seed), scale, speed[0] * t, speed[1] * t, (w, h), stretch=1.8)
    b = sample_noise(noise_tex(seed + 7), scale * 2.3, -speed[0] * 1.7 * t + 0.3, speed[1] * 0.5 * t + 0.6, (w, h), stretch=1.4)
    n = a * 0.65 + b * 0.35
    al = np.clip((n - low) / (high - low), 0, 1) * density
    if vertical is not None:
        y = np.linspace(0, 1, h, dtype=np.float32)[:, None]; y0, y1 = vertical
        al = al * np.clip(1 - np.abs((y - (y0 + y1) / 2) / max(1e-3, (y1 - y0) / 2)), 0, 1) ** 1.5
    return np.float32(color) * np.ones((h, w, 3), np.float32), al.astype(np.float32)


def apply_fog(frame, t, **kw):
    rgb, a = fog(t, size=(frame.shape[1], frame.shape[0]), **kw)
    return frame * (1 - a[..., None]) + rgb * a[..., None]


class Particles:
    """Floating motes in a 3D box in front of the camera. z in (0.15..1): smaller z = nearer = bigger + blurrier.
    freeze_at: positions stop evolving after that time (time-freeze), camera still moves them in parallax."""

    def __init__(self, n=140, seed=3, color=(1.0, 0.78, 0.45), size=2.2, drift=(0.004, -0.010), twinkle=True):
        r = np.random.default_rng(seed)
        self.p = np.c_[r.random(n) * 1.6 - 0.3, r.random(n) * 1.6 - 0.3, 0.15 + r.random(n) * 0.85].astype(np.float32)
        self.ph = r.random(n).astype(np.float32) * 6.28; self.sp = (0.5 + r.random(n)).astype(np.float32)
        self.color = np.float32(color); self.size = size; self.drift = drift; self.tw = twinkle

    def render(self, t, cam_x=0.0, cam_y=0.0, zoom=1.0, intensity=1.0, freeze_at=None, size=None, focus_z=None):
        w, h = size or (W, H); te = t if freeze_at is None else min(t, freeze_at)
        out = np.zeros((h, w, 3), np.float32)
        sc = h / 2560
        buckets = [(0.15, 0.4, 3.0), (0.4, 0.7, 1.2), (0.7, 1.01, 0.5)]
        for z0, z1, bl in buckets:
            layer = np.zeros((h, w), np.float32)
            sel = (self.p[:, 2] >= z0) & (self.p[:, 2] < z1)
            for (px, py, pz), ph, sp in zip(self.p[sel], self.ph[sel], self.sp[sel]):
                x = px + self.drift[0] * te * sp / pz + 0.01 * math.sin(te * 0.7 * sp + ph)
                y = py + self.drift[1] * te * sp / pz + 0.008 * math.cos(te * 0.5 * sp + ph)
                x = ((x - 0.5 - cam_x / pz) * zoom / (0.6 + pz * 0.4)) + 0.5
                y = ((y - 0.5 - cam_y / pz) * zoom / (0.6 + pz * 0.4)) + 0.5
                if not (-0.05 < x < 1.05 and -0.05 < y < 1.05): continue
                b = 0.55 + 0.45 * math.sin(te * 2.1 * sp + ph) if self.tw else 1.0
                rad = max(1.0, self.size * sc / pz)
                cv2.circle(layer, (int(x * w * 16), int(y * h * 16)), int(rad * 16), float(b), -1, cv2.LINE_AA, 4)
            blur_px = bl * sc * 6 if focus_z is None else abs((z0 + z1) / 2 - focus_z) * 14 * sc
            layer = I.blur(layer, max(0.6, blur_px))
            out += layer[..., None] * self.color
        return out * intensity


def light_leak(t, size=None, color=(1.0, 0.55, 0.25), strength=0.25, seed=0, speed=0.25):
    """Soft moving photographic light leak (additive)."""
    w, h = size or (W, H)
    n = sample_noise(noise_tex(seed + 31, 256, 3), 0.35, speed * t * 0.3, 0.1 * t + seed, (w, h), stretch=0.6)
    x = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    edge = np.clip(1.3 - x * 2.2, 0, 1) ** 2 + np.clip(x * 2.2 - 1.6, 0, 1) ** 2
    m = np.clip(n * 1.6 - 0.5, 0, 1) * edge
    return m[..., None] * np.float32(color) * strength


def god_rays(mask_lin, cx, cy, amount=0.35, strength=0.6):
    """Crepuscular rays from bright pixels toward (cx, cy) via radial blur of a highlight mask."""
    return I.radial_blur(mask_lin, amount, cx, cy, samples=16) * strength


def neural_network_mask(brain_srgb, size=None):
    """Thin bright filament structure of an image (white top-hat) -> 0..1 'pathway' mask."""
    g = cv2.cvtColor((np.clip(brain_srgb, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
    th = cv2.morphologyEx(g, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    th = th.astype(np.float32) / max(1, th.max())
    th = np.clip((th - 0.08) / 0.5, 0, 1)
    if size: th = cv2.resize(th, size, interpolation=cv2.INTER_AREA)
    return th


def neural_pulses(t, net_mask, seeds, t_start, speed=0.35, band=0.04, color_a=(0.5, 0.95, 1.0), color_b=(1.0, 0.72, 0.35)):
    """Expanding signal fronts from seed points (x, y, delay) travelling over the pathway mask (additive light)."""
    h, w = net_mask.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); yy /= h; xx /= w
    acc = np.zeros((h, w), np.float32); acc_b = np.zeros((h, w), np.float32)
    for i, (sx, sy, dl) in enumerate(seeds):
        tt = t - t_start - dl
        if tt <= 0: continue
        r = tt * speed; d = np.sqrt((xx - sx) ** 2 + ((yy - sy) * h / w) ** 2)
        front = np.exp(-((d - r) / band) ** 2) * math.exp(-tt * 0.6)
        glow = np.exp(-d / (r + 1e-3) * 2.5) * 0.12 * min(1, tt * 2)
        (acc if i % 2 == 0 else acc_b)[:] += front + glow
    lit = net_mask * np.clip(acc, 0, 2); lit_b = net_mask * np.clip(acc_b, 0, 2)
    return lit[..., None] * np.float32(color_a) + lit_b[..., None] * np.float32(color_b)

"""Image operations. Conventions:
- frames: float32 HxWx3, LINEAR light (so blur, motion blur, light spill and bloom behave physically)
- layers: float32 HxWx4, linear, PREMULTIPLIED alpha
Load with load_rgb/load_rgba (sRGB file -> linear); encode with to_srgb8 at the very end.
"""
import cv2, numpy as np, math
from .core import W, H

cv2.setNumThreads(1)  # parallelism is per-frame in the renderer


# ------------------------------------------------------------- colour space
def srgb_to_lin(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4).astype(np.float32)


def lin_to_srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055).astype(np.float32)


_LUT = None


def to_srgb8(lin):
    """Fast linear->sRGB 8-bit through a 4096-entry LUT."""
    global _LUT
    if _LUT is None:
        _LUT = (lin_to_srgb(np.linspace(0, 1, 4096, dtype=np.float32)) * 255 + 0.5).astype(np.uint8)
    idx = (np.clip(lin, 0, 1) * 4095 + 0.5).astype(np.uint16)
    return _LUT[idx]


def luma(x):
    return x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722


# ------------------------------------------------------------- io
def read(path, flags=cv2.IMREAD_UNCHANGED):
    a = cv2.imread(path, flags)
    if a is None: raise FileNotFoundError(path)
    if a.dtype == np.uint16: a = (a / 65535.0).astype(np.float32)
    else: a = (a / 255.0).astype(np.float32)
    if a.ndim == 2: a = np.repeat(a[..., None], 3, 2)
    if a.shape[2] == 4: return np.dstack([a[..., 2::-1], a[..., 3:]])
    return a[..., ::-1].copy()


def load_rgb(path):
    return srgb_to_lin(read(path)[..., :3])


def load_rgba(path):
    a = read(path)
    rgb = srgb_to_lin(a[..., :3]); al = a[..., 3:] if a.shape[2] == 4 else np.ones_like(a[..., :1])
    return np.dstack([rgb * al, al]).astype(np.float32)


def save_srgb(path, lin):
    cv2.imwrite(path, to_srgb8(lin[..., :3])[..., ::-1])


# ------------------------------------------------------------- geometry
def cover(img, w=None, h=None, ax=0.5, ay=0.5):
    """Scale to cover w x h and crop around anchor (ax, ay)."""
    w, h = w or W, h or H
    ih, iw = img.shape[:2]; s = max(w / iw, h / ih)
    nw, nh = max(w, int(math.ceil(iw * s))), max(h, int(math.ceil(ih * s)))
    r = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    x0 = int(round((nw - w) * ax)); y0 = int(round((nh - h) * ay))
    return r[y0:y0 + h, x0:x0 + w].copy()


def affine(zoom=1.0, x=0.0, y=0.0, roll=0.0, src_wh=None, out_wh=None, fit="cover", cx=0.5, cy=0.5):
    """2x3 matrix mapping a source image to the output frame.
    zoom: 1 = source fits ('cover' or 'contain') the frame; x, y: pan in output-frame fractions; roll in degrees;
    (cx, cy): the point of the SOURCE (fractions) that sits at the frame centre before panning."""
    ow, oh = out_wh or (W, H); sw, sh = src_wh or (ow, oh)
    base = max(ow / sw, oh / sh) if fit == "cover" else min(ow / sw, oh / sh)
    s = base * zoom; a = math.radians(roll); c, si = math.cos(a) * s, math.sin(a) * s
    px, py = cx * sw, cy * sh
    tx = ow / 2 + x * ow - (c * px - si * py); ty = oh / 2 + y * oh - (si * px + c * py)
    return np.float32([[c, -si, tx], [si, c, ty]])


def warp(img, M, size=None, border="constant", interp=cv2.INTER_LINEAR):
    size = size or (W, H)
    bm = dict(constant=cv2.BORDER_CONSTANT, reflect=cv2.BORDER_REFLECT101, replicate=cv2.BORDER_REPLICATE)[border]
    return cv2.warpAffine(img, M, size, flags=interp, borderMode=bm, borderValue=0)


def place(img, zoom=1.0, x=0.0, y=0.0, roll=0.0, fit="cover", cx=0.5, cy=0.5, border="constant", size=None, clamp_edges=True):
    """clamp_edges: for unrotated cover placements, never let the image edge enter the frame (no black bars)."""
    sz = size or (W, H)
    M = affine(zoom, x, y, roll, (img.shape[1], img.shape[0]), sz, fit, cx, cy)
    if clamp_edges and roll == 0 and fit == "cover":
        s = M[0, 0]; iw, ih = img.shape[1] * s, img.shape[0] * s
        M[0, 2] = min(0.0, max(sz[0] - iw, M[0, 2])); M[1, 2] = min(0.0, max(sz[1] - ih, M[1, 2]))
    return warp(img, M, sz, border, cv2.INTER_CUBIC if zoom > 1.5 else cv2.INTER_LINEAR)


def homography_warp(img, src_pts, dst_pts, size=None):
    size = size or (W, H)
    Hm = cv2.getPerspectiveTransform(np.float32(src_pts), np.float32(dst_pts))
    return cv2.warpPerspective(img, Hm, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


# ------------------------------------------------------------- compositing
def over(dst, layer, opacity=1.0):
    """Premultiplied RGBA layer over an RGB(A) frame."""
    if opacity <= 0: return dst
    a = layer[..., 3:4] * opacity
    out = dst.copy()
    out[..., :3] = layer[..., :3] * opacity + dst[..., :3] * (1 - a)
    if dst.shape[2] == 4: out[..., 3:4] = a + dst[..., 3:4] * (1 - a)
    return out


def mix(a, b, t):
    if t <= 0: return a
    if t >= 1: return b
    return a * (1 - t) + b * t


def mix_mask(a, b, m):
    m = m[..., None] if m.ndim == 2 else m
    return a * (1 - m) + b * m


def add(dst, light, k=1.0):
    return dst + light * k


def screen(a, b):
    return 1 - (1 - np.clip(a, 0, 1)) * (1 - np.clip(b, 0, 1))


def rgba(rgb, alpha=None):
    al = np.ones(rgb.shape[:2] + (1,), np.float32) if alpha is None else (alpha[..., None] if alpha.ndim == 2 else alpha)
    return np.dstack([rgb * al, al]).astype(np.float32)


# ------------------------------------------------------------- filters
def blur(img, sigma):
    if sigma <= 0.3: return img
    return cv2.GaussianBlur(img, (0, 0), sigma, borderType=cv2.BORDER_REFLECT101)


def fast_blur(img, sigma):
    """Large blurs via downsample -> blur -> upsample."""
    if sigma < 6: return blur(img, sigma)
    f = int(min(8, sigma // 3)); h, w = img.shape[:2]
    s = cv2.resize(img, (max(1, w // f), max(1, h // f)), interpolation=cv2.INTER_AREA)
    s = blur(s, sigma / f)
    return cv2.resize(s, (w, h), interpolation=cv2.INTER_LINEAR)


def radial_blur(img, amount, cx=0.5, cy=0.5, samples=10):
    """Zoom blur toward (cx, cy): amount = relative scale spread (0.05 subtle, 0.4 huge)."""
    if amount <= 0.003: return img
    h, w = img.shape[:2]; acc = np.zeros_like(img); n = max(3, int(samples))
    for i in range(n):
        s = 1 + amount * i / (n - 1)
        M = np.float32([[s, 0, (1 - s) * cx * w], [0, s, (1 - s) * cy * h]])
        acc += cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT101)
    return acc / n


def directional_blur(img, dx, dy):
    """Linear motion blur by a pixel vector (dx, dy)."""
    L = math.hypot(dx, dy)
    if L < 1.5: return img
    n = int(min(64, L)) | 1; k = np.zeros((n, n), np.float32); c = n // 2
    cv2.line(k, (int(c - dx / L * c), int(c - dy / L * c)), (int(c + dx / L * c), int(c + dy / L * c)), 1.0, 1, cv2.LINE_AA)
    k /= k.sum()
    if L > n:  # long blur: downscale for speed
        return cv2.filter2D(img, -1, k, borderType=cv2.BORDER_REFLECT101)
    return cv2.filter2D(img, -1, k, borderType=cv2.BORDER_REFLECT101)


def bloom(img, threshold=0.6, strength=0.25, sigma_frac=0.02):
    """Soft highlight bloom in linear light (restrained by default)."""
    l = luma(img)[..., None]
    hi = img * np.clip((l - threshold) / max(1e-3, 1 - threshold), 0, 1)
    sig = sigma_frac * img.shape[0]
    g = fast_blur(hi, sig) * 0.6 + fast_blur(hi, sig * 3) * 0.4
    return img + g * strength


def vignette(img, strength=0.35, softness=0.6, roundness=1.0):
    h, w = img.shape[:2]
    y, x = np.ogrid[-1:1:h * 1j, -1:1:w * 1j]
    d = np.sqrt((x * roundness) ** 2 + (y * (h / w) ** 0 * 0.75) ** 2)
    v = 1 - strength * np.clip((d - (1 - softness)) / softness, 0, 1) ** 2
    return img * v[..., None].astype(np.float32)


_GRAIN = {}


def grain(img, t, amount=0.025, size=1.0):
    """Film grain applied in display space (luma-weighted: stronger in mids, weaker in deep blacks/highlights)."""
    h, w = img.shape[:2]; key = (h, w)
    if key not in _GRAIN:
        rng = np.random.default_rng(7)
        tiles = []
        for _ in range(6):
            n = rng.standard_normal((h // 2 + 2, w // 2 + 2)).astype(np.float32)
            n = cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC)
            tiles.append(cv2.GaussianBlur(n, (0, 0), 0.6 * size))
        _GRAIN[key] = tiles
    g = _GRAIN[key][int(t * 24) % 6]
    s = lin_to_srgb(img); l = luma(s)
    wgt = (0.35 + 2.6 * l * (1 - l))[..., None]
    return srgb_to_lin(np.clip(s + g[..., None] * amount * wgt, 0, 1))


def chromatic(img, px=1.5):
    """Subtle lateral chromatic aberration growing toward the frame edge."""
    if px < 0.3: return img
    h, w = img.shape[:2]; out = img.copy()
    for ch, s in ((0, 1 + px / w), (2, 1 - px / w)):
        M = np.float32([[s, 0, (1 - s) * w / 2], [0, s, (1 - s) * h / 2]])
        out[..., ch] = cv2.warpAffine(img[..., ch], M, (w, h), borderMode=cv2.BORDER_REFLECT101)
    return out


def exposure(img, stops):
    return img * (2.0 ** stops)


# ------------------------------------------------------------- grading
def grade(img, lift=(0, 0, 0), gamma=(1, 1, 1), gain=(1, 1, 1), sat=1.0, contrast=1.0, pivot=0.18,
          shadows_tint=None, highlights_tint=None, tint_amt=0.0):
    """Primary grade in display (sRGB) space; returns linear. Split toning: shadows_tint/highlights_tint as RGB."""
    s = lin_to_srgb(img)
    s = s * np.float32(gain) + np.float32(lift) * (1 - s)
    s = np.clip(s, 0, 1) ** (1 / np.float32(gamma))
    if contrast != 1.0:
        p = lin_to_srgb(np.float32([pivot]))[0]
        s = (s - p) * contrast + p
    l = luma(s)[..., None]
    if sat != 1.0: s = l + (s - l) * sat
    if tint_amt > 0 and shadows_tint is not None:
        st = np.float32(shadows_tint); ht = np.float32(highlights_tint)
        wsh = np.clip(1 - l * 2, 0, 1); whi = np.clip(l * 2 - 1, 0, 1)
        s = s + tint_amt * (wsh * (st - 0.5) + whi * (ht - 0.5))
    return srgb_to_lin(np.clip(s, 0, 1))


def soft_clip(img, knee=0.8):
    """Filmic highlight roll-off so nothing clips harshly."""
    out = img.copy(); m = img > knee
    out[m] = knee + (1 - knee) * np.tanh((img[m] - knee) / (1 - knee))
    return out


def match_color(src, ref, strength=1.0, mask=None):
    """Reinhard colour transfer in Lab (per-channel mean/std), used to match generated stills to footage."""
    s8 = to_srgb8(src); r8 = to_srgb8(ref)
    sl = cv2.cvtColor(s8, cv2.COLOR_RGB2LAB).astype(np.float32); rl = cv2.cvtColor(r8, cv2.COLOR_RGB2LAB).astype(np.float32)
    ms = sl.reshape(-1, 3).mean(0); ss = sl.reshape(-1, 3).std(0) + 1e-3
    mr = rl.reshape(-1, 3).mean(0); sr = rl.reshape(-1, 3).std(0) + 1e-3
    out = (sl - ms) / ss * sr + mr
    out = np.clip(sl + (out - sl) * strength, 0, 255).astype(np.uint8)
    return srgb_to_lin(cv2.cvtColor(out, cv2.COLOR_LAB2RGB).astype(np.float32) / 255)


def sharpen(img, amount=0.5, sigma=1.2):
    return img + (img - blur(img, sigma)) * amount

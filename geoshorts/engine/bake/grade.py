"""Reference colour grade for satellite textures (calibrated on R1 0.0 s, R3 7.4 s, R2 2.6 s).

Ocean: deep blue NASA bathymetry -> teal-cyan ramp, keeping the underwater relief (references show shelves,
trenches and ridges clearly). Land: +saturation, warmer greens, lifted mids, crisper local contrast.
Ice stays white-blue. All parameters are in GRADE so a look can be tuned in one place.
"""
import numpy as np
from scipy import ndimage

GRADE = dict(
    ocean_deep=(12, 60, 82), ocean_mid=(27, 108, 134), ocean_shallow=(58, 156, 182),
    ocean_gamma=0.85, ocean_detail=1.35,
    land_sat=1.10, land_gain=1.30, land_gamma=0.72, land_warm=(1.0, 1.0, 1.16),
    land_local_contrast=0.30, land_local_sigma=6.0,
)


def _lum(a):
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def grade_lut(rgb, land, path, px_scale=1.0):
    """Fitted look (tools: SIFT-aligned reference frames, robust regression): separate polynomial colour transforms
    for sea and land, then a land-only local contrast boost. Same imagery in, same colours out."""
    import json, os
    j = json.load(open(os.path.join(os.path.dirname(__file__), '..', '..', path)))
    out = np.empty(rgb.shape, np.uint8); n = 512
    Ms, Ml = np.array(j['sea'], np.float32), np.array(j['land'], np.float32)
    for y0 in range(0, rgb.shape[0], n):
        x = rgb[y0:y0 + n].reshape(-1, 3).astype(np.float32) / 255; r, gg, b = x.T; sq = np.sqrt(x); sl = np.sqrt(_lum(x))
        F = np.stack([np.ones_like(r), r, gg, b, sq[:, 0], sq[:, 1], sq[:, 2], r * r, gg * gg, b * b, r * gg, gg * b, r * b, sl * r, sl * b], 1)
        w = land[y0:y0 + n].reshape(-1, 1)
        out[y0:y0 + n] = ((np.clip(F @ Ms, 0, 1) * (1 - w) + np.clip(F @ Ml, 0, 1) * w) * 255 + 0.5).astype(np.uint8).reshape(-1, rgb.shape[1], 3)
    L = _lum(out.astype(np.float32)); d = np.zeros_like(L)
    a, b = (ndimage.gaussian_filter(L, s * px_scale) for s in (1.2, 5.0))
    d = j['detail'][0] * (L - a) + j['detail'][1] * (a - b)
    k = 1 + np.clip(d / np.maximum(L, 24), -0.5, 0.6) * np.clip(land, 0, 1)   # multiplicative: keeps the hue
    return np.clip(out * k[..., None], 0, 255).astype(np.uint8)


def grade(rgb, land, g=GRADE, px_scale=1.0):
    if g.get('lut'): return grade_lut(rgb, land, g['lut'], px_scale)
    return _grade(rgb, land, g, px_scale)


def _grade(rgb, land, g=GRADE, px_scale=1.0):
    """rgb uint8 HxWx3, land float HxW (1 = land, AA edges). px_scale: texels per ~1 km/px ref (sigma scaling)."""
    a = rgb.astype(np.float32) / 255.0
    L = _lum(a)
    # ---------------- ocean ----------------
    # normalise ocean luminance robustly over ocean pixels
    # FIXED global normalisation, fitted to 3 reference seas (Irish Sea R3, Sea of Japan R3, Mediterranean R1; mean err 8 levels) -> identical grade in every region, no seams
    lo, hi = 0.02, 0.60
    t = np.clip((L - lo) / max(hi - lo, 1e-3), 0, 1)
    # boost bathymetric detail around a blurred mean
    tb = ndimage.gaussian_filter(t, 3 * px_scale)
    t = np.clip(tb + (t - tb) * g['ocean_detail'], 0, 1) ** g['ocean_gamma']
    d, m, s = (np.array(c, np.float32) / 255 for c in (g['ocean_deep'], g['ocean_mid'], g['ocean_shallow']))
    t3 = t[..., None]
    ocean = np.where(t3 < 0.5, d + (m - d) * (t3 / 0.5), m + (s - m) * ((t3 - 0.5) / 0.5))
    # ---------------- land ----------------
    mean = L[..., None]
    la = mean + (a - mean) * g['land_sat']
    la = np.clip(la * g['land_gain'], 0, 1) ** g['land_gamma']
    la = la * np.array(g['land_warm'], np.float32)
    Lb = ndimage.gaussian_filter(_lum(la), g['land_local_sigma'] * px_scale)
    la = la + ((_lum(la) - Lb) * g['land_local_contrast'])[..., None]
    # keep ice / snow white-blue (high lum, low sat)
    ice = np.clip((L - 0.78) / 0.12, 0, 1)[..., None]
    la = la * (1 - ice) + (a * np.array([0.97, 0.99, 1.03])) * ice
    if g.get('snow_fill'):
        la = _snow_fill(la, L, a, px_scale)
    w = np.clip(land, 0, 1)[..., None]
    out = ocean * (1 - w) + la * w
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)


def _snow_fill(la, L, a, px_scale=1.0):
    """Summer look (CineShorts refs show no mountain snow): replace bright low-saturation land with the
    surrounding land colour (normalised convolution), keeping the shaded-relief luminance detail."""
    sat = a.max(2) - a.min(2)
    m = np.clip((L - 0.45) / 0.15, 0, 1) * np.clip((0.22 - sat) / 0.08, 0, 1)
    m = ndimage.gaussian_filter(m, 1.0 * px_scale)
    keep = 1 - m
    sig = 12 * px_scale
    num = np.stack([ndimage.gaussian_filter(la[..., i] * keep, sig) for i in range(3)], -1)
    den = ndimage.gaussian_filter(keep, sig)[..., None] + 1e-4
    fill = num / den
    rel = (L - ndimage.gaussian_filter(L, 2 * px_scale))[..., None] * 0.5
    return la * (1 - m[..., None]) + np.clip(fill + rel, 0, 1) * m[..., None]


def grade_natural(rgb, g=GRADE):
    """Grade for high-resolution natural imagery (EOX Sentinel-2) where vector land masks are too coarse:
    water is detected by colour (dark, blue-dominant) and pulled onto the reference teal ramp; land gets the
    same saturation / gain treatment as the satellite grade so the LOD cross-fade from NASA imagery is smooth."""
    a = rgb.astype(np.float32) / 255.0
    L = _lum(a)
    blue = a[..., 2] - np.maximum(a[..., 0], a[..., 1] * 0.9)
    water = np.clip((blue + 0.01) / 0.05, 0, 1) * np.clip((0.30 - L) / 0.10, 0, 1)
    water = ndimage.gaussian_filter(water, 1.5)[..., None]
    lo, hi = 0.04, 0.22
    t = np.clip((L - lo) / (hi - lo), 0, 1)[..., None]
    d, m, s = (np.array(c, np.float32) / 255 for c in (g['ocean_deep'], g['ocean_mid'], g['ocean_shallow']))
    ocean = np.where(t < 0.5, d + (m - d) * (t / 0.5), m + (s - m) * ((t - 0.5) / 0.5))
    mean = L[..., None]
    la = mean + (a - mean) * 1.18
    la = np.clip(la * 1.12, 0, 1) ** 0.85
    out = ocean * water + la * (1 - water)
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)


def grade_town(rgb, ref_land, ref_sea, land=None, inner=30, g=GRADE):
    """Close-ups from z11 on: built-up areas also look dark and bluish, so only large connected water counts as sea; the sea gets one calm teal (hides
    the joins between satellite scenes), the land keeps its own detail and is only brought to the mean colour of the wide map."""
    a = rgb.astype(np.float32) / 255.0; L = _lum(a); blue = a[..., 2] - np.maximum(a[..., 0], a[..., 1] * 0.9)
    sd = np.sqrt(np.maximum(ndimage.gaussian_filter(L * L, 4) - ndimage.gaussian_filter(L, 4) ** 2, 0))   # houses and trees are rough, water is smooth
    cand = (blue > -0.004) & (L < 0.33) & (sd < 0.022)
    if land is not None: cand &= ndimage.distance_transform_edt(land > 0.5) < inner   # never sea deep inside the coastline data
    if land is not None: cand |= (ndimage.distance_transform_edt(land < 0.5) > inner * 0.35) & (blue > -0.06) & (L < 0.42)   # waves and shallows far from the coast are sea
    w = ndimage.gaussian_filter(cand.astype(np.float32), 5) > 0.6
    lab, n = ndimage.label(w); size = np.bincount(lab.ravel()); big = size > w.size * 0.004; big[0] = False
    w = ndimage.gaussian_filter(ndimage.binary_dilation(big[lab], iterations=3).astype(np.float32), 1.6)[..., None]
    tex = np.clip(ndimage.gaussian_filter(L, 2) - ndimage.gaussian_filter(L, 40), -0.05, 0.05)[..., None]
    sea = np.asarray(ref_sea, np.float32) / 255 * (1 + tex * 1.6); mean = L[..., None]; la = np.clip((mean + (a - mean) * 1.12) * 1.1, 0, 1) ** 0.88
    m = (1 - w[..., 0]) > 0.9; tgt = np.asarray(ref_land, np.float32) / 255; cur = la[m].mean(0); la = np.clip(la * (0.45 + 0.55 * tgt / np.maximum(cur, 1e-3)) * 1.12, 0, 1)
    return (np.clip(sea * w + la * (1 - w), 0, 1) * 255 + 0.5).astype(np.uint8)


def grade_aerial(rgb):
    """Aerial photos: a little deeper and warmer, so that they sit next to the satellite map."""
    a = rgb.astype(np.float32) / 255.0; L = _lum(a)[..., None]; a = L + (a - L) * 1.16; a = np.clip(a, 0, 1) ** 0.96 * np.array([1.0, 1.0, 0.93], np.float32)
    return (np.clip(a * 1.03, 0, 1) * 255 + 0.5).astype(np.uint8)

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


def grade(rgb, land, g=GRADE, px_scale=1.0):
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

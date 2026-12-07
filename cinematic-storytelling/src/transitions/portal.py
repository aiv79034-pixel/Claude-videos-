"""Object-based transitions.

zoom_through: the camera pushes into a region of shot A (a window, a door, a pupil, a point of light) while shot B
is already visible inside that region, scaled down; when the region covers the frame only B remains. Optionally the
region is a circle (pupil/portal) or a soft rectangle (door/window) with a light rim. Works in reverse (pull-out).
"""
import math, numpy as np, cv2
from engine.core import W, H, clamp
from engine import img as I


def _region_mask(shape, cx, cy, rw, rh, kind="rect", feather=0.015):
    h, w = shape
    if kind == "circle":
        yy, xx = np.ogrid[:h, :w]
        d = np.sqrt(((xx - cx * w) / max(1, rw * w)) ** 2 + ((yy - cy * h) / max(1, rh * h)) ** 2)
        return np.clip((1 - d) / max(1e-3, feather / max(rw, 1e-3)) * 0.5 + 0.5, 0, 1).astype(np.float32)
    m = np.zeros((h, w), np.float32)
    x0, x1 = int((cx - rw) * w), int((cx + rw) * w); y0, y1 = int((cy - rh) * h), int((cy + rh) * h)
    m[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = 1
    return I.blur(m, feather * h)


def scale_about(img, s, cx, cy, border="reflect"):
    h, w = img.shape[:2]
    M = np.float32([[s, 0, (1 - s) * cx * w], [0, s, (1 - s) * cy * h]])
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_REFLECT101 if border == "reflect" else cv2.BORDER_CONSTANT)


def zoom_through(a, b, u, cx, cy, rw, rh, kind="rect", rim=(1.0, 0.75, 0.45), rim_strength=0.6, blur_amt=0.25,
                 cover_margin=1.15, b_from=1.0):
    """a, b: full frames (linear). u: progress 0..1 (eased by caller). Region of A at (cx, cy) with half-size (rw, rh)
    in frame fractions. At u=0 we see A with B inside the region; at u=1 B fills the frame."""
    h, w = a.shape[:2]
    # zoom factor needed for the region to cover the whole frame (from its centre)
    need = max((max(cx, 1 - cx)) / max(rw, 1e-4), (max(cy, 1 - cy)) / max(rh, 1e-4)) * cover_margin
    z = math.exp(math.log(need) * u)
    # region centre drifts to frame centre as we go in (keeps B centred when it takes over)
    px, py = cx + (0.5 - cx) * u, cy + (0.5 - cy) * u
    A = scale_about(a, z, cx, cy)
    if (px, py) != (cx, cy):
        A = cv2.warpAffine(A, np.float32([[1, 0, (px - cx) * w], [0, 1, (py - cy) * h]]), (w, h), borderMode=cv2.BORDER_REFLECT101)
    # B: a full frame scaled to fit the region (by its smaller side), growing with z
    sb = min(1.0, max(2 * rw * z, 2 * rh * z))
    B = scale_about(b, sb, 0.5, 0.5, border="reflect")
    B = cv2.warpAffine(B, np.float32([[1, 0, (px - 0.5) * w], [0, 1, (py - 0.5) * h]]), (w, h), borderMode=cv2.BORDER_REFLECT101)
    m = _region_mask((h, w), px, py, rw * z, rh * z, kind)
    if blur_amt > 0 and u > 0.05:
        amt = blur_amt * math.sin(math.pi * clamp(u)) ** 1.5
        A = I.radial_blur(A, amt * 0.5, px, py, 8); B = I.radial_blur(B, amt * 0.25, px, py, 6)
    # b_from: B's opacity at u=0 (e.g. a dim reflection already visible in the region) ramping to 1
    bo = b_from + (1 - b_from) * clamp(u * 2.5) ** 0.7
    out = I.mix_mask(A, B, m * bo)
    if rim_strength > 0:  # light rim only while crossing (never a static ring)
        edge = np.clip(m * (1 - m) * 4, 0, 1)
        out += I.blur(edge, 10 * h / 2560)[..., None] * np.float32(rim) * rim_strength * math.sin(math.pi * clamp(u)) ** 2
    return out


def light_wipe(a, b, u, angle=-60.0, width=0.18, color=(1.0, 0.82, 0.6), strength=1.4):
    """A bright soft band sweeps across the frame; B is revealed behind it (light-based transition)."""
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    th = math.radians(angle); proj = (xx / w - 0.5) * math.cos(th) + (yy / h - 0.5) * math.sin(th) * h / w
    lo, hi = proj.min(), proj.max(); pos = lo - width + (hi - lo + 2 * width) * u
    m = np.clip((pos - proj) / width + 0.5, 0, 1)
    band = np.exp(-((proj - pos) / (width * 0.5)) ** 2)
    out = I.mix_mask(a, b, m)
    return out + band[..., None] * np.float32(color) * strength * math.sin(math.pi * clamp(u))

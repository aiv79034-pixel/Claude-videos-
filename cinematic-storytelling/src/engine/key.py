"""Chroma keying for generated assets (#00FF00 green openings, #FF00FF magenta isolated objects).

key_color() returns a soft matte (1 = keep foreground) with despill, choke and edge feather.
regions() splits a key matte into separate connected openings (e.g. five doorways), sorted left-to-right.
"""
import numpy as np, cv2
from . import img as I


def key_color(srgb, color="green", tol=0.30, soft=0.12, choke=1, feather=1.2, despill=True):
    """srgb: float32 0..1 display-referred RGB (NOT linear: keying works on what the generator drew).
    Returns (foreground_srgb_despilled, alpha)."""
    r, g, b = srgb[..., 0], srgb[..., 1], srgb[..., 2]
    if color == "green":
        dist = g - np.maximum(r, b)            # how strongly a pixel is 'key green'
    else:  # magenta
        dist = np.minimum(r, b) - g
    # alpha = 0 where dist > tol (pure key), 1 where dist < tol - soft
    a = 1 - np.clip((dist - (tol - soft)) / soft, 0, 1)
    a = a.astype(np.float32)
    if choke > 0:
        a = cv2.erode(a, np.ones((2 * choke + 1, 2 * choke + 1), np.uint8))
    if feather > 0:
        a = cv2.GaussianBlur(a, (0, 0), feather)
    fg = srgb.copy()
    if despill:
        if color == "green":
            lim = np.maximum(r, b); fg[..., 1] = np.minimum(g, lim * 1.02)
        else:
            lim = g + 0.02; fg[..., 0] = np.minimum(r, np.maximum(lim, r * a)); fg[..., 2] = np.minimum(b, np.maximum(lim, b * a))
    return fg, a


def regions(hole_mask, min_area_frac=0.0005, grow=2):
    """Split a binary 'key' mask (1 = key colour) into connected regions, largest-first info, sorted by x.
    Returns list of dict(mask=float32 soft mask, bbox=(x,y,w,h), area, cx, cy)."""
    m = (hole_mask > 0.5).astype(np.uint8)
    n, lab, stats, cent = cv2.connectedComponentsWithStats(m, 8)
    h, w = m.shape; out = []
    for i in range(1, n):
        x, y, bw, bh, area = stats[i]
        if area < min_area_frac * h * w: continue
        mk = (lab == i).astype(np.uint8)
        if grow: mk = cv2.dilate(mk, np.ones((2 * grow + 1, 2 * grow + 1), np.uint8))
        out.append(dict(mask=cv2.GaussianBlur(mk.astype(np.float32), (0, 0), 1.0), bbox=(x, y, bw, bh), area=int(area),
                        cx=float(cent[i][0] / w), cy=float(cent[i][1] / h)))
    return sorted(out, key=lambda r: r["cx"])


def quad_from_mask(mask):
    """Approximate the 4 corners (tl, tr, br, bl) of a roughly rectangular opening, for perspective inserts."""
    m = (mask > 0.5).astype(np.uint8)
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    c = max(cnts, key=cv2.contourArea).reshape(-1, 2).astype(np.float32)
    s = c.sum(1); d = c[:, 0] - c[:, 1]
    return np.float32([c[np.argmin(s)], c[np.argmax(d)], c[np.argmax(s)], c[np.argmin(d)]])

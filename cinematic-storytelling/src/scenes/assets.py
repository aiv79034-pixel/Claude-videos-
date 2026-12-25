"""Asset access for scenes: generated stills (processed if available, otherwise clearly-labelled placeholders that
follow the same structure: green openings, magenta isolation), depth maps, and stock clips.

Placeholders exist only so the timeline, camera, transitions, captions and sound can be built and previewed before
the creator's images arrive. Any frame that still uses a placeholder is stamped 'PENDING' and must never ship.
"""
import os, glob, json, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from engine.core import P
from engine import img as I
from engine.parallax import load_depth

PROC = P("assets", "generated", "processed")
PENDING = set()

DESCR = {"A001": "DREAM CITY", "A002": "IRIS MACRO", "A004": "ENDLESS CORRIDOR", "A005": "RAILWAY PLATFORM",
         "A006": "IMPOSSIBLE STREET", "A007": "DOORWAY ROOM", "A007B": "DOOR PANEL", "A008": "UNFAMILIAR LANDSCAPE",
         "A009": "PORTRAIT PRINTS", "A010": "BRAIN VISUALIZATION", "A011": "DOORWAY VOID", "A013": "FUTURE METROPOLIS",
         "A014": "MOUNTAIN WORLD", "A016": "DREAM BEDROOM", "A017": "TWO DOORS"}
# placeholder hues (display sRGB) so different worlds are distinguishable in the animatic
HUE = {"A001": (40, 60, 95), "A002": (90, 70, 40), "A004": (60, 50, 40), "A005": (35, 55, 60), "A006": (45, 50, 80),
       "A007": (40, 45, 50), "A008": (120, 110, 100), "A010": (20, 40, 55), "A011": (25, 40, 55), "A013": (110, 100, 80),
       "A014": (40, 55, 85), "A016": (50, 60, 90), "A017": (25, 32, 45)}


def available(aid):
    return os.path.exists(os.path.join(PROC, f"{aid}.png"))


def _font(px):
    return ImageFont.truetype(P("assets", "fonts", "InterDisplay-Bold.otf"), px)


def _placeholder(aid, w=1440, h=2560):
    PENDING.add(aid)
    c = HUE.get(aid, (50, 50, 60))
    y = np.linspace(0, 1, h)[:, None, None]; x = np.linspace(0, 1, w)[None, :, None]
    base = np.float32(c) / 255 * (0.35 + 0.9 * (1 - np.abs(y - 0.55))) * (0.8 + 0.2 * np.cos((x - 0.5) * 3))
    im = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    # perspective guide lines so camera moves read in the animatic
    for k in range(-8, 9):
        d.line([(w / 2, h * 0.45), (w / 2 + k * w * 0.25, h)], fill=(255, 255, 255, 40), width=2)
        d.line([(w / 2, h * 0.45), (w / 2 + k * w * 0.25, 0)], fill=(255, 255, 255, 25), width=2)
    for j in range(1, 12):
        yy = h * 0.45 + (h * 0.55) * (j / 12) ** 1.8; d.line([(0, yy), (w, yy)], fill=(255, 255, 255, 30), width=2)
    f = _font(int(w * 0.07)); t = f"{aid} PENDING"; d.text(((w - f.getlength(t)) / 2, h * 0.30), t, font=f, fill=(255, 255, 255))
    f2 = _font(int(w * 0.045)); t2 = DESCR.get(aid, ""); d.text(((w - f2.getlength(t2)) / 2, h * 0.30 + w * 0.1), t2, font=f2, fill=(230, 230, 230))
    return np.asarray(im).astype(np.float32) / 255


def _placeholder_openings(aid, rects, w=1440, h=2560):
    a = _placeholder(aid, w, h)
    for (x0, y0, x1, y1) in rects:
        a[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = (0, 1, 0)
    return a


def still_srgb(aid):
    """Display-referred float image (needed for keying). Uses processed asset or a structured placeholder."""
    if available(aid): return I.read(os.path.join(PROC, f"{aid}.png"))[..., :3]
    if aid == "A007": return _placeholder_openings(aid, [(0.30, 0.28, 0.70, 0.83)])
    if aid == "A011": return _placeholder_openings(aid, [(0.06, 0.52, 0.36, 0.86), (0.62, 0.48, 0.84, 0.72), (0.43, 0.46, 0.56, 0.62),
                                                         (0.48, 0.40, 0.52, 0.45), (0.58, 0.10, 0.74, 0.30)])
    if aid == "A017": return _placeholder_openings(aid, [(0.20, 0.42, 0.42, 0.70), (0.56, 0.36, 0.82, 0.70)])
    if aid in ("A007B", "A009"):
        PENDING.add(aid); a = np.zeros((2560, 1440, 3), np.float32); a[:] = (1, 0, 1)
        im = Image.fromarray((a * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        boxes = [(260, 300, 1180, 2260)] if aid == "A007B" else [(110 + c * 680, 140 + r * 800, 650 + c * 680, 820 + r * 800) for r in range(3) for c in range(2)]
        for i, b in enumerate(boxes):
            d.rectangle(b, fill=(235, 228, 215)); d.rectangle((b[0] + 30, b[1] + 30, b[2] - 30, b[3] - 120), fill=(70 + 20 * i, 75, 90))
            f = _font(60); d.text((b[0] + 50, b[3] - 100), f"{aid} {i + 1}", font=f, fill=(40, 40, 40))
        return np.asarray(im).astype(np.float32) / 255
    if aid == "A016": return _placeholder(aid, 3840 // 2, 2160 // 2)
    return _placeholder(aid)


def still(aid):
    return I.srgb_to_lin(still_srgb(aid))


def depth(aid, shape):
    p = P("cache", "depth", f"{aid}.depth.png")
    if available(aid) and os.path.exists(p):
        return cv2.resize(load_depth(p), (shape[1], shape[0]))
    h, w = shape[:2]  # placeholder: ground plane near at the bottom, far at the horizon
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    return np.repeat(np.clip((y - 0.45) / 0.55, 0, 1) ** 1.5 * 0.9 + 0.05, w, 1)


def pupil_track():
    tr = json.load(open(P("cache", "eye_4257_pupil_track.json")))
    ks = sorted((float(k), v) for k, v in tr.items() if float(k) >= 1.75)
    t = np.array([k for k, _ in ks]); xs = np.array([v["x"] for _, v in ks]); ys = np.array([v["y"] for _, v in ks]); rs = np.array([v["r"] for _, v in ks])
    sm = lambda a: np.convolve(np.pad(a, 3, mode="edge"), np.ones(7) / 7, "valid")
    xs, ys, rs = sm(xs), sm(ys), sm(rs)
    return lambda st: (float(np.interp(st, t, xs)), float(np.interp(st, t, ys)), float(np.interp(st, t, rs)))

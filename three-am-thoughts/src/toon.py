"""Procedural hand-drawn line-art characters (cairo).

Every shape is a closed/open path of points; `ink()` adds a small low-frequency wobble so lines look hand-drawn,
then strokes with round caps. Characters are drawn in PANEL units (1080 x 640) and scaled to any output size.
All facial parts are parameters, so mouths (visemes), lids, brows and pupils animate per frame.
"""
import math, cairo, numpy as np

PW, PH = 1080, 640
INK = (0.07, 0.07, 0.07)
LINE = 3.0


def _wobble(pts, seed, amp=1.1, freq=0.035):
    pts = np.asarray(pts, np.float64)
    if len(pts) < 3 or amp <= 0: return pts
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    r = np.random.default_rng(seed)
    ph = r.random(4) * 6.28
    n = np.stack([np.sin(d * freq + ph[0]) + 0.5 * np.sin(d * freq * 2.3 + ph[1]),
                  np.sin(d * freq * 1.1 + ph[2]) + 0.5 * np.sin(d * freq * 2.7 + ph[3])], 1)
    return pts + n * amp * 0.66


def bez(p0, p1, p2, p3, n=24):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = map(np.float64, (p0, p1, p2, p3))
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


def chain(*segs):
    out = [segs[0]]
    for s in segs[1:]: out.append(s[1:])
    return np.vstack(out)


def ellipse(cx, cy, rx, ry, n=60, a0=0, a1=2 * math.pi, rot=0.0):
    t = np.linspace(a0, a1, n); c, s = math.cos(rot), math.sin(rot)
    x, y = rx * np.cos(t), ry * np.sin(t)
    return np.stack([cx + x * c - y * s, cy + x * s + y * c], 1)


class Pen:
    def __init__(self, ctx, seed=0):
        self.c, self.seed = ctx, seed

    def path(self, pts, closed=False):
        c = self.c; c.move_to(*pts[0])
        for p in pts[1:]: c.line_to(*p)
        if closed: c.close_path()

    def fill(self, pts, color):
        self.path(pts, True); self.c.set_source_rgb(*color); self.c.fill()

    def ink(self, pts, closed=False, width=LINE, wobble=1.0, color=INK):
        self.seed += 1
        p = _wobble(pts, self.seed, wobble)
        self.path(p, closed)
        c = self.c; c.set_source_rgb(*color); c.set_line_width(width)
        c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()

    def shape(self, pts, fill, width=LINE, wobble=1.0):
        self.fill(pts, fill); self.ink(pts, True, width, wobble)


# ------------------------------------------------------------------ mouths (shared viseme set)
def mouth(pen, x, y, s, shape, tilt=0.0, open_k=None):
    """shape: 'rest' (small line), 'smile', 'flat', 'o', 'e' (wide open), 'a' (big open), 'frown', 'scream'.
    s = scale (1 = ~22 px wide)."""
    w = 22 * s
    def rot(p):
        c, sn = math.cos(tilt), math.sin(tilt); p = np.asarray(p) - [x, y]
        return np.stack([p[:, 0] * c - p[:, 1] * sn, p[:, 0] * sn + p[:, 1] * c], 1) + [x, y]
    if shape in ("rest", "flat"):
        pen.ink(rot(bez((x - w * .5, y), (x - w * .2, y + 1.5 * s), (x + w * .2, y + 1.5 * s), (x + w * .5, y - 1 * s))), width=2.6)
    elif shape == "smile":
        pen.ink(rot(bez((x - w * .55, y - 2 * s), (x - w * .2, y + 6 * s), (x + w * .25, y + 6 * s), (x + w * .55, y - 3 * s))), width=2.6)
    elif shape == "frown":
        pen.ink(rot(bez((x - w * .5, y + 3 * s), (x - w * .2, y - 4 * s), (x + w * .2, y - 4 * s), (x + w * .5, y + 3 * s))), width=2.6)
    elif shape == "o":
        e = rot(ellipse(x, y + 2 * s, 6 * s, 7.5 * s)); pen.shape(e, (0.25, 0.08, 0.08), width=2.4)
    elif shape in ("e", "a", "scream"):
        h = {"e": 7, "a": 12, "scream": 30}[shape] * s; ww = {"e": 1.0, "a": 0.9, "scream": 1.5}[shape] * w
        top = bez((x - ww * .5, y), (x - ww * .25, y - h * .25), (x + ww * .25, y - h * .25), (x + ww * .5, y))
        bot = bez((x + ww * .5, y), (x + ww * .3, y + h), (x - ww * .3, y + h), (x - ww * .5, y))
        m = rot(chain(top, bot)); pen.fill(m, (0.25, 0.08, 0.08))
        if shape != "e":  # tongue
            tg = rot(ellipse(x, y + h * .78, ww * .26, h * .2)); pen.fill(tg, (0.85, 0.42, 0.45))
        if shape == "scream":  # teeth
            pen.fill(rot(chain(bez((x - ww * .42, y + 1), (x - ww * .2, y - h * .08), (x + ww * .2, y - h * .08), (x + ww * .42, y + 1)),
                               np.array([[x + ww * .35, y + h * .12], [x - ww * .35, y + h * .12]]))), (1, 1, 1))
        pen.ink(m, True, width=2.6)


# ------------------------------------------------------------------ ZEEK: the 3 AM thinker
ZEEK_HOODIE = (0.36, 0.55, 0.42)
ZEEK_HOODIE_DK = (0.27, 0.43, 0.32)
BEANIE = (0.22, 0.24, 0.30)
SKIN = (1.0, 1.0, 1.0)


def zeek(pen, x0=0, y0=0, sc=1.0, mouth_shape="rest", lid=0.55, pupil=(0, 0), brow=0.0, hand=True, head_tilt=0.0,
         eyes_wide=False, blush=0.0):
    """lid: 0 = eyes fully open, 1 = closed. eyes_wide: big surprised eyes, lids up."""
    c = pen.c; c.save(); c.translate(x0, y0); c.scale(sc, sc)
    cx, cy = 560, 300  # head centre in panel units
    # body / hoodie
    body = chain(bez((330, 660), (340, 540), (400, 470), (500, 455)), bez((500, 455), (560, 450), (620, 450), (680, 458)),
                 bez((680, 458), (760, 470), (800, 540), (810, 660)))
    pen.shape(np.vstack([body, [[810, 700], [330, 700]]]), ZEEK_HOODIE)
    pen.ink(bez((470, 470), (500, 520), (560, 530), (630, 470)), width=2.6)  # hood collar
    pen.ink(bez((515, 505), (512, 560), (518, 600), (522, 640)), width=2.0, color=(0.2, 0.3, 0.22))  # drawstrings
    pen.ink(bez((600, 505), (604, 560), (598, 600), (596, 640)), width=2.0, color=(0.2, 0.3, 0.22))
    c.save(); c.translate(cx, cy); c.rotate(head_tilt); c.translate(-cx, -cy)
    # neck + head (tall bean)
    pen.shape(np.array([[535, 420], [538, 470], [585, 470], [588, 418]]), SKIN)
    head = chain(bez((cx - 110, cy + 10), (cx - 120, cy - 90), (cx - 60, cy - 150), (cx + 5, cy - 150)),
                 bez((cx + 5, cy - 150), (cx + 85, cy - 150), (cx + 125, cy - 70), (cx + 112, cy + 20)),
                 bez((cx + 112, cy + 20), (cx + 100, cy + 110), (cx + 40, cy + 140), (cx - 5, cy + 140)),
                 bez((cx - 5, cy + 140), (cx - 70, cy + 140), (cx - 105, cy + 90), (cx - 110, cy + 10)))
    pen.shape(head, SKIN)
    # beanie with fold band and pompom-less slouch
    bean = chain(bez((cx - 115, cy - 60), (cx - 110, cy - 175), (cx + 100, cy - 190), (cx + 122, cy - 62)),
                 bez((cx + 122, cy - 62), (cx + 40, cy - 80), (cx - 40, cy - 80), (cx - 115, cy - 60)))
    pen.shape(bean, BEANIE)
    band = chain(bez((cx - 120, cy - 62), (cx - 40, cy - 88), (cx + 50, cy - 88), (cx + 126, cy - 64)),
                 bez((cx + 126, cy - 64), (cx + 130, cy - 40), (cx + 128, cy - 36), (cx + 124, cy - 32)),
                 bez((cx + 124, cy - 32), (cx + 40, cy - 55), (cx - 40, cy - 55), (cx - 118, cy - 30)),
                 bez((cx - 118, cy - 30), (cx - 122, cy - 40), (cx - 122, cy - 50), (cx - 120, cy - 62)))
    pen.shape(band, (0.30, 0.33, 0.40))
    for k in range(-5, 6):
        xx = cx + k * 20; pen.ink(np.array([[xx, cy - 72 + abs(k) * 1.2], [xx + 2, cy - 48 + abs(k) * 1.5]]), width=1.6, color=(0.18, 0.2, 0.25))
    # eyes
    for ex, sgn in ((cx - 42, -1), (cx + 48, 1)):
        ey = cy + 5; rx, ry = (30, 32) if eyes_wide else (27, 24)
        e = ellipse(ex, ey, rx, ry); pen.shape(e, (1, 1, 1), width=2.8)
        px, py = pupil; pr = 6 if not eyes_wide else 5
        pen.fill(ellipse(ex + px * 8, ey + 4 + py * 6, pr, pr), INK)
        lk = 0.05 if eyes_wide else lid
        if lk > 0.02:  # heavy upper lid
            ly = ey - ry + 2 * ry * lk
            lidp = chain(ellipse(ex, ey, rx + 1, ry + 1, 30, math.pi, 2 * math.pi), np.array([[ex + rx + 1, ly]]),
                         bez((ex + rx + 1, ly), (ex + rx * .4, ly + 4), (ex - rx * .4, ly + 4), (ex - rx - 1, ly)))
            pen.fill(lidp, (0.93, 0.88, 0.90))
            pen.ink(bez((ex - rx - 1, ly), (ex - rx * .4, ly + 4), (ex + rx * .4, ly + 4), (ex + rx + 1, ly)), width=2.8)
        pen.ink(bez((ex - 20, ey + ry + 6), (ex - 8, ey + ry + 12), (ex + 8, ey + ry + 12), (ex + 20, ey + ry + 6)), width=1.6,
                color=(0.55, 0.45, 0.55))  # under-eye bag
        pen.ink(np.array([[ex - 24 * sgn * -1 - 4, ey - ry - 14 - brow * 6], [ex + 24 * sgn * -1 - 4 + 8, ey - ry - 16 - brow * 6 + sgn * 2]]),
                width=3.2)  # brows
    if blush > 0:
        for bx in (cx - 70, cx + 78): pen.fill(ellipse(bx, cy + 50, 16, 8), (1.0, 0.75, 0.78))
    pen.ink(bez((cx + 2, cy + 30), (cx - 6, cy + 50), (cx + 2, cy + 58), (cx + 12, cy + 55)), width=2.4)  # nose
    mouth(pen, cx + 6, cy + 88, 1.15, mouth_shape)
    c.restore()
    if hand:  # forearm rising from the bottom, fist under the chin, index finger resting on the cheek
        L = bez((395, 700), (420, 620), (470, 540), (540, 482)); R = bez((600, 505), (560, 560), (520, 630), (500, 700))
        pen.shape(np.vstack([L, R, [[500, 710], [395, 710]]]), ZEEK_HOODIE_DK)
        pen.ink(bez((420, 690), (450, 640), (480, 600), (520, 560)), width=1.8, color=(0.2, 0.32, 0.24))  # sleeve fold
        pen.shape(chain(bez((528, 470), (545, 500), (575, 512), (608, 498)), bez((608, 498), (600, 485), (560, 470), (528, 470))), ZEEK_HOODIE_DK)  # cuff
        fist = chain(bez((530, 470), (520, 440), (545, 418), (580, 420)), bez((580, 420), (612, 422), (628, 445), (620, 470)),
                     bez((620, 470), (610, 495), (560, 500), (530, 470)))
        pen.shape(fist, SKIN)
        for k in range(3):
            xx = 552 + k * 20; pen.ink(bez((xx, 470), (xx + 4, 478), (xx + 10, 480), (xx + 15, 476)), width=1.8)
        finger = chain(bez((598, 424), (606, 398), (616, 380), (628, 372)), bez((628, 372), (640, 370), (646, 382), (638, 392)),
                       bez((638, 392), (628, 404), (622, 420), (618, 432)))
        pen.shape(finger, SKIN)
        pen.ink(bez((545, 425), (560, 418), (585, 418), (600, 426)), width=1.8)  # thumb crease
    c.restore()


# ------------------------------------------------------------------ MO: the roommate
MO_SHIRT = (0.98, 0.78, 0.25)
HAIR = (0.10, 0.10, 0.12)


def mo(pen, x0=0, y0=0, sc=1.0, mouth_shape="rest", eye=1.0, brow=0.0, brow_tilt=0.0, pupil=(0, 0), arms="down",
       sweat=False, head_tilt=0.0, glasses_glint=False):
    """eye: pupil size factor (1 normal, 0.4 tiny/shocked, 1.6 wide); brow: raise (+) / lower (-); brow_tilt: + angry."""
    c = pen.c; c.save(); c.translate(x0, y0); c.scale(sc, sc)
    cx, cy = 540, 290
    body = chain(bez((320, 660), (330, 540), (400, 470), (480, 455)), bez((480, 455), (540, 448), (600, 448), (660, 455)),
                 bez((660, 455), (740, 470), (780, 540), (790, 660)))
    pen.shape(np.vstack([body, [[790, 700], [320, 700]]]), MO_SHIRT)
    pen.ink(bez((480, 462), (505, 500), (575, 500), (600, 460)), width=2.6)  # collar
    if arms == "crossed":  # short sleeves at the shoulders, bare forearms folded over the chest
        for sgn in (-1, 1):
            pen.shape(chain(bez((cx + sgn * 190, 500), (cx + sgn * 250, 520), (cx + sgn * 262, 590), (cx + sgn * 250, 640)),
                            bez((cx + sgn * 250, 640), (cx + sgn * 220, 645), (cx + sgn * 200, 640), (cx + sgn * 185, 620))), MO_SHIRT)
        back = chain(bez((cx + 235, 625), (cx + 120, 600), (cx - 60, 585), (cx - 170, 575)), bez((cx - 170, 575), (cx - 195, 578), (cx - 200, 605), (cx - 175, 612)),
                     bez((cx - 175, 612), (cx - 60, 620), (cx + 110, 640), (cx + 225, 662)))
        pen.shape(back, SKIN)
        front = chain(bez((cx - 240, 640), (cx - 120, 615), (cx + 60, 605), (cx + 175, 600)), bez((cx + 175, 600), (cx + 205, 603), (cx + 208, 632), (cx + 178, 638)),
                      bez((cx + 178, 638), (cx + 60, 642), (cx - 110, 655), (cx - 230, 680)))
        pen.shape(front, SKIN)
        pen.ink(bez((cx + 165, 606), (cx + 170, 615), (cx + 172, 625), (cx + 168, 634)), width=1.8)  # finger hint
    c.save(); c.translate(cx, cy); c.rotate(head_tilt); c.translate(-cx, -cy)
    pen.shape(np.array([[515, 410], [518, 462], [565, 462], [568, 408]]), SKIN)
    for ex in (cx - 128, cx + 128):  # ears
        pen.shape(ellipse(ex, cy + 15, 16, 24), SKIN)
    head = chain(bez((cx - 125, cy), (cx - 130, cy - 110), (cx - 60, cy - 140), (cx, cy - 140)),
                 bez((cx, cy - 140), (cx + 70, cy - 140), (cx + 130, cy - 110), (cx + 125, cy)),
                 bez((cx + 125, cy), (cx + 120, cy + 100), (cx + 60, cy + 135), (cx, cy + 135)),
                 bez((cx, cy + 135), (cx - 60, cy + 135), (cx - 120, cy + 100), (cx - 125, cy)))
    pen.shape(head, SKIN)
    # spiky hair
    spikes = [(cx - 135, cy - 20)]
    for k in range(10):
        a = math.pi * (1.05 + k * 0.095); r_in, r_out = 128, 160 + (k % 3) * 12
        spikes.append((cx + math.cos(a) * r_out, cy - 30 + math.sin(a) * r_out * 0.95))
        a2 = math.pi * (1.05 + (k + 0.5) * 0.095)
        spikes.append((cx + math.cos(a2) * r_in, cy - 30 + math.sin(a2) * r_in * 0.9))
    spikes += [(cx + 135, cy - 20), (cx + 110, cy - 70), (cx + 40, cy - 55), (cx - 30, cy - 75), (cx - 110, cy - 60)]
    pen.shape(np.array(spikes), HAIR, wobble=0.6)
    # glasses + eyes
    for ex in (cx - 50, cx + 50):
        ey = cy + 10
        pen.shape(ellipse(ex, ey, 38, 36), (0.96, 0.98, 1.0), width=3.4)
        pr = 7 * eye
        pen.fill(ellipse(ex + pupil[0] * 10, ey + pupil[1] * 8, max(2.5, pr), max(2.5, pr)), INK)
        if glasses_glint: pen.ink(bez((ex + 10, ey - 25), (ex + 20, ey - 20), (ex + 26, ey - 12), (ex + 28, ey - 4)), width=3, color=(1, 1, 1))
        side = -1 if ex < cx else 1
        by = ey - 52 - brow * 8
        pen.ink(np.array([[ex - 26, by + side * brow_tilt * 7], [ex + 26, by - side * brow_tilt * 7]]), width=4.2)
    pen.ink(np.array([[cx - 12, cy + 8], [cx + 12, cy + 8]]), width=3.4)  # bridge
    pen.ink(bez((cx - 4, cy + 52), (cx - 10, cy + 66), (cx, cy + 72), (cx + 10, cy + 68)), width=2.4)  # nose
    mouth(pen, cx, cy + 98, 1.2, mouth_shape)
    if sweat:
        pen.shape(chain(bez((cx + 110, cy - 60), (cx + 100, cy - 40), (cx + 98, cy - 25), (cx + 110, cy - 22)),
                        bez((cx + 110, cy - 22), (cx + 122, cy - 25), (cx + 120, cy - 40), (cx + 110, cy - 60))), (0.7, 0.88, 1.0), width=2.2)
    c.restore()
    if arms == "head":  # hands on head (horror)
        for sgn in (-1, 1):
            hx = cx + sgn * 150
            arm = chain(bez((cx + sgn * 230, 700), (cx + sgn * 240, 560), (cx + sgn * 220, 360), (hx, 230)),
                        bez((hx, 230), (hx - sgn * 20, 220), (hx - sgn * 40, 240), (hx - sgn * 40, 260)),
                        bez((hx - sgn * 40, 260), (cx + sgn * 190, 380), (cx + sgn * 200, 560), (cx + sgn * 180, 700)))
            pen.shape(arm, SKIN)
    c.restore()


def panel(w, h, draw, seed=0):
    """Render a white panel (w x h px) with draw(pen) in panel units. Returns RGBA uint8."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); ctx = cairo.Context(surf)
    ctx.set_source_rgb(1, 1, 1); ctx.paint()
    ctx.scale(w / PW, h / PH); ctx.set_antialias(cairo.ANTIALIAS_BEST)
    draw(Pen(ctx, seed))
    a = np.ndarray((h, w, 4), np.uint8, surf.get_data()).copy()
    return a[..., [2, 1, 0, 3]]

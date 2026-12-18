"""THIS WEEK, THE DIGITAL WAR GOT REAL — 9:16 investigative short (1080x1920, 30 fps), driven by the narration's
word timings (../audio/words.json).

    python3 dw.py prep              # decode footage segments into ../out/cache
    python3 dw.py stills t,t,...     # ../out/stills
    python3 dw.py render f0 f1       # ../out/frames
"""
import json
import math
import os
import re
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FOOT = os.path.join(ROOT, 'assets', 'footage')
PHOTO = os.path.join(ROOT, 'assets', 'photos')
CACHE = os.path.join(ROOT, 'out', 'cache')
FPS = 30
W, H = 1080, 1920
DUR = 69.0
N = int(DUR * FPS)

ANTON = os.path.join(ROOT, 'assets', 'fonts', 'Anton-Regular.ttf')
INTER_B = '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
INTER_SB = '/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf'
INTER_M = '/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf'
INTER_I = '/usr/share/fonts/opentype/inter/InterDisplay-SemiBoldItalic.otf'
MONO = '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf'
MONO_B = '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf'

# palette (BGR floats)
INK = np.array([12, 10, 8], np.float32)
CHAR = np.array([30, 26, 22], np.float32)
WHITE = (232, 230, 226)
RED = (226, 59, 46)          # RGB for PIL
RED_BGR = np.array([46, 59, 226], np.float32)
CYAN = (95, 211, 255)
MUTED = (150, 156, 164)

# ------------------------------------------------------------------ narration timing
WORDS = json.load(open(os.path.join(ROOT, 'audio', 'words.json')))
TOK = [re.sub(r"[^a-z0-9']", '', w['w'].lower()) for w in WORDS]


def at(phrase, after=0.0, end=False):
    """Start (or end) time of the first occurrence of `phrase` starting after `after` seconds."""
    p = [re.sub(r"[^a-z0-9']", '', x.lower()) for x in phrase.split()]
    for i in range(len(TOK) - len(p) + 1):
        if WORDS[i]['s'] >= after - 1e-3 and TOK[i:i + len(p)] == p:
            return WORDS[i + len(p) - 1]['e'] if end else WORDS[i]['s']
    raise KeyError(phrase)


T = {}
T['week'] = at('this week')
T['exposed'] = at('exposed')
T['dozens'] = at('dozens')
T['public'] = at('public')
T['question'] = at("but here's the question")
T['are'] = at('are we witnessing')
T['cybercrime'] = at('cybercrime')
T['bigger'] = at('something much bigger')
T['us'] = at('in the united states')
T['researchers'] = at('security researchers')
T['microsoft'] = at('microsoft')
T['more'] = at('more than 80')
T['targeted2'] = at('targeted', after=T['more'])
T['justice'] = at('and the u', after=T['more'])
T['breached'] = at('breached')
T['notwhere'] = at("but that's not")
T['interesting'] = at('interesting')
T['week2'] = at('this week', after=29)
T['czech'] = at('czech')
T['ministry'] = at('ministry')
T['across'] = at('and across the world')
T['governments'] = at('governments')
T['geo'] = at('geopolitical')
T['think'] = at('now think about this')
T['when'] = at('when a cyber')
T['damage'] = at('damage')
T['part'] = at('only part')
T['next'] = at('the next battle')
T['attribution'] = at('attribution')
T['who1'] = at('who did it')
T['why'] = at('why did they')
T['benefits'] = at('and who benefits')
T['because'] = at('because in modern')
T['information'] = at('information itself')
T['weapon'] = at('weapon')
T['so'] = at('so maybe')
T['hacking'] = at('hacking')
T['its'] = at("it's who's")
T['shaping'] = at('shaping')
T['end'] = WORDS[-1]['e']

# scene cut times
CUTS = [0.0, T['exposed'] - 0.15, T['question'] - 0.25, T['are'] - 0.1, T['us'] - 0.2, T['more'] - 0.2,
        T['justice'] - 0.15, T['notwhere'] - 0.2, T['week2'] - 0.25, T['across'] - 0.2, T['think'] - 0.3,
        T['next'] - 0.15, T['who1'] - 0.3, T['because'] - 0.2, T['so'] - 0.3, T['end'] + 0.25, DUR]


# ------------------------------------------------------------------ math helpers
def clamp(x, a=0.0, b=1.0):
    return min(b, max(a, x))


def rng(t, a, b):
    return clamp((t - a) / (b - a)) if b != a else float(t >= a)


def eio(u):
    return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


def eout(u, p=3):
    return 1 - (1 - u) ** p


def eoexp(u):
    return 1 if u >= 1 else 1 - 2 ** (-10 * u)


def F(t):
    return int(round(t * FPS))


# ------------------------------------------------------------------ footage
class Clip:
    def __init__(self, key, file, ss, t0, t1, speed=1.0):
        self.key, self.file, self.ss, self.speed = key, file, ss, speed
        self.n0, self.n1 = max(0, F(t0) - 12), min(N, F(t1) + 12)

    def path(self, n):
        return os.path.join(CACHE, f'{self.key}_{n:04d}.jpg')

    def frame(self, n):
        n = min(max(n, self.n0), self.n1 - 1)
        im = cv2.imread(self.path(n))
        return im.astype(np.float32)


CL = {}


def clip(key, file, ss, t0, t1, speed=1.0):
    CL[key] = Clip(key, file, ss, t0, t1, speed)


C = CUTS
clip('alarm', '23159.mp4', 2.0, C[0], C[1])
clip('racks', '23215.mp4', 1.0, C[1], C[2])
clip('code_hands', '46634.mp4', 4.0, C[3], C[4])
clip('earth', '29351.mp4', 3.0, C[3], C[4])
clip('code', '9757.mp4', 5.0, C[4], C[5])
clip('dc', '22787.mp4', 0.5, C[4], C[5])
clip('hall', '23219.mp4', 2.0, C[5], C[6])
clip('prague', '44880.mp4', 1.0, C[8], C[9])
clip('presser', '24357.mp4', 3.0, C[9], C[10])
clip('globe', '29351.mp4', 9.0, C[9], C[10])
clip('servers2', '7866.mp4', 2.0, C[10], C[11])
clip('hacker', '46627.mp4', 1.5, C[12], C[13])
clip('reporters', '23169.mp4', 4.0, C[12], C[13])
clip('anchor', '23227.mp4', 2.0, C[12], C[13])
clip('paper', '41192.mp4', 0.5, C[13], C[14])
clip('phone_tv', '32454.mp4', 1.0, C[13], C[14])
clip('static', '46291.mp4', 1.0, C[13], C[14])
clip('login', '23030.mp4', 3.0, C[14], C[15])
clip('reader', '14710.mp4', 1.0, C[14], C[16])


def prep():
    os.makedirs(CACHE, exist_ok=True)
    for c in CL.values():
        if os.path.exists(c.path(c.n0)) and os.path.exists(c.path(c.n1 - 1)):
            continue
        n = c.n1 - c.n0
        vf = f'setpts=PTS/{c.speed},fps=30,scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720'
        cmd = ['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-ss', f'{c.ss:.2f}', '-i', os.path.join(FOOT, c.file),
               '-frames:v', str(n), '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-']
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
        last = None
        for k in range(n):
            b = p.stdout.read(1280 * 720 * 3)
            if len(b) == 1280 * 720 * 3:
                last = np.frombuffer(b, np.uint8).reshape(720, 1280, 3)
            cv2.imwrite(c.path(c.n0 + k), last, [cv2.IMWRITE_JPEG_QUALITY, 94])
        p.wait()
        print('clip', c.key, c.n0, c.n1, flush=True)


# ------------------------------------------------------------------ grading + image helpers
def grade(img, sat=0.55, gain=0.8, gam=1.15, red_keep=0.0, tint=(1.05, 1.0, 0.95)):
    x = np.clip(img / 255, 0, 1)
    lum = (x[..., 0] * 0.114 + x[..., 1] * 0.587 + x[..., 2] * 0.299)[..., None]
    red = np.clip((x[..., 2:3] - np.maximum(x[..., 1:2], x[..., 0:1])) * 3, 0, 1) * red_keep
    s = sat + (1 - sat) * red
    x = lum + (x - lum) * s
    x = np.clip(x * gain, 0, 1) ** gam
    x = x * np.array(tint, np.float32)
    x = np.clip(x, 0, 1)
    x = x * x * (3 - 2 * x) * 0.35 + x * 0.65
    return x * 255


def cover(img, w, h, zoom=1.0, fx=0.5, fy=0.5):
    ih, iw = img.shape[:2]
    sc = max(w / iw, h / ih) * zoom
    cw, ch = w / sc, h / sc
    x0 = clamp(fx * iw - cw / 2, 0, iw - cw)
    y0 = clamp(fy * ih - ch / 2, 0, ih - ch)
    M = np.float32([[sc, 0, -x0 * sc], [0, sc, -y0 * sc]])
    return cv2.warpAffine(img, M, (int(w), int(h)), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


def full_bleed(key, n, zoom=1.0, fx=0.5, fy=0.5, blur=0.0, **g):
    im = cover(CL[key].frame(n), W, H, zoom, fx, fy)
    if blur:
        im = cv2.GaussianBlur(im, (0, 0), blur)
    return grade(im, **g)


def sharpen(img, k=0.35):
    return np.clip(img + (img - cv2.GaussianBlur(img, (0, 0), 2.0)) * k, 0, 255)


def panel(canvas, img, x, y, w, h, border=True, shadow=True, alpha=1.0):
    """Footage card: img (any size) cover-fit into (x, y, w, h) with a thin border and soft shadow."""
    x, y, w, h = int(x), int(y), int(w), int(h)
    if alpha <= 0.01:
        return
    if shadow:
        sh = np.zeros((H, W), np.float32)
        cv2.rectangle(sh, (x + 10, y + 26), (x + w + 10, y + h + 30), 1.0, -1)
        sh = cv2.GaussianBlur(sh, (0, 0), 30)[..., None] * 0.75 * alpha
        canvas *= (1 - sh)
    sub = sharpen(cover(img, w, h))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    canvas[y0:y1, x0:x1] = canvas[y0:y1, x0:x1] * (1 - alpha) + sub[y0 - y:y1 - y, x0 - x:x1 - x] * alpha
    if border:
        bc = float(110 * alpha + float(canvas[y0, x0, 0]) * (1 - alpha))
        cv2.rectangle(canvas, (int(x0), int(y0)), (int(x1 - 1), int(y1 - 1)), (bc, bc, bc), 2)


def vignette_mask():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    return (1 - np.clip((d - 0.55) / 0.9, 0, 1) ** 1.6 * 0.65)[..., None]


VIG = None


# ------------------------------------------------------------------ typography
_f = {}


def font(path, size):
    k = (path, int(size))
    if k not in _f:
        _f[k] = ImageFont.truetype(path, int(size))
    return _f[k]


def text_layer(s, fnt, size, color=WHITE, track=0.0, stroke=0):
    """Render a single line to an RGBA numpy array (tight bbox), with letter-spacing `track` (em)."""
    f = font(fnt, size)
    widths = [f.getlength(ch) for ch in s]
    tw = sum(widths) + track * size * max(0, len(s) - 1)
    asc, desc = f.getmetrics()
    im = Image.new('RGBA', (int(tw + size * 0.3 + stroke * 2), int(asc + desc + size * 0.1 + stroke * 2)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = size * 0.15 + stroke
    for ch, wv in zip(s, widths):
        d.text((x, stroke), ch, font=f, fill=color + (255,), stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
        x += wv + track * size
    a = np.asarray(im).astype(np.float32)
    ys, xs = np.where(a[..., 3] > 0)
    if len(xs) == 0:
        return a
    return a[max(0, ys.min() - 4):ys.max() + 5, max(0, xs.min() - 4):xs.max() + 5]


_tl = {}


def tl(s, fnt, size, color=WHITE, track=0.0, maxw=940):
    f = font(fnt, size)
    w_ = sum(f.getlength(ch) for ch in s) + track * size * max(0, len(s) - 1) + size * 0.3
    if w_ > maxw:
        size = int(size * maxw / w_)
    k = (s, fnt, int(size), color, round(track, 3))
    if k not in _tl:
        if len(_tl) > 400:
            _tl.clear()
        _tl[k] = text_layer(s, fnt, size, color, track)
    return _tl[k]


def put(canvas, layer, x, y, anchor='c', alpha=1.0, scale=1.0, wipe=1.0, wipe_dir='x', blur=0.0, glow=0.0):
    """Composite an RGBA text layer. anchor: 'c' centre, 'l' left-centre, 'r' right-centre. wipe: 0..1 mask reveal."""
    if alpha <= 0.005 or wipe <= 0.001:
        return
    L = layer
    if scale != 1.0:
        L = cv2.resize(L, (max(1, int(L.shape[1] * scale)), max(1, int(L.shape[0] * scale))), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)
    h, w = L.shape[:2]
    if anchor == 'c':
        x0, y0 = int(x - w / 2), int(y - h / 2)
    elif anchor == 'l':
        x0, y0 = int(x), int(y - h / 2)
    else:
        x0, y0 = int(x - w), int(y - h / 2)
    a = L[..., 3] / 255 * alpha
    if wipe < 1:
        if wipe_dir == 'x':
            m = np.clip((np.arange(w)[None, :] - (wipe * (w + 60) - 60)) / -60 + 0, 0, 1)
            m = np.clip((wipe * (w + 60) - np.arange(w)[None, :]) / 60, 0, 1)
            a = a * m
        else:                                   # rise from below inside its own box
            m = np.clip((wipe * (h + 40) - (h - np.arange(h)[:, None])) / 40, 0, 1)
            a = a * m
    rgb = L[..., :3][..., ::-1]
    if blur > 0.3:
        a = cv2.GaussianBlur(a, (0, 0), blur)
        rgb = cv2.GaussianBlur(rgb, (0, 0), blur)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya:
        return
    sa = a[ya - y0:yb - y0, xa - x0:xb - x0][..., None]
    sr = rgb[ya - y0:yb - y0, xa - x0:xb - x0]
    if glow > 0:
        g = cv2.GaussianBlur(sa[..., 0], (0, 0), 18)[..., None] * glow
        reg = canvas[ya:yb, xa:xb]
        canvas[ya:yb, xa:xb] = 255 - (255 - reg) * (255 - g * sr) / 255
    canvas[ya:yb, xa:xb] = canvas[ya:yb, xa:xb] * (1 - sa) + sr * sa


def chip(canvas, s, x, y, alpha=1.0, color=(220, 224, 228), bg=(20, 22, 26), dot=None, size=28, anchor='l', wipe=1.0):
    """Mono data chip: small caps text in a dark box, optional coloured dot."""
    L = tl(s, MONO_B, size, color, 0.04)
    h, w = L.shape[:2]
    padx, pady = int(size * 0.6), int(size * 0.45)
    bw = w + padx * 2 + (int(size * 0.9) if dot else 0)
    bh = h + pady * 2
    x0 = int(x if anchor == 'l' else x - bw / 2 if anchor == 'c' else x - bw)
    y0 = int(y - bh / 2)
    vis = int(bw * clamp(wipe))
    if vis < 4 or alpha <= 0:
        return
    reg = canvas[y0:y0 + bh, x0:x0 + vis]
    canvas[y0:y0 + bh, x0:x0 + vis] = reg * (1 - 0.82 * alpha) + np.array(bg[::-1], np.float32) * 0.82 * alpha
    cv2.rectangle(canvas, (int(x0), int(y0)), (int(x0 + vis - 1), int(y0 + bh - 1)), (70.0 * alpha,) * 3, 1)
    tx = x0 + padx
    if dot:
        cv2.circle(canvas, (tx + int(size * 0.3), y0 + bh // 2), int(size * 0.22), tuple(float(c) for c in dot[::-1]), -1, cv2.LINE_AA)
        tx += int(size * 0.9)
    sub = np.zeros((bh, bw, 4), np.float32)
    put(canvas, L, tx, y0 + bh / 2, 'l', alpha, wipe=clamp((wipe * bw - (tx - x0)) / max(1, w)))


def strike(canvas, x0, x1, y, u, color=RED_BGR, thick=10):
    if u <= 0:
        return
    xe = int(x0 + (x1 - x0) * eout(u))
    cv2.line(canvas, (int(x0), int(y)), (xe, int(y)), tuple(float(c) for c in color), thick, cv2.LINE_AA)


# ------------------------------------------------------------------ maps
GEO = json.load(open(os.path.join(ROOT, 'assets', 'maps', 'countries50m.json')))


def _rings(g):
    if g is None:
        return []
    if g['type'] == 'Polygon':
        return [g['coordinates'][0]]
    return [p[0] for p in g['coordinates']]


RINGS = [(c.get('id'), [np.array(r, np.float64) for r in _rings(c['geom'])]) for c in GEO]


def draw_map(canvas, lon0, lat0, scale, hi=(), hi_alpha=0.0, alpha=1.0, grid=True):
    """Equirectangular map centred on (lon0, lat0); `scale` = px per degree. Highlight country ids in red."""
    lay = np.zeros((H, W, 3), np.float32)
    k = math.cos(math.radians(max(-60, min(60, lat0)))) * 0 + 1.0

    def P(a):
        return np.stack([(a[:, 0] - lon0) * scale * 1.0 + W / 2, (lat0 - a[:, 1]) * scale * 1.25 + H / 2], 1)
    if grid:
        for lon in range(-180, 181, 15):
            x = int((lon - lon0) * scale + W / 2)
            if 0 <= x < W:
                cv2.line(lay, (x, 0), (x, H), (34, 30, 26), 1)
        for lat in range(-75, 76, 15):
            y = int((lat0 - lat) * scale * 1.25 + H / 2)
            if 0 <= y < H:
                cv2.line(lay, (0, y), (W, y), (34, 30, 26), 1)
    for cid, rings in RINGS:
        pts = [P(r).astype(np.int32) for r in rings]
        pts = [p for p in pts if (p[:, 0].max() > -50 and p[:, 0].min() < W + 50 and p[:, 1].max() > -50 and p[:, 1].min() < H + 50)]
        if not pts:
            continue
        if cid in hi:
            col = (62 * (1 - hi_alpha) + 46 * hi_alpha, 56 * (1 - hi_alpha) + 48 * hi_alpha, 50 * (1 - hi_alpha) + 190 * hi_alpha)
            cv2.fillPoly(lay, pts, col, cv2.LINE_AA)
            cv2.polylines(lay, pts, True, (90, 100, 255), 3, cv2.LINE_AA)
        else:
            cv2.fillPoly(lay, pts, (52, 46, 40), cv2.LINE_AA)
            cv2.polylines(lay, pts, True, (88, 80, 72), 1, cv2.LINE_AA)
    canvas[:] = canvas * (1 - alpha) + (INK + lay) * alpha


def map_xy(lon, lat, lon0, lat0, scale):
    return (lon - lon0) * scale + W / 2, (lat0 - lat) * scale * 1.25 + H / 2


def pulse(canvas, x, y, t, t0, color=(46, 59, 226), r=16):
    u = (t - t0) % 1.4 / 1.4
    if t < t0:
        return
    cv2.circle(canvas, (int(x), int(y)), int(r), tuple(float(c) for c in color), -1, cv2.LINE_AA)
    cv2.circle(canvas, (int(x), int(y)), int(r + u * 60), tuple(float(c) * (1 - u) for c in color), 3, cv2.LINE_AA)


# ------------------------------------------------------------------ photos
_ph = {}


def photo(name):
    if name not in _ph:
        _ph[name] = cv2.imread(os.path.join(PHOTO, name)).astype(np.float32)
    return _ph[name]


def credit(canvas, s, alpha=1.0):
    put(canvas, tl(s, MONO, 22, (170, 174, 180), 0.02), 70, 1512, 'l', alpha * 0.85)


def source(canvas, s, alpha=1.0, y=1420):
    put(canvas, tl(s, MONO, 24, (176, 180, 186), 0.02), 70, y, 'l', alpha * 0.9)


# ------------------------------------------------------------------ scenes (each returns a BGR float canvas)
def bg_dark(key=None, n=0):
    c = np.zeros((H, W, 3), np.float32) + INK
    if key:
        im = cover(CL[key].frame(n), W // 4, H // 4, 1.2)
        im = cv2.resize(cv2.GaussianBlur(grade(im, sat=0.3, gain=0.5), (0, 0), 6), (W, H))
        c = c * 0.6 + im * 0.4
    return c


def s0(n, t):   # THIS WEEK — server room under attack
    c = full_bleed('alarm', n, zoom=1.12 + 0.08 * rng(t, 0, C[1]), fx=0.55, sat=0.6, gain=0.75, red_keep=1.0)
    c *= 0.72
    u = eoexp(rng(t, 0.0, 0.45))
    put(c, tl('THIS WEEK', ANTON, 250, WHITE, 0.01), W / 2, 560, 'c', alpha=min(1, u * 2), scale=1.25 - 0.25 * u)
    chip(c, 'DEC 8 - 16, 2026', W / 2, 740, alpha=rng(t, 0.35, 0.6), anchor='c', dot=RED, wipe=rng(t, 0.35, 0.8))
    v1 = rng(t, WORDS[2]['s'] - 0.05, WORDS[2]['s'] + 0.35)
    put(c, tl('HACKERS TARGETED', INTER_B, 78, WHITE, 0.0), W / 2, 905, 'c', alpha=1, wipe=eout(v1))
    v2 = rng(t, at('government') - 0.05, at('government') + 0.4)
    put(c, tl('GOVERNMENT SYSTEMS', ANTON, 132, RED, 0.01), W / 2, 1035, 'c', wipe=eout(v2))
    return c


def s1(n, t):   # exposed weaknesses, dozens of public-sector servers — racks panel + node grid
    c = full_bleed('racks', n, zoom=1.3, blur=14, sat=0.4, gain=0.45)
    panel(c, grade(CL['racks'].frame(n), sat=0.6, gain=0.85, red_keep=0.6), 70, 330, 940, 560)
    put(c, tl('EXPOSED', ANTON, 118, WHITE, 0.01), 70, 1000, 'l', wipe=eout(rng(t, T['exposed'], T['exposed'] + 0.4)))
    put(c, tl('SECURITY WEAKNESSES', INTER_B, 60, (200, 204, 210)), 70, 1092, 'l', wipe=eout(rng(t, at('security') - 0.05, at('weaknesses') + 0.3)))
    # node grid: dozens of servers light up
    k = 0
    lit = int(48 * eout(rng(t, T['dozens'] - 0.1, T['dozens'] + 1.4)))
    for j in range(4):
        for i in range(12):
            x, y = 98 + i * 76, 1190 + j * 52
            col = (46, 59, 226) if k < lit else (70, 64, 58)
            cv2.rectangle(c, (x, y), (x + 54, y + 34), col, -1 if k < lit else 2)
            k += 1
    put(c, tl('DOZENS', ANTON, 96, RED, 0.02), 70, 1440, 'l', wipe=eout(rng(t, T['dozens'] - 0.05, T['dozens'] + 0.3)))
    put(c, tl('OF PUBLIC-SECTOR SERVERS', INTER_B, 46, WHITE), 380, 1450, 'l', wipe=eout(rng(t, T['public'] - 0.1, T['public'] + 0.6)))
    chip(c, 'REPORTEDLY', 70, 260, alpha=rng(t, at('reportedly') - 0.1, at('reportedly') + 0.2), dot=CYAN)
    return c


def s2(n, t):   # BUT HERE'S THE QUESTION — pause
    c = bg_dark('racks', n)
    u = rng(t, C[2], C[3])
    put(c, tl("BUT HERE'S", INTER_M, 64, MUTED, 0.1 + 0.25 * u), W / 2, 880, 'c', alpha=rng(t, C[2], C[2] + 0.3))
    put(c, tl('THE QUESTION', ANTON, 150, WHITE, 0.02 + 0.06 * u), W / 2, 1000, 'c', alpha=rng(t, T['question'] + 0.3, T['question'] + 0.6), glow=0.4)
    return c


def s3(n, t):   # split: a wave of cybercrime / or something much bigger?
    c = bg_dark()
    top = grade(cover(CL['code_hands'].frame(n), W, 940, 1.05), sat=0.5, gain=0.7)
    bot = grade(cover(CL['earth'].frame(n), W, 940, 1.2 + 0.1 * rng(t, C[3], C[4]), fx=0.55), sat=0.8, gain=0.9)
    sl = eio(rng(t, C[3], C[3] + 0.45))
    c[:940] = cv2.warpAffine(top, np.float32([[1, 0, -(1 - sl) * W], [0, 1, 0]]), (W, 940))
    bl = eio(rng(t, T['bigger'] - 0.5, T['bigger'] - 0.05))
    c[980:] = c[980:] * (1 - bl) + cv2.warpAffine(bot, np.float32([[1, 0, (1 - bl) * W], [0, 1, 0]]), (W, 940)) * bl
    c[940:980] = INK
    c[:940] *= 0.62
    c[980:] *= 0.75
    put(c, tl('ARE WE WITNESSING', INTER_B, 52, MUTED, 0.08), W / 2, 330, 'c', alpha=rng(t, T['are'] - 0.1, T['are'] + 0.2))
    put(c, tl('A WAVE OF', INTER_B, 70, WHITE), W / 2, 560, 'c', wipe=eout(rng(t, at('a wave') - 0.05, at('a wave') + 0.4)))
    put(c, tl('CYBERCRIME', ANTON, 170, WHITE, 0.01), W / 2, 700, 'c', wipe=eout(rng(t, T['cybercrime'] - 0.05, T['cybercrime'] + 0.4)))
    put(c, tl('OR SOMETHING', INTER_B, 70, WHITE), W / 2, 1180, 'c', wipe=eout(rng(t, at('or something') - 0.05, at('or something') + 0.4)))
    put(c, tl('MUCH BIGGER?', ANTON, 170, RED, 0.01), W / 2, 1320, 'c', wipe=eout(rng(t, at('much') - 0.05, at('much') + 0.45)), glow=0.25)
    return c


US_C = (-98.0, 39.0)


def s4(n, t):   # United States map -> CVE card over code
    c = bg_dark()
    u = eio(rng(t, C[4], T['researchers'] + 0.2))
    lon0, lat0 = -20 + (US_C[0] + 20) * u, 25 + (US_C[1] - 25) * u
    sc = 5.5 + (17 - 5.5) * u
    draw_map(c, lon0, lat0, sc, hi=('840',), hi_alpha=rng(t, T['us'] + 0.2, T['us'] + 0.8))
    x, y = map_xy(-77.03, 38.9, lon0, lat0, sc)
    pulse(c, x, y, t, T['us'] + 0.6)
    put(c, tl('UNITED STATES', ANTON, 120, WHITE, 0.03), W / 2, 420, 'c', wipe=eout(rng(t, at('united') - 0.05, at('states') + 0.3)))
    chip(c, 'SECURITY RESEARCHERS REPORT ATTACKS', W / 2, 545, anchor='c', dot=CYAN, alpha=rng(t, T['researchers'], T['researchers'] + 0.3), wipe=rng(t, T['researchers'], T['researchers'] + 0.7))
    # document card slides across: the flaw
    v = eout(rng(t, T['microsoft'] - 0.7, T['microsoft'] - 0.1), 4)
    if v > 0:
        cx = W + 560 - v * (W / 2 + 560)
        card = np.zeros((H, W, 3), np.float32)
        x0, y0, cw, ch = int(cx - 470), 980, 940, 520
        code = grade(cover(CL['code'].frame(n), cw, ch, 1.1), sat=0.3, gain=0.35)
        c[y0:y0 + ch, max(0, x0):min(W, x0 + cw)] = code[:, max(0, -x0):cw - max(0, x0 + cw - W)] * 0.9 + c[y0:y0 + ch, max(0, x0):min(W, x0 + cw)] * 0.1
        cv2.rectangle(c, (x0, y0), (x0 + cw, y0 + ch), (90, 90, 90), 2)
        cv2.rectangle(c, (x0, y0), (x0 + 12, y0 + ch), tuple(float(q) for q in RED_BGR), -1)
        put(c, tl('NEWLY DISCLOSED', MONO_B, 30, CYAN, 0.12), x0 + 50, y0 + 70, 'l')
        put(c, tl('MICROSOFT', ANTON, 120, WHITE, 0.02), x0 + 50, y0 + 175, 'l')
        put(c, tl('VULNERABILITY', ANTON, 120, RED, 0.02), x0 + 50, y0 + 300, 'l')
        put(c, tl('CVE-2026-142748  "NemesIIS"', MONO_B, 34, (220, 224, 228)), x0 + 50, y0 + 400, 'l')
        put(c, tl('PATCHED DEC 8 - EXPLOITED WITHIN HOURS', MONO, 26, (170, 176, 184)), x0 + 50, y0 + 460, 'l')
    source(c, 'SOURCES: TECHCRUNCH, WASHINGTON POST (DEC 14, 2026)', alpha=rng(t, T['microsoft'], T['microsoft'] + 0.4), y=1475)
    return c


def s5(n, t):   # More than 80 government servers — counter + 81 tiles
    c = full_bleed('hall', n, zoom=1.15 + 0.08 * rng(t, C[5], C[6]), sat=0.45, gain=0.55)
    c *= 0.6
    k = eout(rng(t, at('80') - 0.25, at('80') + 0.6), 3)
    num = int(round(80 * k))
    put(c, tl('MORE THAN', INTER_B, 64, MUTED, 0.1), W / 2, 470, 'c', alpha=rng(t, T['more'] - 0.1, T['more'] + 0.2))
    put(c, tl(f'{num}', ANTON, 420, WHITE, 0.0), W / 2 - 30, 760, 'c', glow=0.3)
    put(c, tl('+', ANTON, 220, RED), W / 2 + 230, 700, 'c', alpha=k)
    put(c, tl('GOVERNMENT SERVERS', ANTON, 104, WHITE, 0.02), W / 2, 1010, 'c', wipe=eout(rng(t, at('government', after=T['more']) - 0.05, at('servers', after=T['more']) + 0.3)))
    lit = int(81 * eout(rng(t, at('targeted', after=T['more']) - 0.6, at('targeted', after=T['more']) + 0.3)))
    for kk in range(81):
        i, j = kk % 9, kk // 9
        x, y = 205 + i * 76, 1110 + j * 30
        cv2.rectangle(c, (x, y), (x + 60, y + 20), (46, 59, 226) if kk < lit else (78, 72, 66), -1 if kk < lit else 1)
    chip(c, 'REPORTEDLY TARGETED - IN ABOUT 13 HOURS', W / 2, 1400, anchor='c', dot=RED, alpha=rng(t, T['targeted2'] - 0.2, T['targeted2'] + 0.2), wipe=rng(t, T['targeted2'] - 0.2, T['targeted2'] + 0.5))
    source(c, 'SOURCES: INFRAWATCH VIA BENZINGA, TECHXPLORE', alpha=rng(t, T['targeted2'], T['targeted2'] + 0.4), y=1475)
    return c


def s6(n, t):   # DOJ building — legacy system breached
    p = photo('doj.jpg')
    u = rng(t, C[6], C[7])
    c = bg_dark()
    big = grade(cover(p, W, H, 1.0, fx=0.5, fy=0.5), sat=0.4, gain=0.35)
    c[:] = cv2.GaussianBlur(big, (0, 0), 18)
    panel(c, grade(cover(p, 1040, 700, 1.04 + 0.08 * u, fx=0.5 + 0.06 * u), sat=0.55, gain=0.8), 20, 440, 1040, 700)
    put(c, tl('U.S. DEPARTMENT', ANTON, 118, WHITE, 0.02), 70, 285, 'l', wipe=eout(rng(t, T['justice'], T['justice'] + 0.45)))
    put(c, tl('OF JUSTICE', ANTON, 118, WHITE, 0.02), 70, 395, 'l', wipe=eout(rng(t, T['justice'] + 0.2, T['justice'] + 0.65)))
    chip(c, 'CONFIRMED', 70, 1215, dot=CYAN, alpha=rng(t, at('confirmed') - 0.1, at('confirmed') + 0.2), wipe=rng(t, at('confirmed') - 0.1, at('confirmed') + 0.4))
    put(c, tl('ONE OF ITS LEGACY SYSTEMS', INTER_B, 58, WHITE), 70, 1300, 'l', wipe=eout(rng(t, at('one of its') - 0.05, at('systems', after=T['justice']) + 0.3)))
    sv = rng(t, T['breached'] - 0.1, T['breached'] + 0.12)
    if sv > 0:   # stamp
        s = 1.6 - 0.6 * eout(sv)
        put(c, tl('BREACHED', ANTON, 190, RED, 0.04), W / 2, 790, 'c', alpha=min(1, sv * 1.5), scale=s, glow=0.35)
    put(c, tl('SYSTEM WAS BEING DECOMMISSIONED; TAKEN OFFLINE', MONO, 24, (170, 176, 184)), 70, 1370, 'l', alpha=rng(t, T['breached'] + 0.3, T['breached'] + 0.6))
    credit(c, 'PHOTO: APK / WIKIMEDIA COMMONS, CC BY 4.0', alpha=rng(t, C[6] + 0.3, C[6] + 0.8))
    source(c, 'SOURCES: CNBC, FORBES (DEC 16, 2026)', alpha=rng(t, T['breached'], T['breached'] + 0.4), y=1475)
    return c


def s7(n, t):   # But that's not where the story gets interesting.
    c = bg_dark('hall', n)
    put(c, tl("BUT THAT'S NOT WHERE", INTER_B, 66, MUTED, 0.05), W / 2, 820, 'c', wipe=eout(rng(t, C[7], C[7] + 0.4)))
    put(c, tl('THE STORY GETS', INTER_B, 66, WHITE, 0.05), W / 2, 905, 'c', wipe=eout(rng(t, at('the story') - 0.05, at('gets') + 0.3)))
    v = eout(rng(t, T['interesting'] - 0.05, T['interesting'] + 0.35))
    put(c, tl('INTERESTING', ANTON, 190, RED, 0.01 + 0.05 * rng(t, T['interesting'], C[8])), W / 2, 1050, 'c', alpha=v, scale=1.15 - 0.15 * v, glow=0.3)
    return c


CZ_C = (15.4, 49.8)


def s8(n, t):   # Atlantic -> Czechia -> Prague -> Interior Ministry
    c = bg_dark()
    ta, tb = C[8], T['czech'] + 0.3
    u = eio(rng(t, ta, tb))
    lon0 = US_C[0] + (CZ_C[0] - US_C[0]) * u
    lat0 = US_C[1] + (CZ_C[1] - US_C[1]) * u
    zoom_u = eio(rng(t, tb - 0.2, tb + 0.9))
    sc = (14 - 10 * math.sin(math.pi * u)) * (1 - zoom_u) + 85 * zoom_u
    m_end = T['ministry'] - 0.9
    if t < m_end:
        draw_map(c, lon0, lat0, sc, hi=('203',), hi_alpha=rng(t, T['czech'] - 0.1, T['czech'] + 0.4))
        x, y = map_xy(14.42, 50.09, lon0, lat0, sc)
        pulse(c, x, y, t, T['czech'] + 0.5)
        put(c, tl('CZECH REPUBLIC', ANTON, 118, WHITE, 0.03), W / 2, 420, 'c', wipe=eout(rng(t, T['czech'] - 0.05, T['czech'] + 0.4)))
        put(c, tl('PRAGUE', MONO_B, 32, (230, 232, 236), 0.2), x + 36, y, 'l', alpha=rng(t, T['czech'] + 0.6, T['czech'] + 0.9))
    # mask reveal: the ministry photo opens from the Prague pin as a growing rectangle
    r = eio(rng(t, m_end - 0.1, m_end + 0.55))
    if r > 0:
        p = photo('cz3.jpg')
        ph = grade(cover(p, 1040, 760, 1.04 + 0.06 * rng(t, m_end, C[9]), fx=0.45), sat=0.55, gain=0.85)
        bgp = cv2.GaussianBlur(grade(cover(p, W, H), sat=0.4, gain=0.35), (0, 0), 18)
        mw, mh = int(1040 * r), int(760 * r)
        cx, cy = W // 2, 860
        canv2 = bgp.copy()
        panel(canv2, ph, 20, 480, 1040, 760)
        put(canv2, tl('MINISTRY OF THE INTERIOR', ANTON, 96, WHITE, 0.02), 70, 300, 'l', wipe=eout(rng(t, at('interior') - 0.05, T['ministry'] + 0.4)))
        put(canv2, tl('PRAGUE, CZECH REPUBLIC', MONO_B, 30, (190, 196, 204), 0.1), 70, 395, 'l', alpha=rng(t, T['ministry'], T['ministry'] + 0.3))
        chip(canv2, 'MAJOR CYBERATTACK - DETECTED DEC 10', 70, 1320, dot=RED, alpha=rng(t, at('major') - 0.1, at('major') + 0.2), wipe=rng(t, at('major') - 0.1, at('major') + 0.5))
        put(canv2, tl('CITIZEN PORTALS TAKEN OFFLINE', INTER_B, 52, WHITE), 70, 1400, 'l', alpha=rng(t, T['ministry'] + 0.2, T['ministry'] + 0.5))
        credit(canv2, 'PHOTO: GAMPE / WIKIMEDIA COMMONS, CC BY-SA 4.0', alpha=rng(t, m_end + 0.4, m_end + 0.8))
        source(canv2, 'SOURCES: BLEEPINGCOMPUTER, TECHRADAR (DEC 2026)', alpha=rng(t, T['ministry'], T['ministry'] + 0.4), y=1475)
        if r < 1:
            m = np.zeros((H, W), np.float32)
            cv2.rectangle(m, (cx - mw // 2 * 2, cy - mh // 2 * 2), (cx + mw // 2 * 2, cy + mh // 2 * 2), 1.0, -1)
            m = cv2.GaussianBlur(m, (0, 0), 6)[..., None]
            c[:] = c * (1 - m) + canv2 * m
        else:
            c = canv2
    return c


def s9(n, t):   # across the world: globe + press conference, geopolitical conflicts
    c = full_bleed('globe', n, zoom=1.05 + 0.1 * rng(t, C[9], C[10]), fx=0.55, sat=0.85, gain=0.8)
    c *= 0.85
    # network arcs (illustrative, no attribution implied)
    rs = np.random.default_rng(4)
    pts = [(rs.uniform(150, 930), rs.uniform(480, 900)) for _ in range(9)]
    grow = rng(t, C[9], C[9] + 2.5)
    for a in range(len(pts)):
        b = (a + 3) % len(pts)
        (x1, y1), (x2, y2) = pts[a], pts[b]
        mx, my = (x1 + x2) / 2, min(y1, y2) - 160
        q = clamp(grow * 2 - a * 0.12)
        ps = [((1 - s) ** 2 * x1 + 2 * (1 - s) * s * mx + s * s * x2, (1 - s) ** 2 * y1 + 2 * (1 - s) * s * my + s * s * y2) for s in np.linspace(0, q, 30)]
        cv2.polylines(c, [np.array(ps, np.int32)], False, (150, 140, 90), 1, cv2.LINE_AA)
        cv2.circle(c, (int(x1), int(y1)), 6, (255, 230, 160), -1, cv2.LINE_AA)
    put(c, tl('ACROSS THE WORLD', ANTON, 120, WHITE, 0.03), W / 2, 320, 'c', wipe=eout(rng(t, C[9] + 0.1, at('world') + 0.3)))
    pv = eout(rng(t, T['governments'] - 0.4, T['governments'] + 0.1), 4)
    if pv > 0:
        panel(c, grade(CL['presser'].frame(n), sat=0.55, gain=0.85), 70 - (1 - pv) * 1100, 470, 640, 400, alpha=1)
        chip(c, 'GOVERNMENTS INCREASINGLY WORRIED', 70, 930, dot=CYAN, alpha=pv, wipe=rng(t, T['governments'], at('worried') + 0.3))
    put(c, tl('CYBER OPERATIONS', ANTON, 108, WHITE, 0.02), W / 2, 1110, 'c', wipe=eout(rng(t, at('cyber operations') - 0.05, at('operations') + 0.4)))
    put(c, tl('that may be connected to', INTER_I, 54, (200, 204, 210)), W / 2, 1205, 'c', wipe=eout(rng(t, at('that may') - 0.05, at('connected') + 0.3)))
    put(c, tl('GEOPOLITICAL CONFLICTS', ANTON, 104, RED, 0.02), W / 2, 1310, 'c', wipe=eout(rng(t, T['geo'] - 0.05, T['geo'] + 0.6)), glow=0.2)
    return c


def s10(n, t):  # Now think about this. / the damage is only part of the story
    c = bg_dark('servers2', n)
    tw = at('when a cyber') - 0.2
    if t < tw:
        v = eout(rng(t, C[10] + 0.2, C[10] + 0.6))
        put(c, tl('NOW THINK', ANTON, 170, WHITE, 0.02), W / 2, 880, 'c', alpha=v, scale=1.08 - 0.08 * v)
        put(c, tl('ABOUT THIS.', ANTON, 170, WHITE, 0.02), W / 2, 1050, 'c', alpha=rng(t, at('about this') - 0.05, at('about this') + 0.3))
        return c
    c = full_bleed('servers2', n, zoom=1.15 + 0.06 * rng(t, tw, C[11]), sat=0.45, gain=0.55)
    c *= 0.55
    put(c, tl('WHEN A CYBERATTACK HAPPENS', INTER_B, 56, (210, 214, 220), 0.02), W / 2, 520, 'c', wipe=eout(rng(t, T['when'] - 0.05, at('happens') + 0.3)))
    put(c, tl('THE DAMAGE', ANTON, 200, WHITE, 0.01), W / 2, 760, 'c', wipe=eout(rng(t, T['damage'] - 0.1, T['damage'] + 0.35)), glow=0.2)
    put(c, tl('IS ONLY', INTER_B, 64, MUTED), W / 2, 940, 'c', alpha=rng(t, at('is only') - 0.05, at('is only') + 0.25))
    # "PART OF THE STORY" — only a part of the phrase is lit, the rest is a ghost
    ghost = tl('PART OF THE STORY', ANTON, 130, (70, 74, 80), 0.02)
    gsz = int(130 * min(1.0, 940 / (sum(font(ANTON, 130).getlength(ch) for ch in 'PART OF THE STORY') + 0.02 * 130 * 16 + 39)))
    part = tl('PART', ANTON, gsz, RED, 0.02)
    gx = W / 2 - ghost.shape[1] / 2
    put(c, ghost, W / 2, 1090, 'c', alpha=rng(t, T['part'] - 0.05, T['part'] + 0.2))
    put(c, part, gx, 1090 - (ghost.shape[0] - part.shape[0]) / 2, 'l', alpha=rng(t, T['part'], T['part'] + 0.2))
    return c


def s11(n, t):  # The next battle is over ATTRIBUTION
    c = bg_dark('servers2', n)
    put(c, tl('THE NEXT BATTLE', INTER_B, 64, MUTED, 0.12), W / 2, 760, 'c', wipe=eout(rng(t, T['next'] - 0.05, at('battle') + 0.3)))
    v = rng(t, T['attribution'] - 0.1, T['attribution'] + 1.4)
    put(c, tl('ATTRIBUTION', ANTON, 160, WHITE, 0.0 + 0.06 * eout(v)), W / 2, 920, 'c', alpha=min(1, v * 4), glow=0.3)
    put(c, tl('at·tri·bu·tion  /  deciding who is responsible', MONO, 28, (160, 166, 174)), W / 2, 1050, 'c', alpha=rng(t, T['attribution'] + 0.4, T['attribution'] + 0.8))
    return c


def s12(n, t):  # WHO DID IT? WHY? WHO BENEFITS? — evidence board
    c = np.zeros((H, W, 3), np.float32) + np.array([20, 18, 16], np.float32)
    rs = np.random.default_rng(8)
    for _ in range(300):
        x, y = rs.integers(0, W), rs.integers(0, H)
        c[y:y + 2, x:x + 2] += 6
    cards = [('WHO DID IT?', 'hacker', T['who1'], (40, 210)), ('WHY?', 'reporters', T['why'], (545, 500)),
             ('WHO BENEFITS?', 'anchor', T['benefits'], (70, 880))]
    pins = []
    for k, (label, key, ts, (x, y)) in enumerate(cards):
        v = eout(rng(t, ts - 0.12, ts + 0.18), 4)
        if v <= 0:
            continue
        rot = [-2.5, 2.0, -1.5][k]
        w_, h_ = 450, 270
        tile = np.zeros((h_ + 110, w_ + 40, 3), np.float32) + np.array([228, 226, 222], np.float32)
        img = grade(cover(CL[key].frame(n), w_, h_), sat=0.5, gain=0.85)
        tile[20:20 + h_, 20:20 + w_] = img
        L = tl(label, ANTON, 64, (20, 20, 22), 0.02)
        lh, lw = L.shape[:2]
        a = L[..., 3:] / 255
        yy, xx = h_ + 30, 30
        tile[yy:yy + lh, xx:xx + lw] = tile[yy:yy + lh, xx:xx + lw] * (1 - a) + L[..., :3][..., ::-1] * a
        s = 1.25 - 0.25 * v
        M = cv2.getRotationMatrix2D((tile.shape[1] / 2, tile.shape[0] / 2), rot, s)
        M[0, 2] += x + tile.shape[1] / 2 - tile.shape[1] / 2
        M[1, 2] += y
        warped = cv2.warpAffine(tile, M, (W, H))
        m = cv2.warpAffine(np.ones(tile.shape[:2], np.float32), M, (W, H))[..., None] * v
        sh = cv2.GaussianBlur(cv2.warpAffine(np.ones(tile.shape[:2], np.float32), M, (W, H)), (0, 0), 22)[..., None] * 0.6 * v
        c *= (1 - np.roll(np.roll(sh, 18, 0), 10, 1))
        c[:] = c * (1 - m) + warped * m
        px, py = int(x + tile.shape[1] / 2), int(y + 18)
        pins.append((px, py, ts))
        cv2.circle(c, (px, py), 13, tuple(float(q) for q in RED_BGR), -1, cv2.LINE_AA)
    for (a, b) in zip(pins, pins[1:]):
        u = rng(t, b[2] - 0.1, b[2] + 0.5)
        if u > 0:
            xe, ye = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
            cv2.line(c, (a[0], a[1]), (int(xe), int(ye)), tuple(float(q) for q in RED_BGR), 4, cv2.LINE_AA)
    put(c, tl('FROM THE PUBLIC BELIEVING', INTER_B, 46, WHITE), W / 2, 1340, 'c', alpha=rng(t, at('from the public') - 0.1, at('from the public') + 0.3))
    put(c, tl('A PARTICULAR VERSION OF EVENTS?', ANTON, 74, RED, 0.02), W / 2, 1430, 'c', wipe=eout(rng(t, at('a particular') - 0.05, at('events') + 0.3)))
    return c


def s13(n, t):  # information itself can become a weapon
    c = bg_dark()
    tiles = [('paper', 60, 300, 600, 420, T['because'] - 0.1), ('phone_tv', 420, 600, 600, 420, at('modern') - 0.1),
             ('static', 120, 960, 600, 420, at('warfare') - 0.1)]
    for key, x, y, w_, h_, ts in tiles:
        v = eout(rng(t, ts, ts + 0.35), 4)
        if v > 0:
            panel(c, grade(CL[key].frame(n), sat=0.45, gain=0.8), x, y + (1 - v) * 80, w_, h_, alpha=v)
    c *= 1 - 0.45 * rng(t, T['information'] - 0.3, T['information'])
    put(c, tl('IN MODERN WARFARE', INTER_B, 58, MUTED, 0.1), W / 2, 250, 'c', wipe=eout(rng(t, at('in modern') - 0.05, at('warfare') + 0.3)))
    swap = rng(t, T['weapon'] - 0.1, T['weapon'] + 0.15)
    up = eio(swap)
    put(c, tl('INFORMATION', ANTON, 170, WHITE, 0.01), W / 2, 1180 - 120 * up, 'c', alpha=rng(t, T['information'] - 0.05, T['information'] + 0.25), glow=0.25)
    put(c, tl('ITSELF', INTER_B, 54, (200, 204, 210), 0.12), W / 2, 1300 - 120 * up, 'c', alpha=rng(t, at('itself') - 0.05, at('itself') + 0.25) * (1 - swap))
    put(c, tl('can become', INTER_I, 54, (200, 204, 210)), W / 2, 1250, 'c', alpha=rng(t, at('can become') - 0.05, at('can become') + 0.25) * swap)
    put(c, tl('A WEAPON', ANTON, 180, RED, 0.01), W / 2, 1390, 'c', alpha=swap, scale=1.1 - 0.1 * swap, glow=0.35)
    return c


def s14(n, t):  # isn't just who's hacking the systems -> it's who's shaping the story
    c = bg_dark()
    ts = T['its'] - 0.2
    if t < ts:
        c = full_bleed('login', n, zoom=1.12, sat=0.4, gain=0.55)
        c *= 0.6
        put(c, tl('THE BIGGEST QUESTION', INTER_B, 58, MUTED, 0.1), W / 2, 600, 'c', wipe=eout(rng(t, at('the biggest') - 0.05, at('question', after=60) + 0.3)))
        put(c, tl("ISN'T JUST", INTER_B, 64, WHITE), W / 2, 720, 'c', alpha=rng(t, at("isn't") - 0.05, at("isn't") + 0.2))
        put(c, tl("WHO'S HACKING", ANTON, 160, WHITE, 0.01), W / 2, 890, 'c', wipe=eout(rng(t, at("who's hacking") - 0.05, T['hacking'] + 0.3)))
        put(c, tl('THE SYSTEMS', ANTON, 160, WHITE, 0.01), W / 2, 1060, 'c', wipe=eout(rng(t, at('the systems', after=60) - 0.05, at('the systems', after=60) + 0.35)))
        strike(c, 150, 930, 900, rng(t, at('the systems', after=60) + 0.3, at('the systems', after=60) + 0.7))
        strike(c, 180, 900, 1070, rng(t, at('the systems', after=60) + 0.45, at('the systems', after=60) + 0.85))
        return c
    c = full_bleed('reader', n, zoom=1.15 + 0.12 * rng(t, ts, DUR), fx=0.5, fy=0.42, sat=0.45, gain=0.6)
    c *= 0.65
    put(c, tl("IT'S WHO'S", INTER_B, 66, WHITE, 0.08), W / 2, 760, 'c', wipe=eout(rng(t, T['its'] - 0.05, T['its'] + 0.4)))
    put(c, tl('SHAPING', ANTON, 220, RED, 0.02), W / 2, 930, 'c', wipe=eout(rng(t, T['shaping'] - 0.08, T['shaping'] + 0.35)), glow=0.3)
    put(c, tl('THE STORY', ANTON, 220, WHITE, 0.02), W / 2, 1150, 'c', wipe=eout(rng(t, at('the story', after=64) - 0.05, at('the story', after=64) + 0.35)))
    put(c, tl('AFTER THE ATTACK', INTER_B, 60, (210, 214, 220), 0.12), W / 2, 1320, 'c', alpha=rng(t, at('after the') - 0.05, at('after the') + 0.3))
    return c


def s15(n, t):  # end card
    c = bg_dark()
    v = eout(rng(t, C[15], C[15] + 0.6))
    put(c, tl('THIS WEEK,', INTER_B, 60, MUTED, 0.12), W / 2, 820, 'c', alpha=v)
    put(c, tl('THE DIGITAL WAR', ANTON, 150, WHITE, 0.02), W / 2, 960, 'c', alpha=v, scale=1.06 - 0.06 * v, glow=0.25)
    put(c, tl('GOT REAL', ANTON, 150, RED, 0.02), W / 2, 1120, 'c', alpha=rng(t, C[15] + 0.3, C[15] + 0.8), glow=0.3)
    return c


SCENES = [s0, s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11, s12, s13, s14, s15]
# transition into scene i: (type, length)
TRANS = {1: ('whip', 0.3), 2: ('cut', 0), 3: ('cut', 0), 4: ('push', 0.4), 5: ('whip', 0.3), 6: ('slide', 0.4),
         7: ('whip', 0.3), 8: ('cut', 0), 9: ('push', 0.45), 10: ('cut', 0), 11: ('cut', 0), 12: ('slide', 0.35),
         13: ('whip', 0.3), 14: ('push', 0.4), 15: ('cut', 0)}


def scene_index(t):
    for i in range(len(CUTS) - 1):
        if CUTS[i] <= t < CUTS[i + 1]:
            return i
    return len(CUTS) - 2


def frame(n):
    global VIG
    t = n / FPS
    i = scene_index(t)
    img = SCENES[i](n, t)
    for j, (typ, L) in TRANS.items():
        c0 = CUTS[j]
        if L and c0 - L / 2 <= t < c0 + L / 2:
            u = (t - (c0 - L / 2)) / L
            a, b = SCENES[j - 1](n, t), SCENES[j](n, t)
            e = eio(u)
            if typ == 'whip':                      # horizontal whip with heavy motion blur
                off = int(e * W)
                comb = np.concatenate([a[:, off:], b[:, :off]], 1) if off > 0 else a
                kx = int(8 + 150 * math.sin(math.pi * u))
                img = cv2.blur(comb, (kx, 1))
            elif typ == 'slide':                   # new scene slides up over the old one
                off = int((1 - e) * H)
                img = a * (1 - 0.5 * e)
                img[off:] = b[:H - off] if off < H else img[off:]
            else:                                  # push-through: old zooms in and fades, new settles from big
                s_a = 1 + 0.35 * e
                s_b = 1.25 - 0.25 * e
                Ma = cv2.getRotationMatrix2D((W / 2, H / 2), 0, s_a)
                Mb = cv2.getRotationMatrix2D((W / 2, H / 2), 0, s_b)
                aa = cv2.GaussianBlur(cv2.warpAffine(a, Ma, (W, H)), (0, 0), 1 + 12 * e)
                bb = cv2.GaussianBlur(cv2.warpAffine(b, Mb, (W, H)), (0, 0), 1 + 12 * (1 - e))
                img = aa * (1 - e) + bb * e
            break
    if VIG is None:
        VIG = vignette_mask()
    img = img * VIG
    hi = np.clip(img - 190, 0, 255)
    img = img + cv2.GaussianBlur(hi, (0, 0), 14) * 0.3
    img = img + np.random.default_rng(n).normal(0, 3.2, (H, W, 1)).astype(np.float32)
    return np.clip(img, 0, 255).astype(np.uint8)


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'prep':
        prep()
    elif mode == 'times':
        print({k: round(v, 2) for k, v in T.items()})
        print([round(x, 2) for x in CUTS])
    elif mode == 'stills':
        d = os.path.join(ROOT, 'out', 'stills')
        os.makedirs(d, exist_ok=True)
        for tt in [float(x) for x in sys.argv[2].split(',')]:
            cv2.imwrite(os.path.join(d, f't{tt:05.2f}.jpg'), frame(F(tt)), [cv2.IMWRITE_JPEG_QUALITY, 92])
    elif mode == 'render':
        d = os.path.join(ROOT, 'out', 'frames')
        os.makedirs(d, exist_ok=True)
        for k in range(int(sys.argv[2]), int(sys.argv[3])):
            cv2.imwrite(os.path.join(d, f'f{k:04d}.png'), frame(k))
            if k % 30 == 0:
                print('frame', k, flush=True)

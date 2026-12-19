"""Cicada 3301 — 30 s 16:9 film rebuilt to match the reference: layered composite scenes (storm sky, rising screen,
cut-out figures sliding in, Earth rising through smoke and embers), captions between layers that fade grey -> white with
a halo, lightning flashes, slide-panel / flash / blur transitions, one steel-blue grade.

    python3 compose2.py prep               # decode every layer's frames + subject masks into ../out/cache2
    python3 compose2.py stills t,t,...     # ../out/stills2
    python3 compose2.py render f0 f1       # ../out/frames2
"""
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
VID = os.path.join(ROOT, 'assets', 'video')
CACHE = os.path.join(ROOT, 'out', 'cache2')
FPS, DUR = 30, 30.0
N = int(FPS * DUR)
W, H = 1920, 1080
FONT = '/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf'
FONT_M = '/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf'
FONT_B = '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
FONT_R = '/usr/share/fonts/opentype/inter/InterDisplay-Regular.otf'

# ------------------------------------------------------------------ narration timing
WORDS = json.load(open(os.path.join(ROOT, 'audio2', 'words.json')))
LINES = json.load(open(os.path.join(ROOT, 'audio2', 'lines.json')))
CHUNKS = [
    ("On January 4th, 2012,", "an image appeared on 4chan."),
    ("Hidden inside it", "was a message."),
    ("And whoever posted it", "wasn't looking for ordinary people."),
    ("Here's how", "one post became"),
    ("the internet's", "strangest mystery."),
    ("The image asked for", "highly intelligent individuals."),
    ("Its hidden code", "led to another clue."),
    ("Then a phone number.", ""),
    ("Then posters,", "in cities around the world."),
    ("Every answer", "opened a new puzzle."),
    ("To this day,", "nobody knows who built it."),
    ("Or... why?", ""),
]
_wi = 0
CH = []
for big, small in CHUNKS:
    ws = []
    for line, txt in ((0, big), (1, small)):
        for word in txt.split():
            tok = WORDS[_wi]
            ws.append({'t': word, 'line': line, 's': tok['s'], 'e': tok['e']})
            _wi += 1
    CH.append({'w': ws})
assert _wi == len(WORDS), (_wi, len(WORDS))
for i, c in enumerate(CH):
    c['on'] = c['w'][0]['s'] - 0.12
    c['end'] = c['w'][-1]['e']
    c['off'] = (CH[i + 1]['w'][0]['s'] - 0.16) if i + 1 < len(CH) else 99


def cs(i):
    return CH[i]['w'][0]['s']


IT_END = CH[10]['end']                     # "...who built it."
WHY = cs(11)                               # "Or why."
TITLE = CH[11]['end'] + 0.05


# ------------------------------------------------------------------ helpers
def clamp(x, a=0.0, b=1.0):
    return min(b, max(a, x))


def rng(t, a, b):
    return clamp((t - a) / (b - a)) if b != a else float(t >= a)


def eio(u):
    return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


def eout(u, p=3):
    return 1 - (1 - u) ** p


def ss(a, b, x):
    u = clamp((x - a) / (b - a))
    return u * u * (3 - 2 * u)


_fonts = {}


def font(path, size):
    k = (path, int(size))
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(path, int(size))
    return _fonts[k]


# ------------------------------------------------------------------ grading (one steel-blue look)
def grade(img, sat=0.7, gain=1.0, gam=1.1, keep_red=0.0):
    x = img.astype(np.float32) / 255
    lum = (x[..., 0] * 0.114 + x[..., 1] * 0.587 + x[..., 2] * 0.299)[..., None]
    red = np.clip((x[..., 2:3] - np.maximum(x[..., 1:2], x[..., 0:1])) * 3, 0, 1) * keep_red
    s = sat + (1 - sat) * red
    x = lum + (x - lum) * s
    x = np.clip(x * gain, 0, 1) ** gam
    # steel blue: shadows to blue-teal, highlights neutral-cool
    sh = (1 - lum) ** 2
    x = x + sh * np.array([0.045, 0.018, -0.01], np.float32)        # BGR
    x = np.clip(x, 0, 1)
    x = x * x * (3 - 2 * x) * 0.3 + x * 0.7
    return np.clip(x * 255, 0, 255)


# ------------------------------------------------------------------ layer sources (decoded into the cache by prep)
class Src:
    """A clip (or image) used by one or more layers. Frames are cached for the output frames [n0, n1)."""
    def __init__(self, key, file, ss_, n0, n1, size=(1920, 1080), seg=None, speed=1.0, fit='cover', still=None):
        self.key, self.file, self.ss, self.n0, self.n1 = key, file, ss_, n0, n1
        self.size, self.seg, self.speed, self.fit, self.still = size, seg, speed, fit, still

    def path(self, n, kind='f'):
        return os.path.join(CACHE, f'{self.key}_{kind}{n:03d}.' + ('jpg' if kind == 'f' else 'png'))

    def frame(self, n):
        n = min(max(n, self.n0), self.n1 - 1)
        if self.still is not None:
            n = self.n0
        return cv2.imread(self.path(n))

    def mask(self, n):
        n = min(max(n, self.n0), self.n1 - 1)
        if self.still is not None:
            n = self.n0
        p = self.path(n, 'm')
        if not os.path.exists(p):
            p = self.path(n - 1, 'm')
        m = cv2.imread(p, 0)
        return cv2.resize(m, self.size).astype(np.float32) / 255 if m is not None else None


def recreation_card(w=1200, h=760):
    im = Image.new('RGB', (w, h), (0, 0, 0))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf', 40)
    txt = ['Hello.', '', 'We are looking for highly intelligent', 'individuals. To find them, we have devised', 'a test.', '',
           'There is a message hidden in this image.', '', 'Find it, and it will lead you on the road to',
           'finding us. We look forward to meeting the few', 'that will make it all the way through.', '', 'Good luck.', '', '3301']
    y = 44
    for l in txt:
        d.text((64, y), l, font=f, fill=(236, 236, 236))
        y += 42 if l else 18
    fs = ImageFont.truetype(FONT_M, 24)
    d.rectangle([w - 250, h - 54, w - 22, h - 20], fill=(150, 30, 26))
    d.text((w - 236, h - 50), 'RECREATION', font=fs, fill=(255, 255, 255))
    return cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)


def F(t):
    return int(round(t * FPS))


# scene boundaries (s)
B = [0.0, cs(1) - 0.1, cs(2) - 0.12, cs(3) - 0.16, cs(5) - 0.14, cs(6) - 0.14, cs(8) - 0.14, cs(9) - 0.14,
     cs(10) - 0.16, WHY - 0.12, DUR]
PAD = 0.5
NB = lambda i: (max(0, F(B[i] - PAD)), min(N, F(B[i + 1] + PAD) + 1))   # noqa: E731

SRC = {}


def add(key, *a, **k):
    SRC[key] = Src(key, *a, **k)


add('sky1', 'st_29354.mp4', 1.0, *(NB(0)[0], NB(1)[1]))
add('hood_a', '46632.mp4', 1.0, *NB(1), seg='person')
add('crowd', '4401.mp4', 4.0, *NB(2))
add('hood_b', '46627.mp4', 1.0, *(NB(2)[0], NB(3)[1]), seg='person')
add('earth', '29351.mp4', 2.0, *NB(3))
add('smoke', 'ov_45298.mp4', 0.0, 0, 150)
add('embers', 'ov_3465.mp4', 0.0, 0, 150)
add('dust', 'ov_47285.mp4', 0.0, 0, 150)
add('bolt', 'st_25004.mp4', 0.0, 0, 150)
add('face', '45813.mp4', 1.5, *NB(4))
add('code', '34838.mp4', 5.0, *NB(5))
add('phone', '234.mp4', 2.0, *NB(5), seg='object')
add('map', '21623.mp4', 0.4, *NB(6))
add('puzzle', '42187.mp4', 0.3, *NB(7))
add('sky2', 'st_29354.mp4', 9.0, *NB(8))
add('hood_c', '46627.mp4', 3.0, *NB(8), seg='person')
add('cicada', None, 0.0, *NB(9), seg=None, still='c134221283.jpg')


def prep():
    from rembg import new_session, remove
    os.makedirs(CACHE, exist_ok=True)
    sess = {}
    for s in SRC.values():
        n = s.n1 - s.n0
        if s.still:
            im = cv2.imread(os.path.join(ROOT, 'assets', 'photo', s.still))
            ih, iw = im.shape[:2]
            sc = max(1920 / iw, 1080 / ih)
            im = cv2.resize(im, (int(iw * sc + 0.5), int(ih * sc + 0.5)), interpolation=cv2.INTER_CUBIC)
            y, x = (im.shape[0] - 1080) // 2, (im.shape[1] - 1920) // 2
            cv2.imwrite(s.path(s.n0), im[y:y + 1080, x:x + 1920], [cv2.IMWRITE_JPEG_QUALITY, 95])
            print('still', s.key, flush=True)
            continue
        cmd = ['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-ss', f'{s.ss:.3f}', '-i', os.path.join(VID, s.file),
               '-frames:v', str(n), '-vf', 'fps=30,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080',
               '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-']
        if os.path.exists(s.path(s.n0)) and os.path.exists(s.path(s.n1 - 1)):
            print('skip', s.key, flush=True)
            continue
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
        last = None
        for k in range(n):
            buf = proc.stdout.read(1920 * 1080 * 3)
            if len(buf) == 1920 * 1080 * 3:
                last = np.frombuffer(buf, np.uint8).reshape(1080, 1920, 3)
            f = last
            cv2.imwrite(s.path(s.n0 + k), f, [cv2.IMWRITE_JPEG_QUALITY, 94])
            if s.seg and k % 2 == 0:
                if s.seg not in sess:
                    sess[s.seg] = new_session('u2net_human_seg' if s.seg == 'person' else 'u2net')
                small = cv2.resize(f, (768, 432), interpolation=cv2.INTER_AREA)
                m = remove(Image.fromarray(cv2.cvtColor(small, cv2.COLOR_BGR2RGB)), session=sess[s.seg], only_mask=True)
                cv2.imwrite(s.path(s.n0 + k, 'm'), np.asarray(m))
        proc.wait()
        print('src', s.key, s.n0, s.n1, flush=True)
    cv2.imwrite(os.path.join(CACHE, 'card.png'), recreation_card())


# ------------------------------------------------------------------ compositing primitives
def place(canvas, img, alpha, cx, cy, scale, opacity=1.0, mblur=0.0, blur=0.0, blend='normal'):
    """Composite img (BGR float, alpha HxW float or None) centred at (cx, cy) with scale onto canvas (in place)."""
    if opacity <= 0.003:
        return canvas
    h, w = img.shape[:2]
    M = np.float32([[scale, 0, cx - w * scale / 2], [0, scale, cy - h * scale / 2]])
    im = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    if alpha is None:
        alpha = np.ones((h, w), np.float32)
    a = cv2.warpAffine(alpha, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    if blur > 0.3:
        im = cv2.GaussianBlur(im, (0, 0), blur)
        a = cv2.GaussianBlur(a, (0, 0), blur)
    if abs(mblur) >= 2:
        k = int(abs(mblur))
        im = cv2.blur(im, (k, 1))
        a = cv2.blur(a, (k, 1))
    a = (a * opacity)[..., None]
    if blend == 'screen':
        canvas[:] = 255 - (255 - canvas) * (255 - im * a) / 255
    elif blend == 'lighten':
        canvas[:] = canvas * (1 - a) + np.maximum(canvas, im) * a
    else:
        canvas[:] = canvas * (1 - a) + im * a
    return canvas


def full(canvas, img, opacity=1.0, blend='screen'):
    a = opacity
    if blend == 'screen':
        canvas[:] = 255 - (255 - canvas) * (255 - img * a) / 255
    else:
        canvas[:] = canvas * (1 - a) + img * a


def ov(key, n, gain=1.0):
    s = SRC[key]
    k = s.n0 + (n % (s.n1 - s.n0 - 1))
    return cv2.imread(s.path(k)).astype(np.float32) * gain


def bg(key, n, z0=1.06, z1=1.14, t=0.0, ta=0.0, tb=1.0, fx=0.5, fy=0.5, **g):
    """Background clip with a slow push-in (cover), graded."""
    s = SRC[key]
    fr = s.frame(n)
    u = eio(rng(t, ta, tb))
    z = z0 + (z1 - z0) * u
    cw, chh = W / z, H / z
    x0 = clamp(fx * W - cw / 2, 0, W - cw)
    y0 = clamp(fy * H - chh / 2, 0, H - chh)
    M = np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]])
    fr = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return grade(fr, **g)


def cutout(key, n, **g):
    s = SRC[key]
    return grade(s.frame(n), **g), s.mask(n)


_beam = None
_fence = None


def light_beam(canvas, strength, ang=-28):
    global _beam
    if _beam is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        a = math.radians(ang)
        d = (xx - W * 0.62) * math.cos(a) + (yy - H * 0.3) * math.sin(a)
        _beam = np.exp(-(d / (W * 0.09)) ** 2) * (1 - yy / H * 0.6)
        _beam = _beam[..., None] * np.array([232, 226, 214], np.float32)
    full(canvas, _beam, strength)


def fence_shadow(canvas, strength, t):
    global _fence
    if _fence is None:
        im = np.ones((H * 2, W * 2), np.float32)
        step = 150
        for k in range(-W * 2, W * 4, step):
            cv2.line(im, (k, 0), (k + H * 2, H * 2), 0.0, 10, cv2.LINE_AA)
            cv2.line(im, (k, 0), (k - H * 2, H * 2), 0.0, 10, cv2.LINE_AA)
        _fence = cv2.GaussianBlur(im, (0, 0), 9)
    o = int(t * 25) % 150
    f = _fence[o:o + H, o:o + W]
    canvas *= (1 - (1 - f) * strength)[..., None]


def flash_env(t, at, dur=0.35, peak=1.0):
    if t < at - 0.02:
        return 0.0
    u = (t - at) / dur
    return peak * math.exp(-u * 3.2) * (1 + 0.35 * math.sin(u * 40)) if u < 1.8 else 0.0


# ------------------------------------------------------------------ captions (reference style)
def caption(t, cx=0.5, cy=0.46, scale=1.0, maxw=0.74):
    """Returns (rgba layer, glow layer) as float arrays or None."""
    act = [c for c in CH if c['on'] - 0.02 <= t < c['off'] + 0.2]
    if not act or t >= TITLE - 0.05:
        return None
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for c in act:
        out = 1 - rng(t, c['off'], c['off'] + 0.18)
        big = [w for w in c['w'] if w['line'] == 0]
        small = [w for w in c['w'] if w['line'] == 1]
        bs = 150 * scale
        fb = font(FONT, bs)
        bw = fb.getlength(' '.join(w['t'] for w in big))
        while bw > W * maxw and bs > 60:
            bs -= 4
            fb = font(FONT, bs)
            bw = fb.getlength(' '.join(w['t'] for w in big))
        fsz = max(34, bs * 0.34)
        fsm = font(FONT_M, fsz)
        sw = fsm.getlength(' '.join(w['t'] for w in small))
        # the small line reveals alongside the big one (staggered), finishing as its last word is spoken
        t_a = big[0]['s'] - 0.05
        t_b = small[-1]['s'] if small else t_a
        y_big = H * cy - bs * 0.62
        y_small = H * cy + bs * 0.38
        X = W * cx
        for line, ws_, f, tot, y in ((0, big, fb, bw, y_big), (1, small, fsm, sw, y_small)):
            x = X - tot / 2
            for k, w in enumerate(ws_):
                if line == 0:
                    ts = w['s'] - 0.07
                else:
                    ts = min(w['s'] - 0.05, t_a + (t_b - t_a) * (k + 0.5) / max(1, len(ws_)))
                u = clamp((t - ts) / 0.32)
                ww = f.getlength(w['t'] + ' ')
                if u > 0:
                    grey = 150 + int(105 * eout(u))
                    a = int(255 * min(1, u * 2.2) * out)
                    tmp = Image.new('RGBA', (int(ww + 60), int(f.size * 1.7)), (0, 0, 0, 0))
                    ImageDraw.Draw(tmp).text((30, f.size * 0.25), w['t'], font=f, fill=(grey, grey, grey, a))
                    if u < 0.6:
                        tmp = tmp.filter(ImageFilter.GaussianBlur((0.6 - u) * 12))
                    lay.alpha_composite(tmp, (int(x - 30), int(y - f.size * 0.25)))
                x += ww
    if lay.getbbox() is None:
        return None
    la = np.asarray(lay).astype(np.float32)
    glow = cv2.GaussianBlur(la[..., 3], (0, 0), 22) / 255
    glow2 = cv2.GaussianBlur(la[..., 3], (0, 0), 6) / 255
    return la, glow * 0.75 + glow2 * 0.35


CAP_ON = [True]


def put_caption(canvas, cap):
    if cap is None or not CAP_ON[0]:
        return
    la, g = cap
    canvas[:] = 255 - (255 - canvas) * (255 - g[..., None] * np.array([235, 240, 246], np.float32)) / 255
    a = la[..., 3:] / 255
    canvas[:] = canvas * (1 - a) + la[..., 2::-1] * a


def title(canvas, t):
    if t < TITLE - 0.05:
        return
    u = ss(TITLE - 0.05, TITLE + 0.5, t)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    f1, f2, f3 = font(FONT_R, 54), font(FONT_B, 240), font(FONT_M, 34)
    a = int(255 * u)
    s1 = 'C I C A D A'
    d.text(((W - f1.getlength(s1)) / 2, H * 0.29), s1, font=f1, fill=(226, 232, 238, a))
    d.text(((W - f2.getlength('3301')) / 2, H * 0.335), '3301', font=f2, fill=(255, 255, 255, a))
    v = ss(TITLE + 0.5, TITLE + 1.0, t)
    s3 = 'ITS CREATORS HAVE NEVER BEEN IDENTIFIED'
    d.text(((W - f3.getlength(s3)) / 2, H * 0.66), s3, font=f3, fill=(205, 212, 218, int(230 * v)))
    la = np.asarray(lay).astype(np.float32)
    if u < 1:
        la = cv2.GaussianBlur(la, (0, 0), (1 - u) * 10 + 0.01)
    g = cv2.GaussianBlur(la[..., 3], (0, 0), 26) / 255
    put_caption(canvas, (la, g * 0.8))


# ------------------------------------------------------------------ scenes
CARD = None


def card_img():
    global CARD
    if CARD is None:
        c = cv2.imread(os.path.join(CACHE, 'card.png')).astype(np.float32)
        h, w = c.shape[:2]
        pad = 26
        fr = np.zeros((h + pad * 2, w + pad * 2, 3), np.float32) + np.array([26, 24, 22], np.float32)   # bezel
        fr[pad:pad + h, pad:pad + w] = c
        CARD = fr
    return CARD


def card_alpha():
    c = card_img()
    a = np.ones(c.shape[:2], np.float32)
    return a


def sc0(n, t):   # hook: storm sky, screen rises from below, lightning
    img = bg('sky1', n, 1.10, 1.2, t, 0, B[2], fy=0.4, sat=0.55, gain=0.85, gam=1.15)
    cap = caption(t, cy=0.36)
    put_caption(img, cap)
    # the screen rises into frame (in front of the text, like the refinery)
    u = eout(rng(t, 0.9, 2.9), 3)
    y = H + 420 - u * 640
    c = card_img()
    glow = cv2.GaussianBlur(np.full((40, 40, 3), 200, np.float32), (0, 0), 1)
    place(img, c, card_alpha(), W * 0.5, y, 0.62)
    # rim light on the screen
    return img


def sc1(n, t):   # hidden message: push into the screen, hooded figure slides in from the left (foreground)
    img = bg('sky1', n, 1.20, 1.3, t, B[1], B[2], fy=0.4, sat=0.55, gain=0.8, gam=1.15)
    u = eio(rng(t, B[1] - 0.2, B[2]))
    cy = H + 420 - 640
    put_caption(img, caption(t, cx=0.56, cy=0.34))
    place(img, card_img(), card_alpha(), W * 0.5, cy - u * 120, 0.62 + u * 0.14)
    # hidden bits glint on the card
    rs = np.random.default_rng(3)
    for k in range(40):
        px, py = rs.uniform(0.25, 0.75) * W, rs.uniform(0.5, 1.0) * H
        a = max(0, math.sin(t * 6 + k)) * ss(B[1], B[1] + 0.5, t)
        if a > 0.4:
            cv2.circle(img, (int(px), int(py - u * 120)), 3, (255, 235, 190), -1, cv2.LINE_AA)
    fr, m = cutout('hood_a', n, sat=0.2, gain=0.22, gam=1.5)
    v = eout(rng(t, B[1] - 0.1, B[1] + 1.1), 3)
    x = -W * 0.3 + v * W * 0.48
    vel = (eout(rng(t + 1 / 30, B[1] - 0.1, B[1] + 0.9), 3) - v) * W * 0.5
    place(img, fr, m, x, H * 0.66, 1.25, mblur=vel * 1.2)
    return img


def sc2(n, t):   # whoever posted it: crowd from above, hooded figure on the left, light beam
    img = bg('crowd', n, 1.04, 1.12, t, B[2], B[3], sat=0.45, gain=0.55, gam=1.2)
    light_beam(img, 0.22)
    put_caption(img, caption(t, cx=0.64, cy=0.42, maxw=0.56))
    fr, m = cutout('hood_b', n, sat=0.6, gain=0.9, gam=1.1)
    v = eout(rng(t, B[2] - 0.2, B[2] + 0.8), 3)
    place(img, fr, m, W * 0.2 + (1 - v) * -120, H * 0.56, 1.05, opacity=1)
    return img


def sc3(n, t):   # Earth rises through smoke and embers, blurred figures on both sides
    img = np.zeros((H, W, 3), np.float32) + np.array([14, 11, 9], np.float32)
    fa, ma = cutout('hood_b', n, sat=0.5, gain=0.7)
    place(img, fa, ma, W * 0.12, H * 0.55, 1.5, opacity=0.85, blur=14)
    fb, mb = cutout('hood_b', n + 7, sat=0.5, gain=0.6)
    place(img, cv2.flip(fb, 1), cv2.flip(mb, 1) if mb is not None else None, W * 0.88, H * 0.55, 1.5, opacity=0.8, blur=14)
    sm = ov('smoke', n, 0.55)
    sm[int(H * 0.55):] *= np.linspace(1, 0, H - int(H * 0.55))[:, None, None]
    full(img, sm, 1.0)
    put_caption(img, caption(t, cy=0.36))
    e = SRC['earth'].frame(n).astype(np.float32)
    u = eout(rng(t, B[3] - 0.1, B[3] + 1.6), 3)
    place(img, grade(e, sat=0.95, gain=1.05, gam=1.0), None, W * 0.5, H * 1.08 - u * H * 0.18, 0.62, blend='lighten')
    full(img, ov('embers', n, 0.9), 0.75)
    return img


def sc4(n, t):   # the image asked for: lit face on the left, the screen on the right
    img = bg('face', n, 1.15, 1.25, t, B[4], B[5], fx=0.32, sat=0.55, gain=0.85, gam=1.15)
    put_caption(img, caption(t, cx=0.5, cy=0.3, maxw=0.66))
    u = eout(rng(t, B[4], B[4] + 0.8), 3)
    place(img, card_img(), card_alpha(), W * 0.7, H * 0.78 + (1 - u) * 200, 0.42, opacity=u)
    full(img, ov('dust', n, 0.8), 0.5)
    return img


def sc5(n, t):   # hidden code -> phone slides in from the right
    img = bg('code', n, 1.15, 1.28, t, B[5], B[6], sat=0.35, gain=0.6, gam=1.25)
    put_caption(img, caption(t, cx=0.42, cy=0.42))
    ts = cs(7) - 0.12
    if t > ts - 0.05:                            # the phone slides in as a panel from the right
        ph = bg('phone', n, 1.08, 1.16, t, ts, B[6], fx=0.55, fy=0.45, sat=0.4, gain=0.62, gam=1.25)
        cap2 = caption(t, cx=0.5, cy=0.42)
        put_caption(ph, cap2)
        e = eio(rng(t, ts, ts + 0.5))
        off = int((1 - e) * W)
        if off < W:
            if e < 1:
                img[:] = cv2.blur(img, (int(5 + 40 * math.sin(math.pi * e)), 1))
            img[:, off:] = ph[:, :W - off]
            x0 = max(0, off - 70)
            img[:, x0:off] *= np.linspace(0.2, 1, 70)[70 - (off - x0):][None, :, None]
    return img


def sc6(n, t):   # posters around the world: map with pins
    img = bg('map', n, 1.08, 1.18, t, B[6], B[7], sat=0.4, gain=0.55, gam=1.3)
    put_caption(img, caption(t, cy=0.4))
    full(img, ov('dust', n, 0.6), 0.4)
    return img


def sc7(n, t):   # every answer opened a new puzzle: puzzle pieces under a chain-link shadow
    img = bg('puzzle', n, 1.05, 1.14, t, B[7], B[8], sat=0.45, gain=0.6, gam=1.25)
    fence_shadow(img, 0.55, t)
    put_caption(img, caption(t, cy=0.42))
    return img


def sc8(n, t):   # to this day: storm, the hooded figure, embers; fades to near black for the silence
    img = bg('sky2', n, 1.1, 1.2, t, B[8], B[9], fy=0.4, sat=0.5, gain=0.7, gam=1.2)
    fr, m = cutout('hood_c', n, sat=0.55, gain=0.85)
    put_caption(img, caption(t, cx=0.58, cy=0.4))
    v = eio(rng(t, B[8], B[9]))
    place(img, fr, m, W * 0.24, H * 0.58, 1.08 + v * 0.06)
    full(img, ov('embers', n, 0.9), 0.6)
    img *= 1 - 0.85 * ss(IT_END + 0.05, IT_END + 0.5, t)
    return img


def sc9(n, t):   # Or why. -> cicada + title
    s = SRC['cicada']
    fr = s.frame(n)
    u = rng(t, B[9], DUR)
    z = 1.06 + 0.12 * u
    M = np.float32([[z, 0, -(W * 0.58) * (z - 1)], [0, z, -(H * 0.5) * (z - 1)]])
    fr = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    img = grade(fr, sat=0.6, gain=0.62, gam=1.35, keep_red=1.0)
    sm = ov('smoke', n, 0.45)
    full(img, sm, 0.8)
    put_caption(img, caption(t, cy=0.46))
    title(img, t)
    full(img, ov('embers', n, 0.9), 0.55)
    return img


CAPLAY = [lambda t: caption(t), lambda t: caption(t, cx=0.56, cy=0.34), lambda t: caption(t, cx=0.64, cy=0.42, maxw=0.56), lambda t: caption(t, cy=0.36), lambda t: caption(t, cx=0.5, cy=0.3, maxw=0.66), lambda t: caption(t, cx=0.42, cy=0.42), lambda t: caption(t, cy=0.4), lambda t: caption(t, cy=0.42), lambda t: caption(t, cx=0.58, cy=0.4), lambda t: caption(t, cy=0.46)]
SCENES = [sc0, sc1, sc2, sc3, sc4, sc5, sc6, sc7, sc8, sc9]
# transition at the start of scene i: (type, length)
TRANS = {1: ('cont', 0), 2: ('flash', 0.3), 3: ('blur', 0.4), 4: ('slide', 0.45), 5: ('blur', 0.4), 6: ('slide', 0.45),
         7: ('flash', 0.3), 8: ('blur', 0.45), 9: ('cut', 0)}
FLASHES = [0.28, 1.95] + [B[2], B[7], WHY - 0.05]          # lightning: sky lights up


def scene_index(t):
    for i in range(len(B) - 1):
        if B[i] <= t < B[i + 1]:
            return i
    return len(B) - 2


def frame(n):
    t = n / FPS
    i = scene_index(t)
    img = SCENES[i](n, t)
    # transitions (into scene i, and out to i+1)
    for j, (typ, L) in TRANS.items():
        c = B[j]
        if L and c - L / 2 <= t < c + L / 2:
            u = (t - (c - L / 2)) / L
            CAP_ON[0] = False
            a = SCENES[j - 1](n, t)
            b = SCENES[j](n, t)
            CAP_ON[0] = True
            if typ == 'slide':                         # new scene slides in from the right as a panel with a shadow
                e = eio(u)
                off = int((1 - e) * W)
                img = a.copy()
                img[:, :] = cv2.blur(a, (int(5 + 40 * math.sin(math.pi * u)), 1))
                if off < W:
                    img[:, off:] = b[:, :W - off]
                    sh = np.linspace(0.25, 1, 60)
                    x0 = max(0, off - 60)
                    img[:, x0:off] *= sh[60 - (off - x0):][None, :, None]
            elif typ == 'flash':
                e = ss(0.35, 0.65, u)
                img = a * (1 - e) + b * e
            else:                                      # blur dissolve
                e = eio(u)
                sig = 1 + 18 * math.sin(math.pi * u)
                img = cv2.GaussianBlur(a, (0, 0), sig) * (1 - e) + cv2.GaussianBlur(b, (0, 0), sig) * e
            put_caption(img, CAPLAY[j if t >= c else j - 1](t))
            break
    # lightning flashes: the whole frame lights up blue-white, plus a bolt on the edge
    fl = sum(flash_env(t, a_, 0.4, 1.0 if a_ in (B[2], B[7], WHY - 0.05) else 0.7) for a_ in FLASHES)
    if fl > 0.01:
        img = img + fl * (img * 0.6 + np.array([80, 62, 50], np.float32))
        if t < B[3] or B[8] <= t < B[9]:
            bolt = SRC['bolt'].frame(F(3.2) + (n % 20)).astype(np.float32)
            full(img, bolt, min(1, fl * 1.4))
    # global: vignette, bloom on highlights, grain
    global VIG
    if VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        VIG = (1 - np.clip((d - 0.5) / 0.95, 0, 1) ** 1.5 * 0.6)[..., None]
    img = img * VIG
    hi = np.clip(img - 175, 0, 255)
    img = img + cv2.GaussianBlur(hi, (0, 0), 18) * 0.35
    img = img + np.random.default_rng(n).normal(0, 3.0, (H, W, 1)).astype(np.float32)
    return np.clip(img, 0, 255).astype(np.uint8)


VIG = None

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'prep':
        prep()
    elif mode == 'stills':
        d = os.path.join(ROOT, 'out', 'stills2')
        os.makedirs(d, exist_ok=True)
        for t in [float(x) for x in sys.argv[2].split(',')]:
            cv2.imwrite(os.path.join(d, f't{t:05.2f}.jpg'), frame(F(t)), [cv2.IMWRITE_JPEG_QUALITY, 92])
    elif mode == 'render':
        d = os.path.join(ROOT, 'out', 'frames2')
        os.makedirs(d, exist_ok=True)
        for n in range(int(sys.argv[2]), int(sys.argv[3])):
            cv2.imwrite(os.path.join(d, f'f{n:04d}.png'), frame(n))
            if n % 30 == 0:
                print('frame', n, flush=True)

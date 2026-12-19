"""THIS WEEK, THE DIGITAL WAR GOT REAL — 16:9 (1920x1080, 30 fps) in the reference's editorial style:
off-white page, red only; small italic words pop in as they are spoken, spaced wide; key words in a heavy soft serif
arrive pale pink and snap to red; rows of three image cards (real footage / photos) fade up from white above the text.

    python3 dw2.py prep | stills t,t,... | render f0 f1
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
CACHE = os.path.join(ROOT, 'out', 'cache2')
FPS, W, H = 30, 1920, 1080
DUR = 69.0
N = int(DUR * FPS)

SERIF = os.path.join(ROOT, 'assets', 'fonts', 'Fraunces-Black-Soft.ttf')
ITAL = '/usr/share/fonts/opentype/inter/InterDisplay-MediumItalic.otf'
SANS = '/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf'
MONO = '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf'

PALETTES = {
    # name: (background, body text, small text, accent)
    'whitered': ((6, 6, 7),  (250, 250, 250), (250, 250, 250), (240, 12, 24)),
    'amber':  ((8, 8, 10),   (242, 237, 228), (176, 172, 166), (255, 184, 0)),
    'cyan':   ((6, 8, 12),   (232, 236, 242), (160, 168, 180), (46, 230, 214)),
    'crimson': ((10, 8, 8),  (240, 232, 220), (170, 160, 150), (255, 59, 59)),
    'lime':   ((7, 8, 9),    (236, 234, 244), (168, 166, 182), (198, 255, 61)),
}
PAL = os.environ.get('PALETTE', 'whitered')
_bg, _tx, _sm, _ac = PALETTES[PAL]
BG = np.array(_bg, np.float32)[::-1]                       # BGR
TEXT = np.array(_tx, np.float32)                           # RGB
SMALLC = np.array(_sm, np.float32)
ACCENT = np.array(_ac, np.float32)
RED = TEXT
PINK = np.array(_bg, np.float32) + (TEXT - np.array(_bg, np.float32)) * 0.28
GREY = (110, 110, 116)
# important words, drawn in the accent colour (normalised keys)
HI = {'systems', 'dozens', 'cybercrime', 'bigger', 'microsoft', 'vulnerability', '80', 'breached', 'interesting', 'czech',
      'cyberattack', 'ministry', 'worried', 'geopolitical', 'damage', 'attribution', 'who', 'why', 'benefits', 'weapon',
      'hacking', 'shaping', 'war', 'reportedly', 'confirmed', 'part', 'real'}


def is_hi(w):
    return re.sub(r"[^a-z0-9]", '', w.lower()) in HI

# ------------------------------------------------------------------ narration timing
WORDS = json.load(open(os.path.join(ROOT, 'audio', 'words.json')))
TOK = [re.sub(r"[^a-z0-9']", '', w['w'].lower().replace('’', "'")) for w in WORDS]


def find(phrase, after=0.0):
    """Index of the first word of `phrase` at or after `after` s."""
    p = [re.sub(r"[^a-z0-9']", '', x.lower()) for x in phrase.split()]
    p = [x for x in p if x]
    for i in range(len(TOK) - len(p) + 1):
        if WORDS[i]['s'] >= after - 1e-3 and TOK[i:i + len(p)] == p:
            return i
    raise KeyError(phrase)


# ------------------------------------------------------------------ chunks
# Each chunk: dict(pre=..., big=[...swap list...], post=..., cards=group key or None, badge=bool)
# Words in pre/post are matched to the narration (in order); `big` entries are (display text, narration phrase).
CH = [
    dict(cards='hook', pre='this week, hackers targeted', big=[('government systems', 'government systems')]),
    dict(cards='hook', pre='exposed', big=[('security weaknesses', 'security weaknesses')]),
    dict(cards='hook', pre='and reportedly reached', big=[('dozens', 'dozens')], post='of public-sector servers.'),
    dict(pre="but here's the question."),
    dict(pre='are we witnessing', big=[('a wave of cybercrime', 'a wave of cybercrime'), ('or something much bigger?', 'or something much bigger')]),
    dict(cards='us', pre='in the united states,', big=[('security researchers', 'security researchers')], post='reported attacks'),
    dict(cards='us', pre='exploiting a newly disclosed', big=[('Microsoft vulnerability', 'microsoft vulnerability')], badge=True),
    dict(pre='more than', big=[('80', '80')], post='government servers were reportedly targeted,', huge=True),
    dict(cards='doj', pre='and the U.S.', big=[('Justice Department', 'justice department')], post='confirmed'),
    dict(cards='doj', pre='that one of its legacy systems had been', big=[('breached.', 'breached')]),
    dict(pre="but that's not where the story gets", big=[('interesting.', 'interesting')], smear=True),
    dict(cards='cz', pre='this week, Czech authorities also revealed', big=[('a major cyberattack', 'a major cyber attack')]),
    dict(cards='cz', pre='against their', big=[('Interior Ministry', 'interior ministry')]),
    dict(cards='world', pre='and across the world, governments are increasingly', big=[('worried', 'worried')]),
    dict(cards='world', pre='about cyber operations that may be connected to', big=[('geopolitical conflicts', 'geopolitical conflicts')]),
    dict(pre='now think about this.', smear=True),
    dict(pre='when a cyber attack happens,', big=[('the damage', 'the damage')], post='is only part of the story.'),
    dict(pre='the next battle is over', big=[('attribution', 'attribution')]),
    dict(big=[('who did it?', 'who did it'), ('why did they do it?', 'why did they do it'), ('who benefits', 'and who benefits')],
         post='from the public believing a particular version of events?'),
    dict(cards='info', pre='because in modern warfare,', big=[('information', 'information')]),
    dict(cards='info', pre='itself can become', big=[('a weapon.', 'a weapon')]),
    dict(pre="so maybe the biggest question isn't just", big=[("who's hacking the systems", "who's hacking the systems")], smear=True),
    dict(pre="it's", big=[("who's shaping the story", "who's shaping the story")], post='after the attack.'),
]

# resolve word timings in order (index-based: each display word takes the next matching narration word)
def _key(wd):
    return re.sub(r"[^a-z0-9']", '', wd.lower().replace('’', "'"))


def _match(key, j):
    tk = TOK[j]
    return tk == key or (key == 'cyberattack' and tk == 'cyber') or (key in ('us', 'u.s.', 'u') and tk in ('u', 'us', 's'))


_ptr = 0


def _take(text):
    global _ptr
    out = []
    for wd in text.split():
        parts = [_key(x) for x in wd.split('-') if _key(x)]
        if not parts:
            continue
        j = _ptr
        while j < len(TOK) and not _match(parts[0], j):
            j += 1
        if j >= len(TOK):
            raise KeyError((wd, _ptr))
        out.append((wd, WORDS[j]['s']))
        _ptr = j + len(parts)
    return out


for c in CH:
    c['pre_w'] = _take(c['pre']) if c.get('pre') else []
    c['big_w'] = []
    for disp, phr in c.get('big', []):
        ws = _take(phr)
        c['big_w'].append((disp, ws[0][1]))
    c['post_w'] = _take(c['post']) if c.get('post') else []
    starts = [x[1] for x in c['pre_w']] + [x[1] for x in c['big_w']] + [x[1] for x in c['post_w']]
    c['t0'] = min(starts) - 0.12
for i, c in enumerate(CH):
    c['t1'] = CH[i + 1]['t0'] if i + 1 < len(CH) else WORDS[-1]['e'] + 0.35
END_T0 = CH[-1]['t1']

# ------------------------------------------------------------------ card sets
CARDS = {
    'hook': [('v', '23159.mp4', 2.0), ('v', '23030.mp4', 3.0), ('v', '22787.mp4', 0.5)],
    'us': [('v', '23215.mp4', 1.0), ('v', '46634.mp4', 4.0), ('v', '23219.mp4', 2.0)],
    'doj': [('v', '22787.mp4', 2.0), ('p', 'doj.jpg', 0.5), ('v', '7866.mp4', 2.0)],
    'cz': [('v', '44880.mp4', 1.0), ('p', 'cz3.jpg', 0.45), ('v', '27380.mp4', 6.0)],
    'world': [('v', '29351.mp4', 9.0), ('v', '24357.mp4', 3.0), ('v', '23227.mp4', 2.0)],
    'info': [('v', '41192.mp4', 0.5), ('v', '32454.mp4', 1.0), ('v', '46291.mp4', 1.0)],
}
CREDIT = {'doj': 'Photo: APK / Wikimedia Commons, CC BY 4.0', 'cz': 'Photo: Gampe / Wikimedia Commons, CC BY-SA 4.0'}
SOURCE = {'us': 'Sources: TechCrunch, Washington Post (Dec 14, 2026)', 'doj': 'Sources: CNBC, Forbes (Dec 16, 2026)',
          'cz': 'Sources: BleepingComputer, TechRadar (Dec 2026)'}
GROUPS = {}
for c in CH:
    g = c.get('cards')
    if g:
        a, b = GROUPS.get(g, (99, 0))
        GROUPS[g] = (min(a, c['t0']), max(b, c['t1']))
CW, CHh = 460, 600                    # card size
CARD_X = [W * 0.2, W * 0.5, W * 0.8]
CARD_Y = 70


def F(t):
    return int(round(t * FPS))


def cpath(g, k, n):
    return os.path.join(CACHE, f'{g}{k}_{n:04d}.jpg')


def prep():
    os.makedirs(CACHE, exist_ok=True)
    for g, items in CARDS.items():
        t0, t1 = GROUPS[g]
        n0, n1 = max(0, F(t0) - 6), min(N, F(t1) + 6)
        for k, (kind, f, ss) in enumerate(items):
            if os.path.exists(cpath(g, k, n0)) and os.path.exists(cpath(g, k, n1 - 1)):
                continue
            if kind == 'p':
                im = cv2.imread(os.path.join(PHOTO, f))
                cv2.imwrite(cpath(g, k, n0), im, [cv2.IMWRITE_JPEG_QUALITY, 95])
                continue
            n = n1 - n0
            cmd = ['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-ss', f'{ss:.2f}', '-i', os.path.join(FOOT, f), '-frames:v', str(n),
                   '-vf', 'fps=30,scale=1280:720', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-']
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
            last = None
            for j in range(n):
                b = p.stdout.read(1280 * 720 * 3)
                if len(b) == 1280 * 720 * 3:
                    last = np.frombuffer(b, np.uint8).reshape(720, 1280, 3)
                cv2.imwrite(cpath(g, k, n0 + j), last, [cv2.IMWRITE_JPEG_QUALITY, 93])
            p.wait()
        print('cards', g, n0, n1, flush=True)


def card_img(g, k, n, t):
    kind, f, ss = CARDS[g][k]
    t0, t1 = GROUPS[g]
    if kind == 'p':
        im = cv2.imread(cpath(g, k, max(0, F(t0) - 6))).astype(np.float32)
        u = (t - t0) / max(0.1, t1 - t0)
        z = 1.0 + 0.08 * u
        fx = ss
    else:
        n0 = max(0, F(t0) - 6)
        p = cpath(g, k, n)
        if not os.path.exists(p):
            p = cpath(g, k, n0)
        im = cv2.imread(p).astype(np.float32)
        z, fx = 1.0, 0.5
    ih, iw = im.shape[:2]
    sc = max(CW / iw, CHh / ih) * z
    cw, ch = CW / sc, CHh / sc
    x0 = min(max(fx * iw - cw / 2, 0), iw - cw)
    y0 = (ih - ch) / 2
    M = np.float32([[sc, 0, -x0 * sc], [0, sc, -y0 * sc]])
    out = cv2.warpAffine(im, M, (CW, CHh), flags=cv2.INTER_AREA if sc < 1 else cv2.INTER_CUBIC)
    return out


# ------------------------------------------------------------------ typography
_f = {}


def font(p, s):
    k = (p, int(s))
    if k not in _f:
        _f[k] = ImageFont.truetype(p, int(s))
    return _f[k]


def word_w(s, f, track=0.0):
    return sum(f.getlength(ch) for ch in s) + track * f.size * max(0, len(s) - 1)


def draw_text(lay, s, f, x, y, rgb, a=255, track=0.0):
    d = ImageDraw.Draw(lay)
    if track == 0:
        d.text((x, y), s, font=f, fill=tuple(int(v) for v in rgb) + (int(a),))
        return
    for ch in s:
        d.text((x, y), ch, font=f, fill=tuple(int(v) for v in rgb) + (int(a),))
        x += f.getlength(ch) + track * f.size


SM = 60            # small italic size
BIG = 200          # serif size
TRK = -0.045       # serif tracking (em)


def small_line(lay, words, t, y, cx=W / 2, gap=70, size=SM):
    """Small italic words, spaced wide, each appears at its spoken time."""
    f = font(ITAL, size)
    ws = [word_w(w, f) for w, _ in words]
    tot = sum(ws) + gap * (len(ws) - 1)
    if tot > W * 0.9:
        gap = max(18, (W * 0.9 - sum(ws)) / max(1, len(ws) - 1))
        tot = sum(ws) + gap * (len(ws) - 1)
        if tot > W * 0.9:
            return small_line(lay, words, t, y, cx, gap, int(size * W * 0.9 / tot))
    x = cx - tot / 2
    for (w, ts), wv in zip(words, ws):
        u = min(1.0, max(0.0, (t - ts + 0.02) / 0.09))
        if u > 0:
            col = ACCENT if is_hi(w) else SMALLC
            draw_text(lay, w, f, x, y - f.size * 0.5 + (1 - u) * 6, col, 255 * u)
        x += wv + gap


def big_line(lay, disp, ts, t, y, size=BIG, maxw=W * 0.86):
    f = font(SERIF, size)
    w = word_w(disp, f, TRK)
    if w > maxw:
        size = int(size * maxw / w)
        f = font(SERIF, size)
        w = word_w(disp, f, TRK)
    u = min(1.0, max(0.0, (t - ts) / 0.3))
    if t < ts - 0.01:
        return None
    a = 255 * min(1, 0.55 + u * 2)
    x = W / 2 - w / 2
    for k, wd in enumerate(disp.split(' ')):
        target = ACCENT if is_hi(wd) else TEXT
        start = np.array(_bg, np.float32) + (target - np.array(_bg, np.float32)) * 0.28
        col = start + (target - start) * (u ** 1.3)
        piece = wd + (' ' if k < len(disp.split(' ')) - 1 else '')
        draw_text(lay, piece, f, x, y - size * 0.62, col, a, TRK)
        x += word_w(piece, f, TRK) + (TRK * f.size if k < len(disp.split(' ')) - 1 else 0)
    return w


def badge(canvas, x, y, t, ts, s='CVE'):
    """The reference's PDF-icon pop: a red file badge with a folded corner, scale-pop with overshoot."""
    u = (t - ts) / 0.28
    if u <= 0:
        return
    sc = 1.0 if u >= 1 else (1 - (1 - u) ** 3) * (1 + 0.25 * math.sin(math.pi * u))
    w, h = int(96 * sc), int(120 * sc)
    if w < 4:
        return
    tile = Image.new('RGBA', (96, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    d.rounded_rectangle([0, 0, 95, 119], 14, fill=tuple(int(v) for v in ACCENT) + (255,))
    d.polygon([(66, 0), (95, 0), (95, 30)], fill=tuple(int(v) for v in _bg) + (255,))
    d.polygon([(66, 0), (66, 30), (95, 30)], fill=tuple(int(v * 0.7) for v in ACCENT) + (255,))
    fz = font(SANS, 26)
    d.text(((96 - fz.getlength(s)) / 2, 66), s, font=fz, fill=tuple(int(v) for v in _bg) + (255,))
    tile = np.asarray(tile.resize((w, h), Image.LANCZOS)).astype(np.float32)
    x0, y0 = int(x - w / 2), int(y - h / 2)
    a = tile[..., 3:] / 255
    reg = canvas[y0:y0 + h, x0:x0 + w]
    canvas[y0:y0 + h, x0:x0 + w] = reg * (1 - a) + tile[..., 2::-1] * a


def chunk_at(t):
    for c in CH:
        if c['t0'] <= t < c['t1']:
            return c
    return None


# ------------------------------------------------------------------ frame
def frame(n):
    t = n / FPS
    canvas = np.zeros((H, W, 3), np.float32) + BG
    c = chunk_at(t)
    g = c.get('cards') if c else None
    # cards
    if g:
        gt0, gt1 = GROUPS[g]
        a = min(1.0, (t - gt0) / 0.3) * min(1.0, (gt1 - t) / 0.12)
        for k in range(3):
            stag = min(1.0, max(0.0, a * 1.2 - k * 0.06))
            img = card_img(g, k, n, t)
            x0, y0 = int(CARD_X[k] - CW / 2), CARD_Y
            canvas[y0:y0 + CHh, x0:x0 + CW] = canvas[y0:y0 + CHh, x0:x0 + CW] * (1 - stag) + img * stag
        if g in CREDIT:
            lay = Image.new('RGBA', (W, 40), (0, 0, 0, 0))
            draw_text(lay, CREDIT[g], font(MONO, 20), int(CARD_X[0] - CW / 2), 6, GREY, 230 * a)
            arr = np.asarray(lay).astype(np.float32)
            al = arr[..., 3:] / 255
            canvas[CARD_Y + CHh + 6:CARD_Y + CHh + 46] = canvas[CARD_Y + CHh + 6:CARD_Y + CHh + 46] * (1 - al) + arr[..., 2::-1] * al
    # text
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if c:
        cards = bool(g)
        has_big = bool(c['big_w'])
        if cards:
            y_pre, y_big, y_post = 752, 870, 1022
        elif c.get('huge'):
            y_pre, y_big, y_post = 300, 560, 820
        elif has_big:
            y_pre, y_big, y_post = 420, 555, 700
        else:
            y_pre, y_big, y_post = 540, 560, 690
        if c['pre_w']:
            small_line(lay, c['pre_w'], t, y_pre)
        if has_big:
            cur = [b for b in c['big_w'] if b[1] - 0.01 <= t]
            if cur:
                disp, ts = cur[-1]
                big_line(lay, disp, ts, t, y_big, size=430 if c.get('huge') else BIG)
                if c.get('badge'):
                    f = font(SERIF, BIG)
                    w = min(word_w(disp, f, TRK), W * 0.86)
                    badge_x = W / 2 + w / 2 + 80
            else:
                c_ = None
        if c['post_w']:
            small_line(lay, c['post_w'], t, y_post)
    arr = np.asarray(lay).astype(np.float32)
    a = arr[..., 3:] / 255
    canvas = canvas * (1 - a) + arr[..., 2::-1] * a
    if c and c.get('badge') and c['big_w'] and t >= c['big_w'][0][1]:
        f = font(SERIF, BIG)
        w = min(word_w(c['big_w'][0][0], f, TRK), W * 0.86)
        badge(canvas, min(W - 70, W / 2 + w / 2 + 70), 880, t, c['big_w'][0][1] + 0.45)
        sm = Image.new('RGBA', (W, 60), (0, 0, 0, 0))
        draw_text(sm, 'CVE-2026-142748  "NemesIIS"  ·  patched Dec 8', font(MONO, 24), 0, 10, ACCENT, 255 * min(1, max(0, (t - c['big_w'][0][1] - 0.6) / 0.2)))
        s_arr = np.asarray(sm).astype(np.float32)
        bb = np.where(s_arr[..., 3] > 0)
        if len(bb[1]):
            wv = bb[1].max() + 1
            x0 = int(W / 2 - wv / 2)
            sub = s_arr[:, :wv]
            al = sub[..., 3:] / 255
            canvas[990:1050, x0:x0 + wv] = canvas[990:1050, x0:x0 + wv] * (1 - al) + sub[..., 2::-1] * al
    if g in SOURCE and c:
        sl = Image.new('RGBA', (W, 40), (0, 0, 0, 0))
        draw_text(sl, SOURCE[g], font(MONO, 20), 0, 6, GREY, 220)
        s_arr = np.asarray(sl).astype(np.float32)
        bb = np.where(s_arr[..., 3] > 0)
        if len(bb[1]):
            wv = bb[1].max() + 1
            x0 = int(CARD_X[2] + CW / 2 - wv)
            sub = s_arr[:, :wv]
            al = sub[..., 3:] / 255
            canvas[CARD_Y + CHh + 6:CARD_Y + CHh + 46, x0:x0 + wv] = canvas[CARD_Y + CHh + 6:CARD_Y + CHh + 46, x0:x0 + wv] * (1 - al) + sub[..., 2::-1] * al
    # red smear transition (reference at 18 s): the incoming red text streaks in, heavily motion-blurred
    for c2 in CH:
        if c2.get('smear') and c2['t0'] - 0.02 <= t < c2['t0'] + 0.16:
            u = (t - c2['t0'] + 0.02) / 0.18
            sm = np.zeros((H, W), np.float32)
            y = 560 if not c2.get('cards') else 880
            x0 = int(-300 + u * (W * 0.5))
            cv2.rectangle(sm, (x0, y - 22), (x0 + 520, y + 22), 1.0, -1)
            sm = cv2.blur(sm, (int(160 + 200 * (1 - u)), 9))[..., None] * 0.9
            canvas = canvas * (1 - sm) + np.array(ACCENT[::-1], np.float32) * sm
    # end card
    if t >= END_T0:
        u = min(1.0, (t - END_T0) / 0.3)
        canvas = np.zeros((H, W, 3), np.float32) + BG
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        small_line(lay, [('this', END_T0 + 0.05), ('week,', END_T0 + 0.2)], t, 430)
        big_line(lay, 'the digital war', END_T0 + 0.45, t, 560)
        small_line(lay, [('got', END_T0 + 0.9), ('real.', END_T0 + 1.05)], t, 690)
        arr = np.asarray(lay).astype(np.float32)
        a = arr[..., 3:] / 255
        canvas = canvas * (1 - a) + arr[..., 2::-1] * a
    canvas += np.random.default_rng(n).normal(0, 1.2, (H, W, 1)).astype(np.float32)
    return np.clip(canvas, 0, 255).astype(np.uint8)


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'prep':
        prep()
    elif mode == 'chunks':
        for c in CH:
            print(round(c['t0'], 2), round(c['t1'], 2), c.get('cards'), '|', ' '.join(w for w, _ in c['pre_w']), '|', [b[0] for b in c['big_w']], '|', ' '.join(w for w, _ in c['post_w']))
    elif mode == 'stills':
        d = os.path.join(ROOT, 'out', 'stills3_' + PAL)
        os.makedirs(d, exist_ok=True)
        for tt in [float(x) for x in sys.argv[2].split(',')]:
            cv2.imwrite(os.path.join(d, f't{tt:05.2f}.jpg'), frame(F(tt)), [cv2.IMWRITE_JPEG_QUALITY, 92])
    elif mode == 'render':
        d = os.path.join(ROOT, 'out', 'frames3')
        os.makedirs(d, exist_ok=True)
        for k in range(int(sys.argv[2]), int(sys.argv[3])):
            cv2.imwrite(os.path.join(d, f'f{k:04d}.png'), frame(k))
            if k % 60 == 0:
                print('frame', k, flush=True)

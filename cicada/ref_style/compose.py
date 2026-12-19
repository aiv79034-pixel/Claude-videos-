"""Cicada 3301 — 30 s Reel in the reference's 3-panel style.

Top: blurred, greyed, darkened copy of the story frame. Middle: 16:9 story band (archival/stock footage, push-ins,
word-by-word glowing captions that tuck behind the subject). Bottom: editing-timeline panel with the
"POV: We 'Edit' your stories." headline; its layer bars are this video's real cuts and the playhead moves in sync.

    python3 compose.py prep        # cache every shot's frames + subject masks
    python3 compose.py render [f0 f1]   # frames -> out/frames/*.jpg
    python3 compose.py stills t,t,...   # check frames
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
CACHE = os.path.join(ROOT, 'out', 'cache')
FR = os.path.join(ROOT, 'out', 'frames')
FPS, DUR = 30, 30.0
N = int(FPS * DUR)
W, H = 1920, 1080
TOP = (0, 652)
MID = (652, 1260)                      # 1080 x 608 (16:9)
BOT = (1260, 1920)
MW, MH = 1920, 1080
K = MW / 1080                      # scale from the 1080-wide design
FONT = '/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf'
FONT_B = '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
FONT_R = '/usr/share/fonts/opentype/inter/InterDisplay-Regular.otf'
FONT_M = '/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf'

# ------------------------------------------------------------------ narration timing
WORDS = json.load(open(os.path.join(ROOT, 'audio', 'words.json')))
LINES = json.load(open(os.path.join(ROOT, 'audio', 'lines.json')))

CHUNKS = [  # (big line, small line) in narration order
    ("On January 4th, 2012,", "an image appeared on 4chan."),
    ("Hidden inside it", "was a message."),
    ("And whoever posted it", "wasn't looking for ordinary people."),
    ("Here's how", "one anonymous post became"),
    ("one of the strangest", "mysteries in internet history."),
    ("The image asked for", "highly intelligent individuals."),
    ("Its hidden code", "led to another clue."),
    ("Then a phone number.", ""),
    ("Then posters,", "in cities around the world."),
    ("Every answer", "opened a new puzzle."),
    ("To this day,", "nobody knows who built it."),
    ("Or why.", ""),
]
# attach a time to every displayed word (sequential with the narration tokens)
_wi = 0
CH = []
for big, small in CHUNKS:
    ws = []
    for line, txt in ((0, big), (1, small)):
        for word in txt.split():
            tok = WORDS[_wi]
            ws.append({'t': word, 'line': line, 's': tok['s'], 'e': tok['e']})
            _wi += 1
    CH.append(ws)
assert _wi == len(WORDS), (_wi, len(WORDS))
for i, ws in enumerate(CH):
    ws_on = ws[0]['s'] - 0.08
    ws_off = (CH[i + 1][0]['s'] - 0.12) if i + 1 < len(CH) else 99
    CH[i] = {'w': ws, 'on': ws_on, 'off': ws_off}


def ws(i):
    return CH[i]['w'][0]['s']


# ------------------------------------------------------------------ shots
# id, source file, source start (s), cut-in time; zoom (from, to); focus (x, y in 0..1); segment subject; grade; overlays
CUT = [0.0, LINES[1]['s'] - 0.13, LINES[2]['s'] - 0.1, LINES[3]['s'] - 0.17, ws(4) - 0.12, LINES[4]['s'] - 0.12,
       LINES[5]['s'] - 0.14, ws(7) - 0.12, ws(8) - 0.12, CH[8]['w'][3]['s'] - 0.06, LINES[6]['s'] - 0.17,
       LINES[7]['s'] - 0.16, LINES[8]['s'] - 0.17, DUR]
SHOTS = [
    dict(src='45813.mp4', ss=1.2, z=(1.18, 1.3), f=(0.3, 0.42), seg='person', grade='cool', ov=[('ov_47285.mp4', 0.35)], tr='blur'),
    dict(src='34838.mp4', ss=6.0, z=(1.12, 1.24), f=(0.45, 0.5), grade='green', ov=[], tr='blur'),
    dict(src='4401.mp4', ss=3.0, z=(1.02, 1.10), f=(0.55, 0.55), grade='dark', ov=[('ov_47285.mp4', 0.25)], tr='blur'),
    dict(src='49126.mp4', ss=2.0, z=(1.2, 1.3), f=(0.66, 0.45), grade='cool', ov=[('ov_3465.mp4', 0.55)], tr='whip'),
    dict(src='29351.mp4', ss=3.0, z=(1.10, 1.22), f=(0.6, 0.5), grade='space', ov=[('ov_3465.mp4', 0.35)], tr='blur'),
    dict(src='46038.mp4', ss=0.0, z=(1.15, 1.7), f=(0.66, 0.33), grade='cool', screen=True, ov=[('ov_47285.mp4', 0.3)], tr='blur'),
    dict(src='22760.mp4', ss=4.0, z=(1.15, 1.28), f=(0.5, 0.5), grade='green', ov=[], tr='blur'),
    dict(src='234.mp4', ss=2.2, z=(1.08, 1.18), f=(0.55, 0.45), grade='dark', ov=[], tr='flash'),
    dict(src='49878.mp4', ss=3.0, z=(1.0, 1.08), f=(0.5, 0.42), grade='night', ov=[('ov_47285.mp4', 0.2)], tr='whip'),
    dict(src='21623.mp4', ss=0.6, z=(1.06, 1.16), f=(0.45, 0.45), grade='dark', ov=[], tr='blur'),
    dict(src='42187.mp4', ss=0.2, z=(1.04, 1.12), f=(0.5, 0.5), grade='dark', ov=[('ov_47285.mp4', 0.25)], tr='blur'),
    dict(src='46627.mp4', ss=1.5, z=(1.22, 1.34), f=(0.32, 0.42), seg='person', grade='cool', ov=[('ov_3465.mp4', 0.5)], tr='flash'),
    dict(src='photo', ss=0.0, z=(1.06, 1.22), f=(0.58, 0.5), seg='object', grade='cicada', ov=[('ov_3465.mp4', 0.45), ('ov_45298.mp4', 0.35)], tr=None),
]
for i, s in enumerate(SHOTS):
    s['t0'], s['t1'] = CUT[i], CUT[i + 1]
TR = 0.4          # transition length (s), centred on the cut
PAD = TR / 2 + 0.05


def shot_at(t):
    for i, s in enumerate(SHOTS):
        if s['t0'] <= t < s['t1']:
            return i
    return len(SHOTS) - 1


# ------------------------------------------------------------------ prep: cache shot frames (16:9 cover at 1280x720) + masks
def src_frames(s, n0, n1):
    """Frames n0..n1 (output frame numbers) of shot s at 1280x720 (cover crop), as a list of BGR arrays."""
    if s['src'] == 'photo':
        im = cv2.imread(os.path.join(ROOT, 'assets', 'photo', 'c134221283.jpg'))
        im = cover(im, 1920, 1080)
        return [im.copy() for _ in range(n0, n1)]
    t_in = s['ss'] + (n0 / FPS - s['t0'])
    t_in = max(0.0, t_in)
    cmd = ['ffmpeg', '-v', 'error', '-ss', f'{t_in:.3f}', '-i', os.path.join(VID, s['src']), '-frames:v', str(n1 - n0),
           '-vf', f'fps={FPS},scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080', '-f', 'rawvideo',
           '-pix_fmt', 'bgr24', '-']
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 1080, 1920, 3)
    out = [f.copy() for f in fr]
    while len(out) < n1 - n0:                      # hold last frame if the clip runs short
        out.append(out[-1].copy())
    return out


def cover(im, w, h):
    ih, iw = im.shape[:2]
    sc = max(w / iw, h / ih)
    im = cv2.resize(im, (int(iw * sc + 0.5), int(ih * sc + 0.5)), interpolation=cv2.INTER_AREA)
    y = (im.shape[0] - h) // 2
    x = (im.shape[1] - w) // 2
    return im[y:y + h, x:x + w]


def recreation_card(w=1100, h=700):
    """Illustrative recreation of the 2012 image (white text on black), clearly labelled."""
    im = Image.new('RGB', (w, h), (0, 0, 0))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf', 38)
    txt = ['Hello.', '', 'We are looking for highly intelligent', 'individuals. To find them, we have devised', 'a test.', '',
           'There is a message hidden in this image.', '', 'Find it, and it will lead you on the road to', 'finding us. We look forward to meeting the few', 'that will make it all the way through.', '', 'Good luck.', '', '3301']
    y = 40
    for l in txt:
        d.text((60, y), l, font=f, fill=(238, 238, 238))
        y += 40 if l else 18
    fs = ImageFont.truetype(FONT_M, 22)
    d.rectangle([w - 260, h - 52, w - 20, h - 18], fill=(150, 30, 26))
    d.text((w - 248, h - 48), 'RECREATION', font=fs, fill=(255, 255, 255))
    return cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)


def key_screen(fr, card):
    """Replace the green laptop screen with the recreation card (perspective-fit to the keyed quad)."""
    hsv = cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)
    m = cv2.inRange(hsv, (40, 80, 60), (85, 255, 255))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cs:
        return fr
    c = max(cs, key=cv2.contourArea)
    hull = cv2.convexHull(c)
    ap = cv2.approxPolyDP(hull, 0.02 * cv2.arcLength(hull, True), True)
    if len(ap) != 4:
        r = cv2.minAreaRect(c)
        ap = cv2.boxPoints(r).reshape(-1, 1, 2)
    pts = ap.reshape(4, 2).astype(np.float32)
    s = pts.sum(1)
    d = np.diff(pts, axis=1).ravel()
    q = np.array([pts[np.argmin(s)], pts[np.argmin(d)], pts[np.argmax(s)], pts[np.argmax(d)]], np.float32)
    ch, cw = card.shape[:2]
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [cw, 0], [cw, ch], [0, ch]]), q)
    warped = cv2.warpPerspective(card, M, (fr.shape[1], fr.shape[0]))
    mm = cv2.GaussianBlur(cv2.dilate(m, np.ones((3, 3), np.uint8)), (5, 5), 0).astype(np.float32)[..., None] / 255
    out = fr.astype(np.float32) * (1 - mm) + warped.astype(np.float32) * mm
    glow = cv2.GaussianBlur(warped, (0, 0), 25).astype(np.float32) * 0.25
    return np.clip(out + glow * (1 - mm), 0, 255).astype(np.uint8)


def prep():
    from rembg import new_session, remove
    os.makedirs(CACHE, exist_ok=True)
    sess = {'person': new_session('u2net_human_seg'), 'object': new_session('u2net')}
    card = recreation_card()
    for i, s in enumerate(SHOTS):
        n0 = max(0, int((s['t0'] - PAD) * FPS))
        n1 = min(N, int(math.ceil((s['t1'] + PAD) * FPS)))
        frs = src_frames(s, n0, n1)
        if s['src'] == 'photo':
            mask0 = None
        for k, fr in enumerate(frs):
            n = n0 + k
            if s.get('screen'):
                fr = key_screen(fr, card)
            cv2.imwrite(os.path.join(CACHE, f's{i:02d}_{n:03d}.jpg'), fr, [cv2.IMWRITE_JPEG_QUALITY, 95])
            if s.get('seg'):
                if s['src'] == 'photo' and mask0 is not None:
                    m = mask0
                elif k % 2 == 0 or s['src'] == 'photo':
                    small = cv2.resize(fr, (640, 360), interpolation=cv2.INTER_AREA)
                    m = remove(Image.fromarray(cv2.cvtColor(small, cv2.COLOR_BGR2RGB)), session=sess[s['seg']], only_mask=True)
                    m = np.asarray(m)
                    if s['src'] == 'photo':
                        mask0 = m
                cv2.imwrite(os.path.join(CACHE, f'm{i:02d}_{n:03d}.png'), m)
        print('shot', i, s['src'], n0, n1, flush=True)


# ------------------------------------------------------------------ grading
def grade(img, kind):
    x = img.astype(np.float32) / 255
    lum = (x[..., 0] * 0.114 + x[..., 1] * 0.587 + x[..., 2] * 0.299)[..., None]
    sat, gain, gam, tint = 0.82, 1.0, 1.08, (1.0, 1.0, 1.0)
    if kind == 'cool':
        sat, gain, gam, tint = 0.8, 1.02, 1.1, (1.06, 1.0, 0.95)
    elif kind == 'green':
        sat, gain, gam, tint = 0.75, 0.95, 1.15, (1.0, 1.0, 0.95)
    elif kind == 'dark':
        sat, gain, gam, tint = 0.62, 0.82, 1.25, (1.07, 1.0, 0.94)
    elif kind == 'night':
        sat, gain, gam, tint = 0.8, 1.0, 1.1, (1.08, 1.0, 0.95)
    elif kind == 'space':
        sat, gain, gam, tint = 0.95, 1.05, 1.05, (1.04, 1.0, 0.98)
    elif kind == 'cicada':
        sat, gain, gam, tint = 0.72, 0.85, 1.3, (1.03, 1.0, 0.98)
    x = lum + (x - lum) * sat
    x = np.clip(x * gain, 0, 1) ** gam
    x = x * np.array(tint, np.float32)
    # filmic S-curve
    x = np.clip(x, 0, 1)
    x = x * x * (3 - 2 * x) * 0.35 + x * 0.65
    return np.clip(x * 255, 0, 255)


VIG = None
BAND = None


def vignette(h, w, k=0.55):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    return (1 - np.clip((d - 0.55) / 0.9, 0, 1) ** 1.6 * k)[..., None]


# ------------------------------------------------------------------ overlays (screen-blended stock elements)
_ovcap = {}


def overlay_frame(name, n):
    if name not in _ovcap:
        cap = cv2.VideoCapture(os.path.join(VID, name))
        fps = cap.get(cv2.CAP_PROP_FPS)
        cnt = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        _ovcap[name] = (cap, fps, cnt, {})
    cap, fps, cnt, memo = _ovcap[name]
    k = int((n / FPS) * fps) % max(cnt - 2, 1)
    if k not in memo:
        cap.set(cv2.CAP_PROP_POS_FRAMES, k)
        ok, f = cap.read()
        if not ok:
            f = np.zeros((1080, 1920, 3), np.uint8)
        if len(memo) > 4:
            memo.clear()
        memo[k] = cv2.resize(f, (MW, MH))
    return memo[k]


# ------------------------------------------------------------------ captions
_fonts = {}


def font(path, size):
    key = (path, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(path, size)
    return _fonts[key]


def caption_layer(t):
    """RGBA (MH x MW) caption layer at time t: words revealed as they are spoken (blur -> sharp, soft rise)."""
    layer = Image.new('RGBA', (MW, MH), (0, 0, 0, 0))
    glow = Image.new('RGBA', (MW, MH), (0, 0, 0, 0))
    for c in CH:
        if not (c['on'] - 0.05 <= t < c['off'] + 0.25):
            continue
        out_a = 1 - min(1, max(0, (t - c['off']) / 0.22))
        big = [w for w in c['w'] if w['line'] == 0]
        small = [w for w in c['w'] if w['line'] == 1]
        bs = int(84 * K)
        fb = font(FONT, bs)
        bw = fb.getlength(' '.join(w['t'] for w in big))
        while bw > MW * 0.86:
            bs -= 4
            fb = font(FONT, bs)
            bw = fb.getlength(' '.join(w['t'] for w in big))
        fs_ = font(FONT_M, int(40 * K))
        sw = fs_.getlength(' '.join(w['t'] for w in small))
        cy = MH * 0.47 if small else MH * 0.5
        for line, ws_, f, totw, y in ((0, big, fb, bw, cy - bs * 0.55), (1, small, fs_, sw, cy + bs * 0.42)):
            x = (MW - totw) / 2
            for w in ws_:
                u = min(1, max(0, (t - (w['s'] - 0.06)) / 0.22))
                ww = f.getlength(w['t'] + ' ')
                if u > 0:
                    a = int(255 * u * out_a * (1 if line == 0 else 0.92))
                    dy = (1 - u) ** 2 * 14 * K
                    tmp = Image.new('RGBA', (int(ww + 40), int(f.size * 1.6)), (0, 0, 0, 0))
                    ImageDraw.Draw(tmp).text((20, f.size * 0.2), w['t'], font=f, fill=(255, 255, 255, a))
                    if u < 1:
                        tmp = tmp.filter(ImageFilter.GaussianBlur((1 - u) * 9 * K))
                    layer.alpha_composite(tmp, (int(x - 20), int(y - f.size * 0.2 + dy)))
                    glow.alpha_composite(tmp, (int(x - 20), int(y - f.size * 0.2 + dy)))
                x += ww
    if layer.getbbox() is None:
        return None
    g = glow.filter(ImageFilter.GaussianBlur(14 * K))
    ga = np.asarray(g).astype(np.float32)
    la = np.asarray(layer).astype(np.float32)
    return la, ga


def title_layer(t):
    t0 = LINES[8]['e'] - 0.05
    if t < t0:
        return None
    u = min(1, (t - t0) / 0.6)
    layer = Image.new('RGBA', (MW, MH), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f1 = font(FONT_R, int(40 * K))
    f2 = font(FONT_B, int(150 * K))
    a = int(255 * u)
    s1 = 'C I C A D A'
    d.text(((MW - f1.getlength(s1)) / 2, MH * 0.26), s1, font=f1, fill=(225, 230, 235, a))
    d.text(((MW - f2.getlength('3301')) / 2, MH * 0.34), '3301', font=f2, fill=(255, 255, 255, a))
    v = min(1, max(0, (t - t0 - 0.5) / 0.6))
    if v > 0:
        f3 = font(FONT_M, int(26 * K))
        s3 = 'THE CREATORS HAVE NEVER BEEN IDENTIFIED'
        d.text(((MW - f3.getlength(s3)) / 2, MH * 0.72), s3, font=f3, fill=(200, 206, 212, int(220 * v)))
    if u < 1:
        layer = layer.filter(ImageFilter.GaussianBlur((1 - u) * 10 * K))
    g = layer.filter(ImageFilter.GaussianBlur(16 * K))
    return np.asarray(layer).astype(np.float32), np.asarray(g).astype(np.float32)


# ------------------------------------------------------------------ middle band
def shot_frame(i, n, t):
    s = SHOTS[i]
    p = os.path.join(CACHE, f's{i:02d}_{n:03d}.jpg')
    if not os.path.exists(p):
        cands = sorted(f for f in os.listdir(CACHE) if f.startswith(f's{i:02d}_'))
        p = os.path.join(CACHE, cands[0] if n < int(cands[0][4:7]) else cands[-1])
    fr = cv2.imread(p)
    m = None
    if s.get('seg'):
        mp = os.path.join(CACHE, f'm{i:02d}_{n:03d}.png')
        if not os.path.exists(mp):
            mp = os.path.join(CACHE, f'm{i:02d}_{n - 1:03d}.png')
        if os.path.exists(mp):
            m = cv2.resize(cv2.imread(mp, 0), (1920, 1080))
    # push-in (ease) around the focus point
    u = min(1, max(0, (t - s['t0'] + PAD) / (s['t1'] - s['t0'] + 2 * PAD)))
    u = u * u * (3 - 2 * u) * 0.4 + u * 0.6
    z = s['z'][0] + (s['z'][1] - s['z'][0]) * u
    fx, fy = s['f']
    cw, chh = 1920 / z, 1080 / z
    x0 = min(max(fx * 1920 - cw / 2, 0), 1920 - cw)
    y0 = min(max(fy * 1080 - chh / 2, 0), 1080 - chh)
    M = np.float32([[MW / cw, 0, -x0 * MW / cw], [0, MH / chh, -y0 * MH / chh]])
    fr = cv2.warpAffine(fr, M, (MW, MH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    if m is not None:
        m = cv2.warpAffine(m, M, (MW, MH), flags=cv2.INTER_LINEAR)
        m = cv2.GaussianBlur(m, (0, 0), 2 * K).astype(np.float32)[..., None] / 255
    img = grade(fr, s['grade'])
    for name, k in s['ov']:
        o = overlay_frame(name, n).astype(np.float32)
        img = 255 - (255 - img) * (255 - o * k) / 255           # screen
    return img, m


def compose_mid(n):
    t = n / FPS
    i = shot_at(t)
    img, m = shot_frame(i, n, t)
    # transitions around each cut
    for j in range(1, len(SHOTS)):
        c = SHOTS[j]['t0']
        if abs(t - c) < TR / 2:
            k = j - 1
            typ = SHOTS[k]['tr']
            u = (t - (c - TR / 2)) / TR                       # 0..1 across the transition
            a, ma = shot_frame(k, n, t)
            b, mb = shot_frame(j, n, t)
            if typ == 'whip':
                e = u * u * (3 - 2 * u)
                off = int(e * MW)
                pa = np.roll(a, -off, axis=1)
                pb = np.roll(b, MW - off, axis=1)
                comb = np.where((np.arange(MW) < MW - off)[None, :, None], pa, pb)
                kx = int((5 + 90 * math.sin(math.pi * u)) * K)
                img = cv2.blur(comb, (kx, 1))
                m = None
            elif typ == 'flash':
                e = u * u * (3 - 2 * u)
                img = a * (1 - e) + b * e
                fl = math.exp(-((u - 0.5) / 0.16) ** 2)
                img = np.clip(img * (1 + fl * 0.35) + fl * 45, 0, 255)
                m = mb if u > 0.5 else ma
            else:                                             # blur dissolve
                e = u * u * (3 - 2 * u)
                sig = (1 + 16 * math.sin(math.pi * u)) * K
                img = cv2.GaussianBlur(a, (0, 0), sig) * (1 - e) + cv2.GaussianBlur(b, (0, 0), sig) * e
                m = mb if u > 0.5 else ma
                if m is not None:
                    m = m * (1 - math.sin(math.pi * u))
            break
    global VIG
    if VIG is None:
        VIG = vignette(MH, MW)
    img = img * VIG
    # captions (behind the subject where there is one)
    cl = caption_layer(t)
    tl = title_layer(t)
    if cl is not None:                              # soft dark band behind the words (readability)
        global BAND
        if BAND is None:
            yy, xx = np.mgrid[0:MH, 0:MW].astype(np.float32)
            BAND = (1 - 0.32 * np.exp(-(((yy - MH * 0.5) / (MH * 0.17)) ** 2) - ((xx - MW / 2) / (MW * 0.42)) ** 4))[..., None]
        a_ = min(1.0, cl[0][..., 3].max() / 255)
        img = img * (1 - (1 - BAND) * a_)
    for L in (cl, tl):
        if L is None:
            continue
        la, ga = L
        under = img.copy()
        gl = ga[..., :3][..., ::-1] * (ga[..., 3:] / 255) * 0.55
        img = 255 - (255 - img) * (255 - gl) / 255
        aa = la[..., 3:] / 255
        img = img * (1 - aa) + la[..., :3][..., ::-1] * aa
        if m is not None and L is cl:
            img = img * (1 - m * 0.9) + under * (m * 0.9)
    return np.clip(img, 0, 255)


# ------------------------------------------------------------------ bottom panel (editing timeline)
BOT_BASE = None
TL_X0, TL_X1 = 383, 1078               # ruler 0s..40s
ROWS_Y0, ROW_H = 105, 33


def bottom_base():
    h = BOT[1] - BOT[0]
    im = Image.new('RGB', (W, h), (24, 24, 24))
    d = ImageDraw.Draw(im)
    f = font(FONT_R, 17)
    fs = font(FONT_R, 15)
    # toolbar + ruler
    d.rectangle([0, 0, W, 40], fill=(29, 29, 29))
    for k, x in enumerate((180, 213, 246, 279, 312, 345)):
        d.rounded_rectangle([x - 9, 13, x + 9, 29], 3, outline=(95, 95, 95), width=2)
    d.rectangle([TL_X0, 6, TL_X0 + 260, 12], fill=(70, 70, 70))
    d.rectangle([TL_X0, 44, W, 60], fill=(34, 34, 34))
    for s in range(0, 41, 5):
        x = TL_X0 + s / 40 * (TL_X1 - TL_X0)
        d.line([x, 54, x, 62], fill=(110, 110, 110), width=1)
        lab = f'{s:02d}s' if s else '0s'
        d.text((x - (0 if s == 0 else 12), 40), lab, font=fs, fill=(130, 130, 130))
    d.text((200, 78), 'Parent & Link', font=fs, fill=(120, 120, 120))
    # rows
    nrow = (h - ROWS_Y0 - 30) // ROW_H
    shots = SHOTS[::-1]
    for r in range(nrow):
        y = ROWS_Y0 + r * ROW_H
        d.rectangle([0, y, W, y + ROW_H - 1], fill=(30, 30, 30) if r % 2 else (27, 27, 27))
        d.text((8, y + 6), '\u2295', font=f, fill=(140, 140, 140))
        d.text((44, y + 6), '/ fx', font=fs, fill=(125, 125, 125))
        d.rounded_rectangle([112, y + 9, 126, y + 23], 3, outline=(100, 100, 100), width=2)
        d.ellipse([196, y + 9, 210, y + 23], outline=(110, 110, 110), width=2)
        d.text((225, y + 6), 'None', font=f, fill=(165, 165, 165))
        d.text((318, y + 4), '\u2304', font=f, fill=(140, 140, 140))
        if r < len(shots):
            s = shots[r]
            xa = TL_X0 + s['t0'] / 40 * (TL_X1 - TL_X0)
            xb = TL_X0 + s['t1'] / 40 * (TL_X1 - TL_X0)
            d.rectangle([xa, y + 6, xb, y + ROW_H - 7], fill=(72, 72, 72))
        elif r == len(shots):
            d.rectangle([TL_X0, y + 6, TL_X0 + DUR / 40 * (TL_X1 - TL_X0), y + ROW_H - 7], fill=(60, 60, 60))
    d.rectangle([0, h - 28, W, h], fill=(32, 32, 32))
    d.text((14, h - 25), 'Toggle Switches / Modes', font=fs, fill=(140, 140, 140))
    d.line([380, 40, 380, h - 28], fill=(14, 14, 14), width=3)
    # headline: POV: We 'Edit' your stories.
    fh = font(FONT_B, 72)
    a, e_, b = 'POV: We ', '\u2018Edit\u2019', ' your'
    tw = fh.getlength(a + e_ + b)
    x = (W - tw) / 2 - 16
    y = 150
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.text((x, y), a + e_ + b, font=fh, fill=(0, 0, 0, 210))
    sd.text(((W - fh.getlength('stories.')) / 2 - 16, y + 72), 'stories.', font=fh, fill=(0, 0, 0, 210))
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    im = Image.alpha_composite(im.convert('RGBA'), sh)
    d = ImageDraw.Draw(im)
    d.text((x, y), a, font=fh, fill=(255, 255, 255))
    d.text((x + fh.getlength(a), y), e_, font=fh, fill=(214, 152, 88))
    d.text((x + fh.getlength(a + e_), y), b, font=fh, fill=(255, 255, 255))
    d.text(((W - fh.getlength('stories.')) / 2 - 16, y + 72), 'stories.', font=fh, fill=(255, 255, 255))
    return np.asarray(im.convert('RGB'))[..., ::-1].astype(np.float32)


def compose_bottom(t):
    global BOT_BASE
    if BOT_BASE is None:
        BOT_BASE = bottom_base()
    img = BOT_BASE.copy()
    x = int(TL_X0 + t / 40 * (TL_X1 - TL_X0))
    img[44:, x:x + 2] = (230, 200, 170)
    img[44:62, x - 5:x + 7] = (230, 200, 170)
    return img


# ------------------------------------------------------------------ full frame
def frame(n):
    out = compose_mid(n)
    rng = np.random.default_rng(n)
    out = out + rng.normal(0, 2.6, (H, W, 1)).astype(np.float32)        # fine film grain
    return np.clip(out, 0, 255).astype(np.uint8)


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'prep':
        prep()
    elif mode == 'stills':
        os.makedirs(os.path.join(ROOT, 'out', 'stills'), exist_ok=True)
        for t in [float(x) for x in sys.argv[2].split(',')]:
            cv2.imwrite(os.path.join(ROOT, 'out', 'stills', f't{t:05.2f}.jpg'), frame(int(round(t * FPS))), [cv2.IMWRITE_JPEG_QUALITY, 92])
    elif mode == 'render':
        os.makedirs(FR, exist_ok=True)
        f0 = int(sys.argv[2]) if len(sys.argv) > 2 else 0
        f1 = int(sys.argv[3]) if len(sys.argv) > 3 else N
        for n in range(f0, f1):
            cv2.imwrite(os.path.join(FR, f'f{n:04d}.png'), frame(n))
            if n % 30 == 0:
                print('frame', n, flush=True)

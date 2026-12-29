"""Thumbnails for the long video: vivid relief map (real heights, Terrain Tiles on AWS), thick white borders, black text bar, one arrow.  python3 projects/crazyborders/thumbs/make.py"""
import io, json, math, os, urllib.request, concurrent.futures as cf, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
from scipy import ndimage as nd
W, H, Q = 1920, 1080, 2; O = 'projects/crazyborders/thumbs/'; C = 'data/cache/terrain/'; os.makedirs(C, exist_ok=True)
def tile(z, x, y):
    p = f'{C}{z}_{x}_{y}.png'
    if not os.path.exists(p): open(p, 'wb').write(urllib.request.urlopen(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png', timeout=40).read())
    a = np.asarray(Image.open(p).convert('RGB')).astype(np.float32); return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
def relief(lon, lat, z=9, k=1.0, blur=1.2):   # sunlit relief 0..~1.6 around 1
    n = 2 ** z; cx, cy = (lon + 180) / 360 * n * 256, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n * 256; w, h = 1000, 580; x0, y0 = int(cx - w / 2), int(cy - h / 2)
    T = [(x, y) for y in range(y0 // 256, (y0 + h) // 256 + 1) for x in range(x0 // 256, (x0 + w) // 256 + 1)]; R = dict(zip(T, cf.ThreadPoolExecutor(8).map(lambda t: tile(z, *t), T))); m = np.zeros(((y0 + h) // 256 * 256 + 256 - y0 // 256 * 256, (x0 + w) // 256 * 256 + 256 - x0 // 256 * 256), np.float32)
    for (x, y), a in R.items(): m[(y - y0 // 256) * 256:(y - y0 // 256) * 256 + 256, (x - x0 // 256) * 256:(x - x0 // 256) * 256 + 256] = a
    e = m[y0 % 256:y0 % 256 + h, x0 % 256:x0 % 256 + w]; e = nd.gaussian_filter(nd.zoom(e, (H / h, W / w), order=3), blur); gy, gx = np.gradient(e); s = np.std(gx) + 1e-6; g = (-gx - gy) / s * 0.30 * k; return np.clip(1 + np.tanh(g) * 0.62, 0.25, 1.7)
def paint(L, c): c = np.array(c, np.float32) / 255; a = c[None, None] * L[..., None]; hi = np.clip(L - 1.15, 0, 1)[..., None]; return np.clip(a + hi * 0.5 * (1 - a), 0, 1)
def img(a): return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).convert('RGBA')
def mask(polys, holes=()):
    m = Image.new('L', (W * Q, H * Q), 0); d = ImageDraw.Draw(m)
    for p in polys: d.polygon([(x * Q, y * Q) for x, y in p], fill=255)
    for p in holes: d.polygon([(x * Q, y * Q) for x, y in p], fill=0)
    return m.resize((W, H), Image.LANCZOS)
def smooth(p, n=3):
    for _ in range(n): p = [q for a, b in zip(p, p[1:] + p[:1]) for q in ((a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25), (a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75))]
    return p
def lay(im, m, c, blur=0, dy=0, a=1.0):
    if blur: m = m.filter(ImageFilter.GaussianBlur(blur))
    if dy: m = ImageChops.offset(m, 0, dy)
    l = Image.new('RGBA', (W, H), tuple(c) + (0,)); l.putalpha(m.point(lambda v: int(v * a))); im.alpha_composite(l)
def stroke(im, lines, w=15, closed=True, c=(255, 255, 255)):
    m = Image.new('L', (W * Q, H * Q), 0); d = ImageDraw.Draw(m)
    for p in lines:
        q = [(x * Q, y * Q) for x, y in (p + p[:2] if closed else p)]; d.line(q, fill=255, width=w * Q, joint='curve'); r = w * Q / 2
        for x, y in q: d.ellipse((x - r, y - r, x + r, y + r), fill=255)
    m = m.resize((W, H), Image.LANCZOS); lay(im, m, (0, 0, 0), 14, 8, 0.75); lay(im, m, c, 9, 0, 0.55); lay(im, m, c)
def bar(im, words, y, size=150, x=W // 2, rot=0, pad=(46, 20)):   # words: [(text, colour), ...]
    f = ImageFont.truetype('assets/fonts/Montserrat.ttf', size); f.set_variation_by_axes([900]); sp = size * 0.28; ws = [f.getlength(t) for t, _ in words]; tw = sum(ws) + sp * (len(words) - 1); asc = size * 0.73; bw, bh = int(tw + pad[0] * 2), int(asc + pad[1] * 2 + size * 0.14)
    l = Image.new('RGBA', (bw + 80, bh + 80), (0, 0, 0, 0)); d = ImageDraw.Draw(l); d.rounded_rectangle((40, 40, 40 + bw, 40 + bh), 18, fill=(0, 0, 0, 255)); cx = 40 + pad[0]
    for (t, c), a in zip(words, ws): d.text((cx, 40 + bh / 2 + asc / 2), t, font=f, fill=c, anchor='ls'); cx += a + sp
    l = l.rotate(rot, Image.BICUBIC, expand=True); s = l.split()[3].filter(ImageFilter.GaussianBlur(14)); q = Image.new('RGBA', l.size, (0, 0, 0, 0)); q.putalpha(s.point(lambda v: int(v * .6))); p = (int(x - l.width / 2), int(y - l.height / 2)); im.alpha_composite(q, (max(0, p[0]), max(0, p[1] + 12))); im.alpha_composite(l, (max(0, p[0]), max(0, p[1])))
def arrow(im, a, b, bend=0.3, w=30, c=(255, 226, 26)):   # curved arrow a -> b with a dark edge
    mx, my = (a[0] + b[0]) / 2 - (b[1] - a[1]) * bend, (a[1] + b[1]) / 2 + (b[0] - a[0]) * bend; P = [((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * mx + t * t * b[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * my + t * t * b[1]) for t in np.linspace(0, 1, 60)]
    ang = math.atan2(b[1] - my, b[0] - mx); hl = w * 3.0; e = (b[0] - math.cos(ang) * hl * .8, b[1] - math.sin(ang) * hl * .8); body = [p for p in P if math.hypot(p[0] - b[0], p[1] - b[1]) > hl * .8]; L, R = [], []
    for i, (p, q) in enumerate(zip(body, body[1:] + [e])):
        g = math.atan2(q[1] - p[1], q[0] - p[0]); r = w * (0.22 + 0.33 * i / len(body)); L.append((p[0] - math.sin(g) * r, p[1] + math.cos(g) * r)); R.append((p[0] + math.sin(g) * r, p[1] - math.cos(g) * r))
    hd = [b] + [(b[0] - math.cos(ang + s * .52) * hl * 1.15, b[1] - math.sin(ang + s * .52) * hl * 1.15) for s in (1, -1)]; m = ImageChops.lighter(mask([L + R[::-1]]), mask([hd])); big = m.filter(ImageFilter.MaxFilter(13)); lay(im, big, (0, 0, 0), 12, 10, .7); lay(im, big, (15, 15, 15)); lay(im, m, c)
def flag(im, code, cx, cy, w, rot=0):
    f = Image.open(f'assets/flags/{code}.png').convert('RGBA'); h = int(w * f.height / f.width); f = f.resize((w, h), Image.LANCZOS); l = Image.new('RGBA', (w + 20, h + 20), (255, 255, 255, 255)); l.paste(f, (10, 10)); pd = Image.new('RGBA', (l.width + 12, l.height + 12), (255, 255, 255, 0)); pd.paste(l, (6, 6)); l = pd.rotate(rot, Image.BICUBIC, expand=True); s = Image.new('RGBA', (W, H), (0, 0, 0, 0)); s.paste(l, (int(cx - l.width / 2), int(cy - l.height / 2))); lay(im, s.split()[3], (0, 0, 0), 16, 14, .7); im.alpha_composite(s)
def save(im, n):
    im = im.convert('RGB'); a = np.asarray(im).astype(np.float32) / 255; g = a.mean(2, keepdims=True); a = np.clip(g + (a - g) * 1.12, 0, 1); yy, xx = np.mgrid[0:H, 0:W]; v = 1 - 0.28 * np.clip(np.hypot((xx - W / 2) / W * 1.25, (yy - H / 2) / H * 1.25) - .35, 0, 1) ** 1.3; im = Image.fromarray((np.clip(a * v[..., None], 0, 1) * 255).astype(np.uint8)); im.resize((1280, 720), Image.LANCZOS).save(O + n + '.jpg', quality=94); print(n, os.path.getsize(O + n + '.jpg') // 1024, 'KB')
RED, BLUE, GREEN, YEL, WH = (238, 22, 26), (18, 74, 235), (74, 178, 22), (255, 226, 26), (255, 255, 255); G = json.load(open('projects/crazyborders/geo.json'))
# 1: one house, two countries
def house():
    L = relief(7.6, 46.2, 9, 1.0, 1.6); a = paint(L, RED); b = paint(L, BLUE); a[:, W // 2:] = b[:, W // 2:]; im = img(a); hs = Image.open('assets/props/crazyborders/dutchhouse.png').convert('RGBA'); h = 1010; w = int(hs.width * h / hs.height); hs = hs.resize((w, h), Image.LANCZOS); dx = 0.527; x0, y0 = int(W / 2 - dx * w), H - h + 46; A = np.asarray(hs).astype(np.float32) / 255; org = A.copy(); lum = (A[..., :3] @ np.array([.3, .59, .11]))[..., None]; k = int(dx * w); t = np.where(np.arange(w)[None, :, None] < k, np.array(RED) / 255, np.array(BLUE) / 255); A[..., :3] = np.clip(A[..., :3] * .45 + lum * t * 1.25 * .62 + .02, 0, 1); dr = np.s_[int(.722 * h):int(.893 * h), int(.473 * w):int(.582 * w)]; A[dr][..., :3] = np.clip(org[dr][..., :3] * np.array([1.75, 1.45, 1.1]), 0, 1); hs = Image.fromarray((A * 255).astype(np.uint8), 'RGBA'); s = Image.new('RGBA', (W, H + 400), (0, 0, 0, 0)); s.paste(hs, (x0, y0)); s = s.crop((0, 0, W, H)); m = s.split()[3]; lay(im, m.filter(ImageFilter.MaxFilter(15)), (0, 0, 0), 30, 0, .8); lay(im, m.filter(ImageFilter.MaxFilter(11)), WH); im.alpha_composite(s)
    stroke(im, [[(W / 2, -40), (W / 2, H + 40)]], 20, False); flag(im, 'be', 340, 560, 440, 4); flag(im, 'nl', W - 320, 500, 440, -4); arrow(im, (1620, 1010), (1030, 900), .22, 38); bar(im, [('1 HOUSE,', WH), ('2 COUNTRIES', YEL)], 122, 138); save(im, 'thumb_1_house')
# 2: a country inside a country inside a country
def nested():
    L = relief(86.6, 28.0, 9, .95, 1.6); rnd = np.random.default_rng(4)
    def blob(cx, cy, r, F, wob, sx=1.35):   # country-like outline: low waves + a rough coast
        T = np.linspace(0, 2 * math.pi, 170, endpoint=False); q = np.ones(170)
        for f, a in F: q += a * np.sin(f * T + rnd.uniform(0, 6.3))
        q += nd.gaussian_filter1d(rnd.normal(0, 1, 170), 1.6, mode='wrap') * wob; return [(cx + math.cos(t) * r * sx * k, cy + math.sin(t) * r * k) for t, k in zip(T, q)]
    P = [blob(900, 655, 365, [(2, .07), (3, .09), (5, .05), (7, .03)], .045, 1.5), blob(960, 655, 205, [(2, .08), (3, .1), (5, .06)], .05, 1.45), blob(985, 665, 78, [(2, .1), (3, .09)], .05, 1.3)]; im = img(paint(L, BLUE))
    for p, c in zip(P, (RED, BLUE, RED)): m = mask([p]); l = img(paint(L, c)); l.putalpha(m); im.alpha_composite(l); stroke(im, [p], 17)
    arrow(im, (1690, 330), (1110, 640), -.26, 42); bar(im, [('HOW IS THIS', WH), ('REAL?!', YEL)], 122, 150); save(im, 'thumb_2_inside')
# 3: Baarle: 22 pieces of Belgium (real shapes)
def pieces():
    L = relief(11.2, 47.0, 9, .8, 1.8); k = 1 / math.cos(math.radians(51.44)); s = 20500; cx, cy = 4.9335, 51.4437; X = lambda q: (W / 2 + (q[0] - cx) * s, H / 2 + 80 - (q[1] - cy) * s * k); im = img(paint(L, GREEN)); fl = lambda p: p[0] if isinstance(p[0][0], list) else p
    B = [[X(q) for q in fl(p)] for p in G['BH']]; N = [[X(q) for q in fl(p)] for p in G['BN']]; m = mask(B); l = img(paint(L, RED)); l.putalpha(m); lay(im, m, (0, 0, 0), 22, 12, .6); im.alpha_composite(l); stroke(im, [p[:-1] for p in B], 8); m = mask(N); l = img(paint(L, (255, 214, 20))); l.putalpha(m); im.alpha_composite(l); stroke(im, [p[:-1] for p in N], 6)
    arrow(im, (1620, 900), (1160, 730), .28, 42, WH); bar(im, [('WHY IS IT', WH), ('LIKE THIS?!', YEL)], 122, 142); save(im, 'thumb_3_pieces')
house(); nested(); pieces()

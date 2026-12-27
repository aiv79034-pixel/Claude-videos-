"""Thumbnails in the simple two-colour look: real aerial photo in red and blue, one very thick white crazy border, black title bar."""
import sys, math, os, numpy as np; sys.argv = ['x']; src = open('projects/crazyborders/thumbs/make.py').read().rsplit('house(); nested()', 1)[0]; exec(src)
Image.MAX_IMAGE_PIXELS = None
def photo(f, box, blur=0):   # box: x0, y0, width as parts of the picture -> brightness 0..1, 1920x1080
    p = Image.open(f).convert('L'); w = int(box[2] * p.width); h = int(w * 9 / 16); x, y = int(box[0] * p.width), int(box[1] * p.height); a = np.asarray(p.crop((x, y, x + w, y + h)).resize((W, H), Image.LANCZOS)).astype(np.float32); lo, hi = np.percentile(a, (2, 99.2)); return np.clip((a - lo) / (hi - lo), 0, 1)
def duo(L, dark, mid, light):
    d, m, l = (np.array(c, np.float32) / 255 for c in (dark, mid, light)); t = L[..., None]; return np.where(t < .5, d + (m - d) * t * 2, m + (l - m) * np.clip(t * 2 - 1, 0, 1) ** 1.25)
def cr(P, n=26):   # smooth curve through points
    P = [np.array(p, float) for p in P]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; o = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for t in np.linspace(0, 1, n, endpoint=False): o.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return o + [tuple(P[-2])]
def title(im, a, b, y=116, size=160):
    f = ImageFont.truetype('assets/fonts/Figtree.ttf', size); f.set_variation_by_axes([900]); sp = size * .3; wa, wb = f.getlength(a), f.getlength(b); asc = size * .7; bw, bh = int(wa + wb + sp + 74), int(asc + 78); x0, y0 = (W - bw) // 2, y - bh // 2; r = Image.new('L', (W, H), 0); ImageDraw.Draw(r).rounded_rectangle((x0, y0, x0 + bw, y0 + bh), 20, fill=255); lay(im, r, (0, 0, 0), 16, 10, .7); lay(im, r, (0, 0, 0))
    for t, x, c in ((a, x0 + 37, (255, 250, 0)), (b, x0 + 37 + wa + sp, WH)):
        m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).text((x, y + asc / 2), t, font=f, fill=255, anchor='ls'); g = m.filter(ImageFilter.GaussianBlur(13)); q = Image.new('RGBA', (W, H), tuple(c) + (0,)); q.putalpha(ImageChops.multiply(g.point(lambda v: int(v * .5)), r)); im.alpha_composite(q); lay(im, m, c)
A = 'build/cb5/tex/baarle.jpg'; B2 = 'build/cb3/tex/bidasoa.jpg'
def base(line, islands=(), w=31, red=(A, (.28, .30, .42)), blue=(B2, (.02, .02, .80))):   # line from the left edge to the right edge; red below it, blue above; islands: closed curves in the other colour [(points, 'r'|'b')]
    r = duo(photo(*red), (128, 0, 2), (226, 6, 10), (255, 128, 116)); b = duo(photo(*blue), (0, 44, 176), (6, 84, 244), (92, 184, 255)); im = img(b); m = mask([line + [(W + 80, H + 80), (-80, H + 80)]]); im.paste(img(r), (0, 0), m)
    for p, c in islands: im.paste(img(r if c == 'r' else b), (0, 0), mask([p]))
    L = [(line, False)] + [(p, True) for p, _ in islands]; m = Image.new('L', (W, H), 0)
    for p, cl in L:
        q = Image.new('L', (W * Q, H * Q), 0); d = ImageDraw.Draw(q); c0 = p + p[:1] if cl else p; pp = [(x * Q, y * Q) for a, b in zip(c0, c0[1:]) for x, y in [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for n in [max(1, int(math.dist(a, b) / 1.5))] for k in range(n)]]; [d.ellipse((x - w * Q / 2, y - w * Q / 2, x + w * Q / 2, y + w * Q / 2), fill=255) for x, y in pp]; m = ImageChops.lighter(m, q.resize((W, H), Image.LANCZOS))
    lay(im, m, (0, 0, 0), 20, 16, .75); lay(im, m, WH); return im
def spiral():
    cx, cy, R, T = 960, 640, 372, 1.62 * 2 * math.pi; sx = 1.42; ang = math.pi; a1 = [(cx + math.cos(ang + (T - t)) * R * t / T * sx, cy + math.sin(ang + (T - t)) * R * t / T) for t in np.linspace(T, .55, 26)]; a2 = [(2 * cx - x, 2 * cy - y) for x, y in a1[::-1]]
    P = [(-90, 380), (150, 430)] + a1 + a2 + [(W - 150, 2 * cy - 430), (W + 90, 2 * cy - 380)]; im = base(cr(P, 10)); title(im, 'CRAZIEST', 'BORDERS'); save(im, 'craziest_1_spiral')
def maze():
    P = [(-90, 420), (250, 470), (250, 880), (640, 960), (640, 560), (470, 545), (470, 760), (410, 750), (410, 330), (830, 360), (830, 900), (1120, 940), (1120, 520), (980, 510), (980, 780), (930, 775), (930, 330), (1330, 330), (1330, 880), (1640, 920), (1640, 520), (1500, 510), (1500, 770), (1430, 765), (1430, 330), (1770, 330), (1770, 700), (W + 90, 740)]
    o = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        for t in np.linspace(0, 1, 9): u = np.array(b) + (np.array(a) - b) * min(1, 38 / math.dist(a, b)); v = np.array(b) + (np.array(c) - b) * min(1, 38 / math.dist(c, b)); o.append(tuple((1 - t) ** 2 * u + 2 * t * (1 - t) * np.array(b) + t * t * v))
    im = base(o + [P[-1]], w=29); title(im, 'CRAZIEST', 'BORDERS'); save(im, 'craziest_2_maze')
def pulse():   # a calm border that suddenly goes mad: sharp spikes plus islands of the other colour
    P = [(-90, 330), (170, 420), (330, 520), (420, 330), (560, 860), (690, 380), (800, 960), (960, 420), (1080, 1010), (1220, 480), (1330, 940), (1450, 640), (1600, 760), (W + 90, 860)]
    rnd = np.random.default_rng(3); bl = lambda x, y, r: [(x + math.cos(t) * r * 1.2 * k, y + math.sin(t) * r * k) for t, k in zip(np.linspace(0, 6.283, 90, endpoint=False), 1 + nd.gaussian_filter1d(rnd.normal(0, 1, 90), 5, mode='wrap') * .5)]
    im = base(cr(P, 22), [(bl(260, 830, 92), 'b'), (bl(1640, 480, 100), 'r'), (bl(1530, 935, 62), 'b')]); title(im, 'CRAZIEST', 'BORDERS'); save(im, 'craziest_3_wild')
spiral(); maze(); pulse()

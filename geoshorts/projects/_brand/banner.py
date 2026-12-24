"""Minimal banner: flat deep blue, a few soft stars, the logo planet, one clean word. usage: banner.py <folder of tone.py>"""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, sys.argv[1]); from tone import tone
W, H, N = 2560, 1440, 1200; pl = tone('build/pl.bin', N, N); m = np.clip(np.fromfile('build/pm.bin', np.float32).reshape(N, N, 3)[..., :1], 0, 1)
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); rr = np.hypot(xx - 570, yy - 630) / 400; win = np.clip((1.36 - rr) / .22, 0, 1)[..., None]; win = win * win * (3 - 2 * win)   # no visible picture edge
lo = np.median(pl[:40, :40], axis=(0, 1)); from scipy import ndimage as nd; lab, k = nd.label(m[..., 0] > .02); bad = set(np.unique(np.concatenate([lab[:3].ravel(), lab[-3:].ravel(), lab[:, :3].ravel(), lab[:, -3:].ravel()]))) - {0}; m = m * ~np.isin(lab, list(bad))[..., None]   # whole rocks stay, cut ones go
pl = m * pl + (1 - m) * np.clip(pl - lo, 0, 1) * win
def ground():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); d = np.clip(np.hypot((x - W / 2) / 1500, (y - H / 2) / 900), 0, 1)[..., None]; bg = np.array([30, 58, 122]) * (1 - d) + np.array([13, 25, 62]) * d
    im = Image.fromarray(np.clip(bg + np.random.default_rng(1).normal(0, .6, (H, W, 1)), 0, 255).astype(np.uint8)); L = Image.new('RGBA', (W * 2, H * 2)); D = ImageDraw.Draw(L); g = np.random.default_rng(9)
    for _ in range(90):
        a, b, r = g.uniform(0, W), g.uniform(0, H), g.choice([2, 2.5, 3.5, 5, 7], p=[.35, .3, .2, .1, .05])
        if 1040 < a < 1960 and 560 < b < 880: continue   # keep the name clean
        D.ellipse([2 * (a - r), 2 * (b - r), 2 * (a + r), 2 * (b + r)], fill=(255, 255, 255, int(g.uniform(120, 235))))
    im.paste(L.resize((W, H), 3), (0, 0), L.resize((W, H), 3)); return np.asarray(im).astype(np.float32) / 255
def planet(bg, cx, cy, R):   # planet radius is 400 px in the 1200 px picture
    z = int(N * R / 400); P = np.asarray(Image.fromarray((pl * 255).astype(np.uint8)).resize((z, z), 3)).astype(np.float32) / 255; A = np.asarray(Image.fromarray((m[..., 0] * 255).astype(np.uint8)).resize((z, z), 3)).astype(np.float32)[..., None] / 255; x, y = int(cx - z * .475), int(cy - z * .525)
    y0, x0 = max(0, -y), max(0, -x); s = bg[y + y0:y + z, x + x0:x + z]; p, a = P[y0:y0 + s.shape[0], x0:x0 + s.shape[1]], A[y0:y0 + s.shape[0], x0:x0 + s.shape[1]]; s[:] = np.where(True, p * a + (1 - (1 - s) * (1 - p * .85)) * (1 - a), 0); return bg
def word(im, t, x, y, font, size, fill, track=0, anchor='l'):
    f = ImageFont.truetype(font, size * 3); w = sum(f.getlength(c) + track * 3 for c in t) / 3; x = x - w / 2 if anchor == 'm' else x; L = Image.new('RGBA', (int(w) * 3 + 60, size * 6)); d = ImageDraw.Draw(L); q = 0
    for c in t: d.text((q, size * 3), c, font=f, fill=fill, anchor='lm'); q += f.getlength(c) + track * 3
    L = L.resize((L.width // 3, L.height // 3), 3); im.paste(L, (int(x), int(y - size)), L); return w
F = 'assets/fonts/Poppins-Bold.ttf'
a = Image.fromarray((np.clip(planet(ground(), 1280, 722, 158), 0, 1) * 255).astype(np.uint8)); a.save('build/banner_A.png')
b = Image.fromarray((np.clip(planet(ground(), 812, 722, 158), 0, 1) * 255).astype(np.uint8)); word(b, 'Geovexia', 1108, 692, F, 168, (255, 255, 255, 255), -3); word(b, 'The world map, but wrong.', 1119, 818, 'assets/fonts/Poppins-SemiBold.ttf', 47, (255, 196, 92, 255)); b.save('build/banner_B.png')
S = Image.new('RGB', (1500, 1130), '#fff'); y = 10
for im in (a, b): S.paste(im.crop((0, 508, 2560, 931)).resize((1480, 245), 3), (10, y)); S.paste(im.crop((507, 508, 2053, 931)).resize((700, 192), 3), (10, y + 255)); S.paste(im.resize((500, 281), 3), (740, y + 255)); y += 560
S.save('build/banner_check.png')

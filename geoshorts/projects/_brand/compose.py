"""Banner + logo from the ray-marched planet; the channel name is bevelled steel lit by the sun (left) and the lava (below)."""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
sys.path.insert(0, sys.argv[1]); from tone import tone
rng = np.random.default_rng(4)
def noise(h, w, o):   # fractal noise
    s = np.zeros((h, w), np.float32); a = .5
    for f in o: g = rng.random((int(h / f) + 3, int(w / f) + 3)).astype(np.float32); s += a * nd.zoom(g, f, order=3)[:h, :w] if f > 1 else a * rng.random((h, w)).astype(np.float32); a *= .55
    return (s - s.min()) / (s.max() - s.min())
def metal(img, text, cx, cy, size, track=0.03, depth=0.13):
    SS = 2; H, W = img.shape[:2]; f = ImageFont.truetype('assets/fonts/ArchivoBlack.ttf', int(size * SS)); w = sum(f.getlength(c) for c in text) + track * size * SS * (len(text) - 1); pad = int(size * SS * .5); tw, th = int(w + 2 * pad), int(size * SS * 1.9)
    m = Image.new('L', (tw, th), 0); d = ImageDraw.Draw(m); x = pad
    for c in text: d.text((x, th * .45), c, font=f, fill=255, anchor='lm'); x += f.getlength(c) + track * size * SS
    a = np.asarray(m).astype(np.float32) / 255; dist = nd.distance_transform_edt(a > .5); bev = size * SS * .055; t = np.clip(dist / bev, 0, 1); h = np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)) * bev * .9
    dents = noise(th, tw, [90, 40, 18, 8]); h = nd.gaussian_filter(h, 1.6) + dents * bev * .16; gy, gx = np.gradient(h); n = np.stack([-gx, -gy, np.full_like(h, .62)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    sun = np.array([-.55, -.62, .56]); lava = np.array([-.35, .85, .4]); ds = np.clip(n @ (sun / np.linalg.norm(sun)), 0, 1); dl = np.clip(n @ (lava / np.linalg.norm(lava)), 0, 1)
    yy = np.linspace(0, 1, th)[:, None]; env = .5 + .5 * np.sin((n[..., 1] * 2.2 + yy * 5.2 + dents * .7) * 1.7); brush = nd.gaussian_filter(rng.random((th, tw)).astype(np.float32), (0.6, 26)); brush = (brush - brush.mean()) / brush.std() * .025
    base = np.array([.74, .82, .93]); col = base * (.42 + .62 * env[..., None] + brush[..., None]) + np.array([1., .97, .9]) * (.42 * ds ** 3 + 1.0 * ds ** 26)[..., None] + np.array([1.5, .52, .09]) * (.75 * dl ** 5)[..., None]
    fall = np.clip(1.15 - np.linspace(0, 1, tw), .2, 1)[None, :]; rid = 1 - np.abs(2 * noise(th, tw, [120, 52, 24, 11]) - 1); ck = np.clip((rid - .982) / .012, 0, 1) * fall * (dist > 3)   # glowing cracks, stronger near the planet
    col = col * (1 - .9 * np.clip((rid - .970) / .016, 0, 1) * fall)[..., None] + np.array([3.2, 1.05, .15]) * ck[..., None]
    D = int(size * SS * depth); side = np.zeros_like(a); 
    for k in range(1, D + 1): s = np.zeros_like(a); s[k:, :] = a[:-k, :]; side = np.maximum(side, s * (1 - .6 * k / D))
    sm = side > .01; sc = np.array([.20, .24, .32]) * (side * 1.2)[..., None] + np.array([1.25, .38, .05]) * ((1 - side) ** 2 * .75 * (.4 + .9 * dents))[..., None] * fall[..., None]
    A = np.maximum(a, nd.gaussian_filter(sm.astype(np.float32), .8)); out = np.where((a > .5)[..., None], col, sc)
    out = np.asarray([nd.zoom(out[..., c], 1 / SS, order=1) for c in range(3)]).transpose(1, 2, 0); A = np.clip(nd.zoom(A, 1 / SS, order=1), 0, 1); h2, w2 = A.shape; x0, y0 = int(cx - w2 / 2), int(cy - h2 * .45)
    full = np.zeros((H, W), np.float32); full[y0:y0 + h2, x0:x0 + w2] = A; img = img * (1 - .72 * np.clip(nd.gaussian_filter(full, 22) * 1.3, 0, 1))[..., None]; img += np.array([1., .36, .06]) * (nd.gaussian_filter(np.roll(full, 14, 0), 34) * .16)[..., None]
    sub = img[y0:y0 + h2, x0:x0 + w2]; sub[:] = sub * (1 - A[..., None]) + np.clip(out, 0, 1) * A[..., None]; gl = np.zeros((H, W, 3), np.float32); gl[y0:y0 + h2, x0:x0 + w2] = np.maximum(out - 1, 0) * A[..., None]; img += nd.gaussian_filter(gl, (7, 7, 0)) * .9; print(text, 'x', x0 + pad / SS, x0 + w2 - pad / SS); return np.clip(img, 0, 1)
W, H = 2560, 1440; b = tone('build/ban.bin', W, H).astype(np.float32)
b = metal(b, 'GEOVEXIA', 1566, 690, 154)
im = Image.fromarray((b * 255).astype(np.uint8)).convert('RGBA'); L = Image.new('RGBA', im.size); d = ImageDraw.Draw(L); f = ImageFont.truetype('assets/fonts/Poppins-Bold.ttf', 38); t = 'MESSING UP THE WORLD MAP SINCE DAY ONE' if len(sys.argv) > 3 else 'WHAT IF THE MAP BROKE THE RULES?'; w = sum(f.getlength(c) + 5 for c in t); x = 1566 - w / 2
for c in t: d.text((x, 838), c, font=f, fill=(255, 190, 92, 255), anchor='lm', stroke_width=2, stroke_fill=(20, 8, 2, 255)); x += f.getlength(c) + 5
im = Image.alpha_composite(im, L).convert('RGB'); im.save('deliver/geovexia/geovexia_banner.jpg', quality=94)
l = Image.fromarray((tone('build/logo.bin', 1600, 1600) * 255).astype(np.uint8)).crop((40, 60, 1560, 1580)).resize((1024, 1024), 3); l.save('deliver/geovexia/geovexia_logo.png')
S = Image.new('RGB', (1500, 1330), '#fff'); m = Image.new('L', (420, 420), 0); ImageDraw.Draw(m).ellipse([0, 0, 419, 419], fill=255); q = l.resize((420, 420), 3); S.paste(q, (20, 15), m)
for z, x in ((98, 470), (48, 600), (32, 680)): S.paste(l.resize((z, z), 3), (x, 40), m.resize((z, z)))
S.paste(im.crop((507, 508, 2053, 931)).resize((980, 268), 3), (480, 160)); S.paste(im.resize((1460, 821), 3), (20, 470)); S.save('build/brand_check.png')

"""Drawn textures: jersey, shorts, socks, boots, and faces that blend smoothly (run with the engine's .venv python)."""
import os, math, sys, json, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
H = os.path.dirname(os.path.abspath(__file__)); T = H + "/tex"; FONT = H + "/../assets/fonts/Montserrat-900.ttf"
def font(s): return ImageFont.truetype(FONT, s)
def rgb(h): h = h.lstrip("#"); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
def noise(w, h, sx, sy, seed):
    import cv2; r = np.random.RandomState(seed); a = np.zeros((h, w), np.float32); k = 1.0
    for o in range(4): a += cv2.resize(r.rand(max(2, int(sy * 2**o)), max(2, int(sx * 2**o))).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * k; k *= .5
    return (a - a.min()) / (a.max() - a.min())
def folds(w, h, seed, top=True):
    """soft diagonal cloth folds as a height map"""
    import cv2; y, x = np.mgrid[0:h, 0:w].astype(np.float32); x /= w; y /= h; n = noise(w, h, 3, 3, seed); a = np.zeros((h, w), np.float32)
    for cx, cy, ang, fr, am in ((.0, .22, .9, 11, 1), (1., .22, -.9, 11, 1), (.05, .98, -.7, 9, .9), (.95, .98, .7, 9, .9), (.5, .75, .05, 6, .45)):
        d = np.hypot((x - cx) * 1.0, y - cy); u = (x - cx) * math.sin(ang) + (y - cy) * math.cos(ang); a += am * np.exp(-(d / .42) ** 2) * (1 - np.abs(np.sin(u * fr * 2 + n * 3.2))) ** 1.6
    return cv2.GaussianBlur(a, (0, 0), w / 170)
def text(d, xy, s, f, fill, out=None, sw=0): d.text(xy, s, font=f, fill=fill, anchor="mm", stroke_width=sw, stroke_fill=out)
def crest(d, x, y, s, c1, c2):
    p = [(x-s, y-s*1.1), (x+s, y-s*1.1), (x+s, y+s*.2), (x+s*.6, y+s*.9), (x, y+s*1.35), (x-s*.6, y+s*.9), (x-s, y+s*.2)]
    d.polygon(p, fill=c1); q = [(x+(a-x)*.78, y+(b-y)*.78) for a, b in p]; d.polygon(q, fill=c2); d.rectangle((x-s*.13, y-s*.8, x+s*.13, y+s*.8), fill=c1)
def jersey(name, k):
    """front | back | side strips, 1024 each"""
    W = 1024; im = Image.new("RGB", (W * 3, W), rgb(k["base"])); d = ImageDraw.Draw(im)
    if k.get("stripes"):
        n = k.get("n", 7)
        for i in range(n):
            if i % 2: d.rectangle((W * i / n, 0, W * (i + 1) / n, W), fill=rgb(k["stripes"])); d.rectangle((W + W * i / n, 0, W + W * (i + 1) / n, W), fill=rgb(k["stripes"]))
    if k.get("band"): d.rectangle((W*2, 0, W*3, W), fill=rgb(k["base"])); d.rectangle((W*2+W*.36, 0, W*2+W*.64, W), fill=rgb(k["band"]))
    if k.get("fade"):
        g = np.asarray(im).astype(np.float32); y = np.linspace(0, 1, W)[:, None, None]; f = np.array(rgb(k["fade"]), np.float32); m = np.clip((y - .45) * 1.3, 0, 1) * .8; im = Image.fromarray((g * (1 - m) + f * m).astype(np.uint8)); d = ImageDraw.Draw(im)
    if k.get("hoop"): [d.rectangle((W * q, W * .27, W * (q + 1), W * .43), fill=rgb(k["hoop"])) for q in (0, 2)]
    if k.get("hoops"): [d.rectangle((0, y, W * 3, y + 34), fill=rgb(k["hoops"])) for y in range(30, W, 92)]
    if k.get("diag"): d.polygon([(0, W*.52), (W, W*.20), (W, W*.36), (0, W*.68)], fill=rgb(k["diag"][0])); d.polygon([(0, W*.68), (W, W*.36), (W, W*.50), (0, W*.82)], fill=rgb(k["diag"][1]))
    c, o = rgb(k["num"]), rgb(k.get("out", k["num"])); s = str(k["no"])
    if s: text(d, (W * .5, W * .56), s, font(300), c, o, 10); text(d, (W * 1.5, W * .54), s, font(520), c, o, 16)
    if k.get("name"): text(d, (W * 1.5, W * .17), k["name"], font(104), c)
    if k.get("crest"): crest(d, W * .765, W * .30, 52, *[rgb(x) for x in k["crest"]])
    if k.get("mark"): d.polygon([(W*.19, W*.31), (W*.30, W*.25), (W*.24, W*.33)], fill=c)
    for a in (0, 1): d.pieslice((W * (a + .5) - 215, -150 - 40 * a, W * (a + .5) + 215, 150 - 40 * a), 0, 180, fill=rgb(k["trim"])); d.pieslice((W * (a + .5) - 172, -112 - 40 * a, W * (a + .5) + 172, 112 - 40 * a), 0, 180, fill=rgb(k["skin"]) if a == 0 else rgb(k["trim"]))
    d.rectangle((0, W - 26, W * 3, W), fill=rgb(k["trim"])); h = np.concatenate([folds(W, W, 1), folds(W, W, 2), folds(W, W, 3)], 1); fin(im, h, name)
def fin(im, h, name, weave=.10):
    h = h / (h.max() + 1e-6); a = np.asarray(im).astype(np.float32); sh = 1 + (h - .35)[..., None] * .16; y, x = np.mgrid[0:h.shape[0], 0:h.shape[1]]; w = ((x // 3 + y // 3) % 2) * .035
    Image.fromarray(np.clip(a * (sh - w[..., None]), 0, 255).astype(np.uint8)).save(f"{T}/{name}.png"); Image.fromarray(np.clip((h * .85 + w * weave * 6) * 255, 0, 255).astype(np.uint8)).save(f"{T}/{name}_h.png")
def shorts(name, k, side):
    W = 512; im = Image.new("RGB", (W * 4, W), rgb(k["shorts"])); d = ImageDraw.Draw(im); o = rgb(k["strim"])
    d.rectangle((0, W - 34, W * 4, W - 12), fill=o); s = str(k["no"]); text(d, (W * .5, W * .52), s, font(190), rgb(k["snum"]))
    q = 2 if side > 0 else 3; d.rectangle((W * (q + .42), 0, W * (q + .58), W), fill=o); h = np.concatenate([folds(W, W, 5 + i + side) for i in range(4)], 1); fin(im, h, name)
def sleeve(name, k):
    W = 512; im = Image.new("RGB", (W * 4, W), rgb(k["sleeve"])); d = ImageDraw.Draw(im)
    if k.get("sstripes"):
        for i in range(12):
            if i % 2: d.rectangle((W * 4 * i / 12, 0, W * 4 * (i + 1) / 12, W), fill=rgb(k["sstripes"]))
    d.rectangle((0, W - 78, W * 4, W), fill=rgb(k["trim"])); h = np.concatenate([folds(W, W, 15 + i) for i in range(4)], 1); fin(im, h, name)
def sock(name, k):
    W = 512; im = Image.new("RGB", (W * 4, W), rgb(k["sock"])); d = ImageDraw.Draw(im)
    for y in (40, 100): d.rectangle((0, y, W * 4, y + 30), fill=rgb(k["sockt"]))
    y, x = np.mgrid[0:W, 0:W * 4]; h = (np.abs(np.sin(x * .16)) * .5 + folds(W * 4, W, 31) * .4).astype(np.float32); fin(im, h, name)
# ---------------------------------------------------------------- faces
BASE = dict(eye=1.0, lid=0.0, low=0.0, lx=0.0, ly=0.0, bi=0.0, bo=0.0, by=0.0, mc=.25, mo=0.0, mw=1.0, teeth=0.0, tear=0.0, tears=0.0, blush=0.0, squint=0.0, mx=0.0, tremble=0.0)
E = dict(neutral={}, smile=dict(mc=.8, by=.1), smug=dict(lid=.38, bi=-.2, bo=.5, mc=.75, mx=.35, mw=.8), sad=dict(lid=.30, bi=.95, bo=-.45, mc=-.75, mw=.7), broken=dict(lid=.48, bi=1.15, bo=-.6, mc=-1.0, mw=.75, ly=-.5, tear=1.0),
    angry=dict(lid=.25, bi=-1.0, bo=.55, by=-.35, mc=-.6, mw=.85), effort=dict(squint=.65, bi=-1.0, bo=.5, by=-.45, mc=-.2, mo=.42, mw=1.15, teeth=1.0), roar=dict(squint=.50, bi=-.9, bo=.6, by=.25, mc=.30, mo=1.85, mw=1.40, teeth=.20),
    shock=dict(eye=1.28, by=1.0, bi=.35, mc=0, mo=.85, mw=.62), laugh=dict(squint=1.0, by=.45, mc=1.0, mo=.8, mw=1.2, teeth=.6), worry=dict(bi=.8, bo=-.3, by=.2, mc=-.35, mw=.7), think=dict(bi=-.3, bo=.7, lx=.7, ly=.3, mc=-.2, mw=.6, mx=-.3))
def params(e, **kw): p = dict(BASE); p.update(E.get(e, {})); p.update(kw); return p
def mix(a, b, t): return {k: a[k] + (b[k] - a[k]) * t for k in BASE}
def bez(d, pts, w0, w1, fill, n=36):
    (x0, y0), (x1, y1), (x2, y2) = pts
    for i in range(n + 1):
        t = i / n; x = (1-t)**2*x0 + 2*t*(1-t)*x1 + t*t*x2; y = (1-t)**2*y0 + 2*t*(1-t)*y1 + t*t*y2; r = (w0 + (w1 - w0) * t) / 2; d.ellipse((x-r, y-r, x+r, y+r), fill=fill)
def face(p, look, S=512, ss=2):
    """look: brow colour / thickness, beard colour, lashes. returns RGBA for the front of the head"""
    N = S * ss; u = N / 100; im = Image.new("RGBA", (N, N), rgb(look.get("brow", "#1a100a")) + (0,)); d = ImageDraw.Draw(im); ink = (16, 11, 10, 255); br = rgb(look.get("brow", "#1a100a")) + (255,)
    if look.get("beard"):
        b = Image.new("L", (N, N), 0); q = ImageDraw.Draw(b); q.rectangle((-9*u, 58*u, 109*u, 109*u), fill=255); q.rectangle((-9*u, 30*u, 8*u, 80*u), fill=255); q.rectangle((92*u, 30*u, 109*u, 80*u), fill=255)
        q.rounded_rectangle((8*u, 10*u, 92*u, 66*u), 13*u, fill=0); q.rounded_rectangle((29*u, 63*u, 71*u, 69*u), 3*u, fill=255); q.rounded_rectangle((37*u, 71*u, 63*u, 78*u), 3*u, fill=0); b = b.filter(ImageFilter.GaussianBlur(1.1*u)); r = np.random.RandomState(4).rand(N // 3 + 1, N // 9 + 1); r = np.asarray(Image.fromarray((r * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC)) / 255
        a = np.asarray(b) / 255 * (.62 + .38 * r) * look.get("bstr", .85); lay = np.zeros((N, N, 4), np.uint8); lay[..., :3] = rgb(look["beard"]); lay[..., 3] = (a * 255).astype(np.uint8); im = Image.alpha_composite(im, Image.fromarray(lay)); d = ImageDraw.Draw(im)
    if look.get("stubble"):
        b = Image.new("L", (N, N), 0); q = ImageDraw.Draw(b); q.rectangle((-20*u, 64*u, 120*u, 130*u), fill=int(255*look["stubble"])); b = b.filter(ImageFilter.GaussianBlur(4*u)); lay = Image.new("RGBA", (N, N), rgb("#3a2418") + (0,)); lay.putalpha(b); im = Image.alpha_composite(im, lay); d = ImageDraw.Draw(im)
    if look.get("goatee"):                              # small patch under the lip, only in 2018
        b = Image.new("L", (N, N), 0); q = ImageDraw.Draw(b); q.rounded_rectangle((40.5*u, 84*u, 59.5*u, 103*u), 5*u, fill=235); q.rectangle((47.5*u, 80*u, 52.5*u, 88*u), fill=235); b = b.filter(ImageFilter.GaussianBlur(.8*u)); r = np.random.RandomState(9).rand(N // 5 + 1, N // 5 + 1); r = np.asarray(Image.fromarray((r * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC)) / 255.
        lay = np.zeros((N, N, 4), np.uint8); lay[..., :3] = rgb("#1d120c"); lay[..., 3] = (np.asarray(b) * (.55 + .45 * r)).astype(np.uint8); im = Image.alpha_composite(im, Image.fromarray(lay)); d = ImageDraw.Draw(im)
    if p["blush"] > .02:
        b = Image.new("L", (N, N), 0); q = ImageDraw.Draw(b)
        for x in (18, 82): q.ellipse(((x-9)*u, 55*u, (x+9)*u, 65*u), fill=int(120*p["blush"]))
        lay = Image.new("RGBA", (N, N), (226, 92, 76, 0)); lay.putalpha(b.filter(ImageFilter.GaussianBlur(3*u))); im = Image.alpha_composite(im, lay); d = ImageDraw.Draw(im)
    for s in (-1, 1):
        x, y = 50 + s * 16.5, 46; w, h = 5.1 * (p["eye"] ** .5), 9.0 * p["eye"]
        if p["squint"] > .85: bez(d, [((x-7)*u, (y+2)*u), (x*u, (y-6)*u), ((x+7)*u, (y+2)*u)], 2.4*u, 2.4*u, ink)
        else:
            h *= 1 - .72 * p["squint"]; e = Image.new("L", (N, N), 0); q = ImageDraw.Draw(e); q.ellipse(((x-w)*u, (y-h)*u, (x+w)*u, (y+h)*u), fill=255); ly = y - h + 2 * h * p["lid"]; tilt = p["bi"] * 2.6 * s
            if p["lid"] > .02: q.polygon([((x-12)*u, (ly-tilt)*u), ((x+12)*u, (ly+tilt)*u), ((x+12)*u, 0), ((x-12)*u, 0)], fill=0)
            lay = Image.new("RGBA", (N, N), ink[:3] + (0,)); lay.putalpha(e); q = ImageDraw.Draw(lay); gx, gy = x + 1.5 + p["lx"] * 2.2, y - h * .38 - p["ly"] * 3.2; g = 1.75
            if gy - g > ly or p["lid"] < .05: q.ellipse(((gx-g)*u, (gy-g*1.2)*u, (gx+g)*u, (gy+g*1.2)*u), fill=(255, 255, 255, 255))
            q.ellipse(((x-2.2+p["lx"])*u, (y+h*.45)*u, (x+.2+p["lx"])*u, (y+h*.70)*u), fill=(92, 62, 46, 255)); im = Image.alpha_composite(im, lay); d = ImageDraw.Draw(im)
            if p["lid"] > .06: bez(d, [((x-w-1.6)*u, (ly-tilt*.55)*u), (x*u, (ly-.6)*u), ((x+w+1.6)*u, (ly+tilt*.55)*u)], 1.5*u, 1.5*u, ink)
        by = 31.5 - p["by"] * 4.6 + 1.5 * p["squint"]; inn, out = (50 + s * 8.0, by - p["bi"] * 4.0), (50 + s * 26.5, by - p["bo"] * 3.0 + 1.6); t = look.get("bw", 3.0); bez(d, [(inn[0]*u, inn[1]*u), ((x)*u, (min(inn[1], out[1]) - 2.4)*u), (out[0]*u, out[1]*u)], t*u, t*.55*u, br)
        if look.get("slit") == s: d.line([((x+4.5)*u, (by-7)*u), ((x+6.4)*u, (by+5)*u)], fill=rgb(look["skin"]) + (255,), width=int(1.3*u))
    mx, my, mw = 50 + p["mx"] * 6, 73.5, 11.5 * p["mw"]; c = p["mc"] * 4.6
    if p["mo"] < .06: bez(d, [((mx-mw)*u, (my-c*.55)*u), (mx*u, (my+c*1.25)*u), ((mx+mw)*u, (my-c*.55-p["mx"]*2.5)*u)], 2.1*u, 2.1*u, ink)
    else:
        hh = 11.5 * p["mo"]; top = [((mx-mw)*u, (my-c*.6)*u), (mx*u, (my+c*.25-hh*.35)*u), ((mx+mw)*u, (my-c*.6)*u)]; bot = [((mx+mw)*u, (my-c*.6)*u), (mx*u, (my+hh*2.0+c*.5)*u), ((mx-mw)*u, (my-c*.6)*u)]
        q3 = lambda P: [((1-t)**2*P[0][0]+2*t*(1-t)*P[1][0]+t*t*P[2][0], (1-t)**2*P[0][1]+2*t*(1-t)*P[1][1]+t*t*P[2][1]) for t in np.linspace(0, 1, 30)]
        m = Image.new("L", (N, N), 0); ImageDraw.Draw(m).polygon(q3(top) + q3(bot), fill=255); ins = Image.new("RGBA", (N, N), (70, 18, 20, 255)); q = ImageDraw.Draw(ins); q.ellipse(((mx-mw*.7)*u, (my+hh*.55)*u, (mx+mw*.7)*u, (my+hh*2.2)*u), fill=(206, 84, 84, 255))
        if p["teeth"] > .05: q.rectangle(((mx-mw)*u, (my-12)*u, (mx+mw)*u, (my-c*.1+hh*.30+2.4*p["teeth"])*u), fill=(247, 244, 238, 255))
        if p["teeth"] > .8: q.rectangle(((mx-mw)*u, (my+hh*.55)*u, (mx+mw)*u, (my+30)*u), fill=(247, 244, 238, 255)); q.line([((mx-mw)*u, (my+hh*.42)*u), ((mx+mw)*u, (my+hh*.42)*u)], fill=(110, 80, 76, 255), width=int(.9*u))
        ins.putalpha(m); im = Image.alpha_composite(im, ins); d = ImageDraw.Draw(im); L = q3(top) + q3(bot); d.line(L + [L[0]], fill=ink, width=int(1.7*u), joint="curve")
    for s, a in ((-1, p["tear"]), (1, p["tears"])):
        if a > .03:
            x, y0, y1 = 50 + s * 17, 53, 53 + 24 * a; lay = Image.new("RGBA", (N, N), (178, 222, 250, 0)); q = ImageDraw.Draw(lay); q.line([(x*u, y0*u), (x*u, y1*u)], fill=(178, 222, 250, 150), width=int(2.6*u)); q.ellipse(((x-2.6)*u, (y1-3)*u, (x+2.6)*u, (y1+4)*u), fill=(196, 232, 255, 235)); q.ellipse(((x-1.2)*u, (y1-.6)*u, (x)*u, (y1+1.4)*u), fill=(255, 255, 255, 255)); im = Image.alpha_composite(im, lay); d = ImageDraw.Draw(im)
    return im.resize((S, S), Image.LANCZOS)
RED = dict(trim="#0f6b3a", num="#f4d67a", out="#6d1a12", crest=("#f2efe6", "#b3121d"), skin="#c98d63", strim="#0f6b3a", snum="#f4d67a", sockt="#0f6b3a", name="CRISTIANO", no=7)
def red(**k): q = dict(RED); q.update(k); q.setdefault("sleeve", q["base"]); return q
KITS = dict(
    cr26=red(base="#a51220", fade="#7a0c18", shorts="#9b111c", sock="#a51220", mark=1),
    cr22=red(base="#efece4", trim="#a51220", num="#f6f3ea", out="#17130f", shorts="#efece4", strim="#a51220", snum="#1d2f27", sock="#efece4", sockt="#0f6b3a", crest=("#a51220", "#efece4"), diag=("#a51220", "#17573a")),
    cr18=red(base="#efece6", trim="#a51220", num="#a51220", out="#a51220", shorts="#efece6", strim="#a51220", snum="#a51220", sock="#efece6", sockt="#a51220", crest=("#a51220", "#efece6")),
    cr16=red(base="#8f1220", fade="#5f0a14", shorts="#8f1220", sock="#0f5a35", sockt="#8f1220"),
    cr14=red(base="#a3131f", hoops="#7f0c17", num="#f2efe6", out="#f2efe6", trim="#7f0c17", shorts="#a3131f", strim="#7f0c17", snum="#f2efe6", sock="#a3131f", sockt="#7f0c17"),
    cr10=red(base="#c4161c", hoop="#14633a", num="#f2efe6", out="#f2efe6", shorts="#f2efe6", strim="#c4161c", snum="#c4161c", sock="#14633a", sockt="#c4161c"),
    cr06=red(base="#7d1420", num="#e6b64c", out="#e6b64c", no=17, shorts="#7d1420", snum="#e6b64c", sock="#7d1420"),
    cr04=red(base="#c21822", num="#f0c65a", out="#f0c65a", no=17, shorts="#12603a", strim="#c21822", snum="#f0c65a", sock="#c21822"),
    cr03=red(base="#c8141e", trim="#f2efe6", num="#f2efe6", out="#f2efe6", shorts="#f4f2ee", strim="#c8141e", snum="#c8141e", sock="#15161a", sockt="#c8141e", crest=("#f0c65a", "#c8141e")),
    rm09=red(base="#f6f6f4", trim="#23262c", num="#1c1f26", out="#1c1f26", no=9, shorts="#f6f6f4", strim="#23262c", snum="#1c1f26", sock="#f6f6f4", sockt="#23262c", crest=("#e2b53c", "#3a57a8")),
    rm13=red(base="#f6f6f4", trim="#e07a1f", num="#2a2d35", out="#2a2d35", shorts="#f6f6f4", strim="#e07a1f", snum="#2a2d35", sock="#f6f6f4", sockt="#e07a1f", crest=("#e2b53c", "#3a57a8")),
    rm18=red(base="#f6f6f4", trim="#2fa39a", num="#1f3350", out="#1f3350", shorts="#f6f6f4", strim="#2fa39a", snum="#1f3350", sock="#f6f6f4", sockt="#2fa39a", crest=("#e2b53c", "#3a57a8")),
    mu22=red(base="#c4121c", trim="#f4f2ee", num="#f4f2ee", out="#f4f2ee", shorts="#f4f2ee", strim="#c4121c", snum="#c4121c", sock="#16171b", sockt="#c4121c", crest=("#f0c65a", "#c4121c")),
    na26=red(base="#f2d21f", trim="#1b2a5c", num="#1b2a5c", out="#1b2a5c", shorts="#1b2a5c", strim="#f2d21f", snum="#f2d21f", sock="#1b2a5c", sockt="#f2d21f", crest=("#1b2a5c", "#f2d21f")),
    boy=red(base="#f2f0ea", stripes="#1b2340", n=5, trim="#f2f0ea", num="#1b2340", out="#1b2340", no="", name="", shorts="#1b2340", strim="#f2f0ea", snum="#1b2340", sock="#f2f0ea", sockt="#1b2340", crest=("#1b2340", "#f2f0ea")),
    leo=dict(base="#8fc4ea", stripes="#f5f5f2", n=7, band="#f5f5f2", trim="#23282f", num="#1b1f26", no=10, name="LEO", crest=("#e9c65c", "#4a86b8"), skin="#e6b48f", sleeve="#8fc4ea", sstripes="#f5f5f2", shorts="#1c2029", strim="#8fc4ea", snum="#f5f5f2", sock="#f1f1ee", sockt="#8fc4ea"),
    d24=dict(base="#f3efdf", trim="#8c1322", num="#8c1322", no=24, crest=("#8c1322", "#f3efdf"), skin="#e2b08a", sleeve="#f3efdf", shorts="#f3efdf", strim="#8c1322", snum="#8c1322", sock="#f3efdf", sockt="#8c1322"),
    d19=dict(base="#f3efdf", trim="#8c1322", num="#8c1322", no=19, crest=("#8c1322", "#f3efdf"), skin="#8f5b3a", sleeve="#f3efdf", shorts="#f3efdf", strim="#8c1322", snum="#8c1322", sock="#f3efdf", sockt="#8c1322"))
CB = dict(brow="#120b08", bw=3.7, skin="#c98d63")
LOOKS = {k: dict(CB) for k in KITS if k[:2] in ("cr", "rm", "mu", "na") or k == "boy"}; LOOKS["cr18"]["goatee"] = 1; LOOKS["boy"]["bw"] = 3.0; LOOKS["cr03"]["bw"] = LOOKS["cr04"]["bw"] = 3.3
LOOKS.update(leo=dict(brow="#5a2f17", bw=3.0, skin="#e6b48f", beard="#7d4524", bstr=.86), d24=dict(brow="#4a2a17", bw=3.0, skin="#e2b08a", beard="#4a2c1a", bstr=.55), d19=dict(brow="#17100c", bw=3.0, skin="#8f5b3a"))
W26 = dict(base="#f3efe4", trim="#8c1322", num="#8c1322", crest=("#8c1322", "#f3efe4"), skin="#e2b08a", sleeve="#f3efe4", shorts="#f3efe4", strim="#8c1322", snum="#8c1322", sock="#f3efe4", sockt="#8c1322")
MAR = dict(base="#c4161f", trim="#0f6b3a", num="#f2efe6", crest=("#f2efe6", "#0f6b3a"), skin="#c08a5e", sleeve="#c4161f", shorts="#0f6b3a", strim="#c4161f", snum="#f2efe6", sock="#c4161f", sockt="#0f6b3a")
def like(k, no, skin, **kw): q = dict(KITS[k] if isinstance(k, str) else k); q.update(no=no, skin=skin, name="", **kw); return q
FW, TN, OL, BR, DK = "#efc4a0", "#dba780", "#c98d63", "#8f5b3a", "#5e3a27"
KITS.update(p8=like("cr26", 8, TN), p17=like("cr26", 17, BR), p25=like("cr26", 25, DK), p3=like("cr26", 3, TN), e16=like(W26, 16, TN), e22=like(W26, 22, FW), e24=like(W26, 24, TN), e19=like(W26, 19, BR), e8=like(W26, 8, TN),
    gk=dict(base="#39c3b4", trim="#0e4f5c", num="#0e2f3c", no=1, crest=("#0e4f5c", "#39c3b4"), skin=TN, sleeve="#39c3b4", shorts="#39c3b4", strim="#0e4f5c", snum="#0e2f3c", sock="#39c3b4", sockt="#0e4f5c"),
    m12=like("rm13", 12, OL), m19=like("rm13", 19, FW), m11=like("rm13", 11, FW), m9=like("rm13", 9, OL), m4=like("rm13", 4, TN),
    a2=like(MAR, 2, OL), a7=like(MAR, 7, TN), a4=like(MAR, 4, OL), a8=like(MAR, 8, OL), a19=like(MAR, 19, BR), q8=like("cr22", 8, TN), q3=like("cr22", 3, BR),
    ref=dict(base="#d9e021", trim="#16181d", num="#16181d", no="", skin=TN, sleeve="#d9e021", shorts="#16181d", strim="#16181d", snum="#16181d", sock="#16181d", sockt="#d9e021", mark=1),
    coach=dict(base="#1b1d24", trim="#1b1d24", num="#f2efe6", no="", skin=OL, sleeve="#1b1d24", shorts="#1b1d24", strim="#1b1d24", snum="#1b1d24", sock="#1b1d24", sockt="#1b1d24", mark=1), photo=dict(base="#2e3440", trim="#e67e22", num="#f2efe6", no="", skin=TN, sleeve="#2e3440", shorts="#39445a", strim="#39445a", snum="#39445a", sock="#39445a", sockt="#39445a", hoop="#e67e22"),
    stew=dict(base="#ef6c1a", trim="#d8dde2", num="#f2efe6", no="", skin=BR, sleeve="#ef6c1a", shorts="#1d2027", strim="#1d2027", snum="#1d2027", sock="#1d2027", sockt="#1d2027", hoop="#d8dde2"), kid=dict(base="#2b6fd6", trim="#f2efe6", num="#f2efe6", no="", skin=FW, sleeve="#2b6fd6", shorts="#17213d", strim="#2b6fd6", snum="#17213d", sock="#f2efe6", sockt="#2b6fd6", mark=1))
_b = lambda skin, brow, beard=None, st=.6, **k: dict(dict(brow=brow, bw=3.0, skin=skin, **(dict(beard=beard, bstr=st) if beard else {})), **k)
LOOKS.update(p8=_b(TN, "#2a1a10", "#2f1e13", .80), p17=_b(BR, "#17100c", "#17100c", .45), p25=_b(DK, "#0f0a08"), p3=_b(TN, "#2a1a10", "#2f1e13", .60), e16=_b(TN, "#23160e", "#2f1e13", .35), e22=_b(FW, "#3b2416"), e24=_b(TN, "#3b2214", "#3b2416", .60), e19=_b(BR, "#17100c"), e8=_b(TN, "#23160e", "#2f1e13", .5), gk=_b(TN, "#23160e", "#2f1e13", .55),
    m12=_b(OL, "#17100c", "#17100c", .30), m19=_b(FW, "#8a6238"), m11=_b(FW, "#4a2f1b", "#4a2f1b", .30), m9=_b(OL, "#17100c", "#17100c", .75), m4=_b(TN, "#3b2416", "#4a2f1b", .70), a2=_b(OL, "#120c08"), a7=_b(TN, "#17100c", "#17100c", .70), a4=_b(OL, "#17100c", "#17100c", .85), a8=_b(OL, "#17100c"), a19=_b(BR, "#120c08"), q8=_b(TN, "#2a1a10", "#2f1e13", .80), q3=_b(BR, "#17100c"),
    ref=_b(TN, "#23160e"), coach=_b(OL, "#17100c", "#17100c", .35), photo=_b(TN, "#23160e", "#3b2416", .5), stew=_b(BR, "#17100c"), kid=_b(FW, "#4a2f1b"))
def kit(n):
    k = KITS[n]; jersey(n + "_jersey", k); sleeve(n + "_sleeve", k); sock(n + "_sock", k); [shorts(f"{n}_shorts{'R' if s > 0 else 'L'}", k, s) for s in (-1, 1)]
def pitch():
    W, H_ = 4096, 2662; a = np.zeros((H_, W, 3), np.float32); c1, c2 = np.array([58, 122, 34.]), np.array([84, 156, 50.]); x = np.arange(W); s = (np.sin(x / W * math.pi * 18) > 0).astype(np.float32); s = np.convolve(s, np.ones(9) / 9, "same"); a[:] = (c1 + (c2 - c1) * s[:, None])[None]
    a *= (.86 + .28 * noise(W, H_, 60, 40, 7))[..., None] * (.93 + .14 * noise(W, H_, 700, 450, 8))[..., None]; im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); w = 14; c = (240, 244, 236); m = 90; cx, cy = W // 2, H_ // 2; k = (W - 2 * m) / 105
    d.rectangle((m, m, W - m, H_ - m), outline=c, width=w); d.line((cx, m, cx, H_ - m), fill=c, width=w); r = 9.15 * k; d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=c, width=w); d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=c)
    for s in (0, 1):
        X = lambda v: m + v * k if s == 0 else W - m - v * k
        for dep, half in ((16.5, 20.15), (5.5, 9.16)): d.rectangle((min(X(0), X(dep)), cy - half * k, max(X(0), X(dep)), cy + half * k), outline=c, width=w)
        d.ellipse((X(11) - 14, cy - 14, X(11) + 14, cy + 14), fill=c); q = (X(11) - r, cy - r, X(11) + r, cy + r); d.arc(q, -53, 53, fill=c, width=w) if s == 0 else d.arc(q, 127, 233, fill=c, width=w)
    im.save(T + "/pitch.png")
if __name__ == "__main__":
    [kit(k) for k in KITS]; pitch(); names = list(E); S = 300; sh = Image.new("RGB", (S * 4, S * 6)); 
    for j, who in enumerate(("cr18", "leo")):
        for i, e in enumerate(names):
            f = face(params(e), LOOKS[who], S); b = Image.new("RGBA", (S, S), rgb(LOOKS[who]["skin"]) + (255,)); b = Image.alpha_composite(b, f); ImageDraw.Draw(b).text((6, 4), e, fill=(0, 0, 0)); sh.paste(b.convert("RGB"), (S * (i % 4), S * (i // 4 + 3 * j)))
    sh.save(H + "/out/faces.jpg"); Image.open(T + "/cr26_jersey.png").resize((1200, 400)).save(H + "/out/jersey.jpg")

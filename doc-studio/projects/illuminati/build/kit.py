"""Illuminati — REF03-style compositing kit (display-space float32 RGB, premultiplied RGBA sprites).
Resolution independent: everything is sized in fractions of H. PREVIEW=0.5 renders 540x960 with identical framing."""
import os, math, json, functools, numpy as np, cv2, cairo

SC = float(os.environ.get("PREVIEW", "1.0"))
FMT = os.environ.get("FMT", "16x9")
if FMT == "16x9":
    W, H = int(round(1920 * SC)), int(round(1080 * SC)); U = H / 1080  # pixel unit (1 at 1080p)
else:
    W, H = int(round(1080 * SC)), int(round(1920 * SC)); U = H / 1920
FPS = 30
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
A = lambda *p: os.path.join(ROOT, "assets", *p)

RED = (0.76, 0.07, 0.12)
RED_L = (0.93, 0.24, 0.22)
OFF = (0.93, 0.91, 0.87)
PAPER = (0.90, 0.87, 0.80)


# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def smooth(u): u = clamp(u); return u * u * (3 - 2 * u)
def eo(u, p=3): u = clamp(u); return 1 - (1 - u) ** p
def ei(u, p=3): u = clamp(u); return u ** p
def eio(u, p=3): u = clamp(u); return 4 * u ** 3 if u < .5 and p == 3 else (1 - (-2 * u + 2) ** 3 / 2 if p == 3 else smooth(u))
def back(u, s=1.6): u = clamp(u); u -= 1; return u * u * ((s + 1) * u + s) + 1
def settle(u):  # REF01/03 measured: fast start, long ease-out (peak ~30%)
    u = clamp(u); return 1 - (1 - u) ** 3.2
def prog(t, a, b, f=smooth): return f((t - a) / (b - a)) if b > a else float(t >= b)
def lerp(a, b, u): return a + (b - a) * u
def llerp(a, b, u): return math.exp(lerp(math.log(a), math.log(b), u))
def env(t, a, b, fi=0.25, fo=0.25):  # in/out envelope
    return clamp((t - a) / fi) * clamp((b - t) / fo) if fo > 0 else clamp((t - a) / fi)


# ---------------------------------------------------------------- images
def load(path, maxside=None):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im.ndim == 2: im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
    if maxside and max(im.shape[:2]) > maxside:
        s = maxside / max(im.shape[:2]); im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    im = im.astype(np.float32) / (65535 if im.dtype == np.uint16 else 255)
    if im.shape[2] == 4: return np.dstack([im[..., 2::-1] * im[..., 3:], im[..., 3:]])
    return im[..., ::-1].copy()


def gray_tone(img, tone=(1.0, 0.94, 0.84), contrast=1.15, gain=1.0):
    l = img[..., :3] @ np.float32([0.299, 0.587, 0.114])
    l = np.clip((l - 0.5) * contrast + 0.5, 0, 1) * gain
    return l[..., None] * np.float32(tone)


def desat(img, s): l = img.mean(2, keepdims=True); return l + (img - l) * s


def place(img, zoom=1.0, x=0.0, y=0.0, roll=0.0, cx=0.5, cy=0.5, fit="cover", size=None, border=cv2.BORDER_REFLECT):
    """Image -> frame. (cx,cy) image point (fractions) lands at frame centre + (x*W, y*H)."""
    w, h = size or (W, H); ih, iw = img.shape[:2]
    s = (max if fit == "cover" else min)(w / iw, h / ih) * zoom
    M = cv2.getRotationMatrix2D((cx * iw, cy * ih), roll, s)
    M[0, 2] += w / 2 + x * w - cx * iw; M[1, 2] += h / 2 + y * h - cy * ih
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=border)


def blit(dst, spr, cx, cy, scale=1.0, rot=0.0, alpha=1.0, anchor=(0.5, 0.5), mask_fn=None):
    """Composite premultiplied RGBA sprite at frame pixel (cx,cy), in place. Only the touched bbox is warped."""
    if alpha <= 0.002 or scale <= 1e-3: return dst
    h, w = spr.shape[:2]; Hh, Ww = dst.shape[:2]
    a = math.radians(rot); c, s = math.cos(a) * scale, math.sin(a) * scale
    ox, oy = anchor[0] * w, anchor[1] * h
    M = np.array([[c, -s, cx - (c * ox - s * oy)], [s, c, cy - (s * ox + c * oy)]], np.float64)
    pts = np.array([[0, 0, 1], [w, 0, 1], [w, h, 1], [0, h, 1]], float) @ M.T
    x0, y0 = max(0, int(pts[:, 0].min()) - 2), max(0, int(pts[:, 1].min()) - 2)
    x1, y1 = min(Ww, int(pts[:, 0].max()) + 3), min(Hh, int(pts[:, 1].max()) + 3)
    if x1 <= x0 or y1 <= y0: return dst
    M2 = M.copy(); M2[0, 2] -= x0; M2[1, 2] -= y0
    lay = cv2.warpAffine(spr, M2, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    if mask_fn is not None: lay = lay * mask_fn(x0, y0, x1, y1)[..., None]
    reg = dst[y0:y1, x0:x1]
    if reg.shape[2] == 4:
        reg[:] = reg * (1 - lay[..., 3:4] * alpha) + lay * alpha
    else:
        reg[:] = reg * (1 - lay[..., 3:4] * alpha) + lay[..., :3] * alpha
    return dst


def shadow_of(spr, sigma, opacity=0.75):
    p = int(sigma * 3) + 2
    a = cv2.copyMakeBorder(spr[..., 3], p, p, p, p, cv2.BORDER_CONSTANT, 0)
    a = cv2.GaussianBlur(a, (0, 0), sigma) * opacity
    return np.dstack([np.zeros_like(a)] * 3 + [a]).astype(np.float32)


def over(dst, lay, op=1.0):
    return dst * (1 - lay[..., 3:4] * op) + lay[..., :3] * op


# ---------------------------------------------------------------- text
@functools.lru_cache(256)
def text(txt, family="Playfair Display", px=60.0, color=OFF, bold=False, italic=False, tracking=0.0, alpha=1.0, vtrim=True):
    """Tight premultiplied RGBA sprite of one line of text (px = font size in pixels)."""
    px = max(4.0, px)
    tmp = cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4); c = cairo.Context(tmp)
    sl = cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL
    wt = cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL
    c.select_font_face(family, sl, wt); c.set_font_size(px)
    adv = [c.text_extents(ch).x_advance for ch in txt]
    fe = c.font_extents()
    tw = sum(adv) + tracking * px * max(0, len(txt) - 1)
    pad = int(px * 0.25) + 2
    w, h = int(tw + 2 * pad + px * 0.2), int(fe[0] + fe[1] + 2 * pad)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); c = cairo.Context(s)
    c.select_font_face(family, sl, wt); c.set_font_size(px); c.set_source_rgba(*color, alpha)
    x = pad
    for ch, a in zip(txt, adv):
        c.move_to(x, pad + fe[0]); c.show_text(ch); x += a + tracking * px
    a = np.ndarray((h, w, 4), np.uint8, s.get_data()).astype(np.float32)[..., [2, 1, 0, 3]] / 255
    ys, xs = np.nonzero(a[..., 3] > 0.004)
    if len(ys) == 0: return a
    if not vtrim: return np.ascontiguousarray(a[:, max(0, xs.min() - 2):xs.max() + 3])
    return np.ascontiguousarray(a[max(0, ys.min() - 2):ys.max() + 3, max(0, xs.min() - 2):xs.max() + 3])


def fit_text(txt, family, width_px, color=OFF, bold=False, italic=False, tracking=0.0):
    spr = text(txt, family, 100.0, color, bold, italic, tracking)
    return text(txt, family, 100.0 * width_px / spr.shape[1], color, bold, italic, tracking)


def glow(spr, sigma, k=0.5, color=None):
    p = int(sigma * 3) + 2
    g = cv2.copyMakeBorder(spr, p, p, p, p, cv2.BORDER_CONSTANT, 0)
    b = cv2.GaussianBlur(g, (0, 0), sigma) * k
    if color is not None: b[..., :3] = b[..., 3:4] * np.float32(color) * k
    return g + b * (1 - g[..., 3:4])


def wipe_mask(k, soft=0.06, direction=0):
    """mask function for blit: left->right reveal of progress k within the sprite's bbox."""
    def f(x0, y0, x1, y1):
        xs = np.linspace(0, 1, x1 - x0, dtype=np.float32)[None, :]
        m = np.clip((k * (1 + soft) - xs) / soft, 0, 1)
        return np.repeat(m, y1 - y0, 0)
    return f


# ---------------------------------------------------------------- noise / ink / smoke
@functools.lru_cache(16)
def fbm(seed, w, h, base=6, octaves=5):
    r = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        n = base * 2 ** o
        g = r.random((max(2, int(n * h / w)) + 1, n + 1)).astype(np.float32)
        out += cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC) * amp; tot += amp; amp *= 0.5
    out /= tot; out = (out - out.min()) / (out.max() - out.min())
    return out


@functools.lru_cache(8)
def ink_field(seed=1, angle=-60):
    n = fbm(seed, W // 2, H // 2, base=5, octaves=6)
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    a = math.radians(angle); g = (xx / W - .5) * math.cos(a) * (W / H) + (yy / H - .5) * math.sin(a)
    g = (g - g.min()) / (g.max() - g.min())
    return g * 0.72 + n * 0.42


def ink_reveal(k, seed=1, angle=-60):
    """REF03 red ink-brush reveal: returns (mask, red_edge) for progress k (0..1)."""
    v = ink_field(seed, angle); th = k * 1.25 - 0.05
    m = np.clip((th - v) / 0.018, 0, 1)
    e = np.clip(1 - np.abs(th - 0.03 - v) / 0.045, 0, 1) * (1 - m * 0.4)
    return m, e


def ink_transition(a, b, k, seed=1, angle=-60, red=0.85):
    if k <= 0: return a
    if k >= 1: return b
    m, e = ink_reveal(k, seed, angle)
    out = a * (1 - m[..., None]) + b * m[..., None]
    rc = np.float32(RED) * 0.9
    return out * (1 - e[..., None] * red) + rc * e[..., None] * red


@functools.lru_cache(4)
def _smoke_tex(seed):
    return fbm(seed, W // 2 + 200, H // 2 + 400, base=4, octaves=6)


def smoke(t, seed=3, speed=(6, -22), dens=0.5, lo=0.45, hi=0.9):
    tex = _smoke_tex(seed); hh, ww = H // 2, W // 2
    ox = int((t * speed[0]) % 200); oy = int((-t * speed[1]) % 400)
    n = tex[oy:oy + hh, ox:ox + ww]
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC)
    return np.clip((n - lo) / (hi - lo), 0, 1) * dens


# ---------------------------------------------------------------- props
def paper_tex():
    return _paper()


@functools.lru_cache(2)
def _paper():
    p = load(A("textures", "Paper005", "Paper005_4K-JPG_Color.jpg"), maxside=max(W, H) * 1.2)
    return np.clip(desat(p, 0.4) * np.float32([1.02, 0.98, 0.9]) * 1.05, 0, 1)


def photo_card(img, width, border=0.045, tone=(1.0, 0.95, 0.86), color=False, aged=0.25, seed=0, contrast=1.12):
    """REF03 archival print: B&W (warm) photo with an off-white paper border, aged edges. Returns RGBA sprite."""
    ih, iw = img.shape[:2]; s = width / iw
    ph = cv2.resize(img[..., :3], (int(width), int(ih * s)), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    ph = (desat(ph, 0.55) * np.float32(tone) * 0.95) if color else gray_tone(ph, tone, contrast)
    b = int(width * border)
    hh, ww = ph.shape[0] + 2 * b, ph.shape[1] + 2 * b
    pt = _paper(); pt = cv2.resize(pt[:min(pt.shape[0], hh * 2), :min(pt.shape[1], ww * 2)], (ww, hh))
    card = pt * 0.35 + np.float32(PAPER) * 0.68
    card[b:b + ph.shape[0], b:b + ph.shape[1]] = ph
    n = fbm(seed + 11, max(8, ww // 4), max(8, hh // 4), base=3, octaves=4); n = cv2.resize(n, (ww, hh))
    yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
    edge = np.minimum(np.minimum(xx, ww - 1 - xx), np.minimum(yy, hh - 1 - yy)) / (0.12 * min(ww, hh))
    card = card * (1 - aged * (1 - np.clip(edge, 0, 1))[..., None] * (0.6 + 0.8 * n[..., None])) * (0.92 + 0.12 * n[..., None])
    return np.dstack([np.clip(card, 0, 1), np.ones((hh, ww), np.float32)]).astype(np.float32)


@functools.lru_cache(64)
def banner(txt, px, sub=None, color=RED, fg=OFF, padx=0.55, pady=0.32, seed=4):
    """Red brush-edged banner with condensed caps text (REF03 name strap)."""
    t = text(txt, "Barlow Condensed", px, fg, True, False, 0.04)
    st = text(sub, "Barlow Condensed", px * 0.52, OFF, True, False, 0.12) if sub else None
    if st is not None:
        sh = shadow_of(st, px * 0.08, 1.0); p = (sh.shape[0] - st.shape[0]) // 2
        sh[p:p + st.shape[0], p:p + st.shape[1]] = _ov4(sh[p:p + st.shape[0], p:p + st.shape[1]], st); st = sh
    w = int(t.shape[1] + 2 * padx * px); h = int(t.shape[0] + 2 * pady * px)
    n = fbm(seed, max(8, w // 3), max(8, h // 3), base=4, octaves=4); n = cv2.resize(n, (w, h))
    xx = np.linspace(0, 1, w)[None, :]; yy = np.linspace(0, 1, h)[:, None]
    ed = np.minimum(np.minimum(xx * w, (1 - xx) * w), np.minimum(yy * h, (1 - yy) * h) * 3) / (0.25 * px)
    a = np.clip(ed + (n - 0.5) * 1.6, 0, 1) * np.clip(0.82 + n * 0.3, 0, 1)
    a = np.clip(a * 1.25, 0, 1).astype(np.float32)
    rgb = np.float32(color)[None, None] * (0.85 + 0.25 * n[..., None])
    spr = np.dstack([rgb * a[..., None], a]).astype(np.float32)
    oy, ox = (h - t.shape[0]) // 2, (w - t.shape[1]) // 2
    spr[oy:oy + t.shape[0], ox:ox + t.shape[1]] = _ov4(spr[oy:oy + t.shape[0], ox:ox + t.shape[1]], t)
    if st is not None:
        out = np.zeros((h + int(st.shape[0] * 1.6), max(w, st.shape[1] + 10), 4), np.float32)
        out[:h, :w] = spr; sx = (w - st.shape[1]) // 2 if st.shape[1] < w else 0
        sy = h + int(st.shape[0] * 0.45)
        out[sy:sy + st.shape[0], sx:sx + st.shape[1]] = _ov4(out[sy:sy + st.shape[0], sx:sx + st.shape[1]], st)
        return out
    return spr


def _ov4(dst, src):
    a = src[..., 3:4]
    return np.dstack([dst[..., :3] * (1 - a) + src[..., :3], dst[..., 3:4] * (1 - a) + a])


@functools.lru_cache(32)
def stamp(txt, px, color=RED, seed=7, box=True, family="Special Elite"):
    """Rubber stamp: rough text in a double box, ink texture with voids."""
    t = text(txt, family, px, (1, 1, 1), False, False, 0.06)
    pad = int(px * 0.38); lw = max(2, int(px * 0.07))
    h, w = t.shape[0] + 2 * pad, t.shape[1] + 2 * pad
    a = np.zeros((h, w), np.float32)
    a[pad:pad + t.shape[0], pad:pad + t.shape[1]] = t[..., 3]
    if box:
        cv2.rectangle(a, (lw, lw), (w - 1 - lw, h - 1 - lw), 1.0, lw)
        cv2.rectangle(a, (lw * 3, lw * 3), (w - 1 - lw * 3, h - 1 - lw * 3), 1.0, max(1, lw // 2))
    n = fbm(seed, max(8, w // 2), max(8, h // 2), base=8, octaves=4); n = cv2.resize(n, (w, h))
    r = np.random.default_rng(seed).random((h, w)).astype(np.float32)
    a = a * np.clip((n - 0.18) * 3, 0, 1) * (r > 0.08) * 0.92
    a = cv2.GaussianBlur(a, (0, 0), 0.6)
    return np.dstack([np.float32(color)[None, None] * a[..., None], a]).astype(np.float32)


def slam(t, t0, dur=0.16, s0=1.7):
    """Stamp/word slam: returns (scale, alpha)."""
    u = clamp((t - t0) / dur)
    if t < t0: return 0.0, 0.0
    return 1 + (s0 - 1) * (1 - u) ** 2, min(1.0, u * 3)


def drop(t, t0, dur=0.5, rot0=0.0, h0=0.22):
    """Photo dropped onto a table: returns (scale, rot, alpha, shadow_offset_frac, shadow_sigma_frac)."""
    if t < t0: return None
    u = clamp((t - t0) / dur); e = back(u, 1.2)
    sc = 1 + h0 * (1 - e)
    return sc, rot0 + 5 * (1 - eo(u)), min(1, u * 5), 0.012 + 0.05 * (1 - e), 0.012 + 0.03 * (1 - e)


def put_card(f, spr, cx, cy, t, t0, rot=0.0, scale=1.0, dur=0.5, h0=0.22, sh_op=0.8, alpha=1.0):
    d = drop(t, t0, dur, rot, h0)
    if d is None: return f
    sc, r, al, so, ss = d
    sh = _shadow_cached(id(spr), spr, int(ss * H / 2) * 2 + 2)
    blit(f, sh, cx + so * H * 0.4, cy + so * H, sc * scale, r, al * sh_op * alpha)
    return blit(f, spr, cx, cy, sc * scale, r, al * alpha)


_SH = {}
def _shadow_cached(key, spr, sig):
    k = (key, sig)
    if k not in _SH: _SH[k] = shadow_of(spr, max(2, sig * 0.5))
    return _SH[k]


# ---------------------------------------------------------------- grade / post
@functools.lru_cache(2)
def _vig(strength):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx / W - .5) * 1.0) ** 2 + ((yy / H - .5) * 0.75) ** 2) / 0.62
    return (1 - strength * np.clip(d, 0, 1) ** 2.2)[..., None].astype(np.float32)


@functools.lru_cache(1)
def _grain_bank():
    r = np.random.default_rng(5)
    return [cv2.GaussianBlur(r.standard_normal((H, W)).astype(np.float32), (0, 0), 0.75 * max(1, U * 1.3)) for _ in range(12)]


def post(f, t, vig=0.38, grain=0.032):
    f = f * _vig(vig)
    f = np.clip(f, 0, None); f = np.where(f > 0.85, 0.85 + (1 - np.exp(-(f - 0.85) / 0.15)) * 0.15, f)  # soft clip
    g = _grain_bank()[int(t * FPS) % 12]
    f = f + g[..., None] * grain * (0.35 + f.mean(2, keepdims=True))
    return np.clip(f, 0, 1)


def to8(f): return (np.clip(f, 0, 1) * 255 + 0.5).astype(np.uint8)

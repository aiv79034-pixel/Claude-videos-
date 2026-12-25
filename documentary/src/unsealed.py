"""UNSEALED — reusable documentary theme for vertical (9:16) archival shorts.

Every episode uses the same identity:
  * Palette: archival black, paper off-white, ONE signal red (claims / redaction / brand line).
  * Fonts:  Bebas Neue (titles, big statements) · Courier Prime (case-file labels, dates, sources, stamps)
            · Inter Display Bold (captions).
  * Devices: archive window (footage framed with source label + timecode over a blurred ambient copy),
            full-bleed Ken Burns stills, typewriter reveals, CLAIM / EVIDENCE stamps, redaction-bar reveals,
            film treatment (gate weave, flicker, dust, grain), white/amber flash-frame cuts, case-file title card,
            end slate. Labels always state the TRUE source and date of the archival material.
All drawing is resolution independent (fractions of W, H). Frames are linear-light float32 (engine.img).
"""
import os, sys, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "..", "cinematic-storytelling", "src"))
from engine.core import W, H, SCALE, clamp, prog, lerp, ease_out, ease_in_out  # noqa: E402
from engine import img as I  # noqa: E402

FONT = {
    "title": os.path.join(ROOT, "assets", "fonts", "BebasNeue-Regular.ttf"),
    "type": os.path.join(ROOT, "assets", "fonts", "CourierPrime-Regular.ttf"),
    "typeb": os.path.join(ROOT, "assets", "fonts", "CourierPrime-Bold.ttf"),
    "cap": os.path.join(ROOT, "..", "cinematic-storytelling", "assets", "fonts", "InterDisplay-Bold.otf"),
}
PAPER = (237, 230, 214)
RED = (215, 38, 61)
BLACK = (10, 10, 10)
S = W / 1080.0  # layout unit: 1 px at 1080 wide


@lru_cache(64)
def font(key, px):
    return ImageFont.truetype(FONT[key], max(6, int(round(px))))


def _layer_from_pil(im):
    a = np.asarray(im).astype(np.float32) / 255
    rgb = I.srgb_to_lin(a[..., :3]); al = a[..., 3:4]
    return np.dstack([rgb * al, al]).astype(np.float32)


def canvas():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


# ------------------------------------------------------------------ film treatment
_DUST = None


def film(img, t, weave=1.0, flicker=0.035, dust=0.6, grain=0.035, seed=0):
    """Archival film look: sub-pixel gate weave, exposure flicker, sparse dust/hairs, heavy grain."""
    r = np.random.default_rng(int(t * 24) + seed * 1000)
    if weave > 0:
        dx, dy = r.normal(0, 0.6 * S * weave), r.normal(0, 0.9 * S * weave)
        img = cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (img.shape[1], img.shape[0]), borderMode=cv2.BORDER_REFLECT101)
    img = img * (1 + r.normal(0, flicker))
    if dust > 0 and r.random() < 0.55 * dust:
        h, w = img.shape[:2]; m = np.zeros((h, w), np.float32)
        for _ in range(r.integers(1, 5)):
            x, y = int(r.random() * w), int(r.random() * h)
            if r.random() < 0.7: cv2.circle(m, (x, y), int(r.integers(1, 4) * S), 1.0, -1, cv2.LINE_AA)
            else:
                pts = np.cumsum(r.normal(0, 4 * S, (8, 2)), 0).astype(np.int32) + [x, y]
                cv2.polylines(m, [pts], False, 1.0, max(1, int(S)), cv2.LINE_AA)
        m = cv2.GaussianBlur(m, (0, 0), 0.8)
        img = img * (1 - m[..., None] * 0.85) if r.random() < 0.5 else img + m[..., None] * 0.5
    return I.grain(img, t, grain)


def archival_grade(img, warmth=0.03, fade=0.025, sat=0.88, contrast=1.08):
    return I.grade(img, lift=(fade, fade * 0.95, fade * 0.85), gain=(1 + warmth, 1.0, 1 - warmth), sat=sat, contrast=contrast)


# ------------------------------------------------------------------ backgrounds
_BG = {}


def backdrop(t):
    """Near-black paper with a faint grain texture and vignette (static texture, animated grain)."""
    if (W, H) not in _BG:
        r = np.random.default_rng(3)
        n = cv2.GaussianBlur(r.standard_normal((H // 3, W // 3)).astype(np.float32), (0, 0), 2.0)
        n = cv2.resize(n, (W, H)) * 0.006
        base = np.full((H, W, 3), 0.0045, np.float32) + n[..., None]
        _BG[(W, H)] = I.vignette(base, 0.5, 0.7)
    return _BG[(W, H)].copy()


# ------------------------------------------------------------------ archive window
def crop_content(f, aspect=4 / 3):
    """Crop pillarboxed 4:3 content out of a 16:9 frame (resource reels are 4:3 inside 16:9)."""
    h, w = f.shape[:2]; cw = int(h * aspect)
    if cw >= w: return f
    x0 = (w - cw) // 2
    return f[:, x0:x0 + cw]


def archive_window(src, t, cy=0.42, width=0.90, label=None, sub=None, tc_start=None, zoom=1.0, pan=(0, 0), ambient=True,
                   intro=None):
    """Footage `src` (linear RGB) presented in a framed window. label: source line (Courier, top-left);
    sub: date/location (Courier, top-right); tc_start: running timecode bottom-right.
    intro=(t0, dur): window scales/fades in from 96% with a quick flash at t0."""
    out = backdrop(t)
    h0, w0 = src.shape[:2]; ww = int(W * width); wh = int(ww * h0 / w0)
    x0 = (W - ww) // 2; y0 = int(H * cy - wh / 2)
    k = 1.0
    if intro: k = ease_out(clamp((t - intro[0]) / intro[1]), 3)
    if ambient:  # blurred enlarged copy behind (fills the vertical frame with the footage's own light)
        amb = I.place(src, zoom=1.0)
        amb = I.fast_blur(amb, 60 * S) * 0.22
        out = out + amb * k
    sc = 0.96 + 0.04 * k
    inner = I.place(src, zoom=zoom, x=pan[0], y=pan[1], size=(ww, wh))
    inner = cv2.resize(inner, (int(ww * sc), int(wh * sc)), interpolation=cv2.INTER_AREA)
    ih, iw = inner.shape[:2]; xi, yi = (W - iw) // 2, int(H * cy - ih / 2)
    # drop shadow + 1px paper border
    sh = np.zeros((H, W), np.float32); sh[yi:yi + ih, xi:xi + iw] = 1
    out = out * (1 - I.fast_blur(sh, 18 * S)[..., None] * 0.6 * k)
    region = out[yi:yi + ih, xi:xi + iw]
    out[yi:yi + ih, xi:xi + iw] = region * (1 - k) + inner * k
    b = max(1, int(1.5 * S)); col = I.srgb_to_lin(np.float32(PAPER) / 255) * 0.55 * k
    out[yi - b:yi, xi - b:xi + iw + b] = col; out[yi + ih:yi + ih + b, xi - b:xi + iw + b] = col
    out[yi:yi + ih, xi - b:xi] = col; out[yi:yi + ih, xi + iw:xi + iw + b] = col
    # labels
    c = canvas(); d = ImageDraw.Draw(c); f = font("type", 25 * S); a = int(230 * k)
    if label: d.text((xi, yi - 38 * S), label, font=f, fill=PAPER + (a,))
    if sub:
        tw = d.textlength(sub, font=f); d.text((xi + iw - tw, yi - 38 * S), sub, font=f, fill=PAPER + (int(a * 0.75),))
    if tc_start is not None:
        tt = tc_start + t; tc = f"{int(tt // 3600):02d}:{int(tt // 60 % 60):02d}:{int(tt % 60):02d}:{int(tt * 24 % 24):02d}"
        tw = d.textlength(tc, font=f); d.text((xi + iw - tw, yi + ih + 12 * S), tc, font=f, fill=PAPER + (int(a * 0.6),))
        d.ellipse((xi, yi + ih + 20 * S, xi + 12 * S, yi + ih + 32 * S), fill=RED + (int(a * (0.5 + 0.5 * (int(t * 2) % 2))),))
        d.text((xi + 20 * S, yi + ih + 12 * S), "ARCHIVE", font=f, fill=PAPER + (int(a * 0.6),))
    return I.over(out, _layer_from_pil(c)), (xi, yi, iw, ih)


# ------------------------------------------------------------------ text devices
def typewriter(text, t, t0, x, y, size=34, key="type", color=PAPER, cps=26, cursor=True, align="left", alpha=1.0, t_out=None):
    """Characters appear at `cps` chars/second from t0, with a blinking block cursor."""
    if t < t0: return None
    n = int((t - t0) * cps); s = text[:n]
    fade = 1.0 if t_out is None else 1 - clamp((t - t_out) / 0.25)
    if fade <= 0: return None
    c = canvas(); d = ImageDraw.Draw(c); f = font(key, size * S)
    px = W * x; tw = d.textlength(text, font=f)
    if align == "center": px -= tw / 2
    d.text((px, H * y), s, font=f, fill=tuple(color) + (int(255 * alpha * fade),))
    if cursor and (n < len(text) or int(t * 2.5) % 2 == 0):
        cx = px + d.textlength(s, font=f) + 3 * S
        d.rectangle((cx, H * y + size * S * 0.12, cx + size * S * 0.55, H * y + size * S * 1.02), fill=tuple(color) + (int(200 * alpha * fade),))
    return _layer_from_pil(c)


def stamp(text, t, t0, x, y, size=46, color=RED, rot=-7, t_out=None, number=None):
    """Rubber-stamp box that slams in (scale 1.6 -> 1 in 0.12 s) with ink texture."""
    if t < t0: return None
    k = clamp((t - t0) / 0.12); s = 1.6 - 0.6 * ease_out(k, 3)
    fade = 1.0 if t_out is None else 1 - clamp((t - t_out) / 0.2)
    if fade <= 0: return None
    f = font("typeb", size * S); label = text if number is None else f"{number}  {text}"
    tw = f.getlength(label); pad = 18 * S
    bw, bh = int(tw + pad * 2), int(size * S * 1.45 + pad)
    im = Image.new("RGBA", (bw + 12, bh + 12), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle((6, 6, bw + 6, bh + 6), outline=tuple(color) + (255,), width=max(2, int(5 * S)))
    d.text((6 + pad, 6 + pad * 0.55), label, font=f, fill=tuple(color) + (255,))
    a = np.asarray(im).astype(np.float32)
    r = np.random.default_rng(len(text)); ink = np.clip(0.75 + 0.25 * cv2.GaussianBlur(r.random(a.shape[:2]).astype(np.float32), (0, 0), 1.2) * 1.6, 0, 1)
    a[..., 3] *= ink
    im = Image.fromarray(a.astype(np.uint8)).rotate(rot, resample=Image.BICUBIC, expand=True)
    im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BICUBIC)
    c = canvas(); c.alpha_composite(im, (int(W * x - im.width / 2), int(H * y - im.height / 2)))
    lay = _layer_from_pil(c); lay *= fade * min(1, k * 3)
    return lay


def statement(text, t, t0, y=0.5, size=120, color=PAPER, key="title", t_out=None, redact=False, tracking=0.02, accent_word=None):
    """Big Bebas statement. redact=True: black censor bars slide off word by word to reveal it."""
    if t < t0: return None
    fade = 1.0 if t_out is None else 1 - clamp((t - t_out) / 0.25)
    if fade <= 0: return None
    f = font(key, size * S); words = text.split(" "); sp = f.getlength(" ")
    widths = [f.getlength(w) + tracking * size * S * len(w) for w in words]
    total = sum(widths) + sp * (len(words) - 1)
    lines, cur, cw = [], [], 0  # wrap to 88% width
    for w, wd in zip(words, widths):
        if cur and cw + sp + wd > W * 0.88: lines.append(cur); cur, cw = [], 0
        cur.append((w, wd)); cw += wd + (sp if cur[:-1] else 0)
    lines.append(cur)
    c = canvas(); d = ImageDraw.Draw(c); lh = size * S * 0.98
    y0 = H * y - lh * len(lines) / 2; wi = 0
    for li, line in enumerate(lines):
        lw = sum(wd for _, wd in line) + sp * (len(line) - 1); x = (W - lw) / 2; yy = y0 + li * lh
        for w, wd in line:
            k = ease_out(clamp((t - t0 - 0.06 * wi) / 0.18), 3) if not redact else 1.0
            col = RED if (accent_word and w.strip(".,?!").upper() == accent_word.upper()) else color
            xx = x
            for ch in w:
                d.text((xx, yy + (1 - k) * 20 * S), ch, font=f, fill=tuple(col) + (int(255 * fade * k),)); xx += f.getlength(ch) + tracking * size * S
            if redact:  # bar retracts to the right
                u = ease_in_out(clamp((t - t0 - 0.12 * wi) / 0.22), 3)
                d.rectangle((x + wd * u - 4 * S, yy + lh * 0.04, x + wd + 6 * S, yy + lh * 0.86), fill=(8, 8, 8, int(255 * fade)))
            x += wd + sp; wi += 1
    return _layer_from_pil(c)


def title_card(t, t0, series="UNSEALED", case="CASE 001", name="THE MOON LANDING", t_out=None):
    """Series identity: red rule draws on, series name tracks in, case line typed underneath."""
    if t < t0: return []
    fade = 1.0 if t_out is None else 1 - clamp((t - t_out) / 0.3)
    if fade <= 0: return []
    c = canvas(); d = ImageDraw.Draw(c)
    k = ease_out(clamp((t - t0) / 0.5), 3)
    f = font("title", 190 * S); tr = lerp(0.35, 0.08, k) * 190 * S
    ws = [f.getlength(ch) for ch in series]; tw = sum(ws) + tr * (len(series) - 1); x = (W - tw) / 2; y = H * 0.40
    for ch, wd in zip(series, ws):
        d.text((x, y), ch, font=f, fill=PAPER + (int(255 * k * fade),)); x += wd + tr
    rl = ease_in_out(clamp((t - t0 - 0.1) / 0.45), 3) * W * 0.5
    d.rectangle((W / 2 - rl / 2, y + 205 * S, W / 2 + rl / 2, y + 211 * S), fill=RED + (int(255 * fade),))
    out = [_layer_from_pil(c)]
    out.append(typewriter(f"{case}  ·  {name}", t, t0 + 0.35, 0.5, (y + 235 * S) / H, size=34, align="center", cps=40, alpha=fade, cursor=False))
    return out


def brand_bug(t, alpha=0.75):
    """Small persistent series mark (top-left), like a channel/series identifier."""
    c = canvas(); d = ImageDraw.Draw(c); f = font("title", 40 * S)
    d.rectangle((44 * S, 92 * S, 50 * S, 132 * S), fill=RED + (int(255 * alpha),))
    d.text((60 * S, 88 * S), "UNSEALED", font=f, fill=PAPER + (int(255 * alpha),))
    return _layer_from_pil(c)


# ------------------------------------------------------------------ transitions
def flash(img, t, t_cut, dur=0.10, color=(1.0, 0.97, 0.9), strength=1.6):
    """Film flash-frame across a cut (peaks at t_cut)."""
    k = math.exp(-((t - t_cut) / (dur * 0.5)) ** 2)
    if k < 0.01: return img
    return img * (1 - 0.3 * k) + np.float32(color) * strength * k


def burn(img, t, t_cut, dur=0.3):
    """Amber film-burn bloom from one edge (for chapter changes)."""
    k = math.exp(-((t - t_cut) / (dur * 0.5)) ** 2)
    if k < 0.01: return img
    h, w = img.shape[:2]; x = np.linspace(0, 1, w, dtype=np.float32)[None, :]; y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    m = np.clip(1.4 - np.sqrt((x - 1.05) ** 2 * 3 + (y - 0.3) ** 2), 0, 1) ** 2
    return img + m[..., None] * np.float32([1.0, 0.55, 0.2]) * 2.5 * k


def dip(img, t, t_cut, dur=0.25):
    k = 1 - clamp(abs(t - t_cut) / (dur / 2))
    return img * (1 - k)

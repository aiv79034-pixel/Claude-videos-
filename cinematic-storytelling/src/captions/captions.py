"""Word-synced captions and integrated cinematic typography.

Captions: words are grouped into short chunks (max 2 lines, ~18 chars per line) broken at punctuation and pauses.
A chunk enters with a short rise + un-blur; words not yet spoken sit at 45% opacity, spoken words at 100%,
accent words turn muted amber as they are spoken. Placement: centred at CAPTION_Y of frame height, inside safe width.
All drawing is done with PIL in display space, returned as linear premultiplied RGBA.
"""
import json, re, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from functools import lru_cache
from engine.core import W, H, SCALE, P, clamp, ease_out, prog
from engine import img as I

FONT_BOLD = P("assets", "fonts", "InterDisplay-Bold.otf")
FONT_SEMI = P("assets", "fonts", "InterDisplay-SemiBold.otf")
FONT_MED = P("assets", "fonts", "InterDisplay-Medium.otf")
WHITE = (242, 238, 230)
AMBER = (232, 177, 90)
TEAL = (120, 200, 205)
CAPTION_Y = 0.655
SAFE_W = 0.80


@lru_cache(64)
def font(path, px):
    return ImageFont.truetype(path, max(6, int(px)))


def chunk_by_phrases(words, phrases, max_chars=20):
    """Use an explicit phrase plan (list of strings whose words, in order, cover the narration)."""
    out, i = [], 0
    for ph in phrases:
        n = len(ph.split()); idx = list(range(i, i + n)); i += n
        L = lambda ids: len(" ".join(words[k]["w"] for k in ids))
        if L(idx) <= max_chars or n < 2:
            lines = [idx]
        else:  # balanced split: minimise the longer line
            k = min(range(1, n), key=lambda k: (max(L(idx[:k]), L(idx[k:])), -k))
            lines = [idx[:k], idx[k:]]
        out.append(dict(idx=idx, lines=lines, t0=words[idx[0]]["start"]))
    assert i == len(words), f"phrase plan covers {i} words, narration has {len(words)}"
    for a, b in zip(out, out[1:]):
        a["t1"] = min(b["t0"], words[a["idx"][-1]]["end"] + 0.55)
    out[-1]["t1"] = words[out[-1]["idx"][-1]]["end"] + 0.6
    return out


def chunk_words(words, max_chars=17, max_lines=2, pause=0.28):
    """Group aligned words into caption chunks -> list of dict(words=[...], lines=[[idx...]], t0, t1)."""
    chunks, cur = [], []

    def flush():
        if cur: chunks.append(cur.copy()); cur.clear()

    for i, w in enumerate(words):
        if cur:
            gap = w["start"] - words[i - 1]["end"]
            text_len = len(" ".join(words[j]["w"] for j in cur + [i]))
            if gap > pause or text_len > max_chars * max_lines or re.search(r"[.?!…]$", words[i - 1]["w"]):
                flush()
        cur.append(i)
        if re.search(r"[,]$", w["w"]) and len(" ".join(words[j]["w"] for j in cur)) > max_chars: flush()
    flush()
    out = []
    for c in chunks:
        lines, line = [], []
        for j in c:
            if line and len(" ".join(words[k]["w"] for k in line + [j])) > max_chars:
                lines.append(line); line = []
            line.append(j)
        lines.append(line)
        if len(lines) > max_lines:  # rebalance into 2 lines
            flat = [j for l in lines for j in l]; half = (len(flat) + 1) // 2; lines = [flat[:half], flat[half:]]
        out.append(dict(idx=c, lines=lines, t0=words[c[0]]["start"]))
    for a, b in zip(out, out[1:]):
        a["t1"] = min(b["t0"], words[a["idx"][-1]]["end"] + 0.55)
    out[-1]["t1"] = words[out[-1]["idx"][-1]]["end"] + 0.6
    return out


class Captions:
    def __init__(self, words_json, accents=(), hidden=(), size_px=86, y=CAPTION_Y, style_overrides=None, phrases=None):
        """accents: words (lowercase, no punctuation) highlighted in amber. hidden: list of (t0, t1) intervals where
        captions are suppressed because integrated typography carries the line (e.g. the final question)."""
        self.words = json.load(open(words_json))
        self.chunks = chunk_by_phrases(self.words, json.load(open(phrases))) if phrases else chunk_words(self.words)
        self.acc = set(accents); self.hidden = hidden; self.size = size_px * SCALE; self.y = y
        self.over = style_overrides or {}

    def _norm(self, w):
        return re.sub(r"[^a-z']", "", w.lower())

    def layer(self, t):
        """Linear premultiplied RGBA caption overlay for time t, or None."""
        if any(a <= t < b for a, b in self.hidden): return None
        ch = next((c for c in self.chunks if c["t0"] - 0.06 <= t < c["t1"]), None)
        if ch is None: return None
        y_frac = self.over.get(ch["idx"][0], {}).get("y", self.y)
        f = font(FONT_BOLD, self.size); lh = self.size * 1.18; space = f.getlength(" ")
        canvas = Image.new("RGBA", (W, int(lh * 2.6 + 80 * SCALE)), (0, 0, 0, 0)); d = ImageDraw.Draw(canvas)
        k_in = ease_out(clamp((t - ch["t0"] + 0.06) / 0.20), 3)
        k_out = 1 - clamp((t - (ch["t1"] - 0.10)) / 0.10)
        top = 40 * SCALE
        for li, line in enumerate(ch["lines"]):
            texts = [self.words[j]["w"] for j in line]
            widths = [f.getlength(s) for s in texts]
            x = (W - (sum(widths) + space * (len(texts) - 1))) / 2
            yy = top + li * lh
            for j, s, wd in zip(line, texts, widths):
                w = self.words[j]; spoken = clamp((t - w["start"] + 0.04) / 0.10)
                accent = self._norm(s) in self.acc
                col = tuple(int(a + (b - a) * spoken) for a, b in zip(WHITE, AMBER)) if accent else WHITE
                alpha = (0.45 + 0.55 * spoken) * k_in * k_out
                d.text((x, yy), s, font=f, fill=col + (int(255 * alpha),))
                x += wd + space
        # soft shadow for readability over any background (no hard outline)
        a = np.asarray(canvas).astype(np.float32) / 255
        sh = cv2.GaussianBlur(a[..., 3], (0, 0), 9 * SCALE) * 0.55 + cv2.GaussianBlur(a[..., 3], (0, 0), 2.5 * SCALE) * 0.35
        rise = (1 - k_in) * 22 * SCALE
        y0 = int(H * y_frac - canvas.height / 2 + rise)
        return _to_layer(a, sh, y0, blur=(1 - k_in) * 6 * SCALE)


def _to_layer(a, shadow, y0, blur=0.0):
    if blur > 0.4:
        a = cv2.GaussianBlur(a, (0, 0), blur)
    rgb = I.srgb_to_lin(a[..., :3]); al = a[..., 3]
    ch, cw = al.shape
    full = np.zeros((H, W, 4), np.float32)
    ys, ye = max(0, y0), min(H, y0 + ch)
    if ye <= ys: return full
    s0 = ys - y0
    sh = np.clip(shadow[s0:s0 + ye - ys], 0, 1)
    tot = np.clip(al[s0:s0 + ye - ys] + sh * (1 - al[s0:s0 + ye - ys]), 0, 1)
    full[ys:ye, :, :3] = rgb[s0:s0 + ye - ys] * al[s0:s0 + ye - ys, :, None]
    full[ys:ye, :, 3] = tot
    return full


def title(text, t, t_in, t_out=None, y=0.5, size=64, font_path=FONT_SEMI, color=WHITE, tracking=0.18, track_from=0.45,
          opacity=1.0, glow=0.0, x=0.5, dur_in=0.6, dur_out=0.35, shadow=0.5):
    """Integrated typography: letters tracked out (wide spacing) that settle while fading in; optional soft glow.
    Returns linear premultiplied RGBA or None."""
    if t < t_in or (t_out is not None and t > t_out + dur_out): return None
    k = ease_out(clamp((t - t_in) / dur_in), 3)
    if t_out is not None: k *= 1 - clamp((t - t_out) / dur_out)
    if k <= 0.001: return None
    f = font(font_path, size * SCALE)
    tr = (tracking + (track_from - tracking) * (1 - ease_out(clamp((t - t_in) / (dur_in * 1.6)), 3))) * size * SCALE
    widths = [f.getlength(c) for c in text]; total = sum(widths) + tr * (len(text) - 1)
    hpx = int(size * SCALE * 2.2); canvas = Image.new("RGBA", (W, hpx), (0, 0, 0, 0)); d = ImageDraw.Draw(canvas)
    cx = W * x - total / 2; base = hpx * 0.25
    for c, wd in zip(text, widths):
        d.text((cx, base), c, font=f, fill=tuple(color) + (int(255 * k * opacity),)); cx += wd + tr
    a = np.asarray(canvas).astype(np.float32) / 255
    sh = cv2.GaussianBlur(a[..., 3], (0, 0), 7 * SCALE) * shadow
    lay = _to_layer(a, sh, int(H * y - hpx / 2), blur=(1 - k) * 3 * SCALE)
    if glow > 0:
        g = cv2.GaussianBlur(lay[..., :3], (0, 0), 14 * SCALE) * glow
        lay[..., :3] += g; lay[..., 3] = np.clip(lay[..., 3] + I.luma(g), 0, 1)
    return lay

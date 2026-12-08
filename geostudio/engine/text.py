"""Typography (measured on the references).

* Narration captions: white Roboto Bold, ~4.6 % of frame width, centred at 80.3 % of
  height, soft dark shadow, no plate; 2-4 word chunks, 3-frame fade in, hard swap.
* Speech labels: white Fredoka Bold with black outline + a thin white pointer line.
* Map labels / counters: Playfair Display (serif), white with soft shadow.
"""
import functools
import os
import re

import cv2
import numpy as np
import skia

from . import config as C


@functools.lru_cache(maxsize=16)
def typeface(name):
    return skia.Typeface.MakeFromFile(os.path.join(C.FONTS, name))


def _text_layer(W, H, draw):
    arr = np.zeros((H, W, 4), np.uint8)
    surf = skia.Surface(arr, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)
    draw(surf.getCanvas())
    return surf.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)


def over(dst, rgba, opacity=1.0):
    a = rgba[..., 3:4].astype(np.float32) / 255.0 * opacity
    return dst * (1 - a) + rgba[..., :3].astype(np.float32) * a


def shadow(dst, rgba, blur, strength=0.6, dy=0):
    a = cv2.GaussianBlur(rgba[..., 3].astype(np.float32) / 255.0, (0, 0), blur)
    if dy:
        a = np.roll(a, dy, 0)
    return dst * (1 - np.clip(a * strength, 0, 1))[..., None]


def chunk_captions(words, max_words=4, max_chars=18):
    """words: [[start, end, word, line]] -> [[start, end, text]] in 2-4 word chunks."""
    chunks, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        text = " ".join(x[2] for x in cur)
        nxt = words[i + 1] if i + 1 < len(words) else None
        brk = (len(cur) >= max_words or len(text) >= max_chars or re.search(r"[.!?,;:]$", w[2])
               or nxt is None or nxt[3] != w[3] or (nxt[0] - w[1]) > 0.35)
        if brk and (len(cur) >= 2 or re.search(r"[.!?,]$", w[2]) or nxt is None or nxt[3] != w[3]):
            chunks.append([cur[0][0], cur[-1][1], text])
            cur = []
    if cur:
        chunks.append([cur[0][0], cur[-1][1], " ".join(x[2] for x in cur)])
    # each chunk stays until the next starts (no flicker), unless a long pause follows
    for a, b in zip(chunks, chunks[1:]):
        a[1] = b[0] if b[0] - a[1] < 0.6 else a[1] + 0.25
    return chunks


class Captions:
    def __init__(self, chunks, W, H):
        self.chunks, self.W, self.H = chunks, W, H
        self.size = C.CAPTION_SIZE_FRAC * W
        self.font = skia.Font(typeface("Roboto-Bold.ttf"), self.size)
        self._cache = {}

    def _layer(self, text):
        if text not in self._cache:
            W, H = self.W, self.H
            y = C.CAPTION_Y_FRAC * H + self.size * 0.35

            def draw(cv):
                w = self.font.measureText(text)
                cv.drawString(text, (W - w) / 2, y, self.font, skia.Paint(AntiAlias=True, Color=skia.ColorWHITE))
            self._cache[text] = _text_layer(W, H, draw)
        return self._cache[text]

    def draw(self, img, t):
        for s, e, text in self.chunks:
            if s - 0.03 <= t < e:
                op = min(1.0, (t - (s - 0.03)) / 0.1)
                L = self._layer(text)
                img = shadow(img, L, self.size * 0.12, 0.75, dy=int(self.size * 0.05))
                return over(img, L, op)
        return img


def speech_label(text, size, pointer=True):
    """White heavy rounded text, black outline, short white pointer line below. RGBA sprite."""
    font = skia.Font(typeface("Fredoka-Bold.ttf"), size)
    w = font.measureText(text)
    pad = int(size * 0.6)
    Wd, Hd = int(w + 2 * pad), int(size * 2.4)
    base = size * 1.1

    def draw(cv):
        st = skia.Paint(AntiAlias=True, Color=skia.Color(20, 20, 24), Style=skia.Paint.kStroke_Style,
                        StrokeWidth=size * 0.2, StrokeJoin=skia.Paint.kRound_Join)
        cv.drawString(text, pad, base + pad * 0.2, font, st)
        cv.drawString(text, pad, base + pad * 0.2, font, skia.Paint(AntiAlias=True, Color=skia.ColorWHITE))
        if pointer:
            p = skia.Paint(AntiAlias=True, Color=skia.ColorWHITE, Style=skia.Paint.kStroke_Style, StrokeWidth=size * 0.09,
                           StrokeCap=skia.Paint.kRound_Cap)
            cv.drawLine(Wd / 2, base + size * 0.55, Wd / 2 + size * 0.15, Hd - size * 0.1, p)
    return _text_layer(Wd, Hd, draw)


def serif_label(text, size, italic=False, color=(255, 255, 255)):
    font = skia.Font(typeface("Playfair-Bold.ttf"), size)
    if italic:
        font.setSkewX(-0.2)
    w = font.measureText(text)
    pad = int(size * 0.5)
    Wd, Hd = int(w + 2 * pad), int(size * 1.8)

    def draw(cv):
        sh = skia.Paint(AntiAlias=True, Color=skia.Color(0, 0, 0, 150),
                        MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, size * 0.08))
        cv.drawString(text, pad + size * 0.03, size * 1.25 + size * 0.05, font, sh)
        cv.drawString(text, pad, size * 1.25, font, skia.Paint(AntiAlias=True, Color=skia.Color(*color)))
    return _text_layer(Wd, Hd, draw)


def counter_block(value_text, unit_text, title_text, W, H, y_frac=0.085):
    """Reference r3 style: small caps title, big serif number, small unit line, top-centre."""
    def draw(cv):
        big = skia.Font(typeface("Playfair-Black.ttf"), W * 0.105)
        small = skia.Font(typeface("Playfair-Bold.ttf"), W * 0.038)
        tiny = skia.Font(typeface("Playfair-Bold.ttf"), W * 0.034)
        sh = skia.Paint(AntiAlias=True, Color=skia.Color(0, 0, 0, 160),
                        MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, W * 0.006))
        white = skia.Paint(AntiAlias=True, Color=skia.ColorWHITE)
        y = y_frac * H
        for txt, f, yy in [(title_text.upper(), tiny, y), (value_text, big, y + W * 0.11), (unit_text, small, y + W * 0.16)]:
            if not txt:
                continue
            w = f.measureText(txt)
            cv.drawString(txt, (W - w) / 2 + 2, yy + 3, f, sh)
            cv.drawString(txt, (W - w) / 2, yy, f, white)
    return _text_layer(W, H, draw)

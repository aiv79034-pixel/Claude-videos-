"""Flag artwork and animated flag characters.

Flags: exact national designs from the MIT-licensed `country-flag-icons` SVG set (3:2),
rasterised with CairoSVG and cached.

Characters (reference look): a 3:2 flag with a gentle cloth wave and shading bands,
dark thin outline, soft drop shadow, googly eyes (white, black outline, black
pupils), small expressive mouth and brows, optional thin black noodle arms with
round hands. Emotions: neutral, happy, celebrate, sad, angry, shocked, confused,
nervous, smug. Blinks every few seconds.
"""
import functools
import io
import math
import os

import cv2
import numpy as np
import skia
from PIL import Image

from . import config as C

SVG_DIR = os.path.join(C.DATA, "flags_svg")
INK = (26, 26, 30)


@functools.lru_cache(maxsize=64)
def flag_image(code, width):
    """RGB uint8 image (3:2) of a national flag."""
    import cairosvg
    path = os.path.join(SVG_DIR, f"{code.upper()}.svg")
    png = cairosvg.svg2png(url=path, output_width=width, output_height=int(width * 2 / 3))
    return np.asarray(Image.open(io.BytesIO(png)).convert("RGB"))


EMOTIONS = {
    #            brow (inner_dy, outer_dy) in eye radii, None = no brows; mouth; eye scale; pupil scale; pupil offset
    "neutral":   dict(brow=None, mouth="smile_s", eye=1.0, pupil=1.0, look=(0, 0)),
    "happy":     dict(brow=(-0.15, -0.05), mouth="smile", eye=1.0, pupil=1.0, look=(0, -0.1)),
    "celebrate": dict(brow=(-0.25, -0.1), mouth="grin", eye=1.0, pupil=1.0, look=(0, 0), closed=True),
    "sad":       dict(brow=(-0.45, 0.15), mouth="frown", eye=0.95, pupil=1.0, look=(0, 0.25)),
    "angry":     dict(brow=(0.35, -0.25), mouth="grit", eye=0.95, pupil=1.0, look=(0, 0.05), tint=(1.0, 0.85, 0.85)),
    "shocked":   dict(brow=(-0.55, -0.55), mouth="o", eye=1.15, pupil=0.62, look=(0, 0)),
    "confused":  dict(brow=(-0.2, -0.2), brow_r=(0.25, 0.0), mouth="wavy", eye=1.0, pupil=1.0, look=(0.25, -0.15), extra="?"),
    "nervous":   dict(brow=(-0.35, 0.05), mouth="wobble", eye=1.0, pupil=0.85, look=(-0.35, 0), extra="sweat"),
    "smug":      dict(brow=(0.05, -0.15), mouth="smirk", eye=1.0, pupil=1.0, look=(0.3, 0), lid=0.5),
    "disgust":   dict(brow=(0.3, -0.1), mouth="tongue", eye=0.9, pupil=0.9, look=(-0.3, 0.1), lid=0.35, tint=(0.88, 1.0, 0.85)),
    "proud":     dict(brow=(-0.1, -0.2), mouth="smile", eye=1.0, pupil=1.0, look=(0, -0.2), lid=0.25),
}


def _paint(color, width=None, fill=True, alpha=255):
    p = skia.Paint(AntiAlias=True, Color=skia.Color(*color, alpha))
    if not fill:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(width)
        p.setStrokeCap(skia.Paint.kRound_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    return p


class FlagSprite:
    """Draws one frame of a flag character. h = flag height in output pixels."""

    SS = 2  # supersampling

    def __init__(self, code):
        self.code = code
        self.seed = sum(map(ord, code))

    def render(self, h, t, emotion="neutral", pose="none", talk=0.0, wave_amp=1.0, scale_xy=(1.0, 1.0)):
        S = self.SS
        H = max(8, int(h * S))
        Wf = int(H * 1.5)
        m = int(H * 0.75)
        cw, ch = Wf + 2 * m, H + 2 * m
        img = flag_image(self.code, 900).astype(np.float32)
        fh, fw = img.shape[:2]
        # --- cloth wave warp
        X, Y = np.meshgrid(np.arange(cw, dtype=np.float32), np.arange(ch, dtype=np.float32))
        lx = X - m
        ph = t * 3.4 + self.seed
        amp = 0.035 * H * wave_amp
        dy = amp * np.sin(2 * np.pi * lx / Wf * 1.1 - ph)
        ly = Y - m - dy
        inside = (lx >= 0) & (lx < Wf) & (ly >= 0) & (ly < H)
        mx = np.clip(lx / Wf * (fw - 1), 0, fw - 1)
        my = np.clip(ly / H * (fh - 1), 0, fh - 1)
        col = cv2.remap(img, mx, my, cv2.INTER_LINEAR)
        shade = 1.0 + 0.09 * np.sin(2 * np.pi * lx / Wf * 1.1 - ph + 1.3) + 0.06 * (1 - ly / H) - 0.03
        col = col * shade[..., None]
        a = inside.astype(np.float32)
        a = cv2.GaussianBlur(a, (0, 0), 0.6)
        # --- outline + shadow
        th = max(2, int(H * 0.028))
        ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * th + 1, 2 * th + 1))
        outer = cv2.GaussianBlur(cv2.dilate(a, ker), (0, 0), 0.6)
        sh = cv2.GaussianBlur(outer, (0, 0), H * 0.05)
        sh = np.roll(np.roll(sh, int(H * 0.05), 0), int(H * 0.035), 1) * 0.38
        rgba = np.zeros((ch, cw, 4), np.float32)
        # shadow
        rgba[..., 3] = sh
        # outline
        o = outer
        rgba[..., :3] = rgba[..., :3] * (1 - o[..., None]) + np.array(INK, np.float32) * o[..., None]
        rgba[..., 3] = np.maximum(rgba[..., 3], o)
        # flag body
        rgba[..., :3] = rgba[..., :3] * (1 - a[..., None]) + col * a[..., None]
        if "tint" in EMOTIONS.get(emotion, {}):
            tint = np.array(EMOTIONS[emotion]["tint"], np.float32)
            pulse = 0.5 + 0.5 * math.sin(t * 9)
            rgba[..., :3] *= (1 - a[..., None] * pulse * (1 - tint))
        arr = np.clip(rgba, 0, 1 if False else 255)
        arr[..., 3] = np.clip(rgba[..., 3], 0, 1) * 255
        arr = np.ascontiguousarray(arr.astype(np.uint8))
        # --- face & arms with skia
        surf = skia.Surface(arr, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)
        cv = surf.getCanvas()
        self._arms(cv, pose, t, m, H, Wf, amp, ph)
        self._face(cv, emotion, t, talk, m, H, Wf, amp, ph)
        out = surf.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)
        out = cv2.resize(out, (cw // S, ch // S), interpolation=cv2.INTER_AREA)
        # anchor = centre of flag in sprite coords
        return out, (cw / S / 2, ch / S / 2)

    def _wave_y(self, x_local, m, H, Wf, amp, ph):
        return m + amp * math.sin(2 * math.pi * x_local / Wf * 1.1 - ph)

    def _face(self, cv, emotion, t, talk, m, H, Wf, amp, ph):
        e = EMOTIONS.get(emotion, EMOTIONS["neutral"])
        er = 0.145 * H * e["eye"]
        lw = max(1.5, 0.028 * H)
        cx0 = m + Wf / 2
        # blink: 4 frames every ~3.3 s
        bt = (t + (self.seed % 17) * 0.19) % 3.3
        blink = 0.12 if bt < 0.12 else 1.0
        for side in (-1, 1):
            ex = cx0 + side * 0.205 * H
            ey = self._wave_y(ex - m, m, H, Wf, amp, ph) + 0.44 * H
            if e.get("closed"):
                path = skia.Path()
                path.moveTo(ex - er * 0.8, ey + er * 0.25)
                path.quadTo(ex, ey - er * 0.9, ex + er * 0.8, ey + er * 0.25)
                cv.drawPath(path, _paint(INK, lw * 1.3, fill=False))
            else:
                ry = er * blink
                rect = skia.Rect.MakeXYWH(ex - er, ey - ry, 2 * er, 2 * ry)
                cv.drawOval(rect, _paint((255, 255, 255)))
                lid = e.get("lid", 0)
                pr = er * 0.48 * e["pupil"]
                lx, ly = e["look"]
                if blink > 0.5:
                    px = ex + lx * er * 0.45
                    py = ey + ly * er * 0.45
                    cv.drawCircle(px, py, pr, _paint(INK))
                    cv.drawCircle(px - pr * 0.35, py - pr * 0.35, pr * 0.28, _paint((255, 255, 255)))
                if lid > 0 and blink > 0.5:
                    # upper lid: cover the top part of the eye with an ink line + flag-coloured cap
                    cap = skia.Rect.MakeXYWH(ex - er * 1.05, ey - er * 1.05, 2.1 * er, er * 2 * lid + 0.05 * er)
                    cv.save()
                    cv.clipRect(cap)
                    cv.drawOval(skia.Rect.MakeXYWH(ex - er * 1.02, ey - ry * 1.02, 2.04 * er, 2.04 * ry), _paint((235, 235, 235)))
                    cv.restore()
                    yl = ey - er + 2 * er * lid
                    cv.drawLine(ex - er * 0.95, yl, ex + er * 0.95, yl, _paint(INK, lw, fill=False))
                cv.drawOval(rect, _paint(INK, lw, fill=False))
            # brows
            b = e.get("brow")
            if side == 1 and "brow_r" in e:
                b = e["brow_r"]
            if b is not None:
                inner, outer = b
                bx_in = ex - side * er * 0.55
                bx_out = ex + side * er * 0.85
                by = ey - er * 1.35
                cv.drawLine(bx_in, by + inner * er, bx_out, by + outer * er, _paint(INK, lw * 1.25, fill=False))
        # mouth
        mx = cx0
        my = self._wave_y(mx - m, m, H, Wf, amp, ph) + 0.74 * H
        mw = 0.12 * H
        kind = e["mouth"]
        open_ = talk
        p = skia.Path()
        ink = _paint(INK, lw * 1.1, fill=False)
        if kind in ("smile", "smile_s"):
            s = 1.0 if kind == "smile" else 0.7
            if open_ > 0.05:
                p.moveTo(mx - mw * s, my - mw * 0.15)
                p.quadTo(mx, my + mw * (0.6 + open_) * s, mx + mw * s, my - mw * 0.15)
                p.close()
                cv.drawPath(p, _paint((120, 30, 40)))
                cv.drawPath(p, ink)
            else:
                p.moveTo(mx - mw * s, my - mw * 0.2 * s)
                p.quadTo(mx, my + mw * 0.55 * s, mx + mw * s, my - mw * 0.2 * s)
                cv.drawPath(p, ink)
        elif kind == "grin":
            p.moveTo(mx - mw * 1.1, my - mw * 0.25)
            p.lineTo(mx + mw * 1.1, my - mw * 0.25)
            p.quadTo(mx, my + mw * 1.3, mx - mw * 1.1, my - mw * 0.25)
            p.close()
            cv.drawPath(p, _paint((110, 25, 35)))
            cv.save()
            cv.clipPath(p, doAntiAlias=True)
            cv.drawCircle(mx, my + mw * 0.95, mw * 0.55, _paint((235, 95, 110)))
            cv.restore()
            cv.drawPath(p, ink)
        elif kind == "frown":
            p.moveTo(mx - mw * 0.8, my + mw * 0.25)
            p.quadTo(mx, my - mw * 0.45, mx + mw * 0.8, my + mw * 0.25)
            cv.drawPath(p, ink)
        elif kind == "o":
            r = mw * (0.42 + 0.2 * open_)
            rect = skia.Rect.MakeXYWH(mx - r * 0.8, my - r, 1.6 * r, 2.1 * r)
            cv.drawOval(rect, _paint((90, 20, 30)))
            cv.drawOval(rect, ink)
        elif kind == "grit":
            rect = skia.Rect.MakeXYWH(mx - mw * 0.85, my - mw * 0.25, mw * 1.7, mw * 0.55)
            cv.drawRoundRect(rect, mw * 0.15, mw * 0.15, _paint((255, 255, 255)))
            cv.drawLine(mx - mw * 0.85, my + mw * 0.02, mx + mw * 0.85, my + mw * 0.02, _paint(INK, lw * 0.6, fill=False))
            cv.drawRoundRect(rect, mw * 0.15, mw * 0.15, ink)
        elif kind in ("wavy", "wobble"):
            n = 4
            p.moveTo(mx - mw * 0.9, my)
            for i in range(n):
                x0 = mx - mw * 0.9 + (i + 0.5) * 1.8 * mw / n
                x1 = mx - mw * 0.9 + (i + 1) * 1.8 * mw / n
                jit = math.sin(t * 20) * 0.05 * mw if kind == "wobble" else 0
                p.quadTo(x0, my + ((-1) ** i) * mw * 0.22 + jit, x1, my)
            cv.drawPath(p, ink)
        elif kind == "tongue":
            p.moveTo(mx - mw * 0.9, my)
            p.quadTo(mx - mw * 0.45, my - mw * 0.3, mx, my)
            p.quadTo(mx + mw * 0.45, my + mw * 0.3, mx + mw * 0.9, my - mw * 0.05)
            tg = skia.Path()
            tg.moveTo(mx - mw * 0.25, my + mw * 0.02)
            tg.quadTo(mx, my + mw * 0.85, mx + mw * 0.3, my + mw * 0.05)
            tg.close()
            cv.drawPath(tg, _paint((235, 95, 120)))
            cv.drawPath(tg, _paint(INK, lw * 0.8, fill=False))
            cv.drawPath(p, ink)
        elif kind == "smirk":
            p.moveTo(mx - mw * 0.7, my + mw * 0.05)
            p.quadTo(mx + mw * 0.2, my + mw * 0.3, mx + mw * 0.85, my - mw * 0.3)
            cv.drawPath(p, ink)
        # extras
        extra = e.get("extra")
        if extra == "sweat":
            sx = cx0 + 0.55 * H
            sy = m + 0.25 * H + (t * 0.25 * H) % (0.2 * H)
            d = skia.Path()
            r = 0.06 * H
            d.moveTo(sx, sy - r * 1.8)
            d.quadTo(sx + r * 1.2, sy, sx, sy + r)
            d.quadTo(sx - r * 1.2, sy, sx, sy - r * 1.8)
            cv.drawPath(d, _paint((120, 200, 255)))
            cv.drawPath(d, _paint(INK, lw * 0.7, fill=False))
        elif extra == "?":
            font = skia.Font(skia.Typeface.MakeFromFile(os.path.join(C.FONTS, "Fredoka-Bold.ttf")), 0.55 * H)
            bob = math.sin(t * 5) * 0.04 * H
            x, y = cx0 + 0.62 * H, m - 0.02 * H + bob
            stroke = _paint(INK, 0.08 * H, fill=False)
            cv.drawString("?", x, y, font, stroke)
            cv.drawString("?", x, y, font, _paint((255, 255, 255)))

    def _arms(self, cv, pose, t, m, H, Wf, amp, ph):
        if pose == "none":
            return
        lw = max(1.5, 0.034 * H)
        hr = 0.055 * H
        for side in (-1, 1):
            sx = m + (Wf if side == 1 else 0)
            sy = self._wave_y(sx - m, m, H, Wf, amp, ph) + 0.62 * H
            if pose == "down":
                hx, hy = sx + side * 0.18 * H, sy + 0.32 * H
                cx_, cy_ = sx + side * 0.2 * H, sy + 0.05 * H
            elif pose == "up":
                wob = math.sin(t * 10 + side) * 0.05 * H
                hx, hy = sx + side * 0.32 * H, sy - 0.62 * H + wob
                cx_, cy_ = sx + side * 0.38 * H, sy - 0.1 * H
            elif pose == "hips":
                hx, hy = sx - side * 0.02 * H, sy + 0.18 * H
                cx_, cy_ = sx + side * 0.3 * H, sy + 0.05 * H
            elif pose == "wave":
                if side == 1:
                    ang = math.sin(t * 9) * 0.5
                    hx, hy = sx + 0.3 * H + math.sin(ang) * 0.12 * H, sy - 0.55 * H
                    cx_, cy_ = sx + 0.35 * H, sy - 0.05 * H
                else:
                    hx, hy = sx - 0.18 * H, sy + 0.32 * H
                    cx_, cy_ = sx - 0.2 * H, sy + 0.05 * H
            elif pose == "point":
                if side == 1:
                    hx, hy = sx + 0.5 * H, sy - 0.12 * H
                    cx_, cy_ = sx + 0.25 * H, sy + 0.02 * H
                else:
                    hx, hy = sx - 0.18 * H, sy + 0.32 * H
                    cx_, cy_ = sx - 0.2 * H, sy + 0.05 * H
            elif pose == "shrug":
                hx, hy = sx + side * 0.42 * H, sy - 0.2 * H
                cx_, cy_ = sx + side * 0.3 * H, sy + 0.15 * H
            else:
                return
            p = skia.Path()
            p.moveTo(sx, sy)
            p.quadTo(cx_, cy_, hx, hy)
            cv.drawPath(p, _paint(INK, lw, fill=False))
            cv.drawCircle(hx, hy, hr, _paint((255, 255, 255)))
            cv.drawCircle(hx, hy, hr, _paint(INK, lw * 0.8, fill=False))


def alpha_blit(dst, sprite, x, y, scale=1.0, opacity=1.0, rot_deg=0.0):
    """Composite an RGBA uint8 sprite centred at (x, y) onto float RGB dst."""
    if scale <= 0.01 or opacity <= 0.003:
        return dst
    sp = sprite
    if abs(scale - 1) > 1e-3 or abs(rot_deg) > 0.05:
        h, w = sp.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h / 2), -rot_deg, scale)
        nw, nh = int(w * scale) + 4, int(h * scale) + 4
        M[0, 2] += nw / 2 - w / 2
        M[1, 2] += nh / 2 - h / 2
        sp = cv2.warpAffine(sp, M, (nw, nh), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    h, w = sp.shape[:2]
    x0, y0 = int(round(x - w / 2)), int(round(y - h / 2))
    H, W = dst.shape[:2]
    ax0, ay0, ax1, ay1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if ax0 >= ax1 or ay0 >= ay1:
        return dst
    s = sp[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0].astype(np.float32)
    a = s[..., 3:4] / 255.0 * opacity
    dst[ay0:ay1, ax0:ax1] = dst[ay0:ay1, ax0:ax1] * (1 - a) + s[..., :3] * a
    return dst

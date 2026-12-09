"""Illustrated doll scenes (reference punchline scenes).

Artwork comes from ChatGPT (REQUIRED_IMAGE_PROMPTS.md): dolls WITHOUT mouth and arms on transparent
(or #00FF00) background, plus a 9:16 background photo. This module animates them:
  - auto anchors: eyes (two dark blobs in the head), mouth spot, skin colour, shoulders, bottom
    (override any of them in the sidecar <doll>.json)
  - mouth shapes (smile, talk, o, frown, grit, smirk) drawn on the face, blinks, noodle arms + hands
  - idle bob / squash, contact shadow, entrance pop, slow background push-in, zoom-blur entrance
"""
import json
import math
import os

import cv2
import numpy as np
import skia
from PIL import Image

from .anim import ease, pop_scale

INK = (40, 28, 24)


def load_rgba(path):
    im = np.asarray(Image.open(path).convert("RGBA")).copy()
    if im[..., 3].min() == 255:  # chroma key fallback (#00FF00)
        r, g, b = [im[..., i].astype(np.int16) for i in range(3)]
        key = (g > 150) & (g > r + 60) & (g > b + 60)
        im[..., 3] = np.where(key, 0, 255).astype(np.uint8)
        im[..., 3] = cv2.GaussianBlur(im[..., 3], (3, 3), 0)
    return im


def detect_anchors(rgba):
    a = rgba[..., 3] > 128
    H, W = a.shape
    ys, xs = np.nonzero(a)
    top, bot = ys.min(), ys.max()
    h = bot - top
    lum = rgba[..., :3].astype(np.float32).mean(2)
    head = np.zeros_like(a)
    head[int(top + 0.15 * h):int(top + 0.45 * h)] = True
    dark = (lum < 60) & a & head
    n, lab, stats, cent = cv2.connectedComponentsWithStats(dark.astype(np.uint8))
    cands = [(stats[i, cv2.CC_STAT_AREA], cent[i]) for i in range(1, n)
             if 0.0004 * h * h < stats[i, cv2.CC_STAT_AREA] < 0.01 * h * h
             and stats[i, cv2.CC_STAT_WIDTH] < 0.12 * h and stats[i, cv2.CC_STAT_HEIGHT] < 0.12 * h]
    cands.sort(key=lambda c: -c[0])
    eyes = None
    for i in range(len(cands)):
        for j in range(i + 1, len(cands)):
            (a1, c1), (a2, c2) = cands[i], cands[j]
            if abs(c1[1] - c2[1]) < 0.04 * h and 0.08 * h < abs(c1[0] - c2[0]) < 0.35 * h and 0.4 < a1 / a2 < 2.5:
                eyes = sorted([c1, c2], key=lambda c: c[0])
                break
        if eyes:
            break
    if eyes is None:  # fallback: proportional guess
        cx = xs.mean()
        eyes = [np.array([cx - 0.09 * h, top + 0.3 * h]), np.array([cx + 0.09 * h, top + 0.3 * h])]
    sp = abs(eyes[1][0] - eyes[0][0])
    mouth = np.array([(eyes[0][0] + eyes[1][0]) / 2, (eyes[0][1] + eyes[1][1]) / 2 + 0.62 * sp])
    my, mx = int(mouth[1]), int(mouth[0])
    patch = rgba[max(0, my - 5):my + 5, max(0, mx - 5):mx + 5, :3].reshape(-1, 3)
    skin = tuple(int(v) for v in np.median(patch, 0))
    sy = int(top + 0.58 * h)
    row = np.nonzero(a[sy])[0]
    shoulders = [(float(row.min()) + 0.02 * h, float(sy)), (float(row.max()) - 0.02 * h, float(sy))]
    return dict(eyes=[list(map(float, e)) for e in eyes], eye_r=float(0.32 * sp), mouth=list(map(float, mouth)),
                mouth_w=float(0.42 * sp), skin=skin, shoulders=shoulders, bottom=float(bot), top=float(top))


def _paint(color, width=None, fill=True, alpha=255):
    p = skia.Paint(AntiAlias=True, Color=skia.Color(*color, alpha))
    if not fill:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(width)
        p.setStrokeCap(skia.Paint.kRound_Cap)
    return p


DOLL_EMOTIONS = {
    # mouth kind, brow (inner_dy, outer_dy) in eye radii (None = no brows), pupil look (x, y)
    "neutral": ("smile", None, (0, 0)),
    "happy": ("smile", (-0.3, -0.1), (0, -0.1)),
    "talk": ("talk", (-0.2, -0.1), (0, 0)),
    "angry": ("grit", (0.45, -0.35), (0, 0.05)),
    "shout": ("o", (0.55, -0.35), (0, 0)),
    "shocked": ("o", (-0.6, -0.6), (0, 0)),
    "smug": ("smirk", (0.05, -0.25), (0.3, 0)),
    "sad": ("frown", (-0.5, 0.15), (0, 0.2)),
}


class Doll:
    """timeline lists are [(t, value)]: mouth in {smile, talk, o, frown, grit, smirk, flat},
    arms in {down, wave, point, hips, shrug, up}; talk=[(t0, t1)] animates the mouth open/close."""

    def __init__(self, png, x, height, mouth=((0, "smile"),), arms=((0, "down"),), talk=(), flip=False, t_in=0.0,
                 bounces=(), emotions=None, look=((0, (0, 0)),), shakes=(), point_dir=1):
        self.rgba = load_rgba(png)
        if flip:
            self.rgba = self.rgba[:, ::-1].copy()
        side = os.path.splitext(png)[0] + ".json"
        self.anc = detect_anchors(self.rgba)
        if os.path.exists(side):
            self.anc.update(json.load(open(side)))
        self.x, self.height, self.mouth, self.arms, self.talk = x, height, sorted(mouth), sorted(arms), talk
        self.t_in, self.bounces, self.seed = t_in, bounces, len(png)
        self.emotions = sorted(emotions) if emotions else None
        self.look, self.shakes, self.point_dir = sorted(look, key=lambda x: x[0]), shakes, point_dir
        if flip:
            W0 = self.rgba.shape[1]
            for k in ("eyes", "shoulders"):
                self.anc[k] = [[W0 - p[0], p[1]] for p in self.anc[k]][::-1]
            self.anc["mouth"] = [W0 - self.anc["mouth"][0], self.anc["mouth"][1]]

    @staticmethod
    def _pick(seq, t):
        v = seq[0][1]
        for tt, vv in seq:
            if t >= tt:
                v = vv
        return v

    def render(self, t):
        """RGBA sprite at native resolution with face + arms drawn."""
        arr = np.ascontiguousarray(self.rgba.copy())
        H, W = arr.shape[:2]
        pad = int(0.25 * W)
        big = np.zeros((H, W + 2 * pad, 4), np.uint8)
        big[:, pad:pad + W] = arr
        surf = skia.Surface(big, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)
        cv = surf.getCanvas()
        A = self.anc
        lw = max(2.0, 0.011 * (A["bottom"] - A["top"]))
        # arms (behind? drawn on top like the reference noodle arms)
        pose = self._pick(self.arms, t)
        hgt = A["bottom"] - A["top"]
        for k, (sx, sy) in enumerate(A["shoulders"]):
            side = -1 if k == 0 else 1
            sx += pad
            L = 0.2 * hgt
            if pose == "down":
                hx, hy, cx_, cy_ = sx + side * 0.06 * hgt, sy + 0.22 * hgt, sx + side * 0.1 * hgt, sy + 0.08 * hgt
            elif pose == "up":
                hx, hy, cx_, cy_ = sx + side * 0.12 * hgt, sy - 0.25 * hgt + math.sin(t * 9 + k) * 0.02 * hgt, sx + side * 0.16 * hgt, sy - 0.02 * hgt
            elif pose == "wave" and side == 1:
                hx, hy, cx_, cy_ = sx + 0.16 * hgt + math.sin(t * 9) * 0.04 * hgt, sy - 0.2 * hgt, sx + 0.18 * hgt, sy
            elif pose == "point" and side == self.point_dir:
                hx, hy, cx_, cy_ = sx + side * 0.26 * hgt, sy - 0.04 * hgt, sx + side * 0.12 * hgt, sy + 0.03 * hgt
            elif pose == "shrug":
                hx, hy, cx_, cy_ = sx + side * 0.17 * hgt, sy - 0.08 * hgt, sx + side * 0.12 * hgt, sy + 0.08 * hgt
            elif pose == "hips":
                hx, hy, cx_, cy_ = sx - side * 0.0 * hgt, sy + 0.12 * hgt, sx + side * 0.12 * hgt, sy + 0.04 * hgt
            else:
                hx, hy, cx_, cy_ = sx + side * 0.06 * hgt, sy + 0.22 * hgt, sx + side * 0.1 * hgt, sy + 0.08 * hgt
            p = skia.Path()
            p.moveTo(sx, sy)
            p.quadTo(cx_, cy_, hx, hy)
            cv.drawPath(p, _paint(INK, lw * 1.6, fill=False))
            cv.drawPath(p, _paint(A["skin"], lw * 0.7, fill=False))
            cv.drawCircle(hx, hy, 0.028 * hgt, _paint(A["skin"]))
            cv.drawCircle(hx, hy, 0.028 * hgt, _paint(INK, lw, fill=False))
        emo = self._pick(self.emotions, t) if self.emotions else None
        spec = DOLL_EMOTIONS.get(emo, DOLL_EMOTIONS["neutral"])
        bt = (t + self.seed * 0.37) % 3.6
        blinking = bt < 0.11
        if A.get("draw_eyes"):
            er = A["eye_r"]
            lx, ly = self._pick(self.look, t)
            lx += spec[2][0]
            ly += spec[2][1]
            for k, (ex, ey) in enumerate(A["eyes"]):
                ex += pad + lx * er * 0.35
                ey += ly * er * 0.35
                sc_ = 1.25 if emo == "shocked" else 1.0
                if blinking:
                    cv.drawLine(ex - er * 0.8, ey, ex + er * 0.8, ey, _paint(INK, lw * 1.2, fill=False))
                else:
                    cv.drawOval(skia.Rect.MakeXYWH(ex - er * 0.78 * sc_, ey - er * 1.1 * sc_, er * 1.56 * sc_, er * 2.2 * sc_), _paint((30, 22, 20)))
                    cv.drawCircle(ex - er * 0.22, ey - er * 0.45, er * 0.3, _paint((255, 255, 255)))
                    if emo == "smug":  # half lid
                        cv.save()
                        cv.clipRect(skia.Rect.MakeXYWH(ex - er * 1.2, ey - er * 1.4, er * 2.4, er * 1.25))
                        cv.drawOval(skia.Rect.MakeXYWH(ex - er * 0.95, ey - er * 1.3, er * 1.9, er * 2.6), _paint(A["skin"]))
                        cv.restore()
                        cv.drawLine(ex - er * 0.85, ey - er * 0.15, ex + er * 0.85, ey - er * 0.15, _paint(INK, lw, fill=False))
                b = spec[1]
                if b is not None:
                    side = -1 if k == 0 else 1
                    by = ey - A.get("brow_dy", 2.3 * er)
                    bx_in, bx_out = ex - side * er * 0.4, ex + side * er * 1.1
                    cv.drawLine(bx_in, by + b[0] * er, bx_out, by + b[1] * er, _paint(INK, lw * 1.5, fill=False))
        elif blinking:
            for ex, ey in A["eyes"]:
                r = A["eye_r"] * 1.25
                cv.drawOval(skia.Rect.MakeXYWH(ex + pad - r, ey - r, 2 * r, 2 * r), _paint(A["skin"]))
                cv.drawLine(ex + pad - r * 0.8, ey + r * 0.2, ex + pad + r * 0.8, ey + r * 0.2, _paint(INK, lw, fill=False))
        # mouth
        kind = spec[0] if emo else self._pick(self.mouth, t)
        talking = any(a <= t < b for a, b in self.talk)
        mx, my = A["mouth"][0] + pad, A["mouth"][1]
        mw = A["mouth_w"]
        openv = (0.5 + 0.5 * math.sin(t * 22)) * (0.6 + 0.4 * math.sin(t * 7.3)) if talking else 0.0
        ink = _paint(INK, lw, fill=False)
        p = skia.Path()
        if kind in ("smile", "talk") and openv < 0.1 and kind != "talk":
            p.moveTo(mx - mw * 0.6, my - mw * 0.05)
            p.quadTo(mx, my + mw * 0.45, mx + mw * 0.6, my - mw * 0.05)
            cv.drawPath(p, ink)
        elif kind in ("smile", "talk", "o") or talking:
            o = max(openv, 0.35 if kind == "o" else 0.15)
            rect = skia.Rect.MakeXYWH(mx - mw * 0.32, my - mw * 0.12, mw * 0.64, mw * (0.25 + 0.5 * o))
            cv.drawOval(rect, _paint((95, 30, 35)))
            cv.save()
            cv.clipRect(rect)
            cv.drawCircle(mx, my + mw * 0.45 * o + mw * 0.12, mw * 0.2, _paint((225, 100, 110)))
            cv.restore()
            cv.drawOval(rect, ink)
        elif kind == "frown":
            p.moveTo(mx - mw * 0.45, my + mw * 0.15)
            p.quadTo(mx, my - mw * 0.25, mx + mw * 0.45, my + mw * 0.15)
            cv.drawPath(p, ink)
        elif kind == "grit":
            rect = skia.Rect.MakeXYWH(mx - mw * 0.4, my - mw * 0.1, mw * 0.8, mw * 0.28)
            cv.drawRoundRect(rect, mw * 0.08, mw * 0.08, _paint((255, 255, 255)))
            cv.drawLine(mx - mw * 0.4, my + mw * 0.04, mx + mw * 0.4, my + mw * 0.04, _paint(INK, lw * 0.6, fill=False))
            cv.drawRoundRect(rect, mw * 0.08, mw * 0.08, ink)
        elif kind == "smirk":
            p.moveTo(mx - mw * 0.4, my + mw * 0.05)
            p.quadTo(mx + mw * 0.1, my + mw * 0.25, mx + mw * 0.45, my - mw * 0.15)
            cv.drawPath(p, ink)
        else:
            cv.drawLine(mx - mw * 0.35, my, mx + mw * 0.35, my, ink)
        out = surf.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)
        return out, pad


def radial_blur(img, strength, taps=10):
    """Zoom blur around the centre (reference punch-in transition)."""
    if strength < 0.004:
        return img
    H, W = img.shape[:2]
    acc = np.zeros_like(img)
    for k in range(taps):
        s = 1 + strength * k / (taps - 1)
        M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, s)
        acc += cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    return acc / taps


class DollScene:
    """Full-frame B-roll: background photo (slow push-in) + animated dolls; enters with a zoom-blur punch-in."""

    def __init__(self, bg, dolls, t0, t1, push=0.04, punch=0.28, labels=(), foot=0.78, bg_draw=None):
        self.bg = np.asarray(Image.open(bg).convert("RGB")).astype(np.float32)
        self.bg_draw = bg_draw  # fn(bg_rgb_float, t) -> bg  (draw on the photo in its own pixel coords)
        self.dolls, self.t0, self.t1, self.push, self.punch = dolls, t0, t1, push, punch
        self.labels, self.foot = labels, foot  # labels: [(t0, t1, text, x_frac, y_frac)]

    def __call__(self, W, H, t):
        img = self._frame(W, H, t)
        from .anim import env
        from .flagart import alpha_blit
        from .text import speech_label
        for a, b, text, xf, yf in self.labels:
            o = env(t, a, b, 0.08)
            if o > 0:
                lab = speech_label(text, W * 0.04)
                img = alpha_blit(img, lab, xf * W, yf * H, pop_scale(t, a, 0.18, 0.1), o)
        q = (t - self.t0) / self.punch
        if q < 1:
            s = 1 + 0.35 * (1 - ease(q, "out"))
            M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, s)
            img = cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
            img = radial_blur(img, 0.25 * (1 - q) ** 1.5)
        return img

    def _frame(self, W, H, t):
        p = (t - self.t0) / max(1e-3, self.t1 - self.t0)
        bh, bw = self.bg.shape[:2]
        s = max(W / bw, H / bh) * (1 + self.push * ease(p, "linear"))
        bg = self.bg_draw(self.bg.copy(), t) if self.bg_draw else self.bg
        img = cv2.resize(bg, (int(bw * s), int(bh * s)), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
        y0 = (img.shape[0] - H) // 2
        x0 = (img.shape[1] - W) // 2
        img = img[y0:y0 + H, x0:x0 + W].copy()
        for d in self.dolls:
            spr, pad = d.render(t)
            A = d.anc
            hgt = A["bottom"] - A["top"]
            sc = d.height * H / hgt * pop_scale(t, d.t_in, 0.25, 0.08)
            if sc <= 0.01:
                continue
            bob = math.sin((t + d.seed) * 2.6) * 0.008 * H
            for b in d.bounces:
                if 0 <= t - b < 0.4:
                    bob -= math.sin(math.pi * (t - b) / 0.4) * 0.03 * H
            sq = 1 + 0.012 * math.sin((t + d.seed) * 5.2)
            jit = sum(math.sin(t * 55 + d.seed) * 0.006 * W for a0, a1 in d.shakes if a0 <= t < a1)
            spr = cv2.resize(spr, (int(spr.shape[1] * sc), int(spr.shape[0] * sc * sq)), interpolation=cv2.INTER_AREA)
            cx = d.x * W + jit
            foot = self.foot * H
            # contact shadow
            sw = int(0.5 * hgt * sc)
            shadow = np.zeros((H, W), np.float32)
            cv2.ellipse(shadow, (int(cx), int(foot)), (max(2, sw), max(2, sw // 6)), 0, 0, 360, 1.0, -1)
            shadow = cv2.GaussianBlur(shadow, (0, 0), sw * 0.15 + 1) * 0.45
            img *= (1 - shadow[..., None])
            top = foot - (A["bottom"] * sc * sq) + bob
            left = cx - (A["mouth"][0] + pad) * sc
            from .flagart import alpha_blit
            img = alpha_blit(img, spr, left + spr.shape[1] / 2, top + spr.shape[0] / 2)
        return img

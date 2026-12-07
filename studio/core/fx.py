"""Graphics kit in the reference style. Every object: t0, t1, z, screen(bool), draw(ctx)."""
import math, os, functools
import numpy as np
import skia
from . import geo
from .stage import (W, H, CAP_Y, paint, col, font, draw_text, text_w, path_from_geom, smooth, ease, pop, out_back,
                    lerp, CAPTION, CAPTION_I, INTER, INTER_B, INTER_BL, INTER_I, SERIF, SERIF_D, HAND)

ASSETS = os.path.join(os.path.dirname(geo.ROOT), 'assets')


class Obj:
    z = 10; screen = False

    def __init__(self, t0, t1, z=None):
        self.t0, self.t1 = t0, t1
        if z is not None:
            self.z = z

    def fade(self, t, fi=0.25, fo=0.25):
        return min(1.0, smooth((t - self.t0) / fi) if fi else 1.0, smooth((self.t1 - t) / fo) if fo else 1.0)


# ------------------------------------------------------------------ country / region fills
class Region(Obj):
    """flat fill pinned to the map. style 'paper' (parchment cut-out: opaque, dark outline, drop shadow)
    or 'glass' (satellite: 85 % fill, thin light outline). White flash on appear, colour change via to=(t,col)."""
    z = 5

    def __init__(self, geom, color, t0, t1, style='glass', alpha=None, to=None, flash=True, outline=None,
                 grow=None, hatch=False, z=None):
        super().__init__(t0, t1, z)
        self.g, self.c, self.style, self.to, self.flash, self.grow, self.hatch = geom, color, style, to, flash, grow, hatch
        self.alpha = alpha if alpha is not None else (1.0 if style == 'paper' else 0.82)
        self.outline = outline

    def draw(self, ctx):
        t = ctx.t; cv = ctx.cv
        a = self.fade(t, 0.18, 0.3)
        if a <= 0:
            return
        p = path_from_geom(self.g, ctx.M)
        c = self.c
        if self.to and t >= self.to[0]:
            u = smooth((t - self.to[0]) / 0.4)
            c0, c1 = col(self.c), col(self.to[1])
            c = skia.Color4f(lerp(c0.fR, c1.fR, u), lerp(c0.fG, c1.fG, u), lerp(c0.fB, c1.fB, u), 1)
        cc = c if isinstance(c, skia.Color4f) else col(c)
        if self.grow:   # radial grow from a point (lon,lat) over grow[1] seconds
            cx, cy = ctx.pt(*self.grow[0])
            r = 2400 * smooth((t - self.t0) / self.grow[1])
            cv.save(); cv.clipPath(_circle(cx, cy, r), doAntiAlias=True)
        if self.style == 'paper':
            sh = skia.Path(p); sh.offset(5, 8)
            cv.drawPath(sh, paint('#000000', 0.35 * a, blur=7))
            fill = skia.Paint(AntiAlias=True, Color4f=skia.Color4f(cc.fR, cc.fG, cc.fB, self.alpha * a))
            cv.drawPath(p, fill)
            # paper texture + inner light edge
            cv.save(); cv.clipPath(p, doAntiAlias=True)
            cv.drawPath(p, paint('#ffffff', 0.12 * a, stroke=10, blur=5))
            cv.restore()
            cv.drawPath(p, paint(self.outline or '#1d1712', 0.9 * a, stroke=2.6))
        else:
            fill = skia.Paint(AntiAlias=True, Color4f=skia.Color4f(cc.fR, cc.fG, cc.fB, self.alpha * a))
            cv.drawPath(p, fill)
            cv.drawPath(p, paint(self.outline or '#ffffff', 0.85 * a, stroke=2.2))
            cv.drawPath(p, paint('#ffffff', 0.25 * a, stroke=9, blur=6))
        if self.hatch:
            cv.save(); cv.clipPath(p, doAntiAlias=True)
            for i in range(-60, 60):
                x = i * 26
                cv.drawLine(x, 0, x + 1400, 1920, paint('#ffffff', 0.22 * a, stroke=6))
            cv.restore()
        if self.flash:
            for tf in ([self.t0] + ([self.to[0]] if self.to else [])):
                u = (t - tf) / 0.35
                if 0 <= u < 1:
                    cv.drawPath(p, paint('#ffffff', (1 - u) ** 1.6 * 0.95))
        if self.grow:
            cv.restore()


def _circle(x, y, r):
    p = skia.Path(); p.addCircle(x, y, r); return p


# ------------------------------------------------------------------ labels
class Label(Obj):
    """pinned label. kind: 'serif' (parchment ink/cream, rotatable), 'tag' (white rounded tag), 'plate'
    (dark plate + optional flag emoji). size = px at span_ref (scales with map) or fixed px."""
    z = 30

    def __init__(self, text, at, t0, t1, kind='tag', size=44, rot=0, color=None, span_ref=None, z=None, italic=False,
                 spacing=0, flag=None, anchor=(0, 0)):
        super().__init__(t0, t1, z)
        self.text, self.at, self.kind, self.size, self.rot, self.color = text, at, kind, size, rot, color
        self.span_ref, self.italic, self.spacing, self.flag, self.anchor = span_ref, italic, spacing, flag, anchor

    def draw(self, ctx):
        t = ctx.t; cv = ctx.cv
        x, y = ctx.pt(*self.at); x += self.anchor[0]; y += self.anchor[1]
        sc = 1.0
        if self.span_ref:
            sc = self.span_ref / (ctx.cam.at(t)[2] * 360)
        k = pop(t - self.t0, 0.25) * self.fade(t, 0, 0.2)
        if k <= 0.01:
            return
        cv.save(); cv.translate(x, y); cv.rotate(self.rot); cv.scale(sc * k, sc * k)
        if self.kind == 'serif':
            f = font(SERIF_D if not self.italic else 'PlayfairDisplay-Regular.ttf', self.size)
            txt = self.text if not self.spacing else ' '.join(self.text)
            draw_text(cv, txt, 0, self.size * 0.35, f, color=self.color or '#fbf3df', shadow=0.45)
        elif self.kind == 'ink':
            f = font(SERIF, self.size)
            txt = ' '.join(self.text) if self.spacing else self.text
            draw_text(cv, txt, 0, self.size * 0.35, f, color=self.color or '#2d2418', shadow=0, a=0.85)
        elif self.kind == 'tag':
            f = font(INTER_B, self.size)
            w = text_w(self.text, f) + self.size * 0.9; h = self.size * 1.45
            r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), h * 0.22, h * 0.22)
            cv.drawRRect(r, paint('#000000', 0.35, blur=8))
            cv.drawRRect(r, paint(self.color or '#ffffff'))
            tri = skia.Path(); tri.moveTo(-h * 0.25, h / 2 - 1); tri.lineTo(0, h / 2 + h * 0.3); tri.lineTo(h * 0.25, h / 2 - 1); tri.close()
            cv.drawPath(tri, paint(self.color or '#ffffff'))
            draw_text(cv, self.text, 0, self.size * 0.36, f, color='#15181c', shadow=0)
        elif self.kind == 'plate':
            f = font(INTER_B, self.size)
            fw = self.size * 1.25 if self.flag else 0
            w = text_w(self.text, f) + self.size * 0.9 + fw; h = self.size * 1.5
            r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), 10, 10)
            cv.drawRRect(r, paint('#000000', 0.4, blur=10))
            cv.drawRRect(r, paint(self.color or '#7a1d1d'))
            if self.flag:
                ef = font('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
                cv.save(); cv.translate(-w / 2 + self.size * 0.35, -self.size * 0.5); cv.scale(self.size / 109, self.size / 109)
                cv.drawString(self.flag, 0, 92, ef, skia.Paint(AntiAlias=True)); cv.restore()
            draw_text(cv, self.text, fw / 2, self.size * 0.36, f, color='#ffffff', shadow=0)
        elif self.kind == 'big':
            f = font(INTER_BL, self.size)
            draw_text(cv, self.text, 0, self.size * 0.35, f, color=self.color or '#ffffff', shadow=0.6)
        cv.restore()


# ------------------------------------------------------------------ sticker props
@functools.lru_cache(None)
def _emoji_img(ch, px=256, outline=10):
    """emoji -> sticker image (white die-cut border + soft shadow) like the refs' props"""
    ef = font('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
    S = px + 4 * outline
    surf = skia.Surface(S, S); cv = surf.getCanvas(); cv.clear(skia.Color4f(0, 0, 0, 0))
    cv.save(); cv.translate(2 * outline, 2 * outline); cv.scale(px / 128, px / 128)
    cv.drawString(ch, 0, 108, ef, skia.Paint(AntiAlias=True)); cv.restore()
    base = surf.makeImageSnapshot()
    out = skia.Surface(S, S); c2 = out.getCanvas(); c2.clear(skia.Color4f(0, 0, 0, 0))
    # die-cut white border: dilate the alpha
    border = skia.Paint(ImageFilter=skia.ImageFilters.ColorFilter(
        skia.ColorFilters.Matrix([0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0]),
        skia.ImageFilters.Dilate(outline, outline)))
    c2.drawImage(base, 0, 0, skia.SamplingOptions(), border)
    c2.drawImage(base, 0, 0)
    return out.makeImageSnapshot()


@functools.lru_cache(None)
def _png(path):
    return skia.Image.open(path)


class Prop(Obj):
    """sticker prop pinned to the map (at=(lon,lat)) or on screen (at=('screen',x,y)).
    src: emoji char or a png name in assets/props_v3. size: px (at span_ref)."""
    z = 25

    def __init__(self, src, at, t0, t1, size=150, span_ref=None, rot=0, bob=True, path=None, z=None, exit='pop',
                 flip=False, spin=0):
        super().__init__(t0, t1, z)
        self.src, self.at, self.size, self.span_ref, self.rot, self.bob, self.path = src, at, size, span_ref, rot, bob, path
        self.exit, self.flip, self.spin = exit, flip, spin
        self.screen = at[0] == 'screen'

    def image(self):
        p = os.path.join(ASSETS, 'props_v3', self.src)
        if self.src.endswith('.png') and os.path.exists(p):
            return _png(p)
        if self.src.endswith('.png'):
            return _emoji_img('📦')
        return _emoji_img(self.src)

    def pos(self, ctx):
        t = ctx.t
        if self.path:          # path = Route: ride along it
            return self.path.point(ctx, t)
        if self.screen:
            return self.at[1], self.at[2], 0
        x, y = ctx.pt(*self.at)
        return x, y, 0

    def draw(self, ctx):
        t = ctx.t; cv = ctx.cv
        x, y, ang = self.pos(ctx)
        k = pop(t - self.t0, 0.22)
        if self.exit == 'pop':
            k *= 1 - smooth((t - (self.t1 - 0.2)) / 0.2)
        if k <= 0.01:
            return
        sc = 1.0
        if self.span_ref:
            sc = self.span_ref / (ctx.cam.at(t)[2] * 360)
        img = self.image()
        s = self.size * sc * k / img.width()
        by = 6 * math.sin(t * 2.6 + self.size) if self.bob else 0
        cv.save(); cv.translate(x, y + by); cv.rotate(self.rot + ang + self.spin * (t - self.t0) + 3 * math.sin(t * 1.7))
        if self.flip:
            cv.scale(-1, 1)
        cv.scale(s, s)
        w, h = img.width(), img.height()
        sh = skia.Paint(ImageFilter=skia.ImageFilters.DropShadow(8, 14, 10, 10, skia.Color4f(0, 0, 0, 0.45)))
        cv.drawImage(img, -w / 2, -h / 2, skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), sh)
        cv.restore()


# ------------------------------------------------------------------ routes / arrows
class Route(Obj):
    """dashed line that draws itself between lon/lat waypoints (smoothed), arrow head at the tip."""
    z = 15

    def __init__(self, pts, t0, t1, draw_dur=1.2, color='#2fd16b', width=9, dash=(26, 18), head=True, bend=0.18, z=None):
        super().__init__(t0, t1, z)
        self.pts, self.dd, self.c, self.w, self.dash, self.head, self.bend = pts, draw_dur, color, width, dash, head, bend

    def _screen_pts(self, ctx):
        P = [np.array(ctx.pt(*p)) for p in self.pts]
        out = []
        for a, b in zip(P, P[1:]):
            d = b - a; n = np.array([-d[1], d[0]])
            m = (a + b) / 2 + n * self.bend
            for u in np.linspace(0, 1, 40, endpoint=False):
                out.append((1 - u) ** 2 * a + 2 * (1 - u) * u * m + u ** 2 * b)
        out.append(P[-1])
        return np.array(out)

    def progress(self, t):
        return ease((t - self.t0) / self.dd)

    def point(self, ctx, t):
        S = self._screen_pts(ctx)
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(S, axis=0).T))]
        u = self.progress(t) * L[-1]
        i = min(len(S) - 2, int(np.searchsorted(L, u) - 1)); i = max(0, i)
        f = (u - L[i]) / max(1e-6, L[i + 1] - L[i])
        p = S[i] + (S[i + 1] - S[i]) * f
        d = S[i + 1] - S[i]
        return float(p[0]), float(p[1]), 0.0 * math.degrees(math.atan2(d[1], d[0]))

    def draw(self, ctx):
        t = ctx.t; cv = ctx.cv
        a = self.fade(t, 0.05, 0.3)
        S = self._screen_pts(ctx)
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(S, axis=0).T))]
        u = self.progress(t) * L[-1]
        n = max(2, int(np.searchsorted(L, u)))
        P = S[:n]
        if len(P) < 2:
            return
        p = skia.Path(); p.moveTo(*P[0])
        for q in P[1:]:
            p.lineTo(*q)
        dash = skia.DashPathEffect.Make(list(self.dash), -t * 60)
        sh = paint('#000000', 0.35 * a, stroke=self.w + 2, blur=4)
        cv.drawPath(p, sh)
        st = paint(self.c, a, stroke=self.w); st.setPathEffect(dash)
        cv.drawPath(p, st)
        if self.head:
            d = P[-1] - P[-2]; ang = math.atan2(d[1], d[0])
            cv.save(); cv.translate(*P[-1]); cv.rotate(math.degrees(ang))
            hp = skia.Path(); hp.moveTo(16, 0); hp.lineTo(-18, -17); hp.lineTo(-10, 0); hp.lineTo(-18, 17); hp.close()
            cv.drawPath(hp, paint(self.c, a))
            cv.restore()


class HandArrow(Obj):
    """white curved hand-drawn arrow pointing at a place (refs: 'Louisiana' arrow, '(Haiti)')."""
    z = 35

    def __init__(self, at, t0, t1, frm=(-170, -170), color='#ffffff', width=8, z=None):
        super().__init__(t0, t1, z); self.at, self.frm, self.c, self.w = at, frm, color, width

    def draw(self, ctx):
        t = ctx.t; cv = ctx.cv
        x, y = ctx.pt(*self.at)
        u = ease((t - self.t0) / 0.3); a = self.fade(t, 0, 0.2)
        sx, sy = x + self.frm[0], y + self.frm[1]
        ex, ey = lerp(sx, x - self.frm[0] * 0.12, u), lerp(sy, y - self.frm[1] * 0.12, u)
        mx, my = (sx + ex) / 2 + self.frm[1] * 0.25, (sy + ey) / 2 - self.frm[0] * 0.25
        p = skia.Path(); p.moveTo(sx, sy); p.quadTo(mx, my, ex, ey)
        cv.drawPath(p, paint('#000000', 0.3 * a, stroke=self.w + 3, blur=4))
        cv.drawPath(p, paint(self.c, a, stroke=self.w))
        if u > 0.9:
            ang = math.atan2(ey - my, ex - mx)
            for s in (-1, 1):
                cv.drawLine(ex, ey, ex - 34 * math.cos(ang + s * 0.55), ey - 34 * math.sin(ang + s * 0.55), paint(self.c, a, stroke=self.w))


class Ellipse(Obj):
    """yellow hand-drawn ellipse that draws itself around an area (pinned)."""
    z = 34

    def __init__(self, at, rx, ry, t0, t1, color='#ffe14d', width=7, rot=-8, span_ref=None, z=None):
        super().__init__(t0, t1, z); self.at, self.rx, self.ry, self.c, self.w, self.rot, self.span_ref = at, rx, ry, color, width, rot, span_ref

    def draw(self, ctx):
        t = ctx.t; cv = ctx.cv
        x, y = ctx.pt(*self.at)
        sc = self.span_ref / (ctx.cam.at(t)[2] * 360) if self.span_ref else 1
        u = ease((t - self.t0) / 0.4); a = self.fade(t, 0, 0.2)
        n = int(80 * u * 1.12) + 1
        p = skia.Path()
        for i in range(n):
            th = i / 80 * 2 * math.pi - 1.9
            wob = 1 + 0.03 * math.sin(i * 0.4)
            px = x + math.cos(th) * self.rx * sc * wob; py = y + math.sin(th) * self.ry * sc * wob
            px, py = _rot(px - x, py - y, self.rot); px += x; py += y
            (p.moveTo if i == 0 else p.lineTo)(px, py)
        cv.drawPath(p, paint('#000000', 0.3 * a, stroke=self.w + 3, blur=4))
        cv.drawPath(p, paint(self.c, a, stroke=self.w))


def _rot(x, y, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return x * c - y * s, x * s + y * c


class Pin(Obj):
    """map pin with ripple rings"""
    z = 32

    def __init__(self, at, t0, t1, color='#e0393e', z=None):
        super().__init__(t0, t1, z); self.at, self.c = at, color

    def draw(self, ctx):
        t = ctx.t; cv = ctx.cv
        x, y = ctx.pt(*self.at); k = pop(t - self.t0) * self.fade(t, 0, 0.2)
        for i in range(2):
            ph = ((t - self.t0) * 0.9 + i * 0.5) % 1
            cv.drawOval(skia.Rect.MakeLTRB(x - 70 * ph, y - 24 * ph, x + 70 * ph, y + 24 * ph), paint(self.c, (1 - ph) * 0.8 * k, stroke=4))
        cv.save(); cv.translate(x, y); cv.scale(k, k)
        p = skia.Path(); p.moveTo(0, 0); p.cubicTo(-30, -40, -34, -60, -34, -74); p.arcTo(skia.Rect.MakeLTRB(-34, -108, 34, -40), 180, 180, False)
        p.cubicTo(34, -60, 30, -40, 0, 0); p.close()
        cv.drawPath(p, paint('#000000', 0.3, blur=6)); cv.drawPath(p, paint(self.c)); cv.drawCircle(0, -74, 13, paint('#ffffff'))
        cv.restore()


# ------------------------------------------------------------------ screen-space text
class Headline(Obj):
    """big word that flies in from 3.5x, lands in ~12 f with glow, holds with slow push, exits through the camera"""
    screen = True; z = 60

    def __init__(self, text, t0, t1, y=0.30, size=118, color='#ffffff', glow='#ff2d2d', tilt=-6, sub=None, sub_col='#ffe14d', fnt=None):
        super().__init__(t0, t1); self.text, self.y, self.size, self.c, self.glow, self.tilt = text, y, size, color, glow, tilt
        self.sub, self.sub_col, self.fnt = sub, sub_col, fnt or INTER_BL

    def draw(self, ctx):
        t = ctx.t; cv = ctx.cv
        u = (t - self.t0) / 0.4
        s = lerp(3.5, 1.0, ease(u)) * (1 + 0.04 * max(0, t - self.t0 - 0.4))
        a = smooth(u * 2.5)
        if t > self.t1 - 0.25:      # exit through the camera
            v = smooth((t - (self.t1 - 0.25)) / 0.25); s *= 1 + 3 * v; a *= 1 - v
        f = font(self.fnt, self.size)
        cv.save(); cv.translate(W / 2, H * self.y); cv.rotate(self.tilt); cv.scale(s, s)
        draw_text(cv, self.text, 0, self.size * 0.35, f, color=self.c, a=a, glow=self.glow, glow_r=22, shadow=0.5)
        if self.sub:
            f2 = font(INTER_B, self.size * 0.45)
            draw_text(cv, self.sub, 0, self.size * 0.35 + self.size * 0.62, f2, color=self.sub_col, a=a, shadow=0.6)
        cv.restore()


class Year(Obj):
    """big serif year, counts up from `frm` (odometer feel) and grows in"""
    screen = True; z = 58

    def __init__(self, year, t0, t1, frm=None, y=0.22, size=150, color='#fbf3df'):
        super().__init__(t0, t1); self.year, self.frm, self.y, self.size, self.c = year, frm, y, size, color

    def draw(self, ctx):
        t = ctx.t; cv = ctx.cv
        a = self.fade(t, 0.2, 0.25)
        v = self.year
        if self.frm is not None:
            v = int(round(lerp(self.frm, self.year, ease((t - self.t0) / 0.7))))
        s = lerp(1.25, 1.0, ease((t - self.t0) / 0.5))
        cv.save(); cv.translate(W / 2, H * self.y); cv.scale(s, s)
        draw_text(cv, str(v), 0, self.size * 0.35, font(SERIF_D, self.size), color=self.c, a=a, shadow=0.55)
        cv.restore()


class Stamp(Obj):
    """red rubber stamp slam (3.5x -> 1 in 5 f, rotated)"""
    screen = True; z = 62

    def __init__(self, text, t0, t1, x=0.5, y=0.38, rot=-9, size=96, color='#d8262c'):
        super().__init__(t0, t1); self.text, self.x, self.y, self.rot, self.size, self.c = text, x, y, rot, size, color

    def draw(self, ctx):
        t = ctx.t; cv = ctx.cv
        u = (t - self.t0) / 0.17
        s = lerp(3.5, 1.0, min(1, u) ** 0.7); a = min(1, u * 2) * self.fade(t, 0, 0.2)
        f = font(INTER_BL, self.size)
        w = text_w(self.text, f) + self.size * 0.8; h = self.size * 1.35
        cv.save(); cv.translate(W * self.x, H * self.y); cv.rotate(self.rot); cv.scale(s, s)
        r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), 18, 18)
        cv.drawRRect(r, paint(self.c, a * 0.95, stroke=12))
        draw_text(cv, self.text, 0, self.size * 0.36, f, color=self.c, a=a * 0.95, shadow=0)
        # distress: punch random specks out
        rng = np.random.default_rng(5)
        for i in range(60):
            cv.drawCircle(rng.uniform(-w / 2, w / 2), rng.uniform(-h / 2, h / 2), rng.uniform(2, 6), paint('#000000', 0.0))
        cv.restore()


class Bubble(Obj):
    """speech line above a doll (refs: Nauru dialogue): white heavy text with soft shadow, pinned"""
    z = 40

    def __init__(self, text, at, t0, t1, dy=-330, size=46, z=None):
        super().__init__(t0, t1, z); self.text, self.at, self.dy, self.size = text, at, dy, size
        self.screen = at[0] == 'screen'

    def draw(self, ctx):
        t = ctx.t; cv = ctx.cv
        x, y = (self.at[1], self.at[2]) if self.screen else ctx.pt(*self.at)
        k = pop(t - self.t0, 0.2) * self.fade(t, 0, 0.15)
        if k <= 0.01:
            return
        cv.save(); cv.translate(x, y + self.dy); cv.scale(k, k)
        f = font(INTER_B, self.size)
        lines = self.text.split('\n')
        for i, ln in enumerate(lines):
            draw_text(cv, ln, 0, i * self.size * 1.15, f, color='#ffffff', shadow=0.85, stroke=7, stroke_col='#1a1a1a')
        cv.restore()


class Captions:
    """1-4 word chunks from timing.json word times; white SemiBold, soft shadow, no box, 70.5 % height"""

    def __init__(self, words, chunk=3, italic_lines=(), size=54):
        """words: list of dicts {w, t0, t1, line}"""
        self.chunks = []
        cur = []
        for i, w in enumerate(words):
            cur.append(w)
            end = w['w'][-1] in '.,?!:;' or len(cur) >= chunk or i == len(words) - 1 or words[i + 1]['line'] != w['line']
            if end:
                self.chunks.append(dict(text=' '.join(x['w'] for x in cur), t0=cur[0]['t0'], t1=cur[-1]['t1'], line=w['line']))
                cur = []
        for a, b in zip(self.chunks, self.chunks[1:]):
            a['t1'] = b['t0'] if b['t0'] - a['t1'] < 0.6 else a['t1'] + 0.25
        self.italic = set(italic_lines); self.size = size

    def draw(self, ctx):
        t = ctx.t
        for c in self.chunks:
            if c['t0'] <= t < c['t1']:
                a = smooth((t - c['t0']) / 0.1)
                txt = c['text'].rstrip(',;:')
                f = font(CAPTION_I if c['line'] in self.italic else CAPTION, self.size)
                draw_text(ctx.cv, txt, W / 2, CAP_Y, f, a=a, shadow=0.9)
                break


class Backdrop(Obj):
    """full-screen painted scene (assets/scenes/<name>.png from ChatGPT) for the peg-doll ending.
    Slow push-in; enters with a zoom + blur dissolve (never a hard cut). Without the PNG: a soft placeholder with the file name."""
    screen = True; z = 30

    def __init__(self, name, t0, t1, push=0.035, z=None, dissolve=0.5):
        super().__init__(t0, t1, z); self.name, self.push, self.dissolve = name, push, dissolve

    def draw(self, ctx):
        t = ctx.t; cv = ctx.cv
        p = os.path.join(ASSETS, 'scenes', self.name + '.png')
        k = smooth((t - self.t0) / self.dissolve)              # no hard cut: zoom + blur dissolve in
        s = (1 + self.push * (t - self.t0)) * (1 + 0.35 * (1 - k))
        cv.saveLayer(None, skia.Paint(Alphaf=k, ImageFilter=skia.ImageFilters.Blur(1 + 26 * (1 - k), 1 + 26 * (1 - k))) if k < 1 else None)
        cv.save(); cv.translate(W / 2, H / 2); cv.scale(s, s); cv.translate(-W / 2, -H / 2)
        if os.path.exists(p):
            img = _png(p)
            sc = max(W / img.width(), H / img.height())
            w, h = img.width() * sc, img.height() * sc
            cv.drawImageRect(img, skia.Rect.MakeXYWH((W - w) / 2, (H - h) / 2, w, h), skia.SamplingOptions(skia.FilterMode.kLinear))
        else:
            g = skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, H)],
                                               [col('#8fc6ea'), col('#cfe8f2'), col('#6f9c4a'), col('#4d7a35')], [0, 0.45, 0.6, 1])
            cv.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(AntiAlias=True, Shader=g))
            draw_text(cv, f'[ {self.name}.png from ChatGPT ]', W / 2, H * 0.2, font(INTER_B, 40), color='#ffffff', a=0.8)
        cv.restore()
        cv.restore()


class FlagFill(Obj):
    """a country slowly turns into another country's flag (refs: Russia -> Sweden):
    a faint soft patch of the flag appears at `seed`, grows, then covers the whole country at full strength.
    The flag is stretched over the country's bounding box and pinned to the map."""
    z = 7

    def __init__(self, geom, code, t0, t_full, t1, seed, faint=0.45, z=None, outline='#ffffff'):
        super().__init__(t0, t1, z)
        self.g, self.code, self.t_full, self.seed, self.faint, self.outline = geom, code, t_full, seed, faint, outline
        self.bb = max(geo.polys(geom), key=lambda q: q.area).bounds   # main landmass, world coords

    def draw(self, ctx):
        from .flagchar import flag_img
        t = ctx.t; cv = ctx.cv
        a = self.fade(t, 0.3, 0.3)
        if a <= 0:
            return
        p = path_from_geom(self.g, ctx.M)
        x0, y0 = ctx.wpt(self.bb[0], self.bb[1])
        A = ctx.M[:, :2]; dx, dy = A @ np.array([self.bb[2] - self.bb[0], self.bb[3] - self.bb[1]])
        x1, y1 = x0 + dx, y0 + dy
        dst = skia.Rect.MakeLTRB(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
        sx, sy = ctx.pt(*self.seed)
        diag = math.hypot(dst.width(), dst.height())
        # stage 1 (t0 -> t_full-0.5): faint patch slowly grows; stage 2 (last 0.5 s): floods everything, full colour
        u1 = smooth((t - self.t0) / max(0.3, self.t_full - 0.5 - self.t0))
        u2 = smooth((t - (self.t_full - 0.5)) / 0.5)
        base = min(diag, W * 1.1)
        r = lerp(0.10, 0.32, u1) * base + u2 * diag * 1.3
        strength = lerp(self.faint * smooth((t - self.t0) / 0.4), 0.93, u2) * a
        cv.save(); cv.clipPath(p, doAntiAlias=True)
        cv.saveLayer(dst.makeOutset(4, 4))
        cv.drawImageRect(flag_img(self.code), dst, skia.SamplingOptions(skia.FilterMode.kLinear))
        cv.drawRect(dst, paint('#000000', 0.06))
        mask = skia.Paint(AntiAlias=True, BlendMode=skia.BlendMode.kDstIn)
        mask.setShader(skia.GradientShader.MakeRadial(skia.Point(sx, sy), max(1.0, r),
                       [skia.Color4f(0, 0, 0, strength), skia.Color4f(0, 0, 0, strength * 0.85), skia.Color4f(0, 0, 0, 0)],
                       [0.0, 0.35 + 0.4 * u2, 1.0]))
        cv.drawRect(dst.makeOutset(4, 4), mask)
        cv.restore(); cv.restore()
        if u2 > 0:
            cv.drawPath(p, paint(self.outline, 0.85 * u2 * a, stroke=2.4))
        u = (t - self.t_full) / 0.35
        if 0 <= u < 1:
            cv.save(); cv.clipPath(p, doAntiAlias=True); cv.drawPath(p, paint('#ffffff', (1 - u) ** 1.6 * 0.55)); cv.restore()


class Fleet(Obj):
    """a small fleet (refs: 3 Viking longships) sailing along a Route: staggered, rocking, with a white wake"""
    z = 26

    def __init__(self, route, src, t0, t1, size=150, n=3, span_ref=None, z=None,
                 offsets=((0, 0), (-70, 38), (-40, -42)), delays=(0.0, 0.10, 0.18)):
        super().__init__(t0, t1, z)
        self.route, self.src, self.size, self.n, self.span_ref = route, src, size, n, span_ref
        self.offsets, self.delays = offsets, delays

    def draw(self, ctx):
        t = ctx.t; cv = ctx.cv
        img = _png(os.path.join(ASSETS, 'props_v3', self.src))
        sc = 1.0
        if self.span_ref:
            sc = max(0.6, min(1.6, self.span_ref / (ctx.cam.at(t)[2] * 360)))
        out = smooth((t - (self.t1 - 0.25)) / 0.25)
        for i in range(self.n):
            tt = max(self.route.t0, t - self.delays[i])
            k = pop(t - self.t0 - self.delays[i], 0.25) * (1 - out)
            if k <= 0.01:
                continue
            x, y, _ = self.route.point(ctx, tt)
            x2, y2, _ = self.route.point(ctx, max(self.route.t0, tt - 0.06))
            ox, oy = self.offsets[i % len(self.offsets)]
            x += ox * sc; y += oy * sc; x2 += ox * sc; y2 += oy * sc
            left = x < x2 - 0.5
            moving = math.hypot(x - x2, y - y2) > 0.6
            s = self.size * sc * k / img.width()
            w, h = img.width() * s, img.height() * s
            # wake: two soft white lines trailing behind the hull
            if moving:
                d = -1 if not left else 1
                for j, dy in enumerate((-0.12, 0.12)):
                    p = skia.Path(); p.moveTo(x + d * w * 0.35, y + h * 0.35)
                    p.quadTo(x + d * w * 0.8, y + h * (0.35 + dy * 0.5), x + d * w * 1.25, y + h * (0.35 + dy))
                    cv.drawPath(p, paint('#ffffff', 0.55 * k, stroke=4 * sc, blur=1.5))
            rock = 4 * math.sin(t * 3.1 + i * 1.7)
            bob = 4 * math.sin(t * 2.4 + i * 2.1)
            cv.save(); cv.translate(x, y + bob); cv.rotate(rock)
            if left:
                cv.scale(-1, 1)
            cv.drawImageRect(img, skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h),
                             skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear),
                             skia.Paint(ImageFilter=skia.ImageFilters.DropShadow(4, 8, 5, 5, skia.Color4f(0, 0, 0, 0.4))))
            cv.restore()

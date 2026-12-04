"""Flag characters (like the references): a waving flag with a thick black outline, big googly eyes that
look around, a mouth for expressions, optional thin stick arms. Pops in, idles with a gentle jiggle."""
import math, os, functools
import numpy as np
import skia
from .render import Layer, W, H, rgba, clamp, smooth, pop, SAMP, ROOT
from .layers import pos_screen
from .dolls import POSES, lerp_pose, _timeline, INK

FLAGS = os.path.join(ROOT, 'assets', 'flags')


@functools.lru_cache(None)
def flag_image(code):
    p = os.path.join(FLAGS, code + '.png')
    if not os.path.exists(p) and code == 'su':
        _draw_soviet(p)
    return skia.Image.open(p)


def _draw_soviet(path):
    w, h = 640, 320
    s = skia.Surface(w, h)
    c = s.getCanvas()
    c.clear(skia.Color4f(0.80, 0.0, 0.0, 1))
    gold = skia.Paint(AntiAlias=True, Color4f=rgba('#ffd700'))
    # star outline
    cx, cy, R = 103, 46, 26
    st = skia.Path()
    for k in range(10):
        r = R if k % 2 == 0 else R * 0.40
        a = -math.pi / 2 + k * math.pi / 5
        (st.moveTo if k == 0 else st.lineTo)(cx + r * math.cos(a), cy + r * math.sin(a))
    st.close()
    c.drawPath(st, skia.Paint(AntiAlias=True, Color4f=rgba('#ffd700'), Style=skia.Paint.kStroke_Style, StrokeWidth=4))
    # sickle
    sk = skia.Path()
    sk.addArc(skia.Rect(62, 72, 150, 160), 200, 250)
    c.drawPath(sk, skia.Paint(AntiAlias=True, Color4f=rgba('#ffd700'), Style=skia.Paint.kStroke_Style, StrokeWidth=13,
                              StrokeCap=skia.Paint.kRound_Cap))
    hd = skia.Path(); hd.moveTo(80, 150); hd.lineTo(68, 166)
    c.drawPath(hd, skia.Paint(AntiAlias=True, Color4f=rgba('#ffd700'), Style=skia.Paint.kStroke_Style, StrokeWidth=12,
                              StrokeCap=skia.Paint.kRound_Cap))
    # hammer
    hm = skia.Path(); hm.moveTo(80, 92); hm.lineTo(140, 158)
    c.drawPath(hm, skia.Paint(AntiAlias=True, Color4f=rgba('#ffd700'), Style=skia.Paint.kStroke_Style, StrokeWidth=11,
                              StrokeCap=skia.Paint.kRound_Cap))
    c.save(); c.translate(84, 92); c.rotate(-48)
    c.drawRect(skia.Rect(-22, -9, 22, 9), gold)
    c.restore()
    from PIL import Image
    Image.fromarray(s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)).save(path)


MOUTHS = {'neutral': 'line', 'happy': 'smile', 'smug': 'smirk', 'angry': 'frown', 'sad': 'frown',
          'shock': 'open', 'worried': 'wavy', 'suspicious': 'line', 'determined': 'line', 'scream': 'scream'}
BROWS = {'angry': (0.18, -0.08), 'determined': (0.12, -0.02), 'suspicious': (0.10, 0.02), 'sad': (-0.14, 0.06),
         'worried': (-0.14, 0.04), 'shock': (-0.16, -0.12), 'smug': (0.06, -0.06)}


class FlagChar(Layer):
    """pos = bottom-centre of the flag (lon, lat) or ('s', x, y). h = flag height px (at z_ref if given).
    exprs/arms like Doll; look = -1..1 pupils direction (or 'track' to dart around)."""
    z = 62

    def __init__(self, code, pos, t0, t1=1e9, h=150, z_ref=None, exprs='neutral', arms=None, look=0.0,
                 flip=False, enter='pop', move=None, wave=1.0):
        super().__init__(t0, t1)
        self.code, self.pos, self.h, self.z_ref = code, pos, h, z_ref
        self.exprs, self.arms, self.look, self.flip, self.enter = exprs, arms, look, flip, enter
        self.move, self.wave = move, wave
        self.seed = (hash(code) % 89) / 89.0

    def draw(self, c, view, t):
        im = flag_image(self.code)
        s = pop((t - self.t0) / 0.32) if self.enter == 'pop' else 1.0
        if self.t1 < 1e8 and t > self.t1 - 0.2:
            s *= clamp((self.t1 - t) / 0.2)
        if s <= 0.01:
            return
        x, y = pos_screen(view, self.pos)
        if self.move:
            m0, m1, to = self.move
            k = smooth((t - m0) / (m1 - m0))
            x2, y2 = pos_screen(view, to)
            x, y = x + (x2 - x) * k, y + (y2 - y) * k
        h = self.h * (2 ** (view.z - self.z_ref) if self.z_ref is not None else 1) * s
        if h < 6:
            return
        w = h * im.width() / im.height()
        tt = t - self.t0 + self.seed * 5
        tilt = math.sin(tt * 2.2) * 2.5
        c.save()
        c.translate(x, y)
        c.rotate(tilt)
        top = -h
        # waving: draw in vertical strips with a travelling sine offset
        N = 24
        amp = h * 0.045 * self.wave
        path = skia.Path()
        pts_top, pts_bot = [], []
        for i in range(N + 1):
            u = i / N
            off = math.sin(u * 5.0 - tt * 5.5) * amp * u ** 0.8
            pts_top.append((-w / 2 + u * w, top + off))
            pts_bot.append((-w / 2 + u * w, off))
        path.moveTo(*pts_top[0])
        for p_ in pts_top[1:]:
            path.lineTo(*p_)
        for p_ in reversed(pts_bot):
            path.lineTo(*p_)
        path.close()
        # shadow
        sp = skia.Paint(AntiAlias=True, Color4f=rgba('#000000', 0.35))
        sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(2, h * 0.05)))
        c.save(); c.translate(h * 0.05, h * 0.08); c.drawPath(path, sp); c.restore()
        for i in range(N):
            u0, u1 = i / N, (i + 1) / N
            x0 = -w / 2 + u0 * w
            off = (pts_top[i][1] - top + pts_top[i + 1][1] - top) / 2
            src = skia.Rect(u0 * im.width(), 0, u1 * im.width() + 0.5, im.height())
            dst = skia.Rect(x0, top + off, x0 + w / N + 0.6, top + off + h)
            shade = 0.88 + 0.12 * math.cos(u0 * 5.0 - tt * 5.5)
            p = skia.Paint(AntiAlias=True)
            p.setColorFilter(skia.ColorFilters.Matrix([shade, 0, 0, 0, 0, 0, shade, 0, 0, 0, 0, 0, shade, 0, 0, 0, 0, 0, 1, 0]))
            c.drawImageRect(im, src, dst, SAMP, p)
        ol = skia.Paint(AntiAlias=True, Color4f=rgba('#111111'), Style=skia.Paint.kStroke_Style,
                        StrokeWidth=max(2, h * 0.045), StrokeJoin=skia.Paint.kRound_Join)
        c.drawPath(path, ol)
        # face (on the middle of the flag, following the wave)
        mid_off = math.sin(0.5 * 5.0 - tt * 5.5) * amp * 0.5 ** 0.8
        fy = top + h * 0.44 + mid_off
        expr, _, _ = _timeline(self.exprs, t, 'neutral')
        er = h * 0.15
        ex = h * 0.19
        blink = ((t + self.seed * 3) % 3.3) < 0.09
        look = self.look
        if look == 'track':
            look = math.sin(t * 1.3 + self.seed * 6)
        look = float(look) * (-1 if self.flip else 1)
        for sgn in (-1, 1):
            cx = sgn * ex
            if blink:
                bp = skia.Path(); bp.moveTo(cx - er, fy); bp.lineTo(cx + er, fy)
                c.drawPath(bp, ol)
                continue
            c.drawCircle(cx, fy, er, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff')))
            c.drawCircle(cx, fy, er, ol)
            c.drawCircle(cx + look * er * 0.42, fy + er * 0.1, er * 0.48, skia.Paint(AntiAlias=True, Color4f=rgba('#111111')))
            c.drawCircle(cx + look * er * 0.42 - er * 0.15, fy - er * 0.08, er * 0.13,
                         skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff')))
        if expr in BROWS:
            bi, bo = BROWS[expr]
            for sgn in (-1, 1):
                bp = skia.Path()
                bp.moveTo(sgn * ex - sgn * er * 0.9, fy - er * 1.25 + bi * h)
                bp.lineTo(sgn * ex + sgn * er * 0.9, fy - er * 1.25 + bo * h)
                c.drawPath(bp, ol)
        my = fy + er * 1.7
        mw = h * 0.08
        m = MOUTHS.get(expr, 'line')
        mp = skia.Path()
        thin = skia.Paint(ol)
        thin.setStrokeWidth(max(1.5, h * 0.035))
        if m == 'line':
            mp.moveTo(-mw, my); mp.lineTo(mw, my); c.drawPath(mp, thin)
        elif m == 'smile':
            mp.moveTo(-mw * 1.3, my - h * 0.02); mp.quadTo(0, my + h * 0.07, mw * 1.3, my - h * 0.02); c.drawPath(mp, thin)
        elif m == 'frown':
            mp.moveTo(-mw * 1.2, my + h * 0.03); mp.quadTo(0, my - h * 0.05, mw * 1.2, my + h * 0.03); c.drawPath(mp, thin)
        elif m == 'smirk':
            mp.moveTo(-mw, my + h * 0.01); mp.quadTo(mw * 0.4, my + h * 0.03, mw * 1.3, my - h * 0.04); c.drawPath(mp, thin)
        elif m == 'wavy':
            mp.moveTo(-mw * 1.3, my); mp.cubicTo(-mw * 0.5, my - h * 0.04, mw * 0.2, my + h * 0.04, mw * 1.3, my)
            c.drawPath(mp, thin)
        else:
            rr = h * (0.07 if m == 'open' else 0.12)
            mp.addOval(skia.Rect(-rr * 0.8, my - rr * 0.5, rr * 0.8, my + rr))
            c.drawPath(mp, skia.Paint(AntiAlias=True, Color4f=rgba('#3a0f12')))
            c.drawPath(mp, thin)
        # stick arms from the flag's sides
        if self.arms:
            pose_all, prev_all, since = _timeline(self.arms, t, 'rest')
            ap = skia.Paint(AntiAlias=True, Color4f=rgba('#111111'), Style=skia.Paint.kStroke_Style,
                            StrokeWidth=max(1.5, h * 0.035), StrokeCap=skia.Paint.kRound_Cap)
            for sgn in (-1, 1):
                (cx_, cy_), (hx_, hy_) = lerp_pose(prev_all, pose_all, smooth(since / 0.18))
                sx_, sy_ = sgn * w / 2, top + h * 0.6
                L_ = h * 1.6
                pth = skia.Path(); pth.moveTo(sx_, sy_)
                pth.quadTo(sx_ + sgn * cx_ * L_, sy_ + cy_ * L_, sx_ + sgn * hx_ * L_, sy_ + hy_ * L_)
                c.drawPath(pth, ap)
        c.restore()


# ---------------------------------------------------------------------------------------------
# "What if" series flag character (v17/v18/v02/v05): a FLAT flag rectangle with a thick black border,
# big white eyes with black outlines and black pupils (often heavy-lidded), a small mouth, and thin black
# stick arms/legs. It sits on its country, bobs slightly, pops in.
BADGE_FACES = {
    #            lid(0 open..1 closed), pupil size, mouth, brows(inner,outer) or None
    'neutral':    (0.0, 0.42, 'line', None),
    'bored':      (0.45, 0.42, 'line', None),          # heavy lids (Austria v17)
    'smug':       (0.45, 0.42, 'smirk', None),          # Hungary v17
    'happy':      (0.0, 0.42, 'smile', None),
    'shock':      (0.0, 0.30, 'scream', None),          # screaming mouth with teeth
    'surprised':  (0.0, 0.30, 'o', None),
    'angry':      (0.30, 0.42, 'frown', (0.20, -0.10)),
    'sad':        (0.25, 0.42, 'frown', (-0.18, 0.10)),
    'worried':    (0.0, 0.42, 'wavy', (-0.18, 0.08)),
    'suspicious': (0.55, 0.42, 'line', (0.12, 0.0)),
}


class FlagBadge(Layer):
    """pos = centre of the flag (lon,lat) or ('s',x,y). w = flag width px (at z_ref if given)."""
    z = 62

    def __init__(self, code, pos, t0, t1=1e9, w=200, z_ref=None, exprs='neutral', look=0.0, arms=False,
                 legs=False, puffs=None, move=None, shake=None):
        super().__init__(t0, t1)
        self.code, self.pos, self.w, self.z_ref = code, pos, w, z_ref
        self.exprs, self.look, self.arms, self.legs, self.puffs = exprs, look, arms, legs, puffs
        self.move, self.shake = move, shake
        self.seed = (hash(code) % 97) / 97.0

    def draw(self, c, view, t):
        im = flag_image(self.code)
        s = pop((t - self.t0) / 0.30)
        if self.t1 < 1e8 and t > self.t1 - 0.18:
            s *= clamp((self.t1 - t) / 0.18)
        if s <= 0.01:
            return
        x, y = pos_screen(view, self.pos)
        if self.move:
            m0, m1, to = self.move
            k = smooth((t - m0) / (m1 - m0))
            x2, y2 = pos_screen(view, to)
            x, y = x + (x2 - x) * k, y + (y2 - y) * k
        w = self.w * (2 ** (view.z - self.z_ref) if self.z_ref is not None else 1) * s
        if w < 8:
            return
        h = w * im.height() / im.width()
        h = min(h, w * 0.70)
        tt = t - self.t0 + self.seed * 4
        y += math.sin(tt * 3.0) * w * 0.012
        if self.shake and self.shake[0] <= t <= self.shake[1]:
            x += math.sin(t * 70) * w * 0.03
        bw = max(2.0, w * 0.045)
        ink = skia.Paint(AntiAlias=True, Color4f=rgba('#0d0d0d'), Style=skia.Paint.kStroke_Style, StrokeWidth=bw,
                         StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
        thin = skia.Paint(ink); thin.setStrokeWidth(max(1.5, w * 0.018))
        c.save(); c.translate(x, y)
        rect = skia.Rect(-w / 2, -h / 2, w / 2, h / 2)
        # legs / arms (behind the flag edge)
        if self.legs:
            for sgn in (-1, 1):
                p = skia.Path(); p.moveTo(sgn * w * 0.40, h * 0.45)
                p.quadTo(sgn * w * 0.47, h * 0.62, sgn * w * 0.45, h * 0.80)
                c.drawPath(p, thin)
        if self.arms:
            for sgn in (-1, 1):
                p = skia.Path(); p.moveTo(sgn * w * 0.49, -h * 0.05)
                p.quadTo(sgn * w * 0.60, h * 0.15, sgn * w * 0.52, h * 0.42)
                c.drawPath(p, thin)
        sp = skia.Paint(AntiAlias=True, Color4f=rgba('#000000', 0.35))
        sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(2, w * 0.03)))
        c.drawRect(rect.makeOffset(w * 0.02, w * 0.03), sp)
        c.save(); c.clipRect(rect, doAntiAlias=True)
        c.drawImageRect(im, rect, SAMP, skia.Paint(AntiAlias=True))
        c.restore()
        c.drawRect(rect, ink)
        # face
        expr, _, _ = _timeline(self.exprs, t, 'neutral')
        lid, pup, mouth, brows = BADGE_FACES.get(expr, BADGE_FACES['neutral'])
        er = w * 0.13
        ex = er * 0.96
        ey = -h * 0.06
        blink = ((t + self.seed * 3) % 3.6) < 0.08
        look = math.sin(t * 1.3 + self.seed * 6) * 0.8 if self.look == 'track' else float(self.look)
        for sgn in (-1, 1):
            cx = sgn * ex
            c.drawCircle(cx, ey, er, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff')))
            c.drawCircle(cx + look * er * 0.35, ey + er * (0.12 + 0.35 * lid), er * pup, skia.Paint(AntiAlias=True, Color4f=rgba('#0d0d0d')))
            L = 1.0 if blink else lid
            if L > 0.02:
                yl = ey - er + 2 * er * L
                c.save(); c.clipPath(skia.Path().addCircle(cx, ey, er), doAntiAlias=True)
                c.drawRect(skia.Rect(cx - er, ey - er - 1, cx + er, yl), skia.Paint(Color4f=rgba('#ffffff')))
                c.restore()
                lp = skia.Path(); lp.moveTo(cx - er * 1.02, yl); lp.lineTo(cx + er * 1.02, yl)
                lw = skia.Paint(ink); lw.setStrokeWidth(bw * 0.75)
                c.save(); c.clipPath(skia.Path().addCircle(cx, ey, er * 1.05), doAntiAlias=True)
                c.drawPath(lp, lw); c.restore()
            c.drawCircle(cx, ey, er, thin)
            if brows:
                bi, bo = brows
                bp = skia.Path()
                bp.moveTo(cx - sgn * er * 0.8, ey - er * 1.25 + bi * w * 0.5)
                bp.lineTo(cx + sgn * er * 0.9, ey - er * 1.25 + bo * w * 0.5)
                c.drawPath(bp, thin)
        my = ey + er * 1.65
        mw = w * 0.07
        mp = skia.Path()
        if mouth == 'line':
            mp.moveTo(-mw * 0.8, my); mp.lineTo(mw * 0.8, my); c.drawPath(mp, thin)
        elif mouth == 'smirk':
            mp.moveTo(-mw * 0.6, my + w * 0.004); mp.quadTo(mw * 0.4, my + w * 0.02, mw * 1.0, my - w * 0.03); c.drawPath(mp, thin)
        elif mouth == 'smile':
            mp.moveTo(-mw, my - w * 0.01); mp.quadTo(0, my + w * 0.05, mw, my - w * 0.01); c.drawPath(mp, thin)
        elif mouth == 'frown':
            mp.moveTo(-mw, my + w * 0.025); mp.quadTo(0, my - w * 0.035, mw, my + w * 0.025); c.drawPath(mp, thin)
        elif mouth == 'wavy':
            mp.moveTo(-mw, my); mp.cubicTo(-mw * 0.4, my - w * 0.02, mw * 0.2, my + w * 0.02, mw, my); c.drawPath(mp, thin)
        elif mouth in ('scream', 'o'):
            rw, rh = (w * 0.09, w * 0.075) if mouth == 'scream' else (w * 0.04, w * 0.05)
            r = skia.RRect.MakeRectXY(skia.Rect(-rw, my - rh * 0.4, rw, my + rh), rw * 0.5, rw * 0.5)
            c.drawRRect(r, skia.Paint(AntiAlias=True, Color4f=rgba('#2a0d0d')))
            if mouth == 'scream':
                c.save(); c.clipRRect(r, doAntiAlias=True)
                c.drawRect(skia.Rect(-rw, my - rh * 0.4, rw, my - rh * 0.05), skia.Paint(Color4f=rgba('#ffffff')))
                c.drawRect(skia.Rect(-rw, my + rh * 0.65, rw, my + rh), skia.Paint(Color4f=rgba('#ffffff')))
                c.restore()
            c.drawRRect(r, thin)
        # angry puffs (little white clouds next to the flag, v18 Ireland)
        if self.puffs and self.puffs[0] <= t <= self.puffs[1]:
            for sgn in (-1, 1):
                ph = (t * 2.5 + (0 if sgn < 0 else 0.5)) % 1
                px, py = sgn * (w * 0.58 + ph * w * 0.12), -h * 0.35 - ph * w * 0.10
                pp = skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.85 * (1 - ph)))
                pp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, w * 0.02))
                for k_ in range(3):
                    c.drawCircle(px + (k_ - 1) * w * 0.035, py + (k_ % 2) * w * 0.02, w * 0.035 * (1 + ph), pp)
        c.restore()

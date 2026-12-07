"""Flag characters (refs: waving flag + googly eyes + brows + mouth + thin black arms + tiny speech label).
Pinned to the map at (lon,lat) or on screen. Drawn fully by the engine from assets/flags_v3/<iso2>.png."""
import math, os, functools
import numpy as np
import skia
from .stage import paint, font, draw_text, text_w, pop, smooth, lerp, ease, INTER_B, W, H
from . import geo

FLAGS = os.path.join(os.path.dirname(geo.ROOT), 'assets', 'flags_v3')


@functools.lru_cache(None)
def flag_img(code):
    return skia.Image.open(os.path.join(FLAGS, code + '.png'))


# expression -> (brow_l_deg, brow_r_deg, brow_dy, pupil_scale, mouth)
EX = {
    'neutral': (0, 0, 0, 1.0, 'line'), 'happy': (-8, 8, -0.02, 1.0, 'smile'), 'smug': (14, -4, 0.02, 0.9, 'smirk'),
    'shock': (-14, 14, -0.10, 0.6, 'O'), 'angry': (24, -24, 0.05, 1.0, 'frown'), 'sad': (-22, 22, 0.02, 1.1, 'frown'),
    'worried': (-24, 24, -0.03, 0.9, 'wobble'), 'confused': (18, -6, 0.0, 1.0, 'side'), 'excited': (-10, 10, -0.08, 1.15, 'grin'),
    'sleepy': (0, 0, 0.04, 1.0, 'line'),
}


class FlagChar:
    z = 28; screen = False

    def __init__(self, code, at, t0, t1, w=150, span_ref=None, expr=None, arms=None, lines=None, look=None,
                 grow=None, exit='pop', move=None, z=None, shake=(), globe=False):
        """expr: [(t,'shock'),...]  arms: [(t,'up'|'down'|'hips'|'point_r'|'point_l'|'shrug'|'wave'|'cover')]
        lines: [(t0,t1,'Since when?!')]  grow: (t, factor) scales up over 0.4 s  move: [(t,(lon,lat)),...] glide"""
        self.code, self.at, self.t0, self.t1, self.w, self.span_ref = code, at, t0, t1, w, span_ref
        self.expr = expr or [(t0, 'neutral')]; self.arms = arms or [(t0, 'down')]; self.lines = lines or []
        self.look, self.grow, self.exit, self.move, self.shake = look, grow, exit, move, shake
        if z is not None:
            self.z = z
        self.screen = at[0] == 'screen'; self.globe = globe
        self.seed = sum(map(ord, code))

    def _cur(self, seq, t):
        cur, prev, tc = seq[0][1], seq[0][1], seq[0][0]
        for tt, v in seq:
            if t >= tt:
                prev, cur, tc = cur, v, tt
        return cur, prev, t - tc

    def pos(self, ctx):
        if self.screen:
            return self.at[1], self.at[2]
        at = self.at
        if self.move:
            prev = self.at; pt = self.t0
            for tt, p in self.move:
                if ctx.t >= tt:
                    u = ease((ctx.t - tt) / 0.6)
                    at = (lerp(prev[0], p[0], u), lerp(prev[1], p[1], u))
                    prev = p
        return ctx.pt(*at)

    def draw(self, ctx):
        t = ctx.t; cv = ctx.cv
        x, y = self.pos(ctx)
        sc = 1.0
        if self.span_ref and not self.screen and ctx.cam is not None:
            sc = self.span_ref / (ctx.cam.at(t)[2] * 360)
            sc = max(0.55, min(1.8, sc))          # flags stay readable whatever the zoom
        k = pop(t - self.t0, 0.22)
        if self.exit == 'pop':
            k *= 1 - smooth((t - (self.t1 - 0.18)) / 0.18)
        if self.grow and t > self.grow[0]:
            k *= lerp(1, self.grow[1], ease((t - self.grow[0]) / 0.45))
        if k <= 0.01 or x < -300 or x > W + 300 or y < -300 or y > H + 300:
            return
        sh = 0
        for ts in self.shake:
            if 0 <= t - ts < 0.4:
                sh = 9 * math.sin((t - ts) * 70) * (1 - (t - ts) / 0.4)
        w = self.w; h = w * 0.75
        img = flag_img(self.code)
        cv.save(); cv.translate(x + sh, y + 3 * math.sin(t * 2.3 + self.seed)); cv.scale(sc * k, sc * k)
        # ---- arms behind the flag edges
        arm, parm, dt = self._cur(self.arms, t)
        mix = smooth(dt / 0.2)
        self._arms(cv, w, h, parm, arm, mix, t)
        # ---- waving flag: vertical strips with a travelling sine
        n = 24
        sw = w / n
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-w / 2 + 4, -h / 2 + 8, w, h), 6, 6), paint('#000000', 0.35, blur=8))
        for i in range(n):
            u = i / n
            dy = math.sin(u * 5.0 - t * 5.5 + self.seed) * h * 0.035 * u
            src = skia.Rect.MakeXYWH(img.width() * u, 0, img.width() / n + 1, img.height())
            dst = skia.Rect.MakeXYWH(-w / 2 + i * sw, -h / 2 + dy, sw + 0.8, h)
            cv.drawImageRect(img, src, dst, skia.SamplingOptions(skia.FilterMode.kLinear))
            shade = 0.10 * math.cos(u * 5.0 - t * 5.5 + self.seed) * u
            cv.drawRect(dst, paint('#000000' if shade > 0 else '#ffffff', abs(shade)))
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), 4, 4), paint('#1a1a1a', stroke=3.2))
        # ---- face
        ex, _, _ = self._cur(self.expr, t)
        bl, br, bdy, ps, mouth = EX.get(ex, EX['neutral'])
        er = h * 0.17; ey = -h * 0.08; edx = w * 0.17
        ph = (t + self.seed * 0.13) % 3.4
        blink = 1.0 if ph < 0.09 else 0.0
        lx = (self.look[0] if self.look else math.sin(t * 0.7 + self.seed) * 0.25) * er * 0.35
        for s in (-1, 1):
            cx = s * edx
            if blink or ex == 'sleepy':
                cv.drawLine(cx - er, ey, cx + er, ey, paint('#111111', stroke=4))
                continue
            cv.drawCircle(cx, ey, er, paint('#ffffff')); cv.drawCircle(cx, ey, er, paint('#111111', stroke=3.2))
            cv.drawCircle(cx + lx, ey + er * 0.08, er * 0.48 * ps, paint('#111111'))
            cv.drawCircle(cx + lx - er * 0.15, ey - er * 0.12, er * 0.14, paint('#ffffff'))
            a = math.radians(bl if s < 0 else br) * (-s)
            by = ey - er * 1.25 + bdy * h
            L = er * 0.95
            cv.drawLine(cx - L * math.cos(a), by - L * math.sin(a), cx + L * math.cos(a), by + L * math.sin(a), paint('#111111', stroke=5.5))
        my = h * 0.24; mw = w * 0.11
        talk = any(a <= t <= b for a, b, _ in self.lines)
        st = paint('#111111', stroke=4)
        if talk and mouth in ('line', 'smile', 'smirk', 'frown', 'grin'):
            o = (0.5 + 0.5 * abs(math.sin(t * 16))) * h * 0.11
            r = skia.Rect.MakeLTRB(-mw * 0.7, my - o * 0.35, mw * 0.7, my + o)
            cv.drawOval(r, paint('#5b1418')); cv.drawOval(r, st)
        elif mouth == 'line':
            cv.drawLine(-mw * 0.6, my, mw * 0.6, my, st)
        elif mouth in ('smile', 'grin'):
            p = skia.Path(); p.moveTo(-mw, my - 3); p.quadTo(0, my + h * (0.14 if mouth == 'grin' else 0.09), mw, my - 3)
            if mouth == 'grin':
                p.close(); cv.drawPath(p, paint('#5b1418'))
            cv.drawPath(p, st)
        elif mouth == 'smirk':
            p = skia.Path(); p.moveTo(-mw * 0.6, my + 3); p.quadTo(mw * 0.2, my + 6, mw, my - 8); cv.drawPath(p, st)
        elif mouth == 'frown':
            p = skia.Path(); p.moveTo(-mw, my + 7); p.quadTo(0, my - h * 0.07, mw, my + 7); cv.drawPath(p, st)
        elif mouth == 'O':
            r = skia.Rect.MakeLTRB(-mw * 0.55, my - h * 0.06, mw * 0.55, my + h * 0.13)
            cv.drawOval(r, paint('#5b1418')); cv.drawOval(r, st)
        elif mouth == 'wobble':
            p = skia.Path(); p.moveTo(-mw, my)
            for i in range(1, 7):
                p.lineTo(-mw + i * mw / 3, my + (4 if i % 2 else -4))
            cv.drawPath(p, st)
        elif mouth == 'side':
            cv.drawLine(0, my, mw, my - 5, st)
        # sweat drop when worried/shock
        if ex in ('worried', 'shock'):
            d = (t * 1.3) % 1
            cv.drawCircle(w * 0.42, -h * 0.25 + d * h * 0.4, 7, paint('#9fdcff', 1 - d))
        cv.restore()
        # ---- speech label (tiny white text with a pointer line, like the refs)
        for a, b, txt in self.lines:
            if a <= t <= b:
                kk = pop(t - a, 0.18) * (1 - smooth((t - (b - 0.12)) / 0.12))
                n_chars = max(1, int(len(txt) * min(1, (t - a) / max(0.25, len(txt) * 0.035))))
                f = font(INTER_B, 46)
                ty = y - (h * 0.5 + 70) * sc
                cv.save(); cv.translate(x, ty); cv.scale(kk, kk)
                draw_text(cv, txt[:n_chars], 0, 0, f, color='#ffffff', shadow=0.9, stroke=6, stroke_col='#151515')
                cv.drawLine(0, 14, 0, 50, paint('#ffffff', stroke=3.5))
                cv.restore()

    def _arms(self, cv, w, h, pa, pb, mix, t):
        P = {'down': ((-0.15, 0.95), (0.15, 0.95)), 'up': ((-0.75, -0.85), (0.75, -0.85)),
             'hips': ((-0.35, 0.35), (0.35, 0.35)), 'point_r': ((-0.15, 0.95), (1.25, -0.05)),
             'point_l': ((-1.25, -0.05), (0.15, 0.95)), 'shrug': ((-0.85, -0.35), (0.85, -0.35)),
             'wave': ((-0.15, 0.95), (0.85, -0.9)), 'cover': ((-0.2, 0.05), (0.2, 0.05))}
        A, B = P.get(pa, P['down']), P.get(pb, P['down'])
        for i, s in enumerate((-1, 1)):
            hx = lerp(A[i][0], B[i][0], mix) * w; hy = lerp(A[i][1], B[i][1], mix) * h
            if pb == 'wave' and i == 1:
                hx += math.sin(t * 12) * w * 0.12
            sx, sy = s * w * 0.5, h * 0.12
            ex, ey = s * w * 0.5 + hx * 0.55 + s * w * 0.12, hy
            mx, my = (sx + ex) / 2 + s * 18, (sy + ey) / 2 + 14
            p = skia.Path(); p.moveTo(sx, sy); p.quadTo(mx, my, ex, ey)
            cv.drawPath(p, paint('#111111', stroke=5))
            cv.drawCircle(ex, ey, 8.5, paint('#111111'))

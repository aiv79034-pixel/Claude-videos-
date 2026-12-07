"""Flag characters, GeoBerry style: a flat flag with a thick black outline, big touching googly eyes, thick
brows, a cartoon mouth that talks, thin black noodle arms with elbows, plus our extras: national hats,
props in the hands, emotion effects (steam, tears, sweat, snow, sparkles) and squash-and-stretch motion.
Pinned to the map / globe at (lon,lat) or to the screen with at=('screen', x, y)."""
import math, os, functools
import numpy as np
import skia
from .stage import paint, font, draw_text, pop, smooth, lerp, ease, out_back, INTER_B, W, H
from . import geo

ASSETS = os.path.join(os.path.dirname(geo.ROOT), 'assets')
FLAGS = os.path.join(ASSETS, 'flags_v3')
HATS = os.path.join(ASSETS, 'hats')
INK = '#111111'
FLAG_H = 0.64          # flag height / width (GeoBerry flags are all drawn ~3:2 whatever the real ratio)


@functools.lru_cache(None)
def flag_img(code):
    return skia.Image.open(os.path.join(FLAGS, code + '.png'))


@functools.lru_cache(None)
def hat_img(name):
    return skia.Image.open(os.path.join(HATS, name + '.png'))


@functools.lru_cache(None)
def prop_img(path):
    from .doll import _keyed
    return _keyed(path if os.path.isabs(path) else os.path.join(ASSETS, path))


# hat placement: (width as a fraction of the flag width, how far the hat sinks over the top edge as a
# fraction of the hat height, x offset as a fraction of the flag width, tilt degrees)
HAT_FIT = {
    'uruguay': (1.05, 0.22, 0.0, -4), 'argentina': (1.0, 0.20, 0.0, 5), 'brazil': (0.95, 0.16, 0.0, 0),
    'sweden': (0.92, 0.26, 0.0, 0), 'england': (0.92, 0.16, 0.0, -4), 'germany': (0.98, 0.18, 0.0, -5),
    'italy': (0.98, 0.20, 0.0, 4), 'france': (0.85, 0.30, 0.04, -10), 'croatia': (0.78, 0.18, 0.0, 0),
    'spain': (1.05, 0.22, 0.0, 3),
}

# expression -> brow angle (deg, + = inner end down / cross), brow dy (x h), pupil scale, upper lid (0..1),
# mouth, tilt (deg), look override (lx, ly) or None, effects
EX = {
    'neutral':  dict(brow=0, bdy=0.0, ps=1.0, lid=0.0, mouth='smile_s', tilt=0),
    'happy':    dict(brow=-10, bdy=-0.05, ps=1.0, lid=0.0, mouth='smile', tilt=0, jump=True),
    'excited':  dict(brow=-14, bdy=-0.09, ps=1.12, lid=0.0, mouth='grin', tilt=0, jump=True, fx=('sparkle',)),
    'smug':     dict(brow=12, bdy=0.02, ps=0.9, lid=0.48, mouth='smirk', tilt=-5),
    'proud':    dict(brow=-6, bdy=-0.03, ps=0.95, lid=0.32, mouth='smile', tilt=-3),
    'shock':    dict(brow=-16, bdy=-0.13, ps=0.55, lid=0.0, mouth='O', tilt=0, jump=True),
    'angry':    dict(brow=28, bdy=0.06, ps=0.85, lid=0.22, mouth='frown', tilt=0, fx=('steam', 'red'), shake=True),
    'sad':      dict(brow=-24, bdy=0.0, ps=1.1, lid=0.18, mouth='frown', tilt=7, fx=('tears',), droop=True),
    'worried':  dict(brow=-22, bdy=-0.04, ps=0.85, lid=0.0, mouth='wobble', tilt=0, fx=('sweat',)),
    'confused': dict(brow=16, bdy=0.0, ps=1.0, lid=0.1, mouth='side', tilt=-8, look=(0.6, -0.8)),
    'eyeroll':  dict(brow=-8, bdy=-0.04, ps=0.9, lid=0.3, mouth='flat', tilt=0, look=(0.2, -1.0)),
    'cold':     dict(brow=-20, bdy=-0.02, ps=0.9, lid=0.0, mouth='teeth', tilt=0, fx=('snow', 'blue', 'breath'), shiver=True),
    'sleepy':   dict(brow=0, bdy=0.03, ps=1.0, lid=0.8, mouth='flat', tilt=4),
    'determined': dict(brow=20, bdy=0.04, ps=1.0, lid=0.15, mouth='flat', tilt=0),
}

# hand targets (x, y in flag widths, origin = flag centre) for the RIGHT arm; the left arm mirrors x
POSE = {
    'down': ((-0.60, 0.40), (0.60, 0.40)), 'hips': ((-0.52, 0.27), (0.52, 0.27)),
    'up': ((-0.78, -0.62), (0.78, -0.62)), 'cheer': ((-0.78, -0.62), (0.78, -0.62)),
    'point_r': ((-0.62, 0.36), (1.02, -0.10)), 'point_l': ((-1.02, -0.10), (0.62, 0.36)),
    'shrug': ((-0.86, -0.16), (0.86, -0.16)), 'wave': ((-0.62, 0.36), (0.72, -0.58)),
    'facepalm': ((-0.62, 0.36), (0.10, -0.06)), 'cover': ((-0.12, 0.20), (0.12, 0.20)),
    'think': ((-0.52, 0.27), (0.16, 0.30)), 'fist': ((-0.52, 0.27), (0.80, -0.44)),
    'hug': ((-0.22, 0.14), (0.22, 0.14)), 'hold': ((-0.50, 0.30), (0.50, 0.30)),
    'hold_up': ((-0.26, -0.95), (0.26, -0.95)), 'grab': ((-0.62, 0.36), (0.95, 0.25)),
    'grab_l': ((-0.95, 0.25), (0.62, 0.36)), 'reach': ((-0.95, -0.25), (0.95, -0.25)),
}


# how much the elbow bends out (x the shoulder-hand distance)
BULGE = {'down': 0.14, 'hips': 0.75, 'think': 0.3, 'fist': 0.35, 'cover': 0.35, 'facepalm': 0.3, 'hug': 0.35,
         'hold': 0.25, 'hold_up': 0.25, 'up': 0.18, 'cheer': 0.18}


def _seq(seq, t):
    """-> current value, previous value, seconds since the switch"""
    cur, prev, tc = seq[0][1], seq[0][1], seq[0][0]
    for tt, v in seq:
        if t >= tt:
            prev, cur, tc = cur, v, tt
    return cur, prev, t - tc


def _mixp(a, b, u):
    return (lerp(a[0], b[0], u), lerp(a[1], b[1], u))


class FlagChar:
    z = 28; screen = False

    def __init__(self, code, at, t0, t1, w=150, span_ref=None, expr=None, arms=None, lines=None, look=None,
                 grow=None, exit='pop', move=None, z=None, shake=(), globe=False, hat=None, holds=(), env=None,
                 flip=False, enter='pop'):
        """expr: [(t,'shock'),...]  arms: [(t,'up'|'down'|'hips'|'point_r'|...)]  lines: [(t0,t1,'Since when?!')]
        look: [(t,(lx,ly))] pupils (-1..1)  grow: (t, factor)  move: [(t,(lon,lat)) | (t,(lon,lat),dur,'glide'|'hop'|'fly')]
        hat: name in assets/hats  holds: [(t0,t1,png,size,'r'|'l'|'both')]  env: f(t)->0..1 mouth opening (voice)"""
        self.code, self.at, self.t0, self.t1, self.w, self.span_ref = code, at, t0, t1, w, span_ref
        self.expr = expr or [(t0, 'neutral')]; self.arms = arms or [(t0, 'down')]; self.lines = lines or []
        self.look, self.grow, self.exit, self.move, self.shake = look, grow, exit, move, shake
        self.hat, self.holds, self.env, self.flip, self.enter = hat, holds, env, flip, enter
        if z is not None:
            self.z = z
        self.screen = at[0] == 'screen'; self.globe = globe
        self.seed = sum(map(ord, code)) * 0.37

    # ------------------------------------------------------------------ placement + body motion
    def _move(self, t):
        """-> (lon,lat) and hop offset (px in flag units) for the current time"""
        at, hop = self.at, 0.0
        if not self.move:
            return at, hop
        prev = self.at
        for m in self.move:
            tt, p = m[0], m[1]
            dur = m[2] if len(m) > 2 else 0.6
            kind = m[3] if len(m) > 3 else 'glide'
            if t >= tt:
                u = min(1.0, (t - tt) / dur)
                e = ease(u)
                at = (lerp(prev[0], p[0], e), lerp(prev[1], p[1], e))
                if u < 1:
                    if kind == 'hop':
                        hop = abs(math.sin(math.pi * u * max(1, round(dur / 0.28))))
                    elif kind == 'fly':
                        hop = math.sin(math.pi * u) * 1.6
                prev = p
        return at, hop

    def pos(self, ctx):
        if self.screen:
            return self.at[1], self.at[2]
        at, _ = self._move(ctx.t)
        return ctx.pt(*at)

    def _jump(self, t):
        """vertical offset (flag heights, + = up) from jumpy expression changes"""
        j = 0.0
        for tt, e in self.expr:
            if EX.get(e, {}).get('jump') and 0 <= t - tt < 0.42:
                u = (t - tt) / 0.42
                j = max(j, math.sin(math.pi * u) * (0.55 if e == 'shock' else 0.38))
        return j

    # ------------------------------------------------------------------ draw
    def draw(self, ctx):
        t = ctx.t; cv = ctx.cv
        x, y = self.pos(ctx)
        sc = 1.0
        if self.span_ref and not self.screen and getattr(ctx, 'cam', None) is not None:
            sc = max(0.55, min(1.8, self.span_ref / (ctx.cam.at(t)[2] * 360)))
        u_in = (t - self.t0) / 0.3
        k = 0.0 if u_in <= 0 else out_back(u_in, 2.2)
        if self.exit == 'pop':
            k *= 1 - smooth((t - (self.t1 - 0.2)) / 0.2)
        if self.grow and t > self.grow[0]:
            k *= lerp(1, self.grow[1], ease((t - self.grow[0]) / 0.45))
        if k <= 0.01 or x < -400 or x > W + 400 or y < -400 or y > H + 400:
            return
        w = self.w; h = w * FLAG_H
        ex, pex, dte = _seq(self.expr, t)
        E = EX.get(ex, EX['neutral']); PE = EX.get(pex, EX['neutral'])
        me = smooth(dte / 0.16)                                   # expression blend
        _, hop = self._move(t)
        talk = self._talk(t)
        # ---- body motion: idle bob + breathing, jumps, hops, talk squash, shakes, shivers, tilt
        J = self._jump(t) + hop * 0.35
        bob = math.sin(t * 2.4 + self.seed) * h * 0.035
        sq = 1 + 0.018 * math.sin(t * 2.4 + self.seed + 1.2) + 0.05 * talk
        land = 0.0
        for tt, e in self.expr:
            if EX.get(e, {}).get('jump') and 0 <= t - tt - 0.42 < 0.18:
                land = math.sin(math.pi * (t - tt - 0.42) / 0.18) * 0.12   # squash when landing
        if u_in < 1:
            land -= math.sin(math.pi * u_in) * 0.10                          # stretch while popping in
        sx = (1 + land) / math.sqrt(sq); sy = (1 - land) * sq
        dx = 0.0
        for ts in self.shake:
            if 0 <= t - ts < 0.45:
                dx += w * 0.07 * math.sin((t - ts) * 62) * (1 - (t - ts) / 0.45)
        if E.get('shake') and me > 0.5:
            dx += w * 0.018 * math.sin(t * 55)
        if E.get('shiver'):
            dx += w * 0.014 * math.sin(t * 83 + 1) * me
        tilt = lerp(PE['tilt'], E['tilt'], me) + math.sin(t * 1.7 + self.seed) * 1.2
        if talk > 0:
            tilt += math.sin(t * 6.5) * 2.2
        droop = h * 0.06 * me if E.get('droop') else 0
        cv.save()
        cv.translate(x + dx, y + bob - J * h * sc * k + droop)
        cv.scale(sc * k, sc * k)
        # ground shadow (stays down while the flag jumps)
        if J > 0.02:     # ground shadow stays down while the flag is in the air
            cv.drawOval(skia.Rect.MakeXYWH(-w * 0.36, h * 0.5 + J * h + h * 0.1, w * 0.72, h * 0.16),
                        paint('#000000', 0.25 * min(1, J * 5) / (1 + J * 2), blur=7))
        cv.rotate(tilt)
        cv.scale(sx, sy)
        if self.flip:
            cv.scale(-1, 1)
        self._flag(cv, w, h, t, E, me)
        self._face(cv, w, h, t, E, PE, me, talk)
        self._hat(cv, w, h, t)
        self._arms_and_props(cv, w, h, t, talk)
        self._fx(cv, w, h, t, E, me)
        cv.restore()
        self._speech(ctx, x, y - J * h * sc * k, h, sc, t)

    def _talk(self, t):
        """mouth opening 0..1 while a line is spoken (voice envelope if given, else a syllable rhythm)"""
        for a, b, _ in self.lines:
            if a <= t <= b:
                if self.env:
                    return float(self.env(t))
                u = t - a
                return max(0.0, 0.55 + 0.45 * math.sin(u * 17) * math.sin(u * 5.3 + 1)) * smooth((b - t) / 0.08)
        return 0.0

    def _flag(self, cv, w, h, t, E, me):
        img = flag_img(self.code)
        r = skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h)
        rr = skia.RRect.MakeRectXY(r, w * 0.035, w * 0.035)
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-w / 2 + w * 0.03, -h / 2 + w * 0.045, w, h), w * 0.035, w * 0.035),
                     paint('#000000', 0.38, blur=w * 0.04))
        cv.save(); cv.clipRRect(rr, doAntiAlias=True)
        # flat flag with a very gentle cloth ripple + light from the upper left (GeoBerry flags are flat)
        n = 16; sw = w / n
        for i in range(n):
            u = i / n
            dy = math.sin(u * 4.0 - t * 3.2 + self.seed) * h * 0.012
            src = skia.Rect.MakeXYWH(img.width() * u, 0, img.width() / n + 1, img.height())
            cv.drawImageRect(img, src, skia.Rect.MakeXYWH(-w / 2 + i * sw, -h / 2 + dy - 1, sw + 0.8, h + 2),
                             skia.SamplingOptions(skia.FilterMode.kLinear))
        sh = skia.Paint(AntiAlias=True)
        sh.setShader(skia.GradientShader.MakeLinear([skia.Point(-w / 2, -h / 2), skia.Point(w / 2, h / 2)],
                                                    [skia.Color4f(1, 1, 1, 0.16).toColor(), skia.Color4f(0, 0, 0, 0).toColor(),
                                                     skia.Color4f(0, 0, 0, 0.14).toColor()], [0, 0.5, 1]))
        cv.drawRect(r, sh)
        fx = E.get('fx', ())
        if 'red' in fx:          # angry flush: red glow rising from the bottom of the face
            g = skia.Paint(AntiAlias=True)
            a = (0.55 + 0.1 * math.sin(t * 9)) * me
            g.setShader(skia.GradientShader.MakeRadial(skia.Point(0, h * 0.2), w * 0.55,
                        [skia.Color4f(0.85, 0.05, 0.05, a).toColor(), skia.Color4f(0.85, 0.05, 0.05, 0).toColor()]))
            cv.drawRect(r, g)
        if 'blue' in fx:
            cv.drawRect(r, paint('#8fd3ff', 0.32 * me))
        cv.restore()
        cv.drawRRect(rr, paint(INK, stroke=w * 0.03))

    def _face(self, cv, w, h, t, E, PE, me, talk):
        er = h * 0.19; ey = -h * 0.07; edx = er * 1.04
        # blinking + idle saccades
        ph = (t + self.seed) % 3.7
        blink = 1.0 if ph < 0.06 else (1 - (ph - 0.06) / 0.06 if ph < 0.12 else 0.0)
        if self.look:
            lk, plk, dl = _seq(self.look, t)
            lk = _mixp(plk, lk, smooth(dl / 0.15))
        else:
            sacc = int((t + self.seed) / 1.6)
            rnd = np.random.default_rng(int(self.seed * 100) + sacc)
            lk = (rnd.uniform(-0.6, 0.6), rnd.uniform(-0.25, 0.3))
        if E.get('look') is not None:
            lk = _mixp(lk, E['look'], me)
        lid = max(lerp(PE['lid'], E['lid'], me), blink)
        ps = lerp(PE['ps'], E['ps'], me)
        st = w * 0.022
        for s in (-1, 1):
            cx = s * edx
            cv.drawCircle(cx, ey, er, paint('#ffffff'))
            px, py = cx + lk[0] * er * 0.42, ey + lk[1] * er * 0.42 + er * 0.05
            cv.drawCircle(px, py, er * 0.5 * ps, paint(INK))
            cv.drawCircle(px - er * 0.16 * ps, py - er * 0.17 * ps, er * 0.15 * ps, paint('#ffffff'))
            if lid > 0.01:                          # upper eyelid
                cv.save(); p = skia.Path(); p.addCircle(cx, ey, er); cv.clipPath(p, doAntiAlias=True)
                ly = ey - er + 2 * er * lid
                cv.drawRect(skia.Rect.MakeLTRB(cx - er - 2, ey - er - 2, cx + er + 2, ly), paint('#d8d2c8'))
                cv.drawLine(cx - er, ly, cx + er, ly, paint(INK, stroke=st))
                cv.restore()
            cv.drawCircle(cx, ey, er, paint(INK, stroke=st))
            # thick brow
            a = math.radians(lerp(PE['brow'], E['brow'], me))
            by = ey - er * 1.32 + lerp(PE['bdy'], E['bdy'], me) * h - (0.04 * h if talk > 0.6 else 0)
            L = er * 0.8
            ix, ox = cx - s * L, cx + s * L
            bp = skia.Paint(AntiAlias=True, Color4f=skia.Color4f.FromColor(skia.Color(17, 17, 17)), StrokeWidth=w * 0.04,
                            Style=skia.Paint.kStroke_Style, StrokeCap=skia.Paint.kRound_Cap)
            cv.drawLine(ox, by - math.sin(a) * L * 0.9, ix, by + math.sin(a) * L * 0.9, bp)
        self._mouth(cv, w, h, t, E['mouth'] if me > 0.5 else PE['mouth'], talk)

    def _mouth(self, cv, w, h, t, mouth, talk):
        my = h * 0.27; mw = w * 0.1
        st = paint(INK, stroke=w * 0.024); st.setStrokeCap(skia.Paint.kRound_Cap)
        if talk > 0.05 and mouth not in ('O',):
            o = h * (0.04 + 0.13 * talk); ww = mw * (0.75 + 0.25 * (1 - talk))
            p = skia.Path(); p.moveTo(-ww, my - o * 0.2); p.lineTo(ww, my - o * 0.2)
            p.cubicTo(ww, my + o, -ww, my + o, -ww, my - o * 0.2); p.close()
            cv.drawPath(p, paint('#5b1418'))
            cv.save(); cv.clipPath(p, doAntiAlias=True)
            cv.drawOval(skia.Rect.MakeLTRB(-ww * 0.6, my + o * 0.25, ww * 0.6, my + o * 1.1), paint('#e8707a'))
            cv.restore(); cv.drawPath(p, st)
            return
        p = skia.Path()
        if mouth == 'smile_s':
            p.moveTo(-mw * 0.7, my - 2); p.quadTo(0, my + h * 0.07, mw * 0.7, my - 2); cv.drawPath(p, st)
        elif mouth == 'smile':
            p.moveTo(-mw, my - 4); p.quadTo(0, my + h * 0.12, mw, my - 4); cv.drawPath(p, st)
        elif mouth == 'grin':
            p.moveTo(-mw * 1.1, my - h * 0.03); p.lineTo(mw * 1.1, my - h * 0.03)
            p.cubicTo(mw * 1.0, my + h * 0.2, -mw * 1.0, my + h * 0.2, -mw * 1.1, my - h * 0.03); p.close()
            cv.drawPath(p, paint('#5b1418'))
            cv.save(); cv.clipPath(p, doAntiAlias=True)
            cv.drawRect(skia.Rect.MakeLTRB(-mw * 1.2, my - h * 0.05, mw * 1.2, my + h * 0.025), paint('#ffffff'))
            cv.drawOval(skia.Rect.MakeLTRB(-mw * 0.6, my + h * 0.08, mw * 0.6, my + h * 0.2), paint('#e8707a'))
            cv.restore(); cv.drawPath(p, st)
        elif mouth == 'smirk':
            p.moveTo(-mw * 0.7, my + 2); p.quadTo(mw * 0.2, my + h * 0.05, mw * 0.95, my - h * 0.06); cv.drawPath(p, st)
        elif mouth == 'frown':
            p.moveTo(-mw * 0.85, my + h * 0.06); p.quadTo(0, my - h * 0.07, mw * 0.85, my + h * 0.06); cv.drawPath(p, st)
        elif mouth == 'flat':
            cv.drawLine(-mw * 0.55, my + 2, mw * 0.55, my + 2, st)
        elif mouth == 'side':
            p.moveTo(-mw * 0.2, my + 3); p.quadTo(mw * 0.4, my + 4, mw * 0.8, my - h * 0.04); cv.drawPath(p, st)
        elif mouth == 'O':
            r = skia.Rect.MakeLTRB(-mw * 0.5, my - h * 0.07, mw * 0.5, my + h * 0.13)
            cv.drawOval(r, paint('#5b1418')); cv.drawOval(r, st)
        elif mouth == 'wobble':
            p.moveTo(-mw, my)
            for i in range(1, 7):
                p.lineTo(-mw + i * mw / 3, my + (h * 0.03 if i % 2 else -h * 0.03))
            cv.drawPath(p, st)
        elif mouth == 'teeth':          # chattering teeth (cold)
            o = h * (0.07 + 0.025 * math.sin(t * 40))
            r = skia.Rect.MakeLTRB(-mw, my - o * 0.5, mw, my + o * 0.5)
            cv.drawRRect(skia.RRect.MakeRectXY(r, 4, 4), paint('#ffffff'))
            cv.drawLine(-mw, my, mw, my, paint(INK, stroke=w * 0.012))
            for i in range(1, 4):
                xx = -mw + i * mw / 2
                cv.drawLine(xx, my - o * 0.5, xx, my + o * 0.5, paint(INK, stroke=w * 0.01))
            cv.drawRRect(skia.RRect.MakeRectXY(r, 4, 4), st)

    def _hat(self, cv, w, h, t):
        if not self.hat:
            return
        img = hat_img(self.hat)
        fw, sink, ox, rot = HAT_FIT.get(self.hat, (1.0, 0.2, 0.0, 0))
        hw = w * fw; hh = hw * img.height() / img.width()
        lag = (self._jump(t - 0.07) - self._jump(t)) * h * 0.7          # the hat lags behind jumps
        cv.save(); cv.translate(ox * w, -h / 2 + hh * sink - lag); cv.rotate(rot + math.sin(t * 2.4 + self.seed + 0.6) * 1.5)
        cv.drawImageRect(img, skia.Rect.MakeXYWH(-hw / 2 + w * 0.02, -hh + w * 0.03, hw, hh), skia.SamplingOptions(skia.FilterMode.kLinear),
                         paint('#000000', 0.3))   # soft contact shadow pass below
        cv.drawImageRect(img, skia.Rect.MakeXYWH(-hw / 2, -hh, hw, hh),
                         skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear))
        cv.restore()

    def _hands(self, t, w, h, talk):
        cur, prev, dt = _seq(self.arms, t)
        u = out_back(min(1.0, dt / 0.26), 1.4)
        A, B = POSE.get(prev, POSE['down']), POSE.get(cur, POSE['down'])
        hands = []
        for i in range(2):
            hx, hy = _mixp(A[i], B[i], u)
            if cur == 'wave' and i == 1:
                hx += math.sin(t * 13) * 0.12
            if cur == 'cheer':
                hy += math.sin(t * 14 + i * 2) * 0.05
            if cur == 'fist' and i == 1:
                hy += math.sin(t * 18) * 0.06
            if cur == 'shrug':
                hy -= abs(math.sin(min(1, dt / 0.5) * math.pi)) * 0.06
            if talk > 0 and cur in ('down', 'hips', 'shrug', 'point_r', 'point_l'):   # talking gestures
                g = [math.sin(t * 5.1 + self.seed), math.sin(t * 6.3 + 2)]
                hx += (0.05 * g[0] if i == 1 else 0.03 * g[1]); hy += (-0.08 * abs(g[1]) if i == 1 else -0.02)
            hx += math.sin(t * 2.4 + self.seed + i) * 0.012
            hands.append((hx * w, hy * w))
        return hands, cur, prev, u

    def _arms_and_props(self, cv, w, h, t, talk):
        hands, pose, ppose, pu = self._hands(t, w, h, talk)
        bulge = lerp(BULGE.get(ppose, 0.22), BULGE.get(pose, 0.22), min(1.0, pu))
        held = [hd for hd in self.holds if hd[0] <= t <= hd[1]]
        stw = w * 0.034
        ap = skia.Paint(AntiAlias=True, Color4f=skia.Color4f.FromColor(skia.Color(17, 17, 17)), StrokeWidth=stw,
                        Style=skia.Paint.kStroke_Style, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
        for i, s in enumerate((-1, 1)):
            sx, sy = s * (w / 2 - stw * 0.2), h * 0.1
            hx, hy = hands[i]
            dx, dy = hx - sx, hy - sy
            d = max(1e-3, math.hypot(dx, dy))
            off = d * bulge                               # noodle arm: gentle bend at the elbow
            nx, ny = -dy / d, dx / d                      # perpendicular; pick the one pointing outward/down
            if nx * s + ny * 0.6 < 0:
                nx, ny = -nx, -ny
            exx, eyy = (sx + hx) / 2 + nx * off, (sy + hy) / 2 + ny * off
            p = skia.Path(); p.moveTo(sx, sy); p.quadTo(2 * exx - (sx + hx) / 2, 2 * eyy - (sy + hy) / 2, hx, hy)
            cv.drawPath(p, ap)
            cv.drawCircle(hx, hy, stw * 1.05, paint(INK))
            hands[i] = (hx, hy)
        for a, b, src, size, which in held:
            img = prop_img(src)
            kk = pop(t - a, 0.2) * (1 - smooth((t - (b - 0.15)) / 0.15))
            if which == 'both':
                px, py = (hands[0][0] + hands[1][0]) / 2, (hands[0][1] + hands[1][1]) / 2
            else:
                px, py = hands[1] if which == 'r' else hands[0]
            ph = size * kk; pw = ph * img.width() / img.height()
            cv.drawImageRect(img, skia.Rect.MakeXYWH(px - pw / 2, py - ph * (0.85 if which == 'both' else 0.6), pw, ph),
                             skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear))

    def _fx(self, cv, w, h, t, E, me):
        fx = E.get('fx', ())
        if 'steam' in fx:            # white puffs blowing out of both sides (refs: angry France)
            for s in (-1, 1):
                for j in range(3):
                    u = ((t * 1.6 + j / 3 + (0.5 if s > 0 else 0)) % 1)
                    px = s * (w * 0.55 + u * w * 0.35); py = -h * 0.25 - u * h * 0.5
                    r = w * (0.05 + 0.08 * u)
                    a = me * math.sin(math.pi * u) * 0.95
                    for ox, oy, rr in ((0, 0, 1), (-0.6, 0.3, 0.7), (0.6, 0.35, 0.75)):
                        cv.drawCircle(px + ox * r, py + oy * r, r * rr, paint('#ffffff', a))
        if 'tears' in fx:            # two streams running down from the eyes
            er = h * 0.19
            for s in (-1, 1):
                for j in range(4):
                    u = (t * 1.8 + j / 4) % 1
                    cx = s * er * 1.04 + s * er * 0.5; cy = -h * 0.07 + er * 0.8 + u * h * 0.55
                    cv.drawOval(skia.Rect.MakeXYWH(cx - w * 0.018, cy, w * 0.036, w * 0.05), paint('#6ec6ff', me * (1 - u * 0.6)))
        if 'sweat' in fx:
            u = (t * 1.3) % 1
            p = skia.Path(); cx, cy = w * 0.44, -h * 0.32 + u * h * 0.3; r = w * 0.04
            p.moveTo(cx, cy - r * 1.8); p.quadTo(cx + r * 1.1, cy - r * 0.2, cx, cy + r); p.quadTo(cx - r * 1.1, cy - r * 0.2, cx, cy - r * 1.8)
            cv.drawPath(p, paint('#9fdcff', me * (1 - u * 0.5))); cv.drawPath(p, paint('#2a6f9a', me * 0.8, stroke=2))
        if 'snow' in fx:
            for j in range(9):
                u = (t * 0.45 + j * 0.37) % 1
                px = (((j * 0.618) % 1) - 0.5) * w * 1.8 + math.sin(t * 2 + j) * w * 0.05
                cv.drawCircle(px, -h * 1.2 + u * h * 2.2, w * 0.018, paint('#ffffff', me * math.sin(math.pi * u)))
        if 'breath' in fx:
            u = (t * 0.9) % 1
            cv.drawCircle(w * 0.08, h * 0.32 + u * h * 0.1, w * (0.04 + 0.07 * u), paint('#ffffff', me * 0.5 * (1 - u), blur=3))
        if 'sparkle' in fx:
            for j in range(4):
                u = (t * 1.4 + j / 4) % 1
                ang = j * 1.7 + 0.5
                px, py = math.cos(ang) * w * 0.75, math.sin(ang) * h * 0.95 - h * 0.1
                r = w * 0.05 * math.sin(math.pi * u)
                p = skia.Path(); p.moveTo(px, py - r * 2); p.quadTo(px, py, px + r * 2, py); p.quadTo(px, py, px, py + r * 2)
                p.quadTo(px, py, px - r * 2, py); p.quadTo(px, py, px, py - r * 2)
                cv.drawPath(p, paint('#ffe14d', me))

    def _speech(self, ctx, x, y, h, sc, t):
        cv = ctx.cv
        for a, b, txt in self.lines:
            if a <= t <= b:
                kk = pop(t - a, 0.18) * (1 - smooth((t - (b - 0.12)) / 0.12))
                f = font(INTER_B, 46)
                ty = y - (h * 0.5 + 64) * sc - (self.w * 0.45 * sc if self.hat else 0)
                cv.save(); cv.translate(x, ty); cv.scale(kk, kk)
                draw_text(cv, txt, 0, 0, f, color='#ffffff', shadow=0.9, stroke=7, stroke_col='#151515')
                cv.drawLine(0, 14, 0, 46, paint('#ffffff', stroke=3.5))
                cv.restore()

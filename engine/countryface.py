"""Country characters (like v16's Greenland): a face drawn ON the country itself -- big white googly eyes
with thick outlines and heavy eyelids, brush-stroke eyebrows, a thin mouth -- plus thin black stick arms
coming out of the country's sides. The country fill is a normal Region layer underneath."""
import math
import skia
from .render import Layer, W, H, rgba, clamp, smooth, pop
from .layers import pos_screen
from .dolls import _timeline, lerp_pose, _draw_prop, POSES

INK = '#111111'

# eyelid: 0 = wide open, 1 = closed. brow: (inner_dy, outer_dy) in eye radii (+ = down). mouth kind.
FACES = {
    'neutral':    dict(lid=(0.25, 0.25), brow=(0.0, 0.0), mouth='line'),
    'unimpressed': dict(lid=(0.45, 0.05), brow=(0.35, -0.25), mouth='frown'),
    'smug':       dict(lid=(0.45, 0.45), brow=(0.25, -0.30), mouth='smirk'),
    'happy':      dict(lid=(0.10, 0.10), brow=(-0.20, -0.10), mouth='smile'),
    'angry':      dict(lid=(0.30, 0.30), brow=(0.55, -0.25), mouth='frown'),
    'sad':        dict(lid=(0.35, 0.35), brow=(-0.45, 0.25), mouth='frown'),
    'worried':    dict(lid=(0.10, 0.10), brow=(-0.50, 0.20), mouth='wavy'),
    'shock':      dict(lid=(0.0, 0.0), brow=(-0.60, -0.45), mouth='open'),
    'suspicious': dict(lid=(0.55, 0.55), brow=(0.35, 0.05), mouth='line'),
    'determined': dict(lid=(0.35, 0.35), brow=(0.45, -0.10), mouth='line'),
    'confused':   dict(lid=(0.10, 0.45), brow=(-0.40, 0.30), mouth='wavy'),
}


class CountryFace(Layer):
    """pos=(lon,lat) face centre; size = eye spacing in px at zoom z_ref (scales with the map).
    exprs/arms like Doll ([(t, value)]); look -1..1 or 'track'; props [(t0,t1,'l'|'r','whiteflag')]."""
    z = 64

    def __init__(self, pos, t0, t1=1e9, size=120, z_ref=None, exprs='neutral', arms=None, look=0.0,
                 arm_span=1.6, arm_y=0.9, props=None, grey_at=None, color='#e05a5c'):
        super().__init__(t0, t1)
        self.pos, self.size, self.z_ref = pos, size, z_ref
        self.exprs, self.arms, self.look = exprs, arms, look
        self.arm_span, self.arm_y, self.props, self.grey_at = arm_span, arm_y, props or [], grey_at
        self.lid_color = color      # eyelids take the country's fill colour

    def draw(self, c, view, t):
        k = pop((t - self.t0) / 0.3)
        a = 1.0
        if self.t1 < 1e8:
            a = clamp((self.t1 - t) / 0.25)
        if k <= 0.01 or a <= 0:
            return
        x, y = pos_screen(view, self.pos)
        S = self.size * (2 ** (view.z - self.z_ref) if self.z_ref is not None else 1) * k
        if S < 8:
            return
        expr, prev, since = _timeline(self.exprs, t, 'neutral')
        f = FACES.get(expr, FACES['neutral'])
        er = S * 0.42                     # eye radius
        ex = S * 0.55                     # eye offset from centre
        grey = clamp((t - self.grey_at) / 0.4) if self.grey_at is not None else 0
        ink = rgba(INK, a)
        thick = skia.Paint(AntiAlias=True, Color4f=ink, Style=skia.Paint.kStroke_Style, StrokeWidth=max(1.5, er * 0.13),
                           StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
        look = self.look
        if look == 'track':
            look = math.sin(t * 1.4)
        look = float(look)
        blink = (t % 3.4) < 0.08
        c.save()
        c.translate(x, y)
        # ---- arms (behind nothing; thin black lines from the country's sides)
        if self.arms:
            pose_all, prev_all, since_a = _timeline(self.arms, t, 'rest')
            ap = skia.Paint(AntiAlias=True, Color4f=ink, Style=skia.Paint.kStroke_Style,
                            StrokeWidth=max(1.5, er * 0.09), StrokeCap=skia.Paint.kRound_Cap)
            L_ = S * 3.2
            for sgn in (-1, 1):
                (cx_, cy_), (hx_, hy_) = lerp_pose(prev_all, pose_all, smooth(since_a / 0.2))
                sx, sy = sgn * S * self.arm_span, S * self.arm_y
                hand = (sx + sgn * hx_ * L_, sy + hy_ * L_)
                p = skia.Path(); p.moveTo(sx, sy)
                p.quadTo(sx + sgn * cx_ * L_, sy + cy_ * L_, *hand)
                c.drawPath(p, ap)
                for (p0, p1, which, kind) in self.props:
                    if p0 <= t <= p1 and ((which == 'r') == (sgn > 0)):
                        _draw_prop(c, kind, hand, sgn, S * 2.6, er * 0.09, a, t)
        # ---- eyes
        for i, sgn in enumerate((-1, 1)):
            cx = sgn * ex
            c.drawCircle(cx, 0, er, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', a)))
            pr = er * 0.50
            px = cx + look * er * 0.38
            py = er * 0.10
            c.drawCircle(px, py, pr, skia.Paint(AntiAlias=True, Color4f=ink))
            c.drawCircle(px - pr * 0.35, py - pr * 0.35, pr * 0.28, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', a)))
            lid = 1.0 if blink else f['lid'][i]
            if lid > 0.02:
                # heavy upper eyelid: fill the top part of the eye with the face colour-ish dark line
                yl = -er + 2 * er * lid
                # eyelid: filled with a skin-less look -> draw as thick black lid line + shade above
                lidp = skia.Path()
                lidp.moveTo(cx - er * 1.08, yl + er * 0.05)
                lidp.quadTo(cx, yl - er * 0.22, cx + er * 1.08, yl + er * 0.05)
                c.save()
                c.clipPath(skia.Path().addCircle(cx, 0, er * 1.02), doAntiAlias=True)
                cover = skia.Path(); cover.moveTo(cx - er * 1.2, -er * 1.2); cover.lineTo(cx + er * 1.2, -er * 1.2)
                cover.lineTo(cx + er * 1.2, yl + er * 0.05); cover.quadTo(cx, yl - er * 0.22, cx - er * 1.2, yl + er * 0.05)
                cover.close()
                c.drawPath(cover, skia.Paint(AntiAlias=True, Color4f=rgba(self.lid_color, a)))
                c.restore()
                lw = skia.Paint(thick); lw.setStrokeWidth(er * 0.20)
                c.drawPath(lidp, lw)
            c.drawCircle(cx, 0, er, thick)
            # brush eyebrow
            bi, bo = f['brow']
            yi, yo = -er * 1.35 + bi * er, -er * 1.35 + bo * er
            xi, xo = cx - sgn * er * 0.85, cx + sgn * er * 0.95
            bp = skia.Path()
            bp.moveTo(xi, yi)
            bp.quadTo((xi + xo) / 2, min(yi, yo) - er * 0.45, xo, yo)
            bp.quadTo((xi + xo) / 2, min(yi, yo) - er * 0.20, xi, yi)
            bp.close()
            c.drawPath(bp, skia.Paint(AntiAlias=True, Color4f=ink))
            bw = skia.Paint(thick); bw.setStrokeWidth(er * 0.10)
            c.drawPath(bp, bw)
        # ---- mouth
        my = er * 2.0
        mw = er * 0.75
        m = f['mouth']
        mp = skia.Path()
        ml = skia.Paint(thick); ml.setStrokeWidth(max(1.5, er * 0.10))
        if m == 'line':
            mp.moveTo(-mw * 0.7, my); mp.lineTo(mw * 0.7, my); c.drawPath(mp, ml)
        elif m == 'frown':
            mp.moveTo(-mw, my + er * 0.25); mp.quadTo(0, my - er * 0.35, mw, my + er * 0.25); c.drawPath(mp, ml)
        elif m == 'smile':
            mp.moveTo(-mw, my - er * 0.15); mp.quadTo(0, my + er * 0.55, mw, my - er * 0.15); c.drawPath(mp, ml)
        elif m == 'smirk':
            mp.moveTo(-mw * 0.8, my + er * 0.05); mp.quadTo(mw * 0.3, my + er * 0.2, mw * 1.0, my - er * 0.3); c.drawPath(mp, ml)
        elif m == 'wavy':
            mp.moveTo(-mw, my); mp.cubicTo(-mw * 0.4, my - er * 0.3, mw * 0.2, my + er * 0.3, mw, my); c.drawPath(mp, ml)
        else:
            rr = er * 0.45
            mp.addOval(skia.Rect(-rr * 0.8, my - rr * 0.6, rr * 0.8, my + rr))
            c.drawPath(mp, skia.Paint(AntiAlias=True, Color4f=rgba('#3a0f12', a)))
            c.drawPath(mp, ml)
        c.restore()

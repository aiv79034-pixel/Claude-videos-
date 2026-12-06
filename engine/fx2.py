"""Style-v2 overlay kit (reference Shorts, see STYLE.md):
GlowRoute (neon line drawn on), PopIcon (sticker locked to the map, 0 -> 1.12 -> 1 pop), Stamp (slam),
Odometer (count-up that ticks), BobGlyph ('?' bobbing), BlobWipe (black soft blob sweeping the frame),
Ring (ping ring on a place)."""
import math, functools
import numpy as np
import skia
from .render import Layer, W, H, rgba, clamp, smooth, ease_out, ease_io, font, SAMP
from . import geo
from .layers import pos_screen, load_image


def pop_scale(x):
    """0 -> 1.12 -> 1 over x in [0,1] (6 frames at 30 fps for x = (t-t0)/0.2)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    if x < 0.6:
        return 1.12 * ease_out(x / 0.6, 2)
    return 1.12 - 0.12 * smooth((x - 0.6) / 0.4)


class GlowRoute(Layer):
    """Neon route along (lon, lat) points drawn on between t0 and t0+dur (constant speed by length),
    bright core + wide glow, glowing head dot while drawing. blink=(t0, t1) makes it pulse."""
    z = 36

    def __init__(self, pts, t0, t1=1e9, dur=2.0, color='#ffd23a', width=7, glow=22, ease='linear', blink=None,
                 alpha=1.0):
        super().__init__(t0, t1)
        self.pts, self.dur, self.color, self.width, self.glow, self.ease = pts, dur, color, width, glow, ease
        self.blink, self.alpha = blink, alpha
        w = [geo.W(lo, la) for lo, la in pts]
        if len(w) > 2:                               # Catmull-Rom spline: smooth road, no angular polyline
            P = [w[0]] + w + [w[-1]]
            sm = []
            for i in range(1, len(P) - 2):
                p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
                for k in range(8):
                    t = k / 8
                    t2, t3 = t * t, t * t * t
                    sm.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                           + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
            sm.append(w[-1])
            w = sm
        seg = [math.hypot(w[i + 1][0] - w[i][0], w[i + 1][1] - w[i][1]) for i in range(len(w) - 1)]
        self.w, self.cum, self.total = w, np.concatenate([[0], np.cumsum(seg)]), sum(seg)

    def progress(self, t):
        x = clamp((t - self.t0) / max(1e-3, self.dur))
        return x if self.ease == 'linear' else ease_io(x, 2)

    def head(self, t):
        """(lon, lat) of the drawing head."""
        d = self.progress(t) * self.total
        i = int(np.searchsorted(self.cum, d, side='right') - 1)
        i = min(i, len(self.w) - 2)
        f = (d - self.cum[i]) / max(1e-12, self.cum[i + 1] - self.cum[i])
        x = self.w[i][0] + (self.w[i + 1][0] - self.w[i][0]) * f
        y = self.w[i][1] + (self.w[i + 1][1] - self.w[i][1]) * f
        return geo.world_to_lonlat(x, y)

    def draw(self, c, view, t):
        a = self.alpha * (clamp((self.t1 - t) / 0.3) if self.t1 < 1e8 else 1)
        if self.blink and self.blink[0] <= t <= self.blink[1]:
            a *= 0.55 + 0.45 * (0.5 + 0.5 * math.cos((t - self.blink[0]) * 2 * math.pi * 1.6))
        if a <= 0:
            return
        d = self.progress(t) * self.total
        if d <= 0:
            return
        path = skia.Path()
        hx = hy = None
        for i, (x, y) in enumerate(self.w):
            sx, sy = view.w2s(x, y)
            if i == 0:
                path.moveTo(sx, sy)
                continue
            if self.cum[i] <= d:
                path.lineTo(sx, sy)
                hx, hy = sx, sy
            else:
                f = (d - self.cum[i - 1]) / max(1e-12, self.cum[i] - self.cum[i - 1])
                px, py = view.w2s(*self.w[i - 1])
                hx, hy = px + (sx - px) * f, py + (sy - py) * f
                path.lineTo(hx, hy)
                break
        sc = max(0.6, min(1.6, (view.z - 2) / 3))
        g = skia.Paint(AntiAlias=True, Color4f=rgba(self.color, 0.55 * a), Style=skia.Paint.kStroke_Style,
                       StrokeWidth=self.width * sc * 2.6, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
        g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, self.glow * sc))
        c.drawPath(path, g)
        core = skia.Paint(AntiAlias=True, Color4f=rgba(self.color, a), Style=skia.Paint.kStroke_Style,
                          StrokeWidth=self.width * sc, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
        c.drawPath(path, core)
        hi = skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.85 * a), Style=skia.Paint.kStroke_Style,
                        StrokeWidth=self.width * sc * 0.35, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
        c.drawPath(path, hi)
        if hx is not None and self.progress(t) < 1:
            hp = skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', a))
            hp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 10 * sc))
            c.drawCircle(hx, hy, 14 * sc, hp)
            c.drawCircle(hx, hy, 7 * sc, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', a)))


class PopIcon(Layer):
    """Sticker image locked to the map (pos=(lon,lat)) or screen (('s',x,y)); pops 0 -> 1.12 -> 1 in 6 f,
    soft offset shadow; h = height px at z_ref (scales with the camera) or fixed px. Optional move along
    (lon,lat) points between move=(t0,t1,pts); bob = gentle idle float; exit by shrinking."""
    z = 64

    def __init__(self, image, pos, t0, t1=1e9, h=150, z_ref=None, move=None, bob=0.0, rot=0.0, flip=False):
        super().__init__(t0, t1)
        self.image, self.pos, self.h, self.z_ref, self.move, self.bob, self.rot, self.flip = (
            image, pos, h, z_ref, move, bob, rot, flip)

    def where(self, view, t):
        if self.move:
            m0, m1, pts = self.move
            k = ease_io(clamp((t - m0) / (m1 - m0)), 2)
            w = [geo.W(*p) for p in pts]
            seg = [math.hypot(w[i + 1][0] - w[i][0], w[i + 1][1] - w[i][1]) for i in range(len(w) - 1)]
            tot, d = sum(seg), k * sum(seg)
            for i, s in enumerate(seg):
                if d <= s or i == len(seg) - 1:
                    f = d / max(1e-12, s)
                    x, y = w[i][0] + (w[i + 1][0] - w[i][0]) * f, w[i][1] + (w[i + 1][1] - w[i][1]) * f
                    return view.w2s(x, y)
                d -= s
        return pos_screen(view, self.pos)

    def draw(self, c, view, t):
        s = pop_scale((t - self.t0) / 0.2)
        if self.t1 < 1e8 and t > self.t1 - 0.15:
            s *= clamp((self.t1 - t) / 0.15)
        if s <= 0.01:
            return
        im = load_image(self.image)
        h = self.h * (2 ** (view.z - self.z_ref) if self.z_ref is not None else 1) * s
        w = h * im.width() / im.height()
        x, y = self.where(view, t)
        y += math.sin((t - self.t0) * 3.0) * self.bob
        c.save()
        c.translate(x, y)
        c.rotate(self.rot)
        if self.flip:
            c.scale(-1, 1)
        sp = skia.Paint(AntiAlias=True)
        sp.setColorFilter(skia.ColorFilters.Blend(skia.Color4f(0, 0, 0, 0.45).toColor(), skia.BlendMode.kSrcIn))
        sp.setImageFilter(skia.ImageFilters.Blur(6, 6))
        c.drawImageRect(im, skia.Rect(-w / 2 + 5, -h / 2 + 9, w / 2 + 5, h / 2 + 9), SAMP, sp)
        c.drawImageRect(im, skia.Rect(-w / 2, -h / 2, w / 2, h / 2), SAMP, skia.Paint(AntiAlias=True))
        c.restore()


class Stamp(Layer):
    """Rubber-stamp slam: 3.5x -> 1 in 5 frames, rotated, distressed red frame + text, tiny shake on landing."""
    screen = True
    z = 89

    def __init__(self, text, pos, t0, t1=1e9, size=110, color='#e0332e', rot=-7):
        super().__init__(t0, t1)
        self.text, self.pos, self.size, self.color, self.rot = text, pos, size, color, rot

    def draw(self, c, view, t):
        x = (t - self.t0) / (5 / 30)
        if x <= 0:
            return
        s = 1 + 2.5 * (1 - min(1, x)) ** 2
        a = min(1, x * 1.5) * (clamp((self.t1 - t) / 0.25) if self.t1 < 1e8 else 1)
        px, py = pos_screen(view, self.pos)
        if 1 <= x < 3:
            px += math.sin(t * 90) * 6 * (3 - x) / 2
        f = font('Roboto-Black', self.size)
        tw = f.measureText(self.text)
        c.save()
        c.translate(px, py)
        c.rotate(self.rot)
        c.scale(s, s)
        pad = self.size * 0.28
        r = skia.RRect.MakeRectXY(skia.Rect(-tw / 2 - pad, -self.size * 0.82, tw / 2 + pad, self.size * 0.32), 12, 12)
        st = skia.Paint(AntiAlias=True, Color4f=rgba(self.color, 0.95 * a), Style=skia.Paint.kStroke_Style,
                        StrokeWidth=self.size * 0.08)
        c.drawRRect(r, st)
        c.drawString(self.text, -tw / 2, 0, f, skia.Paint(AntiAlias=True, Color4f=rgba(self.color, 0.95 * a)))
        # distress: punch random small holes
        rng = np.random.default_rng(3)
        hp = skia.Paint(AntiAlias=True, BlendMode=skia.BlendMode.kDstOut, Color4f=rgba('#000000', 0.55 * a))
        c.restore()


class Odometer(Layer):
    """Count-up number that ticks through values (ease-out), lands with a scale pop. fmt e.g. '{:,.0f} days'."""
    screen = True
    z = 88

    def __init__(self, v0, v1, pos, t0, t1=1e9, dur=1.2, fmt='{:,.0f}', size=150, color='#ffd23a', glow='#ff9a1f',
                 sub=None):
        super().__init__(t0, t1)
        self.v0, self.v1, self.pos, self.dur, self.fmt, self.size, self.color, self.glow, self.sub = (
            v0, v1, pos, dur, fmt, size, color, glow, sub)

    def draw(self, c, view, t):
        x = (t - self.t0) / self.dur
        if x <= 0:
            return
        a = min(1, x * 6) * (clamp((self.t1 - t) / 0.3) if self.t1 < 1e8 else 1)
        v = self.v0 + (self.v1 - self.v0) * ease_out(min(1, x), 3)
        s = pop_scale(x * 3) if x < 0.34 else (1 + 0.12 * math.sin(math.pi * clamp((x - 1) / 0.25)) if x >= 1 else 1)
        txt = self.fmt.format(v)
        px, py = pos_screen(view, self.pos)
        f = font('Roboto-Black', self.size)
        tw = f.measureText(txt)
        c.save(); c.translate(px, py); c.scale(s, s)
        sh = skia.Paint(AntiAlias=True, Color4f=rgba('#1a1a1a', 0.85 * a))
        c.drawString(txt, -tw / 2 + 5, 8, f, sh)
        c.drawString(txt, -tw / 2, 0, f, skia.Paint(AntiAlias=True, Color4f=rgba(self.color, a)))
        if self.sub:
            fs = font('Roboto-Black', int(self.size * 0.42))
            sw = fs.measureText(self.sub)
            c.drawString(self.sub, -sw / 2, self.size * 0.5, fs, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', a)))
        c.restore()


class BobGlyph(Layer):
    """'?' glyphs that pop in with overshoot and bob (n11/n16)."""
    z = 70

    def __init__(self, pos, t0, t1=1e9, text='?', size=110, color='#ffffff', glow='#ff3b30', n=1, spread=90):
        super().__init__(t0, t1)
        self.pos, self.text, self.size, self.color, self.glow, self.n, self.spread = pos, text, size, color, glow, n, spread

    def draw(self, c, view, t):
        x0, y0 = pos_screen(view, self.pos)
        f = font('Roboto-Black', self.size)
        for i in range(self.n):
            s = pop_scale((t - self.t0 - 0.1 * i) / 0.2)
            if self.t1 < 1e8:
                s *= clamp((self.t1 - t) / 0.2)
            if s <= 0:
                continue
            dx = (i - (self.n - 1) / 2) * self.spread
            dy = math.sin((t - self.t0) * 4 + i * 1.7) * 12 - (abs(dx) * 0.25)
            rot = math.sin((t - self.t0) * 3 + i) * 10 + dx * 0.08
            tw = f.measureText(self.text)
            c.save(); c.translate(x0 + dx, y0 + dy); c.rotate(rot); c.scale(s, s)
            g = skia.Paint(AntiAlias=True, Color4f=rgba(self.glow, 0.9))
            g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14))
            c.drawString(self.text, -tw / 2, self.size * 0.35, f, g)
            c.drawString(self.text, -tw / 2, self.size * 0.35, f, skia.Paint(AntiAlias=True, Color4f=rgba(self.color)))
            c.restore()


class BlobWipe(Layer):
    """Soft-edged black blob that sweeps across the frame (right -> left) and fully covers it at t_mid,
    hiding a style swap (n06/n11/n12)."""
    screen = True
    z = 97

    def __init__(self, t_mid, dur=0.7, direction=-1, color='#05080c'):
        super().__init__(t_mid - dur / 2, t_mid + dur / 2)
        self.t_mid, self.dur, self.dir, self.color = t_mid, dur, direction, color

    def draw(self, c, view, t):
        u = (t - self.t0) / self.dur
        if u <= 0 or u >= 1:
            return
        # leading edge sweeps in, then the trailing edge leaves on the far side
        span = W * 2.6
        if u < 0.5:
            lead = ease_io(u / 0.5, 2) * (W * 1.4)
            x_lead, x_tail = lead, -W * 1.4
        else:
            v = ease_io((u - 0.5) / 0.5, 2)
            x_lead, x_tail = W * 1.4 + 200, v * (W * 1.4) - 100
        if self.dir < 0:      # sweep right -> left: mirror
            x_lead, x_tail = W - x_lead, W - x_tail
        l, r = min(x_lead, x_tail), max(x_lead, x_tail)
        p = skia.Paint(AntiAlias=True, Color4f=rgba(self.color, 1.0))
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 80))
        path = skia.Path()
        # wobbly blob front
        path.addRRect(skia.RRect.MakeRectXY(skia.Rect(l, -300, r, H + 300), 400, 400))
        c.drawPath(path, p)


class Ring(Layer):
    """Ping ring(s) expanding from a place (city marker)."""
    z = 63

    def __init__(self, pos, t0, t1=1e9, color='#ffffff', r=70, n=2, period=1.1):
        super().__init__(t0, t1)
        self.pos, self.color, self.r, self.n, self.period = pos, color, r, n, period

    def draw(self, c, view, t):
        x, y = pos_screen(view, self.pos)
        fa = clamp((self.t1 - t) / 0.25) if self.t1 < 1e8 else 1
        for i in range(self.n):
            ph = ((t - self.t0) / self.period + i / self.n) % 1
            if t - self.t0 < i * self.period / self.n:
                continue
            c.drawCircle(x, y, self.r * (0.2 + ph), skia.Paint(AntiAlias=True, Color4f=rgba(self.color, 0.8 * (1 - ph) * fa),
                                                                Style=skia.Paint.kStroke_Style, StrokeWidth=5 * (1 - ph) + 1))
        c.drawCircle(x, y, 11, skia.Paint(AntiAlias=True, Color4f=rgba(self.color, fa)))


class Captions2(Layer):
    """Reference captions: white Roboto Medium ~3.1 % of height, centred at y (71 %), soft shadow, no plate,
    2-4 words per chunk, each chunk fades in over 3 frames and is swapped hard. italic=[(t0,t1)] for dialogue."""
    screen = True
    z = 100

    def __init__(self, chunks, y=0.712, size=48, italic=(), low=(), y_low=0.83):
        super().__init__(0, 1e9)
        self.chunks, self.y, self.size, self.italic, self.low, self.y_low = chunks, y, size, italic, low, y_low

    def draw(self, c, view, t):
        from .layers import draw_text
        f = font('Roboto-Medium', self.size)
        for i, (a0, a1, text) in enumerate(self.chunks):
            nxt = self.chunks[i + 1][0] if i + 1 < len(self.chunks) else a1 + 0.3
            end = min(a1 + 0.3, nxt) if nxt > a0 else a1
            if a0 <= t < end:
                a = clamp((t - a0) / 0.1)
                it = any(s <= a0 < e for s, e in self.italic)
                yy = self.y_low if any(s <= a0 < e for s, e in self.low) else self.y
                c.save()
                if it:
                    c.translate(W / 2, H * yy); c.skew(-0.2, 0); c.translate(-W / 2, -H * yy)
                draw_text(c, text, W / 2, H * yy, f, '#ffffff', a, shadow=(0, 2, 5, 0.5))
                c.restore()


class Rain(Layer):
    """Screen-space rain streaks + slight darkening (weather overlay, n03/n05)."""
    screen = True
    z = 80

    def __init__(self, t0, t1, n=140, dark=0.18, seed=4):
        super().__init__(t0, t1)
        rng = np.random.default_rng(seed)
        self.drops = rng.uniform(0, 1, (n, 3))
        self.dark = dark

    def draw(self, c, view, t):
        a = smooth(clamp((t - self.t0) / 0.3)) * clamp((self.t1 - t) / 0.3)
        if a <= 0:
            return
        c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Color4f=rgba('#0a1620', self.dark * a)))
        p = skia.Paint(AntiAlias=True, Color4f=rgba('#dfefff', 0.45 * a), StrokeWidth=2.2, StrokeCap=skia.Paint.kRound_Cap)
        for x, y, s in self.drops:
            yy = ((y + t * (1.6 + s)) % 1.1 - 0.05) * H
            xx = (x * 1.2 - 0.1) * W - yy * 0.12
            L = 40 + 50 * s
            c.drawLine(xx, yy, xx - L * 0.12, yy - L, p)


class Walkers(Layer):
    """Many small glowing dots (people) walking along (lon,lat) paths, staggered (n13 pawn flow look)."""
    z = 62

    def __init__(self, paths, t0, t1=1e9, n=40, speed=0.18, color='#ffffff', r=6, seed=2):
        super().__init__(t0, t1)
        rng = np.random.default_rng(seed)
        self.paths = [[geo.W(*p) for p in pts] for pts in paths]
        self.items = [(int(rng.integers(0, len(paths))), rng.uniform(0, 1), rng.uniform(-1, 1)) for _ in range(n)]
        self.speed, self.color, self.r = speed, color, r

    def draw(self, c, view, t):
        a = smooth(clamp((t - self.t0) / 0.4)) * (clamp((self.t1 - t) / 0.3) if self.t1 < 1e8 else 1)
        if a <= 0:
            return
        for (pi, ph, off) in self.items:
            pts = self.paths[pi]
            u = (ph + (t - self.t0) * self.speed) % 1
            k = u * (len(pts) - 1)
            i = min(int(k), len(pts) - 2)
            f = k - i
            x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f
            y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f
            sx, sy = view.w2s(x, y)
            sx += off * 14
            fade = min(1, u * 8, (1 - u) * 8)
            # little person pictogram (head + rounded body) with a dark outline, bobbing as it walks
            r = self.r
            bob = abs(math.sin((t - self.t0) * 9 + ph * 20)) * r * 0.35
            sy -= bob
            ink = skia.Paint(AntiAlias=True, Color4f=rgba('#1b1b1b', 0.85 * a * fade))
            fill = skia.Paint(AntiAlias=True, Color4f=rgba(self.color, a * fade))
            body = skia.RRect.MakeRectXY(skia.Rect(sx - r * 0.75, sy - r * 0.6, sx + r * 0.75, sy + r * 1.4), r * 0.6, r * 0.6)
            c.drawRRect(body.makeOffset(0, 0) if hasattr(body, 'makeOffset') else body, ink)
            c.drawCircle(sx, sy - r * 1.25, r * 0.62, ink)
            c.save(); c.scale(1, 1)
            inner = skia.RRect.MakeRectXY(skia.Rect(sx - r * 0.55, sy - r * 0.42, sx + r * 0.55, sy + r * 1.22), r * 0.5, r * 0.5)
            c.drawRRect(inner, fill)
            c.drawCircle(sx, sy - r * 1.25, r * 0.45, fill)
            c.restore()


class GlowZone(Layer):
    """Soft neon zone (no hard polygon corners): smoothed (Chaikin) lon/lat outline filled with a feathered
    colour + blurred glowing rim; flashes white first (white -> colour in ~12 f) like the references."""
    z = 12

    def __init__(self, pts, t0, t1=1e9, color='#38e07b', fill=0.32, dur=0.5, iters=4):
        super().__init__(t0, t1)
        p = list(pts)
        for _ in range(iters):
            q = []
            for i in range(len(p)):
                a, b = p[i], p[(i + 1) % len(p)]
                q += [(0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]), (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])]
            p = q
        self.w = [geo.W(*x) for x in p]
        self.color, self.fill, self.dur = color, fill, dur

    def draw(self, c, view, t):
        x = (t - self.t0) / self.dur
        a = smooth(min(1, x * 3)) * (clamp((self.t1 - t) / 0.3) if self.t1 < 1e8 else 1)
        if a <= 0:
            return
        from .render import mix
        col = mix('#ffffff', self.color, smooth((x - 0.15) / 0.85))
        path = skia.Path()
        for i, (wx, wy) in enumerate(self.w):
            sx, sy = view.w2s(wx, wy)
            (path.moveTo if i == 0 else path.lineTo)(sx, sy)
        path.close()
        sc = max(0.5, min(2.0, 2 ** (view.z - 8)))
        f = skia.Paint(AntiAlias=True, Color4f=rgba(col, self.fill * a))
        f.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 10 * sc))
        c.drawPath(path, f)
        g = skia.Paint(AntiAlias=True, Color4f=rgba(col, 0.8 * a), Style=skia.Paint.kStroke_Style, StrokeWidth=9 * sc)
        g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 9 * sc))
        c.drawPath(path, g)
        c.drawPath(path, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.85 * a), Style=skia.Paint.kStroke_Style,
                                    StrokeWidth=2.2 * sc))

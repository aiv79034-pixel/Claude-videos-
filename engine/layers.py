"""Overlay layers: country fills, labels (serif / ink-pencil / handwriting / plate),
hand-drawn circles & arrows, routes, years, captions, speech text, icons, flags."""
import math, os, functools
import numpy as np
import skia
from shapely.geometry import Polygon, MultiPolygon
from .render import (Layer, W, H, FPS, font, rgba, mix, clamp, smooth, ease_out, ease_io, pop, fade, SAMP, ROOT)
from . import geo

# ---------------------------------------------------------------- text helpers

def set_trim(paint, k):
    """draw-on effect: show the first k (0..1) of a path. No effect once fully drawn."""
    if k < 0.999:
        e = skia.TrimPathEffect.Make(0, max(0.001, k))
        if e is not None:
            paint.setPathEffect(e)


def text_width(text, f, spacing=0.0):
    return f.measureText(text) + spacing * max(0, len(text) - 1)


def draw_text(c, text, x, y, f, color='#ffffff', alpha=1.0, align='center', shadow=None,
              rot=0.0, sx=1.0, spacing=0.0, stroke=None, glow=None):
    """y = baseline. shadow=(dx,dy,blur,alpha). stroke=(width,color). glow=(blur,color,alpha)."""
    if alpha <= 0.003:
        return
    w = text_width(text, f, spacing) * sx
    c.save()
    c.translate(x, y)
    if rot:
        c.rotate(rot)
    c.scale(sx, 1)
    ox = {'center': -w / 2 / sx, 'left': 0, 'right': -w / sx}[align]

    def run(paint):
        if spacing:
            xx = ox
            for ch in text:
                c.drawString(ch, xx, 0, f, paint)
                xx += f.measureText(ch) + spacing
        else:
            c.drawString(text, ox, 0, f, paint)
    if glow:
        b, col, ga = glow
        p = skia.Paint(AntiAlias=True, Color4f=rgba(col, ga * alpha))
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, b))
        run(p)
        run(p)
    if shadow:
        dx, dy, b, sa = shadow
        p = skia.Paint(AntiAlias=True, Color4f=rgba('#000000', sa * alpha))
        if b:
            p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, b))
        c.save(); c.translate(dx, dy); run(p); c.restore()
    if stroke:
        sw, sc = stroke
        p = skia.Paint(AntiAlias=True, Color4f=rgba(sc, alpha), Style=skia.Paint.kStroke_Style, StrokeWidth=sw)
        p.setStrokeJoin(skia.Paint.kRound_Join)
        run(p)
    run(skia.Paint(AntiAlias=True, Color4f=rgba(color, alpha)))
    c.restore()


@functools.lru_cache(None)
def pencil_noise():
    """Alpha mask with fine paper-tooth grain for pencil-looking text."""
    rng = np.random.default_rng(3)
    a = rng.random((512, 512)).astype(np.float32)
    from scipy import ndimage
    a = ndimage.gaussian_filter(a, 0.7)
    a = (a - a.min()) / (a.max() - a.min())
    streak = ndimage.gaussian_filter(rng.random((512, 512)), (0.5, 4))
    streak = (streak - streak.min()) / (streak.max() - streak.min())
    alpha = np.clip(0.45 + 0.75 * a * 0.6 + 0.4 * streak, 0, 1)
    img = np.zeros((512, 512, 4), np.uint8)
    img[..., 3] = (alpha * 255).astype(np.uint8)
    im = skia.Image.fromarray(img, colorType=skia.ColorType.kRGBA_8888_ColorType)
    return im.makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat)


def pos_screen(view, pos):
    if pos[0] == 's':
        return pos[1], pos[2]
    return view.ll2s(pos[0], pos[1])

# ---------------------------------------------------------------- region fills

_path_cache = {}


def geom_path(geom, view, key):
    """Screen-space skia path for a world geometry (simplified per zoom bucket)."""
    zb = round(view.z * 2) / 2
    ck = (key, zb)
    g = _path_cache.get(ck)
    if g is None:
        tol = 0.4 / (256 * 2 ** zb)
        from shapely.geometry.polygon import orient
        g = geom.simplify(tol, preserve_topology=True)
        parts = g.geoms if isinstance(g, MultiPolygon) else [g]
        g = MultiPolygon([orient(p, 1.0) for p in parts if p.geom_type == 'Polygon' and not p.is_empty])
        _path_cache[ck] = g
    path = skia.Path()
    path.setFillType(skia.PathFillType.kWinding)
    S = view.S
    ox, oy = -view.x * S + W / 2 + view.sx, -view.y * S + H / 2 + view.sy
    x0, y0, x1, y1 = view.bounds(pad=200)
    polys = g.geoms if isinstance(g, MultiPolygon) else [g]
    for p in polys:
        bx0, by0, bx1, by1 = p.bounds
        if bx1 < x0 or bx0 > x1 or by1 < y0 or by0 > y1:
            continue
        for ring in [p.exterior] + list(p.interiors):
            cs = np.asarray(ring.coords)
            if len(cs) < 3:
                continue
            sx = cs[:, 0] * S + ox
            sy = cs[:, 1] * S + oy
            path.moveTo(sx[0], sy[0])
            for a, b in zip(sx[1:], sy[1:]):
                path.lineTo(a, b)
            path.close()
    return path


class Region(Layer):
    """Coloured territory.
    colors: [(t, '#hex')] -- colour changes crossfade over 0.35 s (first one animates in by `anim`).
    anim: 'fade' | 'flash' (white -> colour) | 'wipe' (radial reveal from `origin`).
    style: 'vintage' (opaque, dark ink outline, drop shadow) or 'sat' (85%, soft outline)."""
    z = 10

    def __init__(self, geom, colors, t0, t1=1e9, anim='flash', dur=0.35, origin=None, style='vintage',
                 opacity=None, outline=None, glow=None, pulse=False, out='fade', label=None, shiny=True):
        super().__init__(t0, t1)
        self.geom = geom
        self.colors = colors if isinstance(colors, list) else [(t0, colors)]
        self.anim, self.dur, self.origin, self.style = anim, dur, origin, style
        self.opacity = opacity if opacity is not None else {'vintage': 0.97, 'pastel': 0.80}.get(style, 0.86)
        self.outline = outline
        self.glow, self.pulse, self.out = glow, pulse, out
        self.shiny = shiny
        self.key = id(self)

    def color_at(self, t):
        cur = self.colors[0][1]
        for i, (tc, col) in enumerate(self.colors[1:], 1):
            if t >= tc:
                prev = cur
                cur = mix(prev, col, smooth((t - tc) / 0.35))
        return cur

    def draw(self, c, view, t):
        a = 1.0
        x = (t - self.t0) / self.dur
        col = self.color_at(t)
        if self.anim == 'fade':
            a = smooth(x)
        elif self.anim == 'flash':
            a = smooth(x * 1.6)
            col = mix('#ffffff', col, smooth((x - 0.25) / 0.75))
        if self.t1 < 1e8:
            a *= clamp((self.t1 - t) / 0.3)
        if a <= 0:
            return
        path = geom_path(self.geom, view, self.key)
        c.save()
        if self.anim == 'wipe' and x < 1:
            ox, oy = pos_screen(view, self.origin) if self.origin else (W / 2, H / 2)
            r = ease_io(x, 2) * 1.2 * math.hypot(W, H)
            c.clipPath(skia.Path().addCircle(ox, oy, max(1, r)), doAntiAlias=True)
        if self.style == 'pastel':
            # multiply the colour into the satellite relief (keeps the terrain visible), then lift with a normal pass
            c.drawPath(path, skia.Paint(AntiAlias=True, Color4f=rgba(col, self.opacity * a)))
            lp = skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.92 * a), Style=skia.Paint.kStroke_Style,
                            StrokeWidth=2.6, StrokeJoin=skia.Paint.kRound_Join)
            c.drawPath(path, lp)
            c.restore()
            return
        # drop shadow (raised paper cut-out)
        sp = skia.Paint(AntiAlias=True, Color4f=rgba('#000000', 0.38 * a))
        sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 5))
        c.save(); c.translate(3, 5); c.drawPath(path, sp); c.restore()
        if self.glow:
            gp = skia.Paint(AntiAlias=True, Color4f=rgba(self.glow, 0.8 * a), Style=skia.Paint.kStroke_Style, StrokeWidth=10)
            gp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 12))
            c.drawPath(path, gp)
        op = self.opacity
        if self.pulse:
            op *= 0.85 + 0.15 * math.sin((t - self.t0) * 6)
        # --- glossy fill: base colour + light-from-upper-left gradient + inner rim light + soft outer glow
        b = path.computeTightBounds()
        if self.shiny:
            gl = skia.Paint(AntiAlias=True, Color4f=rgba(col, 0.55 * a))
            gl.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kOuter_BlurStyle, 9))
            c.drawPath(path, gl)
        fp = skia.Paint(AntiAlias=True, Color4f=rgba(col, op * a))
        c.drawPath(path, fp)
        if self.shiny and b.width() > 4:
            c.save()
            c.clipPath(path, doAntiAlias=True)
            sh = skia.GradientShader.MakeLinear(
                [skia.Point(b.left(), b.top()), skia.Point(b.right(), b.bottom())],
                [rgba('#ffffff', 0.26 * a).toColor(), rgba('#ffffff', 0.0).toColor(), rgba('#000000', 0.22 * a).toColor()],
                [0.0, 0.5, 1.0])
            c.drawRect(b, skia.Paint(Shader=sh))
            rim = skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.55 * a), Style=skia.Paint.kStroke_Style,
                             StrokeWidth=5)
            rim.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 3))
            c.save(); c.translate(1.5, 2.0); c.drawPath(path, rim); c.restore()
            c.restore()
        ol = self.outline or ('#161616' if self.style == 'vintage' else '#ffffff')
        lw = 2.4 if self.style == 'vintage' else 1.8
        lp = skia.Paint(AntiAlias=True, Color4f=rgba(ol, a * (0.95 if self.style == 'vintage' else 0.85)),
                        Style=skia.Paint.kStroke_Style, StrokeWidth=lw)
        lp.setStrokeJoin(skia.Paint.kRound_Join)
        c.drawPath(path, lp)
        c.restore()

# ---------------------------------------------------------------- labels

LABEL_STYLES = {
    # serif white names on top of fills ("France", "Britain")
    'serif': dict(font='Tinos-Regular', size=46, color='#ffffff', alpha=0.88, shadow=(1, 2, 3, 0.45)),
    # yellow title serif ("Louisiana")
    'title': dict(font='Tinos-Regular', size=74, color='#f5dc2f', shadow=(2, 3, 4, 0.6)),
    # engraved/pencil capitals written on vintage land ("NORWAY", "SAQQAQ CULTURE")
    'ink': dict(font='Tinos-Regular', size=44, color='#1b1a17', alpha=0.9, sx=0.80, upper=True, pencil=True),
    # big faint era text printed on the map ("2500 BC", "985 AD")
    'era': dict(font='CormorantGaramond-SemiBold', size=120, color='#5a6470', alpha=0.38),
    # satellite white plate label ("Greenland", "Denmark")
    'plate': dict(font='Roboto-Medium', size=40, color='#1e1e1e', plate=True),
    # serif with soft shadow on satellite ("United Kingdom", "Birmingham")
    'sat': dict(font='PlayfairDisplay-Regular', size=64, color='#ffffff', shadow=(2, 4, 5, 0.6)),
    # handwriting marker ("Why???", "Doomsday Plane")
    'hand': dict(font='GochiHand', size=96, color='#ffffff', shadow=(2, 4, 4, 0.55), write=True),
    # bold sans white ("Bering Strait", "Diomede Islands")
    'bold': dict(font='Roboto-Bold', size=64, color='#ffffff', shadow=(2, 4, 6, 0.55)),
}


class Label(Layer):
    """Text on the map. pos=(lon,lat) or ('s',x,y). style from LABEL_STYLES; kwargs override.
    scale_with_zoom: label grows/shrinks with the camera like printed map text (z_ref = zoom at size)."""
    z = 30

    def __init__(self, text, pos, t0, t1=1e9, style='serif', rot=0.0, z_ref=None, anim='fade', **kw):
        super().__init__(t0, t1)
        self.text, self.pos, self.rot = text, pos, rot
        st = dict(LABEL_STYLES[style])
        st.update(kw)
        self.st = st
        if st.get('upper'):
            self.text = text.upper()
        self.z_ref, self.anim = z_ref, anim

    def draw(self, c, view, t):
        st = self.st
        a = fade(t, self.t0, self.t1, 0.25, 0.25) * st.get('alpha', 1.0)
        if a <= 0:
            return
        x, y = pos_screen(view, self.pos)
        size = st['size']
        if self.z_ref is not None:
            size *= 2 ** (view.z - self.z_ref)
        if size < 6 or size > 900:
            return
        s = 1.0
        if self.anim == 'pop':
            s = pop((t - self.t0) / 0.3)
        f = font(st['font'], size * s)
        sx = st.get('sx', 1.0)
        spacing = st.get('spacing', 0.0) * size
        c.save()
        if st.get('write'):
            # handwriting: reveal left -> right
            k = ease_out((t - self.t0) / max(0.25, 0.06 * len(self.text)), 2)
            w = text_width(self.text, f) * sx
            c.translate(x, y); c.rotate(self.rot)
            c.clipRect(skia.Rect(-w / 2 - 20, -size * 1.5, -w / 2 - 20 + (w + 40) * k, size))
            c.rotate(-self.rot); c.translate(-x, -y)
        if st.get('plate'):
            w = text_width(self.text, f) + size * 0.6
            h = size * 1.25
            rr = skia.RRect.MakeRectXY(skia.Rect(x - w / 2, y - h * 0.78, x + w / 2, y + h * 0.22 + 4), 6, 6)
            sp = skia.Paint(AntiAlias=True, Color4f=rgba('#000000', 0.35 * a))
            sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 5))
            c.save(); c.translate(0, 3); c.drawRRect(rr, sp); c.restore()
            c.drawRRect(rr, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.96 * a)))
        if st.get('pencil'):
            c.saveLayer()
            draw_text(c, self.text, x, y, f, st['color'], a, rot=self.rot, sx=sx, spacing=spacing)
            p = skia.Paint(Shader=pencil_noise())
            p.setBlendMode(skia.BlendMode.kDstIn)
            c.drawRect(skia.Rect(0, 0, W, H), p)
            c.restore()
        else:
            draw_text(c, self.text, x, y, f, st['color'], a, shadow=st.get('shadow'), rot=self.rot, sx=sx,
                      spacing=spacing, stroke=st.get('stroke'), glow=st.get('glow'))
        c.restore()

# ---------------------------------------------------------------- hand-drawn marks

def wobble_ellipse(cx, cy, rx, ry, rot=-12, turns=1.12, seed=0):
    path = skia.Path()
    rng = np.random.default_rng(seed)
    ph = rng.random(3) * 6.28
    n = 120
    th0 = -1.9
    for i in range(n + 1):
        u = i / n
        th = th0 + u * turns * 2 * math.pi
        k = 1 + 0.035 * math.sin(3 * th + ph[0]) + 0.02 * math.sin(5 * th + ph[1]) + 0.05 * u
        ex, ey = rx * k * math.cos(th), ry * k * math.sin(th)
        cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        px, py = cx + ex * cr - ey * sr, cy + ex * sr + ey * cr
        if i == 0:
            path.moveTo(px, py)
        else:
            path.lineTo(px, py)
    return path


class Circle(Layer):
    """Hand-drawn loop around something, drawn on in `dur` seconds. size in screen px (or z_ref)."""
    z = 40

    def __init__(self, pos, rx, ry, t0, t1=1e9, color='#ffffff', width=7, dur=0.5, rot=-12, z_ref=None, seed=0):
        super().__init__(t0, t1)
        self.pos, self.rx, self.ry, self.color, self.width = pos, rx, ry, color, width
        self.dur, self.rot, self.z_ref, self.seed = dur, rot, z_ref, seed

    def draw(self, c, view, t):
        a = fade(t, self.t0, self.t1, 0.01, 0.2)
        k = ease_io((t - self.t0) / self.dur, 2)
        x, y = pos_screen(view, self.pos)
        s = 2 ** (view.z - self.z_ref) if self.z_ref is not None else 1
        path = wobble_ellipse(x, y, self.rx * s, self.ry * s, self.rot, seed=self.seed)
        p = skia.Paint(AntiAlias=True, Color4f=rgba(self.color, a), Style=skia.Paint.kStroke_Style,
                       StrokeWidth=self.width, StrokeCap=skia.Paint.kRound_Cap)
        set_trim(p, k)
        sh = skia.Paint(p)
        sh.setColor4f(rgba('#000000', 0.35 * a))
        sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 3))
        c.save(); c.translate(2, 3); c.drawPath(path, sh); c.restore()
        c.drawPath(path, p)


class Arrow(Layer):
    """Hand-drawn curved arrow from a to b (screen or lon/lat), bulge = curvature (fraction of length).
    kind: 'thin' (ink pen, e.g. SAQQAQ CULTURE pointer), 'bold' (white chunky arrow), 'scribble'."""
    z = 40

    def __init__(self, a, b, t0, t1=1e9, color='#ffffff', width=6, bulge=0.25, dur=0.4, head=26, shadow=True):
        super().__init__(t0, t1)
        self.a, self.b, self.color, self.width, self.bulge = a, b, color, width, bulge
        self.dur, self.head, self.shadow = dur, head, shadow

    def draw(self, c, view, t):
        al = fade(t, self.t0, self.t1, 0.01, 0.2)
        k = ease_out((t - self.t0) / self.dur, 2)
        ax, ay = pos_screen(view, self.a)
        bx, by = pos_screen(view, self.b)
        mx, my = (ax + bx) / 2, (ay + by) / 2
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy) or 1
        cx, cy = mx - dy * self.bulge, my + dx * self.bulge
        path = skia.Path()
        path.moveTo(ax, ay)
        path.quadTo(cx, cy, bx, by)
        p = skia.Paint(AntiAlias=True, Color4f=rgba(self.color, al), Style=skia.Paint.kStroke_Style,
                       StrokeWidth=self.width, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
        paths = [(path, k)]
        if k > 0.85:
            # arrow head along end tangent
            tx, ty = bx - cx, by - cy
            tl = math.hypot(tx, ty) or 1
            tx, ty = tx / tl, ty / tl
            hk = (k - 0.85) / 0.15
            hp = skia.Path()
            for sgn in (1, -1):
                ang = math.radians(150 * sgn)
                hx = tx * math.cos(ang) - ty * math.sin(ang)
                hy = tx * math.sin(ang) + ty * math.cos(ang)
                hp.moveTo(bx, by)
                hp.lineTo(bx + hx * self.head * hk, by + hy * self.head * hk)
            paths.append((hp, 1))
        for pth, kk in paths:
            pp = skia.Paint(p)
            if kk < 1:
                set_trim(pp, kk)
            if self.shadow:
                sh = skia.Paint(pp)
                sh.setColor4f(rgba('#000000', 0.35 * al))
                sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 3))
                c.save(); c.translate(2, 3); c.drawPath(pth, sh); c.restore()
            c.drawPath(pth, pp)


class Scribble(Layer):
    """Hand-drawn double underline swoosh (under 'Why???')."""
    z = 41

    def __init__(self, pos, width, t0, t1=1e9, color='#ffffff', dur=0.35, rot=-4):
        super().__init__(t0, t1)
        self.pos, self.w, self.color, self.dur, self.rot = pos, width, color, dur, rot

    def draw(self, c, view, t):
        a = fade(t, self.t0, self.t1, 0.01, 0.2)
        k = ease_out((t - self.t0) / self.dur, 2)
        x, y = pos_screen(view, self.pos)
        w = self.w
        path = skia.Path()
        path.moveTo(x - w / 2, y + 6)
        path.cubicTo(x - w / 6, y - 4, x + w / 4, y - 6, x + w / 2, y - 2)
        path.cubicTo(x + w / 6, y + 4, x - w / 4, y + 10, x - w / 2 + 20, y + 16)
        c.save(); c.translate(x, y); c.rotate(self.rot); c.translate(-x, -y)
        p = skia.Paint(AntiAlias=True, Color4f=rgba(self.color, a), Style=skia.Paint.kStroke_Style,
                       StrokeWidth=4.5, StrokeCap=skia.Paint.kRound_Cap)
        set_trim(p, k)
        c.drawPath(path, p)
        c.restore()


class Route(Layer):
    """Animated dashed route along (lon,lat) points; optional travelling layer via .follow()."""
    z = 35

    def __init__(self, pts, t0, t1=1e9, draw_dur=1.0, color='#ffffff', width=6, dashed=True, head=True, curve=0.18):
        super().__init__(t0, t1)
        self.pts, self.draw_dur, self.color, self.width = pts, draw_dur, color, width
        self.dashed, self.head, self.curve = dashed, head, curve

    def _path(self, view):
        ps = [view.ll2s(*p) for p in self.pts]
        path = skia.Path()
        path.moveTo(*ps[0])
        for (ax, ay), (bx, by) in zip(ps, ps[1:]):
            mx, my = (ax + bx) / 2, (ay + by) / 2
            dx, dy = bx - ax, by - ay
            path.quadTo(mx - dy * self.curve, my + dx * self.curve, bx, by)
        return path

    def point_at(self, view, u):
        path = self._path(view)
        meas = skia.PathMeasure(path, False)
        L = meas.getLength()
        pt, tan = meas.getPosTan(clamp(u) * L)
        return (pt.x(), pt.y()), (tan.x(), tan.y())

    def draw(self, c, view, t):
        a = fade(t, self.t0, self.t1, 0.01, 0.3)
        k = ease_io((t - self.t0) / self.draw_dur, 2)
        path = self._path(view)
        p = skia.Paint(AntiAlias=True, Color4f=rgba(self.color, a), Style=skia.Paint.kStroke_Style,
                       StrokeWidth=self.width, StrokeCap=skia.Paint.kRound_Cap)
        meas = skia.PathMeasure(path, False)
        L = meas.getLength()
        if L <= 0:
            return
        seg = skia.Path()
        meas.getSegment(0, max(1, L * k), seg, True)
        if self.dashed:
            p.setPathEffect(skia.DashPathEffect.Make([self.width * 0.1, self.width * 2.6], -t * 40))
            p.setStrokeWidth(self.width * 1.35)
        sh = skia.Paint(p)
        sh.setColor4f(rgba('#000000', 0.35 * a))
        sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 3))
        c.save(); c.translate(2, 3); c.drawPath(seg, sh); c.restore()
        c.drawPath(seg, p)
        if self.head and k > 0.02:
            pt, tan = meas.getPosTan(L * k)
            tx, ty = tan.x(), tan.y()
            hs = self.width * 3.2
            hp = skia.Path()
            hp.moveTo(pt.x() + tx * hs * 0.6, pt.y() + ty * hs * 0.6)
            hp.lineTo(pt.x() - tx * hs * 0.6 - ty * hs * 0.6, pt.y() - ty * hs * 0.6 + tx * hs * 0.6)
            hp.lineTo(pt.x() - tx * hs * 0.6 + ty * hs * 0.6, pt.y() - ty * hs * 0.6 - tx * hs * 0.6)
            hp.close()
            c.drawPath(hp, skia.Paint(AntiAlias=True, Color4f=rgba(self.color, a)))

# ---------------------------------------------------------------- screen text

class Year(Layer):
    """Big serif year/number in the middle of the screen (1802, 1261)."""
    screen = True
    z = 80

    def __init__(self, text, t0, t1, pos=('s', W / 2, H * 0.44), size=230, color='#f4f1ea',
                 fontname='CormorantGaramond-SemiBold', on_map=False):
        super().__init__(t0, t1)
        self.text, self.pos, self.size, self.color, self.fontname = text, pos, size, color, fontname
        self.screen = not on_map

    def draw(self, c, view, t):
        a = fade(t, self.t0, self.t1, 0.2, 0.25)
        s = 1.08 - 0.08 * ease_out((t - self.t0) / 0.35)
        x, y = pos_screen(view, self.pos)
        draw_text(c, self.text, x, y, font(self.fontname, self.size * s), self.color, a,
                  shadow=(3, 6, 8, 0.55))


class Big(Layer):
    """Slammed keyword/number: heavy sans with coloured glow (ENEMIES, 2 miles, Unpredictable)."""
    screen = True
    z = 85

    def __init__(self, text, t0, t1, pos=('s', W / 2, H * 0.30), size=150, color='#ffffff', glow='#ff2a2a',
                 fontname='Roboto-Black', rot=-4, spread=False):
        super().__init__(t0, t1)
        self.text, self.pos, self.size, self.color, self.glow = text, pos, size, color, glow
        self.fontname, self.rot, self.spread = fontname, rot, spread

    def draw(self, c, view, t):
        a = fade(t, self.t0, self.t1, 0.05, 0.2)
        s = pop((t - self.t0) / 0.28)
        x, y = pos_screen(view, self.pos)
        sp = 0.0
        if self.spread:
            sp = self.size * 0.35 * smooth((t - self.t0 - 0.6) / 0.5)
        draw_text(c, self.text, x, y, font(self.fontname, self.size * s), self.color, a, rot=self.rot,
                  glow=(18, self.glow, 0.9) if self.glow else None, shadow=(0, 4, 6, 0.4), spacing=sp)


class Captions(Layer):
    """Bottom captions: list of (t0, t1, text). Roboto Medium white, soft shadow, ~71% height,
    0.15 s crossfade between chunks."""
    screen = True
    z = 100

    def __init__(self, chunks, y=0.712, size=50, fontname='Roboto-Medium'):
        super().__init__(0, 1e9)
        self.chunks, self.y, self.size, self.fontname = chunks, y, size, fontname

    def draw(self, c, view, t):
        f = font(self.fontname, self.size)
        for (a0, a1, text) in self.chunks:
            if a0 - 0.01 <= t <= a1 + 0.16:
                a = clamp((t - a0) / 0.12) * clamp((a1 + 0.15 - t) / 0.15)
                draw_text(c, text, W / 2, H * self.y, f, '#ffffff', a, shadow=(0, 2, 4, 0.6))

    @staticmethod
    def from_words(words, max_words=3, max_chars=22, gap=0.35):
        """words: [(t0,t1,word)] from TTS alignment -> chunks of 1-4 words, broken at punctuation/pauses."""
        chunks, cur = [], []
        for i, (t0, t1, w) in enumerate(words):
            cur.append((t0, t1, w))
            nxt = words[i + 1] if i + 1 < len(words) else None
            txt = ' '.join(x[2] for x in cur)
            brk = (nxt is None or len(cur) >= max_words or w[-1] in '.,!?;:' or
                   len(txt + ' ' + (nxt[2] if nxt else '')) > max_chars or (nxt and nxt[0] - t1 > gap))
            if brk:
                end = nxt[0] if nxt and nxt[0] - t1 < 0.6 else t1 + 0.25
                chunks.append((cur[0][0], end, txt))
                cur = []
        return chunks


class Speech(Layer):
    """Doll dialogue: small white bold text above a doll with a thin curved tail line."""
    screen = False
    z = 70

    def __init__(self, text, pos, t0, t1, size=40, highlight=None, tail=True, color='#ffffff'):
        super().__init__(t0, t1)
        self.text, self.pos, self.size, self.highlight, self.tail, self.color = text, pos, size, highlight, tail, color

    def draw(self, c, view, t):
        a = fade(t, self.t0, self.t1, 0.12, 0.12)
        x, y = pos_screen(view, self.pos)
        f = font('Roboto-Bold', self.size)
        lines = self.text.split('\n')
        lh = self.size * 1.12
        y0 = y - lh * (len(lines) - 1)
        for i, ln in enumerate(lines):
            ly = y0 + i * lh
            if self.highlight and self.highlight[0] in ln:
                word, col = self.highlight
                pre, post = ln.split(word, 1)
                wt = text_width(ln, f)
                xx = x - wt / 2
                for part, pc in ((pre, self.color), (word, col), (post, self.color)):
                    draw_text(c, part, xx, ly, f, pc, a, align='left', shadow=(0, 2, 3, 0.7))
                    xx += text_width(part, f)
            else:
                draw_text(c, ln, x, ly, f, self.color, a, shadow=(0, 2, 3, 0.7))
        if self.tail:
            p = skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', a * 0.95), Style=skia.Paint.kStroke_Style,
                           StrokeWidth=2.5, StrokeCap=skia.Paint.kRound_Cap)
            path = skia.Path()
            path.moveTo(x, y + 14)
            path.quadTo(x + 10, y + 40, x + 2, y + 62)
            c.drawPath(path, p)

# ---------------------------------------------------------------- images / icons

@functools.lru_cache(None)
def load_image(path):
    return skia.Image.open(path)


class Icon(Layer):
    """PNG prop on the map (ship, castle, money...). height in px at z_ref (or fixed if z_ref None).
    path_route=(Route, u0, u1) moves it along a route. Pops in, bobs."""
    z = 50

    def __init__(self, image, pos, t0, t1=1e9, h=120, z_ref=None, bob=4, path=None, flip=False, rot=0, shadow=True):
        super().__init__(t0, t1)
        self.image = image if not isinstance(image, str) else image
        self.pos, self.h, self.z_ref, self.bob, self.path, self.flip, self.rot = pos, h, z_ref, bob, path, flip, rot
        self.shadow = shadow

    def img(self):
        return load_image(self.image) if isinstance(self.image, str) else self.image

    def draw(self, c, view, t):
        im = self.img()
        s = pop((t - self.t0) / 0.3)
        if t > self.t1 - 0.2:
            s *= clamp((self.t1 - t) / 0.2)
        if s <= 0:
            return
        if self.path:
            route, u0, u1, d0, d1 = self.path
            (x, y), _ = route.point_at(view, u0 + (u1 - u0) * ease_io((t - d0) / (d1 - d0), 2))
        else:
            x, y = pos_screen(view, self.pos)
        h = self.h * (2 ** (view.z - self.z_ref) if self.z_ref is not None else 1) * s
        w = h * im.width() / im.height()
        y += math.sin((t - self.t0) * 4.2) * self.bob
        c.save()
        c.translate(x, y)
        c.rotate(self.rot + math.sin((t - self.t0) * 3.1) * 1.5)
        if self.flip:
            c.scale(-1, 1)
        if self.shadow:
            sp = skia.Paint(AntiAlias=True)
            sp.setImageFilter(skia.ImageFilters.DropShadowOnly(6, 8, 5, 5, rgba('#000000', 0.4).toColor()))
            c.drawImageRect(im, skia.Rect(-w / 2, -h / 2, w / 2, h / 2), SAMP, sp)
        c.drawImageRect(im, skia.Rect(-w / 2, -h / 2, w / 2, h / 2), SAMP, skia.Paint(AntiAlias=True))
        c.restore()


class Flash(Layer):
    screen = True
    z = 200

    def __init__(self, t0, dur=0.25, color='#ffffff', peak=0.8):
        super().__init__(t0, t0 + dur)
        self.dur, self.color, self.peak = dur, color, peak

    def draw(self, c, view, t):
        a = self.peak * (1 - (t - self.t0) / self.dur)
        c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Color4f=rgba(self.color, a)))


class Vehicle(Layer):
    """2.5D moving vehicle along a (lon, lat) path.
    kind='plane': top-down art (nose UP), rotates to its heading, banks, flies at altitude alt_z (parallax via
                  camera depth), drops a soft shadow on the map offset by altitude, leaves a contrail.
    kind='ship':  3/4-view art (bow RIGHT), flips to face its direction, bobs/rolls on the water and leaves a
                  widening V-shaped foam wake behind it.
    h = size in px at zoom z_ref."""
    z = 75

    def __init__(self, image, pts, t0, t1, move=(None, None), kind='plane', h=160, z_ref=3.5, alt_z=None,
                 contrail=True, wake=True, curve=0.0, props=()):
        super().__init__(t0, t1)
        self.props = props          # [(x, y, r)] propeller centres/radius as fractions of the art
        self.image, self.kind, self.h, self.z_ref = image, kind, h, z_ref
        self.route = Route(pts, 0, 1e9, curve=curve)
        self.m0 = move[0] if move[0] is not None else t0
        self.m1 = move[1] if move[1] is not None else t1
        self.alt_z = alt_z if alt_z is not None else (z_ref + 2.2 if kind == 'plane' else None)
        self.contrail, self.wake = contrail, wake

    def _u(self, t):
        return clamp((t - self.m0) / max(1e-3, self.m1 - self.m0))

    def draw(self, c, view, t):
        im = load_image(self.image)
        a = fade(t, self.t0, self.t1, 0.25, 0.25)
        if a <= 0:
            return
        u = self._u(t)
        (x, y), (tx, ty) = self.route.point_at(view, u)
        heading = math.degrees(math.atan2(ty, tx))           # 0 = east (screen)
        s = 2 ** (view.z - self.z_ref)
        h = self.h * s
        w = h * im.width() / im.height()
        if self.kind == 'plane':
            m = 1.0
            if self.alt_z is not None:
                from .clouds import magnification
                mm = magnification(view.z, self.alt_z)
                m = mm if mm else 1.0
            px, py = W / 2 + (x - W / 2) * m, H / 2 + (y - H / 2) * m
            # bank into turns: compare heading a bit ahead
            (_, _), (tx2, ty2) = self.route.point_at(view, min(1, u + 0.03))
            turn = math.degrees(math.atan2(tx * ty2 - ty * tx2, tx * tx2 + ty * ty2))
            bank = clamp(turn * 3, -25, 25)
            if self.contrail and u > 0.02:
                seg = skia.Path()
                n = 24
                for i in range(n + 1):
                    uu = max(0, u - 0.25 * i / n)
                    (qx, qy), _ = self.route.point_at(view, uu)
                    qx, qy = W / 2 + (qx - W / 2) * m, H / 2 + (qy - H / 2) * m
                    (seg.moveTo if i == 0 else seg.lineTo)(qx, qy)
                cp = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=max(2, h * 0.05),
                                StrokeCap=skia.Paint.kRound_Cap)
                cp.setShader(skia.GradientShader.MakeLinear(
                    [skia.Point(px, py), skia.Point(*self.route.point_at(view, max(0, u - 0.25))[0])],
                    [rgba('#ffffff', 0.55 * a).toColor(), rgba('#ffffff', 0).toColor()]))
                cp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(1, h * 0.02)))
                c.drawPath(seg, cp)
            # ground shadow, displaced by altitude (light from upper-left)
            off = h * 0.55 * (m - 0.6)
            sp = skia.Paint(AntiAlias=True)
            sp.setColorFilter(skia.ColorFilters.Blend(skia.Color4f(0, 0, 0, 1).toColor(), skia.BlendMode.kSrcIn))
            sp.setAlphaf(0.28 * a)
            sp.setImageFilter(skia.ImageFilters.Blur(h * 0.04, h * 0.04))
            c.save(); c.translate(x + off, y + off * 1.3); c.rotate(heading + 90)
            c.drawImageRect(im, skia.Rect(-w / 2 * 0.9, -h / 2 * 0.9, w / 2 * 0.9, h / 2 * 0.9), SAMP, sp)
            c.restore()
            p = skia.Paint(AntiAlias=True); p.setAlphaf(a)
            c.save(); c.translate(px, py); c.rotate(heading + 90)
            c.scale(m * (1 - abs(bank) / 120), m)      # banking squeezes the wings a little
            c.drawImageRect(im, skia.Rect(-w / 2, -h / 2, w / 2, h / 2), SAMP, p)
            for (ppx, ppy, pr) in self.props:
                cx_, cy_, rr = (ppx - 0.5) * w, (ppy - 0.5) * h, pr * w
                disc = skia.Paint(AntiAlias=True, Color4f=rgba('#3a3a3a', 0.22 * a))
                disc.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(0.8, rr * 0.08)))
                c.drawOval(skia.Rect(cx_ - rr, cy_ - rr * 0.16, cx_ + rr, cy_ + rr * 0.16), disc)
                ang = (t * 2200) % 360
                bl = skia.Paint(AntiAlias=True, Color4f=rgba('#222222', 0.45 * a), Style=skia.Paint.kStroke_Style,
                                StrokeWidth=max(1, rr * 0.12), StrokeCap=skia.Paint.kRound_Cap)
                bl.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(0.6, rr * 0.05)))
                for kk in range(3):
                    aa = math.radians(ang + kk * 120)
                    bp_ = skia.Path(); bp_.moveTo(cx_, cy_)
                    bp_.lineTo(cx_ + math.cos(aa) * rr, cy_ + math.sin(aa) * rr * 0.16)
                    c.drawPath(bp_, bl)
            c.restore()
        else:
            left = tx < 0
            if self.wake and u > 0.01:
                for i in range(14):
                    uu = max(0, u - 0.012 * i)
                    (qx, qy), _ = self.route.point_at(view, uu)
                    k = i / 14
                    spread = w * (0.12 + 0.55 * k)
                    wp = skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.55 * (1 - k) * a),
                                    Style=skia.Paint.kStroke_Style, StrokeWidth=max(1.5, h * 0.035 * (1 - k * 0.5)))
                    wp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(1, h * 0.02)))
                    nx, ny = -ty, tx
                    for sgn in (-1, 1):
                        c.drawCircle(qx + nx * spread * 0.35 * sgn, qy + ny * spread * 0.18 * sgn + h * 0.18,
                                     max(1, h * 0.03 * (1 + k)), wp)
            bob = math.sin((t - self.t0) * 2.6) * h * 0.02
            roll = math.sin((t - self.t0) * 1.9) * 2.0
            p = skia.Paint(AntiAlias=True); p.setAlphaf(a)
            sp = skia.Paint(AntiAlias=True)
            sp.setColorFilter(skia.ColorFilters.Blend(skia.Color4f(0, 0, 0, 1).toColor(), skia.BlendMode.kSrcIn))
            sp.setAlphaf(0.22 * a)
            sp.setImageFilter(skia.ImageFilters.Blur(h * 0.05, h * 0.05))
            c.save(); c.translate(x, y + bob); c.rotate(roll)
            if left:
                c.scale(-1, 1)
            c.save(); c.translate(h * 0.05, h * 0.12); c.scale(1, 0.35)
            c.drawImageRect(im, skia.Rect(-w / 2, -h * 0.2, w / 2, h * 0.8), SAMP, sp)
            c.restore()
            # foam at the bow/sides
            fp = skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.5 * a))
            fp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(1, h * 0.04)))
            c.drawOval(skia.Rect(-w * 0.45, h * 0.22, w * 0.5, h * 0.36), fp)
            c.drawImageRect(im, skia.Rect(-w / 2, -h / 2, w / 2, h / 2), SAMP, p)
            c.restore()


class Ship(Layer):
    """Realistic 2.5D ship on the water (3/4-view artwork, e.g. ChatGPT render).
    The ship sails along its own bow direction (bow_angle, screen degrees, measured from the art) at `speed`
    px/s (at z_ref) from an anchor (lon, lat). Bobs, rolls and pitches gently; foam at the bow; a time-based
    Kelvin wake (two spreading arms + turbulent centre foam) is emitted from the stern and stays on the water.
    stern/bow: points in the art as fractions of image width/height."""
    z = 51

    def __init__(self, image, anchor, t0, t1, h=160, z_ref=3.5, bow_angle=15.0, speed=22.0,
                 stern=(0.03, 0.32), bow=(0.97, 0.74), waterline=0.80, flip=False, wake_len=3.2, seed=0):
        super().__init__(t0, t1)
        self.image, self.anchor, self.h, self.z_ref = image, anchor, h, z_ref
        self.ang = math.radians(bow_angle)
        self.speed, self.stern, self.bow, self.wl, self.flip = speed, stern, bow, waterline, flip
        self.wake_len = wake_len
        self.rng = np.random.default_rng(seed)
        self.jit = self.rng.random((400, 3))

    def _center(self, view, tt):
        s = 2 ** (view.z - self.z_ref)
        x, y = pos_screen(view, self.anchor)
        d = self.speed * s * (tt - self.t0)
        dx, dy = math.cos(self.ang), math.sin(self.ang)
        if self.flip:
            dx = -dx
        return x + dx * d, y + dy * d, s

    def draw(self, c, view, t):
        im = load_image(self.image)
        a = fade(t, self.t0, self.t1, 0.35, 0.35)
        if a <= 0:
            return
        x, y, s = self._center(view, t)
        h = self.h * s
        w = h * im.width() / im.height()
        fx = -1 if self.flip else 1

        def art(px, py):       # art fraction -> screen (no bob)
            return x + fx * (px - 0.5) * w, y + (py - 0.5) * h
        dx, dy = math.cos(self.ang) * fx, math.sin(self.ang)
        nx, ny = -dy, dx
        # --- wake (emitted from the stern over the last wake_len seconds, fixed on the water)
        sx0, sy0 = art(*self.stern)
        offx, offy = sx0 - x, sy0 - y
        N = 70
        for i in range(N):
            age = (i + (t * 30) % 1) / N * self.wake_len
            tau = t - age
            if tau < self.t0:
                continue
            cx, cy, _ = self._center(view, tau)
            ex, ey = cx + offx, cy + offy
            k = age / self.wake_len
            fadek = (1 - k) ** 1.6
            j = self.jit[i]
            # turbulent centre foam
            r = h * (0.035 + 0.08 * k) * (0.7 + 0.6 * j[0])
            p = skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.38 * fadek * a))
            p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(1, r * 0.6)))
            c.drawCircle(ex + nx * (j[1] - 0.5) * r, ey + ny * (j[1] - 0.5) * r, r, p)
            # Kelvin arms (~19.5 deg each side)
            spread = age * self.speed * s * 0.36
            for sgn in (-1, 1):
                ax = ex + nx * spread * sgn
                ay = ey + ny * spread * sgn
                rr = h * (0.018 + 0.03 * k)
                q = skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.45 * fadek * a))
                q.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(1, rr * 0.7)))
                c.drawOval(skia.Rect(ax - rr * 1.6, ay - rr * 0.7, ax + rr * 1.6, ay + rr * 0.7), q)
        # --- motion: bob, roll, pitch
        tt = t - self.t0
        bob = math.sin(tt * 2.1) * h * 0.010 + math.sin(tt * 3.7 + 1) * h * 0.004
        roll = math.sin(tt * 1.6) * 1.1
        pitch = 1 + math.sin(tt * 2.1 + 0.8) * 0.010
        # shadow / dark water under the hull
        bx0, by0 = art(self.stern[0], self.wl)
        bx1, by1 = art(self.bow[0], self.bow[1])
        sh = skia.Paint(AntiAlias=True, Color4f=rgba('#0a2633', 0.30 * a), Style=skia.Paint.kStroke_Style,
                        StrokeWidth=h * 0.10, StrokeCap=skia.Paint.kRound_Cap)
        sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, h * 0.05))
        pth = skia.Path(); pth.moveTo(bx0, by0 + h * 0.03); pth.lineTo(bx1, by1 + h * 0.02)
        c.drawPath(pth, sh)
        # bow wave: two foamy crescents at the bow
        bwx, bwy = art(*self.bow)
        for sgn in (-1, 1):
            fp = skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', (0.55 + 0.15 * math.sin(tt * 6)) * a),
                            Style=skia.Paint.kStroke_Style, StrokeWidth=max(1.5, h * 0.025), StrokeCap=skia.Paint.kRound_Cap)
            fp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(1, h * 0.012)))
            bp = skia.Path()
            bp.moveTo(bwx, bwy)
            bp.quadTo(bwx - dx * h * 0.10 + nx * sgn * h * 0.05, bwy - dy * h * 0.10 + ny * sgn * h * 0.05,
                      bwx - dx * h * 0.28 + nx * sgn * h * 0.10, bwy - dy * h * 0.28 + ny * sgn * h * 0.10)
            c.drawPath(bp, fp)
        p = skia.Paint(AntiAlias=True); p.setAlphaf(a)
        c.save()
        c.translate(x, y + bob)
        c.rotate(roll)
        c.scale(fx, pitch)
        c.drawImageRect(im, skia.Rect(-w / 2, -h / 2, w / 2, h / 2), SAMP, p)
        c.restore()


# =============================================================================================
# "fact" series (v01/v04/v09-v12) pieces
class FlyText(Layer):
    """Big text that drops in THROUGH the camera (starts huge + blurred above, shrinks down into place),
    holds with a slow push, then explodes outward letter by letter / flies back through the camera.
    pos = ('s', x, y) or (lon,lat). out: 'spread' (letters fly apart, v01 ENEMIES) | 'fly' (zoom past camera)."""
    screen = True
    z = 90

    def __init__(self, text, t0, t1, pos=('s', W / 2, H * 0.30), size=150, color='#ffffff', glow='#ff2030',
                 fontname='Roboto-Black', out='spread', rot=-4, stroke=None):
        super().__init__(t0, t1)
        self.text, self.pos, self.size, self.color, self.glow = text, pos, size, color, glow
        self.fontname, self.out, self.rot, self.stroke = fontname, out, rot, stroke

    def draw(self, c, view, t):
        x, y = pos_screen(view, self.pos)
        k_in = clamp((t - self.t0) / 0.35)
        k_out = clamp((t - (self.t1 - 0.45)) / 0.45)
        e_in = ease_out(k_in, 3)
        s = 1 + 5.0 * (1 - e_in) ** 2 + 0.04 * clamp((t - self.t0) / max(0.1, self.t1 - self.t0))
        dy = -H * 0.35 * (1 - e_in) ** 2
        a = clamp(k_in * 1.6)
        blur = 14 * (1 - e_in) ** 2
        f = font(self.fontname, self.size)
        letters = list(self.text)
        total = text_width(self.text, f)
        xx = -total / 2
        c.save()
        c.translate(x, y + dy)
        c.rotate(self.rot)
        c.scale(s, s)
        for i, ch in enumerate(letters):
            cw = f.measureText(ch)
            ox, oy, al, sc = 0.0, 0.0, a, 1.0
            if k_out > 0:
                if self.out == 'spread':
                    rel = (xx + cw / 2) / max(1, total / 2)
                    ox = rel * W * 0.9 * k_out ** 1.6
                    oy = math.sin(i * 1.7) * 40 * k_out
                    al = a * (1 - k_out)
                    sc = 1 - 0.4 * k_out
                else:
                    sc = 1 + 4 * k_out ** 2
                    al = a * (1 - k_out)
            p = skia.Paint(AntiAlias=True)
            c.save()
            c.translate(xx + cw / 2 + ox, oy)
            c.scale(sc, sc)
            if blur > 0.5:
                c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(blur, blur)))
            draw_text(c, ch, 0, 0, f, self.color, al, glow=(16, self.glow, 0.95) if self.glow else None,
                      shadow=(0, 5, 8, 0.45), stroke=self.stroke)
            if blur > 0.5:
                c.restore()
            c.restore()
            xx += cw
        c.restore()


class FlagRegion(Layer):
    """Country filled with its (waving) flag, white outline + shadow (v12 USA)."""
    z = 11

    def __init__(self, geom, code, t0, t1=1e9, dur=0.4, wave=1.0, opacity=1.0):
        super().__init__(t0, t1)
        self.geom, self.code, self.dur, self.wave, self.opacity = geom, code, dur, wave, opacity
        self.key = id(self)

    def draw(self, c, view, t):
        from .flags import flag_image
        a = smooth((t - self.t0) / self.dur) * (clamp((self.t1 - t) / 0.3) if self.t1 < 1e8 else 1)
        if a <= 0:
            return
        path = geom_path(self.geom, view, self.key)
        # flag is sized to the largest landmass (so Alaska/Hawaii don't blow up the USA flag)
        g = self.geom
        if hasattr(g, 'geoms'):
            big = max(q.area for q in g.geoms)
            from shapely.geometry import MultiPolygon as _MP
            main = _MP([q for q in g.geoms if q.area >= 0.08 * big])
        else:
            main = g
        mpath = geom_path(main, view, ('main', self.key))
        b = mpath.computeTightBounds()
        if b.width() < 2:
            return
        sp = skia.Paint(AntiAlias=True, Color4f=rgba('#000000', 0.45 * a))
        sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 6))
        c.save(); c.translate(4, 6); c.drawPath(path, sp); c.restore()
        im = flag_image(self.code)
        c.save()
        c.clipPath(path, doAntiAlias=True)
        sc = max(b.width() / im.width(), b.height() / im.height()) * 1.12
        wf, hf = im.width() * sc, im.height() * sc
        x0, y0 = b.centerX() - wf / 2, b.centerY() - hf / 2
        # smooth cloth wave: a textured triangle mesh displaced by travelling sines + light/shadow bands
        NX, NY = 40, 16
        pos, tex, cols = [], [], []
        def P(i, j):
            u, v = i / NX, j / NY
            ph = u * 7.0 + v * 1.5 - t * 3.2
            dy = math.sin(ph) * hf * 0.035 * self.wave
            dx = math.cos(ph * 0.7) * wf * 0.006 * self.wave
            shade = 0.80 + 0.20 * (0.5 + 0.5 * math.cos(ph))
            g = int(255 * shade)
            return (skia.Point(x0 + u * wf + dx, y0 + v * hf + dy), skia.Point(u * im.width(), v * im.height()),
                    skia.Color4f(shade, shade, shade, a * self.opacity).toColor())
        grid = [[P(i, j) for i in range(NX + 1)] for j in range(NY + 1)]
        for j in range(NY):
            for i in range(NX):
                for (ii, jj) in ((i, j), (i + 1, j), (i, j + 1), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                    q = grid[jj][ii]
                    pos.append(q[0]); tex.append(q[1]); cols.append(q[2])
        verts = skia.Vertices(skia.Vertices.kTriangles_VertexMode, pos, tex, cols)
        fp = skia.Paint(AntiAlias=True)
        fp.setShader(im.makeShader(skia.TileMode.kClamp, skia.TileMode.kClamp, SAMP))
        c.drawVertices(verts, fp, skia.BlendMode.kModulate)
        c.restore()
        c.drawPath(path, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.95 * a), Style=skia.Paint.kStroke_Style,
                                    StrokeWidth=3, StrokeJoin=skia.Paint.kRound_Join))


class Laser(Layer):
    """Glowing beam drawn between two points (v12 purple line); draws on, pulses."""
    z = 45

    def __init__(self, a, b, t0, t1=1e9, color='#c15cff', dur=0.5, width=7):
        super().__init__(t0, t1)
        self.a, self.b, self.color, self.dur, self.width = a, b, color, dur, width

    def draw(self, c, view, t):
        k = ease_out((t - self.t0) / self.dur, 2)
        al = clamp((self.t1 - t) / 0.3) if self.t1 < 1e8 else 1
        (ax, ay), (bx, by) = pos_screen(view, self.a), pos_screen(view, self.b)
        ex, ey = ax + (bx - ax) * k, ay + (by - ay) * k
        pulse = 0.85 + 0.15 * math.sin(t * 9)
        for wdt, col, aa, blur in ((self.width * 4, self.color, 0.45, 14), (self.width * 1.6, self.color, 0.9, 3),
                                   (self.width * 0.6, '#ffffff', 1.0, 0)):
            p = skia.Paint(AntiAlias=True, Color4f=rgba(col, aa * al * pulse), Style=skia.Paint.kStroke_Style,
                           StrokeWidth=wdt, StrokeCap=skia.Paint.kRound_Cap)
            if blur:
                p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
            pth = skia.Path(); pth.moveTo(ax, ay); pth.lineTo(ex, ey)
            c.drawPath(pth, p)


class PinDrop(Layer):
    """Red map pin that drops in with a bounce + a pulsing ring (v10 style marker)."""
    z = 66

    def __init__(self, pos, t0, t1=1e9, h=110, color='#e23b30'):
        super().__init__(t0, t1)
        self.pos, self.h, self.color = pos, h, color

    def draw(self, c, view, t):
        k = clamp((t - self.t0) / 0.35)
        if k <= 0:
            return
        x, y = pos_screen(view, self.pos)
        drop = (1 - ease_out(k, 3)) * -H * 0.25
        al = clamp((self.t1 - t) / 0.25) if self.t1 < 1e8 else 1
        ring = ((t - self.t0) * 1.2) % 1
        rp = skia.Paint(AntiAlias=True, Color4f=rgba(self.color, 0.6 * (1 - ring) * al), Style=skia.Paint.kStroke_Style,
                        StrokeWidth=4)
        c.drawOval(skia.Rect(x - 70 * ring, y - 22 * ring, x + 70 * ring, y + 22 * ring), rp)
        h = self.h
        c.save(); c.translate(x, y + drop)
        p = skia.Path()
        p.moveTo(0, 0); p.cubicTo(-h * 0.25, -h * 0.35, -h * 0.38, -h * 0.5, -h * 0.38, -h * 0.68)
        p.cubicTo(-h * 0.38, -h * 0.92, h * 0.38, -h * 0.92, h * 0.38, -h * 0.68)
        p.cubicTo(h * 0.38, -h * 0.5, h * 0.25, -h * 0.35, 0, 0); p.close()
        sh = skia.Paint(AntiAlias=True, Color4f=rgba('#000000', 0.4 * al))
        sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 5))
        c.save(); c.translate(4, 5); c.drawPath(p, sh); c.restore()
        c.drawPath(p, skia.Paint(AntiAlias=True, Color4f=rgba(self.color, al)))
        hl = skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.25 * al))
        c.drawOval(skia.Rect(-h * 0.28, -h * 0.86, -h * 0.02, -h * 0.62), hl)
        c.drawCircle(0, -h * 0.68, h * 0.14, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', al)))
        c.restore()


LABEL_STYLES['pencil'] = dict(font='GochiHand', size=78, color='#ffffff', shadow=(2, 4, 5, 0.7), write=True)
LABEL_STYLES['plate_bold'] = dict(font='Roboto-Bold', size=44, color='#1e1e1e', plate=True)


class Ripples(Layer):
    """Expanding water rings around a point (someone floating / splash)."""
    z = 49

    def __init__(self, pos, t0, t1=1e9, size=120, n=3, period=1.6):
        super().__init__(t0, t1)
        self.pos, self.size, self.n, self.period = pos, size, n, period

    def draw(self, c, view, t):
        x, y = pos_screen(view, self.pos)
        al = fade(t, self.t0, self.t1, 0.3, 0.3)
        for k in range(self.n):
            ph = ((t - self.t0) / self.period + k / self.n) % 1
            r = self.size * (0.3 + ph)
            p = skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.55 * (1 - ph) * al), Style=skia.Paint.kStroke_Style,
                           StrokeWidth=4 * (1 - ph) + 1)
            c.drawOval(skia.Rect(x - r, y - r * 0.32, x + r, y + r * 0.32), p)
        fp = skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.35 * al))
        fp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 8))
        c.drawOval(skia.Rect(x - self.size * 0.45, y - self.size * 0.12, x + self.size * 0.45, y + self.size * 0.12), fp)


# =============================================================================================
# railway: track that drops in from above (2.5D) + articulated train following it
_RS_CACHE = {}


def _route_world(pts, n=24000):
    key = tuple(pts)
    r = _RS_CACHE.get(key)
    if r is None:
        from . import geo as _g
        w = np.array([_g.W(*p) for p in pts], np.float64)
        seg = np.hypot(*(w[1:] - w[:-1]).T)
        cum = np.concatenate([[0], np.cumsum(seg)])
        sm = np.linspace(0, cum[-1], n)
        X = np.interp(sm, cum, w[:, 0]); Y = np.interp(sm, cum, w[:, 1])
        from scipy.ndimage import gaussian_filter1d
        X = gaussian_filter1d(X, n / 900, mode='nearest'); Y = gaussian_filter1d(Y, n / 900, mode='nearest')
        r = (X, Y)
        _RS_CACHE[key] = r
    return r


def _route_samples(view, pts, n=None):
    """dense screen polyline along lon/lat waypoints (smoothed in world space) + cumulative screen length."""
    X, Y = _route_world(pts)
    x = (X - view.x) * view.S + W / 2 + view.sx
    y = (Y - view.y) * view.S + H / 2 + view.sy
    seg = np.hypot(np.diff(x), np.diff(y))
    cum = np.concatenate([[0], np.cumsum(seg)])
    return x, y, cum


def _visible(x, y, pad=300):
    return (x > -pad) & (x < W + pad) & (y > -pad) & (y < H + pad)


class Track(Layer):
    """Railway track along lon/lat waypoints. Draw-on from start (u_draw over t0..t0+draw_dur).
    drop=True: the first `drop_len` px of sleepers fall from above with shadows (2.5D intro).
    At low zoom it becomes a crisp dark line with white edge (like a rail map)."""
    z = 34

    def __init__(self, pts, t0, t1=1e9, draw_dur=1.0, drop=False, drop_dur=1.2, gauge=14, glow=None, ease='io'):
        super().__init__(t0, t1)
        self.pts, self.draw_dur, self.drop, self.drop_dur, self.gauge, self.glow = pts, draw_dur, drop, drop_dur, gauge, glow
        self.ease = ease

    def draw(self, c, view, t):
        al = fade(t, self.t0, self.t1, 0.01, 0.3)
        x, y, cum = _route_samples(view, self.pts)
        Ltot = cum[-1]
        vis = _visible(x, y)
        k = ease_io((t - self.t0) / max(1e-3, self.draw_dur), 2) if (self.ease == 'io' and not self.drop) else clamp((t - self.t0) / self.draw_dur)
        Lk = Ltot * k
        # with drop: ballast/rails exist only where sleepers have already landed (0.35 s behind the front)
        Lland = Ltot * clamp((t - 0.35 - self.t0) / self.draw_dur) if self.drop else Lk
        m = (cum <= Lland) & vis
        if m.sum() < 2:
            return
        xs, ys = x[m], y[m]
        path = skia.Path(); path.moveTo(xs[0], ys[0])
        brk = np.nonzero(np.diff(np.nonzero(m)[0]) > 1)[0]
        for q in range(1, len(xs)):
            if (q - 1) in brk:
                path.moveTo(xs[q], ys[q])
            else:
                path.lineTo(xs[q], ys[q])
        g = self.gauge
        if self.glow:
            gp = skia.Paint(AntiAlias=True, Color4f=rgba(self.glow, 0.55 * al), Style=skia.Paint.kStroke_Style,
                            StrokeWidth=g * 2.6, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
            gp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, g * 0.9))
            c.drawPath(path, gp)
        # ballast bed
        bp = skia.Paint(AntiAlias=True, Color4f=rgba('#5b5048', 0.85 * al), Style=skia.Paint.kStroke_Style,
                        StrokeWidth=g * 1.9, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
        sh = skia.Paint(bp); sh.setColor4f(rgba('#000000', 0.35 * al)); sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 4))
        c.save(); c.translate(3, 4); c.drawPath(path, sh); c.restore()
        c.drawPath(path, bp)
        # sleepers (ties), each one can drop in from above
        spacing = max(6.0, g * 0.75)
        idx_vis = np.nonzero(vis)[0]
        s_lo = cum[idx_vis[0]] if len(idx_vis) else 0
        s_hi = min(Lk, cum[idx_vis[-1]] if len(idx_vis) else 0)
        nsl = int(Lk / spacing)
        tp = skia.Paint(AntiAlias=True, Color4f=rgba('#6e4a2c', al), Style=skia.Paint.kStroke_Style, StrokeWidth=max(2, g * 0.34),
                        StrokeCap=skia.Paint.kButt_Cap)
        for i in range(int(s_lo / spacing), int(s_hi / spacing) + 1):
            if spacing > 0 and g < 5:
                break                        # far away: no individual sleepers
            s = i * spacing
            j = min(len(cum) - 2, np.searchsorted(cum, s))
            px, py = x[j], y[j]
            dx, dy = x[j + 1] - x[j], y[j + 1] - y[j]
            dl = math.hypot(dx, dy) or 1
            nx, ny = -dy / dl, dx / dl
            off, sa = 0.0, al
            if self.drop:
                # sleeper i lands at time t0 + (s/Ltot)*draw_dur; it falls during the 0.35 s before
                land = self.t0 + (s / max(1, Ltot)) * self.draw_dur
                f = clamp((t - (land - 0.35)) / 0.35)
                if f <= 0:
                    continue
                off = (1 - ease_out(f, 2)) * 220
                sa = al * clamp(f * 2)
            hw = g * 0.95
            sp = skia.Paint(tp); sp.setAlphaf(sa)
            if off > 0.5:
                shp = skia.Paint(tp); shp.setColor4f(rgba('#000000', 0.3 * sa))
                pth = skia.Path(); pth.moveTo(px - nx * hw + off * 0.2, py - ny * hw + off * 0.3); pth.lineTo(px + nx * hw + off * 0.2, py + ny * hw + off * 0.3)
                c.drawPath(pth, shp)
            pth = skia.Path(); pth.moveTo(px - nx * hw, py - ny * hw - off); pth.lineTo(px + nx * hw, py + ny * hw - off)
            c.drawPath(pth, sp)
        # two steel rails
        landed = Lk
        if self.drop:
            frac = clamp((t - self.t0 - 0.35) / self.draw_dur)
            landed = Ltot * frac
        mr = (cum <= Lland) & vis
        if mr.sum() >= 2:
            ids = np.nonzero(mr)[0]
            rx, ry = x[mr], y[mr]
            for sgn in (-1, 1):
                rp = skia.Path()
                for q in range(len(rx)):
                    j = ids[q]
                    dx = x[min(j + 1, len(x) - 1)] - x[max(j - 1, 0)]; dy = y[min(j + 1, len(y) - 1)] - y[max(j - 1, 0)]
                    dl = math.hypot(dx, dy) or 1
                    nx, ny = -dy / dl, dx / dl
                    X, Y = rx[q] + sgn * nx * g * 0.45, ry[q] + sgn * ny * g * 0.45
                    (rp.moveTo if q == 0 else rp.lineTo)(X, Y)
                c.drawPath(rp, skia.Paint(AntiAlias=True, Color4f=rgba('#2b2f33', al), Style=skia.Paint.kStroke_Style,
                                          StrokeWidth=max(1.5, g * 0.22), StrokeJoin=skia.Paint.kRound_Join))
                c.drawPath(rp, skia.Paint(AntiAlias=True, Color4f=rgba('#d9dee2', al), Style=skia.Paint.kStroke_Style,
                                          StrokeWidth=max(0.8, g * 0.09), StrokeJoin=skia.Paint.kRound_Join))


class Train(Layer):
    """Articulated train on a Track: a locomotive + n carriages, each placed and rotated at its own point of
    the curve (so the train bends through turns). Moves from u0 to u1 (fraction of the route) between m0..m1.
    car_len = locomotive length in screen px; gentle sway, contact shadow, motion streaks when fast."""
    z = 52

    def __init__(self, pts, t0, t1, move, loco, carriage, n_cars=3, car_len=150, gap=0.06):
        super().__init__(t0, t1)
        self.pts, self.move = pts, move          # move = (m0, m1, u0, u1, ease)
        self.loco, self.car, self.n, self.car_len, self.gap = loco, carriage, n_cars, car_len, gap

    def draw(self, c, view, t):
        m0, m1, u0, u1 = self.move[:4]
        ez = self.move[4] if len(self.move) > 4 else 'io'
        x, y, cum = _route_samples(view, self.pts)
        L = cum[-1]
        k = clamp((t - m0) / max(1e-3, m1 - m0))
        k = ease_io(k, 2) if ez == 'io' else k
        head = (u0 + (u1 - u0) * k) * L
        al = fade(t, self.t0, self.t1, 0.25, 0.25)
        lo, ca = load_image(self.loco), load_image(self.car)
        Ll = self.car_len
        Lc = Ll * (ca.height() / ca.width()) / (lo.height() / lo.width())
        wpx = Ll * lo.width() / lo.height()
        speed = abs(u1 - u0) * L / max(0.1, m1 - m0) if m0 <= t <= m1 else 0
        cars = [(lo, Ll)] + [(ca, Lc)] * self.n
        s = head
        for idx, (im, ln) in enumerate(cars):
            centre = s - ln / 2
            if centre < 0:
                break
            j = min(len(cum) - 2, max(0, np.searchsorted(cum, centre)))
            a = min(len(cum) - 1, np.searchsorted(cum, centre + ln * 0.45))
            b = max(0, np.searchsorted(cum, centre - ln * 0.45))
            ang = math.degrees(math.atan2(y[a] - y[b], x[a] - x[b])) + 90
            px, py = x[j], y[j]
            sway = math.sin(t * 9 + idx * 1.3) * 0.6
            c.save(); c.translate(px, py); c.rotate(ang + sway)
            sp = skia.Paint(AntiAlias=True)
            sp.setColorFilter(skia.ColorFilters.Blend(skia.Color4f(0, 0, 0, 1).toColor(), skia.BlendMode.kSrcIn))
            sp.setAlphaf(0.35 * al); sp.setImageFilter(skia.ImageFilters.Blur(wpx * 0.12, wpx * 0.12))
            c.drawImageRect(im, skia.Rect(-wpx / 2 + wpx * 0.12, -ln / 2 + wpx * 0.18, wpx / 2 + wpx * 0.12, ln / 2 + wpx * 0.18), SAMP, sp)
            p = skia.Paint(AntiAlias=True); p.setAlphaf(al)
            if speed > 900:
                p.setImageFilter(skia.ImageFilters.Blur(0.1, min(10, speed / 400)))
            c.drawImageRect(im, skia.Rect(-wpx / 2, -ln / 2, wpx / 2, ln / 2), SAMP, p)
            c.restore()
            s -= ln * (1 + self.gap)


class Clock(Layer):
    """Simple analog clock icon with spinning hands (time zones)."""
    screen = True
    z = 88

    def __init__(self, pos, t0, t1, r=80, speed=6.0):
        super().__init__(t0, t1)
        self.pos, self.r, self.speed = pos, r, speed

    def draw(self, c, view, t):
        x, y = pos_screen(view, self.pos)
        s = pop((t - self.t0) / 0.3) * (clamp((self.t1 - t) / 0.2))
        if s <= 0:
            return
        r = self.r * s
        sh = skia.Paint(AntiAlias=True, Color4f=rgba('#000000', 0.35)); sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 6))
        c.drawCircle(x + 4, y + 6, r, sh)
        c.drawCircle(x, y, r, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff')))
        c.drawCircle(x, y, r, skia.Paint(AntiAlias=True, Color4f=rgba('#1e1e1e'), Style=skia.Paint.kStroke_Style, StrokeWidth=r * 0.09))
        for i in range(12):
            a = i / 12 * 2 * math.pi
            c.drawCircle(x + math.cos(a) * r * 0.78, y + math.sin(a) * r * 0.78, r * 0.04, skia.Paint(AntiAlias=True, Color4f=rgba('#1e1e1e')))
        tt = (t - self.t0) * self.speed
        for ln, wd, sp in ((0.62, 0.07, 1.0), (0.42, 0.10, 1 / 12)):
            a = tt * sp * 2 * math.pi - math.pi / 2
            p = skia.Path(); p.moveTo(x, y); p.lineTo(x + math.cos(a) * r * ln, y + math.sin(a) * r * ln)
            c.drawPath(p, skia.Paint(AntiAlias=True, Color4f=rgba('#1e1e1e'), Style=skia.Paint.kStroke_Style, StrokeWidth=r * wd,
                                     StrokeCap=skia.Paint.kRound_Cap))
        c.drawCircle(x, y, r * 0.07, skia.Paint(AntiAlias=True, Color4f=rgba('#e23b30')))


class Gauge(Layer):
    """Sea-level gauge: a vertical ruler on the side of the screen with water filling up and a metre counter."""
    screen = True
    z = 87

    def __init__(self, t0, t1, top=58, dur=2.5, x=W * 0.86, y0=H * 0.62, y1=H * 0.22):
        super().__init__(t0, t1)
        self.top, self.dur, self.x, self.y0, self.y1 = top, dur, x, y0, y1

    def draw(self, c, view, t):
        al = clamp((t - self.t0) / 0.25) * clamp((self.t1 - t) / 0.25)
        if al <= 0:
            return
        k = ease_io(clamp((t - self.t0 - 0.2) / self.dur), 2)
        x, y0, y1 = self.x, self.y0, self.y1
        wd = 70
        box = skia.RRect.MakeRectXY(skia.Rect(x - wd / 2, y1, x + wd / 2, y0), 14, 14)
        sh = skia.Paint(AntiAlias=True, Color4f=rgba('#000000', 0.4 * al)); sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 8))
        c.drawRRect(box, sh)
        c.drawRRect(box, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.18 * al)))
        c.save(); c.clipRRect(box, doAntiAlias=True)
        yl = y0 - (y0 - y1) * k
        wp = skia.Paint(AntiAlias=True)
        wp.setShader(skia.GradientShader.MakeLinear([skia.Point(0, yl), skia.Point(0, y0)],
                     [rgba('#5fd0ff', al).toColor(), rgba('#1b5f78', al).toColor()]))
        wave = skia.Path(); wave.moveTo(x - wd, yl)
        for i in range(21):
            xx = x - wd / 2 + wd * i / 20
            wave.lineTo(xx, yl + math.sin(i * 0.9 + t * 8) * 4)
        wave.lineTo(x + wd, y0 + 5); wave.lineTo(x - wd, y0 + 5); wave.close()
        c.drawPath(wave, wp)
        c.restore()
        c.drawRRect(box, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.9 * al), Style=skia.Paint.kStroke_Style, StrokeWidth=4))
        for i in range(0, 61, 10):
            yy = y0 - (y0 - y1) * i / self.top
            if yy < y1:
                continue
            c.drawLine(x - wd / 2 - 16, yy, x - wd / 2, yy, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', al), StrokeWidth=3))
        v = int(round(self.top * k))
        draw_text(c, f'+{v} m', x - wd / 2 - 24, yl + 18, font('Roboto-Black', 64), '#ffffff', al, align='right',
                  glow=(14, '#2aa8ff', 0.9), shadow=(0, 4, 6, 0.5))


class WaterRise(Layer):
    """Water rising up the screen (B-roll flood): wavy surface, transparency, foam."""
    screen = True
    z = 80

    def __init__(self, t0, t1, y_from=H * 1.05, y_to=H * 0.62, dur=2.0):
        super().__init__(t0, t1)
        self.y_from, self.y_to, self.dur = y_from, y_to, dur

    def draw(self, c, view, t):
        k = ease_io(clamp((t - self.t0) / self.dur), 2)
        y = self.y_from + (self.y_to - self.y_from) * k
        for layer, (amp, ph, col, al) in enumerate(((22, 0.0, '#1f7c96', 0.78), (14, 1.7, '#3aa6bd', 0.55))):
            p = skia.Path(); p.moveTo(-10, H + 10)
            for i in range(0, 61):
                xx = W * i / 60
                p.lineTo(xx, y + layer * 18 + amp * math.sin(i * 0.45 + t * (3.2 + layer) + ph))
            p.lineTo(W + 10, H + 10); p.close()
            c.drawPath(p, skia.Paint(AntiAlias=True, Color4f=rgba(col, al)))
        foam = skia.Path()
        for i in range(0, 61):
            xx = W * i / 60
            yy = y + 22 * math.sin(i * 0.45 + t * 3.2)
            (foam.moveTo if i == 0 else foam.lineTo)(xx, yy)
        fp = skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.85), Style=skia.Paint.kStroke_Style, StrokeWidth=7,
                        StrokeCap=skia.Paint.kRound_Cap)
        fp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 2))
        c.drawPath(foam, fp)


class SinkBase(Layer):
    """Islands 'go under': cross-fades the shot's base map to another style (e.g. sat -> bm, where tiny
    islands are just open ocean) between t0 and t0+dur, with a soft turquoise wash. No popping."""
    z = 1

    def __init__(self, t0, t1=1e9, dur=2.0, style='bm', wash='#1f6f83'):
        super().__init__(t0, t1)
        self.dur, self.style, self.wash = dur, style, wash

    def draw(self, c, view, t):
        from .render import draw_base
        k = smooth(clamp((t - self.t0) / self.dur))
        if k <= 0.005:
            return
        if self.style:
            draw_base(c, view, self.style, alpha=k)
        else:                                   # plain open ocean (sampled from the satellite sea tone)
            sh = skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, H)],
                                                [skia.Color4f(17 / 255, 67 / 255, 86 / 255, k).toColor(),
                                                 skia.Color4f(16 / 255, 64 / 255, 83 / 255, k).toColor()])
            c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=sh))
        col = skia.Color4f(*[int(self.wash[i:i + 2], 16) / 255 for i in (1, 3, 5)], 0.35 * k * (1 - k) * 4 * 0.6)
        c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Color4f=col))


class Title3D(Layer):
    """Reference-style 2.5D title (v01 'ENEMIES', v16 'Napoleonic Wars'):
    - IN: letters come out of the camera one after another (each starts big/close and blurred and lands
      in place, left to right) while the whole word swings into a 3D perspective;
    - HOLD: upright (no flat tilt), slowly turning in 3D (yaw) with a gentle push toward the camera;
    - OUT: 'spread' = letters drift apart and sink back into the map (v01), 'past' = the word rushes
      past the camera (v16).
    Optional yellow subtitle line under it (v16 '(1803-1815)'). pos = ('s', x, y) or (lon, lat)."""
    screen = True
    z = 90

    def __init__(self, text, t0, t1, pos=('s', W / 2, H * 0.32), size=120, color='#ffffff', glow='#ff2030',
                 sub=None, sub_color='#ffd84a', sub_size=None, fontname='Roboto-Black', out='spread',
                 yaw=(-16, 9), pitch=10, stagger=0.035):
        super().__init__(t0, t1)
        self.text, self.pos, self.size, self.color, self.glow = text, pos, size, color, glow
        self.sub, self.sub_color, self.sub_size = sub, sub_color, sub_size or int(size * 0.55)
        self.fontname, self.out, self.yaw, self.pitch, self.stagger = fontname, out, yaw, pitch, stagger

    def _proj(self, X, Y, Z, yaw, pitch, cx, cy, F=1500.0):
        cyw, syw = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
        x1, z1 = X * cyw + Z * syw, -X * syw + Z * cyw
        y1, z2 = Y * cp - z1 * sp, Y * sp + z1 * cp
        s = F / max(60.0, F + z2)
        return cx + x1 * s, cy + y1 * s

    def _line(self, c, txt, f, ybase, cx, cy, t, col, glow, yaw, pitch, push, k_out, delay0, total_w=None):
        n = len(txt)
        widths = [f.measureText(ch) for ch in txt]
        total = sum(widths)
        xx = -total / 2
        for i, ch in enumerate(txt):
            cw = widths[i]
            if ch == ' ':
                xx += cw
                continue
            u = clamp((t - self.t0 - delay0 - i * self.stagger) / 0.32)
            if u <= 0:
                xx += cw
                continue
            e = ease_out(u, 3)
            Zl = -push                               # negative = toward the camera
            ox, oy, al = 0.0, 0.0, min(1.0, u * 2.2)
            if k_out > 0:
                if self.out == 'spread':
                    rel = (xx + cw / 2) / max(1.0, total / 2)
                    ox = rel * 260 * k_out ** 1.3
                    oy = math.sin(i * 1.9) * 18 * k_out
                    Zl += 900 * k_out ** 1.4
                else:
                    Zl -= 1300 * k_out ** 2
                al *= 1 - k_out ** 1.5
            if al <= 0.01:
                xx += cw
                continue
            asc, desc = -f.getMetrics().fAscent, f.getMetrics().fDescent
            x0, x1 = xx + ox, xx + cw + ox
            y0, y1 = ybase - asc + oy, ybase + desc + oy
            quad = [self._proj(x0, y0, Zl, yaw, pitch, cx, cy), self._proj(x1, y0, Zl, yaw, pitch, cx, cy),
                    self._proj(x1, y1, Zl, yaw, pitch, cx, cy), self._proj(x0, y1, Zl, yaw, pitch, cx, cy)]
            # entering: the letter comes out of the camera -- huge around its own landing spot, shrinking onto it
            g = 1 + 2.6 * (1 - e) ** 2
            qcx = sum(q[0] for q in quad) / 4
            qcy = sum(q[1] for q in quad) / 4 - 60 * (1 - e) ** 2
            quad = [(qcx + (q[0] - qcx) * g, qcy + (q[1] - qcy) * g) for q in quad]
            m = skia.Matrix()
            ok = m.setPolyToPoly([skia.Point(0, -asc), skia.Point(cw, -asc), skia.Point(cw, desc), skia.Point(0, desc)],
                                 [skia.Point(*q) for q in quad])
            if not ok:
                xx += cw
                continue
            blur = 10 * (1 - e) ** 2
            c.save()
            c.concat(m)
            if blur > 0.6:
                c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(blur, blur)))
            # dark drop shadow, coloured glow, then the white letter
            sh = skia.Paint(AntiAlias=True, Color4f=rgba('#000000', 0.55 * al))
            sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 6))
            c.drawString(ch, 3, 7, f, sh)
            if glow:
                gp = skia.Paint(AntiAlias=True, Color4f=rgba(glow, 0.95 * al))
                gp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14))
                c.drawString(ch, 0, 0, f, gp)
                gp2 = skia.Paint(AntiAlias=True, Color4f=rgba(glow, 0.9 * al), Style=skia.Paint.kStroke_Style,
                                 StrokeWidth=f.getSize() * 0.08, StrokeJoin=skia.Paint.kRound_Join)
                c.drawString(ch, 0, 0, f, gp2)
            c.drawString(ch, 0, 0, f, skia.Paint(AntiAlias=True, Color4f=rgba(col, al)))
            if blur > 0.6:
                c.restore()
            c.restore()
            xx += cw

    def draw(self, c, view, t):
        cx, cy = pos_screen(view, self.pos)
        dur = max(0.1, self.t1 - self.t0)
        k_out = clamp((t - (self.t1 - 0.45)) / 0.45)
        h = clamp((t - self.t0) / dur)
        # 3D swing: comes in turned, settles, then keeps slowly turning the other way
        e_in = ease_out(clamp((t - self.t0) / 0.6), 3)
        yaw = self.yaw[0] * 1.8 * (1 - e_in) + (self.yaw[0] + (self.yaw[1] - self.yaw[0]) * smooth(h)) * e_in
        pitch = self.pitch * (0.6 + 0.4 * e_in)
        push = 120 * h                              # slow push toward the camera
        f = font(self.fontname, self.size)
        # soft dark pool behind the words (keeps them readable on busy maps, like the references)
        da = 0.16 * smooth(clamp((t - self.t0) / 0.3)) * (1 - k_out)
        if da > 0.01:
            tw = f.measureText(self.text)
            hh = self.size * (1.6 if self.sub else 1.0)
            dp = skia.Paint(AntiAlias=True, Color4f=rgba('#000000', da))
            dp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 60))
            c.drawOval(skia.Rect(cx - tw * 0.62, cy - hh * 0.9, cx + tw * 0.62, cy + hh * 0.9), dp)
        self._line(c, self.text, f, 0, cx, cy, t, self.color, self.glow, yaw, pitch, push, k_out, 0.0)
        if self.sub:
            fs = font('Roboto-Black', self.sub_size)
            self._line(c, self.sub, fs, self.size * 0.62 + self.sub_size * 0.6, cx, cy, t, self.sub_color, None, yaw,
                       pitch, push, k_out, 0.12 + len(self.text) * self.stagger * 0.5)

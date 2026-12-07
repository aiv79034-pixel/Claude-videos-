"""Real-person poster: framed portrait card (gold frame, cream mat, name plate) that pops in when the person
is named, so viewers recognise who it is. Screen-space or pinned to the map, optional pointer to a place."""
import math, os, functools
import numpy as np, cv2, skia
from .stage import text_w, paint, font, draw_text, pop, smooth, ease, lerp, W, H, INTER_B, INTER, SERIF_D
from . import geo

DIR = os.path.join(os.path.dirname(geo.ROOT), 'assets', 'portraits')
# head-and-shoulders crops (fractions of the source image: x0, y0, x1, y1)
CROPS = {'philip2': (0.22, 0.05, 0.82, 0.58), 'vespucci': (0.18, 0.04, 0.88, 0.56),
         'columbus': (0.08, 0.02, 0.78, 0.55), 'bolivar': (0.31, 0.08, 0.76, 0.36),
         'maurice': (0.20, 0.07, 0.66, 0.43)}


@functools.lru_cache(None)
def _img(name, gray=False):
    im = cv2.imread(os.path.join(DIR, name + '.jpg'))
    x0, y0, x1, y1 = CROPS.get(name, (0, 0, 1, 1))
    h, w = im.shape[:2]
    im = im[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
    im = cv2.resize(im, (480, 600), interpolation=cv2.INTER_AREA)
    if gray:
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); im = cv2.merge([g, g, g])
    rgba = cv2.cvtColor(im, cv2.COLOR_BGR2RGBA)
    return skia.Image.fromarray(np.ascontiguousarray(rgba), colorType=skia.kRGBA_8888_ColorType)


class Portrait:
    """Portrait('philip2', 'KING PHILIP II', 'Spain · 1527-1598', t0, t1, x=0.72, y=0.30, w=330, tilt=4)
    point=(lon,lat): a thin white line from the card to a place on the map."""
    z = 55; screen = True

    def __init__(self, name, title, sub, t0, t1, x=0.72, y=0.3, w=330, tilt=4.0, point=None, enter='pop', z=None):
        self.name, self.title, self.sub, self.t0, self.t1 = name, title, sub, t0, t1
        self.x, self.y, self.w, self.tilt, self.point, self.enter = x, y, w, tilt, point, enter
        if z is not None:
            self.z = z

    def draw(self, ctx):
        t = ctx.t; cv = ctx.cv
        k = pop(t - self.t0, 0.3)
        out = smooth((t - (self.t1 - 0.22)) / 0.22)
        if k <= 0.01 or out >= 1:
            return
        cx, cy = self.x * W, self.y * H
        if self.enter == 'slide':
            cx += (1 - ease((t - self.t0) / 0.35)) * W * 0.7
        cx -= 0 if out == 0 else 0
        s = k * (1 - 0.6 * out)
        a = 1 - out
        w = self.w; ph = w * 1.25; fr = w * 0.055; mat = w * 0.035
        plate = w * 0.30
        tot_h = ph + 2 * (fr + mat) + plate
        sway = 1.4 * math.sin((t - self.t0) * 1.6)
        if self.point and a > 0:
            px, py = ctx.pt(*self.point)
            u = smooth((t - self.t0 - 0.2) / 0.3) * a
            if u > 0:
                ex, ey = lerp(cx, px, u), lerp(cy + tot_h * 0.5 * s, py, u)
                cv.drawLine(cx, cy + tot_h * 0.45 * s, ex, ey, paint('#ffffff', 0.9 * a, stroke=4))
                if u >= 0.99:
                    cv.drawCircle(px, py, 11, paint('#ffffff', a)); cv.drawCircle(px, py, 11, paint('#111111', a, stroke=3))
        cv.save(); cv.translate(cx, cy); cv.rotate(self.tilt + sway); cv.scale(s, s)
        top = -tot_h / 2
        ow = w + 2 * (fr + mat)
        outer = skia.Rect.MakeXYWH(-ow / 2, top, ow, ph + 2 * (fr + mat))
        cv.drawRect(outer.makeOffset(10, 16), paint('#000000', 0.45 * a, blur=16))
        # gold frame with bevel
        g = skia.GradientShader.MakeLinear([skia.Point(-ow / 2, top), skia.Point(ow / 2, top + ow)],
                                           [skia.Color4f(0.98, 0.84, 0.45, a), skia.Color4f(0.70, 0.48, 0.16, a), skia.Color4f(0.95, 0.78, 0.38, a)])
        pf = skia.Paint(AntiAlias=True, Shader=g)
        cv.drawRect(outer, pf)
        cv.drawRect(outer, paint('#3b2608', a, stroke=3))
        inner = outer.makeInset(fr, fr)
        cv.drawRect(inner, paint('#f6efdc', a))
        cv.drawRect(inner, paint('#5a3d10', 0.8 * a, stroke=2))
        pic = inner.makeInset(mat, mat)
        cv.drawImageRect(_img(self.name), pic, skia.SamplingOptions(skia.FilterMode.kLinear),
                         paint('#ffffff', a))
        cv.drawRect(pic, paint('#000000', 0.35 * a, stroke=2))
        # white flash on entry
        u = (t - self.t0) / 0.3
        if 0 <= u < 1:
            cv.drawRect(outer, paint('#ffffff', (1 - u) ** 1.5 * 0.8))
        # name plate (dark ribbon)
        py0 = outer.bottom() - fr * 0.4
        pr = skia.Rect.MakeXYWH(-ow / 2 - 14, py0, ow + 28, plate)
        cv.drawRRect(skia.RRect.MakeRectXY(pr.makeOffset(4, 7), 8, 8), paint('#000000', 0.4 * a, blur=8))
        cv.drawRRect(skia.RRect.MakeRectXY(pr, 8, 8), paint('#1b1b22', 0.96 * a))
        cv.drawRRect(skia.RRect.MakeRectXY(pr.makeInset(5, 5), 5, 5), paint('#e8c46a', 0.9 * a, stroke=2))
        fs = w * 0.105
        while text_w(self.title, font(INTER_B, fs)) > ow * 0.98:
            fs *= 0.95
        f = font(INTER_B, fs)
        draw_text(cv, self.title, 0, py0 + plate * 0.47, f, color='#ffffff', a=a, shadow=0)
        if self.sub:
            f2 = font(INTER, w * 0.07)
            draw_text(cv, self.sub, 0, py0 + plate * 0.82, f2, color='#e8c46a', a=a, shadow=0)
        cv.restore()

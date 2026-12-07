"""Peg dolls in the reference style.
- Body/costume: either a ChatGPT PNG (assets/dolls/<name>.png, blank face, no arms) or a procedural placeholder.
- Face, eyebrows, mouth, noodle arms and white glove hands are always drawn here, so they can animate.
Local doll space: base centre = (0,0), up = -y, total height ~ 1000 units (head r = 205, centre y = -760)."""
import math, os, functools, json
import numpy as np
import skia
from .stage import paint, col, pop, lerp, smooth, out_back

OUT = '#2a1b12'
HEAD_R, HEAD_Y = 238.0, -775.0
DOLL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'assets', 'dolls_v3')


def _shade(cv, path, base, light=0.16, dark=0.22, x0=-260, x1=260):
    """fill + cel-ish shading: light from upper-left, darker right side"""
    cv.drawPath(path, paint(base))
    sh = skia.GradientShader.MakeLinear([(x0, 0), (x1, 0)],
                                        [skia.Color4f(1, 1, 1, light), skia.Color4f(1, 1, 1, 0), skia.Color4f(0, 0, 0, 0), skia.Color4f(0, 0, 0, dark)],
                                        [0.0, 0.42, 0.55, 1.0])
    p = skia.Paint(AntiAlias=True); p.setShader(sh)
    cv.drawPath(path, p)


def body_path(top=150, bot=270, y_top=-600):
    p = skia.Path()
    p.moveTo(-top, y_top)
    p.cubicTo(-top - 20, y_top + 150, -bot, -260, -bot, -70)
    p.cubicTo(-bot, -18, -bot + 18, 0, -bot + 55, 0)
    p.lineTo(bot - 55, 0)
    p.cubicTo(bot - 18, 0, bot, -18, bot, -70)
    p.cubicTo(bot, -260, top + 20, y_top + 150, top, y_top)
    p.close()
    return p


def _circle(x, y, r):
    p = skia.Path(); p.addCircle(x, y, r); return p


def _hat(cv, kind, c, c2):
    hy = HEAD_Y
    R = HEAD_R
    o = paint(OUT, stroke=9)
    if kind == 'bicorne':
        p = skia.Path(); p.moveTo(-R * 1.35, hy - R * 0.55); p.cubicTo(-R * 0.9, hy - R * 1.65, R * 0.9, hy - R * 1.65, R * 1.35, hy - R * 0.55)
        p.cubicTo(R * 0.6, hy - R * 0.85, -R * 0.6, hy - R * 0.85, -R * 1.35, hy - R * 0.55); p.close()
        _shade(cv, p, c); cv.drawPath(p, o)
        cv.drawPath(_circle(0, hy - R * 1.0, R * 0.17), paint(c2)); cv.drawPath(_circle(0, hy - R * 1.0, R * 0.17), paint(OUT, stroke=6))
    elif kind == 'top':
        p = skia.Path(); p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-R * 0.62, hy - R * 1.75, R * 0.62, hy - R * 0.62), 18, 18))
        _shade(cv, p, c); cv.drawPath(p, o)
        b = skia.Path(); b.addRect(skia.Rect.MakeLTRB(-R * 0.62, hy - R * 0.95, R * 0.62, hy - R * 0.76)); cv.drawPath(b, paint(c2)); cv.drawPath(b, paint(OUT, stroke=5))
        br = skia.Path(); br.addOval(skia.Rect.MakeLTRB(-R * 1.0, hy - R * 0.80, R * 1.0, hy - R * 0.50)); _shade(cv, br, c); cv.drawPath(br, o)
        cv.drawPath(p, paint(c)); _shade(cv, p, c); cv.drawPath(p, o)
        cv.drawPath(b, paint(c2)); cv.drawPath(b, paint(OUT, stroke=5))
    elif kind == 'bowler':
        br = skia.Path(); br.addOval(skia.Rect.MakeLTRB(-R * 1.02, hy - R * 0.82, R * 1.02, hy - R * 0.56)); _shade(cv, br, c); cv.drawPath(br, o)
        p = skia.Path(); p.addArc(skia.Rect.MakeLTRB(-R * 0.72, hy - R * 1.55, R * 0.72, hy - R * 0.25), 180, 180); p.close()
        _shade(cv, p, c); cv.drawPath(p, o)
        b = skia.Path(); b.addRect(skia.Rect.MakeLTRB(-R * 0.72, hy - R * 0.95, R * 0.72, hy - R * 0.78)); cv.drawPath(b, paint(c2)); cv.drawPath(b, paint(OUT, stroke=5))
    elif kind == 'shako':
        p = skia.Path(); p.moveTo(-R * 0.70, hy - R * 0.62); p.lineTo(-R * 0.62, hy - R * 1.70); p.lineTo(R * 0.62, hy - R * 1.70); p.lineTo(R * 0.70, hy - R * 0.62); p.close()
        _shade(cv, p, c); cv.drawPath(p, o)
        v = skia.Path(); v.addOval(skia.Rect.MakeLTRB(-R * 0.85, hy - R * 0.78, R * 0.85, hy - R * 0.50)); _shade(cv, v, '#1b1b1b'); cv.drawPath(v, o)
        cv.drawPath(_circle(0, hy - R * 1.25, R * 0.16), paint(c2)); cv.drawPath(_circle(0, hy - R * 1.25, R * 0.16), paint(OUT, stroke=5))
        pl = skia.Path(); pl.addOval(skia.Rect.MakeLTRB(-R * 0.13, hy - R * 2.05, R * 0.13, hy - R * 1.68)); cv.drawPath(pl, paint('#f2efe6')); cv.drawPath(pl, paint(OUT, stroke=5))
    elif kind == 'fur':
        p = skia.Path(); p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-R * 0.98, hy - R * 1.45, R * 0.98, hy - R * 0.45), 70, 70))
        _shade(cv, p, c); cv.drawPath(p, o)
        rng = np.random.default_rng(4)
        for i in range(70):
            a = rng.uniform(-R * 0.9, R * 0.9); b = rng.uniform(hy - R * 1.4, hy - R * 0.55)
            cv.drawLine(a, b, a + rng.uniform(-14, 14), b + rng.uniform(8, 22), paint(c2, 0.55, stroke=4))
    elif kind == 'crown':
        p = skia.Path(); p.moveTo(-R * 0.75, hy - R * 0.70)
        for i, xx in enumerate(np.linspace(-0.75, 0.75, 7)):
            p.lineTo(R * xx, hy - R * (1.45 if i % 2 == 0 else 1.10))
        p.lineTo(R * 0.75, hy - R * 0.70); p.close()
        _shade(cv, p, c); cv.drawPath(p, o)
        for xx in (-0.45, 0, 0.45):
            cv.drawPath(_circle(R * xx, hy - R * 0.88, R * 0.08), paint(c2))
    elif kind == 'wide':
        br = skia.Path(); br.addOval(skia.Rect.MakeLTRB(-R * 1.45, hy - R * 0.86, R * 1.45, hy - R * 0.48)); _shade(cv, br, c); cv.drawPath(br, o)
        p = skia.Path(); p.moveTo(-R * 0.75, hy - R * 0.70); p.cubicTo(-R * 0.75, hy - R * 1.6, R * 0.75, hy - R * 1.6, R * 0.75, hy - R * 0.70); p.close()
        _shade(cv, p, c); cv.drawPath(p, o)
        b = skia.Path(); b.addRect(skia.Rect.MakeLTRB(-R * 0.75, hy - R * 0.98, R * 0.75, hy - R * 0.80)); cv.drawPath(b, paint(c2)); cv.drawPath(b, paint(OUT, stroke=5))
    elif kind == 'hardhat':
        br = skia.Path(); br.addOval(skia.Rect.MakeLTRB(-R * 1.12, hy - R * 0.80, R * 1.12, hy - R * 0.56)); _shade(cv, br, c); cv.drawPath(br, o)
        p = skia.Path(); p.addArc(skia.Rect.MakeLTRB(-R * 0.92, hy - R * 1.62, R * 0.92, hy - R * 0.25), 180, 180); p.close()
        _shade(cv, p, c); cv.drawPath(p, o)
        cv.drawLine(0, hy - R * 1.55, 0, hy - R * 0.7, paint(OUT, stroke=7))


def _hair(cv, spec):
    kind = spec.get('hair'); c = spec.get('hair_col', '#3b2a1e')
    R, hy = HEAD_R, HEAD_Y
    if not kind:
        return
    p = skia.Path()
    if kind == 'short':
        p.addArc(skia.Rect.MakeLTRB(-R * 1.03, hy - R * 1.05, R * 1.03, hy + R * 0.55), 180, 180)
        p.lineTo(R * 0.95, hy - R * 0.05); p.cubicTo(R * 0.4, hy - R * 0.55, -R * 0.4, hy - R * 0.55, -R * 0.95, hy - R * 0.05); p.close()
    elif kind == 'side':      # receding: hair hugging the sides and back of the head
        q = skia.Path(); q.moveTo(-R * 0.99, hy + R * 0.15)
        q.cubicTo(-R * 1.08, hy - R * 0.55, -R * 0.75, hy - R * 0.95, -R * 0.35, hy - R * 0.98)
        q.cubicTo(-R * 0.55, hy - R * 0.70, -R * 0.78, hy - R * 0.35, -R * 0.80, hy + R * 0.10); q.close()
        for sgn in (1, -1):
            cv.save(); cv.scale(sgn, 1); _shade(cv, q, c); cv.drawPath(q, paint(OUT, stroke=7)); cv.restore()
        return
    elif kind == 'wavy':
        p.addArc(skia.Rect.MakeLTRB(-R * 1.08, hy - R * 1.08, R * 1.08, hy + R * 0.7), 170, 200)
        p.cubicTo(R * 0.6, hy - R * 0.45, R * 0.1, hy - R * 0.35, -R * 0.2, hy - R * 0.55)
        p.cubicTo(-R * 0.5, hy - R * 0.4, -R * 0.9, hy - R * 0.2, -R * 1.05, hy + R * 0.1); p.close()
    _shade(cv, p, c); cv.drawPath(p, paint(OUT, stroke=8))


def _facial_hair(cv, spec):
    R, hy = HEAD_R, HEAD_Y
    c = spec.get('beard_col', spec.get('hair_col', '#3b2a1e'))
    if spec.get('beard'):
        p = skia.Path(); p.moveTo(-R * 0.90, hy + R * 0.18)
        p.cubicTo(-R * 0.80, hy + R * 1.30, R * 0.80, hy + R * 1.30, R * 0.90, hy + R * 0.18)
        p.cubicTo(R * 0.45, hy + R * 0.62, -R * 0.45, hy + R * 0.62, -R * 0.90, hy + R * 0.18); p.close()
        _shade(cv, p, c); cv.drawPath(p, paint(OUT, stroke=8))
    if spec.get('sideburns'):
        for s in (-1, 1):
            p = skia.Path(); p.moveTo(s * R * 0.97, hy - R * 0.25); p.cubicTo(s * R * 1.02, hy + R * 0.45, s * R * 0.75, hy + R * 0.75, s * R * 0.45, hy + R * 0.62)
            p.cubicTo(s * R * 0.62, hy + R * 0.35, s * R * 0.78, hy + R * 0.05, s * R * 0.80, hy - R * 0.28); p.close()
            _shade(cv, p, c); cv.drawPath(p, paint(OUT, stroke=6))
    if spec.get('moustache'):
        for s in (-1, 1):
            p = skia.Path(); p.moveTo(0, hy + R * 0.33); p.cubicTo(s * R * 0.25, hy + R * 0.22, s * R * 0.55, hy + R * 0.28, s * R * 0.62, hy + R * 0.42)
            p.cubicTo(s * R * 0.42, hy + R * 0.48, s * R * 0.18, hy + R * 0.48, 0, hy + R * 0.42); p.close()
            cv.drawPath(p, paint(c)); cv.drawPath(p, paint(OUT, stroke=4))


def _costume(cv, spec, body):
    """painted-on clothes, clipped to the body"""
    cv.save(); cv.clipPath(body, doAntiAlias=True)
    c = spec.get('coat', '#2c3e66')
    _shade(cv, body, c, light=0.18, dark=0.28)
    inner = spec.get('inner')
    if inner:   # open coat: V/front panel
        p = skia.Path(); p.moveTo(-70, -610); p.lineTo(70, -610); p.lineTo(95, 0); p.lineTo(-95, 0); p.close()
        _shade(cv, p, inner, light=0.12, dark=0.15, x0=-100, x1=100)
        cv.drawLine(-70, -610, -95, 0, paint(OUT, 0.8, stroke=6)); cv.drawLine(70, -610, 95, 0, paint(OUT, 0.8, stroke=6))
    if spec.get('shirt'):      # collar + tie/cravat
        p = skia.Path(); p.moveTo(-60, -615); p.lineTo(0, -500); p.lineTo(60, -615); p.close()
        cv.drawPath(p, paint(spec['shirt'])); cv.drawPath(p, paint(OUT, stroke=5))
        if spec.get('tie'):
            t = skia.Path(); t.moveTo(-22, -585); t.lineTo(22, -585); t.lineTo(30, -470); t.lineTo(0, -430); t.lineTo(-30, -470); t.close()
            cv.drawPath(t, paint(spec['tie'])); cv.drawPath(t, paint(OUT, stroke=5))
    if spec.get('buttons'):
        x = spec.get('button_x', 0)
        for i, y in enumerate(np.linspace(-520, -110, 6)):
            for xx in ([x] if not spec.get('double') else [x - 50, x + 50]):
                cv.drawPath(_circle(xx, y, 13), paint(spec['buttons'])); cv.drawPath(_circle(xx, y, 13), paint(OUT, stroke=4))
    if spec.get('sash'):
        p = skia.Path(); p.moveTo(-200, -560); p.lineTo(-140, -610); p.lineTo(230, -150); p.lineTo(200, -80); p.close()
        _shade(cv, p, spec['sash'], light=0.2, dark=0.2); cv.drawPath(p, paint(OUT, 0.7, stroke=5))
    if spec.get('crossbelts'):
        for s in (-1, 1):
            p = skia.Path(); p.moveTo(s * -190, -590); p.lineTo(s * -140, -620); p.lineTo(s * 240, -90); p.lineTo(s * 200, -40); p.close()
            cv.drawPath(p, paint(spec['crossbelts'])); cv.drawPath(p, paint(OUT, 0.6, stroke=4))
    if spec.get('belt'):
        b = skia.Path(); b.addRect(skia.Rect.MakeLTRB(-300, -230, 300, -175)); cv.drawPath(b, paint(spec['belt'])); cv.drawPath(b, paint(OUT, stroke=5))
        bk = skia.Path(); bk.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-32, -240, 32, -165), 8, 8)); cv.drawPath(bk, paint('#d8b44a')); cv.drawPath(bk, paint(OUT, stroke=5))
    if spec.get('suspenders'):
        for s in (-1, 1):
            cv.drawLine(s * 90, -620, s * 120, -0, paint(spec['suspenders'], stroke=26)); cv.drawLine(s * 90, -620, s * 120, 0, paint(OUT, 0.5, stroke=3))
    if spec.get('epaulettes'):
        for s in (-1, 1):
            p = skia.Path(); p.addOval(skia.Rect.MakeLTRB(s * 150 - 70, -640, s * 150 + 70, -575)); cv.drawPath(p, paint(spec['epaulettes'])); cv.drawPath(p, paint(OUT, stroke=5))
            for i in range(6):
                xx = s * 150 + (i - 2.5) * 22
                cv.drawLine(xx, -585, xx, -545, paint(spec['epaulettes'], stroke=7))
    if spec.get('fur_trim'):
        p = skia.Path(); p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-190, -650, 190, -560), 45, 45)); _shade(cv, p, spec['fur_trim']); cv.drawPath(p, paint(OUT, 0.7, stroke=5))
        p = skia.Path(); p.addRect(skia.Rect.MakeLTRB(-40, -600, 40, 0)); _shade(cv, p, spec['fur_trim']);
    if spec.get('patch'):
        cv.drawPath(_circle(-110, -330, 30), paint(spec['patch'], 0.5))
    # fabric folds
    for x in (-150, -60, 90, 170):
        cv.drawLine(x, -300, x * 1.12, -30, paint(OUT, 0.10, stroke=10))
    cv.restore()


def _keyed(path):
    """load a ChatGPT doll PNG; a green / magenta screen (or white) background is keyed out with soft edges + green despill"""
    import cv2
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im.ndim == 2:
        im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGRA)
    if im.shape[2] == 4 and im[..., 3].min() < 250:
        return skia.Image.open(path)                      # already transparent
    bgr = im[..., :3].astype(np.float32)
    b, g, r = bgr[..., 0], bgr[..., 1], bgr[..., 2]
    corners = np.concatenate([bgr[:8, :8].reshape(-1, 3), bgr[:8, -8:].reshape(-1, 3), bgr[-8:, :8].reshape(-1, 3), bgr[-8:, -8:].reshape(-1, 3)])
    cb, cg, cr = np.median(corners, 0)
    if cg > cr + 40 and cg > cb + 40:                   # green screen
        k = g - np.maximum(r, b)                           # how green a pixel is
        a = 1 - np.clip((k - 30) / 70, 0, 1)
        g2 = np.minimum(g, np.maximum(r, b) + 8)          # despill green fringes
        bgr = np.dstack([b, g2, r])
    elif cr > cg + 40 and cb > cg + 40:                 # magenta screen (props that contain green, e.g. the trophy)
        k = np.minimum(r, b) - g                           # how magenta a pixel is
        a = 1 - np.clip((k - 30) / 70, 0, 1)
        m = np.minimum(r, b); lim = g + 8
        bgr = np.dstack([np.where(b > r, np.minimum(b, np.maximum(r, lim)), b), g,
                         np.where(r >= b, np.minimum(r, np.maximum(b, lim)), r)])   # despill magenta fringes
    else:                                                  # plain white: flood from the border
        d = np.abs(bgr - np.array([cb, cg, cr])).max(2)
        mask = (d < 18).astype(np.uint8)
        n, lab = cv2.connectedComponents(mask)
        border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
        a = 1 - np.isin(lab, list(border)).astype(np.float32)
    a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 0.8)
    rgba = np.dstack([bgr[..., 2], bgr[..., 1], bgr[..., 0], a * 255]).clip(0, 255).astype(np.uint8)
    return skia.Image.fromarray(np.ascontiguousarray(rgba), colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)


class DollArt:
    """renders the static body + head (no face, no arms) into a cached skia.Image"""
    SIZE = (720, 1180)   # px for local units -360..360 x -1120..60

    def __init__(self, name, spec):
        self.name, self.spec = name, spec
        self.meta = dict(face=(0, HEAD_Y), head_r=HEAD_R, shoulders=((-185, -560), (185, -560)))
        png = os.path.join(DOLL_DIR, name + '.png')
        self.png = None
        if os.path.exists(png):
            img = _keyed(png)
            self.png = img
            mp = png[:-4] + '.json'
            if os.path.exists(mp):
                m = json.load(open(mp))
                # metadata in image fractions -> local units (image fitted so its bottom = base, height = 1060)
                sc = 1060 / img.height()
                fx, fy = m['face']; self.meta['face'] = ((fx - 0.5) * img.width() * sc, (fy - 1) * img.height() * sc)
                self.meta['head_r'] = m.get('head_r', 0.22) * img.width() * sc
                self.meta['shoulders'] = tuple(((sx - 0.5) * img.width() * sc, (sy - 1) * img.height() * sc) for sx, sy in m['shoulders'])
        self.image = self._render()

    def _render(self):
        w, h = self.SIZE
        surf = skia.Surface(w, h); cv = surf.getCanvas(); cv.clear(skia.Color4f(0, 0, 0, 0))
        cv.translate(w / 2, h - 60)
        if self.png is not None:
            sc = 1060 / self.png.height()
            cv.drawImageRect(self.png, skia.Rect.MakeXYWH(-self.png.width() * sc / 2, -1060, self.png.width() * sc, 1060),
                             skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear))
            return surf.makeImageSnapshot()
        # no ChatGPT PNG yet: neutral grey stand-in silhouette (placement/size only, not a design)
        body = body_path(150, 265)
        cv.drawPath(body, paint('#9a9a9a', 0.85)); cv.drawPath(body, paint('#555555', stroke=8))
        cv.drawCircle(0, HEAD_Y, HEAD_R, paint('#b4b4b4', 0.9)); cv.drawCircle(0, HEAD_Y, HEAD_R, paint('#555555', stroke=8))
        from .stage import font, INTER_B, draw_text
        draw_text(cv, self.name, 0, -300, font(INTER_B, 70), color='#ffffff', shadow=0.4)
        return surf.makeImageSnapshot()


# ---------------------------------------------------------------- face + arms (animated)
EXPR = {
    #          brow L(angle,deg), brow R, brow y, mouth
    'neutral': (0, 0, 0.0, 'dash'),
    'happy': (-6, 6, -0.04, 'smile'),
    'smug': (12, -2, 0.02, 'smirk'),
    'sad': (-18, 18, 0.03, 'frown'),
    'worried': (-22, 22, -0.02, 'wobble'),
    'angry': (22, -22, 0.06, 'frown'),
    'shock': (-10, 10, -0.12, 'gag'),
    'surprised': (-8, 8, -0.10, 'o'),
    'thinking': (12, -14, 0.0, 'side'),
    'determined': (16, -16, 0.04, 'flat'),
}


def draw_face(cv, meta, expr='neutral', blink=0.0, talk=0.0, look=(0, 0), brows=True, beard=False):
    fx, fy = meta['face']; R = meta['head_r']
    bl, br, by, mouth = EXPR.get(expr, EXPR['neutral'])
    ex, ey = R * 0.36, fy + R * 0.02
    lx, ly = look[0] * R * 0.05, look[1] * R * 0.04
    ink = paint('#121212')
    for s in (-1, 1):
        x = fx + s * ex + lx
        h = R * 0.17 * (1 - 0.92 * blink) * (1.15 if expr in ('shock', 'surprised') else 1.0)
        cv.drawOval(skia.Rect.MakeLTRB(x - R * 0.085, ey + ly - h / 2, x + R * 0.085, ey + ly + h / 2), ink)
        if blink < 0.5:
            cv.drawCircle(x - R * 0.03, ey + ly - h * 0.22, R * 0.028, paint('#ffffff', 0.9))
    if brows and (expr != 'neutral'):
        for s, ang in ((-1, bl), (1, br)):
            x = fx + s * ex
            y = ey - R * (0.30 - by)
            a = math.radians(ang) * s
            dx, dy = math.cos(a) * R * 0.15, math.sin(a) * R * 0.15
            cv.drawLine(x - dx, y - dy, x + dx, y + dy, paint('#121212', stroke=R * 0.06))
    my = fy + R * (0.42 if not beard else 0.47)
    mw = R * 0.12
    st = paint('#121212', stroke=R * 0.035)
    if talk > 0.05 and mouth in ('dash', 'smile', 'flat', 'smirk', 'frown'):
        o = R * 0.10 * talk
        cv.drawOval(skia.Rect.MakeLTRB(fx - mw * 0.8, my - o * 0.4, fx + mw * 0.8, my + o), paint('#3a1414'))
        cv.drawOval(skia.Rect.MakeLTRB(fx - mw * 0.8, my - o * 0.4, fx + mw * 0.8, my + o), st)
        return
    if mouth == 'dash' or mouth == 'flat':
        cv.drawLine(fx - mw * (0.5 if mouth == 'dash' else 0.9), my, fx + mw * (0.5 if mouth == 'dash' else 0.9), my, st)
    elif mouth == 'smile':
        p = skia.Path(); p.moveTo(fx - mw, my - R * 0.02); p.quadTo(fx, my + R * 0.13, fx + mw, my - R * 0.02); cv.drawPath(p, st)
    elif mouth == 'smirk':
        p = skia.Path(); p.moveTo(fx - mw * 0.7, my + R * 0.02); p.quadTo(fx + mw * 0.3, my + R * 0.05, fx + mw, my - R * 0.06); cv.drawPath(p, st)
    elif mouth == 'frown':
        p = skia.Path(); p.moveTo(fx - mw, my + R * 0.06); p.quadTo(fx, my - R * 0.07, fx + mw, my + R * 0.06); cv.drawPath(p, st)
    elif mouth == 'wobble':
        p = skia.Path(); p.moveTo(fx - mw, my + R * 0.03)
        for i in range(1, 5):
            p.lineTo(fx - mw + i * mw / 2, my + (R * 0.03 if i % 2 == 0 else -R * 0.03))
        cv.drawPath(p, st)
    elif mouth == 'o':
        cv.drawOval(skia.Rect.MakeLTRB(fx - R * 0.07, my - R * 0.06, fx + R * 0.07, my + R * 0.11), paint('#3a1414'))
        cv.drawOval(skia.Rect.MakeLTRB(fx - R * 0.07, my - R * 0.06, fx + R * 0.07, my + R * 0.11), st)
    elif mouth == 'gag':       # the refs' long dropped-jaw shock mouth
        r = skia.Rect.MakeLTRB(fx - R * 0.20, my - R * 0.08, fx + R * 0.20, my + R * 1.25)
        cv.drawOval(r, paint('#5b1a1f'));
        cv.drawOval(skia.Rect.MakeLTRB(fx - R * 0.13, my + R * 0.75, fx + R * 0.13, my + R * 1.18), paint('#e0727d'))
        cv.drawOval(r, paint('#121212', stroke=R * 0.045))
    elif mouth == 'side':
        cv.drawLine(fx + mw * 0.1, my, fx + mw * 0.9, my - R * 0.02, st)


def glove(cv, x, y, ang, s, fist=False):
    cv.save(); cv.translate(x, y); cv.rotate(math.degrees(ang)); cv.scale(s, s)
    p = skia.Path()
    if fist:
        p.addCircle(0, 0, 30)
    else:
        p.addOval(skia.Rect.MakeLTRB(-26, -32, 34, 30))
    th = skia.Path(); th.addOval(skia.Rect.MakeLTRB(-8, -48, 14, -16))
    cuff = skia.Path(); cuff.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-46, -24, -18, 24), 8, 8))
    for q in (cuff, th, p):
        cv.drawPath(q, paint('#fbfbf8')); cv.drawPath(q, paint('#141414', stroke=5))
    cv.drawLine(14, -6, 30, -6, paint('#141414', 0.6, stroke=3)); cv.drawLine(14, 8, 30, 8, paint('#141414', 0.6, stroke=3))
    cv.restore()


POSES = {   # hand targets in local units relative to the shoulder, + elbow bend
    'rest': ((-40, 360), (40, 360)),
    'wave': ((-40, 360), (200, -330)),
    'point': ((-40, 360), (380, -60)),
    'point_l': ((-380, -60), (40, 360)),
    'raise': ((-200, -330), (200, -330)),
    'shrug': ((-230, -40), (230, -40)),
    'hips': ((40, 260), (-40, 260)),
    'present': ((-40, 360), (330, 120)),
    'hold': ((60, 230), (-60, 230)),
    'think': ((-40, 360), (-90, -140)),
    'cheer': ((-250, -380), (250, -380)),
    'shock': ((-60, -300), (60, -300)),
}


def arms(cv, meta, pose_a='rest', pose_b=None, mix=0.0, t=0.0, wave=False, scale=1.0, hand_l=None, hand_r=None):
    sh = meta['shoulders']
    pa = POSES[pose_a]; pb = POSES[pose_b or pose_a]
    st = paint('#141414', stroke=13 * scale)
    out = []
    for i, ((sx, sy), sgn) in enumerate(zip(sh, (-1, 1))):
        hx = lerp(pa[i][0], pb[i][0], mix); hy = lerp(pa[i][1], pb[i][1], mix)
        if wave and i == 1:
            hx += 45 * math.sin(t * 11)
        hy += 6 * math.sin(t * 2.1 + i)
        ex = sx + hx; ey = sy + hy
        # noodle: shoulder -> soft S curve -> hand
        mx = (sx + ex) / 2 + sgn * 70; my = (sy + ey) / 2 + 25
        p = skia.Path(); p.moveTo(sx, sy); p.quadTo(mx, my, ex, ey)
        cv.drawPath(p, st)
        ang = math.atan2(ey - my, ex - mx)
        glove(cv, ex, ey, ang, 1.15 * scale)
        out.append((ex, ey, ang))
    return out


class Doll:
    """a doll on the timeline. pos: (lon,lat) pinned to the map, or ('screen', x, y).
    h: height in screen px when the camera span equals span_ref (scales with the map), or fixed if screen."""

    def __init__(self, art, t0, t1, pos, h=260, span_ref=None, expr=None, pose=None, flip=False,
                 talk=(), z=20, exit=None, enter='pop', hop=(), tilt=None, grey=None, props=None, shadow=True):
        self.art, self.t0, self.t1, self.pos, self.h = art, t0, t1, pos, h
        self.span_ref = span_ref
        self.expr = expr or [(t0, 'neutral')]          # list of (t, expr)
        self.pose = pose or [(t0, 'rest')]             # list of (t, pose)
        self.flip, self.talk, self.z, self.exit, self.enter, self.hop = flip, talk, z, exit, enter, hop
        self.tilt, self.grey, self.props, self.shadow = tilt, grey, props or [], shadow
        self.screen = pos[0] == 'screen'
        self.seed = hash(art.name) % 1000

    def _at(self, seq, t):
        cur = seq[0][1]; tc = seq[0][0]; prev = cur
        for tt, v in seq:
            if t >= tt:
                prev, cur, tc = cur, v, tt
        return cur, prev, t - tc

    def draw(self, ctx):
        t = ctx.t; cv = ctx.cv
        if self.screen:
            x, y = self.pos[1], self.pos[2]; scale = self.h / 1000
        else:
            x, y = ctx.pt(*self.pos)
            s_now = ctx.cam.at(t)[2] * 360
            scale = self.h / 1000 * ((self.span_ref / s_now) if self.span_ref else 1.0)
        if x < -400 or x > 1480 or y < -300 or y > 2400 or scale < 0.02:
            return
        # entrance / exit
        k = 1.0; dx = 0
        if self.enter == 'pop':
            k = pop(t - self.t0)
        elif self.enter == 'slide':
            dx = -(1 - smooth((t - self.t0) / 0.35)) * 900
        if self.exit:
            kind, te = self.exit
            if t > te:
                u = (t - te) / 0.3
                if kind == 'pop':
                    k *= max(0, 1 - smooth(u))
                elif kind == 'slide':
                    dx += smooth(u) * 1200
        if k <= 0.01:
            return
        breathe = 1 + 0.012 * math.sin(t * 2.4 + self.seed)
        hop = 0
        for th in self.hop:
            if 0 <= t - th < 0.35:
                hop = -math.sin((t - th) / 0.35 * math.pi) * 60
        for (a, b) in self.talk:
            if a <= t <= b:
                hop += -abs(math.sin((t - a) * 9)) * 12
        tilt = 0
        if self.tilt and t > self.tilt[0]:
            tilt = self.tilt[1] * smooth((t - self.tilt[0]) / 0.4)
        sway = 1.2 * math.sin(t * 1.3 + self.seed)
        cv.save()
        cv.translate(x + dx, y)
        cv.scale(scale * k, scale * k)
        if self.shadow:
            cv.drawOval(skia.Rect.MakeLTRB(-300, -40, 300, 45), paint('#000000', 0.28, blur=22))
        cv.rotate(tilt + sway)
        cv.translate(0, hop)
        cv.scale(1 / breathe ** 0.5, breathe)
        if self.flip:
            cv.scale(-1, 1)
        img = self.art.image
        w, h = img.width(), img.height()
        pnt = None
        if self.grey and t > self.grey:
            pnt = skia.Paint(ColorFilter=skia.ColorFilters.Matrix([0.3, 0.59, 0.11, 0, 0, 0.3, 0.59, 0.11, 0, 0, 0.3, 0.59, 0.11, 0, 0, 0, 0, 0, 1, 0]))
        cv.drawImage(img, -w / 2, -(h - 60), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), pnt)
        expr, _, _ = self._at(self.expr, t)
        pose, prev_pose, dt = self._at(self.pose, t)
        talk = 0
        for (a, b) in self.talk:
            if a <= t <= b:
                talk = 0.5 + 0.5 * math.sin((t - a) * 22)
        # blink every ~3.1 s
        ph = (t + self.seed * 0.37) % 3.1
        blink = max(0.0, 1 - abs(ph - 0.06) / 0.06) if ph < 0.12 else 0.0
        if self.flip:
            cv.scale(-1, 1)
        draw_face(cv, self.art.meta if not self.flip else _flip_meta(self.art.meta), expr, blink, talk,
                  beard=bool(self.art.spec.get('beard')))
        if self.flip:
            cv.scale(-1, 1)
        mix = smooth(dt / 0.25)
        hands = arms(cv, self.art.meta, prev_pose, pose, mix, t, wave=(pose == 'wave'))
        for pr in self.props:
            pr(cv, hands, t)
        cv.restore()


def _flip_meta(m):
    return dict(m, face=(-m['face'][0], m['face'][1]))

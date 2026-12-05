"""Peg-doll characters.

The doll artwork is a FACELESS, ARMLESS PNG (made in ChatGPT with the prompts in PROMPTS.md,
or a placeholder from `placeholder()`). The engine paints on top of it:
  * face: dot eyes, eyebrows, mouth -> expressions, blinking, talking
  * stick arms: thin black curved lines -> poses (rest, wave, point, shrug, cheer, hips, ...)
Meta (where the face and shoulders are) is auto-detected and can be overridden with a
<image>.json file: {"face":[x,y], "head_r":r, "shoulders":[[x,y],[x,y]], "base":y}
(all as fractions of the image width/height).
"""
import json, math, os, functools
import numpy as np
import skia
from .render import Layer, W, H, rgba, clamp, smooth, ease_out, pop, mix, SAMP
from .layers import pos_screen

INK = '#1d1a18'

# ---------------------------------------------------------------- meta

@functools.lru_cache(None)
def load_doll(path):
    """Returns (skia.Image, meta). Removes a flat white/plain background if there is no alpha."""
    from PIL import Image
    im = Image.open(path).convert('RGBA')
    a = np.asarray(im).copy()
    if a[..., 3].min() == 255:
        a = _remove_bg(a)
    ys, xs = np.nonzero(a[..., 3] > 20)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    a = a[max(0, y0 - 4):y1 + 5, max(0, x0 - 4):x1 + 5]
    h, w = a.shape[:2]
    meta = _auto_meta(a)
    side = os.path.splitext(path)[0] + '.json'
    if os.path.exists(side):
        meta.update(json.load(open(side)))
    img = skia.Image.fromarray(np.ascontiguousarray(a), colorType=skia.ColorType.kRGBA_8888_ColorType)
    return img, meta


def _remove_bg(a):
    from scipy import ndimage
    rgb = a[..., :3].astype(np.int32)
    corner = np.median(np.concatenate([rgb[:8, :8].reshape(-1, 3), rgb[:8, -8:].reshape(-1, 3),
                                       rgb[-8:, :8].reshape(-1, 3), rgb[-8:, -8:].reshape(-1, 3)]), 0)
    d = np.abs(rgb - corner).sum(-1)
    bg = d < 40
    lab, _ = ndimage.label(bg)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    mask = np.isin(lab, list(edge))
    alpha = np.where(mask, 0, 255).astype(np.float32)
    alpha = ndimage.gaussian_filter(alpha, 0.8)
    a[..., 3] = alpha.astype(np.uint8)
    return a


def _auto_meta(a):
    """Guess face centre: largest skin-coloured blob in the upper 55%; shoulders from silhouette."""
    h, w = a.shape[:2]
    rgb = a[..., :3].astype(np.float32)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    skin = (a[..., 3] > 200) & (r > 150) & (r > g + 8) & (g > b) & (r - b > 25) & (r - b < 120)
    skin[int(h * 0.6):] = False
    meta = {'face': [0.5, 0.30], 'head_r': 0.22, 'base': 0.985}
    if skin.sum() > 200:
        from scipy import ndimage
        lab, n = ndimage.label(skin)
        sizes = ndimage.sum(skin, lab, range(1, n + 1))
        k = int(np.argmax(sizes)) + 1
        ys, xs = np.nonzero(lab == k)
        meta['face'] = [float(xs.mean() / w), float(ys.mean() / h)]
        meta['head_r'] = float(max(xs.max() - xs.min(), 1) / w / 2)
    row = int(h * min(0.95, meta['face'][1] + 0.27))
    xs = np.nonzero(a[row, :, 3] > 100)[0]
    if len(xs):
        meta['shoulders'] = [[float(xs.min() / w + 0.03), row / h], [float(xs.max() / w - 0.03), row / h]]
    else:
        meta['shoulders'] = [[0.2, 0.58], [0.8, 0.58]]
    return meta

# ---------------------------------------------------------------- expressions

EXPR = {
    # brow: (inner_dy, outer_dy) in head-radius units (+ = down); mouth kind; eyes kind
    'neutral':    dict(brow=(0.0, 0.0), mouth='line', eyes='dot'),
    'happy':      dict(brow=(-0.05, -0.02), mouth='smile', eyes='dot'),
    'joy':        dict(brow=(-0.08, -0.04), mouth='grin', eyes='arc'),
    'smug':       dict(brow=(0.06, -0.06), mouth='smirk', eyes='half', brow_asym=0.08),
    'angry':      dict(brow=(0.14, -0.06), mouth='frown', eyes='dot', blush='#e8473a'),
    'furious':    dict(brow=(0.18, -0.08), mouth='shout', eyes='dot', blush='#e8473a'),
    'sad':        dict(brow=(-0.12, 0.06), mouth='frown', eyes='dot'),
    'cry':        dict(brow=(-0.14, 0.08), mouth='wail', eyes='closed', tears=True),
    'shock':      dict(brow=(-0.16, -0.12), mouth='scream', eyes='wide'),
    'surprised':  dict(brow=(-0.14, -0.10), mouth='o', eyes='wide'),
    'worried':    dict(brow=(-0.12, 0.04), mouth='wavy', eyes='dot', sweat=True),
    'confused':   dict(brow=(0.0, 0.0), mouth='wavy', eyes='dot', brow_asym=0.12),
    'determined': dict(brow=(0.10, -0.02), mouth='line', eyes='dot'),
    'suspicious': dict(brow=(0.08, 0.0), mouth='line', eyes='half', look=0.35),
    'sleepy':     dict(brow=(0.02, 0.04), mouth='line', eyes='closed'),
    'talk':       dict(brow=(-0.03, 0.0), mouth='open', eyes='dot'),
}


def draw_face(c, cx, cy, r, expr, t, blink=False, talking=False, look=0.0, alpha=1.0, eye_dx=None, eye_y=None, mouth=True):
    """Reference-style face: small solid black oval eyes set wide apart, thin arched brows right above
    them, a tiny mouth. Sizes are fractions of the head radius r (measured from the reference videos)."""
    e = EXPR.get(expr, EXPR['neutral'])
    ink = rgba(INK, alpha)
    fill = skia.Paint(AntiAlias=True, Color4f=ink)
    sw = max(1.2, r * 0.034)
    line = skia.Paint(AntiAlias=True, Color4f=ink, Style=skia.Paint.kStroke_Style, StrokeWidth=sw,
                      StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
    look = look + e.get('look', 0.0)
    ex = r * 0.40 if eye_dx is None else eye_dx       # eye spacing (each side)
    ey = cy + r * 0.06 if eye_y is None else eye_y
    ew, eh = r * 0.080, r * 0.104
    lx = look * r * 0.07
    if not e.get('blush'):
        cb = skia.Paint(AntiAlias=True, Color4f=rgba('#ff8a7a', 0.28 * alpha))
        cb.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, r * 0.06))
        for sgn in (-1, 1):
            c.drawOval(skia.Rect(cx + sgn * ex - r * 0.13, ey + r * 0.17, cx + sgn * ex + r * 0.13, ey + r * 0.27), cb)
    if e.get('blush'):
        bp = skia.Paint(AntiAlias=True, Color4f=rgba(e['blush'], 0.50 * alpha))
        bp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, r * 0.25))
        c.drawCircle(cx, cy + r * 0.05, r * 0.68, bp)
    eyes = 'closed' if blink and e['eyes'] in ('dot', 'wide', 'half') else e['eyes']
    for sgn in (-1, 1):
        x = cx + sgn * ex + lx
        if eyes == 'dot':
            c.drawOval(skia.Rect(x - ew, ey - eh, x + ew, ey + eh), fill)
            c.drawCircle(x - ew * 0.35, ey - eh * 0.40, ew * 0.32, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.9 * alpha)))
        elif eyes == 'wide':
            wp = skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', alpha))
            c.drawCircle(x, ey, r * 0.13, wp)
            c.drawCircle(x, ey, r * 0.13, line)
            c.drawCircle(x + lx * 0.4, ey, r * 0.055, fill)
        elif eyes == 'half':
            c.drawOval(skia.Rect(x - ew * 1.15, ey - eh * 0.35, x + ew * 1.15, ey + eh * 0.8), fill)
            lid = skia.Path(); lid.moveTo(x - ew * 1.9, ey - eh * 0.35); lid.lineTo(x + ew * 1.9, ey - eh * 0.35)
            c.drawPath(lid, line)
        elif eyes == 'closed':
            p = skia.Path(); p.moveTo(x - ew * 1.5, ey); p.quadTo(x, ey + eh * 0.5, x + ew * 1.5, ey)
            c.drawPath(p, line)
        elif eyes == 'arc':
            p = skia.Path(); p.moveTo(x - ew * 1.6, ey + eh * 0.3)
            p.quadTo(x, ey - eh * 1.2, x + ew * 1.6, ey + eh * 0.3)
            c.drawPath(p, line)
    # brows: thin arcs right above each eye; (inner_dy, outer_dy) tilt them for emotion
    bi, bo = e['brow']
    asym = e.get('brow_asym', 0.0)
    by = ey - r * 0.27
    bl = r * 0.17
    for sgn in (-1, 1):
        x = cx + sgn * ex + lx
        d = asym if sgn > 0 else 0.0
        xi, xo = x - sgn * bl, x + sgn * bl
        yi, yo = by + bi * r * 0.8 - d * r, by + bo * r * 0.8 - d * r
        p = skia.Path()
        p.moveTo(xi, yi)
        p.quadTo(x, min(yi, yo) - r * 0.06, xo, yo)
        bw = skia.Paint(line)
        if bi > 0.08:              # angry brows are a bit heavier, like the references
            bw.setStrokeWidth(sw * 1.6)
        c.drawPath(p, bw)
    # mouth (tiny), just under the eyes like the reference dolls
    my = ey + r * 0.26
    mw = r * 0.10
    m = e['mouth'] if mouth else None        # bearded dolls: eyes + brows only (the beard hides the mouth)
    if talking and m:
        m = 'open' if int(t * 9.0 + math.sin(t * 13) * 2) % 2 == 0 else ('line' if m in ('line', 'open') else m)
    p = skia.Path()
    if m == 'line':
        p.moveTo(cx - mw, my); p.lineTo(cx + mw, my); c.drawPath(p, line)
    elif m == 'smile':
        p.moveTo(cx - mw * 1.4, my - r * 0.02); p.quadTo(cx, my + r * 0.10, cx + mw * 1.4, my - r * 0.02); c.drawPath(p, line)
    elif m == 'frown':
        p.moveTo(cx - mw * 1.45, my + r * 0.05); p.quadTo(cx, my - r * 0.09, cx + mw * 1.45, my + r * 0.05); c.drawPath(p, line)
    elif m == 'shout':                       # wide open yelling mouth: flat top, round bottom, teeth + tongue
        k = 1 + 0.12 * math.sin(t * 17)
        mw2, mh = r * 0.19, r * 0.17 * k
        yt = my - r * 0.02
        p.moveTo(cx - mw2, yt); p.quadTo(cx, yt - r * 0.03, cx + mw2, yt)
        p.cubicTo(cx + mw2 * 0.95, yt + mh * 1.1, cx - mw2 * 0.95, yt + mh * 1.1, cx - mw2, yt); p.close()
        c.drawPath(p, skia.Paint(AntiAlias=True, Color4f=rgba('#2a1214', alpha)))
        c.save(); c.clipPath(p, doAntiAlias=True)
        c.drawRect(skia.Rect(cx - mw2, yt - r * 0.05, cx + mw2, yt + mh * 0.22), skia.Paint(Color4f=rgba('#ffffff', alpha)))
        c.drawOval(skia.Rect(cx - mw2 * 0.6, yt + mh * 0.55, cx + mw2 * 0.6, yt + mh * 1.15),
                   skia.Paint(AntiAlias=True, Color4f=rgba('#d9606f', alpha)))
        c.restore()
        c.drawPath(p, line)
    elif m == 'smirk':
        p.moveTo(cx - mw * 1.0, my + r * 0.01); p.quadTo(cx + mw * 0.4, my + r * 0.04, cx + mw * 1.3, my - r * 0.06); c.drawPath(p, line)
    elif m == 'wavy':
        p.moveTo(cx - mw * 1.3, my)
        p.cubicTo(cx - mw * 0.6, my - r * 0.06, cx - mw * 0.1, my + r * 0.06, cx + mw * 0.4, my)
        p.quadTo(cx + mw * 0.9, my - r * 0.05, cx + mw * 1.3, my); c.drawPath(p, line)
    elif m in ('open', 'o', 'grin', 'teeth', 'scream', 'wail'):
        dims = {'open': (0.13, 0.08), 'o': (0.08, 0.10), 'grin': (0.20, 0.11), 'teeth': (0.18, 0.08),
                'scream': (0.16, 0.34), 'wail': (0.18, 0.16)}[m]
        mw2, mh = dims[0] * r, dims[1] * r
        yy = my + mh * 0.3
        rect = skia.Rect(cx - mw2, yy - mh / 2, cx + mw2, yy + mh / 2)
        if m == 'grin':
            p.moveTo(cx - mw2, yy - mh / 2); p.lineTo(cx + mw2, yy - mh / 2)
            p.quadTo(cx + mw2 * 0.8, yy + mh, cx, yy + mh); p.quadTo(cx - mw2 * 0.8, yy + mh, cx - mw2, yy - mh / 2)
            p.close()
        else:
            p.addOval(rect)
        c.drawPath(p, skia.Paint(AntiAlias=True, Color4f=rgba('#2a1214', alpha)))
        if m in ('scream', 'wail', 'grin'):
            c.save(); c.clipPath(p, doAntiAlias=True)
            c.drawOval(skia.Rect(cx - mw2 * 0.7, yy + mh * 0.15, cx + mw2 * 0.7, yy + mh * 0.95),
                       skia.Paint(AntiAlias=True, Color4f=rgba('#d9606f', alpha)))
            c.restore()
        if m == 'teeth':
            c.save(); c.clipPath(p, doAntiAlias=True)
            c.drawRect(skia.Rect(cx - mw2, yy - mh / 2, cx + mw2, yy - mh * 0.05), skia.Paint(Color4f=rgba('#ffffff', alpha)))
            c.restore()
    if e.get('sweat'):
        sx, sy = cx + r * 0.72, cy - r * 0.30 + (t * 20) % (r * 0.25)
        sp = skia.Path()
        sp.moveTo(sx, sy - r * 0.13)
        sp.quadTo(sx + r * 0.08, sy, sx, sy + r * 0.04); sp.quadTo(sx - r * 0.08, sy, sx, sy - r * 0.13)
        c.drawPath(sp, skia.Paint(AntiAlias=True, Color4f=rgba('#7cc6f0', alpha)))
        c.drawPath(sp, line)
    if e.get('tears'):
        for sgn in (-1, 1):
            k = (t * 1.5) % 1
            c.drawCircle(cx + sgn * ex, ey + r * (0.12 + 0.45 * k), r * 0.04,
                         skia.Paint(AntiAlias=True, Color4f=rgba('#7cc6f0', alpha * (1 - k))))


# ---------------------------------------------------------------- arms

# per arm (left=-1 side, right=+1 side): shoulder-relative control and hand points in units of doll height.
# Values are for the RIGHT arm (screen right); the left arm is mirrored.
POSES = {
    'rest':    [(0.06, 0.10), (-0.01, 0.20)],
    'hips':    [(0.12, 0.08), (0.02, 0.16)],
    'wave':    [(0.13, -0.04), (0.12, -0.18)],
    'raise':   [(0.12, -0.08), (0.08, -0.26)],
    'cheer':   [(0.14, -0.10), (0.12, -0.26)],
    'point':   [(0.15, -0.01), (0.28, -0.05)],
    'present': [(0.12, 0.04), (0.20, -0.02)],
    'shrug':   [(0.11, 0.02), (0.15, -0.07)],
    'think':   [(0.04, 0.10), (-0.09, -0.06)],
    'facepalm': [(0.04, 0.06), (-0.10, -0.13)],
    'cross':   [(-0.02, 0.10), (-0.16, 0.08)],
    'hold':    [(0.06, 0.12), (-0.04, 0.10)],
    'grip':    [(0.09, 0.09), (0.09, 0.17)],
    'fist':    [(0.18, 0.00), (0.22, -0.14)],
    'shock':   [(0.12, -0.05), (0.17, -0.13)],
}


def arm_path(sx, sy, h, pose, side, t, anim=None):
    (cx, cy), (hx, hy) = POSES[pose]
    if anim == 'wave' or pose == 'wave':
        a = math.sin(t * 10) * 0.05
        hx += a
    if pose == 'shock':
        hy += math.sin(t * 25) * 0.008
    p = skia.Path()
    p.moveTo(sx, sy)
    p.quadTo(sx + side * cx * h, sy + cy * h, sx + side * hx * h, sy + hy * h)
    return p, (sx + side * hx * h, sy + hy * h)


def lerp_pose(p1, p2, k):
    (a1, b1), (a2, b2) = POSES[p1], POSES[p2]
    return [(a1[0] + (a2[0] - a1[0]) * k, a1[1] + (a2[1] - a1[1]) * k),
            (b1[0] + (b2[0] - b1[0]) * k, b1[1] + (b2[1] - b1[1]) * k)]

# ---------------------------------------------------------------- doll layer

def _timeline(spec, t, default):
    """spec: str or [(t, value)] -> (value, previous value, seconds since change)."""
    if isinstance(spec, str) or spec is None:
        return spec or default, spec or default, 99
    cur, prev, tc = default, default, -99
    for (ts, v) in spec:
        if t >= ts:
            prev, cur, tc = cur, v, ts
    return cur, prev, t - tc


class Doll(Layer):
    """A peg doll standing on the map or in a scene.
    pos: (lon,lat) or ('s', x, y) = position of the FEET (bottom centre).
    h: height in screen px (at z_ref if given: then it scales with the camera).
    exprs: 'happy' or [(t,'neutral'),(t2,'shock')]; arms: 'rest' or [(t,'wave'),...]
    arm_l / arm_r: override one arm only; talk: [(t0,t1)] intervals -> mouth moves.
    enter: 'pop' | 'slide' | 'none'; slide_from: (dx,dy) px; walk: [(t0,t1,(lon,lat)->(lon,lat))]
    grey_at: time to grey out + tilt (defeat, no gore)."""
    z = 60

    def __init__(self, image, pos, t0, t1=1e9, h=220, z_ref=None, exprs='neutral', arms='rest', arm_l=None,
                 arm_r=None, talk=(), look=0.0, flip=False, enter='pop', slide_from=(0, 0), shadow=True,
                 grey_at=None, props=None, hands=False, bob=True, exit='pop', move=None, fly_out=None):
        super().__init__(t0, t1)
        self.image = image
        self.pos, self.h, self.z_ref = pos, h, z_ref
        self.exprs, self.arms, self.arm_l, self.arm_r = exprs, arms, arm_l, arm_r
        self.talk, self.look, self.flip = talk, look, flip
        self.enter, self.slide_from, self.shadow = enter, slide_from, shadow
        self.grey_at, self.props, self.hands, self.bob, self.exit = grey_at, props or [], hands, bob, exit
        self.move = move          # (t0, t1, pos_to)
        self.fly_out = fly_out    # (t0, t1): 2.5D -- rushes toward the camera (dive transitions)
        self.seed = (hash(image) % 97) / 97.0

    def _pos(self, view, t):
        x, y = pos_screen(view, self.pos)
        if self.move:
            m0, m1, to = self.move
            k = smooth((t - m0) / (m1 - m0))
            x2, y2 = pos_screen(view, to)
            x, y = x + (x2 - x) * k, y + (y2 - y) * k
            if 0 < k < 1:
                y -= abs(math.sin(k * math.pi * 6)) * self.h * 0.05   # hop
        return x, y

    def draw(self, c, view, t):
        img, meta = load_doll(self.image)
        # entry / exit
        s, dx, dy, alpha = 1.0, 0.0, 0.0, 1.0
        k = (t - self.t0) / 0.3
        if self.enter == 'pop':
            s = pop(k)
        elif self.enter == 'slide':
            e = ease_out(k * 0.3 / 0.35, 3)
            dx, dy = self.slide_from[0] * (1 - e), self.slide_from[1] * (1 - e)
        elif self.enter == 'fade':
            alpha = clamp(k)
        if self.t1 < 1e8 and t > self.t1 - 0.2:
            if self.exit == 'pop':
                s *= clamp((self.t1 - t) / 0.2)
            else:
                alpha *= clamp((self.t1 - t) / 0.2)
        if s <= 0.01 or alpha <= 0:
            return
        x, y = self._pos(view, t)
        x, y = x + dx, y + dy
        h = self.h * (2 ** (view.z - self.z_ref) if self.z_ref is not None else 1)
        if self.fly_out and t > self.fly_out[0]:
            k = clamp((t - self.fly_out[0]) / (self.fly_out[1] - self.fly_out[0]))
            m = 2 ** (3.2 * k * k)
            x = W / 2 + (x - W / 2) * m
            y = H * 0.45 + (y - H * 0.45) * m
            h *= m
            alpha *= clamp((1 - k) / 0.35)
            if alpha <= 0:
                return
        if h < 4:
            return
        w = h * img.width() / img.height()
        # idle squash/bob
        sy_ = 1.0
        if self.bob:
            ph = (t + self.seed * 3) * 2 * math.pi * 1.05
            sy_ = 1 + 0.018 * math.sin(ph)
        sx_ = 1 / sy_
        grey = clamp((t - self.grey_at) / 0.4) if self.grey_at is not None else 0
        c.save()
        c.translate(x, y)
        if grey:
            c.rotate(-14 * grey)
        c.scale(s * sx_, s * sy_)
        # contact shadow, cast slightly right like the references
        if self.shadow:
            sp = skia.Paint(AntiAlias=True, Color4f=rgba('#000000', 0.33 * alpha))
            sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(1.5, h * 0.03)))
            c.drawOval(skia.Rect(-w * 0.38, -h * 0.05, w * 0.62, h * 0.045), sp)
        if self.flip:
            c.scale(-1, 1)
        paint = skia.Paint(AntiAlias=True)
        if alpha < 1:
            paint.setAlphaf(alpha)
        if grey:
            m = [0.33, 0.59, 0.11, 0, 0] * 3 + [0, 0, 0, 1, 0]
            ident = [1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0]
            mm = [ident[i] * (1 - grey) + m[i] * grey for i in range(20)]
            paint.setColorFilter(skia.ColorFilters.Matrix(mm))
        top = -h * meta.get('base', 0.985)
        c.drawImageRect(img, skia.Rect(-w / 2, top, w / 2, top + h), SAMP, paint)
        if self.flip:
            c.scale(-1, 1)
        fx = (meta['face'][0] - 0.5) * w * (-1 if self.flip else 1)
        fy = top + meta['face'][1] * h
        r = meta['head_r'] * w
        expr, _, _ = _timeline(self.exprs, t, 'neutral')
        talking = any(a <= t <= b for (a, b) in self.talk)
        blink = ((t + self.seed * 2.7) % 3.1) < 0.09
        edx = meta['eye_dx'] * w if 'eye_dx' in meta else None      # e.g. eyes inside glasses
        eyy = top + meta['eye_y'] * h if 'eye_y' in meta else None
        draw_face(c, fx, fy, r, expr, t, blink=blink, talking=talking, look=self.look * (-1 if self.flip else 1),
                  alpha=alpha * (1 - 0.5 * grey), eye_dx=edx, eye_y=eyy,
                  mouth=meta.get('mouth', True))
        # arms
        lw = max(1.6, h * 0.012)
        ap = skia.Paint(AntiAlias=True, Color4f=rgba(INK, alpha), Style=skia.Paint.kStroke_Style, StrokeWidth=lw,
                        StrokeCap=skia.Paint.kRound_Cap)
        pose_all, prev_all, since = _timeline(self.arms, t, 'rest')
        for side, override in ((-1, self.arm_l), (1, self.arm_r)):
            pose, prev, since2 = (_timeline(override, t, 'rest') if override is not None else (pose_all, prev_all, since))
            sh = meta['shoulders'][0 if side < 0 else 1]
            sx = (sh[0] - 0.5) * w
            sy = top + sh[1] * h
            kk = smooth(since2 / 0.18)
            (cx_, cy_), (hx_, hy_) = lerp_pose(prev, pose, kk)
            if pose == 'wave' and side > 0:
                hx_ += math.sin(t * 11) * 0.05
            sd = side * (-1 if self.flip else 1) if False else side
            p = skia.Path()
            p.moveTo(sx, sy)
            p.quadTo(sx + sd * cx_ * h, sy + cy_ * h, sx + sd * hx_ * h, sy + hy_ * h)
            c.drawPath(p, ap)
            hand = (sx + sd * hx_ * h, sy + hy_ * h)
            if self.hands:
                c.drawCircle(hand[0], hand[1], lw * 2.3, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', alpha)))
                c.drawCircle(hand[0], hand[1], lw * 2.3, ap)
            for (pt0, pt1, which, kind) in self.props:
                if pt0 <= t <= pt1 and ((which == 'r' and side > 0) or (which == 'l' and side < 0)):
                    _draw_prop(c, kind, hand, side, h, lw, alpha, t)
        c.restore()


def _draw_prop(c, kind, hand, side, h, lw, alpha, t):
    x, y = hand
    if kind == 'pointer':
        p = skia.Paint(AntiAlias=True, Color4f=rgba('#6b3f1f', alpha), Style=skia.Paint.kStroke_Style,
                       StrokeWidth=lw * 1.2, StrokeCap=skia.Paint.kRound_Cap)
        path = skia.Path(); path.moveTo(x, y); path.lineTo(x + side * h * 0.25, y - h * 0.22)
        c.drawPath(path, p)
    elif kind == 'sword':
        p = skia.Paint(AntiAlias=True, Color4f=rgba('#e9eef2', alpha), Style=skia.Paint.kStroke_Style,
                       StrokeWidth=lw * 2.2, StrokeCap=skia.Paint.kRound_Cap)
        path = skia.Path(); path.moveTo(x, y); path.lineTo(x + side * h * 0.08, y - h * 0.28)
        c.drawPath(path, p)
        p2 = skia.Paint(AntiAlias=True, Color4f=rgba(INK, alpha), Style=skia.Paint.kStroke_Style, StrokeWidth=lw * 0.8)
        c.drawPath(path, p2)
    elif kind == 'whiteflag':
        st = skia.Paint(AntiAlias=True, Color4f=rgba('#6b3f1f', alpha), Style=skia.Paint.kStroke_Style,
                        StrokeWidth=lw * 1.1, StrokeCap=skia.Paint.kRound_Cap)
        h = h * 1.5
        top = (x + side * h * 0.02, y - h * 0.42)
        pole = skia.Path(); pole.moveTo(x, y + h * 0.03); pole.lineTo(*top)
        c.drawPath(pole, st)
        wv = math.sin(t * 7) * h * 0.015
        fl = skia.Path()
        fx, fy = top
        fl.moveTo(fx, fy)
        fl.cubicTo(fx + side * h * 0.08, fy - h * 0.03 + wv, fx + side * h * 0.14, fy + h * 0.03 - wv, fx + side * h * 0.22, fy + wv)
        fl.lineTo(fx + side * h * 0.22, fy + h * 0.13 + wv)
        fl.cubicTo(fx + side * h * 0.14, fy + h * 0.16 - wv, fx + side * h * 0.08, fy + h * 0.10 + wv, fx, fy + h * 0.13)
        fl.close()
        c.drawPath(fl, skia.Paint(AntiAlias=True, Color4f=rgba('#f7f7f2', alpha)))
        c.drawPath(fl, skia.Paint(AntiAlias=True, Color4f=rgba(INK, alpha), Style=skia.Paint.kStroke_Style, StrokeWidth=lw * 0.8))
    elif kind == 'shovel':
        # realistic shovel held diagonally: wooden shaft with D-grip on top, steel blade with dirt at the bottom
        top = (x - side * h * 0.022, y - h * 0.22)
        bot = (x + side * h * 0.034, y + h * 0.34)
        dx, dy = bot[0] - top[0], bot[1] - top[1]
        L = math.hypot(dx, dy); ux, uy = dx / L, dy / L; nx, ny = -uy, ux
        wood = skia.Paint(AntiAlias=True, Color4f=rgba('#8a5a2b', alpha), Style=skia.Paint.kStroke_Style,
                          StrokeWidth=h * 0.028, StrokeCap=skia.Paint.kRound_Cap)
        shaft = skia.Path(); shaft.moveTo(*top); shaft.lineTo(bot[0] - ux * h * 0.02, bot[1] - uy * h * 0.02)
        outline = skia.Paint(wood); outline.setColor4f(rgba(INK, alpha)); outline.setStrokeWidth(h * 0.028 + lw * 1.6)
        c.drawPath(shaft, outline); c.drawPath(shaft, wood)
        hl = skia.Paint(wood); hl.setColor4f(rgba('#c48a4a', alpha)); hl.setStrokeWidth(h * 0.008)
        hp = skia.Path(); hp.moveTo(top[0] + nx * h * 0.006, top[1] + ny * h * 0.006)
        hp.lineTo(bot[0] + nx * h * 0.006 - ux * h * 0.05, bot[1] + ny * h * 0.006 - uy * h * 0.05); c.drawPath(hp, hl)
        # D-grip
        gx, gy = top[0] - ux * h * 0.035, top[1] - uy * h * 0.035
        grip = skia.Path(); grip.addOval(skia.Rect(gx - h * 0.04, gy - h * 0.03, gx + h * 0.04, gy + h * 0.03))
        c.save(); c.translate(gx, gy); c.rotate(math.degrees(math.atan2(uy, ux)) + 90); c.translate(-gx, -gy)
        gp = skia.Paint(AntiAlias=True, Color4f=rgba('#8a5a2b', alpha), Style=skia.Paint.kStroke_Style, StrokeWidth=h * 0.016)
        go = skia.Paint(gp); go.setColor4f(rgba(INK, alpha)); go.setStrokeWidth(h * 0.016 + lw * 1.4)
        c.drawPath(grip, go); c.drawPath(grip, gp); c.restore()
        # steel blade (spade) at the bottom
        bx, by = bot
        bw, bl = h * 0.075, h * 0.13
        blade = skia.Path()
        pts = [(-bw, 0.0), (bw, 0.0), (bw * 0.95, bl * 0.65), (0.0, bl), (-bw * 0.95, bl * 0.65)]
        def T(px, py):
            return bx + nx * px + ux * py, by + ny * px + uy * py
        blade.moveTo(*T(*pts[0]))
        blade.lineTo(*T(*pts[1]))
        blade.quadTo(*T(bw * 1.02, bl * 0.4), *T(*pts[2]))
        blade.quadTo(*T(bw * 0.5, bl * 0.95), *T(*pts[3]))
        blade.quadTo(*T(-bw * 0.5, bl * 0.95), *T(*pts[4]))
        blade.quadTo(*T(-bw * 1.02, bl * 0.4), *T(*pts[0]))
        blade.close()
        steel = skia.Paint(AntiAlias=True)
        p0, p1 = T(-bw, 0), T(bw, bl)
        steel.setShader(skia.GradientShader.MakeLinear([skia.Point(*p0), skia.Point(*p1)],
                        [rgba('#e6ebef', alpha).toColor(), rgba('#9aa4ad', alpha).toColor(), rgba('#5f6870', alpha).toColor()],
                        [0.0, 0.55, 1.0]))
        c.drawPath(blade, steel)
        c.save(); c.clipPath(blade, doAntiAlias=True)
        dirt = skia.Paint(AntiAlias=True, Color4f=rgba('#6b4a2a', 0.85 * alpha))
        for k in range(14):
            ox = (math.sin(k * 2.3) * 0.85) * bw
            oy = bl * (0.70 + 0.12 * math.cos(k * 1.7))
            c.drawCircle(*T(ox, oy), h * (0.005 + 0.003 * (k % 3)), dirt)
        c.drawRect(skia.Rect(-1e4, -1e4, 1e4, 1e4), skia.Paint(Color4f=rgba('#000000', 0.0)))
        c.restore()
        c.drawPath(blade, skia.Paint(AntiAlias=True, Color4f=rgba(INK, alpha), Style=skia.Paint.kStroke_Style,
                                     StrokeWidth=lw * 1.1, StrokeJoin=skia.Paint.kRound_Join))
        # collar where the shaft meets the blade
        cp_ = skia.Paint(AntiAlias=True, Color4f=rgba('#7d858c', alpha), Style=skia.Paint.kStroke_Style,
                         StrokeWidth=h * 0.034, StrokeCap=skia.Paint.kRound_Cap)
        col_ = skia.Path(); col_.moveTo(*T(0, -h * 0.03)); col_.lineTo(*T(0, h * 0.005)); c.drawPath(col_, cp_)
    elif kind == 'glove':
        c.drawCircle(x, y, lw * 4, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', alpha)))
        c.drawCircle(x, y, lw * 4, skia.Paint(AntiAlias=True, Color4f=rgba(INK, alpha), Style=skia.Paint.kStroke_Style, StrokeWidth=lw))

# ---------------------------------------------------------------- placeholder artwork

COSTUMES = {
    # name: body colour, trim, hat, hair, extra
    'napoleon':  dict(body='#243a6b', trim='#f2ecdc', hat='bicorne', hair='#3a2a1e', sash='#c0262c', buttons='#e2b84a'),
    'diplomat':  dict(body='#2a2a2e', trim='#f4f1ea', hat=None, hair='#e9e6e0', cravat=True, buttons='#9a9a9a'),
    'redcoat':   dict(body='#b5262b', trim='#f2ecdc', hat='shako', hair='#3a2a1e', buttons='#e2b84a', belts=True),
    'viking':    dict(body='#556b3a', trim='#7a5a3a', hat='horns', hair='#a0522d', beard='#a0522d', belt='#5a3a1e'),
    'king':      dict(body='#6b2b8a', trim='#f2ecdc', hat='crown', hair='#5a3a1e', cape='#b5262b'),
    'gentleman': dict(body='#2b2b30', trim='#ffffff', hat='tophat', hair='#2a2420', moustache=True),
    'soldier':   dict(body='#3d5a8c', trim='#ffffff', hat='shako', hair='#3a2a1e', belts=True, buttons='#e2b84a'),
    'peasant':   dict(body='#8a7a5a', trim='#d9cbb0', hat=None, hair='#3a2a1e', rope=True),
    'cowboy':    dict(body='#8a5a32', trim='#e8d6b5', hat='cowboy', hair='#5a3a1e'),
    'sailor':    dict(body='#ffffff', trim='#1f3d7a', hat='sailor', hair='#3a2a1e', stripes=True),
}


def placeholder(name, path, W_=600, H_=1000):
    """Draw a faceless, armless peg doll PNG in the reference look (thick ink outline, cel shade)."""
    cos = COSTUMES[name]
    surf = skia.Surface(W_, H_)
    c = surf.getCanvas()
    c.clear(skia.Color4f(0, 0, 0, 0))
    ink = skia.Paint(AntiAlias=True, Color4f=rgba('#231c18'), Style=skia.Paint.kStroke_Style, StrokeWidth=11,
                     StrokeJoin=skia.Paint.kRound_Join, StrokeCap=skia.Paint.kRound_Cap)
    cx = W_ / 2
    hr = 168
    hy = 345
    # silhouette: head dome merging into bell body
    body = skia.Path()
    body.moveTo(cx - hr * 0.80, hy + hr * 0.62)
    body.cubicTo(cx - hr * 0.86, hy + hr * 1.25, cx - 252, 790, cx - 258, 935)
    body.quadTo(cx - 258, 985, cx - 200, 985)
    body.lineTo(cx + 200, 985)
    body.quadTo(cx + 258, 985, cx + 258, 935)
    body.cubicTo(cx + 252, 790, cx + hr * 0.86, hy + hr * 1.25, cx + hr * 0.80, hy + hr * 0.62)
    body.close()
    head = skia.Path().addCircle(cx, hy, hr)
    sil = skia.Op(body, head, skia.PathOp.kUnion_PathOp)
    skin = '#f7dcc6'
    c.save()
    c.clipPath(sil, doAntiAlias=True)
    c.drawPaint(skia.Paint(Color4f=rgba(skin)))
    # costume: everything below the chin
    coat = skia.Path().addRect(skia.Rect(0, hy + hr * 0.86, W_, H_))
    c.drawPath(coat, skia.Paint(AntiAlias=True, Color4f=rgba(cos['body'])))
    if cos.get('cape'):
        c.drawRect(skia.Rect(0, hy + hr * 0.8, cx - 120, H_), skia.Paint(Color4f=rgba(cos['cape'])))
        c.drawRect(skia.Rect(cx + 120, hy + hr * 0.8, W_, H_), skia.Paint(Color4f=rgba(cos['cape'])))
    # shirt front / lapels
    front = skia.Path()
    front.moveTo(cx - 70, hy + hr * 0.86); front.lineTo(cx, hy + hr * 0.86 + 170); front.lineTo(cx + 70, hy + hr * 0.86)
    front.close()
    c.drawPath(front, skia.Paint(AntiAlias=True, Color4f=rgba(cos['trim'])))
    if cos.get('cravat'):
        c.drawCircle(cx, hy + hr * 0.95, 34, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff')))
    if cos.get('sash'):
        sp = skia.Paint(AntiAlias=True, Color4f=rgba(cos['sash']), Style=skia.Paint.kStroke_Style, StrokeWidth=34)
        pth = skia.Path(); pth.moveTo(cx - 200, hy + hr * 0.85); pth.lineTo(cx + 210, 860); c.drawPath(pth, sp)
    if cos.get('belts'):
        bp = skia.Paint(AntiAlias=True, Color4f=rgba('#f4f1ea'), Style=skia.Paint.kStroke_Style, StrokeWidth=26)
        for s in (-1, 1):
            pth = skia.Path(); pth.moveTo(cx - s * 190, hy + hr * 0.85); pth.lineTo(cx + s * 220, 900); c.drawPath(pth, bp)
    if cos.get('belt') or cos.get('rope'):
        c.drawRect(skia.Rect(0, 760, W_, 800), skia.Paint(Color4f=rgba(cos.get('belt', '#c9a46a'))))
        c.drawRect(skia.Rect(cx - 40, 750, cx + 40, 810), skia.Paint(Color4f=rgba('#c9a227')))
    if cos.get('stripes'):
        for yy in range(560, 1000, 70):
            c.drawRect(skia.Rect(0, yy, W_, yy + 28), skia.Paint(Color4f=rgba('#1f3d7a')))
    if cos.get('buttons'):
        for yy in range(600, 960, 70):
            c.drawCircle(cx + 95, yy, 11, skia.Paint(AntiAlias=True, Color4f=rgba(cos['buttons'])))
    # hair (back cap) -- drawn inside the head top
    if cos.get('hair'):
        hp = skia.Path()
        hp.addCircle(cx, hy - 30, hr * 1.0)
        cut = skia.Path().addRect(skia.Rect(cx - hr * 0.78, hy - hr * 0.55, cx + hr * 0.78, hy + hr * 1.2))
        hp = skia.Op(hp, cut, skia.PathOp.kDifference_PathOp)
        hp = skia.Op(hp, head, skia.PathOp.kIntersect_PathOp)
        c.drawPath(hp, skia.Paint(AntiAlias=True, Color4f=rgba(cos['hair'])))
    if cos.get('beard'):
        bd = skia.Path()
        bd.moveTo(cx - hr * 0.8, hy + hr * 0.15)
        bd.cubicTo(cx - hr * 0.8, hy + hr * 1.5, cx + hr * 0.8, hy + hr * 1.5, cx + hr * 0.8, hy + hr * 0.15)
        bd.lineTo(cx + hr * 0.55, hy + hr * 0.15)
        bd.cubicTo(cx + hr * 0.5, hy + hr * 0.75, cx - hr * 0.5, hy + hr * 0.75, cx - hr * 0.55, hy + hr * 0.15)
        bd.close()
        c.drawPath(bd, skia.Paint(AntiAlias=True, Color4f=rgba(cos['beard'])))
    if cos.get('moustache'):
        pass
    # cel shade: darker right third + subtle left highlight
    sh = skia.Paint(AntiAlias=True, Color4f=rgba('#2a1a40', 0.20))
    shp = skia.Path()
    shp.addOval(skia.Rect(cx + 70, 120, cx + 700, 1300))
    c.drawPath(shp, sh)
    hl = skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.10))
    hl.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 30))
    c.drawOval(skia.Rect(cx - 230, 520, cx - 120, 940), hl)
    c.restore()
    c.drawPath(sil, ink)
    # neckline ink
    nl = skia.Path(); nl.moveTo(cx - hr * 0.86, hy + hr * 0.80); nl.quadTo(cx, hy + hr * 1.02, cx + hr * 0.86, hy + hr * 0.80)
    c.drawPath(nl, skia.Paint(AntiAlias=True, Color4f=rgba('#231c18'), Style=skia.Paint.kStroke_Style, StrokeWidth=7))
    _hat(c, cos.get('hat'), cx, hy, hr, ink)
    arr = surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
    from PIL import Image
    Image.fromarray(arr).save(path)
    json.dump({'face': [0.5, (hy + 15) / H_], 'head_r': hr * 0.92 / W_, 'shoulders': [[0.22, 0.60], [0.78, 0.60]],
               'base': 0.985}, open(os.path.splitext(path)[0] + '.json', 'w'))
    return path


def _hat(c, kind, cx, hy, hr, ink):
    if not kind:
        return
    P = lambda col: skia.Paint(AntiAlias=True, Color4f=rgba(col))
    if kind == 'bicorne':
        p = skia.Path()
        p.moveTo(cx - hr * 1.35, hy - hr * 0.45)
        p.cubicTo(cx - hr * 0.9, hy - hr * 1.75, cx + hr * 0.9, hy - hr * 1.75, cx + hr * 1.35, hy - hr * 0.45)
        p.quadTo(cx, hy - hr * 0.75, cx - hr * 1.35, hy - hr * 0.45)
        p.close()
        c.drawPath(p, P('#1b1b22')); c.drawPath(p, ink)
        cock = skia.Path(); cock.addCircle(cx + hr * 0.45, hy - hr * 0.95, hr * 0.17)
        c.drawPath(cock, P('#2a4cb0'))
        c.drawCircle(cx + hr * 0.45, hy - hr * 0.95, hr * 0.09, P('#ffffff'))
        c.drawCircle(cx + hr * 0.45, hy - hr * 0.95, hr * 0.04, P('#c0262c'))
        gold = skia.Paint(AntiAlias=True, Color4f=rgba('#d9b048'), Style=skia.Paint.kStroke_Style, StrokeWidth=8)
        g = skia.Path(); g.moveTo(cx - hr * 1.28, hy - hr * 0.5); g.quadTo(cx, hy - hr * 0.80, cx + hr * 1.28, hy - hr * 0.5)
        c.drawPath(g, gold)
    elif kind == 'tophat':
        r = skia.Rect(cx - hr * 0.62, hy - hr * 2.0, cx + hr * 0.62, hy - hr * 0.72)
        c.drawRect(r, P('#1b1b22')); c.drawRect(r, ink)
        b = skia.RRect.MakeRectXY(skia.Rect(cx - hr * 1.0, hy - hr * 0.86, cx + hr * 1.0, hy - hr * 0.62), 14, 14)
        c.drawRRect(b, P('#1b1b22')); c.drawRRect(b, ink)
    elif kind == 'shako':
        r = skia.Rect(cx - hr * 0.72, hy - hr * 1.75, cx + hr * 0.72, hy - hr * 0.6)
        c.drawRect(r, P('#151515')); c.drawRect(r, ink)
        c.drawCircle(cx, hy - hr * 1.2, hr * 0.15, P('#e2b84a'))
        c.drawOval(skia.Rect(cx - hr * 0.15, hy - hr * 2.15, cx + hr * 0.15, hy - hr * 1.7), P('#c0262c'))
    elif kind == 'horns':
        dome = skia.Path(); dome.addArc(skia.Rect(cx - hr * 1.02, hy - hr * 1.02, cx + hr * 1.02, hy + hr * 1.02), 180, 180)
        dome.close()
        c.drawPath(dome, P('#7d8288')); c.drawPath(dome, ink)
        band = skia.Rect(cx - hr * 1.02, hy - hr * 0.12, cx + hr * 1.02, hy + hr * 0.08)
        c.drawRect(band, P('#8a6a3a')); c.drawRect(band, ink)
        for s in (-1, 1):
            hn = skia.Path(); hn.moveTo(cx + s * hr * 0.8, hy - hr * 0.55)
            hn.cubicTo(cx + s * hr * 1.5, hy - hr * 0.8, cx + s * hr * 1.45, hy - hr * 1.5, cx + s * hr * 1.25, hy - hr * 1.7)
            hn.cubicTo(cx + s * hr * 1.2, hy - hr * 1.2, cx + s * hr * 1.0, hy - hr * 0.95, cx + s * hr * 0.7, hy - hr * 0.85)
            hn.close()
            c.drawPath(hn, P('#efe6d2')); c.drawPath(hn, ink)
    elif kind == 'crown':
        p = skia.Path()
        p.moveTo(cx - hr * 0.7, hy - hr * 0.75)
        for i, xx in enumerate([-0.7, -0.45, -0.25, 0, 0.25, 0.45, 0.7]):
            p.lineTo(cx + xx * hr, hy - hr * (1.35 if i % 2 == 0 else 1.0))
        p.lineTo(cx + hr * 0.7, hy - hr * 0.75)
        p.close()
        c.drawPath(p, P('#e2b84a')); c.drawPath(p, ink)
    elif kind == 'cowboy':
        b = skia.Path(); b.addOval(skia.Rect(cx - hr * 1.4, hy - hr * 0.95, cx + hr * 1.4, hy - hr * 0.55))
        c.drawPath(b, P('#7a4a22')); c.drawPath(b, ink)
        cr = skia.RRect.MakeRectXY(skia.Rect(cx - hr * 0.6, hy - hr * 1.55, cx + hr * 0.6, hy - hr * 0.75), 40, 40)
        c.drawRRect(cr, P('#7a4a22')); c.drawRRect(cr, ink)
    elif kind == 'sailor':
        b = skia.Path(); b.addOval(skia.Rect(cx - hr * 0.8, hy - hr * 1.25, cx + hr * 0.8, hy - hr * 0.7))
        c.drawPath(b, P('#ffffff')); c.drawPath(b, ink)

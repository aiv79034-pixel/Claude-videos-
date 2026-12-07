"""Stage: one continuous virtual camera over the map + everything pinned to it.
Timeline objects implement draw(ctx) and are active in [t0, t1]."""
import math, os, functools
import numpy as np
import cv2
import skia
from . import geo

W, H, FPS = 1080, 1920, 30
FONTS = os.path.join(os.path.dirname(geo.ROOT), 'assets', 'fonts')
CAP_Y = 0.705 * H                 # caption band centre (refs: 70-72 %)


# ---------------------------------------------------------------- easing (measured on the refs)
def smooth(t):
    t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)


def ease(t):
    """refs: progress 0.23/0.60/0.87 at 25/50/75 % -> 78 % smoothstep + 22 % ease-out-cubic"""
    t = min(1.0, max(0.0, t))
    return 0.78 * t * t * (3 - 2 * t) + 0.22 * (1 - (1 - t) ** 3)


def out_back(t, s=1.9):
    t = min(1.0, max(0.0, t)) - 1
    return 1 + (s + 1) * t ** 3 + s * t ** 2


def pop(t, dur=0.22):
    """scale for a pop-in that starts at t=0 (0 -> 1.12 -> 1)"""
    if t <= 0:
        return 0.0
    return out_back(t / dur)


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------- camera
class Cam:
    """keys: list of dicts {t, at:(lon,lat) or (x,y world), span: degrees of longitude across the frame,
    rot: deg, dur: move duration (ending at t), kind: 'ease'|'fly'|'whip'}"""

    def __init__(self, keys, drift=0.035):
        self.keys = []
        for k in keys:
            k = dict(k)
            x, y = geo.W(*k['at']) if k.get('lonlat', True) else k['at']
            k['x'], k['y'] = x, y
            k['s'] = k['span'] / 360.0
            k.setdefault('rot', 0.0); k.setdefault('dur', 0.9); k.setdefault('kind', 'ease')
            if self.keys and k['t'] - k['dur'] < self.keys[-1]['t']:
                # moves must not overlap (an overlap = a visible jump): start this move when the previous one ends
                prev = self.keys[-1]['t']
                if k['t'] <= prev + 0.05:
                    raise ValueError(f"camera key at t={k['t']:.2f} is not after the previous key ({prev:.2f})")
                print(f"cam: move ending {k['t']:.2f} shortened to start at {prev:.2f}", flush=True)
                k['dur'] = k['t'] - prev
            self.keys.append(k)
        self.drift = drift

    def _held(self, k, t):
        """scale of key k while holding: slow push-in that restarts at every key (refs: 1-8 %/s zoom drift)"""
        return k['s'] * math.exp(-self.drift * max(0.0, t - k['t']))

    def raw(self, t):
        ks = self.keys
        if t <= ks[0]['t']:
            k = ks[0]; return k['x'], k['y'], k['s'], k['rot'], 0.0
        for a, b in zip(ks, ks[1:]):
            if t < b['t'] - b['dur']:
                return a['x'], a['y'], self._held(a, t), a['rot'], 0.0
            if t <= b['t']:
                u = (t - (b['t'] - b['dur'])) / b['dur']
                e = ease(u) if b['kind'] != 'whip' else smooth(u) ** 1.15
                dx = b['x'] - a['x']; dx = (dx + 0.5) % 1 - 0.5
                sa = self._held(a, b['t'] - b['dur'])
                ls = lerp(math.log(sa), math.log(b['s']), e)
                if b['kind'] == 'fly':   # zoom out on the way (classic map 'flight')
                    dist = math.hypot(dx, b['y'] - a['y'])
                    need = max(dist * 1.25, sa, b['s'])
                    ls = max(ls, lerp(ls, math.log(need), math.sin(math.pi * e) ** 0.8))
                return (a['x'] + dx * e) % 1, lerp(a['y'], b['y'], e), math.exp(ls), lerp(a['rot'], b['rot'], e), u
        k = ks[-1]; return k['x'], k['y'], self._held(k, t), k['rot'], 0.0

    def at(self, t):
        x, y, s, r, _ = self.raw(t)
        # never static: push-in lives in raw(); plus a gentle wander
        x += s * 0.006 * math.sin(t * 0.37 + 1.0); y += s * 0.006 * math.sin(t * 0.29)
        r += 0.6 * math.sin(t * 0.23)
        return x, y, s, r

    def matrix(self, t, cam=None):
        """world (x,y) -> screen px. returns 2x3 numpy"""
        x, y, s, r = cam or self.at(t)
        k = W / s
        c, sn = math.cos(math.radians(r)), math.sin(math.radians(r))
        A = np.array([[k * c, -k * sn], [k * sn, k * c]])
        off = np.array([W / 2, H * 0.46]) - A @ np.array([x, y])
        return np.hstack([A, off[:, None]])


# ---------------------------------------------------------------- base map compositing
class MapLayers:
    def __init__(self, layers):
        """layers: list of dicts from basemap.layer() (world first, then finer regional ones)"""
        self.layers = []
        for L in layers:
            img = L['img']
            if not self.layers:   # world layer: pad above/below with a mirrored edge so polar views never show the wrap
                p = img.shape[0] // 6
                img = cv2.copyMakeBorder(np.asarray(img), p, p, 0, 0, cv2.BORDER_REFLECT)
                L = dict(L); L['y0'] = L['y0'] - p / L['N']
            mips = [img]
            while mips[-1].shape[1] > 2048:
                m = mips[-1]; mips.append(cv2.resize(m, (m.shape[1] // 2, m.shape[0] // 2), interpolation=cv2.INTER_AREA))
            L = dict(L); L['mips'] = mips
            self.layers.append(L)

    def render(self, M):
        out = None
        k = math.hypot(M[0, 0], M[1, 0])     # screen px per world unit
        for i, L in enumerate(self.layers):
            ratio = k / L['N']                # screen px per layer px
            lvl = 0
            while lvl + 1 < len(L['mips']) and ratio * (2 ** (lvl + 1)) <= 1.0:
                lvl += 1
            img = L['mips'][lvl]; f = 2 ** lvl
            # layer pixel (u,v) -> world: x = x0 + u*f/N
            S = np.array([[f / L['N'], 0, L['x0']], [0, f / L['N'], L['y0']], [0, 0, 1]])
            Mm = M @ S
            wrap = cv2.BORDER_WRAP if i == 0 else cv2.BORDER_CONSTANT
            im = cv2.warpAffine(img, Mm, (W, H), flags=cv2.INTER_LINEAR, borderMode=wrap)
            if out is None:
                if i == 0:   # world layer: avoid the wrapped polar edge
                    out = im.astype(np.float32)
                continue
            # regional layer: feathered mask, fades in only when it is sharper than what's under it
            a = float(np.clip((ratio * f - 0.18) / 0.25, 0, 1)) if ratio * f < 0.43 else 1.0
            if a <= 0:
                continue
            mask = np.zeros((img.shape[0], img.shape[1]), np.float32)
            e = max(4, img.shape[0] // 40)
            mask[e:-e, e:-e] = 1
            mask = cv2.GaussianBlur(mask, (0, 0), e / 2)
            mw = cv2.warpAffine(mask, Mm, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)[..., None] * a
            out = out * (1 - mw) + im.astype(np.float32) * mw
        return out


# ---------------------------------------------------------------- skia helpers
@functools.lru_cache(None)
def font(name, size):
    path = name if os.path.isabs(name) else (
        os.path.join(FONTS, name) if os.path.exists(os.path.join(FONTS, name)) else name)
    tf = skia.Typeface.MakeFromFile(path)
    return skia.Font(tf, size)


# pencil / handwritten look everywhere (user's choice): Kalam Bold for bold text, Patrick Hand for the rest
PENCIL = 'PatrickHand.ttf'
PENCIL_B = 'Kalam-Bold.ttf'
INTER = PENCIL
INTER_B = PENCIL_B
INTER_BL = PENCIL_B
INTER_I = PENCIL
# captions stay the reference look: white medium sans (Inter SemiBold), soft shadow, no box
CAPTION = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'
CAPTION_I = '/usr/share/fonts/opentype/inter/Inter-SemiBoldItalic.otf'
SERIF = 'OldStandardTT.ttf'
SERIF_D = PENCIL_B
HAND = PENCIL_B


def col(h, a=1.0):
    h = h.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return skia.Color4f(r / 255, g / 255, b / 255, a)


def paint(color='#ffffff', a=1.0, stroke=None, blur=0, aa=True, **kw):
    p = skia.Paint(AntiAlias=aa, Color4f=col(color, a))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke)
        p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


def text_w(s, f):
    return f.measureText(s)


def draw_text(cv, s, x, y, f, color='#ffffff', a=1.0, align='c', shadow=0.55, stroke=0, stroke_col='#000000',
              glow=None, glow_r=18):
    w = text_w(s, f)
    x0 = x - w / 2 if align == 'c' else (x - w if align == 'r' else x)
    blob = skia.TextBlob.MakeFromString(s, f)
    if glow:
        cv.drawTextBlob(blob, x0, y, paint(glow, a * 0.9, blur=glow_r))
        cv.drawTextBlob(blob, x0, y, paint(glow, a * 0.6, blur=glow_r / 3))
    if shadow:
        cv.drawTextBlob(blob, x0 + 2, y + 4, paint('#000000', a * shadow, blur=6))
    if stroke:
        cv.drawTextBlob(blob, x0, y, paint(stroke_col, a, stroke=stroke))
    cv.drawTextBlob(blob, x0, y, paint(color, a))
    return w


def path_from_geom(geom, M):
    """shapely geom (world) -> skia.Path in screen px (handles wrap: picks the copy nearest the screen)"""
    p = skia.Path()
    A = M[:, :2]; b = M[:, 2]
    for poly in geo.polys(geom):
        best = None
        cx = poly.centroid.x
        for sh in (-1, 0, 1):
            sx = (A @ np.array([cx + sh, poly.centroid.y]) + b)[0]
            if best is None or abs(sx - W / 2) < abs(best[1] - W / 2):
                best = (sh, sx)
        sh = best[0]
        for ring in [poly.exterior] + list(poly.interiors):
            pts = np.asarray(ring.coords)
            pts = pts + np.array([sh, 0])
            sp = pts @ A.T + b
            p.moveTo(*sp[0])
            for q in sp[1:]:
                p.lineTo(*q)
            p.close()
    p.setFillType(skia.PathFillType.kEvenOdd)
    return p


class Ctx:
    """everything an object needs to draw one frame"""

    def __init__(self, t, cv, M, cam, video):
        self.t, self.cv, self.M, self.cam, self.v = t, cv, M, cam, video
        self.k = math.hypot(M[0, 0], M[1, 0])

    def pt(self, lon, lat):
        x, y = geo.W(lon, lat)
        return self.wpt(x, y)

    def wpt(self, x, y):
        # nearest wrapped copy
        A = self.M[:, :2]; b = self.M[:, 2]
        best = None
        for sh in (-1, 0, 1):
            s = A @ np.array([x + sh, y]) + b
            if best is None or abs(s[0] - W / 2) < abs(best[0] - W / 2):
                best = s
        return float(best[0]), float(best[1])

    def deg_px(self):
        """screen px per degree of longitude"""
        return self.k / 360.0


# ---------------------------------------------------------------- the video
class Video:
    def __init__(self, cam, skins, objects, captions=None, dur=60.0, skin_at=None, grade=None, globe=None):
        """skins: {'sat': MapLayers, 'parch': MapLayers}; skin_at(t) -> dict(skin->weight)
        globe: dict(cam=GlobeCam, spans=[(t_in, t_out)], world=layer) 'meanwhile' globe hops; objects with
        .globe=True are drawn on the globe only, others on the map only."""
        self.cam, self.skins, self.objs, self.captions, self.dur = cam, skins, objects, captions, dur
        self.globe = globe
        self.skin_at = skin_at or (lambda t: {'sat': 1.0})
        self.grain = self._paper_grain()
        self.vign = self._vignette()

    @staticmethod
    def _paper_grain():
        rng = np.random.default_rng(3)
        g = rng.standard_normal((H // 2, W // 2)).astype(np.float32)
        g = cv2.GaussianBlur(g, (0, 0), 1.2) * 0.6 + cv2.GaussianBlur(rng.standard_normal((H // 2, W // 2)).astype(np.float32), (0, 0), 9) * 2.2
        g = cv2.resize(g, (W, H))
        return g / g.std()

    @staticmethod
    def _vignette():
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.hypot((xx - W / 2) / (W * 0.62), (yy - H * 0.47) / (H * 0.6))
        return (1 - 0.32 * np.clip(d - 0.55, 0, 1) ** 1.4)[..., None]

    def base(self, t, M):
        ws = self.skin_at(t)
        acc = None
        for name, w in ws.items():
            if w <= 0.001:
                continue
            im = self.skins[name].render(M)
            if name == 'parch':
                im = im * (1 + 0.035 * self.grain[..., None])
            acc = im * w if acc is None else acc + im * w
        return acc

    def globe_w(self, t):
        """weight of the globe (0..1) and transition progress for the zoom blur"""
        if not self.globe:
            return 0.0, 0.0
        for a, b in self.globe['spans']:
            if a - 0.01 <= t <= b + 0.01:
                u = smooth((t - a) / 0.28) * (1 - smooth((t - (b - 0.28)) / 0.28))
                blur = max(0.0, 1 - abs(t - a) / 0.3) + max(0.0, 1 - abs(t - b) / 0.3)
                return u, min(1.0, blur)
        return 0.0, 0.0

    def frame(self, t, motion_blur=True):
        gw, gb = self.globe_w(t)
        if gw >= 0.999:
            img = self.globe_frame(t)
        elif gw > 0.001:
            img = self.map_frame(t, motion_blur) * (1 - gw) + self.globe_frame(t) * gw
        else:
            img = self.map_frame(t, motion_blur)
        if gb > 0.02:
            img = zoom_blur(img, 0.22 * gb)
        img = img * self.vign
        top = self.screen(t)
        a = top[..., 3:4] / 255.0
        img = img * (1 - a) + top[..., :3] * a
        return np.clip(img, 0, 255).astype(np.uint8)

    def globe_frame(self, t):
        from . import globe as G
        lon0, lat0, R = self.globe['cam'].at(t)
        img = G.render(self.globe['world'], lon0, lat0, R)
        surf = self._surface(); cv = surf.getCanvas(); cv.clear(skia.Color4f(0, 0, 0, 0))
        ctx = GlobeCtx(t, cv, (lon0, lat0, R), self)
        for o in sorted(self.objs, key=lambda o: o.z):
            if getattr(o, 'globe', False) and not o.screen and o.t0 - 0.001 <= t <= o.t1:
                o.draw(ctx)
        top = np.asarray(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)).astype(np.float32)
        a = top[..., 3:4] / 255.0
        return img * (1 - a) + top[..., :3] * a

    def map_frame(self, t, motion_blur=True):
        x, y, s, r = self.cam.at(t)
        # motion blur: if the camera moves fast, average sub-frames (only the map, cheap enough)
        x2, y2, s2, r2 = self.cam.at(t + 1 / FPS)
        speed = math.hypot((x2 - x) / s, (y2 - y) / s) * W + abs(math.log(s2 / s)) * W * 0.6 + abs(r2 - r) * 8
        n = 1 if (not motion_blur or speed < 14) else int(min(9, 2 + speed / 18))
        acc = None
        for i in range(n):
            tt = t + (i / n - 0.5) * (0.9 / FPS) if n > 1 else t
            M = self.cam.matrix(tt)
            img = self.base(tt, M)
            if img is None:
                img = np.zeros((H, W, 3), np.float32) + 20
            rgba = self.overlay(tt, M)
            a = rgba[..., 3:4] / 255.0
            img = img * (1 - a) + rgba[..., :3] * a
            acc = img if acc is None else acc + img
        return acc / n

    def _surface(self):
        return skia.Surface.MakeRaster(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kUnpremul_AlphaType))

    def overlay(self, t, M):
        surf = self._surface(); cv = surf.getCanvas(); cv.clear(skia.Color4f(0, 0, 0, 0))
        ctx = Ctx(t, cv, M, self.cam, self)
        for o in sorted(self.objs, key=lambda o: o.z):
            if o.screen or getattr(o, 'globe', False) or not (o.t0 - 0.001 <= t <= o.t1):
                continue
            o.draw(ctx)
        return np.asarray(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)).astype(np.float32)

    def screen(self, t):
        surf = self._surface(); cv = surf.getCanvas(); cv.clear(skia.Color4f(0, 0, 0, 0))
        ctx = Ctx(t, cv, self.cam.matrix(t), self.cam, self)
        for o in sorted(self.objs, key=lambda o: o.z):
            if o.screen and o.t0 - 0.001 <= t <= o.t1:
                o.draw(ctx)
        if self.captions:
            self.captions.draw(ctx)
        return np.asarray(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)).astype(np.float32)


class GlobeCtx:
    """drawing context on the globe: pt() projects lon/lat orthographically (back side -> off screen)"""

    def __init__(self, t, cv, view, video):
        self.t, self.cv, self.view, self.v = t, cv, view, video
        self.cam = None

    def pt(self, lon, lat):
        from . import globe as G
        x, y, c = G.project(lon, lat, *self.view)
        return (x, y) if c > 0.05 else (-9999.0, -9999.0)


def zoom_blur(img, k, cx=W / 2, cy=H * 0.47, n=7):
    """radial (zoom) blur: average of copies scaled about (cx, cy) up to 1+k"""
    acc = img.copy()
    for i in range(1, n):
        s = 1 + k * i / (n - 1)
        M = np.array([[s, 0, cx * (1 - s)], [0, s, cy * (1 - s)]], np.float32)
        acc += cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return acc / n

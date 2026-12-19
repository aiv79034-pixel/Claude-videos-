"""REF03 / REF02 visual vocabulary (16:9). Display-space float32 RGB; sprites are premultiplied RGBA.
Fonts (identified from the references): DM Serif Display (REF03 titles, kinetic lines, chapter card, banners - widened),
Poppins SemiBold (REF03 leader labels), League Gothic (REF02 dates), Fjalla One / Oswald (REF02 straps),
Anton (REF02 giant texture-filled words), Covered By Your Grace (REF02 brush handwriting)."""
import math, functools, numpy as np, cv2, cairo
import kit as K
from kit import W, H, U, clamp, prog, smooth, eo, ei, back, lerp, blit, text

SERIF = "DM Serif Display"
RED = (0.62, 0.06, 0.09)       # REF03 banner red (dark, ink)
RED_B = (0.86, 0.12, 0.14)     # bright accent
WHITE = (0.95, 0.94, 0.92)


def surf_arr(s, w, h):
    return np.ndarray((h, w, 4), np.uint8, s.get_data()).astype(np.float32)[..., [2, 1, 0, 3]] / 255


# ---------------------------------------------------------------- textures
@functools.lru_cache(8)
def streaks(w, h, angle=-25, seed=3):
    """Anisotropic bristle texture (brush hairs)."""
    r = np.random.default_rng(seed)
    big = int(max(w, h) * 1.5)
    n = r.random((big // 2, big // 2)).astype(np.float32)
    n = cv2.resize(n, (big, big), interpolation=cv2.INTER_LINEAR)
    n = cv2.blur(n, (61, 1))  # hairs along x
    M = cv2.getRotationMatrix2D((big / 2, big / 2), angle, 1)
    n = cv2.warpAffine(n, M, (big, big))
    y0, x0 = (big - h) // 2, (big - w) // 2
    n = n[y0:y0 + h, x0:x0 + w]
    return (n - n.min()) / (n.max() - n.min() + 1e-6)


@functools.lru_cache(16)
def brush_strokes(seed, cx, cy, rw, rh, n=7, angle=-25, width=0.22):
    """List of stroke polylines (frame pixel coords) filling an ellipse region (cx,cy,rw,rh in frame fractions)."""
    r = np.random.default_rng(seed); out = []
    a = math.radians(angle)
    for i in range(n):
        off = (i / (n - 1) - 0.5) * 2 if n > 1 else 0
        L = rw * W * (1.6 + r.uniform(-0.2, 0.2))
        px = cx * W + off * rh * H * math.sin(a) * -1.0 + r.uniform(-0.05, 0.05) * W
        py = cy * H + off * rh * H * math.cos(a) + r.uniform(-0.04, 0.04) * H
        pts = []
        for k in range(14):
            u = k / 13 - 0.5
            pts.append((px + math.cos(a) * u * L + r.normal(0, 4 * U), py + math.sin(a) * u * L + math.sin(u * 5 + i) * 10 * U))
        if i % 2: pts = pts[::-1]
        out.append((pts, width * rh * H * (0.8 + 0.4 * r.random())))
    return out


def brush_mask(k, seed=1, cx=0.5, cy=0.5, rw=0.3, rh=0.35, n=9, angle=-25, width=0.55, dur_each=0.35, rough=0.75):
    """REF03 ink-brush mask, strokes painted one after another as k goes 0->1. Returns float mask HxW."""
    if k <= 0: return np.zeros((H, W), np.float32)
    strokes = brush_strokes(seed, cx, cy, rw, rh, n, angle, width)
    s = cairo.ImageSurface(cairo.FORMAT_A8, W, H); c = cairo.Context(s)
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    N = len(strokes); span = 1 - dur_each
    for i, (pts, wd) in enumerate(strokes):
        u = clamp((k - span * i / max(1, N - 1)) / dur_each)
        if u <= 0: continue
        m = max(2, int(len(pts) * eo(u, 2)))
        c.set_line_width(wd); c.move_to(*pts[0])
        for p in pts[1:m]: c.line_to(*p)
        c.stroke()
    a = np.ndarray((H, s.get_stride()), np.uint8, s.get_data())[:, :W].astype(np.float32) / 255
    a = cv2.GaussianBlur(a, (0, 0), 14 * U)
    st = streaks(W, H, angle, seed)
    n_ = K.fbm(seed + 40, W // 4, H // 4, base=6, octaves=5); n_ = cv2.resize(n_, (W, H))
    v = a + (st - 0.5) * rough + (n_ - 0.5) * 0.45
    return np.clip((v - 0.45) / 0.08, 0, 1).astype(np.float32)


def paint(f, mask, color=RED, texture=True, seed=1):
    """Lay red ink through a mask with streaky density variation."""
    if texture:
        st = streaks(W, H, -25, seed + 9); dens = 0.75 + 0.35 * st
        col = np.float32(color)[None, None] * dens[..., None]
    else:
        col = np.float32(color)
    return f * (1 - mask[..., None]) + col * mask[..., None]


@functools.lru_cache(8)
def crack_layer(seed, w, h, n=26):
    """Dark branching cracks with light edge (REF03 cracked portrait)."""
    r = np.random.default_rng(seed)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); c = cairo.Context(s)
    def crack(x, y, ang, L, wd, depth):
        pts = [(x, y)]
        for _ in range(int(L / 8)):
            ang += r.normal(0, 0.35); x += math.cos(ang) * 8; y += math.sin(ang) * 8; pts.append((x, y))
            if depth < 3 and r.random() < 0.04: crack(x, y, ang + r.choice([-1, 1]) * r.uniform(0.5, 1.2), L * 0.5, wd * 0.6, depth + 1)
        c.set_line_width(wd); c.move_to(*pts[0])
        for p in pts[1:]: c.line_to(*p)
        c.stroke()
    c.set_source_rgba(0.05, 0.03, 0.03, 0.9); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for _ in range(n): crack(r.uniform(0, w), r.uniform(0, h), r.uniform(0, 6.28), r.uniform(0.15, 0.4) * w, r.uniform(1.2, 2.6) * U, 0)
    a = surf_arr(s, w, h)
    hl = np.roll(np.roll(a, 2, 0), 2, 1)
    lay = np.zeros_like(a)
    lay[..., 3] = np.clip(a[..., 3] + hl[..., 3] * 0.35, 0, 1)
    lay[..., :3] = hl[..., 3:4] * 0.35 * 0.8
    lay[..., :3] = lay[..., :3] * (1 - a[..., 3:4]) + a[..., :3]
    return lay.astype(np.float32)


def burn(a, b, k, seed=5, scale=1.0):
    """REF03 burn-hole transition: holes burn through A revealing B, with glowing rims and charred band."""
    if k <= 0: return a
    if k >= 1: return b
    n = K.fbm(seed, max(16, int(W / 6)), max(16, int(H / 6)), base=int(4 * scale), octaves=5)
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC)
    th = k * 1.15
    hole = np.clip((th - n) / 0.01, 0, 1)
    char = np.clip((th + 0.06 - n) / 0.06, 0, 1) * (1 - hole)
    rim = np.clip(1 - np.abs(th - n) / 0.012, 0, 1)
    out = a * (1 - char[..., None] * 0.9) + b * hole[..., None]
    out = out * (1 - hole[..., None]) + b * hole[..., None]
    glow = cv2.GaussianBlur(rim, (0, 0), 6 * U)
    out = out + (rim * 1.3 + glow * 1.6)[..., None] * np.float32([1.0, 0.45, 0.1])
    return np.clip(out, 0, 1.2)


def torn_frame(f, k=1.0, seed=7, cx=0.5, cy=0.5, rx=0.36, ry=0.34, splatter=True):
    """Black torn-paper surround with a ragged hole (REF03 31-33s) + red ink splatter."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx / W - cx) / rx) ** 2 + ((yy / H - cy) / ry) ** 2)
    n = K.fbm(seed, W // 4, H // 4, base=10, octaves=5); n = cv2.resize(n, (W, H))
    hole = np.clip((1.0 + (n - 0.5) * 0.35 - d) / 0.01, 0, 1) * k + (1 - k)
    paper = np.float32([0.03, 0.028, 0.028]) * (0.8 + 0.4 * n[..., None])
    rim = np.clip(1 - np.abs(1.0 + (n - 0.5) * 0.35 - d) / 0.015, 0, 1) * k
    out = f * hole[..., None] + paper * (1 - hole[..., None]) + rim[..., None] * 0.18
    if splatter:
        r = np.random.default_rng(seed); g = np.zeros((H, W), np.float32)
        for _ in range(70):
            ang = r.uniform(0, 6.28); rr = r.uniform(1.0, 1.35)
            x = int(W * (cx + rx * rr * math.cos(ang))); y = int(H * (cy + ry * rr * math.sin(ang)))
            cv2.circle(g, (x, y), int(r.uniform(2, 22) * U), 1.0, -1, cv2.LINE_AA)
        g = cv2.GaussianBlur(g, (0, 0), 1.2) * k
        out = out * (1 - g[..., None]) + np.float32(RED_B) * 0.8 * g[..., None]
    return out


def censor_bar(f, x, y, w, h, k, rot=-4, seed=2):
    """Red brush bar over the eyes (REF03 35-41s, REF02 27s)."""
    if k <= 0: return f
    bw, bh = int(w * W), int(h * H)
    n = K.fbm(seed, max(8, bw // 4), max(8, bh // 4), base=6, octaves=4); n = cv2.resize(n, (bw, bh))
    xs = np.linspace(0, 1, bw)[None, :]
    a = np.clip((np.minimum(xs, 1 - xs) * bw / (0.3 * bh)) + (n - 0.5) * 1.2, 0, 1) * (xs < eo(k) * 1.05)
    st = streaks(bw, bh, 0, seed)
    a = np.clip(a * (0.8 + 0.5 * st), 0, 1).astype(np.float32)
    spr = np.dstack([np.float32(RED_B)[None, None] * (0.85 + 0.2 * st[..., None]) * a[..., None], a]).astype(np.float32)
    return blit(f, spr, x * W, y * H, 1, rot, 1)


# ---------------------------------------------------------------- particles
class Embers:
    def __init__(self, n=160, seed=1, area=(0, 1, 0.4, 1.1), speed=(0.02, 0.09)):
        r = np.random.default_rng(seed)
        self.x = r.uniform(area[0], area[1], n); self.y = r.uniform(area[2], area[3], n)
        self.v = r.uniform(*speed, n); self.ph = r.uniform(0, 6.28, n); self.s = r.uniform(0.6, 2.4, n); self.b = r.uniform(0.4, 1.0, n)

    def render(self, t, intensity=1.0, color=(1.0, 0.45, 0.12)):
        g = np.zeros((H, W), np.float32)
        y = (self.y - self.v * t) % 1.15 - 0.05
        x = self.x + 0.02 * np.sin(t * 1.3 + self.ph)
        for xi, yi, si, bi, ph in zip(x, y, self.s, self.b, self.ph):
            fl = 0.6 + 0.4 * math.sin(t * 9 + ph)
            cv2.circle(g, (int(xi * W), int(yi * H)), max(1, int(si * U)), float(bi * fl), -1, cv2.LINE_AA)
        gl = cv2.GaussianBlur(g, (0, 0), 4 * U) * 2.5 + g
        return (gl * intensity)[..., None] * np.float32(color)


# ---------------------------------------------------------------- typography
def serif_line(f, words, t, x, y, px, times, color=WHITE, align="left", shadow=True, fade=0.22, alpha=1.0):
    """REF03 kinetic serif line: each word fades/rises in at its narration time (times list)."""
    sprs = [text(w, SERIF, px * U, color, vtrim=False) for w in words]
    space = px * U * 0.26; tw = sum(s.shape[1] for s in sprs) + space * (len(sprs) - 1)
    xx = x * W - (tw / 2 if align == "center" else 0)
    for s, t0 in zip(sprs, times):
        a = prog(t, t0 - 0.05, t0 + fade) * alpha
        if a > 0:
            dy = (1 - eo(prog(t, t0 - 0.05, t0 + 0.35))) * 10 * U
            if shadow: blit(f, K.shadow_of(s, 9 * U, 0.75), xx + s.shape[1] / 2, y * H + dy + 2 * U, 1, 0, a)
            blit(f, s, xx + s.shape[1] / 2, y * H + dy, 1, 0, a)
        xx += s.shape[1] + space
    return f


@functools.lru_cache(32)
def wide_serif(txt, px, stretch=1.32, tracking=0.06, color=WHITE):
    s = text(txt, SERIF, px, color, False, False, tracking)
    return cv2.resize(s, (int(s.shape[1] * stretch), s.shape[0]), interpolation=cv2.INTER_AREA)


@functools.lru_cache(32)
def ink_banner(txt, px, color=RED, seed=3, stretch=1.3, padx=0.7, pady=0.28):
    """REF03 'Reich Chancellery' banner: widened serif on a ragged dark-red brush stroke."""
    t = wide_serif(txt, px, stretch)
    w = int(t.shape[1] + 2 * padx * px); h = int(t.shape[0] + 2 * pady * px)
    st = streaks(w, h, 0, seed)
    n = K.fbm(seed, max(8, w // 4), max(8, h // 4), base=7, octaves=4); n = cv2.resize(n, (w, h))
    xs = np.linspace(0, 1, w)[None, :]; ys = np.linspace(0, 1, h)[:, None]
    e = np.minimum(np.minimum(xs * w, (1 - xs) * w) / (0.9 * px), np.minimum(ys * h, (1 - ys) * h) / (0.18 * px))
    a = np.clip(e + (st - 0.5) * 1.6 + (n - 0.5) * 0.9, 0, 1)
    a = np.clip(a * (0.85 + 0.3 * st), 0, 1).astype(np.float32)
    spr = np.dstack([np.float32(color)[None, None] * (0.75 + 0.45 * st[..., None]) * a[..., None], a]).astype(np.float32)
    oy, ox = (h - t.shape[0]) // 2, (w - t.shape[1]) // 2
    spr[oy:oy + t.shape[0], ox:ox + t.shape[1]] = K._ov4(spr[oy:oy + t.shape[0], ox:ox + t.shape[1]], t)
    return spr


def put_banner(f, txt, x, y, t, t0, px=54, rot=-1.5, dur=0.45, alpha=1.0):
    if t < t0: return f
    b = ink_banner(txt, px * U)
    k = prog(t, t0, t0 + dur, eo)
    blit(f, K.shadow_of(b, 10 * U, 0.6), x * W + 4 * U, y * H + 6 * U, 1, rot, alpha * k)
    return blit(f, b, x * W, y * H, 1, rot, alpha, (0.5, 0.5), K.wipe_mask(k, 0.12))


@functools.lru_cache(16)
def tag(txt, px):
    """small red tag with serif text (REF03 'office' / 'last resort')."""
    t = text(txt, SERIF, px, WHITE)
    w, h = int(t.shape[1] + px * 0.6), int(t.shape[0] + px * 0.18)
    spr = np.zeros((h, w, 4), np.float32); spr[..., :3] = np.float32(RED) * 1.1; spr[..., 3] = 1
    spr[..., :3] *= spr[..., 3:4]
    oy, ox = (h - t.shape[0]) // 2, (w - t.shape[1]) // 2
    spr[oy:oy + t.shape[0], ox:ox + t.shape[1]] = K._ov4(spr[oy:oy + t.shape[0], ox:ox + t.shape[1]], t)
    return spr


def put_tag(f, txt, x, y, t, t0, px=34, rot=-2):
    if t < t0: return f
    s = tag(txt, px * U); k = prog(t, t0, t0 + 0.3, eo)
    blit(f, K.shadow_of(s, 6 * U, 0.7), x * W + 3 * U, y * H + 4 * U, 1, rot, k)
    return blit(f, s, x * W, y * H, 1, rot, 1, (0.5, 0.5), K.wipe_mask(k, 0.1))


def leader(f, x0, y0, x1, y1, txt, t, t0, px=36, side="left"):
    """REF03 leader-line label: dot at (x0,y0), elbow line to (x1,y1), Poppins text."""
    if t < t0: return f
    k = prog(t, t0, t0 + 0.5, eo)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    c.set_source_rgba(1, 1, 1, 0.95); c.set_line_width(3 * U)
    ex, ey = x1 * W, y0 * H + (y1 - y0) * H
    pts = [(x0 * W, y0 * H), ((x0 + (x1 - x0) * 0.25) * W, y1 * H), (x1 * W, y1 * H)]
    segL = [math.dist(pts[0], pts[1]), math.dist(pts[1], pts[2])]; tot = sum(segL) * k
    c.move_to(*pts[0])
    if tot <= segL[0]:
        u = tot / segL[0]; c.line_to(pts[0][0] + (pts[1][0] - pts[0][0]) * u, pts[0][1] + (pts[1][1] - pts[0][1]) * u)
    else:
        c.line_to(*pts[1]); u = (tot - segL[0]) / segL[1]; c.line_to(pts[1][0] + (pts[2][0] - pts[1][0]) * u, pts[1][1] + (pts[2][1] - pts[1][1]) * u)
    c.stroke(); c.arc(pts[0][0], pts[0][1], 7 * U, 0, 6.29); c.fill()
    f = K.over(f, surf_arr(s, W, H))
    tt = text(txt, "Poppins", px * U, WHITE, True)
    a = prog(t, t0 + 0.35, t0 + 0.6)
    anc = (1.0, 0.5) if side == "left" else (0.0, 0.5)
    xx = x1 * W - 12 * U if side == "left" else x1 * W + 12 * U
    blit(f, K.shadow_of(tt, 5 * U, 0.9), xx, y1 * H + 2 * U, 1, 0, a, anc)
    return blit(f, tt, xx, y1 * H, 1, 0, a, anc)


def glow_type(f, txt, x, y, t, t0, px=150, family="League Gothic", cps=14, red_lag=0.18, tracking=0.02, glow_k=0.7, alpha=1.0):
    """REF02 date type-on: letters appear red, turn white, soft glow; grain inside the glyphs."""
    if t < t0: return f
    n = min(len(txt), int((t - t0) * cps) + 1)
    sz = px * U
    tmp = cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4); c = cairo.Context(tmp); c.select_font_face(family); c.set_font_size(sz)
    adv = [c.text_extents(ch).x_advance + tracking * sz for ch in txt]; fe = c.font_extents()
    tw = sum(adv); x0 = x * W - tw / 2; base = y * H + (fe[0] - fe[1]) / 2 * 0.75
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s); c.select_font_face(family); c.set_font_size(sz)
    xx = x0
    for i in range(n):
        ti = t0 + i / cps
        col = WHITE if t - ti > red_lag else (0.95, 0.12, 0.1)
        c.set_source_rgba(*col, alpha); c.move_to(xx, base); c.show_text(txt[i]); xx += adv[i]
    lay = surf_arr(s, W, H)
    gl = cv2.GaussianBlur(lay, (0, 0), 14 * U) * glow_k
    out = f + gl[..., :3]
    grain = K.fbm(77, W // 3, H // 3, base=40, octaves=2); grain = cv2.resize(grain, (W, H))
    lay[..., :3] *= (0.8 + 0.32 * grain[..., None])
    return out * (1 - lay[..., 3:4]) + lay[..., :3]


def textured_word(txt, width, tex, family="Anton", color_mul=(1, 1, 1), stretch_y=1.0):
    """Giant word whose glyphs are filled with an image texture (REF02 THE VAULT, REF03 FEARED)."""
    m = K.fit_text(txt, family, width, (1, 1, 1))
    h, w = m.shape[:2]
    if stretch_y != 1.0: m = cv2.resize(m, (w, int(h * stretch_y))); h = m.shape[0]
    tx = cv2.resize(tex, (w, h), interpolation=cv2.INTER_AREA) * np.float32(color_mul)
    return np.dstack([tx * m[..., 3:4], m[..., 3:4]]).astype(np.float32)


def handwrite(f, txt, x, y, t, t0, dur, px=110, color=(0.72, 0.05, 0.06), family="Covered By Your Grace", rot=-4, thick=2):
    """REF02 marker handwriting written left->right, thickened strokes."""
    if t < t0: return f
    s = text(txt, family, px * U, color)
    if thick:
        a = cv2.dilate(s[..., 3], np.ones((thick + 1, thick + 1), np.uint8))
        s = np.dstack([np.float32(color)[None, None] * a[..., None], a]).astype(np.float32)
    k = prog(t, t0, t0 + dur, lambda u: u)
    return blit(f, s, x * W, y * H, 1, rot, 1, (0.5, 0.5), K.wipe_mask(k, 0.04))


def circle_draw(f, x, y, rx, ry, k, color=(0.72, 0.05, 0.06), width=7, rot=-6):
    if k <= 0: return f
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    c.set_source_rgba(*color, 0.95); c.set_line_width(width * U); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.save(); c.translate(x * W, y * H); c.rotate(math.radians(rot)); c.scale(rx * W, ry * H)
    c.arc(0, 0, 1, math.radians(200), math.radians(200 + 375 * eo(k, 2))); c.restore(); c.stroke()
    return K.over(f, surf_arr(s, W, H))


def chapter_glitch(f, t, amt):
    """RGB split + slice offsets + scanlines (REF03 chapter card)."""
    if amt <= 0: return f
    r = np.random.default_rng(int(t * 30))
    out = f.copy(); sh = int(6 * U * amt)
    out[..., 0] = np.roll(f[..., 0], sh, 1); out[..., 2] = np.roll(f[..., 2], -sh, 1)
    for _ in range(int(6 * amt)):
        y0 = r.integers(0, H - 20); hh = r.integers(4, int(40 * U)); dx = int(r.normal(0, 30 * U * amt))
        out[y0:y0 + hh] = np.roll(out[y0:y0 + hh], dx, 1)
    sl = (np.arange(H) % max(2, int(3 * U)) == 0).astype(np.float32)[:, None, None] * 0.12
    return out * (1 - sl)


# ---------------------------------------------------------------- 3D-ish placement
def card3d(f, spr, cx, cy, scale=1.0, rx=0.0, ry=0.0, rz=0.0, alpha=1.0, shadow=0.7, sh_off=(14, 20), focal=2400):
    """Place a sprite as a flat card rotated in 3D (degrees) with a perspective projection and a soft drop shadow."""
    h, w = spr.shape[:2]; s = scale
    pts = np.array([[-w / 2, -h / 2, 0], [w / 2, -h / 2, 0], [w / 2, h / 2, 0], [-w / 2, h / 2, 0]], np.float64) * s
    ax, ay, az = map(math.radians, (rx, ry, rz))
    Rx = np.array([[1, 0, 0], [0, math.cos(ax), -math.sin(ax)], [0, math.sin(ax), math.cos(ax)]])
    Ry = np.array([[math.cos(ay), 0, math.sin(ay)], [0, 1, 0], [-math.sin(ay), 0, math.cos(ay)]])
    Rz = np.array([[math.cos(az), -math.sin(az), 0], [math.sin(az), math.cos(az), 0], [0, 0, 1]])
    P = pts @ (Rz @ Ry @ Rx).T
    fz = focal * U
    dst = np.float32([[cx * W + p[0] * fz / (fz + p[2]), cy * H + p[1] * fz / (fz + p[2])] for p in P])
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    Hm = cv2.getPerspectiveTransform(src, dst)
    x0, y0 = max(0, int(dst[:, 0].min()) - 60), max(0, int(dst[:, 1].min()) - 60)
    x1, y1 = min(W, int(dst[:, 0].max()) + 80), min(H, int(dst[:, 1].max()) + 80)
    if x1 <= x0 or y1 <= y0: return f
    T = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]]) @ Hm
    lay = cv2.warpPerspective(spr, T, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    reg = f[y0:y1, x0:x1]
    if shadow > 0:
        sa = cv2.GaussianBlur(lay[..., 3], (0, 0), 14 * U)
        M = np.float32([[1, 0, sh_off[0] * U], [0, 1, sh_off[1] * U]])
        sa = cv2.warpAffine(sa, M, (sa.shape[1], sa.shape[0]))
        reg *= (1 - sa * shadow * alpha)[..., None]
    reg[:] = reg * (1 - lay[..., 3:4] * alpha) + lay[..., :3] * alpha
    return f


def print_card(img, width, border=0.035, bw=True, tone=(1.0, 0.96, 0.9), contrast=1.15, seed=0, polaroid=False):
    """Glossy B&W print with white border (REF03 table prints / evidence polaroids)."""
    ih, iw = img.shape[:2]; s = width / iw
    ph = cv2.resize(img[..., :3], (int(width), int(ih * s)), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    ph = K.gray_tone(ph, tone, contrast) if bw else K.desat(ph, 0.5)
    b = int(width * border); bb = int(width * (0.16 if polaroid else border))
    hh, ww = ph.shape[0] + b + bb, ph.shape[1] + 2 * b
    card = np.ones((hh, ww, 3), np.float32) * np.float32([0.93, 0.92, 0.89])
    n = K.fbm(seed + 3, max(8, ww // 4), max(8, hh // 4), base=4, octaves=3); n = cv2.resize(n, (ww, hh))
    card *= (0.94 + 0.08 * n[..., None])
    card[b:b + ph.shape[0], b:b + ph.shape[1]] = ph
    return np.dstack([np.clip(card, 0, 1), np.ones((hh, ww), np.float32)]).astype(np.float32)


def cutout(path, height_px, bw=True, tone=(1.0, 0.97, 0.92), contrast=1.12):
    im = K.load(path)
    if im.shape[2] != 4: raise ValueError("cut-out needs alpha")
    s = height_px / im.shape[0]
    im = cv2.resize(im, (int(im.shape[1] * s), int(height_px)), interpolation=cv2.INTER_AREA)
    a = im[..., 3:4]; rgb = np.where(a > 1e-3, im[..., :3] / np.maximum(a, 1e-3), 0)
    if bw: rgb = K.gray_tone(rgb, tone, contrast)
    return np.dstack([rgb * a, a]).astype(np.float32)


# ---------------------------------------------------------------- backgrounds
def clouds(t, seed=11, dark=0.12, light=0.55, speed=0.012):
    """Grey moving sky (REF03 Berlin open)."""
    tex = K._smoke_tex(seed); hh, ww = H // 2, W // 2
    ox = int((t * speed * W) % 200)
    n = cv2.resize(tex[0:hh, ox:ox + ww], (W, H), interpolation=cv2.INTER_CUBIC)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    v = dark + (light - dark) * np.clip(n * 1.2 - 0.1, 0, 1) * (1 - 0.5 * yy)
    return np.dstack([v * 0.97, v * 0.96, v * 0.95]).astype(np.float32)


def red_leak(t, seed=2, strength=0.35, cx=0.85, cy=0.2):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    x = cx + 0.08 * math.sin(t * 0.7 + seed); y = cy + 0.06 * math.cos(t * 0.5 + seed)
    d = np.sqrt(((xx / W - x) * 1.6) ** 2 + ((yy / H - y)) ** 2)
    return (np.exp(-(d / 0.45) ** 2) * strength)[..., None] * np.float32([1.0, 0.18, 0.12])


def blinds(f, t, k=1.0, angle=-28, period=0.11, soft=0.025, strength=0.38):
    """Window-blind shadow bars (REF02 calendar)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    a = math.radians(angle); u = (xx / W * math.cos(a) * W / H + yy / H * math.sin(a) + t * 0.004) / period
    s = np.clip((np.abs((u % 1) - 0.5) - 0.18) / soft, 0, 1)
    return f * (1 - strength * k * s[..., None])

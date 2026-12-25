"""THE ILLUMINATI v3 — 16:9 (1920x1080), REF03 documentary grammar + REF02 editing/type + REF01 maps.
python film3.py stills 1.5 12 ...  |  python film3.py render out.mp4 [t0 t1]    (PREVIEW=0.5 for 960x540)"""
import os, sys, math, json, functools, time, subprocess, numpy as np, cv2, cairo
os.environ.setdefault("FMT", "16x9")
sys.path.insert(0, os.path.dirname(__file__))
import kit as K
import fx3 as X
from kit import W, H, U, FPS, A, clamp, prog, smooth, eo, ei, back, lerp, llerp, blit, text
from fx3 import SERIF, RED, RED_B, WHITE

sys.path.insert(0, os.path.abspath(os.path.join(K.ROOT, "..", "..", "scripts", "maps")))
import mapcam as M

DUR = 98.0
WORDS = json.load(open(os.path.join(K.ROOT, "narration", "narration_words.json")))


def WT(word, n=1):
    k = 0
    for w in WORDS:
        if w["w"].lower().strip(".,?!:…") == word.lower():
            k += 1
            if k == n: return w["start"]
    raise KeyError(word)


def PT(phrase, after):
    """start times of the words of `phrase`, matched in order in the narration after time `after`."""
    ws = phrase.lower().split(); out = []; i = 0
    for w in WORDS:
        if w["start"] < after - 0.05: continue
        if w["w"].lower().strip(".,?!:…'\"") == ws[i].strip(".,?!:…'\""):
            out.append(w["start"]); i += 1
            if i == len(ws): return out
    raise KeyError(phrase)


ARC = lambda f: A("archival", f)
EX = lambda f: os.path.exists(ARC(f))


def gray(img, c=1.15, tone=(1.0, 0.97, 0.92), gain=1.0): return K.gray_tone(img, tone, c, gain)


# ================================================================ assets
def key_owl():
    im = cv2.imread(A("generated", "IL_A01_owl_medallion.png"))[..., ::-1].astype(np.float32) / 255
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    a = np.clip(1 - (g - np.maximum(r, b) - 0.10) / 0.22, 0, 1)
    a = cv2.GaussianBlur(cv2.erode(a, np.ones((3, 3), np.uint8)), (0, 0), 0.8)
    rgb = np.dstack([r, np.minimum(g, np.maximum(r, b) * 1.02), b])
    ys, xs = np.nonzero(a > 0.05); sl = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    return np.dstack([rgb[sl] * a[sl][..., None], a[sl]]).astype(np.float32)


OWL_FULL = key_owl()
OWL = lambda hfrac: cv2.resize(OWL_FULL, (int(H * hfrac * OWL_FULL.shape[1] / OWL_FULL.shape[0]), int(H * hfrac)), interpolation=cv2.INTER_AREA)
OWL60, OWL70 = OWL(0.60), OWL(0.70)

MERIAN = gray(K.load(ARC("ingolstadt_merian.jpg")), 1.25)
CHURCH_C = None  # set below
CITY = np.clip((gray(K.load(ARC("ingolstadt_1632.jpg")), 1.4, (1, 1, 1)) - 0.25) * 1.3, 0, 1) * 0.85  # REF02-style engraved city plan
WEIS_CUT = X.cutout(A("cut", "weishaupt_cut.png"), int(H * 1.25))
GOETHE_IMG = K.load(ARC("goethe.jpg"), maxside=1600)
KARL_CUT = X.cutout(A("cut", "karl_theodor_s_cut.png"), int(H * 1.02))
KARL_IMG = K.load(ARC("karl_theodor.jpg"))[60:1700, 60:1220]
BAST = K.load(ARC("bastille.jpg"))[30:1380, 20:1900]
BARR = K.load(ARC("barruel.png"))[40:2130, 30:1250]
ROB = K.load(ARC("robison_p7.jpg"))[30:2110, 20:1200]
DOLLAR = K.load(ARC("dollar_reverse.jpg"))
PYR = DOLLAR[190:640, 205:655]
_e = K.load(ARC("owl_emblem.jpg")); _e = cv2.resize(_e, (_e.shape[1] * 4, _e.shape[0] * 4), interpolation=cv2.INTER_CUBIC)
EMBLEM = cv2.addWeighted(_e, 1.6, cv2.GaussianBlur(_e, (0, 0), 2.5), -0.6, 0)
FOREST = K.load(A("generated", "IL_A02_forest_meeting.png"))
CHURCH = MERIAN[:int(MERIAN.shape[0] * 0.62), :int(MERIAN.shape[1] * 0.22)]  # Ingolstadt Liebfrauenmünster (Merian)
OPT = {k: K.load(ARC(k + ".jpg")) for k in ["knigge", "barruel_portrait", "robison_portrait", "pius6", "lincoln", "phonograph", "originalschriften", "tetradrachm", "ingolstadt_1632", "lodge"] if EX(k + ".jpg")}
CHURCH_C = cv2.resize(MERIAN[110:400, 380:740], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
if "knigge" in OPT: OPT["knigge"] = OPT["knigge"][385:915, 425:875]
WALNUT = K.load(A("textures", "black_walnut_veneer_02_diff_4k.jpg"), maxside=int(W * 1.6))
PAPER = K.load(A("textures", "Paper005", "Paper005_4K-JPG_Color.jpg"), maxside=int(W * 1.4))
PLANKS = K.load(A("textures", "dark_wooden_planks_diff_4k.jpg"), maxside=int(W * 1.5))

ING = (11.425, 48.766); PARIS = (2.352, 48.857)
WORLD = [(-74, 40.7), (-118.2, 34), (-87.6, 41.9), (-99.1, 19.4), (-46.6, -23.5), (-58.4, -34.6), (-77, -12), (-74.1, 4.7),
         (-0.1, 51.5), (2.35, 48.86), (13.4, 52.5), (12.5, 41.9), (-3.7, 40.4), (37.6, 55.75), (28.9, 41.0), (31.2, 30.0),
         (3.4, 6.5), (36.8, -1.3), (28.0, -26.2), (18.4, -33.9), (55.3, 25.2), (51.4, 35.7), (72.9, 19.1), (77.2, 28.6),
         (90.4, 23.8), (100.5, 13.75), (106.8, -6.2), (103.8, 1.35), (116.4, 39.9), (121.5, 31.2), (114.2, 22.3), (127.0, 37.5),
         (139.7, 35.7), (151.2, -33.9), (144.9, -37.8), (174.8, -36.8), (-79.4, 43.7), (-123.1, 49.3), (-80.2, 25.8), (-43.2, -22.9),
         (30.5, 50.45), (21.0, 52.2), (18.1, 59.3), (10.75, 59.9), (24.9, 60.2), (-6.3, 53.35), (4.9, 52.4), (16.4, 48.2),
         (44.4, 33.3), (46.7, 24.7), (67.0, 24.9), (69.3, 41.3), (-90.5, 14.6), (-82.4, 23.1), (-66.9, 10.5), (-70.6, -33.4)]
GERMAN = [ING, (11.18, 48.89), (11.58, 48.14), (11.75, 48.40), (10.90, 48.37), (12.10, 49.01), (11.08, 49.45), (13.04, 47.80),
          (9.93, 49.79), (8.47, 49.49), (8.67, 49.40), (8.27, 50.0), (8.68, 50.11), (11.40, 47.27), (16.37, 48.21), (14.42, 50.09),
          (11.33, 50.98), (10.70, 50.95), (9.48, 51.31), (9.93, 51.54), (7.10, 50.73), (9.73, 52.37), (10.52, 52.27), (15.44, 47.07),
          (7.75, 48.58), (12.37, 51.34), (13.74, 51.05)]


@functools.lru_cache(1)
def _grid():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); return yy / H, xx / W


def vig(f, s=0.5):
    yy, xx = _grid(); d = np.sqrt(((xx - .5) * 1.1) ** 2 + ((yy - .5) * 1.0) ** 2) / 0.72
    return f * (1 - s * np.clip(d, 0, 1) ** 2)[..., None]


def red_tint(f, k=1.0):
    l = f.mean(2, keepdims=True)
    tinted = l * np.float32([1.25, 0.38, 0.40]) + np.float32([0.05, 0.0, 0.0])
    return f * (1 - k) + tinted * k


def cover(img, zoom=1.0, x=0.0, y=0.0, roll=0.0, cx=0.5, cy=0.5):
    return K.place(img, zoom, x, y, roll, cx, cy)


def window(f, img_frame, k, seed, cx, cy, rw, rh, n=8, angle=-25):
    """REF03 brush window: reveal img_frame inside an ink-brush mask."""
    if k <= 0: return f
    m = X.brush_mask(k, seed, cx, cy, rw, rh, n=n, angle=angle)
    return f * (1 - m[..., None]) + img_frame * m[..., None]


# ================================================================ map helpers (REF01)
def mcam(lon, lat, z, roll=0.0, pitch=0.0): return M.Cam(lon, lat, z, roll, pitch, W, H)


def proj(cam, lon, lat):
    x, y = cam.project(*[np.array([v]) for v in M.merc(lon, lat)]); return float(x[0]), float(y[0])


@functools.lru_cache(8)
def _dot(r, ring):
    s = int(r * 8) | 1; c = s // 2
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32); d = np.hypot(xx - c, yy - c)
    core = np.clip(r - d + 0.5, 0, 1); gl = np.exp(-(d / (r * 1.8)) ** 2) * 0.55
    rgb = np.float32(X.RED_B)[None, None] * (core + gl)[..., None] + core[..., None] * 0.3
    al = np.clip(core + gl, 0, 1)
    if ring:
        rr = np.clip(1 - np.abs(d - r * 1.55) / (r * 0.22), 0, 1); rgb = rgb * (1 - rr[..., None]) + rr[..., None]; al = np.maximum(al, rr)
    return np.dstack([rgb, al]).astype(np.float32)


def dot(f, x, y, k, r=6.0, ring=False, pulse=None):
    if k <= 0: return f
    blit(f, _dot(r * U, ring), x, y, 1 + 0.8 * (1 - eo(k)), 0, min(1, k * 2))
    if pulse is not None:
        p = pulse % 1.0; rr = r * U * (1.5 + 7 * p); g = np.zeros((int(rr * 2 + 8),) * 2, np.float32); cc = g.shape[0] // 2
        cv2.circle(g, (cc, cc), int(rr), 1.0, max(1, int(2 * U)), cv2.LINE_AA)
        blit(f, np.dstack([g[..., None] * np.float32(X.RED_B), g]), x, y, 1, 0, (1 - p) * 0.8 * min(1, k))
    return f


BW_STYLE = dict(sat=0.0, gain=0.95, gamma=1.05, clarity=3.2, halftone=0.04, vignette=0.6)


def map_frame(cam, bw=0.0):
    f = M.render_base(cam).astype(np.float32)
    if bw > 0:
        g = M.render_base(cam, BW_STYLE).astype(np.float32); g = np.clip((g - 0.12) * 1.35, 0, 1)
        f = f * (1 - bw) + g * bw
    return f


def map_credit(f, a=1.0):
    s = text("Imagery: Sentinel-2 cloudless 2016 by EOX (CC BY 4.0)", "Poppins", 15 * U, (0.75, 0.75, 0.75))
    return blit(f, s, W - 18 * U, H - 16 * U, 1, 0, 0.7 * a, (1.0, 1.0))


def small_credit(f, txt, a=1.0):
    s = text(txt, "Poppins", 15 * U, (0.8, 0.8, 0.78))
    return blit(f, s, 18 * U, H - 16 * U, 1, 0, 0.7 * a, (0.0, 1.0))


# ================================================================ tables / boards
def warm_table(t, zoom=1.0, x=0.0, y=0.0, roll=0.0, light=1.0):
    """REF03 orange-lit wooden table."""
    f = cover(WALNUT, zoom * 1.12, x, y, roll)
    l = f.mean(2, keepdims=True)
    f = np.clip(l * np.float32([1.55, 0.86, 0.42]) * 1.15 + (f - l) * 0.4, 0, 1)
    yy, xx = _grid(); d = np.sqrt(((xx - 0.5) * 1.0) ** 2 + ((yy - 0.45) * 1.3) ** 2)
    return f * ((0.25 + 0.95 * np.exp(-(d / 0.55) ** 2)) * light)[..., None]


@functools.lru_cache(1)
def cork():
    n = K.fbm(91, W // 2, H // 2, base=60, octaves=3); n = cv2.resize(n, (W, H))
    sp = (np.random.default_rng(3).random((H, W)) > 0.985).astype(np.float32); sp = cv2.GaussianBlur(sp, (0, 0), 1.0)
    base = np.float32([0.52, 0.36, 0.22])[None, None] * (0.75 + 0.45 * n[..., None]) - sp[..., None] * 0.25
    return np.clip(base, 0, 1).astype(np.float32)


def pin(f, x, y):
    r = 9 * U; g = np.zeros((int(r * 4),) * 2, np.float32); c = g.shape[0] // 2
    cv2.circle(g, (c, c), int(r), 1, -1, cv2.LINE_AA)
    rgb = np.dstack([g * 0.75, g * 0.06, g * 0.06]); hl = np.zeros_like(g); cv2.circle(hl, (int(c - r * 0.35), int(c - r * 0.35)), max(1, int(r * 0.3)), 1, -1, cv2.LINE_AA)
    rgb = rgb + hl[..., None] * 0.6
    spr = np.dstack([rgb, g]).astype(np.float32)
    blit(f, K.shadow_of(spr, 3 * U, 0.6), x + 4 * U, y + 5 * U)
    return blit(f, spr, x, y)


def strings(f, center, ends, k, color=(0.70, 0.07, 0.08)):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    c.set_source_rgba(*color, 0.95); c.set_line_width(3.2 * U); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i, (ex, ey) in enumerate(ends):
        u = clamp(k * 1.6 - i * 0.12)
        if u <= 0: continue
        x0, y0 = center; x1, y1 = x0 + (ex - x0) * eo(u), y0 + (ey - y0) * eo(u)
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2 + 18 * U
        c.move_to(x0, y0); c.curve_to(mx, my, mx, my, x1, y1); c.stroke()
    lay = X.surf_arr(s, W, H)
    sh = cv2.GaussianBlur(lay[..., 3], (0, 0), 3 * U); sh = np.roll(np.roll(sh, int(5 * U), 0), int(4 * U), 1)
    f = f * (1 - sh * 0.45)[..., None]
    return K.over(f, lay)


def qmark(f, x, y, t, t0, px=180, color=(0.95, 0.42, 0.24)):
    if t < t0: return f
    s, a = K.slam(t, t0, 0.18, 1.5)
    q = text("?", SERIF, px * U, color)
    blit(f, K.shadow_of(q, 10 * U, 0.8), x * W + 8 * U, y * H + 10 * U, s, 8, a)
    return blit(f, q, x * W, y * H, s, 8, a)


# ================================================================ slab (opening)
@functools.lru_cache(1)
def bavaria_xy():
    g = json.load(open(os.path.join(K.ROOT, "..", "..", "assets", "maps", "ne", "bavaria.geojson")))
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    ring = max((p[0] for p in polys), key=len)
    a = np.array(ring, float); a[:, 0] *= math.cos(math.radians(49))
    a -= a.mean(0); a /= np.abs(a).max()
    return a


@functools.lru_cache(1)
def slab_tex():
    n = K.fbm(5, W // 3, H // 3, base=8, octaves=6); n = cv2.resize(n, (W, H))
    st = X.streaks(W, H, 10, 2)
    top = np.float32([0.42, 0.05, 0.06])[None, None] * (0.55 + 0.6 * n[..., None]) * (0.85 + 0.25 * st[..., None])
    cr = X.crack_layer(4, W, H, 60)
    top = top * (1 - cr[..., 3:4]) + cr[..., :3]
    return np.clip(top, 0, 1).astype(np.float32)


def slab(f, t, cx=0.5, cy=0.80, sx=0.62, sy=0.20, depth=0.11, rise=0.0):
    a = bavaria_xy()
    pts = np.c_[cx * W + a[:, 0] * sx * W, (cy + rise) * H - a[:, 1] * sy * H]
    s = cairo.ImageSurface(cairo.FORMAT_A8, W, H); c = cairo.Context(s)
    for dy in np.linspace(depth * H, 0, 12):
        c.move_to(*pts[0])
        for p in pts[1:]: c.line_to(p[0], p[1] + dy)
        c.close_path(); c.fill()
    side = np.ndarray((H, s.get_stride()), np.uint8, s.get_data())[:, :W].astype(np.float32) / 255
    s2 = cairo.ImageSurface(cairo.FORMAT_A8, W, H); c2 = cairo.Context(s2)
    c2.move_to(*pts[0]); [c2.line_to(*p) for p in pts[1:]]; c2.close_path(); c2.fill()
    top = np.ndarray((H, s2.get_stride()), np.uint8, s2.get_data())[:, :W].astype(np.float32) / 255
    yy, _ = _grid()
    sidec = np.float32([0.07, 0.03, 0.03])[None, None] * (1.4 - (yy - cy) * 3)[..., None] * (0.8 + 0.4 * X.streaks(W, H, 90, 7)[..., None])
    f = f * (1 - side[..., None]) + np.clip(sidec, 0, 1) * side[..., None]
    lit = slab_tex() * (0.85 + 0.3 * (1 - np.abs(_grid()[1] - 0.5) * 2))[..., None]
    f = f * (1 - top[..., None]) + lit * top[..., None]
    for i, (gx, gy) in enumerate([(-0.18, 0.02), (0.12, -0.03), (0.3, 0.05)]):  # ember fires on the slab
        fl = 0.7 + 0.3 * math.sin(t * 11 + i * 2) * math.sin(t * 5.7 + i)
        d = np.sqrt(((_grid()[1] - cx - gx * sx) * 2.2) ** 2 + ((yy - cy - rise - gy * sy) * 3.6) ** 2)
        f = f + (np.exp(-(d / 0.05) ** 2) * fl * 0.9 * top)[..., None] * np.float32([1.0, 0.55, 0.15])
    return f


# ================================================================ scenes
def sA(t):  # 0 - 3.8: REF03 opening (title over sky + red cracked slab; the owl rises from it)
    z = llerp(1.0, 1.06, prog(t, 0, 3.8, lambda u: u))
    f = X.clouds(t, 11, 0.06, 0.42) * prog(t, 0, 0.8)
    yo = WT("nine")
    owl_y = lerp(1.2, 0.56, prog(t, 2.2, 3.7, eo))
    if t > 2.2: blit(f, OWL(0.5), W / 2, owl_y * H, 1, 0, 1)
    f = slab(f, t, cx=0.5, cy=0.76, sx=0.33, sy=0.24, depth=0.09, rise=0.06 * (1 - prog(t, 0.0, 1.8, eo)))
    ta = prog(t, 0.25, 1.1)
    tt = text("Illuminati", SERIF, 150 * U, (0.88, 0.87, 0.85), vtrim=False)
    blit(f, K.shadow_of(tt, 14 * U, 0.6), W / 2, H * 0.17 + 4 * U, 1 + 0.02 * t, 0, ta)
    blit(f, tt, W / 2, H * 0.17, 1 + 0.02 * t, 0, ta)
    da = prog(t, 0.6, 1.3)
    d = text("1776  -  1785", SERIF, 34 * U, (0.9, 0.88, 0.85), tracking=0.12)
    blit(f, d, W / 2, H * 0.285, 1, 0, da)
    ln = np.zeros((max(2, int(2 * U)), int(150 * U), 4), np.float32); ln[...] = (0.85, 0.83, 0.8, 1)
    blit(f, ln, W / 2 - d.shape[1] / 2 - 100 * U, H * 0.285, 1, 0, da * 0.8); blit(f, ln, W / 2 + d.shape[1] / 2 + 100 * U, H * 0.285, 1, 0, da * 0.8)
    if t > yo:  # "nine years": dates pulse red
        k = prog(t, yo, yo + 0.3) * (1 - prog(t, yo + 1.2, yo + 1.6))
        blit(f, text("1776  -  1785", SERIF, 34 * U, X.RED_B, tracking=0.12), W / 2, H * 0.285, 1, 0, k)
    f = f + X.Embers(90, 1, (0.15, 0.85, 0.6, 1.1)).render(t, 0.6)
    f = K.place(f, z, 0, 0, 0, size=(W, H))
    return vig(f, 0.5)


def cam_world(t):
    if t < 7.85:
        u = prog(t, 3.8, 7.85, lambda u: u)
        return mcam(lerp(22, 10, u), lerp(32, 36, u), llerp(2.95, 3.1, u), lerp(-3, 1, u), lerp(14, 20, u))
    u = prog(t, 7.85, 10.45, K.settle); v = prog(t, 10.45, 12.0, lambda u: u)
    return mcam(lerp(10, 11.5, u), lerp(36, 48.55, u), llerp(3.1, 7.45, u) * (1 + 0.04 * v), lerp(1, -5, u) - 1.5 * v, lerp(20, 32, u))


def sBC(t):  # 3.8 - 11.6: REF01 world -> flight into Bavaria; Bavaria highlighted on the word; REF02 glowing date
    cam = cam_world(t)
    f = map_frame(cam)
    if t < 8.6:
        fade = 1 - prog(t, 7.9, 8.6)
        for i, (lo, la) in enumerate(WORLD):
            t0 = 4.4 + (i * 0.6180339 % 1.0) * 2.6; x, y = proj(cam, lo, la)
            if -50 < x < W + 50 and -50 < y < H + 50: dot(f, x, y, prog(t, t0, t0 + 0.3) * fade, 5.5, False, (t - t0) * 0.7 if i % 3 == 0 else None)
        yy, _ = _grid(); f = f * (1 - 0.5 * np.exp(-((yy - 0.2) / 0.16) ** 2))[..., None]
        f = X.glow_type(f, "MILLIONS STILL BELIEVE", 0.5, 0.13, t, WT("millions") - 0.05, 54, cps=34, alpha=1 - prog(t, 7.6, 7.9))
        f = X.glow_type(f, "IT CONTROLS THE WORLD?", 0.5, 0.27, t, WT("controls") - 0.05, 118, cps=22, alpha=1 - prog(t, 7.6, 7.9))
        f = map_credit(f)
    else:
        bv = WT("bavaria") - 0.08
        f = M.highlight(f, cam, "bavaria", t, bv, label_text="Bavaria", label_at=(11.6, 48.25))
        x, y = proj(cam, *ING)
        dot(f, x, y, prog(t, bv + 0.6, bv + 0.9, eo), 8, True, (t - bv - 0.6) * 0.8 if t > bv + 0.6 else None)
        yy, _ = _grid(); f = f * (1 - 0.55 * np.exp(-((yy - 0.16) / 0.14) ** 2) * prog(t, 7.9, 8.4))[..., None]
        f = X.glow_type(f, "MAY 1ST, 1776", 0.5, 0.15, t, WT("may") - 0.02, 150, cps=11)
        if t >= bv + 0.6:
            f = M.label(f, cam, ING[0], ING[1] + 0.12, "Ingolstadt", min(1.0, (t - bv - 0.6) / 0.4), size=24)
        f = map_credit(f)
    return vig(f, 0.35)


def recolor_red_text(f): return f


def sD(t):  # 11.6 - 16.6: REF03 cut-out portrait over the city with red ink painted behind him
    u = prog(t, 11.3, 16.8, lambda u: u)
    bg = cover(MERIAN, llerp(1.32, 1.42, u), lerp(0.03, -0.03, u), 0.06)
    f = bg * 0.82
    m = X.brush_mask(prog(t, 11.9, 12.9, lambda u: u), 3, 0.62, 0.46, 0.2, 0.40)
    f = X.paint(f, m)
    if t > 15.2:  # the Order's authentic emblem as a small print
        X.card3d(f, P("emblem", 380, seed=30), 0.19, 0.56, 1 + 0.15 * (1 - prog(t, 15.2, 15.6, eo)), 8, 6, -6, prog(t, 15.2, 15.4), 0.8)
    x = lerp(0.70, 0.62, prog(t, 11.65, 12.4, eo))
    blit(f, K.shadow_of(WEIS_CUT, 24 * U, 0.6), x * W + 16 * U, H * 0.98 + 14 * U, 1 + 0.03 * u, 0, prog(t, 11.65, 11.9), (0.5, 0.62))
    blit(f, WEIS_CUT, x * W, H * 0.98, 1 + 0.03 * u, 0, prog(t, 11.65, 11.9), (0.5, 0.62))
    f = X.put_tag(f, "law professor", 0.83, 0.30, t, WT("professor"))
    f = X.put_banner(f, "Adam Weishaupt", 0.62, 0.885, t, WT("adam") - 0.02, 58)
    ph = "founded the Order of the Illuminati"
    f = X.serif_line(f, ph.split(), t, 0.045, 0.12, 66, PT(ph, 13.5))
    if t > 15.0: f = small_credit(f, "Emblem of the Bavarian Illuminati, 18th c. · Weishaupt engraving c.1799 · Merian, Ingolstadt (public domain)", prog(t, 15.0, 15.4))
    return vig(f, 0.45)


def sE(t):  # 16.6 - 23.0: REF03 split: cracked red portrait + forest window; then Church vs Monarchy windows
    if t < 20.05:
        u = prog(t, 16.6, 20.2, lambda u: u)
        f = np.zeros((H, W, 3), np.float32) + np.float32([0.05, 0.02, 0.02])
        port = cover(K.gray_tone(K.load(ARC("weishaupt.jpg"))[150:1500, 250:1750], (1, 1, 1), 1.2), llerp(1.35, 1.45, u), -0.27, 0.05, 0, 0.5, 0.42)
        port = red_tint(port, 0.9)
        cr = X.crack_layer(9, W, H, 34)
        port = port * (1 - cr[..., 3:4]) + cr[..., :3]
        yy, xx = _grid(); half = np.clip((0.52 - xx) / 0.06 + (K.fbm(3, W // 4, H // 4, 8, 4)[::1, ::1].mean() - 0.5), 0, 1)
        f = port * half[..., None] + f * (1 - half[..., None])
        forest = red_tint(cover(FOREST, llerp(1.25, 1.35, u), 0.0, 0.0, 0, 0.5, 0.62), 0.55) * 1.15
        f = window(f, forest, prog(t, 16.75, 17.7, lambda u: u), 12, 0.73, 0.52, 0.18, 0.44, angle=-20)
        f = X.serif_line(f, "A secret network".split(), t, 0.56, 0.12, 64, PT("a secret network", 17.5))
        f = X.serif_line(f, "of thinkers".split(), t, 0.56, 0.205, 64, PT("of thinkers", 18.5))
        f = small_credit(f, "Reconstruction (AI illustration)", prog(t, 17.0, 17.5))
        return vig(f, 0.5)
    u = prog(t, 20.0, 23.2, lambda u: u)
    f = np.zeros((H, W, 3), np.float32) + 0.03
    f = f + K.smoke(t, 3, (8, -10), 0.5)[..., None] * np.float32([0.16, 0.05, 0.05])
    if "pius6" in OPT: church = cover(gray(OPT["pius6"], 1.2), llerp(1.0, 1.06, u), -0.25, 0.12, 0, 0.5, 0.3)
    else: church = cover(CHURCH_C, llerp(1.0, 1.06, u), -0.25, 0.05) * 0.9
    f = window(f, church, prog(t, 19.75, WT("church") + 0.1, lambda u: u), 21, 0.27, 0.55, 0.19, 0.40, angle=-30)
    monarch = cover(gray(KARL_IMG, 1.2), llerp(1.0, 1.06, u), 0.25, 0.1, 0, 0.5, 0.25)
    f = window(f, monarch, prog(t, WT("church") + 0.2, WT("monarchy") + 0.15, lambda u: u), 22, 0.73, 0.55, 0.19, 0.40, angle=-20)
    f = X.put_tag(f, "the Church", 0.27, 0.86, t, WT("church"), 40)
    f = X.put_tag(f, "the monarchy", 0.73, 0.86, t, WT("monarchy"), 40)
    f = X.serif_line(f, "who could challenge the power of".split(), t, 0.5, 0.11, 56, PT("who could challenge the power of", 19.5), align="center")
    return vig(f, 0.5)


def sF(t):  # 23.0 - 28.3: REF02 paper + blind shadows + red handwriting "Spartacus"
    u = prog(t, 22.9, 28.5, lambda u: u)
    f = cover(PLANKS, 1.2) * 0.5
    pw, ph = int(W * 0.80), int(H * 1.08)
    sheet = _sheet(pw, ph)
    canvas = sheet.copy()
    ink = (0.12, 0.1, 0.09)
    def put(spr, x, y, a=1.0, anc=(0.0, 0.5)): blit(canvas, spr, x * pw, y * ph, 1, 0, a, anc)
    if t > 23.05: put(text("Ordensnamen", SERIF, 92 * U, ink, vtrim=False), 0.5, 0.11, prog(t, 23.05, 23.4), (0.5, 0.5))
    put(text("code names inside the Order", SERIF, 32 * U, (0.3, 0.27, 0.25), vtrim=False), 0.5, 0.18, prog(t, 23.4, 23.8), (0.5, 0.5))
    rows = [("Adolph von Knigge", "Philo", WT("code")), ("Franz Xaver von Zwackh", "Cato", WT("names"))]
    for i, (nm, code, t0) in enumerate(rows):
        y = 0.32 + i * 0.13
        if t > t0: K.blit(canvas, text(nm, "Courier Prime", 44 * U, ink), 0.08 * pw, y * ph, 1, 0, 1, (0, 0.5), K.wipe_mask(prog(t, t0, t0 + 0.5), 0.05))
        if t > t0 + 0.4: put(text(code, SERIF, 52 * U, ink, vtrim=False), 0.66, y, prog(t, t0 + 0.4, t0 + 0.7))
    if t > WT("weishaupt", 2) - 0.2:
        t0 = WT("weishaupt", 2) - 0.2
        K.blit(canvas, text("Adam Weishaupt", "Courier Prime", 44 * U, ink), 0.08 * pw, 0.58 * ph, 1, 0, 1, (0, 0.5), K.wipe_mask(prog(t, t0, t0 + 0.5), 0.05))
    big = np.zeros((H, W, 3), np.float32)
    # place sheet: slight perspective, camera tracks to the Spartacus line
    f = X.card3d(f, canvas, lerp(0.5, 0.48, smooth(u)), lerp(0.60, 0.55, smooth(u)), llerp(0.86, 0.98, smooth(u)), 16, -4, -3, 1, 0.8, (18, 26))
    st = WT("spartacus")
    sy_ = lerp(0.70, 0.66, smooth(u))
    f = X.handwrite(f, "Spartacus", 0.62, sy_, t, st - 0.15, 0.75, 112)
    f = X.circle_draw(f, 0.62, sy_, 0.12, 0.07, prog(t, st + 0.7, st + 1.3), rot=-5)
    f = X.blinds(f, t, 1.0, -32, 0.17, 0.07, 0.30)
    yy, xx = _grid(); f = f * (0.55 + 0.55 * np.exp(-(((xx - 0.55) / 0.55) ** 2 + ((yy - 0.45) / 0.6) ** 2)))[..., None]
    return f


@functools.lru_cache(2)
def _sheet(pw, ph):
    p = cv2.resize(PAPER[:int(PAPER.shape[0] * 0.9), :int(PAPER.shape[1] * 0.7)], (pw, ph))
    p = np.clip(K.desat(p, 0.35) * np.float32([1.0, 0.95, 0.85]) * 1.02, 0, 1)
    n = K.fbm(31, max(8, pw // 4), max(8, ph // 4), base=3, octaves=4); n = cv2.resize(n, (pw, ph))
    yy, xx = np.mgrid[0:ph, 0:pw].astype(np.float32)
    e = np.minimum(np.minimum(xx, pw - xx), np.minimum(yy, ph - yy)) / (0.08 * pw)
    p = p * (1 - 0.3 * (1 - np.clip(e, 0, 1))[..., None] * (0.5 + n[..., None])) * (0.9 + 0.12 * n[..., None])
    # faint ruled lines like a ledger
    for y in range(int(0.26 * ph), ph, int(0.065 * ph)): p[y:y + max(1, int(1.2 * U))] *= 0.88
    return np.dstack([p, np.ones((ph, pw), np.float32)]).astype(np.float32)


RANKS = ["NOVICE", "MINERVAL", "ILLUMINATUS MINOR", "HIGHER DEGREES"]


def sG(t):  # 28.3 - 33.0: REF02 vault-style isometric layers rising (the ranks)
    u = prog(t, 28.2, 33.2, lambda u: u)
    bp = cover(1 - MERIAN, 1.5, 0.05, 0.1) * 0.18 + 0.03
    f = bp * np.float32([0.85, 0.9, 1.0])
    yy, xx = _grid()
    for gx in np.arange(0, 1, 0.05): f[:, int(gx * W):int(gx * W) + 1] += 0.025
    for gy in np.arange(0, 1, 0.0889): f[int(gy * H):int(gy * H) + 1] += 0.025
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    cx, base = W * 0.5, H * 0.80
    t_r = [WT("recruits") + 0.1 + i * 0.55 for i in range(4)]
    for i, name in enumerate(RANKS):
        k = prog(t, t_r[i], t_r[i] + 0.5, back)
        if k <= 0: continue
        wd = W * (0.30 - 0.055 * i); dp = wd * 0.5; thick = H * 0.045
        y = base - i * H * 0.11 - (1 - k) * 60 * U
        top = [(cx, y - dp * 0.5), (cx + wd, y), (cx, y + dp * 0.5), (cx - wd, y)]
        red = i == 3 or (t > WT("moved") and abs((t - WT("moved")) * 1.6 - i) < 0.6)
        col = (0.78, 0.1, 0.1) if red else (0.86, 0.86, 0.84)
        # sides
        c.set_source_rgba(col[0] * 0.45, col[1] * 0.45, col[2] * 0.45, k)
        c.move_to(*top[3]); c.line_to(*top[2]); c.line_to(top[2][0], top[2][1] + thick); c.line_to(top[3][0], top[3][1] + thick); c.close_path(); c.fill()
        c.set_source_rgba(col[0] * 0.3, col[1] * 0.3, col[2] * 0.3, k)
        c.move_to(*top[2]); c.line_to(*top[1]); c.line_to(top[1][0], top[1][1] + thick); c.line_to(top[2][0], top[2][1] + thick); c.close_path(); c.fill()
        c.set_source_rgba(*col, 0.92 * k); c.move_to(*top[0]); [c.line_to(*p) for p in top[1:]]; c.close_path(); c.fill()
        c.set_source_rgba(1, 1, 1, 0.5 * k); c.set_line_width(1.5 * U); c.move_to(*top[0]); [c.line_to(*p) for p in top[1:]]; c.close_path(); c.stroke()
    lay = X.surf_arr(s, W, H)
    gl = cv2.GaussianBlur(lay, (0, 0), 18 * U) * 0.35
    f = K.over(f + gl[..., :3] * np.float32([1, 0.3, 0.3]), lay)
    for i, name in enumerate(RANKS):
        k = prog(t, t_r[i] + 0.25, t_r[i] + 0.6)
        if k > 0:
            y = base - i * H * 0.11
            f = X.leader(f, 0.5 + (0.30 - 0.055 * i) * 0.62, y / H, 0.72 if i % 2 == 0 else 0.70, y / H - 0.05, name.title(), t, t_r[i] + 0.25, 34, side="right")
    if t >= WT("ranks") + 0.4:
        tex = cv2.resize(cover(MERIAN, 2.0, 0.2, 0.0), (W, H))
        sp = X.textured_word("SECRET RANKS", W * 0.8, np.clip(tex * 1.25, 0, 1))
        s_, a = K.slam(t, WT("ranks") + 0.4, 0.18, 1.25)
        blit(f, K.shadow_of(sp, 16 * U, 0.9), W / 2, H * 0.17 + 8 * U, s_, 0, a)
        blit(f, sp, W / 2, H * 0.17, s_, 0, a)
        fl = 1 - prog(t, WT("ranks") + 0.4, WT("ranks") + 0.65)
        f = f + fl * 0.5
    return vig(f, 0.5)


def cam_europe(t):
    u = prog(t, 32.6, 38.6, lambda u: u)
    return mcam(lerp(11.8, 11.0, u), lerp(49.6, 48.9, u), llerp(5.7, 5.2, smooth(u)), lerp(-5, -1, u), lerp(36, 32, u))


def sH(t):  # 33.0 - 38.2: REF01 lodges spreading + stat card
    cam = cam_europe(t)
    f = map_frame(cam)
    for i, (lo, la) in enumerate(GERMAN):
        dd = math.hypot(lo - ING[0], la - ING[1]); t0 = 33.3 + dd * 0.32 + (i * 0.37 % 0.3)
        x, y = proj(cam, lo, la)
        dot(f, x, y, prog(t, t0, t0 + 0.3), 6.0 if i else 9, i == 0, (t - t0) * 0.6 if i % 4 == 0 else None)
    k = prog(t, WT("thousands") - 0.05, WT("thousands") + 0.5, eo)
    if k > 0:
        n = int(round(2000 * eo(prog(t, WT("thousands"), WT("thousands") + 1.1, lambda u: u)) / 10) * 10)
        f = M.stat_card(f, 0.76, 0.28, f"{n:,}+", "MEMBERS · EST. 2,000-4,000", k, -12, -3, scale=1.0)
    for i, (w_, t0) in enumerate([("NOBLES", WT("nobles")), ("OFFICIALS", WT("officials"))]):
        if t >= t0: f = M.stat_card(f, 0.22, 0.62 + 0.17 * i, w_, "AMONG THE MEMBERS", prog(t, t0, t0 + 0.45, eo), 12, 2, scale=0.7)
    return vig(map_credit(f), 0.3)


def table_prints(f, items, t):
    for (img, x, y, sc, rx, ry, rz, t0, kw) in items:
        if t < t0: continue
        k = prog(t, t0, t0 + 0.45, back)
        X.card3d(f, img, x, y + 0.04 * (1 - k), sc * (1 + 0.18 * (1 - k)), rx, ry, rz + 4 * (1 - eo(prog(t, t0, t0 + 0.45))), min(1, (t - t0) * 6), 0.8, (14 + 30 * (1 - k), 22 + 40 * (1 - k)))
    return f


@functools.lru_cache(16)
def P(name, width, bw=True, polaroid=False, seed=0):
    src = {"goethe": GOETHE_IMG, "knigge": OPT.get("knigge"), "barr": BARR, "rob": ROB, "pyr": PYR, "emblem": EMBLEM, "weis": K.load(ARC("weishaupt.jpg"))[120:2080, 60:1940],
           "merian": K.load(ARC("ingolstadt_1632.jpg")) if EX("ingolstadt_1632.jpg") else MERIAN, "karl": KARL_IMG, "bast": BAST,
           "barrp": OPT.get("barruel_portrait"), "robp": OPT.get("robison_portrait"), "lodge": OPT.get("lodge"), "schr": OPT.get("originalschriften")}[name]
    if src is None: return None
    return X.print_card(src, int(width * U), 0.035, bw, seed=seed, polaroid=polaroid)


def sI(t):  # 38.2 - 41.0: REF03 warm table: Goethe print + others; 'reportedly'
    u = prog(t, 38.0, 41.2, lambda u: u)
    f = warm_table(t, llerp(1.0, 1.08, u), 0.0, 0.0, -2)
    items = []
    if P("knigge", 420) is not None: items.append((P("knigge", 420, seed=2), 0.17, 0.38, 1.0, 14, 8, -9, 38.15, 0))
    items.append((P("merian", 620, seed=3), 0.83, 0.33, 1.0, 16, -10, 7, 38.25, 0))
    items.append((P("goethe", 640, seed=1), 0.5, 0.47, 1.0, 12, 0, -3, 38.35, 0))
    f = table_prints(f, items, t)
    f = X.put_tag(f, "reportedly", 0.62, 0.20, t, WT("reportedly"), 40)
    f = X.put_banner(f, "Johann Wolfgang von Goethe", 0.5, 0.88, t, WT("poet") - 0.1, 50)
    return vig(f, 0.4)


def sJ(t):  # 41.0 - 45.0: REF03 evidence board: the eye-pyramid myth vs the real owl emblem
    u = prog(t, 40.9, 45.2, lambda u: u)
    f = cover(cork(), llerp(1.0, 1.07, u)) * 0.95
    yy, xx = _grid(); f = f * (0.35 + 0.85 * np.exp(-(((xx - 0.5) / 0.5) ** 2 + ((yy - 0.45) / 0.5) ** 2)))[..., None]
    swap = prog(t, PT("it was the owl", 43.0)[0] - 0.1, WT("owl") + 0.1, eo)
    center = (0.5 * W, 0.47 * H)
    ring = [(0.16, 0.25, "weis"), (0.84, 0.24, "merian"), (0.15, 0.74, "knigge"), (0.86, 0.72, "goethe"), (0.30, 0.86, "karl")]
    ends = []
    for i, (x, y, nm) in enumerate(ring):
        p = P(nm, 250, polaroid=True, seed=10 + i)
        if p is None: continue
        t0 = 41.05 + i * 0.12
        if t > t0:
            X.card3d(f, p, x, y, 1.0 + 0.1 * (1 - prog(t, t0, t0 + 0.3, eo)), 0, 0, (-1) ** i * 6, prog(t, t0, t0 + 0.2), 0.7, (8, 12))
            f = pin(f, x * W, (y - 0.13) * H); ends.append((x * W, (y - 0.13) * H))
    f = strings(f, center, ends, prog(t, 41.5, 42.6, lambda u: u))
    pyr = P("pyr", 470, polaroid=True, seed=21); emb = P("emblem", 470, polaroid=True, seed=22)
    X.card3d(f, pyr, 0.5 - 0.6 * swap, 0.5, 1.0, 0, 0, -3 - 10 * swap, prog(t, 41.2, 41.4), 0.8, (10, 14))
    if swap > 0: X.card3d(f, emb, 0.5 + 0.6 * (1 - swap), 0.5, 1.0, 0, 0, 3, 1, 0.8, (10, 14))
    f = pin(f, center[0], center[1] - 0.2 * H)
    eye = WT("eye")
    if swap < 1:
        f = qmark(f, 0.62, 0.30, t, eye, 160); f = qmark(f, 0.36, 0.66, t, eye + 0.25, 120)
        if t > WT("pyramid"): f = X.censor_bar(f, 0.5 - 0.6 * swap, 0.40, 0.2, 0.06, prog(t, WT("pyramid"), WT("pyramid") + 0.25))
        f = X.put_tag(f, "myth", 0.5 - 0.6 * swap, 0.81, t, WT("pyramid") + 0.15, 44)
    if swap > 0.5:
        f = X.put_tag(f, "the real symbol", 0.5, 0.83, t, WT("owl") + 0.05, 44)
        f = small_credit(f, "Emblem of the Bavarian Illuminati (public domain) · $1 reverse (US Gov.)", 1)
    return vig(f, 0.35)


def giant_scene(t, word, tex, t0, owl=True, seed=1, word_y=0.42, owl_y=0.56, owl_spr=None, red_amt=0.9, embers=1.0):
    f = np.zeros((H, W, 3), np.float32) + np.float32([0.05, 0.01, 0.01])
    f = f + K.smoke(t, seed, (6, -18), 0.7)[..., None] * np.float32([0.35, 0.06, 0.05]) * red_amt
    f = f + X.red_leak(t, seed, 0.35)
    if t >= t0:
        sp = X.textured_word(word, W * 0.97, tex, "Anton", (1.0, 0.85, 0.85), 1.15)
        k = prog(t, t0, t0 + 0.18, eo)
        blit(f, sp, W / 2, H * word_y, (1.25 - 0.25 * k) * (1 + 0.02 * (t - t0)), 0, k)
    if owl:
        o = owl_spr if owl_spr is not None else OWL60
        blit(f, K.shadow_of(o, 30 * U, 0.85), W / 2, H * owl_y + 20 * U, 1 + 0.02 * t % 1, 0, 1)
        blit(f, o, W / 2, H * owl_y, 1, 0, 1)
    f = f + X.Embers(140, seed + 3, (0, 1, 0.5, 1.1)).render(t, embers)
    return vig(f, 0.4)


@functools.lru_cache(8)
def fire_tex(seed):
    n = K.fbm(seed, W // 2, H // 2, base=6, octaves=6); n = cv2.resize(n, (W, H))
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    v = np.clip(n * 1.3 - 0.2 + yy * 0.4, 0, 1)
    return np.dstack([0.55 + 0.45 * v, 0.06 + 0.35 * v ** 2, 0.05 + 0.1 * v ** 3]).astype(np.float32)


def sK(t):  # 45.0 - 47.9: owl of Minerva hero (REF03 FEARED style)
    f = giant_scene(t, "MINERVA", fire_tex(3), 45.05, True, 4)
    f = X.serif_line(f, "the goddess of wisdom".split(), t, 0.5, 0.9, 58, PT("the goddess of wisdom", 46.0), align="center")
    return f


def sL(t):  # 47.9 - 55.4: 1785, Karl Theodor, BANNED, collapse (burn)
    u = prog(t, 47.9, 55.5, lambda u: u)
    f = np.zeros((H, W, 3), np.float32) + 0.025
    paper = cover(PAPER, 1.3) * 0.16
    f = f + paper * np.float32([1.0, 0.9, 0.8])
    if EX("originalschriften.jpg"):
        doc = cover(gray(OPT["originalschriften"], 1.2), 1.0, -0.22, 0.05) * 0.35; f = np.maximum(f, doc)
    y85 = lerp(0.45, 0.16, prog(t, 49.8, 50.4, eo)); px85 = lerp(300, 130, prog(t, 49.8, 50.4, eo))
    x85 = lerp(0.5, 0.28, prog(t, 49.8, 50.4, eo))
    f = X.glow_type(f, "1785", x85, y85, t, WT("1785") - 0.05, px85, cps=9)
    if t > 49.9:
        m = X.brush_mask(prog(t, 49.9, 50.8, lambda u: u), 31, 0.68, 0.5, 0.17, 0.42, angle=-15)
        f = X.paint(f, m)
        k = prog(t, 49.95, 50.4, eo)
        blit(f, K.shadow_of(KARL_CUT, 22 * U, 0.6), lerp(0.76, 0.68, k) * W + 14 * U, H * 0.53 + 10 * U, 1, 0, k)
        blit(f, KARL_CUT, lerp(0.76, 0.68, k) * W, H * 0.53, 1, 0, k)
        f = X.put_banner(f, "Karl Theodor, Elector of Bavaria", 0.68, 0.91, t, WT("bavarian") + 0.1, 44)
    b = WT("banned")
    f = X.handwrite(f, "BANNED", 0.29, 0.5, t, b - 0.1, 0.55, 170, rot=-6, thick=4)
    f = X.circle_draw(f, 0.29, 0.5, 0.2, 0.13, prog(t, b + 0.4, b + 1.0), rot=-6, width=9)
    f = X.serif_line(f, "Edicts of 22 June 1784 and 2 March 1785".split(), t, 0.05, 0.75, 34, [51.9 + 0.06 * i for i in range(9)], color=(0.85, 0.83, 0.8))
    f = small_credit(f, "Karl Theodor by Pompeo Batoni (public domain)", prog(t, 50.5, 51.0))
    return vig(f, 0.45)


def sM(t):  # 55.4 - 57.85: torn black frame, red splatter, smoking question mark
    u = prog(t, 55.3, 58.0, lambda u: u)
    inner = cover(K.gray_tone(K.load(ARC("weishaupt.jpg"))[150:1500, 250:1750], (1, 1, 1), 1.1, 0.55), llerp(1.2, 1.3, u), 0, 0.05, 0, 0.5, 0.4)
    inner = inner + K.smoke(t, 9, (4, -40), 0.4)[..., None] * 0.25
    q = text("?", SERIF, 420 * U, WHITE)
    a = prog(t, WT("something") - 0.2, WT("something") + 0.3)
    blit(inner, K.shadow_of(q, 20 * U, 0.8), W * 0.5, H * 0.5, 1, 0, a)
    blit(inner, q, W * 0.5, H * 0.5, 1 + 0.03 * u, 0, a)
    f = X.torn_frame(inner, prog(t, 55.3, 55.7), 7, 0.5, 0.5, 0.34, 0.36)
    return f * prog(t, 55.25, 55.8)


def cam_paris(t):
    u = prog(t, 57.85, 59.6, K.settle); v = prog(t, 59.6, 62.0, lambda u: u)
    return mcam(lerp(ING[0] - 1.5, PARIS[0] + 2.2, u), lerp(ING[1] - 0.6, PARIS[1] - 0.4, u), llerp(6.6, 6.2, u) * (1 + 0.03 * v), lerp(-6, 3, u), lerp(40, 38, u))


def sN(t):  # 57.85 - 61.65: map flight to Paris, 1789, Bastille in a brush window
    cam = cam_paris(t)
    f = map_frame(cam) * prog(t, 57.7, 58.2)
    xi, yi = proj(cam, *ING); dot(f, xi, yi, 0.6, 7)
    f = M.route(f, cam, [ING, PARIS], prog(t, 58.1, 59.4, smooth), color=(0.92, 0.22, 0.2), width=4.0, dashed=(14, 10), curve=-0.25)
    f = M.highlight(f, cam, "France", t, WT("french") - 0.08, label_text="France", label_at=(1.6, 46.4))
    x, y = proj(cam, *PARIS); dot(f, x, y, prog(t, 59.35, 59.7, eo), 10, True, (t - 59.35) * 0.8 if t > 59.35 else None)
    yy, _ = _grid(); f = f * (1 - 0.5 * np.exp(-((yy - 0.18) / 0.15) ** 2))[..., None]
    f = X.glow_type(f, "1789", 0.5, 0.17, t, WT("1789") - 0.05, 170, cps=9)
    f = X.glow_type(f, "THE FRENCH REVOLUTION", 0.5, 0.31, t, WT("french") - 0.05, 60, family="Fjalla One", cps=30, glow_k=0.35)
    bast = red_tint(cover(BAST, 1.05, 0.0, 0.05), 0.55)
    f = window(f, bast, prog(t, WT("began") + 0.1, WT("began") + 1.0, lambda u: u), 41, 0.72, 0.62, 0.22, 0.28, n=8, angle=-12)
    f = small_credit(f, "Prise de la Bastille, J.-P. Houel, 1789 (public domain)", prog(t, 60.4, 60.8))
    return vig(map_credit(f, 1 - prog(t, 60.2, 60.6)), 0.35)


def sO(t):  # 61.65 - 68.2: REF03 table with the two books; kinetic line; 'no real evidence'
    u = prog(t, 61.5, 68.4, lambda u: u)
    f = warm_table(t, llerp(1.0, 1.07, u), 0, 0, 2)
    items = [(P("barr", 400, bw=False, seed=4), 0.31, 0.50, 1.0, 14, 8, -6, WT("two") - 0.1, 0),
             (P("rob", 400, bw=False, seed=5), 0.69, 0.52, 1.0, 14, -8, 5, WT("books") - 0.1, 0)]
    if P("barrp", 230) is not None: items.append((P("barrp", 230, seed=6), 0.10, 0.22, 1.0, 10, 0, -8, WT("two") + 0.25, 0))
    if P("robp", 230) is not None: items.append((P("robp", 230, seed=7), 0.90, 0.24, 1.0, 10, 0, 8, WT("books") + 0.25, 0))
    f = table_prints(f, items, t)
    f = X.put_banner(f, "Abbé Barruel · 1797", 0.30, 0.88, t, WT("books") + 0.2, 40, rot=-2)
    f = X.put_banner(f, "John Robison · 1797", 0.70, 0.90, t, WT("books") + 0.5, 40, rot=1.5)
    f = X.serif_line(f, "claimed the Illuminati had secretly caused it".split(), t, 0.5, 0.09, 54, PT("claimed the Illuminati had secretly caused it", 63.5), align="center")
    nr = WT("no", 1)
    if t > nr:
        m = X.brush_mask(prog(t, nr, nr + 0.6, lambda u: u), 51, 0.5, 0.50, 0.40, 0.035, n=2, angle=-4, width=1.2)
        f = X.paint(f, m, X.RED_B)
        f = X.put_tag(f, "no real evidence", 0.5, 0.63, t, nr + 0.35, 52)
    f = small_credit(f, "Barruel, Memoires (1803 Hamburg ed.) · Robison, Proofs of a Conspiracy (1797) · public domain", prog(t, 63.5, 64.0))
    return vig(f, 0.4)


def cam_world2(t):
    u = prog(t, 68.0, 72.8, lambda u: u)
    return mcam(lerp(25, 5, u), lerp(30, 34, u), llerp(3.15, 2.95, u), lerp(3, -2, u), lerp(22, 16, u))


def sP(t):  # 68.2 - 72.6: blamed for everything (REF01 world)
    cam = cam_world2(t)
    f = map_frame(cam)
    for rep in range(3):
        for i, (lo, la) in enumerate(WORLD):
            t0 = 68.4 + rep * 0.9 + (i * 0.6180339 + rep * 0.31) % 1.0 * 1.6
            x, y = proj(cam, lo + rep * 3.7 * math.sin(i), la + rep * 2.9 * math.cos(i * 1.7))
            if -40 < x < W + 40 and -40 < y < H + 40: dot(f, x, y, prog(t, t0, t0 + 0.25), 5.0, False, (t - t0) * 0.6 if (i + rep) % 5 == 0 else None)
    yy, _ = _grid(); f = f * (1 - 0.5 * np.exp(-((yy - 0.2) / 0.16) ** 2))[..., None]
    f = X.glow_type(f, "BLAMED FOR ALMOST EVERYTHING", 0.5, 0.2, t, WT("blamed") - 0.05, 110, cps=24)
    return vig(map_credit(f), 0.3)


def sQ(t):  # 72.6 - 75.9: FEARED -> ORDERED style giant words behind the medallion
    if t < WT("assassinations") - 0.05:
        tex = np.clip(cover(gray(BAST, 1.2), 1.0) * 1.3, 0, 1); return giant_scene(t, "REVOLUTIONS", tex, WT("revolutions") - 0.05, True, 6, owl_spr=OWL70, owl_y=0.6)
    if t < WT("music") - 0.15:
        src = OPT.get("lincoln", BAST); tex = np.clip(cover(gray(src, 1.3), 1.2) * 1.3, 0, 1)
        return giant_scene(t, "ASSASSINATIONS", fire_tex(8), WT("assassinations") - 0.05, True, 7, owl_spr=OWL70, owl_y=0.6)
    tex = np.clip(cover(gray(OPT.get("phonograph", BAST), 1.3), 1.0) * 1.3, 0, 1)
    f = giant_scene(t, "THE MUSIC INDUSTRY", tex, WT("music") - 0.15, True, 8, owl_spr=OWL70, owl_y=0.6)
    return f


def lens(f, cx, cy, r, mag=2.2):
    """Magnifying glass with refraction (REF03 55-58s)."""
    x0, y0, x1, y1 = int(max(0, cx - r)), int(max(0, cy - r)), int(min(W, cx + r)), int(min(H, cy + r))
    if x1 <= x0 or y1 <= y0: return f
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = xx - cx, yy - cy; d = np.sqrt(dx * dx + dy * dy) / r
    k = 1 / mag * (1 + 0.25 * d ** 2)
    mx, my = (cx + dx * k).astype(np.float32), (cy + dy * k).astype(np.float32)
    zoomed = cv2.remap(f, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    inside = (d < 1).astype(np.float32)[..., None]
    reg = f[y0:y1, x0:x1]
    reg[:] = reg * (1 - inside) + (zoomed * 1.08 + 0.02) * inside
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    c.set_line_width(r * 0.09); c.set_source_rgba(0.55, 0.38, 0.16, 1); c.arc(cx, cy, r * 1.02, 0, 6.29); c.stroke()
    c.set_line_width(r * 0.025); c.set_source_rgba(0.95, 0.8, 0.45, 0.8); c.arc(cx, cy, r * 0.97, 3.6, 5.2); c.stroke()
    c.set_line_width(r * 0.18); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(0.28, 0.16, 0.08, 1)
    c.move_to(cx + r * 0.75, cy + r * 0.75); c.line_to(cx + r * 1.9, cy + r * 1.9); c.stroke()
    lay = X.surf_arr(s, W, H)
    sh = cv2.GaussianBlur(lay[..., 3], (0, 0), 12 * U); sh = np.roll(np.roll(sh, int(25 * U), 0), int(25 * U), 1)
    f = f * (1 - 0.5 * sh)[..., None]
    return K.over(f, lay)


def sR(t):  # 75.9 - 81.9: dollar on the warm table, magnifying glass finds the eye; Great Seal 1782
    u = prog(t, 75.9, 82.0, lambda u: u)
    f = warm_table(t, llerp(1.0, 1.05, u), 0, 0, 0, 0.95)
    bill = np.dstack([K.gray_tone(DOLLAR, (0.92, 0.98, 0.9), 1.15, 0.92), np.ones(DOLLAR.shape[:2], np.float32)])
    pz = prog(t, 77.6, 80.5, smooth)
    z = llerp(1.55, 2.4, pz); bx, by = lerp(0.5, 0.86, pz), lerp(0.5, 0.62, pz)
    sc = z * W / bill.shape[1] * 0.62
    X.card3d(f, bill, bx, by, sc, 0, 0, -4, 1, 0.7)
    a_ = math.radians(-4); dx, dy = (450 - bill.shape[1] / 2) * sc, (330 - bill.shape[0] / 2) * sc
    eye_x = bx + (dx * math.cos(a_) - dy * math.sin(a_)) / W; eye_y = by + (dx * math.sin(a_) + dy * math.cos(a_)) / H
    k_ = prog(t, 76.1, 77.4, smooth)
    ex, ey = lerp(0.92, eye_x, k_), lerp(0.80, eye_y, k_)
    f = lens(f, ex * W, ey * H, 190 * U, 2.3)
    f = X.put_banner(f, "The Great Seal · 1782", 0.5, 0.86, t, WT("dollar") + 0.1, 50)
    nt = WT("nothing")
    if t > nt:
        f = X.censor_bar(f, ex, ey, 0.13, 0.05, prog(t, nt, nt + 0.25), -4)
        f = X.put_tag(f, "not the Illuminati", ex, ey + 0.2, t, nt + 0.3, 42)
    f = small_credit(f, "US $1 reverse (public domain, US Government) · on the bill since 1935", prog(t, 76.5, 77.0))
    return vig(f, 0.4)


@functools.lru_cache(1)
def wall():
    n = K.fbm(61, W // 3, H // 3, base=5, octaves=6); n = cv2.resize(n, (W, H))
    sp = (np.random.default_rng(9).random((H, W)) > 0.993).astype(np.float32); sp = cv2.dilate(sp, np.ones((3, 3), np.uint8)); sp = cv2.GaussianBlur(sp, (0, 0), 1.2)
    base = np.float32([0.62, 0.66, 0.70])[None, None] * (0.75 + 0.4 * n[..., None]) - sp[..., None] * 0.35
    yy, xx = _grid(); v = 0.45 + 0.75 * np.exp(-(((xx - 0.5) / 0.55) ** 2 + ((yy - 0.45) / 0.6) ** 2))
    return np.clip(base * v[..., None], 0, 1).astype(np.float32)


def sS(t):  # 81.9 - 85.25: REF02 wall handwriting inside a red dashed frame
    u = prog(t, 81.8, 85.5, lambda u: u)
    f = cover(wall(), llerp(1.0, 1.05, u))
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    c.set_source_rgba(0.75, 0.12, 0.14, 0.75); c.set_line_width(5 * U); c.set_dash([26 * U, 14 * U])
    c.rectangle(W * 0.1, H * 0.12, W * 0.8, H * 0.68); c.stroke()
    f = K.over(f, X.surf_arr(s, W, H))
    ink = (0.06, 0.07, 0.08)
    f = X.handwrite(f, "NO CREDIBLE", 0.5, 0.34, t, WT("no", 2) - 0.05, 0.75, 170, ink, rot=-1, thick=4)
    f = X.handwrite(f, "EVIDENCE", 0.5, 0.58, t, WT("evidence", 2) - 0.05, 0.6, 170, ink, rot=1, thick=4)
    f = X.serif_line(f, "that the original order survived".split(), t, 0.5, 0.9, 44, [PT("the", 83.0)[0] - 0.15] + PT("the original order survived", 83.0), color=(0.1, 0.1, 0.1), align="center", shadow=False)
    return vig(f, 0.45)


def sT(t):  # 85.25 - 90.95: THE IDEA behind the medallion; the medallion burns away
    f = giant_scene(t, "THE IDEA", fire_tex(12), WT("idea") - 0.05, False, 9, word_y=0.40)
    burn = prog(t, 87.8, 90.8, lambda u: u)
    o = OWL60.copy()
    if burn > 0:
        h, w = o.shape[:2]; n = K.fbm(33, max(8, w // 4), max(8, h // 4), base=5, octaves=5); n = cv2.resize(n, (w, h))
        th = burn * 1.15; keep = np.clip((n - th) / 0.02, 0, 1); rim = np.clip(1 - np.abs(n - th) / 0.03, 0, 1) * o[..., 3]
        o = o * keep[..., None]; o[..., :3] += rim[..., None] * np.float32([1.0, 0.5, 0.12]) * 1.3; o[..., 3] = np.maximum(o[..., 3], rim * 0.9)
    blit(f, K.shadow_of(OWL60, 30 * U, 0.85 * (1 - burn)), W / 2, H * 0.6 + 20 * U, 1, 0, 1)
    blit(f, o, W / 2, H * 0.6, 1 + 0.01 * (t - 85), 0, prog(t, 85.2, 85.6))
    f = f + X.Embers(200, 17, (0.3, 0.7, 0.4, 1.0), (0.05, 0.16)).render(t, 1.0 + 1.5 * burn)
    f = X.serif_line(f, "became more powerful than the society ever was".split(), t, 0.5, 0.92, 48, PT("became more powerful than the society ever was", 86.5), align="center")
    return f


def cam_end(t):
    u = prog(t, 90.9, 98.0, lambda u: u)
    return mcam(lerp(ING[0], 10.0, u), lerp(ING[1] - 1.0, 46.0, u), llerp(6.2, 4.4, eo(u, 2)), lerp(-7, 3, u), lerp(46, 26, u))


def sU(t):  # 90.95 - 98: chapter-card style ending (red tint, glitch serif) over the pulling-out map
    cam = cam_end(t)
    f = red_tint(map_frame(cam), 0.75) * 0.9
    x, y = proj(cam, *ING); dot(f, x, y, 1.0, 10, True, (t - 90.9) * 0.55)
    f = f + X.red_leak(t, 3, 0.25)
    def card(f, line1, line2, t0, t1):
        if t < t0 or t > t1 + 0.4: return f
        a = prog(t, t0, t0 + 0.4) * (1 - prog(t, t1, t1 + 0.4))
        s1 = text(line1, SERIF, 96 * U, (0.95, 0.42, 0.45), vtrim=False)
        s2 = text(line2, SERIF, 96 * U, (0.93, 0.90, 0.90), vtrim=False) if line2 else None
        lay = np.zeros((H, W, 3), np.float32) + 0
        g = f.copy()
        blit(g, K.shadow_of(s1, 12 * U, 0.9), W / 2, H * 0.40, 1, 0, a); blit(g, s1, W / 2, H * 0.40, 1, 0, a)
        if s2 is not None: blit(g, K.shadow_of(s2, 12 * U, 0.9), W / 2, H * 0.54, 1, 0, a); blit(g, s2, W / 2, H * 0.54, 1, 0, a)
        return X.chapter_glitch(g, t, max(1 - prog(t, t0, t0 + 0.5), prog(t, t1, t1 + 0.4)) * 1.0 + 0.08)
    f = card(f, "So... did it really", "disappear?", WT("so", 2) - 0.1, WT("or", 1) - 0.25)
    f = card(f, "Or did it become a story", "we can't stop telling?", WT("or", 1) - 0.05, 97.0)
    sl = (np.arange(H) % max(2, int(3 * U)) == 0).astype(np.float32)[:, None, None] * 0.08
    f = f * (1 - sl)
    return vig(f, 0.5) * (1 - prog(t, 96.9, 97.9, smooth))


# ================================================================ edit
SEG = [(0.0, sA), (3.8, sBC), (11.6, sD), (16.6, sE), (23.0, sF), (28.3, sG), (33.0, sH), (38.2, sI), (41.0, sJ), (45.0, sK),
       (47.9, sL), (55.4, sM), (57.85, sN), (61.65, sO), (68.2, sP), (72.6, sQ), (75.9, sR), (81.9, sS), (85.25, sT), (90.95, sU)]
TR = {3.8: ("flash", 0.3), 11.6: ("ink", 0.7, 5, -35), 16.6: ("cut",), 23.0: ("blur", 0.4), 28.3: ("flash", 0.35), 33.0: ("dip", 0.5),
      38.2: ("push", 0.45), 41.0: ("blur", 0.4), 45.0: ("burn", 0.7, 11), 47.9: ("cut",), 55.4: ("burn", 1.8, 13), 57.85: ("dip", 0.45),
      61.65: ("ink", 0.6, 6, -20), 68.2: ("blur", 0.4), 72.6: ("flash", 0.3), 75.9: ("burn", 0.8, 15), 81.9: ("flash", 0.35),
      85.25: ("blur", 0.5), 90.95: ("burn", 1.0, 19)}


def blend(tr, a, b, k, t):
    kind = tr[0]
    if kind == "ink": return K.ink_transition(a, b, k, tr[2], tr[3])
    if kind == "burn": return X.burn(a, b, k, tr[2])
    if kind == "dip": return a * clamp(1 - k * 2) ** 1.5 + b * clamp(k * 2 - 1) ** 1.5
    if kind == "flash":  # REF02 flash dissolve
        m = smooth(k); fl = math.sin(math.pi * k) ** 2 * 0.9
        return np.clip(a * (1 - m) + b * m + fl, 0, 1)
    if kind == "blur":  # REF02 blurred dissolve
        m = smooth(k); s = math.sin(math.pi * k) * 18 * U
        out = a * (1 - m) + b * m
        return cv2.GaussianBlur(out, (0, 0), s) if s > 0.5 else out
    if kind == "push":  # REF03 push-through
        m = smooth(k); za = 1 + 0.25 * m; zb = 1.25 - 0.25 * m
        aa = K.place(a, za, 0, 0, size=(W, H)); bb = K.place(b, zb, 0, 0, size=(W, H))
        out = aa * (1 - m) + bb * m; s = math.sin(math.pi * k) * 10 * U
        return cv2.GaussianBlur(out, (0, 0), s) if s > 0.5 else out
    return b


def raw(t):
    idx = max(i for i, (t0, _) in enumerate(SEG) if t >= t0)
    t0, fn = SEG[idx]
    if idx + 1 < len(SEG):
        tn = SEG[idx + 1][0]; tr = TR.get(tn)
        if tr and len(tr) > 1 and t >= tn - tr[1] / 2:
            return blend(tr, fn(t), SEG[idx + 1][1](t), (t - (tn - tr[1] / 2)) / tr[1], t)
    tr = TR.get(t0)
    if tr and len(tr) > 1 and idx > 0 and t < t0 + tr[1] / 2:
        return blend(tr, SEG[idx - 1][1](t), fn(t), (t - (t0 - tr[1] / 2)) / tr[1], t)
    return fn(t)


def frame(i):
    t = i / FPS
    f = raw(t)
    f = K.post(f, t, vig=0.15, grain=0.035)
    return f


def _work(i): return i, K.to8(frame(i)).tobytes()


def render(out, t0=0.0, t1=DUR, workers=4, crf=18):
    import multiprocessing as mp
    frames = list(range(int(round(t0 * FPS)), int(round(t1 * FPS))))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "slow" if K.SC >= 1 else "veryfast", "-crf", str(crf), "-profile:v", "high", "-pix_fmt", "yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart", out]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE); st = time.time()
    with mp.get_context("fork").Pool(workers, maxtasksperchild=15) as pool:
        for n, (i, buf) in enumerate(pool.imap(_work, frames, chunksize=2)):
            enc.stdin.write(buf)
            if n % 60 == 0: print(f"{n}/{len(frames)} {time.time() - st:.0f}s", flush=True)
    enc.stdin.close(); enc.wait(); print("wrote", out, f"{time.time() - st:.0f}s")


if __name__ == "__main__":
    if sys.argv[1] == "stills":
        od = os.environ.get("STILLS", os.path.join(K.ROOT, "renders", "stills3")); os.makedirs(od, exist_ok=True)
        for a in sys.argv[2:]:
            t = float(a); cv2.imwrite(os.path.join(od, f"t{t:06.2f}.jpg"), K.to8(frame(int(round(t * FPS))))[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
            print("still", t, flush=True)
    else:
        t0 = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0; t1 = float(sys.argv[4]) if len(sys.argv) > 4 else DUR
        render(sys.argv[2], t0, t1)

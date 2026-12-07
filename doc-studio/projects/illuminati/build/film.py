"""THE ILLUMINATI — 9:16 documentary short (REF03 documentary style + REF01 maps).
Usage: python film.py stills 10.0 20.5 ...   |   python film.py render out.mp4 [t0 t1]
PREVIEW=0.5 for 540x960 previews."""
import os, sys, math, json, functools, time, subprocess, numpy as np, cv2, cairo
sys.path.insert(0, os.path.dirname(__file__))
import kit as K
from kit import W, H, U, FPS, A, RED, RED_L, OFF, clamp, prog, smooth, eo, ei, back, settle, lerp, llerp, env, blit, text, banner, stamp

sys.path.insert(0, os.path.abspath(os.path.join(K.ROOT, "..", "..", "scripts", "maps")))
import mapcam as M
os.environ.update(FULL_W=str(W), FULL_H=str(H), RENDER_SCALE="1")
sys.path.insert(0, os.path.abspath(os.path.join(K.ROOT, "..", "..", "..", "cinematic-storytelling", "src")))
from engine.parallax import DepthScene, load_depth

DUR = 98.0
NAR = os.path.join(K.ROOT, "narration")
WORDS = json.load(open(os.path.join(NAR, "narration_words.json")))

# ================================================================ assets (loaded before forking)
ARC = lambda f: A("archival", f)


def key_owl():
    im = cv2.imread(A("generated", "IL_A01_owl_medallion.png"))[..., ::-1].astype(np.float32) / 255
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    d = g - np.maximum(r, b)
    a = np.clip(1 - (d - 0.10) / 0.22, 0, 1)
    a = cv2.erode(a, np.ones((3, 3), np.uint8)); a = cv2.GaussianBlur(a, (0, 0), 0.8)
    g2 = np.minimum(g, np.maximum(r, b) * 1.02)
    rgb = np.dstack([r, g2, b])
    ys, xs = np.nonzero(a > 0.05)
    sl = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    rgb, a = rgb[sl], a[sl]
    return np.dstack([rgb * a[..., None], a]).astype(np.float32)


OWL = key_owl()
OWL_W = lambda frac: cv2.resize(OWL, (int(W * frac), int(W * frac * OWL.shape[0] / OWL.shape[1])), interpolation=cv2.INTER_AREA)
OWL62 = OWL_W(0.66)
OWL50 = OWL_W(0.52)

WALNUT = K.load(A("textures", "black_walnut_veneer_02_diff_4k.jpg"), maxside=int(H * 1.5))
WALNUT = np.clip(K.desat(WALNUT, 0.6) * np.float32([0.95, 0.80, 0.66]) * 0.62, 0, 1) ** 1.15
PLANKS = K.load(A("textures", "dark_wooden_planks_diff_4k.jpg"), maxside=int(H * 1.5))
PLANKS = np.clip(K.desat(PLANKS, 0.45) * np.float32([0.9, 0.82, 0.72]) * 0.55, 0, 1) ** 1.2

CW = lambda frac: int(W * frac)
WEIS = K.photo_card(K.load(ARC("weishaupt.jpg"))[120:2080, 60:1940], CW(0.70), seed=1)
GOETHE = K.photo_card(K.load(ARC("goethe.jpg")), CW(0.62), seed=2, color=True)
KARL = K.photo_card(K.load(ARC("karl_theodor.jpg"))[60:1700, 60:1220], CW(0.62), seed=3, color=True)
BAST = K.photo_card(K.load(ARC("bastille.jpg"))[30:1380, 20:1900], CW(0.90), seed=4, color=True)
BARR = K.photo_card(K.load(ARC("barruel.png"))[40:2130, 30:1250], CW(0.42), border=0.03, seed=5, color=True, aged=0.15)
ROB = K.photo_card(K.load(ARC("robison_p7.jpg"))[30:2110, 20:1200], CW(0.42), border=0.03, seed=6, color=True, aged=0.15)
_e = K.load(ARC("owl_emblem.jpg")); _e = cv2.resize(_e, (_e.shape[1] * 3, _e.shape[0] * 3), interpolation=cv2.INTER_CUBIC)
_e = cv2.addWeighted(_e, 1.6, cv2.GaussianBlur(_e, (0, 0), 2), -0.6, 0)
EMBLEM = K.photo_card(_e, CW(0.56), seed=8, border=0.06)
_d = K.load(ARC("dollar_reverse.jpg"))
DOLLAR = _d
PYR = K.photo_card(_d[190:640, 205:655], CW(0.62), seed=9, tone=(0.93, 0.98, 0.9), contrast=1.25)

FOREST_RGB = K.load(A("generated", "IL_A02_forest_meeting.png"))
FOREST = DepthScene(FOREST_RGB, load_depth(os.path.abspath(os.path.join(K.ROOT, "..", "..", "..", "cinematic-storytelling", "cache", "depth", "IL_A02_forest_meeting.depth.png"))), n_layers=6)

ING = (11.425, 48.766); PARIS = (2.352, 48.857)
WORLD = [(-74, 40.7), (-118.2, 34), (-87.6, 41.9), (-99.1, 19.4), (-46.6, -23.5), (-58.4, -34.6), (-77, -12), (-74.1, 4.7),
         (-0.1, 51.5), (2.35, 48.86), (13.4, 52.5), (12.5, 41.9), (-3.7, 40.4), (37.6, 55.75), (28.9, 41.0), (31.2, 30.0),
         (3.4, 6.5), (36.8, -1.3), (28.0, -26.2), (18.4, -33.9), (55.3, 25.2), (51.4, 35.7), (72.9, 19.1), (77.2, 28.6),
         (90.4, 23.8), (100.5, 13.75), (106.8, -6.2), (103.8, 1.35), (116.4, 39.9), (121.5, 31.2), (114.2, 22.3), (127.0, 37.5),
         (139.7, 35.7), (151.2, -33.9), (144.9, -37.8), (174.8, -36.8), (-79.4, 43.7), (-123.1, 49.3), (-80.2, 25.8), (-43.2, -22.9),
         (30.5, 50.45), (21.0, 52.2), (18.1, 59.3), (10.75, 59.9), (24.9, 60.2), (-6.3, 53.35), (4.9, 52.4), (16.4, 48.2),
         (44.4, 33.3), (46.7, 24.7), (67.0, 24.9), (69.3, 41.3), (-90.5, 14.6), (-82.4, 23.1), (-66.9, 10.5), (-70.6, -33.4),
         (7.5, 9.05), (38.7, 9.0), (47.5, -18.9), (32.6, 0.35), (80.3, 13.1), (85.3, 27.7), (120.98, 14.6), (-157.9, 21.3)]
GERMAN = [ING, (11.18, 48.89), (11.58, 48.14), (11.75, 48.40), (10.90, 48.37), (12.10, 49.01), (11.08, 49.45), (13.04, 47.80),
          (9.93, 49.79), (8.47, 49.49), (8.67, 49.40), (8.27, 50.0), (8.68, 50.11), (11.40, 47.27), (16.37, 48.21), (14.42, 50.09),
          (11.33, 50.98), (10.70, 50.95), (9.48, 51.31), (9.93, 51.54), (7.10, 50.73), (9.73, 52.37), (10.52, 52.27), (15.44, 47.07),
          (7.75, 48.58), (12.37, 51.34), (13.74, 51.05)]


# ================================================================ map helpers
def mcam(lon, lat, z, roll=0.0, pitch=0.0): return M.Cam(lon, lat, z, roll, pitch, W, H)


def proj(cam, lon, lat):
    x, y = cam.project(*[np.array([v]) for v in M.merc(lon, lat)]); return float(x[0]), float(y[0])


@functools.lru_cache(8)
def _dot(r, color, ring):
    s = int(r * 8) | 1; c = s // 2; a = np.zeros((s, s), np.float32)
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32); d = np.hypot(xx - c, yy - c)
    core = np.clip(r - d + 0.5, 0, 1); gl = np.exp(-(d / (r * 1.8)) ** 2) * 0.55
    rgb = np.float32(color)[None, None] * (core + gl)[..., None] + core[..., None] * 0.25
    al = np.clip(core + gl, 0, 1)
    if ring:
        rr = np.clip(1 - np.abs(d - r * 1.55) / (r * 0.22), 0, 1); rgb = rgb * (1 - rr[..., None]) + rr[..., None] * np.float32(OFF); al = np.maximum(al, rr)
    return np.dstack([rgb, al]).astype(np.float32)


def dot(f, x, y, k, r=7.0, color=RED_L, ring=False, pulse=None):
    if k <= 0: return f
    sc, _ = (1 + 0.8 * (1 - eo(k)), 0)
    blit(f, _dot(r * U, color, ring), x, y, sc, 0, min(1, k * 2))
    if pulse is not None:  # expanding ring
        p = pulse % 1.0; rr = r * U * (1.5 + 7 * p)
        g = np.zeros((int(rr * 2 + 8),) * 2, np.float32); cc = g.shape[0] // 2
        cv2.circle(g, (cc, cc), int(rr), 1.0, max(1, int(2 * U)), cv2.LINE_AA)
        blit(f, np.dstack([g[..., None] * np.float32(RED_L), g]), x, y, 1, 0, (1 - p) * 0.8 * min(1, k))
    return f


def pin_label(f, x, y, txt, sub, k):
    if k <= 0: return f
    t1 = text(txt, "Barlow Condensed", 46 * U, OFF, True, False, 0.08)
    blit(f, K.shadow_of(t1, 6 * U, 0.9), x, y - 44 * U, 1, 0, k, (0.5, 1.0), K.wipe_mask(eo(k)))
    blit(f, t1, x, y - 44 * U, 1, 0, k, (0.5, 1.0), K.wipe_mask(eo(k)))
    if sub:
        t2 = text(sub, "Playfair Display", 30 * U, (0.85, 0.82, 0.76), False, True)
        blit(f, K.shadow_of(t2, 5 * U, 0.9), x, y + 34 * U, 1, 0, k, (0.5, 0.0))
        blit(f, t2, x, y + 34 * U, 1, 0, k, (0.5, 0.0))
    return f


def map_frame(cam, t, dim=1.0):
    f = M.render_base(cam).astype(np.float32)
    yy, _ = _grid()
    return f * dim * (1 - 0.55 * np.exp(-((yy - 0.16) / 0.13) ** 2))[..., None]


# ================================================================ common layers
def title(f, txt, y, t, t0, t1=None, px=80, family="Playfair Display", color=OFF, bold=True, italic=False, tracking=0.0, rise=0.012, shadow=True):
    if t < t0 or (t1 is not None and t > t1 + 0.35): return f
    a = prog(t, t0, t0 + 0.45, eo) * (1 if t1 is None else 1 - prog(t, t1, t1 + 0.35))
    spr = text(txt, family, px * U, color, bold, italic, tracking)
    yy = y * H + rise * H * (1 - prog(t, t0, t0 + 0.6, eo))
    if shadow: blit(f, K.shadow_of(spr, 10 * U, 0.85), W / 2, yy, 1, 0, a)
    return blit(f, spr, W / 2, yy, 1, 0, a)


def typed(f, txt, x, y, t, t0, cps=16, px=40, family="Courier Prime", color=OFF, anchor=(0.0, 0.5), alpha=1.0, bold=False):
    if t < t0: return f
    n = min(len(txt), int((t - t0) * cps) + 1)
    spr = text(txt[:n], family, px * U, color, bold)
    return blit(f, spr, x, y, 1, 0, alpha, anchor)


def table(t, zoom=1.0, x=0.0, y=0.0, roll=0.0, light=1.0, lx=0.5, ly=0.42, tex=None):
    f = K.place(WALNUT if tex is None else tex, zoom * 1.08, x, y, roll)
    yy, xx = _grid()
    d = np.sqrt(((xx - lx) * 1.1) ** 2 + ((yy - ly) * 0.62) ** 2)
    pool = (0.28 + 0.95 * np.exp(-(d / 0.42) ** 2)) * light
    return f * pool[..., None]


@functools.lru_cache(1)
def _grid():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); return yy / H, xx / W


def dark_bg(t, seed=3, warm=(0.11, 0.085, 0.065), dens=0.55):
    f = np.empty((H, W, 3), np.float32); f[:] = (0.022, 0.02, 0.019)
    s = K.smoke(t, seed, dens=dens)
    return f + s[..., None] * np.float32(warm)


def owl_lit(f, spr, cx, cy, t, scale=1.0, alpha=1.0, light_x=None, dissolve=0.0):
    """Hero medallion with a moving candle light and contact glow."""
    lx = 0.35 + 0.3 * math.sin(t * 0.55) if light_x is None else light_x
    h, w = spr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    flick = 1 + 0.05 * math.sin(t * 13.1) + 0.04 * math.sin(t * 7.3 + 1)
    lit = (0.55 + 0.75 * np.exp(-(((xx / w - lx) ** 2) + ((yy / h - 0.3) ** 2)) / 0.18)) * flick
    s2 = spr.copy(); s2[..., :3] *= lit[..., None]
    if dissolve > 0:
        n = K.fbm(21, max(8, w // 3), max(8, h // 3), base=5, octaves=5); n = cv2.resize(n, (w, h))
        g = 1 - yy / h  # dissolve from the top
        v = n * 0.6 + g * 0.5; th = dissolve * 1.15
        m = np.clip((v - th) / 0.05, 0, 1)
        edge = np.clip(1 - np.abs(v - th) / 0.05, 0, 1) * (dissolve > 0.01)
        s2 = s2 * m[..., None]
        s2[..., :3] += edge[..., None] * np.float32([0.75, 0.42, 0.2]) * 0.4 * spr[..., 3:4]
        s2[..., 3] = np.maximum(s2[..., 3], edge * 0.6 * spr[..., 3])
    sh = K.shadow_of(spr, 30 * U, 0.9)
    blit(f, sh, cx, cy + 18 * U, scale, 0, alpha * 0.8)
    return blit(f, s2, cx, cy, scale, 0, alpha)


def giant(f, txt, y, width_frac, t, t0, color=OFF, alpha=0.92, family="Anton", s0=1.25):
    if t < t0: return f
    spr = K.fit_text(txt, family, W * width_frac, color)
    u = prog(t, t0, t0 + 0.22, eo)
    return blit(f, spr, W / 2, y * H, 1 + (s0 - 1) * (1 - u) + 0.02 * (t - t0), 0, alpha * u)


def label_small(f, txt, t, a=1.0, y=0.045):
    spr = text(txt, "Courier Prime", 24 * U, (0.8, 0.78, 0.74))
    return blit(f, spr, W * 0.06, y * H, 1, 0, 0.75 * a, (0.0, 0.5))


# ================================================================ shots
def s01(t):  # 0 - 3.8 hook: owl medallion + giant ILLUMINATI behind
    f = dark_bg(t)
    z = llerp(1.0, 1.12, prog(t, 0, 3.8, lambda u: u))
    giant(f, "ILLUMINATI", 0.255 - 0.01 * t / 3.8, 0.94, t, 0.25, OFF, 0.9)
    owl_lit(f, OWL62, W / 2, H * 0.515, t, z, prog(t, 0, 0.6))
    if t >= 2.6:
        b = banner("ONLY 9 YEARS · 1776–1785", 58 * U)
        blit(f, b, W / 2, H * 0.735, 1, -1.5, 1, (0.5, 0.5), K.wipe_mask(prog(t, 2.62, 3.0, eo)))
    label_small(f, "ILLUSTRATION", t, prog(t, 0.5, 1.0))
    return f


def cam_world_flight(t):
    # 3.8 -> 11.6: world view drifting, then a settle flight into Bavaria (arrive ~10.4)
    if t < 7.85:
        u = prog(t, 3.8, 7.85, lambda u: u)
        return mcam(lerp(18, 8, u), lerp(33, 36, u), llerp(2.25, 2.45, u), lerp(-3, 1, u), lerp(16, 22, u))
    u = prog(t, 7.85, 10.45, settle); v = prog(t, 10.45, 11.9, lambda u: u)
    return mcam(lerp(8, ING[0], u), lerp(36, ING[1] - 1.25, u), llerp(2.45, 6.1, u) * (1 + 0.04 * v), lerp(1, -7, u) - 1.5 * v, lerp(22, 44, u))


def s02_03a(t):  # map: world believers -> flight to Ingolstadt
    cam = cam_world_flight(t)
    f = map_frame(cam, t)
    if t < 8.6:
        fade = 1 - prog(t, 7.9, 8.6)
        for i, (lo, la) in enumerate(WORLD):
            t0 = 4.4 + (i * 0.6180339 % 1.0) * 2.6
            x, y = proj(cam, lo, la)
            if -50 < x < W + 50 and -50 < y < H + 50:
                dot(f, x, y, prog(t, t0, t0 + 0.3) * fade, 5.5, RED_L, False, (t - t0) * 0.7 if i % 3 == 0 else None)
        title(f, "MILLIONS STILL BELIEVE", 0.15, t, 4.75, 7.75, 44, "Barlow Condensed", (0.85, 0.83, 0.79), True, tracking=0.16)
        title(f, "IT CONTROLS", 0.205, t, 6.2, 7.75, 104, "Anton", OFF, False)
        title(f, "THE WORLD", 0.27, t, 6.6, 7.75, 104, "Anton", RED_L, False)
    else:
        x, y = proj(cam, *ING)
        k = prog(t, 10.35, 10.75, eo)
        dot(f, x, y, k, 9, RED_L, True, (t - 10.35) * 0.8 if t > 10.35 else None)
        pin_label(f, x, y, "INGOLSTADT", "Electorate of Bavaria", prog(t, 10.55, 11.0, eo))
        title(f, "1 May", 0.12, t, 8.1, None, 70, "Playfair Display", OFF, False, True)
        if t >= 9.0:
            s, a = K.slam(t, 9.0, 0.18, 1.5)
            spr = text("1776", "Playfair Display", 190 * U, RED_L, True)
            blit(f, K.shadow_of(spr, 14 * U, 0.9), W / 2, H * 0.215, s, 0, a)
            blit(f, spr, W / 2, H * 0.215, s, 0, a)
    label_small(f, "Map: EOX Sentinel-2 cloudless 2016 · Natural Earth", t, 1.0, 0.965)
    return f


def s03b(t):  # 11.6 - 16.6 Weishaupt on the table
    u = prog(t, 11.3, 16.8, lambda u: u)
    f = table(t, llerp(1.0, 1.07, u), 0.0, 0.01 * u, -1.0)
    K.put_card(f, WEIS, W * 0.5, H * 0.41, t, 11.72, rot=-2.5, dur=0.5)
    if t >= 12.7:
        b = banner("ADAM WEISHAUPT", 84 * U, "PROFESSOR OF CANON LAW · INGOLSTADT")
        blit(f, K.shadow_of(b, 8 * U, 0.6), W / 2, H * 0.672, 1, -1.0, 1, (0.5, 0.5), K.wipe_mask(prog(t, 12.7, 13.1, eo)))
        blit(f, b, W / 2, H * 0.672, 1, -1.0, 1, (0.5, 0.5), K.wipe_mask(prog(t, 12.7, 13.1, eo)))
    title(f, "founded", 0.085, t, 13.9, None, 46, "Playfair Display", (0.86, 0.83, 0.78), False, True)
    title(f, "The Order of the Illuminati", 0.13, t, 14.85, None, 64, "Playfair Display", OFF, True)
    label_small(f, "Portrait: engraving, c.1799 (public domain)", t, prog(t, 12.0, 12.5), 0.965)
    return f


FOREST_LANTERN = (0.415, 0.69)


def s04(t):  # 16.6 - 23.0 forest meeting, 2.5D
    u = prog(t, 16.3, 23.2, lambda u: u)
    f = FOREST.render(zoom=1.1, dolly=lerp(0.0, 0.14, smooth(u)), tx=lerp(0.025, -0.025, u), cx=0.5, cy=0.52, size=(W, H))
    f = np.clip(f, 0, None)
    # lantern flicker + glow
    fl = 1 + 0.12 * math.sin(t * 17.0) * math.sin(t * 5.3 + 0.7) + 0.05 * math.sin(t * 31)
    yy, xx = _grid()
    lx, ly = 0.5 + (FOREST_LANTERN[0] - 0.5) * 1.0, 0.68 - 0.02 * u
    d = np.sqrt(((xx - lx) * 1.0) ** 2 + ((yy - ly) * 0.56) ** 2)
    f = f * (0.86 + 0.14 * fl) + np.exp(-(d / 0.16) ** 2)[..., None] * np.float32([0.35, 0.18, 0.06]) * 0.35 * fl
    mist = K.smoke(t, 5, (12, -3), 0.35, 0.45, 0.95)
    f = f + mist[..., None] * np.float32([0.10, 0.13, 0.17])
    f = K.desat(f, 0.75)
    title(f, "A secret network", 0.12, t, 17.95, 23.0, 74, "Playfair Display", OFF, True, True)
    title(f, "of thinkers", 0.165, t, 19.2, 23.0, 56, "Playfair Display", (0.88, 0.85, 0.8), False, True)
    if t >= 20.1:
        title(f, "AGAINST", 0.245, t, 20.1, 23.0, 40, "Barlow Condensed", (0.85, 0.83, 0.79), True, tracking=0.3)
        title(f, "THE CHURCH", 0.30, t, 21.45, 23.0, 96, "Anton", OFF, False)
        title(f, "THE MONARCHY", 0.36, t, 22.15, 23.0, 96, "Anton", RED_L, False)
    label_small(f, "RECONSTRUCTION · AI ILLUSTRATION", t, prog(t, 16.8, 17.3))
    return f


ORDER = [("Adolph von Knigge", "PHILO", 23.85), ("Franz Xaver von Zwackh", "CATO", 24.45)]


def s05a(t):  # 23.0 - 28.3 code names sheet
    u = prog(t, 22.9, 28.6, lambda u: u)
    f = table(t, llerp(1.02, 1.0, u), tex=WALNUT, light=0.9)
    zf = llerp(1.0, 1.10, smooth(u))
    # paper sheet
    pw, ph = int(W * 0.86), int(H * 0.60)
    sheet = _sheet(pw, ph)
    canvas = sheet.copy()
    cx0 = 0.09 * pw
    def line(y, s): return y * ph
    n = int(clamp((t - 23.1) * 18, 0, 11));
    if n > 0: blit(canvas, text("ORDENSNAMEN"[:n], "Special Elite", 58 * U, (0.12, 0.1, 0.09)), pw / 2, line(0.1, 0), 1, 0, 0.92, (0.5, 0.5))
    blit(canvas, text("— code names of the Order —", "Courier Prime", 28 * U, (0.25, 0.22, 0.2)), pw / 2, line(0.17, 0), 1, 0, prog(t, 23.5, 23.9), (0.5, 0.5))
    for i, (name, code, t0) in enumerate(ORDER + [("Adam Weishaupt", None, 25.45)]):
        y = line(0.32 + i * 0.16, 0)
        typed(canvas, name, cx0, y, t, t0, 30, 40, "Courier Prime", (0.13, 0.11, 0.1))
        if code: typed(canvas, "— " + code, pw * 0.50, y + 52 * U, t, t0 + 0.45, 20, 40, "Courier Prime", (0.13, 0.11, 0.1), bold=True)
        else: typed(canvas, "—", pw * 0.50, y + 52 * U, t, 26.1, 20, 40, "Courier Prime", (0.13, 0.11, 0.1), bold=True)
    if t >= 26.55:
        sp = text("Spartacus", "Caveat", 104 * U, (0.62, 0.06, 0.07), True)
        k = prog(t, 26.55, 27.3, lambda u: u)
        blit(canvas, sp, pw * 0.57, line(0.64, 0) + 52 * U, 1, -4, 0.95, (0.0, 0.5), K.wipe_mask(k, 0.03))
        if t >= 27.25:  # circled
            kk = prog(t, 27.25, 27.85, eo)
            surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, pw, ph); cc = cairo.Context(surf)
            cc.set_source_rgba(0.62, 0.06, 0.07, 0.9); cc.set_line_width(7 * U); cc.set_line_cap(cairo.LINE_CAP_ROUND)
            cc.save(); cc.translate(pw * 0.57 + sp.shape[1] / 2, line(0.64, 0) + 52 * U); cc.rotate(math.radians(-6)); cc.scale(sp.shape[1] * 0.62, sp.shape[0] * 0.62)
            cc.arc(0, 0, 1, math.radians(200), math.radians(200 + 380 * kk)); cc.restore(); cc.stroke()
            ar = np.ndarray((ph, pw, 4), np.uint8, surf.get_data()).astype(np.float32)[..., [2, 1, 0, 3]] / 255
            canvas[:] = K._ov4(canvas, ar)
    blit(canvas, text("Illustration — not an original document", "Courier Prime", 22 * U, (0.35, 0.3, 0.27)), pw * 0.95, ph * 0.955, 1, 0, 0.8, (1.0, 0.5))
    sh = K.shadow_of(sheet, 22 * U, 0.85)
    cy = H * 0.43
    blit(f, sh, W / 2 + 10 * U, cy + 24 * U, zf, -2.0, 1)
    blit(f, canvas, W / 2, cy, zf, -2.0, 1)
    return f


@functools.lru_cache(2)
def _sheet(pw, ph):
    p = K.paper_tex(); p = cv2.resize(p[:int(p.shape[0] * 0.9), :int(p.shape[1] * 0.6)], (pw, ph))
    p = np.clip(p * np.float32([1.0, 0.96, 0.86]) * 0.98, 0, 1)
    n = K.fbm(31, max(8, pw // 4), max(8, ph // 4), base=3, octaves=4); n = cv2.resize(n, (pw, ph))
    yy, xx = np.mgrid[0:ph, 0:pw].astype(np.float32)
    e = np.minimum(np.minimum(xx, pw - xx), np.minimum(yy, ph - yy)) / (0.1 * pw)
    p = p * (1 - 0.35 * (1 - np.clip(e, 0, 1))[..., None] * (0.5 + n[..., None])) * (0.9 + 0.12 * n[..., None])
    return np.dstack([p, np.ones((ph, pw), np.float32)]).astype(np.float32)


RANKS = [("NOVICE", 28.75), ("MINERVAL", 29.25), ("ILLUMINATUS MINOR", 29.75), ("HIGHER DEGREES", 30.25)]


def s05b(t):  # 28.3 - 33.0 ranks
    u = prog(t, 28.2, 33.2, lambda u: u)
    f = table(t, llerp(1.12, 1.0, eo(u)), 0, 0, 1.5, 0.55, tex=PLANKS, ly=0.5)
    f = f * 0.75
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    base_y, step = H * 0.70, H * 0.105
    climb = prog(t, 30.85, 32.75, lambda u: smooth(u))
    lvl = climb * 3.0
    for i, (name, t0) in enumerate(RANKS):
        k = prog(t, t0, t0 + 0.45, eo)
        if k <= 0: continue
        wd = W * (0.86 - 0.17 * i); y = base_y - i * step
        lit = clamp(1 - abs(lvl - i) * 1.2) if t > 30.8 else 0
        c.set_source_rgba(0.06 + 0.5 * lit, 0.05 + 0.03 * lit, 0.05 + 0.03 * lit, 0.85 * k)
        c.rectangle(W / 2 - wd / 2, y - step * 0.42 + (1 - k) * 30 * U, wd, step * 0.84); c.fill()
        c.set_source_rgba(0.88, 0.85, 0.80, 0.9 * k); c.set_line_width(2.2 * U)
        c.rectangle(W / 2 - wd / 2, y - step * 0.42 + (1 - k) * 30 * U, wd, step * 0.84); c.stroke()
    ar = np.ndarray((H, W, 4), np.uint8, surf.get_data()).astype(np.float32)[..., [2, 1, 0, 3]] / 255
    f = K.over(f, ar)
    for i, (name, t0) in enumerate(RANKS):
        k = prog(t, t0 + 0.1, t0 + 0.5, eo)
        if k > 0:
            spr = text(name, "Barlow Condensed", 50 * U, OFF, True, False, 0.12)
            blit(f, spr, W / 2, base_y - i * step + (1 - k) * 30 * U, 1, 0, k)
    if t > 30.85:  # the recruit climbing
        y = base_y - lvl * step
        dot(f, W * 0.5 + W * (0.43 - 0.085 * lvl), y, 1.0, 11, RED_L, True)
    title(f, "SECRET RANKS", 0.2, t, 31.9, None, 110, "Anton", OFF, False)
    title(f, "chosen in private", 0.135, t, 28.95, None, 52, "Playfair Display", (0.86, 0.83, 0.78), False, True)
    return f


def cam_europe(t):
    u = prog(t, 32.6, 41.2, lambda u: u)
    return mcam(lerp(11.6, 11.0, u), lerp(48.9, 48.2, u), llerp(5.15, 4.55, smooth(u)), lerp(-5, -1, u), lerp(38, 34, u))


def s06(t):  # 33.0 - 41.0 spread + Goethe
    cam = cam_europe(t)
    dim = 1 - 0.55 * prog(t, 38.0, 38.5)
    f = map_frame(cam, t, dim)
    for i, (lo, la) in enumerate(GERMAN):
        dd = math.hypot(lo - ING[0], la - ING[1])
        t0 = 33.3 + dd * 0.32 + (i * 0.37 % 0.3)
        x, y = proj(cam, lo, la)
        dot(f, x, y, prog(t, t0, t0 + 0.3) * dim ** 0.5, 6.5 if i else 9, RED_L, i == 0, (t - t0) * 0.6 if i % 4 == 0 else None)
    if t < 38.6:
        k = prog(t, 34.7, 35.25, eo)
        if k > 0:
            n = int(round(2000 * eo(prog(t, 34.7, 35.8, lambda u: u)) / 10) * 10)
            f = M.stat_card(f, 0.5, 0.23, f"{n:,}+", "MEMBERS · EST. 2,000–4,000", k, -10, -3, scale=1.25 * 1080 / 1920 * 1.6)
        for i, (w_, t0) in enumerate([("NOBLES", 36.9), ("OFFICIALS", 37.3)]):
            if t >= t0:
                b = banner(w_, 54 * U, color=(0.08, 0.075, 0.07))
                blit(f, b, W * (0.32 + 0.36 * i), H * 0.36, 1, -1.5, prog(t, t0, t0 + 0.2))
    if t >= 38.0:
        K.put_card(f, GOETHE, W / 2, H * 0.43, t, 38.05, rot=2.0, dur=0.45)
        if t >= 38.45:
            s, a = K.slam(t, 38.45, 0.16, 1.6)
            blit(f, stamp("REPORTEDLY", 70 * U), W * 0.62, H * 0.24, s, 9, a)
        if t >= 39.5:
            b = banner("JOHANN WOLFGANG VON GOETHE", 62 * U, "POET · PAINTING BY J. K. STIELER, 1828")
            blit(f, b, W / 2, H * 0.672, 1, -1.0, 1, (0.5, 0.5), K.wipe_mask(prog(t, 39.5, 39.9, eo)))
    return f


def s07(t):  # 41.0 - 47.9 myth vs fact
    u = prog(t, 40.9, 48.0, lambda u: u)
    f = table(t, llerp(1.0, 1.06, u), 0, 0, 1.0, 0.95)
    if t < 44.2:
        out = prog(t, 43.65, 44.15, ei)
        K.put_card(f, PYR, W * (0.5 - 0.8 * out), H * 0.42, t, 41.25, rot=-3, dur=0.45)
        if t >= 42.9:  # red X brush strokes
            surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
            c.set_source_rgba(*RED, 0.92); c.set_line_width(30 * U); c.set_line_cap(cairo.LINE_CAP_ROUND)
            cx, cy, r = W * (0.5 - 0.8 * out), H * 0.42, W * 0.3
            k1 = prog(t, 42.9, 43.1, eo); k2 = prog(t, 43.1, 43.3, eo)
            c.move_to(cx - r, cy - r); c.line_to(cx - r + 2 * r * k1, cy - r + 2 * r * k1); c.stroke()
            if k2 > 0: c.move_to(cx + r, cy - r); c.line_to(cx + r - 2 * r * k2, cy - r + 2 * r * k2); c.stroke()
            ar = np.ndarray((H, W, 4), np.uint8, surf.get_data()).astype(np.float32)[..., [2, 1, 0, 3]] / 255
            f = K.over(f, ar)
            s, a = K.slam(t, 43.0, 0.16, 1.6)
            blit(f, stamp("MYTH", 120 * U), W * (0.5 - 0.8 * out), H * 0.655, s, -7, a)
        title(f, "AN EYE IN A PYRAMID?", 0.12, t, 41.6, 43.6, 74, "Anton", OFF, False)
    elif t < 45.0:
        inn = prog(t, 43.75, 44.25, eo)
        f2 = f
        blit(f2, K.shadow_of(EMBLEM, 18 * U, 0.8), W * (1.3 - 0.8 * inn) + 8 * U, H * 0.44 + 20 * U, 1, 2, 1)
        blit(f2, EMBLEM, W * (1.3 - 0.8 * inn), H * 0.44, 1, 2, 1)
        if t >= 44.35:
            s, a = K.slam(t, 44.35, 0.16, 1.6)
            blit(f, stamp("FACT", 120 * U, (0.9, 0.88, 0.82)), W * 0.5, H * 0.655, s, -6, a * 0.95)
        title(f, "THE REAL SYMBOL", 0.12, t, 43.8, None, 74, "Anton", OFF, False)
        label_small(f, "Illuminati emblem, 18th c. (public domain)", t, 1, 0.965)
    else:  # hero owl of Minerva
        f = dark_bg(t, 7)
        k = prog(t, 45.0, 45.5, eo)
        owl_lit(f, OWL62, W / 2, H * 0.47, t, llerp(0.92, 1.04, prog(t, 45, 48, lambda u: u)), k)
        title(f, "The Owl of Minerva", 0.125, t, 45.1, None, 78, "Playfair Display", OFF, True)
        title(f, "goddess of wisdom", 0.17, t, 46.3, None, 48, "Playfair Display", (0.86, 0.83, 0.78), False, True)
        label_small(f, "ILLUSTRATION", t, k, 0.965)
    return f


def s08(t):  # 47.9 - 55.4 banned + collapse
    u = prog(t, 47.8, 55.5, lambda u: u)
    light = 1 - 0.85 * prog(t, 53.3, 55.3, smooth)
    f = table(t, llerp(1.06, 1.0, eo(u)), 0, -0.01 * u, -1.5, light)
    if t < 50.0:
        f *= 0.6
        if t >= 48.42:
            s, a = K.slam(t, 48.42, 0.2, 1.4)
            spr = text("1785", "Playfair Display", 330 * U, RED_L, True)
            blit(f, K.shadow_of(spr, 18 * U, 0.9), W / 2, H * 0.43, s * (1 + 0.02 * (t - 48.4)), 0, a)
            blit(f, spr, W / 2, H * 0.43, s * (1 + 0.02 * (t - 48.4)), 0, a)
        return f
    K.put_card(f, KARL, W * 0.5, H * 0.41, t, 50.0, rot=-2.0, dur=0.45, alpha=1)
    if t >= 50.45:
        b = banner("KARL THEODOR", 80 * U, "ELECTOR OF BAVARIA · BY POMPEO BATONI")
        blit(f, b, W / 2, H * 0.672, 1, -1.0, light ** 0.5, (0.5, 0.5), K.wipe_mask(prog(t, 50.45, 50.85, eo)))
    if t >= 51.05:
        s, a = K.slam(t, 51.05, 0.16, 1.7)
        blit(f, stamp("BANNED", 150 * U), W * 0.5, H * 0.36, s, -9, a * (light ** 0.4))
    typed(f, "Edicts: 22 June 1784 · 2 March 1785", W * 0.5, H * 0.085, t, 51.9, 40, 38, "Courier Prime", (0.86, 0.83, 0.78), (0.5, 0.5), light ** 0.5)
    f = f * (light ** 0.6) if t > 53.3 else f
    return f


def s09(t):  # 55.4 - 57.85 something strange
    f = dark_bg(t, 9, (0.09, 0.08, 0.075), 0.7) * prog(t, 55.2, 56.0)
    return f


def cam_paris(t):
    u = prog(t, 57.85, 59.6, settle); v = prog(t, 59.6, 62.0, lambda u: u)
    return mcam(lerp(ING[0], PARIS[0] + 1.6, u), lerp(ING[1] - 1.0, PARIS[1] - 1.1, u), llerp(5.8, 5.4, u) * (1 + 0.03 * v), lerp(-6, 3, u), lerp(42, 40, u))


def s10a(t):  # 57.85 - 61.7 map to Paris + Bastille
    cam = cam_paris(t)
    dim = 1 - 0.55 * prog(t, 60.15, 60.6)
    f = map_frame(cam, t, dim * prog(t, 57.7, 58.2))
    xi, yi = proj(cam, *ING)
    dot(f, xi, yi, 0.6, 7, (0.5, 0.45, 0.42))
    f = M.route(f, cam, [ING, PARIS], prog(t, 58.1, 59.4, smooth), color=(0.92, 0.22, 0.2), width=4.0, dashed=(14, 10), curve=-0.25)
    x, y = proj(cam, *PARIS)
    dot(f, x, y, prog(t, 59.35, 59.7, eo), 10, RED_L, True, (t - 59.35) * 0.8 if t > 59.35 else None)
    pin_label(f, x, y, "PARIS", None, prog(t, 59.45, 59.9, eo) * dim)
    if t >= 58.0:
        s, a = K.slam(t, 58.0, 0.2, 1.4)
        spr = text("1789", "Playfair Display", 190 * U, RED_L, True)
        blit(f, K.shadow_of(spr, 14 * U, 0.9), W / 2, H * 0.14, s, 0, a)
        blit(f, spr, W / 2, H * 0.14, s, 0, a)
    if t >= 59.45:
        b = banner("THE FRENCH REVOLUTION", 70 * U)
        blit(f, b, W / 2, H * 0.235, 1, -1.0, 1, (0.5, 0.5), K.wipe_mask(prog(t, 59.45, 59.85, eo)))
    if t >= 60.15:
        K.put_card(f, BAST, W / 2, H * 0.50, t, 60.2, rot=-1.5, dur=0.45)
        label_small(f, "Prise de la Bastille, 14 July 1789 — J.-P. Houël (public domain)", t, prog(t, 60.6, 61.0), 0.965)
    else:
        label_small(f, "Map: EOX Sentinel-2 cloudless 2016 · Natural Earth", t, 1.0, 0.965)
    return f


def s10b(t):  # 61.7 - 68.2 the two books
    u = prog(t, 61.5, 68.4, lambda u: u)
    f = table(t, llerp(1.0, 1.06, u), 0, 0, 1.0)
    K.put_card(f, BARR, W * 0.28, H * 0.36, t, 62.85, rot=-5, dur=0.45)
    K.put_card(f, ROB, W * 0.72, H * 0.445, t, 63.3, rot=4, dur=0.45)
    if t >= 63.6:
        a = prog(t, 63.6, 64.0)
        for x, y, s1, s2 in [(0.26, 0.585, "ABBÉ BARRUEL", "Mémoires… Jacobinisme · 1797"), (0.72, 0.68, "JOHN ROBISON", "Proofs of a Conspiracy · 1797")]:
            blit(f, text(s1, "Barlow Condensed", 44 * U, OFF, True, False, 0.08), W * x, H * y, 1, 0, a)
            blit(f, text(s2, "Playfair Display", 27 * U, (0.84, 0.81, 0.76), False, True), W * x, H * y + 40 * U, 1, 0, a)
    title(f, "TWO BEST-SELLERS", 0.065, t, 63.05, None, 80, "Anton", OFF, False)
    title(f, "blamed the Illuminati", 0.108, t, 64.55, None, 52, "Playfair Display", (0.88, 0.85, 0.8), False, True)
    if t >= 66.75:
        s, a = K.slam(t, 66.75, 0.16, 1.6)
        blit(f, stamp("NO REAL EVIDENCE", 92 * U), W * 0.5, H * 0.44, s, -8, a)
    label_small(f, "Barruel: 1803 Hamburg ed. · Robison: 1797 dedication page (public domain)", t, prog(t, 63.5, 64.0), 0.965)
    return f


def cam_world2(t):
    u = prog(t, 68.0, 72.8, lambda u: u)
    return mcam(lerp(25, 5, u), lerp(30, 34, u), llerp(2.55, 2.3, u), lerp(3, -2, u), lerp(24, 18, u))


def s11a(t):  # 68.2 - 72.6 blamed for everything
    cam = cam_world2(t)
    f = map_frame(cam, t)
    for rep in range(3):
        for i, (lo, la) in enumerate(WORLD):
            t0 = 68.4 + rep * 0.9 + (i * 0.6180339 + rep * 0.31) % 1.0 * 1.6
            jl, ja = (rep * 3.7 * math.sin(i)), (rep * 2.9 * math.cos(i * 1.7))
            x, y = proj(cam, lo + jl, la + ja)
            if -40 < x < W + 40 and -40 < y < H + 40:
                dot(f, x, y, prog(t, t0, t0 + 0.25), 5.0, RED_L, False, (t - t0) * 0.6 if (i + rep) % 5 == 0 else None)
    title(f, "BLAMED FOR", 0.14, t, 69.7, None, 110, "Anton", OFF, False)
    title(f, "ALMOST EVERYTHING", 0.205, t, 70.4, None, 84, "Anton", RED_L, False)
    return f


def s11b(t):  # 72.6 - 75.9 giant words behind the owl
    f = dark_bg(t, 11, (0.12, 0.06, 0.05), 0.6)
    giant(f, "REVOLUTIONS", 0.20, 0.92, t, 72.62, OFF, 0.9)
    giant(f, "ASSASSINATIONS", 0.315, 0.94, t, 73.2, RED_L, 0.92)
    giant(f, "THE MUSIC", 0.625, 0.56, t, 74.68, OFF, 0.95, s0=1.35)
    giant(f, "INDUSTRY", 0.70, 0.56, t, 74.9, OFF, 0.95, s0=1.35)
    owl_lit(f, OWL50, W / 2, H * 0.47, t, llerp(0.95, 1.03, prog(t, 72.6, 76, lambda u: u)), prog(t, 72.5, 72.8))
    return f


def s12(t):  # 75.9 - 81.9 dollar bill / Great Seal
    u = prog(t, 75.9, 78.8, lambda u: smooth(u)); v = prog(t, 78.8, 82, lambda u: u)
    f = table(t, 1.0, 0, 0, 0, 0.85)
    # bill in world space: fit 1.5x frame width, rotated, camera pushes into the eye (450, 330)
    bw = DOLLAR.shape[1]; z = llerp(W * 1.55 / bw, W * 4.2 / bw, u) * (1 + 0.05 * v)
    cx = lerp(0.5, 450 / bw, u); cy = lerp(0.5, 330 / DOLLAR.shape[0], u)
    bill = K.gray_tone(DOLLAR, (0.9, 0.97, 0.88), 1.2, 0.72)
    bill = np.dstack([bill, np.ones(bill.shape[:2], np.float32)])
    blit(f, K.shadow_of(bill[::4, ::4].copy(), 6, 0.8), W / 2 + 14 * U, H * 0.47 + 22 * U, z * 4, lerp(-12, -4, u), 1, (cx, cy))
    blit(f, bill, W / 2, H * 0.47, z, lerp(-12, -4, u), 1, (cx, cy))
    if t >= 77.3:
        b = banner("THE GREAT SEAL · 1782", 70 * U, "ON THE $1 BILL SINCE 1935")
        blit(f, b, W / 2, H * 0.13, 1, -1.0, 1, (0.5, 0.5), K.wipe_mask(prog(t, 77.3, 77.7, eo)))
    if t >= 79.62:
        s, a = K.slam(t, 79.62, 0.16, 1.6)
        bn = banner("NOT ILLUMINATI", 96 * U)
        blit(f, K.shadow_of(bn, 14 * U, 0.9), W * 0.5, H * 0.665, s, -5, a)
        blit(f, bn, W * 0.5, H * 0.66, s, -5, a)
    label_small(f, "US $1 reverse (public domain, US Gov.)", t, 1, 0.965)
    return f


def s13a(t):  # 81.9 - 85.25 no credible evidence
    u = prog(t, 81.6, 85.6, lambda u: u)
    f = table(t, llerp(1.0, 1.08, u), 0, 0, 0, 0.55, tex=PLANKS)
    typed(f, "NO CREDIBLE EVIDENCE", W * 0.5, H * 0.40, t, 82.1, 22, 70, "Special Elite", OFF, (0.5, 0.5))
    typed(f, "that the original order survived", W * 0.5, H * 0.46, t, 83.45, 34, 40, "Courier Prime", (0.85, 0.82, 0.77), (0.5, 0.5))
    return f


def s13b(t):  # 85.25 - 90.95 the idea
    f = dark_bg(t, 13, (0.11, 0.08, 0.06), 0.6)
    if t >= 85.8:
        sp = K.fit_text("THE IDEA", "Anton", W * 0.96, OFF)
        u = prog(t, 85.8, 86.05, eo)
        blit(f, sp, W / 2, H * 0.31, (1.2 - 0.2 * u) * (1 + 0.035 * (t - 85.8)), 0, 0.93 * u)
    dis = prog(t, 87.6, 90.9, lambda u: smooth(u))
    owl_lit(f, OWL50, W / 2, H * 0.56, t, llerp(0.94, 1.02, prog(t, 85.2, 91, lambda u: u)), prog(t, 85.2, 85.6), dissolve=dis)
    if dis > 0:  # smoke rising where the owl dissolves
        sm = K.smoke(t * 1.6, 15, (4, -60), 0.55 * math.sin(math.pi * min(1, dis * 1.2)), 0.5, 0.95)
        yy, xx = _grid()
        m = np.exp(-(((xx - 0.5) / 0.33) ** 2) - (((yy - 0.48) / 0.3) ** 2))
        f = f + (sm * m)[..., None] * np.float32([0.42, 0.38, 0.33])
    title(f, "MORE POWERFUL", 0.135, t, 87.7, None, 90, "Anton", RED_L, False)
    return f


def cam_end(t):
    u = prog(t, 90.9, 98.0, lambda u: u)
    return mcam(lerp(ING[0], 10.0, u), lerp(ING[1] - 1.2, 45.0, u), llerp(6.0, 3.7, eo(u, 2)), lerp(-7, 3, u), lerp(46, 26, u))


def s14(t):  # 90.95 - 98 pull-out, red pulse, final question
    cam = cam_end(t)
    f = map_frame(cam, t, 0.85)
    x, y = proj(cam, *ING)
    dot(f, x, y, 1.0, 9, RED_L, True, (t - 90.9) * 0.55)
    title(f, "Did it really disappear?", 0.13, t, 91.6, 93.2, 68, "Playfair Display", OFF, True, True)
    title(f, "Or did it become a story", 0.13, t, 93.4, None, 62, "Playfair Display", OFF, True, True)
    title(f, "we can't stop telling?", 0.17, t, 94.75, None, 62, "Playfair Display", RED_L, True, True)
    end = prog(t, 96.4, 97.7, smooth)
    return f * (1 - end * 0.92)


# ================================================================ edit list
SEG = [(0.0, s01), (3.8, s02_03a), (11.6, s03b), (16.6, s04), (23.0, s05a), (28.3, s05b), (33.0, s06), (40.98, s07),
       (47.88, s08), (55.4, s09), (57.85, s10a), (61.65, s10b), (68.2, s11a), (72.6, s11b), (75.9, s12), (81.9, s13a),
       (85.25, s13b), (90.95, s14)]
# transitions at segment starts: kind, duration
TR = {11.6: ("ink", 0.55, 1, -60), 16.6: ("ink", 0.5, 2, -120), 28.3: ("dissolve", 0.35), 33.0: ("dip", 0.5),
      55.4: ("dissolve", 0.4), 57.85: ("dissolve", 0.3), 61.65: ("ink", 0.55, 3, -30), 75.9: ("ink", 0.5, 4, -150),
      81.9: ("dip", 0.5), 85.25: ("dissolve", 0.45), 90.95: ("dissolve", 0.6), 40.98: ("whip", 0.25), 23.0: ("whip", 0.25),
      68.2: ("whip", 0.25), 3.8: ("whip", 0.2)}


def raw(t):
    idx = max(i for i, (t0, _) in enumerate(SEG) if t >= t0)
    t0, fn = SEG[idx]
    # transition into the NEXT segment?
    if idx + 1 < len(SEG):
        tn = SEG[idx + 1][0]
        tr = TR.get(tn)
        if tr and t >= tn - tr[1] / 2:
            return blend(tr, SEG[idx][1](t), SEG[idx + 1][1](t), (t - (tn - tr[1] / 2)) / tr[1])
    tr = TR.get(t0)
    if tr and idx > 0 and t < t0 + tr[1] / 2:
        return blend(tr, SEG[idx - 1][1](t), fn(t), (t - (t0 - tr[1] / 2)) / tr[1])
    return fn(t)


def blend(tr, a, b, k):
    kind = tr[0]
    if kind == "ink": return K.ink_transition(a, b, k, tr[2], tr[3])
    if kind == "dissolve": return a * (1 - smooth(k)) + b * smooth(k)
    if kind == "dip": return a * clamp(1 - k * 2) ** 1.5 + b * clamp(k * 2 - 1) ** 1.5
    if kind == "whip":  # directional smear + cut at the middle
        src = a if k < 0.5 else b
        amt = (1 - abs(k - 0.5) * 2) * 60 * U
        n = int(amt) | 1
        if n > 2: src = cv2.blur(src, (1, n))
        return src
    return b


# ================================================================ captions
ACC = {"illuminati", "illuminati.", "spartacus.", "goethe.", "1776,", "1785,", "1789,", "banned", "owl", "minerva,", "evidence.",
       "evidence", "secret", "nothing", "idea", "dollar", "collapsed.", "telling?", "disappear?", "world?", "nine"}


def chunks():
    out, cur = [], []
    for i, w in enumerate(WORDS):
        if cur:
            chars = sum(len(x["w"]) + 1 for x in cur) + len(w["w"])
            gap = w["start"] - cur[-1]["end"]
            if chars > 26 or gap > 0.32 or cur[-1]["w"][-1] in ".?!:…" or (cur[-1]["w"][-1] == "," and chars > 14):
                out.append(cur); cur = []
        cur.append(w)
    if cur: out.append(cur)
    res = []
    for j, c in enumerate(out):
        t0 = c[0]["start"] - 0.08
        t1 = min(c[-1]["end"] + 0.5, out[j + 1][0]["start"] - 0.08) if j + 1 < len(out) else c[-1]["end"] + 0.8
        res.append((t0, t1, c))
    return res


CHUNKS = chunks()
_CAPSCRIM = (1 - 0.42 * np.exp(-((np.linspace(0, 1, H, dtype=np.float32) - 0.81) / 0.075) ** 2))[:, None, None]
CAP_PX = 58 * U


def caption_layer(f, t):
    for t0, t1, c in CHUNKS:
        if not (t0 <= t < t1): continue
        a = prog(t, t0, t0 + 0.12) * (1 - prog(t, t1 - 0.12, t1))
        # layout into max 2 lines (~16 chars)
        words = [w["w"] for w in c]
        lines, cur = [], []
        for w in words:
            if cur and sum(len(x) + 1 for x in cur) + len(w) > 17: lines.append(cur); cur = []
            cur.append(w)
        lines.append(cur)
        y0 = H * 0.80 - (len(lines) - 1) * CAP_PX * 0.62
        k = 0
        for li, ln in enumerate(lines):
            sprs = [text(w, "Inter", CAP_PX, (1, 1, 1), True) for w in ln]
            space = CAP_PX * 0.28
            tw = sum(s.shape[1] for s in sprs) + space * (len(sprs) - 1)
            x = W / 2 - tw / 2
            for w, s in zip(ln, sprs):
                wd = c[k]; k += 1
                spoken = t >= wd["start"] - 0.03
                col = (RED_L if w.lower().strip("—") in ACC else OFF) if spoken else OFF
                spr = text(w, "Inter", CAP_PX, col, True) if col != (1, 1, 1) else s
                al = a * (1.0 if spoken else 0.45)
                pop = 1 + 0.06 * (1 - prog(t, wd["start"] - 0.03, wd["start"] + 0.12, eo)) if spoken else 1
                yy = y0 + li * CAP_PX * 1.24
                blit(f, K.shadow_of(s, 7 * U, 0.95), x + s.shape[1] / 2, yy + 3 * U, pop, 0, al)
                blit(f, spr, x + s.shape[1] / 2, yy, pop, 0, al)
                x += s.shape[1] + space
    return f


def frame(i):
    t = i / FPS
    f = raw(t)
    f = K.post(f, t)
    if any(c0 <= t < c1 for c0, c1, _ in CHUNKS): f = f * _CAPSCRIM
    f = caption_layer(f, t)
    if t < 0.25: f = f * prog(t, 0, 0.25)
    return f


# ================================================================ render
def _work(i):
    return i, K.to8(frame(i)).tobytes()


def render(out, t0=0.0, t1=DUR, audio=None, workers=4, crf=17):
    import multiprocessing as mp
    frames = list(range(int(round(t0 * FPS)), int(round(t1 * FPS))))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if audio: cmd += ["-ss", str(t0), "-i", audio]
    cmd += ["-c:v", "libx264", "-preset", "slow" if SC >= 1 else "veryfast", "-crf", str(crf), "-profile:v", "high", "-pix_fmt", "yuv420p",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart"]
    if audio: cmd += ["-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-shortest"]
    enc = subprocess.Popen(cmd + [out], stdin=subprocess.PIPE)
    st = time.time()
    with mp.get_context("fork").Pool(workers) as pool:
        for n, (i, buf) in enumerate(pool.imap(_work, frames, chunksize=2)):
            enc.stdin.write(buf)
            if n % 60 == 0: print(f"{n}/{len(frames)} {time.time() - st:.0f}s", flush=True)
    enc.stdin.close(); enc.wait(); print("wrote", out, f"{time.time() - st:.0f}s")


SC = K.SC
if __name__ == "__main__":
    if sys.argv[1] == "stills":
        od = os.environ.get("STILLS", os.path.join(K.ROOT, "renders", "stills")); os.makedirs(od, exist_ok=True)
        for a in sys.argv[2:]:
            t = float(a); cv2.imwrite(os.path.join(od, f"t{t:06.2f}.jpg"), K.to8(frame(int(round(t * FPS))))[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
            print("still", t, flush=True)
    else:
        t0 = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0; t1 = float(sys.argv[4]) if len(sys.argv) > 4 else DUR
        au = os.environ.get("AUDIO")
        render(sys.argv[2], t0, t1, au)

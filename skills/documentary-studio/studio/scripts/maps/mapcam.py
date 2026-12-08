"""REF01-style cinematic satellite map renderer (CPU, numpy/OpenCV/cairo).

World = Web-Mercator unit square. Camera = (lon, lat, zoom, roll, pitch): a similarity transform (scale, roll) followed by
a true perspective tilt of the map plane (pitch). The same 3x3 homography renders the satellite mosaic and projects all
vector overlays, so fills/borders/routes/labels stay glued to the terrain.

Imagery: EOX Sentinel-2 cloudless 2016 (CC BY 4.0) tiles, styled to REF01 (desaturated relief, near-black teal sea from
a Natural Earth land mask, halftone screen, spotlight vignette). Vectors: Natural Earth 1:10m admin-0 (public domain).
"""
import os, math, io, urllib.request, functools, numpy as np, cv2, cairo, shapefile
from shapely.geometry import shape, Polygon, MultiPolygon
from shapely.ops import unary_union, transform

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CACHE = os.path.join(ROOT, "assets", "maps", "tiles")
NE = os.path.join(ROOT, "assets", "maps", "ne", "ne_10m_admin_0_countries.shp")
EOX = "https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg"
TS = 256

# ---------------------------------------------------------------- geography
def merc(lon, lat):
    lat = np.clip(lat, -85.05, 85.05); s = np.sin(np.radians(lat))
    return (np.asarray(lon) + 180) / 360, 0.5 - np.log((1 + s) / (1 - s)) / (4 * math.pi)


@functools.lru_cache(None)
def countries():
    r = shapefile.Reader(NE); names = [f[0] for f in r.fields[1:]]
    out = {}
    for rec, shp in zip(r.records(), r.shapes()):
        d = dict(zip(names, rec)); g = shape(shp.__geo_interface__)
        for k in ("NAME", "ADMIN", "NAME_LONG", "ISO_A3", "ADM0_A3"):
            v = d.get(k)
            if v and v not in out: out[v] = g
    return out


@functools.lru_cache(None)
def country_world(name):
    g = countries()[name]
    return transform(lambda x, y, z=None: merc(np.asarray(x), np.asarray(y)), g)


@functools.lru_cache(None)
def land_world():
    from shapely.validation import make_valid
    r = shapefile.Reader(NE); out = []
    for shp in r.shapes():  # unique geometries (countries() has several keys per country)
        g = make_valid(shape(shp.__geo_interface__))
        out.append(make_valid(transform(lambda x, y, z=None: merc(np.asarray(x), np.asarray(y)), g)))
    return unary_union(out)


# ---------------------------------------------------------------- tiles
def eox_tile(z, x, y):
    n = 2 ** z; x %= n
    if not 0 <= y < n: return np.full((TS, TS, 3), (20, 26, 30), np.uint8)
    p = os.path.join(CACHE, "eox", str(z), str(x), f"{y}.jpg")
    for attempt in range(4):
        if os.path.exists(p):
            im = cv2.imread(p)
            if im is not None: return im[..., ::-1]
        os.makedirs(os.path.dirname(p), exist_ok=True)
        try:
            data = urllib.request.urlopen(urllib.request.Request(EOX.format(z=z, x=x, y=y), headers={"User-Agent": "doc-studio/1.0"}), timeout=30).read()
        except Exception:
            import time; time.sleep(2 + 3 * attempt); continue
        tmp = f"{p}.{os.getpid()}.tmp"; open(tmp, "wb").write(data); os.replace(tmp, p)  # atomic: parallel workers never see half files
    return np.full((TS, TS, 3), (20, 26, 30), np.uint8)


# ---------------------------------------------------------------- camera
class Cam:
    def __init__(self, lon, lat, zoom, roll=0.0, pitch=0.0, w=1920, h=1080):
        self.lon, self.lat, self.zoom, self.roll, self.pitch, self.w, self.h = lon, lat, zoom, roll, pitch, w, h

    def H(self):
        """3x3 homography: world (mercator 0..1) -> screen pixels."""
        cx, cy = merc(self.lon, self.lat); s = TS * 2 ** self.zoom * (self.h / 1080)
        a = math.radians(self.roll); c, sn = math.cos(a) * s, math.sin(a) * s
        S = np.array([[c, -sn, -(c * cx - sn * cy)], [sn, c, -(sn * cx + c * cy)], [0, 0, 1]])  # centred, scaled, rolled
        p = math.radians(self.pitch); f = self.h * 0.8  # wide-ish lens: REF01-strength perspective (near_clip assumes 0.8)
        P = np.array([[f, 0, 0], [0, f * math.cos(p), 0], [0, -math.sin(p), f]])  # tilt: top of frame recedes
        T = np.array([[1, 0, self.w / 2], [0, 1, self.h * (0.5 + 0.08 * math.sin(p))], [0, 0, 1]])
        return T @ P @ S

    def project(self, wx, wy):
        Hm = self.H(); v = Hm @ np.vstack([wx, wy, np.ones_like(wx)])
        wz = np.where(np.abs(v[2]) < 1e-9, 1e-9, v[2])
        return v[0] / wz, v[1] / wz

    def near_clip(self, geom):
        """Clip world geometry to the part in front of the camera (w > 0.15 f), like a 3D near plane."""
        from shapely.geometry import Polygon as _P
        if self.pitch <= 0.5: return geom
        Hm = self.H(); Hi = np.linalg.inv(Hm)
        # the plane where w = eps*f is a line in world space: w(x,y) = Hm[2] . (x, y, 1)
        a, b, c = Hm[2]; f = self.h * 0.8; eps = 0.15 * f
        # half-plane a x + b y + c >= eps, intersected with a large box around the view
        cx, cy = merc(self.lon, self.lat); R = 4.0 / (2 ** self.zoom) + 0.5
        box_ = _P([(cx - R, cy - R), (cx + R, cy - R), (cx + R, cy + R), (cx - R, cy + R)])
        if abs(b) > 1e-12:
            ys = lambda x: (eps - c - a * x) / b
            xl, xr = cx - R, cx + R
            far = cy - R if b > 0 else cy + R  # side where w grows
            hp = _P([(xl, ys(xl)), (xr, ys(xr)), (xr, far if b < 0 else cy + R) if False else (xr, cy - 10 * R if b > 0 else cy + 10 * R), (xl, cy - 10 * R if b > 0 else cy + 10 * R)])
            # keep the side where a x + b y + c >= eps
            test = hp.representative_point()
            if a * test.x + b * test.y + c < eps:
                hp = _P([(xl, ys(xl)), (xr, ys(xr)), (xr, cy + 10 * R if b > 0 else cy - 10 * R), (xl, cy + 10 * R if b > 0 else cy - 10 * R)])
            box_ = box_.intersection(hp)
        return geom.intersection(box_)


# ---------------------------------------------------------------- base render
_HT = {}


def halftone(w, h, pitch=3.0):
    k = (w, h)
    if k not in _HT:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        a = math.radians(30); u = (xx * math.cos(a) + yy * math.sin(a)) / pitch; v = (-xx * math.sin(a) + yy * math.cos(a)) / pitch
        _HT[k] = (np.cos(u * 2 * math.pi) * np.cos(v * 2 * math.pi)).astype(np.float32)
    return _HT[k]


def render_base(cam, style=None):
    """Return linear-ish float32 RGB frame (display-referred 0..1) of the styled satellite plane."""
    st = dict(sat=0.36, gain=0.62, gamma=1.18, sea=(0.085, 0.12, 0.13), vignette=0.55, halftone=0.11, clarity=2.2, light=(0.5, 0.45))
    st.update(style or {})
    Hm = cam.H(); Hi = np.linalg.inv(Hm)
    corners = np.array([[0, 0], [cam.w, 0], [cam.w, cam.h], [0, cam.h]], float)
    wc = [(Hi @ np.r_[c, 1]) for c in corners]; wc = np.array([[v[0] / v[2], v[1] / v[2]] for v in wc])
    z = int(np.clip(math.floor(cam.zoom + math.log2(cam.h / 1080) + 0.5), 1, 13))
    n = 2 ** z
    x0, x1 = int(math.floor(wc[:, 0].min() * n)), int(math.floor(wc[:, 0].max() * n))
    y0, y1 = max(0, int(math.floor(wc[:, 1].min() * n))), min(n - 1, int(math.floor(wc[:, 1].max() * n)))
    while (x1 - x0 + 1) * (y1 - y0 + 1) > 220 and z > 1:  # far horizon: drop a level
        z -= 1; n //= 2; x0, x1, y0, y1 = x0 // 2, x1 // 2, max(0, y0 // 2), min(n - 1, y1 // 2)
    mos = np.zeros(((y1 - y0 + 1) * TS, (x1 - x0 + 1) * TS, 3), np.uint8)
    for ty in range(y0, y1 + 1):
        for tx in range(x0, x1 + 1):
            mos[(ty - y0) * TS:(ty - y0 + 1) * TS, (tx - x0) * TS:(tx - x0 + 1) * TS] = eox_tile(z, tx, ty)
    # land mask in mosaic pixels
    M_w2m = np.array([[n * TS, 0, -x0 * TS], [0, n * TS, -y0 * TS], [0, 0, 1]], float)
    mask = np.zeros(mos.shape[:2], np.uint8)
    from shapely.geometry import box
    view = box(x0 / n, y0 / n, (x1 + 1) / n, (y1 + 1) / n)
    land = land_world().intersection(view)
    for poly in (land.geoms if hasattr(land, "geoms") else [land]):
        if poly.is_empty or poly.geom_type != "Polygon": continue
        ext = np.array(poly.exterior.coords); pts = (np.c_[ext, np.ones(len(ext))] @ M_w2m.T)[:, :2]
        cv2.fillPoly(mask, [np.int32(pts)], 255, cv2.LINE_AA)
        for hole in poly.interiors:
            h_ = np.array(hole.coords); pts = (np.c_[h_, np.ones(len(h_))] @ M_w2m.T)[:, :2]
            cv2.fillPoly(mask, [np.int32(pts)], 0, cv2.LINE_AA)
    # style in mosaic space
    f = mos.astype(np.float32) / 255
    if st.get("clarity"):  # REF01 relief 'clarity': local contrast on luminance (CLAHE), colour preserved
        lab = cv2.cvtColor(mos, cv2.COLOR_RGB2LAB)
        lab[..., 0] = cv2.createCLAHE(clipLimit=st["clarity"], tileGridSize=(8, 8)).apply(lab[..., 0])
        f = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB).astype(np.float32) / 255
    lum = f @ np.float32([0.2126, 0.7152, 0.0722])
    land_c = lum[..., None] + (f - lum[..., None]) * st["sat"]
    land_c = np.clip(land_c * st["gain"], 0, 1) ** st["gamma"]
    m = cv2.GaussianBlur(mask.astype(np.float32) / 255, (0, 0), 1.2)[..., None]
    sea = np.float32(st["sea"]) * (0.75 + 0.6 * lum[..., None])
    styled = land_c * m + sea * (1 - m)
    # warp to screen (with mild sharpen for crisp relief)
    Hs = Hm @ np.linalg.inv(M_w2m)
    out = cv2.warpPerspective(styled, Hs, (cam.w, cam.h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=st["sea"])
    out = out + (out - cv2.GaussianBlur(out, (0, 0), 1.5)) * 0.6
    # spotlight + horizon haze + halftone
    yy, xx = np.mgrid[0:cam.h, 0:cam.w].astype(np.float32)
    lx, ly = st["light"]
    d = np.sqrt(((xx / cam.w - lx) * 1.2) ** 2 + ((yy / cam.h - ly) * 0.9) ** 2)
    out = out * (1 - st["vignette"] * np.clip(d / 0.85, 0, 1) ** 1.6)[..., None]
    if cam.pitch > 0:
        haze = np.clip(1 - yy / (cam.h * 0.45), 0, 1) ** 2 * min(1, cam.pitch / 35) * 0.35
        out = out * (1 - haze[..., None]) + np.float32([0.10, 0.12, 0.13]) * haze[..., None]
    out = out * (1 + halftone(cam.w, cam.h, 3.0 * cam.h / 1080)[..., None] * st["halftone"])
    return np.clip(out, 0, 1)


# ---------------------------------------------------------------- overlays (cairo, screen space)
def _ctx(w, h):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); return s, cairo.Context(s)


def _arr(s, w, h):
    a = np.ndarray((h, w, 4), np.uint8, s.get_data()).astype(np.float32) / 255
    return a[..., [2, 1, 0, 3]]  # premultiplied RGBA


def _paths(ctx, geom, cam):
    geom = cam.near_clip(geom)
    if geom.is_empty: return
    for poly in (geom.geoms if hasattr(geom, "geoms") else [geom]):
        if poly.geom_type != "Polygon": continue
        for ring in [poly.exterior] + list(poly.interiors):
            xy = np.array(ring.coords); sx, sy = cam.project(xy[:, 0], xy[:, 1])
            ctx.move_to(sx[0], sy[0])
            for a, b in zip(sx[1:], sy[1:]): ctx.line_to(a, b)
            ctx.close_path()


@functools.lru_cache(None)
def region_world(name):
    """World (mercator) geometry for a country name (Natural Earth admin-0) or a GeoJSON file in assets/maps/regions or ne/
    (e.g. 'bavaria'). Used to highlight every place the narration names (doc-studio rule: named place -> highlighted)."""
    if name in countries(): return country_world(name)
    import json as _j
    for p in (os.path.join(ROOT, "assets", "maps", "regions", f"{name.lower()}.geojson"), os.path.join(ROOT, "assets", "maps", "ne", f"{name.lower()}.geojson")):
        if os.path.exists(p):
            g = shape(_j.load(open(p)))
            return transform(lambda x, y, z=None: merc(np.asarray(x), np.asarray(y)), g)
    raise KeyError(name)


def highlight(frame, cam, name, t, t0, color=(0.71, 0.07, 0.11), label_text=None, label_at=None, dur=0.7, fill=0.82):
    """Narration-synced REF01 highlight: border draws on from t0 (dur), fill fades in after it, optional label callout."""
    if t < t0: return frame
    bk = min(1.0, (t - t0) / dur); fk = min(1.0, max(0.0, (t - t0 - dur * 0.45) / (dur * 0.8)))
    fk = 1 - (1 - fk) ** 3
    frame = territory(frame, cam, name, color, fill, bk, fk)
    if label_text and label_at: frame = label(frame, cam, label_at[0], label_at[1], label_text, min(1.0, max(0.0, (t - t0 - 0.3) / 0.4)), size=30)
    return frame


def territory(frame, cam, name, color=(0.71, 0.07, 0.11), fill=0.82, border_k=1.0, fill_k=1.0, dash=(14, 9), glow=True):
    """Fill (multiply-style so terrain shows through) + white dashed border with glow. border_k/fill_k: 0..1 reveal."""
    g = region_world(name); h, w = frame.shape[:2]; S = h / 1080
    s, c = _ctx(w, h); _paths(c, g, cam); c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); c.set_source_rgba(1, 1, 1, 1); c.fill()
    m = _arr(s, w, h)[..., 3:4] * fill_k
    tex = frame.mean(2, keepdims=True)
    tinted = np.float32(color) * (0.45 + 1.1 * tex) + (frame - tex) * 0.2  # colour carrying the terrain detail
    frame = frame * (1 - m * fill) + tinted * m * fill
    if border_k > 0:
        s, c = _ctx(w, h); _paths(c, g, cam)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        if glow:
            c.set_source_rgba(1, 1, 1, 0.35); c.set_line_width(6 * S); c.stroke_preserve()
            gl = _arr(s, w, h); gl = cv2.GaussianBlur(gl, (0, 0), 4 * S)
            frame = frame + gl[..., :3] * 0.9 * border_k
            s, c = _ctx(w, h); _paths(c, g, cam)
        c.set_dash([dash[0] * S, dash[1] * S]); c.set_source_rgba(1, 1, 1, 1); c.set_line_width(2.4 * S); c.stroke()
        b = _arr(s, w, h)
        if border_k < 1:  # draw-on: reveal the border with a moving wipe across the shape's bbox
            minx, miny, maxx, maxy = g.bounds; sx, _ = cam.project(np.array([minx, maxx]), np.array([miny, miny]))
            xx = np.arange(w)[None, :, None]; b = b * (xx < sx.min() + (sx.max() - sx.min()) * border_k)
        frame = frame * (1 - b[..., 3:4]) + b[..., :3]
    return frame


def route(frame, cam, pts_lonlat, k=1.0, color=(1, 1, 1), width=3.0, dashed=None, head=True, curve=0.25):
    """Curved route between lon/lat points, drawn to fraction k, with glowing head."""
    h, w = frame.shape[:2]; S = h / 1080
    P = np.array([merc(lo, la) for lo, la in pts_lonlat])
    seg = []
    for a, b in zip(P[:-1], P[1:]):
        mid = (a + b) / 2; d = b - a; nrm = np.array([-d[1], d[0]]); ctrl = mid + nrm * curve
        t = np.linspace(0, 1, 60)[:, None]; seg.append((1 - t) ** 2 * a + 2 * (1 - t) * t * ctrl + t ** 2 * b)
    path = np.vstack(seg); n = max(2, int(len(path) * k)); path = path[:n]
    sx, sy = cam.project(path[:, 0], path[:, 1])
    s, c = _ctx(w, h); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(sx[0], sy[0])
    for a, b in zip(sx[1:], sy[1:]): c.line_to(a, b)
    if dashed: c.set_dash([dashed[0] * S, dashed[1] * S])
    c.set_source_rgba(*color, 1); c.set_line_width(width * S); c.stroke()
    lay = _arr(s, w, h)
    frame = frame + cv2.GaussianBlur(lay[..., :3], (0, 0), 5 * S) * 0.6
    frame = frame * (1 - lay[..., 3:4]) + lay[..., :3]
    if head and k > 0:
        hx, hy = sx[-1], sy[-1]; g = np.zeros((h, w), np.float32)
        cv2.circle(g, (int(hx), int(hy)), int(7 * S), 1.0, -1, cv2.LINE_AA)
        frame = frame + cv2.GaussianBlur(g, (0, 0), 9 * S)[..., None] * np.float32([1.0, 0.85, 0.8]) * 1.2 + g[..., None] * 0.8
    return frame


def label(frame, cam, lon, lat, text, k=1.0, font="Inter", size=28):
    """White rounded callout with pointer at (lon, lat)."""
    h, w = frame.shape[:2]; S = h / 1080
    x, y = cam.project(*[np.array([v]) for v in merc(lon, lat)]); x, y = float(x[0]), float(y[0])
    s, c = _ctx(w, h); c.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); c.set_font_size(size * S)
    ext = c.text_extents(text); pw, ph = ext.width + 26 * S, size * S * 1.5
    sc = 0.8 + 0.2 * min(1, k * 1.5); c.translate(x, y - 18 * S); c.scale(sc, sc)
    bx, by = -pw / 2, -ph
    c.new_path(); r = 6 * S
    c.arc(bx + r, by + r, r, math.pi, 1.5 * math.pi); c.arc(bx + pw - r, by + r, r, 1.5 * math.pi, 0)
    c.arc(bx + pw - r, by + ph - r, r, 0, .5 * math.pi); c.line_to(8 * S, by + ph); c.line_to(0, 12 * S); c.line_to(-8 * S, by + ph)
    c.arc(bx + r, by + ph - r, r, .5 * math.pi, math.pi); c.close_path()
    c.set_source_rgba(0.96, 0.96, 0.95, 0.96 * k); c.fill()
    c.set_source_rgba(0.12, 0.12, 0.13, k); c.move_to(-ext.width / 2 - ext.x_bearing, by + ph / 2 + size * S * 0.35); c.show_text(text)
    lay = _arr(s, w, h)
    sh = cv2.GaussianBlur(lay[..., 3], (0, 0), 6 * S)[..., None] * 0.45
    frame = frame * (1 - sh)
    return frame * (1 - lay[..., 3:4]) + lay[..., :3]


def stat_card(frame, cx, cy, big, small, k=1.0, yaw=-14.0, roll=-4.0, font_big="Anton", font_small="Barlow Condensed", scale=1.0):
    """Black stat card (REF01) rendered flat then projected with a 3D yaw/roll; k = swing-in progress."""
    h, w = frame.shape[:2]; S = h / 1080 * scale
    cw, ch = int(420 * S), int(170 * S)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, cw, ch); c = cairo.Context(s)
    c.set_source_rgba(0.03, 0.03, 0.035, 0.9); c.rectangle(0, 0, cw, ch); c.fill()
    c.set_source_rgba(0.85, 0.85, 0.85, 0.7); c.set_line_width(2 * S); c.rectangle(1, 1, cw - 2, ch - 2); c.stroke()
    c.select_font_face(font_big); c.set_font_size(86 * S); e = c.text_extents(big)
    c.set_source_rgba(0.89, 0.1, 0.12, 1); c.move_to((cw - e.width) / 2 - e.x_bearing, 92 * S); c.show_text(big)
    c.set_source_rgba(0.89, 0.1, 0.12, 1); c.rectangle(cw * 0.18, 106 * S, cw * 0.64, 3 * S); c.fill()
    c.select_font_face(font_small, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(30 * S); e = c.text_extents(small)
    c.set_source_rgba(0.93, 0.92, 0.9, 1); c.move_to((cw - e.width) / 2 - e.x_bearing, 148 * S); c.show_text(small)
    card = np.ndarray((ch, cw, 4), np.uint8, s.get_data()).astype(np.float32)[..., [2, 1, 0, 3]] / 255
    # 3D pose: swing from yaw-40 to yaw with overshoot, scale 0.85->1
    from math import radians, cos, sin
    u = min(1, k); ov = 1 + 0.06 * math.sin(math.pi * min(1, u * 1.1))
    yw = radians(yaw - 40 * (1 - u)); f = 1400 * S; sc = (0.85 + 0.15 * u) * ov
    pts = np.array([[-cw / 2, -ch / 2], [cw / 2, -ch / 2], [cw / 2, ch / 2], [-cw / 2, ch / 2]]) * sc
    rr = radians(roll); R = np.array([[cos(rr), -sin(rr)], [sin(rr), cos(rr)]])
    out = []
    for x, y in pts:
        X, Z = x * cos(yw), x * sin(yw); x2, y2 = R @ np.array([X, y]); s_ = f / (f + Z); out.append([cx * w + x2 * s_, cy * h + y2 * s_])
    Hc = cv2.getPerspectiveTransform(np.float32([[0, 0], [cw, 0], [cw, ch], [0, ch]]), np.float32(out))
    lay = cv2.warpPerspective(card, Hc, (w, h), flags=cv2.INTER_LINEAR) * min(1, k * 2.5)
    sh = cv2.GaussianBlur(lay[..., 3], (0, 0), 14 * S)[..., None] * 0.6
    frame = frame * (1 - sh)
    return frame * (1 - lay[..., 3:4]) + lay[..., :3]


def grain(frame, t, amount=0.035):
    r = np.random.default_rng(int(t * 30)); n = cv2.GaussianBlur(r.standard_normal(frame.shape[:2]).astype(np.float32), (0, 0), 0.7)
    return np.clip(frame + n[..., None] * amount * (0.4 + frame.mean(2, keepdims=True)), 0, 1)


def sea_label(frame, cam, lon, lat, text, k=1.0, size=30):
    """Italic grey water-body label lying in the map plane (REF01 'Mediterranean Sea')."""
    h, w = frame.shape[:2]; S = h / 1080
    x, y = cam.project(*[np.array([v]) for v in merc(lon, lat)]); x, y = float(x[0]), float(y[0])
    s, c = _ctx(w, h); c.select_font_face("Inter", cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_NORMAL); c.set_font_size(size * S)
    e = c.text_extents(text); c.translate(x, y); c.rotate(math.radians(-cam.roll * 0.0 + 8)); c.move_to(-e.width / 2, 0)
    c.set_source_rgba(0.62, 0.66, 0.67, 0.85 * k); c.show_text(text)
    lay = _arr(s, w, h); return frame * (1 - lay[..., 3:4]) + lay[..., :3]

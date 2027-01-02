"""'What If Dreams Are Alternate Realities?' — 30 s, 1440x2560, 30 fps.

All timing comes from the narration word timestamps (voiceover/narration_words.json) through WT().
Shots (see STORYBOARD.md):
  01 eye macro -> pupil portal          0.00 - 2.45
  02 impossible city (2.5D)             2.45 - 6.10
  03 corridor / platform / street / door 6.10 - 9.20
  04 floating portrait prints           9.20 - 11.50
  05 sleeper -> illustrative brain      11.50 - 14.75
  06 void of doorways                   14.75 - 21.90
  07 reality split + time freeze        21.90 - 24.65
  08 two doors -> back into the eye     24.65 - 30.00 (loops to frame 0)
"""
import json, math, numpy as np, cv2
from engine.core import W, H, FPS, P, Track, prog, clamp, lerp, ease_out, ease_in_out, smoothstep, handheld, roll_cover
from engine import img as I, procedural as PR
from engine.parallax import DepthScene
from engine.clip import Clip
from engine.render import Shot, Film
from engine.key import key_color, regions, quad_from_mask
from transitions.portal import zoom_through, light_wipe, scale_about
from captions.captions import Captions, title, FONT_SEMI, FONT_MED, AMBER, TEAL, WHITE
from scenes import assets as A

WORDS = json.load(open(P("voiceover", "narration_words.json")))


def WT(word, n=1, end=False):
    """Start (or end) time of the n-th occurrence of a word (case/punctuation-insensitive)."""
    k = 0
    for w in WORDS:
        if "".join(c for c in w["w"].lower() if c.isalpha()) == word:
            k += 1
            if k == n: return w["end"] if end else w["start"]
    raise KeyError(word)


ASSIGN = json.load(open(P("src", "scenes", "dreams_config.json")))  # per-asset placement data (door targets etc.)


def cfg(key, default):
    return ASSIGN.get(key, default)


# ---------------------------------------------------------------- shared look
def look(f, t, sat=0.92, warmth=0.0):
    f = I.grade(f, lift=(0.010, 0.016, 0.030), gamma=(1.0, 1.0, 1.02), gain=(1.0 + warmth, 0.99, 0.97 - warmth * 0.5),
                sat=sat, contrast=1.06, shadows_tint=(0.38, 0.52, 0.60), highlights_tint=(0.62, 0.53, 0.42), tint_amt=0.10)
    return f


def post(f, t):
    f = I.bloom(f, threshold=0.62, strength=0.14)
    f = I.soft_clip(f, 0.82)
    f = I.chromatic(f, 1.2 * W / 1440)
    f = I.vignette(f, 0.32, 0.65)
    f = I.grain(f, t, 0.020)
    return f


# ================================================================ CITY (used by 01, 02 and 08)
class City:
    def __init__(self):
        self.ready = False

    def prepare(self):
        if self.ready: return
        rgb = A.still("A001"); d = A.depth("A001", rgb.shape)
        self.scene = DepthScene(rgb, d, n_layers=6, name="A001" if A.available("A001") else None, gamma=1.3)
        self.parts = PR.Particles(n=110, seed=11, color=(1.0, 0.8, 0.55), size=1.8)
        self.ready = True

    # camera (global time). Before 2.45 the city is only seen inside the pupil: camera held at its 2.45 pose.
    dolly = Track([(2.45, 0.0), (4.70, 0.52, "out3"), (5.95, 0.64, "io2")])
    roll = Track([(2.45, 8.0), (4.60, -3.0, "io3"), (5.15, -4.0, "io2"), (5.98, 180.0, "io3")])
    tx = Track([(2.45, 0.05), (4.70, -0.02, "io3"), (5.95, 0.0, "io2")])
    ty = Track([(2.45, -0.02), (4.70, 0.01, "io3")])

    def cover_zoom(self, roll):
        a = math.radians(roll % 180); c, s = abs(math.cos(a)), abs(math.sin(a))
        return max(c + (H / W) * s, c + (W / H) * s)

    def bend(self, t):
        return 0.035 * smoothstep((t - 2.6) / 2.8)

    def frame(self, t, extra_zoom=1.0, late=False):
        """late=True: the version seen through the dream door at the end (gentle drift instead of the fly-through)."""
        if late:
            dolly, roll, tx, ty = 0.20 + 0.06 * (t - 24.65) / 5.0, 0.0, 0.02 * math.sin(t * 0.4), 0.0
        else:
            tt = max(t, 2.45)
            dolly, roll, tx, ty = self.dolly(tt), self.roll(tt), self.tx(tt), self.ty(tt)
        z = self.cover_zoom(roll) * extra_zoom
        b = self.bend(t if not late else 6.0)

        def fx(k, L):
            if k not in (2, 3, 4) or b <= 0: return L
            h, w = L.shape[:2]
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            dx = b * w * ((0.62 - yy / h).clip(0, None) ** 2) * np.sign(xx / w - 0.5) * 2.2
            return cv2.remap(L, xx - dx, yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

        f = self.scene.render(zoom=z, roll=roll, dolly=dolly, tx=tx, ty=ty, layer_fx=fx)
        # clouds drifting in the band between the two cities (frame-space band rotates with the camera roll)
        fog_rgb, fog_a = PR.fog(t, color=(0.10, 0.16, 0.22), density=0.42, scale=0.9, speed=(0.03, 0.004), seed=5,
                                vertical=(0.18, 0.52))
        if abs(roll) > 1:
            M = cv2.getRotationMatrix2D((W / 2, H / 2), -roll, 1.0)
            fog_a = cv2.warpAffine(fog_a, M, (W, H), borderMode=cv2.BORDER_REFLECT101)
        f = f * (1 - fog_a[..., None]) + fog_rgb * fog_a[..., None]
        f += self.parts.render(t, cam_x=tx * 0.5, zoom=1 + dolly * 0.8, intensity=0.5)
        return look(f, t, sat=0.95)


CITY = City()


# ================================================================ 01 HOOK: eye macro -> pupil portal
class S01(Shot):
    name, t0, t1 = "01_eye", 0.0, 2.45
    SRC_IN = 1.35          # eyelid opens at source 1.70 -> video 0.35 ("What if" 0.25-0.40)
    CROP = (440, 0, 1040, 1080)

    def prepare(self):
        self.clip = Clip("assets/footage/original/mixkit_4257_1080.mp4", 2.5, src_in=self.SRC_IN, crop=self.CROP).prepare()
        self.pupil = A.pupil_track()
        self.iris = A.still("A002")
        ref = self.clip.get(1.0)  # open-eye footage frame: match the generated iris to the real eye's colour
        self.iris = I.match_color(self.iris, I.place(ref, zoom=1.6), strength=0.85)
        c = cfg("A002_pupil", [0.5, 0.5, 0.11])  # pupil centre (x, y) and radius as fractions of the A002 image width
        self.iris_pupil = c
        CITY.prepare()

    # camera: slow push already moving at frame 0, then the dive into the pupil from "dreams..." (1.56)
    zoom = Track([(0.0, 1.0), (1.56, 1.10, "io2")], log=True)
    DIVE0, DIVE1 = 1.56, 2.45

    def pupil_screen(self, t):
        """Pupil centre/radius in output-frame fractions for the footage at time t (before dive zoom)."""
        st = self.SRC_IN + t
        px, py, pr = self.pupil(max(st, 1.75))
        x0, y0, cw, ch = self.CROP
        s = max(W / cw, H / ch) * self.zoom(t)
        # footage is placed with cx/cy = frame centre of the crop: screen = centre + (src - crop_centre) * s
        sx = 0.5 + ((px - x0) - cw / 2) * s / W; sy = 0.5 + ((py - y0) - ch / 2) * s / H
        return sx, sy, pr * s / W

    def footage(self, t):
        f = self.clip.get(t)
        f = I.sharpen(f, 0.35, 1.6)
        f = I.grade(f, gain=(0.92, 0.97, 1.04), sat=0.85, contrast=1.04)  # pull the warm skin toward moonlight
        return I.place(f, zoom=self.zoom(t))

    def hires_iris(self, t, sx, sy, sr, dil):
        """A002 aligned so its pupil sits on the footage pupil (sx, sy, sr), with pupil dilation factor dil."""
        ih, iw = self.iris.shape[:2]; px, py, pr = self.iris_pupil
        s = sr * W / (pr * iw)
        M = np.float32([[s, 0, sx * W - px * iw * s], [0, s, sy * H - py * ih * s]])
        im = cv2.warpAffine(self.iris, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT101)
        if dil != 1.0:  # radial remap: pupil grows, iris fibres compress toward the limbus
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            dx, dy = xx - sx * W, yy - sy * H; r = np.sqrt(dx * dx + dy * dy) + 1e-3; R = sr * W
            lim = R * 3.0
            rs = np.where(r < R * dil, r / dil, np.where(r < lim, R + (r - R * dil) * (lim - R) / (lim - R * dil), r))
            im = cv2.remap(im, sx * W + dx * rs / r, sy * H + dy * rs / r, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT101)
        return I.grade(im, gain=(0.92, 0.97, 1.04), sat=0.85)

    def reflection(self, t, sx, sy, sr, strength):
        """The city, refracted into the pupil (spherical bulge), as a dim reflection."""
        city = CITY.frame(2.45 if t < 2.45 else t)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dx, dy = (xx - sx * W) / (sr * W), (yy - sy * H) / (sr * W); r = np.sqrt(dx * dx + dy * dy)
        k = 0.55 * (1 - strength * 0.9)  # bulge relaxes as the pupil fills the frame
        rr = np.clip(r, 0, 1); f = (1 - k + k * rr * rr)
        mx = 0.5 + dx * f * 0.5 * (W / W); my = 0.5 + dy * f * 0.5 * (W / H)
        img = cv2.remap(city, (mx * W).astype(np.float32), (my * H).astype(np.float32), cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_REFLECT101)
        m = np.clip((1 - r) / 0.06, 0, 1)
        return img, m

    def render(self, t):
        dive = prog(t, self.DIVE0, self.DIVE1, "linear")
        sx, sy, sr = self.pupil_screen(t)
        base = self.footage(t)
        dil = 1 + 0.22 * prog(t, 1.56, 2.2, "io2")
        hand = prog(t, 1.62, 1.86, "io2")  # footage -> hi-res iris hand-off (inside the acceleration blur)
        if hand > 0:
            base = I.mix(base, self.hires_iris(t, sx, sy, sr, dil), hand)
        # reflection of the other world inside the pupil, from "dreams" (0.68)
        refl_k = prog(t, WT("dreams") - 0.06, WT("dreams") + 0.45, "io2") * 0.42
        if dive > 0: refl_k = 0.0  # the dive layer (b_from=0.42) takes over the reflection
        img, m = self.reflection(t, sx, sy, sr * dil if hand > 0 else sr, prog(t, 1.9, 2.45, "in2"))
        base = base + img * (m * refl_k)[..., None]
        # catchlight sweep across the cornea (sells the curved wet surface)
        if t > 0.5:
            hx = sx + sr * (0.9 - 1.6 * prog(t, 0.5, 2.0, "io2")); hy = sy - sr * 0.55
            spot = np.zeros((H, W), np.float32)
            cv2.ellipse(spot, (int(hx * W), int(hy * H)), (int(sr * W * 0.22), int(sr * W * 0.10)), -20, 0, 360, 1.0, -1, cv2.LINE_AA)
            base += I.blur(spot, sr * W * 0.06)[..., None] * 0.35 * prog(t, 0.45, 0.9)
        if dive <= 0: return base
        # dive: zoom-through into the pupil; B = the city at full frame
        u = ease_in_out(dive, 3) if dive < 1 else 1
        city = CITY.frame(max(t, 2.45))
        out = zoom_through(base, city, u, sx, sy, sr * dil, sr * dil * W / H, kind="circle",
                           rim=(1.0, 0.70, 0.40), rim_strength=0.5, blur_amt=0.35, b_from=0.42)
        out = out * (1 + 0.5 * math.sin(math.pi * prog(t, 2.15, 2.45)))  # exposure bloom crossing the portal
        return out

    def motion(self, t):
        return 1 if t < self.DIVE0 + 0.15 else 5


# ================================================================ 02 CITY
class S02(Shot):
    name, t0, t1 = "02_city", 2.45, 6.10

    def prepare(self):
        CITY.prepare(); S03a.prepare_shared()

    def render(self, t):
        f = CITY.frame(t)
        if t < 5.95: return f
        # dive into one lit window (after the roll the formerly upside-down city is upright)
        u = ease_in_out(prog(t, 5.95, 6.10, "linear"), 3)
        wx, wy, ww, wh = cfg("A001_window_after_roll", [0.5, 0.40, 0.035, 0.03])
        return zoom_through(f, S03A.frame(6.10), u, wx, wy, ww, wh, kind="rect", rim=(1.0, 0.75, 0.45), blur_amt=0.4)

    def motion(self, t):
        return 6 if 5.1 < t < 6.1 else (3 if t < 3.0 else 2)


# ================================================================ 03 UNFAMILIAR PLACES
class Place:
    """A still environment explored with a forward depth-parallax camera."""

    def __init__(self, aid, dolly, roll=None, ty=None, gamma=1.0, fog=None, grade_kw=None):
        self.aid, self.dolly, self.roll, self.ty, self.gamma, self.fogkw = aid, dolly, roll, ty, gamma, fog
        self.grade_kw = grade_kw or {}
        self.scene = None

    def prepare(self):
        if self.scene: return
        rgb = A.still(self.aid)
        self.scene = DepthScene(rgb, A.depth(self.aid, rgb.shape), 6, name=self.aid if A.available(self.aid) else None, gamma=self.gamma)

    def frame(self, t, **kw):
        self.prepare()
        rl = self.roll(t) if self.roll else 0.0
        f = self.scene.render(zoom=roll_cover(rl) * 1.01, roll=rl, dolly=self.dolly(t),
                              y=self.ty(t) if self.ty else 0.0, **kw)
        if self.fogkw: f = PR.apply_fog(f, t, **self.fogkw)
        return look(f, t, **self.grade_kw)


S03A = Place("A004", Track([(6.10, 0.10), (6.45, 0.30, "out3"), (6.85, 0.40, "io2"), (7.12, 0.62, "in3")]),
             fog=dict(color=(0.12, 0.10, 0.08), density=0.18, scale=1.5, seed=21, vertical=(0.3, 0.7)))
S03B = Place("A005", Track([(7.10, 0.12), (7.87, 0.62, "io2")]), roll=Track([(7.10, 0.0), (7.87, 2.5, "io2")]),
             fog=dict(color=(0.10, 0.14, 0.16), density=0.3, scale=1.2, seed=22, vertical=(0.5, 0.85)))
S03C = Place("A006", Track([(7.85, 0.18), (8.57, 0.42, "out2")]), ty=Track([(7.85, 0.0), (8.57, 0.03, "io2")]),
             fog=dict(color=(0.16, 0.15, 0.17), density=0.25, scale=1.3, seed=23, vertical=(0.6, 0.95)), grade_kw=dict(warmth=0.02))


class S03a(Shot):
    name, t0, t1 = "03a_corridor", 6.10, 7.10

    @staticmethod
    def prepare_shared():
        S03A.prepare()

    def prepare(self):
        S03A.prepare(); S03B.prepare()

    def render(self, t):
        f = S03A.frame(t)
        if t < 6.95: return f
        u = ease_in_out(prog(t, 6.95, 7.10, "linear"), 3)
        dx, dy, dw, dh = cfg("A004_far_door", [0.5, 0.47, 0.02, 0.035])
        return zoom_through(f, S03B.frame(7.10), u, dx, dy, dw, dh, rim=(0.9, 0.95, 1.0), rim_strength=1.2, blur_amt=0.4)

    def motion(self, t):
        return 5 if t < 6.3 or t > 6.9 else 2


class S03b(Shot):
    name, t0, t1 = "03b_platform", 7.10, 7.85

    def prepare(self):
        S03B.prepare(); S03C.prepare()

    def render(self, t):
        f = S03B.frame(t)
        fl = 1 - 0.12 * (math.sin(t * 61) > 0.85) - 0.06 * (math.sin(t * 23 + 1) > 0.9)  # fluorescent flicker
        f = f * fl
        if t < 7.72: return f
        u = ease_in_out(prog(t, 7.72, 7.85, "linear"), 3)
        vx, vy = cfg("A005_vanishing", [0.5, 0.48])
        return zoom_through(f, S03C.frame(7.85), u, vx, vy, 0.05, 0.03, rim_strength=0.3, blur_amt=0.45)

    def motion(self, t):
        return 4


class S03c(Shot):
    name, t0, t1 = "03c_street", 7.85, 8.55

    def prepare(self):
        S03C.prepare(); S03D_.prepare()

    def render(self, t):
        f = S03C.frame(t)
        if t < 8.45: return f
        u = ease_in_out(prog(t, 8.45, 8.55, "linear"), 2)
        vx, vy = cfg("A006_vanishing", [0.5, 0.59])
        return zoom_through(f, S03D_.frame(8.55), u, vx, vy, 0.06, 0.04, rim=(1.0, 0.7, 0.4), rim_strength=0.5, blur_amt=0.5)

    def motion(self, t):
        return 2 if t < 8.4 else 5


class DoorRoom:
    """A007 room + A007B door swinging open in 3D + A008 landscape behind the opening."""

    def __init__(self):
        self.ok = False

    def prepare(self):
        if self.ok: return
        s = A.still_srgb("A007")
        _, a = key_color(s, "green", choke=1, feather=1.0)
        self.hole = 1 - a
        self.room = I.srgb_to_lin(s)
        self.room_scene = DepthScene(self.room * (1 - self.hole[..., None]), A.depth("A007", s.shape), 4,
                                     name="A007" if A.available("A007") else None)
        self.quad = quad_from_mask(self.hole)  # tl, tr, br, bl in source px
        d = A.still_srgb("A007B"); fg, da = key_color(d, "magenta", choke=1, feather=1.0)
        ys, xs = np.nonzero(da > 0.5); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        self.door = I.rgba(I.srgb_to_lin(fg[y0:y1, x0:x1]), da[y0:y1, x0:x1])
        land = A.still("A008"); self.land = DepthScene(land, A.depth("A008", land.shape), 4, name="A008" if A.available("A008") else None, gamma=1.4)
        self.light = PR.Particles(n=90, seed=31, color=(1.0, 0.85, 0.6), size=1.6)
        self.ok = True

    def frame(self, t, push=None):
        self.prepare()
        z = 1.0 + 0.22 * prog(t, 8.55, 9.2, "io2") if push is None else push
        # landscape behind (deeper: moves less)
        land = self.land.render(zoom=1.05 + (z - 1) * 0.4, dolly=0.1 + 0.2 * prog(t, 8.55, 9.3, "out2"))
        room = self.room_scene.render(zoom=z)
        # hole mask in frame space follows the room's framing (layer 0 transform == room_scene base transform)
        Mh = I.affine(z, 0, 0, 0, (self.room.shape[1], self.room.shape[0]), (W, H), "cover")
        hole = cv2.warpAffine(self.hole, Mh, (W, H))
        out = I.mix_mask(room, land * 1.15, hole)
        # door panel hinged on the left edge of the opening, swinging toward the camera
        ang = 100 * prog(t, WT("never", 1) + 0.05, WT("before") + 0.1, "io3")
        q = cv2.transform(self.quad[None], Mh)[0]
        tl, tr, br, bl = q; wdt = np.linalg.norm(tr - tl); f = W * 1.6
        th = math.radians(ang); c, sn = math.cos(th), math.sin(th)
        def proj(p_left, frac):
            # point on the door at fraction 'frac' of its width; depth toward camera = frac*w*sin
            zc = frac * wdt * sn; x = p_left[0] + frac * wdt * c; cx, cy = W / 2, H / 2
            s = f / (f - zc); return np.float32([cx + (x - cx) * s, cy + (p_left[1] - cy) * s])
        if ang < 98:
            dst = np.float32([proj(tl, 0), proj(tl, 1), proj(bl, 1), proj(bl, 0)])
            dh, dw = self.door.shape[:2]
            Hm = cv2.getPerspectiveTransform(np.float32([[0, 0], [dw, 0], [dw, dh], [0, dh]]), dst)
            door = cv2.warpPerspective(self.door, Hm, (W, H), flags=cv2.INTER_LINEAR)
            door[..., :3] *= (0.55 + 0.45 * c)  # turns away from the moonlight as it opens
            out = I.over(out, door)
        # light from the other world spilling onto the floor + dust in the beam
        open_k = ang / 100
        if open_k > 0:
            beam = np.zeros((H, W), np.float32)
            pts = np.int32([bl, br, [br[0] + (br[0] - W / 2) * 0.8, H], [bl[0] + (bl[0] - W / 2) * 0.8, H]])
            cv2.fillPoly(beam, [pts], 1.0, cv2.LINE_AA)
            beam = I.fast_blur(beam * (1 - hole), 40 * H / 2560)
            out += beam[..., None] * np.float32([1.0, 0.85, 0.65]) * 0.5 * open_k
            out += self.light.render(t, intensity=0.6 * open_k) * (beam[..., None] * 1.5 + 0.2)
        return look(out, t)


S03D_ = DoorRoom()


class S03d(Shot):
    name, t0, t1 = "03d_door", 8.55, 9.20

    def prepare(self):
        S03D_.prepare()

    def render(self, t):
        f = S03D_.frame(t)
        if t < 9.0: return f
        u = ease_in_out(prog(t, 9.0, 9.2, "linear"), 3)
        q = S03D_.quad; Mh = I.affine(1.0 + 0.22 * prog(t, 8.55, 9.2, "io2"), 0, 0, 0, (S03D_.room.shape[1], S03D_.room.shape[0]), (W, H), "cover")
        qq = cv2.transform(q[None], Mh)[0]; cx, cy = qq[:, 0].mean() / W, qq[:, 1].mean() / H
        rw = (qq[:, 0].max() - qq[:, 0].min()) / W / 2; rh = (qq[:, 1].max() - qq[:, 1].min()) / H / 2
        return zoom_through(f, LANDSCAPE_FULL(t), u, cx, cy, rw, rh, rim_strength=0.4, blur_amt=0.3)

    def motion(self, t):
        return 3


def LANDSCAPE_FULL(t):
    S03D_.prepare()
    return look(S03D_.land.render(zoom=1.0, dolly=0.3 + 0.1 * prog(t, 9.0, 9.6)) * 1.1, t)


# ================================================================ 04 PEOPLE: floating prints
class S04(Shot):
    name, t0, t1 = "04_prints", 9.20, 11.50
    HERO = 3   # index of the print that flies into the lens (set in config after seeing A009)

    def prepare(self):
        s = A.still_srgb("A009"); fg, a = key_color(s, "magenta", tol=0.28, choke=2, feather=1.0)
        regs = regions((a > 0.5).astype(np.float32), min_area_frac=0.01, grow=0)
        regs = sorted(regs, key=lambda r: (int(r["cy"] * 3), r["cx"]))
        self.cards = []
        for r in regs[:6]:
            x, y, w, h = r["bbox"]
            self.cards.append(I.rgba(I.srgb_to_lin(fg[y:y + h, x:x + w]), a[y:y + h, x:x + w]))
        self.HERO = cfg("A009_hero", self.HERO)
        # 3D layout: (x, y, z, rotY, rotZ) camera at z=0 looking +z. Card 0 = landscape print from shot 03d.
        self.layout = [(-0.05, 0.02, 1.05, 0, 0),
                       (-0.62, -0.55, 2.6, 18, -6), (0.55, -0.85, 3.4, -22, 5), (-0.35, 0.65, 2.2, 12, 4),
                       (0.42, 0.30, 1.7, -16, -3), (-0.85, 0.15, 3.9, 25, 8), (0.80, 0.95, 3.0, -10, -7)]
        self.land_card = None
        self.parts = PR.Particles(n=80, seed=41, color=(0.85, 0.9, 1.0), size=1.4)
        S05.prepare_clip()

    def card_tex(self, i, t):
        if i == 0:
            if self.land_card is None:
                f = LANDSCAPE_FULL(9.2)
                small = cv2.resize(f, (720, 1280), interpolation=cv2.INTER_AREA)
                b = 30; card = np.ones((1280 + 2 * b, 720 + 2 * b, 3), np.float32) * I.srgb_to_lin(np.float32([0.92, 0.9, 0.86]))
                card[b:-b, b:-b] = small; self.land_card = I.rgba(card)
            return self.land_card
        return self.cards[(i - 1) % len(self.cards)]

    def project(self, tex, x, y, z, ry, rz, cam_x, cam_y, size=0.42):
        """Perspective-project a card (height `size` world units) at (x, y, z) with rotations, camera at (cam_x, cam_y, 0)."""
        h, w = tex.shape[:2]; hh = size / 2; hw = hh * w / h
        pts = np.float32([[-hw, -hh, 0], [hw, -hh, 0], [hw, hh, 0], [-hw, hh, 0]])
        a, b = math.radians(ry), math.radians(rz)
        Ry = np.float32([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
        Rz = np.float32([[math.cos(b), -math.sin(b), 0], [math.sin(b), math.cos(b), 0], [0, 0, 1]])
        P3 = pts @ (Rz @ Ry).T + np.float32([x - cam_x, y - cam_y, z])
        f = H * 0.9
        if (P3[:, 2] < 0.05).any(): return None
        p2 = np.float32([[W / 2 + p[0] / p[2] * f, H / 2 + p[1] / p[2] * f] for p in P3])
        Hm = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), p2)
        return cv2.warpPerspective(tex, Hm, (W, H), flags=cv2.INTER_LINEAR), float(P3[:, 2].mean()), math.cos(a)

    def render(self, t):
        u0 = prog(t, 9.2, 9.75, "out3")  # pull back from the landscape print into the collage
        cam_x = lerp(-0.05, 0.25, prog(t, 9.2, 11.3, "io2")) * (1 - (1 - u0) * 0.8)
        cam_y = lerp(0.02, -0.05, prog(t, 9.2, 11.3, "io2"))
        cam_z = lerp(0.93, 0.0, u0)
        orbit = lerp(-6, 6, prog(t, 9.2, 11.3, "io2"))
        bg = np.ones((H, W, 3), np.float32) * I.srgb_to_lin(np.float32([0.035, 0.05, 0.085]))
        bg = PR.apply_fog(bg, t, color=(0.06, 0.09, 0.14), density=0.5, scale=0.8, seed=44)
        focus = lerp(1.1, 2.4, prog(t, 9.5, 10.2, "io2")) if t < 10.3 else lerp(2.4, 1.7, prog(t, 10.3, 10.6, "io2"))
        hero_t = prog(t, WT("known") + 0.1, 11.48, "in3")
        items = []
        for i, (x, y, z, ry, rz) in enumerate(self.layout):
            ry2 = ry + orbit * (1 + 0.3 * i % 2) + 4 * math.sin(t * 0.8 + i)
            rz2 = rz + 2 * math.sin(t * 0.6 + i * 1.3)
            zz = z - cam_z; tex = self.card_tex(i, t)
            if i == self.HERO + 1 and hero_t > 0:
                # hero card turns to face us, flips (texture swaps to the sleeping man while edge-on) and flies to the lens
                flip = prog(t, WT("known") + 0.05, WT("known") + 0.55, "io3")
                ry2 = lerp(ry2, 180, flip); rz2 = lerp(rz2, 0, flip)
                if flip > 0.5: tex = self.sleeper_card()
                x = lerp(x, cam_x, hero_t); y = lerp(y, cam_y, hero_t); zz = lerp(zz, 0.36, hero_t)
            r = self.project(tex, x, y, zz, ry2, rz2, cam_x, cam_y)
            if r: items.append((r[1], r[0], i, r[2]))
        out = bg
        for depth, lay, i, facing in sorted(items, key=lambda q: -q[0]):
            lay = I.blur(lay, abs(depth - focus) * 5.0 * H / 2560)
            out = I.over(out, lay)
        out += self.parts.render(t, cam_x=cam_x * 0.3, intensity=0.35)
        out += PR.light_leak(t, strength=0.18, seed=4)
        f = look(out, t, warmth=0.03)
        if t > 11.30:  # hand-off: the hero print now fills the frame -> live footage of shot 05
            f = I.mix(f, S05_.frame(t), prog(t, 11.30, 11.50, "io2"))
        return f

    def sleeper_card(self):
        if not hasattr(self, "_sl"):
            f = S05_.frame(11.5); small = cv2.resize(f, (720, 1280), interpolation=cv2.INTER_AREA)
            self._sl = I.rgba(small)
        return self._sl

    def motion(self, t):
        return 2 if t < 9.8 else (4 if t > 10.5 else 1)


# ================================================================ 05 SLEEPER -> BRAIN
class Sleeper:
    def __init__(self):
        self.clip = None

    def prepare(self):
        if self.clip: return
        self.clip = Clip("assets/footage/original/mixkit_31411_2160.mp4", 1.7, src_in=0.15, speed=0.75,
                         crop=tuple(cfg("MK31411_crop", [1250, 0, 1820, 2160]))).prepare()

    def frame(self, t):
        self.prepare()
        tl = t - 11.5
        f = self.clip.get(max(0, tl))
        hx, hy = cfg("MK31411_head", [0.47, 0.30])
        f = I.place(f, zoom=1.0 + 0.16 * prog(t, 11.2, 13.2, "io2"), cx=0.5 + (hx - 0.5) * 0.3, cy=0.5 + (hy - 0.5) * 0.4)
        return look(I.grade(f, gain=(0.95, 0.98, 1.05), sat=0.8), t)


S05_ = Sleeper()


class S05(Shot):
    name, t0, t1 = "05_brain", 11.50, 14.75

    @staticmethod
    def prepare_clip():
        S05_.prepare()

    def prepare(self):
        S05_.prepare()
        b = A.still("A010"); self.brain = DepthScene(b, A.depth("A010", b.shape), 4, name="A010" if A.available("A010") else None)
        net = PR.neural_network_mask(A.still_srgb("A010"))
        self.net_src = net
        self.seeds = [(0.40, 0.45, 0.0), (0.62, 0.40, 0.25), (0.50, 0.58, 0.55), (0.33, 0.38, 0.8), (0.70, 0.52, 1.0),
                      (0.48, 0.47, WT("brain") - 13.35)]

    def brain_frame(self, t):
        orbit = math.sin((t - 12.9) * 0.9) * 0.05
        rl = lerp(-2, 2, prog(t, 12.9, 14.7))
        z = (1.0 + 0.18 * prog(t, 12.9, 14.6, "io2")) * roll_cover(rl)
        f = self.brain.render(zoom=z, tx=orbit, roll=rl, dolly=0.08)
        Mn = I.affine(z, -orbit * 0.5, 0, rl, (self.net_src.shape[1], self.net_src.shape[0]), (W, H), "cover")
        net = cv2.warpAffine(self.net_src, Mn, (W, H))
        f += PR.neural_pulses(t, net, self.seeds, 13.35, speed=0.32) * 1.6
        if t > WT("brain") - 0.1:  # global activation on "brain"
            f += I.blur(net, 3)[..., None] * np.float32([0.5, 0.9, 1.0]) * 0.5 * math.exp(-(t - WT("brain")) * 1.5) * prog(t, WT("brain") - 0.1, WT("brain") + 0.1)
        return look(f, t, sat=0.9)

    def render(self, t):
        if t < 12.9: return S05_.frame(t)
        hx, hy = cfg("MK31411_head_screen", [0.50, 0.27])
        if t < 13.45:  # x-ray radial reveal from the sleeper's head
            u = ease_in_out(prog(t, 12.9, 13.45, "linear"), 2)
            a, b = S05_.frame(t), self.brain_frame(t)
            yy, xx = np.ogrid[:H, :W]; d = np.sqrt(((xx / W - hx)) ** 2 + ((yy / H - hy) * H / W) ** 2)
            R = u * 1.6; m = np.clip((R - d) / 0.05, 0, 1).astype(np.float32)
            ring = np.exp(-((d - R) / 0.012) ** 2).astype(np.float32)
            return I.mix_mask(a, b, m) + ring[..., None] * np.float32([0.45, 0.9, 1.0]) * 0.8
        f = self.brain_frame(t)
        if t < 14.55: return f
        u = ease_in_out(prog(t, 14.55, 14.75, "linear"), 3)
        return zoom_through(f, S06_.frame(14.75), u, 0.48, 0.47, 0.01, 0.006, kind="circle", rim=(0.5, 0.9, 1.0), blur_amt=0.5)

    def motion(self, t):
        return 4 if t > 14.5 else 1


# ================================================================ 06 VOID OF DOORWAYS
class Void:
    def __init__(self):
        self.ok = False

    def prepare(self):
        if self.ok: return
        s = A.still_srgb("A011"); _, a = key_color(s, "green", choke=1, feather=1.0)
        self.hole = 1 - a; self.srgb = s
        self.regs = sorted(regions(self.hole, 0.0004, 1), key=lambda r: -r["area"])
        rgb = I.srgb_to_lin(s) * a[..., None]
        self.scene = DepthScene(rgb, A.depth("A011", s.shape), 5, name="A011" if A.available("A011") else None, gamma=1.2)
        # worlds per doorway, by doorway size rank (0 = largest). Override in dreams_config.json after seeing A011.
        names = cfg("A011_worlds", ["coast", "metro", "bedroom", "mountain", "lake"])
        self.world_names = names[:len(self.regs)]
        self.coast = Clip("assets/footage/original/mixkit_3299_2160.mp4", 7.5, src_in=1.0, speed=0.6,
                          crop=tuple(cfg("MK3299_crop", [1150, 0, 1700, 2160]))).prepare()
        self.stills = {}
        for k, aid in (("metro", "A013"), ("mountain", "A014"), ("lake", "A008"), ("bedroom", "A016")):
            im = A.still(aid); self.stills[k] = im
        self.metro_scene = DepthScene(self.stills["metro"], A.depth("A013", self.stills["metro"].shape), 5,
                                      name="A013" if A.available("A013") else None)
        self.parts = PR.Particles(n=120, seed=61, color=(0.85, 0.92, 1.0), size=1.6)
        self.ok = True

    dolly = Track([(14.75, 0.0), (17.10, 0.22, "out2"), (19.5, 0.22), (20.2, -0.08, "io3"), (21.9, 0.02, "io2")])
    roll = Track([(14.75, 2.5), (17.1, -1.0, "io3"), (21.9, 1.0, "io3")])

    def world(self, name, t, full=False):
        if name == "coast":
            f = self.coast.get(max(0, t - 14.75)); f = I.place(f, zoom=1.08 + 0.12 * prog(t, 17.1, 18.3, "out2"))
            return I.grade(f, sat=0.85, gain=(0.95, 1.0, 1.04))
        if name == "metro":
            return self.metro_scene.render(dolly=0.05 + 0.4 * prog(t, 17.9, 19.4, "out2"))
        im = self.stills[name]
        return I.place(im, zoom=1.05 + 0.03 * math.sin(t * 0.5))

    def frame(self, t, dim=None):
        self.prepare()
        dl, rl = self.dolly(t), self.roll(t)
        zc = roll_cover(rl) * 1.02
        f = self.scene.render(dolly=dl, roll=rl, zoom=zc)
        Mh = I.affine(zc, 0, 0, rl, (self.srgb.shape[1], self.srgb.shape[0]), (W, H), "cover")
        s_far = 1.0 / max(0.05, 1 - dl * 0.35)  # doorways sit at mid depth
        Mh2 = Mh.copy(); Mh2[:, :2] *= s_far; Mh2[:, 2] = (Mh[:, 2] - np.float32([W / 2, H / 2])) * s_far + np.float32([W / 2, H / 2])
        dim = 1 - 0.45 * prog(t, WT("evidence") - 0.2, WT("evidence") + 0.8, "io2") if dim is None else dim
        lights = np.zeros_like(f)
        for r, name in zip(self.regs, self.world_names):
            m = cv2.warpAffine(r["mask"], Mh2, (W, H))
            if m.max() < 0.01: continue
            wv = self.world(name, t) * dim
            f = I.mix_mask(f, wv, m)
            lights += I.fast_blur(wv * m[..., None], 50 * H / 2560)
        f += lights * 0.45  # light spill from the openings onto frames, water and mist
        f = PR.apply_fog(f, t, color=(0.10, 0.15, 0.20), density=0.28, scale=0.9, seed=66, vertical=(0.45, 0.85))
        f += self.parts.render(t, cam_x=rl * 0.002, zoom=1 + dl, intensity=0.45)
        return look(f, t, sat=lerp(0.95, 0.75, prog(t, WT("evidence") - 0.2, WT("evidence") + 0.8)))

    def door_rect(self, name, t):
        """Frame-space centre/half-size of the doorway showing `name` at time t."""
        self.prepare()
        idx = self.world_names.index(name); r = self.regs[idx]
        dl, rl = self.dolly(t), self.roll(t)
        Mh = I.affine(roll_cover(rl) * 1.02, 0, 0, rl, (self.srgb.shape[1], self.srgb.shape[0]), (W, H), "cover")
        s_far = 1.0 / max(0.05, 1 - dl * 0.35)
        x, y, w, h = r["bbox"]; pts = np.float32([[x, y], [x + w, y + h]])
        p = cv2.transform(pts[None], Mh)[0]; c = (p[0] + p[1]) / 2; c = (c - [W / 2, H / 2]) * s_far + [W / 2, H / 2]
        hw = abs(p[1][0] - p[0][0]) * s_far / 2; hh = abs(p[1][1] - p[0][1]) * s_far / 2
        return c[0] / W, c[1] / H, hw / W, hh / H


S06_ = Void()


class S06(Shot):
    name, t0, t1 = "06_doorways", 14.75, 21.90

    def prepare(self):
        S06_.prepare(); S07_.prepare()

    def render(self, t):
        V = S06_
        T_IN, T_HOP, T_OUT0, T_OUT1 = WT("windows") - 0.10, WT("alternate") + 0.05, WT("theres", 2) - 0.25, WT("theres", 2) + 0.45
        if t < T_IN:
            return V.frame(t)
        if t < T_IN + 0.45:  # fly into the coastal-city doorway ("windows")
            u = ease_in_out(prog(t, T_IN, T_IN + 0.45, "linear"), 3)
            return zoom_through(V.frame(t), look(V.world("coast", t), t), u, *V.door_rect("coast", t), rim=(0.8, 0.95, 1.0), blur_amt=0.35)
        if t < T_HOP:
            return look(V.world("coast", t), t)
        if t < T_HOP + 0.4:  # portal opens in the fog of the coastal city -> metropolis ("alternate realities")
            u = ease_in_out(prog(t, T_HOP, T_HOP + 0.4, "linear"), 3)
            return zoom_through(look(V.world("coast", t), t), look(V.world("metro", t), t), u, 0.55, 0.42, 0.04, 0.04 * W / H,
                                kind="circle", rim=(1.0, 0.8, 0.5), rim_strength=1.0, blur_amt=0.3)
        if t < T_OUT0:
            return look(V.world("metro", t), t, warmth=0.02)
        if t < T_OUT1:  # pull back out through the metropolis doorway into the void ("no scientific evidence")
            u = 1 - ease_in_out(prog(t, T_OUT0, T_OUT1, "linear"), 3)
            return zoom_through(V.frame(t), look(V.world("metro", t), t), u, *V.door_rect("metro", t), rim=(1.0, 0.8, 0.5), blur_amt=0.3)
        if t < 21.45:
            return V.frame(t)
        u = ease_in_out(prog(t, 21.45, 21.90, "linear"), 3)  # into the dream-bedroom doorway -> shot 07
        return zoom_through(V.frame(t), S07_.frame(21.90), u, *V.door_rect("bedroom", t), rim=(1.0, 0.8, 0.55), blur_amt=0.3)

    def motion(self, t):
        T_IN = WT("windows") - 0.10
        for a, b in ((T_IN, T_IN + 0.45), (WT("alternate") + 0.05, WT("alternate") + 0.45), (WT("theres", 2) - 0.25, WT("theres", 2) + 0.45), (21.45, 21.9)):
            if a <= t <= b: return 5
        return 1


# ================================================================ 07 REALITY SPLIT + TIME FREEZE
class Split:
    def __init__(self):
        self.ok = False

    def prepare(self):
        if self.ok: return
        crop = tuple(cfg("MK3111_crop", [1350, 0, 2200, 2160]))
        self.crop = crop
        self.clip = Clip("assets/footage/original/mixkit_3111_2160.mp4", 8.6, src_in=2.0, speed=0.8, crop=crop).prepare()
        dream = A.still("A016")  # aligned to the 3840x2160 footage frame (prepare_assets.py does the homography)
        x, y, w, h = crop
        dfull = cv2.resize(dream, (3840, 2160), interpolation=cv2.INTER_CUBIC)
        self.dream = dfull[y:y + h, x:x + w]
        self.freeze_t = WT("true") + 0.05
        fr = self.clip.get(self.freeze_t - 21.90)
        dp = cv2.imread(P("cache", "depth", "REF_A016_bedroom_from_footage.depth.png"), cv2.IMREAD_UNCHANGED)
        dp = (dp.astype(np.float32) / 65535)[y:y + h, x:x + w] if dp is not None else np.full((h, w), 0.5, np.float32)
        self.dp = dp
        self.real_frozen = DepthScene(fr, dp, 5)
        self.dream_scene = DepthScene(self.dream, dp, 5)
        self.parts = PR.Particles(n=140, seed=71, color=(1.0, 0.85, 0.6), size=1.8)
        self.ok = True

    pan = Track([(21.90, -0.10), (24.65, 0.12, "io2")])     # camera arc: from the bed toward the window
    arc = Track([(21.90, -1.5), (24.65, 1.5, "io2")])

    def split_mask(self, t):
        # diagonal seam (top-right = dream). It sweeps as the camera arcs; full dream reveal never happens: it's a choice.
        u = lerp(0.62, 0.42, prog(t, 21.9, 24.4, "io2"))
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        wav = 0.015 * np.sin(yy / H * 9 + t * 1.7)
        s = (xx / W) * 0.75 + (1 - yy / H) * 0.45 - (u + 0.15) + wav
        return np.clip(s / 0.012 + 0.5, 0, 1), np.exp(-(s / 0.006) ** 2)

    def frame(self, t):
        self.prepare()
        frozen = t >= self.freeze_t
        x, rl = self.pan(t), self.arc(t)
        if not frozen:
            zc = roll_cover(rl) * 1.01
            real = I.place(self.clip.get(t - 21.90), zoom=zc, x=0, roll=rl, cx=0.5 + x * 0.5)
            dream = self.dream_scene.render(zoom=zc, roll=rl, cx=0.5 + x * 0.5)
        else:  # time freeze: the room stops, the camera keeps moving (2.5D bullet time on the frozen frame)
            k = t - self.freeze_t
            zc = roll_cover(rl) * (1.03 + 0.02 * k)
            real = self.real_frozen.render(zoom=zc, roll=rl, cx=0.5 + x * 0.5, tx=-0.05 * k)
            dream = self.dream_scene.render(zoom=zc, roll=rl, cx=0.5 + x * 0.5, tx=-0.05 * k)
        m, seam = self.split_mask(t)
        real = I.grade(real, sat=0.85, gain=(1.0, 0.99, 0.97))
        dream = dream + self.parts.render(t, cam_x=x * 0.2, intensity=0.55, freeze_at=self.freeze_t)
        f = I.mix_mask(real, dream, m) + seam[..., None] * np.float32([1.0, 0.82, 0.6]) * 1.3
        # heartbeat in the silence: two subtle exposure pulses
        for hb in cfg("heartbeats", [23.95, 24.40]):
            f = f * (1 + 0.06 * math.exp(-((t - hb) / 0.06) ** 2))
        return look(f, t)


S07_ = Split()


class S07(Shot):
    name, t0, t1 = "07_split", 21.90, 24.65

    def prepare(self):
        S07_.prepare(); S08_.prepare()

    def render(self, t):
        f = S07_.frame(t)
        if t < 24.30: return f
        u = ease_in_out(prog(t, 24.30, 24.65, "linear"), 2)
        return light_wipe(f, S08_.frame(24.65), u, angle=-35)

    def motion(self, t):
        return 1


# ================================================================ 08 TWO DOORS -> BACK INTO THE EYE (loop)
class Doors:
    def __init__(self):
        self.ok = False

    def prepare(self):
        if self.ok: return
        s = A.still_srgb("A017"); _, a = key_color(s, "green", choke=1, feather=1.0)
        self.hole = 1 - a; self.srgb = s
        regs = regions(self.hole, 0.001, 1)
        self.left, self.right = regs[0], regs[-1]
        self.scene = DepthScene(I.srgb_to_lin(s) * a[..., None], A.depth("A017", s.shape), 5, name="A017" if A.available("A017") else None)
        S07_.prepare(); CITY.prepare()
        self.parts = PR.Particles(n=90, seed=81, color=(1.0, 0.82, 0.55), size=1.7)
        self.ok = True

    dolly = Track([(24.65, 0.0), (27.6, 0.12, "out2")])

    def M(self, t):
        dl = self.dolly(t)
        return I.affine(1.0 + dl * 0.5, 0, 0, 0, (self.srgb.shape[1], self.srgb.shape[0]), (W, H), "cover")

    def rect(self, r, t):
        x, y, w, h = r["bbox"]; p = cv2.transform(np.float32([[[x, y], [x + w, y + h]]]), self.M(t))[0]
        return (p[0][0] + p[1][0]) / 2 / W, (p[0][1] + p[1][1]) / 2 / H, (p[1][0] - p[0][0]) / 2 / W, (p[1][1] - p[0][1]) / 2 / H

    def frame(self, t):
        self.prepare()
        dl = self.dolly(t)
        f = self.scene.render(zoom=1.0 + dl * 0.5, dolly=dl * 0.2)
        M = self.M(t)
        ml = cv2.warpAffine(self.left["mask"], M, (W, H)); mr = cv2.warpAffine(self.right["mask"], M, (W, H))
        ordinary = I.grade(I.place(S07_.clip.get(min(8.5, 2.75 + (t - 24.65) * 0.8)), zoom=1.15), sat=0.8, gain=(1.0, 0.98, 0.95))
        dream = CITY.frame(t, late=True)
        att = prog(t, WT("version", 2) - 0.2, WT("choose") + 0.2, "io2")  # attention shifts from left door to right door
        ordinary = I.blur(ordinary * lerp(1.0, 0.7, att), 6 * att * H / 2560)
        f = I.mix_mask(f, ordinary, ml); f = I.mix_mask(f, dream * lerp(0.9, 1.2, att), mr)
        f += I.fast_blur(ordinary * ml[..., None], 60 * H / 2560) * 0.35 + I.fast_blur(dream * mr[..., None], 60 * H / 2560) * lerp(0.4, 0.7, att)
        f = PR.apply_fog(f, t, color=(0.09, 0.12, 0.17), density=0.30, scale=0.9, seed=88, vertical=(0.55, 0.95))
        f += self.parts.render(t, intensity=0.4)
        return look(f, t)


S08_ = Doors()


class S08(Shot):
    name, t0, t1 = "08_doors_loop", 24.65, 30.0
    PUSH0, PUSH1 = 27.75, 29.10
    OUT0, OUT1 = 29.10, 29.55
    T_EYE = 0.55          # shot-01 time whose eye pose (open, src 1.90) we return to

    def prepare(self):
        S08_.prepare()
        self.eye = S01_REF
        self.eye.prepare()
        # reversed eyelid opening: src 1.87 (open) at 29.55 -> src ~1.37 (closed) at the last frame, ~= frame 0 (src 1.35)
        d = 30.0 - self.OUT1
        self.close = Clip("assets/footage/original/mixkit_4257_1080.mp4", d, crop=S01.CROP,
                          src_time=lambda tl, d=d: S01.SRC_IN + 0.02 + 0.50 * (1 - tl / d), name="eye_close").prepare()

    def render(self, t):
        if t < self.PUSH0: return S08_.frame(t)
        if t < self.PUSH1:  # slow push into the dream doorway
            u = ease_in_out(prog(t, self.PUSH0, self.PUSH1, "linear"), 3)
            return zoom_through(S08_.frame(t), CITY.frame(t, late=True), u, *S08_.rect(S08_.right, t), rim=(1.0, 0.8, 0.5), blur_amt=0.25)
        e = self.eye; T0 = self.T_EYE
        sx, sy, sr = e.pupil_screen(T0)
        if t < self.OUT1:  # pull back OUT of the pupil: the city shrinks into the eye (reverse pupil portal)
            u = 1 - ease_in_out(prog(t, self.OUT0, self.OUT1, "linear"), 3)
            eye = I.mix(e.hires_iris(T0, sx, sy, sr, 1.0), e.footage(T0), prog(t, 29.30, self.OUT1, "io2"))
            return zoom_through(eye, CITY.frame(t, late=True), u, sx, sy, sr, sr * W / H, kind="circle",
                                rim=(1.0, 0.7, 0.4), rim_strength=0.8, blur_amt=0.3)
        f = self.close.get(t - self.OUT1)  # the eye closes: last frame lands on frame 0
        f = I.sharpen(f, 0.35, 1.6); f = I.grade(f, gain=(0.92, 0.97, 1.04), sat=0.85, contrast=1.04)
        return I.place(f, zoom=lerp(S01.zoom(T0), 1.0, prog(t, self.OUT1, 30.0, "io2")))

    def motion(self, t):
        return 4 if self.PUSH1 - 0.3 < t < self.OUT1 + 0.05 else 1


S01_REF = S01()


# ================================================================ captions & integrated typography
CAPS = None


def overlay(t):
    global CAPS
    if CAPS is None:
        CAPS = Captions(P("voiceover", "narration_words.json"), phrases=P("voiceover", "script", "caption_phrases.json"),
                        accents={"dreams", "another", "places", "people", "brain", "windows", "alternate", "realities",
                                 "evidence", "imagine", "choose"},
                        hidden=[(WT("in", 2, end=True) + 0.05, 30.0)])
    out = [CAPS.layer(t)]
    out.append(title("BRAIN ACTIVITY", t, WT("brain") - 0.05, 14.55, y=0.125, size=54, color=TEAL, tracking=0.22, glow=0.25))
    out.append(title("ILLUSTRATION", t, WT("brain") + 0.15, 14.55, y=0.158, size=26, font_path=FONT_MED, tracking=0.3, opacity=0.7))
    out.append(title("SPECULATIVE IDEA — NOT SCIENTIFICALLY PROVEN", t, WT("theres", 2) + 0.05, 21.55, y=0.135, size=34,
                     font_path=FONT_SEMI, tracking=0.16, opacity=0.92))
    out.append(title("WHICH LIFE WOULD YOU CHOOSE?", t, WT("in", 2, end=True) + 0.1, 29.0, y=0.80, size=60, color=WHITE,
                     tracking=0.14, track_from=0.5, glow=0.15, dur_in=0.9))
    if A.PENDING:  # never ship a placeholder: every frame says so while any generated asset is missing
        out.append(title("PLACEHOLDER: " + " ".join(sorted(A.PENDING)), t, -1, None, y=0.04, size=30, color=(255, 80, 80), tracking=0.05))
    return out


def build():
    shots = [S01_REF, S02(), S03a(), S03b(), S03c(), S03d(), S04(), S05(), S06(), S07(), S08()]
    return Film(shots, post=post, overlay=overlay)

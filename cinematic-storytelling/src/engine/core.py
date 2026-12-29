"""Core constants, easing curves and keyframe tracks.

Everything time-based in the engine is expressed in SECONDS (float), never frames, so timing can follow the
narration's word timestamps directly. Frames exist only in the renderer.
"""
import math, os

FPS = 30
DURATION = 30.0
FULL_W, FULL_H = int(os.environ.get("FULL_W", 1440)), int(os.environ.get("FULL_H", 2560))
# RENDER_SCALE=0.5 gives fast 720x1280 previews with identical framing (all geometry is resolution independent).
SCALE = float(os.environ.get("RENDER_SCALE", "1.0"))
W, H = int(round(FULL_W * SCALE)), int(round(FULL_H * SCALE))
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def P(*parts):
    """Path relative to the project root."""
    return os.path.join(ROOT, *parts)


# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(t):
    t = clamp(t); return t * t * (3 - 2 * t)


def smootherstep(t):
    t = clamp(t); return t * t * t * (t * (t * 6 - 15) + 10)


def ease_in(t, p=3):
    return clamp(t) ** p


def ease_out(t, p=3):
    return 1 - (1 - clamp(t)) ** p


def ease_in_out(t, p=3):
    t = clamp(t)
    return 0.5 * (2 * t) ** p if t < 0.5 else 1 - 0.5 * (2 - 2 * t) ** p


def expo_in(t):
    t = clamp(t); return 0.0 if t == 0 else 2 ** (10 * t - 10)


def expo_out(t):
    t = clamp(t); return 1.0 if t == 1 else 1 - 2 ** (-10 * t)


def expo_in_out(t):
    t = clamp(t)
    if t in (0.0, 1.0): return t
    return 2 ** (20 * t - 10) / 2 if t < 0.5 else (2 - 2 ** (-20 * t + 10)) / 2


def back_out(t, s=1.4):
    t = clamp(t) - 1; return 1 + t * t * ((s + 1) * t + s)


EASES = dict(linear=clamp, smooth=smoothstep, smoother=smootherstep, in2=lambda t: ease_in(t, 2), in3=ease_in,
             out2=lambda t: ease_out(t, 2), out3=ease_out, io2=lambda t: ease_in_out(t, 2), io3=ease_in_out,
             io4=lambda t: ease_in_out(t, 4), expo_in=expo_in, expo_out=expo_out, expo_io=expo_in_out, back=back_out)


def prog(t, t0, t1, ease="smooth"):
    """Eased 0..1 progress of time t across [t0, t1]."""
    if t1 <= t0: return 1.0 if t >= t1 else 0.0
    return EASES[ease]((t - t0) / (t1 - t0))


class Track:
    """Keyframed scalar: Track([(t, value, ease_into_this_key), ...]).
    The ease named on a key shapes the segment that ARRIVES at that key. Values may be multiplicative (zoom):
    pass log=True to interpolate in log space so zooms feel constant-speed instead of decelerating."""

    def __init__(self, keys, log=False):
        self.keys = sorted([(k[0], k[1], k[2] if len(k) > 2 else "io3") for k in keys])
        self.log = log

    def __call__(self, t):
        k = self.keys
        if t <= k[0][0]: return k[0][1]
        if t >= k[-1][0]: return k[-1][1]
        for (t0, v0, _), (t1, v1, e) in zip(k, k[1:]):
            if t0 <= t <= t1:
                u = EASES[e]((t - t0) / (t1 - t0))
                if self.log: return math.exp(lerp(math.log(v0), math.log(v1), u))
                return lerp(v0, v1, u)


class Cam:
    """2D virtual camera: zoom (1 = frame fits), pan x/y in output-frame fractions, roll in degrees.
    Tracks may be constants or Track objects."""

    def __init__(self, zoom=1.0, x=0.0, y=0.0, roll=0.0):
        self.z, self.x, self.y, self.r = zoom, x, y, roll

    @staticmethod
    def _v(v, t):
        return v(t) if callable(v) else v

    def at(self, t):
        return dict(zoom=self._v(self.z, t), x=self._v(self.x, t), y=self._v(self.y, t), roll=self._v(self.r, t))


def handheld(t, amp=0.002, rot=0.15, seed=0.0):
    """Very subtle, smooth 'operated camera' drift (sum of slow sines). Not random shake."""
    s = seed
    x = amp * (math.sin(t * 0.9 + s) * 0.6 + math.sin(t * 2.3 + 1.7 * s) * 0.4)
    y = amp * (math.sin(t * 0.7 + 2.1 + s) * 0.6 + math.sin(t * 1.9 + 0.4 * s) * 0.4)
    r = rot * (math.sin(t * 0.5 + 0.8 + s) * 0.7 + math.sin(t * 1.3 + s) * 0.3)
    return x, y, r


def roll_cover(roll_deg, w=None, h=None):
    """Zoom needed so a frame-sized image rotated by roll_deg still covers the whole frame."""
    w, h = w or W, h or H
    a = math.radians(roll_deg % 180); c, s = abs(math.cos(a)), abs(math.sin(a))
    return max(c + (h / w) * s, c + (w / h) * s)

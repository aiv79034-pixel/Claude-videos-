"""Stock-footage access for the compositor.

Clip(...).prepare() decodes ONLY the needed source time range, crops the needed region at native resolution, and
writes one cached frame per OUTPUT frame time (30 fps). Frames between source frames (24 fps -> 30 fps, or speed
ramps) are synthesised with DIS optical-flow interpolation, not duplicated (no 3:2 judder) and not cross-faded
(no ghosting). Renders then just read cache files, so worker processes stay light.
"""
import os, json, hashlib, subprocess, numpy as np, cv2
from .core import FPS, P
from . import img as I


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
                          "stream=width,height,r_frame_rate", "-of", "json", path], capture_output=True, text=True).stdout
    s = json.loads(out)["streams"][0]; n, d = s["r_frame_rate"].split("/")
    return s["width"], s["height"], float(n) / float(d)


def decode_range(path, t0, t1, crop=None):
    """Decode source frames in [t0, t1] (seconds) as uint8 RGB arrays at native fps. crop = (x, y, w, h)."""
    sw, sh, fps = probe(path)
    x, y, w, h = crop or (0, 0, sw, sh)
    vf = f"crop={w}:{h}:{x}:{y}"
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{max(0, t0 - 0.5):.3f}", "-i", path, "-ss", f"{min(0.5, t0):.3f}",
           "-t", f"{t1 - t0 + 2 / fps:.3f}", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    n = len(raw) // (w * h * 3)
    return np.frombuffer(raw, np.uint8)[: n * w * h * 3].reshape(n, h, w, 3), fps


_DIS = None


def flow_interp(a, b, f):
    """Optical-flow interpolation between uint8 frames a and b at fraction f (0..1)."""
    global _DIS
    if f < 0.02: return a
    if f > 0.98: return b
    if _DIS is None:
        _DIS = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    sc = 0.5  # flow at half res is plenty for footage motion
    ga = cv2.cvtColor(cv2.resize(a, None, fx=sc, fy=sc), cv2.COLOR_RGB2GRAY)
    gb = cv2.cvtColor(cv2.resize(b, None, fx=sc, fy=sc), cv2.COLOR_RGB2GRAY)
    fab = cv2.resize(_DIS.calc(ga, gb, None), (a.shape[1], a.shape[0])) / sc
    fba = cv2.resize(_DIS.calc(gb, ga, None), (a.shape[1], a.shape[0])) / sc
    h, w = a.shape[:2]; gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    wa = cv2.remap(a, gx - fab[..., 0] * f, gy - fab[..., 1] * f, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    wb = cv2.remap(b, gx - fba[..., 0] * (1 - f), gy - fba[..., 1] * (1 - f), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return (wa.astype(np.float32) * (1 - f) + wb.astype(np.float32) * f + 0.5).astype(np.uint8)


class Clip:
    """A piece of stock footage mapped onto the output timeline.
    src_time(t_local) -> source seconds (default: src_in + t_local * speed). Use a function for speed ramps / reverse.
    crop: region of the source in pixels (x, y, w, h); keep it generous so the virtual camera can move."""

    def __init__(self, path, duration, src_in=0.0, speed=1.0, crop=None, src_time=None, name=None):
        self.path = path if os.path.isabs(path) else P(path)
        self.duration, self.crop = duration, crop
        self.src_time = src_time or (lambda t, a=src_in, s=speed: a + t * s)
        key = json.dumps([self.path, duration, crop, [round(self.src_time(i / FPS), 4) for i in range(int(duration * FPS) + 2)]])
        self.name = name or os.path.basename(self.path).rsplit(".", 1)[0]
        self.dir = P("cache", "clips", f"{self.name}_{hashlib.md5(key.encode()).hexdigest()[:10]}")
        self.n = int(round(duration * FPS)) + 1

    def prepare(self):
        if os.path.exists(os.path.join(self.dir, "done")): return self
        os.makedirs(self.dir, exist_ok=True)
        times = [self.src_time(i / FPS) for i in range(self.n)]
        lo, hi = min(times), max(times)
        frames, fps = decode_range(self.path, lo, hi, self.crop)
        for i, st in enumerate(times):
            p = (st - lo) * fps; k = int(np.floor(p)); f = p - k
            k = min(max(k, 0), len(frames) - 1); k2 = min(k + 1, len(frames) - 1)
            fr = flow_interp(frames[k], frames[k2], f) if k2 != k else frames[k]
            cv2.imwrite(os.path.join(self.dir, f"{i:04d}.png"), fr[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1])
        open(os.path.join(self.dir, "done"), "w").write("ok")
        return self

    def get(self, t_local):
        """Linear-light float32 frame of the cropped region at local time t (seconds)."""
        i = int(round(min(max(t_local, 0), self.duration) * FPS))
        i = min(i, self.n - 1)
        return I.load_rgb(os.path.join(self.dir, f"{i:04d}.png"))

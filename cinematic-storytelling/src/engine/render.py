"""Timeline renderer.

A film = list of Shot objects + a post() function + an optional caption/typography overlay.
- Shot.render(t) returns a linear RGB frame for GLOBAL time t (seconds) inside [t0, t1).
- Overlapping shots: the later shot's blend(t, prev_frame, own_frame) composes the transition.
- Motion blur: Shot.motion(t) -> number of sub-frame samples (1 = none). Samples cover a 180-degree shutter
  (half a frame), so blur is physically consistent with the actual camera/object motion.
Frames are rendered in parallel (fork, 4 workers) and piped to FFmpeg: H.264 High, yuv420p, Rec.709 tagged,
CRF 17, 30 fps, AAC 48 kHz audio muxed if given.
"""
import os, sys, time, subprocess, numpy as np, multiprocessing as mp
from .core import FPS, W, H, DURATION, P
from . import img as I


class Shot:
    name = "shot"
    t0 = 0.0
    t1 = 0.0

    def prepare(self):  # heavy one-time loading (runs before forking)
        pass

    def render(self, t):
        raise NotImplementedError

    def motion(self, t):
        return 1

    def blend(self, t, prev, own):  # transition from previous shot while overlapping
        return own


class Film:
    def __init__(self, shots, post=None, overlay=None, duration=DURATION):
        self.shots = sorted(shots, key=lambda s: s.t0); self.post = post; self.overlay = overlay; self.duration = duration

    def prepare(self):
        for s in self.shots:
            t = time.time(); s.prepare(); print(f"prepared {s.name} in {time.time() - t:.1f}s", flush=True)

    def _shot_frame(self, s, t):
        n = max(1, int(s.motion(t)))
        if n == 1: return s.render(t)
        acc = None
        for i in range(n):
            tt = t + ((i + 0.5) / n - 0.5) * 0.5 / FPS
            f = s.render(tt); acc = f if acc is None else acc + f
        return acc / n

    def frame(self, i):
        t = i / FPS
        active = [s for s in self.shots if s.t0 <= t < s.t1]
        if not active: return np.zeros((H, W, 3), np.float32)
        out = self._shot_frame(active[0], t)
        for s in active[1:]:
            out = s.blend(t, out, self._shot_frame(s, t))
        if self.post: out = self.post(out, t)
        if self.overlay:
            for lay in self.overlay(t):
                if lay is not None: out = I.over(out, lay)
        return out


_FILM = None


def _work(i):
    f = _FILM.frame(i)
    return i, I.to_srgb8(f).tobytes()


def render(film, out_path, frames=None, audio=None, crf=17, workers=4, preset="slow", stills_dir=None, stills=()):
    """Render frames (iterable of indices, default all) to out_path (mp4). stills: frame indices also saved as JPG."""
    global _FILM
    _FILM = film
    frames = list(frames if frames is not None else range(int(round(film.duration * FPS))))
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if audio: cmd += ["-i", audio]
    cmd += ["-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-profile:v", "high", "-pix_fmt", "yuv420p",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
            "-x264-params", "aq-mode=3:deblock=-1,-1", "-movflags", "+faststart"]
    if audio: cmd += ["-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-shortest"]
    cmd += [out_path]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    ctx = mp.get_context("fork")
    with ctx.Pool(workers) as pool:
        for n, (i, buf) in enumerate(pool.imap(_work, frames, chunksize=1)):
            enc.stdin.write(buf)
            if stills_dir and i in stills:
                os.makedirs(stills_dir, exist_ok=True)
                a = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
                import cv2; cv2.imwrite(os.path.join(stills_dir, f"f{i:04d}.jpg"), a[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
            if n % 30 == 0:
                el = time.time() - t0
                print(f"frame {n + 1}/{len(frames)}  {el:.0f}s  eta {el / (n + 1) * (len(frames) - n - 1):.0f}s", flush=True)
    enc.stdin.close(); enc.wait()
    print(f"wrote {out_path} in {time.time() - t0:.0f}s")


def stills(film, indices, out_dir):
    """Render individual frames to JPG (for QC) without encoding a video."""
    import cv2
    os.makedirs(out_dir, exist_ok=True)
    for i in indices:
        a = I.to_srgb8(film.frame(i)); cv2.imwrite(os.path.join(out_dir, f"f{i:04d}.jpg"), a[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])

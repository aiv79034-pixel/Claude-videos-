"""Frame compositor and parallel renderer.

Order per frame (matches the reference layering):
  1. Earth (ray-cast globe / satellite map)            -- world space
  2. Territory layers (fills, flags, borders, fronts)   -- world space
  3. Flag characters + attached labels                  -- anchored to lat/lon
  4. Per-pixel motion blur from true camera motion      (dives get radial blur,
     spins directional blur, holds stay sharp)
  5. Map labels, counters                               -- screen space
  6. Narration captions                                 -- screen space, always sharp
"""
import math
import multiprocessing as mp
import os
import subprocess
import time

import cv2
import numpy as np

from . import config as C
from .anim import ease, env, pop_scale, unpop_scale
from .earth import EarthRenderer, project
from .flagart import FlagSprite, alpha_blit
from .text import Captions, over, serif_label, shadow, speech_label, counter_block

FPS = C.FPS


# ----------------------------------------------------------------------------- actors
class FlagActor:
    """A flag character glued to a place on Earth.
    path      : [(t, lat, lon)] (one entry = fixed); moves are eased between entries
    size      : flag height as a fraction of frame width at reference altitude `alt_ref`
    emotions  : [(t, emotion)]   poses: [(t, pose)]
    says      : [(t0, t1, text)] silent speech labels
    bounces   : [t]  little hop;  shake: [(t0, t1)]
    screen    : (x_frac, y_frac) to pin in screen space instead of on the map
    """

    def __init__(self, code, path, t_in, t_out=1e9, size=0.075, alt_ref=1.0, zoom_exp=0.45, emotions=(),
                 poses=(), says=(), bounces=(), shakes=(), screen=None, grow=(), max_size=0.42, min_size=0.03):
        self.code, self.path, self.t_in, self.t_out = code, list(path), t_in, t_out
        self.size, self.alt_ref, self.zoom_exp = size, alt_ref, zoom_exp
        self.emotions, self.poses = sorted(emotions) or [(0, "neutral")], sorted(poses) or [(0, "none")]
        self.says, self.bounces, self.shakes, self.screen = says, bounces, shakes, screen
        self.grow = sorted(grow)  # [(t, size_multiplier)]
        self.max_size, self.min_size = max_size, min_size
        self.sprite = FlagSprite(code)

    def _pick(self, seq, t):
        cur = seq[0][1]
        for tt, v in seq:
            if t >= tt:
                cur = v
        return cur

    def pos(self, t):
        p = self.path
        if len(p) == 1 or t <= p[0][0]:
            return p[0][1], p[0][2]
        for a, b in zip(p, p[1:]):
            if a[0] <= t < b[0]:
                q = ease((t - a[0]) / (b[0] - a[0]))
                return a[1] + (b[1] - a[1]) * q, a[2] + (b[2] - a[2]) * q
        return p[-1][1], p[-1][2]

    def grow_mult(self, t):
        m = 1.0
        prev_t, prev_m = None, 1.0
        for tt, mm in self.grow:
            if t >= tt + 0.35:
                prev_m = mm
            elif t >= tt:
                q = ease((t - tt) / 0.35, "outback")
                return prev_m + (mm - prev_m) * q
        return prev_m

    def draw(self, img, view, t, W, H):
        if t < self.t_in or t > self.t_out + 0.2:
            return img
        if self.screen:
            x, y, vis = self.screen[0] * W, self.screen[1] * H, True
            scale_alt = 1.0
            limb = 1.0
        else:
            lat, lon = self.pos(t)
            x, y, vis = project(view, lat, lon, W, H)
            x, y, vis = float(x), float(y), bool(vis)
            if not vis:
                return img
            scale_alt = (self.alt_ref / view.alt) ** self.zoom_exp
            # fade near the limb of the globe
            from .earth import ll2vec
            pos, fwd, _, _ = view.basis()
            n = ll2vec(lat, lon)
            v = pos - n
            limb = float(np.clip((np.dot(n, v / np.linalg.norm(v)) - 0.08) / 0.25, 0, 1))
        size = self.size * scale_alt * self.grow_mult(t)
        size = min(max(size, self.min_size), self.max_size)
        h = size * W
        s = pop_scale(t, self.t_in) * unpop_scale(t, self.t_out)
        if s <= 0.01 or limb <= 0.01:
            return img
        for b in self.bounces:
            if 0 <= t - b < 0.45:
                y -= math.sin(math.pi * (t - b) / 0.45) * h * 0.35
        rot = 0.0
        for a, bb in self.shakes:
            if a <= t < bb:
                x += math.sin(t * 60) * h * 0.06
                rot = math.sin(t * 45) * 4
        emo = self._pick(self.emotions, t)
        pose = self._pick(self.poses, t)
        spr, _ = self.sprite.render(max(10, h * s), t, emo, pose)
        img = alpha_blit(img, spr, x, y, 1.0, limb, rot)
        for t0, t1, text in self.says:
            o = env(t, t0, t1, 0.08)
            if o > 0:
                lab = speech_label(text, W * 0.032)
                ly = y - h * 0.62 - lab.shape[0] / 2
                sc = pop_scale(t, t0, 0.18, 0.1)
                img = alpha_blit(img, lab, x + h * 0.1, ly, sc, o * limb)
        return img


class PlaceLabel:
    """Serif map label glued to a place (oceans, regions)."""

    def __init__(self, text, lat, lon, t0, t1, size=0.042, italic=True):
        self.text, self.lat, self.lon, self.t0, self.t1, self.size, self.italic = text, lat, lon, t0, t1, size, italic
        self._spr = None

    def draw(self, img, view, t, W, H):
        o = env(t, self.t0, self.t1, 0.2)
        if o <= 0:
            return img
        if self._spr is None:
            self._spr = serif_label(self.text, self.size * W, self.italic)
        x, y, vis = project(view, self.lat, self.lon, W, H)
        if not bool(vis):
            return img
        return alpha_blit(img, self._spr, float(x), float(y), 1.0, o)


class Counter:
    """Top-centre serif counter (reference r3). values: [(t, value)] eased between."""

    def __init__(self, t0, t1, values, fmt="{:.1f}", unit="", title=""):
        self.t0, self.t1, self.values, self.fmt, self.unit, self.title = t0, t1, values, fmt, unit, title
        self._cache = {}

    def value(self, t):
        v = self.values
        if t <= v[0][0]:
            return v[0][1]
        for a, b in zip(v, v[1:]):
            if a[0] <= t < b[0]:
                return a[1] + (b[1] - a[1]) * ease((t - a[0]) / (b[0] - a[0]), "inout")
        return v[-1][1]

    def draw(self, img, t, W, H):
        o = env(t, self.t0, self.t1, 0.2)
        if o <= 0:
            return img
        txt = self.fmt.format(self.value(t))
        key = (txt, W)
        if key not in self._cache:
            self._cache = {key: counter_block(txt, self.unit, self.title, W, H)}
        L = self._cache[key]
        img = shadow(img, L, W * 0.006, 0.5)
        return over(img, L, o)


# ----------------------------------------------------------------------------- post
def motion_blur(img, flow, shutter=0.55, max_taps=14):
    fx, fy = flow
    mag = np.sqrt(fx * fx + fy * fy) * shutter
    m = float(np.percentile(mag, 99))
    if m < 1.5:
        return img
    n = int(min(max_taps, math.ceil(m / 2.5) + 1))
    H, W = img.shape[:2]
    gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    acc = np.zeros_like(img)
    for k in range(n):
        s = shutter * (k / (n - 1) - 0.5) if n > 1 else 0
        acc += cv2.remap(img, gx - fx * s, gy - fy * s, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return acc / n


_vig = {}


def vignette(img, strength=0.16):
    H, W = img.shape[:2]
    if (W, H) not in _vig:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)) / math.sqrt(2)
        _vig[(W, H)] = (1 - strength * np.clip(r - 0.35, 0, 1) ** 1.6 / 0.65 ** 1.6)[..., None]
    return img * _vig[(W, H)]


# ----------------------------------------------------------------------------- scene / render loop
class Scene:
    def __init__(self, W, H, duration, camera, layers=(), actors=(), labels=(), counters=(), captions=None,
                 cuts=(), flashes=(), world_draw=(), post=(), rim_fn=None, want_water=False):
        """cuts: [(t0, t1, fn(img_W_H, t) -> RGB float)] full-frame B-roll scenes (hard cut / zoom-blur in)
        flashes: [(t, dur)] white flash frames (transition accents)"""
        self.W, self.H, self.duration = W, H, duration
        self.camera, self.layers, self.actors, self.labels = camera, list(layers), list(actors), list(labels)
        self.counters, self.captions, self.cuts, self.flashes = list(counters), captions, list(cuts), list(flashes)
        self.earth = None
        self.world_draw, self.post, self.rim_fn, self.want_water = list(world_draw), list(post), rim_fn, want_water

    def frame(self, t):
        W, H = self.W, self.H
        if self.earth is None:
            self.earth = EarthRenderer()
        cut = next((c for c in self.cuts if c[0] <= t < c[1]), None)
        if cut is not None:
            img = cut[2](W, H, t)
        else:
            view = self.camera.at(t)
            prev = self.camera.at(t - 1.0 / FPS)
            fr = self.earth.render(view, W, H, prev, rim_color=self.rim_fn(t) if self.rim_fn else None,
                                   want_water=self.want_water)
            img = fr["rgb"]
            for L in sorted(self.layers, key=lambda l: getattr(l, 'z', 0)):
                img = L.composite(fr, t, img, W)
            for fn in self.world_draw:
                img = fn(img, view, t, W, H)
            for a in self.actors:
                img = a.draw(img, view, t, W, H)
            if fr["flow"] is not None:
                img = motion_blur(img, fr["flow"])
            for lb in self.labels:
                img = lb.draw(img, view, t, W, H)
        for fn in self.post:
            img = fn(img, t)
        img = vignette(img)
        for c in self.counters:
            img = c.draw(img, t, W, H)
        for t0, d in self.flashes:
            if t0 <= t < t0 + d:
                img = img + (255 - img) * (1 - (t - t0) / d) * 0.85
        if self.captions is not None:
            img = self.captions.draw(img, t)
        return np.clip(img, 0, 255).astype(np.uint8)


_SCENE = None


def _init(builder, W, H):
    global _SCENE
    _SCENE = builder(W, H)


def _work(t):
    return _SCENE.frame(t)


def render(builder, out_path, W, H, duration, audio=None, t0=0.0, t1=None, workers=4, crf=16):
    """builder(W, H) -> Scene. Renders frames in parallel, pipes ordered frames to ffmpeg."""
    t1 = duration if t1 is None else t1
    times = [t0 + i / FPS for i in range(int(round((t1 - t0) * FPS)))]
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-"]
    if audio:
        cmd += ["-ss", f"{t0:.3f}", "-t", f"{t1 - t0:.3f}", "-i", audio]
    cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p", "-profile:v", "high",
            "-movflags", "+faststart"]
    if audio:
        cmd += ["-c:a", "aac", "-b:a", "256k", "-shortest"]
    cmd += [out_path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    st = time.time()
    ctx = mp.get_context("fork")
    with ctx.Pool(workers, initializer=_init, initargs=(builder, W, H)) as pool:
        for i, fr in enumerate(pool.imap(_work, times, chunksize=2)):
            p.stdin.write(fr.tobytes())
            if i % 60 == 0:
                el = time.time() - st
                print(f"frame {i}/{len(times)}  {el:.0f}s  eta {el / max(1, i) * (len(times) - i):.0f}s", flush=True)
    p.stdin.close()
    p.wait()
    return out_path


def still(builder, W, H, t):
    return builder(W, H).frame(t)

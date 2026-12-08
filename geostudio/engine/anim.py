"""Easing curves and small animation helpers (calibrated to the reference footage:
most moves are ease-in-out cubic, pops overshoot ~12-15 %, dives are expo-in/out)."""
import math

import numpy as np


def clamp01(x):
    return min(1.0, max(0.0, float(x)))


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def ease(p, kind="inout"):
    p = clamp01(p)
    if kind == "linear":
        return p
    if kind == "in":
        return p ** 3
    if kind == "out":
        return 1 - (1 - p) ** 3
    if kind == "expo":       # slow start, very fast middle, soft landing: the reference "dive"
        if p < 0.5:
            return 0.5 * (2 ** (20 * p - 10)) if p > 0 else 0.0
        return 1 - 0.5 * (2 ** (-20 * p + 10)) if p < 1 else 1.0
    if kind == "outback":    # slight overshoot (camera settle, pops)
        c1, c3 = 1.4, 2.4
        return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2
    if kind == "quint":
        return 16 * p ** 5 if p < 0.5 else 1 - (-2 * p + 2) ** 5 / 2
    # inout cubic
    return 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2


def pop_scale(t, t0, dur=0.22, overshoot=0.14):
    """0 -> 1+overshoot -> 1 (the reference pop-in is 6-8 frames)."""
    if t < t0:
        return 0.0
    p = (t - t0) / dur
    if p >= 1:
        return 1.0
    if p < 0.6:
        return (1 + overshoot) * ease(p / 0.6, "out")
    return 1 + overshoot * (1 - ease((p - 0.6) / 0.4, "inout"))


def unpop_scale(t, t0, dur=0.18):
    if t < t0:
        return 1.0
    p = (t - t0) / dur
    if p >= 1:
        return 0.0
    return (1 + 0.1 * math.sin(p * math.pi)) * (1 - ease(p, "in"))


def env(t, t0, t1, fade=0.15):
    """1 inside [t0, t1] with soft fades."""
    if t < t0 - fade or t > t1 + fade:
        return 0.0
    a = clamp01((t - (t0 - fade)) / fade) if fade > 0 else 1.0
    b = clamp01(((t1 + fade) - t) / fade) if fade > 0 else 1.0
    return min(a, b)

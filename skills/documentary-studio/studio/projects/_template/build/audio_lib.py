"""Shared audio helpers for the per-project sound script (sound3.py pattern)."""
import os, json, subprocess, numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))  # the project folder


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def filt(a, kind, fc, order=4):
    return sosfilt(butter(order, fc, kind, fs=SR, output="sos"), a, axis=0).astype(np.float32)


def db(x): return 10 ** (x / 20)


def wr(path, a, fmt="pcm_s24le"):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", fmt, path], input=a.astype(np.float32).tobytes(), check=True)


def loud(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    return r[r.rindex("Summary:"):]

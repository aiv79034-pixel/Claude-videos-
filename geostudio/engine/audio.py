"""Sound design + mix.

SFX are synthesised procedurally (original, licence-free) so every cue can be cut to
the exact length of the visual event it belongs to.

Mix targets measured on the 7 references (SOUND_DESIGN_GUIDE.md):
  integrated -14.6 LUFS, true peak <= -1 dBTP, near-mono (side/mid ~0.06),
  voice ~7-9 dB above the music/SFX bed in speech gaps, music ducked under voice.
"""
import json
import math
import os
import subprocess
import tempfile

import numpy as np
import soundfile as sf
from scipy import signal

from . import config as C

SR = 44100
RNG = np.random.default_rng(3)


def _t(d):
    return np.arange(int(d * SR)) / SR


def _env(n, a, r, curve=3.0):
    e = np.ones(n)
    na, nr = max(1, int(a * SR)), max(1, int(r * SR))
    e[:na] = np.linspace(0, 1, na) ** 2
    e[-nr:] *= np.linspace(1, 0, nr) ** curve
    return e


def _tv_bandpass(x, f_lo, f_hi, q=1.2, block=256):
    """Time-varying band-pass: centre frequency follows arrays f_lo..f_hi (geometric)."""
    out = np.zeros_like(x)
    zi = None
    n = len(x)
    for i in range(0, n, block):
        k = min(i + block, n)
        fc = math.sqrt(max(30, f_lo[i]) * max(31, f_hi[i]))
        fc = min(fc, SR * 0.45)
        b, a = signal.iirpeak(fc / (SR / 2), q)
        if zi is None:
            zi = signal.lfilter_zi(b, a) * 0
        out[i:k], zi = signal.lfilter(b, a, x[i:k], zi=zi)
    return out


def pink(n):
    w = RNG.standard_normal(n)
    b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
    a = [1, -2.494956002, 2.017265875, -0.522189400]
    return signal.lfilter(b, a, w)


def whoosh(dur=0.6, f0=250, f1=2500, peak=0.55, gain=0.8):
    n = int(dur * SR)
    x = pink(n)
    p = np.linspace(0, 1, n)
    # brightness rises to the peak then falls
    shape = np.where(p < peak, (p / peak) ** 1.5, 1 - ((p - peak) / (1 - peak)) ** 1.2)
    f = f0 + (f1 - f0) * shape
    y = _tv_bandpass(x, f * 0.6, f * 1.6, q=0.9)
    amp = np.where(p < peak, (p / peak) ** 2.2, (1 - (p - peak) / (1 - peak)) ** 1.6)
    y = y * amp
    return gain * y / (np.abs(y).max() + 1e-9)


def boom(dur=0.9, f=52, gain=0.9):
    t = _t(dur)
    ph = 2 * np.pi * (f * t - 18 * (1 - np.exp(-t * 9)) / 9)
    y = np.sin(ph) * np.exp(-t * 4.5)
    click = pink(len(t)) * np.exp(-t * 60) * 0.5
    click = signal.lfilter(*signal.butter(2, 1800 / (SR / 2)), click)
    y = np.tanh((y + click) * 1.6)
    return gain * y / np.abs(y).max()


def dive(dur=0.7):
    """globe -> map dive: rising whoosh into a soft low thump."""
    w = whoosh(dur, 180, 3200, peak=0.75, gain=0.75)
    b = boom(0.6, 60, 0.45)
    out = np.zeros(len(w) + len(b))
    out[:len(w)] += w
    s = int(len(w) * 0.82)
    out[s:s + len(b)] += b
    return out


def pullout(dur=0.6):
    return whoosh(dur, 2600, 200, peak=0.3, gain=0.7)


def pop(f0=820, f1=380, dur=0.12, gain=0.55):
    t = _t(dur)
    f = f1 + (f0 - f1) * np.exp(-t * 40)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 28)
    y[:40] += RNG.standard_normal(40) * np.linspace(0.4, 0, 40)
    return gain * y


def blip(f=1320, dur=0.07, gain=0.3):
    t = _t(dur)
    return gain * np.sin(2 * np.pi * f * t) * np.exp(-t * 45)


def tick(gain=0.25):
    t = _t(0.025)
    y = signal.lfilter(*signal.butter(2, [2500 / (SR / 2), 7000 / (SR / 2)], "band"), RNG.standard_normal(len(t)))
    return gain * y * np.exp(-t * 300) / 3


def counter_roll(dur=1.5, gain=0.22):
    n = int(dur * SR)
    out = np.zeros(n + SR // 10)
    t = 0.0
    while t < dur:
        k = tick(gain)
        i = int(t * SR)
        out[i:i + len(k)] += k
        p = t / dur
        t += 0.09 - 0.06 * math.sin(math.pi * p)  # accelerates in the middle
    return out


def riser(dur=1.6, gain=0.5):
    t = _t(dur)
    p = t / dur
    f = 180 * (6 ** p)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.35 + np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR) * 0.15
    nz = _tv_bandpass(pink(len(t)), f * 2, f * 6, q=0.8)
    nz = nz / (np.abs(nz).max() + 1e-9)
    y = (tone + 0.6 * nz) * p ** 2.2
    return gain * y / np.abs(y).max()


def scratch(gain=0.6):
    """record-scratch stop."""
    dur = 0.42
    t = _t(dur)
    rate = np.where(t < 0.18, 1.0, -0.8) * np.exp(-t * 2)
    f = 900 + 700 * np.sin(2 * np.pi * 7 * t) * rate
    y = _tv_bandpass(RNG.standard_normal(len(t)), f * 0.7, f * 1.4, q=2.5)
    y += 0.3 * np.sin(2 * np.pi * np.cumsum(120 + 80 * rate) / SR)
    y *= _env(len(t), 0.005, 0.12)
    return gain * y / np.abs(y).max()


def flap(dur=0.35, gain=0.35):
    t = _t(dur)
    am = (0.5 + 0.5 * np.sin(2 * np.pi * 14 * t)) ** 2
    y = _tv_bandpass(pink(len(t)), np.full(len(t), 350.0), np.full(len(t), 1600.0), q=0.7) * am
    y *= _env(len(t), 0.02, 0.15)
    return gain * y / (np.abs(y).max() + 1e-9)


def boing(gain=0.4):
    t = _t(0.45)
    f = 220 + 90 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 5)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6)
    return gain * y


def ding(f=1568, gain=0.3):
    t = _t(1.2)
    y = sum(np.sin(2 * np.pi * f * m * t) * np.exp(-t * d) / m for m, d in [(1, 3), (2.76, 6), (5.4, 9)])
    return gain * y / np.abs(y).max()


def grow(dur=1.0, gain=0.45):
    """territory spreading: soft rising 'stretch' with low body."""
    t = _t(dur)
    p = t / dur
    body = np.sin(2 * np.pi * np.cumsum(70 + 60 * p) / SR) * 0.5
    nz = _tv_bandpass(pink(len(t)), 300 + 1500 * p, 600 + 3000 * p, q=0.9)
    nz /= np.abs(nz).max() + 1e-9
    y = (body + 0.5 * nz) * np.sin(np.pi * p) ** 0.8
    return gain * y / np.abs(y).max()


def stamp(gain=0.7):
    return np.concatenate([boom(0.5, 90, gain * 0.9) + 0])


def sizzle(dur=1.2, gain=0.45):
    """frying / baking: crackles over hissing noise."""
    n = int(dur * SR)
    hiss = signal.lfilter(*signal.butter(2, 3500 / (SR / 2), "high"), RNG.standard_normal(n)) * 0.25
    cr = np.zeros(n)
    for _ in range(int(dur * 70)):
        i = RNG.integers(0, n - 300)
        cr[i:i + 300] += RNG.standard_normal(300) * np.exp(-np.arange(300) / 40) * RNG.uniform(0.3, 1)
    y = (hiss + cr * 0.6) * _env(n, 0.08, 0.3)
    return gain * y / (np.abs(y).max() + 1e-9)


def blub(f0=180, gain=0.5):
    t = _t(0.16)
    f = f0 * (1 + 2.5 * t / 0.16)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / 0.16) ** 1.5
    return gain * y


def bubbling(dur=1.5, gain=0.45):
    n = int(dur * SR)
    out = np.zeros(n + SR // 4)
    t = 0.0
    while t < dur:
        b = blub(RNG.uniform(140, 420), RNG.uniform(0.2, 0.6))
        i = int(t * SR)
        out[i:i + len(b)] += b
        t += RNG.uniform(0.04, 0.14)
    return gain * out[:n] / (np.abs(out).max() + 1e-9)


def glug(gain=0.5):
    out = np.zeros(int(0.8 * SR))
    for k in range(4):
        b = blub(120 + 25 * k, 0.8)
        i = int(k * 0.17 * SR)
        out[i:i + len(b)] += b
    return gain * signal.lfilter(*signal.butter(2, 900 / (SR / 2)), out) * 1.5


def splat(gain=0.6):
    t = _t(0.35)
    y = signal.lfilter(*signal.butter(2, 1200 / (SR / 2)), RNG.standard_normal(len(t))) * np.exp(-t * 14)
    y += np.sin(2 * np.pi * 90 * t) * np.exp(-t * 18) * 0.6
    return gain * y / np.abs(y).max()


def steam(dur=2.0, gain=0.35):
    n = int(dur * SR)
    y = signal.lfilter(*signal.butter(2, [2500 / (SR / 2), 9000 / (SR / 2)], "band"), RNG.standard_normal(n))
    y *= _env(n, 0.4, 0.6) * (0.7 + 0.3 * np.sin(np.arange(n) / SR * 2 * np.pi * 1.3))
    return gain * y / np.abs(y).max()


def engine(dur=3.0, gain=0.4):
    """small car engine: low harmonic hum with rpm wobble + filtered rumble."""
    t = _t(dur)
    rpm = 1 + 0.06 * np.sin(2 * np.pi * 0.7 * t) + 0.03 * np.sin(2 * np.pi * 2.3 * t)
    f = 62 * rpm
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = sum(np.sin(k * ph) / k ** 1.2 for k in range(1, 7)) * (0.7 + 0.3 * np.sin(ph * 0.5) ** 2)
    y += signal.lfilter(*signal.butter(2, 300 / (SR / 2)), RNG.standard_normal(len(t))) * 0.6
    y *= _env(len(t), 0.4, 0.6)
    return gain * y / np.abs(y).max()


def horn(gain=0.5):
    t = _t(0.22)
    y = np.sign(np.sin(2 * np.pi * 415 * t)) * 0.5 + np.sign(np.sin(2 * np.pi * 523 * t)) * 0.5
    y = signal.lfilter(*signal.butter(2, 2500 / (SR / 2)), y) * _env(len(t), 0.01, 0.04)
    return gain * y / np.abs(y).max()


def construct(dur=2.0, gain=0.4):
    """bridge / road building: metallic hammer clanks."""
    n = int(dur * SR)
    out = np.zeros(n + SR // 2)
    tt = 0.0
    while tt < dur:
        k = _t(0.18)
        f = RNG.uniform(900, 1600)
        hit = (np.sin(2 * np.pi * f * k) * 0.6 + np.sin(2 * np.pi * f * 2.7 * k) * 0.3) * np.exp(-k * 28)
        hit[:200] += RNG.standard_normal(200) * np.linspace(0.8, 0, 200)
        i = int(tt * SR)
        out[i:i + len(hit)] += hit * RNG.uniform(0.5, 1)
        tt += RNG.uniform(0.14, 0.3)
    return gain * out[:n] / (np.abs(out).max() + 1e-9)


def jungle(dur=4.0, gain=0.35):
    """crickets + a few bird chirps."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    cr = signal.lfilter(*signal.butter(2, [4200 / (SR / 2), 6200 / (SR / 2)], "band"), RNG.standard_normal(n))
    cr *= (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 18 * t))) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.8 * t))
    out = cr * 0.4
    for _ in range(int(dur * 1.5)):
        k = _t(0.25)
        f0 = RNG.uniform(2200, 3400)
        ch = np.sin(2 * np.pi * np.cumsum(f0 + 900 * np.sin(2 * np.pi * 9 * k)) / SR) * np.sin(np.pi * k / 0.25)
        i = RNG.integers(0, max(1, n - len(k)))
        out[i:i + len(k)] += ch * 0.5
    out *= _env(n, 0.5, 0.8)
    return gain * out / (np.abs(out).max() + 1e-9)


LIB = dict(engine=engine, horn=horn, construct=construct, jungle=jungle, sizzle=sizzle, blub=blub, bubbling=bubbling, glug=glug, splat=splat, steam=steam, whoosh=whoosh, dive=dive, pullout=pullout, pop=pop, blip=blip, tick=tick, counter=counter_roll, riser=riser,
           scratch=scratch, flap=flap, boing=boing, ding=ding, grow=grow, boom=boom, stamp=stamp)


# ----------------------------------------------------------------------------- mix
def _db(x):
    return 20 * math.log10(max(x, 1e-9))


def _ffmpeg(inp, out, af):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", inp, "-af", af, "-ar", str(SR), out], check=True)


def mix(voice_wav, cues, duration, out_wav, music=None, music_gain_db=-17.0, music_segments=None, voice_db=0.0):
    """cues: [(t, name, gain_db, kwargs)]; music_segments: [(t0, t1, fade_in, fade_out, offset)] of the music file."""
    n = int(duration * SR)
    with tempfile.TemporaryDirectory() as d:
        # voice chain: HPF, gentle EQ, de-ess, compression
        vp = os.path.join(d, "v.wav")
        _ffmpeg(voice_wav, vp, "highpass=f=75,equalizer=f=200:t=q:w=1:g=-1.5,equalizer=f=3200:t=q:w=1.2:g=2,"
                               "deesser=i=0.4:m=0.5:f=0.5,acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=3dB")
        v, _ = sf.read(vp)
        if v.ndim > 1:
            v = v.mean(1)
        voice = np.zeros(n)
        voice[:min(n, len(v))] = v[:n] * 10 ** (voice_db / 20)
        # voice envelope for ducking
        k = int(0.05 * SR)
        e = np.convolve(np.abs(voice), np.ones(k) / k, "same")
        env = np.clip(e / (np.percentile(e[e > 1e-4], 70) + 1e-9), 0, 1)
        env = np.convolve(env, np.ones(int(0.25 * SR)) / int(0.25 * SR), "same")
        mus = np.zeros(n)
        if music:
            mp_ = os.path.join(d, "m.wav")
            _ffmpeg(music, mp_, "aresample=44100")
            m, _ = sf.read(mp_)
            if m.ndim > 1:
                m = m.mean(1)
            for t0, t1, fi, fo, off in (music_segments or [(0, duration, 0.3, 1.5, 0.0)]):
                a, b = int(t0 * SR), min(n, int(t1 * SR))
                seg = m[int(off * SR):int(off * SR) + (b - a)]
                g = np.ones(len(seg))
                nfi, nfo = int(fi * SR), int(fo * SR)
                if nfi:
                    g[:nfi] *= np.linspace(0, 1, nfi)
                if nfo:
                    g[-nfo:] *= np.linspace(1, 0, nfo)
                mus[a:a + len(seg)] += seg * g
            mus *= 10 ** (music_gain_db / 20) / (np.sqrt(np.mean(mus[mus != 0] ** 2)) + 1e-9) * 0.1
            mus *= 1 - 0.5 * env  # ~ -6 dB under speech
        fx = np.zeros(n + SR * 3)
        for t, name, gdb, kw in cues:
            s = LIB[name](**kw)
            i = int(t * SR)
            if i < 0:
                s, i = s[-i:], 0
            fx[i:i + len(s)] += s * 10 ** (gdb / 20)
        fx = fx[:n]
        mixm = voice + mus + fx * 0.5
        # subtle width: tiny decorrelated side from music/fx only (references are near-mono)
        side = signal.lfilter([1, 0, 0, 0, 0, -1], [1], (mus + fx * 0.5)) * 0.32
        st = np.stack([mixm + side, mixm - side], 1)
        raw = os.path.join(d, "raw.wav")
        sf.write(raw, st.astype(np.float32), SR)
        # two-pass loudness normalisation to the reference target
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af",
                            f"loudnorm=I={C.TARGET_LUFS}:TP={C.TARGET_TP}:LRA=7:print_format=json", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
        js = json.loads(r[r.rfind("{"):r.rfind("}") + 1])
        af = (f"loudnorm=I={C.TARGET_LUFS}:TP={C.TARGET_TP}:LRA=7:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
              f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true,"
              f"alimiter=limit=0.85:level=false")
        _ffmpeg(raw, out_wav, af)
    return out_wav

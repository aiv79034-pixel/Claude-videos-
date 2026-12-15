"""Small DSP toolkit for synthesized sound design (no samples => no licensing questions). 48 kHz float32."""
import numpy as np
from scipy import signal

SR = 48000
rng = np.random.default_rng(7)


def t_(d):
    return np.arange(int(d * SR)) / SR


def env(n, a=0.005, d=0.1, s=0.0, r=0.05, sus=None):
    """ADSR-ish envelope with exponential decay to sustain level."""
    a_n = max(1, int(a * SR)); r_n = max(1, int(r * SR))
    sus_n = max(0, n - a_n - r_n) if sus is None else int(sus * SR)
    e = np.concatenate([np.linspace(0, 1, a_n), s + (1 - s) * np.exp(-np.arange(sus_n) / (d * SR + 1e-9)), np.zeros(0)])
    last = e[-1] if len(e) else 1
    e = np.concatenate([e, last * np.linspace(1, 0, r_n)])
    return np.pad(e, (0, max(0, n - len(e))))[:n]


def noise(d, color='white'):
    n = int(d * SR); x = rng.standard_normal(n)
    if color == 'pink':
        b, a = [0.049922035, -0.095993537, 0.050612699, -0.004408786], [1, -2.494956002, 2.017265875, -0.522189400]
        x = signal.lfilter(b, a, x) * 3
    if color == 'brown':
        x = np.cumsum(x); x = signal.lfilter([1, -1], [1, -0.995], x) * 0.05
    return x.astype(np.float32)


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, min(hi, SR / 2 - 100)], 'bandpass', fs=SR, output='sos'); return signal.sosfilt(sos, x)


def lp(x, f, order=2):
    sos = signal.butter(order, min(f, SR / 2 - 100), 'lowpass', fs=SR, output='sos'); return signal.sosfilt(sos, x)


def hp(x, f, order=2):
    sos = signal.butter(order, f, 'highpass', fs=SR, output='sos'); return signal.sosfilt(sos, x)


def sweep_bp(x, f0, f1, q=4):
    """time-varying band-pass (block-wise) from f0 to f1"""
    out = np.zeros_like(x); B = 512
    for i in range(0, len(x), B):
        k = i / max(1, len(x) - 1); f = f0 * (f1 / f0) ** k
        lo, hi = f / (1 + 1 / q), f * (1 + 1 / q)
        sos = signal.butter(2, [max(30, lo), min(hi, SR / 2 - 200)], 'bandpass', fs=SR, output='sos')
        seg = x[max(0, i - 2048):i + B]
        out[i:i + B] = signal.sosfilt(sos, seg)[-len(x[i:i + B]):]
    return out


def osc(freq, d, kind='sine', phase=0):
    """freq: scalar or array (glide). Returns waveform."""
    n = int(d * SR)
    f = np.full(n, freq, dtype=np.float64) if np.isscalar(freq) else np.interp(np.arange(n), np.linspace(0, n - 1, len(freq)), freq)
    ph = 2 * np.pi * np.cumsum(f) / SR + phase
    if kind == 'sine': return np.sin(ph)
    if kind == 'saw': return 2 * ((ph / (2 * np.pi)) % 1) - 1
    if kind == 'square': return np.sign(np.sin(ph))
    if kind == 'tri': return 2 * np.abs(2 * ((ph / (2 * np.pi)) % 1) - 1) - 1


def glide(f0, f1, d, curve='exp'):
    n = int(d * SR)
    return f0 * (f1 / f0) ** np.linspace(0, 1, n) if curve == 'exp' else np.linspace(f0, f1, n)


def pluck(freq, d, bright=0.5, decay=0.996):
    """Karplus-Strong plucked string (pizzicato / bass)."""
    n = int(d * SR); p = max(2, int(SR / freq))
    buf = rng.uniform(-1, 1, p); buf = lp(buf, 800 + bright * 7000) if p > 30 else buf
    out = np.zeros(n); idx = 0
    for i in range(n):
        out[i] = buf[idx]; nxt = (idx + 1) % p
        buf[idx] = decay * 0.5 * (buf[idx] + buf[nxt]); idx = nxt
    return out


def bell(freq, d, partials=((1, 1), (2.76, 0.4), (5.4, 0.2), (8.9, 0.1)), dec=1.2):
    t = t_(d); x = np.zeros_like(t)
    for r, a in partials: x += a * np.sin(2 * np.pi * freq * r * t) * np.exp(-t * (1.5 + r) / dec)
    return x * env(len(t), 0.002, 10, 1, 0.02)


def marimba(freq, d):
    return bell(freq, d, ((1, 1), (3.93, 0.35), (9.2, 0.08)), dec=0.35)


def reverb(x, wet=0.25, size=1.6, damp=4500):
    """cheap convolution reverb with decaying filtered noise IR"""
    ir_n = int(size * SR); ir = rng.standard_normal(ir_n) * np.exp(-np.arange(ir_n) / (SR * size / 6))
    ir = lp(ir, damp); ir[:int(0.012 * SR)] = 0; ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    y = signal.fftconvolve(x, ir)[:len(x)]
    return (1 - wet) * x + wet * y


def norm(x, peak=0.9):
    m = np.max(np.abs(x)) + 1e-9; return (x / m * peak).astype(np.float32)


def fade(x, a=0.005, r=0.02):
    n = len(x); e = np.ones(n); an, rn = min(n, int(a * SR)), min(n, int(r * SR))
    e[:an] = np.linspace(0, 1, an); e[n - rn:] = np.linspace(1, 0, rn); return x * e

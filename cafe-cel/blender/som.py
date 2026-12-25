"""Efeitos sonoros sintetizados em código (sem banco de sons): splash, glub, susto, whoosh, rangido,
derramar, moeda, baque, bolhas, TOC de tampa, brilho, mar e fundo do mar. Tudo mono, 48 kHz."""
import wave

import numpy as np
from scipy import signal

SR = 48000


def _t(dur):
    return np.arange(int(dur * SR)) / SR


def _env(n, ataque=0.005, queda=0.4):
    t = np.arange(n) / SR
    a = np.clip(t / max(ataque, 1e-4), 0, 1)
    return a * np.exp(-t / max(queda, 1e-4))


def _banda(x, lo, hi, ordem=2):
    sos = signal.butter(ordem, [lo, hi], btype="band", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def _passa_baixa(x, f, ordem=2):
    return signal.sosfilt(signal.butter(ordem, f, btype="low", fs=SR, output="sos"), x)


def _norm(x, pico=0.9):
    m = np.max(np.abs(x)) + 1e-9
    return x / m * pico


def ruido(dur, seed=0):
    return np.random.default_rng(seed).standard_normal(int(dur * SR))


def splash(seed=0, tam=1.0):
    n = ruido(0.9, seed)
    x = _banda(n, 300, 5000) * _env(len(n), 0.004, 0.22 * tam)
    t = _t(0.9)
    plop = np.sin(2 * np.pi * np.cumsum(np.interp(t, [0, 0.15], [180, 55])) / SR) * _env(len(t), 0.002, 0.12)
    gotas = np.zeros_like(t)
    rng = np.random.default_rng(seed + 1)
    for _ in range(9):
        i = int(rng.uniform(0.08, 0.7) * SR)
        g = np.sin(2 * np.pi * rng.uniform(900, 2200) * _t(0.04)) * _env(int(0.04 * SR), 0.001, 0.012)
        gotas[i:i + len(g)] += g * 0.4
    return _norm(x + 0.8 * plop + gotas)


def glub(seed=0, n_bolhas=4):
    out = np.zeros(int(0.8 * SR))
    rng = np.random.default_rng(seed)
    for k in range(n_bolhas):
        i = int(k * 0.13 * SR + rng.uniform(0, 0.03) * SR)
        d = 0.09
        t = _t(d)
        f = np.interp(t, [0, d], [rng.uniform(140, 220), rng.uniform(320, 520)])
        b = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(len(t), 0.004, 0.035)
        out[i:i + len(b)] += b
    return _norm(_passa_baixa(out, 1800))


def susto(seed=0):
    """Estocada curta de metais (acorde dissonante) com um tímpano embaixo."""
    t = _t(0.9)
    x = np.zeros_like(t)
    for f in (233.1, 246.9, 349.2, 493.9):
        for h in range(1, 7):
            x += np.sin(2 * np.pi * f * h * t + h) / h ** 1.3
    x *= _env(len(t), 0.008, 0.28)
    timp = np.sin(2 * np.pi * np.cumsum(np.interp(t, [0, 0.3], [95, 70])) / SR) * _env(len(t), 0.002, 0.35)
    return _norm(_passa_baixa(x, 5000) + 1.4 * timp)


def whoosh(dur=0.32, seed=0, sobe=True):
    n = ruido(dur, seed)
    t = _t(dur)
    sino = np.sin(np.pi * t / dur) ** 2
    out = np.zeros_like(n)
    blocos = 16
    for b in range(blocos):
        a, z = int(b * len(n) / blocos), int((b + 1) * len(n) / blocos)
        c = 400 + 2600 * (b / blocos if sobe else 1 - b / blocos)
        out[a:z] = _banda(n, c * 0.6, c * 1.6)[a:z]
    return _norm(out * sino)


def rangido(seed=0, dur=0.5):
    t = _t(dur)
    rng = np.random.default_rng(seed)
    f = 160 + 60 * np.sin(2 * np.pi * 3 * t) + np.cumsum(rng.normal(0, 4, len(t))) * 0.02
    x = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 9 * t)))
    return _norm(_banda(x, 300, 2500) * _env(len(t), 0.03, dur * 0.8))


def derramar(seed=0, dur=0.9):
    out = np.zeros(int(dur * SR))
    rng = np.random.default_rng(seed)
    for k in range(7):
        i = int(k * dur / 7 * SR)
        d = 0.11
        t = _t(d)
        f = np.interp(t, [0, d], [rng.uniform(260, 340), rng.uniform(120, 160)])
        g = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(len(t), 0.005, 0.05)
        out[i:i + len(g)] += g
    return _norm(_passa_baixa(out + 0.15 * _banda(ruido(dur, seed), 200, 900), 1500))


def moeda(seed=0, f0=2100):
    t = _t(0.6)
    x = sum(np.sin(2 * np.pi * f0 * r * t) * np.exp(-t / (0.18 / r)) for r in (1.0, 1.62, 2.47, 3.39))
    return _norm(x * _env(len(t), 0.001, 0.25))


def baque(seed=0):
    t = _t(0.5)
    b = np.sin(2 * np.pi * np.cumsum(np.interp(t, [0, 0.1], [90, 48])) / SR) * _env(len(t), 0.002, 0.12)
    n = _passa_baixa(ruido(0.5, seed), 600) * _env(len(t), 0.001, 0.05)
    return _norm(b + 0.6 * n)


def toc(seed=0):
    """O som-assinatura: a tampa da lata fechando."""
    t = _t(0.35)
    x = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, d in ((1250, 0.05), (2780, 0.03), (4100, 0.02), (640, 0.07)))
    clique = _banda(ruido(0.35, seed), 2000, 8000) * _env(len(t), 0.0005, 0.006)
    return _norm(x + 0.8 * clique)


def brilho_som(seed=0):
    t = _t(0.7)
    x = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / 0.25) for f in (2637, 3136, 3951))
    return _norm(x * _env(len(t), 0.003, 0.3))


def mar(dur, seed=0):
    """Ondas noturnas: ruído marrom filtrado com marulho lento."""
    n = np.cumsum(ruido(dur, seed)) * 0.02
    n -= _passa_baixa(n, 0.5)
    x = _banda(n, 80, 1400)
    t = _t(dur)
    marulho = 0.55 + 0.45 * np.sin(2 * np.pi * t / 4.3 + seed) ** 2
    return _norm(x * marulho, 0.9)


def fundo_do_mar(dur, seed=0):
    x = _passa_baixa(ruido(dur, seed), 260, 4)
    t = _t(dur)
    return _norm(x * (0.7 + 0.3 * np.sin(2 * np.pi * t / 2.7)), 0.9)


class Mixagem:
    def __init__(self, dur):
        self.x = np.zeros(int(dur * SR) + SR)

    def por(self, t, som, ganho_db=0.0):
        i = int(t * SR)
        s = som * 10 ** (ganho_db / 20)
        j = min(len(self.x), i + len(s))
        self.x[i:j] += s[: j - i]

    def salvar(self, caminho, dur=None):
        x = self.x[: int(dur * SR)] if dur else self.x
        x = np.tanh(x * 1.2) / np.tanh(1.2)
        pcm = (np.clip(x, -1, 1) * 32000).astype(np.int16)
        with wave.open(str(caminho), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm.tobytes())


# ------------------------------------------------------------ sons do resto do filme

def casco(seed=0):
    """Um casco de burro na terra batida (toc grave de madeira)."""
    t = _t(0.18)
    x = np.sin(2 * np.pi * np.cumsum(np.interp(t, [0, 0.05], [420, 260])) / SR) * _env(len(t), 0.001, 0.03)
    return _norm(x + 0.4 * _banda(ruido(0.18, seed), 300, 1500) * _env(len(t), 0.001, 0.02))


def cascos(dur, passo=0.36, seed=0):
    out = np.zeros(int(dur * SR))
    rng = np.random.default_rng(seed)
    t = 0.0
    k = 0
    while t < dur - 0.2:
        c = casco(seed + k) * (0.7 + 0.3 * rng.random())
        i = int(t * SR)
        out[i:i + len(c)] += c[: len(out) - i]
        t += passo * (0.5 if k % 2 else 1.0) + rng.uniform(-0.02, 0.02)
        k += 1
    return _norm(out)


def passaros(dur, seed=0):
    out = np.zeros(int(dur * SR))
    rng = np.random.default_rng(seed)
    for _ in range(int(dur * 2.5)):
        i = int(rng.uniform(0, dur - 0.3) * SR)
        d = rng.uniform(0.05, 0.12)
        t = _t(d)
        f0 = rng.uniform(2800, 4200)
        f = f0 + rng.uniform(-900, 900) * np.sin(np.pi * t / d)
        c = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d) ** 2
        out[i:i + len(c)] += c * rng.uniform(0.3, 1.0)
    return _norm(out + 0.15 * _banda(ruido(dur, seed), 200, 1200))


def fungada(seed=0):
    out = np.zeros(int(0.6 * SR))
    for k, (a, d) in enumerate(((0.0, 0.16), (0.24, 0.2))):
        n = _banda(ruido(d, seed + k), 1500, 6000) * np.sin(np.pi * _t(d) / d) ** 1.5
        i = int(a * SR)
        out[i:i + len(n)] += n
    return _norm(out)


def zumbido(dur, seed=0):
    """Mosca: dente-de-serra fino com vibrato e chegada e saída."""
    t = _t(dur)
    f = 210 + 25 * np.sin(2 * np.pi * 7 * t) + 40 * np.sin(2 * np.pi * 0.9 * t + seed)
    x = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR)
    return _norm(_banda(x, 180, 3000) * (0.4 + 0.6 * np.sin(np.pi * t / dur)))


def gaivota(seed=0):
    t = _t(0.55)
    f = np.interp(t, [0, 0.12, 0.55], [1500, 2300, 1300])
    x = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR, 0.3) * _env(len(t), 0.02, 0.3)
    return _norm(_banda(x, 900, 5000))


def sininho(seed=0):
    t = _t(1.0)
    x = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, d in ((1780, 0.5), (2950, 0.3), (4400, 0.2)))
    x2 = np.roll(x, int(0.12 * SR)) * 0.6
    return _norm(x + x2)


def apito(dur=1.2, seed=0):
    t = _t(dur)
    x = sum(np.sin(2 * np.pi * f * t) for f in (440, 554, 659))
    sopro = _banda(ruido(dur, seed), 400, 2500) * 0.35
    env = np.clip(t / 0.08, 0, 1) * np.clip((dur - t) / 0.25, 0, 1)
    return _norm((x + sopro) * env)


def fanfarra(seed=0):
    """Três notas de metal subindo (dó-mi-sol) e o acorde."""
    out = np.zeros(int(1.6 * SR))
    for k, (f, a, d) in enumerate(((261.6, 0.0, 0.22), (329.6, 0.2, 0.22), (392.0, 0.4, 0.22), (523.3, 0.62, 0.9))):
        t = _t(d)
        x = sum(np.sin(2 * np.pi * f * h * t) / h ** 1.2 for h in range(1, 8)) * _env(len(t), 0.015, d * 0.9)
        if k == 3:
            x = x + sum(np.sin(2 * np.pi * ff * h * t) / h ** 1.2 for ff in (329.6, 392.0) for h in range(1, 6)) * _env(len(t), 0.015, d * 0.9)
        i = int(a * SR)
        out[i:i + len(x)] += x
    return _norm(_passa_baixa(out, 4500))


def passos_multidao(dur, seed=0):
    out = np.zeros(int(dur * SR))
    rng = np.random.default_rng(seed)
    for _ in range(int(dur * 14)):
        i = int(rng.uniform(0, dur - 0.1) * SR)
        c = _banda(ruido(0.06, int(rng.integers(1e6))), 200, 1800) * _env(int(0.06 * SR), 0.002, 0.02)
        out[i:i + len(c)] += c * rng.uniform(0.3, 1)
    return _norm(out)


def fogo(dur, seed=0):
    base = _passa_baixa(ruido(dur, seed), 900) * 0.5
    rng = np.random.default_rng(seed)
    for _ in range(int(dur * 12)):
        i = int(rng.uniform(0, dur - 0.02) * SR)
        c = _banda(ruido(0.015, int(rng.integers(1e6))), 1500, 7000) * _env(int(0.015 * SR), 0.0005, 0.004)
        base[i:i + len(c)] += c * rng.uniform(0.5, 2)
    return _norm(base)


def borbulha(dur, seed=0):
    out = np.zeros(int(dur * SR))
    rng = np.random.default_rng(seed)
    for _ in range(int(dur * 9)):
        i = int(rng.uniform(0, dur - 0.08) * SR)
        g = glub(int(rng.integers(1e6)), 1)[: int(0.08 * SR)]
        out[i:i + len(g)] += g * rng.uniform(0.3, 0.8)
    return _norm(out)


def cidade(dur, seed=0):
    x = _banda(ruido(dur, seed), 80, 600)
    rng = np.random.default_rng(seed)
    i = int(rng.uniform(0.3, max(0.4, dur - 1.2)) * SR)
    s = sininho(seed)[: int(0.8 * SR)] * 0.25
    x[i:i + len(s)] += s[: len(x) - i]
    return _norm(x)


def sala(dur, seed=0):
    return _norm(_passa_baixa(ruido(dur, seed), 300) * 0.6)

"""Illuminati — sound design: original synthesised score + SFX (Mixkit library + in-house synthesis) + narration.
Writes stems (voice / music / sfx_fx / ambience) and the mastered mix (-14 LUFS, TP <= -1.5 dBTP), plus the cue sheet CSV.
All event times are the picture events in film.py (which are locked to narration word timestamps)."""
import os, sys, json, csv, subprocess, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000; DUR = 98.0; N = int(SR * DUR)
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MIX = os.path.abspath(os.path.join(ROOT, "..", "..", "..", "documentary", "assets", "sfx", "original"))
OUT = os.path.join(ROOT, "audio"); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)
CUES = []


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def filt(a, kind, fc, order=4):
    return sosfilt(butter(order, fc, kind, fs=SR, output="sos"), a, axis=0).astype(np.float32)


def db(x): return 10 ** (x / 20)


def st(m, pan=0.0): return np.stack([m * min(1, 1 - pan), m * min(1, 1 + pan)], 1).astype(np.float32)


def put(bus, a, at, gain, align="start", name="", src="", event=""):
    a = a * db(gain)
    e = np.convolve(np.abs(a).mean(1), np.ones(480) / 480, "same")
    ref = int(np.argmax(e)) if align == "peak" else (int(np.argmax(e > e.max() * 0.1)) if align == "onset" else 0)
    s = int(at * SR) - ref; s0, s1 = max(0, s), min(len(bus), s + len(a))
    if s1 > s0: bus[s0:s1] += a[s0 - s:s1 - s]
    CUES.append(dict(time=round(at, 3), layer=bus_name(bus), sound=name, source=src, gain_db=gain, align=align, event=event))


BUSES = {}
def bus_name(b):
    for k, v in BUSES.items():
        if v is b: return k
    return "?"


_cache = {}
def mk(id_, rev=False, pitch=1.0, dur=None, frm=0.0, lp=None):
    k = (id_, rev, pitch, dur, frm, lp)
    if k not in _cache:
        a = load(os.path.join(MIX, f"mixkit_sfx_{id_}.mp3"))[int(frm * SR):]
        if dur: a = a[:int(dur * SR)]
        if pitch != 1.0:
            idx = np.arange(0, len(a) - 1, pitch); a = np.stack([np.interp(idx, np.arange(len(a)), a[:, c]) for c in (0, 1)], 1).astype(np.float32)
        if lp: a = filt(a, "low", lp)
        f = min(len(a), int(0.03 * SR)); a[-f:] *= np.linspace(1, 0, f)[:, None]
        if rev: a = a[::-1].copy()
        _cache[k] = a
    return _cache[k]


# ---------------------------------------------------------------- synthesised SFX
def noise(d): return rng.standard_normal(int(d * SR)).astype(np.float32)


def envexp(n, tau, att=0.002):
    t = np.arange(n) / SR; return (np.minimum(1, t / att) * np.exp(-t / tau)).astype(np.float32)


def paper_slap():
    n = noise(0.35); b = filt(n, "bandpass", [700, 5200], 2) * envexp(len(n), 0.045)
    th = np.sin(2 * np.pi * 95 * np.arange(len(n)) / SR) * envexp(len(n), 0.05) * 0.6
    rustle = filt(noise(0.35), "bandpass", [2000, 9000], 2) * envexp(len(n), 0.12, 0.03) * 0.25
    return st(b + th + rustle) * 0.8


def brush(d=0.45):
    n = noise(d); t = np.linspace(0, 1, len(n))
    e = np.sin(np.pi * t) ** 1.5
    a = filt(n, "bandpass", [500, 4000], 2) * e
    return st(a * 0.7, 0.0)


def quill(d):
    n = noise(d); t = np.arange(len(n)) / SR
    jit = (np.sin(2 * np.pi * 9 * t) * 0.5 + 0.5) * (0.6 + 0.4 * rng.random(len(n)).astype(np.float32))
    a = filt(n, "bandpass", [2500, 7500], 2) * jit * np.minimum(1, t / 0.03) * np.minimum(1, (d - t) / 0.05)
    return st(a * 0.5)


def blip(f=880, d=0.25):
    t = np.arange(int(d * SR)) / SR
    a = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)) * envexp(len(t), 0.06, 0.003)
    return st(a * 0.5)


def tick():
    n = noise(0.03); return st(filt(n, "highpass", 3000, 2) * envexp(len(n), 0.004) * 0.8)


def riser(d, f0=60, f1=420):
    t = np.arange(int(d * SR)) / SR; f = f0 * (f1 / f0) ** (t / d)
    ph = 2 * np.pi * np.cumsum(f) / SR
    a = (np.sin(ph) * 0.5 + filt(noise(d), "bandpass", [800, 6000], 2) * 0.25 * (t / d) ** 2) * (t / d) ** 1.6
    f2 = int(0.04 * SR); a[-f2:] *= np.linspace(1, 0, f2)
    return st(a)


def wind(d):
    n = noise(d); t = np.arange(len(n)) / SR
    a = filt(n, "bandpass", [150, 900], 2) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.13 * t + 1) * np.sin(2 * np.pi * 0.07 * t))
    l = filt(noise(d), "bandpass", [180, 1000], 2) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * t))
    fe = int(0.8 * SR); w = np.ones(len(n)); w[:fe] = np.linspace(0, 1, fe); w[-fe:] = np.linspace(1, 0, fe)
    return np.stack([a * w, l * w], 1).astype(np.float32)


def crackle(d, rate=14):
    a = np.zeros(int(d * SR), np.float32)
    for k in rng.uniform(0, d, int(d * rate)):
        i = int(k * SR); n = filt(noise(0.02), "bandpass", [1500, 6000], 2) * envexp(int(0.02 * SR), 0.003)
        a[i:i + len(n)] += n[:len(a) - i] * rng.uniform(0.2, 1.0)
    return st(a)


def hiss(d):
    n = noise(d); t = np.linspace(0, 1, len(n))
    return st(filt(n, "bandpass", [1500, 9000], 2) * np.sin(np.pi * t) ** 2 * 0.4)


def typing(bus, t0, n, cps, gain=-22, event="typed text"):
    keys = ["1365", "1367", "1369"]
    for i in range(n):
        put(bus, mk(keys[i % 3], dur=0.12), t0 + i / cps + rng.uniform(-0.008, 0.008), gain - (3 if i % 2 else 0) + rng.uniform(-1.5, 1.5), "onset",
            "typewriter key", "Mixkit", event)


# ---------------------------------------------------------------- score (original, synthesised)
def score():
    t = np.arange(N) / SR
    out = np.zeros((N, 2), np.float32)

    def section_env(points):  # piecewise-linear gain automation in dB
        xs, ys = zip(*points); return db(np.interp(t, xs, ys)).astype(np.float32)

    # drone: D2 + A2 detuned saws, slow filter sweep
    def saw(f, det=0.0):
        ph = (t * f * (1 + det)) % 1.0; return (2 * ph - 1).astype(np.float32)
    dr = sum(saw(f, d) for f in (73.42, 110.0, 36.71) for d in (-0.003, 0.0, 0.0031)) / 9
    lfo = 0.5 + 0.5 * np.sin(2 * np.pi * t / 11.0)
    lo = filt(dr, "low", 260, 2) * (0.6 + 0.4 * lfo)
    hi = filt(dr, "bandpass", [300, 900], 2) * 0.35 * lfo
    drone = np.stack([lo + hi * 0.8, lo * 0.95 + hi], 1)
    # Act II colour (from 57.85): minor 2nd tension (Eb) layered in
    ten = filt((saw(77.78, 0.002) + saw(155.56, -0.002)) / 2, "low", 380, 2) * 0.5
    drone[:, 0] += ten * np.clip((t - 57.8) / 3, 0, 1) * np.clip((81.8 - t) / 1, 0, 1); drone[:, 1] += ten * 0.9 * np.clip((t - 57.8) / 3, 0, 1) * np.clip((81.8 - t) / 1, 0, 1)
    out += drone * section_env([(0, -9), (3.8, -6), (16, -5), (47.8, -4), (54.0, -4), (55.2, -40), (57.6, -40), (58.2, -5), (75, -4),
                                (81.6, -14), (84.8, -12), (85.6, -3), (90.9, -4), (96.5, -6), (98, -40)])[:, None]
    # pulse: low 'heartbeat' kick at 59 BPM (REF03 118 BPM half-time), from 3.8 to 55, 58-81.6, 85.6-90.9
    beat = 60 / 59.0; kick = np.zeros(N, np.float32)
    k_t = np.arange(int(0.5 * SR)) / SR
    k = (np.sin(2 * np.pi * (44 * k_t + 1.2 * (1 - np.exp(-k_t / 0.03)))) * np.exp(-k_t / 0.16)).astype(np.float32)
    for b in np.arange(3.8, DUR, beat):
        if (55.0 < b < 58.0) or (81.6 < b < 85.6) or b > 95.5: continue
        i = int(b * SR); kick[i:i + len(k)] += k[:N - i]
        j = int((b + 0.28) * SR); kick[j:j + len(k)] += k[:N - j] * 0.45  # lub-dub
    out += st(filt(kick, "low", 150, 2)) * section_env([(0, -60), (3.8, -14), (23, -12), (47.8, -9), (55, -9), (58, -10), (68, -8), (81.6, -8), (85.6, -10), (91, -11), (98, -20)])[:, None]
    # high glass pad: sparse D minor notes with long tails (no melody competing with speech)
    pad = np.zeros(N, np.float32)
    notes = [(0.1, 587.3), (8.0, 698.5), (16.6, 880.0), (23.0, 587.3), (33.0, 659.3), (41.0, 698.5), (45.0, 880.0), (50.0, 554.4),
             (57.9, 622.3), (61.7, 587.3), (68.2, 554.4), (76.0, 622.3), (85.3, 587.3), (88.0, 880.0), (91.0, 698.5), (94.5, 587.3)]
    for s0, f in notes:
        d = 7.0; tt = np.arange(int(d * SR)) / SR
        a = (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(2 * np.pi * f * 2.003 * tt)) * np.minimum(1, tt / 1.2) * np.exp(-tt / 2.6)
        i = int(s0 * SR); pad[i:i + len(a)] += a[:N - i].astype(np.float32)
    ir = (rng.standard_normal(int(2.5 * SR)) * np.exp(-np.arange(int(2.5 * SR)) / SR / 0.9)).astype(np.float32)
    padL = fftconvolve(pad, ir)[:N] * 0.03; padR = fftconvolve(pad, ir[::-1].copy() * 0.9 + ir * 0.1)[:N] * 0.03
    out += np.stack([padL + pad * 0.3, padR + pad * 0.3], 1).astype(np.float32) * db(-17) * section_env([(0, 0), (55, 0), (55.3, -40), (57.8, -40), (58, 0), (98, 0)])[:, None]
    # final resolve: D minor chord swell under the last question
    tt = t - 93.0; m = (tt > 0)
    chord = sum(np.sin(2 * np.pi * f * t) for f in (146.83, 174.61, 220.0, 293.66)) / 4
    out += st(filt(chord.astype(np.float32), "low", 1200, 2) * np.clip(tt / 2.5, 0, 1) * np.clip((98 - t) / 1.5, 0, 1) * m) * db(-15)
    return out


# ---------------------------------------------------------------- build
def build():
    fx = np.zeros((N, 2), np.float32); amb = np.zeros((N, 2), np.float32)
    BUSES.update(fx=fx, ambience=amb)
    I = lambda at, g, ev, pitch=1.0, rev=False: put(fx, mk("1143", rev, pitch), at, g, "peak", "low impact" + (" (reversed swell)" if rev else ""), "Mixkit 1143", ev)
    STAMP = lambda at, g, ev: put(fx, mk("2182"), at, g, "onset", "rubber stamp", "Mixkit 2182", ev)
    SW = lambda at, g, ev: put(fx, mk("1468"), at, g, "peak", "swish", "Mixkit 1468", ev)
    WH = lambda at, g, ev, rev=False: put(fx, mk("2604", rev), at, g, "peak", "deep whoosh" + (" (reversed)" if rev else ""), "Mixkit 2604", ev)
    LINE = lambda at, g, ev: put(fx, mk("2380"), at, g, "peak", "line/wipe scrape", "Mixkit 2380", ev)
    PAPER = lambda at, g, ev: put(fx, paper_slap(), at, g, "peak", "paper slap", "synthesised", ev)
    BLIP = lambda at, g, ev, f=880: put(fx, blip(f), at, g, "onset", "map blip", "synthesised", ev)

    # hook
    I(0.03, -6, "frame-0 impact on the owl"); I(0.27, -14, "ILLUMINATI title", 0.85)
    put(amb, crackle(3.8, 9), 0.0, -30, "start", "candle crackle", "synthesised", "owl hook ambience")
    LINE(2.75, -16, "banner wipe ONLY 9 YEARS")
    # world map
    SW(3.8, -11, "whip into the world map"); I(3.84, -13, "map open", 1.1)
    from film import WORLD, GERMAN, ING  # same seeds as picture
    for i, _ in enumerate(WORLD):
        if i % 3 == 0: BLIP(4.4 + (i * 0.6180339 % 1.0) * 2.6, -31, "red dot appears", 760 + (i % 5) * 60)
    LINE(4.75, -22, "MILLIONS STILL BELIEVE"); I(6.2, -14, "IT CONTROLS", 1.0); I(6.6, -11, "THE WORLD", 0.9)
    WH(8.4, -12, "flight into Bavaria"); I(9.02, -9, "1776 slam", 0.95); I(10.42, -17, "arrival thump at Ingolstadt", 1.2)
    BLIP(10.35, -20, "Ingolstadt pin", 660)
    # Weishaupt
    put(fx, brush(0.55), 11.6, -12, "peak", "ink brush", "synthesised", "ink reveal map->table"); PAPER(11.94, -10, "Weishaupt portrait lands")
    LINE(12.85, -17, "name banner"); I(14.87, -16, "title: Order of the Illuminati", 1.05)
    # forest
    put(fx, brush(0.5), 16.6, -12, "peak", "ink brush", "synthesised", "ink reveal into the forest"); WH(16.7, -18, "forest reveal")
    put(amb, wind(7.0), 16.3, -24, "start", "night wind", "synthesised", "forest ambience")
    put(amb, crackle(6.6, 10), 16.4, -29, "start", "lantern crackle", "synthesised", "forest lantern")
    I(21.47, -14, "THE CHURCH", 1.0); I(22.17, -11, "THE MONARCHY", 0.92)
    # code names
    SW(23.0, -12, "whip to the code-name sheet")
    typing(fx, 23.1, 11, 18, -21, "ORDENSNAMEN typed"); typing(fx, 23.85, 17, 30, -24, "Knigge typed"); typing(fx, 24.3, 7, 20, -23, "PHILO")
    typing(fx, 24.45, 22, 30, -24, "Zwackh typed"); typing(fx, 24.9, 6, 20, -23, "CATO"); typing(fx, 25.45, 14, 30, -24, "Weishaupt typed")
    put(fx, quill(0.75), 26.55, -12, "start", "quill scratch", "synthesised", "Spartacus written in red ink")
    put(fx, quill(0.6), 27.25, -15, "start", "quill scratch", "synthesised", "Spartacus circled")
    I(26.72, -15, "Spartacus accent", 1.1)
    # ranks
    WH(28.4, -20, "dissolve to ranks")
    for k, t0 in enumerate([28.75, 29.25, 29.75, 30.25]):
        put(fx, mk("1143", pitch=1.6 + 0.15 * k, dur=0.6), t0 + 0.12, -17, "peak", "stone thud", "Mixkit 1143 (pitched)", f"rank tier {k + 1}"); LINE(t0 + 0.1, -24, "tier outline")
    put(fx, riser(1.9, 90, 360), 30.85, -21, "start", "rising tone", "synthesised", "recruit climbs the ranks")
    I(31.92, -10, "SECRET RANKS", 0.95)
    # spread + Goethe
    WH(33.1, -19, "dip to the Europe map")
    import math
    for i, (lo, la) in enumerate(GERMAN):
        dd = math.hypot(lo - ING[0], la - ING[1]); t0 = 33.3 + dd * 0.32 + (i * 0.37 % 0.3)
        if i % 2 == 0: BLIP(t0, -30, "lodge dot appears", 700 + (i % 4) * 70)
    SW(34.8, -15, "stat card swings in")
    for k in range(16): put(fx, tick(), 34.7 + 1.1 * (1 - (1 - k / 16) ** 0.5), -24, "onset", "counter tick", "synthesised", "membership counter")
    LINE(36.95, -21, "NOBLES chip"); LINE(37.35, -21, "OFFICIALS chip")
    PAPER(38.26, -10, "Goethe portrait lands"); STAMP(38.45, -8, "REPORTEDLY stamp"); LINE(39.6, -17, "Goethe banner")
    # myth / fact
    SW(40.98, -12, "whip to the table"); PAPER(41.46, -10, "pyramid card lands")
    put(fx, brush(0.22), 43.0, -10, "peak", "red brush stroke", "synthesised", "X stroke 1"); put(fx, brush(0.22), 43.2, -10, "peak", "red brush stroke", "synthesised", "X stroke 2")
    STAMP(43.0, -6, "MYTH stamp"); I(43.02, -15, "MYTH accent", 1.15)
    SW(43.9, -16, "card swap"); STAMP(44.35, -7, "FACT stamp")
    I(45.0, -15, "swell into the owl of Minerva", 1.0, True); BLIP(45.1, -26, "glint", 1318)
    # ban
    I(47.92, -10, "'But' — cut to 1785", 1.05); I(48.44, -7, "1785 slam", 0.9)
    PAPER(50.2, -10, "Karl Theodor portrait lands"); LINE(50.55, -17, "Elector banner")
    STAMP(51.05, -4, "BANNED stamp"); I(51.07, -9, "BANNED impact", 0.85)
    typing(fx, 51.9, 36, 40, -26, "edict dates typed")
    put(fx, mk("1143", True, 0.7), 55.2, -16, "peak", "low reversed swell", "Mixkit 1143", "lights die: the order collapses")
    # silence beat
    put(amb, hiss(2.6), 55.3, -30, "start", "smoke whisper", "synthesised", "silence beat before the twist")
    # France
    WH(58.0, -12, "flight to Paris"); I(58.02, -8, "1789 slam", 0.95)
    put(fx, riser(1.3, 140, 520), 58.1, -24, "start", "tape sweep", "synthesised", "route Ingolstadt -> Paris draws")
    BLIP(59.35, -19, "Paris pin", 620); LINE(59.55, -17, "FRENCH REVOLUTION banner")
    PAPER(60.41, -10, "Bastille painting lands")
    put(fx, mk("1143", pitch=0.75, lp=400), 60.6, -21, "peak", "distant cannon", "Mixkit 1143 (low-passed)", "Bastille")
    put(fx, mk("1143", pitch=0.7, lp=400), 61.2, -23, "peak", "distant cannon", "Mixkit 1143 (low-passed)", "Bastille")
    put(fx, brush(0.55), 61.65, -12, "peak", "ink brush", "synthesised", "ink reveal to the books")
    PAPER(63.06, -9, "Barruel book lands"); PAPER(63.51, -10, "Robison book lands"); I(63.08, -17, "TWO BEST-SELLERS", 1.05)
    STAMP(66.75, -4, "NO REAL EVIDENCE stamp"); I(66.77, -9, "NO REAL EVIDENCE impact", 0.9)
    # blamed for everything
    SW(68.2, -12, "whip to the world map")
    for rep in range(3):
        for i, _ in enumerate(WORLD):
            if (i + rep) % 4 == 0: BLIP(68.4 + rep * 0.9 + (i * 0.6180339 + rep * 0.31) % 1.0 * 1.6, -31, "dots multiply", 700 + ((i + rep) % 6) * 55)
    I(69.72, -13, "BLAMED FOR", 1.0); I(70.42, -11, "ALMOST EVERYTHING", 0.9)
    I(72.64, -8, "REVOLUTIONS", 1.0); I(73.22, -7, "ASSASSINATIONS", 0.85); I(74.7, -9, "THE MUSIC", 1.1); I(74.92, -9, "INDUSTRY", 0.95)
    put(fx, mk("1143", True, 1.2), 72.62, -18, "peak", "reversed swell", "Mixkit 1143", "into the giant words")
    # dollar
    put(fx, brush(0.5), 75.9, -12, "peak", "ink brush", "synthesised", "ink reveal to the dollar")
    put(fx, filt(st(noise(0.6) * envexp(int(0.6 * SR), 0.2, 0.05)), "bandpass", [1200, 7000], 2), 75.95, -20, "start", "banknote rustle", "synthesised", "dollar bill")
    put(fx, riser(2.4, 70, 300), 76.2, -21, "start", "push-in riser", "synthesised", "push into the eye")
    LINE(77.4, -17, "Great Seal banner"); I(79.64, -8, "NOT ILLUMINATI", 0.95); SW(79.6, -15, "banner slams")
    # no evidence / the idea
    typing(fx, 82.1, 20, 22, -19, "NO CREDIBLE EVIDENCE typed"); typing(fx, 83.45, 31, 34, -24, "subline typed")
    I(85.82, -14, "swell into THE IDEA", 1.0, True); I(85.84, -8, "THE IDEA impact", 0.88)
    WH(89.0, -18, "owl dissolves into smoke", True); put(amb, hiss(3.6), 87.4, -24, "start", "smoke hiss", "synthesised", "owl dissolves")
    I(87.72, -12, "MORE POWERFUL", 1.0)
    # ending
    WH(91.2, -19, "dissolve to the final map")
    for b in (90.92, 92.74, 94.56, 96.38): put(fx, mk("490"), b, -12, "peak", "heartbeat", "Mixkit 490", "red pulse at Ingolstadt")
    return fx, amb


def loud(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    return r[r.rindex("Summary:"):]


def wr(path, a, fmt="pcm_s24le"):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", fmt, path], input=a.astype(np.float32).tobytes(), check=True)


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(__file__))
    voice = load(os.path.join(ROOT, "narration", "narration.wav"))[:N]; voice = np.pad(voice, ((0, N - len(voice)), (0, 0)))
    fx, amb = build()
    mus = score()
    # level: music median ~11 dB under median speech, ducked a further ~7 dB while speaking
    ve = np.convolve(np.abs(voice).mean(1), np.ones(2400) / 2400, "same")
    sp = ve > ve.max() * 0.06
    vr = np.sqrt(np.mean(voice[sp] ** 2)); mr = np.sqrt(np.mean(mus ** 2))
    mus *= vr * db(-5) / mr; fx *= db(-2)
    act = np.clip(ve / (ve.max() * 0.08), 0, 1); sm = np.zeros_like(act); s = 0.0
    att, rel = 1 - np.exp(-1 / (0.03 * SR)), 1 - np.exp(-1 / (0.30 * SR))
    for i in range(0, len(act), 48):
        x = act[i]; s += (x - s) * (att if x > s else rel) * 48; sm[i:i + 48] = s
    mus *= db(-7 * sm)[:, None]; fx *= db(-4 * sm)[:, None]; amb *= db(-3 * sm)[:, None]
    full = voice + mus + fx + amb
    pre = os.path.join(OUT, "_pre.wav"); wr(pre, full, "pcm_f32le")
    chain = "alimiter=limit=0.89:attack=3:release=60:level=false"
    m = subprocess.run(["ffmpeg", "-hide_banner", "-i", pre, "-af", f"{chain},loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
          f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    mixp = os.path.join(OUT, "illuminati_mix.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", pre, "-af", f"{chain},{ln},aresample=48000", "-ar", "48000", "-c:a", "pcm_s24le", "-t", str(DUR), mixp], check=True)
    os.remove(pre)
    # stems at the same gain the master applied (pre-limiter) so they sum to the mix
    g = db(-14 - float(j["input_i"]))
    for name, a in [("stem_voice", voice), ("stem_music", mus), ("stem_sfx", fx), ("stem_ambience", amb)]:
        wr(os.path.join(OUT, name + ".wav"), a * g)
    with open(os.path.join(ROOT, "docs", "SOUND_DESIGN_CUE_SHEET.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["time", "layer", "sound", "source", "gain_db", "align", "event"])
        w.writeheader()
        w.writerow(dict(time=0.0, layer="music", sound="original score: D-minor drone, 59 BPM heartbeat pulse, glass pad, final chord",
                        source="synthesised in-house (numpy)", gain_db="-11 dB vs speech, ducked 7 dB", align="start", event="whole film; dips 55.2-57.8 and 81.6-85.6"))
        for c in sorted(CUES, key=lambda c: c["time"]): w.writerow(c)
    print(loud(mixp)); print(len(CUES), "cues")

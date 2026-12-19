"""Original procedural score, cut to the story beats in timing.json. Instruments are synthesized
(Karplus-Strong pizzicato + bass, marimba, music box, brass-ish 'heave' bass, brushes, choir pad).
Silence before punchlines is part of the arrangement."""
import json, sys, os, numpy as np
from dsp import *
import sfx

HERE = os.path.dirname(os.path.abspath(__file__))
TM = json.load(open(f'{HERE}/timing.json'))['times']
DUR = TM['DURATION']
out = np.zeros(int((DUR + 2) * SR), np.float32)
stems = {k: np.zeros_like(out) for k in ('pizz', 'bass', 'mallet', 'perc', 'pad')}

def mid(m): return 440 * 2 ** ((m - 69) / 12)
def put(stem, t, x, g=1.0):
    i = int(t * SR); x = np.asarray(x, np.float32) * g
    if i >= len(out) or i + len(x) <= 0: return
    j = min(len(out), i + len(x)); stems[stem][max(0, i):j] += x[max(0, -i):j - i]

_cache = {}
def P(m, d=0.35, br=0.55, dec=0.993):
    k = ('p', m, d, br, dec)
    if k not in _cache: _cache[k] = fade(pluck(mid(m), d, br, dec), 0.001, 0.03)
    return _cache[k]
def M(m, d=0.5):
    k = ('m', m, d)
    if k not in _cache: _cache[k] = marimba(mid(m), d)
    return _cache[k]
def BOX(m, d=1.2):
    k = ('b', m, d)
    if k not in _cache: _cache[k] = bell(mid(m), d, ((1, 1), (2.0, 0.25), (3.0, 0.12), (4.2, 0.06)), dec=0.9)
    return _cache[k]
def HEAVE(m, d=0.45):
    k = ('h', m, d)
    if k not in _cache:
        x = osc(mid(m), d, 'saw') + 0.5 * osc(mid(m) * 1.005, d, 'saw'); x = lp(x, 700) * env(int(d * SR), 0.03, 0.25, 0.5, 0.08)
        _cache[k] = norm(x, 0.8)
    return _cache[k]
def BRUSH(d=0.12, g=0.3):
    return hp(noise(d), 4000) * np.exp(-t_(d) * 30) * g
def KICK():
    return thud_k
thud_k = sfx.thud(60, 0.25, 0.2) * 0.6

# F major comedic vocabulary
F = 65  # F4
SCALE = [0, 2, 4, 5, 7, 9, 11]
def deg(d, octv=0): return F + 12 * octv + SCALE[d % 7] + 12 * (d // 7)

def sneaky(t0, t1, bpm=100, gain=1.0):
    """staccato pizz walking line + off-beat marimba (sneaky / determined)"""
    b = 60 / bpm; line = [0, 2, 4, 2, 5, 4, 2, 1]; t = t0; i = 0
    while t < t1 - 0.05:
        put('bass', t, P(deg(line[i % 8], -2), 0.4, 0.4, 0.995), 0.8 * gain)
        if i % 2 == 1: put('mallet', t, M(deg([4, 6, 7, 6][(i // 2) % 4]), 0.4), 0.35 * gain)
        put('perc', t + b / 2, BRUSH(), gain)
        t += b; i += 1

def march(t0, t1, bpm=112, gain=1.0):
    b = 60 / bpm; t = t0; i = 0
    mel = [4, 4, 5, 7, 7, 5, 4, 2, 0, 0, 2, 4, 4, 2, 2, None]
    while t < t1 - 0.05:
        put('bass', t, P(deg([0, 4][i % 2], -2), 0.45, 0.4, 0.995), 0.85 * gain)
        n = mel[i % 16]
        if n is not None: put('pizz', t, P(deg(n), 0.3, 0.7), 0.5 * gain)
        put('perc', t + b / 2, BRUSH(0.1, 0.25), gain)
        t += b / 1 if i % 2 == 0 else b; i += 1

def heave(t0, t1, bpm=84, gain=1.0):
    b = 60 / bpm; t = t0; i = 0
    while t < t1 - 0.05:
        put('bass', t, HEAVE([41, 41, 43, 36][i % 4], 0.5), 0.9 * gain)
        put('perc', t, thud_k, 0.8 * gain)
        if i % 2: put('pizz', t + b / 2, P(deg(4, -1), 0.2), 0.35 * gain)
        t += b; i += 1

def groove(t0, t1, bpm=118, accel=False, gain=1.0):
    t = t0; i = 0
    while t < t1 - 0.03:
        k = (t - t0) / max(0.01, (t1 - t0))
        cur = bpm * (1 + (1.2 * k * k if accel else 0)); b = 60 / cur
        put('bass', t, P(deg([0, 0, 3, 4][(i // 2) % 4], -2), 0.3, 0.4), 0.8 * gain)
        mm = deg((i * 2 + (i // 4)) % 8 + (int(k * 6) if accel else 0))
        put('mallet', t + b / 2, M(mm, 0.35), 0.4 * gain)
        put('perc', t + b / 2, BRUSH(0.08, 0.3), gain)
        t += b / 2 if accel and k > 0.5 else b; i += 1

def heist(t0, t1, bpm=138, gain=1.0):
    b = 60 / bpm; t = t0; i = 0
    riff = [0, 3, 4, 3, 7, 6, 4, 3]
    while t < t1 - 0.03:
        put('bass', t, P(F - 24 + [0, 3, 5, 6, 7, 6, 5, 3][i % 8], 0.28, 0.5), 0.85 * gain)
        if i % 2 == 0: put('pizz', t, P(F + [0, 3, 5, 6, 7, 10, 7, 6][(i // 2) % 8] + 12, 0.2, 0.8), 0.4 * gain)
        put('perc', t + b / 2, BRUSH(0.07, 0.35), gain)
        if i % 4 == 0: put('perc', t, thud_k, 0.6 * gain)
        t += b / 2; i += 1

def stinger(t, notes, g=0.8):
    for k, n in enumerate(notes): put('pizz', t, P(n, 0.5, 0.6), g / len(notes) * 1.8)
    put('bass', t, P(notes[0] - 12, 0.6, 0.4), g)

def lullaby(t0, t1, gain=0.8):
    mel = [(0, 0, 1), (0.5, 4, 0.5), (1.0, 7, 1), (2.0, 9, 0.5), (2.5, 7, 0.5), (3.0, 4, 1), (4.0, 5, 1), (5.0, 4, 0.5), (5.5, 2, 0.5), (6.0, 0, 2)]
    beat = 0.62
    for st, n, d in mel:
        t = t0 + st * beat
        if t < t1: put('mallet', t, BOX(F + 12 + n, 1.6), 0.55 * gain)
    for k, ch in enumerate([[0, 4, 7], [5, 9, 12], [7, 11, 14], [0, 4, 7]]):
        t = t0 + k * 2 * beat
        if t < t1:
            for n in ch: put('pad', t, BOX(F - 12 + n, 2.4), 0.18 * gain)

T = TM
# ---- arrangement ----
lullaby(0.0, T['click1'] - 0.05, 0.6)                                    # warm reading moment, cut by the click
stinger(T['not'] - 0.04, [F - 12, F - 5], 0.7)                           # "not normal people"
put('pizz', T['people2'] + 0.25, P(F - 12, 0.4), 0.5)
sneaky(T['walk0'], T['door0'], 104)
for k, n in enumerate([0, 4, 7, 12, 16, 19]):                            # sparkle when the fridge opens
    put('mallet', T['door1'] - 0.05 + k * 0.05, BOX(F + 12 + n, 1.4), 0.35)
march(T['fl'] + 0.1, T['problem'] - 0.05, 108, 0.7)
stinger(T['it'] + 0.05, [F - 7, F - 6], 0.5)                             # door-test "uh-oh"
march(T['so6'] - 0.1, T['grab0'] + 0.1, 108, 0.6)
heave(T['drag0'] - 0.05, T['drag1'] + 0.1, 86)
groove(T['now'] - 0.1, T['meter'] - 0.4, 118)
groove(T['meter'] - 0.4, T['take'] - 0.02, 118, accel=True)
stinger(T['take'] - 0.02, [F, F + 4, F + 7], 0.9)
for k, tt in enumerate([T['still'], T['not8'], T['bright8']]):          # three stingers, rising
    stinger(tt - 0.02, [F - 5 + 2 * k, F + 2 * k], 0.55 + 0.15 * k)
heist(T['run0'], T['bundle1'] - 0.2, 140)
# town goes dark: low drone + big "confident" major chord
d0 = T['dark'] - 0.1
put('pad', d0, lp(osc(mid(F - 24), 3.0, 'saw') * env(int(3.0 * SR), 0.2, 2, 0.6, 1.0), 400), 0.35)
put('pad', T['confident'] - 0.25, sfx.chord_swell(F - 7, 2.6, 0.8, (0, 4, 7, 12, 16, 19)), 0.4)
# silence from "notice" until after the flick (deadpan), then lullaby to the end
lullaby(T['back'] - 0.55, DUR, 0.75)
lullaby(T['back'] - 0.55 + 10 * 0.62, DUR, 0.65)

mix = sum(stems.values())
mix = reverb(mix, 0.18, 1.4)
peak = np.max(np.abs(mix)) + 1e-9
import soundfile as sf
sf.write(f'{HERE}/stems/music.wav', (mix / peak * 0.8).astype(np.float32), SR)
for k, v in stems.items(): sf.write(f'{HERE}/stems/music_{k}.wav', (v / peak * 0.8).astype(np.float32), SR)
print('music', round(len(mix) / SR, 2), 's')

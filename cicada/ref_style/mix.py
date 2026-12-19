"""Audio for the Cicada 3301 Reel: processed narration + Mixkit music (ducked, with a silence beat) + Mixkit SFX synced
to cuts and words. Writes ../out/mix.wav (48 kHz stereo); final loudness is set in the mux (-14 LUFS, -1 dBTP)."""
import json
import os
import subprocess
import sys

import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compose as C  # noqa: E402

ROOT = C.ROOT
SR = 48000
DUR = C.DUR
NS = int(DUR * SR)


def rd(path, start=0.0, stereo=True, af=None):
    cmd = ['ffmpeg', '-v', 'error', '-ss', f'{start:.3f}', '-i', path]
    if af:
        cmd += ['-af', af]
    cmd += ['-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    x = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()
    return x


def db(d):
    return 10 ** (d / 20)


def place(bus, x, t, gain_db, pan=0.0, pan_to=None, fade_out=0.05, length=None):
    if length:
        x = x[:int(length * SR)].copy()
    n = len(x)
    if n == 0:
        return
    k = np.ones(n, np.float32)
    fo = int(fade_out * SR)
    if fo and n > fo:
        k[-fo:] = np.linspace(1, 0, fo)
    p = np.full(n, pan, np.float32) if pan_to is None else np.linspace(pan, pan_to, n).astype(np.float32)
    gl = np.cos((p + 1) * np.pi / 4) * np.sqrt(2)
    gr = np.sin((p + 1) * np.pi / 4) * np.sqrt(2)
    a = int(t * SR)
    s0 = max(0, -a)
    a = max(0, a)
    b = min(NS, a + n - s0)
    if b <= a:
        return
    seg = x[s0:s0 + (b - a)] * (k[s0:s0 + (b - a)] * db(gain_db))[:, None]
    seg[:, 0] *= gl[s0:s0 + (b - a)]
    seg[:, 1] *= gr[s0:s0 + (b - a)]
    bus[a:b] += seg


SFX = os.path.join(ROOT, 'assets', 'sfx')


def sfx(name, peak_at, peak_in_file, gain_db, **kw):
    """Place an effect so that its loudest moment lands at `peak_at` (s)."""
    start = peak_at - peak_in_file
    x = rd(os.path.join(SFX, name))
    if start < 0:
        x = x[int(-start * SR):]
        start = 0
    place(BUS, x, start, gain_db, **kw)


BUS = np.zeros((NS, 2), np.float32)

# ---------------------------------------------------------------- narration (clean, present, controlled)
VO_AF = ('highpass=f=85,lowpass=f=15000,equalizer=f=220:t=q:w=1.1:g=-2.5,equalizer=f=3200:t=q:w=1.0:g=2.0,'
         'equalizer=f=7200:t=q:w=2.0:g=-1.5,acompressor=threshold=-21dB:ratio=3:attack=6:release=90:makeup=2,'
         'alimiter=limit=0.89')
voice = rd(os.path.join(ROOT, 'audio', 'voice.wav'), af=VO_AF)
v = np.zeros((NS, 2), np.float32)
v[:min(NS, len(voice))] = voice[:NS]

# speech envelope -> music ducking (sidechain-style, 40 ms attack, 350 ms release)
e = np.abs(v[:, 0])
win = int(0.03 * SR)
env = np.convolve(e, np.ones(win) / win, 'same')
env /= env.max() + 1e-9
act = (env > 0.05).astype(np.float32)
att, rel = int(0.04 * SR), int(0.35 * SR)
sm = np.zeros_like(act)
g = 0.0
for i in range(0, NS, 240):                       # 5 ms steps
    target = act[i:i + 240].max()
    g = g + (target - g) * (240 / att if target > g else 240 / rel)
    g = min(1, max(0, g))
    sm[i:i + 240] = g

# ---------------------------------------------------------------- music: Mixkit "Echoes" (Andrew Ev), from 10 s in
mus = rd(os.path.join(ROOT, 'assets', 'music', 'echoes_188.mp3'), start=10.0)[:NS]
m = np.zeros((NS, 2), np.float32)
m[:len(mus)] = mus
t = np.arange(NS) / SR
mg = db(-11) * (1 - sm * (1 - db(-9)))           # bed, ducked 9 dB under speech
mg *= np.clip(t / 0.25, 0, 1)
# the silence beat: "...who built it." -> nothing -> "Or why." + title
it_end = [w for w in C.WORDS if w['line'] == 7][-1]['e']
why_s = [w for w in C.WORDS if w['line'] == 8][0]['s']
title = C.LINES[8]['e'] - 0.05
mg *= np.where(t < it_end, 1.0, np.where(t < title, np.clip(1 - (t - it_end) / 0.18, 0, 1), 1.0))
mg *= np.where(t >= title, np.clip((t - title) / 0.05, 0, 1) * db(3), 1.0)
mg *= np.clip((DUR - t) / 1.6, 0, 1)
BUS += m * mg[:, None]

# ---------------------------------------------------------------- effects (peak-aligned)
S = C.SHOTS
W = {}
for x in C.WORDS:
    W.setdefault(x['w'], []).append(x)
sfx('1143.mp3', 0.06, 0.61, -9)                              # hook: deep cinematic impact on frame 1
sfx('2548.wav', S[1]['t0'] + 0.1, 1.13, -21, pan=-0.2)       # "Hidden" — faint digital interference
sfx('1486.wav', S[1]['t0'], 0.62, -20, pan=-0.3, pan_to=0.3)  # blur dissolve air
sfx('2532.wav', S[1]['t0'] + 0.3, 0.3, -27, pan=-0.35, length=1.9, fade_out=0.3)   # typing under the code
sfx('2299.wav', W['people'][0]['s'] + 0.05, 0.11, -14)       # "ordinary people" — sub hit
sfx('2615.wav', S[4]['t0'], 1.58, -15, pan=-0.7, pan_to=0.7)  # whip to the Earth
sfx('1486.wav', S[5]['t0'], 0.62, -21, pan=0.3, pan_to=-0.3)  # dissolve to the laptop
sfx('2568.wav', S[5]['t0'] + 0.35, 0.03, -18, pan=0.25)      # the image comes up on screen
sfx('2532.wav', S[6]['t0'] + 0.1, 0.3, -26, pan=-0.3, length=1.8, fade_out=0.3)   # code
sfx('2862.wav', S[7]['t0'] + 0.08, 0.03, -16, pan=0.35, length=0.75, fade_out=0.15)  # dial tone
sfx('2300.wav', S[8]['t0'], 2.15, -13)                        # flash cut: sub knock
sfx('2615.wav', S[9]['t0'], 1.58, -16, pan=0.7, pan_to=-0.7)  # whip to the map
sfx('1530.wav', S[9]['t0'] + 0.45, 0.34, -19, pan=-0.2)       # pins on the map
sfx('1144.mp3', title, 6.36, -17)                              # riser building to the title
sfx('498.wav', C.LINES[7]['s'], 0.08, -12)                     # "To this day" — heartbeat impact
sfx('2300.wav', S[12]['t0'], 2.15, -14)                       # flash into the cicada
sfx('1143.mp3', title, 0.61, -8)                               # title impact

# ---------------------------------------------------------------- sum, keep the voice on top
BUS += v * db(0)
pk = np.abs(BUS).max()
BUS = BUS / pk * db(-1.5)
sf.write(os.path.join(ROOT, 'out', 'mix.wav'), BUS, SR, subtype='PCM_24')
vr = np.sqrt(np.mean(v[:, 0] ** 2))
mr = np.sqrt(np.mean((m[:, 0] * mg) ** 2))
print('voice/music RMS dB', round(20 * np.log10(vr / mr), 1), '| speech gaps ducking range 9 dB | silence', round(it_end, 2), '->', round(title, 2))

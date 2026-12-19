"""Mix for the 16:9 Digital War video: the user's narration (cleaned, compressed), Mixkit "Silent Descent" (Eugenio
Mininni) from 20 s in so its build follows the story, sidechain-style ducking, and a few peak-aligned Mixkit SFX.
Writes ../out/mix_dw2.wav (48 kHz stereo); loudness and true peak are set in the master step."""
import os
import subprocess
import sys

import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dw2 as D  # noqa: E402

ROOT = D.ROOT
SR = 48000
DUR = D.DUR
NS = int(DUR * SR)
SFX = os.path.join(os.path.dirname(ROOT), 'cicada', 'assets', 'sfx')
MUSIC = '/tmp/claude-0/s/950189618286/scratchpad/mk2/m614.mp3'


def rd(path, start=0.0, af=None):
    cmd = ['ffmpeg', '-v', 'error', '-ss', f'{max(0, start):.3f}', '-i', path]
    if af:
        cmd += ['-af', af]
    cmd += ['-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()


def db(d):
    return 10 ** (d / 20)


BUS = np.zeros((NS, 2), np.float32)


def place(x, t, gain_db, pan=0.0, pan_to=None, length=None, fade_out=0.05):
    if length:
        x = x[:int(length * SR)].copy()
    n = len(x)
    k = np.ones(n, np.float32)
    fo = int(fade_out * SR)
    if 0 < fo < n:
        k[-fo:] = np.linspace(1, 0, fo)
    p = np.full(n, pan, np.float32) if pan_to is None else np.linspace(pan, pan_to, n).astype(np.float32)
    gl, gr = np.cos((p + 1) * np.pi / 4) * np.sqrt(2), np.sin((p + 1) * np.pi / 4) * np.sqrt(2)
    a = int(t * SR)
    s0 = max(0, -a)
    a = max(0, a)
    b = min(NS, a + n - s0)
    if b <= a:
        return
    seg = x[s0:s0 + b - a] * (k[s0:s0 + b - a] * db(gain_db))[:, None]
    seg[:, 0] *= gl[s0:s0 + b - a]
    seg[:, 1] *= gr[s0:s0 + b - a]
    BUS[a:b] += seg


def sfx(name, peak_at, peak_in_file, gain_db, **kw):
    x = rd(os.path.join(SFX, name))
    start = peak_at - peak_in_file
    if start < 0:
        x = x[int(-start * SR):]
        start = 0
    place(x, start, gain_db, **kw)


# ---------------------------------------------------------------- narration: the user's own recording
VO_AF = ('highpass=f=75,lowpass=f=15000,equalizer=f=250:t=q:w=1.2:g=-2,equalizer=f=3200:t=q:w=1.0:g=2,'
         'equalizer=f=7000:t=q:w=2.0:g=-1.5,acompressor=threshold=-30dB:ratio=3:attack=6:release=100:makeup=10,'
         'alimiter=limit=0.9')
voice = rd(os.path.join(ROOT, 'audio', 'voice_raw.wav'), af=VO_AF)
v = np.zeros((NS, 2), np.float32)
v[:min(NS, len(voice))] = voice[:NS]
v *= db(-1.0) / (np.abs(v).max() + 1e-9)

e = np.abs(v[:, 0])
env = np.convolve(e, np.ones(1440) / 1440, 'same')
env /= env.max() + 1e-9
act = (env > 0.05).astype(np.float32)
duck = np.zeros(NS, np.float32)
g = 0.0
for i in range(0, NS, 240):
    tg = act[i:i + 240].max()
    g += (tg - g) * (240 / (0.05 * SR) if tg > g else 240 / (0.4 * SR))
    g = min(1.0, max(0.0, g))
    duck[i:i + 240] = g

# ---------------------------------------------------------------- music bed (evolves with the story)
t = np.arange(NS) / SR
m = np.zeros((NS, 2), np.float32)
x = rd(MUSIC, start=20.0)[:NS]
m[:len(x)] = x
gm = db(-5) * (1 - duck * (1 - db(-7)))
gm *= np.clip(t / 0.15, 0, 1) * np.clip((DUR - t) / 1.8, 0, 1)
gm *= np.where((t > D.CH[3]['t0']) & (t < D.CH[3]['t1']), 0.6, 1.0)          # "But here's the question." — hush
gm *= np.where((t > D.CH[15]['t0']) & (t < D.CH[15]['t1']), 0.55, 1.0)       # "Now think about this." — hush
BUS += m * gm[:, None]

# ---------------------------------------------------------------- effects
for c in D.CH:
    if c.get('smear'):
        sfx('1486.wav', c['t0'] + 0.06, 0.62, -22, pan=-0.6, pan_to=0.6)
seen = set()
for c in D.CH:
    gname = c.get('cards')
    if gname and gname not in seen:
        seen.add(gname)
        sfx('1530.wav', c['t0'] + 0.2, 0.34, -26, pan=-0.2)
for c in D.CH:
    for disp, ts in c['big_w']:
        if disp in ('80', 'breached.'):
            sfx('2299.wav', ts + 0.03, 0.11, -15)
    if c.get('badge'):
        sfx('2568.wav', c['big_w'][0][1] + 0.5, 0.03, -18, pan=0.4)
    if c['big_w'] and c['big_w'][0][0] == 'who did it?':
        for disp, ts in c['big_w']:
            sfx('2533.wav', ts, 0.03, -22)
sfx('1143.mp3', D.END_T0 + 0.45, 0.61, -14)

BUS += v
BUS *= db(-1.5) / (np.abs(BUS).max() + 1e-9)
sf.write(os.path.join(ROOT, 'out', 'mix_dw2.wav'), BUS, SR, subtype='PCM_24')
sp = duck > 0.5
r = lambda a: np.sqrt(np.mean(a ** 2)) + 1e-9  # noqa: E731
print('voice/music during speech %.1f dB, in gaps music sits %.1f dB below voice-average' % (
    20 * np.log10(r(v[sp, 0]) / r((m * gm[:, None])[sp, 0])), 20 * np.log10(r(v[sp, 0]) / r((m * gm[:, None])[~sp, 0]))))

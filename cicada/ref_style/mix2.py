"""v2 mix: Lewis narration + Mixkit music following the reference's arc (dark bed -> epic drums climax -> silence ->
title hit) + peak-aligned Mixkit SFX. Writes ../out/mix2.wav (48 kHz stereo). Loudness is set in the mux."""
import os
import subprocess
import sys

import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compose2 as C  # noqa: E402

ROOT = C.ROOT
SR = 48000
DUR = C.DUR
NS = int(DUR * SR)
SFX = os.path.join(ROOT, 'assets', 'sfx')


def rd(path, start=0.0, af=None):
    cmd = ['ffmpeg', '-v', 'error', '-ss', f'{max(0, start):.3f}', '-i', path]
    if af:
        cmd += ['-af', af]
    cmd += ['-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()


def db(d):
    return 10 ** (d / 20)


BUS = np.zeros((NS, 2), np.float32)


def place(x, t, gain_db, pan=0.0, pan_to=None, fade_out=0.06, length=None):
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


t = np.arange(NS) / SR
B, cs = C.B, C.cs
IT_END, WHY, TITLE = C.IT_END, C.WHY, C.TITLE
CUT = WHY - 0.12                               # hard cut to the cicada (scene 9)

# ---------------------------------------------------------------- narration
VO_AF = ('highpass=f=70,lowpass=f=14500,equalizer=f=120:t=q:w=0.9:g=1.2,equalizer=f=300:t=q:w=1.2:g=-2.5,'
         'equalizer=f=3000:t=q:w=1.0:g=2.2,equalizer=f=6800:t=q:w=2.0:g=-2,'
         'acompressor=threshold=-22dB:ratio=3:attack=5:release=90:makeup=2,alimiter=limit=0.9')
voice = rd(os.path.join(ROOT, 'audio2', 'voice.wav'), af=VO_AF)
v = np.zeros((NS, 2), np.float32)
v[:min(NS, len(voice))] = voice[:NS]
e = np.abs(v[:, 0])
env = np.convolve(e, np.ones(1440) / 1440, 'same')
env /= env.max() + 1e-9
act = (env > 0.05).astype(np.float32)
duck = np.zeros(NS, np.float32)
g = 0.0
for i in range(0, NS, 240):
    tg = act[i:i + 240].max()
    g += (tg - g) * (240 / (0.04 * SR) if tg > g else 240 / (0.35 * SR))
    g = min(1.0, max(0.0, g))
    duck[i:i + 240] = g

# ---------------------------------------------------------------- music
# dark bed: Mixkit "Echoes" (Andrew Ev), from 10 s into the track
bed = np.zeros((NS, 2), np.float32)
x = rd(os.path.join(ROOT, 'assets', 'music', 'echoes_188.mp3'), start=10.0)[:NS]
bed[:len(x)] = x
gb = db(-13) * (1 - duck * (1 - db(-8)))
gb *= np.clip(t / 0.2, 0, 1)
gb *= np.where(t < 19.0, 1.0, np.clip(1 - (t - 19.0) / 1.5, 0.45, 1))        # sits lower under the drums
gb *= np.where(t < IT_END + 0.02, 1.0, 0.0)                                    # silence
gb += np.where(t >= TITLE, np.clip((t - TITLE) / 0.08, 0, 1) * db(-9) * np.clip((DUR - t) / 1.6, 0, 1), 0.0)
BUS += bed * gb[:, None]
# climax: Mixkit "Epical Drums 03" — its big entrance (3.0 s into the file) lands on "Then posters"
d_in = cs(8) - 0.08
dr = np.zeros((NS, 2), np.float32)
x = rd(os.path.join(ROOT, 'assets', 'music', 'drums_678.mp3'), start=0.0, af='equalizer=f=2500:t=q:w=1.2:g=-5,equalizer=f=900:t=q:w=1.0:g=-2')
a0 = int((d_in - 3.0) * SR)
s0 = max(0, -a0)
a0 = max(0, a0)
L = min(NS - a0, len(x) - s0)
dr[a0:a0 + L] = x[s0:s0 + L]
gd = db(-15) * (1 - duck * (1 - db(-9)))
gd *= np.clip((t - (d_in - 3.0)) / 0.1, 0, 1)
gd *= np.where(t < IT_END + 0.02, np.clip(1 + (t - d_in) / 30, 1, 1.25), 0.0)  # builds, then cuts dead
BUS += dr * gd[:, None]

# ---------------------------------------------------------------- effects (peak-aligned to the picture)
sfx('1279.wav', 0.28, 0.95, -6)                               # thunder on the first lightning
sfx('1279.wav', 1.95, 0.95, -13, pan=0.4)                      # distant thunder
sfx('2615.wav', 2.3, 1.58, -19)                                # the screen rises into frame
sfx('1486.wav', B[1] + 0.35, 0.62, -19, pan=-0.6, pan_to=0.0)  # hooded figure slides in
sfx('1279.wav', B[2], 0.95, -8)                                # flash -> crowd
sfx('2297.wav', B[3] + 0.6, 0.81, -15)                         # Earth rises: bass rumble
sfx('2615.wav', B[4], 1.58, -15, pan=0.7, pan_to=-0.7)         # slide panel
sfx('2532.wav', B[5] + 0.2, 0.3, -26, pan=-0.3, length=1.6, fade_out=0.3)   # typing under the code
sfx('2615.wav', cs(7) + 0.12, 1.58, -16, pan=0.8, pan_to=-0.4) # phone panel slides in
sfx('2862.wav', cs(7) + 0.45, 0.03, -20, pan=0.3, length=0.7, fade_out=0.15)  # dial tone
sfx('2615.wav', B[6], 1.58, -17, pan=0.7, pan_to=-0.7)         # slide to the map
sfx('1530.wav', B[6] + 0.55, 0.34, -20, pan=-0.2)              # pin
sfx('1279.wav', B[7], 0.95, -9)                                # flash -> puzzle
sfx('498.wav', cs(10), 0.08, -11)                              # "To this day" — heartbeat impact
sfx('1279.wav', CUT - 0.08, 0.95, -11, length=1.25, fade_out=0.35)   # hard cut: thunder crack, tail cut before "Or... why?"
sfx('1143.mp3', TITLE, 0.61, -7)                               # title impact

BUS += v
BUS *= db(-1.5) / (np.abs(BUS).max() + 1e-9)
sf.write(os.path.join(ROOT, 'out', 'mix2.wav'), BUS, SR, subtype='PCM_24')
sp = duck > 0.5
print('voice/music RMS (speech) dB', round(20 * np.log10(np.sqrt(np.mean(v[sp, 0] ** 2)) / np.sqrt(np.mean(((bed * gb[:, None] + dr * gd[:, None])[sp, 0]) ** 2))), 1),
      '| drums in', round(d_in, 2), '| silence', round(IT_END, 2), '->', round(CUT, 2), '| title', round(TITLE, 2))
for a, b_ in ((0, 19), (19.2, 26)):
    m_ = sp & (t >= a) & (t < b_)
    mus = (bed * gb[:, None] + dr * gd[:, None])[m_, 0]
    print(f'{a}-{b_}s voice/music', round(20 * np.log10(np.sqrt(np.mean(v[m_, 0] ** 2)) / np.sqrt(np.mean(mus ** 2))), 1), 'dB')

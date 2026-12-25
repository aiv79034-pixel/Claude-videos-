"""Final mix: narration (dominant) + synthesized SFX on picture cues + beds (fridge hum while lit,
room tone inside / night crickets outside, following the camera) + score ducked under speech.
Writes audio/mix.wav (48 kHz) normalised later by ffmpeg loudnorm to -14 LUFS / -1.5 dBTP, stems/, cues.md."""
import json, os, numpy as np, soundfile as sf
from dsp import SR, lp, norm
import sfx

H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
TM = json.load(open(f'{H}/timing.json')); words = json.load(open(f'{R}/voice/words.json'))
voice, sr = sf.read(f'{R}/voice/narration.wav', dtype='float32')
if voice.ndim > 1: voice = voice.mean(1)
assert sr == SR
DUR = TM['times']['DURATION']; N = int(DUR * SR)
def fit(x): y = np.zeros(N, np.float32); n = min(N, len(x)); y[:n] = x[:n]; return y
voice = fit(voice)
db = lambda g: 10 ** (g / 20)

# ---- SFX ----
fx = np.zeros(N, np.float32); log = []
for c in TM['cues']:
    if c['name'] not in sfx.LIB: print('missing', c['name']); continue
    x = np.asarray(sfx.LIB[c['name']](), np.float32)
    if len(x) < 20: continue
    i = int(c['t'] * SR); j = min(N, i + len(x))
    if i >= N: continue
    fx[i:j] += x[:j - i] * db(c['gain'])
    log.append(f"| {c['t']:6.2f} | {c['name']} | {c['gain']} dB |")

# ---- beds from per-frame states ----
st = np.array(TM['states'])
tt = np.arange(N) / SR
fridge_on = lp(np.interp(tt, st[:, 0], st[:, 1]), 6)
inside = lp(np.interp(tt, st[:, 0], st[:, 2]), 3)
hum = sfx.fridge_hum(DUR + 0.1)[:N] * fridge_on * db(-14)
room = sfx.room_tone(DUR + 0.1)[:N] * inside * db(-4)
night = sfx.crickets(DUR + 0.1)[:N] * (1 - inside) * db(-2)
# town goes dark: crickets get louder (silence of no electricity), lamps back: normal
beds = (hum + room + night).astype(np.float32)

# ---- music, ducked under speech ----
mus, _ = sf.read(f'{H}/stems/music.wav', dtype='float32'); mus = fit(mus)
speech = np.zeros(N, np.float32)
for w in words:
    a, b = int((w['start'] - 0.05) * SR), int((w['end'] + 0.12) * SR); speech[max(0, a):min(N, b)] = 1
k = int(0.12 * SR); speech = np.convolve(speech, np.ones(k) / k, 'same')
duck = 1 - 0.45 * np.clip(speech * 1.5, 0, 1)
mus = mus * duck * db(-9)

# deadpan silence: everything but voice + switch drops out between 'notice' and the flick
T = TM['times']
s0, s1 = T['notice'] - 0.3, T['flick'] + 0.05
g = np.ones(N, np.float32); a, b = int(s0 * SR), int(s1 * SR)
g[a:b] = 0.25; g = lp(g, 4).astype(np.float32)
beds *= g

v = voice * db(0); f = fx * db(-5); m = mus
mix = v + f + beds + m
# soft fade tail
fo = int(0.6 * SR); mix[-fo:] *= np.linspace(1, 0, fo)
peak = np.max(np.abs(mix)); mix = mix / max(peak, 1e-6) * 0.89
os.makedirs(f'{H}/stems', exist_ok=True)
sc = 0.89 / max(peak, 1e-6)
for name, x in (('voice', v), ('sfx', f), ('beds', beds), ('music_ducked', m)):
    sf.write(f'{H}/stems/{name}.wav', (x * sc).astype(np.float32), SR)
sf.write(f'{H}/mix_raw.wav', mix.astype(np.float32), SR)
open(f'{H}/cues.md', 'w').write('# SFX cue sheet (all synthesized)\n\n| t (s) | cue | gain |\n|---|---|---|\n' + '\n'.join(log) +
    f'\n\nBeds: fridge hum while the fridge light is on (-14 dB), room tone inside / crickets outside following the camera.\n'
    f'Music ducked 45% under speech; deadpan drop {s0:.2f}-{s1:.2f} s.\n')
print('mix', round(N / SR, 2), 's peak', round(float(peak), 2))

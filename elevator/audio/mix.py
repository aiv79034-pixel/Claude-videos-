"""Final mix: narration (dominant) + Mixkit music kept very low and ducked under speech + Mixkit SFX on picture cues.
usage: python mix.py <mixkit dir> <out wav>"""
import sys, os, subprocess, tempfile, numpy as np, soundfile as sf
MK, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__)); SR = 48000; DUR = 31.6
def rd(f, mono=False):
    with tempfile.TemporaryDirectory() as td:
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', f, '-ar', str(SR), '-ac', '1' if mono else '2', td + '/a.wav'])
        x, _ = sf.read(td + '/a.wav', dtype='float32')
    return x if x.ndim == 2 else np.stack([x, x], 1)
db = lambda d: 10 ** (d / 20)
N = int(DUR * SR); mix = np.zeros((N, 2), np.float32)
voice = rd(f'{HERE}/voice.wav'); v = np.zeros((N, 2), np.float32); v[:min(N, len(voice))] = voice[:N]
# speech envelope for ducking (50 ms window, 300 ms release)
e = np.abs(v[:, 0]); win = int(0.05 * SR); env = np.convolve(e, np.ones(win) / win, 'same'); env = env / (env.max() + 1e-9)
act = (env > 0.04).astype(np.float32); rel = int(0.3 * SR); act = np.convolve(act, np.ones(rel) / rel, 'same'); act = np.clip(act * 3, 0, 1)
# music: Mixkit "Kidding Around", very low, ducked a further 6 dB under speech, fades at the end
mu = rd(f'{MK}/m613.mp3'); m = np.zeros((N, 2), np.float32); m[:min(N, len(mu))] = mu[:N]
g = db(-27) * (1 - act * (1 - db(-6)))
t = np.arange(N) / SR
g *= np.clip(t / 0.6, 0, 1) * np.clip((DUR - t) / 1.5, 0, 1)
g *= np.where((t > 25.9) & (t < 27.4), np.clip(np.abs(t - 26.65) / 0.75, 0.0, 1), 1)  # dip at the black "ten years later"
mix += m * g[:, None]
def sfx(id_, at, gain_db, length=None, fade=0.05):
    x = rd(f'{MK}/sfx/{id_}.mp3')
    if length: x = x[:int(length * SR)]
    k = np.ones(len(x), np.float32); f = int(fade * SR); k[-f:] = np.linspace(1, 0, f)
    a = int(at * SR); b = min(N, a + len(x)); mix[a:b] += x[:b - a] * k[:b - a, None] * db(gain_db)
CUES = [  # (id, time s, gain dB, length)
    (2863, 0.25, -20, None),    # elevator chime: someone is holding it
    (2151, 5.35, -24, None),    # "that's a mistake" low fail tone
    (1830, 14.95, -18, None),   # vending machine button
    (2826, 15.25, -28, 1.0),    # coffee pour
    (3207, 16.95, -20, 1.2),    # sip
    (2379, 17.65, -22, 1.6),    # newspaper
    (1534, 20.6, -17, None),    # doors slide shut
    (1492, 22.5, -22, None),    # whoosh to the street
    (1274, 22.65, -28, 3.6),    # running steps on the pavement
    (1227, 26.3, -26, 3.2),     # crickets in the dead lobby
    (1534, 27.3, -18, None),    # doors open, ten years later
    (2863, 27.25, -22, None),   # chime
]
for c in CUES: sfx(*c)
mix += v * db(0)
pk = np.abs(mix).max(); mix = mix / pk * db(-1.0)
sf.write(OUT, mix, SR, subtype='PCM_24')
vr = np.sqrt(np.mean((v[:, 0]) ** 2)); mr = np.sqrt(np.mean((m[:, 0] * g) ** 2)); print('voice/music RMS dB', round(20 * np.log10(vr / mr), 1))

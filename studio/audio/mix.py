"""Final mix: narrator on top, BGM 18 dB under the voice (and ducked a further ~4 dB while he speaks), SFX on cues.
mix(vo_wav, cues=[(t, file, gain_db)], bgm=file, dur, out_wav)"""
import os, subprocess, tempfile, numpy as np, soundfile as sf
SFX = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'assets', 'sfx')
SR = 48000


def load(path, lufs=None):
    """decode any file to float32 stereo 48 kHz (optionally loudness-normalised)"""
    tmp = tempfile.mktemp(suffix='.wav')
    af = ['-af', f'loudnorm=I={lufs}:TP=-2:LRA=11'] if lufs is not None else []
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', path, *af, '-ac', '2', '-ar', str(SR), tmp], check=True)
    a, _ = sf.read(tmp, dtype='float32'); os.remove(tmp)
    return a


def env(x, win):
    e = np.sqrt(np.convolve((x ** 2).mean(1), np.ones(win) / win, 'same'))
    return e


def mix(vo_wav, cues, bgm, dur, out_wav, bgm_under=18.0, duck=4.0, bgm_start=0.0):
    n = int(dur * SR)
    vo = load(vo_wav)                         # already -14 LUFS
    out = np.zeros((n, 2), np.float32)
    out[:min(n, len(vo))] += vo[:n]
    # BGM: loudness 18 dB below the voice, loop if short, fade in/out, duck under speech
    m = load(bgm, lufs=-14 - bgm_under)
    m = m[int(bgm_start * SR):]
    while len(m) < n:
        m = np.concatenate([m, m])
    m = m[:n].copy()
    v = env(np.pad(vo, ((0, max(0, n - len(vo))), (0, 0)))[:n], int(0.05 * SR))
    speaking = np.clip((20 * np.log10(v + 1e-6) + 45) / 10, 0, 1)
    k = int(0.25 * SR); speaking = np.convolve(speaking, np.ones(k) / k, 'same')   # smooth attack/release
    m *= (10 ** (-duck * speaking / 20))[:, None]
    fi, fo = int(0.4 * SR), int(1.2 * SR)
    m[:fi] *= np.linspace(0, 1, fi)[:, None]; m[-fo:] *= np.linspace(1, 0, fo)[:, None]
    out += m
    cache = {}
    for t, f, g in cues:
        if f not in cache:
            cache[f] = load(os.path.join(SFX, f))
        s = cache[f] * (10 ** (g / 20)); i = int(t * SR)
        if i >= n:
            continue
        j = min(n, i + len(s)); out[i:j] += s[:j - i]
    peak = np.abs(out).max()
    if peak > 0.89:                           # soft safety limiter
        out = np.tanh(out / 0.89 * 1.1) * 0.89 / np.tanh(1.1)
    sf.write(out_wav, out, SR)
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', out_wav, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    print('mix', [l.strip() for l in r.splitlines() if l.strip().startswith('I:')][-1:])

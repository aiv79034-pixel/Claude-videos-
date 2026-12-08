"""Prosody / similarity metrics used to tune the cloned narrator.

f0_stats  : pitch median (Hz) and expressiveness = std of pitch in semitones
rate      : voiced-onset rate (syllable-ish events per second of speech)
best_window: most expressive N-second window of a source clip (for the TTS reference)
"""
import numpy as np


def f0_stats(y, sr):
    import librosa
    f0, vflag, _ = librosa.pyin(y.astype(np.float32), fmin=65, fmax=260, sr=sr, frame_length=1024)
    f = f0[vflag & ~np.isnan(f0)]
    if len(f) < 10:
        return dict(f0_med=0, f0_st=0, voiced=0)
    st = 12 * np.log2(f / np.median(f))
    return dict(f0_med=round(float(np.median(f)), 1), f0_st=round(float(np.std(st)), 2),
                f0_range=round(float(np.percentile(st, 95) - np.percentile(st, 5)), 2),
                voiced=round(float(vflag.mean()), 2))


def rate(y, sr):
    import librosa
    on = librosa.onset.onset_detect(y=y.astype(np.float32), sr=sr, units="time")
    speech = (np.abs(y) > 0.02 * np.abs(y).max()).mean() * len(y) / sr
    return round(len(on) / max(speech, 0.1), 2)


def energy_var(y, sr):
    k = int(0.05 * sr)
    e = np.array([np.sqrt(np.mean(y[i:i + k] ** 2)) for i in range(0, len(y) - k, k)])
    e = 20 * np.log10(e[e > 1e-4] + 1e-9)
    return round(float(np.std(e)), 2)


def best_window(y, sr, length=10.0, step=0.5):
    best = None
    for s in np.arange(0, len(y) / sr - length, step):
        seg = y[int(s * sr):int((s + length) * sr)]
        st = f0_stats(seg, sr)
        score = st["f0_st"] + 0.15 * energy_var(seg, sr)
        if best is None or score > best[0]:
            best = (score, s, st)
    return best

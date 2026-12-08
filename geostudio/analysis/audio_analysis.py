"""Audio analysis of the references: loudness, true peak, tempo, onset density,
spectral balance, speech-free gaps (music level), word timings via faster-whisper."""
import json
import subprocess
import sys

import librosa
import numpy as np
import pyloudnorm as pyln
import soundfile as sf


def ebur(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    tail = r[r.rfind("Summary:"):]
    vals = {}
    for key in ["I:", "LRA:", "Peak:"]:
        k = tail.find(key)
        vals[key[:-1]] = float(tail[k + len(key):].split()[0])
    return vals


res = {}
from faster_whisper import WhisperModel
model = WhisperModel("small.en", device="cpu", compute_type="int8")
for i in range(1, 8):
    p = f"refs/a{i}.wav"
    y, sr = sf.read(p)
    mono = y.mean(1)
    st = ebur(p)
    side = (y[:, 0] - y[:, 1]) / 2
    stereo_width = float(np.sqrt(np.mean(side ** 2)) / (np.sqrt(np.mean(mono ** 2)) + 1e-9))
    yl = librosa.resample(mono, orig_sr=sr, target_sr=22050)
    tempo, beats = librosa.beat.beat_track(y=yl, sr=22050)
    onset_env = librosa.onset.onset_strength(y=yl, sr=22050)
    onsets = librosa.onset.onset_detect(onset_envelope=onset_env, sr=22050, units="time")
    S = np.abs(librosa.stft(yl, n_fft=4096))
    freqs = librosa.fft_frequencies(sr=22050, n_fft=4096)
    band = lambda lo, hi: float(10 * np.log10(S[(freqs >= lo) & (freqs < hi)].mean() ** 2 + 1e-12))
    segs, _ = model.transcribe(librosa.resample(mono.astype(np.float32), orig_sr=sr, target_sr=16000), word_timestamps=True, beam_size=5)
    words = []
    for s in segs:
        for w in s.words:
            words.append([round(w.start, 2), round(w.end, 2), w.word.strip()])
    # gaps > 0.25 s between words -> measure residual (music/sfx) level
    gaps = []
    for a, b in zip(words, words[1:]):
        if b[0] - a[1] > 0.25:
            gaps.append((a[1] + 0.05, b[0] - 0.05))
    def rms_db(seg):
        return 20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9)
    gap_db = [rms_db(mono[int(a * sr):int(b * sr)]) for a, b in gaps if b - a > 0.1]
    speech_db = [rms_db(mono[int(w[0] * sr):int(w[1] * sr)]) for w in words if w[1] - w[0] > 0.12]
    pre = rms_db(mono[: int(max(0.05, words[0][0] - 0.02) * sr)]) if words else None
    dur = len(mono) / sr
    res[f"r{i}"] = dict(
        integrated_lufs=st["I"], lra=st["LRA"], true_peak_dbtp=st["Peak"],
        tempo_bpm=round(float(np.atleast_1d(tempo)[0]), 1), onsets_per_s=round(len(onsets) / dur, 2),
        stereo_side_ratio=round(stereo_width, 3),
        band_db={"sub<60": band(20, 60), "bass60-250": band(60, 250), "mid250-2k": band(250, 2000),
                 "presence2-6k": band(2000, 6000), "air6k+": band(6000, 11000)},
        words=len(words), words_per_s=round(len(words) / dur, 2),
        speech_rms_db=round(float(np.median(speech_db)), 1) if speech_db else None,
        gap_rms_db=round(float(np.median(gap_db)), 1) if gap_db else None,
        first_word_t=words[0][0] if words else None, last_word_t=words[-1][1] if words else None,
        dur=round(dur, 2),
        transcript=" ".join(w[2] for w in words), word_times=words)
    print(i, res[f"r{i}"]["integrated_lufs"], res[f"r{i}"]["tempo_bpm"], res[f"r{i}"]["words_per_s"], flush=True)
json.dump(res, open("analysis/out/audio.json", "w"), indent=1)

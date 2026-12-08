"""Narration generator v2: clones the narrator voice so it sounds like the source clip.

Chain (chosen with voice_lab.py, objective scores vs the source clip):
  1. Chatterbox **Turbo** TTS, prompted with the raw opening 10 s of the source (ref_open.wav)
  2. Chatterbox **voice conversion** toward the same reference  -> timbre similarity ~0.96
  3. ffmpeg **atempo** (WSOLA) slows the take to the source pace (2.7-2.9 words/s inside a sentence).
     Rubberband / PSOLA pitch shifts were tested and rejected: they drop similarity to 0.75-0.84,
     WSOLA keeps it at 0.95+.
  4. **Natural pauses**: comma gaps stretched to ~0.38 s (source median)
  5. **Long-term spectrum match** (EQ) to the source clip -> same mic/room character
Every take is transcribed with Whisper; the best of N seeds is kept (WER 0, best similarity,
prosody closest to the source).

Run with the TTS venv:
  /home/user/ttsenv/bin/python geostudio/voice/narrate.py script.txt out_dir [--only 3 5] [--tries 3]
Writes out_dir/NNN.wav (44.1 kHz mono) and out_dir/report.json.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SR = 44100
SRC_PITCH_HZ = 115.8        # measured on narrator_source.mp3
SRC_SENT_WPS = 3.2          # words/s inside a sentence, median of the 7 reference videos (3.18)
SRC_F0_ST = 4.43            # pitch expressiveness (std, semitones)
COMMA_PAUSE = 0.30          # reference videos: 0.34 s median comma gap

NUM = {"zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7",
       "eight": "8", "nine": "9", "ten": "10", "eleven": "11", "twelve": "12", "twenty": "20", "thirty": "30",
       "forty": "40", "fifty": "50", "hundred": "100", "thousand": "1000"}
SPELL = {"kilometres": "kilometers", "kilometre": "kilometer", "metres": "meters", "colour": "color",
         "neighbour": "neighbor", "neighbours": "neighbors", "centre": "center"}


def norm(s):
    w = re.sub(r"[^a-z0-9 ]", "", s.lower().replace("-", " ").replace(",", "")).split()
    return [NUM.get(SPELL.get(x, x), SPELL.get(x, x)) for x in w]


def wer(ref, hyp):
    r, h = norm(ref), norm(hyp)
    d = np.arange(len(h) + 1)
    for i in range(1, len(r) + 1):
        prev, d[0] = d.copy(), i
        for j in range(1, len(h) + 1):
            d[j] = min(prev[j] + 1, d[j - 1] + 1, prev[j - 1] + (r[i - 1] != h[j - 1]))
    return d[-1] / max(1, len(r))


def ensure_refs():
    import librosa
    import soundfile as sf
    ref = os.path.join(HERE, "ref_open.wav")
    if not os.path.exists(ref):
        y, _ = librosa.load(os.path.join(HERE, "narrator_source.mp3"), sr=24000)
        sf.write(ref, y[:int(10.2 * 24000)], 24000)
    return ref


def ltas(y, sr, n_fft=4096):
    import librosa
    S = np.abs(librosa.stft(y.astype(np.float32), n_fft=n_fft, hop_length=1024)) ** 2
    e = S.sum(0)
    S = S[:, e > np.percentile(e, 40)]  # speech frames only
    return np.sqrt(S.mean(1) + 1e-12), librosa.fft_frequencies(sr=sr, n_fft=n_fft)


def eq_match(y, sr, target_ltas, freqs, max_db=6.0):
    """Match long-term average spectrum (1/3-octave smoothed, +-max_db)."""
    import librosa
    cur, _ = ltas(y, sr)
    ratio_db = 20 * np.log10(target_ltas / cur)
    sm = np.copy(ratio_db)
    for i, f in enumerate(freqs):
        lo, hi = f / 2 ** (1 / 6), f * 2 ** (1 / 6)
        sel = (freqs >= lo) & (freqs <= hi)
        sm[i] = ratio_db[sel].mean() if sel.any() else ratio_db[i]
    sm -= np.median(sm[(freqs > 300) & (freqs < 3000)])
    sm = np.clip(sm, -max_db, max_db)
    sm[freqs < 60] = np.minimum(sm[freqs < 60], 0)
    S = librosa.stft(y.astype(np.float32), n_fft=4096, hop_length=1024)
    S *= (10 ** (sm / 20))[:, None]
    return librosa.istft(S, hop_length=1024, length=len(y))


def atempo(y, sr, tempo):
    import soundfile as sf
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, "a.wav"), os.path.join(d, "b.wav")
        sf.write(a, y, sr)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a, "-af", f"atempo={tempo:.4f}", b], check=True)
        y2, _ = sf.read(b)
    return y2.astype(np.float32)


def rubberband(y, sr, tempo, pitch_ratio):
    import soundfile as sf
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, "a.wav"), os.path.join(d, "b.wav")
        sf.write(a, y, sr)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a, "-af",
                        f"rubberband=tempo={tempo:.4f}:pitch={pitch_ratio:.4f}:formant=preserved:pitchq=quality"
                        ":transients=smooth:detector=soft:window=long", b], check=True)
        y2, _ = sf.read(b)
    return y2.astype(np.float32)


def stretch_comma_pauses(y, sr, words):
    """words: whisper words with timestamps on y. Insert silence after comma words to reach COMMA_PAUSE."""
    out, last = [], 0
    for a, b in zip(words, words[1:]):
        if a[2].endswith((",", ";", ":", "—")):
            gap = b[0] - a[1]
            if gap < COMMA_PAUSE:
                cut = int(((a[1] + b[0]) / 2) * sr)
                out.append(y[last:cut])
                out.append(np.zeros(int((COMMA_PAUSE - max(gap, 0)) * sr), np.float32))
                last = cut
    out.append(y[last:])
    return np.concatenate(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("out")
    ap.add_argument("--tries", type=int, default=3)
    ap.add_argument("--only", type=int, nargs="*")
    a = ap.parse_args()

    import librosa
    import soundfile as sf
    import torch
    from chatterbox.tts_turbo import ChatterboxTurboTTS
    from chatterbox.vc import ChatterboxVC
    from faster_whisper import WhisperModel
    from prosody import f0_stats

    torch.set_num_threads(os.cpu_count())
    ref = ensure_refs()
    tts = ChatterboxTurboTTS.from_pretrained(device="cpu")
    vc = ChatterboxVC.from_pretrained(device="cpu")
    vc.set_target_voice(ref)
    asr = WhisperModel("small.en", device="cpu", compute_type="int8")
    src, _ = librosa.load(os.path.join(HERE, "narrator_source.mp3"), sr=SR)
    target_ltas, freqs = ltas(src, SR)

    from chatterbox.tts import ChatterboxTTS  # only its speaker encoder, for similarity scoring
    ve = ChatterboxTTS.from_pretrained(device="cpu").ve

    def embed(w, sr):
        w16 = librosa.resample(w.astype(np.float32), orig_sr=sr, target_sr=16000)
        e = np.asarray(ve.embeds_from_wavs([w16], sample_rate=16000)).reshape(-1)
        return e / np.linalg.norm(e)

    ref_emb = embed(src, SR)

    def transcribe(w, sr):
        w16 = librosa.resample(w.astype(np.float32), orig_sr=sr, target_sr=16000)
        segs, _ = asr.transcribe(w16, beam_size=5, word_timestamps=True)
        ws = [(x.start, x.end, x.word.strip()) for s in segs for x in s.words]
        return " ".join(x[2] for x in ws), ws

    lines = [l.strip() for l in open(a.script) if l.strip()]
    os.makedirs(a.out, exist_ok=True)
    rep_path = os.path.join(a.out, "report.json")
    report = json.load(open(rep_path)) if os.path.exists(rep_path) else {}
    for n, text in enumerate(lines, 1):
        if a.only and n not in a.only:
            continue
        best = None
        for k in range(a.tries):
            seed = 1000 * n + k
            torch.manual_seed(seed)
            w = tts.generate(text, audio_prompt_path=ref, temperature=0.8, norm_loudness=False).squeeze(0).numpy()
            with tempfile.NamedTemporaryFile(suffix=".wav") as f:
                sf.write(f.name, w, tts.sr)
                w = vc.generate(f.name).squeeze(0).numpy()
            w = librosa.resample(w.astype(np.float32), orig_sr=vc.sr, target_sr=SR)
            # measure pace & pitch of this take, then correct toward the source
            hyp, ws = transcribe(w, SR)
            e = wer(text, hyp)
            span = (ws[-1][1] - ws[0][0]) if len(ws) > 1 else len(w) / SR
            artic = len(norm(text)) / max(span, 0.3)
            tempo = float(np.clip(SRC_SENT_WPS / artic, 0.78, 1.12))
            pitch = 1.0
            w = atempo(w, SR, tempo)
            _, ws2 = transcribe(w, SR)
            w = stretch_comma_pauses(w, SR, ws2)
            w = eq_match(w, SR, target_ltas, freqs)
            sim = float(embed(w, SR) @ ref_emb)
            st2 = f0_stats(w, SR)
            gap = abs(st2["f0_st"] - SRC_F0_ST)
            score = 3 * e - sim + 0.05 * gap
            info = dict(seed=seed, wer=round(e, 3), similarity=round(sim, 3), f0_med=st2["f0_med"], f0_st=st2["f0_st"],
                        tempo=round(tempo, 3), pitch=round(pitch, 3), text=text, heard=hyp)
            print(f"line {n} try {k}: {info}", flush=True)
            if best is None or score < best[0]:
                best = (score, w, info)
            if e == 0 and sim >= 0.92:
                break  # good enough: skip remaining takes
        w = best[1] / max(1e-6, np.abs(best[1]).max()) * 0.89
        sf.write(os.path.join(a.out, f"{n:03d}.wav"), w, SR)
        report[str(n)] = best[2]
        json.dump(report, open(rep_path, "w"), indent=1)


if __name__ == "__main__":
    main()

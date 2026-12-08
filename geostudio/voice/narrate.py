"""Narration generator: clones the narrator voice from narrator_ref.wav with Chatterbox TTS.

Every line is generated, transcribed with Whisper and compared with the script;
lines with word errors or low speaker similarity are regenerated with a new seed.

Run with the TTS venv:
  /home/user/ttsenv/bin/python geostudio/voice/narrate.py script.txt out_dir [--ref narrator_ref.wav]

script.txt: one sentence per line. Write numbers as words.
Output: out_dir/NNN.wav (24 kHz mono) + out_dir/report.json (seed, WER, similarity per line).
"""
import argparse
import json
import os
import re
import sys

import numpy as np
import torch
import torchaudio

HERE = os.path.dirname(os.path.abspath(__file__))
# Tuned for energetic explainer narration: slightly expressive, close to the reference pace.
SETTINGS = dict(exaggeration=0.55, cfg_weight=0.45, temperature=0.75)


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("out")
    ap.add_argument("--ref", default=os.path.join(HERE, "narrator_ref.wav"))
    ap.add_argument("--tries", type=int, default=4)
    ap.add_argument("--only", type=int, nargs="*", help="regenerate only these line numbers (1-based)")
    a = ap.parse_args()

    from chatterbox.tts import ChatterboxTTS
    from faster_whisper import WhisperModel

    torch.set_num_threads(os.cpu_count())
    model = ChatterboxTTS.from_pretrained(device="cpu")
    asr = WhisperModel("small.en", device="cpu", compute_type="int8")
    ve = model.ve  # Chatterbox's own speaker encoder, used for similarity scoring

    def embed(wav, sr):
        import librosa
        w = librosa.resample(wav.astype(np.float32), orig_sr=sr, target_sr=16000)
        e = ve.embeds_from_wavs([w], sample_rate=16000)
        e = np.asarray(e).reshape(-1)
        return e / np.linalg.norm(e)

    import soundfile as sf
    rw, rsr = sf.read(a.ref)
    ref_emb = embed(rw, rsr)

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
            np.random.seed(seed)
            wav = model.generate(text, audio_prompt_path=a.ref, **SETTINGS)
            w = wav.squeeze(0).numpy()
            import librosa
            w16 = librosa.resample(w, orig_sr=model.sr, target_sr=16000)
            hyp = " ".join(s.text for s in asr.transcribe(w16, beam_size=5)[0])
            e = wer(text, hyp)
            sim = float(embed(w, model.sr) @ ref_emb)
            score = e - 0.5 * sim
            print(f"line {n} try {k}: WER {e:.2f} sim {sim:.3f} | {hyp.strip()}", flush=True)
            if best is None or score < best[0]:
                best = (score, w, dict(seed=seed, wer=round(e, 3), similarity=round(sim, 3), text=text, heard=hyp.strip()))
            if e == 0 and sim > 0.80:
                break
        sf.write(os.path.join(a.out, f"{n:03d}.wav"), best[1], model.sr)
        report[str(n)] = best[2]
        json.dump(report, open(rep_path, "w"), indent=1)


if __name__ == "__main__":
    main()

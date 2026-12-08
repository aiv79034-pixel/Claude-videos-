"""Voice lab: A/B test cloning strategies against the source voice with objective metrics.

Each variant renders the same paragraph; we report speaker similarity (Chatterbox
VoiceEncoder), pitch median / expressiveness / range, onset rate and WER, and the
distance of each prosody metric to the source clip.
"""
import json
import os
import sys
import time

import librosa
import numpy as np
import soundfile as sf
import torch

sys.path.insert(0, os.path.dirname(__file__))
from prosody import f0_stats, rate  # noqa: E402
from narrate import wer  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "lab")
os.makedirs(OUT, exist_ok=True)
torch.set_num_threads(os.cpu_count())

TEXT = ("Imagine that every country on Earth grew with how much coffee it drinks. "
        "Finland drinks the most in the world, so it swells right over Sweden and Norway!")

src, _ = librosa.load(os.path.join(HERE, "narrator_source.mp3"), sr=24000)
# reference cuts, raw (no loudness processing): the most expressive 10 s window and the opening
sf.write(os.path.join(OUT, "ref_best.wav"), src[int(39.0 * 24000):int(49.4 * 24000)], 24000)
sf.write(os.path.join(OUT, "ref_open.wav"), src[0:int(10.2 * 24000)], 24000)
sf.write(os.path.join(OUT, "ref_long.wav"), src[0:int(59 * 24000)], 24000)
SRC = f0_stats(src, 24000)
SRC["rate"] = rate(src, 24000)
SRC["wps"] = 2.55  # measured below with whisper on the source clip (words / clip duration)

from chatterbox.tts import ChatterboxTTS
from faster_whisper import WhisperModel

tts = ChatterboxTTS.from_pretrained(device="cpu")
ve = tts.ve
asr = WhisperModel("small.en", device="cpu", compute_type="int8")


def embed(w, sr):
    w16 = librosa.resample(w.astype(np.float32), orig_sr=sr, target_sr=16000)
    e = np.asarray(ve.embeds_from_wavs([w16], sample_rate=16000)).reshape(-1)
    return e / np.linalg.norm(e)


REF_EMB = embed(src, 24000)
results = {}


def score(name, w, sr):
    w16 = librosa.resample(w.astype(np.float32), orig_sr=sr, target_sr=16000)
    hyp = " ".join(s.text for s in asr.transcribe(w16, beam_size=5)[0])
    st = f0_stats(w, sr)
    nw = len(hyp.split())
    r = dict(wps=round(nw / (len(w) / sr), 2), sim=round(float(embed(w, sr) @ REF_EMB), 3), **st, rate=rate(w, sr), wer=round(wer(TEXT, hyp), 3),
             dur=round(len(w) / sr, 2))
    r["prosody_gap"] = round(abs(r["f0_st"] - SRC["f0_st"]) + 0.3 * abs(r["f0_range"] - SRC["f0_range"])
                             + abs(12 * np.log2(max(r["f0_med"], 1) / SRC["f0_med"])) * 0.5
                             + abs(r["wps"] - SRC["wps"]) * 2.0, 2)
    results[name] = r
    sf.write(os.path.join(OUT, f"{name}.wav"), w, sr)
    print(name, r, flush=True)
    json.dump(dict(source=SRC, variants=results), open(os.path.join(OUT, "results.json"), "w"), indent=1)


def gen(ref, seed=7, **kw):
    torch.manual_seed(seed)
    return tts.generate(TEXT, audio_prompt_path=ref, **kw).squeeze(0).numpy()


variants = sys.argv[1:] or ["A", "B", "C", "D", "E", "F"]
if "G" in variants or "H" in variants:
    score("G_slow_open", gen(os.path.join(OUT, "ref_open.wav"), exaggeration=0.6, cfg_weight=0.2, temperature=0.8), tts.sr)
if "K" in variants:
    score("K_slow_best", gen(os.path.join(OUT, "ref_best.wav"), exaggeration=0.6, cfg_weight=0.15, temperature=0.8), tts.sr)
t0 = time.time()
if "A" in variants:   # current production settings
    score("A_current", gen(os.path.join(HERE, "narrator_ref.wav"), exaggeration=0.55, cfg_weight=0.45, temperature=0.75), tts.sr)
if "B" in variants:   # expressive window, slower & more emotional
    score("B_expressive", gen(os.path.join(OUT, "ref_best.wav"), exaggeration=0.7, cfg_weight=0.3, temperature=0.8), tts.sr)
if "C" in variants:   # more exaggeration
    score("C_more_emotion", gen(os.path.join(OUT, "ref_best.wav"), exaggeration=0.9, cfg_weight=0.25, temperature=0.85), tts.sr)
vc = None
if any(v in variants for v in "DEFH"):
    from chatterbox.vc import ChatterboxVC
    vc = ChatterboxVC.from_pretrained(device="cpu")
    vc.set_target_voice(os.path.join(OUT, "ref_open.wav"))
if "H" in variants:
    w, _ = librosa.load(os.path.join(OUT, "G_slow_open.wav"), sr=tts.sr)
    tmp = os.path.join(OUT, "_tmp.wav")
    sf.write(tmp, w, tts.sr)
    score("H_slow_open_vc", vc.generate(tmp).squeeze(0).numpy(), vc.sr)
if "D" in variants:   # B + voice conversion toward the source timbre
    w, _ = librosa.load(os.path.join(OUT, "B_expressive.wav"), sr=tts.sr)
    tmp = os.path.join(OUT, "_tmp.wav")
    sf.write(tmp, w, tts.sr)
    score("D_expressive_vc", vc.generate(tmp).squeeze(0).numpy(), vc.sr)
if "E" in variants or "F" in variants:
    from chatterbox.tts_turbo import ChatterboxTurboTTS
    turbo = ChatterboxTurboTTS.from_pretrained(device="cpu")
    torch.manual_seed(7)
    w = turbo.generate(TEXT, audio_prompt_path=os.path.join(OUT, "ref_open.wav"), temperature=0.8, norm_loudness=False).squeeze(0).numpy()
    score("E_turbo", w, turbo.sr)
    if "F" in variants:
        tmp = os.path.join(OUT, "_tmp.wav")
        sf.write(tmp, w, turbo.sr)
        score("F_turbo_vc", vc.generate(tmp).squeeze(0).numpy(), vc.sr)
print("source", SRC, "time", round(time.time() - t0))

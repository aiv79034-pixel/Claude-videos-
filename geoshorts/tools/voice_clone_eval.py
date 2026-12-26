"""Calibrate the Chatterbox clone of the narrator against held-out lines of the real recording.

For each (exaggeration, cfg_weight) setting, synthesize lines that are NOT in the reference clip and compare with
the narrator's own recording of the same lines:
  sim   speaker-embedding cosine similarity (resemblyzer), clone vs original line
  f0sd  pitch variation in semitones (expressiveness), compared to the original's
  rate  words per second, compared to the original's
Baselines: sim between two different ORIGINAL lines (ceiling = same speaker) and Kokoro default voice (floor).
usage: /home/user/cbenv/bin/python tools/voice_clone_eval.py <ref.wav> <holdout.json> <orig_dir> <out_dir>
"""
import sys, os, json, itertools
import numpy as np, librosa, soundfile as sf, torch
from resemblyzer import VoiceEncoder, preprocess_wav
from chatterbox.tts import ChatterboxTTS

ref, hold, odir, out = sys.argv[1:5]
os.makedirs(out, exist_ok=True)
lines = json.load(open(hold))
enc = VoiceEncoder('cpu')
emb = lambda p: enc.embed_utterance(preprocess_wav(p))
cos = lambda a, b: float(np.dot(a, b) / np.linalg.norm(a) / np.linalg.norm(b))


def f0sd(p):
    y, sr = librosa.load(p, sr=16000)
    f, _, _ = librosa.pyin(y, fmin=60, fmax=400, sr=sr, frame_length=1024); f = f[~np.isnan(f)]
    return float(np.std(12 * np.log2(f / np.median(f))))


def rate(p, text):
    y, sr = librosa.load(p, sr=16000)
    i = librosa.effects.trim(y, top_db=35)[1]
    return len(text.split()) / ((i[1] - i[0]) / sr)


orig = {l['line']: os.path.join(odir, f"orig_{l['line']}.wav") for l in lines}
oe = {k: emb(v) for k, v in orig.items()}
keys = list(oe)
ceiling = np.mean([cos(oe[a], oe[b]) for a, b in itertools.combinations(keys, 2)])
o_f0 = np.mean([f0sd(v) for v in orig.values()]); o_rate = np.mean([rate(orig[l['line']], l['text']) for l in lines])
print(f'ORIGINAL: same-speaker sim ceiling {ceiling:.3f}, f0sd {o_f0:.2f} st, rate {o_rate:.2f} w/s', flush=True)
kok = '/home/user/Claude-videos-/geoshorts/projects/demo30/audio/voice_raw.wav'
if os.path.exists(kok):
    ke = emb(kok); print(f'Kokoro narrator (floor) sim {np.mean([cos(ke, e) for e in oe.values()]):.3f}', flush=True)

model = ChatterboxTTS.from_pretrained(device='cpu')
res = []
for ex, cw in [(0.5, 0.5), (0.7, 0.5), (0.9, 0.5), (0.5, 0.3), (0.7, 0.3), (0.9, 0.3)]:
    sims, f0s, rates = [], [], []
    for l in lines:
        torch.manual_seed(1000 + l['line'])
        wav = model.generate(l['text'], audio_prompt_path=ref, exaggeration=ex, cfg_weight=cw, temperature=0.8)
        p = os.path.join(out, f"clone_e{ex}_c{cw}_{l['line']}.wav")
        sf.write(p, wav.squeeze(0).numpy(), model.sr)
        sims.append(cos(emb(p), oe[l['line']])); f0s.append(f0sd(p)); rates.append(rate(p, l['text']))
    r = dict(exaggeration=ex, cfg_weight=cw, sim=round(float(np.mean(sims)), 3), f0sd=round(float(np.mean(f0s)), 2), rate=round(float(np.mean(rates)), 2))
    # score: speaker similarity first, then match expressiveness and pace of the original
    r['score'] = round(r['sim'] - 0.02 * abs(r['f0sd'] - o_f0) - 0.05 * abs(r['rate'] - o_rate), 3)
    res.append(r); print(r, flush=True)
best = max(res, key=lambda r: r['score'])
json.dump({'ceiling': ceiling, 'orig_f0sd': o_f0, 'orig_rate': o_rate, 'results': res, 'best': best}, open(os.path.join(out, 'eval.json'), 'w'), indent=1)
print('BEST', best)

#!/usr/bin/env python3
"""My cloned narrator voice (Chatterbox, MIT) -> WAV.

usage:
  python voicekit/say.py --text "Imagine that every country on Earth..." -o out.wav
  python voicekit/say.py --file script.txt -o out.wav        # one sentence/line per line
options: --tempo 1.19 (pace of my real narration)  --exaggeration 0.7  --pause 0.35 (s between lines)
Each line is generated separately, silences inside a line are capped, then the whole take is sped up
pitch-preserving (ffmpeg atempo) and saved as 24 kHz mono WAV.
"""
import argparse, json, os, re, subprocess, sys, tempfile
import numpy as np, soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, 'narrator.json')))

ap = argparse.ArgumentParser()
ap.add_argument('--text'); ap.add_argument('--file'); ap.add_argument('-o', '--out', default='narration.wav')
ap.add_argument('--tempo', type=float, default=CFG.get('tempo', 1.19))
ap.add_argument('--exaggeration', type=float, default=CFG.get('exaggeration', 0.7))
ap.add_argument('--cfg', type=float, default=CFG.get('cfg_weight', 0.5))
ap.add_argument('--temperature', type=float, default=CFG.get('temperature', 0.8))
ap.add_argument('--pause', type=float, default=0.35)
ap.add_argument('--seed', type=int, default=7)
a = ap.parse_args()
if not a.text and not a.file: sys.exit('give --text or --file')
raw = a.text if a.text else open(a.file, encoding='utf-8').read()
lines = [l.strip() for l in (raw.splitlines() if a.file else re.split(r'(?<=[.!?])\s+', raw)) if l.strip()]

import torch
from chatterbox.tts import ChatterboxTTS
torch.manual_seed(a.seed)
model = ChatterboxTTS.from_pretrained(device='cuda' if torch.cuda.is_available() else 'cpu')
model.prepare_conditionals(os.path.join(HERE, CFG['ref']), exaggeration=a.exaggeration)
SR = model.sr

def cap_pauses(x, max_gap):
    hop = int(SR * 0.01); n = len(x) // hop
    if n < 3: return x
    rms = np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    quiet = rms < max(1e-4, rms.max() * 0.02); keep = np.ones(len(x), bool); i = 0
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]: j += 1
            if (j - i) * 0.01 > max_gap and i > 0 and j < n:
                keep[(i + int(max_gap / 2 / 0.01)) * hop:(j - int(max_gap / 2 / 0.01)) * hop] = False
            i = j
        else: i += 1
    return x[keep]

def trim(x):
    idx = np.where(np.abs(x) > 0.01)[0]
    return x[max(0, idx[0] - int(SR * 0.03)):idx[-1] + int(SR * 0.08)] if len(idx) else x

parts = []
for k, line in enumerate(lines, 1):
    print(f'[{k}/{len(lines)}] {line}', flush=True)
    wav = model.generate(line, exaggeration=a.exaggeration, cfg_weight=a.cfg, temperature=a.temperature)
    x = trim(cap_pauses(wav.squeeze(0).cpu().numpy().astype(np.float32), CFG.get('max_inner_pause', 0.12)))
    parts += [x, np.zeros(int(SR * a.pause), np.float32)]
audio = np.concatenate(parts)
with tempfile.TemporaryDirectory() as td:
    sf.write(td + '/i.wav', audio, SR)
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', td + '/i.wav', '-af', f'atempo={a.tempo}', '-ar', '24000', '-ac', '1', a.out])
print('saved', a.out, f'{len(audio) / SR / a.tempo:.1f} s')

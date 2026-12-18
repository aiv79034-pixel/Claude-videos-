"""Narration takes in the user's own cloned voice (voicekit: narrator_ref.wav + narrator.json, Chatterbox).
Same processing as voicekit/say.py (inner pauses capped, trimmed, pitch-preserving tempo), one file per line.
usage: python gen_takes.py <voicekit dir> <out dir> <seed>"""
import sys, os, json, subprocess, tempfile, numpy as np, soundfile as sf, torch
from chatterbox.tts import ChatterboxTTS
KIT, OUT, SEED = sys.argv[1], sys.argv[2], int(sys.argv[3])
CFG = json.load(open(os.path.join(KIT, 'narrator.json')))
for k in ('exaggeration', 'tempo', 'cfg_weight'):
    if os.environ.get(k.upper()): CFG[k] = float(os.environ[k.upper()])
HERE = os.path.dirname(os.path.abspath(__file__))
lines = [l.strip() for l in open(os.environ.get('SCRIPT', f'{HERE}/script.txt')) if l.strip()]
os.makedirs(OUT, exist_ok=True)
torch.manual_seed(SEED)
model = ChatterboxTTS.from_pretrained(device='cpu')
model.prepare_conditionals(os.path.join(KIT, CFG['ref']), exaggeration=CFG['exaggeration'])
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

for k, line in enumerate(lines):
    f = f'{OUT}/{k:03d}.wav'
    if os.path.exists(f): continue
    torch.manual_seed(SEED + k)
    wav = model.generate(line, exaggeration=CFG['exaggeration'], cfg_weight=CFG['cfg_weight'], temperature=CFG['temperature'])
    x = trim(cap_pauses(wav.squeeze(0).cpu().numpy().astype(np.float32), CFG.get('max_inner_pause', 0.12)))
    with tempfile.TemporaryDirectory() as td:
        sf.write(td + '/i.wav', x, SR)
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', td + '/i.wav', '-af', f"atempo={CFG['tempo']}", '-ar', '24000', '-ac', '1', f])
    print(k, line, flush=True)

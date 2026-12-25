import os, sys, torch, numpy as np, soundfile as sf
from chatterbox.tts import ChatterboxTTS
torch.set_num_threads(4)
OUT = sys.argv[1]; SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 21
os.makedirs(OUT, exist_ok=True)
lines = [l.strip() for l in open('script.txt') if l.strip()]
m = ChatterboxTTS.from_pretrained(device='cpu')
m.prepare_conditionals('samples/kref_bm_lewis.wav', exaggeration=0.35)
for k, line in enumerate(lines):
    f = f'{OUT}/{k:03d}.wav'
    if os.path.exists(f): continue
    torch.manual_seed(SEED + k)
    w = m.generate(line, exaggeration=0.35, cfg_weight=float(os.environ.get("CFG", "0.35")), temperature=0.7).squeeze(0).numpy()
    idx = np.where(np.abs(w) > 0.01)[0]
    sf.write(f, w[max(0, idx[0] - 600):idx[-1] + 2400], m.sr); print(k, line, flush=True)

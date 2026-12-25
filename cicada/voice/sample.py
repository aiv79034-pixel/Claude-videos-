"""One narrator sample with Chatterbox. usage: python sample.py <out.wav> <ref.wav|none> <exaggeration> <cfg> <temp> <seed>"""
import sys, torch, numpy as np, soundfile as sf
from chatterbox.tts import ChatterboxTTS
out, ref, ex, cfg, temp, seed = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6])
TEXT = ["On January fourth, twenty twelve, an image appeared on 4chan.", "Hidden inside it was a message.",
        "And whoever posted it wasn't looking for ordinary people."]
m = ChatterboxTTS.from_pretrained(device='cpu')
if ref != 'none':
    m.prepare_conditionals(ref, exaggeration=ex)
parts = []
for i, t in enumerate(TEXT):
    torch.manual_seed(seed + i)
    w = m.generate(t, exaggeration=ex, cfg_weight=cfg, temperature=temp).squeeze(0).numpy()
    idx = np.where(np.abs(w) > 0.01)[0]
    w = w[max(0, idx[0] - 600):idx[-1] + 2000]
    parts += [w, np.zeros(int(m.sr * 0.45), np.float32)]
sf.write(out, np.concatenate(parts), m.sr)
print('ok', out)

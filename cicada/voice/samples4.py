import sys, torch, numpy as np, soundfile as sf
from chatterbox.tts import ChatterboxTTS
torch.set_num_threads(4)
TEXT = ["On January fourth, twenty twelve, an image appeared on 4chan.", "Hidden inside it was a message.",
        "And whoever posted it wasn't looking for ordinary people."]
m = ChatterboxTTS.from_pretrained(device='cpu')
for v in sys.argv[1:]:
    m.prepare_conditionals(f'samples/kref_{v}.wav', exaggeration=0.35)
    parts = []
    for i, t in enumerate(TEXT):
        torch.manual_seed(21 + i)
        w = m.generate(t, exaggeration=0.35, cfg_weight=0.35, temperature=0.7).squeeze(0).numpy()
        idx = np.where(np.abs(w) > 0.01)[0]
        parts += [w[max(0, idx[0] - 600):idx[-1] + 2400], np.zeros(int(m.sr * 0.5), np.float32)]
    sf.write(f'samples/cb_{v}.wav', np.concatenate(parts), m.sr); print('ok', v, flush=True)

import sys, torch, numpy as np, soundfile as sf
from chatterbox.tts import ChatterboxTTS
torch.set_num_threads(4)
TEXT = ["This week, hackers targeted government systems, exposed security weaknesses, and reportedly reached dozens of public-sector servers.",
        "But here's the question.", "Are we witnessing a wave of cybercrime, or something much bigger?"]
m = ChatterboxTTS.from_pretrained(device='cpu')
def run(name, ref, ex, cfg, temp):
    if ref: m.prepare_conditionals(ref, exaggeration=ex)
    parts = []
    for i, t in enumerate(TEXT):
        torch.manual_seed(5 + i)
        w = m.generate(t, exaggeration=ex, cfg_weight=cfg, temperature=temp).squeeze(0).numpy()
        idx = np.where(np.abs(w) > 0.01)[0]
        parts += [w[max(0, idx[0] - 600):idx[-1] + 2400], np.zeros(int(m.sr * 0.45), np.float32)]
    sf.write(f'samples/{name}.wav', np.concatenate(parts), m.sr); print('ok', name, flush=True)
run('cb_builtin', None, 0.55, 0.5, 0.8)
run('cb_lewis_expressive', '../../cicada/voice/samples/kref_bm_lewis.wav', 0.65, 0.5, 0.85)

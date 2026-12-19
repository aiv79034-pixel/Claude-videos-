import numpy as np, soundfile as sf
from kokoro import KPipeline
TEXT = ("This week, hackers targeted government systems, exposed security weaknesses, and reportedly reached dozens of public-sector servers. "
        "But here's the question. Are we witnessing a wave of cybercrime, or something much bigger?")
for v, sp in (('am_onyx', 0.95), ('bm_george', 0.95), ('am_michael', 0.95)):
    p = KPipeline(lang_code='a' if v[0] == 'a' else 'b')
    a = np.concatenate([x.numpy() if hasattr(x, 'numpy') else x for _, _, x in p(TEXT, voice=v, speed=sp)])
    sf.write(f'samples/kk_{v}.wav', a, 24000); print('ok', v, flush=True)

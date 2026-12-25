import sys, numpy as np, soundfile as sf
from kokoro import KPipeline
TEXT = ("Some stories begin with a single message. Nobody knows who sent it, or why. "
        "But the people who followed it found something far stranger than they expected.")
for v in sys.argv[1:]:
    pipe = KPipeline(lang_code='a' if v.startswith('a') else 'b')
    audio = np.concatenate([a.numpy() if hasattr(a, 'numpy') else a for _, _, a in pipe(TEXT, voice=v, speed=0.92)])
    sf.write(f'samples/kref_{v}.wav', audio, 24000); print('ok', v, len(audio) / 24000)

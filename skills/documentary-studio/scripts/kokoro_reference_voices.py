"""Make synthetic male reference voices with Kokoro (Apache-2.0 built-in voices).
These are used as Chatterbox voice prompts, so no real person's voice is cloned.
Run from a Python 3.11 venv with: chatterbox-tts kokoro soundfile "setuptools<81"
Writes voices/ref/<voice>.wav"""
from kokoro import KPipeline
import soundfile as sf, numpy as np, os
os.makedirs('voices/ref', exist_ok=True)
txt = ("Late at night, the city goes quiet. The streetlights hum, the rain slows down, "
       "and somewhere far away, a door opens onto a place nobody has ever seen before.")
for lang, voices in [('a', ['am_michael', 'am_adam', 'am_onyx', 'am_fenrir', 'am_echo']),
                     ('b', ['bm_george', 'bm_lewis', 'bm_daniel', 'bm_fable'])]:
    p = KPipeline(lang_code=lang)
    for v in voices:
        aud = np.concatenate([a.numpy() for _, _, a in p(txt, voice=v, speed=0.95)])
        sf.write(f'voices/ref/{v}.wav', aud, 24000)

# Chatterbox TTS narrator generator. Usage: python chatterbox_generate.py <refvoice>:<exaggeration>:<cfg_weight> ...
# refvoice = a file in voices/ref/ (from kokoro_reference_voices.py) or "default". Output keeps Chatterbox's built-in Perth watermark.
import sys,time,torch,torchaudio as ta
from chatterbox.tts import ChatterboxTTS
torch.set_num_threads(4)
m=ChatterboxTTS.from_pretrained(device="cpu")
TXT=("What if your dreams aren't just dreams... but glimpses into another version of your life? "
     "Which version of your life would you choose to wake up in?")
for spec in sys.argv[1:]:
    name,ex,cfg=spec.split(":"); ex=float(ex); cfg=float(cfg)
    ref=None if name=="default" else f"voices/ref/{name}.wav"
    torch.manual_seed(7); t=time.time()
    w=m.generate(TXT,audio_prompt_path=ref,exaggeration=ex,cfg_weight=cfg,temperature=0.75)
    out=f"voices/samples/{name}_ex{ex}_cfg{cfg}.wav"; ta.save(out,w,m.sr)
    print(out, round(w.shape[-1]/m.sr,2),"s, took",round(time.time()-t),"s",flush=True)

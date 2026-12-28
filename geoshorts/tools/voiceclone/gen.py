import torch,numpy as np,soundfile as sf,time,warnings,sys; warnings.filterwarnings('ignore'); torch.set_num_threads(2)
from chatterbox.tts import ChatterboxTTS
T={'1':"Then Paris goes on a run. They beat Man City, then they beat Barcelona, and nobody has beaten them yet.",'2':"Reno, Nevada is farther west than Los Angeles. I know that sounds wrong, but look at the map. The whole coast of California leans to the east."}
m=ChatterboxTTS.from_pretrained('cpu')
for job in sys.argv[1:]:
    ref,ex,cfg,sd,k=job.split(','); t=time.time(); torch.manual_seed(int(sd)); w=m.generate(T[k],audio_prompt_path=f'ref_{ref}.wav',exaggeration=float(ex),cfg_weight=float(cfg),temperature=.8).squeeze().numpy(); f=f'x_{ref}_{ex}_{cfg}_{sd}_{k}.wav'; sf.write(f,w,m.sr); print(f,round(len(w)/m.sr,1),'s made in',round(time.time()-t),flush=True)

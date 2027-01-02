import torch,numpy as np,soundfile as sf,librosa,time,sys,warnings;warnings.filterwarnings('ignore');torch.set_num_threads(4)
T="If you stick a hose into a car and squeeze the handle, you've got a gas pump. But it has no idea when the tank is full, so it floods your shoes."
y,_=librosa.load('../lm/vo.mp3',sr=16000);kind=sys.argv[1]
if kind=='full':
    from chatterbox.tts import ChatterboxTTS
    m=ChatterboxTTS.from_pretrained('cpu')
    for ref,ex,cfg,tp,sd,own in (('a',.7,.3,.8,1,1),('c',.7,.3,.8,1,1),('a',.6,.4,.8,2,1),('a',.8,.3,.8,3,1),('c',.6,.4,.85,2,1),('b',.7,.3,.8,1,1)):
        t=time.time();torch.manual_seed(sd);w=m.generate(T,audio_prompt_path=f'ref_{ref}.wav',exaggeration=ex,cfg_weight=cfg,temperature=tp).squeeze().numpy();f=f'n_{ref}_{int(ex*100)}_{int(cfg*100)}_{sd}.wav';sf.write(f,w,m.sr);print(f,round(len(w)/m.sr,1),round(time.time()-t),flush=True)
else:
    from chatterbox.tts_turbo import ChatterboxTurboTTS
    m=ChatterboxTurboTTS.from_pretrained('cpu')
    for ref,sd in (('a',1),('c',1),('a',2),('c',2),('b',1),('a',3)):
        t=time.time();torch.manual_seed(sd);w=m.generate(T,audio_prompt_path=f'ref_{ref}.wav',temperature=.8).squeeze().numpy();f=f't_{ref}_{sd}.wav';sf.write(f,w,m.sr);print(f,round(len(w)/m.sr,1),round(time.time()-t),flush=True)

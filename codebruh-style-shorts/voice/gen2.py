import torch,json,sys,re,glob,os,numpy as np,soundfile as sf,librosa,time,warnings;warnings.filterwarnings('ignore')
torch.set_num_threads(4);from chatterbox.tts import ChatterboxTTS
m=ChatterboxTTS.from_pretrained('cpu');y,_=librosa.load('../lm/vo.mp3',sr=16000)
# the voice itself is taken from the whole recording, the way of speaking from one clean stretch
segs=[y[i*144000:(i+1)*144000] for i in range(12)];E=np.stack([m.ve.embeds_from_wavs([s],sample_rate=16000)[0] for s in segs]);me=E.mean(0);me/=np.linalg.norm(me)
def cond(ref,ex):
    m.prepare_conditionals(ref,exaggeration=ex);m.conds.t3.speaker_emb=torch.tensor(me)[None].to(m.conds.t3.speaker_emb.dtype)
    X=[m.s3gen.speaker_encoder.inference(torch.tensor(s)[None].float()) for s in segs];g=m.conds.gen['embedding'];m.conds.gen['embedding']=torch.stack([x.reshape(-1) for x in X]).mean(0).reshape(g.shape).to(g.dtype)
T={'same':"So you need somebody who can walk right over a mine without setting it off. He has to be light, he needs a great nose, and he has to work for food.",
   'new':"If you stick a hose into a car and squeeze the handle, you've got a gas pump. But it has no idea when the tank is full, so it floods your shoes."}
def like(w,sr):
    e=m.ve.embeds_from_wavs([librosa.resample(w,orig_sr=sr,target_sr=16000)],sample_rate=16000)[0];return float(e@me/np.linalg.norm(e))
which,seeds=sys.argv[1],[int(x) for x in sys.argv[2].split(',')]
for sd,ex,cfg,tp in [(s,)+c for s in seeds for c in ((.5,.5,.6),(.6,.35,.7))]:
    cond('ref_c.wav',ex);torch.manual_seed(sd);t=time.time();w=m.generate(T[which],exaggeration=ex,cfg_weight=cfg,temperature=tp).squeeze().numpy();f=f'h_{which}_{sd}_{int(cfg*100)}.wav';sf.write(f,w,m.sr);print(f,'likeness',round(like(w,m.sr),3),'len',round(len(w)/m.sr,1),'in',round(time.time()-t),flush=True)

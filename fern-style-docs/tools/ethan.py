import sys,os,torch,soundfile as sf
S,part,n=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); torch.set_num_threads(2)
from chatterbox.tts import ChatterboxTTS
L=[l.split('\t')[0] for l in open(S+'/ethan/script.tsv') if l.strip()]
m=ChatterboxTTS.from_pretrained('cpu')
for d,ex in (('k05',.5),('k07',.7)):
    m.prepare_conditionals(S+'/kit/ref_ethan.wav',exaggeration=ex)
    for i,t in enumerate(L):
        f=f'{S}/ethan/{d}/{i:03d}.wav'
        if i%n!=part or os.path.exists(f): continue
        torch.manual_seed(1000+i); w=m.generate(t,exaggeration=ex,cfg_weight=.3,temperature=.75)
        sf.write(f,w.squeeze().cpu().numpy(),m.sr); print(d,i,round(w.shape[-1]/m.sr,1),flush=True)
    print('PASS',d,part,flush=True)

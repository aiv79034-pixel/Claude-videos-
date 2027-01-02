import sys,os,re,difflib,torch,soundfile as sf,librosa
S,part,n=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); torch.set_num_threads(2)
from chatterbox.tts import ChatterboxTTS
from faster_whisper import WhisperModel
wm=WhisperModel('base.en',device='cpu',compute_type='int8',cpu_threads=2)
N=lambda s:re.sub(r'[^a-z0-9 ]','',s.lower().replace('a.i.','ai').replace('open ai','openai').replace('-',' ').replace('15,000','fifteen thousand').replace('17 ','seventeen ').replace('12 ','twelve ').replace("let's",'lets')).split()
L=[l.split('\t')[0] for l in open(S+'/wed/script.tsv') if l.strip()]
m=ChatterboxTTS.from_pretrained('cpu'); m.prepare_conditionals(S+'/kit/ref_ethan.wav',exaggeration=.5)
for i,t in enumerate(L):
    f=f'{S}/wed/vo/{i:03d}.wav'
    if i%n!=part or os.path.exists(f): continue
    best=None
    for sd in (1000,2000,3000,4000):
        torch.manual_seed(sd+i); w=m.generate(t,exaggeration=.5,cfg_weight=.3,temperature=.75).squeeze().cpu().numpy()
        h=' '.join(s.text for s in wm.transcribe(librosa.resample(w,orig_sr=m.sr,target_sr=16000),language='en',beam_size=3)[0])
        r=difflib.SequenceMatcher(None,N(t),N(h)).ratio()
        if best is None or r>best[0]: best=(r,w,h,sd)
        if r>.96: break
    sf.write(f,best[1],m.sr); print(i,round(best[0],2),best[3],round(len(best[1])/m.sr,1),best[2],flush=True)
print('DONE',part,flush=True)

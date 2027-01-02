import json,numpy as np,soundfile as sf,librosa
S='/tmp/claude-0/s/550511977959/scratchpad/wed/';L=[l.rstrip('\n').split('\t') for l in open(S+'script.tsv') if l.strip()];sr=24000;t=.3;b=[np.zeros(int(.3*sr),'float32')];tl=[]
for i,(x,g) in enumerate(L):
    a,_=sf.read(f'{S}vo/{i:03d}.wav',dtype='float32');a,_=librosa.effects.trim(a,top_db=38,frame_length=1024,hop_length=256);a=a.copy();a[:288]*=np.linspace(0,1,288);a[-288:]*=np.linspace(1,0,288)
    r=np.sqrt((a[np.abs(a)>.01]**2).mean());a*=min(1.5,max(.7,.09/r))
    g=float(g)*.82 if i<31 else float(g);tl.append(dict(i=i,s=round(t,3),e=round(t+len(a)/sr,3),x=x));b+=[a,np.zeros(int(g*sr),'float32')];t+=len(a)/sr+int(g*sr)/sr
b.append(np.zeros(sr*4,'float32'));sf.write(S+'film/vo_raw.wav',np.concatenate(b),sr)
from faster_whisper import WhisperModel
m=WhisperModel('base.en',device='cpu',compute_type='int8',cpu_threads=3);W=[]
for d in tl:  # words timed line by line, so the cuts sit on the right word
    x=librosa.resample(np.concatenate(b)[int((d['s']-.05)*sr):int((d['e']+.05)*sr)],orig_sr=sr,target_sr=16000)
    W+=[[round(d['s']-.05+k.start,2),k.word.strip()] for s in m.transcribe(x,language='en',word_timestamps=True)[0] for k in s.words]
json.dump([tl,W],open(S+'film/time.json','w'))
for d in tl: print(d['s'],d['e'],d['x'])

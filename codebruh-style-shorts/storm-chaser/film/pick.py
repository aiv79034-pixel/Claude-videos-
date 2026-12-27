# judge every take, keep the best of each piece, join them with natural gaps, align the words
import sys,glob,os,re,json,difflib,numpy as np,librosa,soundfile as sf,torch;sys.path.insert(0,'../clone');torch.set_num_threads(2)
from finish import eq,tone
from faster_whisper import WhisperModel
SR=24000;P=json.load(open('parts.json'));m=WhisperModel('base.en',compute_type='int8',cpu_threads=2);n=lambda s:re.sub(r"[^a-z' ]",' ',s.lower().replace('-',' ')).split()
C='judge.json';J=json.load(open(C)) if os.path.exists(C) else {}
y16,_=librosa.load('../lm/vo.mp3',sr=16000)
def pit(w):
    f,v,p=librosa.pyin(w,fmin=65,fmax=350,sr=16000,frame_length=1024,hop_length=160);x=12*np.log2(f[~np.isnan(f)]/100);return float(np.median(f[~np.isnan(f)])),float(x.std()),float(np.percentile(x,95)-np.percentile(x,5))
for f in sorted(glob.glob('tk/*.wav')):
    k=os.path.basename(f)[:-4]
    if k in J: continue
    i=int(k[:2]);w,_=librosa.load(f,sr=16000);s,_=m.transcribe(f,beam_size=2,word_timestamps=True);W=[(x.start,x.end,x.word.strip()) for q in s for x in (q.words or [])];r=difflib.SequenceMatcher(None,n(P[i][1]),n(' '.join(q[2] for q in W))).ratio()
    J[k]=dict(text=round(r,3),pit=pit(w),dur=len(w)/16000,end=W[-1][1] if W else 0,heard=' '.join(q[2] for q in W))
    json.dump(J,open(C,'w'))
def cost(k):
    q=J[k];i=int(k[:2]);nw=len(P[i][1].split());rate=nw/max(.1,q['end']);return (1-q['text'])*40+abs(q['pit'][0]-128)/14+abs(q['pit'][1]-4.9)*.8+max(0,3.2-rate)*2+max(0,rate-4.6)*2+max(0,q['dur']-q['end']-.6)*.5
sel=[];
for i in range(len(P)):
    c=[k for k in J if int(k[:2])==i]
    if not c: print('no take yet for',i);continue
    c.sort(key=cost);k=c[0];sel.append(k);q=J[k];print(k,'cost %.1f'%cost(k),'text',q['text'],'pitch %.0f move %.1f'%tuple(q['pit'][:2]),'%.1fs'%q['dur'],'' if q['text']>.97 else '!! '+q['heard'])
print('worst',[ (k,round(cost(k),1)) for k in sorted(sel,key=cost)[-4:]])
if len(sys.argv)>1:
    y,_=librosa.load('../lm/vo.mp3',sr=SR);al=np.concatenate([librosa.load(f'tk/{k}.wav',sr=SR)[0] for k in sel]);h=eq(y,al,limit=4);rms=lambda w:np.sqrt((w[np.abs(w)>.02]**2).mean());L=rms(y);out=[np.zeros(int(.05*SR),'f4')];last=None
    for k in sel:
        i=int(k[:2]);w,_=librosa.load(f'tk/{k}.wav',sr=SR);e=librosa.feature.rms(y=w,frame_length=512,hop_length=128)[0];t=np.where(e>e.max()*.022)[0];a=max(0,t[0]*128-int(.03*SR));b=min(len(w),t[-1]*128+int(.07*SR));w=tone(w[a:b],h).astype('f4');w=w/rms(w)*L;f=int(.012*SR);w[:f]*=np.linspace(0,1,f);w[-f*2:]*=np.linspace(1,0,f*2)
        if last is not None:
            gap=.30 if P[i][0]!=last else .15
            if P[i][1].startswith('and it holds'): gap=.55
            out.append(np.zeros(int(gap*SR),'f4'))
        last=P[i][0];out.append(w)
    v=np.concatenate(out+[np.zeros(int(.4*SR),'f4')]);v=np.clip(v,-.97,.97);sf.write('vo.wav',v,SR);print('voice',round(len(v)/SR,2),'s')
    s,_=m.transcribe('vo.wav',beam_size=3,word_timestamps=True);H=[(x.start,x.end,n(x.word)[0] if n(x.word) else '') for q in s for x in (q.words or [])];H=[q for q in H if q[2]];S=' '.join(p for _,p in P).split();key=[(n(x)[0] if n(x) else '') for x in S];sm=difflib.SequenceMatcher(None,key,[q[2] for q in H],autojunk=False);T=[None]*len(S)
    for a,b,c in sm.get_matching_blocks():
        for q in range(c): T[a+q]=H[b+q][:2]
    i=0
    while i<len(T):
        if T[i] is None:
            j=i
            while j<len(T) and T[j] is None: j+=1
            a=T[i-1][1] if i else 0;b=T[j][0] if j<len(T) else len(v)/SR;c=j-i
            for q in range(i,j): T[q]=(a+(b-a)*(q-i)/c,a+(b-a)*(q-i+1)/c)
            i=j
        else: i+=1
    json.dump([[round(float(t[0]),3),round(float(t[1]),3),k,s] for t,k,s in zip(T,key,S)],open('w.json','w'));print('words',len(S),'matched',sum(c for _,_,c in sm.get_matching_blocks()))

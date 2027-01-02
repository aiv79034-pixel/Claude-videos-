# slow.py FILM 0=2,1=3,... 0=.9,1=.75,...  (run in codebruh-kit: which take, and the pause after each paragraph)
# joins the takes of a slow story: a breath after every sentence, a longer one after every paragraph
import glob,re,sys,numpy as np,soundfile as sf,librosa
sys.path.insert(0,'voice')
from clean import bounds,hush
from faster_whisper import WhisperModel
F='films/'+sys.argv[1];pick=dict(a.split('=') for a in sys.argv[2].split(','));P=open(F+'/script.txt').read().strip().split('\n\n');SR=24000;m=WhisperModel('base.en',compute_type='int8');n=lambda s:re.sub(r"[^a-z]",'',s.lower());out=[];PG={int(k):float(v) for k,v in (a.split('=') for a in sys.argv[3].split(','))}
for i,p in enumerate(P):
    f=f'{F}/takes/{i:02d}_{pick[str(i)]}.wav';w,_=librosa.load(f,sr=SR);r=librosa.feature.rms(y=w,frame_length=480,hop_length=120,center=True)[0];a,b,_=bounds(w,SR);s,_=m.transcribe(f,word_timestamps=True);W=[]
    for g in s:
        for x in g.words:
            if W and False:W[-1].end=x.end
            else:W.append(x)
    ws=p.replace('-',' ').split();cuts=[]
    if len(W)==len(ws):
        for q in range(len(ws)-1):
            if ws[q][-1] in '.?!':
                e,h=int((W[q].end-.12)*SR/120),int((W[q+1].start+.12)*SR/120);c=(e+int(np.argmin(r[e:h+1])))*120;cuts.append(c)
    else:print('count differs',i,len(W),len(ws))
    w=w*.1/np.sqrt((w[a:b]**2).mean());x=[];z=a
    for c in cuts:
        s0=w[z:c].copy();s0[:240]*=np.linspace(0,1,240);s0[-360:]*=np.linspace(1,0,360);x+=[s0,np.zeros(int(.34*SR))];z=c
    s0=w[z:b].copy();s0[:240]*=np.linspace(0,1,240);s0[-600:]*=np.linspace(1,0,600);out+=x+[s0,np.zeros(int(PG.get(i,.75)*SR))];print(i,f[-8:],len(cuts),'breaths')
y,_=hush(np.concatenate(out),SR);sf.write(F+'/vo.wav',y/max(1,abs(y).max()/.97),SR);print(round(len(y)/SR,1),'s')

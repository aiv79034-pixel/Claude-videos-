# picks the better take of every paragraph (words right, near the recording's voice), cuts silences, joins, writes word times
import json,glob,re,sys,difflib,numpy as np,soundfile as sf,librosa,warnings;warnings.filterwarnings('ignore')
from faster_whisper import WhisperModel
from chatterbox.models.voice_encoder import VoiceEncoder
from safetensors.torch import load_file
import os
P=open('/home/user/Claude-videos-/codebruh-style-shorts/scripts/secret-room.txt').read().strip().split('\n\n');SR=24000
ve=VoiceEncoder();ve.load_state_dict(load_file(glob.glob(os.path.expanduser('~/.cache/huggingface/hub/models--ResembleAI--chatterbox/snapshots/*/ve.safetensors'))[0]));ve.eval()
y,_=librosa.load('lm.wav',sr=16000);emb=lambda w:ve.embeds_from_wavs([w],sample_rate=16000)[0];me=np.mean([emb(y[i*128000:(i+1)*128000]) for i in range(12)],0);me/=np.linalg.norm(me)
m=WhisperModel('base.en',compute_type='int8');n=lambda s:re.sub(r"[^a-z0-9']",'',s.lower());CF='judged.json';C=json.load(open(CF)) if os.path.exists(CF) else {}
for i,p in enumerate(P):
    for f in sorted(glob.glob(f'tk/{i:02d}_*.wav')):
        key=f+str(os.path.getmtime(f))
        if key in C:continue
        w,_=librosa.load(f,sr=16000);s,_=m.transcribe(f,beam_size=3,word_timestamps=True);W=[[float(x.start),float(x.end),x.word.strip()] for g in s for x in g.words];a=[n(x) for x in p.split()];b=[n(x[2]) for x in W];r=difflib.SequenceMatcher(None,a,b,autojunk=False).ratio();e=emb(w);C[key]=dict(i=i,f=f,W=W,text=round(r,3),like=round(float(e@me/np.linalg.norm(e)),3),wps=round(len(a)/(len(w)/16000),2));print(C[key]['f'],C[key]['text'],C[key]['like'],C[key]['wps'],' '.join(x for x in b if x not in a)[:80],flush=True)
json.dump(C,open(CF,'w'))
if len(sys.argv)>1:
    out=[];wt=[];T=0
    for i,p in enumerate(P):
        cand=[c for c in C.values() if c['i']==i and any(True for _ in [0]) and os.path.exists(c['f']) and c['f']+str(os.path.getmtime(c['f'])) in C];c=max(cand,key=lambda c:min(c['text'],.97)*3+c['like']-abs(c['wps']-4.4)*.08);print('use',c['f'],c['text'],c['like'],c['wps'])
        w,_=librosa.load(c['f'],sr=SR);r=librosa.feature.rms(y=w,frame_length=480,hop_length=240)[0];on=r>r.max()*10**(-38/20);k=np.where(on)[0];s0=max(0,k[0]*240-600);e0=min(len(w),k[-1]*240+1400);keep=np.ones(len(w),bool);keep[:s0]=0;keep[e0:]=0
        # pauses longer than .34 s are brought down to .34
        j=k[0]
        while j<k[-1]:
            if not on[j]:
                q=j
                while not on[q]:q+=1
                L=(q-j)*240
                if L>.36*SR:a=j*240+int(.20*SR);keep[a:a+L-int(.34*SR)]=0
                j=q
            else:j+=1
        cum=np.cumsum(keep)/SR;ws=p.split();a=[n(x) for x in ws];b=[n(x[2]) for x in c['W']];mt={}
        for t in difflib.SequenceMatcher(None,a,b,autojunk=False).get_matching_blocks():
            for d in range(t.size):mt[t.a+d]=t.b+d
        t1=lambda s:float(cum[min(len(cum)-1,int(s*SR))]);tm=[None]*len(ws)
        for q in range(len(ws)):
            if q in mt:tm[q]=[t1(c['W'][mt[q]][0]),t1(c['W'][mt[q]][1])]
        for q in range(len(ws)):
            if tm[q] is None:
                l=next((tm[z][1] for z in range(q-1,-1,-1) if tm[z]),0);z=next((z for z in range(q+1,len(ws)) if tm[z]),None);h=tm[z][0] if z else l+.3;cnt=(z or q+1)-q;tm[q]=[l,l+(h-l)/cnt]
        for q,(s1,e1) in enumerate(tm):wt.append([round(T+s1,3),round(T+max(e1,s1+.05),3),n(ws[q]),ws[q]])
        x=w[keep].copy();f=240;x[:f]*=np.linspace(0,1,f);x[-f:]*=np.linspace(1,0,f);x*=10**(-20/20)/np.sqrt((x**2).mean());gap=np.zeros(int(.26*SR));out+=[x,gap];T+=(len(x)+len(gap))/SR
    out=np.concatenate(out);sf.write('../sr/vo.wav',out/max(1,abs(out).max()/.97),SR);json.dump(wt,open('../sr/w.json','w'));print('total',round(T,1),'words',len(wt),'wps',round(len(wt)/T,2))

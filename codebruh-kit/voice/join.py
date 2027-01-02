# join.py FILM : best take of every paragraph, long pauses cut, -> vo.wav and w.json (time of every word; the whole film hangs on it)
import json,glob,re,sys,difflib,os,numpy as np,soundfile as sf,librosa
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from clean import bounds,hush
from faster_whisper import WhisperModel
F=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','films',sys.argv[1]);P=open(F+'/script.txt').read().strip().split('\n\n');SR=24000;m=WhisperModel('base.en',compute_type='int8');n=lambda s:re.sub(r"[^a-z0-9']",'',s.lower())
out=[];wt=[];T=0
for i,p in enumerate(P):
    a=[n(x) for x in p.split()];best=None
    for f in sorted(glob.glob(f'{F}/takes/{i:02d}_*.wav')):
        s,_=m.transcribe(f,beam_size=3,word_timestamps=True);W=[[float(x.start),float(x.end),x.word.strip()] for g in s for x in g.words];b=[n(x[2]) for x in W];r=difflib.SequenceMatcher(None,a,b,autojunk=False).ratio();w,_=librosa.load(f,sr=SR);wps=len(a)/(len(w)/SR);sc=min(r,.97)*3-abs(wps-4.0)*.08;print(os.path.basename(f),'words right',round(r,3),'speed',round(wps,2),[x for x in b if x not in a][:6])
        if best is None or sc>best[0]:best=(sc,W,w,b,r)
    if best is None:sys.exit(f'no take for paragraph {i}: run say.py')
    if best[4]<.9:print(f'!! paragraph {i}: make more takes (say.py {sys.argv[1]} 3,4 {i})')
    _,W,w,b,_=best;r=librosa.feature.rms(y=w,frame_length=480,hop_length=240)[0];on=r>r.max()*10**(-38/20);k=np.where(on)[0];keep=np.ones(len(w),bool);s0,e0,_=bounds(w,SR);keep[:s0]=0;keep[e0:]=0;k=k[k*240>=s0];j=k[0]
    while j<k[-1]:
        if on[j]:j+=1;continue
        q=j
        while not on[q]:q+=1
        L=(q-j)*240
        if L>.36*SR:c=j*240+int(.20*SR);keep[c:c+L-int(.34*SR)]=0
        j=q
    cum=np.cumsum(keep)/SR;t1=lambda s:float(cum[min(len(cum)-1,int(s*SR))]);ws=p.split();tm=[None]*len(ws)
    for t in difflib.SequenceMatcher(None,a,b,autojunk=False).get_matching_blocks():
        for d in range(t.size):tm[t.a+d]=[t1(W[t.b+d][0]),t1(W[t.b+d][1])]
    for q in range(len(ws)):
        if tm[q] is None:
            l=next((tm[z][1] for z in range(q-1,-1,-1) if tm[z]),0);z=next((z for z in range(q+1,len(ws)) if tm[z]),None);h=tm[z][0] if z else l+.3;tm[q]=[l,l+(h-l)/((z or q+1)-q)]
    for q,(s1,e1) in enumerate(tm):wt.append([round(T+s1,3),round(T+max(e1,s1+.05),3),a[q],ws[q]])
    x=w[keep].copy();f=240;x[:f]*=np.linspace(0,1,f);x[-f:]*=np.linspace(1,0,f);x*=.1/np.sqrt((x**2).mean());g=np.zeros(int(.26*SR));out+=[x,g];T+=(len(x)+len(g))/SR
out,_=hush(np.concatenate(out),SR);sf.write(F+'/vo.wav',out/max(1,abs(out).max()/.97),SR);json.dump(wt,open(F+'/w.json','w'));print('total',round(T,1),'s,',len(wt),'words')

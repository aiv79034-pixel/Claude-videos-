import numpy as np,soundfile as sf,json,re,librosa
from faster_whisper import WhisperModel
D='/tmp/claude-0/s/550511977959/scratchpad/bk/';L=[l.strip() for l in open(D+'vo/hook.txt')];sr=44100;m=WhisperModel('base.en',compute_type='int8');out=[];W=[];t=0
for i,l in enumerate(L):
    y,_=sf.read(f'{D}vo/hk/{i+1:03d}.wav');e=np.convolve(np.abs(y),np.ones(441)/441,'same');on=np.nonzero(e>e.max()*.03)[0];y=y[max(0,on[0]-600):on[-1]+2200]
    # inner pauses no longer than .16 s
    e=np.convolve(np.abs(y),np.ones(441)/441,'same');q=e<e.max()*.03;k=np.ones(len(y),bool);a=0
    while a<len(y):
        if q[a]:
            b=a
            while b<len(y) and q[b]:b+=1
            c=int(.16*sr)
            if b-a>c:k[a+c//2:b-c//2]=False
            a=b
        else:a+=1
    y=y[k];y=y/np.sqrt(np.mean(y[np.abs(y)>.02]**2))*.12
    s,_=m.transcribe(librosa.resample(y.astype(np.float32),orig_sr=sr,target_sr=16000),language='en',word_timestamps=True);h=[(w.start,w.end) for x in s for w in x.words];w=re.sub(r"[.,]",'',l).split();d=len(y)/sr
    if len(h)!=len(w):print('count',len(h),len(w));p=[a for a,b in h]+[h[-1][1]];q0=np.linspace(0,len(w),len(p));st=np.interp(range(len(w)+1),q0,p);h=list(zip(st,st[1:]))
    for x,(a,b) in zip(w,h):W.append([x.upper(),round(t+a,3),round(t+b,3)])
    out+=[y,np.zeros(int(.20*sr))];t+=d+.20
for i in range(len(W)-1):
    if W[i+1][1]-W[i][2]<.35:W[i][2]=W[i+1][1]
W[-1][2]+=.3;v=np.concatenate(out);sf.write(D+'vo/vo.wav',v,sr);json.dump(W,open(D+'w.json','w'));n=len(W);print(t,'wpm',n/(t-.2)*60,W)
g=lambda k,j=0:[w[1] for w in W if w[0]==k][j]
M=[[0,0],[g('TEN'),3.60],[g('IF'),4.88],[g('RED'),5.80],[g('WE',0 if g('WE')>g('RED') else 1),6.32],[g('AND'),7.15],[g('AND')+2.75,9.95]];json.dump(M,open(D+'map.json','w'));print(M)

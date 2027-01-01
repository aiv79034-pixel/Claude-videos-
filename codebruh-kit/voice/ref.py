# ref.py RECORDING : makes voice/ref.wav + ref.json (15 to 21 s of clean speech with its text) for cloning. Use only your own voice or one you may use.
import sys,json,subprocess,os,soundfile as sf
from faster_whisper import WhisperModel
H=os.path.dirname(os.path.abspath(__file__));src=os.path.join(H,'ref_full.wav');subprocess.run(['ffmpeg','-y','-v','error','-i',sys.argv[1],'-vn','-ac','1','-ar','24000',src],check=True)
s,_=WhisperModel('base.en',compute_type='int8').transcribe(src,word_timestamps=True);W=[(float(w.start),float(w.end),w.word.strip()) for g in s for w in g.words]
st=[0]+[i+1 for i,w in enumerate(W[:-1]) if w[2][-1] in '.?!'];C=[(abs(W[i][0]-31.6)+.5*abs(W[j][1]-W[i][0]-19.5),i,j) for i in st for j in range(i+20,len(W)) if W[j][2][-1] in '.?!' and 14<W[j][1]-W[i][0]<21]
if not C:sys.exit('The recording needs at least 15 seconds of speech without a break.')
_,i,j=min(C);a,b=max(0,W[i][0]-.05),W[j][1]+.15;y,sr=sf.read(src);import numpy as np
b=W[j][1];g=[float(np.sqrt((y[int(q*sr):int((q+.02)*sr)]**2).mean())) for q in np.arange(b-.10,min(b+.30,W[j+1][0] if j+1<len(W) else b+.30),.01)];b=b-.10+.01*int(np.argmin(g))+.01;x=y[int(a*sr):int(b*sr)].copy();n=int(.03*sr);x[-n:]*=np.linspace(1,0,n);x=np.concatenate([x,np.zeros(int(.35*sr))]);sf.write(os.path.join(H,'ref.wav'),x,sr);t=' '.join(w[2] for w in W[i:j+1]);json.dump(dict(text=t),open(os.path.join(H,'ref.json'),'w'));print(round(b-a,1),'s:',t)

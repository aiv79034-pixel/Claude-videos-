import numpy as np,librosa,glob,os,re,sys,difflib,warnings; warnings.filterwarnings('ignore')
from chatterbox.models.voice_encoder import VoiceEncoder; from safetensors.torch import load_file; from faster_whisper import WhisperModel; from resemblyzer import VoiceEncoder as RV
ve=VoiceEncoder(); ve.load_state_dict(load_file(glob.glob(os.path.expanduser('~/.cache/huggingface/hub/models--ResembleAI--chatterbox/snapshots/*/ve.safetensors'))[0])); ve.eval(); rv=RV('cpu',verbose=False)
y,_=librosa.load('/home/user/Claude-videos-/geoshorts/projects/uclmap/audio/voice_src.wav',sr=16000); S=[y[i*128000:(i+1)*128000] for i in range(10)]; N=lambda e:e/np.linalg.norm(e)
E1=[N(ve.embeds_from_wavs([s],sample_rate=16000)[0]) for s in S]; E2=[N(rv.embed_utterance(s)) for s in S]; m1,m2=N(np.mean(E1,0)),N(np.mean(E2,0))
def feat(w):
    f,_,_=librosa.pyin(w,fmin=60,fmax=350,sr=16000,frame_length=1024,hop_length=200); s=12*np.log2(f/100); x=s[~np.isnan(s)]; r=20*np.log10(librosa.feature.rms(y=w,frame_length=800,hop_length=200)[0]+1e-5); r=r[r>r.max()-35]; return np.array([np.median(f[~np.isnan(f)]),x.std(),np.percentile(x,95)-np.percentile(x,5),r.std()])
F=np.array([feat(s) for s in S[::2]]); mu,sd=F.mean(0),F.std(0)+1e-6; print('original: pitch, movement, range, loudness var',mu.round(1),'self-likeness',round(float(np.mean([e@m1 for e in E1])),3),round(float(np.mean([e@m2 for e in E2])),3),'words/s',2.97)
T={'1':"Then Paris goes on a run. They beat Man City, then they beat Barcelona, and nobody has beaten them yet.",'2':"Reno, Nevada is farther west than Los Angeles. I know that sounds wrong, but look at the map. The whole coast of California leans to the east."}
n=lambda s:re.sub(r"[^a-z ]",'',s.lower()).split(); W=WhisperModel('small.en',compute_type='int8',cpu_threads=4); R=[]
for f in sys.argv[1:]:
    w,_=librosa.load(f,sr=16000); w=librosa.effects.trim(w,top_db=38)[0]; q=feat(w); a=n(T[f[-5]]); b=n(' '.join(x.text for x in W.transcribe(f,beam_size=1)[0])); R.append((round(float(N(ve.embeds_from_wavs([w],sample_rate=16000)[0])@m1),3),round(float(N(rv.embed_utterance(w))@m2),3),f,q.round(1).tolist(),'off',round(float(np.abs((q-mu)/sd).mean()),2),'w/s',round(len(a)/(len(w)/16000),2),'text',round(difflib.SequenceMatcher(None,a,b).ratio(),2)))
for r in sorted(R,key=lambda r:-(r[0]+r[1])): print(*r)

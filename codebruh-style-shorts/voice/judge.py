import numpy as np,librosa,glob,os,re,difflib,sys
from chatterbox.models.voice_encoder import VoiceEncoder
from safetensors.torch import load_file
from faster_whisper import WhisperModel
ve=VoiceEncoder();ve.load_state_dict(load_file(glob.glob(os.path.expanduser('~/.cache/huggingface/hub/models--ResembleAI--chatterbox/snapshots/*/ve.safetensors'))[0]));ve.eval()
y,_=librosa.load('../lm/vo.mp3',sr=16000);E=lambda w:ve.embeds_from_wavs([w],sample_rate=16000)[0];S=[y[i*128000:(i+1)*128000] for i in range(13)];me=np.mean([E(s) for s in S],0);me/=np.linalg.norm(me)
def feat(w):
    f,v,p=librosa.pyin(w,fmin=65,fmax=350,sr=16000,frame_length=1024,hop_length=160);st=12*np.log2(f/100);ok=~np.isnan(st);x=st[ok];d=np.abs(np.diff(st));d=d[~np.isnan(d)];d=d[d<3]
    r=20*np.log10(librosa.feature.rms(y=w,frame_length=800,hop_length=160)[0]+1e-5);r=r[r>r.max()-35]
    flat=[];run=[]
    for a in st:
        if np.isnan(a):
            if len(run)>8: flat.append(np.std(run))
            run=[]
        else: run.append(a)
    return np.array([np.median(f[ok]),x.std(),np.percentile(x,95)-np.percentile(x,5),d.mean()*100,np.median(flat or [0]),r.std(),ok.mean()])
F=np.array([feat(s) for s in S]);mu,sd=F.mean(0),F.std(0)+1e-6;print('columns: pitch Hz, movement(st), range(st), glide(st/s), in-word movement, loudness var, voiced');print('original mean',mu.round(2),'sd',sd.round(2))
m=WhisperModel('base.en',compute_type='int8');n=lambda s:re.sub(r"[^a-z' ]",' ',s.lower()).split();T="If you stick a hose into a car and squeeze the handle, you've got a gas pump. But it has no idea when the tank is full, so it floods your shoes."
for f in sys.argv[1:]:
    w,_=librosa.load(f,sr=16000);w=librosa.effects.trim(w,top_db=38)[0];e=E(w);q=feat(w);s,_=m.transcribe(f,beam_size=1);t=' '.join(x.text for x in s);print(f'{f:26s} like {float(e@me/np.linalg.norm(e)):.3f} off {np.abs((q-mu)/sd)[:6].mean():.2f}',q.round(2),round(len(w)/16000,1),'s text',round(difflib.SequenceMatcher(None,n(T),n(t)).ratio(),2),flush=True)

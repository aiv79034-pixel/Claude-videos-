import sys,re,glob,json,subprocess,numpy as np,soundfile as sf,librosa,difflib
S,tag,seedsel=sys.argv[1:]; sys.path.insert(0,S+'/work'); from lines import LINES
from faster_whisper import WhisperModel
wm=WhisperModel('base.en',device='cpu',compute_type='int8',cpu_threads=2)
norm=lambda s:re.sub(r'[^a-z0-9 ]','',re.sub(r'\[.*?\]','',s).lower().replace('-',' ').replace('twenty seven','27')).split()
out=[]
for i,(t,p) in enumerate(LINES):
    best=None
    for f in sorted(glob.glob(f'{S}/takes/{tag}_{i}_*.wav')):
        a,sr=sf.read(f,dtype='float32'); a,_=librosa.effects.trim(a,top_db=38,frame_length=1024,hop_length=256)
        x=librosa.resample(a,orig_sr=sr,target_sr=16000)
        hyp=' '.join(s.text for s in wm.transcribe(x,language='en',beam_size=3)[0])
        r=difflib.SequenceMatcher(None,norm(t),norm(hyp)).ratio()
        f0=librosa.yin(x,fmin=65,fmax=350,sr=16000,frame_length=1024,hop_length=256); rm=librosa.feature.rms(y=x,frame_length=1024,hop_length=256)[0][:len(f0)]
        v=f0[rm>rm.max()*.15]; st=12*np.log2(v/np.median(v)); ex=float(st[abs(st)<10].std())
        sc=min(r,.97)*20+ex*.5
        print(f.split('/')[-1],round(r,2),round(ex,1),round(len(a)/sr,1),hyp[:120])
        if best is None or sc>best[0]: best=(sc,a,f)
    print('  ->',best[2].split('/')[-1]); fade=int(.012*sr); a=best[1].copy(); a[:fade]*=np.linspace(0,1,fade); a[-fade:]*=np.linspace(1,0,fade)
    out+=[a,np.zeros(int(p*sr),'float32')]
raw=f'{S}/work/{tag}_raw.wav'; sf.write(raw,np.concatenate(out),sr)
subprocess.run(['ffmpeg','-y','-v','error','-i',raw,'-af','highpass=f=65,equalizer=f=140:t=q:w=1:g=1.5,equalizer=f=3200:t=q:w=1.2:g=1.5,acompressor=threshold=-20dB:ratio=2.5:attack=12:release=160,loudnorm=I=-16:TP=-1.5:LRA=9','-ar','48000','-b:a','192k',f'{S}/out/{tag}.mp3'],check=True)

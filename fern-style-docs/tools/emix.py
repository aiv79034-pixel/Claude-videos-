import sys,re,subprocess,difflib,numpy as np,soundfile as sf,librosa
S,d=sys.argv[1:]
from faster_whisper import WhisperModel
wm=WhisperModel('base.en',device='cpu',compute_type='int8',cpu_threads=2)
norm=lambda s:re.sub(r'[^a-z0-9 ]','',s.lower().replace('-',' ').replace('twenty seven','27').replace('twenty seventeen','2017').replace('two hundred thousand','200000').replace('200,000','200000')).split()
L=[l.rstrip('\n').split('\t') for l in open(S+'/ethan/script.tsv') if l.strip()]
out=[]
for i,(t,p) in enumerate(L):
    a,sr=sf.read(f'{S}/ethan/{d}/{i:03d}.wav',dtype='float32'); a,_=librosa.effects.trim(a,top_db=38,frame_length=1024,hop_length=256)
    x=librosa.resample(a,orig_sr=sr,target_sr=16000); h=' '.join(s.text for s in wm.transcribe(x,language='en',beam_size=3)[0])
    r=difflib.SequenceMatcher(None,norm(t),norm(h)).ratio()
    print(f'{i:02d} {r:.2f} {len(a)/sr:.1f}s','OK' if r>.93 else 'CHECK',h)
    n=int(.012*sr); a=a.copy(); a[:n]*=np.linspace(0,1,n); a[-n:]*=np.linspace(1,0,n)
    out+=[a,np.zeros(int(float(p)*sr),'float32')]
raw=f'{S}/ethan/{d}_raw.wav'; sf.write(raw,np.concatenate(out),sr)
o=f'{S}/out/ethan_{d}.mp3'
subprocess.run(['ffmpeg','-y','-v','error','-i',raw,'-af','highpass=f=65,acompressor=threshold=-20dB:ratio=2.2:attack=12:release=160,loudnorm=I=-16:TP=-1.5:LRA=9','-ar','48000','-b:a','192k',o],check=True)
print('TOTAL',round(sum(map(len,out))/sr,1),o)

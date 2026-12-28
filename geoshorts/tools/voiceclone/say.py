"""Whole script in the approved narrator voice (sample A, chosen by the user on 2026-12-28).
usage: /home/user/cbenv/bin/python tools/voiceclone/say.py script.txt out.wav [--takes 3] [--voice projects/uclmap/audio/voice_src.wav]
script.txt: one line = two or three sentences (15-28 words, 6-9 s): 4 s lines scored only 0.92-0.93, 8 s lines 0.95. Every line gets several takes; wrong words are thrown out, the take closest to the recording stays.
Nothing is stretched. Finished lines are kept in <out>_lines/, so an interrupted run goes on where it stopped."""
import argparse,glob,os,re,difflib,subprocess,sys,warnings; warnings.filterwarnings('ignore')
import numpy as np,librosa,soundfile as sf,torch,pyloudnorm as pyln
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from finish import eq,tone,SR
ap=argparse.ArgumentParser(); ap.add_argument('script'); ap.add_argument('out'); ap.add_argument('--takes',type=int,default=3); ap.add_argument('--voice',default='projects/uclmap/audio/voice_src.wav'); ap.add_argument('--threads',type=int,default=4); a=ap.parse_args(); torch.set_num_threads(a.threads)
from chatterbox.tts import ChatterboxTTS; from resemblyzer import VoiceEncoder as RV; from faster_whisper import WhisperModel
D=os.path.splitext(a.out)[0]+'_lines'; os.makedirs(D,exist_ok=True); y,_=librosa.load(a.voice,sr=SR); ref=os.path.join(D,'ref.wav'); sf.write(ref,y[int(9.20*SR):int(22.33*SR)],SR)   # reference a: 9.28-22.18 s
y16=librosa.resample(y,orig_sr=SR,target_sr=16000); N=lambda e:e/np.linalg.norm(e); rv=RV('cpu',verbose=False); me=N(np.mean([N(rv.embed_utterance(y16[i*128000:(i+1)*128000])) for i in range(len(y16)//128000)],0))
W=WhisperModel('small.en',compute_type='int8',cpu_threads=a.threads); num={'0':'zero','1':'one','2':'two','3':'three','4':'four','5':'five','6':'six','7':'seven','8':'eight','9':'nine','10':'ten'}
words=lambda s:[num.get(w,w) for w in re.sub(r"[^a-z0-9 ]",'',s.lower().replace('-',' ')).split()]; M=ChatterboxTTS.from_pretrained('cpu'); L=[l.strip() for l in open(a.script,encoding='utf8') if l.strip()]; m=pyln.Meter(SR); parts=[]
for i,t in enumerate(L):
    f=os.path.join(D,f'{i:03d}.wav')
    if not os.path.exists(f):
        best=None
        for k in range(a.takes):
            torch.manual_seed(100*i+k+1); w=M.generate(t,audio_prompt_path=ref,exaggeration=.5,cfg_weight=.5,temperature=.8).squeeze().numpy(); w=librosa.effects.trim(w,top_db=40,frame_length=1024,hop_length=256)[0]; x=librosa.resample(w,orig_sr=SR,target_sr=16000); h=' '.join(s.text for s in W.transcribe(x,beam_size=1)[0]); r=difflib.SequenceMatcher(None,words(t),words(h)).ratio(); like=float(N(rv.embed_utterance(x))@me); s=like-2*max(0,.97-r)
            print(f'{i+1}/{len(L)} take {k+1} words {r:.2f} like {like:.3f} {len(w)/SR:.1f}s',flush=True); best=max(best or (-9,None,0),(s,w,r),key=lambda q:q[0])
        if best[2]<.9: print('   CHECK this line by ear:',t)
        w=tone(best[1],eq(y,best[1],4)); w=w*10**((-17-m.integrated_loudness(np.pad(w,(0,max(0,SR-len(w))))))/20); n=int(.01*SR); w[:n]*=np.linspace(0,1,n); w[-n:]*=np.linspace(1,0,n); sf.write(f,w,SR)
    parts+=[sf.read(f)[0],np.zeros(int((.30 if t[-1] in '.?!' else .14)*SR))]
o=np.concatenate(parts); o=o/max(1,np.abs(o).max()/.93); sf.write(a.out,o,SR); print('done',round(len(o)/SR,1),'s')

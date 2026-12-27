import sys,os,re,difflib,torch,soundfile as sf,librosa,shutil
S,d,ids=sys.argv[1:]; ex={'k05':.5,'k07':.7}[d]; torch.set_num_threads(2)
from chatterbox.tts import ChatterboxTTS
from faster_whisper import WhisperModel
wm=WhisperModel('base.en',device='cpu',compute_type='int8',cpu_threads=2)
n=lambda s:re.sub(r'[^a-z0-9 ]','',s.lower().replace('-',' ')).split()
L=[l.split('\t')[0] for l in open(S+'/ethan/script.tsv') if l.strip()]
m=ChatterboxTTS.from_pretrained('cpu'); m.prepare_conditionals(S+'/kit/ref_ethan.wav',exaggeration=ex)
for i in map(int,ids.split(',')):
    for sd in (2000,3000,4000,5000):
        torch.manual_seed(sd+i); w=m.generate(L[i],exaggeration=ex,cfg_weight=.3,temperature=.75).squeeze().cpu().numpy()
        h=' '.join(s.text for s in wm.transcribe(librosa.resample(w,orig_sr=m.sr,target_sr=16000),language='en',beam_size=3)[0])
        r=difflib.SequenceMatcher(None,n(L[i]),n(h)).ratio(); print('FIX',d,i,sd,round(r,2),h,flush=True)
        if r>.97: sf.write(f'{S}/ethan/{d}/{i:03d}.wav',w,m.sr); break
    else: print('UNFIXED',d,i,flush=True)

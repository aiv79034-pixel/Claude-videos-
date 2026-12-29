# say.py FILM [seeds]  : every paragraph of films/FILM/script.txt in the cloned voice -> takes/PP_SEED.wav (about 6 s of work per second of speech)
import torch,soundfile as sf,time,warnings,json,os,sys;warnings.filterwarnings('ignore')
from qwen_tts import Qwen3TTSModel
H=os.path.dirname(os.path.abspath(__file__));F=os.path.join(H,'..','films',sys.argv[1]);seeds=[int(x) for x in (sys.argv[2] if len(sys.argv)>2 else '2').split(',')];only=[int(x) for x in sys.argv[3].split(',')] if len(sys.argv)>3 else None
P=open(F+'/script.txt').read().strip().split('\n\n');os.makedirs(F+'/takes',exist_ok=True);y,sr=sf.read(H+'/ref.wav')
m=Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-Base',device_map='cpu',dtype=torch.float32,attn_implementation='sdpa');p=m.create_voice_clone_prompt(ref_audio=(y.astype('f4'),sr),ref_text=json.load(open(H+'/ref.json'))['text'],x_vector_only_mode=False)
for sd in seeds:
    for i,x in enumerate(P):
        f=f'{F}/takes/{i:02d}_{sd}.wav'
        if os.path.exists(f) or only and i not in only:continue
        k=time.time();torch.manual_seed(sd+100*i);w,s=m.generate_voice_clone(text=x,language='English',voice_clone_prompt=p);sf.write(f,w[0],s);print(os.path.basename(f),round(len(w[0])/s,1),'s in',round(time.time()-k),flush=True)

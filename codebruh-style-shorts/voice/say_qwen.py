import torch,soundfile as sf,sys,time,warnings,json;warnings.filterwarnings('ignore');torch.set_num_threads(4)
from qwen_tts import Qwen3TTSModel
W=json.load(open('../lm/words.json'));y,sr=sf.read('lm.wav')
def ref(a,b):
    w=[x for x in W if x[0]>=a-.05 and x[1]<=b+.25];return (y[int(a*sr):int(b*sr)].astype('f4'),sr),' '.join(x[2] for x in w).replace('proder','prodder')
m=Qwen3TTSModel.from_pretrained('m17',device_map='cpu',dtype=torch.float32 if len(sys.argv)<3 else torch.bfloat16,attn_implementation='sdpa');P=open('../../550511977959/../550511977959/scratchpad/x' if 0 else '/home/user/Claude-videos-/codebruh-style-shorts/scripts/secret-room.txt').read().strip().split('\n\n')
for a,b,n in ((31.6,51.55,'A'),(12.0-.2,31.5,'B') if 0 else (6.2,24.4,'B')):
    r,t=ref(a,b);print(n,t,flush=True);p=m.create_voice_clone_prompt(ref_audio=r,ref_text=t,x_vector_only_mode=False)
    for sd in (1,2):
        k=time.time();torch.manual_seed(sd);w,s=m.generate_voice_clone(text=P[0],language='English',voice_clone_prompt=p);sf.write(f'q{n}{sd}.wav',w[0],s);print(n,sd,s,round(len(w[0])/s,1),'s in',round(time.time()-k),flush=True)

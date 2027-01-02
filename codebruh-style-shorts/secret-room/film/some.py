import torch,soundfile as sf,time,warnings,json,os;warnings.filterwarnings('ignore');torch.set_num_threads(4)
from qwen_tts import Qwen3TTSModel
W=json.load(open('../lm/words.json'));y,sr=sf.read('lm.wav');a,b=31.6,51.55
t=' '.join(x[2] for x in W if x[0]>=a-.05 and x[1]<=b+.25).replace('proder','prodder')
m=Qwen3TTSModel.from_pretrained('m17',device_map='cpu',dtype=torch.float32,attn_implementation='sdpa');P=open('/home/user/Claude-videos-/codebruh-style-shorts/scripts/secret-room.txt').read().strip().split('\n\n')
p=m.create_voice_clone_prompt(ref_audio=(y[int(a*sr):int(b*sr)].astype('f4'),sr),ref_text=t,x_vector_only_mode=False)
import sys
for a in sys.argv[1:]:
    i,sd=map(int,a.split('_'));x=P[i];f=f'tk/{i:02d}_{sd}.wav'
    if os.path.exists(f):continue
    k=time.time();torch.manual_seed(sd+100*i);w,s=m.generate_voice_clone(text=x,language='English',voice_clone_prompt=p);sf.write(f,w[0],s);print(f,round(len(w[0])/s,1),'s in',round(time.time()-k),flush=True)

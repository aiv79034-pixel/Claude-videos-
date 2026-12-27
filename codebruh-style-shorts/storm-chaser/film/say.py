import torch,json,sys,os,soundfile as sf,time,warnings;warnings.filterwarnings('ignore');torch.set_num_threads(2)
from chatterbox.tts import ChatterboxTTS
m=ChatterboxTTS.from_pretrained('cpu');m.prepare_conditionals('ref_b.wav',exaggeration=.7);P=json.load(open('parts.json'));k,seeds=int(sys.argv[1]),[int(x) for x in sys.argv[2].split(',')];only=[int(x) for x in sys.argv[3].split(',')] if len(sys.argv)>3 else range(len(P))
for sd in seeds:
    for i in only:
        f=f'tk/{i:02d}_{sd}.wav'
        if i%2!=k or os.path.exists(f): continue
        t=time.time();torch.manual_seed(sd*100+i);w=m.generate(P[i][1],exaggeration=.7,cfg_weight=.3,temperature=.8).squeeze().numpy();sf.write(f,w,m.sr);print(f,round(len(w)/m.sr,1),round(time.time()-t),flush=True)

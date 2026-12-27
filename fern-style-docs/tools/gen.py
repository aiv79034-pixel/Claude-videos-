import sys,re,torch,soundfile as sf,os,time
S,model,spk,ref,seeds=sys.argv[1:]; sys.path.insert(0,S+'/work'); from lines import LINES
torch.set_num_threads(2)
if model=='turbo':
    from chatterbox.tts_turbo import ChatterboxTurboTTS as C
else:
    from chatterbox.tts import ChatterboxTTS as C
m=C.from_pretrained('cpu')
if model=='turbo': m.prepare_conditionals(ref)
else: m.prepare_conditionals(ref,exaggeration=.75)
for sd in map(int,seeds.split(',')):
  for i,(t,_) in enumerate(LINES):
    out=f'{S}/takes/{model}_{spk}_{i}_{sd}.wav'
    if os.path.exists(out): continue
    torch.manual_seed(sd*100+i); t0=time.time()
    if model=='turbo': w=m.generate(t,temperature=.85)
    else: w=m.generate(re.sub(r'\[.*?\]\s*','',t).strip(),exaggeration=.75,cfg_weight=.35)
    sf.write(out,w.squeeze().cpu().numpy(),m.sr); print(os.path.basename(out),round(w.shape[-1]/m.sr,1),round(time.time()-t0),flush=True)
print('DONE',model,spk,flush=True)

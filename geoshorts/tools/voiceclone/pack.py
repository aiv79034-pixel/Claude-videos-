import librosa,numpy as np,soundfile as sf,json,pyloudnorm as pyln
from finish import eq,tone,SR
V='/home/user/Claude-videos-/geoshorts/projects/uclmap/audio/'; W=json.load(open(V+'w_raw.json')); y,_=librosa.load(V+'voice_src.wav',sr=SR); m=pyln.Meter(SR); L=lambda w:w*10**((-17-m.integrated_loudness(w))/20)
i=next(k for k,w in enumerate(W) if w[0].startswith('Then') and W[k+1][0]=='Paris'); j=next(k for k in range(i,len(W)) if W[k][0].startswith('yet')); org=L(y[int((W[i][1]-.05)*SR):int((W[j][2]+.12)*SR)]); print(W[i],W[j])
def clone(f):
    w=librosa.effects.trim(librosa.load(f,sr=SR)[0],top_db=40,frame_length=1024,hop_length=256)[0]; w=tone(w,eq(y,w,4)); w=L(w); n=int(.01*SR); w[:n]*=np.linspace(0,1,n); w[-n:]*=np.linspace(1,0,n); return w
g=np.zeros(int(.7*SR)); lim=lambda w:w/max(1,np.abs(w).max()/.93)
out={'1_original_then_clone':np.r_[org,g,clone('x_a_0.5_0.5_1_1.wav')],'2_clone_A_new_lines':clone('x_a_0.5_0.5_2_2.wav'),'3_clone_B_new_lines':clone('x_d_0.7_0.3_2_2.wav')}
for k,w in out.items(): sf.write(k+'.wav',lim(w),SR); print(k,round(len(w)/SR,1),'peak',round(float(np.abs(lim(w)).max()),2))

import numpy as np,json,subprocess,soundfile as sf
S='/home/user/Claude-videos-/fern-style-docs/audio/sfx/';sr=48000;M=json.load(open('map.json'));T=lambda o:float(np.interp(o,[b for a,b in M],[a for a,b in M]))
ld=lambda f,af='anull':np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-af',af,'-ac','1','-ar',str(sr),'-f','f32le','-'],capture_output=True).stdout,np.float32).copy()
v=ld('vo/vo.wav');N=int(281/30*sr);m=np.zeros(N);m[:min(N,len(v))]+=v[:N];rv=np.sqrt(np.mean(v[np.abs(v)>.02]**2))
def put(n,o,db,mx=4,af='anull',off=0):
    x=ld(S+n,af);p=int(np.argmax(np.abs(x)));a=max(0,p-int(.35*sr));x=x[a:a+int(mx*sr)]/np.abs(x).max();k=min(len(x)//2,int(.15*sr));x[-k:]*=np.linspace(1,0,k);s=max(0,int((T(o)+off)*sr)-(p-a));y=x[:N-s];m[s:s+len(y)]+=y*rv*3*10**(db/20)
put('swoosh_low.mp3',3.45,-12);put('swoosh_low.mp3',5.82,-11);put('swoosh_low.mp3',7.28,-8);put('bass_impact.mp3',8.82,-11,1.6)
# running steps: one each time a foot comes down
for i in range(40):
    o=(i*np.pi+1.9)/13.5
    if 3.62<o<5.2:put('ball_kick.mp3',o,-21,.12,'highpass=f=250,lowpass=f=2600')
sf.write('mix0.wav',m/np.abs(m).max()*.9,sr);print(rv,[round(T(o),2) for o in (3.45,5.82,7.28,8.82)])

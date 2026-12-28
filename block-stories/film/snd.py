import numpy as np,soundfile as sf,subprocess
S='/home/user/Claude-videos-/fern-style-docs/audio/sfx/';sr=48000
def ld(f):
    r=subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(sr),'-f','f32le','-'],capture_output=True).stdout;return np.frombuffer(r,np.float32).copy()
v=ld('vo/vo.wav');N=int(9.9*sr);m=np.zeros(N);m[:min(N,len(v))]+=v[:N];rv=np.sqrt(np.mean(v[np.abs(v)>.02]**2))
def put(n,t,db,fade=.02,mx=9):
    x=ld(S+n);x=x[:int(mx*sr)];pk=np.argmax(np.abs(x));x=x/np.abs(x).max();k=int(fade*sr);x[-k:]*=np.linspace(1,0,k);a=int(t*sr)-pk;s=max(0,a);y=x[s-a:];y=y[:N-s];m[s:s+len(y)]+=y*rv*10**(db/20)*3
put('swoosh_low.mp3',3.45,-13);put('swoosh_low.mp3',5.8,-12);put('swoosh_low.mp3',7.24,-10);put('bass_impact.mp3',8.30,-13,.3,1.5)
sf.write('mix0.wav',m/np.abs(m).max()*.9,sr)

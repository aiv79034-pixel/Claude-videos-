import numpy as np,soundfile as sf,librosa,subprocess
from scipy.signal import butter,sosfilt
S='/tmp/claude-0/s/550511977959/scratchpad';A='/home/user/Claude-videos-/fern-style-docs/audio/';sr=48000;D=59.36;n=int(D*sr)
def ld(f,st=True):
    subprocess.run(['ffmpeg','-y','-v','error','-i',f,'-ar',str(sr),'-ac','2','/tmp/x_ld.wav'] if False else ['ffmpeg','-y','-v','error','-i',f,'-ar',str(sr),'-ac','2',S+'/vid/_l.wav'],check=True);return sf.read(S+'/vid/_l.wav',dtype='float32')[0]
subprocess.run(['ffmpeg','-y','-v','error','-i',S+'/vid/vo_raw.wav','-af','highpass=f=65,equalizer=f=160:t=q:w=1:g=1.2,equalizer=f=3500:t=q:w=1.2:g=1.2,acompressor=threshold=-20dB:ratio=2.2:attack=12:release=160,loudnorm=I=-16.5:TP=-2:LRA=9','-ar',str(sr),'-ac','2',S+'/vid/vo.wav'],check=True)
vo=sf.read(S+'/vid/vo.wav',dtype='float32')[0];vo=np.pad(vo,((0,max(0,n-len(vo))),(0,0)))[:n]
db=lambda x:10**(x/20)
def norm(a,t): r=np.sqrt((a**2).mean());return a*db(t)/max(r,1e-6)
def env(pts): x,y=zip(*pts);return db(np.interp(np.arange(n)/sr,x,y).astype('float32'))[:,None]
dw=norm(ld(A+'music/Dark_Walk.mp3'),-20);dh=norm(ld(A+'music/Deep_Haze.mp3'),-20)
fit=lambda a,o,l:np.pad(a[int(o*sr):int(o*sr)+l],((0,max(0,l-len(a[int(o*sr):int(o*sr)+l]))),(0,0)))
m=np.zeros((n,2),'float32')
# Dark Walk opens and closes; Deep Haze drives the market rise and the police part. Music drops out on "Gone."
m+=fit(dw,2,n)*env([(0,-14),(.6,-9),(5.2,-10),(7.1,-10),(7.3,-60),(27.2,-60),(28.2,-8),(36,-10),(40.5,-10),(41,-60),(52.4,-60),(53,-7),(57.9,-7),(59.3,-60)])
off=int(7.2*sr);h=np.zeros((n,2),'float32');h[off:]=fit(dh,8,n-off)
m+=h*env([(0,-60),(7.2,-60),(7.4,-9),(17.2,-8),(17.36,-70),(18.35,-70),(18.5,-8),(27.3,-8),(27.8,-60),(40.6,-60),(41,-9),(50,-9),(52.4,-10),(52.9,-60),(59,-60)])
# side-chain under the voice
e=np.abs(vo).max(1);w=int(.12*sr);e=np.convolve(e,np.ones(w)/w,'same');m*=(1-.38*np.clip(e/.06,0,1))[:,None].astype('float32')
out=vo+m;fx=np.zeros((n,2),'float32');C={}
def s(name,t,g,trim=None,lp=None,o=0):
    a=C.setdefault(name,ld(A+f'sfx/{name}.mp3'));a=a[int(o*sr):];a=a[:int(trim*sr)].copy() if trim else a.copy();a=a/np.abs(a).max()
    if lp:a=sosfilt(butter(2,lp,fs=sr,output='sos'),a,axis=0).astype('float32')
    k=min(len(a),int(.03*sr));a[-k:]*=np.linspace(1,0,k)[:,None];i=int(t*sr);l=min(len(a),n-i)
    if l>0: fx[i:i+l]+=a[:l]*db(g)
s('keyboard_typing',0,-25,3.7);s('server_room',0,-30,5.3);s('paper_slide',3.75,-20)
s('mouse_click',5.95,-15);s('bass_impact',6.32,-10);s('keyboard_typing',7.2,-22,1.4,o=4)
for t in(8.65,20.1,25.15,31.0,42.35,46.6):s('swoosh_low',t-.12,-21)
s('paper_slide',10.0,-17);s('bass_impact',11.15,-13);s('swoosh_low',12.0,-22);s('keyboard_typing',14.15,-22,1.3,o=7)
s('reverse_boom',max(0,17.32-6.2),-17,6.2);s('bass_impact',17.34,-7)
s('bass_impact',22.1,-13);s('swoosh_low',24.2,-22);s('keyboard_typing',25.15,-21,.8,o=2);s('mouse_click',26.12,-14)
s('heartbeat',27.7,-12);s('heartbeat',28.7,-12);s('bass_impact',28.35,-15)
s('server_room',29.75,-31,11);s('keyboard_typing',31.75,-22,1.0,o=5);s('swoosh_low',33.1,-22);s('mouse_click',35.05,-17)
s('keyboard_typing',36.5,-20,.8,o=9);s('bass_impact',37.0,-15);s('swoosh_low',38.2,-20);s('phone_vibrate',38.7,-20)
s('bass_impact',40.75,-13);s('paper_slide',43.95,-19);s('bass_impact',45.3,-12)
for t in(47.45,48.2,48.95):s('phone_vibrate',t,-23,.4)
s('mouse_click',46.65,-17)
for i in range(9):s('mouse_click',50.35+i*.14,-25)
s('heartbeat',52.95,-12);s('heartbeat',54.0,-12);s('heartbeat',55.0,-12);s('swoosh_low',56.45,-19);s('bass_impact',57.85,-9)
out+=fx*db(1.5);sf.write(S+'/vid/mix.wav',out/max(1,np.abs(out).max()),sr)
subprocess.run(['ffmpeg','-y','-v','error','-i',S+'/vid/mix.wav','-af','loudnorm=I=-14.5:TP=-1.2:LRA=11','-ar',str(sr),S+'/vid/final.wav'],check=True)
r=lambda a:round(20*np.log10(np.sqrt((a**2).mean())+1e-9),1);sp=e>.02
print('voice',r(vo[sp]),'music under voice',r(m[sp]),'fx',r(fx[sp]))

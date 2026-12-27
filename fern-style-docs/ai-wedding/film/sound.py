import json,numpy as np,soundfile as sf,subprocess,sys
from scipy.signal import butter,sosfilt
S='/tmp/claude-0/s/550511977959/scratchpad/wed/film/';A='/home/user/Claude-videos-/fern-style-docs/audio/';sr=48000
TL,W=json.load(open(S+'time.json'));SH=json.load(open(S+'shots.json'));D=SH[-1][1];n=int(D*sr);st=lambda i:TL[i]['s']-.1;db=lambda x:10**(x/20)
def ld(f): subprocess.run(['ffmpeg','-y','-v','error','-i',f,'-ar',str(sr),'-ac','2',S+'_l.wav'],check=True);return sf.read(S+'_l.wav',dtype='float32')[0]
subprocess.run(['ffmpeg','-y','-v','error','-i',S+'vo_raw.wav','-af','highpass=f=65,equalizer=f=160:t=q:w=1:g=1.2,equalizer=f=3500:t=q:w=1.2:g=1.2,acompressor=threshold=-20dB:ratio=2.2:attack=12:release=160,loudnorm=I=-16.5:TP=-2:LRA=9','-ar',str(sr),'-ac','2',S+'vo.wav'],check=True)
vo=sf.read(S+'vo.wav',dtype='float32')[0];vo=np.pad(vo,((0,max(0,n-len(vo))),(0,0)))[:n]
nm=lambda a:a*db(-20)/np.sqrt((a**2).mean());loop=lambda a,l:np.concatenate([a]*(l//len(a)+1))[:l]
def env(p): x,y=zip(*p);return db(np.interp(np.arange(n)/sr,x,y).astype('float32'))[:,None]
dw,dh=nm(ld(A+'music/Dark_Walk.mp3')),nm(ld(A+'music/Deep_Haze.mp3'))
tn=next(s[0] for s in SH if s[0]>st(20)+.3);kl=TL[27]['s']+.36*(TL[27]['e']-TL[27]['s'])
m=loop(dw[2*sr:],n)*env([(0,-15),(.5,-9),(st(3)-.1,-9),(st(3)+.6,-60),(tn,-60),(tn+.8,-60),(tn+1.6,-9),(kl-.05,-8),(kl+.05,-60),(st(28)-.2,-60),(st(28)+.8,-12),(st(30),-9),(D-2.6,-7),(D-.2,-60)])
h=np.zeros((n,2),'float32');o=int((st(3)-.05)*sr);h[o:]=loop(dh[8*sr:],n-o);m+=h*env([(0,-60),(st(3)-.05,-60),(st(3)+.05,-7),(st(4),-9),(st(4)+1,-13),(st(10),-12),(st(11),-8),(st(16),-7),(st(20),-7),(tn-.05,-7),(tn+.05,-70),(D,-70)])
e=np.abs(vo).max(1);k=int(.12*sr);e=np.convolve(e,np.ones(k)/k,'same');m*=(1-.40*np.clip(e/.06,0,1))[:,None].astype('float32')
fx=np.zeros((n,2),'float32');C={}
def s(nme,t,g,tr=None,o=0):
    a=C.setdefault(nme,ld(A+f'sfx/{nme}.mp3'))[int(o*sr):];a=(a[:int(tr*sr)] if tr else a).copy();a/=np.abs(a).max();q=min(len(a),int(.03*sr));a[-q:]*=np.linspace(1,0,q)[:,None];i=int(max(0,t)*sr);l=min(len(a),n-i)
    if l>0:fx[i:i+l]+=a[:l]*db(g)
w=lambda i,q:TL[i]['s']+q*(TL[i]['e']-TL[i]['s'])
s('phone_vibrate',.05,-22,.4);s('phone_vibrate',w(0,.34),-22,.4);s('heartbeat',w(0,.72)-.1,-10);s('heartbeat',w(0,.72)+.8,-12)
s('bass_impact',st(1),-14);s('swoosh_low',st(2),-22);s('reverse_boom',st(3)-6.3,-20);s('bass_impact',st(3),-9)
s('server_room',st(4),-28,st(5)-st(4));s('keyboard_typing',st(4),-23,3);s('keyboard_typing',st(5),-20,1.7,4);s('server_room',st(7),-28,2.4);s('keyboard_typing',st(7),-21,2.2,7)
for i in range(6): s('mouse_click',st(6)+i*.28,-24)
s('swoosh_low',st(8)+.5,-21);s('phone_vibrate',st(9),-23,.4);s('phone_vibrate',st(9)+1,-23,.4);s('swoosh_low',st(10)+.6,-19)
for i in range(12): s('mouse_click',st(11)+i*.1,-26)
s('bass_impact',st(11)+1.1,-15);s('paper_slide',st(12),-17);s('swoosh_low',st(13)+.4,-22);s('heartbeat',st(14)+.4,-13);s('heartbeat',st(15)+.3,-13)
s('swoosh_low',st(16),-18);s('swoosh_low',st(16)+1.0,-20);s('bass_impact',st(17),-13);s('paper_slide',w(17,.67),-16)
for i in range(5): s('bass_impact',st(18)+.35+i*.16,-24,.3)
s('swoosh_low',st(19)+.65,-20);s('reverse_boom',tn-6.35,-17);s('bass_impact',tn,-8)
s('server_room',st(21),-28,4);s('bass_impact',st(21)+1.5,-14);s('paper_slide',st(22),-19);s('mouse_click',w(22,.66)+.45,-10);s('bass_impact',w(22,.66)+.5,-15)
L=st(24)-st(23)
for x in(.1,L*.52,L*.66): s('mouse_click',st(23)+x,-15)
for i in range(3): s('mouse_click',st(24)+.15+i*.45,-15)
s('mouse_click',st(25)+.9,-14);s('phone_vibrate',w(26,.55),-19,.5)
s('bass_impact',kl,-6)
for i in range(17): s('mouse_click',kl+i*.13,-15)
s('paper_slide',st(28),-19);s('swoosh_low',st(29),-22);s('heartbeat',st(30)+.3,-12);s('heartbeat',st(30)+1.6,-12);s('phone_vibrate',st(31),-20,.4);s('heartbeat',st(31)+1.5,-13);s('swoosh_low',TL[31]['e']+1.1,-18)
sf.write(S+'mix.wav',(vo+m+fx*db(1.5))*.8,sr);subprocess.run(['ffmpeg','-y','-v','error','-i',S+'mix.wav','-af','loudnorm=I=-14.5:TP=-1.2:LRA=11','-ar',str(sr),S+'final.wav'],check=True)
q=lambda a:round(20*np.log10(np.sqrt((a**2).mean())+1e-9),1);v=e>.02;print('LEN',round(D,2),'voice',q(vo[v]),'music',q(m[v]),'fx',q(fx[v]))

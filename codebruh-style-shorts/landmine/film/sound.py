# voice + the nine real CC0 effects that were already cleared; nothing is synthesised
import json,re,subprocess,numpy as np,soundfile as sf
A='/home/user/Claude-videos-/fern-style-docs/audio/sfx/';SR=48000;T=112.9
def load(p,af=''):
    r=subprocess.run(['ffmpeg','-v','error','-i',p]+(['-af',af] if af else [])+['-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout;return np.frombuffer(r,'f4').reshape(-1,2).copy()
mix=np.zeros((int(T*SR),2),'f4');vo=load('vo.mp3','loudnorm=I=-15:TP=-2:LRA=9');n=min(len(vo),len(mix));mix[:n]+=vo[:n]
s=json.load(open('t0.json'))
def put(name,t,g,rate=1.0,start=0,dur=None,fade=.05,pan=0):
    x=load(A+name+'.mp3',f'asetrate={int(44100*rate)},aresample={SR}' if rate!=1 else '');x=x[int(start*SR):];x=x[:int(dur*SR)] if dur else x;p=np.abs(x).max()+1e-6;x=x/p*g;k=int(fade*SR);x[:min(k//6,len(x))]*=np.linspace(0,1,min(k//6,len(x)))[:,None];x[-k:]*=np.linspace(1,0,k)[:,None][-len(x):] if len(x)>=k else 1
    x[:,0]*=1-max(0,pan);x[:,1]*=1+min(0,pan);i=int(t*SR);j=min(len(mix),i+len(x))
    if 0<=i<len(mix): mix[i:j]+=x[:j-i]
# camera swings
for k,g in dict(notb=.10,climb=.06,plate=.09,next=.09,belly=.07,visor=.08,rocks=.05,speed=.10,ballfar=.06,send=.10,skips=.06,need=.08,smells=.08,court=.10,still=.08,walkb=.10,clean=.09,sign=.08,balls=.08).items(): put('swoosh_low',s[k]-.22,g,1.15)
put('bass_impact',s['kick']+.14,.20,1.7,dur=.5);put('swoosh_low',s['kick']+.18,.14,1.5)
put('mouse_click',s['click']+.12,.30,.8);put('swoosh_low',s['off'],.08,.8)
put('bass_impact',s['lands'],.55);put('reverse_boom',s['plate']-.60,.10,1.6,start=2.0,dur=.55)
for t in (s['plate']+.30,): put('mouse_click',t,.22,.6)
for i in range(5): put('paper_slide',s['dig']+.45+i*.62,.06,1.1+.05*(i%2),dur=.45)
for i in range(9): put('mouse_click',s['fa']+.45+i*.16,.05,1.4+.2*(i%3),pan=.3*(-1)**i)
for i in range(5): put('heartbeat',s['belly']+.6+i*1.15,.16)
for i in range(3): put('heartbeat',s['face']+.1+i*.95,.20)
put('paper_slide',s['visor']-.6,.08);put('paper_slide',s['apron']-.2,.12,.85)
for i in range(5): put('bass_impact',s['red']-.1+i*.17,.05,2.4,dur=.2);put('bass_impact',s['white']-.05+i*.17,.05,2.6,dur=.2)
c=s['stuck']-s['send']+.6
for mz in (-7.0,-8.6,-10.0): put('bass_impact',s['send']-.4+c*((mz+5.15)/-8.4),.34,1.25,dur=1.6)
for i in range(3): put('mouse_click',s['skips']+.05+i*.2,.10,.7)
for k in ('light','nose','food'): put('mouse_click',s[k]-.03,.12,1.0)
put('paper_slide',s['rat']-.25,.10,1.4,dur=.5)
for i in range(6): put('paper_slide',s['scr']-.1+i*.15,.07,1.7,dur=.13)
put('mouse_click',s['mark']+.2,.12,.6)
a=s['blow']+.52;put('reverse_boom',a-3.0,.16,1.0,start=2.6,dur=3.0,fade=.02);put('bass_impact',a,.80,.85);put('bass_impact',a+.10,.45,1.2)
put('paper_slide',s['flat']-.1,.12,.6,dur=1.6,fade=.6)
sf.write('mix.wav',np.clip(mix,-1.2,1.2),SR,subtype='FLOAT')
subprocess.run('ffmpeg -nostdin -y -v error -i mix.wav -af "alimiter=limit=.84:level=false,loudnorm=I=-14.5:TP=-1.2:LRA=9" -ar 48000 final.wav',shell=True,check=True)

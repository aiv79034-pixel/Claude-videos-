# the narrator (cloned voice, approved settings) and real CC0 effects; nothing is synthesised
import json,re,subprocess,numpy as np,soundfile as sf,sys
A='/home/user/Claude-videos-/fern-style-docs/audio/sfx/';SR=48000;s=json.load(open('t0.json'));T=s['end']+.85
def load(p,af=''):
    r=subprocess.run(['ffmpeg','-v','error','-i',p]+(['-af',af] if af else [])+['-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout;return np.frombuffer(r,'f4').reshape(-1,2).copy()
mix=np.zeros((int(T*SR),2),'f4');vo=load('vo.wav','loudnorm=I=-15:TP=-2:LRA=9');n=min(len(vo),len(mix));mix[:n]+=vo[:n];C={}
def put(name,t,g,rate=1.0,start=0,dur=None,fade=.05,pan=0,loop=False,lp=None):
    k0=(name,rate,lp)
    if k0 not in C: C[k0]=load(A+name+'.mp3',','.join(([f'asetrate={int(44100*rate)}',f'aresample={SR}'] if rate!=1 else ['aresample=%d'%SR])+([f'lowpass=f={lp}'] if lp else [])))
    x=C[k0][int(start*SR):]
    if loop and dur:
        while len(x)<dur*SR: x=np.concatenate([x,x])
    x=(x[:int(dur*SR)] if dur else x).copy();x=x/(np.abs(x).max()+1e-6)*g*.66;k=min(int(fade*SR),len(x)//2);q=max(1,k if loop else k//6);x[:q]*=np.linspace(0,1,q)[:,None];x[-k:]*=np.linspace(1,0,k)[:,None]
    x[:,0]*=1-max(0,pan);x[:,1]*=1+min(0,pan);i=int(t*SR);j=min(len(mix),i+len(x))
    if 0<=i<len(mix): mix[i:j]+=x[:j-i]
rn=np.random.RandomState(4)
def wind(a,b,g,rate=.8): put('server_room',a,g,rate,start=2+rn.rand()*4,dur=b-a,fade=.5,loop=True)
def eng(a,b,g,rate=1.0): put('tractor',a,g,rate,start=6+rn.rand()*20,dur=b-a,fade=.25,loop=True)
thud=lambda t,g=.25,r=1.2,d=1.2: put('bass_impact',t,g,r,dur=d)
click=lambda t,g=.12,r=1.0,p=0: put('mouse_click',t,g,r,pan=p)
sw=lambda t,g=.08,r=1.15: put('swoosh_low',t-.18,g,r)
# storm underneath, louder near the funnel, gone for the drive home
wind(0,s['tooth']-.1,.055);wind(s['bolt'],s['dstop'],.045);wind(s['over'],s['pan']-.1,.07,.95);wind(s['flaps'],s['couch']-.1,.05);wind(s['rods'],s['ears'],.05);wind(s['ears'],s['brown'],.03,.6);wind(s['brown'],s['wall'],.13,.62);put('tractor',s['brown'],.10,.42,start=10,dur=s['wall']-s['brown'],fade=.8,loop=True,lp=320);wind(s['wall'],s['dome'],.03,.55);wind(s['dome'],s['home']-.05,.10,.62);wind(s['ever'],s['low'],.05);wind(s['low'],T,.022,.6)
for t in (6.0,18.3,24.4,48.8,72,79): put('reverse_boom',t,.05,.55,start=2.6,dur=2.4,fade=.9)
# engines
eng(0,s['hail']-.05,.085,1.5);eng(s['move'],s['move']+1.0,.09,1.05);eng(s['ahead']-.15,s['nail2']+.3,.11,1.0);eng(s['home']-.05,s['show']-.1,.10,1.0)
# hail
t=s['hail']
while t<s['pc']+.9: click(t,.018+.05*rn.rand()*(1 if t<s['swap'] else .7),.9+rn.rand()*.9,(rn.rand()-.5)*.8);t+=.045+.07*rn.rand()
for i in range(4): click(s['hail']+.27+i*.34,.16,.55);put('bass_impact',s['hail']+.27+i*.34,.05,2.6,dur=.25)
thud(s['wear']-.12,.24,1.5,.8);put('paper_slide',s['wear']-.10,.14,1.3,dur=.5)
for q in (0,.43,.75): sw(s['plastic']+q,.07,1.3);thud(s['plastic']+q+.16,.10,2.2,.4)
sw(s['riot']-.25,.06,1.5)
# fence, board, sandwich
for i in range(7): put('paper_slide',s['fence']+.05+i*.10,.06,.7+.1*rn.rand(),dur=.3);click(s['fence']+.05+i*.11,.09,.5+.2*rn.rand())
sw(s['door']-.12,.16,1.5);thud(s['door']+.08,.42,1.25);put('paper_slide',s['door']+.10,.12,.6,dur=.5)
sw(s['tooth']+.25,.05,1.9);thud(s['tooth']+.32,.10,2.8,.3)
# plates and the cup holder
N=14;d=(s['cuph']-.35-s['bolt'])/N
for i in range(N): t=s['bolt']+.15+i*d+.16;thud(t,.10,2.1+.3*(i%3),.3);click(t+.02,.12,.7+.1*(i%2),.3*(-1)**i)
for i in range(4): click(s['cuph']-.02+i*.12+.14,.13,1.2);
thud(s['cuph']+.62,.10,2.6,.3)
for i in range(4): thud(s['armor']+.12+i*.3,.06,2.6,.25)
thud(s['weigh']+.60,.42,.8,1.6);thud(s['give']+.12,.18,1.0,.8);put('paper_slide',s['tires']+.05,.10,.45,dur=s['give']-s['tires'],fade=.3)
for i in range(6): sw(s['move']+.95+i*.13,.05,1.5)
thud(s['pick']+.62,.40,1.0,1.4)
for q in (.12,.28): thud(s['six']+q+.1,.16,1.7,.5)
# wind on the flat wall, the wedge, the flip
for i in range(5): sw(s['flat']+.45+i*.42,.07,.9+.1*(i%2))
put('shovel_dirt',s['push'],.10,.8,start=3.2,dur=1.1,fade=.3);sw(s['slope']+.30,.10,1.2);thud(s['slope']+.42,.30,1.2);sw(s['dstop'],.06,1.6);thud(s['dstop']+.28,.14,2.0,.4)
for i in range(4): sw(s['over']+.3+i*.55,.07,1.0+.08*i)
for i in range(3): sw(s['under']+i*.35,.08,.85)
sw(s['flip']+.15,.16,.7);sw(s['pan']+.75,.09,1.5);thud(s['pan']+1.42,.07,2.8,.3)
# skirt, drag, sofa, spikes
sw(s['flaps']+.55,.06,1.3);thud(s['drop']+.42,.34,1.05);put('shovel_dirt',s['drags'],.16,.75,start=3.2,dur=1.5,fade=.3);put('shovel_dirt',s['drags']+1.1,.16,.7,start=4.9,dur=s['couch']-s['drags']-1.0,fade=.3);put('paper_slide',s['couch']+.1,.12,.5,dur=1.4,fade=.3)
sw(s['rods']+.35,.07,1.3);thud(s['deep']+.05,.40,.95,1.4);put('shovel_dirt',s['deep']+.03,.20,.9,start=.2,dur=.9,fade=.3)
for i in range(5): sw(s['fin']+.2+i*.32,.06,1.1)
sw(s['left']+.4,.08,.6)
# dish
thud(s['dish']+.55,.20,1.6,.6);t=s['dish']+1.0
while t<s['ahead']: put('detector_beep',t,.055 if t<s['dop']-.4 or t>s['dop']+1 else .08,1.25,start=.17,dur=.2,fade=.04);t+=.62
put('shovel_dirt',s['pull']+.25,.12,1.1,start=.2,dur=.6,fade=.2);thud(s['nail2']+.72,.36,1.0,1.2)
# ears, cow, shaking, inside
put('ball_kick',s['ears']+.45,.22,1.5);
for i in range(3): put('heartbeat',s['ears']+.05+i*.9,.15)
sw(s['cow']+.75,.12,.75)
for i in range(9): click(s['shake']+i*.16,.06+.03*(i%2),.5+.1*(i%3),.4*(-1)**i);thud(s['shake']+i*.2,.10,1.5,.4)
for i in range(3): put('heartbeat',s['wall']+.3+i*.95,.16)
thud(s['dome']+.62,.22,1.6,.7);click(s['cam']+.1,.12,.9);click(s['film'],.16,1.1);put('detector_beep',s['film']+.08,.09,1.4,start=.17,dur=.2,fade=.04)
click(s['cap']+.35,.14,.6);thud(s['cap']+.4,.12,1.8,.5);thud(s['dont']+.08,.16,1.7,.5);thud(s['away']+.58,.14,1.8,.5);sw(s['low']+.7,.08,1.0);sw(s['ques']+.3,.08,1.0)
fx=mix.copy();fx[:n]-=vo[:n];k=SR//2;m=min(len(vo),len(mix));vr=np.array([np.sqrt((vo[i:i+k]**2).mean()) for i in range(0,m-k,k)]);fr=np.array([np.sqrt((fx[i:i+k]**2).mean()) for i in range(0,m-k,k)]);dd=20*np.log10((fr+1e-6)/(vr+1e-3));print('effects against the voice dB: middle',round(float(np.median(dd)),1),'loudest',[(round(i*.5,1),round(float(dd[i]),1)) for i in np.argsort(-dd)[:10]])
sf.write('mix.wav',np.clip(mix,-4,4),SR,subtype='FLOAT');subprocess.run(['ffmpeg','-y','-v','error','-i','mix.wav','-af','acompressor=threshold=-10dB:ratio=2.5:attack=4:release=90,loudnorm=I=-14.5:TP=-1.3:LRA=9,aresample=48000','final.wav'],check=True);print('length',round(T,2))

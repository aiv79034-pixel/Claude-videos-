# the narrator and real recorded CC0 effects: one for every thing that visibly happens, like the reference
import json,re,subprocess,numpy as np,soundfile as sf
SR=48000;W=json.load(open('w.json'));src=open('film.js').read();L=re.findall(r"\['(\w+)',(?:'((?:[^'\\]|\\.)*)'|\"([^\"]*)\")\]",src[src.index('for(const [n,p] of'):src.index("neither of you']")+20]);z={};a=0
for n,p,p2 in L:
    q=(p or p2).replace("\\'","'").lower().split();a=z[n]=next(W[i][0] for i in range(len(W)) if W[i][0]>=a and all(i+j<len(W) and W[i+j][2]==w for j,w in enumerate(q)))
END=W[-1][1]+1.6
def load(p,af=''):
    r=subprocess.run(['ffmpeg','-v','error','-i',p]+(['-af',af] if af else [])+['-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout;return np.frombuffer(r,'f4').reshape(-1,2).copy()
mix=np.zeros((int(END*SR),2),'f4');vo=load('vo.wav','loudnorm=I=-15:TP=-2:LRA=9');n=min(len(vo),len(mix));mix[:n]+=vo[:n];C={}
def put(name,t,g,rate=1.0,start=0,dur=None,fade=.03,pan=0,loop=False,lp=None):
    k=(name,rate,lp)
    if k not in C:C[k]=load(f'../../fx/{name}.mp3',','.join(([f'aresample=44100',f'asetrate={int(44100*rate)}'] if rate!=1 else [])+['aresample=%d'%SR]+([f'lowpass=f={lp}'] if lp else [])))
    x=C[k][int(start*SR):]
    if loop:
        while len(x)<dur*SR:x=np.concatenate([x,x])
    x=(x[:int(dur*SR)] if dur else x).copy();x=x/(np.abs(x).max()+1e-6)*g*.7;m=min(int(fade*SR),len(x)//2);i0=max(1,m if loop else min(m,200));x[:i0]*=np.linspace(0,1,i0)[:,None];x[-m:]*=np.linspace(1,0,m)[:,None]
    x[:,0]*=1-max(0,pan);x[:,1]*=1+min(0,pan);i=int(t*SR);j=min(len(mix),i+len(x))
    if 0<=i<len(mix):mix[i:j]+=x[:j-i]
rn=np.random.RandomState(3);wh=lambda t,g=.12,r=1.0:put('whoosh_fast',t-.12,g,r);pop=lambda t,g=.2,r=1.0:put('pop',t-.15,g,r);knock=lambda t,g=.2,r=1.0,p=0:put('hammer1',t,g,r,pan=p)
def amb(n,a,b,g,**k):put(n,a,g,dur=b-a,fade=.5,loop=True,**k)
def steps(ts,g=.10,r=1.0):
    for i,t in enumerate(ts):put('carpet',t,g,r*(.94+.1*rn.rand()),start=[.42,1.05][i%2],dur=.28,fade=.08)
# air of the place: birds above, a quiet hum below
amb('birds',0,z['need']+.5,.05);amb('air',z['just'],z['mount'],.030,rate=.7);amb('birds',z['mount'],z['loose'],.04);amb('birds',z['take']-.05,z['vac'],.11);amb('air',z['plug'],z['rain'],.028,rate=.7);amb('air',z['up'],z['hear'],.02,rate=.7);amb('birds',z['hear'],z['red'],.04);amb('air',z['red'],z['night'],.028,rate=.7);amb('crickets',z['night'],END,.045)
# mom switches off
put('game',.02,.10,1.0);put('game1',.45,.08);put('tv_off',z['mom']+.27,.26);put('breath',z['mom']+1.05,.16,1.12)
wh(z['need']+.1);
for i in range(5):pop(z['need']+.5+i*.09,.10,1.1+i*.08)
# the hole
wh(z['dig'])
for i in range(5):put('shovel',z['dig']+.15+i*.42,.22,1.0+.08*rn.rand(),start=[.28,6.9,.28,6.9,.28][i],dur=.5,fade=.12)
put('dirt_slide1',z['dig']+.5,.12,1.1,start=.4)
put('game1',z['second']-.5,.07);put('game',z['second'],.08,1.1)
put('dirt_slide',z['slide']-.2,.34,.85,dur=3.0,fade=.9);put('dirt_slide1',z['slide']+.35,.26,.8,start=.4);put('gasp',z['slide']+.1,.12,1.15,start=.35)
for i in range(12):knock(z['stand']+.40+i*.10,.13+.04*rn.rand(),.8+.25*rn.rand(),(rn.rand()-.5)*.6)
for i in range(12):put('wood_hit',z['push']+.30+i*.075,.10,1.1+.2*rn.rand(),start=6.55,dur=.28,fade=.12,pan=(rn.rand()-.5)*.7)
pop(z['shor']+.15,.22);put('switch',z['shor']+.3,.10)
# the mountain, the sum
put('dirt_slide1',z['mount']+.02,.30,.75,start=.4);put('boing',z['mount']+.05,.07,.8);put('breath',z['mount']+1.0,.13,1.15)
for i in range(10):put('dirt_slide',z['loose']+.4+i*.24,.07,1.2+.3*rn.rand(),start=.2+rn.rand(),dur=.35,fade=.15)
put('ding',z['quart']+.1,.16)
# out to the garden
steps(np.arange(z['take']+.05,z['spread']-.1,.46),.13,.9);put('stereo_page',z['spread']-.1,.15,1.2,start=5.6,dur=.5);put('dirt_slide1',z['spread']+.3,.22,1.0,start=.4);put('dirt_slide',z['spread']+.7,.12,1.2,dur=1.0,fade=.4)
for i in range(8):pop(z['spoil']-.1+i*.08,.10,1.2+.06*i)
pop(z['spoil']+.28,.20)
# vacuum, trapdoor
put('vacuum',z['vac']-.05,.13,1.05,start=3,dur=z['cut']-z['vac']+.1,fade=.25)
for i in range(6):put('saw',z['cut']+.05+i*.242,.17,1.15+.1*rn.rand(),start=3.1,dur=.23,fade=.05)
knock(z['hinge']+.12,.2,1.3);knock(z['hinge']+.26,.2,1.4);put('drill',z['hinge']+.25,.10,1.3,start=.8,dur=.5,fade=.1);put('wood_creak',z['hinge']+.45,.16,1.0);knock(z['glue']-.05,.24,.7);put('fabric',z['glue']+.2,.22,.9,start=.15);put('wood_creak',z['trap']-.12,.18,1.15);pop(z['trap']+.15,.22);put('wood_hit',z['plug']-.08,.20,.9,start=6.55,dur=.5,fade=.2)
# playing, bad air, pipes
put('cable',z['plug']+.25,.24);put('game',z['plug']+.4,.12);put('game1',z['plug']+1.4,.07)
for i in range(16):put('switch1',z['hour']+.1+i*.115,.05,1.5+.2*(i%2))
put('breath',z['head']+.2,.18,1.0);put('breath',z['eyes']+.3,.13,.85);amb('air',z['same'],z['pipes'],.06,rate=.6)
wh(z['pipes']+.2);wh(z['pf']-.1,.08);put('metal_pipe',z['pipes']+.45,.17,1.1);put('metal_pipe',z['pipes']+1.1,.17,1.3);put('metal_pipe1',z['pipes']+2.1,.15);put('metal_pipe1',z['pc']+.1,.12,1.2);amb('air',z['warm']-.1,z['lose'],.10,rate=1.15);pop(z['vent']+.13,.20)
# losing
put('lose1',z['lose']+.75,.13);put('yell1',z['yell']-.05,.34,1.25);put('yell1',z['house']+.0,.12,1.25,lp=700);put('gasp',z['house']+.2,.08,1.4,start=.35)
for i in range(4):put('wood_hit',z['wall2']+.55+i*.13,.17,.9+.05*i,start=6.55,dur=.35,fade=.15)
for i in range(4):put('fabric',z['wool']+.1+i*.14,.16,1.0+.1*i,start=.15,dur=.5)
put('yell1',z['never']+.3,.16,1.25,lp=420);put('lose1',z['never']-.1,.05);pop(z['sproof']+.13,.20)
# rain and the pump
put('rain',z['rain']-.1,.22,start=8,dur=2.2,fade=.8);put('rain',z['rain']+1.4,.075,start=12,dur=z['hear']-z['rain']-1.3,fade=.8,lp=900)
for i in range(9):put('water_drip',z['up']-.2+i*.31+.1*rn.rand(),.12,.8+.5*rn.rand(),pan=(rn.rand()-.5)*.8)
put('shovel',z['pit']+.1,.24,1.0,start=6.9,dur=.5,fade=.1);put('shovel',z['pit']+.5,.20,1.1,start=.28,dur=.5,fade=.1);put('metal_pipe1',z['pump']+.40,.22,.8);put('metal_pipe',z['pump']+.75,.12,1.2);put('water_bubble',z['rises']-.2,.16,1.0,start=6.4,dur=1.6,fade=.3);put('click_seat1',z['float']+.45,.18);put('pump',z['on']+.0,.17,1.2,start=12.6,dur=z['hear']-z['on'],fade=.4);pop(z['sump']+.14,.20)
# the mat
wh(z['switch']+.05,.10,.8);put('fabric',z['switch']+.1,.18,.85,start=.15);put('fabric',z['switch']+.75,.13,1.2,start=.15);put('switch',z['switch']+1.25,.14);steps(np.arange(z['steps']-.85,z['steps']+.35,.44),.17,.85);put('click_seat1',z['steps']+.42,.22,1.2);put('buzzer1',z['red']-.05,.10,1.0,dur=.7,fade=.15);put('gasp',z['red']+.1,.12,1.2,start=.35);put('tv_off',z['red']+.15,.12);pop(z['mat']+.14,.2)
# on line
put('buzzer1',z['online']+.45,.06,.7,dur=.4,fade=.1)
for i in range(3):put('switch1',z['wifi']+.1+i*.22,.07,1.2+.2*i)
put('thud',z['wifi']+.78,.20,1.1);wh(z['cable']+.1);put('cable',z['cable']+1.45,.22);put('ding',z['eth']-.1,.15);pop(z['eth']+.12,.18)
put('game',z['nobody']+.1,.11);put('game1',z['one']+.1,.08);put('lose1',z['beats']+.1,.09)
for i in range(10):put('switch1',z['every']-.55+i*.12,.08,1.0+.07*i)
steps(np.arange(z['time']-.1,z['time']+.6,.44),.11,.85);put('buzzer1',z['time']+.45,.09,1.0,dur=.7,fade=.15);put('tv_off',z['stops']-.02,.13)
# the wall
steps(np.arange(z['night']+.05,z['night']+1.2,.44),.10,1.05);wh(z['half']+.1,.09,.8);put('fabric',z['pull']+.0,.10,.8,start=.15);put('plank_pull',z['pull']+.24,.34,.8);put('wood_hit',z['pull']+.62,.22,.9,start=6.55,dur=.6,fade=.3);put('dirt_slide',z['pull']+.4,.14,1.1,dur=.9,fade=.4)
wh(z['another']-.02,.2,.7);put('dirt_slide1',z['another']+.0,.26,.7,start=.4)
for nn,i in (("posts",0),("spump",1),("sred",2)):wh(z[nn]-.02,.10,1.0+.1*i)
knock(z['posts']+.1,.14,.9);put('metal_pipe1',z['spump']+.1,.13,.9);put('buzzer1',z['sred']-.1,.07,1.0,dur=.5,fade=.12);put('game1',z['dad']-.1,.08);put('gasp',z['dad']+.42,.15,.8,start=.35);pop(z['dad']+.38,.2,.8)
steps(np.arange(z['neither']+.55,z['neither']+1.5,.44),.13,.85);put('click_seat1',z['neither']+1.38,.18,1.2);put('buzzer1',z['neither']+1.4,.12,1.0,dur=.8,fade=.2);put('tv_off',z['neither']+1.75,.10)
fx=mix.copy();fx[:n]-=vo[:n];k=SR//2;m=min(len(vo),len(mix));f=lambda x:np.array([np.sqrt((x[i:i+k]**2).mean()) for i in range(0,m-k,k)]);dd=20*np.log10((f(fx)+1e-6)/(f(vo)+1e-3));print('effects against voice dB: middle',round(float(np.median(dd)),1),'loudest',[(round(i*.5,1),round(float(dd[i]),1)) for i in np.argsort(-dd)[:8]])
sf.write('mix.wav',np.clip(mix,-4,4),SR,subtype='FLOAT');subprocess.run(['ffmpeg','-y','-v','error','-i','mix.wav','-af','acompressor=threshold=-10dB:ratio=2.5:attack=4:release=90,loudnorm=I=-14.5:TP=-1.3:LRA=9,aresample=48000','final.wav'],check=True);print('length',round(END,2),len(z))

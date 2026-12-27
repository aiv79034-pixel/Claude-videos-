# Repaints the Rocketbox uniforms: our own four-colour camouflage in flat shapes, with the garment's seams kept as ink lines.
from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter as G, grey_closing
R='rb/';H=lambda c:np.array([int(c[i:i+2],16)/255 for i in(1,3,5)]);CAMO=['#8f9a5e','#6d7a46','#4f5a37','#c2b27c']
def camo(n,s,seed):
    r=np.random.default_rng(seed);f=lambda sg:(lambda q:(q-q.mean())/q.std())(G(r.standard_normal((n,n)),(sg*.72,sg*1.25),mode='wrap'));o=np.ones((n,n,3))*H(CAMO[0])
    for c,t,sg in((CAMO[1],.25,s),(CAMO[3],1.05,s*.8),(CAMO[2],.95,s*.85)):
        m=np.clip((f(sg)-t)*22+.5,0,1);o=o*(1-m[...,None])+m[...,None]*H(c)
    return o
def paint(src,dst,skin,seed,s=17,dark=.15):
    a=np.asarray(Image.open(R+src).convert('RGB').resize((2048,2048),Image.LANCZOS)).astype(float)/255;l=a@[.3,.59,.11];sat=(a.max(-1)-a.min(-1))/(a.max(-1)+1e-3);r,b=a[...,0],a[...,2]
    o=camo(2048,s*2,seed);sm=G(l,3.4);bh=grey_closing(sm,size=(29,29))-sm
    cand=np.clip((bh-.10)*9,0,1);run=np.maximum(G(cand,(40,1.6)),G(cand,(1.6,40)));seam=np.clip((run-.34)*8,0,1)*cand
    big=G(l,40);sh=np.clip((big-np.median(big[big>.12]))*1.5,-.26,.14);sh=np.round(sh*9)/9;o*=(1+G(sh,3))[...,None];o*=(1-.66*np.clip(seam*1.6,0,1))[...,None]
    def put(m,c,k):
        nonlocal o
        d=np.clip(G(l,2.4)/(G(l,28)+.02),.6,1.2);d=np.round(d*8)/8;o=o*(1-m[...,None])+m[...,None]*H(c)*(1-k+k*d)[...,None]
    rb=G(r-b,8);sk=np.clip((rb-.17)*10,0,1)*np.clip((G(sat,8)-.26)*9,0,1);tan=np.clip((rb-.085)*22,0,1)*(1-sk)*np.clip((G(l,10)-.40)*9,0,1);dk=np.clip((dark-G(l,18))*18,0,1)*(l<.3)
    put(tan,'#c7a26c',.75);put(G(dk,1),'#34343d',.5);put(sk,skin,.12);Image.fromarray((np.clip(o,0,1)*255).astype('uint8')).save(R+dst)
paint('sm022_body_color_acu.png','ta_body_color.png','#f0c09a',3,dark=.08);paint('sm004_body_color_acu.png','tb_body_color.png','#b97f55',5,dark=.10);paint('sm004_equipment_color_acu.png','tb_equipment_color.png','#b97f55',9,14,dark=.17);paint('sm004_helmet_color_acu.png','tb_helmet_color.png','#b97f55',11,20,dark=.13);Image.fromarray((camo(512,17,21)*255).astype('uint8')).save(R+'camo.png')

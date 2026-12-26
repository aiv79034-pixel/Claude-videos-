exec(open('tools/routes/geo.py').read().split("def seq(line)")[0])
import numpy as np, heapq
from scipy.ndimage import gaussian_filter1d
from shapely.prepared import prep
def gate(a,b):
    s=g[a].buffer(.012).intersection(g[b].buffer(.012)); s=max(getattr(s,'geoms',[s]),key=lambda p:p.area); m=LineString([cen[a],cen[b]])
    if a=='Russia' and b=='Finland': return (29.6,61.6)
    return m.intersection(s).centroid.coords[0] if m.intersects(s) else nearest_points(s,m)[0].coords[0]
def inside(k,p,q):   # cheapest walk inside country k from p to q, staying away from its borders
    m=main(k); x0,y0,x1,y1=m.bounds; st=max(.02,min(.12,math.sqrt(m.area)/45)); e=m.exterior; P_=prep(m.buffer(st*.6)); key=lambda c:(round((c[0]-x0)/st),round((c[1]-y0)/st)); s,t=key(p),key(q); xy=lambda c:(x0+c[0]*st,y0+c[1]*st); w=min(.5,math.sqrt(m.area)/6)
    memo={}
    def cost(c):
        if c not in memo:
            pt=Point(xy(c)); memo[c]=(1+2.2*max(0,1-e.distance(pt)/w)) if P_.contains(pt) or c in(s,t) else None
        return memo[c]
    D={s:0};pr={};h=[(0,s)]
    while h:
        d,c=heapq.heappop(h)
        if c==t: break
        if d>D[c]: continue
        for dx in(-1,0,1):
            for dy in(-1,0,1):
                if dx or dy:
                    n=(c[0]+dx,c[1]+dy); f=cost(n)
                    if f:
                        nd=d+f*math.hypot(dx*.65,dy)
                        if nd<D.get(n,1e9): D[n]=nd;pr[n]=c;heapq.heappush(h,(nd,n))
    o=[t]
    while o[-1]!=s: o.append(pr[o[-1]])
    return [p]+[xy(c) for c in o[::-1]][1:-1]+[q]
def seqp(pts):
    s=[];ls=LineString(pts);n=int(ls.length/.03)
    for i in range(n+1):
        q=ls.interpolate(i/n,True); c=[k for k in g if g[k].contains(q)]
        if c and (not s or s[-1]!=c[0]): s.append(c[0])
    return s
IT=12
def build(R,sig):
    raw=[];own=[];ga=[gate(a,b) for a,b in zip(R,R[1:])]
    for i,k in enumerate(R):
        p=ga[i-1] if i else cen[k]; q=ga[i] if i<len(ga) else cen[k]
        w=inside(k,p,q); w=w if len(w)>1 else [p,q]; ls=LineString(w); n=max(4,int(ls.length/.05))
        for j in range(n): c=ls.interpolate(j/n,True); raw.append((c.x,c.y)); own.append(i)
    raw.append(q); own.append(len(R)-1); raw=np.array(raw); own=np.array(own)
    best=raw.copy(); f=[gaussian_filter1d(raw,s,axis=0,mode='nearest') for s in (sig,sig/2,sig/4,1)]
    lev=np.zeros(len(raw),int)
    for it in range(IT):
        L=gaussian_filter1d(lev.astype(float),3); lo=np.clip(np.floor(L).astype(int),0,3); fr=(L-lo)[:,None]; F=np.array(f); idx=np.arange(len(raw)); pts=F[lo,idx]*(1-fr)+F[np.minimum(lo+1,3),idx]*fr; pts[0]=raw[0];pts[-1]=raw[-1]
        bad=[]
        for i,(x,y) in enumerate(pts):
            k=[c for c in g if g[c].contains(Point(x,y))]
            if k and R.index(k[0]) not in (own[i]-1,own[i],own[i]+1) if k and k[0] in R else bool(k): bad.append(i)
        s=seqp(pts)
        if s==R: return pts,own,True,s
        # sharpen where a country re-appears
        cnt={}
        for i,(x,y) in enumerate(pts):
            for c in g:
                if g[c].contains(Point(x,y)):
                    if c not in R or R.index(c)!=own[i]: bad.append(i)
                    break
        for i in bad: lev[max(0,i-6):i+7]=np.minimum(3,lev[max(0,i-6):i+7]+1)
    return pts,own,False,s
J=json.load(open('projects/oneeurope/data.json')); J['routes']={}
for nm,R in(('win',W),('fail',FA)):
    pts,own,ok,s=build(R,9); print(nm,'OK' if ok else 'BAD',len(pts)); 
    if not ok:
        from difflib import SequenceMatcher
        print([(o,R[a:b],s[c:d]) for o,a,b,c,d in SequenceMatcher(None,R,s).get_opcodes() if o!='equal'])
    st=[int(np.where(own==i)[0].mean()) for i in range(len(R))]; st[0]=0; st[-1]=len(pts)-1
    J['routes'][nm]={'pts':[[round(float(x),3),round(float(y),3)] for x,y in pts],'codes':[C3[k] for k in R],'mid':st,'enter':[int(np.where(own==i)[0].min()) for i in range(len(R))]}
json.dump(J,open('projects/oneeurope/data.json','w'))

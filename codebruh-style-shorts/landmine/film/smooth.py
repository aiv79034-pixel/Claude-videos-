# evens out the movement: every joint is averaged over a few neighbouring frames, never across a cut
import json,numpy as np,struct
R=[];names=None;cuts=None
for f in ('r1.json','r2.json','r3.json','r4.json'):
    d=json.load(open(f));names=d['names'];cuts=d['cuts'];R+=d['rows']
R.sort(key=lambda r:r[0]);ix=np.array([r[0] for r in R]);N=len(R);W=13+4*len(names)
def sig(n):
    if any(k in n for k in('Thigh','Calf','Foot','Toe')): return 1.0
    if any(k in n for k in('Pelvis',)): return 1.3
    if any(k in n for k in('Clavicle','UpperArm','Forearm','Hand','Finger')): return 2.3
    return 1.9
out=np.zeros((N,2*W),'f4')
for c,(vi,si,pi) in enumerate(((1,3,5),(2,4,6))):
    vis=np.array([r[vi] for r in R]);X=np.array([r[si] for r in R],float);P=np.array([r[pi] for r in R],float)
    br=[0]
    for i in range(1,N):
        cut=any(ix[i-1]/30<k<=ix[i]/30+1e-6 for k in cuts)
        if cut or vis[i]!=vis[i-1] or np.linalg.norm(P[i]-P[i-1])>.30: br.append(i)
    br.append(N);Y=X.copy()
    for a,b in zip(br[:-1],br[1:]):
        if not vis[a] or b-a<4: continue
        Z=X[a:b].copy();n=b-a
        for q in [3]+list(range(13,W,4)):
            for i in range(1,n):
                if np.dot(Z[i,q:q+4],Z[i-1,q:q+4])<0: Z[i,q:q+4]*=-1
        def g(col,s,wt=None):
            t=np.arange(n);r=int(np.ceil(3*s));o=np.zeros((n,col.shape[1]));
            for i in range(n):
                k=np.arange(-r,r+1);w=np.exp(-.5*(k/s)**2);j=i+k
                # at a cut the row is continued straight on, so that the pose there does not change
                lo=j<0;hi=j>=n;v=col[np.clip(j,0,n-1)].copy()
                if lo.any(): v[lo]=2*col[0]-col[np.clip(-j[lo],0,n-1)]
                if hi.any(): v[hi]=2*col[n-1]-col[np.clip(2*(n-1)-j[hi],0,n-1)]
                o[i]=(v*w[:,None]).sum(0)/w.sum()
            return o
        tt=ix[a:b]/30;kick=(tt>.30)&(tt<.95)
        for q,w,s in [(0,3,1.3),(3,4,1.6),(7,3,1.3),(10,3,1.3)]+[(13+4*i,4,sig(m)) for i,m in enumerate(names)]:
            v=g(Z[:,q:q+w],s)
            if c==0 and kick.any() and s<=1.3: v[kick]=Z[kick][:,q:q+w]*.6+v[kick]*.4
            if w==4: v/=np.linalg.norm(v,axis=1,keepdims=True)
            Y[a:b,q:q+w]=v
    out[:,c*W:c*W+W]=Y
open('rig.bin','wb').write(struct.pack('<4i',N,2*W,W,0)+ix.astype('<i4').tobytes()+out.astype('<f4').tobytes());print(N,'frames',len(names),'joints')

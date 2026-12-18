import sys, numpy as np, soundfile as sf
def f0(path):
    x,sr=sf.read(path); x=x if x.ndim==1 else x.mean(1)
    fr=int(sr*0.04); hop=int(sr*0.01); vals=[]
    for i in range(0,len(x)-fr,hop):
        s=x[i:i+fr]
        if np.sqrt((s**2).mean())<0.02: continue
        c=np.correlate(s,s,'full')[fr-1:]; lo,hi=int(sr/400),int(sr/60)
        k=lo+np.argmax(c[lo:hi])
        if c[k]>0.4*c[0]: vals.append(sr/k)
    return np.median(vals), np.percentile(vals,10), np.percentile(vals,90)
for p in sys.argv[1:]: print('%-22s F0 median %5.0f Hz  (p10 %4.0f, p90 %4.0f)' % ((p,)+f0(p)))

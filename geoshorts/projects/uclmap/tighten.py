"""Shortens only the silent parts of the supplied voice (speech itself is untouched)."""
import numpy as np,soundfile as sf
y,sr=sf.read('projects/uclmap/audio/voice_src.wav'); h=int(.01*sr); e=np.array([np.sqrt(np.mean(y[i:i+h]**2)) for i in range(0,len(y)-h,h)]); db=20*np.log10(e+1e-7); th=np.percentile(db,95)-28; q=db<th
out=[];i=0;cut=0;n=len(q);F=int(.006*sr)
runs=[]; a=None
for k in range(n+1):
    if k<n and q[k]: a=k if a is None else a
    elif a is not None: runs.append((a,k)); a=None
pos=0; parts=[]
for a,b in runs:
    L=(b-a)*.01
    if a==0: pos=max(0,(b-4)*h); cut+=pos/sr; continue
    if b>=n-1: continue
    keep=min(L,.19+min(.10,max(0,L-.35)*.14))     # 0.17-0.29 s
    if L-keep>.03: m=int(keep*sr/2); parts.append(y[pos:a*h+m]); pos=b*h-m; cut+=L-keep
parts.append(y[pos:]); o=parts[0]
for p in parts[1:]: f=np.linspace(0,1,F); o=np.r_[o[:-F],o[-F:]*(1-f)+p[:F]*f,p[F:]]
o=o/np.abs(o).max()*.89; sf.write('projects/uclmap/audio/voice_raw.wav',o,sr); print('before',round(len(y)/sr,2),'after',round(len(o)/sr,2),'cut',round(cut,2),'threshold dB',round(th,1))

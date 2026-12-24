import json,sys,numpy as np
for k,rows in json.load(open(sys.argv[1])).items():
    a=np.array(rows);v=np.diff(a[:,1:3],axis=0);sp=np.hypot(*v.T);acc=np.hypot(*np.diff(v,axis=0).T)
    dips=sum(1 for i in range(1,len(sp)-1) if sp[i]<0.6*sp[i-1] and sp[i]<0.6*sp[i+1] and sp[i-1]>3)
    j=int(acc.argmax());print(f'{k:5s} {a[0,0]:.2f}-{a[-1,0]:.2f}s max speed {sp.max():.0f}px/f  jerk {acc.max():.0f}px at {a[j+1,0]:.2f}s  dips {dips}')

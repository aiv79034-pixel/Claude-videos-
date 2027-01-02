import json,numpy as np
J=['Pelvis','Head','L_Hand','R_Hand','L_Elbow','R_Elbow','L_Foot','R_Foot'];D=[]
for a in (0,28,57,85): D+=json.load(open(f'jk_{a}.json'))
D.sort(key=lambda r:r[0]);seen={};
for i,p in D: seen[i]=p
ev=[]
for i in sorted(seen):
    q=[seen.get(i+k) for k in(-1,0,1)]
    if any(x is None for x in q): continue
    q=np.array(q);v1=(q[1]-q[0])*30;v2=(q[2]-q[1])*30
    if np.linalg.norm(v1[0])>7 or np.linalg.norm(v2[0])>7: continue
    acc=np.linalg.norm((v2-v1)*30,axis=1)
    for j,n in enumerate(J):
        lim=55 if 'Foot' in n else 45 if 'Hand' in n else 35 if 'Elbow' in n else 25
        if acc[j]>lim: ev.append((round(i/30,2),n,int(acc[j])))
g={}
for t,n,a in ev: g.setdefault(round(t*2)/2,[]).append((n,a,t))
for k in sorted(g):
    b={}
    for n,a,t in g[k]:
        if a>b.get(n,(0,0))[0]: b[n]=(a,t)
    print(k,' '.join(f'{n}:{a}@{t}' for n,(a,t) in b.items()))

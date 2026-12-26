exec(open('tools/routes/geo2.py').read().split("J=json.load(open('projects/oneeurope")[0])
from ortools.sat.python import cp_model
IT=2
C={k:[x for x in A[k] if x in W] for k in W}; J=json.load(open('projects/oneeurope/data.json')); J['alts']=[]; used=[list(zip(W,W[1:]))]
def solve(end,forb,cap):
    ix={k:i+1 for i,k in enumerate(W)}; m=cp_model.CpModel(); v={(a,b):m.NewBoolVar('') for a in C for b in C[a]}
    m.AddCircuit([(ix[a],ix[b],x) for (a,b),x in v.items()]+[(0,ix['Portugal'],m.NewConstant(1)),(ix[end],0,m.NewConstant(1))])
    for u in forb: m.Add(sum(v[a,b]+v[b,a] for a,b in u)<=cap)
    m.Minimize(sum(int(100*math.hypot((cen[a][0]-cen[b][0])*.62,cen[a][1]-cen[b][1]))*x for (a,b),x in v.items()))
    s=cp_model.CpSolver(); s.parameters.max_time_in_seconds=8
    if s.Solve(m) not in(2,4): return None
    p=['Portugal']
    while p[-1]!=end: p.append(next(b for b in C[p[-1]] if s.Value(v[p[-1],b])))
    return p
for end in ('Sweden','Finland','Norway','Sweden','Finland','Norway'):
    for cap in (24,26,28,30):
        r=solve(end,used,cap)
        if r: break
    if not r: print(end,'none'); continue
    used.append(list(zip(r,r[1:])))
    ok=False
    for sg in (5,):
        try: pts,own,ok,s=build(r,sg)
        except KeyError as e: print(end,'geom'); break
        if ok: print('sigma',sg); break
    if not ok and s!=r:
        from difflib import SequenceMatcher
        print([(o,r[a:b],s[c:d]) for o,a,b,c,d in SequenceMatcher(None,r,s).get_opcodes() if o!='equal'][:3])
    print(end,cap,len(r),ok)
    if len(r)==37 and all(b in A[a] for a,b in zip(r,r[1:])): J['alts'].append([[round(float(x),3),round(float(y),3)] for x,y in pts[::2]])
J['alts']=J['alts'][:4]; json.dump(J,open('projects/oneeurope/data.json','w')); print(len(J['alts']))

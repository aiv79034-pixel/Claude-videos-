import sys,random; src=open('tools/routes/eu.py').read().split("print('islands'")[0]; exec(src)
from ortools.sat.python import cp_model
def longest(A,ends=None,exact=None,timeout=25,must=()):
    N=list(A); ix={k:i+1 for i,k in enumerate(N)}; m=cp_model.CpModel(); arcs=[]; lit={}
    for k in N:
        s=m.NewBoolVar(''); e=m.NewBoolVar(''); sk=m.NewBoolVar(''); lit['s',k]=s; lit['e',k]=e; lit['k',k]=sk
        arcs+=[(0,ix[k],s),(ix[k],0,e),(ix[k],ix[k],sk)]
        for j in A[k]: v=m.NewBoolVar(''); lit[k,j]=v; arcs.append((ix[k],ix[j],v))
    m.AddCircuit(arcs); tot=len(N)-sum(lit['k',k] for k in N); m.Maximize(tot)
    for k in must: m.Add(lit['k',k]==0)
    if ends: m.Add(lit['s',ends[0]]==1); 
    if ends and len(ends)>1: m.Add(lit['e',ends[1]]==1)
    so=cp_model.CpSolver(); so.parameters.max_time_in_seconds=timeout; so.parameters.num_workers=8; r=so.Solve(m)
    if r not in(cp_model.OPTIMAL,cp_model.FEASIBLE): return so.StatusName(r),0,[]
    c=next(k for k in N if so.Value(lit['s',k])); p=[c]
    while not so.Value(lit['e',c]): c=next(j for j in A[c] if so.Value(lit[c,j])); p.append(c)
    return so.StatusName(r),len(p),p
if __name__=='__main__':
    for nm,drop in (('mainland + microstates, no Turkey',{'United Kingdom','Ireland','Turkey','Gibraltar'}),('same + Turkey',{'United Kingdom','Ireland','Gibraltar'}),('no microstates M/SM, no Turkey',{'United Kingdom','Ireland','Turkey','Gibraltar','Monaco','San Marino'})):
        B={k:A[k]-drop for k in A if k not in drop and A[k]-drop}; r=longest(B); print(nm,'total',len(B),r[0],'longest',r[1],'missing',sorted(set(B)-set(r[2]))); print('   ','-'.join(r[2]))
    drop={'United Kingdom','Ireland','Turkey','Gibraltar'}; B={k:A[k]-drop for k in A if k not in drop and A[k]-drop}
    random.seed(1); L=[]
    for _ in range(200000):
        p=[random.choice(list(B))]
        while True:
            o=[n for n in B[p[-1]] if n not in p]
            if not o: break
            p.append(random.choice(o))
        L.append(len(p))
    L.sort(); print('random wander: median',L[100000],'top1%',L[198000],'best',L[-1])
    print('from Portugal',longest(B,('Portugal',))[:2],'from France',longest(B,('France',))[:2],'from Germany',longest(B,('Germany',))[:2])

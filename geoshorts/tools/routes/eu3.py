import sys; exec(open('tools/routes/eu2.py').read().split("if __name__")[0])
drop={'United Kingdom','Ireland','Turkey','Gibraltar'}; B={k:set(A[k])-drop for k in A if k not in drop}; B['Vatican']={'Italy'}; B['Italy'].add('Vatican'); B={k:v for k,v in B.items() if v}
r=longest(B); print('with Vatican: total',len(B),r[0],r[1],'missing',set(B)-set(r[2]))
for d in ('Denmark','Monaco','San Marino','Vatican'): print(' forced to include',d,longest(B,must=(d,),timeout=12)[:2])
C={k:v-{'Denmark','Monaco','San Marino','Vatican'} for k,v in B.items() if k not in('Denmark','Monaco','San Marino','Vatican')}
R=count(C,40); print('ways to get 37:',sum(R.values()) if isinstance(R,dict) else R, dict(R) if isinstance(R,dict) else '')
sw={k:set(v) for k,v in B.items()}; sw['Denmark'].add('Sweden'); sw['Sweden'].add('Denmark'); print('with the Denmark-Sweden bridge',longest(sw,timeout=15)[:2])
F="Germany Austria Czechia Poland Ukraine Romania Bulgaria Greece Albania Montenegro Croatia Slovenia Italy France Spain Portugal".split()
print('fail route',len(F),all(b in B[a] for a,b in zip(F,F[1:])))
W="Portugal Spain Andorra France Luxembourg Belgium Netherlands Germany".split(); 
def ok(p): return all(b in B[a] for a,b in zip(p,p[1:]))
# all winners with a tidy, readable shape: fixed west part, count + pick shortest drawn length
import itertools
cen={k:(G[k].representative_point().x,G[k].representative_point().y) for k in C}; cen['Russia']=(37,56);cen['Norway']=(9.5,61.5);cen['France']=(2.5,46.8)
import math; D=lambda a,b:math.hypot((cen[a][0]-cen[b][0])*.62,cen[a][1]-cen[b][1])
best=[1e9,None]; N=[0]; sys.setrecursionlimit(5000)
def reach(p,left):
    st=[p[-1]];seen={p[-1]}
    while st:
        for y in C[st.pop()]:
            if y in left and y not in seen: seen.add(y);st.append(y)
    return len(seen)==len(left)+1 and sum(1 for x in left if len([y for y in C[x] if y in left or y==p[-1]])<2)<=1
def go(p,left,l):
    if l>=best[0]: return
    if not left: best[:]=[l,list(p)]; return
    for y in sorted((y for y in C[p[-1]] if y in left),key=lambda y:D(p[-1],y)):
        q=left-{y}
        if reach([y],q): go(p+[y],q,l+D(p[-1],y))
go(W,frozenset(C)-set(W),0); print('shortest winner',round(best[0],1),len(best[1]),best[1])

import json,itertools,sys,time
from shapely.geometry import shape
from shapely.strtree import STRtree
sys.setrecursionlimit(9999)
def load(f,key,flt):
    o={}
    for x in json.load(open(f))['features']:
        if flt(x['properties']): o[x['properties'][key]]=shape(x['geometry']).buffer(0)
    return o
def adj(G,tol=.004,mn=.03):
    n=list(G); A={a:set() for a in n}
    for a,b in itertools.combinations(n,2):
        if G[a].distance(G[b])<tol:
            i=G[a].buffer(tol).intersection(G[b].buffer(tol)); 
            if i.area/(2*tol)>mn: A[a].add(b);A[b].add(a)
    return A
C=load('data/ne/ne_10m_admin_0_countries.geojson','ADMIN',lambda p:p['CONTINENT']=='Africa' or p['ADMIN'] in())
A=adj(C); isl=[a for a in A if not A[a]]; A={a:v for a,v in A.items() if v}; print('Africa mainland',len(A),'islands',isl); print('one neighbour:',[(a,list(v)) for a,v in A.items() if len(v)==1]); print('two:',[a for a,v in A.items() if len(v)==2])
json.dump({a:sorted(v) for a,v in A.items()},open('build/africa.json','w'))
S=load('data/ne/ne_10m_admin_1_states_provinces.geojson','name',lambda p:p['adm0_a3']=='USA' and p['name'] not in('Alaska','Hawaii'))
U=adj(S,.004,.02); print('states',len(U),'Nevada',U['Nevada'],'WV',U['West Virginia'],'Kentucky',U['Kentucky']); json.dump({a:sorted(v) for a,v in U.items()},open('build/us.json','w'))
def col(A,k):
    o=sorted(A,key=lambda a:-len(A[a])); c={}
    def f():
        r=[a for a in A if a not in c]
        if not r: return True
        a=min(r,key=lambda a:(k-len({c[b] for b in A[a] if b in c}),-len(A[a])))
        for q in range(k):
            if all(c.get(b)!=q for b in A[a]):
                c[a]=q
                if f(): return True
                del c[a]
            if q not in c.values(): break
        return False
    return f()
print('US 3 colours possible:',col(U,3),' 4:',col(U,4)); print('Africa 3 colours possible:',col(A,3),' 4:',col(A,4))
def ham(A,start,end=None,tmax=20):
    t0=time.time(); N=len(A); vis=set(); path=[]
    def conn(cur):
        r=set(A)-vis; 
        if not r: return True
        s=[next(iter(r))]; seen={s[0]}
        while s:
            for b in A[s.pop()]:
                if b in r and b not in seen: seen.add(b); s.append(b)
        if len(seen)!=len(r): return False
        d=[a for a in r if sum(b in r or b==cur for b in A[a])<=1]; return len(d)<=1
    def f(c):
        if time.time()-t0>tmax: raise TimeoutError
        vis.add(c); path.append(c)
        if len(path)==N and (end is None or c==end): return True
        if conn(c) and c!=end or len(path)==N:
            for b in sorted((b for b in A[c] if b not in vis),key=lambda b:sum(x not in vis for x in A[b])):
                if f(b): return True
        vis.discard(c); path.pop(); return False
    try: return path if f(start) else None
    except TimeoutError: return 'timeout'
for s in ('Gambia','Lesotho'): r=ham(A,s); print('Africa path from',s,':',r if not isinstance(r,list) else (len(r),' > '.join(r)))

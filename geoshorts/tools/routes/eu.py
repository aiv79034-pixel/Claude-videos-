import sys; sys.argv=['x','SA']; exec(open('tools/routes/m2.py').read().split("w=sys.argv[1]")[0])
from collections import Counter
F=json.load(open('data/ne/ne_10m_admin_0_countries.geojson'))['features']; TINY={'Monaco','San Marino','Vatican'}
G={f['properties']['NAME']:shape(f['geometry']).buffer(0) for f in F if f['properties']['CONTINENT']=='Europe' or f['properties']['NAME']=='Turkey'}
from shapely.geometry import box
G={k:v.intersection(box(-25,34,70,72)) for k,v in G.items()}; G={k:v for k,v in G.items() if not v.is_empty}
A={k:set() for k in G}
for a,b in combinations(G,2):
    if G[a].distance(G[b])<.004 and G[a].buffer(.01).intersection(G[b].buffer(.01)).area>.0004: A[a].add(b);A[b].add(a)
print('islands',[k for k in A if not A[k]]); print('dead ends all',{k:list(v)[0] for k,v in A.items() if len(v)==1})
for k in sorted(A): print(' ',k,sorted(A[k]))
def sub(drop): return {k:A[k]-drop for k in A if k not in drop and A[k]-drop}
for nm,drop in (('no Turkey',TINY|{'United Kingdom','Ireland','Turkey'}),('with Turkey',TINY|{'United Kingdom','Ireland'})):
    B=sub(drop); print(nm,len(B)); R=count(B,40); print('  ',dict(R) if isinstance(R,dict) and len(R)<12 else (R if not isinstance(R,dict) else (sum(R.values()),len(R))))
    s=[k for k,v in B.items() if len(v)<=2]; print('  low degree',{k:sorted(B[k]) for k in s})

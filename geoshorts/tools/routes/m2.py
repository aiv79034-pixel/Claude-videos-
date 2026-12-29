import sys,json; sys.path.insert(0,'tools/routes'); from multi import *
def rep(n,A):
    A={k:{x for x in v} for k,v in A.items() if v}; R=count(A,50); d={k:list(v)[0] for k,v in A.items() if len(v)==1}
    if not isinstance(R,dict): print(n,len(A),'dead',d,R); return
    s=defaultdict(int)
    for (a,b),c in R.items(): s[a]+=c;s[b]+=c
    print(n,len(A),'| dead',d,'| paths',sum(R.values()),'| starts',len(s),'| impossible',[k for k in A if k not in s][:40],'| top',sorted(s.items(),key=lambda x:-x[1])[:4],'| rare',sorted(s.items(),key=lambda x:x[1])[:4])
def grouped(cc,field,skip=()):
    G=defaultdict(list)
    for f in S:
        p=f['properties']
        if p['adm0_a3']==cc and p.get(field) and p[field] not in skip: G[p[field]].append(shape(f['geometry']).buffer(0))
    G={k:unary_union(v) for k,v in G.items()}; A={k:set() for k in G}
    for a,b in combinations(G,2):
        if G[a].distance(G[b])<.005 and G[a].buffer(.01).intersection(G[b].buffer(.01)).area/.02>.03: A[a].add(b);A[b].add(a)
    return A
w=sys.argv[1]
if w=='SA':
    B={'BRA':'ARG BOL COL GUF GUY PRY PER SUR URY VEN','ARG':'BOL BRA CHL PRY URY','BOL':'ARG BRA CHL PRY PER','CHL':'ARG BOL PER','COL':'BRA ECU PER VEN','ECU':'COL PER','GUF':'BRA SUR','GUY':'BRA SUR VEN','PRY':'ARG BOL BRA','PER':'BOL BRA CHL COL ECU','SUR':'BRA GUF GUY','URY':'ARG BRA','VEN':'BRA COL GUY'}; rep('SouthAmerica',{k:set(v.split()) for k,v in B.items()})
elif w=='IND28': rep(w,adj('IND',{'Delhi','Chandigarh','Puducherry','Dadra and Nagar Haveli and Daman and Diu','Ladakh','Jammu and Kashmir','Lakshadweep','Andaman and Nicobar'})[0])
elif w in('ITA','FRA','ESP'): rep(w,grouped(w,'region'))
elif w=='AFR':
    F=json.load(open('data/ne/ne_10m_admin_0_countries.geojson'))['features']; G={f['properties']['NAME']:shape(f['geometry']).buffer(.02) for f in F if f['properties']['CONTINENT']=='Africa' and f['properties']['NAME'] not in('Bir Tawil',)}
    A={k:set() for k in G}
    for a,b in combinations(G,2):
        if G[a].intersects(G[b]): A[a].add(b);A[b].add(a)
    for x in A.pop('Somaliland',()):
        A[x].discard('Somaliland')
        if x!='Somalia': A[x].add('Somalia');A['Somalia'].add(x)
    print({k:sorted(v) for k,v in A.items() if len(v) in(1,2)}); rep('Africa',A)
else: rep(w,adj(w)[0])

"""UCL land map: every first-level region of Europe goes to the club with the nearest stadium; every real result moves land.  -> lands.json"""
import json,math; from collections import defaultdict; from shapely.geometry import shape,mapping,Point,box; from shapely.ops import unary_union
P='projects/uclmap/'; C=json.load(open(P+'clubs.json')); M=json.load(open(P+'results.json'))
EU='Albania Andorra Austria Belgium Bulgaria Croatia Cyprus Denmark Estonia Finland France Germany Greece Hungary Iceland Ireland Italy Kosovo Latvia Liechtenstein Lithuania Luxembourg Malta Moldova Monaco Montenegro Netherlands Norway Poland Portugal Romania Slovakia Slovenia Spain Sweden Switzerland Ukraine Turkey Georgia Armenia Azerbaijan Belarus'.split()+['United Kingdom','Republic of Serbia','Macedonia','North Macedonia','Bosnia and Herzegovina','San Marino','Vatican','Northern Cyprus','Czech Republic']
def km(a,b): p=math.radians((a[1]+b[1])/2); return math.hypot((a[0]-b[0])*math.cos(p),a[1]-b[1])*111.2
F=box(-25,33,52,72); lands=defaultdict(list); seen=set(); area=defaultdict(float)
for x in json.load(open('data/ne/ne_10m_admin_1_states_provinces.geojson'))['features']:
    if not x['geometry'] or (x['properties']['admin'] not in EU and x['properties']['name'] not in ('Crimea','Sevastopol')): continue
    seen.add(x['properties']['admin']); g=shape(x['geometry']).buffer(0); 
    for q in getattr(g,'geoms',[g]):
        if not F.contains(q.representative_point()): continue
        c=q.centroid if q.area>.02 else g.centroid; n=min(C,key=lambda k:km((c.x,c.y),C[k][3:5])); lands[n].append(q); area[n]+=q.area*math.cos(math.radians(q.centroid.y))*111.2**2
print('missing countries',[e for e in EU if e not in seen]); T=sorted(C); U={k:unary_union([q.buffer(.004) for q in lands[k]]).buffer(-.004).simplify(.012) for k in T if lands[k]}; tot=sum(area.values()); print('no land',[k for k in T if k not in U]); print({k:round(area[k]/tot*100,1) for k in sorted(T,key=lambda k:-area[k])})
own={k:k for k in T}; log=[]; pc=lambda: {o:round(sum(area[k] for k in T if own[k]==o)/tot*100,1) for o in set(own.values())}
for m in sorted([m for m in M if m['HomeTeamScore'] is not None],key=lambda m:(m['DateUtc'],m['MatchNumber'])):
    h,a,x,y=m['HomeTeam'],m['AwayTeam'],m['HomeTeamScore'],m['AwayTeamScore']
    if x==y: continue
    w,l=(h,a) if x>y else (a,h); g=[k for k in T if own[k]==l]
    if not g: continue
    for k in g: own[k]=w
    p=pc(); log.append(dict(date=m['DateUtc'][:10],round=m['RoundNumber'],w=w,l=l,score=[max(x,y),min(x,y)],took=g,n=sum(v==w for v in own.values()),pct=p[w],left=len(p))); print(log[-1]['date'],w,f'{max(x,y)}-{min(x,y)}',l,'took',len(g),'-> n',log[-1]['n'],p[w],'% left',len(p),sorted(p.items(),key=lambda x:-x[1])[:3])
print('NOW',sorted(pc().items(),key=lambda x:-x[1])); print({o:[k for k in T if own[k]==o] for o in pc()})
json.dump(dict(shapes={k:mapping(U[k]) for k in U},area={k:area[k]/tot for k in T},log=log,own=own),open(P+'lands.json','w'))

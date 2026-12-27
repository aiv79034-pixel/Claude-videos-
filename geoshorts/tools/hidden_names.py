import json,math,collections
from shapely.geometry import shape
from shapely.strtree import STRtree
F=json.load(open('data/ne/ne_10m_admin_0_countries.geojson'))['features']
def area(g):
    t=0
    for q in getattr(g,'geoms',[g]):
        c=list(q.exterior.coords); t+=abs(sum(math.radians(b[0]-a[0])*(2+math.sin(math.radians(a[1]))+math.sin(math.radians(b[1]))) for a,b in zip(c,c[1:]))*6371**2/2)
    return t/1e6
C={}
for f in F:
    p=f['properties']
    if p['TYPE'] in('Sovereign country','Country','Sovereignty') and p['ADM0_A3']==p['SOV_A3'] or p['ADM0_A3'] in('USA','FRA','GBR','CHN','AUS','NZL','NLD','DNK','FIN','ISR','KAZ','CUB'): C[p['NAME_LONG']]=shape(f['geometry'])
FX={'Democratic Republic of the Congo':'Congo DR','Republic of the Congo':'Congo R','The Gambia':'Gambia','Russian Federation':'Russia','Republic of Korea':'South Korea','Dem. Rep. Korea':'North Korea','Lao PDR':'Laos','Brunei Darussalam':'Brunei',"Côte d'Ivoire":'Ivory Coast','Federated States of Micronesia':'Micronesia','Antarctica':None,'Somaliland':None,'Northern Cyprus':None}
A={FX.get(n,n):(area(g),g) for n,g in C.items() if FX.get(n,n)}

A={n:a for n,(a,g) in A.items()}
for o,n in {'Republic of Cabo Verde':'Cabo Verde','Kingdom of eSwatini':'Eswatini'}.items():
    if o in A: A[n]=A.pop(o)
N="Al Stan Ken Ben Chad Sam Eric Philip Mark Toni Liz Mona Leo Jordan George Georgia Ed Dan Ian Jan Tim Dom Dominic Nic Cara Ada Cam Mali Ray Ron Don Rob Bob Tom Jim Joe Max Gary Mary Marin Ann Anna Ana Ali Omar Adam Eva Eve Ivan Lea Lee Kate Sue Sri Nina Rita Mia Tina Gina Lana Maria Iran Ira Art Andor Bel Gus Hal Pat Ted Vera Rosa Rwan Ange Angel Mel Meg Peg Bert Oman Roman Nora Dora Zoe Ali Rom Hugo Igor Olga Vlad Elsa Bill Will Jill Jack Nick Rick Amir Iris Ella Etta Lou Vin Vince Vincent Lucia Kitt Kit Vic Mo Bo Al Kira Mauri Uri Ari Eli".split()
R=[]
for w in dict.fromkeys(N):
    H=[n for n in A if w.lower() in n.lower().replace(' ','')]
    if H: R.append((sum(A[n] for n in H),w,sorted(H,key=lambda n:-A[n])))
for a,w,H in sorted(R,reverse=True): print(f"{a:6.2f}M km2 {len(H):3d} {w}: {', '.join(H[:32])}")
print('Russia',round(A['Russia'],1),'USA in "America"')

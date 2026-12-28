"""lands.json -> web data: mercator rings per land, label point, box, borders of the countries."""
import json,math; from shapely.geometry import shape,box,LineString; from shapely.ops import polylabel
Y=lambda la:math.degrees(math.log(math.tan(math.pi/4+math.radians(la)/2))); D=json.load(open('projects/uclmap/lands.json')); C=json.load(open('projects/uclmap/clubs.json')); O={}
for k,g in D['shapes'].items():
    g=shape(g); P=sorted(getattr(g,'geoms',[g]),key=lambda q:-q.area); from shapely.geometry import Polygon
    big=Polygon([(x,Y(y)) for x,y in P[0].exterior.coords]).buffer(0); big=max(getattr(big,'geoms',[big]),key=lambda q:q.area); c=polylabel(big,.05); rad=big.exterior.distance(c)
    R=[[[round(x,3),round(Y(y),3)] for x,y in r.coords] for q in P if q.area>.0025 for r in [q.exterior,*q.interiors]]; X=[p for r in R for p in r]
    O[k]=dict(r=R,c=[round(c.x,3),round(c.y,3)],rad=round(rad,2),b=[min(p[0] for p in X),min(p[1] for p in X),max(p[0] for p in X),max(p[1] for p in X)],a=round(D['area'][k]*100,2),n=C[k][1],f=C[k][0],st=C[k][2],lo=C[k][3],la=C[k][4],col=C[k][5])
F=box(-28,30,56,72.5); B=[]; seen=set()
for x in json.load(open('data/ne/ne_50m_admin_0_countries.geojson'))['features']:
    g=shape(x['geometry']); 
    if not g.intersects(F): continue
    for q in getattr(g,'geoms',[g]):
        if q.area<.02 or not q.intersects(F): continue
        l=q.exterior.simplify(.02).intersection(F.buffer(2)); 
        for s in getattr(l,'geoms',[l]):
            if s.geom_type=='LineString': B.append([[round(a,2),round(Y(b),2)] for a,b in s.coords])
json.dump(dict(lands=O,log=D['log'],own=D['own'],borders=B),open('projects/uclmap/ucl.json','w'),separators=(',',':')); print(len(O),sum(len(r) for o in O.values() for r in o['r']),'border pts',sum(map(len,B)))

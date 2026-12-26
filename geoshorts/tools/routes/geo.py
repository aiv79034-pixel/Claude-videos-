import sys,json,random,math; exec(open('tools/routes/eu.py').read().split("print('islands'")[0])
from shapely.geometry import Point,LineString,box
from shapely.ops import unary_union,linemerge,nearest_points
from shapely import maximum_inscribed_circle
C3={f['properties']['NAME']:f['properties']['ADM0_A3'] for f in F}
W=['Portugal','Spain','Andorra','France','Luxembourg','Belgium','Netherlands','Germany','Czechia','Poland','Slovakia','Hungary','Austria','Liechtenstein','Switzerland','Italy','Slovenia','Croatia','Bosnia and Herz.','Serbia','Kosovo','Montenegro','Albania','Greece','North Macedonia','Bulgaria','Romania','Moldova','Ukraine','Belarus','Lithuania','Latvia','Estonia','Russia','Finland','Sweden','Norway']
FA=[x.replace("_"," ") for x in "Germany Austria Czechia Poland Ukraine Romania Bulgaria Greece Albania Montenegro Bosnia_and_Herz. Croatia Slovenia Italy France Spain Portugal".split()]
clip=box(-12,34,62,71.5); g={k:G[k].intersection(clip).buffer(0) for k in set(W)|{'Denmark','Monaco','San Marino','Vatican','United Kingdom','Ireland'}}
def main(k): return max(getattr(g[k],'geoms',[g[k]]),key=lambda p:p.area)
cen={}
for k in g:
    c=maximum_inscribed_circle(main(k)) ; q=c.coords[0]; m=main(k).centroid
    cen[k]=(m.x,m.y) if main(k).buffer(-.15).contains(m) else q
cen.update({'Russia':(35.5,57.5),'Norway':(9.6,61.3),'Sweden':(15.2,62.2),'Finland':(26.3,63.2),'Croatia':(16.3,45.6),'Italy':(11.6,44.0),'Austria':(14.2,47.5),'Bosnia and Herz.':(17.8,44.2),'Greece':(21.9,39.6),'Montenegro':(19.2,42.8),'France':(2.6,46.9)})
def seq(line):
    s=[]; L=line.length; n=int(L/.04)
    for i in range(n+1):
        q=line.interpolate(i*L/n); c=[k for k in g if g[k].contains(q)]
        if c and (not s or s[-1]!=c[0]): s.append(c[0])
    return s
def cr(P,n=24):
    o=[]
    for i in range(len(P)-1):
        a,b,c,d=P[max(i-1,0)],P[i],P[i+1],P[min(i+2,len(P)-1)]
        for k in range(n):
            t=k/n;o.append([.5*(2*b[j]+(-a[j]+c[j])*t+(2*a[j]-5*b[j]+4*c[j]-d[j])*t*t+(-a[j]+3*b[j]-3*c[j]+d[j])*t**3) for j in(0,1)])
    return LineString(o+[list(P[-1])])
def gate(a,b,prev=None):
    if b=='Finland' and a=='Russia': return (29.5,61.6)
    s=g[a].buffer(.012).intersection(g[b].buffer(.012)); s=max(getattr(s,'geoms',[s]),key=lambda p:p.area)
    m=LineString([cen[a],cen[b]]); return nearest_points(s,m)[0].coords[0] if not m.intersects(s) else m.intersection(s).centroid.coords[0]
def build(R):
    pts=[('n',R[0],cen[R[0]])]
    for a,b in zip(R,R[1:]): pts+=[('g','',gate(a,b)),('n',b,cen[b])]
    return pts
out={}
for nm,R in(('win',W),('fail',FA)):
    p=build(R); s=seq(cr([q[2] for q in p])); print(nm,'ok' if s==R else 'BAD'); 
    if s!=R: print('  got ',s)
    out[nm]=[[C3[q[1]] if q[1] else '',round(q[2][0],3),round(q[2][1],3)] for q in p]
# colours: 4-colouring
import itertools
names=[k for k in g if k not in('Monaco','San Marino','Vatican')]; col={}
order=sorted(names,key=lambda k:-len(A[k]))
def color(i):
    if i==len(order): return True
    k=order[i]
    for c in random.Random(i).sample(range(4),4):
        if all(col.get(n)!=c for n in A[k]): 
            col[k]=c
            if color(i+1): return True
            del col[k]
    return False
print('4-colour',color(0))
json.dump({'routes':out,'cen':{C3[k]:[round(x,3) for x in v] for k,v in cen.items()},'name':{C3[k]:k for k in g},'col':{C3[k]:c for k,c in col.items()}},open('projects/oneeurope/data.json','w'))
sp={C3[k]:{"country":C3[k],"tol":.012 if g[k].area<8 else .025,"minArea":.03 if k not in('Norway','Greece','Denmark','Croatia','Sweden','Finland','Estonia','United Kingdom','Russia') else .25,"clip":[-12,34,62,71.5]} for k in names}
json.dump(sp,open('projects/oneeurope/flow_shapes.json','w'),indent=1)

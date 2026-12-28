import json,itertools,sys; src=open('tools/map_puzzles.py').read().split("C=load(")[0]; exec(src)
import networkx as nx
G=load('data/ne/ne_50m_admin_0_countries.geojson','ADMIN',lambda p:True)
def full(G,tol=.02,mn=.02):
    n=list(G); t=STRtree([G[a] for a in n]); g=nx.Graph(); g.add_nodes_from(n)
    for i,a in enumerate(n):
        b=G[a].buffer(tol)
        for j in t.query(b):
            if j>i:
                q=b.intersection(G[n[j]].buffer(tol))
                if q.area/(2*tol)>mn: g.add_edge(a,n[j])
    return g
g=full(G); c=max(nx.connected_components(g),key=len); h=g.subgraph(c).copy(); print('Afro-Eurasia',len(h)); 
P=lambda a,b:nx.shortest_path(h,a,b)
for a,b in (('Portugal','China'),('Norway','North Korea'),('Portugal','North Korea'),('Portugal','South Africa'),('France','India'),('Portugal','Vietnam')): p=P(a,b); print(a,b,len(p)-2,'between',p)
d=dict(nx.all_pairs_shortest_path_length(h)); m=max(max(v.values()) for v in d.values()); print('max borders',m,[(a,b) for a in d for b,x in d[a].items() if x==m and a<b][:12])
A={a:set(v) for a,v in json.load(open('build/africa.json')).items()}; af=nx.Graph([(a,b) for a in A for b in A[a] if 'Bir' not in a+b])
for a,b in (('Egypt','South Africa'),('Morocco','South Africa'),('Senegal','Kenya')): print('cut',a,b,nx.minimum_node_cut(af,a,b))
for a,b in (('Portugal','China'),('Germany','China'),('France','Saudi Arabia')):
    try: print('cut',a,b,nx.minimum_node_cut(h,a,b))
    except Exception as e: print(a,b,e)
U=json.load(open('build/us.json')); u=nx.Graph([(a,b) for a in U for b in U[a] if 'Columbia' not in a+b]); print('us one',[a for a in u if u.degree(a)==1],'cutpoints',list(nx.articulation_points(u)),'max nb',sorted(((u.degree(a),a) for a in u),reverse=True)[:3]); print('Canada-Mexico',min((nx.shortest_path(u,a,b) for a in ('Washington','Idaho','Montana','North Dakota','Minnesota','Michigan') for b in ('California','Arizona','New Mexico','Texas')),key=len))

def lines(names,src,step=1.0):   # straight line on the flat (Mercator) map that touches the most areas
    import math,numpy as np
    from shapely.geometry import LineString
    from shapely.ops import transform
    M=lambda x,y,z=None:(x,np.degrees(np.log(np.tan(np.pi/4+np.radians(np.clip(y,-80,80))/2)))); T={a:transform(M,src[a]) for a in names}; B=[t.bounds for t in T.values()]; cx=(min(b[0] for b in B)+max(b[2] for b in B))/2; cy=(min(b[1] for b in B)+max(b[3] for b in B))/2; best=(0,)
    for an in np.arange(0,180,2.0):
        d=(math.cos(math.radians(an)),math.sin(math.radians(an)))
        for off in np.arange(-45,45,step):
            x,y=cx-d[1]*off,cy+d[0]*off; l=LineString([(x-d[0]*90,y-d[1]*90),(x+d[0]*90,y+d[1]*90)]); n=[a for a in T if T[a].intersects(l)]
            if len(n)>best[0]: best=(len(n),round(float(an)),round(float(off),1),n)
    return best
SA=[a for a in G if a in('Argentina','Bolivia','Brazil','Chile','Colombia','Ecuador','Guyana','Paraguay','Peru','Suriname','Uruguay','Venezuela')]; print('SA one line',lines(SA,G))

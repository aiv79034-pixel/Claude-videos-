import json,sys,time; from shapely.geometry import shape; from shapely.ops import unary_union; from itertools import combinations; from collections import defaultdict
S=json.load(open('data/ne/ne_10m_admin_1_states_provinces.geojson'))['features']
def adj(cc,drop=()):
    G=defaultdict(list)
    for f in S:
        p=f['properties']
        if p['adm0_a3']==cc and p['name'] and p['name'] not in drop: G[p['name']].append(shape(f['geometry']).buffer(0))
    G={k:unary_union(v) for k,v in G.items()}; A={k:set() for k in G}; w={}
    for a,b in combinations(G,2):
        if G[a].distance(G[b])<.005:
            L=G[a].buffer(.01).intersection(G[b].buffer(.01)).area/.02; w[a,b]=L
            if L>.03: A[a].add(b);A[b].add(a)
    return A,{k:round(v*111) for k,v in w.items() if v<.25}
def count(A,limit=55):
    """number of Hamiltonian paths per unordered endpoint pair, frontier DP over vertex order (dict of states)"""
    # order vertices by BFS to keep the frontier small
    best=None
    for s in A:
        o=[s];seen={s}
        while len(o)<len(A):
            fr=[v for v in A if v not in seen and A[v]&seen]
            if not fr: return None
            v=min(fr,key=lambda v:(len(A[v]-seen),v)); o.append(v);seen.add(v)
        w=max(sum(1 for v in o[:i] if A[v]-set(o[:i])) for i in range(1,len(o)))
        if best is None or w<best[0]: best=(w,o)
    o=best[1]; pos={v:i for i,v in enumerate(o)}; E=sorted([(max(pos[a],pos[b]),min(pos[a],pos[b])) for a in A for b in A[a] if a<b]); last={}
    for i,(b,a) in enumerate(E): last[a]=i;last[b]=i
    # state: mate tuple for active vertices, endpoints fixed so far. mate[v]=v free; =0-> interior(-1); else other end
    st={((),()):1}; active=[]; t0=time.time()
    for i,(b,a) in enumerate(E):
        new=[v for v in(a,b) if v not in active]; act2=active+new; nxt=defaultdict(int)
        drop=[v for v in act2 if last[v]==i]
        keep=[v for v in act2 if v not in drop]
        for (m,ends),c in st.items():
            M=dict(zip(active,m)); 
            for v in new: M[v]=v
            for use in(0,1):
                N=dict(M); en=ends
                if use:
                    if N[a]==-1 or N[b]==-1 or N[a]==b and a!=b and N[b]==a: continue
                    x,y=N[a],N[b]
                    # a free => becomes end of path; x,y are the far ends (may be ('e',v) fixed)
                    if a!=x: N[a]=-1
                    if b!=y: N[b]=-1
                    def setm(p,q):
                        if isinstance(p,int): N[p]=q
                    # far ends
                    ea=x if x!=a else a; eb=y if y!=b else b
                    if not isinstance(ea,int) and not isinstance(eb,int):
                        # closed final path: valid only if everything else finished
                        if any(v2 not in(a,b) and N[v2]!=-1 for v2 in N) or i<0: continue
                        if max(last.values())!=i and any(u not in N and pos_all for u,pos_all in ((u,1) for u in range(len(o)) if u>max(act2))): continue
                        N[a]=-1;N[b]=-1
                    else: setm(ea,eb); setm(eb,ea)
                ok=True
                for v in drop:
                    q=N[v]
                    if q==-1: continue
                    if len(en)>=2 : ok=False;break
                    if q==v: ok=False;break           # isolated
                    en=tuple(sorted(en+(v,)))
                    if isinstance(q,int): N[q]=('e',v)
                    else:                             # path with both ends fixed: must be the whole thing
                        if any(N[z]!=-1 for z in N if z!=v and z in keep) or max(act2)<len(o)-1: ok=False;break
                if ok: nxt[(tuple(N[v] for v in keep),en)]+=c
        st=nxt; active=keep
        if time.time()-t0>limit: return 'timeout',len(st)
    R=defaultdict(int)
    for (m,en),c in st.items():
        if len(en)==2: R[tuple(sorted(o[v] for v in en))]+=c
    return R
if __name__=='__main__':
    for cc,drop in ((sys.argv[1],set(sys.argv[2:])),):
        A,thin=adj(cc,drop); print(cc,len(A),'dead ends',{k:list(v) for k,v in A.items() if len(v)==1},'islands',[k for k,v in A.items() if not v],'very short borders km',thin)
        A={k:v for k,v in A.items() if v}; R=count(A)
        if isinstance(R,tuple) or R is None: print('  ',R); sys.exit()
        starts=defaultdict(int)
        for (a,b),c in R.items(): starts[a]+=c;starts[b]+=c
        print('  total undirected paths',sum(R.values()),'possible starts',len(starts),'/',len(A),'impossible',[k for k in A if k not in starts]); print('  top',sorted(starts.items(),key=lambda x:-x[1])[:5],'rarest',sorted(starts.items(),key=lambda x:x[1])[:6])

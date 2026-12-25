import random, math, sys, json
W,H=700,1000
def cr(pts,closed=False):
    P=pts[:]
    if closed: P=[P[-1]]+P+[P[0],P[1]]
    else: P=[P[0]]+P+[P[-1]]
    d=f"M{P[1][0]:.1f},{P[1][1]:.1f}"
    for i in range(1,len(P)-2):
        p0,p1,p2,p3=P[i-1],P[i],P[i+1],P[i+2]
        c1=(p1[0]+(p2[0]-p0[0])/6,p1[1]+(p2[1]-p0[1])/6)
        c2=(p2[0]-(p3[0]-p1[0])/6,p2[1]-(p3[1]-p1[1])/6)
        d+=f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d
class S:
    def __init__(s,seed):
        random.seed(seed); s.lines=[]; s.shade=[]; s.dark=[]; s.n=0
    def j(s,pts,a):
        return [(x+random.uniform(-a,a),y+random.uniform(-a,a)) for x,y in pts]
    def L(s,pts,reps=3,jit=3.6,w=2.1,closed=False,over=16):
        for r in range(reps):
            q=s.j(pts,jit)
            if not closed and over and len(q)>1:
                for idx,nb in ((0,1),(-1,-2)):
                    dx=q[idx][0]-q[nb][0]; dy=q[idx][1]-q[nb][1]; l=math.hypot(dx,dy) or 1
                    e=random.uniform(0,over)
                    q[idx]=(q[idx][0]+dx/l*e,q[idx][1]+dy/l*e)
            s.lines.append((cr(q,closed),w*(1 if r==0 else random.uniform(.45,.8))))
    def circ(s,cx,cy,rx,ry=None,a0=0,a1=360,**k):
        ry=ry or rx; n=max(6,int((a1-a0)/30))
        pts=[(cx+rx*math.cos(math.radians(a0+(a1-a0)*i/n)),cy+ry*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
        s.L(pts,**k)
    def P(s,cx,cy,r):
        s.dark.append((cr([(cx+r*math.cos(a/8*6.283),cy+r*math.sin(a/8*6.283)) for a in range(8)],True),0,99,1,(0,0)))
    def G(s,pts,op=0.45):  # graphite shading
        s.shade.append((cr(pts,True),op))
    def D(s,pts,ang=35,gap=4,fill=.8,lo=(.7,1)):
        s.dark.append((cr(pts,True),ang,gap,fill,lo))
    def Hh(s,pts,ang=-60,gap=10):
        s.D(pts,ang,gap,0,(.2,.45))
    def svg(s):
        o=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '''<defs><filter id="gr" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="9" result="b"/>
<feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="3" seed="4" result="t"/>
<feColorMatrix in="t" type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 -1.4 0 0 0 1.25" result="ta"/>
<feComposite in="b" in2="ta" operator="in"/></filter>
<filter id="rough"><feTurbulence type="fractalNoise" baseFrequency="0.6" numOctaves="2" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="3.2"/></filter></defs>''',
        f'<rect width="{W}" height="{H}" fill="#fff"/>']
        for d,op in s.shade: o.append(f'<path d="{d}" fill="#000" opacity="{op}" filter="url(#gr)"/>')
        for i,(d,ang,gap,fl,lo) in enumerate(s.dark):
            o.append(f'<clipPath id="c{i}"><path d="{d}"/></clipPath><g clip-path="url(#c{i})" filter="url(#rough)">')
            o.append(f'<path d="{d}" fill="#111" opacity="{fl}"/>')
            t=math.radians(ang); ux,uy=math.cos(t),math.sin(t)
            for k in range(-1400,1400,gap):
                a=random.uniform(-.06,.06); cx,cy=350-uy*k,500+ux*k; ux2,uy2=math.cos(t+a),math.sin(t+a)
                o.append(f'<line x1="{cx-ux2*1400:.0f}" y1="{cy-uy2*1400:.0f}" x2="{cx+ux2*1400:.0f}" y2="{cy+uy2*1400:.0f}" stroke="#000" stroke-width="{random.uniform(1.2,2.4):.1f}" opacity="{random.uniform(*lo):.2f}"/>')
            o.append('</g>')
        o.append('<g fill="none" stroke="#111" stroke-linecap="round" stroke-linejoin="round" filter="url(#rough)">')
        for d,w in s.lines: o.append(f'<path d="{d}" stroke-width="{w:.2f}"/>')
        o.append('</g></svg>')
        return "\n".join(o)

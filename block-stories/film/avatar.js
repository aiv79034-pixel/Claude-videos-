import * as T from 'three';import {rbox,at,merge,bend,lock,taper,LOD} from './geo.js';import {mat,V} from './core.js';import {outfit} from './outfits.js';import {face,headGeo} from './face.js';import {hair,LEN,strand,onHead,tied} from './hair.js';
const mc={};export const M=(k,c,o)=>mc[k]||(mc[k]=mat(c,o));
const col=(c,o)=>M('c'+c+JSON.stringify(o||''),c,o);
const cl=g=>{const n=new T.BufferGeometry();for(const k of ['position','normal','uv','color'])if(g.attributes[k])n.setAttribute(k,new T.BufferAttribute(g.attributes[k].array.slice(),g.attributes[k].itemSize));n.setIndex(g.index);return n};
// Fingers: palm looks to the inside (-side), thumb in front
const FINGERS=1;
function hand(side,f){if(!FINGERS)return at(rbox(.90,.66,.92,.17,{s:5}),0,-.20,0);if(LOD.q<.3)return at(rbox(.62,.72,.84,.16),0,-.30,0);const L=[],ang=.25+f*1.35;L.push(at(rbox(.60,.50,.84,.16),0,-1.34,0));for(let i=0;i<4;i++){const l=[.34,.38,.37,.30][i],g=at(rbox(.196,l+.24,.44,.085,{ny:7,s:3}),0,-(l+.24)/2+.12,0),d=cl(g);bend(g,d,.17,ang,.26,.1);L.push(at(d,0,-1.52,(1.5-i)*.207,0,-side*Math.PI/2,0))}
 const g=at(rbox(.23,.50,.25,.10,{ny:5,s:3}),0,-.17,0),d=cl(g);bend(g,d,.18,.15+f*.8,.24,.05);L.push(at(d,-side*.08,-1.22,.40,-.42+f*.30,-side*(.35+f*1.05),0));return at(merge(L),0,1.14,0)}
class Limb{constructor(j,band,z0,ty){this.ty=ty;this.tip=new T.Group();this.g=new T.Group();this.L=[];this.j=j;this.b=band;this.z0=z0;this.a=null;this.g.add(this.tip)}
 add(m,src){const dst=cl(src),x=new T.Mesh(dst,m);x.castShadow=x.receiveShadow=true;x.frustumCulled=false;this.g.add(x);const e={src,dst,x};this.L.push(e);this.a=null;return e}
 set(a){this.a=a;for(const e of this.L)bend(e.src,e.dst,this.j,a,this.b,a<0?-this.z0:this.z0);const z=a<0?-this.z0:this.z0,q=a||1e-5,R=this.b/q,s0=this.j-this.b/2,cs=Math.cos(q),sn=Math.sin(q),ex=this.ty-s0-this.b;this.tip.position.set(0,-s0-R*sn-ex*cs-z*sn,z+R*(1-cs)+ex*sn-z*cs);this.ta=-a;this.tip.rotation.x=-a}}
export const slabs=(w,h,d,n,r,o={})=>{const L=[],k=h/n;for(let i=0;i<n;i++)L.push(at(rbox(w,k*1.12,d,r,{ry:k*.42,...o}),0,h/2-k*(i+.5),0));return merge(L)};
export function avatar(o){const g=new T.Group(),A={g,o},skin=col(o.skin,{roughness:.5,emissive:new T.Color(o.skin),emissiveIntensity:.13}),mesh=(p,m,geo)=>{const x=new T.Mesh(geo,m);x.castShadow=x.receiveShadow=true;p.add(x);return x};A.mesh=mesh;
 A.skinM=skin;const hips=A.hips=new T.Group();g.add(hips);const waist=A.waist=new T.Group();waist.position.y=.12;hips.add(waist);const neck=A.neck=new T.Group();neck.position.y=1.92;waist.add(neck);const head=A.head=new T.Group();head.position.y=.68;neck.add(head);
 const sh=col(o.shirt),pt=col(o.pants,{roughness:.62}),so=col(o.shoe||'#2a2320');
 // hips and torso
 if(!o.wear)mesh(hips,pt,at(rbox(1.96,.44,1.0,.12),0,.06,0));if(o.wear)Object.assign(o,{torso:1,sleeve:'none',legs:1});if(!o.torso){mesh(waist,sh,at(rbox(2.0,1.86,1.04,.13),0,.93,0));mesh(waist,o.trim?col(o.trim):sh,at(rbox(2.05,.20,1.09,.08),0,.10,0));if(o.collar)mesh(waist,col(o.collar),at(rbox(1.62,.24,1.16,.11),0,1.86,0));if(o.belt){mesh(hips,col('#6a3f22'),at(rbox(2.02,.2,1.06,.05),0,.16,0));mesh(hips,col('#e0ad2c',{metalness:.7,roughness:.3}),at(rbox(.3,.26,.1,.04),0,.16,.54))}
  if(o.buttons)for(let i=0;i<4;i++)mesh(waist,col(o.buttons),at(rbox(.13,.13,.08,.04),0,1.55-i*.36,.53));if(o.brace)for(const s of [-1,1]){mesh(waist,col(o.brace),at(rbox(.2,1.9,1.12,.05),s*.55,.93,0));mesh(waist,col('#e0ad2c',{metalness:.7,roughness:.3}),at(rbox(.24,.14,.08,.03),s*.55,.32,.57))}if(o.zip)mesh(waist,col(o.zip),at(rbox(.07,1.7,.05,.02),0,.95,.525))}
 // arms
 A.arm={};A.leg={};for(const [k,s] of [['l',1],['r',-1]]){const L=new Limb(.58,.50,.18,1.14);L.g.position.set(s*1.49,1.40,0);L.g.rotation.order='ZXY';waist.add(L.g);A.arm[k]=L;
  if(o.sleeve!=='none'){const len=o.short?.95:1.62;L.add(sh,at(rbox(.96,len,.98,.15,{ny:o.short?6:14}),0,.44-len/2,0));if(o.short)L.add(skin,at(rbox(.84,1.0,.86,.14,{ny:10}),0,-.72,0));else L.add(o.trim?col(o.trim):sh,at(rbox(1.0,.18,1.02,.07),0,-1.08,0))}
  const hs=[];const h0=hand(s,.2);for(let i=0;i<=10;i++)hs.push(hand(s,i/10));L.hand=mesh(L.tip,o.glove?col(o.glove):skin,hs[2]);L.hand.scale.set(.88,.90,.88);L.fist=v=>{L.hand.geometry=hs[Math.round(Math.max(0,Math.min(1,v))*10)]};
  const G=new Limb(.80,.56,.2,1.40);G.g.position.set(s*.495,0,0);G.g.rotation.order='ZXY';hips.add(G.g);A.leg[k]=G;if(!o.legs){G.add(pt,at(rbox(.975,1.58,1.0,.13,{ny:14}),0,-.73,0));mesh(G.tip,so,at(rbox(1.0,.44,1.22,.14),0,-.26,.09));mesh(G.tip,col(o.sole||'#f2efe8'),at(rbox(1.03,.14,1.27,.05),0,-.53,.09))}}
 // head
 const f=A.face=face({skin:o.skin,...o.face});const hm=new T.MeshStandardMaterial({map:f.tex,roughness:.48,envMapIntensity:.55,emissive:0xffffff,emissiveMap:f.tex,emissiveIntensity:.13});mesh(head,hm,headGeo(LOD.q));if(o.hair)HAIR[o.hair](A,o);if(o.hat)HAT[o.hat](A,o);if(o.beard)beard(A,o);if(o.build)o.build(A,o);if(o.wear)outfit(A,o.wear.kind,o.wear);
 A.pose=(p={})=>{const e=(q,a=[0,0,0])=>q.rotation.set(...a);hips.position.set(0,2+(p.y||0),0);e(hips,p.hip);e(waist,p.waist);e(neck,p.neck);for(const [k,s] of [['l',1],['r',-1]]){const a=p[k]||[0,.06,0,.12],q=A.arm[k];q.fist(a[4]??.25);q.g.rotation.set(-a[0],s*a[2],s*a[1]);q.set(a[3]);q.tip.rotation.set(q.ta+(a[5]||0),a[7]||0,s*(a[6]||0));const l=p['L'+k]||[0,0,0],w=A.leg[k];w.g.rotation.set(-l[0],0,s*l[1]);w.set(-l[2]);w.tip.rotation.set(l[3]==null?l[0]:w.ta+l[3],0,l[3]==null?-s*l[1]:0)}f.draw(p.mood||o.mood||'smile',p.look,p.blink||0);if(A.anim)A.anim(p.t||0,p)};
 A.pose();return A}
// height of the hips so that the lower foot stands on the ground, for given thigh and knee angles
export const stand=(...L)=>Math.max(...L.map(([a,k])=>Math.max(.80*Math.cos(a)+.60*Math.cos(a-k)+.60,k>1.1?.80*Math.cos(a)+.52:0)))-2;
const HC=c=>col(c,{roughness:.6,flatShading:false});
const HM=()=>M('hairV','#ffffff',{vertexColors:true,roughness:.5,envMapIntensity:.6});
const dk=(c,k)=>'#'+new T.Color(c).multiplyScalar(k).getHexString(),H1=(o,x)=>hair({c0:dk(o.hc,.72),c1:dk(o.hc,1.25),seed:(o.seed||1)*131+7,...x});
const tie=(A,o,x)=>{A.mesh(A.head,HM(),tied({c0:dk(o.hc,.78),c1:dk(o.hc,1.22),seed:(o.seed||1)*17+5,...x}));for(const t of x.ties){const g=new T.TorusGeometry(x.end==='bun'?.15:.115,.05,10,22);if(x.end==='bun')g.rotateX(Math.PI/2);else if(x.ties.length>1)g.rotateY(Math.PI/2);A.mesh(A.head,col(o.tieC||'#ffffff',{roughness:.6}),at(g,t[0]+(x.ties.length>1?Math.sign(t[0])*.05:0),t[1]+(x.end==='bun'?.02:0),t[2]-(x.end!=='bun'&&x.ties.length<2?.06:0)))}};
const HAIR={
 short(A,o){A.mesh(A.head,HM(),H1(o,{len:LEN.short,n:28,layers:4,w:.115,flick:.03,puff:.03,loose:5,comb:.30,step:.05,jag:.09,twist:.14}))},
 fringe(A,o){A.mesh(A.head,HM(),H1(o,{len:LEN.fringe,n:30,layers:4,w:.115,flick:.03,puff:.03,loose:5,comb:.22,step:.045,jag:.10}))},
 long(A,o){A.mesh(A.head,HM(),H1(o,{len:LEN.long,n:32,layers:4,w:.125,flick:.03,puff:.03,part:.14,comb:-.12,step:.03,jag:.08,loose:4,seg:11}))},
 spiky(A,o){A.mesh(A.head,HM(),H1(o,{len:LEN.short,n:22,layers:5,w:.13,flick:.10,puff:.05,loose:16,step:.09,jag:.12,lift:.10,twist:.3}))},
 curtain(A,o){A.mesh(A.head,HM(),H1(o,{len:LEN.curtain,n:32,layers:4,w:.11,puff:.03,flick:.03,part:.08,open:.24,step:.025,jag:.08,loose:3}))},
 bob(A,o){A.mesh(A.head,HM(),H1(o,{len:p=>{const a=Math.abs(p>Math.PI?6.2832-p:p);return a<.8?.12:-.52},n:32,layers:3,w:.12,puff:.04,flick:-.04,step:.015,jag:.04,loose:2}))},
 curly(A,o){const L=[],n=LOD.q<.3?34:150,c=new T.Color(o.hc);for(let i=0;i<n;i++){const y=1-i/n*1.05,r=Math.sqrt(Math.max(0,1-y*y)),a=i*2.39996,z=Math.cos(a)*r;if(z>.45&&y<.42)continue;const g=new T.IcosahedronGeometry((LOD.q<.3?.25:.15)+.04*((i*7)%5)/5,LOD.q<.3?0:1);const q=onHead(new T.Vector3(Math.sin(a)*r,Math.max(-.25,y)*.95+.12,z).normalize(),1.06);g.translate(q.x,q.y,q.z);const k=.8+.45*((i*13)%7)/7;g.setAttribute('color',new T.Float32BufferAttribute(Array.from({length:g.attributes.position.count},()=>[c.r*k,c.g*k,c.b*k]).flat(),3));L.push(g)}A.mesh(A.head,HM(),merge(L))},
 pony(A,o){tie(A,o,{ties:[[0,.36,-.66]],tail:1.45})},
 pigtails(A,o){tie(A,o,{ties:[[.62,.14,-.22],[-.62,.14,-.22]],tail:1.25})},
 bun(A,o){tie(A,o,{ties:[[0,.70,-.20]],end:'bun'})},
 sides(A,o){A.mesh(A.head,HM(),(()=>{const L=[],n=LOD.q<.3?12:34;for(let l=0;l<3;l++)for(let i=0;i<n;i++){const a=1.02+(i+.5*(l%2))/n*(6.2832-2.04),y0=.30-l*.10,y1=-.10-l*.13-.05*((i*7)%3),P=[0,.35,.7,1].map(u=>{const y=y0+(y1-y0)*u;return onHead(new T.Vector3(Math.sin(a),0,Math.cos(a)),1.035+.03*Math.sin(u*3)+(2-l)*.012).setY(y)});L.push(strand(P,LOD.q<.3?.18:.085,.05,dk(o.hc,.82),dk(o.hc,1.05),.9+.12*((i*5)%3)/3,6))}return merge(L)})())}};
const HAT={
 beret(A,o){A.mesh(A.head,HC(o.htc),merge([at(rbox(1.62,.40,1.60,.19,{s:5}),.04,.74,-.04,-.05,0,-.06),at(rbox(1.36,.20,1.32,.09),0,.52,0),at(rbox(1.1,.10,.42,.05),0,.50,.72,.18)]))},
 beanie(A,o){A.mesh(A.head,HC(o.htc),merge([at(rbox(1.42,.80,1.38,.38,{s:6}),0,.60,-.02),at(rbox(1.50,.30,1.46,.13),0,.34,-.02)]));A.mesh(A.head,HC('#ffffff'),at(rbox(.36,.36,.36,.17),0,1.10,0))},
 straw(A,o){const m=HC('#e3b75c');A.mesh(A.head,m,merge([at(new T.CylinderGeometry(.70,.74,.5,28),0,.72,0),at(new T.CylinderGeometry(1.24,1.28,.08,36),0,.50,0)]));A.mesh(A.head,HC(o.htc),at(new T.CylinderGeometry(.752,.765,.16,28),0,.62,0))},
 cap(A,o){A.mesh(A.head,HC(o.htc),merge([at(rbox(1.42,.66,1.38,.32,{s:6}),0,.54,-.02),at(rbox(1.2,.10,.66,.05),0,.32,.86,.10)]))}};
function beard(A,o){const L=[],lo=LOD.q<.3,n=lo?11:30,c=o.bc||'#e9e6e0',V=(x,y,z)=>new T.Vector3(x,y,z);
 for(let l=0;l<3;l++)for(let i=0;i<n;i++){const t=((i+.5*(l%2))/(n-1)-.5)*2,a=t*1.75,f=Math.cos(a*.9),m=Math.max(0,1-Math.abs(t)*2.6),top=-.12-.44*Math.pow(Math.max(0,Math.cos(a*1.05)),.7)-l*.045,end=-.50-.46*Math.pow(Math.max(0,f),1.5)+l*.07-.05*((i*7)%4)/4,out=1.05+.04*(2-l);
  const b=onHead(V(Math.sin(a),0,Math.cos(a)),out),P=[0,.33,.66,1].map(u=>{const y=top+(end-top)*u,k=y<-.5?1-.42*Math.pow((-.5-y)/.5,1.3):1;return V(b.x*k,y,b.z*(k*.35+.65)+.05*Math.sin(u*3.1)*Math.max(0,f))});L.push(strand(P,lo?.17:.085,.06,dk(c,.86),dk(c,1.06),.90+.13*((i*5)%4)/4,7))}
 for(const s of [-1,1])for(let k=0;k<(lo?1:4);k++)L.push(strand([V(s*.01,-.315-k*.018,.635),V(s*.13,-.325-k*.022,.655),V(s*.25,-.375-k*.02,.625),V(s*(.36-.02*k),-.47-.012*k,.57)],.052,.05,dk(c,.92),dk(c,1.08),.95+.04*k,7));A.mesh(A.head,HM(),merge(L))}

function strandB(a,b,o){const v=(r,y,q)=>new T.Vector3(r*Math.cos(q),y,-.24+r*Math.sin(q));return strand([v(.10,.66,a),v(.34,.84,a+.2),v(.36,1.04,(a+b)/2),v(.18,1.22,b),v(.02,1.24,b)],.13,.07,dk(o.hc,.75),dk(o.hc,1.25),1,8)}
export {HAIR,HAT,HM,Limb};

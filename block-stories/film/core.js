// Picture engine: every frame is the mean of N renders, each with its own point on the lens, moment of the shutter, point on the sun and direction of the sky.
import * as T from 'three';
T.ShaderChunk.lights_fragment_maps=T.ShaderChunk.lights_fragment_maps.replace('iblIrradiance += getIBLIrradiance( geometryNormal );','');
// soft look-up: taps on a disc turned by a different angle at each pixel; the radius comes from the light
T.ShaderChunk.shadowmap_pars_fragment=T.ShaderChunk.shadowmap_pars_fragment.replace('float getShadow(','float gN(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}\n float getShadow(').replace(/shadow = texture2DCompare\( shadowMap, shadowCoord\.xy, shadowCoord\.z \);/,'float an=gN(gl_FragCoord.xy)*6.2832;vec2 tx=shadowRadius/shadowMapSize;shadow=0.;for(int i=0;i<4;i++){float q=an+float(i)*2.399963;float rr=sqrt((float(i)+.5)/4.);shadow+=texture2DCompare(shadowMap,shadowCoord.xy+vec2(cos(q),sin(q))*rr*tx,shadowCoord.z)*.25;}');
export const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
export const E={seed:{value:0},W:1080,H:1920};
const FS=(fs,u)=>new T.ShaderMaterial({uniforms:u,vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:fs,depthTest:false,depthWrite:false});
export function start(el,ss=1){
 const W=Math.round(1080*ss),H=Math.round(1920*ss),r=E.r=new T.WebGLRenderer({preserveDrawingBuffer:true});r.setSize(1080,1920,false);el.append(r.domElement);r.shadowMap.enabled=true;r.shadowMap.type=T.BasicShadowMap;r.shadowMap.autoUpdate=true;r.autoClear=true;
 E.w=W;E.h=H;const FW=1080,FH=1920;E.s=new T.Scene();E.cam=new T.PerspectiveCamera(40,W/H,.05,6000);
 const o={type:T.HalfFloatType,minFilter:T.LinearFilter,magFilter:T.LinearFilter};E.a=new T.WebGLRenderTarget(W,H,o);E.sum=new T.WebGLRenderTarget(FW,FH,{...o,type:T.FloatType,depthBuffer:false});
 const q=x=>new T.WebGLRenderTarget(Math.ceil(W/x),Math.ceil(H/x),{...o,depthBuffer:false});E.b1=q(4);E.b2=q(4);
 const L=(sz)=>{const l=new T.DirectionalLight(0xffffff,1);l.castShadow=true;l.shadow.mapSize.set(sz,sz);l.shadow.bias=-.0004;l.shadow.normalBias=.02;E.s.add(l,l.target);return l};
 E.sun=L(2048);E.sky=L(1024);E.hemi=new T.HemisphereLight(0xffffff,0xffffff,1);E.s.add(E.hemi);
 E.q=new T.Mesh(new T.PlaneGeometry(2,2));E.q.frustumCulled=false;E.oc=new T.OrthographicCamera(-1,1,1,-1,0,1);
 E.add=FS('varying vec2 v;uniform sampler2D a;uniform float k;uniform vec2 o,px;void main(){vec2 u=v+o;vec3 c=texture2D(a,u).rgb*1.5-.125*(texture2D(a,u+vec2(px.x,0.)).rgb+texture2D(a,u-vec2(px.x,0.)).rgb+texture2D(a,u+vec2(0.,px.y)).rgb+texture2D(a,u-vec2(0.,px.y)).rgb);gl_FragColor=vec4(clamp(c,0.,24.)*k,1.);}',{a:{value:null},k:{value:1},o:{value:new T.Vector2()},px:{value:new T.Vector2(1/W,1/H)}});E.add.blending=T.CustomBlending;E.add.blendSrc=T.OneFactor;E.add.blendDst=T.OneFactor;E.add.transparent=true;
 E.blur=FS('varying vec2 v;uniform sampler2D a;uniform vec2 d;uniform float hi;void main(){vec3 s=vec3(0.);float w=0.;for(int i=-9;i<=9;i++){float g=exp(-float(i*i)/28.);vec3 c=texture2D(a,v+d*float(i)).rgb;if(hi>.5)c=max(c-1.05,0.);s+=c*g;w+=g;}gl_FragColor=vec4(s/w,1.);}',{a:{value:null},d:{value:new T.Vector2()},hi:{value:0}});
 E.post=FS(`varying vec2 v;uniform sampler2D a,b;uniform float ex,sat,con,bl,vig;uniform vec3 tint,lift;
 vec3 film(vec3 x){x*=.72;vec3 y=(x*(2.51*x+.03))/(x*(2.43*x+.59)+.14);return clamp(y,0.,1.);}
 float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
 void main(){vec3 c=texture2D(a,v).rgb+texture2D(b,v).rgb*bl;c*=ex*tint;float l=dot(c,vec3(.2126,.7152,.0722));vec3 f=film(c);vec3 g=c/max(l,1e-4)*film(vec3(l));c=mix(f,min(g,vec3(1.)),.25);
 c=pow(c,vec3(1./2.2));c=mix(vec3(dot(c,vec3(.3,.59,.11))),c,sat);c=(c-.5)*con+.5+lift*(1.-c);vec2 q=v-.5;c*=1.-vig*dot(q,q);c+=(h(gl_FragCoord.xy)-.5)/255.;gl_FragColor=vec4(c,1.);}`,{a:{value:null},b:{value:null},ex:{value:1},sat:{value:1.1},con:{value:1.05},bl:{value:.35},vig:{value:.18},tint:{value:new T.Vector3(1,1,1)},lift:{value:new T.Vector3(0,0,0)}});
 look({});return E}
// look: sun direction and colours; r is the reach of the shadows around the point looked at
export const K={};
export function look(o){Object.assign(K,{sun:[-.5,.75,.55],sunC:[1,.93,.80],sunI:3.1,skyC:[.62,.80,1.0],skyI:2.2,gnd:[.88,.84,.78],gndI:.72,r:9,soft:.03,skyFocus:null},o)}
const HL=(i,b)=>{let f=1,r=0;while(i>0){f/=b;r+=f*(i%b);i=Math.floor(i/b)}return r};
const quad=(m,to)=>{E.q.material=m;E.r.setRenderTarget(to);E.r.render(E.q,E.oc)};
export function frame(t,pose,N=16,shutter=.5){
 const {r,cam}=E;r.toneMapping=T.NoToneMapping;r.setRenderTarget(E.sum);r.setClearColor(0,1);r.clear();const dt=shutter/30;
 for(let i=0;i<N;i++){const a=HL(i+1,2),b=HL(i+1,3),c=HL(i+1,5),d=HL(i+1,7),tm=(i+.5)/N;
  const c0=pose(t+(tm-.5)*dt)||{},{p,l,fov=35,roll=0,ap=0,fd}=c0;
  const P=V(...p),Q=V(...l),fw=Q.clone().sub(P),dist=fd||fw.length();fw.normalize();cam.fov=fov;cam.near=c0.near||.08;cam.far=c0.far||4000;cam.position.copy(P);cam.up.set(0,1,0);cam.lookAt(Q);if(roll)cam.rotateZ(roll);
  cam.setViewOffset(E.w,E.h,a-.5,b-.5,E.w,E.h);cam.updateProjectionMatrix();
  if(ap){const rr=Math.sqrt(c)*ap,th=d*6.2832,x=rr*Math.cos(th),y=rr*Math.sin(th);cam.translateX(x);cam.translateY(y);const h=Math.tan(fov*Math.PI/360),e=cam.projectionMatrix.elements;e[8]-=x/(dist*h*cam.aspect);e[9]-=y/(dist*h);cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert()}
  const F=K.focus?V(...K.focus):Q,R=K.r,S=V(...K.sun).normalize();
  const tg=Math.abs(S.y)<.95?V(0,1,0):V(1,0,0),u=tg.clone().cross(S).normalize(),w=S.clone().cross(u),sr=K.soft*Math.sqrt(HL(i+1,3)),st=HL(i+1,5)*6.2832,sd=S.clone().addScaledVector(u,sr*Math.cos(st)).addScaledVector(w,sr*Math.sin(st)).normalize();
  const el=Math.sqrt((i+.5)/N)*.95,ph=HL(i+1,2)*6.2832+i*2.39996,kd=V(el*Math.cos(ph),Math.sqrt(1-el*el),el*Math.sin(ph));
  for(const [L,D,I,C,rad] of [[E.sun,sd,K.sunI,K.sunC,R],[E.sky,kd,K.skyI/Math.max(kd.y,.12)*Math.min(1,kd.y*1.6+.2)*.72,K.skyC,R*(K.skyR||1)]]){L.position.copy(F).addScaledVector(D,rad*6);L.target.position.copy(F);L.target.updateMatrixWorld();L.color.setRGB(...C);L.intensity=I;const k=L.shadow.camera;if(k.right!==rad){k.left=k.bottom=-rad;k.right=k.top=rad;k.near=rad*.5;k.far=rad*14;k.updateProjectionMatrix();L.shadow.normalBias=rad*.0035;L.shadow.radius=L===E.sun?2.2:7}}
  E.hemi.color.setRGB(...K.skyC);E.hemi.groundColor.setRGB(...K.gnd);E.hemi.intensity=K.gndI;
  E.seed.value=i;r.setRenderTarget(E.a);r.setClearColor(0,1);r.render(E.s,cam);
  r.autoClear=false;E.add.uniforms.a.value=E.a.texture;E.add.uniforms.k.value=1/N;E.add.uniforms.o.value.set(-(a-.5)/E.w,(b-.5)/E.h);quad(E.add,E.sum);r.autoClear=true}
 const B=E.blur.uniforms;B.a.value=E.sum.texture;B.hi.value=1;B.d.value.set(2.2/E.b1.width,0);quad(E.blur,E.b1);B.hi.value=0;B.a.value=E.b1.texture;B.d.value.set(0,2.2/E.b1.height);quad(E.blur,E.b2);
 if(E.cine){const q=E.quarter||(E.quarter=[0,1].map(()=>new T.WebGLRenderTarget(68,120,{type:T.HalfFloatType,minFilter:T.LinearFilter,magFilter:T.LinearFilter,depthBuffer:false})));B.hi.value=0;B.a.value=E.sum.texture;B.d.value.set(1/135,0);quad(E.blur,q[0]);B.a.value=q[0].texture;B.d.value.set(0,1/240);quad(E.blur,q[1]);const c=E.cine.uniforms;c.a.value=E.sum.texture;c.b.value=E.b2.texture;c.c.value=q[1].texture;c.ex.value=K.cex||1;quad(E.cine,null);return}
 const U=E.post.uniforms;U.a.value=E.sum.texture;U.b.value=E.b2.texture;for(const k of ['ex','sat','con','bl','vig'])if(K[k]!=null)U[k].value=K[k];if(K.tint)U.tint.value.set(...K.tint);if(K.lift)U.lift.value.set(...K.lift);quad(E.post,null)}
export const mat=(c,o={})=>new T.MeshStandardMaterial({color:new T.Color(c),roughness:.52,metalness:0,envMapIntensity:.55,...o});
// Reflections: a small picture of the sky
export function envFrom(skyMesh){const s=new T.Scene(),m=skyMesh.clone();s.add(m);const p=new T.PMREMGenerator(E.r),e=p.fromScene(s,0,.1,6000);E.s.environment=e.texture;p.dispose()}

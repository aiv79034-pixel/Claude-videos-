import * as THREE from 'three';import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';import {rig,retarget} from './retarget.js';import {clone} from 'three/examples/jsm/utils/SkeletonUtils.js';
const L=new GLTFLoader();const V=(...a)=>new THREE.Vector3(...a);
export async function make(W,H){
 const r=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});r.setSize(W,H,false);r.shadowMap.enabled=true;r.shadowMap.type=THREE.PCFSoftShadowMap;r.toneMapping=THREE.ACESFilmicToneMapping;
 const biz=await L.loadAsync('biz.glb'),desk=await L.loadAsync('desk.glb'),cool=await L.loadAsync('cool.glb'),ant=await L.loadAsync('ant.glb');
 const fix=o=>o.traverse(q=>{if(q.isMesh){q.frustumCulled=false;q.castShadow=q.receiveShadow=true}});fix(biz.scene);fix(desk.scene);fix(cool.scene);
 const clips=Object.fromEntries(biz.animations.map(a=>[a.name.replace('Rig|',''),a]));
 const person=(clip,t,statue)=>{const g=new THREE.Group(),o=clone(biz.scene);g.add(o);const mx=new THREE.AnimationMixer(o);const a=mx.clipAction(clips[clip]);a.play();
   if(statue)o.traverse(q=>{if(q.isMesh)q.material=statue});g.userData={set:x=>mx.setTime(x%clips[clip].duration),o};mx.setTime(t);return g};
 // ---------- room
 const room=new THREE.Scene();room.background=new THREE.Color(0x020203);
 const wallM=new THREE.MeshStandardMaterial({color:0x9a9a9e,roughness:.9});
 const floor=new THREE.Mesh(new THREE.PlaneGeometry(14,14),new THREE.MeshStandardMaterial({color:0x2a2a2c,roughness:.55}));floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;room.add(floor);
 const back=new THREE.Mesh(new THREE.PlaneGeometry(14,5),wallM);back.position.set(0,2.5,-2.3);back.receiveShadow=true;room.add(back);
 const side=back.clone();side.rotation.y=Math.PI/2;side.position.set(-3.2,2.5,3);room.add(side);
 for(let i=0;i<46;i++){const s=new THREE.Mesh(new THREE.BoxGeometry(.1,3.1,.03),wallM);s.position.set(-1.9+i*.115,1.95,-2.2);s.rotation.y=.55;s.castShadow=s.receiveShadow=true;room.add(s)}
 const db=new THREE.Box3().setFromObject(desk.scene);const dg=new THREE.Group();desk.scene.position.sub(V((db.min.x+db.max.x)/2,db.min.y,(db.min.z+db.max.z)/2));dg.add(desk.scene);room.add(dg);
 // split the chair from the desk set, make the desk a real height, then fit chair and man to each other
 let chM;dg.traverse(q=>{if(q.isMesh&&/^Chair/.test(q.name))chM=q});dg.updateMatrixWorld(true);const cg=chM.geometry.clone().applyMatrix4(chM.matrixWorld);chM.visible=false;dg.scale.setScalar(.8);
 const chair=new THREE.Mesh(cg.translate(0,0,-.71),chM.material);chair.castShadow=chair.receiveShadow=true;const chG=new THREE.Group();chG.add(chair);room.add(chG);
 const mocap=new THREE.AnimationMixer(ant.scene);mocap.clipAction(ant.animations[0]).play();const src=rig(ant.scene,'cc');
 const mkMan=(o,kind,dark)=>{const g=new THREE.Group();g.add(o);room.add(g);o.traverse(q=>{if(q.isMesh){q.material=q.material.clone();q.material.color.multiplyScalar(dark);if(q.material.roughness!==undefined)q.material.roughness=Math.max(q.material.roughness,.62)}});return {g,rig:rig(o,kind)}};
 const men={suit:mkMan(clone(biz.scene),'bz',.5),hood:mkMan(cool.scene,'mx',.8)};const man=men.hood.g;
 const front=new THREE.Mesh(new THREE.PlaneGeometry(14,5),wallM);front.rotation.y=Math.PI;front.position.set(0,2.5,2.9);front.receiveShadow=true;room.add(front);const right=new THREE.Mesh(new THREE.PlaneGeometry(14,5),wallM);right.rotation.y=-Math.PI/2;right.position.set(3.4,2.5,0);room.add(right);
 const wd=new THREE.MeshStandardMaterial({color:0x4a4038,roughness:.8});for(let k=0;k<3;k++){const sh=new THREE.Mesh(new THREE.BoxGeometry(2.6,.05,.32),wd);sh.position.set(.9,.95+k*.52,2.7);sh.castShadow=sh.receiveShadow=true;room.add(sh);let x=-.35;for(let i=0;i<22;i++){const w=.04+((i*37+k*11)%7)*.012,h=.24+((i*53+k*7)%9)*.017;if((i*7+k)%9>1){const b=new THREE.Mesh(new THREE.BoxGeometry(w,h,.2),new THREE.MeshStandardMaterial({color:[0x7a7a80,0x55555c,0x9a948a,0x3c3c44][(i+k)%4],roughness:.9}));b.position.set(x+w/2,.975+k*.52+h/2,2.7);b.castShadow=b.receiveShadow=true;room.add(b)}x+=w+.022}}
 const back2=new THREE.PointLight(0xffffff,5,7,1.3);back2.position.set(-1.6,2.3,1.6);room.add(back2);
 const key=new THREE.SpotLight(0xffffff,60,14,.75,.6,1.4);key.position.set(2.6,3.4,2.4);key.target.position.set(0,.9,-.4);key.castShadow=true;key.shadow.mapSize.set(1024,1024);key.shadow.bias=-.0004;key.shadow.normalBias=.02;room.add(key,key.target);
 const wash=new THREE.PointLight(0xffffff,14,9,1.4);wash.position.set(-1.6,2.6,-1);room.add(wash);
 const scr=new THREE.PointLight(0xdfe9ff,3,3,1.6);room.add(scr);const amb=new THREE.HemisphereLight(0xffffff,0x111111,.12);room.add(amb);
 // ---------- void with statues + rim shader
 const rim={uC:{value:new THREE.Color(0xff2b1f)},uK:{value:new THREE.Color(0x0a0a0d)},uP:{value:2.2}};
 const voidS=new THREE.Scene();voidS.background=new THREE.Color(0x030305);
 const mk=(c)=>{const m=new THREE.MeshStandardMaterial({color:0x101014,roughness:.6});const u={uC:{value:new THREE.Color(c)},uI:{value:1}};m.onBeforeCompile=s=>{Object.assign(s.uniforms,u);s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nuniform vec3 uC;uniform float uI;').replace('#include <opaque_fragment>','float fr=pow(1.-abs(dot(normalize(normal),normalize(vViewPosition))),2.6);outgoingLight+=uC*fr*2.2*uI;\n#include <opaque_fragment>')};m.userData=u;return m};
 const mA=mk(0xff2a1c),mB=mk(0xff2a1c);const a=person('idle',.3,mA),b=person('idle',1.6,mB);a.position.x=-.42;b.position.x=.42;a.rotation.y=.12;b.rotation.y=-.12;voidS.add(a,b);
 const crowd=[];for(let i=0;i<14;i++){const p=person('walk',i*.37,mk(0xc9d6ff));p.position.set((i%5-2)*1.15+(i*7%3-1)*.25,0,-1.5-Math.floor(i/5)*1.4);voidS.add(p);crowd.push(p)}
 const vl=new THREE.DirectionalLight(0xffffff,.35);vl.position.set(0,3,3);voidS.add(vl);
 const cam=new THREE.PerspectiveCamera(30,W/H,.05,60);

 const rtO={type:THREE.HalfFloatType,colorSpace:THREE.LinearSRGBColorSpace},one=new THREE.WebGLRenderTarget(W,H,rtO),acc=new THREE.WebGLRenderTarget(W,H,{...rtO,depthBuffer:false});
 const qs=new THREE.Scene(),qc=new THREE.OrthographicCamera(-1,1,1,-1,0,1),vs='varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}';
 const addM=new THREE.ShaderMaterial({uniforms:{t:{value:null},k:{value:1}},vertexShader:vs,fragmentShader:'varying vec2 v;uniform sampler2D t;uniform float k;void main(){gl_FragColor=vec4(min(texture2D(t,v).rgb,vec3(12.))*k,1.);}',blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.OneFactor,blendEquation:THREE.AddEquation,depthTest:false,depthWrite:false});
 const outM=new THREE.ShaderMaterial({uniforms:{t:{value:null}},vertexShader:vs,fragmentShader:`varying vec2 v;uniform sampler2D t;vec3 aces(vec3 x){mat3 a=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777),b=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602);x=a*x/.6;x=(x*(x+.0245786)-.000090537)/(x*(.983729*x+.4329510)+.238081);return clamp(b*x,0.,1.);}void main(){vec3 c=aces(texture2D(t,v).rgb);gl_FragColor=vec4(pow(c,vec3(1./2.2)),1.);}`,depthTest:false,depthWrite:false});
 const quad=new THREE.Mesh(new THREE.PlaneGeometry(2,2),addM);quad.frustumCulled=false;qs.add(quad);
 // soft light from the whole ceiling, one shadowed direction per pass
 const dome=new THREE.DirectionalLight(0xffffff,.5);dome.castShadow=true;dome.shadow.mapSize.set(1024,1024);Object.assign(dome.shadow.camera,{left:-2.4,right:2.4,top:2.4,bottom:-2.4,near:.1,far:8});dome.shadow.bias=-.0008;dome.shadow.normalBias=.02;room.add(dome,dome.target);
 r.capabilities.getMaxAnisotropy&&[dg,man,chair].forEach(g=>g.traverse(q=>{if(q.isMesh){const m=q.material;['map','normalMap','roughnessMap'].forEach(k=>{if(m[k])m[k].anisotropy=4});if('envMapIntensity' in m)m.envMapIntensity=.35}}));
 return {dome,men,mocap,src,retarget,r,THREE,V,room,voidS,man,chair,chG,back2,dg,key,wash,scr,amb,mA,mB,a,b,crowd,cam,el:r.domElement,bb:db,
  shoot(sc,p,t,fov,o={}){const n=window.PASSES||(sc===room?12:4),ap=o.ap??(sc===room?.0085:.007),fd=o.fd??V(...p).distanceTo(V(...t));
   // many cheap passes, each with a moved lens, a moved key light and one light from the dome; the average is soft like a ray tracer
   cam.fov=fov;cam.updateProjectionMatrix();const dir=V(...t).sub(V(...p)).normalize(),rt=V().crossVectors(dir,V(0,1,0)).normalize(),up=V().crossVectors(rt,dir),F=V(...p).addScaledVector(dir,fd);const kp=key.position.clone();
   r.toneMapping=THREE.NoToneMapping;r.setRenderTarget(acc);r.setClearColor(0,1);r.clear();r.autoClear=false;
   for(let i=0;i<n;i++){const a=i*2.399963,q=Math.sqrt((i+.5)/n);cam.position.set(...p).addScaledVector(rt,Math.cos(a)*q*ap).addScaledVector(up,Math.sin(a)*q*ap);cam.up.set(0,1,0);cam.lookAt(F);cam.setViewOffset(W,H,(i*.618)%1-.5,(i*.7548)%1-.5,W,H);
    if(sc===room){key.position.copy(kp).add(V(Math.cos(a*1.7)*q*.34,Math.sin(a*2.3)*.2,Math.sin(a*1.7)*q*.34));const z=.12+.85*((i*.618+.3)%1),an=i*2.399963+1,s=Math.sqrt(1-z*z);dome.position.set(Math.cos(an)*s*3,z*3.2,Math.sin(an)*s*2.4);dome.target.position.set(.2,.6,.3)}
    r.setRenderTarget(one);r.autoClear=true;r.render(sc,cam);r.autoClear=false;addM.uniforms.k.value=1/n;addM.uniforms.t.value=one.texture;quad.material=addM;r.setRenderTarget(acc);r.render(qs,qc)}
   cam.clearViewOffset();key.position.copy(kp);r.setRenderTarget(null);r.toneMapping=THREE.NoToneMapping;outM.uniforms.t.value=acc.texture;quad.material=outM;r.autoClear=true;r.render(qs,qc)}}
}

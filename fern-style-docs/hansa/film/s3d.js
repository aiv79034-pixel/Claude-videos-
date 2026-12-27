import * as THREE from 'three';import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';import {clone} from 'three/examples/jsm/utils/SkeletonUtils.js';
const L=new GLTFLoader();const V=(...a)=>new THREE.Vector3(...a);
export async function make(W,H){
 const r=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});r.setSize(W,H,false);r.shadowMap.enabled=true;r.shadowMap.type=THREE.PCFSoftShadowMap;r.toneMapping=THREE.ACESFilmicToneMapping;
 const biz=await L.loadAsync('biz.glb'),desk=await L.loadAsync('desk.glb');
 const fix=o=>o.traverse(q=>{if(q.isMesh){q.frustumCulled=false;q.castShadow=q.receiveShadow=true}});fix(biz.scene);fix(desk.scene);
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
 const man=person('sitting_idle',1);room.add(man);man.traverse(q=>{if(q.isMesh){q.material=q.material.clone();q.material.color.multiplyScalar(.5);q.material.roughness=.85}});
 const front=new THREE.Mesh(new THREE.PlaneGeometry(14,5),wallM);front.rotation.y=Math.PI;front.position.set(0,2.5,2.9);front.receiveShadow=true;room.add(front);const right=new THREE.Mesh(new THREE.PlaneGeometry(14,5),wallM);right.rotation.y=-Math.PI/2;right.position.set(3.4,2.5,0);room.add(right);
 const wd=new THREE.MeshStandardMaterial({color:0x4a4038,roughness:.8});for(let k=0;k<3;k++){const sh=new THREE.Mesh(new THREE.BoxGeometry(2.6,.05,.32),wd);sh.position.set(.9,.95+k*.52,2.7);sh.castShadow=sh.receiveShadow=true;room.add(sh);let x=-.35;for(let i=0;i<22;i++){const w=.04+((i*37+k*11)%7)*.012,h=.24+((i*53+k*7)%9)*.017;if((i*7+k)%9>1){const b=new THREE.Mesh(new THREE.BoxGeometry(w,h,.2),new THREE.MeshStandardMaterial({color:[0x7a7a80,0x55555c,0x9a948a,0x3c3c44][(i+k)%4],roughness:.9}));b.position.set(x+w/2,.975+k*.52+h/2,2.7);b.castShadow=b.receiveShadow=true;room.add(b)}x+=w+.022}}
 const back2=new THREE.PointLight(0xffffff,5,7,1.3);back2.position.set(-1.6,2.3,1.6);room.add(back2);
 const key=new THREE.SpotLight(0xffffff,60,14,.75,.6,1.4);key.position.set(2.6,3.4,2.4);key.target.position.set(0,.9,-.4);key.castShadow=true;key.shadow.mapSize.set(2048,2048);key.shadow.bias=-.0004;key.shadow.normalBias=.02;room.add(key,key.target);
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
 return {r,THREE,V,room,voidS,man,back2,dg,key,wash,scr,amb,mA,mB,a,b,crowd,cam,el:r.domElement,bb:db,
  shoot(sc,p,t,fov,roll=0){cam.fov=fov;cam.updateProjectionMatrix();cam.position.set(...p);cam.lookAt(...t);cam.rotateZ(roll);r.render(sc,cam)}}
}

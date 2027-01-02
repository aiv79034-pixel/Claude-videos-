import * as THREE from 'three';
const V=(...a)=>new THREE.Vector3(...a),Q=()=>new THREE.Quaternion();
// name patterns: [source (Character Creator skeleton), Mixamo style, "Business Man" rig]
const MAP=[['Hip','Hips','Hips','Waist','Spine','Spine'],['Waist','Spine','Spine','Spine01','Spine1','Spine_1'],['Spine01','Spine1','Spine_1','Spine02','Spine2','Chest'],['Spine02','Spine2','Chest','NeckTwist01','Neck','Neck'],['NeckTwist01','Neck','Neck','Head','Head','Head'],['Head','Head','Head']];
for(const [s,m,b] of [['L','Left','L'],['R','Right','R']]){MAP.push([`${s}_Clavicle`,`${m}Shoulder`,`Clavicle_${b}`,`${s}_Upperarm`,`${m}Arm`,`Upper_Arm_${b}`],[`${s}_Upperarm`,`${m}Arm`,`Upper_Arm_${b}`,`${s}_Forearm`,`${m}ForeArm`,`Lower_Arm_${b}`],[`${s}_Forearm`,`${m}ForeArm`,`Lower_Arm_${b}`,`${s}_Hand`,`${m}Hand`,`Hand_${b}`],[`${s}_Hand`,`${m}Hand`,`Hand_${b}`,`${s}_Mid1`,`${m}HandMiddle1`,`Middle_${b}`],[`${s}_Thigh`,`${m}UpLeg`,`Upper_Leg_${b}`,`${s}_Calf`,`${m}Leg`,`Lower_Leg_${b}`],[`${s}_Calf`,`${m}Leg`,`Lower_Leg_${b}`,`${s}_Foot`,`${m}Foot`,`Foot_${b}`],[`${s}_Foot`,`${m}Foot`,`Foot_${b}`,`${s}_ToeBase`,`${m}ToeBase`,`Toes_${b}`]);
 for(const [c,x,bz] of [['Thumb','Thumb','Thumb'],['Index','Index','Index'],['Mid','Middle','Middle'],['Ring','Ring','Ring'],['Pinky','Pinky','Pinky']])for(let i=1;i<=3;i++){const f=(n,k)=>k===1?`${n}_${b}`:`${n}_${k-1}_${b}`;MAP.push([`${s}_${c}${i}`,`${m}Hand${x}${i}`,f(bz,i),i<3?`${s}_${c}${i+1}`:null,`${m}Hand${x}${i+1}`,i<3?f(bz,i+1):null])}}
export function rig(root,kind){const B=new Map(),bind=new Map();root.updateMatrixWorld(true);
 const clean=n=>n.replace(/^mixamorig/,'').replace(/^CC_Base_/,'').replace(/_0\d+$|_\d{2,3}$/,'');const cl2=n=>kind==='mx'?clean(n).replace(/_\d+$/,''):clean(n);const bad=new Set();
 root.traverse(q=>{if(q.isSkinnedMesh)q.skeleton.bones.forEach((b,i)=>{const n=cl2(b.name),I=q.skeleton.boneInverses[i];if(!B.has(n)){B.set(n,b);if(Math.abs(I.determinant())<1e-9||(I.elements[12]===0&&I.elements[13]===0&&I.elements[14]===0&&n!=='_rootJoint'))bad.add(n);bind.set(n,I.clone().invert())}})});
 // bones that carry no skin have no usable bind matrix in the file: rebuild it from their twist child
 for(const n of bad){const t=[n+'Twist01',n+'Twist02'].find(x=>bind.has(x)&&!bad.has(x));if(t){const c=B.get(t);c.updateMatrix();bind.set(n,bind.get(t).clone().multiply(c.matrix.clone().invert()))}}
 const cc=kind==='cc',mx=kind==='mx',hip=cc?'Hip':'Hips',L=cc?'L_Thigh':mx?'LeftUpLeg':'Upper_Leg_L',R=cc?'R_Thigh':mx?'RightUpLeg':'Upper_Leg_R';
 for(const n of [hip,L,R,'Head'])if(!bind.get(n))throw new Error(kind+' missing bone '+n+' in '+[...bind.keys()].slice(0,30));
 const p=n=>V().setFromMatrixPosition(bind.get(n));const up=p('Head').sub(p(hip)).normalize(),lx=p(L).sub(p(R)).normalize(),fz=V().crossVectors(lx,up).normalize();lx.crossVectors(up,fz).normalize();
 const fix=Q().setFromRotationMatrix(new THREE.Matrix4().makeBasis(lx,up,fz)).invert();
 const bq=new Map(),bp=new Map(),rest=new Map();for(const [n,m] of bind){const q=Q(),a=V(),s=V();m.decompose(a,q,s);bq.set(n,fix.clone().multiply(q));bp.set(n,a.applyQuaternion(fix));rest.set(n,B.get(n).quaternion.clone())}
 return {root,B,bq,bp,rest,kind,fix,k:cc?0:mx?1:2}}
const wq=(b)=>b.getWorldQuaternion(Q()),wp=b=>b.getWorldPosition(V());
export function retarget(src,dst,o){
 const yaw=Q().setFromAxisAngle(V(0,1,0),o.yaw),setW=(b,q)=>{b.parent.updateWorldMatrix(true,false);b.quaternion.copy(wq(b.parent).invert().multiply(q));b.updateMatrixWorld(true)};
 for(const [n,q] of dst.rest)dst.B.get(n)?.quaternion.copy(q);dst.root.updateMatrixWorld(true);
 const pose=m=>{const sn=m[src.k],a=src.B.get(sn),b=dst.B.get(m[dst.k]);if(!a||!b)return null;const d=wq(a).multiply(src.bq.get(sn).clone().invert()),al=Q(),sc=m[3+src.k],tc=m[3+dst.k];
  if(sc&&tc&&src.bp.get(sc)&&dst.bp.get(tc)&&!/^Hip|Waist|Spine|Neck/.test(m[0]))al.setFromUnitVectors(dst.bp.get(tc).clone().sub(dst.bp.get(m[dst.k])).normalize(),src.bp.get(sc).clone().sub(src.bp.get(sn)).normalize());
  return [b,yaw.clone().multiply(d).multiply(al).multiply(dst.bq.get(m[dst.k]))]};
 const hq=new Map();
 for(const m of MAP){const r=pose(m);if(!r)continue;setW(...r);if(/_Hand$/.test(m[0]))hq.set(m[0],r[1]);if(m[0]==='Hip'){r[0].position.copy(o.hip.clone().applyMatrix4(r[0].parent.matrixWorld.clone().invert()));r[0].updateMatrixWorld(true)}}
 if(o.free)return;
 const mp=(x,a,b)=>x.clone().sub(a).multiplyScalar(o.scale).applyQuaternion(yaw).add(b);
 const sh=wp(src.B.get('Head')),th=wp(dst.B.get('Head'));
 for(const [s,ix] of [['L',['LeftArm','Upper_Arm_L','LeftForeArm','Lower_Arm_L','LeftHand','Hand_L']],['R',['RightArm','Upper_Arm_R','RightForeArm','Lower_Arm_R','RightHand','Hand_R']]]){const j=dst.k-1,U=dst.B.get(ix[j]),F=dst.B.get(ix[2+j]),H=dst.B.get(ix[4+j]);const ws=wp(src.B.get(`${s}_Hand`));
  const dk=ws.distanceTo(o.skb),dh=ws.distanceTo(sh),near=THREE.MathUtils.smoothstep(dh/(dk+dh),.35,.62);const W=mp(ws,sh,th).lerp(mp(ws,o.skb,o.kb),near);W.y=Math.max(W.y,o.kb.y+.035);
  const A=wp(U),E=wp(F),l1=A.distanceTo(E),l2=E.distanceTo(wp(H));const n=W.clone().sub(A);const D=Math.min(n.length(),(l1+l2)*.995);n.normalize();const x=(l1*l1-l2*l2+D*D)/(2*D),h=Math.sqrt(Math.max(0,l1*l1-x*x));
  const es=mp(wp(src.B.get(`${s}_Forearm`)),wp(src.B.get(`${s}_Upperarm`)),A).sub(A);const pole=es.addScaledVector(n,-es.dot(n)).normalize();const E2=A.clone().addScaledVector(n,x).addScaledVector(pole,h),W2=A.clone().addScaledVector(n,D);
  const aim=(b,c,to)=>{const a=wp(b),r=Q().setFromUnitVectors(wp(c).sub(a).normalize(),to.clone().sub(a).normalize());setW(b,r.multiply(wq(b)))};aim(U,F,E2);aim(F,H,W2);setW(H,hq.get(`${s}_Hand`));
  for(const m of MAP)if(m[0].startsWith(s+'_')&&/Thumb|Index|Mid|Ring|Pinky/.test(m[0])){const r=pose(m);if(r)setW(...r)}}
}

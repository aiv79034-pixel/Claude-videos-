import {engine,THREE,V} from './toon.js';import {actor,LOOKS} from './actor.js';import {yard} from './yard.js';import {village} from './village.js';
window.init=async()=>{const E=await engine(1500,1350,1.5);document.body.appendChild(E.el);yard(E);village(E);const A=[];let i=0;for(const k of ['flannel','denim','dark']){const a=await actor(E,...LOOKS[k]);a.g.position.set(-.95+.95*i,0,.5);a.g.rotation.y=.2-.15*i;a.g.updateMatrixWorld(true);a.pose({idle:[1,1.2+i*1.7]},i===1?{grip:1}:{});A.push(a);i++}
window.dbg=[...A[0].allB].filter(([n])=>/LeftHand/.test(n)).map(([n,b])=>n.slice(8)+':'+A[0].wp(b).toArray().map(v=>v.toFixed(3))).join(' ');
window.sh=(p,t,f)=>{E.cam.fov=f;E.cam.updateProjectionMatrix();E.cam.position.set(...p);E.cam.lookAt(...t);E.render()};return dbg};

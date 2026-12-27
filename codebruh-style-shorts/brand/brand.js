import {THREE,V,engine,rnd} from './toon.js';import {tvTown,planet,sign,lines,street} from './logos.js';
const Q=new URLSearchParams(location.search),mode=Q.get('m')||'logo';
const [W,H]={logo:[1024,1024],banner:[2560,1440]}[mode];
const FONT='"Bagel Fat One"';
// lettering: wobbling letters with a dark outline and a solid side
function word(x,cx,cy,w,{fill='#fff1d2',side='#c93b2c',line='#231a33',tvf='#fff1d2',tvb='#e8503a',depth=.09}={}){const T='itswobble',f=100;x.save();x.font=`${f}px ${FONT}`;x.textBaseline='middle';x.lineJoin='round';const ws=[...T].map(c=>x.measureText(c).width),tw=x.measureText('tv').width,tot=ws.reduce((a,b)=>a+b,0)+22+tw+40,k=w/tot;x.translate(cx,cy);x.scale(k,k);x.translate(-tot/2,0);
 const each=f2=>{let X=0;[...T].forEach((c,i)=>{x.save();x.translate(X+ws[i]/2,Math.sin(i*1.05+.4)*11);x.rotate(Math.sin(i*1.05+1.6)*.12);f2(c,-ws[i]/2);x.restore();X+=ws[i]});return X};
 const D=f*depth,bx=()=>{const X=tot-tw-40;x.save();x.translate(X+(tw+40)/2,4);x.rotate(-.07);return [-(tw+40)/2,-52,tw+40,100]};const rr=(b,o,c,lw)=>{x.beginPath();x.roundRect(b[0],b[1]+o,b[2],b[3],26);if(lw){x.strokeStyle=line;x.lineWidth=lw;x.stroke()}x.fillStyle=c;x.fill()};
 for(let d=D;d>=0;d-=1.5){each((c,a)=>{x.strokeStyle=line;x.lineWidth=20;x.strokeText(c,a,d)});const b=bx();rr(b,d,line,20);x.restore()}
 for(let d=D;d>0;d-=1.5){each((c,a)=>{x.fillStyle=side;x.strokeStyle=side;x.lineWidth=4;x.strokeText(c,a,d);x.fillText(c,a,d)});const b=bx();rr(b,d,'#8f2318');x.restore()}
 each((c,a)=>{x.strokeStyle=line;x.lineWidth=5;x.strokeText(c,a,0);x.fillStyle=fill;x.fillText(c,a,0)});const b=bx();rr(b,0,tvb,5);x.fillStyle=tvf;x.fillText('tv',-tw/2,-1);x.restore();x.restore()}
window.init=async()=>{await document.fonts.load('40px "Bagel Fat One"');await document.fonts.load('800 40px Poppins');const R=Math.max(1,Math.round(devicePixelRatio)),E=await engine(W*R,H*R,window.SS||1.2);window.E=E;E.pm.uniforms.lw.value=(window.SS||1.2)*R*2.3;E.el.style.width=W+'px';E.el.style.height=H+'px';document.getElementById('c').append(E.el);const v=mode==='banner'?0:+Q.get('v')||1;const c=E.cam;E.sky.visible=v===0;let g;if(v===0){g=street(E);c.fov=20;c.position.set(0,.75,14);c.lookAt(0,.02,0)}
 if(v)E.S.background=new THREE.Color(['','#2a2350','#231c47','#ffc22e'][v]);
 if(v===1){g=tvTown(E);g.rotation.set(0,-.50,-.045);c.fov=20;c.position.set(0,6.5,13.9);c.lookAt(0,.50,0)}
 if(v===2){g=planet(E);c.fov=20;c.position.set(0,1.2,14.4);c.lookAt(0,.10,0);g.rotation.set(0,-.12,.10);for(let i=0;i<70;i++){const q=E.add(new THREE.SphereGeometry(.012+.022*Math.pow(rnd(i+200),3),8,6),new THREE.MeshBasicMaterial({color:'#fff4d0'}),[(rnd(i)-.5)*9,(rnd(i+80)-.5)*8,-4],[0,0,0],'st');q.castShadow=false;q.userData.noink=true}}
 if(v===3){g=sign(E);g.rotation.set(-.02,-.30,-.05);c.fov=20;c.position.set(0,1.5,11.6);c.lookAt(0,.30,0)}
 c.aspect=W/H;c.updateProjectionMatrix();E.sun.position.set(5,9,9);E.render();
 const cv=document.createElement('canvas'),_=0;cv.width=W*R;cv.height=H*R;cv.style.cssText=`position:absolute;left:0;top:0;width:${W}px;height:${H}px`;document.body.append(cv);const x=cv.getContext('2d');x.scale(R,R);if(v===0){word(x,W/2,H*.445,850);x.font='800 47px Poppins';x.textAlign='center';x.lineJoin='round';x.strokeStyle='#231a33';x.lineWidth=13;const s='How everyday things really work';x.strokeText(s,W/2,H*.548);x.fillStyle='#fff';x.fillText(s,W/2,H*.548)}if(v===2)word(x,W/2,H*.52,W*.80);return Object.keys(E)};

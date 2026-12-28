import * as T from 'three';import {mat} from './core.js';import {wuv} from './world.js';
let sd=5;const R=()=>{sd=(sd*16807)%2147483647;return sd/2147483647};
const cv=f=>{const c=document.createElement('canvas');c.width=c.height=512;f(c.getContext('2d'));const t=new T.CanvasTexture(c);t.wrapS=t.wrapT=T.RepeatWrapping;t.anisotropy=8;return t};
const wrapStroke=(x,f)=>{for(const a of [-512,0,512])for(const b of [-512,0,512]){x.save();x.translate(a,b);f();x.restore()}};
// Folds: soft light and dark strokes; weave: fine crossing threads
const folds=(n,l,vert)=>cv(x=>{x.fillStyle='#808080';x.fillRect(0,0,512,512);for(let i=0;i<n;i++){const px=R()*512,py=R()*512,a=(vert?Math.PI/2:0)+(R()-.5)*1.1,L=l*(.5+R()),w=5+R()*16,up=R()>.5,bx=(R()-.5)*L*.5;wrapStroke(x,()=>{x.translate(px,py);x.rotate(a);const g=x.createLinearGradient(0,-w,0,w);const c=up?'255,255,255':'0,0,0';g.addColorStop(0,`rgba(${c},0)`);g.addColorStop(.5,`rgba(${c},.38)`);g.addColorStop(1,`rgba(${c},0)`);x.fillStyle=g;x.beginPath();x.moveTo(-L/2,0);x.quadraticCurveTo(0,bx*.2-w,L/2,0);x.quadraticCurveTo(0,bx*.2+w,-L/2,0);x.fill()})}});
const weave=cv(x=>{x.fillStyle='#777';x.fillRect(0,0,512,512);for(let i=0;i<128;i++)for(let j=0;j<128;j++){const v=(i+j)%2?150+R()*50:70+R()*50;x.fillStyle=`rgb(${v},${v},${v})`;x.fillRect(i*4,j*4,3.4,3.4)}});
const B={puffer:()=>folds(120,70,1),soft:()=>folds(26,230,1),denim:()=>folds(34,260,0),weave:()=>weave},C={};
export const cloth=(k,c,o={})=>C[k+c+JSON.stringify(o)]||(C[k+c+JSON.stringify(o)]=mat(c,{bumpMap:C['t'+k]||(C['t'+k]=B[k]()),bumpScale:k==='puffer'?3.2:k==='weave'?1.2:k==='denim'?1.6:1.9,roughness:k==='puffer'?.36:.85,envMapIntensity:k==='puffer'?.8:.25,...o}));
export const uvs=(g,s=.45)=>wuv(g,s);

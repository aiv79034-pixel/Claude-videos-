import * as T from 'three';
// Faces are drawn, not modelled. Each mood: brow [height, slant], eye [kind], mouth kind
const M={smirk:[[0,.10],'o','smirk'],smile:[[.01,0],'o','smile'],happy:[[.03,0],'o','open'],grin:[[.02,.02],'o','grin'],worry:[[.03,-.20],'o','wave'],sad:[[.02,-.24],'o','frown'],shock:[[.07,0],'big','small'],scared:[[.06,-.16],'big','scream'],angry:[[-.03,.30],'o','teeth'],calm:[[0,0],'shut','smile'],flat:[[0,0],'half','flat'],talk:[[.02,0],'o','talk'],talk2:[[.02,.04],'o','small'],proud:[[.03,.02],'shut','smirk'],cry:[[.03,-.26],'wet','wave'],doubt:[[.03,.16],'half','flat']};
export const MOODS=Object.keys(M);
export function face(o){const c=document.createElement('canvas');c.width=c.height=768;const x=c.getContext('2d'),t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=4;let last='';
 const draw=(mood='smile',look=[0,0],blink=0)=>{const key=mood+look.map(v=>v.toFixed(2))+blink.toFixed(1);if(key===last)return;last=key;const [br,ey,mo]=M[mood]||M.smile;x.fillStyle=o.skin;x.fillRect(0,0,768,768);const ink='#120d14',S=768;x.lineCap=x.lineJoin='round';
  if(o.blush||mood==='angry'){x.fillStyle=mood==='angry'?'rgba(214,40,30,.55)':'rgba(255,120,120,.28)';if(mood==='angry'){const g=x.createLinearGradient(0,0,0,S);g.addColorStop(0,'rgba(220,40,28,.75)');g.addColorStop(1,'rgba(220,40,28,.25)');x.fillStyle=g;x.fillRect(0,0,S,S)}else for(const s of [-1,1]){x.beginPath();x.ellipse(S/2+s*225,S*.62,52,30,0,0,7);x.fill()}}
  const ew=o.ew||.135,eh=o.eh||44,ey0=S*(o.ey||.47),rx=o.rx||26;
  for(const s of [-1,1]){const cx=S*(.5+s*ew),cy=ey0;x.save();x.translate(cx,cy);
   if(ey==='shut'||blink>.8){x.strokeStyle=ink;x.lineWidth=13;x.beginPath();x.arc(0,-14,34,.35,Math.PI-.35);x.stroke()}
   else if(ey==='big'){x.fillStyle='#fff';x.strokeStyle=ink;x.lineWidth=9;x.beginPath();x.ellipse(0,0,62,66,0,0,7);x.fill();x.stroke();x.fillStyle=ink;x.beginPath();x.ellipse(look[0]*26,look[1]*26,15,17,0,0,7);x.fill()}
   else{const q=(1-blink);x.beginPath();x.ellipse(look[0]*16,look[1]*10,rx,Math.max(5,eh*q),0,0,7);x.fillStyle=ink;x.fill();if(o.iris){x.save();x.clip();const g=x.createLinearGradient(0,-eh,0,eh);g.addColorStop(.35,o.iris+'00');g.addColorStop(1,o.iris);x.fillStyle=g;x.fillRect(-60,-80,120,160);x.restore()}x.fillStyle='#fff';x.beginPath();x.ellipse(look[0]*16-rx*.28,look[1]*10-eh*.42*q,rx*.36,eh*.25*q,0,0,7);x.fill();x.beginPath();x.ellipse(look[0]*16+rx*.32,look[1]*10+eh*.36*q,rx*.17,eh*.12*q,0,0,7);x.fill();if(ey==='half'){x.fillStyle=o.skin;x.fillRect(-60,-90,120,90-eh*.18);x.strokeStyle=ink;x.lineWidth=11;x.beginPath();x.moveTo(-rx-10,-eh*.18);x.lineTo(rx+10,-eh*.18);x.stroke()}
    if(o.lash){x.strokeStyle=ink;x.lineWidth=9;x.beginPath();x.moveTo(s*(rx-2),-eh*.55);x.lineTo(s*(rx+20),-eh*.85);x.stroke()}
    if(ey==='wet'){x.fillStyle='rgba(120,200,255,.9)';x.beginPath();x.ellipse(0,eh+34,13,26,0,0,7);x.fill()}}
   // brow
   const by=-(ey==='big'?98:eh+34)-br[0]*300;x.strokeStyle=o.brow||ink;x.lineWidth=o.bw||15;x.beginPath();const w=44,sl=br[1]*70*-s; if(o.brow!=='none'){x.moveTo(-w,by-s*-1*br[1]*44*1);x.lineTo(-w,by);x.beginPath();const inn=br[1]*46;x.moveTo(-s*w,by+inn);x.quadraticCurveTo(0,by-10,s*w,by-inn);x.stroke()}
   x.restore()}
  // mouth
  const my=S*(o.my||.70);x.save();x.translate(S/2,my);x.strokeStyle=ink;x.lineWidth=13;const open=(w,h,flat)=>{x.beginPath();if(flat){x.moveTo(-w,-h*.35);x.quadraticCurveTo(0,-h*.12,w,-h*.35);x.quadraticCurveTo(w*.8,h,0,h);x.quadraticCurveTo(-w*.8,h,-w,-h*.35)}else x.ellipse(0,0,w,h,0,0,7);x.fillStyle='#5b0f16';x.fill();x.save();x.clip();x.fillStyle='#e2473f';x.beginPath();x.ellipse(0,h*.95,w*.75,h*.6,0,0,7);x.fill();if(w>50){x.fillStyle='#fff';x.fillRect(-w,-h*1.0,2*w,h*(flat?.95:.42))}x.restore();x.lineWidth=11;x.stroke()};
  if(mo==='smirk'){x.beginPath();x.moveTo(-54,6);x.quadraticCurveTo(18,26,66,-20);x.stroke();x.lineWidth=10;x.beginPath();x.moveTo(60,-34);x.quadraticCurveTo(78,-24,74,-6);x.stroke()}
  else if(mo==='smile'){x.beginPath();x.moveTo(-72,-10);x.quadraticCurveTo(0,52,72,-10);x.stroke()}
  else if(mo==='open')open(78,66,1);else if(mo==='talk')open(54,40);else if(mo==='small')open(24,28);else if(mo==='scream')open(72,74);
  else if(mo==='grin'||mo==='teeth'){x.beginPath();x.roundRect(-82,-28,164,mo==='grin'?60:52,26);x.fillStyle='#fff';x.fill();x.stroke();x.lineWidth=5;x.beginPath();x.moveTo(-78,2);x.lineTo(78,2);for(const k of [-42,-2,40]){x.moveTo(k,-24);x.lineTo(k,26)}x.stroke()}
  else if(mo==='wave'){x.beginPath();x.moveTo(-68,8);for(let i=0;i<=40;i++)x.lineTo(-68+i*3.4,8-Math.sin(i/40*Math.PI*4)*13);x.stroke()}
  else if(mo==='frown'){x.beginPath();x.moveTo(-58,24);x.quadraticCurveTo(0,-34,58,24);x.stroke()}
  else{x.beginPath();x.moveTo(-50,0);x.lineTo(50,0);x.stroke()}
  x.restore();if(o.extra)o.extra(x,S,mood);t.needsUpdate=true};draw('smile');return {tex:t,draw}}

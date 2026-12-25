// Face rig for the Renderpeople actor (jaw, lids, eyes, brows, mouth corners), applied after the body retarget.
// Deltas are expressed in the model frame captured at load (actor root at identity) and conjugated into each
// bone's local frame, so they read the same whatever the head is doing.
import * as THREE from 'three';
const _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _v = new THREE.Vector3();
const X = new THREE.Vector3(1, 0, 0);
const NAMES = { jaw: 'jaw_09', lidL: 'eyelid_l_017', lidR: 'eyelid_r_019', eyeL: 'eye_l_011', eyeR: 'eye_r_013', browL: 'eyebrow_l_021', browR: 'eyebrow_r_022', mouthL: 'mouth_l_015', mouthR: 'mouth_r_016' };

export class Face {
  constructor(actor) {
    const B = actor.allBones; actor.root.updateMatrixWorld(true);
    this.f = {};
    for (const [k, n] of Object.entries(NAMES)) {
      const b = B[n]; if (!b) continue;
      this.f[k] = { b, q: b.quaternion.clone(), p: b.position.clone(), wq: b.getWorldQuaternion(new THREE.Quaternion()), pwq: b.parent.getWorldQuaternion(new THREE.Quaternion()) };
    }
    this.unit = B.head_end_08 ? B.head_end_08.position.length() / 21.08 : 1;
  }
  rot(k, axis, ang) { const f = this.f[k]; if (!f) return; _q.setFromAxisAngle(axis, ang); _q2.copy(f.wq).invert().multiply(_q).multiply(f.wq); f.b.quaternion.copy(f.q).multiply(_q2); }
  euler(k, e) { const f = this.f[k]; if (!f) return; _q.setFromEuler(e); _q2.copy(f.wq).invert().multiply(_q).multiply(f.wq); f.b.quaternion.copy(f.q).multiply(_q2); }
  move(k, dx, dy, dz) { const f = this.f[k]; if (!f) return; _v.set(dx, dy, dz).multiplyScalar(this.unit).applyQuaternion(_q.copy(f.pwq).invert()); f.b.position.copy(f.p).add(_v); }
  // F: { blink 0..1, squint, look:[x,y] (-1..1), browL, browR, browAng, smile, open, mouthW }
  apply(F) {
    const close = Math.min(1, Math.max(F.blink || 0, (F.squint || 0) * 0.45, F.lids || 0));
    this.rot('lidL', X, close * 0.62); this.rot('lidR', X, close * 0.62);
    const lk = F.look || [0, 0]; const e = new THREE.Euler(-lk[1] * 0.3, lk[0] * 0.4, 0, 'YXZ');
    this.euler('eyeL', e); this.euler('eyeR', e);
    const ang = F.browAng || 0;
    this.move('browL', 0, (F.browL || 0) * 0.55 - (F.squint || 0) * 0.25 - ang * 0.25, 0);
    this.move('browR', 0, (F.browR || 0) * 0.55 - (F.squint || 0) * 0.25 - ang * 0.25, 0);
    const sm = F.smile ?? 0.15, op = F.open || 0, mw = (F.mouthW ?? 1) - 1;
    this.move('mouthL', 0.25 * sm + 0.3 * mw, 0.35 * sm - 0.15 * op, 0.05 * sm);
    this.move('mouthR', -0.25 * sm - 0.3 * mw, 0.35 * sm - 0.15 * op, 0.05 * sm);
    this.rot('jaw', X, op * 0.22);
  }
}
// natural blink track: deterministic pseudo-random blinks every 1.8-4.5 s, 0.16 s each
export function blinkAt(t, seed = 1) {
  let s = seed * 9.17, tt = 0.6;
  for (let i = 0; i < 200; i++) { const r = Math.abs(Math.sin(s += 12.9898) * 43758.5453) % 1; tt += 1.8 + r * 2.7; const d = t - tt; if (d > -0.08 && d < 0.08) return 1 - Math.abs(d) / 0.08; if (tt > t + 1) break; }
  return 0;
}

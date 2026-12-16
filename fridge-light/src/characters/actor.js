// Skinned actor driven by the story's puppet rig.
// The story animates an invisible puppet skeleton (characters/character.js, built with the actor's own bone
// lengths), so every pose, IK target and prop offset lands where the actor's body really is. Each frame sync()
// copies the puppet joint orientations onto the actor's bones (world-space, with per-bone rest offsets), places
// the hips, and drives the face bones (jaw, lids, eyes, brows, mouth corners) from the puppet's face params.
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

// Eric (Renderpeople, CC-BY 4.0, via Sketchfab): bone names in the GLB
const MAP = [
  ['hips', 'hip_02'], ['spine', 'spine_01_03'], ['chest', 'spine_02_04'], ['neck', 'neck_06'], ['head', 'head_07'],
  ['shL', 'upperarm_l_024'], ['elL', 'lowerarm_l_025'], ['wrL', 'hand_l_026'],
  ['shR', 'upperarm_r_049'], ['elR', 'lowerarm_r_050'], ['wrR', 'hand_r_051'],
  ['hipL', 'upperleg_l_074'], ['knL', 'lowerleg_l_075'], ['anL', 'foot_l_076'],
  ['hipR', 'upperleg_r_081'], ['knR', 'lowerleg_r_082'], ['anR', 'foot_r_083'],
];
// child used to measure each bone's direction when building the "arms/legs straight down" rest
const AIM = {
  upperarm_l_024: 'lowerarm_l_025', lowerarm_l_025: 'hand_l_026', hand_l_026: 'middle_01_l_035',
  upperarm_r_049: 'lowerarm_r_050', lowerarm_r_050: 'hand_r_051', hand_r_051: 'middle_01_r_060',
  upperleg_l_074: 'lowerleg_l_075', lowerleg_l_075: 'foot_l_076', upperleg_r_081: 'lowerleg_r_082', lowerleg_r_082: 'foot_r_083',
};
export const ACTOR_HEIGHT = 1.62;          // metres, top of hair
const CM = ACTOR_HEIGHT / 186.35;          // model is in centimetres, 186.35 cm tall

// puppet proportions (metres) measured from the GLB skeleton
export const ERIC_PROPS = (() => {
  const s = CM;
  return {
    hipH: 96.9 * s, spine: 14.875 * s, chest: 14.874 * s, neck: 29.749 * s, head: [0, 7.508 * s, 1.017 * s],
    sh: [16.76 * s, 23.27 * s, 0], hip: 9.126 * s,
    upper: 31.675 * s, fore: 21.85 * s, thigh: 42.01 * s, shin: 42.32 * s, ankleH: 12.89 * s,
    eyes: [-1.77 * s, 8.6 * s, 9.6 * s],   // head-local eye centre (m)
  };
})();

const _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _v = new THREE.Vector3(), _v2 = new THREE.Vector3();

export class Actor {
  static load(url) {
    return new Promise((res, rej) => new GLTFLoader().load(url, (g) => res(new Actor(g.scene)), undefined, rej));
  }

  constructor(model) {
    this.root = new THREE.Group(); this.root.name = 'actor';
    this.scaler = new THREE.Group(); this.scaler.scale.setScalar(CM); this.root.add(this.scaler);
    this.scaler.add(model);
    this.bones = {};
    model.traverse((o) => {
      if (o.isBone) this.bones[o.name] = o;
      if (o.isMesh) {
        o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false;
        const m = o.material; m.roughness = 0.62; m.metalness = 0; m.envMapIntensity = 0.8;
        if (m.map) m.map.anisotropy = 8;
      }
    });
    this.root.updateMatrixWorld(true);
    // ---- matched rest: arms & legs straight down (the puppet's zero pose) ----
    const B = this.bones;
    for (const name of Object.keys(AIM)) {
      const b = B[name], c = B[AIM[name]];
      b.updateWorldMatrix(true, true);
      const from = c.getWorldPosition(_v).sub(b.getWorldPosition(_v2)).normalize();
      // model space (root has identity rotation at build time)
      const swing = _q.setFromUnitVectors(from, new THREE.Vector3(0, -1, 0));
      const wq = b.getWorldQuaternion(new THREE.Quaternion());
      const target = swing.clone().multiply(wq);
      const pq = b.parent.getWorldQuaternion(new THREE.Quaternion());
      b.quaternion.copy(pq.invert().multiply(target));
      b.updateWorldMatrix(false, true);
    }
    // hands: twist about the (now vertical) arm axis so the thumb side faces forward, palm toward the thigh
    for (const [h, side] of [['hand_l_026', 'l'], ['hand_r_051', 'r']]) {
      const b = B[h];
      const ix = B['index_01_' + side + (side === 'l' ? '_031' : '_056')], pk = B['pinky_01_' + side + (side === 'l' ? '_042' : '_068')];
      b.updateWorldMatrix(true, true);
      const lat = ix.getWorldPosition(new THREE.Vector3()).sub(pk.getWorldPosition(new THREE.Vector3())); lat.y = 0; lat.normalize();
      const tw = new THREE.Quaternion().setFromUnitVectors(lat, new THREE.Vector3(0, 0, 1));
      const target = tw.multiply(b.getWorldQuaternion(new THREE.Quaternion()));
      const pq = b.parent.getWorldQuaternion(new THREE.Quaternion());
      b.quaternion.copy(pq.invert().multiply(target)); b.updateWorldMatrix(false, true);
    }
    this.offset = {};
    for (const [, bn] of MAP) this.offset[bn] = B[bn].getWorldQuaternion(new THREE.Quaternion());
    // face bones rest (local) + their bind world orientation for model-space deltas
    this.face = {};
    for (const n of ['jaw_09', 'eyelid_l_017', 'eyelid_r_019', 'eye_l_011', 'eye_r_013', 'eyebrow_l_021', 'eyebrow_r_022', 'mouth_l_015', 'mouth_r_016']) {
      const b = B[n]; if (!b) continue;
      this.face[n] = { b, q: b.quaternion.clone(), p: b.position.clone(), wq: b.getWorldQuaternion(new THREE.Quaternion()), pwq: b.parent.getWorldQuaternion(new THREE.Quaternion()) };
    }
    // local units per cm (bones may carry their own scale)
    const h = B.head_07, he = B.head_end_08;
    this.unit = he.position.length() / 21.08;
    // finger curl (relaxed hand), applied once on top of bind
    this.fingers = [];
    for (const n in B) if (/^(index|middle|ring|pinky|thumb)_0[123]_[lr]/.test(n)) {
      const th = n.startsWith('thumb');
      this.fingers.push({ b: B[n], q: B[n].quaternion.clone(), wq: B[n].getWorldQuaternion(new THREE.Quaternion()),
        k: th ? 0.15 : (n.includes('_01_') ? 0.35 : 0.45), side: n.includes('_l_') ? 1 : -1 });
    }
  }

  // model-space rotation delta applied to a face bone (axis in model space, angle rad)
  rotFace(n, axis, ang) {
    const f = this.face[n]; if (!f) return;
    _q.setFromAxisAngle(axis, ang);
    // local' = local * (W0^-1 * d * W0)
    _q2.copy(f.wq).invert().multiply(_q).multiply(f.wq);
    f.b.quaternion.copy(f.q).multiply(_q2);
  }
  moveFace(n, dx, dy, dz) {
    const f = this.face[n]; if (!f) return;
    _v.set(dx, dy, dz).multiplyScalar(this.unit).applyQuaternion(_q.copy(f.pwq).invert());
    f.b.position.copy(f.p).add(_v);
  }

  sync(pup) {
    // root follows the puppet root
    this.root.position.copy(pup.root.position); this.root.quaternion.copy(pup.root.quaternion);
    this.root.updateMatrixWorld(true);
    const B = this.bones;
    for (const [pj, bn] of MAP) {
      const b = B[bn], j = pup.j[pj];
      j.getWorldQuaternion(_q);
      _q.multiply(this.offset[bn]);
      b.parent.getWorldQuaternion(_q2);
      b.quaternion.copy(_q2.invert().multiply(_q));
      if (pj === 'hips') {
        j.getWorldPosition(_v); b.parent.worldToLocal(_v); b.position.copy(_v);
      }
      b.updateMatrixWorld(true);
    }
    // relaxed finger curl
    for (const f of this.fingers) {
      _q.setFromAxisAngle(new THREE.Vector3(0, 0, 1), -f.side * f.k * (window.CURL ?? 1));
      _q2.copy(f.wq).invert().multiply(_q).multiply(f.wq); f.b.quaternion.copy(f.q).multiply(_q2);
    }
    // ---- face ----
    const F = pup.face, X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0);
    const close = Math.min(1, Math.max(F.blink || 0, (F.squint || 0) * 0.45));
    this.rotFace('eyelid_l_017', X, close * 0.62);
    this.rotFace('eyelid_r_019', X, close * 0.62);
    const lk = F.look || [0, 0];
    for (const n of ['eye_l_011', 'eye_r_013']) {
      const f = this.face[n]; if (!f) continue;
      _q.setFromEuler(new THREE.Euler(-lk[1] * 0.3, lk[0] * 0.4, 0, 'YXZ'));
      _q2.copy(f.wq).invert().multiply(_q).multiply(f.wq); f.b.quaternion.copy(f.q).multiply(_q2);
    }
    const ang = F.browAng || 0;
    this.moveFace('eyebrow_l_021', 0, (F.browL || 0) * 0.55 - (F.squint || 0) * 0.25 - ang * 0.25, 0);
    this.moveFace('eyebrow_r_022', 0, (F.browR || 0) * 0.55 - (F.squint || 0) * 0.25 - ang * 0.25, 0);
    const sm = F.smile ?? 0.3, op = F.open || 0, mw = (F.mouthW ?? 1) - 1;
    this.moveFace('mouth_l_015', 0.25 * sm + 0.3 * mw, 0.35 * sm - 0.15 * op, 0.05 * sm);
    this.moveFace('mouth_r_016', -0.25 * sm - 0.3 * mw, 0.35 * sm - 0.15 * op, 0.05 * sm);
    this.rotFace('jaw_09', X, op * 0.22);
    this.root.updateMatrixWorld(true);
  }

}

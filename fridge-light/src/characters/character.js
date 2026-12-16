// Reusable toon character: hierarchical skeleton (joints = Object3D bones), 2-bone IK for arms/legs,
// face rig (eyes w/ look target, blinking lids, brows, procedural mouth). Same build() => identical look
// in every episode. Design: "Pip" — our own character in the reference's clay-toy language.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { ink } from '../render/outline.js';
import { std, skin, canvasTex } from '../render/materials.js';
import { lerp } from '../core/time.js';

export const PIP = {
  skin: 0xa86a47, hair: 0x2b1a12, stripeA: '#e9dcc0', stripeB: '#4f78ad', piping: 0xc8463a,
  slipper: 0xd9a23a, iris: 0x3a2416, brow: 0x24150e, mouth: 0x3b1414,
  height: 1.45,
};

// joint names used by poses
export const JOINTS = ['hips', 'spine', 'chest', 'neck', 'head',
  'shL', 'elL', 'wrL', 'shR', 'elR', 'wrR', 'hipL', 'knL', 'anL', 'hipR', 'knR', 'anR'];

const capsule = (r, len, mat) => {
  const m = new THREE.Mesh(new THREE.CapsuleGeometry(r, len, 6, 14), mat);
  m.position.y = -len / 2; m.castShadow = true; m.receiveShadow = true; return m;
};

function stripeTex(vertical = true) {
  return canvasTex(256, 256, (g, w, h) => {
    g.fillStyle = PIP.stripeA; g.fillRect(0, 0, w, h);
    g.fillStyle = PIP.stripeB;
    for (let i = 0; i < 4; i++) vertical ? g.fillRect(i * 64 + 8, 0, 26, h) : g.fillRect(0, i * 64 + 8, w, 26);
    // fine fabric noise
    for (let i = 0; i < 2500; i++) { g.fillStyle = `rgba(0,0,0,${Math.random() * 0.05})`; g.fillRect(Math.random() * w, Math.random() * h, 2, 2); }
  }, [3, 2]);
}

export class Character {
  constructor(opts = {}) {
    this.o = { ...PIP, ...opts };
    this.root = new THREE.Group();
    this.j = {};
    this.face = { blink: 0, look: [0, 0], browL: 0, browR: 0, browAng: 0, smile: 0.3, open: 0, mouthW: 1, squint: 0 };
    this.build();
  }

  joint(name, parent, x, y, z) {
    const g = new THREE.Group(); g.position.set(x, y, z); g.name = name;
    (parent || this.root).add(g); this.j[name] = g; g.userData.rest = g.position.clone(); return g;
  }

  // invisible puppet with another body's proportions (the skinned actor copies its joints)
  buildPuppet(P) {
    this.hipH = P.hipH;
    const hips = this.joint('hips', null, 0, P.hipH, 0);
    const spine = this.joint('spine', hips, 0, P.spine, 0);
    const chest = this.joint('chest', spine, 0, P.chest, 0);
    const neck = this.joint('neck', chest, 0, P.neck, 0);
    this.joint('head', neck, ...P.head);
    for (const s of [1, -1]) {
      const L = s > 0 ? 'L' : 'R';
      const sh = this.joint('sh' + L, chest, P.sh[0] * s, P.sh[1], P.sh[2]);
      const el = this.joint('el' + L, sh, 0, -P.upper, 0);
      this.joint('wr' + L, el, 0, -P.fore, 0);
      const hp = this.joint('hip' + L, hips, P.hip * s, 0, 0);
      const kn = this.joint('kn' + L, hp, 0, -P.thigh, 0);
      this.joint('an' + L, kn, 0, -P.shin, 0);
    }
    this.lens = { upper: P.upper, fore: P.fore, thigh: P.thigh, shin: P.shin };
    this.eyes = []; this.mats = {}; this.acc = {};
  }

  build() {
    const o = this.o;
    if (o.puppet) return this.buildPuppet(o.puppet);
    this.hipH = 0.6;
    const stripes = new THREE.MeshStandardMaterial({ map: stripeTex(true), roughness: 0.85 });
    const legStr = new THREE.MeshStandardMaterial({ map: stripeTex(true), roughness: 0.88 });
    const skinM = skin(o.skin);
    const hairM = std(o.hair, 0.55);
    const slip = new THREE.MeshPhysicalMaterial({ color: o.slipper, roughness: 0.95, sheen: 1, sheenColor: new THREE.Color(0xfff0c0), sheenRoughness: 0.8 });
    const pipM = std(o.piping, 0.7);
    this.mats = { stripes, skinM, hairM };

    // ---- skeleton ----
    const hips = this.joint('hips', null, 0, 0.6, 0);
    const spine = this.joint('spine', hips, 0, 0.05, 0);
    const chest = this.joint('chest', spine, 0, 0.18, 0);
    const neck = this.joint('neck', chest, 0, 0.2, 0);
    const head = this.joint('head', neck, 0, 0.05, 0);
    for (const s of [1, -1]) {
      const L = s > 0 ? 'L' : 'R';
      const sh = this.joint('sh' + L, chest, 0.19 * s, 0.13, 0);
      const el = this.joint('el' + L, sh, 0, -0.21, 0);
      this.joint('wr' + L, el, 0, -0.19, 0);
      const hp = this.joint('hip' + L, hips, 0.095 * s, -0.03, 0);
      const kn = this.joint('kn' + L, hp, 0, -0.27, 0);
      this.joint('an' + L, kn, 0, -0.25, 0);
    }
    this.lens = { upper: 0.21, fore: 0.19, thigh: 0.27, shin: 0.25 };

    // ---- body meshes ----
    // pelvis + torso: lathe (pear) wearing striped pyjama top
    const prof = [];
    const pts = [[0, -0.12], [0.16, -0.1], [0.19, -0.02], [0.2, 0.08], [0.19, 0.2], [0.17, 0.3], [0.1, 0.36], [0, 0.37]];
    for (const [x, y] of pts) prof.push(new THREE.Vector2(x, y));
    const torsoG = new THREE.LatheGeometry(new THREE.SplineCurve(prof).getPoints(24), 28);
    torsoG.scale(1, 1, 0.78);
    const torso = new THREE.Mesh(torsoG, stripes); torso.castShadow = torso.receiveShadow = true;
    spine.add(torso);
    // collar piping + buttons
    const collar = new THREE.Mesh(new THREE.TorusGeometry(0.085, 0.018, 8, 24), pipM);
    collar.rotation.x = Math.PI / 2; collar.position.y = 0.36; spine.add(collar);
    for (let i = 0; i < 3; i++) {
      const b = new THREE.Mesh(new THREE.SphereGeometry(0.014, 10, 8), std(0xf4efe4, 0.4));
      b.position.set(0, 0.27 - i * 0.1, 0.155 - (i === 2 ? 0.0 : 0) + (i === 0 ? -0.012 : 0)); spine.add(b);
    }
    // hem
    const hem = new THREE.Mesh(new THREE.TorusGeometry(0.16, 0.02, 8, 28), pipM);
    hem.rotation.x = Math.PI / 2; hem.scale.set(1.12, 0.86, 1); hem.position.y = -0.1; spine.add(hem);

    // neck
    const nk = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.055, 0.09, 14), skinM); nk.position.y = 0.02; neck.add(nk);

    // ---- head ----
    const skull = new THREE.Mesh(new THREE.SphereGeometry(0.21, 40, 30), skinM);
    skull.scale.set(1.0, 1.05, 0.95); skull.position.y = 0.19; skull.castShadow = true; head.add(skull);
    const jaw = new THREE.Mesh(new THREE.SphereGeometry(0.17, 30, 20), skinM);
    jaw.scale.set(1.08, 0.8, 0.95); jaw.position.set(0, 0.11, 0.02); head.add(jaw);
    for (const s of [1, -1]) {
      const ear = new THREE.Mesh(new THREE.SphereGeometry(0.045, 14, 10), skinM);
      ear.scale.set(0.55, 1, 0.8); ear.position.set(0.205 * s, 0.17, 0); head.add(ear);
    }
    const nose = new THREE.Mesh(new THREE.SphereGeometry(0.034, 16, 12), skinM);
    nose.scale.set(1, 0.85, 0.9); nose.position.set(0, 0.155, 0.205); head.add(nose);

    // eyes: big glossy whites, iris + pupil + spec dots ride on a pivot that aims at look target
    this.eyes = [];
    const white = new THREE.MeshPhysicalMaterial({ color: 0xfbf8f2, roughness: 0.25, clearcoat: 0.6 });
    const irisM = std(o.iris, 0.35); const pupM = std(0x070505, 0.3);
    const specM = new THREE.MeshBasicMaterial({ color: 0xffffff });
    for (const s of [1, -1]) {
      const sock = new THREE.Group(); sock.position.set(0.078 * s, 0.215, 0.168); head.add(sock);
      const ball = new THREE.Mesh(new THREE.SphereGeometry(0.06, 28, 20), white);
      ball.scale.set(0.95, 1.22, 0.62); sock.add(ball);
      const piv = new THREE.Group(); sock.add(piv);
      const iris = new THREE.Mesh(new THREE.CircleGeometry(0.032, 28), irisM); iris.position.z = 0.0385; iris.scale.y = 1.15; piv.add(iris);
      const pup = new THREE.Mesh(new THREE.CircleGeometry(0.017, 24), pupM); pup.position.z = 0.0392; pup.scale.y = 1.15; piv.add(pup);
      const sp = new THREE.Mesh(new THREE.CircleGeometry(0.008, 12), specM); sp.position.set(0.01, 0.014, 0.0398); piv.add(sp);
      [iris, pup, sp].forEach((m) => (m.userData.noInk = true));
      // lids: skin hemispheres that close over the ball
      const lidU = new THREE.Mesh(new THREE.SphereGeometry(0.064, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), skinM);
      lidU.scale.set(1.0, 1.26, 0.7); sock.add(lidU); lidU.userData.noInk = true;
      const lidPiv = new THREE.Group(); sock.add(lidPiv); lidPiv.add(lidU);
      const brow = new THREE.Mesh(new THREE.CapsuleGeometry(0.016, 0.065, 4, 8), std(o.brow, 0.8));
      brow.rotation.z = Math.PI / 2; const browPiv = new THREE.Group(); browPiv.position.set(0.082 * s, 0.298, 0.178); head.add(browPiv); browPiv.add(brow);
      this.eyes.push({ s, sock, piv, lidPiv, browPiv });
    }
    // mouth (rebuilt per frame from smile/open params)
    this.mouthGroup = new THREE.Group(); this.mouthGroup.position.set(0, 0.085, 0.2); head.add(this.mouthGroup);
    this.mouthLineM = std(o.mouth, 0.6);
    this.mouthIn = new THREE.Mesh(new THREE.SphereGeometry(0.04, 20, 14), std(0x2a0c0e, 0.7));
    this.mouthIn.scale.set(1, 0.5, 0.35); this.mouthGroup.add(this.mouthIn);
    this.tongue = new THREE.Mesh(new THREE.SphereGeometry(0.022, 12, 10), std(0xc8505a, 0.6)); this.tongue.position.set(0, -0.012, 0.004); this.mouthIn.add(this.tongue);
    this.tongue.userData.noInk = true;

    // hair: messy curl clusters (seeded so it never changes)
    const hair = new THREE.Group(); hair.position.y = 0.19; head.add(hair);
    let seed = 7; const r = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    const curls = [];
    for (let i = 0; i < 26; i++) {
      const th = r() * Math.PI * 2, ph = 0.15 + r() * 0.95;
      const v = new THREE.Vector3(Math.sin(ph) * Math.cos(th), Math.cos(ph), Math.sin(ph) * Math.sin(th));
      if (v.z > 0.3 && v.y < 0.72) continue; // keep the face clear
      curls.push(v);
    }
    curls.push(new THREE.Vector3(0.25, 0.78, 0.58), new THREE.Vector3(-0.2, 0.8, 0.56), new THREE.Vector3(0.02, 0.86, 0.5));
    for (const v of curls) {
      const c = new THREE.Mesh(new THREE.IcosahedronGeometry(0.065 + r() * 0.03, 2), hairM);
      c.position.copy(v).multiplyScalar(0.205); c.position.z *= 0.95; c.scale.setScalar(1).multiply(new THREE.Vector3(1, 0.85, 1));
      c.rotation.set(r() * 3, r() * 3, r() * 3); c.castShadow = true; hair.add(c);
    }

    // ---- limbs ----
    for (const s of ['L', 'R']) {
      this.j['sh' + s].add(capsule(0.052, this.lens.upper - 0.03, stripes));
      const sleeve = new THREE.Mesh(new THREE.TorusGeometry(0.052, 0.012, 6, 18), pipM);
      sleeve.rotation.x = Math.PI / 2; sleeve.position.y = -0.17; this.j['el' + s].add(sleeve);
      this.j['el' + s].add(capsule(0.045, this.lens.fore - 0.04, stripes));
      // hand: mitten palm + thumb + finger bump
      const hand = new THREE.Group(); hand.position.y = -0.02; this.j['wr' + s].add(hand);
      const palm = new THREE.Mesh(new THREE.SphereGeometry(0.05, 18, 14), skinM); palm.scale.set(0.85, 1.1, 0.6); palm.position.y = -0.04; hand.add(palm);
      const thumb = new THREE.Mesh(new THREE.CapsuleGeometry(0.016, 0.03, 4, 8), skinM);
      thumb.position.set(s === 'L' ? -0.035 : 0.035, -0.03, 0.02); thumb.rotation.z = s === 'L' ? 0.7 : -0.7; hand.add(thumb);
      this.j['hip' + s].add(capsule(0.07, this.lens.thigh - 0.05, legStr));
      this.j['kn' + s].add(capsule(0.058, this.lens.shin - 0.06, legStr));
      const cuff = new THREE.Mesh(new THREE.TorusGeometry(0.056, 0.012, 6, 18), pipM); cuff.rotation.x = Math.PI / 2; cuff.position.y = -0.21; this.j['kn' + s].add(cuff);
      // ankle (skin) + fluffy slipper
      const ank = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.04, 10), skinM); ank.position.y = -0.0; this.j['an' + s].add(ank);
      const sl = new THREE.Mesh(new RoundedBoxGeometry(0.12, 0.075, 0.22, 4, 0.035), slip);
      sl.position.set(0, -0.045, 0.045); sl.castShadow = true; this.j['an' + s].add(sl);
      const pom = new THREE.Mesh(new THREE.SphereGeometry(0.035, 12, 10), slip); pom.position.set(0, -0.005, 0.11); this.j['an' + s].add(pom);
    }

    // accessories (hidden until a scene needs them)
    this.acc = {};
    ink(this.root, 4.2, 0x1a0f12);
    this.root.traverse((m) => { if (m.isMesh && !m.userData.isHull) { m.castShadow = true; m.receiveShadow = true; } });
    this.updateMouth();
  }

  // pose: { root:[x,y,z], yaw, joints:{name:[rx,ry,rz]}, face:{...} }
  apply(p) {
    const r = p.root || [0, 0, 0];
    this.root.position.set(r[0], r[1], r[2]);
    const rr = p.rootRot || [0, 0, 0];
    this.root.rotation.set(rr[0], (p.yaw || 0) + rr[1], rr[2], 'YXZ');
    for (const n of JOINTS) {
      const v = (p.joints && p.joints[n]) || [0, 0, 0];
      this.j[n].rotation.set(v[0], v[1], v[2], 'YXZ');
    }
    const hp = p.hipOffset || [0, 0, 0];
    this.j.hips.position.set(hp[0], this.hipH + hp[1], hp[2]);
    Object.assign(this.face, p.face || {});
    this.root.updateMatrixWorld(true);
    if (p.ik) for (const [limb, target, pole, w = 1] of p.ik) if (w > 0.001) this.ik(limb, target, pole, w);
    this.updateFace();
  }

  updateFace() {
    const f = this.face;
    for (const e of this.eyes) {
      e.piv.rotation.set(-f.look[1] * 0.45, f.look[0] * 0.5, 0);
      e.piv.position.set(f.look[0] * 0.012, f.look[1] * 0.012, 0);
      const close = Math.max(f.blink, f.squint * 0.45);
      e.lidPiv.rotation.x = lerp(-1.75, 0.15, close); // open -> closed
      const raise = e.s > 0 ? f.browL : f.browR;
      e.browPiv.position.y = 0.298 + raise * 0.03 - f.squint * 0.012;
      e.browPiv.rotation.z = (f.browAng || 0) * -e.s * 0.35;
    }
    this.updateMouth();
  }

  updateMouth() {
    if (this.o.puppet) return;
    const f = this.face, w = 0.055 * f.mouthW;
    if (this.mouthLine) { this.mouthGroup.remove(this.mouthLine); this.mouthLine.geometry.dispose(); }
    const s = f.smile;
    const curve = new THREE.QuadraticBezierCurve3(
      new THREE.Vector3(-w, 0.012 * s, -0.012), new THREE.Vector3(0, -0.028 * s, 0.006), new THREE.Vector3(w, 0.012 * s, -0.012));
    this.mouthLine = new THREE.Mesh(new THREE.TubeGeometry(curve, 16, 0.0085, 6, false), this.mouthLineM);
    this.mouthGroup.add(this.mouthLine);
    const o = f.open;
    this.mouthIn.visible = o > 0.02;
    this.mouthIn.scale.set(0.55 + 0.6 * f.mouthW * (1 - o * 0.3), 0.08 + o * 0.85, 0.35);
    this.mouthIn.position.y = -0.006 * s - o * 0.015;
  }

  // analytic 2-bone IK: limb 'L'|'R' arm or 'legL'|'legR'; target world Vector3; pole world Vector3
  ik(limb, target, pole, w = 1) {
    const isLeg = limb.startsWith('leg'); const s = limb.slice(-1);
    const a = this.j[(isLeg ? 'hip' : 'sh') + s], b = this.j[(isLeg ? 'kn' : 'el') + s];
    const fkA = a.quaternion.clone(), fkB = b.quaternion.clone();
    const L1 = isLeg ? this.lens.thigh : this.lens.upper, L2 = isLeg ? this.lens.shin : this.lens.fore;
    const S = new THREE.Vector3(); a.getWorldPosition(S);
    const T = new THREE.Vector3(...target), P = new THREE.Vector3(...pole);
    const toT = T.clone().sub(S); let d = toT.length();
    d = Math.min(Math.max(d, 0.05), L1 + L2 - 1e-3);
    const dir = toT.normalize();
    const cosA = (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d);
    const angA = Math.acos(Math.min(1, Math.max(-1, cosA)));
    const cosB = (L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2);
    const angB = Math.PI - Math.acos(Math.min(1, Math.max(-1, cosB)));
    // bend plane
    const toP = P.clone().sub(S);
    let n = new THREE.Vector3().crossVectors(dir, toP).normalize();
    if (n.lengthSq() < 1e-6) n.set(1, 0, 0);
    // upper bone direction: rotate dir toward pole by angA around n
    const bendDir = toP.clone().sub(dir.clone().multiplyScalar(toP.dot(dir))).normalize();
    const d1 = dir.clone().multiplyScalar(Math.cos(angA)).add(bendDir.clone().multiplyScalar(Math.sin(angA))).normalize();
    // world basis for upper: localY = -d1, localX = axis such that +rotation.x bends the child toward the pole
    const y = d1.clone().negate();
    const x = new THREE.Vector3().crossVectors(y, bendDir).normalize();
    const z = new THREE.Vector3().crossVectors(x, y).normalize();
    const m = new THREE.Matrix4().makeBasis(x, y, z);
    const qW = new THREE.Quaternion().setFromRotationMatrix(m);
    const pq = new THREE.Quaternion(); a.parent.getWorldQuaternion(pq);
    a.quaternion.copy(pq.invert().multiply(qW));
    a.updateMatrixWorld(true);
    // child bend about local X; sign picked so the joint folds toward the pole
    b.rotation.set(0, 0, 0);
    const test = (ang) => { b.rotation.set(ang, 0, 0); b.updateMatrixWorld(true); const e = new THREE.Vector3(0, -L2, 0).applyMatrix4(b.matrixWorld); return e.distanceTo(T); };
    b.rotation.set(test(angB) < test(-angB) ? angB : -angB, 0, 0);
    if (w < 1) { a.quaternion.slerpQuaternions(fkA, a.quaternion.clone(), w); b.quaternion.slerpQuaternions(fkB, b.quaternion.clone(), w); }
    a.updateMatrixWorld(true); b.updateMatrixWorld(true);
  }
}

// Motion-capture playback + retargeting.
// Source: CMU mocap clips (codepawl/cmu-mocap-glb, UE-mannequin skeleton, root motion on `root`).
// Each Actor owns a hidden source rig. Story code schedules clip segments; every frame the source rig is
// posed (crossfading segments), then each target bone takes the world-rotation change of its source joint,
// lined up once between the source bind pose and the target's bind pose (limb directions aligned), so
// A-pose / T-pose differences vanish. Root motion drives the character's ground path; the pelvis keeps the
// captured bob and sway. Everything is a pure function of story time t (deterministic offline render).
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { clone as skClone } from 'three/examples/jsm/utils/SkeletonUtils.js';

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const load = (url) => new Promise((res, rej) => loader.load(url, res, undefined, rej));
const _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _v = new THREE.Vector3(), _v2 = new THREE.Vector3();
const UP = new THREE.Vector3(0, 1, 0);

// UE mannequin source names -> our canonical names
const SRC = {
  hips: 'pelvis', spine: 'spine_01', spine1: 'spine_02', spine2: 'spine_03', neck: 'neck_01', head: 'Head',
  shL: 'clavicle_l', armL: 'upperarm_l', foreL: 'lowerarm_l', handL: 'hand_l',
  shR: 'clavicle_r', armR: 'upperarm_r', foreR: 'lowerarm_r', handR: 'hand_r',
  thighL: 'thigh_l', shinL: 'calf_l', footL: 'foot_l', toeL: 'ball_l',
  thighR: 'thigh_r', shinR: 'calf_r', footR: 'foot_r', toeR: 'ball_r',
};
for (const s of ['l', 'r']) {
  const S = s.toUpperCase();
  for (const f of ['thumb', 'index', 'middle', 'ring', 'pinky']) for (const i of [1, 2, 3]) SRC[`${f}${i}${S}`] = `${f}_0${i}_${s}`;
}
// bone-direction children used to align bind poses (canonical)
const AIM = {
  hips: 'spine', spine: 'spine1', spine1: 'spine2', spine2: 'neck', neck: 'head',
  shL: 'armL', armL: 'foreL', foreL: 'handL', handL: 'middle1L', shR: 'armR', armR: 'foreR', foreR: 'handR', handR: 'middle1R',
  thighL: 'shinL', shinL: 'footL', footL: 'toeL', thighR: 'shinR', shinR: 'footR', footR: 'toeR',
};
for (const S of ['L', 'R']) for (const f of ['thumb', 'index', 'middle', 'ring', 'pinky']) { AIM[`${f}1${S}`] = `${f}2${S}`; AIM[`${f}2${S}`] = `${f}3${S}`; }
const ORDER = Object.keys(SRC); // parents before children (object insertion order above)

export class MocapLib {
  constructor() { this.clips = {}; this.srcScene = null; }
  async load(base, ids) {
    const gs = await Promise.all(ids.map((id) => load(`${base}/${id}.glb`)));
    gs.forEach((g, i) => {
      const clip = g.animations[0]; clip.name = ids[i];
      // root motion is applied by hand: keep root tracks aside, drop them from the clip
      const rp = clip.tracks.find((t) => t.name === 'root.position'), rq = clip.tracks.find((t) => t.name === 'root.quaternion');
      clip.tracks = clip.tracks.filter((t) => !t.name.startsWith('root.'));
      this.clips[ids[i]] = { clip, rootP: rp && rp.createInterpolant(), rootQ: rq && rq.createInterpolant(), dur: clip.duration };
      if (!this.srcScene) this.srcScene = g.scene;
    });
    return this;
  }
  // root ground pose of a clip at clip time ct: position (x,z) and heading yaw
  rootAt(id, ct) {
    const c = this.clips[id]; ct = Math.min(Math.max(ct, 0), c.dur);
    const p = c.rootP ? c.rootP.evaluate(ct) : [0, 0, 0];
    let yaw = 0;
    if (c.rootQ) { const q = c.rootQ.evaluate(ct); _q.set(q[0], q[1], q[2], q[3]); yaw = new THREE.Euler().setFromQuaternion(_q, 'YXZ').y; }
    return { x: p[0], y: p[1], z: p[2], yaw };
  }
}

// Target rig description: canonical -> bone name in the model
export const RIG_MIXAMO = (pfx = '') => {
  const m = { hips: 'Hips', spine: 'Spine', spine1: 'Spine1', spine2: 'Spine2', neck: 'Neck', head: 'Head' };
  for (const [S, side] of [['L', 'Left'], ['R', 'Right']]) {
    Object.assign(m, { [`sh${S}`]: `${side}Shoulder`, [`arm${S}`]: `${side}Arm`, [`fore${S}`]: `${side}ForeArm`, [`hand${S}`]: `${side}Hand`,
      [`thigh${S}`]: `${side}UpLeg`, [`shin${S}`]: `${side}Leg`, [`foot${S}`]: `${side}Foot`, [`toe${S}`]: `${side}ToeBase` });
    for (const f of ['Thumb', 'Index', 'Middle', 'Ring', 'Pinky']) for (const i of [1, 2, 3]) m[`${f.toLowerCase()}${i}${S}`] = `${side}Hand${f}${i}`;
  }
  return m;
};
export const RIG_RENDERPEOPLE = () => {
  const m = { hips: 'hip', spine: 'spine_01', spine1: 'spine_02', spine2: 'spine_03', neck: 'neck', head: 'head' };
  for (const [S, s] of [['L', 'l'], ['R', 'r']]) {
    Object.assign(m, { [`sh${S}`]: `shoulder_${s}`, [`arm${S}`]: `upperarm_${s}`, [`fore${S}`]: `lowerarm_${s}`, [`hand${S}`]: `hand_${s}`,
      [`thigh${S}`]: `upperleg_${s}`, [`shin${S}`]: `lowerleg_${s}`, [`foot${S}`]: `foot_${s}`, [`toe${S}`]: `ball_${s}` });
    for (const f of ['thumb', 'index', 'middle', 'ring', 'pinky']) for (const i of [1, 2, 3]) m[`${f}${i}${S}`] = `${f}_0${i}_${s}`;
  }
  return m;
};

// find a bone by exact name, or by name followed by a Sketchfab "_<n>" suffix
function findBone(bones, name) {
  if (bones[name]) return bones[name];
  const re = new RegExp('^' + name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '_\\d+$');
  for (const k in bones) if (re.test(k)) return bones[k];
  return null;
}

export class Actor {
  // model: loaded glTF scene; rig: canonical->name map; height: metres
  constructor(lib, model, rig, { height = 1.78, name = 'actor' } = {}) {
    this.lib = lib; this.name = name;
    this.root = new THREE.Group(); this.root.name = name;           // world placement (x,z,yaw)
    this.body = new THREE.Group(); this.root.add(this.body);       // facing + scale correction
    this.body.add(model); this.model = model;
    // ---- source rig (hidden) ----
    this.src = skClone(lib.srcScene); this.src.visible = false; this.srcHolder = new THREE.Group(); this.srcHolder.add(this.src);
    this.sb = {}; this.src.traverse((o) => { if (o.isBone) this.sb[o.name] = o; if (o.isMesh) o.visible = false; });
    this.root.add(this.srcHolder);
    this.srcRootQ = this.sb.root.quaternion.clone();
    this.mixer = new THREE.AnimationMixer(this.src);
    this.actions = {};
    // ---- target bones ----
    const tb = {}; model.traverse((o) => { if (o.isBone) tb[o.name] = o; if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false; } });
    this.tb = {}; for (const k of ORDER) { const b = findBone(tb, rig[k]); if (b) this.tb[k] = b; }
    this.allBones = tb;
    // ---- scale + facing: match target to source orientation ----
    this.root.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(model); const h0 = box.max.y - box.min.y;
    this.body.scale.setScalar(height / h0); this.body.position.y = -box.min.y * height / h0;
    this.root.updateMatrixWorld(true);
    const facing = (L, R) => { const d = L.clone().sub(R); return new THREE.Vector3().crossVectors(d, UP).normalize(); };
    const wp = (b) => b.getWorldPosition(new THREE.Vector3());
    this.src.updateMatrixWorld(true);
    const fs = facing(wp(this.sb[SRC.thighL]), wp(this.sb[SRC.thighR]));
    const ft = facing(wp(this.tb.thighL), wp(this.tb.thighR));
    const yaw = Math.atan2(ft.x, ft.z) - Math.atan2(fs.x, fs.z);
    this.body.rotation.y = -yaw; this.root.updateMatrixWorld(true);
    // hip heights for root-motion scaling
    this.srcScale = this.sb.root.parent.getWorldScale(new THREE.Vector3()).x;
    this.srcHipH = wp(this.sb.pelvis).y; this.tgtHipH = wp(this.tb.hips).y; this.ratio = this.tgtHipH / this.srcHipH;
    // ---- align target bind directions to source bind directions ----
    for (const k of ORDER) {
      const b = this.tb[k], c = this.tb[AIM[k]], sb = this.sb[SRC[k]], sc = this.sb[SRC[AIM[k]]];
      if (!b || !c || !sb || !sc || k === 'hips') continue;
      const dt = wp(c).sub(wp(b)).normalize(), ds = wp(sc).sub(wp(sb)).normalize();
      const swing = new THREE.Quaternion().setFromUnitVectors(dt, ds);
      const tw = b.getWorldQuaternion(new THREE.Quaternion()); const target = swing.multiply(tw);
      const pq = b.parent.getWorldQuaternion(new THREE.Quaternion());
      b.quaternion.copy(pq.invert().multiply(target)); b.updateMatrixWorld(true);
    }
    // offsets: Qt(t) = Qs(t) * inv(Qs0) * Qt0'
    this.off = {};
    for (const k of ORDER) {
      const b = this.tb[k], s = this.sb[SRC[k]]; if (!b || !s) continue;
      const qs0 = s.getWorldQuaternion(new THREE.Quaternion()), qt0 = b.getWorldQuaternion(new THREE.Quaternion());
      this.off[k] = qs0.invert().multiply(qt0);
    }
    this.rest = {}; for (const n in tb) this.rest[n] = tb[n].quaternion.clone();
    this.segs = []; this.post = null; this.gOff = {};
    this.srcRestY = this.footY();
  }
  // lowest foot joint height in the actor frame (source rig)
  footY() {
    this.root.updateMatrixWorld(true); let m = 1e9;
    for (const n of ['foot_l', 'foot_r', 'ball_l', 'ball_r']) { this.sb[n].getWorldPosition(_v); this.root.worldToLocal(_v); m = Math.min(m, _v.y); }
    return m;
  }
  // vertical correction table per clip: lowest foot over a +-0.6 s window sits on the floor
  // (fixes captures recorded off the floor and keeps jog flight phases airborne)
  groundTab(id) {
    if (this.gOff[id]) return this.gOff[id];
    const c = this.lib.clips[id]; const a = this.mixer.clipAction(c.clip);
    for (const k in this.actions) this.actions[k].setEffectiveWeight(0);
    a.play(); a.enabled = true; a.setEffectiveWeight(1); a.paused = true;
    const N = Math.ceil(c.dur * 30), ys = [];
    for (let i = 0; i <= N; i++) { a.time = Math.min(i / 30, c.dur - 1e-3); this.mixer.update(0); this.sb.root.position.set(0, 0, 0); this.sb.root.quaternion.copy(this.srcRootQ); ys.push(this.footY()); }
    const lo = ys.map((_, i) => { let m = 1e9; for (let j = Math.max(0, i - 18); j <= Math.min(N, i + 18); j++) m = Math.min(m, ys[j]); return m - this.srcRestY; });
    const sm = lo.map((_, i) => { let s = 0, n = 0; for (let j = Math.max(0, i - 6); j <= Math.min(N, i + 6); j++) { s += lo[j]; n++; } return s / n; });
    a.setEffectiveWeight(0); this.actions[id] = a;
    return (this.gOff[id] = sm);
  }
  // world-independent heading of the source body (pelvis/hips facing) at clip time ct, in the actor frame
  heading(id, ct) {
    const key = id + '@' + ct.toFixed(3); this.hCache = this.hCache || {}; if (this.hCache[key] !== undefined) return this.hCache[key];
    const c = this.lib.clips[id]; const a = this.mixer.clipAction(c.clip);
    for (const k in this.actions) this.actions[k].setEffectiveWeight(0);
    a.play(); a.enabled = true; a.setEffectiveWeight(1); a.paused = true; a.time = Math.min(Math.max(ct, 0), c.dur - 1e-3);
    this.mixer.update(0); this.sb.root.position.set(0, 0, 0); this.sb.root.quaternion.copy(this.srcRootQ); this.root.updateMatrixWorld(true);
    const L = this.sb.thigh_l.getWorldPosition(new THREE.Vector3()), R = this.sb.thigh_r.getWorldPosition(new THREE.Vector3()), P = this.sb.pelvis.getWorldPosition(new THREE.Vector3());
    this.root.worldToLocal(L); this.root.worldToLocal(R); this.root.worldToLocal(P);
    const f = new THREE.Vector3().crossVectors(L.sub(R), UP);
    a.setEffectiveWeight(0); this.actions[id] = a;
    const r = this.lib.rootAt(id, ct);
    return (this.hCache[key] = { h: Math.atan2(f.x, f.z), px: P.x / this.srcScale, pz: P.z / this.srcScale, rx: r.x, rz: r.z });
  }
  groundOff(s, t) { const tab = this.groundTab(s.clip); const f = this.clipTime(s, t) * 30; const i = Math.min(tab.length - 2, Math.floor(f)); const u = f - i; return tab[i] * (1 - u) + tab[i + 1] * u; }

  // schedule: { t0, clip, ct0 (clip start time), rate, fade, place: {x,z,yaw} | 'continue', hold (freeze at clip end) }
  // segments: { t0, clip, ct0, rate, fade, loop, place: {x, z, face} | omitted (continue from previous) }
  // place puts the body (pelvis ground point) at x,z facing `face` (radians, 0 = +z) at the segment start
  seq(list) {
    this.segs = list.map((s) => ({ rate: 1, ct0: 0, fade: 0.35, ...s }));
    for (let i = 0; i < this.segs.length; i++) {
      const s = this.segs[i]; let pl = s.place;
      if (!pl) {
        const prev = this.segs[i - 1]; const g = this.ground(prev, s.t0); const hp = this.heading(prev.clip, this.clipTime(prev, s.t0));
        const yaw = g.yaw; const c = Math.cos(yaw), sn = Math.sin(yaw); const ox = hp.px * this.ratio, oz = hp.pz * this.ratio;
        pl = { x: g.x + c * ox + sn * oz, z: g.z - sn * ox + c * oz, face: yaw + hp.h };
      }
      const h0 = this.heading(s.clip, s.ct0); const yaw = pl.face - h0.h;
      const ox = h0.px * this.ratio, oz = h0.pz * this.ratio; const c = Math.cos(yaw), sn = Math.sin(yaw);
      s.P = { x: pl.x - (c * ox + sn * oz), z: pl.z - (-sn * ox + c * oz), yaw };
    }
    return this;
  }
  clipTime(s, t) { const c = this.lib.clips[s.clip]; let ct = s.ct0 + (t - s.t0) * s.rate; if (s.loop) ct = s.ct0 + ((ct - s.ct0) % (c.dur - s.ct0)); return Math.min(Math.max(ct, 0), (s.ctEnd ?? c.dur) - 1e-3); }
  // world ground pose of a segment at story time t
  ground(s, t) {
    const ct = this.clipTime(s, t); const r = this.lib.rootAt(s.clip, ct);
    const a = s.P.anchor || this.lib.rootAt(s.clip, s.ct0);
    const k = s.inPlace ? 0 : this.ratio * this.srcScale; const dx = (r.x - a.x) * k, dz = (r.z - a.z) * k;
    const c = Math.cos(s.P.yaw), sn = Math.sin(s.P.yaw);
    // rotate source-space offset by the placement yaw
    return { x: s.P.x + c * dx + sn * dz, z: s.P.z - sn * dx + c * dz, yaw: s.P.yaw + r.yaw };
  }

  update(t) {
    const segs = this.segs; if (!segs.length) return;
    let i = 0; while (i + 1 < segs.length && t >= segs[i + 1].t0) i++;
    const cur = segs[i], prev = segs[i - 1];
    const k = prev ? Math.min(1, Math.max(0, (t - cur.t0) / cur.fade)) : 1;
    const w = k * k * (3 - 2 * k);
    const go = prev && w < 1 ? this.groundOff(prev, t) * (1 - w) + this.groundOff(cur, t) * w : this.groundOff(cur, t);
    // pose source rig: active actions only
    for (const id in this.actions) { this.actions[id].enabled = false; }
    const use = (s, weight) => {
      let a = this.actions[s.clip]; if (!a) { a = this.actions[s.clip] = this.mixer.clipAction(this.lib.clips[s.clip].clip); a.play(); }
      a.enabled = true; a.setEffectiveWeight(weight); a.time = this.clipTime(s, t); a.paused = true;
    };
    if (prev && w < 1) { use(prev, 1 - w); use(cur, w); } else use(cur, 1);
    // two segments may share a clip: handled because the shared action takes cur's time (prev weight dropped)
    if (prev && prev.clip === cur.clip) use(cur, 1);
    this.mixer.update(0);
    const sr = this.sb.root; if (sr) { sr.position.set(0, 0, 0); sr.quaternion.copy(this.srcRootQ); }
    // ground placement (blend positions + yaw during the fade)
    const g1 = this.ground(cur, t); let g = g1;
    if (prev && w < 1) {
      const g0 = this.ground(prev, t); let dy = g1.yaw - g0.yaw; while (dy > Math.PI) dy -= 2 * Math.PI; while (dy < -Math.PI) dy += 2 * Math.PI;
      g = { x: g0.x + (g1.x - g0.x) * w, z: g0.z + (g1.z - g0.z) * w, yaw: g0.yaw + dy * w };
    }
    this.root.position.set(g.x, this.root.position.y, g.z); this.root.rotation.set(0, g.yaw, 0);
    this.srcHolder.position.set(0, 0, 0); this.srcHolder.rotation.set(0, 0, 0);
    // the source rig lives in the actor's root frame (same yaw), so world deltas line up
    this.root.updateMatrixWorld(true);
    // retarget
    for (const n in this.rest) this.allBones[n].quaternion.copy(this.rest[n]);
    for (const k of ORDER) {
      const b = this.tb[k], s = this.sb[SRC[k]]; if (!b || !s) continue;
      s.getWorldQuaternion(_q); _q.multiply(this.off[k]);
      b.parent.getWorldQuaternion(_q2); b.quaternion.copy(_q2.invert().multiply(_q));
      if (k === 'hips') {
        // pelvis position in the actor frame, scaled to the target's leg length
        s.getWorldPosition(_v); this.root.worldToLocal(_v);
        _v.y -= go;
        _v.multiplyScalar(this.ratio);
        this.root.localToWorld(_v); b.parent.worldToLocal(_v); b.position.copy(_v);
      }
      b.updateMatrixWorld(true);
    }
    if (this.post) this.post(t, this);
    this.root.updateMatrixWorld(true);
  }

  // world-space helpers
  bone(k) { return this.tb[k]; }
  wpos(k) { return this.tb[k].getWorldPosition(new THREE.Vector3()); }

  // analytic two-bone IK on target arm/leg (S: 'L'|'R'), blend w, pole hint in world
  ik(limb, S, target, pole, w = 1) {
    const a = this.tb[(limb === 'arm' ? 'arm' : 'thigh') + S], b = this.tb[(limb === 'arm' ? 'fore' : 'shin') + S], c = this.tb[(limb === 'arm' ? 'hand' : 'foot') + S];
    const pa = a.getWorldPosition(new THREE.Vector3()), pb = b.getWorldPosition(new THREE.Vector3()), pc = c.getWorldPosition(new THREE.Vector3());
    const L1 = pa.distanceTo(pb), L2 = pb.distanceTo(pc);
    const T = target.clone(); const toT = T.clone().sub(pa); const d = Math.min(Math.max(toT.length(), 0.05), L1 + L2 - 1e-3);
    const dir = toT.normalize();
    const cosA = (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d); const angA = Math.acos(Math.min(1, Math.max(-1, cosA)));
    const toP = pole.clone().sub(pa); const bend = toP.sub(dir.clone().multiplyScalar(toP.dot(dir))).normalize();
    const elbow = pa.clone().add(dir.clone().multiplyScalar(Math.cos(angA) * L1)).add(bend.multiplyScalar(Math.sin(angA) * L1));
    const aim = (bone, from, to, child) => {
      const cur = child.getWorldPosition(new THREE.Vector3()).sub(from).normalize(); const want = to.clone().sub(from).normalize();
      const dq = new THREE.Quaternion().setFromUnitVectors(cur, want);
      const wq = bone.getWorldQuaternion(new THREE.Quaternion()); const full = dq.multiply(wq);
      const fk = wq.clone(); const res = fk.slerp(full, w);
      const pq = bone.parent.getWorldQuaternion(new THREE.Quaternion()); bone.quaternion.copy(pq.invert().multiply(res)); bone.updateMatrixWorld(true);
    };
    aim(a, pa, elbow, b);
    aim(b, b.getWorldPosition(new THREE.Vector3()), T.clone().lerp(pc, 0), c);
  }
}

// turn the head (and a little of the neck) so the eyes point at a world target; w = blend
// eyeL/eyeR: bone names used to find the face direction (eyes sit in front of the head joint)
Actor.prototype.lookAt = function (target, w = 1, eyes = ['eye_l_011', 'eye_r_013']) {
  const head = this.tb.head, neck = this.tb.neck; const el = this.allBones[eyes[0]], er = this.allBones[eyes[1]];
  if (!head || !el || !er || w <= 0) return;
  for (const [b, k] of [[neck, 0.35], [head, 0.75]]) {
    const hp = head.getWorldPosition(new THREE.Vector3());
    const em = el.getWorldPosition(new THREE.Vector3()).add(er.getWorldPosition(new THREE.Vector3())).multiplyScalar(0.5);
    const cur = em.sub(hp); cur.y = 0; cur.normalize(); const want = target.clone().sub(hp); want.y = 0; want.normalize();
    const curP = Math.atan2(el.getWorldPosition(new THREE.Vector3()).y - hp.y, 0.1); void curP;
    const dq = new THREE.Quaternion().setFromUnitVectors(cur, want);
    // pitch: compare elevation of target vs current eye line
    const tp = target.clone().sub(hp); const elev = Math.atan2(tp.y - 0.08, Math.hypot(tp.x, tp.z));
    const side = new THREE.Vector3().crossVectors(want, new THREE.Vector3(0, 1, 0)).normalize();
    const pq = new THREE.Quaternion().setFromAxisAngle(side, -elev * 0.6);
    const full = pq.multiply(dq); const id = new THREE.Quaternion(); const part = id.slerp(full, w * k);
    const wq = b.getWorldQuaternion(new THREE.Quaternion()); const nq = part.multiply(wq);
    const par = b.parent.getWorldQuaternion(new THREE.Quaternion()); b.quaternion.copy(par.invert().multiply(nq)); b.updateMatrixWorld(true);
  }
};

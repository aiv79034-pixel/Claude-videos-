// Shot timeline for "The Elevator" — everything is a pure function of t (seconds), timed to audio/words.json.
import * as THREE from 'three';
import { L } from './world/lobby.js';
import { STREET_ORIGIN } from './world/street.js';
import { Face, blinkAt } from './anim/face.js';
import { cupTex, newsTex } from './brand.js';

export const DURATION = 31.6;
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ss = (a, b, x) => { const k = clamp((x - a) / (b - a)); return k * k * (3 - 2 * k); };
const sst = (k) => k * k * k * (k * (k * 6 - 15) + 10);
const PI = Math.PI;
const SO = STREET_ORIGIN;

// handheld drift: tiny smooth noise in metres / radians
function shake(t, amp = 1) {
  const n = (f, p) => Math.sin(t * f + p) * 0.6 + Math.sin(t * f * 2.13 + p * 1.7) * 0.3 + Math.sin(t * f * 4.7 + p * 0.3) * 0.1;
  return [n(0.9, 1.3) * 0.006 * amp, n(1.1, 4.1) * 0.005 * amp, n(0.7, 2.2) * 0.004 * amp];
}

export class Story {
  constructor(c) {
    Object.assign(this, c);
    const { xander: X, eric: E, lobby, scene } = this;
    this.face = new Face(E);
    // ---------- lighting rigs ----------
    this.key = new THREE.SpotLight(0xffe6cc, 12, 16, 0.75, 1.0, 1.6); this.key.castShadow = true; this.key.shadow.mapSize.set(1024, 1024); this.key.shadow.bias = -0.0005; this.key.shadow.normalBias = 0.02;
    lobby.group.add(this.key); lobby.group.add(this.key.target);
    this.camLight = new THREE.PointLight(0xffe8d0, 0, 3, 2); scene.add(this.camLight); // soft eye-light near camera for close-ups
    // ---------- props ----------
    const cup = new THREE.Group();
    const body = new THREE.Mesh(new THREE.CylinderGeometry(0.043, 0.032, 0.13, 32, 1, true), new THREE.MeshStandardMaterial({ color: 0xf4f1ea, roughness: 0.7, side: THREE.DoubleSide })); cup.add(body);
    const sleeve = new THREE.Mesh(new THREE.CylinderGeometry(0.0445, 0.037, 0.06, 32, 1, true), new THREE.MeshStandardMaterial({ map: cupTex(), roughness: 0.85 })); sleeve.position.y = -0.005; sleeve.rotation.y = -0.9; cup.add(sleeve);
    const lid = new THREE.Mesh(new THREE.CylinderGeometry(0.046, 0.045, 0.014, 32), new THREE.MeshStandardMaterial({ color: 0x2a201a, roughness: 0.5 })); lid.position.y = 0.071; cup.add(lid);
    cup.traverse((o) => { o.castShadow = true; }); scene.add(cup); this.cup = cup;
    const nt = newsTex(); const paper = new THREE.Group();
    const pm = new THREE.MeshStandardMaterial({ map: nt, roughness: 0.95, side: THREE.DoubleSide });
    for (const sx of [-1, 1]) {
      const g = new THREE.PlaneGeometry(0.29, 0.4); const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setX(i, sx < 0 ? uv.getX(i) * 0.5 : 0.5 + uv.getX(i) * 0.5);
      const m = new THREE.Mesh(g, pm); m.position.x = sx * 0.143; m.rotation.y = sx * 0.22; m.castShadow = true; paper.add(m);
    }
    scene.add(paper); this.paper = paper;
    // cobwebs + dust for the "ten years later" ending
    this.webs = new THREE.Group(); lobby.group.add(this.webs);
    const webTex = (() => {
      const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d'); g.strokeStyle = 'rgba(235,235,235,0.32)'; g.lineWidth = 1.0;
      const cx = 0, cy = 0; for (let a = 0; a <= 12; a++) { const an = a / 12 * PI / 2; g.beginPath(); g.moveTo(cx, cy); g.lineTo(Math.cos(an) * 720, Math.sin(an) * 720); g.stroke(); }
      for (let r = 30; r < 700; r *= 1.22) { g.beginPath(); for (let a = 0; a <= 12; a++) { const an = a / 12 * PI / 2, rr = r * (0.92 + 0.08 * Math.sin(a * 2.7 + r)); const x = Math.cos(an) * rr, y = Math.sin(an) * rr; a ? g.lineTo(x, y) : g.moveTo(x, y); } g.stroke(); }
      const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
    })();
    const webM = new THREE.MeshStandardMaterial({ map: webTex, transparent: true, depthWrite: false, side: THREE.DoubleSide, roughness: 1, emissive: 0x555555, emissiveMap: webTex, emissiveIntensity: 0.4 });
    const web = (w, h, pos, rot) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), webM); m.position.copy(pos); m.rotation.set(...rot); this.webs.add(m); return m; };
    // corners of the portal and the cab, plus one from Eric's elbow to the door frame (placed per frame)
    web(0.42, 0.42, V(-0.55 + 0.21, L.doorH - 0.21, -0.02), [0, 0, -PI / 2]);
    web(0.36, 0.36, V(0.55 - 0.18, L.doorH - 0.18, -0.02), [0, 0, PI]);
    web(0.5, 0.5, V(-0.82, 2.15, -1.55), [0, PI / 2, PI]);
    web(0.45, 0.45, V(0.82, 2.2, -1.6), [0, -PI / 2, PI]);
    web(0.3, 0.3, V(-0.62, 1.32, -0.3), [0, 0.4, 0.3]);
    this.webs.visible = false;
    const N = 260, dp = new Float32Array(N * 3); for (let i = 0; i < N; i++) { dp[i * 3] = (Math.sin(i * 12.9898) * 43758.5453 % 1) * 1.6 - 0.8; dp[i * 3 + 1] = (Math.sin(i * 78.233) * 12345.678 % 1 + 1) % 1 * 2.4; dp[i * 3 + 2] = -((Math.sin(i * 3.7) * 9876.5 % 1 + 1) % 1) * 1.7; }
    const dg = new THREE.BufferGeometry(); dg.setAttribute('position', new THREE.BufferAttribute(dp, 3)); this.dust0 = dp.slice();
    this.dust = new THREE.Points(dg, new THREE.PointsMaterial({ color: 0xfff0d0, size: 0.008, transparent: true, opacity: 0.7, depthWrite: false })); this.dust.position.z = -0.17; lobby.group.add(this.dust); this.dust.visible = false;
    // Eric's resting colours (to grey him for the ending)
    this.ericMats = []; E.model.traverse((o) => { if (o.isMesh) for (const m of [].concat(o.material)) this.ericMats.push([m, m.color.clone()]); });

    // ---------- performances ----------
    const xs = []; const P = (x, z, face) => ({ x, z, face });
    // walk in from the far end, awkward jog, stop
    xs.push({ t0: 0, clip: '105_29-normalwalk', ct0: 4.2, place: P(0.3, 13.8, PI) });
    xs.push({ t0: 3.72, clip: '77_10-careful-run', ct0: 3.45, fade: 0.3 });
    xs.push({ t0: 5.0, clip: '104_56-runstop', ct0: 0.9, fade: 0.3 });
    xs.push({ t0: 7.0, clip: '113_21-standing-still', ct0: 0.5, fade: 0.6, inPlace: true });
    // first: slow down, slower, tie your shoe
    xs.push({ t0: 10.1, clip: '104_35-slowwalk', ct0: 1.2, fade: 0.6 });
    xs.push({ t0: 11.95, clip: '132_45-walk-slow', ct0: 2.0, rate: 0.5, fade: 0.4 });
    xs.push({ t0: 12.95, clip: '115_06-picking-box-up-bending-knees', ct0: 0.35, rate: 0.9, ctEnd: 0.8, fade: 0.35, inPlace: true });
    xs.push({ t0: 13.45, clip: '115_06-picking-box-up-bending-knees', ct0: 0.78, rate: 0.12, ctEnd: 0.98, fade: 0.15, inPlace: true });
    // second: coffee machine, drink, newspaper on the bench
    xs.push({ t0: 14.6, clip: '113_21-standing-still', ct0: 1.0, place: P(L.W / 2 - 1.12, L.coffeeZ - 0.05, PI / 2), fade: 0, inPlace: true });
    xs.push({ t0: 16.6, clip: '79_41-sipping-coffee', ct0: 3.85, place: P(L.W / 2 - 1.3, L.coffeeZ + 0.4, -PI * 0.75), fade: 0, inPlace: true });
    xs.push({ t0: 17.55, clip: '114_05-sitting-in-chair', ct0: 3.0, rate: 0.6, place: P(-L.W / 2 + 0.62, L.benchZ, PI / 2), fade: 0, inPlace: true });
    // third: doors close -> spring into a jog toward the exit
    xs.push({ t0: 21.4, clip: '104_55-startrun', ct0: 1.65, place: P(-1.4, L.benchZ + 0.6, 0.15), fade: 0 });
    // street montage (street frame: run along +x on the sidewalk)
    xs.push({ t0: 22.6, clip: '104_01-jogthrough', ct0: 0.85, place: P(SO.x - 4, 2.3, PI / 2), fade: 0 });
    xs.push({ t0: 23.9, clip: '104_01-jogthrough', ct0: 1.1, place: P(SO.x - 14, 2.0, PI / 2), fade: 0 });
    xs.push({ t0: 24.9, clip: '104_01-jogthrough', ct0: 0.9, place: P(SO.x + 14, 2.4, PI / 2), fade: 0 });
    X.seq(xs);
    X.post = (t, A) => {
      if (t >= 16.62 && t < 17.58) { // sip: bring the cup to the mouth
        const w = ss(16.75, 17.05, t) * (1 - ss(17.4, 17.58, t));
        const L_ = A.wpos('thighL'), R_ = A.wpos('thighR'); const f = V().crossVectors(L_.sub(R_), V(0, 1, 0)).normalize();
        const m = A.wpos('head').add(f.multiplyScalar(0.15)).add(V(0, -0.13, 0)).add(V().crossVectors(V(0, 1, 0), f).multiplyScalar(-0.06));
        if (w > 0) A.ik('arm', 'R', m, A.wpos('armR').add(V(0, -1, 0)).add(f.clone().multiplyScalar(-2)), w);
      }
      if (t >= 14.6 && t < 16.62) { // press the button, then take the cup from the dispenser
        const mx = L.W / 2 - 0.68; const btn = V(mx, 1.22, L.coffeeZ + 0.16), disp = V(mx, 0.98, L.coffeeZ - 0.02);
        const w1 = ss(14.75, 15.05, t) * (1 - ss(15.3, 15.45, t)), w2 = ss(15.4, 15.65, t) * (1 - ss(16.0, 16.4, t));
        const T = w1 >= w2 ? btn : disp; const w = Math.max(w1, w2);
        if (w > 0) A.ik('arm', 'R', T, A.wpos('armR').add(V(-0.3, -1, -0.6)), w);
      }
    };
    // Eric: idles in the cab with his arm on the door edge
    const ePos = P(-0.05, -0.62, 0);
    E.seq([
      { t0: 0, clip: '137_28-normal-wait', ct0: 1.0, place: ePos, inPlace: true },
      
      { t0: 26.0, clip: '113_21-standing-still', ct0: 2.0, rate: 0.35, place: ePos, inPlace: true, fade: 0 },
    ]);
    this.F = {};
    E.post = (t, A) => {
      const lt = this.ericLook(t); if (lt) A.lookAt(lt[0], lt[1]);
      const hold = this.holdW(t);
      if (hold > 0) {
        const T = V(-0.5, 1.12, -0.2 - 0.17); A.root.parent.localToWorld(T);
        const sh = A.wpos('armR'); const pole = sh.clone().add(V(0.15, -1, -0.5));
        A.ik('arm', 'R', T, pole, hold);
      }
      this.face.apply(this.F);
    };
    this.shots = this.buildShots();
  }

  // where Eric's head points: [target, weight]
  ericLook(t) {
    const X = this.xander;
    if (t < 20.3) { const h = X.wpos('head'); return [h, t >= 14.6 && t < 17.58 ? 0.5 : 0.85]; }
    if (t < 26) return [V(0, 1.6, 6), 0.6];
    const k = ss(29.0, 29.7, t); return [V(0.15 * k, 1.55 + 0.05 * (1 - k), 5), 0.4 + 0.5 * k];
  }
  // how much Eric's hand is on the door (IK weight)
  holdW(t) { if (t < 20.25) return 1; if (t < 26) return 1 - ss(20.25, 20.65, t); return 1; }
  doorsAt(t) { if (t < 20.62) return 1; if (t < 26) return 1 - ss(20.62, 21.45, t); return ss(27.35, 28.4, t); }

  buildShots() {
    const X = this.xander, E = this.eric; const xh = () => X.wpos('hips'), eh = () => E.wpos('head');
    const S = [];
    const add = (t0, t1, o) => S.push({ t0, t1, ...o });
    // 1 — wide from the far end, push in
    add(0, 3.05, { set: 'lobby', cam: (t, u) => ({ p: V(0.7, 1.75, 16.75 - 0.7 * sst(u)), l: V(0.05, 1.4, 0), fov: 42 }) });
    // 2 — side track on the awkward jog
    add(3.05, 5.15, { set: 'lobby', cam: (t, u) => { const h = xh(); return { p: V(-2.85, 1.1, h.z + 1.4), l: V(h.x, 1.0, h.z - 0.3), fov: 46 }; } });
    // 3 — that's a mistake: front medium as he stops
    add(5.15, 6.62, { set: 'lobby', cam: (t, u) => { const h = xh(); return { p: V(h.x - 0.25, 1.5, h.z - 2.8 + 0.25 * u), l: V(h.x, 1.25, h.z), fov: 30 }; }, eye: 1 });
    // 4 — Eric watching the jog: close-up, eyes tracking
    add(6.62, 8.42, { set: 'lobby', cam: (t, u) => { const h = eh(); return { p: V(h.x + 0.12, h.y + 0.05, h.z + 1.75 - 0.15 * u), l: V(h.x - 0.05, h.y - 0.08, h.z), fov: 26 }; } });
    // 5 — three steps: from inside the cab over Eric's shoulder down the hall
    add(8.42, 10.12, { set: 'lobby', cam: (t, u) => ({ p: V(0.3, 1.64, -1.66 + 0.08 * u), l: V(-0.12, 1.25, 8), fov: 42 }) });
    // 6 — slow down: front tracking, camera backs away
    add(10.12, 11.92, { set: 'lobby', cam: (t, u) => { const h = xh(); return { p: V(h.x + 0.5, 1.45, h.z - 2.6), l: V(h.x, 1.2, h.z), fov: 32 }; }, eye: 1 });
    // 7 — slower: low feet-level side shot
    add(11.92, 12.95, { set: 'lobby', cam: (t, u) => { const h = xh(); return { p: V(h.x - 2.3, 0.4, h.z - 0.6), l: V(h.x, 0.55, h.z - 0.2), fov: 40 }; } });
    // 8 — tie your shoe: low 3/4 front, creeping in
    add(12.95, 14.62, { set: 'lobby', cam: (t, u) => { const h = xh(); return { p: V(h.x + 1.3, 0.8, h.z - 2.2 + 0.25 * u), l: V(h.x, 0.55, h.z), fov: 38 }; }, eye: 1 });
    // 9 — buy a coffee: over the machine's shoulder
    add(14.62, 16.62, { set: 'lobby', cam: (t, u) => ({ p: V(L.W / 2 - 2.5 + 0.15 * u, 1.55, L.coffeeZ + 1.9), l: V(L.W / 2 - 0.85, 1.1, L.coffeeZ - 0.1), fov: 34 }), eye: 1 });
    // 10 — drink it: close-up with the branded cup
    add(16.62, 17.58, { set: 'lobby', cam: (t, u) => { const h = X.wpos('head'); return { p: V(h.x - 0.45, h.y - 0.02, h.z - 1.55 + 0.1 * u), l: V(h.x, h.y - 0.15, h.z), fov: 28 }; }, eye: 1 });
    // 11 — newspaper on the bench, Eric still holding the door in the background
    add(17.58, 18.75, { set: 'lobby', cam: (t, u) => ({ p: V(-0.75 - 0.12 * u, 1.3, L.benchZ + 0.45), l: V(-L.W / 2 + 0.78, 1.1, L.benchZ + 0.02), fov: 34 }), eye: 1 });
    add(18.75, 19.72, { set: 'lobby', cam: (t, u) => ({ p: V(1.25, 1.6, 13.2 - 0.4 * u), l: V(-1.3, 1.0, 3.3), fov: 44 }) });
    // 12 — the doors close: Eric drops his arm
    add(19.72, 21.45, { set: 'lobby', cam: (t, u) => ({ p: V(0.25, 1.55, 3.6 - 0.5 * sst(u)), l: V(0, 1.35, -0.4), fov: 32 }) });
    // 13 — start jogging: springs toward camera / exit
    add(21.45, 22.65, { set: 'lobby', cam: (t, u) => { const h = xh(); return { p: V(0.6, 1.35, Math.max(h.z + 3.6, 9.5)), l: V(h.x, 1.2, h.z), fov: 34 }; } });
    // 14 — jog home (day street), side track
    add(22.65, 23.95, { set: 'street', mood: 'day', cam: (t, u) => { const h = xh(); return { p: V(h.x + 0.6, 1.4, 8.5), l: V(h.x + 0.6, 1.9, 1.5), fov: 40 }; } });
    // 15 — dusk, low front
    add(23.95, 24.95, { set: 'street', mood: 'dusk', cam: (t, u) => { const h = xh(); return { p: V(h.x + 4.2, 0.7, 3.6), l: V(h.x, 1.3, 2.2), fov: 38 }; } });
    // 16 — night, wide with the neon, fade out
    add(24.95, 26.3, { set: 'street', mood: 'night', fadeOut: [25.85, 26.3], cam: (t, u) => { const h = xh(); return { p: V(h.x - 1.8, 1.7, 9.5), l: V(h.x + 1.5, 2.2, 1), fov: 44 }; } });
    // 17 — ten years later: black, fade up on the dusty doors, they open
    add(26.3, 28.62, { set: 'lobby', old: 1, fadeIn: [26.95, 27.5], cam: (t, u) => ({ p: V(0.05, 1.55, 3.4 - 0.55 * sst(u)), l: V(0, 1.35, -0.6), fov: 32 }) });
    // 18 — still holding it: close-up, eyes find the lens
    add(28.62, DURATION, { set: 'lobby', old: 1, eye: 0.6, cam: (t, u) => { const h = eh(); return { p: V(h.x + 0.15, h.y + 0.03, h.z + 1.6 - 0.25 * sst(u)), l: V(h.x, h.y - 0.06, h.z), fov: 26 }; } });
    return S;
  }

  update(t) {
    const shot = this.shots.find((s) => t >= s.t0 && t < s.t1) || this.shots[this.shots.length - 1];
    const u = (t - shot.t0) / (shot.t1 - shot.t0);
    const { lobby, street, xander: X, eric: E, scene, camera, grade } = this;
    const inLobby = shot.set === 'lobby';
    lobby.group.visible = inLobby; street.group.visible = !inLobby; E.root.visible = inLobby;
    X.root.visible = !(shot.old);
    // world state
    lobby.setDoors(this.doorsAt(t));
    const old = !!shot.old;
    this.webs.visible = old; this.dust.visible = old;
    for (const [m, c] of this.ericMats) m.color.copy(c).multiplyScalar(old ? 0.82 : 1);
    const flick = old ? 0.55 + 0.45 * (Math.sin(t * 37) > 0.93 ? 0.3 : 1) : 1;
    lobby.cabLight.intensity = 2.5 * flick * (old ? 0.6 : 1); lobby.cabFill.intensity = 0.5 * flick; lobby.panelM.emissiveIntensity = 0.5 * flick * (old ? 0.6 : 1);
    for (const l of lobby.lights) l.intensity = old ? 1.4 : 4;
    scene.environmentIntensity = inLobby ? (old ? 0.18 : 0.35) : ({ day: 0.6, dusk: 0.22, night: 0.05 })[shot.mood];
    if (!inLobby) {
      const [sky, fogD] = street.setMood(shot.mood, X.wpos('hips').x - SO.x);
      scene.background = new THREE.Color(sky); scene.fog = new THREE.FogExp2(sky, fogD * 0.04);
    } else { scene.background = new THREE.Color(0x0b0a09); scene.fog = old ? new THREE.FogExp2(0x2a2520, 0.05) : null; }
    // Eric face performance
    this.F = this.ericFace(t);
    // actors
    X.update(t); E.update(t);
    // props
    this.updateProps(t);
    if (old) { const dp = this.dust.geometry.attributes.position; for (let i = 0; i < dp.count; i++) { dp.setY(i, (this.dust0[i * 3 + 1] + t * 0.03 + Math.sin(i + t * 0.4) * 0.02) % 2.4); dp.setX(i, this.dust0[i * 3] + Math.sin(i * 1.3 + t * 0.3) * 0.05); } dp.needsUpdate = true; }
    // camera
    const c = shot.cam(t, u); const sh = shake(t, shot.set === 'street' ? 1.6 : 1);
    camera.position.copy(c.p).add(V(sh[0], sh[1], 0)); camera.lookAt(c.l); camera.rotateZ(sh[2]);
    camera.fov = c.fov; camera.updateProjectionMatrix();
    // key light follows the subject
    const subj = shot.subj === 'eric' || (shot.subj === undefined && shot === this.shots[3]) || old ? E.wpos('head') : X.wpos('head');
    { // key from the camera side, 40 deg off axis and above, so faces toward camera are softly lit
      const d = camera.position.clone().sub(subj); d.y = 0; d.normalize().applyAxisAngle(V(0, 1, 0), 0.7);
      this.key.position.set(subj.x + d.x * 2.2, Math.min(3.1, subj.y + 1.7), subj.z + d.z * 2.2); this.key.target.position.set(subj.x, subj.y - 0.3, subj.z); this.key.intensity = old ? 6 : 12; }
    this.camLight.intensity = 0.12 + (shot.eye || 0) * 0.08; this.camLight.position.copy(camera.position).add(V(0.3, 0.25, 0).applyQuaternion(camera.quaternion));
    // grade
    let fade = 0;
    if (shot.fadeOut) fade = ss(shot.fadeOut[0], shot.fadeOut[1], t);
    if (shot.fadeIn) fade = 1 - ss(shot.fadeIn[0], shot.fadeIn[1], t);
    grade.uniforms.fade.value = fade;
    grade.uniforms.warm.value = old ? -0.01 : 0.03; grade.uniforms.sat.value = old ? 0.75 : shot.set === 'street' ? 1.1 : 1.05;
    grade.uniforms.vig.value = old ? 0.5 : 0.32;
    this.overlay = { wm: 1 - fade, end: this.endCard ? this.endCard(t) : ss(29.95, 30.55, t) };
  }

  ericFace(t) {
    const F = { blink: blinkAt(t, 3), smile: 0.1, look: [0, 0] };
    if (t >= 6.62 && t < 8.42) { // tracking the jogger: eyes drift down-hall then back
      F.look = [0.35 * Math.sin((t - 6.62) * 2.4), -0.15]; F.browL = 0.25; F.browR = 0.25; F.smile = 0.05;
    } else if (t < 20) { F.look = [0.1, -0.1]; F.smile = t > 14 ? -0.05 : 0.1; F.browAng = t > 14 ? 0.3 : 0; F.squint = t > 14 ? 0.3 : 0; }
    if (t >= 26.3) { // ten years later
      F.lids = 0.32; F.smile = -0.1; F.look = [0, -0.05];
      const k = ss(29.0, 29.6, t); F.look = [0.0 * k, -0.05 * (1 - k)]; F.browL = 0.15 * k; F.browR = 0.15 * k;
      F.blink = Math.max(blinkAt(t, 7), ss(29.95, 30.0, t) * (1 - ss(30.15, 30.2, t)));
    }
    return F;
  }

  placeArmWeb() {
    const E = this.eric; const el = E.wpos('foreR'), hd = E.wpos('handR'); const fr = V(-0.6, 1.0, -0.13);
    const a = el.clone().lerp(hd, 0.4); const m = this.armWeb; const lg = this.lobby.group;
    lg.worldToLocal(a); m.position.copy(a.clone().add(fr).multiplyScalar(0.5)); m.lookAt(lg.localToWorld(V(m.position.x, m.position.y, m.position.z + 1)));
    m.scale.setScalar(Math.max(0.3, a.distanceTo(fr)) * 1.6);
  }

  updateProps(t) {
    const X = this.xander; const cup = this.cup, paper = this.paper;
    // cup: in the right hand from the moment he takes it until the bench
    cup.visible = t >= 15.72 && t < 17.58 && X.root.visible && this.lobby.group.visible;
    if (cup.visible) {
      const h = X.wpos('handR'); const hd = X.wpos('middle1R'); const dir = hd.clone().sub(h).normalize();
      cup.position.copy(h).add(dir.multiplyScalar(0.06)); cup.position.y -= 0.01;
      const head = X.wpos('head'); const tilt = ss(0.32, 0.12, head.distanceTo(h)) * 0.9;
      const fw = head.clone().sub(h); fw.y = 0; fw.normalize();
      cup.quaternion.setFromAxisAngle(V(fw.z, 0, -fw.x), tilt);
    }
    // newspaper between both hands while seated
    paper.visible = t >= 17.58 && t < 21.45 && X.root.visible && this.lobby.group.visible;
    if (paper.visible) {
      const l = X.wpos('handL'), r = X.wpos('handR'); const mid = l.clone().add(r).multiplyScalar(0.5);
      const xa = l.clone().sub(r); const w = xa.length(); xa.normalize();
      const hf = X.wpos('head').sub(mid); hf.y = 0; hf.normalize(); // toward reader
      const za = hf.clone().negate(); const xa2 = V().crossVectors(V(0, 1, 0), za).normalize(); const ya = V().crossVectors(za, xa2);
      paper.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(xa2, ya, za)); paper.rotateX(-0.25);
      paper.position.copy(mid).add(V(0, 0.12, 0)); paper.scale.setScalar(clamp(w / 0.5, 0.9, 1.3));
    }
  }
}

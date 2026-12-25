// "The Fridge Light" — full choreography. Every beat is keyed to narration word times (cues.js).
// One continuous camera (camera/rig.js keys below). World state + Pip's pose are pure functions of t.
import * as THREE from 'three';
import { clamp, lerp, ramp, pulse, smoother, smooth, easeOut, easeIn, backOut, settle, noise1, track } from '../core/time.js';
import { P, idle, walk, mixPose, addJ, blinkAt } from '../characters/poses.js';
import { book as makeBook, sunglasses, nightcap, streetLamp, Puffs } from '../env/props.js';
import { ink } from '../render/outline.js';
import { C, E, DURATION, lineStart } from './cues.js';
import { pathMover } from './path.js';
import { kelvin } from '../render/lights.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const PI = Math.PI;

// ---------------- beat times (from words.json) ----------------
const T = {
  died: C(0, 'died'), normal: C(1, 'normal'), bulb: C(1, 'bulb'), not: C(2, 'not'), people2: C(2, 'people'),
  walk: C(3, 'walk'), open: C(3, 'open'), fridge: C(3, 'fridge'),
  fl: C(4, 'fridge'), free: C(4, 'free'), unl: C(4, 'unlimited'), slightly: C(4, 'slightly'), cold: C(4, 'cold'),
  problem: C(5, 'problem'), it: C(5, 'it'), door5: C(5, 'door'), open5: C(5, 'open'),
  so6: C(6, 'so'), sensible: C(6, 'sensible'), drag: C(6, 'drag'), bedroom6: C(6, 'bedroom'),
  now: C(7, 'now'), bright: C(7, 'bright'), milk: C(7, 'milk'), warm: C(7, 'warm'), meter: C(7, 'meter'), spinning: C(7, 'spinning'), take: C(7, 'take'), off7: C(7, 'off'),
  still: C(8, 'still'), not8: C(8, 'not'), bright8: C(8, 'bright'), enough: C(8, 'enough'),
  go: C(9, 'go'), borrow: C(9, 'borrow'), lamp: C(9, 'lamp'),
  next: C(10, 'next'), one: C(10, 'one'), all: C(11, 'all'), them: C(11, 'them'),
  town: C(12, 'town'), dark: C(12, 'dark'), confident: C(12, 'confident'), bedroom12: C(12, 'bedroom'),
  notice: C(13, 'notice'), sw: C(13, 'switch'), off14: C(14, 'off'), always: C(15, 'always'), off15: C(15, 'off'),
  back: C(16, 'back'), except: C(16, 'except'), fridge16: C(16, 'fridge'), stays: C(17, 'stays'), two: C(17, 'two'), lot: C(17, 'lot'),
};
// derived action times
const A = {
  lean: T.died - 0.32,              // shoulder hits the switch
  click1: T.died - 0.08,            // light dies on "died"
  walk0: T.walk - 0.12, walk1: T.open + 0.02,
  door0: T.open - 0.02, door1: T.fridge + 0.12,
  close0: T.it - 0.3, close1: T.it + 0.12, reopen0: T.open5 - 0.2, reopen1: T.open5 + 0.08,
  tuck0: T.so6 - 0.05, tuck1: T.so6 + 0.45, shut0: T.so6 + 0.35, shut1: T.so6 + 0.7,
  grab0: T.sensible + 0.25, grab1: T.drag - 0.25, drag0: T.drag - 0.25, drag1: T.bedroom6 + 0.95,
  toss0: T.bedroom6 + 0.98, toss1: T.bedroom6 + 1.35,
  open7a: T.now - 0.35, open7b: T.bright - 0.05, sit0: T.now - 0.05, sit1: T.bright + 0.3,
  stand0: T.enough + 0.35, run0: T.enough + 0.55, run1: T.lamp - 0.32,
  yank: T.lamp - 0.02, carry0: T.lamp + 0.22, hop0: T.lamp + 0.4, hop1: T.one - 0.12, yank2: T.one + 0.02,
  bundle0: T.them + 0.25, bundle1: T.dark - 0.05,
  flick: T.off15 + 0.3,
  return0: T.back - 0.5, return1: T.back + 0.15,
  bedTeleport: T.fridge16 + 0.45,
};

const FR_KITCHEN = V(0.55, 0, -2.6);
const FR_BED = V(-1.45, 0, -1.6); // final, facing -x
const BED_SIT = V(-2.48, 0, -1.2);
const SWITCH = V(-0.08, 1.0, -0.26);
const LAMP_A = V(-1.85, -0.04, 3.5), LAMP_B = V(0.05, -0.04, 3.5);
const STREET_X = [4.5, 9, 13.5, 18, 22.5, -6, -10.5, -15];

function groundY(x, z) { if (z < 0.05 && x > -4.1 && x < 3.5) return 0; if (z > 2.9 && z < 4.6) return -0.04; return -0.06; }

export class Story {
  constructor(w) {
    this.w = w; this.duration = DURATION; this.T = T; this.A = A;
    const { scene, pip, house, town } = w;
    // book (held / tucked / on bed)
    this.book = makeBook(); ink(this.book, 3.2); scene.add(this.book); this.bookS = 0.62;
    // accessories
    this.shades = sunglasses(); ink(this.shades, 3.0); pip.j.head.add(this.shades); this.shades.position.set(-0.015, 0.074, 0.105); this.shades.scale.setScalar(0.42);
    this.cap = nightcap(new THREE.MeshStandardMaterial({ color: 0x5b7fb0, roughness: 0.9 })); ink(this.cap, 3.5); scene.add(this.cap);
    // lamps: street lamps from town (A,B + others) + bedroom display set + bundle on Pip
    this.lamps = town.lamps;
    const xs = [LAMP_A.x, LAMP_B.x, ...STREET_X];
    this.lamps.forEach((l, i) => { l.position.set(xs[i] ?? 30 + i * 4, -0.04, 3.5); l.userData.home = l.position.clone(); });
    this.roomLamps = [];
    const roomSpots = [[-3.45, 0.95, 0.05, 0.05], [-2.95, 0.8, -0.05, -0.04], [-2.45, 1.35, 0.1, 0.02], [-2.0, 1.95, 0.16, -0.05], [-1.15, 2.2, 0.2, 0.04], [-3.2, 2.15, 0.18, 0.06]];
    for (const [x, y, pitch, yaw] of roomSpots) {
      const l = streetLamp(); ink(l, 3.4); l.visible = false; scene.add(l);
      l.position.set(x, y, -2.85); l.rotation.set(PI / 2 - pitch, yaw, 0); this.roomLamps.push(l);
      l.userData.glassM.emissiveIntensity = 6;
    }
    this.bundle = [];
    for (let i = 0; i < 5; i++) { const l = streetLamp(); ink(l, 3.4); l.visible = false; scene.add(l); this.bundle.push(l); }
    // FX pools
    this.dust = new Puffs(scene, 0x8a6a4c, 48, 0.85);
    this.smoke = new Puffs(scene, 0x55585c, 24, 0.7);
    this.breath = new Puffs(scene, 0xe8f2ff, 12, 0.55);
    this.steam = new Puffs(scene, 0xf2f2f2, 12, 0.45);
    this.sparks = new Puffs(scene, 0xffd27a, 12, 1.0);
    this.sparks.items.forEach((it) => { it.m.material = new THREE.MeshBasicMaterial({ color: 0xffe2a0, transparent: true }); });
    // nested movers
    this.runOut = pathMover([[BED_SIT.x + 0.12, BED_SIT.z], [-1.75, -0.35], [-0.95, 0.85], [-0.95, 2.4], [-1.45, 3.0], [-1.85, 3.05]], A.run0, A.run1, { ease: (u) => smooth(u) * 0.15 + u * 0.85 });
    this.walkKitchen = pathMover([[-0.27, -0.45], [-0.55, -1.1], [-0.1, -1.5], [0.4, -1.55], [0.88, -1.62]], A.walk0, A.walk1);
    this.bundleWalk = pathMover([[-0.9, 3.0], [-0.92, 1.4], [-0.95, 0.2], [-1.05, -0.55]], A.bundle0, A.bundle1 + 0.6, { ease: (u) => u });
    this.strollOut = pathMover([[-0.4, -0.68], [-0.75, -0.2], [-0.9, 0.7], [-0.9, 1.45]], A.return0, A.return1 + 0.6);
    // drag path for the fridge (centre of fridge footprint), yaw keyed
    this.dragPath = pathMover([[FR_KITCHEN.x, FR_KITCHEN.z], [0.55, -1.5], [-0.1, -1.5], [-0.9, -1.55], [FR_BED.x, FR_BED.z]], A.drag0, A.drag1, { ease: (u) => smoother(u) * 0.6 + u * 0.4 });
    this.cues = this.sfxCues();
  }

  // ---------------- camera (one continuous take) ----------------
  cameraKeys() {
    const k = (t, pos, look, fov, dof = 0, roll = 0) => ({ t, pos, look, fov, dof, roll });
    return [
      k(0.0, [-1.75, 1.66, 0.2], [-1.9, 1.86, -1.3], 34, 0.0),
      k(1.55, [-1.72, 1.6, 0.32], [-1.8, 1.8, -1.3], 34, 0.0),
      k(2.85, [-1.95, 1.32, 0.15], [-0.35, 1.1, -0.5], 36, 0.0),
      k(T.bulb, [-1.85, 1.28, 0.05], [-0.35, 1.25, -0.5], 34, 0.0, -1),
      k(T.people2 + 0.25, [-1.18, 1.3, -0.08], [-0.3, 1.22, -0.47], 31, 0.0022, -2),
      k(A.walk0 + 0.35, [-1.55, 1.48, 0.6], [-0.4, 1.05, -1.1], 36, 0.0),
      k(A.walk0 + 0.85, [0.1, 1.55, 1.1], [0.45, 1.0, -1.6], 38, 0.0),
      k(A.walk1 + 0.2, [2.1, 1.48, -0.55], [0.8, 1.05, -1.9], 38, 0.0),
      k(T.fl, [2.6, 1.35, -1.75], [0.9, 1.15, -1.8], 35, 0.0012),
      k(T.cold + 0.4, [2.4, 1.3, -1.85], [0.9, 1.18, -1.72], 32, 0.0016, 1.5),
      k(T.open5 + 0.2, [2.55, 1.38, -1.5], [0.7, 1.05, -1.95], 36, 0.0012, 0.5),
      k(A.grab0 + 0.2, [2.3, 1.55, -0.5], [0.5, 0.9, -2.0], 38, 0.0),
      k(A.drag0 + 0.6, [0.6, 1.75, 1.3], [0.15, 0.9, -1.5], 38, 0.0),
      k((A.drag0 + A.drag1) / 2 + 0.15, [-1.3, 1.65, 0.7], [-0.4, 0.85, -1.5], 40, 0.0),
      k(A.drag1 + 0.05, [-2.6, 1.5, 1.0], [-1.8, 0.9, -1.4], 40, 0.0),
      k(T.warm + 0.05, [-2.85, 1.32, 0.4], [-2.0, 0.95, -1.55], 36, 0.0012),
      k(T.meter - 0.5, [-3.6, 1.55, 1.5], [-4.75, 1.3, 0.05], 38, 0.0),
      k(T.spinning, [-5.55, 1.45, -0.32], [-4.36, 1.32, -1.2], 32, 0.0018),
      k(T.take + 0.12, [-5.3, 1.43, -0.72], [-4.36, 1.35, -1.2], 29, 0.0025, -2),
      k(T.take + 0.55, [-5.0, 1.45, 1.05], [-2.4, 1.0, -0.6], 36, 0.0),
      k(T.still + 0.1, [-3.0, 1.3, 1.25], [-2.3, 0.95, -1.0], 36, 0.0),
      k(T.not8 + 0.1, [-1.3, 1.2, -0.62], [-2.42, 0.88, -1.2], 36, 0.0018),
      k(A.stand0, [-1.42, 1.15, -0.75], [-2.42, 0.9, -1.2], 33, 0.002, 1),
      k(A.run0 + 0.2, [-1.05, 1.5, -0.4], [-2.0, 0.95, -0.6], 36, 0.0),
      k(A.run0 + 0.75, [-0.1, 1.55, 1.6], [-1.2, 0.9, 0.6], 38, 0.0),
      k(A.run1 + 0.1, [-0.2, 1.6, 5.6], [-1.8, 1.15, 3.1], 40, 0.0),
      k(A.hop0 + 0.1, [0.0, 1.55, 5.6], [-1.3, 1.15, 3.1], 40, 0.0),
      k(A.yank2 + 0.15, [2.3, 1.5, 5.4], [0.15, 1.2, 3.1], 40, 0.0),
      k(T.them + 0.25, [3.6, 3.9, 7.6], [13, 2.0, 3.4], 42, 0.0, 1),
      k(A.bundle0 + 0.75, [2.0, 3.2, 8.6], [-0.8, 1.3, 1.5], 42, 0.0),
      k(T.town + 0.4, [3.5, 7.2, 18.0], [-1, 1.6, -2.5], 42, 0.0),
      k(T.bedroom12 + 0.3, [3.2, 9.0, 23.0], [-1, 1.8, -5], 40, 0.0),
      k(T.notice - 0.45, [0.4, 2.6, 5.6], [-0.55, 1.2, -0.6], 38, 0.0),
      k(T.sw + 0.05, [-1.0, 1.22, 0.95], [-0.3, 1.06, -0.45], 34, 0.0012),
      k(T.off14 - 0.05, [-0.62, 1.04, 0.05], [-0.08, 1.0, -0.26], 30, 0.003),
      k(A.flick + 0.05, [-0.58, 1.03, -0.02], [-0.08, 1.0, -0.26], 28, 0.003),
      k(A.flick + 1.0, [-0.4, 1.25, 0.75], [-0.4, 1.2, -0.66], 31, 0.0018),
      k(T.back + 0.05, [-0.35, 2.05, 5.8], [-1.0, 1.0, 1.0], 40, 0.0),
      k(T.except, [-0.55, 1.75, 4.0], [-1.25, 1.1, -0.8], 38, 0.0),
      k(T.fridge16 + 0.35, [-0.45, 1.45, 1.3], [-1.5, 1.1, -1.6], 36, 0.0012),
      k(T.stays + 0.35, [-1.95, 1.45, 0.25], [-2.85, 0.8, -2.2], 36, 0.0012),
      k(T.lot + 0.2, [-2.05, 1.38, -0.05], [-2.88, 0.8, -2.25], 33, 0.0015),
      k(DURATION, [-0.9, 2.3, 5.2], [-1.6, 1.2, -1.5], 40, 0.0),
    ];
  }

  // ---------------- helpers ----------------
  pipLocal(x, y, z) { return this.w.pip.root.localToWorld(V(x, y, z)); }
  handIK(side, target, poleLocal, w = 1) {
    const p = this.pipLocal(...poleLocal);
    this.w.pip.ik(side, target.toArray(), p.toArray(), w);
  }

  // ---------------- world state ----------------
  update(t) {
    const { pip, house, town, lights: L, sky } = this.w;
    const fr = house.fridge, door = fr.userData.door;

    // ===== fridge transform + door =====
    let frPos = FR_KITCHEN.clone(), frYaw = 0, frTilt = 0;
    if (t >= A.drag0) {
      const s = this.dragPath.sample(t); frPos.set(s.x, 0, s.z);
      // yaw: 0 in kitchen -> -PI/2 by the bedroom (front faces bed)
      frYaw = -PI / 2 * ramp(t, A.drag0 + (A.drag1 - A.drag0) * 0.08, A.drag0 + (A.drag1 - A.drag0) * 0.42);
      const dragK = pulse(t, A.drag0, A.drag0 + 0.25, A.drag1 - 0.3, A.drag1);
      frTilt = dragK * (0.12 + 0.025 * Math.sin(t * 22));  // rocks on its back edge while dragged
      // fridge centre -> origin at back-centre: we keep origin = footprint centre-ish (offset)
    }
    fr.position.copy(frPos); if (t >= A.drag0) fr.position.add(V(0, 0, 0).applyAxisAngle(V(0, 1, 0), frYaw));
    if (t < A.drag0) fr.position.set(FR_KITCHEN.x, 0, FR_KITCHEN.z);
    fr.rotation.set(frTilt * 0.6, frYaw, 0, 'YXZ'); fr.position.y = Math.sin(frTilt * 0.6) * 0.36;
    let doorA = 0;
    doorA = 1.45 * backOut(ramp(t, A.door0, A.door1, (u) => u), 1.2);
    doorA = lerp(doorA, 0.03, ramp(t, A.close0, A.close1, easeIn));                  // test: close...
    if (t > A.reopen0) doorA = lerp(0.03, 1.35, backOut(ramp(t, A.reopen0, A.reopen1, (u) => u), 1.5)); // ...and open
    if (t > A.shut0) doorA = lerp(1.35, 0, ramp(t, A.shut0, A.shut1, easeIn));
    if (t > A.open7a) doorA = 0.74 * backOut(ramp(t, A.open7a, A.open7b, (u) => u), 1.3);
    if (t > T.lot - 0.4) doorA = lerp(0.74, 0.3, ramp(t, T.lot - 0.4, T.lot + 1.4));   // tucks in for the night
    door.rotation.y = -doorA;
    const fridgeOn = doorA > 0.09 ? 1 : 0;
    fr.userData.lamp.material.emissiveIntensity = 1.6 * fridgeOn;
    // milk droops + sweats when warm
    const milk = fr.userData.milk; const warm = ramp(t, T.warm - 0.1, T.warm + 0.5, easeOut);
    milk.rotation.z = warm * 0.22 + settle(t, T.warm + 0.4, 2.5, 4) * 0.05; milk.scale.set(1 + warm * 0.08, 1 - warm * 0.12, 1 + warm * 0.08);
    fr.updateMatrixWorld(true);
    // fridge light rig follows the cavity
    const lampW = fr.userData.lamp.getWorldPosition(V(0, 0, 0));
    const fwd = V(0, 0, 1).applyAxisAngle(V(0, 1, 0), frYaw);
    L.fridgeSpot.position.copy(lampW).addScaledVector(fwd, 0.25).add(V(0, -0.15, 0));
    L.fridgeSpot.target.position.copy(lampW).addScaledVector(fwd, 3).add(V(0, -1.0, 0));
    L.fridgeSpot.target.updateMatrixWorld();
    const fI = fridgeOn * (t > T.lot - 0.4 ? lerp(1, 0.35, ramp(t, T.lot - 0.4, T.lot + 1.4)) : 1);
    L.fridgeSpot.intensity = 4.5 * fI; L.fridgeFill.intensity = 0.35 * fI; L.fridgeFill.position.copy(lampW).addScaledVector(fwd, 1.0);

    // ===== bulb + switch =====
    const sw = house.switch.userData;
    let on = t < A.click1 ? 1 : 0;
    if (t >= A.flick + 0.05 && t < A.bedTeleport) on = 1;
    sw.rocker.rotation.x = on ? -0.3 : 0.3; sw.led.emissiveIntensity = on ? 3 : 0;
    const flick = t < A.click1 ? 1 - 0.25 * pulse(t, A.click1 - 0.25, A.click1 - 0.2, A.click1 - 0.15, A.click1 - 0.1) : on;
    const bul = house.bulb.userData;
    bul.glass.emissiveIntensity = 2.2 * flick; bul.fil.emissiveIntensity = 9 * flick;
    L.bulbSpot.intensity = 7 * flick; L.bulbFill.intensity = 1.6 * flick;
    // bulb sways after he glares at it
    house.bulb.rotation.z = settle(t, A.click1, 1.1, 1.2) * 0.04;

    // ===== meter =====
    const spin = ramp(t, T.now, T.meter, easeIn) * 6 + ramp(t, T.meter, T.take, easeIn) * 70;
    const mt = house.meter;
    mt.userData.disc.rotation.z = -(t - T.now) * (t > T.now ? spin : 0);
    const shake = ramp(t, T.spinning, T.take) * 0.006;
    mt.position.set(-4.4 - 0.14, 1.35 + Math.sin(t * 90) * shake + ramp(t, T.take, T.take + 0.12, easeOut) * 0.05 * (1 - ramp(t, T.take + 0.5, T.take + 0.9)), -1.2 + Math.cos(t * 77) * shake);
    mt.position.x = -4 - 0.18 - 0.14;
    this.smoke.update(t, [[T.spinning + 0.3, -4.45, 1.62, -1.2, 0.05, 1.1], [T.take - 0.3, -4.45, 1.62, -1.15, 0.07, 1.2], [T.take + 0.05, -4.45, 1.6, -1.25, 0.09, 1.4]], 0.5, 8);
    this.sparks.update(t, [[T.take + 0.02, -4.55, 1.3, -1.2, 0.035, 0.35]], 0, 12);

    // ===== street lamps =====
    const lampState = (i) => {
      const l = this.lamps[i]; const home = l.userData.home; l.visible = true; l.rotation.set(0, 0, 0); l.position.copy(home);
      let lit = 1;
      if (i >= 2) { // the rest of the street: yanked in a cascade on "all of them", returned on "back"
        const order = i - 2, ty = T.all + 0.05 + order * 0.12, tr = T.back - 0.45 + order * 0.07;
        const up = ramp(t, ty, ty + 0.16, easeOut), zip = ramp(t, ty + 0.16, ty + 0.4, easeIn);
        if (t > ty && t < tr) {
          l.position.y += up * 0.6 + zip * 9; l.position.x -= zip * 25; l.rotation.z = zip * 0.9; lit = 1 - up;
          if (zip >= 1) l.visible = false;
        }
        if (t >= tr) { const k = backOut(ramp(t, tr, tr + 0.2, (u) => u), 2); l.position.y = home.y + (1 - k) * 1.2; lit = ramp(t, tr + 0.12, tr + 0.2); }
        return lit;
      }
      return lit;
    };
    const lit = this.lamps.map((_, i) => lampState(i));
    // dust for the cascade + returns
    const bursts = [];
    STREET_X.forEach((x, o) => { bursts.push([T.all + 0.05 + o * 0.12, x, 0.05, 3.5, 0.12, 0.7]); bursts.push([T.back - 0.45 + o * 0.07 + 0.15, x, 0.05, 3.5, 0.1, 0.6]); });
    bursts.push([A.yank, LAMP_A.x, 0.05, LAMP_A.z, 0.13, 0.8], [A.yank2, LAMP_B.x, 0.05, LAMP_B.z, 0.13, 0.8]);
    bursts.push([T.back - 0.5, LAMP_A.x, 0.05, LAMP_A.z, 0.1, 0.6], [T.back - 0.42, LAMP_B.x, 0.05, LAMP_B.z, 0.1, 0.6]);
    this.roomLamps.forEach((l, i) => bursts.push([A.return0 + 0.05 + i * 0.06, l.position.x, 1.0, -0.8, 0.16, 0.6]));
    this.dust.update(t, bursts.filter((b) => t > b[0] - 0.05 && t < b[0] + 1.6), 0.2, 4);

    // ===== town windows (one shared material) =====
    const dark = ramp(t, T.dark - 0.05, T.dark + 0.35) * (1 - ramp(t, T.back + 0.0, T.back + 0.3));
    town.winMat.emissiveIntensity = 2.2 * (1 - dark);
    sky.u.night.value = 0.75; // starry dusk throughout; deeper when the town goes dark
    sky.u.top.value.setRGB(...[0x1b, 0x2a, 0x5e].map((c, i) => (c / 255) * (1 - dark * 0.35)));

    // ===== Pip =====
    this.posePip(t);

    // carried / room / bundle lamps depend on Pip
    const roomOn = t > A.bundle1 && t < A.return0 + 0.05 + 6 * 0.06 + 0.1;
    this.roomLamps.forEach((l, i) => { l.visible = t > A.bundle1 && t < A.return0 + 0.05 + i * 0.06; });
    const carryA = t >= A.yank - 0.25 && t < A.bundle0 - 0.3, carryB = t >= A.yank2 - 0.2 && t < A.bundle0 - 0.3;
    this.placeCarried(t, 0, carryA); this.placeCarried(t, 1, carryB);
    if (t >= A.bundle0 - 0.3 && t < A.return0) { this.lamps[0].visible = this.lamps[1].visible = false; }
    if (t >= A.return0 && t < T.back - 0.5) { this.lamps[0].visible = this.lamps[1].visible = false; }
    if (t >= T.back - 0.5) [0, 1].forEach((i) => { const l = this.lamps[i], h = l.userData.home; const k = backOut(ramp(t, T.back - 0.5 + i * 0.08, T.back - 0.3 + i * 0.08, (u) => u), 2); l.visible = true; l.rotation.set(0, 0, 0); l.position.set(h.x, h.y + (1 - k) * 1.2, h.z); });
    const bundleOn = t >= A.bundle0 - 0.3 && t < A.bundle1;
    this.bundle.forEach((l, i) => {
      l.visible = bundleOn; if (!bundleOn) return;
      const ang = [-0.55, 0.55, -0.25, 0.25, 0][i], rad = [0.3, 0.3, 0.27, 0.27, 0.3][i];
      const tilt = ramp(t, A.bundle1 - 0.45, A.bundle1, smooth) * 0.5;
      const p = this.pipLocal(Math.sin(ang) * rad, 0.22 + (i % 2) * 0.05, Math.cos(ang) * rad * (i === 4 ? -1 : 0.6) + 0.1);
      l.position.copy(p); l.rotation.set(-tilt + (i % 2 ? 0.05 : -0.05), pip.root.rotation.y, (i - 2) * 0.05, 'YXZ');
      l.userData.glassM.emissiveIntensity = 0.5;
    });
    // lamp emissive
    this.lamps.forEach((l, i) => { l.userData.glassM.emissiveIntensity = 3.2 * (lit[i] ?? 1) * ((i < 2 && (carryA || carryB || t >= A.bundle0 - 0.3) && t < T.back - 0.4) ? 0.15 : 1); });

    // ===== lights for lamps =====
    const camPos = this.w.camera.position;
    const litLamps = this.lamps.filter((l, i) => l.visible && l.userData.glassM.emissiveIntensity > 1.5).map((l) => l.getWorldPosition(V(0, 0, 0)).add(V(0, 3.7, 0)));
    litLamps.sort((a, b) => a.distanceTo(camPos) - b.distanceTo(camPos));
    L.street.forEach((s, i) => { const p = litLamps[i]; if (p) { s.position.copy(p); s.intensity = 7; } else s.intensity = 0; });
    const roomK = this.roomLamps.filter((l) => l.visible).length / this.roomLamps.length;
    L.lampRoom.intensity = 16 * roomK; L.lampRoom.position.set(-2.2, 1.9, -0.2);
    L.key.intensity = 1.0; L.hemi.intensity = 0.55 * (1 - dark * 0.3);
  }

  // carried lamp i (0=A on left arm, 1=B on right arm): world transform blends ground -> hug
  placeCarried(t, i, active) {
    const l = this.lamps[i]; if (!active) return;
    const home = l.userData.home; const y0 = i === 0 ? A.yank : A.yank2;
    const up = ramp(t, y0 - 0.08, y0 + 0.12, easeOut);
    const toHug = ramp(t, y0 + 0.1, y0 + 0.4, smoother);
    const ground = new THREE.Matrix4().compose(V(home.x, home.y + up * 0.35, home.z), new THREE.Quaternion(), V(1, 1, 1));
    const side = i === 0 ? 1 : -1;
    const hp = this.pipLocal(side * 0.3, 0.22 + 0.04 * Math.sin(t * 9), 0.14);
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(0.06, this.w.pip.root.rotation.y, -side * 0.07, 'YXZ'));
    const hug = new THREE.Matrix4().compose(hp, q, V(1, 1, 1));
    const pa = new THREE.Vector3(), qa = new THREE.Quaternion(), sa = new THREE.Vector3(), pb = new THREE.Vector3(), qb = new THREE.Quaternion();
    ground.decompose(pa, qa, sa); hug.decompose(pb, qb, sa);
    l.position.lerpVectors(pa, pb, toHug); l.quaternion.slerpQuaternions(qa, qb, toHug); l.visible = true;
  }

  // ---------------- Pip performance ----------------
  posePip(t) {
    const pip = this.w.pip; const b = blinkAt(t, [T.not - 0.1, T.always + 0.15]);
    const segs = [];
    const add = (a, fn) => segs.push([a, fn]);

    // 0) leaning on the partition, reading (bulb on) -> leans back, hits switch
    const leanPos = V(-0.27, 0, -0.45);
    add(0, (t) => {
      let p = idle(t, 0.6); p.root = leanPos.toArray(); p.yaw = -PI / 2;
      const lean = ramp(t, A.lean - 0.2, A.lean + 0.05, smoother);
      p = addJ(p, { spine: [-0.05 - lean * 0.08, 0, 0], chest: [-0.04, 0, 0], neck: [0.25, 0, 0], head: [0.1, 0, 0], hipL: [0, 0, -0.04], knL: [0.12, 0, 0], anL: [-0.05, 0, 0] });
      p.hipOffset = [0, -0.015, -0.04 - lean * 0.04];
      // looks up at the dead bulb on "normal people", head tilt
      const up = ramp(t, T.normal - 0.3, T.normal + 0.15) * (1 - ramp(t, T.not - 0.35, T.not - 0.05));
      p = addJ(p, { neck: [-0.55 * up, 0.35 * up, 0], head: [-0.15 * up, 0.15 * up, 0.12 * up] });
      const det = ramp(t, T.not - 0.3, T.not + 0.05);
      p = addJ(p, { neck: [-0.12 * det, -0.25 * det, 0], head: [0.05 * det, -0.1 * det, -0.06 * det] });
      p.face = {
        blink: b, look: [up * 0.4 - det * 0.6, up * 0.9 - 0.45 * (1 - up) * (1 - det) + det * 0.05], smile: lerp(0.35, -0.15, ramp(t, A.click1, A.click1 + 0.3)) * (1 - det) + det * 0.55,
        browL: up * 0.6 - det * 0.5, browR: up * 0.4 - det * 0.3, browAng: det * 0.9, squint: det * 0.75, open: pulse(t, A.click1 + 0.05, A.click1 + 0.15, A.click1 + 0.35, A.click1 + 0.6) * 0.25, mouthW: 1 - det * 0.25,
      };
      p.hold = 'read'; return p;
    });
    // 1) march to the fridge
    add(A.walk0, (t) => {
      const s = this.walkKitchen.sample(t); const k = clamp(s.speed / 1.2);
      let p = mixPose(idle(t), walk(s.phase, 0.9 + 0.2 * k), clamp(k * 1.6));
      p.root = [s.x, 0, s.z]; p.yaw = s.yaw;
      p = addJ(p, { spine: [0.08 * k, 0, 0], neck: [0.05, 0, 0] });
      p.face = { blink: b, smile: 0.45, squint: 0.55, browAng: 0.7, browL: -0.3, browR: -0.3, look: [0, -0.1] };
      p.hold = 'readSide'; return p;
    });
    // 2) at the fridge: yank door, bathe in light, shiver; door test
    const frStand = V(0.88, 0, -1.62);
    add(A.walk1 - 0.05, (t) => {
      let p = idle(t, 0.8); p.root = frStand.toArray(); p.yaw = PI - 0.6;
      const yank = pulse(t, A.door0 - 0.1, A.door0 + 0.05, A.door1, A.door1 + 0.25);
      const awe = ramp(t, A.door1 - 0.1, A.door1 + 0.3);
      const cold = ramp(t, T.slightly - 0.1, T.cold) * (1 - ramp(t, T.cold + 1.0, T.cold + 1.6));
      const shiver = cold * Math.sin(t * 70) * 0.04;
      p = addJ(p, { spine: [-0.1 * yank + 0.04 * cold, shiver, 0], chest: [0.05 * cold, 0, shiver], neck: [-0.06 * awe, 0, 0], shL: [0, 0, cold * -0.12], shR: [0, 0, cold * 0.12], knL: [cold * 0.08, 0, 0], knR: [cold * 0.08, 0, 0] });
      p.hipOffset = [shiver * 0.2, -cold * 0.02, 0];
      const dark = ramp(t, A.close1 - 0.05, A.close1 + 0.1) * (1 - ramp(t, A.reopen1 - 0.1, A.reopen1));
      const test = ramp(t, A.close0 - 0.25, A.close0) * (1 - ramp(t, A.reopen1 + 0.1, A.reopen1 + 0.4));
      p = addJ(p, { spine: [0.15 * dark, 0, 0], neck: [0.2 * dark, -0.3 * dark, 0] });
      p.face = { blink: b, look: [-0.2 * dark, -0.1 + dark * 0.1], smile: lerp(0.15, 0.75, awe) - cold * 0.9 - dark * 0.3, open: awe * 0.35 * (1 - ramp(t, T.fl + 0.4, T.free)) + cold * 0.15 * (0.5 + 0.5 * Math.sin(t * 60)),
        browL: awe * 0.7 * (1 - cold) + dark * 0.6, browR: awe * 0.7 * (1 - cold) - dark * 0.2, browAng: -0.3 * cold, squint: 0.35 * (1 - awe) + dark * 0.6, mouthW: 1 + cold * 0.4 };
      p.hold = test > 0.01 || yank > 0.01 ? 'doorR' : 'read'; p.doorW = Math.max(test, yank);
      return p;
    });
    // 3) tuck the book, shut the door, grab and drag
    add(A.tuck0, (t) => {
      let p = idle(t, 0.5); p.root = frStand.toArray(); p.yaw = PI - 0.6;
      const crack = pulse(t, T.sensible - 0.1, T.sensible + 0.05, T.sensible + 0.3, T.sensible + 0.45);
      p = addJ(p, { shL: [-1.2 * crack, 0, -0.5 * crack], shR: [-1.2 * crack, 0, 0.5 * crack], elL: [-0.6 * crack, 0, 0], elR: [-0.6 * crack, 0, 0] });
      p.face = { blink: b, smile: 0.5, squint: 0.4, browAng: 0.6, look: [0, 0.2] };
      p.hold = t < A.shut1 ? 'doorR' : 'tucked'; p.doorW = pulse(t, A.shut0 - 0.2, A.shut0, A.shut1, A.shut1 + 0.15);
      return p;
    });
    add(A.grab0, (t) => {
      // Pip walks backwards ahead of the fridge, leaning back, hands on the top front corners
      const s = this.dragPath.sample(Math.max(t, A.drag0)); const fr = this.w.house.fridge;
      const dir = new THREE.Vector3(-1, 0, 0);
      if (t >= A.drag0) { const s2 = this.dragPath.sample(t + 0.12); dir.set(s2.x - s.x, 0, s2.z - s.z); if (dir.lengthSq() < 1e-6) dir.set(Math.sin(fr.rotation.y - PI / 2), 0, Math.cos(fr.rotation.y - PI / 2)); dir.normalize(); }
      // stand in front of the fridge (its +z face) at grab; move with the fridge while dragging
      const front = V(0, 0, 1).applyAxisAngle(V(0, 1, 0), fr.rotation.y);
      const base = (t < A.drag0 ? FR_KITCHEN.clone() : V(s.x, 0, s.z)).addScaledVector(front, 0.78);
      const g0 = ramp(t, A.grab0, A.grab0 + 0.3);
      const pos = frStand.clone().lerp(base, g0);
      const strain = ramp(t, A.drag0 - 0.1, A.drag0 + 0.2) * (1 - ramp(t, A.drag1 - 0.2, A.drag1));
      const moving = t > A.drag0 && t < A.drag1;
      let p = moving ? mixPose(idle(t), walk(-s.phase * 1.25, 0.55), strain) : idle(t, 0.4);
      p.root = pos.toArray();
      const faceYaw = Math.atan2(-front.x, -front.z); // face the fridge
      p.yaw = faceYaw;
      p = addJ(p, { spine: [-0.25 * strain, 0, 0], chest: [-0.1 * strain, 0, 0], neck: [0.25 * strain, 0, 0], knL: [0.3 * strain, 0, 0], knR: [0.3 * strain, 0, 0], hipL: [-0.25 * strain, 0, 0], hipR: [-0.25 * strain, 0, 0] });
      p.hipOffset = [0, -0.06 * strain, -0.05 * strain];
      p.face = { blink: b * (1 - strain), smile: -0.6 * strain + 0.3 * (1 - strain), squint: 0.9 * strain, browAng: 0.9 * strain, open: strain * 0.3, mouthW: 1.4 * strain + (1 - strain), look: [0, -0.2] };
      p.hold = 'fridgeTop'; p.gripW = ramp(t, A.grab0 + 0.1, A.grab1);
      return p;
    });
    // 4) tosses the nightcap onto the fridge, opens the door, sits on the bed and reads
    add(A.toss0 - 0.1, (t) => {
      const sitK = ramp(t, A.sit0 + 0.1, A.sit1, smoother);
      const stand = V(FR_BED.x - 0.95, 0, FR_BED.z + 0.35);
      const pos = stand.clone().lerp(BED_SIT, ramp(t, A.sit0 - 0.05, A.sit1 - 0.2));
      let p = idle(t, 0.5);
      const toss = pulse(t, A.toss0 - 0.1, A.toss0 + 0.12, A.toss1 - 0.05, A.toss1 + 0.15);
      p = addJ(p, { shR: [-2.4 * toss, 0, 0.2 * toss], elR: [-0.4 * toss, 0, 0], spine: [-0.1 * toss, 0, 0] });
      if (sitK > 0) p = mixPose(p, P({ hipL: [-1.5, 0.12, -0.05], hipR: [-1.5, -0.12, 0.05], knL: [1.45, 0, 0], knR: [1.45, 0, 0], anL: [0.15, 0, 0], anR: [0.15, 0, 0], spine: [0.12, 0, 0], neck: [0.25, 0, 0] }, {}, { hipOffset: [0, 0.02, -0.05] }), sitK);
      p.root = pos.toArray(); p.yaw = lerp(-PI / 2 + PI, PI / 2, ramp(t, A.sit0 - 0.1, A.sit0 + 0.25));
      p.yaw = t < A.sit0 - 0.1 ? -PI / 2 + PI : p.yaw; // face fridge (+x) while tossing/opening
      p.yaw = PI / 2;
      const happy = ramp(t, T.bright - 0.2, T.bright + 0.3);
      p.face = { blink: b, smile: 0.3 + happy * 0.5, look: [0, -0.35 + 0.35 * (1 - sitK)], squint: 0.1, browL: happy * 0.3, browR: happy * 0.3 };
      p.hold = sitK > 0.6 ? 'read' : 'tucked'; p.doorL = t > A.open7a - 0.25 && t < A.open7b + 0.15 ? pulse(t, A.open7a - 0.25, A.open7a, A.open7b, A.open7b + 0.15) : 0;
      return p;
    });
    // 5) still not bright enough: book creeps to the nose, slams it, stands
    add(T.still - 0.3, (t) => {
      let p = P({ hipL: [-1.5, 0.12, -0.05], hipR: [-1.5, -0.12, 0.05], knL: [1.45, 0, 0], knR: [1.45, 0, 0], anL: [0.15, 0, 0], anR: [0.15, 0, 0], spine: [0.12, 0, 0], neck: [0.25, 0, 0] }, {}, { hipOffset: [0, 0.02, -0.05] });
      p = addJ(p, idle(t, 0.3).joints);
      p.root = BED_SIT.toArray(); p.yaw = PI / 2;
      const c1 = ramp(t, T.still - 0.05, T.still + 0.2, backOut), c2 = ramp(t, T.not8 - 0.05, T.not8 + 0.2, backOut), c3 = ramp(t, T.bright8 - 0.05, T.bright8 + 0.25, backOut);
      const close = c1 * 0.33 + c2 * 0.33 + c3 * 0.34;
      p = addJ(p, { spine: [0.12 * close, 0, 0], neck: [0.2 * close, 0, 0] });
      const slam = ramp(t, A.stand0 - 0.25, A.stand0 - 0.1);
      p.face = { blink: b * (1 - close), squint: 0.3 + close * 0.7, browAng: close * 0.8, smile: -0.4 * close + 0.2 * (1 - close), look: [0, -0.4], open: slam * 0.2 };
      p.hold = 'readClose'; p.close = close; p.slam = slam;
      return p;
    });
    // 6) runs outside to the street lamp
    add(A.stand0, (t) => {
      const s = this.runOut.sample(Math.max(t, A.run0)); const k = clamp(s.speed / 3.2);
      const sitP = P({ hipL: [-1.5, 0.12, -0.05], hipR: [-1.5, -0.12, 0.05], knL: [1.45, 0, 0], knR: [1.45, 0, 0], spine: [0.12, 0, 0] }, {}, { hipOffset: [0, 0.02, -0.05] });
      let p = t < A.run0 ? mixPose(sitP, idle(t), ramp(t, A.stand0, A.run0)) : mixPose(idle(t), walk(s.phase * 0.62 / 0.95, 1.35), clamp(k * 1.5));
      p = addJ(p, { spine: [0.22 * k, 0, 0], neck: [-0.1 * k, 0, 0] });
      const y = groundY(s.x, s.z);
      p.root = t < A.run0 ? BED_SIT.toArray() : [s.x, y, s.z];
      if (t >= A.run0) p.hipOffset = [0, (p.hipOffset?.[1] || 0) + Math.abs(Math.sin(s.phase * PI * 2)) * 0.03 * k, 0];
      p.yaw = t < A.run0 + 0.05 ? PI / 2 + (s.yaw - PI / 2) * ramp(t, A.run0 - 0.15, A.run0 + 0.05) : s.yaw;
      p.face = { blink: b, smile: 0.6, squint: 0.5, browAng: 0.8, look: [0, 0], open: 0.1 };
      p.hold = 'none'; return p;
    });
    // 7) yank lamp A, hop to lamp B, yank it
    const atA = V(LAMP_A.x, -0.04, 3.05), atB = V(LAMP_B.x, -0.04, 3.05);
    add(A.run1, (t) => {
      const hop = ramp(t, A.hop0, A.hop1, smoother);
      const pos = atA.clone().lerp(atB, hop);
      pos.y = groundY(pos.x, pos.z) + Math.abs(Math.sin(hop * PI * 3)) * 0.12 * (hop > 0 && hop < 1 ? 1 : 0);
      let p = idle(t, 0.6);
      const crouch = pulse(t, A.yank - 0.25, A.yank - 0.08, A.yank + 0.02, A.yank + 0.2) + pulse(t, A.yank2 - 0.22, A.yank2 - 0.08, A.yank2 + 0.02, A.yank2 + 0.2);
      const heave = pulse(t, A.yank - 0.05, A.yank + 0.08, A.yank + 0.2, A.yank + 0.45) + pulse(t, A.yank2 - 0.05, A.yank2 + 0.08, A.yank2 + 0.2, A.yank2 + 0.45);
      p = addJ(p, { hipL: [-0.6 * crouch, 0, -0.15 * hop], hipR: [-0.6 * crouch, 0, 0.15 * hop], knL: [1.1 * crouch, 0, 0], knR: [1.1 * crouch, 0, 0], anL: [-0.5 * crouch, 0, 0], anR: [-0.5 * crouch, 0, 0], spine: [0.25 * crouch - 0.2 * heave, 0, 0], neck: [-0.2 * heave, 0, 0] });
      p.hipOffset = [0, -0.17 * crouch + 0.03 * heave, 0];
      p.root = pos.toArray(); p.yaw = 0;
      const proud = ramp(t, A.carry0, A.carry0 + 0.3);
      p.face = { blink: b, smile: -0.3 * crouch + 0.7 * proud, squint: crouch * 0.9, browAng: crouch, open: heave * 0.5, look: [0.15 * proud, 0.2] };
      p.hold = 'lamps'; return p;
    });
    // 8) bundle walk into the house (seen from behind/wide), then stands in the blazing room in sunglasses
    add(A.bundle0 - 0.3, (t) => {
      const s = this.bundleWalk.sample(t);
      const k = clamp(s.speed / 1.2);
      let p = mixPose(idle(t), walk(s.phase * 1.4, 0.7), clamp(k * 2));
      p = addJ(p, { spine: [-0.18, 0, Math.sin(s.phase * PI * 2) * 0.08], hipL: [0, 0, -0.12], hipR: [0, 0, 0.12] });
      p.root = [s.x, groundY(s.x, s.z), s.z]; p.yaw = s.yaw;
      p.face = { blink: b, smile: -0.4, squint: 0.8, open: 0.25, browAng: 0.8 };
      p.hold = 'bundle'; return p;
    });
    const roomPos = V(-0.4, 0, -0.68);
    add(A.bundle1 + 0.55, (t) => {
      let p = idle(t, 0.7); p.root = roomPos.toArray();
      // stands proud facing the street, then turns head to the switch on "notice"
      p.yaw = lerp(0.35, 0.15, ramp(t, T.notice - 0.6, T.notice));
      const look = ramp(t, T.notice - 0.05, T.notice + 0.3);
      const realise = ramp(t, T.off14 - 0.1, T.off14 + 0.25);
      p = addJ(p, { neck: [0.05 * look, 0.75 * look, 0], head: [0.15 * look, 0.25 * look, -0.08 * look], shL: [0, 0, 0.3], shR: [0, 0, -0.3], elL: [-0.5, 0, 0], elR: [-0.5, 0, 0], hipL: [0, 0.2, -0.08], hipR: [0, -0.2, 0.08] });
      const proud = 1 - look;
      p = addJ(p, { chest: [-0.12 * proud, 0, 0], shL: [0.4 * proud, 0, 0.5 * proud], shR: [0.4 * proud, 0, -0.5 * proud], elL: [-1.6 * proud, 0, 0], elR: [-1.6 * proud, 0, 0] }); // hands on hips
      p.face = { blink: b, smile: 0.65 * proud - 0.1 * realise, open: realise * 0.15, browL: 0.4 * realise, browR: 0.6 * realise, look: [0.4 * look, -0.1] };
      p.hold = 'none'; p.shades = 1; return p;
    });
    // 9) flick (left hand to switch), deadpan
    add(A.flick - 0.4, (t) => {
      let p = idle(t, 0.3); p.root = roomPos.toArray(); p.yaw = 0.15;
      p = addJ(p, { neck: [0.05, 0.75, 0], head: [0.15, 0.25, -0.08] });
      const back = ramp(t, A.flick + 0.25, A.flick + 0.65);
      p = addJ(p, { neck: [0, -0.75 * back, 0], head: [-0.1 * back, -0.25 * back, 0.08 * back] });
      p.face = { blink: b, smile: lerp(-0.05, 0.0, back), squint: 0.35 * back, browL: 0.1, browR: 0.1, look: [0.4 * (1 - back), -0.05 * back], mouthW: 0.8 };
      p.hold = 'flick'; p.flickW = pulse(t, A.flick - 0.35, A.flick - 0.05, A.flick + 0.12, A.flick + 0.4); p.shades = 1;
      return p;
    });
    // 10) strolls out to the garden, dusting hands (put everything back)
    add(A.return0, (t) => {
      const s = this.strollOut.sample(t); const k = clamp(s.speed / 1.0);
      let p = mixPose(idle(t), walk(s.phase, 0.85), clamp(k * 1.8));
      p.root = [s.x, groundY(s.x, s.z), s.z]; p.yaw = s.yaw;
      const dust = pulse(t, A.return1 + 0.1, A.return1 + 0.3, A.return1 + 0.8, A.return1 + 1.0);
      p = addJ(p, { shL: [-1.0 * dust, 0, -0.3 * dust], shR: [-1.0 * dust, 0, 0.3 * dust], elL: [-0.9 * dust + Math.sin(t * 30) * 0.15 * dust, 0, 0], elR: [-0.9 * dust - Math.sin(t * 30) * 0.15 * dust, 0, 0] });
      p.face = { blink: b, smile: 0.6, look: [0, 0] };
      p.hold = 'none'; p.shades = 0; return p;
    });
    // 11) asleep in bed (appears while the camera looks at the fridge)
    add(A.bedTeleport, (t) => {
      const p = P({ shR: [-0.2, 0, -0.9], elR: [-0.3, 0, 0], shL: [0.1, 0, 0.25], neck: [0, -0.35 + 0.2 * ramp(t, T.two - 0.2, T.lot + 0.4), 0], head: [0, 0, 0] });
      const br = Math.sin(t * 2 * PI / 4.2);
      p.joints.chest = [br * 0.03, 0, 0];
      p.root = [-2.98, 0.66, -1.52]; p.rootRot = [-PI / 2 + 0.13, 0, 0.1]; p.yaw = 0;
      const sigh = ramp(t, T.two - 0.2, T.lot + 0.3);
      p.face = { blink: 1, smile: 0.35 + sigh * 0.35, open: 0.12 * (0.5 + 0.5 * br) * (1 - sigh), look: [0, 0] };
      p.hold = 'none'; p.sleep = 1; return p;
    });

    // ---- evaluate with cross-fades between beats ----
    let i = 0; while (i < segs.length - 1 && t >= segs[i + 1][0]) i++;
    let pose = segs[i][1](t);
    const BL = 0.24;
    if (i > 0 && t < segs[i][0] + BL && !pose.sleep) {
      const prev = segs[i - 1][1](t); const k = smoother((t - segs[i][0]) / BL);
      const hold = pose.hold; const m = mixPose(prev, pose, k);
      Object.assign(pose, m); pose.hold = k < 0.5 ? prev.hold : hold;
    }
    pip.apply(pose);
    this.props(t, pose);
  }

  // props held by Pip + hand IK
  props(t, pose) {
    const pip = this.w.pip, bk = this.book, fr = this.w.house.fridge;
    const chest = pip.j.chest;
    // --- book ---
    const holdBook = ['read', 'readSide', 'doorR', 'readClose'].includes(pose.hold);
    if (holdBook) {
      chest.add(bk);
      const close = pose.close || 0;
      bk.position.set(0, 0.12 + close * 0.12, 0.3 - close * 0.04);
      bk.rotation.set(-0.85 - close * 0.45, 0, 0);
      if (pose.hold === 'doorR') { bk.position.set(0.08, 0.08, 0.27); bk.rotation.set(-0.95, 0.25, 0.2); }
      if (pose.hold === 'readSide') { bk.position.set(0.12, 0.04, 0.26); bk.rotation.set(-0.6, 0.35, 0.3); }
      bk.scale.setScalar(this.bookS);
      const sl = pose.slam || 0; bk.children.forEach((c, i) => { if (c.isGroup) c.rotation.z = (i === 0 ? -1 : 1) * (0.16 + sl * 1.4); });
      bk.updateMatrixWorld(true);
      const eL = bk.localToWorld(V(0.17, 0.0, 0.02)), eR = bk.localToWorld(V(-0.17, 0.0, 0.02));
      this.handIK('L', eL, [0.6, 0.4, -0.5]);
      if (pose.hold !== 'doorR') this.handIK('R', eR, [-0.6, 0.4, -0.5]);
    } else if (pose.hold === 'tucked' || pose.hold === 'fridgeTop') {
      chest.add(bk); bk.position.set(0.215, 0.06, 0.0); bk.rotation.set(0, 0, PI / 2 - 0.15); bk.scale.setScalar(this.bookS);
      bk.children.forEach((c, i) => { if (c.isGroup) c.rotation.z = (i === 0 ? -1 : 1) * 1.5; });
    } else {
      // on the bed after the slam
      this.w.scene.add(bk); bk.position.set(-2.95, 0.64, -1.35); bk.rotation.set(0, 0.7, 0); bk.scale.setScalar(this.bookS);
      bk.children.forEach((c, i) => { if (c.isGroup) c.rotation.z = (i === 0 ? -1 : 1) * 1.5; });
      if (t < A.stand0) bk.visible = false; else bk.visible = true;
    }
    if (holdBook || pose.hold === 'tucked' || pose.hold === 'fridgeTop') bk.visible = true;

    // --- door hand (right) ---
    if (pose.hold === 'doorR' && pose.doorW > 0) {
      const door = fr.userData.door; door.updateMatrixWorld(true);
      const h = door.localToWorld(V(0.66, 1.0, 0.12));
      this.handIK('R', h, [-0.6, 0.2, -0.5], pose.doorW);
    }
    if (pose.doorL > 0) {
      const door = fr.userData.door; door.updateMatrixWorld(true);
      this.handIK('L', door.localToWorld(V(0.66, 1.0, 0.12)), [0.6, 0.2, -0.5], pose.doorL);
      this.handIK('R', door.localToWorld(V(0.66, 0.95, 0.12)), [-0.6, 0.2, -0.5], pose.doorL * 0.0);
    }
    // --- fridge grip (both hands at the top front corners, reachable height) ---
    if (pose.hold === 'fridgeTop' && pose.gripW > 0) {
      const W = 0.78; fr.updateMatrixWorld(true);
      const cL = fr.localToWorld(V(-W / 2 + 0.04, 1.28, 0.4)), cR = fr.localToWorld(V(W / 2 - 0.04, 1.28, 0.4));
      // Pip faces the fridge: his left hand takes the fridge's right edge
      this.handIK('L', cR, [0.7, 0.0, -0.4], pose.gripW); this.handIK('R', cL, [-0.7, 0.0, -0.4], pose.gripW);
    }
    // --- carried lamps ---
    if (pose.hold === 'lamps') {
      const la = this.lamps[0], lb = this.lamps[1];
      if (t > A.yank - 0.3) { la.updateMatrixWorld(true); const g = ramp(t, A.yank - 0.3, A.yank - 0.12); this.handIK('L', la.localToWorld(V(0, 0.75 + 0.2 * ramp(t, A.yank, A.carry0), 0.05)), [0.6, 0.0, -0.4], g); if (t < A.yank2 - 0.2) this.handIK('R', la.localToWorld(V(0, 0.55, 0.06)), [-0.6, 0.0, -0.4], g * (1 - ramp(t, A.carry0, A.carry0 + 0.2))); }
      if (t > A.yank2 - 0.25) { lb.updateMatrixWorld(true); this.handIK('R', lb.localToWorld(V(0, 0.75, 0.05)), [-0.6, 0.0, -0.4], ramp(t, A.yank2 - 0.25, A.yank2 - 0.1)); }
    }
    if (pose.hold === 'bundle') {
      const l0 = this.bundle[0], l1 = this.bundle[1]; l0.updateMatrixWorld(true); l1.updateMatrixWorld(true);
      this.handIK('L', l1.localToWorld(V(0.05, 0.85, 0)), [0.6, -0.1, -0.4]); this.handIK('R', l0.localToWorld(V(-0.05, 0.85, 0)), [-0.6, -0.1, -0.4]);
    }
    if (pose.hold === 'flick' && pose.flickW > 0) {
      const press = ramp(t, A.flick - 0.06, A.flick);
      this.handIK('L', V(SWITCH.x - 0.07 + press * 0.03, SWITCH.y - 0.01, SWITCH.z), [0.5, -0.2, -0.3], pose.flickW);
    }
    // --- nightcap: on Pip's head until tossed onto the fridge ---
    const cap = this.cap;
    if (t < A.toss0 + 0.05) { pip.j.head.add(cap); cap.position.set(-0.01, 0.17, -0.015); cap.rotation.set(-0.25, 0, 0.1); cap.scale.setScalar(0.5); }
    else {
      this.w.scene.add(cap); fr.updateMatrixWorld(true);
      const top = fr.localToWorld(V(0.05, 1.79, -0.02));
      const u = ramp(t, A.toss0 + 0.05, A.toss1, (x) => x);
      if (u < 1) {
        const from = pip.j.head.localToWorld(V(0.05, 0.25, 0.05));
        cap.position.lerpVectors(from, top, u); cap.position.y += Math.sin(u * PI) * 0.6;
        cap.rotation.set(0, u * 5, u * 2.2 * (1 - u));
      } else { cap.position.copy(top); cap.position.y += Math.abs(settle(t, A.toss1, 3, 6)) * 0.04; cap.rotation.set(0, fr.rotation.y + 0.4, 0.15 + settle(t, A.toss1, 2.4, 4) * 0.25); }
      cap.scale.setScalar(0.55);
    }
    // --- sunglasses ---
    this.shades.visible = !!pose.shades;
    // --- breath puffs when cold ---
    const head = pip.j.head.localToWorld(V(-0.015, 0.03, 0.13));
    const bs = [];
    for (let k = 0; k < 4; k++) bs.push([T.slightly + 0.1 + k * 0.32, head.x, head.y, head.z, 0.012, 0.7]);
    this.breath.update(t, bs.filter((x) => t > x[0] && t < x[0] + 0.8), 0.15, 3);
    // --- warm milk steam ---
    const milk = fr.userData.milk; milk.updateMatrixWorld(true); const mp = milk.localToWorld(V(0, 0.3, 0));
    const st = []; for (let k = 0; k < 4; k++) st.push([T.warm - 0.05 + k * 0.35, mp.x, mp.y, mp.z, 0.015, 1.2]);
    this.steam.update(t, st.filter((x) => t > x[0] && t < x[0] + 1.3), 0.25, 3);
    // --- duvet covers Pip at night ---
    const duv = this.w.house.duvet; if (pose.sleep) { duv.position.set(0, 0.71, 0.32); duv.scale.set(1.03, 2.9, 1.0); } else { duv.position.set(0, 0.56, 0.3); duv.scale.set(1, 1, 1); }
  }

  afterCamera(t, cam) {
    const { post, camera, pip } = this.w;
    // focus: Pip's eyes by default; meter / switch / fridge for their shots
    let focusP = pip.j.head.localToWorld(V(-0.015, 0.072, 0.09));
    if (t > T.meter - 0.5 && t < T.still) focusP = V(-4.45, 1.35, -1.2);
    if (t > T.off14 - 0.4 && t < A.flick + 0.3) focusP = SWITCH.clone();
    if (t > T.except && t < T.stays) focusP = V(-1.6, 1.2, -1.75);
    const d = camera.position.distanceTo(focusP);
    post.bokeh.uniforms.focus.value = d;
    post.bokeh.uniforms.aperture.value = cam.aperture;
    post.bokeh.uniforms.maxblur.value = 0.006;
    post.bokeh.enabled = cam.aperture > 0.0002;
    // opening / ending fades
    post.grade.uniforms.fade.value = 1 - ramp(t, 0, 0.45) + ramp(t, DURATION - 0.6, DURATION);
  }

  sfxCues() {
    const c = (t, name, gain = 0) => ({ t: +t.toFixed(3), name, gain });
    const L = [];
    L.push(c(0, 'amb_room'), c(A.lean, 'lean_thump', -4), c(A.click1, 'switch_click', -2), c(A.click1 + 0.02, 'bulb_die', -6));
    L.push(c(T.not - 0.05, 'eyes_squint', -10));
    for (let x = A.walk0 + 0.2; x < A.walk1; x += 0.36) L.push(c(x, 'step_wood', -10));
    L.push(c(A.door0, 'fridge_door_open', -2), c(A.door1 - 0.05, 'fridge_hum_on', -6), c(A.door1, 'angelic_shine', -6));
    L.push(c(T.slightly, 'shiver_brr', -6), c(A.close1, 'fridge_door_close', -6), c(A.close1 + 0.02, 'fridge_hum_off', -6), c(A.reopen0 + 0.05, 'fridge_door_open', -6), c(A.reopen1, 'fridge_hum_on', -8));
    L.push(c(A.shut1, 'fridge_door_close', -4), c(T.sensible, 'knuckle_crack', -6), c(A.drag0, 'drag_scrape', -2), c(A.drag1 - 0.1, 'fridge_thud', -2));
    L.push(c(A.toss0, 'whoosh_small', -8), c(A.toss1, 'cap_plop', -6), c(A.open7a + 0.1, 'fridge_door_open', -4), c(A.open7b, 'fridge_hum_on', -6), c(A.sit1 - 0.2, 'bed_creak', -6));
    L.push(c(T.warm - 0.05, 'milk_droop', -6), c(T.meter - 0.55, 'whoosh', -6), c(T.meter - 0.2, 'meter_spin', -2), c(T.take - 0.02, 'meter_pop', -2));
    L.push(c(T.still, 'squint_tick', -8), c(T.not8, 'squint_tick', -8), c(T.bright8, 'squint_tick', -6), c(A.stand0 - 0.12, 'book_slam', -2));
    for (let x = A.run0 + 0.1; x < A.run1; x += 0.24) L.push(c(x, x < A.run0 + 0.55 ? 'step_wood' : 'step_grass', -10));
    L.push(c(A.yank, 'lamp_yank', 0), c(A.hop0, 'hop', -8), c(A.yank2, 'lamp_yank', 0));
    STREET_X.slice(0, 5).forEach((x, o) => L.push(c(T.all + 0.05 + o * 0.12, 'lamp_pop_zip', -6 - o)));
    L.push(c(A.bundle0, 'bundle_clank', -6), c(T.dark - 0.05, 'town_off', -2), c(T.confident - 0.1, 'choir_glow', -8));
    L.push(c(T.notice - 0.45, 'whoosh', -6), c(T.off14 - 0.08, 'tiny_ding', -12), c(A.flick, 'switch_click', 0), c(A.flick + 0.03, 'bulb_on', -4));
    L.push(c(A.return0 + 0.05, 'poof_series', -4), c(T.back - 0.45, 'lamp_return', -6), c(T.back + 0.0, 'town_on', -6));
    L.push(c(T.stays - 0.2, 'fridge_hum_on', -10), c(T.two, 'content_sigh', -10), c(T.lot - 0.4, 'door_creak', -10));
    return L;
  }
}

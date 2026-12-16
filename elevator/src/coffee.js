// "Coffee sometime" — 10 s short on the same lobby, cast and lighting rig as the elevator film.
// Timing comes from audio10/lines.json (start/end of each narration line).
import * as THREE from 'three';
import { Story } from './story.js';
import { L as LB } from './world/lobby.js';
import { blinkAt } from './anim/face.js';
import LINES from '../audio10/lines.json';

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ss = (a, b, x) => { const k = clamp((x - a) / (b - a)); return k * k * (3 - 2 * k); };
const sst = (k) => k * k * k * (k * (k * 6 - 15) + 10);
const PI = Math.PI;
const Ls = LINES.map((l) => l.s), Le = LINES.map((l) => l.e);
export const DURATION = +(Le[5] + 0.85).toFixed(2);
const CUT = [0, Ls[1] - 0.08, Ls[2] - 0.08, Ls[3] - 0.08, Ls[4] - 0.08, Ls[5] - 0.08, DURATION];

export class Coffee extends Story {
  constructor(c) {
    super(c);
    const X = this.xander, E = this.eric; const P = (x, z, face) => ({ x, z, face });
    const mz = LB.coffeeZ;
    // meet mid-hall, face to face
    X.seq([
      { t0: 0, clip: '137_28-normal-wait', ct0: 9.0, place: P(0.15, 9.7, PI / 2), inPlace: true },
      { t0: CUT[3], clip: '105_29-normalwalk', ct0: 4.4, place: P(0.85, 9.9, PI), fade: 0 },
      { t0: CUT[4], clip: '137_28-normal-wait', ct0: 15.0, place: P(1.38, mz + 0.05, PI / 2), fade: 0, inPlace: true },
    ]);
    E.seq([
      { t0: 0, clip: '137_28-normal-wait', ct0: 3.0, place: P(1.05, 9.7, -PI / 2), inPlace: true },
      { t0: CUT[3], clip: '105_29-normalwalk', ct0: 5.0, place: P(1.6, 9.75, PI), fade: 0 },
      { t0: CUT[4], clip: '137_28-normal-wait', ct0: 20.0, place: P(2.05, mz + 0.05, -PI / 2), fade: 0, inPlace: true },
    ]);
    X.post = null;
    // Eric holds the cup at chest height in the last two shots
    const basePost = E.post;
    E.post = (t, A) => {
      basePost(t, A);
      if (t >= CUT[4]) {
        const Lt = A.wpos('thighL'), Rt = A.wpos('thighR'); const f = V().crossVectors(Lt.sub(Rt), V(0, 1, 0)).normalize();
        const side = V().crossVectors(f, V(0, 1, 0));
        const T = A.wpos('spine2').add(f.clone().multiplyScalar(0.22)).add(side.multiplyScalar(0.08)).add(V(0, -0.15, 0));
        A.ik('arm', 'R', T, A.wpos('armR').add(V(0, -1, 0)).add(f.clone().multiplyScalar(-1)), 1);
      }
    };
    this.lobby.setDoors(0);
    this.shots = this.buildShots();
  }

  holdW() { return 0; }
  doorsAt() { return 0; }
  endCard(t) { return ss(DURATION - 0.75, DURATION - 0.35, t); }

  ericLook(t) {
    const X = this.xander; const h = X.wpos('head');
    if (t < CUT[3]) return [h, 0.8];
    if (t < CUT[4]) return [V(1.6, 1.6, 4), 0.5];
    return [h, 0.9];
  }

  ericFace(t) {
    const F = { blink: blinkAt(t, 5), smile: 0.35, look: [0, 0] };
    if (t >= CUT[2] && t < CUT[3]) { // "Now." — smile drops, brows up
      const k = ss(CUT[2] + 0.05, CUT[2] + 0.3, t); F.smile = 0.35 - 0.6 * k; F.browL = F.browR = 0.55 * k; F.open = 0.35 * k;
    }
    if (t >= CUT[3]) { F.smile = -0.2; F.browL = F.browR = 0.35; }
    if (t >= CUT[4]) { // don't blink: he can't stop blinking
      const ph = ((t - CUT[4]) * 3.1) % 1; F.blink = Math.max(F.blink, ph < 0.16 ? 1 - Math.abs(ph - 0.08) / 0.08 : 0);
      F.look = [0.08 * Math.sin(t * 9), -0.05]; F.smile = -0.15 + 0.25 * ss(CUT[5], CUT[5] + 0.4, t); // forced little smile
    }
    return F;
  }

  updateProps(t) {
    const E = this.eric; const cup = this.cup; this.paper.visible = false;
    cup.visible = t >= CUT[4];
    if (cup.visible) {
      const h = E.wpos('handR'); const hd = E.wpos('middle1R'); const dir = hd.clone().sub(h).normalize();
      cup.position.copy(h).add(dir.multiplyScalar(0.06)); cup.position.y -= 0.01; cup.quaternion.identity();
    }
  }

  buildShots() {
    const X = this.xander, E = this.eric; const xh = () => X.wpos('head'), eh = () => E.wpos('head');
    const S = []; const add = (i, o) => S.push({ t0: CUT[i], t1: CUT[i + 1], ...o });
    // 1 — the offer: two-shot, elevator and sign behind, slow push
    add(0, { set: 'lobby', subj: 'xander', cam: (t, u) => ({ p: V(2.0, 1.55, 12.6 - 0.7 * sst(u)), l: V(0.6, 1.3, 9.7), fov: 36 }) });
    // 2 — that's a mistake: Xander, deadpan, over Eric's shoulder
    add(1, { set: 'lobby', subj: 'xander', eye: 1, cam: (t, u) => { const h = xh(); return { p: V(h.x + 1.55, h.y + 0.02, h.z + 0.55 - 0.05 * u), l: V(h.x, h.y - 0.08, h.z), fov: 28 }; } });
    // 3 — "Now.": Eric's smile drops (reverse angle, quick push)
    add(2, { set: 'lobby', subj: 'eric', eye: 1, cam: (t, u) => { const h = eh(); return { p: V(h.x - 1.4 + 0.25 * sst(u), h.y + 0.03, h.z + 0.5), l: V(h.x, h.y - 0.06, h.z), fov: 27 }; } });
    // 4 — walk them to the machine: tracking from the front, both walking at us
    add(3, { set: 'lobby', subj: 'xander', cam: (t, u) => { const h = xh(), e = eh(); const m = h.clone().lerp(e, 0.5); return { p: V(m.x + 0.4, 1.5, m.z - 3.4), l: V(m.x, 1.2, m.z), fov: 40 }; } });
    // 5 — don't blink: over Xander's shoulder onto Eric, cup in hand
    add(4, { set: 'lobby', subj: 'eric', eye: 1, cam: (t, u) => { const e = eh(); return { p: V(e.x - 1.85, e.y + 0.04, e.z + 0.5 - 0.1 * u), l: V(e.x, e.y - 0.22, e.z), fov: 30 }; } });
    // 6 — never again: side two-shot, standing far too close
    add(5, { set: 'lobby', subj: 'eric', cam: (t, u) => { const h = xh(), e = eh(); const m = h.clone().lerp(e, 0.5); return { p: V(m.x + 0.05, 1.45, m.z + 3.6 - 0.4 * sst(u)), l: V(m.x, 1.15, m.z), fov: 38 }; } });
    return S;
  }
}

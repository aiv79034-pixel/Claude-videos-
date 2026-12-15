// Pose library + procedural cycles. A pose = { root, yaw, hipOffset, joints:{name:[x,y,z]}, face:{} }.
// Everything blends (mixPose) so actions never pop; walk phase is driven by travelled distance (no foot slide).
import { lerp, noise1, clamp } from '../core/time.js';

const Z = [0, 0, 0];
export const REST = {
  hips: Z, spine: Z, chest: Z, neck: Z, head: Z,
  shL: [0, 0, 0.12], elL: [-0.15, 0, 0], wrL: Z, shR: [0, 0, -0.12], elR: [-0.15, 0, 0], wrR: Z,
  hipL: Z, knL: Z, anL: Z, hipR: Z, knR: Z, anR: Z,
};

export function P(joints = {}, face = {}, extra = {}) { return { joints: { ...REST, ...joints }, face, ...extra }; }

export function mixPose(a, b, k) {
  if (k <= 0) return a; if (k >= 1) return b;
  const j = {};
  for (const n in REST) { const x = a.joints[n] || Z, y = b.joints[n] || Z; j[n] = [lerp(x[0], y[0], k), lerp(x[1], y[1], k), lerp(x[2], y[2], k)]; }
  const f = {};
  const fa = a.face || {}, fb = b.face || {};
  for (const n of new Set([...Object.keys(fa), ...Object.keys(fb)])) {
    const x = fa[n] ?? fb[n], y = fb[n] ?? fa[n];
    f[n] = Array.isArray(x) ? [lerp(x[0], y[0], k), lerp(x[1], y[1], k)] : lerp(x, y, k);
  }
  const ho = [0, 1, 2].map((i) => lerp((a.hipOffset || Z)[i], (b.hipOffset || Z)[i], k));
  const L3 = (x, y) => [0, 1, 2].map((i) => lerp((x || Z)[i], (y || Z)[i], k));
  // yaw: shortest arc
  let ya = a.yaw || 0, yb = b.yaw || 0; while (yb - ya > Math.PI) yb -= 2 * Math.PI; while (yb - ya < -Math.PI) yb += 2 * Math.PI;
  const out = { joints: j, face: f, hipOffset: ho, root: L3(a.root, b.root), yaw: lerp(ya, yb, k), rootRot: L3(a.rootRot, b.rootRot) };
  const W = (x) => (x[3] ?? 1);
  if (a.ik && b.ik && a.ik.length === b.ik.length && a.ik.every((x, i) => x[0] === b.ik[i][0]))
    out.ik = a.ik.map((x, i) => [x[0], L3(x[1], b.ik[i][1]), L3(x[2], b.ik[i][2]), lerp(W(x), W(b.ik[i]), k)]);
  else out.ik = [...(a.ik || []).map((x) => [x[0], x[1], x[2], W(x) * (1 - k)]), ...(b.ik || []).map((x) => [x[0], x[1], x[2], W(x) * k])];
  return out;
}

// add small rotations on top (layering: breathing, looks, gestures)
export function addJ(p, add) {
  const j = { ...p.joints };
  for (const n in add) { const v = j[n] || Z, d = add[n]; j[n] = [v[0] + d[0], v[1] + d[1], v[2] + d[2]]; }
  return { ...p, joints: j };
}

// idle: breathing + weight shift + micro head motion (seeded noise so every render is identical)
export function idle(t, amt = 1) {
  const br = Math.sin(t * 2 * Math.PI / 3.6);
  const sw = noise1(t * 0.35, 3) * amt;
  return P({
    hips: [0, sw * 0.05, sw * 0.03], spine: [br * 0.015, 0, -sw * 0.02], chest: [br * 0.02, 0, 0],
    neck: [noise1(t * 0.5, 5) * 0.03 * amt, noise1(t * 0.4, 6) * 0.06 * amt, 0], head: [0, 0, noise1(t * 0.3, 8) * 0.04 * amt],
    shL: [0.02, 0, 0.12 + br * 0.015], shR: [0.02, 0, -0.12 - br * 0.015],
    hipL: [0, 0, -0.02 - sw * 0.02], hipR: [0, 0, 0.02 - sw * 0.02],
    knL: [sw > 0 ? 0.04 : 0, 0, 0], knR: [sw < 0 ? 0.04 : 0, 0, 0],
  }, {}, { hipOffset: [sw * 0.012, br * 0.004, 0] });
}

// walk cycle: phase in cycles (1 = two steps). Stride 0.62 m per cycle at speed s.
export const STRIDE = 0.62;
export function walk(phase, intensity = 1) {
  const a = phase * Math.PI * 2, s = Math.sin(a), c = Math.cos(a);
  const k = intensity;
  const lift = (x) => Math.max(0, x);
  return P({
    hips: [0, s * 0.12 * k, 0], spine: [0.05 * k, -s * 0.08 * k, 0], chest: [0, -s * 0.12 * k, c * 0.02 * k],
    neck: [-0.03 * k, s * 0.06 * k, 0], head: [0, 0, 0],
    hipL: [-s * 0.5 * k, 0, -0.03], knL: [lift(-c) * 0.9 * k + 0.08, 0, 0], anL: [s * 0.2 * k, 0, 0],
    hipR: [s * 0.5 * k, 0, 0.03], knR: [lift(c) * 0.9 * k + 0.08, 0, 0], anR: [-s * 0.2 * k, 0, 0],
    shL: [s * 0.55 * k, 0, 0.12], elL: [-0.35 - lift(s) * 0.4 * k, 0, 0], shR: [-s * 0.55 * k, 0, -0.12], elR: [-0.35 - lift(-s) * 0.4 * k, 0, 0],
  }, {}, { hipOffset: [0, -0.02 * k + Math.abs(c) * 0.035 * k, 0] });
}

// blink schedule (deterministic): returns 0..1 lid closure
const BLINKS = (() => { const a = []; let t = 0.7; let s = 11; while (t < 120) { a.push(t); s = (s * 16807) % 2147483647; t += 1.3 + (s / 2147483647) * 2.6; } return a; })();
export function blinkAt(t, extra = []) {
  let v = 0;
  for (const b of BLINKS.concat(extra)) { const d = t - b; if (d > -0.06 && d < 0.14) v = Math.max(v, d < 0 ? 1 + d / 0.06 : 1 - d / 0.14); }
  return clamp(v);
}

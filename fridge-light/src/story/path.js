// Locomotion along a polyline. Distance follows an eased time curve; walk phase = distance / stride so the
// feet never slide; yaw follows the path tangent with smoothing at corners.
import { smoother, clamp, lerp } from '../core/time.js';

export function pathMover(pts, t0, t1, { ease = smoother, stride = 0.84 } = {}) {
  const seg = []; let L = 0;
  for (let i = 0; i < pts.length - 1; i++) {
    const [ax, az] = pts[i], [bx, bz] = pts[i + 1]; const d = Math.hypot(bx - ax, bz - az);
    seg.push({ ax, az, bx, bz, d, L0: L }); L += d;
  }
  const at = (s) => {
    s = clamp(s, 0, L);
    let g = seg[seg.length - 1]; for (const x of seg) if (s <= x.L0 + x.d) { g = x; break; }
    const k = g.d ? (s - g.L0) / g.d : 0;
    return [lerp(g.ax, g.bx, k), lerp(g.az, g.bz, k)];
  };
  const dist = (t) => L * ease((t - t0) / (t1 - t0));
  return {
    length: L,
    sample(t) {
      const s = dist(t); const [x, z] = at(s);
      // tangent from a short look-ahead window (smooth turns)
      const [x1, z1] = at(s - 0.25), [x2, z2] = at(s + 0.35);
      const yaw = Math.atan2(x2 - x1, z2 - z1);
      const dt = 1 / 30; const v = (dist(t + dt) - dist(t - dt)) / (2 * dt);
      return { x, z, yaw, phase: s / stride, speed: Math.abs(v) };
    },
  };
}

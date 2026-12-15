// One continuous camera. Keys: { t, pos:[x,y,z], look:[x,y,z], fov, roll }.
// Position and look-at each ride a centripetal Catmull-Rom spline; spline parameter u(t) is a monotone
// cubic Hermite (Fritsch–Carlson) through (t_i, i) so velocity is continuous (no stop-go between keys,
// no overshoot), and holds come from closely spaced keys that keep creeping. FOV/roll use the same Hermite.
import * as THREE from 'three';

function monotone(xs, ys) {
  const n = xs.length, d = [], m = new Array(n).fill(0);
  for (let i = 0; i < n - 1; i++) d.push((ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]));
  m[0] = 0; m[n - 1] = 0; // ease in at start, ease out at end
  for (let i = 1; i < n - 1; i++) m[i] = d[i - 1] * d[i] <= 0 ? 0 : (d[i - 1] + d[i]) / 2;
  for (let i = 0; i < n - 1; i++) {
    if (d[i] === 0) { m[i] = m[i + 1] = 0; continue; }
    const a = m[i] / d[i], b = m[i + 1] / d[i], s = a * a + b * b;
    if (s > 9) { const tau = 3 / Math.sqrt(s); m[i] = tau * a * d[i]; m[i + 1] = tau * b * d[i]; }
  }
  return (x) => {
    if (x <= xs[0]) return ys[0];
    if (x >= xs[n - 1]) return ys[n - 1];
    let i = 0; while (x > xs[i + 1]) i++;
    const h = xs[i + 1] - xs[i], t = (x - xs[i]) / h, t2 = t * t, t3 = t2 * t;
    return (2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h * m[i] + (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * h * m[i + 1];
  };
}

export class CameraRig {
  constructor(camera, keys) {
    this.cam = camera; this.keys = keys;
    const ts = keys.map((k) => k.t);
    this.posC = new THREE.CatmullRomCurve3(keys.map((k) => new THREE.Vector3(...k.pos)), false, 'centripetal');
    this.lookC = new THREE.CatmullRomCurve3(keys.map((k) => new THREE.Vector3(...k.look)), false, 'centripetal');
    const n = keys.length;
    this.u = monotone(ts, keys.map((_, i) => i / (n - 1)));
    this.fov = monotone(ts, keys.map((k) => k.fov ?? 40));
    this.roll = monotone(ts, keys.map((k) => k.roll ?? 0));
    this.ap = monotone(ts, keys.map((k) => k.dof ?? 0));
    // curve param != index fraction for CatmullRom getPoint: map index fraction to curve u via the
    // curve's own point spacing (getPoint(u) with u = i/(n-1) hits control point i for centripetal curves)
  }
  // optional per-frame additive (subtle breathing drift)
  update(t) {
    const u = Math.min(1, Math.max(0, this.u(t)));
    const p = this.posC.getPoint(u), l = this.lookC.getPoint(u);
    const c = this.cam;
    c.position.copy(p);
    c.up.set(0, 1, 0);
    c.lookAt(l);
    c.rotateZ(THREE.MathUtils.degToRad(this.roll(t)));
    c.fov = this.fov(t); c.updateProjectionMatrix();
    this.lookAt = l;
    return { aperture: this.ap(t) };
  }
}

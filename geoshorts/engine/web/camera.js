// GeoShorts camera system.
// Earth = unit sphere. A camera "state" is {lon, lat, span, tilt, heading, roll}:
//   lon/lat  point that sits at the screen anchor (frame centre)
//   span     visible width at the target in km (map views) - globe views use span = globeSpan(rFrac)
//   tilt     degrees from straight down (0 = top-down), heading degrees (0 = north up), roll degrees
// Motion between states uses a van Wijk-Nuij optimal zoom/pan path on the sphere (curved trajectory:
// it zooms out while travelling far and dives back in), timed by REF_EASE, which is fitted to the
// reference dives (log-zoom velocity peaks at ~38 % of the move, long exponential settle).
export const R_KM = 6371.0;
const D2R = Math.PI / 180;

export const CAM = {
  fovY: 26,            // vertical field of view (deg)
  globeR: 0.48,        // reference globe radius as a fraction of frame WIDTH (measured 0.48 w)
  flat: false,         // CineShorts v2: flat Web-Mercator map plane instead of the globe (timeline returns {flat:true})
};

// ---------- vector helpers ----------
export const v3 = {
  add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]],
  sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]],
  mul: (a, s) => [a[0] * s, a[1] * s, a[2] * s],
  dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
  len: (a) => Math.hypot(a[0], a[1], a[2]),
  norm: (a) => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; },
};
// y = north pole, z = (0,0) lon/lat, x = 90E
export function ll2v(lon, lat) {
  const lo = lon * D2R, la = lat * D2R;
  return [Math.cos(la) * Math.sin(lo), Math.sin(la), Math.cos(la) * Math.cos(lo)];
}
export function v2ll(p) {
  return [Math.atan2(p[0], p[2]) / D2R, Math.asin(Math.max(-1, Math.min(1, p[1]))) / D2R];
}
export function gcDistKm(a, b) {
  const pa = ll2v(a[0], a[1]), pb = ll2v(b[0], b[1]);
  return Math.atan2(v3.len(v3.cross(pa, pb)), v3.dot(pa, pb)) * R_KM;
}
function slerpLL(a, b, f) {
  const pa = ll2v(a[0], a[1]), pb = ll2v(b[0], b[1]);
  const om = Math.acos(Math.max(-1, Math.min(1, v3.dot(pa, pb))));
  if (om < 1e-9) return a.slice();
  const s = Math.sin(om);
  const p = v3.add(v3.mul(pa, Math.sin((1 - f) * om) / s), v3.mul(pb, Math.sin(f * om) / s));
  return v2ll(p);
}

// ---------- easing ----------
// velocity profile v(x) ~ x^A (1-x)^B ; A/(A+B) = 0.38 (measured peak), integrated + normalised.
function makeEase(A, B, n = 512) {
  const c = new Float64Array(n + 1); let acc = 0;
  for (let i = 1; i <= n; i++) {
    const x = (i - 0.5) / n; acc += Math.pow(x, A) * Math.pow(1 - x, B); c[i] = acc;
  }
  for (let i = 0; i <= n; i++) c[i] /= acc;
  return (x) => {
    if (x <= 0) return 0; if (x >= 1) return 1;
    const f = x * n, i = Math.floor(f); return c[i] + (c[i + 1] - c[i]) * (f - i);
  };
}
export const EASE = {
  ref: makeEase(1.6, 2.6),          // default move (dives, travels)
  dive: makeEase(2.2, 2.4),         // globe<->map: faster middle, velocity hidden under blur
  soft: makeEase(1.4, 1.4),         // symmetric ease in-out (orbits, small reframes)
  out: makeEase(0.6, 2.4),          // fast start, long settle (punch-ins at frame 0)
  in: makeEase(2.4, 0.8),           // accelerate into a cut / zoom-through
  linear: (x) => Math.max(0, Math.min(1, x)),
};
// subtle overshoot: adds a damped bump after the move ends (amount = fraction of the move)
export function overshoot(x, amount = 0.035) {
  if (x <= 0) return 0;
  const e = EASE.ref(Math.min(x, 1));
  const k = Math.max(0, x - 0.55) / 0.45;
  return e + amount * Math.sin(Math.min(k, 1) * Math.PI) * (1 - Math.min(k, 1) * 0.3);
}

// ---------- span <-> camera distance ----------
export function focalPx(H) { return (H / 2) / Math.tan(CAM.fovY * D2R / 2); }
// camera altitude (earth radii) for a top-down view with `span` km across the frame width
export function altForSpan(span, W, H) {
  const f = focalPx(H);
  // width W px subtends W/f at distance h (flat approx, exact enough below ~3000 km)
  return (span / R_KM) * f / W;
}
// camera distance from centre so the globe radius is rFrac*W pixels
export function distForGlobe(rFrac, W, H) {
  const f = focalPx(H), r = rFrac * W;
  const a = Math.atan(r / f);            // angular radius
  return 1 / Math.sin(a);
}
// unify: "span" is the single zoom parameter. Globe views use very large spans.
export function altFromSpan(span, W, H) {
  // blend flat formula with the globe formula so the parameter is monotonic over the whole range
  const flat = altForSpan(span, W, H);
  return flat;
}
export function globeSpan(rFrac, W, H) {
  const d = distForGlobe(rFrac, W, H);
  return (d - 1) * R_KM * W / focalPx(H);
}

// ---------- camera pose from state ----------
export function pose(s, W, H) {
  if (CAM.flat) return poseFlat(s, W, H);
  const T = ll2v(s.lon, s.lat);
  const U = T;
  let E = v3.norm(v3.cross([0, 1, 0], U));
  if (!isFinite(E[0]) || v3.len(v3.cross([0, 1, 0], U)) < 1e-6) E = [1, 0, 0];
  let N = v3.cross(U, E);
  const hd = (s.heading || 0) * D2R;
  const Nh = v3.add(v3.mul(N, Math.cos(hd)), v3.mul(E, Math.sin(hd)));
  const h = altFromSpan(s.span, W, H);
  const tl = (s.tilt || 0) * D2R;
  const offs = v3.add(v3.mul(U, Math.cos(tl)), v3.mul(Nh, -Math.sin(tl)));
  const P = v3.add(T, v3.mul(offs, h));
  const f = v3.norm(v3.sub(T, P));
  let r = v3.norm(v3.cross(f, Nh));
  let u = v3.cross(r, f);
  const rl = (s.roll || 0) * D2R;
  if (rl) {
    const r2 = v3.add(v3.mul(r, Math.cos(rl)), v3.mul(u, Math.sin(rl)));
    const u2 = v3.add(v3.mul(u, Math.cos(rl)), v3.mul(r, -Math.sin(rl)));
    r = r2; u = u2;
  }
  const lenP = v3.len(P);
  return { P, f, r, u, h, fpx: focalPx(H), W, H, c: (lenP - 1) * (lenP + 1), state: s };
}
// ---------- flat map (Web Mercator plane: X = lon rad, Y = ln tan(pi/4 + lat/2), Z = up) ----------
const mercY = (lat) => Math.log(Math.tan(Math.PI / 4 + Math.max(-85, Math.min(85, lat)) * D2R / 2));
function poseFlat(s, W, H) {
  const T = [s.lon * D2R, mercY(s.lat), 0], U = [0, 0, 1];
  const hd = (s.heading || 0) * D2R, N = [Math.sin(hd), Math.cos(hd), 0];
  const h = altForSpan(s.span, W, H) / Math.cos(s.lat * D2R);
  const tl = (s.tilt || 0) * D2R;
  const offs = v3.add(v3.mul(U, Math.cos(tl)), v3.mul(N, -Math.sin(tl)));
  const P = v3.add(T, v3.mul(offs, h));
  const f = v3.norm(v3.sub(T, P));
  let r = v3.norm(v3.cross(f, N)), u = v3.cross(r, f);
  const rl = (s.roll || 0) * D2R;
  if (rl) { const r2 = v3.add(v3.mul(r, Math.cos(rl)), v3.mul(u, Math.sin(rl))), u2 = v3.add(v3.mul(u, Math.cos(rl)), v3.mul(r, -Math.sin(rl))); r = r2; u = u2; }
  return { P, f, r, u, h, fpx: focalPx(H), W, H, c: 0, state: s, flat: true, kmUnit: R_KM * Math.cos(s.lat * D2R) };
}
// lon/lat -> screen. returns [x, y, visible, depth]
export function project(cam, lon, lat, alt = 0) {
  if (cam.flat) {
    let lo = lon * D2R; while (lo - cam.P[0] > Math.PI) lo -= 2 * Math.PI; while (lo - cam.P[0] < -Math.PI) lo += 2 * Math.PI;
    const v = v3.sub([lo, mercY(lat), alt / Math.cos(lat * D2R)], cam.P), z = v3.dot(v, cam.f);
    return [cam.W / 2 + cam.fpx * v3.dot(v, cam.r) / z, cam.H / 2 - cam.fpx * v3.dot(v, cam.u) / z, z > 0, z];
  }
  const p = v3.mul(ll2v(lon, lat), 1 + alt);
  const v = v3.sub(p, cam.P);
  const z = v3.dot(v, cam.f);
  const vis = z > 0 && v3.dot(ll2v(lon, lat), v3.mul(v, -1)) > -1e-9;
  const x = cam.W / 2 + cam.fpx * v3.dot(v, cam.r) / z;
  const y = cam.H / 2 - cam.fpx * v3.dot(v, cam.u) / z;
  return [x, y, vis, z];
}
// screen pixels per km at the target (for sizing things that live on the ground)
export function pxPerKm(cam) { return cam.flat ? cam.fpx / (cam.h * cam.kmUnit) : cam.fpx / (cam.h * R_KM); }

// ---------- van Wijk & Nuij optimal path ----------
function vanWijk(s0, s1, rho = 1.35) {
  const w0 = s0.span, w1 = s1.span;
  const u1 = gcDistKm([s0.lon, s0.lat], [s1.lon, s1.lat]);
  if (u1 < 1e-6 * Math.max(w0, w1)) {
    const S = Math.log(w1 / w0) / rho;
    return { S: Math.abs(S) || 0, at: (f) => ({ u: 0, w: w0 * Math.exp(rho * S * f) }), u1: 0 };
  }
  const r2 = rho * rho;
  const b = (i) => ((i ? w1 * w1 - w0 * w0 - r2 * r2 * u1 * u1 : w1 * w1 - w0 * w0 + r2 * r2 * u1 * u1) /
    (2 * (i ? w1 : w0) * r2 * u1));
  const r = (i) => Math.log(-b(i) + Math.sqrt(b(i) * b(i) + 1));
  const r0 = r(0), S = (r(1) - r0) / rho;
  const cosh = Math.cosh, sinh = Math.sinh, tanh = Math.tanh;
  return {
    S, u1, at: (f) => {
      const s = f * S;
      const u = w0 / r2 * (cosh(r0) * tanh(rho * s + r0) - sinh(r0));
      const w = w0 * cosh(r0) / cosh(rho * s + r0);
      return { u, w };
    }
  };
}
export function interpState(s0, s1, f, opt = {}) {
  const lerp = (a, b) => a + (b - a) * f;
  let lon, lat, span;
  if (opt.path === 'direct') {
    [lon, lat] = slerpLL([s0.lon, s0.lat], [s1.lon, s1.lat], f);
    span = Math.exp(lerp(Math.log(s0.span), Math.log(s1.span)));
  } else if (opt.path === 'level') {   // very long flights: north stays up (a great circle near the pole makes the globe spin)
    const vw = vanWijk(s0, s1, opt.rho || 1.35), { u, w } = vw.at(f), k = vw.u1 > 0 ? u / vw.u1 : f, d = ((s1.lon - s0.lon + 540) % 360) - 180;
    lon = s0.lon + d * k; lat = s0.lat + (s1.lat - s0.lat) * k; span = w;
  } else {
    const vw = vanWijk(s0, s1, opt.rho || 1.35);
    const { u, w } = vw.at(f);
    [lon, lat] = vw.u1 > 0 ? slerpLL([s0.lon, s0.lat], [s1.lon, s1.lat], u / vw.u1) : [s0.lon, s0.lat];
    span = w;
  }
  let dh = (s1.heading || 0) - (s0.heading || 0);
  return {
    lon, lat, span,
    tilt: lerp(s0.tilt || 0, s1.tilt || 0) + (opt.tiltArc || 0) * Math.sin(Math.PI * f),
    heading: (s0.heading || 0) + dh * f,
    roll: lerp(s0.roll || 0, s1.roll || 0) + (opt.rollArc || 0) * Math.sin(Math.PI * f),
  };
}

// ---------- keyframed camera track ----------
// keys: [{t, lon, lat, span | globe:rFrac, tilt, heading, roll, ease, path, drift, overshoot, rollArc, tiltArc}]
// A key's `t` is when the camera ARRIVES there; the move toward it starts at the previous key's `hold` end
// (prev.t + prev.hold) - so holds are explicit and the camera is never left idle by accident.
// drift: {zoom: %/s, pan:[dlon,dlat]/s, heading: deg/s} slow continuous motion while holding.
export class CameraTrack {
  constructor(keys, W, H) {
    this.W = W; this.H = H;
    this.keys = keys.map((k) => this.norm(k));
  }
  norm(k) {
    const o = Object.assign({ tilt: 0, heading: 0, roll: 0, hold: 0 }, k);
    if (o.globe !== undefined) o.span = globeSpan(o.globe, this.W, this.H);
    return o;
  }
  held(k, dt) {
    const d = k.drift || {};
    const s = Object.assign({}, k);
    if (d.zoom) s.span = k.span * Math.pow(1 - d.zoom / 100, dt);
    if (d.pan) { s.lon += d.pan[0] * dt; s.lat += d.pan[1] * dt; }
    if (d.heading) s.heading += d.heading * dt;
    if (d.roll) s.roll += d.roll * dt;
    return s;
  }
  at(t) {
    const K = this.keys;
    if (t <= K[0].t) return this.held(K[0], 0);
    for (let i = 1; i < K.length; i++) {
      const a = K[i - 1], b = K[i];
      // `from` = earliest start of this move (absolute time). Use it to keep the camera on a subject until the
      // narrator has FINISHED talking about it (rule: never leave a place while its sentence is still running).
      const start = b.from !== undefined ? Math.max(b.from, a.t) : a.t + (a.hold || 0);
      if (t < start) return this.held(a, t - a.t);
      if (t < b.t) {
        const x = (t - start) / (b.t - start);
        const ease = typeof b.ease === 'function' ? b.ease : (EASE[b.ease || 'ref']);
        const f = b.overshoot ? overshoot(x, b.overshoot) : ease(x);
        return interpState(this.held(a, start - a.t), b, f, b);
      }
    }
    const L = K[K.length - 1];
    return this.held(L, t - L.t);
  }
}

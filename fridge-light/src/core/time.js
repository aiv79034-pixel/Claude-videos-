// Deterministic time + easing + keyframe tracks. Every animated value in the film is a pure function of time.
export const FPS = 30;

export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
export const smoother = (t) => { t = clamp(t); return t * t * t * (t * (t * 6 - 15) + 10); };
export const easeOut = (t) => 1 - Math.pow(1 - clamp(t), 3);
export const easeIn = (t) => Math.pow(clamp(t), 3);
export const easeInOut = (t) => { t = clamp(t); return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
// overshoot (anticipation / follow-through)
export const backOut = (t, s = 1.7) => { t = clamp(t) - 1; return t * t * ((s + 1) * t + s) + 1; };
// 0 -> 1 between a and b (seconds), eased
export const ramp = (t, a, b, ease = smoother) => ease((t - a) / Math.max(1e-6, b - a));
// 0 -> 1 -> 0 window
export const pulse = (t, a, b, c, d, ease = smoother) => ramp(t, a, b, ease) * (1 - ramp(t, c, d, ease));
// damped spring response to a step at t0 (follow-through / settle)
export const settle = (t, t0, freq = 3, damp = 5) => {
  const x = t - t0; if (x <= 0) return 0;
  return Math.exp(-damp * x) * Math.sin(2 * Math.PI * freq * x);
};

// Seeded PRNG (mulberry32) so procedural detail is identical in every render chunk.
export function rng(seed) {
  let a = seed >>> 0;
  return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
// smooth 1D value noise (deterministic) for idle sway, breathing, hand-held drift
export function noise1(x, seed = 0) {
  const h = (n) => { const s = Math.sin(n * 127.1 + seed * 311.7) * 43758.5453; return s - Math.floor(s); };
  const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f);
  return lerp(h(i), h(i + 1), u) * 2 - 1;
}

// Keyframe track: keys = [[t, value(s)], ...]; per-segment easing (default smoother). Holds outside range.
export function track(keys, ease = smoother) {
  return (t) => {
    if (t <= keys[0][0]) return keys[0][1];
    const last = keys[keys.length - 1];
    if (t >= last[0]) return last[1];
    let i = 0; while (t > keys[i + 1][0]) i++;
    const [t0, v0, e0] = keys[i], [t1, v1] = keys[i + 1];
    const k = (e0 || ease)((t - t0) / (t1 - t0));
    if (Array.isArray(v0)) return v0.map((v, j) => lerp(v, v1[j], k));
    return lerp(v0, v1, k);
  };
}

// cine.js — CineShorts motion-design library (see cineshorts/REFERENCE_STYLE_BIBLE.md).
// Easing presets fitted to the references (velocity peak at ~30-40 % of a move), reference typography presets
// (captions, glow words, serif map titles, year stamps, label chips with hand-drawn arrows, counters),
// procedural volumetric cloud wipes and atmospheric overlays.
import { project } from './camera.js';

// ---------------- easing ----------------
export function bezier(x1, y1, x2, y2) {   // CSS-style cubic-bezier(x1,y1,x2,y2)
  const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx, cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
  const sx = (t) => ((ax * t + bx) * t + cx) * t, sy = (t) => ((ay * t + by) * t + cy) * t, dx = (t) => (3 * ax * t + 2 * bx) * t + cx;
  return (x) => {
    if (x <= 0) return 0; if (x >= 1) return 1;
    let t = x; for (let i = 0; i < 8; i++) { const d = dx(t); if (Math.abs(d) < 1e-6) break; t -= (sx(t) - x) / d; }
    t = Math.min(1, Math.max(0, t)); return sy(t);
  };
}
export const CEASE = {
  cine: bezier(0.30, 0.00, 0.15, 1.00),     // default move: quick start, long settle (peak ~33 %)
  punch: bezier(0.45, 0.00, 0.10, 1.00),    // hit on a word / number
  glide: bezier(0.40, 0.00, 0.30, 1.00),    // long establishing pull-outs
  whip: bezier(0.70, 0.00, 0.20, 1.00),     // fast travel (pair with motion blur)
  inout: bezier(0.45, 0.00, 0.55, 1.00),
};
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, t) => a + (b - a) * t;
const hsh = (n) => { const v = Math.sin(n * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); };
const fade = (t, t0, t1, fi = 0.15, fo = 0.2) => clamp((t - t0) / fi) * (t > t1 ? 1 - clamp((t - t1) / fo) : 1);

// ---------------- captions (Roboto Medium, 0.026 H, centre at 0.71 H, 2-4 word chunks) ----------------
export class CineCaptions {
  constructor(chunks, o = {}) { this.chunks = chunks; Object.assign(this, { y: 0.71, size: 0.026 }, o); }
  draw(ctx, t, W, H) {
    const c = this.chunks.find((k) => t >= k.t0 - 0.02 && t < k.t1 + 0.05); if (!c) return;
    const a = clamp((t - c.t0 + 0.02) / 0.13) * (t > c.t1 ? 1 - clamp((t - c.t1) / 0.05) : 1);
    const s = 1 + 0.03 * (1 - EASEO(clamp((t - c.t0) / 0.2)));
    const fs = H * this.size, it = c.italic || /\*/.test(c.text), txt = c.text.replace(/\*/g, '');
    ctx.save(); ctx.globalAlpha = a; ctx.translate(W / 2, H * this.y); ctx.scale(s, s);
    ctx.font = `${it ? 'italic ' : ''}500 ${fs}px Roboto`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.shadowColor = 'rgba(0,0,0,0.75)'; ctx.shadowBlur = fs * 0.35; ctx.shadowOffsetY = fs * 0.06;
    ctx.fillStyle = '#ffffff'; ctx.fillText(txt, 0, 0); ctx.restore();
  }
}
const EASEO = (x) => 1 - Math.pow(1 - x, 3);
// build 2-4 word chunks from aligned words [{w,t0,t1}]
export function chunkWords(words, max = 3) {
  const out = []; let cur = [];
  const flush = () => { if (cur.length) out.push({ text: cur.map((w) => w.w).join(' '), t0: cur[0].t0, t1: cur[cur.length - 1].t1 }); cur = []; };
  for (const w of words) { cur.push(w); if (cur.length >= max || /[.,!?;:]$/.test(w.w)) flush(); }
  flush();
  for (let i = 0; i < out.length - 1; i++) out[i].t1 = Math.min(out[i + 1].t0 - 0.01, Math.max(out[i].t1, out[i + 1].t0 - 0.25));
  return out;
}

// ---------------- glow word: heavy 3D extruded type with hot glow, flies in from the camera ----------------
// o: {text, t0, t1, x, y (screen fractions), size (fraction of W), tilt (deg), color, glow, depth, exit: 'lens'|'fade'}
export function glowWord(ctx, t, W, H, o) {
  const { t0, t1 } = o; if (t < t0 - 0.01 || t > t1 + 0.5) return;
  const inK = CEASE.punch(clamp((t - t0) / (o.inDur || 0.35)));
  let sc = lerp(o.from ?? 3.2, 1, inK), al = clamp((t - t0) / 0.12);
  const drift = 1 + (t - t0) * (o.drift ?? 0.025);
  if (t > t1) { const k = CEASE.whip(clamp((t - t1) / 0.4)); if (o.exit === 'fade') al *= 1 - k; else { sc *= 1 + k * 5; al *= 1 - k; } }
  const fs = W * (o.size || 0.16), x = W * (o.x ?? 0.5), y = H * (o.y ?? 0.42), d = fs * (o.depth ?? 0.07);
  ctx.save(); ctx.globalAlpha = al; ctx.translate(x, y); ctx.rotate(((o.tilt ?? -6) + (1 - inK) * 8) * Math.PI / 180); ctx.scale(sc * drift, sc * drift);
  ctx.font = `${fs}px Archivo`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  const glow = o.glow || '#ff2a2a';
  ctx.save(); ctx.filter = `blur(${fs * 0.35}px)`; ctx.globalAlpha = al * 0.85; ctx.fillStyle = glow; ctx.fillText(o.text, 0, 0); ctx.fillText(o.text, 0, 0); ctx.restore();
  for (let i = 8; i >= 1; i--) { ctx.fillStyle = `rgb(${120 - i * 6},${120 - i * 8},${130 - i * 8})`; ctx.fillText(o.text, d * i / 8 * 0.6, d * i / 8); }   // extrusion
  const g = ctx.createLinearGradient(0, -fs * 0.5, 0, fs * 0.5); g.addColorStop(0, '#ffffff'); g.addColorStop(1, o.color || '#e9ecf2');
  ctx.fillStyle = g; ctx.fillText(o.text, 0, 0);
  ctx.restore();
}

// ---------------- serif map title: world-anchored, tilted with the land, tracking collapses in ----------------
export function mapTitle(ctx, cam, t, o) {
  if (t < o.t0 || t > o.t1 + 0.4) return;
  const p = project(cam, o.lon, o.lat); if (!p[2]) return;
  const W = cam.W, k = CEASE.cine(clamp((t - o.t0) / 0.6)), a = fade(t, o.t0, o.t1, 0.25, 0.4);
  const ppk = W / (cam.state ? cam.state.span : 3000);   // scale with the map (km-sized type)
  const fs = o.km ? o.km * ppk : W * (o.size || 0.07);
  ctx.save(); ctx.globalAlpha = a; ctx.translate(p[0], p[1]); ctx.rotate((o.rot || 0) * Math.PI / 180);
  ctx.font = `${o.weight || 700} ${fs}px Playfair`; ctx.letterSpacing = `${fs * lerp(0.35, o.spacing ?? 0.04, k)}px`;
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.shadowColor = 'rgba(0,0,0,0.55)'; ctx.shadowBlur = fs * 0.18; ctx.shadowOffsetY = fs * 0.05;
  ctx.fillStyle = o.color || '#ffffff'; ctx.fillText(o.text, 0, 0);
  if (o.sub) { const f2 = fs * 0.42; ctx.font = `italic 600 ${f2}px Playfair`; ctx.letterSpacing = '0px'; ctx.fillStyle = o.subColor || '#ffe08a'; ctx.fillText(o.sub, 0, fs * 0.78); }
  ctx.restore();
}
// big thin year stamp printed on the map, slow push
export function yearStamp(ctx, t, W, H, o) {
  if (t < o.t0 || t > o.t1 + 0.5) return;
  const a = fade(t, o.t0, o.t1, 0.35, 0.5), s = 1.08 - 0.08 * CEASE.glide(clamp((t - o.t0) / 1.5)) + (t - o.t0) * 0.01;
  const fs = W * (o.size || 0.2);
  ctx.save(); ctx.globalAlpha = a; ctx.translate(W * (o.x ?? 0.5), H * (o.y ?? 0.36)); ctx.rotate((o.rot ?? -3) * Math.PI / 180); ctx.scale(s, s);
  ctx.font = `400 ${fs}px Playfair`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.shadowColor = 'rgba(0,0,0,0.45)'; ctx.shadowBlur = fs * 0.08; ctx.shadowOffsetY = fs * 0.03;
  ctx.fillStyle = o.color || '#1d1712'; ctx.fillText(o.text, 0, 0); ctx.restore();
}

// ---------------- label chip + hand-drawn arrow (world-anchored target) ----------------
export function labelChip(ctx, cam, t, o) {
  if (t < o.t0 || t > o.t1 + 0.3) return;
  const p = project(cam, o.lon, o.lat); if (!p[2]) return;
  const W = cam.W, a = fade(t, o.t0, o.t1, 0.1, 0.25), k = clamp((t - o.t0) / 0.22);
  const pop = k < 1 ? (k < 0.7 ? lerp(0.3, 1.1, k / 0.7) : lerp(1.1, 1, (k - 0.7) / 0.3)) : 1;
  const fs = W * (o.size || 0.04), off = o.off || [0.1, -0.12];
  const cx = p[0] + off[0] * W, cy = p[1] + off[1] * W;
  ctx.save(); ctx.globalAlpha = a;
  // arrow: curved hand-drawn stroke that draws on, from the chip to the target
  const ak = CEASE.cine(clamp((t - o.t0 - 0.12) / 0.45));
  if (ak > 0 && o.arrow !== false) {
    const vx = p[0] - cx, vy = p[1] - cy, vl = Math.hypot(vx, vy) || 1, ux = vx / vl, uy = vy / vl;
    const sx = cx + ux * fs * 1.1, sy = cy + uy * fs * 0.9, ex = p[0] - ux * W * 0.012, ey = p[1] - uy * W * 0.012;
    const bend = (o.bend ?? 0.35) * vl, mx = (sx + ex) / 2 - uy * bend, my = (sy + ey) / 2 + ux * bend;
    const N = 30, pts = []; for (let i = 0; i <= Math.round(N * ak); i++) { const u = i / N; pts.push([(1 - u) * (1 - u) * sx + 2 * u * (1 - u) * mx + u * u * ex, (1 - u) * (1 - u) * sy + 2 * u * (1 - u) * my + u * u * ey]); }
    ctx.strokeStyle = '#fff'; ctx.lineWidth = W * 0.006; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.shadowColor = 'rgba(0,0,0,0.55)'; ctx.shadowBlur = W * 0.008;
    if (pts.length > 1) { ctx.beginPath(); pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.stroke(); }
    if (ak >= 0.98 && pts.length > 2) { const [x1, y1] = pts[pts.length - 3], [x2, y2] = pts[pts.length - 1], an = Math.atan2(y2 - y1, x2 - x1), h = W * 0.028;
      ctx.beginPath(); ctx.moveTo(x2 - h * Math.cos(an - 0.55), y2 - h * Math.sin(an - 0.55)); ctx.lineTo(x2, y2); ctx.lineTo(x2 - h * Math.cos(an + 0.55), y2 - h * Math.sin(an + 0.55)); ctx.stroke(); }
    ctx.shadowColor = 'transparent';
  }
  ctx.translate(cx, cy); ctx.rotate((o.rot || 0) * Math.PI / 180); ctx.scale(pop, pop);
  ctx.font = `700 ${fs}px Roboto`; const tw = ctx.measureText(o.text).width, pw = tw + fs * 0.9, ph = fs * 1.45;
  ctx.shadowColor = 'rgba(0,0,0,0.45)'; ctx.shadowBlur = fs * 0.4; ctx.shadowOffsetY = fs * 0.1;
  ctx.fillStyle = o.bg || '#ffffff'; ctx.beginPath(); ctx.roundRect(-pw / 2, -ph / 2, pw, ph, fs * 0.25); ctx.fill();
  ctx.shadowColor = 'transparent'; ctx.fillStyle = o.fg || '#1a1a1a'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(o.text, 0, fs * 0.04);
  ctx.restore();
}

// ---------------- counter (bold numerals, count-up with scale bounce) ----------------
export function counter(ctx, t, W, H, o) {
  if (t < o.t0 || t > o.t1 + 0.3) return;
  const k = CEASE.cine(clamp((t - o.t0) / (o.dur || 0.8))), v = lerp(o.from || 0, o.to, k), a = fade(t, o.t0, o.t1, 0.1, 0.25);
  const s = 1 + 0.15 * Math.sin(clamp((t - o.t0) / 0.3) * Math.PI);
  const fs = W * (o.size || 0.12), txt = (o.prefix || '') + (o.fmt ? o.fmt(v) : Math.round(v).toLocaleString('en-US')) + (o.suffix || '');
  ctx.save(); ctx.globalAlpha = a; ctx.translate(W * (o.x ?? 0.5), H * (o.y ?? 0.2)); ctx.rotate((o.rot ?? -4) * Math.PI / 180); ctx.scale(s, s);
  ctx.font = `${fs}px Archivo`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = fs * 0.2; ctx.shadowOffsetY = fs * 0.06;
  ctx.fillStyle = o.color || '#ffe14a'; ctx.fillText(txt, 0, 0);
  if (o.label) { ctx.font = `700 ${fs * 0.32}px Roboto`; ctx.fillStyle = '#fff'; ctx.fillText(o.label, 0, fs * 0.72); }
  ctx.restore();
}

// ---------------- volumetric clouds ----------------
// Cloud puffs are pre-rendered fBm sprites (lit from the top-left, shaded underneath). A wipe brings layers of puffs
// in from the frame edges with parallax, covers the frame, then parts from the centre outward.
let SPRITES = null;
function makeSprites() {
  const N = 8, S = 384, out = [];
  for (let k = 0; k < N; k++) {
    const c = new OffscreenCanvas(S, S), g = c.getContext('2d'), img = g.createImageData(S, S), d = img.data;
    const grid = (f, sd) => { const n = f + 2, a = new Float32Array(n * n); for (let i = 0; i < a.length; i++) a[i] = hsh(i * 1.37 + sd * 91.3 + k * 17.1); return (x, y) => {
      const fx = x * f, fy = y * f, ix = Math.floor(fx), iy = Math.floor(fy), tx = fx - ix, ty = fy - iy, sx = tx * tx * (3 - 2 * tx), sy = ty * ty * (3 - 2 * ty);
      const v = (i, j) => a[(iy + j) * n + ix + i]; return lerp(lerp(v(0, 0), v(1, 0), sx), lerp(v(0, 1), v(1, 1), sx), sy); }; };
    const oct = [grid(4, 1), grid(8, 2), grid(16, 3), grid(32, 4)], amp = [0.5, 0.27, 0.14, 0.09];
    // lobes: several overlapping soft blobs give the cauliflower cumulus silhouette
    const lobes = Array.from({ length: 7 }, (_, i) => [0.3 + 0.4 * hsh(k * 9 + i), 0.35 + 0.3 * hsh(k * 7 + i + 0.5), 0.13 + 0.1 * hsh(k * 5 + i + 0.2)]);
    const dens = new Float32Array(S * S);
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
      const u = x / S, v = y / S; let L = 0;
      for (const [lx, ly, lr] of lobes) { const q = 1 - Math.hypot(u - lx, (v - ly) * 1.15) / lr; if (q > L) L = q; }
      let n = 0; for (let o = 0; o < 4; o++) n += oct[o](u, v) * amp[o];
      const rr = Math.hypot(u - 0.5, (v - 0.5) * 1.05) * 2, edge = clamp((1 - rr) / 0.3);
      dens[y * S + x] = clamp((L * 1.4 + (n - 0.5) * 0.9) * 2.2) * edge * edge * (3 - 2 * edge);
    }
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
      const i = y * S + x, dn = dens[i];
      // light from top-left: march a few samples toward the light; more density on the way = darker
      let occ = 0; for (let s2 = 1; s2 <= 5; s2++) { const xx = Math.max(0, x - s2 * 7), yy = Math.max(0, y - s2 * 9); occ += dens[yy * S + xx]; }
      const lit = clamp(1.05 - occ * 0.19 + (dn < 0.35 ? 0.15 : 0));
      const shadowC = [52, 64, 86], midC = [116, 130, 154], hiC = [208, 216, 228];
      const c3 = lit < 0.5 ? shadowC.map((v, j) => lerp(v, midC[j], lit / 0.5)) : midC.map((v, j) => lerp(v, hiC[j], (lit - 0.5) / 0.5));
      d[i * 4] = c3[0]; d[i * 4 + 1] = c3[1]; d[i * 4 + 2] = c3[2]; d[i * 4 + 3] = Math.round(255 * Math.pow(dn, 0.7));
    }
    g.putImageData(img, 0, 0); out.push(c);
  }
  return out;
}
// o: {t0 (start covering), tc (fully covered), t1 (start parting), t2 (gone), seed, tint}
export function cloudWipe(ctx, t, W, H, o) {
  if (t < o.t0 || t > o.t2) return;
  SPRITES ||= makeSprites();
  const cover = t < o.tc ? CEASE.glide(clamp((t - o.t0) / (o.tc - o.t0))) : t < o.t1 ? 1 : 1 - CEASE.inout(clamp((t - o.t1) / (o.t2 - o.t1)));
  // shadow on the map under the clouds
  ctx.save(); ctx.fillStyle = `rgba(20,28,44,${(0.55 * cover).toFixed(3)})`; ctx.fillRect(0, 0, W, H); ctx.restore();
  const N = 140, seed = o.seed || 1;
  for (let layer = 0; layer < 4; layer++) {
    const par = [0.6, 0.85, 1.15, 1.5][layer];
    for (let i = 0; i < N / 4; i++) {
      const id = layer * 100 + i + seed * 1000, h1 = hsh(id), h2 = hsh(id + 0.31), h3 = hsh(id + 0.77);
      // home position covering the frame (jittered grid), start position pushed out from the centre
      const gx = (i % 5 + 0.5) / 5, gy = (Math.floor(i / 5) % 7 + 0.5) / 7;
      const hx = (gx + (h1 - 0.5) * 0.3) * W * 1.15 - W * 0.075, hy = (gy + (h2 - 0.5) * 0.3) * H * 1.1 - H * 0.05;
      const dx = hx - W / 2, dy = hy - H / 2, dl = Math.hypot(dx, dy) || 1;
      const out = (1 - cover) * (Math.max(W, H) * 0.95) * par;
      const x = hx + dx / dl * out + Math.sin(t * 0.3 + id) * W * 0.02 * par, y = hy + dy / dl * out;
      const sz = W * (0.5 + h3 * 0.45) * (0.8 + layer * 0.14);
      const a = clamp(cover * 1.5 - h3 * 0.25) * [0.75, 0.85, 0.95, 1][layer];
      if (a <= 0.01) continue;
      ctx.save(); ctx.globalAlpha = a; ctx.translate(x, y); ctx.rotate((h1 - 0.5) * 1.2);
      ctx.drawImage(SPRITES[(i + layer * 2) % SPRITES.length], -sz / 2, -sz / 2, sz, sz); ctx.restore();
    }
  }
}
// light atmospheric haze drifting over the map (ambient, not a transition)
export function haze(ctx, t, W, H, o = {}) {
  SPRITES ||= makeSprites();
  const a = o.alpha ?? 0.18;
  for (let i = 0; i < 6; i++) {
    const h1 = hsh(i + 7), x = ((h1 * 1.6 + t * (o.speed ?? 0.015) * (1 + i * 0.2)) % 1.6 - 0.3) * W, y = (0.1 + 0.8 * hsh(i + 13)) * H, s = W * (1.1 + hsh(i + 3));
    ctx.save(); ctx.globalAlpha = a; ctx.drawImage(SPRITES[i % SPRITES.length], x - s / 2, y - s / 2, s, s); ctx.restore();
  }
}
// frame vignette (reference keeps edges darker)
export function vignette(ctx, W, H, a = 0.45) {
  const g = ctx.createRadialGradient(W / 2, H * 0.45, Math.min(W, H) * 0.35, W / 2, H * 0.45, Math.hypot(W, H) * 0.62);
  g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, `rgba(5,12,20,${a})`); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
}
// soft glowing ring around a world point (emphasis)
export function glowRing(ctx, cam, t, o) {
  if (t < o.t0 || t > o.t1 + 0.3) return;
  const p = project(cam, o.lon, o.lat); if (!p[2]) return;
  const W = cam.W, a = fade(t, o.t0, o.t1, 0.15, 0.3), pulse = 1 + 0.06 * Math.sin((t - o.t0) * 5), r = W * (o.r || 0.12) * pulse * (0.6 + 0.4 * CEASE.punch(clamp((t - o.t0) / 0.35)));
  ctx.save(); ctx.globalAlpha = a; ctx.globalCompositeOperation = 'lighter';
  ctx.filter = `blur(${W * 0.012}px)`; ctx.strokeStyle = o.color || '#ff3b3b'; ctx.lineWidth = W * 0.022; ctx.beginPath(); ctx.arc(p[0], p[1], r, 0, Math.PI * 2); ctx.stroke();
  ctx.filter = 'none'; ctx.strokeStyle = '#fff'; ctx.lineWidth = W * 0.004; ctx.beginPath(); ctx.arc(p[0], p[1], r, 0, Math.PI * 2); ctx.stroke();
  ctx.restore();
}

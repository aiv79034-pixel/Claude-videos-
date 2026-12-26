// ink.js — hand-drawn vector helpers for the LongVid cartoon style.
// Organic (slightly jittered) shapes, variable-width tapered ink lines, airbrushed shading and highlights.
export const INK = '#1a1512';
export const hsh = (n) => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
const noise1 = (x, seed) => { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return hsh(i + seed * 17.3) * (1 - u) + hsh(i + 1 + seed * 17.3) * u; };

// ---------- point lists ----------
export function ellipsePts(cx, cy, rx, ry, n = 72, jit = 0, seed = 0, a0 = 0, a1 = Math.PI * 2) {
  const out = [];
  for (let i = 0; i < n; i++) { const a = a0 + (a1 - a0) * (i / n), k = 1 + jit * (noise1(i * 0.35, seed) - 0.5) * 2; out.push([cx + Math.cos(a) * rx * k, cy + Math.sin(a) * ry * k]); }
  return out;
}
export function bez(p0, p1, p2, p3, n = 24) {
  const out = []; for (let i = 0; i <= n; i++) { const t = i / n, u = 1 - t;
    out.push([u * u * u * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t * t * t * p3[0], u * u * u * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t * t * t * p3[1]]); }
  return out;
}
export function quad(p0, p1, p2, n = 20) { return bez(p0, [p0[0] + (p1[0] - p0[0]) * 2 / 3, p0[1] + (p1[1] - p0[1]) * 2 / 3], [p2[0] + (p1[0] - p2[0]) * 2 / 3, p2[1] + (p1[1] - p2[1]) * 2 / 3], p2, n); }
export function jitter(pts, amp, seed = 0) {
  return pts.map(([x, y], i) => [x + (noise1(i * 0.3, seed) - 0.5) * 2 * amp, y + (noise1(i * 0.3, seed + 5) - 0.5) * 2 * amp]);
}
// smooth closed/open path through points (Catmull-Rom)
export function path(ctx, pts, closed = true) {
  const n = pts.length; ctx.beginPath(); if (n < 2) return;
  const P = (i) => closed ? pts[(i + n) % n] : pts[Math.max(0, Math.min(n - 1, i))];
  ctx.moveTo(P(0)[0], P(0)[1]);
  const m = closed ? n : n - 1;
  for (let i = 0; i < m; i++) {
    const p0 = P(i - 1), p1 = P(i), p2 = P(i + 1), p3 = P(i + 2);
    ctx.bezierCurveTo(p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6, p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6, p2[0], p2[1]);
  }
  if (closed) ctx.closePath();
}

// ---------- ink ----------
// variable-width ink line along an open polyline: width profile w(u) * hand pressure noise
export function stroke(ctx, pts, w, seed = 0, o = {}) {
  const n = pts.length; if (n < 2) return;
  const taper = o.taper ?? 0.35, col = o.color || INK, L = [], R = [];
  for (let i = 0; i < n; i++) {
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1;
    const u = i / (n - 1), prof = Math.min(1, Math.min(u, 1 - u) / Math.max(0.001, taper)) * (o.taper === 0 ? 0 : 1) + (o.taper === 0 ? 1 : 0);
    const k = (0.35 + 0.65 * Math.pow(Math.max(0, prof), 0.6)) * (0.82 + 0.36 * noise1(i * 0.25, seed)) * w / 2;
    L.push([pts[i][0] - dy / l * k, pts[i][1] + dx / l * k]); R.push([pts[i][0] + dy / l * k, pts[i][1] - dx / l * k]);
  }
  ctx.fillStyle = col; path(ctx, L.concat(R.reverse()), true); ctx.fill();
  if (o.cap !== false) for (const p of [pts[0], pts[n - 1]]) { ctx.beginPath(); ctx.arc(p[0], p[1], w * 0.2, 0, Math.PI * 2); ctx.fill(); }
}
// closed outline with gentle width variation (thicker on the shadow side = bottom-right)
export function outline(ctx, pts, w, seed = 0, col = INK) {
  const n = pts.length; let cx = 0, cy = 0; for (const p of pts) { cx += p[0]; cy += p[1]; } cx /= n; cy /= n;
  const L = [], R = [];
  for (let i = 0; i < n; i++) {
    const a = pts[(i - 1 + n) % n], b = pts[(i + 1) % n], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1;
    const nx = -dy / l, ny = dx / l, side = ((pts[i][0] - cx) * 0.6 + (pts[i][1] - cy)) / (Math.hypot(pts[i][0] - cx, pts[i][1] - cy) || 1);
    const k = w / 2 * (0.75 + 0.35 * Math.max(-0.4, side) + 0.25 * (noise1(i * 0.2, seed) - 0.5));
    L.push([pts[i][0] + nx * k, pts[i][1] + ny * k]); R.push([pts[i][0] - nx * k, pts[i][1] - ny * k]);
  }
  const ring = new Path2D(); addPath(ring, L); addPath(ring, R);
  ctx.save(); ctx.fillStyle = col; ctx.fill(ring, 'evenodd'); ctx.restore();
}
function addPath(p2d, pts) {
  const n = pts.length, P = (i) => pts[(i + n) % n];
  p2d.moveTo(P(0)[0], P(0)[1]);
  for (let i = 0; i < n; i++) { const p0 = P(i - 1), p1 = P(i), p2 = P(i + 1), p3 = P(i + 2);
    p2d.bezierCurveTo(p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6, p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6, p2[0], p2[1]); }
  p2d.closePath();
}

// ---------- paint ----------
// fill + airbrushed light: light from top-left. o: {base, light, dark, shadow (blurred inner shadow on the far side), hi}
export function paint(ctx, pts, o) {
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const [x, y] of pts) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
  const w = x1 - x0, h = y1 - y0, s = Math.max(w, h);
  ctx.save(); path(ctx, pts, true); ctx.fillStyle = o.base; ctx.fill(); ctx.clip();
  if (o.light || o.dark) {
    const g = ctx.createLinearGradient(x0 + w * 0.1, y0, x0 + w * 0.9, y1);
    g.addColorStop(0, o.light || 'rgba(255,255,255,0)'); g.addColorStop(0.45, 'rgba(255,255,255,0)'); g.addColorStop(1, o.dark || 'rgba(0,0,0,0)');
    ctx.fillStyle = g; ctx.fillRect(x0 - 2, y0 - 2, w + 4, h + 4);
  }
  if (o.shadow) {   // soft core shadow hugging the right/bottom edge
    ctx.filter = `blur(${Math.max(1, s * (o.shadowBlur ?? 0.06))}px)`; ctx.strokeStyle = o.shadow; ctx.lineWidth = s * (o.shadowW ?? 0.22);
    ctx.translate(s * 0.1, s * 0.06); path(ctx, pts, true); ctx.stroke(); ctx.setTransform(ctx.getTransform()); ctx.filter = 'none';
  }
  ctx.restore();
  if (o.hi) {        // specular / rim highlight blob, top-left
    ctx.save(); path(ctx, pts, true); ctx.clip(); ctx.filter = `blur(${Math.max(1, s * 0.05)}px)`; ctx.fillStyle = o.hi;
    ctx.beginPath(); ctx.ellipse(x0 + w * (o.hiX ?? 0.32), y0 + h * (o.hiY ?? 0.25), w * (o.hiW ?? 0.18), h * (o.hiH ?? 0.12), -0.5, 0, Math.PI * 2); ctx.fill();
    ctx.filter = 'none'; ctx.restore();
  }
}
// soft drop / contact shadow
export function softShadow(ctx, cx, cy, rx, ry, a = 0.28) {
  ctx.save(); ctx.filter = `blur(${Math.max(1, ry * 0.8)}px)`; ctx.fillStyle = `rgba(30,20,10,${a})`; ctx.beginPath(); ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2); ctx.fill(); ctx.restore();
}
// paper grain overlay (call once per frame at the end)
let GRAIN = null;
export function grain(ctx, W, H, a = 0.05, t = 0) {
  if (!GRAIN) { GRAIN = new OffscreenCanvas(256, 256); const g = GRAIN.getContext('2d'), im = g.createImageData(256, 256);
    for (let i = 0; i < im.data.length; i += 4) { const v = 128 + (Math.random() - 0.5) * 120; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 255; } g.putImageData(im, 0, 0); }
  ctx.save(); ctx.globalAlpha = a; ctx.globalCompositeOperation = 'overlay'; const p = ctx.createPattern(GRAIN, 'repeat');
  ctx.translate((Math.floor(t * 12) * 37) % 256, (Math.floor(t * 12) * 53) % 256); ctx.fillStyle = p; ctx.fillRect(-256, -256, W + 512, H + 512); ctx.restore();
}

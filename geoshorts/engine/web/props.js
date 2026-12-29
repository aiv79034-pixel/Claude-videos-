// PROPS — cartoon props drawn on top of the map (same hand-inked look as the flag characters: wobbly shapes,
// pressure-varying near-black outlines, flat cel colours with one soft shade). Every prop takes a screen
// position + a size in px and the clip time; physics are analytic (no state) so any frame can be rendered alone.
import { blobPts, polyPts, ptsPath, inkLine, limbPts } from './story.js';

const TAU = Math.PI * 2;
const INK = '#141414';
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, k) => a + (b - a) * k;
const easeOutBack = (k) => { const c = 1.9; k = clamp(k); return 1 + (c + 1) * Math.pow(k - 1, 3) + c * Math.pow(k - 1, 2); };

// ---------------------------------------------------------------- physics helpers
// drop from `h` (in units of the prop height) with gravity, hit at tHit, then a damped bounce.
// returns { y (units, 0 = resting), sx, sy (squash/stretch), v (vertical speed sign), hit (0..1 impact pulse) }
export function dropBounce(t, t0, { fall = 0.42, h = 2.4, damp = 5.2, freq = 2.6, amp = 0.32 } = {}) {
  const tHit = t0 + fall;
  if (t < t0) return { y: -h, sx: 1, sy: 1, hit: 0, before: true };
  if (t < tHit) { const k = (t - t0) / fall; const y = -h * (1 - k * k); return { y, sx: 0.93, sy: 1.1, hit: 0 }; }   // accelerating fall, stretched
  const u = t - tHit;
  const env = Math.exp(-damp * u);
  const y = -amp * env * Math.abs(Math.sin(Math.PI * freq * u));         // bounces off the ground
  const squash = env * Math.cos(Math.PI * freq * 2 * u) * 0.16;          // squash on contact, stretch in the air
  return { y, sx: 1 + squash, sy: 1 - squash, hit: env, u };
}
// secondary wobble that lags the main motion (for cups, straps, fins)
const jiggle = (u, f, d, a, ph = 0) => (u > 0 ? a * Math.exp(-d * u) * Math.sin(TAU * f * u + ph) : 0);

// ---------------------------------------------------------------- BRA (Brazil)
// cx, cy = landing point (screen px) ; W = total width px ; t0 = drop start
export function drawBra(ctx, cx, cy, W, t, t0, o = {}) {
  if (t < t0) return;
  const b = dropBounce(t, t0, { fall: o.fall ?? 0.45, h: o.h ?? 2.6 });
  const s = W / 2.4;                      // drawing units: the bra spans ~2.4 units wide
  const u = b.u || 0;
  ctx.save();
  ctx.translate(cx, cy + b.y * s * 1.2);
  // whole-body tilt settles from a little spin
  ctx.rotate(jiggle(u, 1.4, 3.2, 0.09, 0.4) + (b.u === undefined ? -0.12 * (1 - clamp((t - t0) / 0.45)) : 0));
  ctx.scale(s * b.sx, s * b.sy);
  ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  const lw = 0.045;
  // ---- straps (behind), swinging with lag
  for (const sd of [-1, 1]) {
    const sw = jiggle(u, 1.1, 2.4, 0.22, sd * 0.6) + (b.u === undefined ? -0.25 : 0);
    const base = [sd * 0.62, -0.45], top = [sd * (0.5 + 0.08 * sw), -1.2 + 0.05 * Math.abs(sw)];
    const pts = limbPts(base, top, sd * (0.12 + sw * 0.4), 300 + sd);
    // strap = inked outline + coloured core
    ctx.save(); const p = new Path2D(); pts.forEach((q, i) => (i ? p.lineTo(q[0], q[1]) : p.moveTo(q[0], q[1])));
    ctx.strokeStyle = INK; ctx.lineWidth = 0.13; ctx.stroke(p); ctx.strokeStyle = '#1d8a3c'; ctx.lineWidth = 0.075; ctx.stroke(p); ctx.restore();
  }
  // ---- back band
  const band = polyPts([[-1.18, -0.08], [1.18, -0.08], [1.12, 0.2], [-1.12, 0.2]], 311, 0.012, 10);
  ctx.fillStyle = '#16753a'; ctx.fill(ptsPath(band)); inkLine(ctx, band, lw);
  // ---- cups: each jiggles on its own (secondary motion)
  for (const sd of [-1, 1]) {
    const jx = jiggle(u, 3.1, 4.5, 0.05, sd), jy = jiggle(u, 2.7, 4.0, 0.07, sd * 1.3 + 1);
    ctx.save(); ctx.translate(sd * 0.56 + jx, -0.12 + jy); ctx.rotate(sd * 0.05 + jiggle(u, 2.2, 3.5, 0.06, sd));
    // cup = rounded half-dome (flat-ish top edge, full round bottom)
    const cup = [];
    for (let i = 0; i <= 28; i++) { const a = Math.PI * (i / 28); cup.push([Math.cos(a) * 0.58, 0.02 + Math.sin(a) * 0.5]); }
    cup.push([-0.5, -0.12]); cup.push([-0.18, -0.34]); cup.push([0.18, -0.34]); cup.push([0.5, -0.12]);
    const cp = polyPts(cup, 320 + sd * 7, 0.008, 2);
    const g = ctx.createRadialGradient(-0.15, -0.05, 0.05, 0, 0.1, 0.7); g.addColorStop(0, '#2fb35a'); g.addColorStop(1, '#127a35');
    ctx.fillStyle = g; ctx.fill(ptsPath(cp));
    ctx.save(); ctx.clip(ptsPath(cp));
    // Brazil motif: yellow rhombus + blue globe with a white band
    const rh = polyPts([[0, -0.22], [0.42, 0.08], [0, 0.4], [-0.42, 0.08]], 330 + sd, 0.006, 5);
    ctx.fillStyle = '#ffd92e'; ctx.fill(ptsPath(rh)); inkLine(ctx, rh, 0.02);
    const gl = blobPts(0, 0.08, 0.2, 0.2, 340 + sd, 0.03, 30, 0); ctx.fillStyle = '#1f3f9a'; ctx.fill(ptsPath(gl));
    ctx.save(); ctx.clip(ptsPath(gl)); ctx.beginPath(); ctx.ellipse(0.02, 0.12, 0.3, 0.16, -0.15, Math.PI * 1.12, Math.PI * 1.88); ctx.lineWidth = 0.045; ctx.strokeStyle = '#ffffff'; ctx.stroke(); ctx.restore();
    inkLine(ctx, gl, 0.018);
    // cel shade on the lower outer side + a soft highlight
    const sh = ctx.createLinearGradient(-0.5 * sd, -0.2, 0.55 * sd, 0.5); sh.addColorStop(0, 'rgba(255,255,255,0.16)'); sh.addColorStop(0.55, 'rgba(0,0,0,0)'); sh.addColorStop(1, 'rgba(0,0,0,0.28)');
    ctx.fillStyle = sh; ctx.fillRect(-1, -1, 2, 2); ctx.restore();
    // lace trim along the top edge
    ctx.fillStyle = '#fff6d6';
    for (let i = 0; i < 7; i++) { const k = i / 6; const x = lerp(-0.48, 0.48, k), y = -0.13 - Math.sin(Math.PI * k) * 0.2; ctx.beginPath(); ctx.arc(x, y, 0.035, 0, TAU); ctx.fill(); }
    inkLine(ctx, cp, lw);
    ctx.restore();
  }
  // ---- centre gore + bow
  const gore = polyPts([[-0.08, -0.25], [0.08, -0.25], [0.1, 0.2], [-0.1, 0.2]], 351, 0.006, 4);
  ctx.fillStyle = '#16753a'; ctx.fill(ptsPath(gore)); inkLine(ctx, gore, lw * 0.8);
  const bowW = jiggle(u, 3.5, 4, 0.1);
  for (const sd of [-1, 1]) { const bw = polyPts([[0, -0.26], [sd * 0.17, -0.36 + bowW * sd], [sd * 0.17, -0.16 - bowW * sd]], 360 + sd, 0.005, 4); ctx.fillStyle = '#ffd92e'; ctx.fill(ptsPath(bw)); inkLine(ctx, bw, 0.022); }
  const knot = blobPts(0, -0.26, 0.045, 0.04, 371, 0.05, 14, 0); ctx.fillStyle = '#ffd92e'; ctx.fill(ptsPath(knot)); inkLine(ctx, knot, 0.02);
  ctx.restore();
  // ---- impact: dust puff + ring on the ground at the first hit
  if (b.u !== undefined && b.u < 0.6) {
    const k = b.u / 0.6;
    ctx.save(); ctx.globalAlpha = (1 - k) * 0.9; ctx.strokeStyle = '#ffffff'; ctx.lineWidth = W * 0.012 * (1 - k);
    ctx.beginPath(); ctx.ellipse(cx, cy + s * 0.55, W * (0.45 + 0.35 * k), W * (0.08 + 0.06 * k), 0, 0, TAU); ctx.stroke();
    for (let i = 0; i < 9; i++) { const a = Math.PI * (0.05 + 0.9 * i / 8); const r = W * (0.45 + 0.45 * k);
      ctx.beginPath(); ctx.arc(cx + Math.cos(a) * r * 1.1 * (i % 2 ? 1 : -1), cy + s * 0.55 - Math.sin(a) * r * 0.25, W * 0.025 * (1 - k * 0.6), 0, TAU); ctx.fillStyle = 'rgba(255,248,230,0.9)'; ctx.fill(); }
    ctx.restore();
  }
}

// ---------------------------------------------------------------- GERM (Germany)
export function drawGerm(ctx, x, y, size, t, seed = 1, o = {}) {
  const s = size, ph = seed * 1.7;
  const hop = Math.abs(Math.sin(t * 7 + ph)) * (o.hop ?? 0.18);
  ctx.save(); ctx.translate(x, y - hop * s); ctx.rotate(Math.sin(t * 5 + ph) * 0.12); ctx.scale(s, s * (1 - hop * 0.3));
  // body with soft bumps
  const body = []; const n = 40;
  for (let i = 0; i < n; i++) { const a = (i / n) * TAU; const r = 0.5 + 0.06 * Math.sin(a * 7 + ph) + 0.03 * Math.sin(a * 3 + t * 4 + ph); body.push([Math.cos(a) * r, Math.sin(a) * r * 0.92]); }
  const g = ctx.createRadialGradient(-0.15, -0.2, 0.05, 0, 0, 0.6); g.addColorStop(0, o.light || '#b4ef6a'); g.addColorStop(1, o.color || '#5fb52f');
  ctx.fillStyle = g; ctx.fill(ptsPath(body));
  // little spikes (cilia)
  ctx.strokeStyle = INK; ctx.lineWidth = 0.05; ctx.lineCap = 'round';
  for (let i = 0; i < 9; i++) { const a = (i / 9) * TAU + ph; const w = Math.sin(t * 9 + i) * 0.08;
    ctx.beginPath(); ctx.moveTo(Math.cos(a) * 0.5, Math.sin(a) * 0.46); ctx.quadraticCurveTo(Math.cos(a + w) * 0.66, Math.sin(a + w) * 0.62, Math.cos(a + w * 2) * 0.72, Math.sin(a + w * 2) * 0.68); ctx.stroke();
    ctx.beginPath(); ctx.arc(Math.cos(a + w * 2) * 0.73, Math.sin(a + w * 2) * 0.69, 0.05, 0, TAU); ctx.fillStyle = INK; ctx.fill(); }
  // spots
  ctx.fillStyle = 'rgba(40,90,20,0.45)';
  for (const [sx, sy, r] of [[-0.25, 0.2, 0.07], [0.28, 0.25, 0.05], [0.05, 0.33, 0.04]]) { ctx.beginPath(); ctx.arc(sx, sy, r, 0, TAU); ctx.fill(); }
  inkLine(ctx, body, 0.07);
  // big eyes
  const look = o.look ?? [Math.sin(t * 1.3 + ph) * 0.03, 0];
  for (const sd of [-1, 1]) {
    const ex = sd * 0.17, ey = -0.08;
    const e = blobPts(ex, ey, 0.14, 0.16, seed * 13 + sd, 0.04, 22, 0); ctx.fillStyle = '#ffffff'; ctx.fill(ptsPath(e)); inkLine(ctx, e, 0.035);
    ctx.beginPath(); ctx.arc(ex + 0.03 + look[0], ey + 0.03, 0.065, 0, TAU); ctx.fillStyle = INK; ctx.fill();
    ctx.beginPath(); ctx.arc(ex + 0.01 + look[0], ey + 0.0, 0.022, 0, TAU); ctx.fillStyle = '#fff'; ctx.fill();
  }
  // mouth: cheeky grin
  inkLine(ctx, [[-0.14, 0.16], [-0.04, 0.24], [0.08, 0.23], [0.16, 0.13]], 0.05, { closed: false, taper: 1 });
  // tiny paper form held up (optional)
  if (o.form) {
    ctx.save(); ctx.translate(0.55, -0.2); ctx.rotate(0.2);
    const f = polyPts([[-0.16, -0.22], [0.16, -0.22], [0.16, 0.22], [-0.16, 0.22]], seed * 3, 0.01, 4); ctx.fillStyle = '#fbf6e6'; ctx.fill(ptsPath(f)); inkLine(ctx, f, 0.03);
    ctx.strokeStyle = 'rgba(20,20,20,0.6)'; ctx.lineWidth = 0.02; for (let i = 0; i < 4; i++) { ctx.beginPath(); ctx.moveTo(-0.1, -0.12 + i * 0.08); ctx.lineTo(0.1 - (i % 2) * 0.05, -0.12 + i * 0.08); ctx.stroke(); }
    ctx.restore();
  }
  ctx.restore();
}

// ---------------------------------------------------------------- SHARK FIN (Finland)
// x, y = waterline point ; size = fin height px ; dir = travel direction (+1 right, -1 left) ; rise 0..1
export function drawFin(ctx, x, y, size, t, dir = 1, rise = 1) {
  const s = size;
  ctx.save(); ctx.translate(x, y);
  // wake: foam V + ripples behind the fin
  ctx.save(); ctx.globalAlpha = 0.85 * rise;
  for (let i = 0; i < 4; i++) {
    const k = ((t * 1.6 + i / 4) % 1);
    ctx.beginPath(); ctx.ellipse(-dir * s * (0.2 + k * 1.2), s * 0.02, s * (0.25 + k * 0.6), s * (0.06 + k * 0.1), 0, 0, TAU);
    ctx.strokeStyle = `rgba(255,255,255,${(1 - k) * 0.8})`; ctx.lineWidth = s * 0.04 * (1 - k * 0.7); ctx.stroke();
  }
  ctx.beginPath(); ctx.moveTo(dir * s * 0.28, 0); ctx.quadraticCurveTo(-dir * s * 0.3, -s * 0.05, -dir * s * 1.4, -s * 0.12); ctx.moveTo(dir * s * 0.28, 0); ctx.quadraticCurveTo(-dir * s * 0.3, s * 0.08, -dir * s * 1.4, s * 0.16);
  ctx.strokeStyle = 'rgba(255,255,255,0.75)'; ctx.lineWidth = s * 0.05; ctx.stroke();
  ctx.restore();
  // fin body (clipped at the waterline so it rises out of the sea)
  ctx.save(); ctx.beginPath(); ctx.rect(-s * 2, -s * 2, s * 4, s * 2 + s * 0.02); ctx.clip();
  ctx.translate(0, s * (1 - rise) * 1.05); ctx.scale(dir, 1);
  const wob = Math.sin(t * 3) * 0.02;
  const fin = polyPts([[-0.42, 0.02], [-0.18, -0.45], [0.12 + wob, -1.0], [0.22, -0.55], [0.4, 0.02]], 501, 0.01, 6).map(([a, b]) => [a * s, b * s]);
  const g = ctx.createLinearGradient(-0.4 * s, -s, 0.4 * s, 0); g.addColorStop(0, '#9aa7b4'); g.addColorStop(0.6, '#6c7987'); g.addColorStop(1, '#4b5662');
  ctx.fillStyle = g; ctx.fill(ptsPath(fin));
  ctx.save(); ctx.clip(ptsPath(fin)); ctx.fillStyle = 'rgba(255,255,255,0.18)'; ctx.beginPath(); ctx.ellipse(-0.15 * s, -0.4 * s, 0.1 * s, 0.4 * s, 0.4, 0, TAU); ctx.fill(); ctx.restore();
  inkLine(ctx, fin, s * 0.06);
  ctx.restore();
  // waterline splash at the base
  ctx.fillStyle = 'rgba(255,255,255,0.9)';
  for (let i = 0; i < 6; i++) { const a = (i / 5 - 0.5) * 1.2; ctx.beginPath(); ctx.arc(Math.sin(a) * s * 0.42, -Math.abs(Math.sin(t * 11 + i)) * s * 0.06, s * 0.05, 0, TAU); ctx.fill(); }
  ctx.restore();
}

// ---------------------------------------------------------------- GIGACHAD overlay (for a flag character)
// fx, fy = flag character centre ; fw = flag width px ; t0 = transformation start
export function drawGigachad(ctx, fx, fy, fw, t, t0) {
  if (t < t0) return;
  const k = clamp((t - t0) / 0.5), pop = easeOutBack(k);
  // light rays behind (drawn first by the caller ideally; here additive on top is fine)
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = 0.55 * k;
  ctx.translate(fx, fy); ctx.rotate(t * 0.25);
  for (let i = 0; i < 12; i++) { ctx.rotate(TAU / 12); const g = ctx.createLinearGradient(0, 0, fw * 1.6, 0); g.addColorStop(0, 'rgba(255,230,140,0.9)'); g.addColorStop(1, 'rgba(255,230,140,0)');
    ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(fw * 1.6, -fw * 0.12); ctx.lineTo(fw * 1.6, fw * 0.12); ctx.closePath(); ctx.fill(); }
  ctx.restore();
  // massive chiselled jaw + neck under the flag (cartoon take on the meme)
  ctx.save(); ctx.translate(fx, fy + fw * 0.26); ctx.scale(fw * pop, fw * pop);
  const neck = polyPts([[-0.2, 0.25], [0.2, 0.25], [0.26, 0.62], [-0.26, 0.62]], 612, 0.006, 4);
  ctx.fillStyle = '#d9b08c'; ctx.fill(ptsPath(neck)); inkLine(ctx, neck, 0.035);
  const jaw = polyPts([[-0.5, -0.06], [0.5, -0.06], [0.5, 0.12], [0.3, 0.36], [0.12, 0.44], [-0.12, 0.44], [-0.3, 0.36], [-0.5, 0.12]], 611, 0.005, 3, 0);
  const jg = ctx.createLinearGradient(-0.5, 0, 0.5, 0.4); jg.addColorStop(0, '#f6dcc0'); jg.addColorStop(1, '#c99872');
  ctx.fillStyle = jg; ctx.fill(ptsPath(jaw));
  ctx.save(); ctx.clip(ptsPath(jaw));
  ctx.fillStyle = 'rgba(90,60,45,0.28)'; for (let i = 0; i < 70; i++) { const a = i * 2.4, r = 0.1 + (i % 7) * 0.045; ctx.beginPath(); ctx.arc(Math.cos(a) * r * 1.1, 0.24 + Math.sin(a) * r * 0.45, 0.008, 0, TAU); ctx.fill(); }   // stubble
  ctx.fillStyle = 'rgba(110,60,35,0.3)'; ctx.beginPath(); ctx.moveTo(0.2, -0.1); ctx.lineTo(0.55, 0.1); ctx.lineTo(0.2, 0.5); ctx.closePath(); ctx.fill();   // shadow side
  ctx.restore();
  inkLine(ctx, jaw, 0.045);
  inkLine(ctx, [[0, 0.32], [0.005, 0.43]], 0.03, { closed: false, taper: 1 });            // chin cleft
  inkLine(ctx, [[-0.16, 0.16], [0.0, 0.2], [0.17, 0.14]], 0.04, { closed: false, taper: 1 });   // confident smirk
  ctx.restore();
  // pixel 'deal with it' shades sliding down onto the eyes
  const sk = clamp((t - t0 - 0.15) / 0.45), sy = fy - fw * 0.05 - (1 - easeOutBack(sk)) * fw * 1.2;
  if (sk > 0) {
    ctx.save(); ctx.translate(fx, sy); const px = fw * 0.055;
    const rows = ['XXXXXXXXXXXXXXXX', 'XWWXXXX..XWWXXXX', 'XWXXXXX..XWXXXXX', '.XXXXX....XXXXX.', '..XXX......XXX..'];
    rows.forEach((r, j) => [...r].forEach((c, i) => { if (c === '.') return; ctx.fillStyle = c === 'W' ? '#ffffff' : '#0c0c0c'; ctx.fillRect((i - 8) * px, j * px, px + 0.5, px + 0.5); }));
    ctx.restore();
  }
  // sparkles
  for (let i = 0; i < 4; i++) {
    const a = t * 2 + i * 1.6, r = fw * (0.7 + 0.15 * Math.sin(t * 3 + i)), sz = fw * 0.08 * (0.6 + 0.4 * Math.sin(t * 6 + i * 2)) * k;
    const x = fx + Math.cos(a) * r, y = fy + Math.sin(a) * r * 0.7;
    ctx.save(); ctx.translate(x, y); ctx.fillStyle = '#fff8d0';
    ctx.beginPath(); for (let j = 0; j < 8; j++) { const rr = j % 2 ? sz * 0.25 : sz; const aa = j * Math.PI / 4; ctx.lineTo(Math.cos(aa) * rr, Math.sin(aa) * rr); } ctx.closePath(); ctx.fill(); ctx.restore();
  }
}

// ---------------------------------------------------------------- CALENDAR (Thanksgiving)
export function drawCalendar(ctx, x, y, w, t, t0, o = {}) {
  if (t < t0) return;
  const k = easeOutBack(clamp((t - t0) / 0.5)), h = w * 1.05;
  ctx.save(); ctx.translate(x, y); ctx.rotate(-0.06 + Math.sin(t * 2) * 0.02); ctx.scale(k, k);
  const page = polyPts([[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]], 701, w * 0.008, 6);
  ctx.fillStyle = '#fbf7ee'; ctx.fill(ptsPath(page));
  ctx.save(); ctx.clip(ptsPath(page)); ctx.fillStyle = '#d9483b'; ctx.fillRect(-w, -h / 2, w * 2, h * 0.24);
  ctx.fillStyle = '#ffffff'; ctx.font = `800 ${w * 0.15}px Lexend`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(o.month || 'NOVEMBER', 0, -h / 2 + h * 0.12);
  // day grid
  ctx.fillStyle = '#3a3a3a'; ctx.font = `600 ${w * 0.075}px Lexend`;
  let d = 1; const c0 = 5;   // Nov 1 on a Saturday-ish layout: start column
  for (let r = 0; r < 5; r++) for (let c = 0; c < 7; c++) { const idx = r * 7 + c - c0; if (idx < 0 || idx >= 30) continue; const dx = -w / 2 + w * (0.09 + c * 0.137), dy = -h / 2 + h * (0.34 + r * 0.14);
    ctx.fillText(String(idx + 1), dx, dy); if (idx + 1 === (o.day || 26)) { const ck = clamp((t - t0 - 0.5) / 0.4); ctx.save(); ctx.strokeStyle = '#d9483b'; ctx.lineWidth = w * 0.022;
      ctx.beginPath(); ctx.ellipse(dx, dy, w * 0.085, w * 0.06, -0.2, -0.5, -0.5 + TAU * ck); ctx.stroke(); ctx.restore(); } }
  ctx.restore();
  inkLine(ctx, page, w * 0.025);
  // rings
  for (const sx of [-0.25, 0.25]) { ctx.beginPath(); ctx.ellipse(sx * w, -h / 2, w * 0.03, w * 0.07, 0, 0, TAU); ctx.fillStyle = '#888'; ctx.fill(); ctx.lineWidth = w * 0.015; ctx.strokeStyle = INK; ctx.stroke(); }
  ctx.restore();
  // label under it
  if (o.label) { const lk = clamp((t - t0 - 0.7) / 0.3); ctx.save(); ctx.globalAlpha = lk; ctx.font = `800 ${w * 0.16}px Lexend`; ctx.textAlign = 'center'; ctx.lineWidth = w * 0.04; ctx.strokeStyle = INK; ctx.lineJoin = 'round';
    ctx.strokeText(o.label, x, y + h * 0.72 * k); ctx.fillStyle = '#ffcf4a'; ctx.fillText(o.label, x, y + h * 0.72 * k); ctx.restore(); }
}

// ---------------------------------------------------------------- IMPACT STAR
export function drawImpact(ctx, x, y, size, t, t0, text = '') {
  const u = t - t0; if (u < 0 || u > 0.9) return;
  const k = easeOutBack(clamp(u / 0.18)), fade = 1 - clamp((u - 0.55) / 0.35);
  ctx.save(); ctx.translate(x, y); ctx.rotate(0.2); ctx.scale(k * size, k * size); ctx.globalAlpha = fade;
  const pts = []; for (let i = 0; i < 20; i++) { const a = (i / 20) * TAU; const r = i % 2 ? 0.42 : 0.75 + 0.15 * Math.sin(i * 3.7); pts.push([Math.cos(a) * r, Math.sin(a) * r]); }
  ctx.fillStyle = '#fff1a6'; ctx.fill(ptsPath(pts));
  const in2 = pts.map(([a, b]) => [a * 0.62, b * 0.62]); ctx.fillStyle = '#ffb12e'; ctx.fill(ptsPath(in2));
  inkLine(ctx, pts, 0.05);
  if (text) { ctx.rotate(-0.2); ctx.font = '900 0.34px Lexend'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineWidth = 0.08; ctx.strokeStyle = INK; ctx.lineJoin = 'round'; ctx.strokeText(text, 0, 0); ctx.fillStyle = '#ffffff'; ctx.fillText(text, 0, 0); }
  ctx.restore();
}

// ---------------------------------------------------------------- POP LETTERS (B. R. A.)
// letters: [{ch, t}] ; pops each letter in with a bounce at its time, gold fill + thick ink outline
export function drawPopLetters(ctx, x, y, size, letters, t, o = {}) {
  const gap = size * (o.gap ?? 0.95), x0 = x - gap * (letters.length - 1) / 2;
  letters.forEach((L, i) => {
    if (t < L.t) return;
    const k = easeOutBack(clamp((t - L.t) / 0.28)), wob = Math.sin((t - L.t) * 9) * Math.exp(-(t - L.t) * 3) * 0.12;
    ctx.save(); ctx.translate(x0 + i * gap, y); ctx.rotate(wob + (i - 1) * 0.06); ctx.scale(k, k);
    ctx.font = `900 ${size}px Lexend`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    ctx.lineWidth = size * 0.16; ctx.strokeStyle = INK; ctx.strokeText(L.ch, 0, 0);
    const g = ctx.createLinearGradient(0, -size / 2, 0, size / 2); g.addColorStop(0, o.c1 || '#fff07a'); g.addColorStop(1, o.c2 || '#ffb21f');
    ctx.fillStyle = g; ctx.fillText(L.ch, 0, 0); ctx.restore();
  });
}

// ================================================================ image props (user-supplied ChatGPT renders)
// Ballistic drop with restitution: real bounces, each lower than the last; returns the frame state.
export function bounceSim(t, t0, { h = 1.0, g = 9.0, e = 0.42, vmin = 0.18 } = {}) {
  const u = t - t0; if (u < 0) return { pre: true, y: h, v: 0, contacts: [] };
  const tf = Math.sqrt(2 * h / g); const contacts = [{ t: t0 + tf, v: g * tf }];
  if (u < tf) return { y: h - 0.5 * g * u * u, v: -g * u, falling: true, contacts };
  let tc = tf, v = g * tf * e;
  while (v > vmin) { const fl = 2 * v / g; if (u < tc + fl) { const s = u - tc; return { y: v * s - 0.5 * g * s * s, v: v - g * s, contacts }; } tc += fl; contacts.push({ t: t0 + tc, v: v }); v *= e; }
  return { y: 0, v: 0, rest: true, contacts };
}
// damped spring response to a list of impulses (contacts) — secondary motion for cups / straps / rocking
function springResp(t, contacts, f, zeta, gain, ph = 0) {
  let s = 0;
  for (const c of contacts) { const u = t - c.t; if (u <= 0) continue; const w = TAU * f; s += gain * c.v * Math.exp(-zeta * w * u) * Math.sin(w * Math.sqrt(1 - zeta * zeta) * u + ph); }
  return s;
}
// BRA from an image: grid-warped so each cup and strap moves on its own.
// cx, cy = landing point (bottom-centre of the bra on the map), W = width px
export function drawBraImage(ctx, img, cx, cy, W, t, t0, o = {}) {
  if (t < t0 || !img) return;
  const H = W * img.height / img.width;
  const sim = bounceSim(t, t0, { h: o.h ?? 1.0, e: 0.4 });
  const lift = sim.y * (o.dropPx ?? H * 2.4);
  // squash on each contact, proportional to impact speed (short, ~0.12 s), stretch while falling fast
  let sq = 0; for (const c of sim.contacts) { const u = t - c.t; if (u > 0 && u < 0.22) sq += Math.sin(Math.PI * u / 0.22) * 0.05 * c.v; }
  if (sim.falling) sq = -Math.min(0.12, -sim.v * 0.025);
  const sx = 1 + sq * 0.8, sy = 1 - sq;
  // rocking: one side lands first -> a damped rotation
  const rock = springResp(t, sim.contacts, 1.6, 0.18, 0.012, 0.5) + (sim.falling ? -0.18 * sim.y : 0);
  const cupL = springResp(t, sim.contacts, 3.4, 0.12, 0.010, 0.0), cupR = springResp(t, sim.contacts, 3.0, 0.12, 0.010, 0.9);
  const strap = springResp(t, sim.contacts, 1.9, 0.14, 0.03, 0.0), strapSw = springResp(t, sim.contacts, 1.3, 0.1, 0.012, 1.2);
  // ground shadow (grows / darkens as it gets closer)
  ctx.save(); const sk = 1 - Math.min(1, lift / (H * 2.4)); ctx.globalAlpha = 0.18 + 0.32 * sk;
  ctx.filter = `blur(${(W * (0.03 + 0.05 * (1 - sk))).toFixed(1)}px)`; ctx.fillStyle = '#000';
  ctx.beginPath(); ctx.ellipse(cx, cy - H * 0.02, W * (0.35 + 0.12 * sk), H * (0.06 + 0.03 * sk), 0, 0, TAU); ctx.fill(); ctx.restore();
  // grid-warped image
  ctx.save(); ctx.translate(cx, cy - lift); ctx.rotate(rock); ctx.scale(sx, sy);
  const NX = 28, NY = 18, iw = img.width, ih = img.height;
  const bump = (x, a, b) => (x < a || x > b ? 0 : Math.sin(Math.PI * (x - a) / (b - a)));
  for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) {
    const u0 = i / NX, v0 = j / NY, uc = (i + 0.5) / NX, vc = (j + 0.5) / NY;
    let dx = 0, dy = 0;
    const cupW = bump(vc, 0.36, 1.05);
    dy += (cupL * bump(uc, 0.02, 0.5) + cupR * bump(uc, 0.5, 0.98)) * cupW * H;
    dx += (cupL * bump(uc, 0.02, 0.5) * -0.4 + cupR * bump(uc, 0.5, 0.98) * 0.4) * cupW * W * 0.3;
    if (vc < 0.42) { const k = Math.pow((0.42 - vc) / 0.42, 1.4); dy += strap * k * H; dx += strapSw * k * W * (uc < 0.5 ? -1 : 1); }
    ctx.drawImage(img, u0 * iw, v0 * ih, iw / NX, ih / NY, -W / 2 + u0 * W + dx, -H + v0 * H + dy, W / NX + 0.8, H / NY + 0.8);
  }
  ctx.restore();
  // dust ring + puffs at the first (hardest) contact
  const c0 = sim.contacts[0]; const u = t - c0.t;
  if (u > 0 && u < 0.7) { const k = u / 0.7;
    ctx.save(); ctx.globalAlpha = (1 - k) * 0.85; ctx.strokeStyle = '#fffaf0'; ctx.lineWidth = W * 0.01 * (1 - k);
    ctx.beginPath(); ctx.ellipse(cx, cy, W * (0.45 + 0.4 * k), H * (0.1 + 0.08 * k), 0, 0, TAU); ctx.stroke();
    for (let i = 0; i < 12; i++) { const a = Math.PI * (i / 11); const r = W * (0.42 + 0.5 * k) * (0.8 + 0.25 * Math.sin(i * 7.1));
      ctx.beginPath(); ctx.arc(cx - Math.cos(a) * r, cy - Math.sin(a) * H * 0.18 * k - H * 0.02, W * 0.022 * (1 - 0.5 * k), 0, TAU); ctx.fillStyle = 'rgba(255,250,235,0.9)'; ctx.fill(); }
    ctx.restore(); }
}

// SHARK FIN from an image (side profile, tip pointing right = swimming LEFT in the source).
// path(tt) -> [x, y] screen position of the fin base; size = fin height px. 2.5D: the fin turns with the
// heading (foreshortened when swimming toward / away from camera, mirrored when changing direction), banks into
// turns, bobs, and sits in real-looking water: foam collar, V-wake, trailing foam, ripples, spray, an underwater
// body shadow and a wobbly reflection.
export function drawFinImage(ctx, img, path, size, t, t0, o = {}) {
  if (t < t0 || !img) return;
  const rise = easeOutBack(clamp((t - t0) / 0.8)) * clamp((t - t0) / 0.25);
  const p = path(t), pa = path(t - 0.06), pb = path(t + 0.06);
  const vx = pb[0] - pa[0], vy = pb[1] - pa[1], head = Math.atan2(vy, vx);
  const h2 = Math.atan2(path(t + 0.18)[1] - path(t + 0.06)[1], path(t + 0.18)[0] - path(t + 0.06)[0]);
  let turn = h2 - head; turn = Math.atan2(Math.sin(turn), Math.cos(turn));
  const cx = Math.cos(head), side = 0.2 + 0.8 * Math.abs(cx), dir = cx >= 0 ? -1 : 1;   // image swims left; mirror when moving right
  const bob = Math.sin(t * 3.1) * size * 0.025;
  const [x, y] = p;
  const W = size * img.width / img.height;
  // ---- underwater body (top-down shadow along the heading) with a swaying tail
  ctx.save(); ctx.translate(x, y + size * 0.05); ctx.rotate(head); ctx.scale(1, 0.55); ctx.globalAlpha = 0.32 * rise;
  ctx.filter = `blur(${(size * 0.09).toFixed(1)}px)`; ctx.fillStyle = '#04141c';
  ctx.beginPath(); ctx.ellipse(-size * 0.35, 0, size * 1.5, size * 0.42, 0, 0, TAU); ctx.fill();
  const tw = Math.sin(t * 6) * size * 0.25;
  ctx.beginPath(); ctx.moveTo(-size * 1.7, 0); ctx.lineTo(-size * 2.5, -size * 0.45 + tw); ctx.lineTo(-size * 2.25, tw * 0.3); ctx.lineTo(-size * 2.5, size * 0.45 + tw); ctx.closePath(); ctx.fill();
  ctx.restore();
  // ---- trailing foam + V-wake from the recent path
  const N = 34, hist = []; for (let k = 0; k <= N; k++) { const tt = t - k * 0.055; if (tt < t0) break; hist.push([path(tt), k]); }
  for (let k = 1; k < hist.length; k++) {
    const [q, age] = hist[k], [q0] = hist[k - 1];
    const dx = q0[0] - q[0], dy = q0[1] - q[1], l = Math.hypot(dx, dy) || 1, nx = -dy / l, ny = dx / l;
    const a = (1 - age / N) * rise, spread = size * (0.25 + age * 0.06);
    ctx.save(); ctx.globalAlpha = a * 0.55; ctx.strokeStyle = '#eaf6fb'; ctx.lineCap = 'round';
    ctx.lineWidth = size * 0.05 * (1 - age / N) + 0.8;
    for (const s of [-1, 1]) { ctx.beginPath(); ctx.moveTo(q0[0] + nx * s * (spread - size * 0.06), q0[1] + ny * s * (spread - size * 0.06) * 0.5); ctx.lineTo(q[0] + nx * s * spread, q[1] + ny * s * spread * 0.5); ctx.stroke(); }
    ctx.globalAlpha = a * 0.35; ctx.lineWidth = size * 0.09 * (1 - age / N) + 1; ctx.filter = `blur(${(size * 0.03).toFixed(1)}px)`;
    const wig = Math.sin(age * 1.7 + t * 5) * size * 0.04;
    ctx.beginPath(); ctx.moveTo(q0[0] + nx * wig, q0[1] + ny * wig); ctx.lineTo(q[0] - nx * wig, q[1] - ny * wig); ctx.stroke();
    ctx.restore();
  }
  // ---- expanding ripples emitted from the base
  for (let i = 0; i < 5; i++) {
    const ph = ((t - t0) * 1.8 + i / 5) % 1, rr = size * (0.3 + ph * 1.6);
    const em = path(t - ph / 1.8);
    ctx.save(); ctx.globalAlpha = (1 - ph) * 0.45 * rise; ctx.strokeStyle = '#d8eef6'; ctx.lineWidth = size * 0.025 * (1 - ph) + 0.6;
    ctx.beginPath(); ctx.ellipse(em[0], em[1], rr, rr * 0.38, 0, 0, TAU); ctx.stroke(); ctx.restore();
  }
  // ---- reflection (flipped, wobbly, faint)
  ctx.save(); ctx.globalAlpha = 0.16 * rise; ctx.translate(x, y + 1); ctx.scale(dir * side, -0.6);
  const RS = 10; for (let j = 0; j < RS; j++) { const sy = img.height * j / RS, dxw = Math.sin(t * 7 + j) * size * 0.03;
    ctx.drawImage(img, 0, sy, img.width, img.height / RS, -W / 2 + dxw, -size * rise + size * j / RS, W, size / RS + 1); }
  ctx.restore();
  // ---- the fin itself (clipped at a wavy waterline, colour-graded to the sea)
  ctx.save();
  ctx.beginPath(); ctx.moveTo(x - W * 2, y - size * 3);
  ctx.lineTo(x + W * 2, y - size * 3);
  for (let i = 0; i <= 24; i++) { const xx = x + W * 2 - i * W * 4 / 24; ctx.lineTo(xx, y + Math.sin(xx * 0.08 + t * 6) * size * 0.015); }
  ctx.closePath(); ctx.clip();
  ctx.translate(x, y + bob); ctx.rotate(clamp(-turn * 1.4, -0.22, 0.22)); ctx.scale(dir * side, 1);
  const off = document.createElement('canvas'); off.width = Math.ceil(W); off.height = Math.ceil(size);
  const oc = off.getContext('2d'); oc.drawImage(img, 0, 0, W, size);
  oc.globalCompositeOperation = 'source-atop';
  const g = oc.createLinearGradient(0, 0, 0, size); g.addColorStop(0, 'rgba(255,240,220,0.06)'); g.addColorStop(0.65, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(18,70,92,0.45)');
  oc.fillStyle = g; oc.fillRect(0, 0, W, size);
  ctx.drawImage(off, -W / 2, -size * rise);
  ctx.restore();
  // ---- foam collar + spray at the base
  ctx.save(); ctx.globalAlpha = 0.9 * rise;
  for (let i = 0; i < 14; i++) { const a = (i / 14) * TAU, r = W * side * 0.42 * (0.8 + 0.3 * Math.sin(i * 3.3 + t * 9));
    ctx.beginPath(); ctx.arc(x + Math.cos(a) * r, y + Math.sin(a) * r * 0.25, size * (0.035 + 0.015 * Math.sin(i + t * 11)), 0, TAU); ctx.fillStyle = 'rgba(245,252,255,0.85)'; ctx.fill(); }
  for (let i = 0; i < 16; i++) {   // spray droplets thrown forward and up, falling back with gravity
    const life = 0.45, ph = ((t - t0) / life + i / 16) % 1, s = ph * life;
    const ang = -Math.PI / 2 - 0.9 + (i % 5) * 0.45, sp = size * (2.2 + (i % 3) * 0.6);
    const ox = x + cx * W * side * 0.45, oy = y;
    const px = ox + Math.cos(ang) * sp * s * (cx >= 0 ? 1 : -1) * 0.6, py = oy + Math.sin(ang) * sp * s + 0.5 * size * 9 * s * s;
    if (py > oy + 2) continue;
    ctx.beginPath(); ctx.arc(px, py, size * 0.02 * (1 - ph) + 0.6, 0, TAU); ctx.fillStyle = `rgba(240,250,255,${0.9 * (1 - ph)})`; ctx.fill();
  }
  ctx.restore();
}

// GIGACHAD reveal from an image: flash, light rays, portrait pops in with a glow, pixel shades drop onto the eyes.
// x, y = centre of the portrait ; h = portrait height px ; eyes = [ex, ey] fraction of the image (eye-line centre)
export function drawGigachadImage(ctx, img, x, y, h, t, t0, o = {}) {
  if (t < t0 || !img) return;
  const u = t - t0, w = h * img.width / img.height;
  // flash
  if (u < 0.35) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = 1 - u / 0.35; const g = ctx.createRadialGradient(x, y, 0, x, y, h * 0.9);
    g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(1, 'rgba(255,255,255,0)'); ctx.fillStyle = g; ctx.fillRect(x - h, y - h, h * 2, h * 2); ctx.restore(); }
  // rotating rays in the Chad flag colours (optional)
  if (o.rays) {
  ctx.save(); ctx.globalAlpha = Math.min(1, u / 0.4) * 0.6; ctx.translate(x, y); ctx.rotate(u * 0.35);
  const cols = ['rgba(0,38,100,', 'rgba(254,203,0,', 'rgba(198,12,48,'];
  for (let i = 0; i < 18; i++) { ctx.rotate(TAU / 18); const g = ctx.createLinearGradient(0, 0, h * 1.1, 0); g.addColorStop(0, cols[i % 3] + '0.85)'); g.addColorStop(1, cols[i % 3] + '0)');
    ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(h * 1.1, -h * 0.09); ctx.lineTo(h * 1.1, h * 0.09); ctx.closePath(); ctx.fill(); }
  ctx.restore();
  }
  // portrait with sticker outline + glow
  const k = easeOutBack(clamp(u / 0.45));
  ctx.save(); ctx.translate(x, y); ctx.scale(k, k);
  ctx.shadowColor = o.glow ? 'rgba(255,240,190,0.95)' : 'rgba(0,0,0,0.45)'; ctx.shadowBlur = h * (o.glow ? 0.05 : 0.025); ctx.shadowOffsetY = o.glow ? 0 : h * 0.012;
  for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1], [-0.7, -0.7], [0.7, 0.7], [0.7, -0.7], [-0.7, 0.7]]) ctx.drawImage(img, -w / 2 + dx * h * 0.012, -h / 2 + dy * h * 0.012, w, h);
  ctx.shadowBlur = 0; ctx.globalCompositeOperation = 'source-atop'; ctx.fillStyle = '#ffffff'; ctx.fillRect(-w, -h, w * 2, h * 2);
  ctx.globalCompositeOperation = 'source-over'; ctx.drawImage(img, -w / 2, -h / 2, w, h);
  ctx.restore();
  // pixel shades slide down onto the eyes
  const eyes = o.eyes || [0.365, 0.314], sk = o.shades === false ? 0 : clamp((u - 0.55) / 0.45);
  if (sk > 0) {
    const ex = x + (eyes[0] - 0.5) * w * k, ey = y + (eyes[1] - 0.5) * h * k - (1 - easeOutBack(sk)) * h * 0.7;
    ctx.save(); ctx.translate(ex, ey); ctx.rotate(o.tilt ?? -0.06); const px = w * 0.024;
    const rows = ['XXXXXXXXXXXXXXXXXX', 'XWWXXXXX..XWWXXXXX', 'XWXXXXXX..XWXXXXXX', '.XXXXXX....XXXXXX.', '..XXXX......XXXX..'];
    rows.forEach((r, j) => [...r].forEach((c, i) => { if (c === '.') return; ctx.fillStyle = c === 'W' ? '#ffffff' : '#0a0a0a'; ctx.fillRect((i - 9) * px, (j - 1) * px, px + 0.6, px + 0.6); }));
    ctx.restore();
  }
}

// STEAM: soft wisps rising from a hot dish (x, y = base, size = wisp height px)
export function drawSteam(ctx, x, y, size, t, t0, n = 5) {
  if (t < t0) return;
  const k = clamp((t - t0) / 0.6);
  ctx.save(); ctx.lineCap = 'round';
  for (let i = 0; i < n; i++) {
    const ph = ((t - t0) * 0.55 + i / n) % 1, ox = (i - (n - 1) / 2) * size * 0.32;
    const a = Math.sin(Math.PI * ph) * 0.55 * k;
    ctx.globalAlpha = a; ctx.strokeStyle = '#ffffff'; ctx.lineWidth = size * 0.07 * (1 - ph * 0.5); ctx.filter = `blur(${(size * 0.035).toFixed(1)}px)`;
    ctx.beginPath();
    for (let j = 0; j <= 12; j++) { const v = j / 12, yy = y - ph * size * 0.6 - v * size * 0.7, xx = x + ox + Math.sin(v * 5 + t * 2.2 + i) * size * 0.12 * (0.4 + v);
      if (j) ctx.lineTo(xx, yy); else ctx.moveTo(xx, yy); }
    ctx.stroke();
  }
  ctx.restore();
}

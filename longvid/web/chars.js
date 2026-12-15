// LongVid cartoon characters v2 — hand-drawn look: organic shapes, tapered ink, airbrushed light (top-left),
// fabric folds with crease shading, metal with specular highlights. Our own designs in the round-head genre.
// drawPerson(ctx, x, y, H, spec, t): (x, y) = feet centre on the ground, H = total height in px.
import { INK, hsh, ellipsePts, bez, quad, jitter, path, stroke, outline, paint, softShadow } from './ink.js';

export const PAL = {
  skin: '#fae2d2', toga: '#fcfcfc', stripe: '#6a2650', red: '#b82b25', bronze: '#bca46c', iron: '#a3abb3',
  hairGrey: '#7b7b7b', hairDark: '#3b2a21', hairBrown: '#5b3b25', hairBlond: '#d6ad55', leather: '#6a4528', gold: '#d8b04a',
};
const shade = (hex, k) => { const n = parseInt(hex.slice(1), 16); let r = n >> 16, g = (n >> 8) & 255, b = n & 255;
  const f = (c) => Math.round(k < 0 ? c * (1 + k) : c + (255 - c) * k); return `rgb(${f(r)},${f(g)},${f(b)})`; };

// ---------------- body silhouette ----------------
function bodyPts(cx, top, bot, wt, wb, u, seed) {
  const r = wt * 0.2, pts = [];
  pts.push(...quad([cx - wt / 2, top + r], [cx - wt / 2, top], [cx - wt / 2 + r, top], 6));
  pts.push(...quad([cx + wt / 2 - r, top], [cx + wt / 2, top], [cx + wt / 2, top + r], 6));
  pts.push(...quad([cx + wt / 2, top + r], [cx + wb / 2 + u * 0.026, (top + bot) / 2], [cx + wb / 2, bot - r * 0.3], 10));
  pts.push(...quad([cx + wb / 2, bot - r * 0.25], [cx + wb / 2, bot], [cx + wb / 2 - r * 0.25, bot], 4));
  pts.push(...quad([cx - wb / 2 + r * 0.25, bot], [cx - wb / 2, bot], [cx - wb / 2, bot - r * 0.25], 4));
  pts.push(...quad([cx - wb / 2, bot - r * 0.3], [cx - wb / 2 - u * 0.026, (top + bot) / 2], [cx - wt / 2, top + r], 10));
  return jitter(pts, u * 0.0025, seed);
}

const poly = (ctx, P) => { ctx.beginPath(); P.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath(); };
// ---------------- outfits ----------------
// toga in the reference look: white cloth, big U-drapes with a wide purple border, black fold lines, flat grey creases.
// Layout is in body-local coords: X in [-0.5, 0.5] of the bottom width, Y in [0, 1] of the body height.
// curved ribbon (purple toga border): filled band along a centre path with a width profile, thin dark outline
function ribbon(ctx, pts, w0, w1, col, lw, w2) {
  const n = pts.length, L = [], Rr = [];
  for (let i = 0; i < n; i++) {
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1;
    const t = i / (n - 1), we = w2 === undefined ? w0 : w2, base = t < 0.5 ? w0 + (w1 - w0) * Math.sin(t * Math.PI) : we + (w1 - we) * Math.sin(t * Math.PI), w = base / 2 * Math.min(1, Math.min(t, 1 - t) / 0.12 + 0.35);
    L.push([pts[i][0] - dy / l * w, pts[i][1] + dx / l * w]); Rr.push([pts[i][0] + dy / l * w, pts[i][1] - dx / l * w]);
  }
  const P = L.concat(Rr.reverse());
  ctx.fillStyle = col; path(ctx, P, true); ctx.fill();
  ctx.strokeStyle = 'rgba(30,10,20,0.8)'; ctx.lineWidth = lw; ctx.lineJoin = 'round'; path(ctx, P, true); ctx.stroke();
}
// smooth path through control points -> dense polyline
function thru(pts, n = 40) { const out = []; const m = pts.length;
  for (let i = 0; i < m - 1; i++) { const p0 = pts[Math.max(0, i - 1)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[Math.min(m - 1, i + 2)];
    const seg = bez(p1, [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6], [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6], p2, Math.ceil(n / (m - 1)));
    out.push(...(i ? seg.slice(1) : seg)); }
  return out; }
// toga traced from the reference: collar, shoulder border, upper drape with a wide border, big lower U-drape, arm under cloth.
// Body-local coords: X in [-0.5, 0.5] of the width (+X = facing side), Y in [0, 1] of the body height.
function drawToga(ctx, B, cx, top, bot, wt, wb, u, stripe, seed, face = 1) {
  const Hb = bot - top, Wd = wb, P = (X, Y) => [cx + face * X * Wd, top + Y * Hb];
  const lw = u * 0.0045, purple = stripe || PAL.stripe;
  ctx.fillStyle = PAL.toga; path(ctx, B, true); ctx.fill();
  ctx.save(); path(ctx, B, true); ctx.clip();
  const soft = (pts, a = 0.22) => { ctx.save(); ctx.filter = `blur(${u * 0.008}px)`; ctx.fillStyle = `rgba(140,140,150,${a})`; path(ctx, pts, true); ctx.fill(); ctx.restore(); };
  const ink = (pts, w = lw, tp = 0.15) => stroke(ctx, pts, w, seed + pts[0][0] * 0.1, { taper: tp });
  // soft folds shading
  soft([P(0.42, 0.14), P(0.2, 0.42), P(-0.1, 0.5), P(-0.36, 0.5), P(-0.3, 0.6), P(0.05, 0.6), P(0.38, 0.4)], 0.18);
  soft([P(-0.4, 0.72), P(-0.05, 0.78), P(0.34, 0.64), P(0.4, 0.72), P(0.05, 0.86), P(-0.35, 0.82)], 0.2);
  soft([P(0.3, 0.0), P(0.55, 0.0), P(0.55, 1.0), P(0.42, 1.0), P(0.38, 0.5)], 0.12);
  // collar under the head
  ink(bez(P(-0.38, 0.09), P(-0.15, 0.21), P(0.15, 0.21), P(0.35, 0.1), 20));
  // shoulder border
  ribbon(ctx, thru([P(-0.3, 0.0), P(-0.18, 0.12), P(-0.17, 0.33), P(-0.26, 0.47)]), Wd * 0.045, Wd * 0.06, purple, lw);
  // upper drape edge + its wide border
  ink(bez(P(0.42, 0.13), P(0.25, 0.4), P(-0.1, 0.47), P(-0.4, 0.47), 26));
  ribbon(ctx, thru([P(-0.28, 0.6), P(-0.02, 0.58), P(0.24, 0.44), P(0.47, 0.19)]), Wd * 0.075, Wd * 0.11, purple, lw);
  // big lower U-drape with the widest border
  ink(thru([P(-0.33, 0.72), P(-0.05, 0.77), P(0.25, 0.7), P(0.36, 0.58)]), lw * 1.2, 0.08);
  ribbon(ctx, thru([P(-0.39, 0.57), P(-0.36, 0.76), P(-0.2, 0.86), P(0.14, 0.86), P(0.38, 0.68), P(0.45, 0.2)], 60), Wd * 0.12, Wd * 0.19, purple, lw, Wd * 0.1);
  // the arm under the cloth
  stroke(ctx, thru([P(-0.22, 0.2), P(-0.31, 0.36), P(-0.31, 0.52), P(-0.24, 0.66)]), Wd * 0.046, seed + 77, { taper: 0.12 });
  // faint skirt folds + hem
  for (const X of [-0.07, 0.38]) stroke(ctx, [P(X, 0.88), P(X + 0.005, 0.98)], lw * 0.8, seed + X * 10, { taper: 0.4, color: 'rgba(120,120,120,0.35)' });
  for (const hy0 of [0.97, 0.995]) { const hem = []; for (let i = 0; i <= 20; i++) hem.push(P(-0.52 + i * 1.04 / 20, hy0 + Math.sin(i * 1.5 + Math.sin(i * 0.7) + seed + hy0 * 9) * 0.008)); ink(hem, lw * 0.8, 0.05); }
  ctx.restore();
}
function drawTunic(ctx, B, cx, top, bot, wt, wb, u, col, seed, belt) {
  paint(ctx, B, { base: col, light: 'rgba(255,240,220,0.35)', dark: 'rgba(40,15,5,0.38)', shadow: 'rgba(40,15,5,0.3)' });
  const H = bot - top;
  ctx.save(); path(ctx, B, true); ctx.clip();
  stroke(ctx, quad([cx - wt * 0.18, top], [cx, top + H * 0.16], [cx + wt * 0.18, top], 12), u * 0.007, seed, { taper: 0.3 });     // neckline
  for (const f of [-0.25, -0.05, 0.16, 0.33]) {
    const P = quad([cx + wb * f, top + H * 0.6], [cx + wb * (f + 0.03), top + H * 0.78], [cx + wb * (f + 0.01), bot - H * 0.02], 10);
    ctx.save(); ctx.filter = `blur(${u * 0.006}px)`; ctx.strokeStyle = 'rgba(30,10,0,0.3)'; ctx.lineWidth = u * 0.018; path(ctx, P.map(([x, y]) => [x + u * 0.008, y]), false); ctx.stroke(); ctx.restore();
    stroke(ctx, P, u * 0.006, seed + f * 20, { taper: 0.5 });
  }
  if (belt) {
    const by = top + H * 0.5, bh = H * 0.07;
    const bp = jitter([[cx - wb, by], [cx + wb, by - H * 0.01], [cx + wb, by + bh], [cx - wb, by + bh + H * 0.01]], u * 0.002, seed);
    paint(ctx, bp, { base: belt, light: 'rgba(255,255,255,0.25)', dark: 'rgba(0,0,0,0.35)' });
    stroke(ctx, [[cx - wb, by], [cx + wb, by - H * 0.01]], u * 0.006, seed + 1, { taper: 0.05 }); stroke(ctx, [[cx - wb, by + bh + H * 0.01], [cx + wb, by + bh]], u * 0.006, seed + 2, { taper: 0.05 });
    const bk = jitter(ellipsePts(cx, by + bh / 2, u * 0.022, bh * 0.62, 20), u * 0.001, seed);
    paint(ctx, bk, { base: PAL.gold, light: 'rgba(255,255,220,0.7)', dark: 'rgba(80,50,0,0.5)', hi: 'rgba(255,255,255,0.8)' }); outline(ctx, bk, u * 0.005, seed);
  }
  ctx.restore();
}
function drawLegion(ctx, B, cx, top, bot, wt, wb, u, seed, face = 1, col = PAL.red, ally = false) {
  const Hb = bot - top, P = (X, Y) => [cx + face * X * wb, top + Y * Hb], lw = u * 0.0045;
  ctx.fillStyle = col; path(ctx, B, true); ctx.fill();
  ctx.save(); path(ctx, B, true); ctx.clip();
  ctx.save(); ctx.filter = `blur(${u * 0.012}px)`; ctx.fillStyle = 'rgba(40,0,0,0.18)'; path(ctx, [P(0.32, -0.1), P(0.6, -0.1), P(0.6, 1.1), P(0.36, 1.1)], true); ctx.fill(); ctx.restore();
  const met = (pts) => { ctx.save(); poly(ctx, pts); ctx.fillStyle = shade(PAL.bronze, -0.08); ctx.fill(); ctx.clip(); ctx.filter = `blur(${u * 0.01}px)`;
    ctx.fillStyle = 'rgba(120,95,45,0.5)'; path(ctx, pts.map(([x, y]) => [x + face * u * 0.03, y + u * 0.02]), true); ctx.lineWidth = u * 0.03; ctx.strokeStyle = 'rgba(120,95,45,0.5)'; ctx.stroke(); ctx.restore();
    ctx.strokeStyle = INK; ctx.lineWidth = lw; ctx.lineJoin = 'round'; poly(ctx, pts); ctx.stroke(); };
  if (!ally) met([P(-0.08, 0.29), P(-0.05, 0.26), P(0.23, 0.26), P(0.26, 0.29), P(0.27, 0.47), P(0.24, 0.5), P(-0.06, 0.5), P(-0.09, 0.47)]);                       // pectorale
  else { const cp = thru([P(0.06, 0.22), P(0.36, 0.22), P(0.34, 0.42), P(0.2, 0.52), P(0.07, 0.42), P(0.06, 0.22)]); ctx.save(); path(ctx, cp, true); ctx.fillStyle = PAL.bronze; ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = lw; ctx.stroke(); ctx.restore(); }                  // scale/heart plate
  // belt with buckles
  const by = ally ? 0.62 : 0.54, bp = [P(-0.55, by), P(0.55, by), P(0.55, by + 0.06), P(-0.55, by + 0.06)];
  ctx.fillStyle = ally ? '#9a5a2c' : '#3a2418'; poly(ctx, bp); ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = lw; poly(ctx, bp); ctx.stroke();
  for (const X of [-0.1, 0.18]) { const q = [P(X - 0.04, by - 0.005), P(X + 0.04, by - 0.005), P(X + 0.04, by + 0.065), P(X - 0.04, by + 0.065)]; ctx.fillStyle = PAL.bronze; poly(ctx, q); ctx.fill(); ctx.stroke(); }
  // sword scabbard hanging at the hip
  if (!ally) { const sw = [P(-0.36, by + 0.05), P(-0.24, by + 0.05), P(-0.22, 0.97), P(-0.28, 1.03), P(-0.34, 0.97)];
    ctx.fillStyle = '#4e4128'; poly(ctx, sw); ctx.fill(); ctx.stroke();
    ctx.fillStyle = PAL.bronze; ctx.beginPath(); ctx.arc(...P(-0.3, by + 0.01), wb * 0.05, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); }
  // arm stroke across the torso
  ctx.strokeStyle = INK; ctx.lineWidth = u * 0.028; ctx.lineCap = 'round'; path(ctx, quad(P(-0.5, 0.12), P(-0.55, 0.45), P(-0.18, by + 0.02), 12), false); ctx.stroke();
  // hem: frayed line (+ red/white stripes for allies)
  if (ally) { const zz = (y0, h, c) => { ctx.fillStyle = c; ctx.beginPath(); ctx.moveTo(cx - wb, top + Hb * (y0 + h)); for (let i = 0; i <= 48; i++) ctx.lineTo(cx - wb / 2 + (i / 48) * wb, top + Hb * (y0 + h * 0.3 + h * 0.15 * Math.sin(i * 1.1))); ctx.lineTo(cx + wb, top + Hb * (y0 + h)); ctx.closePath(); ctx.fill(); };
    ctx.fillStyle = 'rgba(10,30,70,0.21)'; ctx.fillRect(cx - wb, top + Hb * 0.62, wb * 2, Hb * 0.26);
    zz(0.875, 0.045, '#bd5050'); zz(0.912, 0.03, '#f2f2f2'); zz(0.932, 0.05, '#bd5050');
    const b2 = [P(-0.55, 0.5), P(0.55, 0.5), P(0.55, 0.535), P(-0.55, 0.535)]; ctx.fillStyle = '#7a4522'; poly(ctx, b2); ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = lw; poly(ctx, b2); ctx.stroke(); }
  const hem = []; for (let i = 0; i <= 20; i++) hem.push(P(-0.52 + i * 1.04 / 20, 0.975 + Math.sin(i * 2.1 + seed) * 0.014));
  stroke(ctx, hem, lw, seed, { taper: 0.05 });
  ctx.restore();
}
function drawCloak(ctx, cx, top, bot, wt, wb, u, col, sway, seed) {
  const P = jitter([].concat(
    quad([cx - wt * 0.5, top + u * 0.02], [cx - wb * 0.78 + sway, (top + bot) / 2], [cx - wb * 0.64 + sway, bot], 14),
    quad([cx + wb * 0.64 + sway, bot], [cx + wb * 0.78 + sway, (top + bot) / 2], [cx + wt * 0.5, top + u * 0.02], 14)), u * 0.002, seed);
  paint(ctx, P, { base: col, light: 'rgba(255,200,180,0.25)', dark: 'rgba(30,0,0,0.5)', shadow: 'rgba(30,0,0,0.35)' });
  outline(ctx, P, u * 0.008, seed);
}

// ---------------- head ----------------
// expressions: brow = rotation of the short brow dashes (rad, + = inner end down = angry), brow2 = optional other brow
const EXPR = {
  neutral: { brow: 0.0 }, angry: { brow: 0.5 }, worried: { brow: -0.4 }, shocked: { brow: -0.2, mouth: 'O', eye: 1.2, browUp: 0.06 },
  happy: { brow: -0.1, mouth: 'D' }, yell: { brow: 0.5, mouth: 'D' }, smug: { brow: 0.2, brow2: -0.3, mouth: 'smirk' },
  sad: { brow: -0.4, mouth: 'frown' }, skeptic: { brow: 0.35, brow2: -0.25 }, talk: { brow: 0.15, mouth: 'o' },
};
// fuzzy painted hair: a flat grey region inside the head whose lower edge is made of short brush hairs
function fuzzHair(ctx, hx, hy, R, col, edge, regionPts, seed, u) {
  ctx.save(); ctx.beginPath(); ctx.arc(hx, hy, R * 0.995, 0, Math.PI * 2); ctx.clip();
  ctx.fillStyle = col; path(ctx, regionPts, true); ctx.fill();
  // brush hairs along the edge, pointing away from the region (dir = edge normal sign)
  ctx.lineCap = 'round';
  ctx.filter = `blur(${Math.max(0.6, R * 0.022)}px)`;
  for (let i = 0; i < edge.length * 6; i++) {
    const k = i / 6, j = Math.min(edge.length - 2, Math.floor(k)), f = k - j, p = [edge[j][0] + (edge[j + 1][0] - edge[j][0]) * f, edge[j][1] + (edge[j + 1][1] - edge[j][1]) * f];
    const dx = edge[j + 1][0] - edge[j][0], dy = edge[j + 1][1] - edge[j][1], l = Math.hypot(dx, dy) || 1, nx = dy / l, ny = -dx / l;
    const len = R * (0.03 + 0.06 * hsh(seed + i * 1.7)), w = R * (0.022 + 0.015 * hsh(seed + i));
    ctx.strokeStyle = col; ctx.globalAlpha = 0.65 + 0.35 * hsh(i + seed * 3); ctx.lineWidth = w;
    ctx.beginPath(); ctx.moveTo(p[0] - nx * R * 0.03, p[1] - ny * R * 0.03); ctx.lineTo(p[0] + nx * len + (hsh(i) - 0.5) * R * 0.02, p[1] + ny * len); ctx.stroke();
  }
  ctx.filter = 'none';
  // inner texture: a few lighter / darker short strokes
  ctx.globalAlpha = 0.35; ctx.save(); path(ctx, regionPts, true); ctx.clip();
  for (let i = 0; i < 90; i++) { const x = hx - R + hsh(seed + i * 2.3) * 2 * R, y = hy - R + hsh(seed + i * 3.1) * 2 * R;
    ctx.strokeStyle = i % 2 ? shade(col, 0.12) : shade(col, -0.12); ctx.lineWidth = R * 0.012; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + R * 0.02, y + R * 0.06); ctx.stroke(); }
  ctx.restore(); ctx.globalAlpha = 1; ctx.restore();
  // fur streaks following the hair direction
  ctx.save(); ctx.beginPath(); ctx.arc(hx, hy, R * 0.995, 0, Math.PI * 2); ctx.clip(); path(ctx, regionPts, true); ctx.clip();
  ctx.lineCap = 'round';
  for (let i = 0; i < 260; i++) { const a = hsh(seed + i * 1.3) * Math.PI * 2, rr = Math.sqrt(hsh(seed + i * 2.9)) * R, x = hx + Math.cos(a) * rr, y = hy + Math.sin(a) * rr;
    ctx.globalAlpha = 0.22 + 0.24 * hsh(i); ctx.strokeStyle = i % 3 ? shade(col, 0.2) : shade(col, -0.22); ctx.lineWidth = R * 0.01;
    ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + (x - hx) * 0.06, y + (y - hy) * 0.06 + R * 0.04); ctx.stroke(); }
  ctx.restore();
  // fuzzy silhouette: hair strands crossing the head outline
  const reg = new Path2D(); { const n = regionPts.length; regionPts.forEach(([x, y], i) => (i ? reg.lineTo(x, y) : reg.moveTo(x, y))); reg.closePath(); }
  ctx.save(); ctx.lineCap = 'round'; ctx.filter = `blur(${Math.max(0.4, R * 0.01)}px)`;
  for (let i = 0; i < 300; i++) { const a = (i / 300) * Math.PI * 2, px = hx + Math.cos(a) * R * 0.94, py = hy + Math.sin(a) * R * 0.94;
    if (!ctx.isPointInPath(reg, px, py)) continue;
    const L = R * (0.014 + 0.024 * hsh(seed + i)); ctx.strokeStyle = col; ctx.globalAlpha = 0.6; ctx.lineWidth = R * (0.02 + 0.012 * hsh(i * 7.1));
    ctx.beginPath(); ctx.moveTo(hx + Math.cos(a) * R * 0.9, hy + Math.sin(a) * R * 0.9); ctx.lineTo(hx + Math.cos(a + 0.02) * (R + L), hy + Math.sin(a + 0.02) * (R + L)); ctx.stroke(); }
  ctx.restore();
}
function drawHair(ctx, hx, hy, R, s, u) {
  const f = s.facing ?? 0.85, back = f >= 0 ? -1 : 1, col = s.hairCol || PAL.hairGrey;
  if (s.hair === 'bald') {   // soft grey patch on the back of the head
    const c = [hx + back * R * 0.86, hy - R * 0.32];
    ctx.save(); ctx.beginPath(); ctx.arc(hx, hy, R * 0.99, 0, Math.PI * 2); ctx.clip();
    ctx.filter = `blur(${R * 0.04}px)`; ctx.fillStyle = shade(col, 0.05); path(ctx, ellipsePts(c[0], c[1], R * 0.49, R * 0.35, 40, 0.1, s.seed), true); ctx.fill();
    ctx.filter = `blur(${R * 0.06}px)`; ctx.fillStyle = 'rgba(60,60,60,0.15)'; path(ctx, ellipsePts(c[0] + back * R * 0.18, c[1] - R * 0.05, R * 0.3, R * 0.26, 30, 0.1, s.seed + 1), true); ctx.fill();
    ctx.filter = 'none'; ctx.globalAlpha = 0.25;
    for (let i = 0; i < 26; i++) { const x = c[0] - back * R * 0.1 + back * hsh(s.seed + i) * R * 0.4, y = c[1] - R * 0.25 + hsh(i * 3.3 + s.seed) * R * 0.5;
      ctx.strokeStyle = i % 2 ? '#9a9a9a' : '#555'; ctx.lineWidth = R * 0.012; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - back * R * 0.05, y + R * 0.03); ctx.stroke(); }
    ctx.restore();
  } else if (s.hair === 'cap' || s.hair === 'short' || s.hair === 'bun') {   // cap: covers the top, fringe slopes down towards the back
    const fr = s.fringe ?? 0.38, edge = [];
    for (let i = 0; i <= 24; i++) { const v = i / 24, x = hx - back * R * 1.05 + back * v * R * 2.1;
      const vv = back > 0 ? v : 1 - v, y = hy - R * (s.hair === 'cap' ? 0.62 : fr + 0.1) + Math.pow(vv, 1.4) * R * (s.hair === 'cap' ? 0.82 : 0.4) - Math.sin(v * Math.PI) * R * 0.1; edge.push([x, y]); }
    const eL = back > 0 ? edge : edge.slice().reverse();
    const P = [...eL, [hx + R * 1.2, hy - R * 1.3], [hx - R * 1.2, hy - R * 1.3]];
    fuzzHair(ctx, hx, hy, R, col, eL.slice().reverse(), P, s.seed, u);
  }
}
function drawFace(ctx, hx, hy, R, s, u) {
  const E = EXPR[s.expr] || EXPR.neutral, f = s.facing ?? 0.85;
  const fx = hx + f * R * (s.helmet ? 0.56 : 0.64) + (s.look?.[0] || 0) * R * 0.06, fy = hy + R * (s.helmet ? 0.2 : 0.2) + (s.look?.[1] || 0) * R * 0.05;
  const gap = R * 0.25 * (1 - Math.abs(f) * 0.22), er = R * 0.062 * (E.eye || 1), fs = f >= 0 ? 1 : -1;
  // faint skin lines: forehead + nose
  if (s.wrinkles !== false && !s.helmet) {
    for (let i = 0; i < 2; i++) stroke(ctx, quad([fx - R * 0.28, hy - R * (0.12 + i * 0.09)], [fx, hy - R * (0.15 + i * 0.09)], [fx + R * 0.28, hy - R * (0.12 + i * 0.09)], 10), R * 0.012, s.seed + i, { taper: 0.5, color: 'rgba(180,140,120,0.35)' });
  }
  if (!s.helmet) stroke(ctx, quad([fx + f * R * 0.05, fy + R * 0.08], [fx + f * R * 0.08 + R * 0.02, fy + R * 0.18], [fx + f * R * 0.02, fy + R * 0.24], 8), R * 0.012, s.seed + 5, { taper: 0.5, color: 'rgba(170,130,110,0.35)' });
  [[fx - gap, fy, -1], [fx + gap, fy, 1]].forEach(([x, y, sd], i) => {
    ctx.fillStyle = INK; ctx.beginPath(); ctx.arc(x, y, er, 0, Math.PI * 2); ctx.fill();
    const tilt = (i && E.brow2 !== undefined ? E.brow2 : E.brow) * (s.helmet ? 0.62 : 1), L = R * (s.helmet ? 0.14 : 0.157), Tk = R * (s.helmet ? 0.09 : 0.108);
    ctx.save(); ctx.translate(E.inner ? x + sd * R * 0.075 : x - fs * R * 0.075, y - R * (0.088 + (E.browUp || 0))); ctx.rotate(E.parallel ? -tilt * fs : -tilt * sd); ctx.fillStyle = INK;
    ctx.beginPath(); ctx.roundRect(-L, -Tk / 2, L * 2, Tk, Tk * 0.45); ctx.fill(); ctx.restore();
  });
  if (s.beard) {
    ctx.save(); ctx.beginPath(); ctx.arc(hx, hy, R, 0, Math.PI * 2); ctx.clip();
    const edge = quad([hx - R * 1.05, fy + R * 0.12], [fx, fy + R * 0.1], [hx + R * 1.05, fy + R * 0.12], 20);
    fuzzHair(ctx, hx, hy, R, s.beard, edge.slice().reverse(), [...edge, [hx + R * 1.1, hy + R * 1.2], [hx - R * 1.1, hy + R * 1.2]], s.seed + 9, u);
    ctx.restore();
  }
  const mx = fx + f * R * 0.06, my = fy + R * 0.36;
  if (E.mouth === 'D') {
    const w = R * 0.3, h = R * 0.3, P = [[mx - w, my - h * 0.2], [mx + w, my - h * 0.2], ...ellipsePts(mx, my - h * 0.2, w, h, 28, 0, 0, 0, Math.PI).slice(1)];
    ctx.save(); ctx.fillStyle = '#d4202c'; path(ctx, P, true); ctx.fill(); ctx.clip();
    ctx.fillStyle = '#f37db2'; ctx.beginPath(); ctx.ellipse(mx + w * 0.1, my + h * 0.72, w * 0.62, h * 0.5, 0, 0, Math.PI * 2); ctx.fill(); ctx.restore();
    ctx.strokeStyle = INK; ctx.lineWidth = R * 0.03; ctx.lineJoin = 'round'; path(ctx, P, true); ctx.stroke();
  }
  if (E.mouth === 'O' || E.mouth === 'o') { const k = E.mouth === 'O' ? 1 : 0.6; ctx.fillStyle = '#2a0608'; ctx.beginPath(); ctx.ellipse(mx, my, R * 0.08 * k, R * 0.11 * k, 0, 0, Math.PI * 2); ctx.fill(); }
  if (E.mouth === 'smirk') stroke(ctx, quad([mx - R * 0.13, my + R * 0.02], [mx + R * 0.03, my + R * 0.06], [mx + R * 0.15, my - R * 0.04], 10), R * 0.035, 7, { taper: 0.4 });
  if (E.mouth === 'frown') stroke(ctx, quad([mx - R * 0.12, my + R * 0.05], [mx, my - R * 0.04], [mx + R * 0.12, my + R * 0.05], 10), R * 0.035, 8, { taper: 0.4 });
}
// Montefortino-style helmet traced from the reference: onion bowl down to the brows, big cheek guard over the back
// half of the face, knob + feather plume. Olive-gold, soft light from the front-top.
function drawHelmet(ctx, hx, hy, R, u, crest, seed, f = 0.55) {
  const d = f >= 0 ? 1 : -1, lw = R * 0.03;
  const X = (x) => hx + d * x * R, Y = (y) => hy + y * R;
  if (crest) {   // feather plume
    const base = [X(0.04), Y(-1.76)];
    stroke(ctx, [[X(0.04), Y(-1.62)], base], R * 0.035, seed, { taper: 0.05 });
    for (let i = 0; i < 4; i++) { const a = -Math.PI / 2 + [-0.62, -0.12, 0.26, 0.62][i] + d * 0.24, L = R * [0.52, 1.08, 0.74, 0.48][i];
      const b0 = [base[0] + Math.cos(a) * R * 0.08, base[1] + Math.sin(a) * R * 0.08], tip = [base[0] + Math.cos(a) * L, base[1] + Math.sin(a) * L], mid = [base[0] + Math.cos(a - 0.12 * (i - 2)) * L * 0.55, base[1] + Math.sin(a - 0.12 * (i - 2)) * L * 0.55];
      const curl = (i - 1.5) * 0.36, tip2 = [tip[0] + Math.cos(a + curl) * R * 0.12, tip[1] + Math.sin(a + curl) * R * 0.12];
      const P = bez(b0, mid, tip, tip2, 18), Lft = [], Rgt = [];
      P.forEach((p, k) => { const t = k / (P.length - 1), w = R * 0.085 * Math.pow(Math.sin(Math.min(1, t * 1.02) * Math.PI * 0.98), 0.75), a2 = a + Math.PI / 2;
        Lft.push([p[0] + Math.cos(a2) * w, p[1] + Math.sin(a2) * w]); Rgt.push([p[0] - Math.cos(a2) * w, p[1] - Math.sin(a2) * w]); });
      ctx.fillStyle = i % 2 ? shade(crest, -0.15) : crest; path(ctx, Lft.concat(Rgt.reverse()), true); ctx.fill();
      stroke(ctx, P, R * 0.014, seed + i, { taper: 0.3, color: 'rgba(5,10,40,0.75)' });
    }
    ctx.fillStyle = INK; ctx.beginPath(); ctx.ellipse(base[0], base[1] + R * 0.02, R * 0.09, R * 0.05, 0, 0, Math.PI * 2); ctx.fill();
  }
  const metal = (P) => {
    ctx.save(); path(ctx, P, true); ctx.fillStyle = PAL.bronze; ctx.fill(); ctx.clip();
    ctx.filter = `blur(${R * 0.1}px)`;
    ctx.fillStyle = 'rgba(150,125,75,0.5)'; ctx.beginPath(); ctx.ellipse(X(-1.05), Y(0.0), R * 0.42, R * 1.4, 0, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
    ctx.strokeStyle = INK; ctx.lineWidth = lw; ctx.lineJoin = 'round'; path(ctx, P, true); ctx.stroke();
  };
  // cheek guard (back half of the face), drawn first so the bowl overlaps it
  const G = [[X(-1.04), Y(-0.34)], [X(-1.02), Y(0.2)], [X(-0.82), Y(0.68)], [X(-0.45), Y(0.95)], [X(-0.2), Y(1.0)], [X(-0.14), Y(0.8)],
    [X(-0.06), Y(0.5)], [X(-0.2), Y(0.36)], [X(-0.04), Y(0.1)], [X(-0.02), Y(-0.24)]];
  metal(G);
  // bowl traced from the reference: tall bell / acorn shape, widest at the rim, rounded point on top,
  // rim sits above the eyes and slopes slightly down toward the front
  const bowl = [[X(-1.2), Y(-0.33)],
    ...bez([X(-1.2), Y(-0.33)], [X(-1.04), Y(-0.72)], [X(-0.9), Y(-1.62)], [X(0.04), Y(-1.62)], 20).slice(1),
    ...bez([X(0.04), Y(-1.62)], [X(0.92), Y(-1.62)], [X(1.08), Y(-0.62)], [X(1.24), Y(-0.17)], 20).slice(1),
    ...quad([X(1.24), Y(-0.17)], [X(0.0), Y(-0.24)], [X(-1.2), Y(-0.33)], 12).slice(1)];
  metal(bowl);
  // soft facet highlight on the front-top and a thin rim line
  ctx.save(); path(ctx, bowl, true); ctx.clip(); ctx.filter = `blur(${R * 0.08}px)`; ctx.fillStyle = 'rgba(230,212,160,0.45)';
  ctx.beginPath(); ctx.ellipse(X(0.35), Y(-1.05), R * 0.32, R * 0.42, d * 0.5, 0, Math.PI * 2); ctx.fill(); ctx.restore();
  stroke(ctx, quad([X(-1.08), Y(-0.42)], [X(0.0), Y(-0.32)], [X(1.1), Y(-0.28)], 14), R * 0.02, seed, { taper: 0.2, color: 'rgba(90,70,30,0.5)' });
}
function drawWreath(ctx, hx, hy, R, u) {
  for (const sd of [-1, 1]) for (let i = 0; i < 8; i++) {
    const a = Math.PI * 1.5 + sd * (0.22 + i * 0.16), px = hx + Math.cos(a) * R * 0.98, py = hy + Math.sin(a) * R * 0.98 + R * 0.12;
    ctx.save(); ctx.translate(px, py); ctx.rotate(a + sd * 0.9);
    const L = jitter(ellipsePts(0, 0, R * 0.18, R * 0.07, 18), u * 0.001, i);
    paint(ctx, L, { base: i % 2 ? '#5c9a40' : '#4a8432', light: 'rgba(230,255,190,0.5)', dark: 'rgba(0,40,0,0.4)' });
    outline(ctx, L, u * 0.004, i); stroke(ctx, [[-R * 0.14, 0], [R * 0.14, 0]], u * 0.002, i, { color: 'rgba(0,50,0,0.6)' });
    ctx.restore();
  }
}

// ---------------- arms ----------------
// arm = one smooth slightly-curved line from the shoulder to the hand (no elbow). [hand dx, hand dy, bend]
const POSES = {
  down: [0.38, 0.85, 0.06], up: [0.8, -0.75, -0.08], wave: [0.7, -0.55, -0.15], point: [1.03, -0.3, 0.04],
  hips: [0.45, 0.55, 0.25], shrug: [0.85, -0.2, 0.12], out: [0.95, 0.35, 0.06], hold: [0.6, 0.45, 0.12], front: [0.55, 0.65, -0.12],
};
function drawArm(ctx, sx, sy, side, pose, L, u, wob, seed) {
  if (pose === 'none') return;
  const P = Array.isArray(pose) ? pose : (POSES[pose] || POSES.down);
  const hx = sx + side * P[0] * L, hy = sy + P[1] * L + wob, dx = hx - sx, dy = hy - sy, len = Math.hypot(dx, dy) || 1;
  const c = [(sx + hx) / 2 - dy / len * len * P[2] * side, (sy + hy) / 2 + dx / len * len * P[2] * side];
  const A = quad([sx, sy], c, [hx, hy], 18); ctx.strokeStyle = '#1c1c26'; ctx.lineWidth = u * 0.023; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; path(ctx, A, false); ctx.stroke();
}

// ---------------- person ----------------
export function drawPerson(ctx, x, y, H, spec, t = 0) {
  const s = Object.assign({ outfit: 'toga', expr: 'neutral', arms: ['down', 'down'], skin: PAL.skin, seed: 1 }, spec);
  const u = H, R = H * (s.outfit === 'legion' || s.outfit === 'ally' ? 0.265 : 0.255), bob = Math.sin(t * 2 + s.seed) * H * 0.005;
  const hx = x + (s.lean || 0) * H * 0.05 + (s.facing ?? 0.85) * R * 0.16, hy = y - H + R + bob;
  const ext = s.extend || 0, legs = ext ? 0 : (s.outfit === 'toga' ? H * 0.037 : H * 0.056);
  const top = hy + R * 0.55, bot = y - legs, wt = H * (s.outfit === 'ally' ? 0.39 : 0.37), wb = H * (s.outfit === 'ally' ? 0.41 : 0.38);
  if (ext) { ctx.fillStyle = s.outfit === 'toga' ? PAL.toga : (s.color || PAL.red); ctx.fillRect(x - wb / 2, y - H * 0.1, wb, ext + H * 0.1);
    ctx.strokeStyle = INK; ctx.lineWidth = u * 0.009; ctx.beginPath(); ctx.moveTo(x - wb / 2, y - H * 0.1); ctx.lineTo(x - wb / 2, y + ext); ctx.moveTo(x + wb / 2, y - H * 0.1); ctx.lineTo(x + wb / 2, y + ext); ctx.stroke(); }
  if (s.cloak) drawCloak(ctx, x, top, y - H * 0.015, wt, wb, u, s.cloak, Math.sin(t * 1.5) * H * 0.01, s.seed);
  if (legs) {   // legs: a full-width skin block under the hem (straight sides, flat bottom), like the reference
    const lx0 = x - wb * 0.5, lx1 = x + wb * 0.5, ly0 = bot - H * 0.02, r = H * 0.008;
    ctx.beginPath(); ctx.moveTo(lx0, ly0); ctx.lineTo(lx1, ly0); ctx.lineTo(lx1, y - r); ctx.quadraticCurveTo(lx1, y, lx1 - r, y); ctx.lineTo(lx0 + r, y); ctx.quadraticCurveTo(lx0, y, lx0, y - r); ctx.closePath();
    ctx.fillStyle = '#f8dcc8'; ctx.fill();
    ctx.strokeStyle = 'rgba(20,15,10,0.8)'; ctx.lineWidth = u * 0.0035; ctx.lineJoin = 'round'; ctx.stroke(); }
  const B = bodyPts(x, top, bot, wt, wb, u, s.seed);
  if (s.outfit === 'toga') drawToga(ctx, B, x, top, bot, wt, wb, u, s.stripe ?? PAL.stripe, s.seed, (s.facing ?? 0.85) >= 0 ? 1 : -1);
  else if (s.outfit === 'legion' || s.outfit === 'ally') drawLegion(ctx, B, x, top, bot, wt, wb, u, s.seed, (s.facing ?? 0.85) >= 0 ? 1 : -1, s.outfit === 'ally' ? (s.color || '#3a6eb5') : (s.color || PAL.red), s.outfit === 'ally');
  else drawTunic(ctx, B, x, top, bot, wt, wb, u, s.color || '#c46a3a', s.seed, s.belt || null);
  outline(ctx, B, u * 0.0115, s.seed);
  // soft shadow of the head on the body
  ctx.save(); path(ctx, B, true); ctx.clip(); softShadow(ctx, hx + R * 0.15, hy + R * 0.95, R * 0.85, R * 0.18, 0.28); ctx.restore();
  const L = H * 0.27, sy = top + H * (s.outfit === 'toga' ? 0.07 : 0.09), wob = Math.sin(t * 3 + s.seed) * H * 0.004;
  drawArm(ctx, x - wt * 0.47, sy, -1, s.arms[0], L, u, wob, s.seed + 1);
  drawArm(ctx, x + wt * 0.47, sy, 1, s.arms[1], L, u, -wob, s.seed + 2);
  // head: flat skin, the faintest shade at the bottom, crisp black outline
  ctx.fillStyle = s.skin; ctx.beginPath(); ctx.arc(hx, hy, R, 0, Math.PI * 2); ctx.fill();
  drawHair(ctx, hx, hy, R, s, u);
  drawFace(ctx, hx, hy, R, s, u);
  ctx.strokeStyle = INK; ctx.lineWidth = R * 0.034; ctx.beginPath(); ctx.arc(hx, hy, R, 0, Math.PI * 2); ctx.stroke();
  if (s.bunTop) { const bn = jitter(ellipsePts(hx + R * 0.1, hy - R * 1.02, R * 0.3, R * 0.28, 30), u * 0.001, 4);
    paint(ctx, bn, { base: s.hairCol || PAL.hairDark, light: 'rgba(255,255,255,0.3)', dark: 'rgba(0,0,0,0.4)' }); outline(ctx, bn, u * 0.008, 4); }
  if (s.helmet === 'legion') drawHelmet(ctx, hx, hy, R, u, s.crest === undefined ? '#2a3f8a' : s.crest, s.seed, s.facing ?? 0.85);
  if (s.wreath) drawWreath(ctx, hx, hy, R, u);
}

// LongVid cartoon characters v2 — hand-drawn look: organic shapes, tapered ink, airbrushed light (top-left),
// fabric folds with crease shading, metal with specular highlights. Our own designs in the round-head genre.
// drawPerson(ctx, x, y, H, spec, t): (x, y) = feet centre on the ground, H = total height in px.
import { INK, hsh, ellipsePts, bez, quad, jitter, path, stroke, outline, paint, softShadow } from './ink.js';

export const PAL = {
  skin: '#efdcc9', toga: '#f2f0ee', stripe: '#6e2347', red: '#b5302a', bronze: '#c9a04c', iron: '#a3abb3',
  hairGrey: '#8b8a8a', hairDark: '#3b2a21', hairBrown: '#5b3b25', hairBlond: '#d6ad55', leather: '#6a4528', gold: '#d8b04a',
};
const shade = (hex, k) => { const n = parseInt(hex.slice(1), 16); let r = n >> 16, g = (n >> 8) & 255, b = n & 255;
  const f = (c) => Math.round(k < 0 ? c * (1 + k) : c + (255 - c) * k); return `rgb(${f(r)},${f(g)},${f(b)})`; };

// ---------------- body silhouette ----------------
function bodyPts(cx, top, bot, wt, wb, u, seed) {
  const r = wt * 0.2, pts = [];
  pts.push(...quad([cx - wt / 2, top + r], [cx - wt / 2, top], [cx - wt / 2 + r, top], 6));
  pts.push(...quad([cx + wt / 2 - r, top], [cx + wt / 2, top], [cx + wt / 2, top + r], 6));
  pts.push(...quad([cx + wt / 2, top + r], [cx + wb / 2 + u * 0.012, (top + bot) / 2], [cx + wb / 2, bot - r * 0.3], 10));
  pts.push(...quad([cx + wb / 2, bot - r * 0.3], [cx + wb / 2, bot], [cx + wb / 2 - r * 0.3, bot], 4));
  pts.push(...quad([cx - wb / 2 + r * 0.3, bot], [cx - wb / 2, bot], [cx - wb / 2, bot - r * 0.3], 4));
  pts.push(...quad([cx - wb / 2, bot - r * 0.3], [cx - wb / 2 - u * 0.012, (top + bot) / 2], [cx - wt / 2, top + r], 10));
  return jitter(pts, u * 0.0025, seed);
}

// ---------------- outfits ----------------
function drawToga(ctx, B, cx, top, bot, wt, wb, u, stripe, seed) {
  paint(ctx, B, { base: PAL.toga, light: 'rgba(255,255,255,0.6)', dark: 'rgba(80,80,105,0.32)', shadow: 'rgba(70,70,95,0.28)' });
  const H = bot - top;
  ctx.save(); path(ctx, B, true); ctx.clip();
  // U-shaped sinus folds from the left shoulder to the right hip: crease shading + coloured border + ink lines
  // two deep U-drapes hanging between the shoulders (like a sash), then a diagonal sweep to the right hip
  const folds = [
    [[cx - wt * 0.5, top + H * 0.0], [cx - wt * 0.3, top + H * 0.42], [cx + wt * 0.3, top + H * 0.42], [cx + wt * 0.58, top + H * 0.02]],
    [[cx - wt * 0.48, top + H * 0.16], [cx - wt * 0.25, top + H * 0.66], [cx + wt * 0.35, top + H * 0.58], [cx + wt * 0.62, top + H * 0.22]],
  ];
  folds.forEach((c, i) => {
    const A = bez(c[0], c[1], c[2], c[3], 28);
    const off = H * 0.085, Bc = bez([c[0][0], c[0][1] + off], [c[1][0], c[1][1] + off], [c[2][0], c[2][1] + off], [c[3][0], c[3][1] + off], 28);
    ctx.save(); ctx.filter = `blur(${u * 0.01}px)`; ctx.fillStyle = 'rgba(85,85,110,0.3)';
    path(ctx, A.concat(Bc.slice().reverse().map(([x, y]) => [x, y - off * 0.45])), true); ctx.fill(); ctx.restore();
    if (stripe) { ctx.save(); ctx.strokeStyle = stripe; ctx.lineWidth = u * 0.032; ctx.lineCap = 'round'; path(ctx, Bc.map(([x, y]) => [x, y - u * 0.014]), false); ctx.stroke();
      ctx.strokeStyle = 'rgba(255,255,255,0.18)'; ctx.lineWidth = u * 0.008; path(ctx, Bc.map(([x, y]) => [x, y - u * 0.022]), false); ctx.stroke(); ctx.restore(); }
    stroke(ctx, A, u * 0.009, seed + i * 3, { taper: 0.3 });
    stroke(ctx, Bc, u * 0.008, seed + i * 3 + 1, { taper: 0.25 });
  });
  // vertical fall of cloth on the left
  const V = quad([cx - wt * 0.3, top - H * 0.02], [cx - wt * 0.42, top + H * 0.55], [cx - wt * 0.3, bot + H * 0.02], 20);
  if (stripe) { ctx.save(); ctx.strokeStyle = stripe; ctx.lineWidth = u * 0.03; path(ctx, V.map(([x, y]) => [x - u * 0.016, y]), false); ctx.stroke(); ctx.restore(); }
  stroke(ctx, V, u * 0.008, seed + 20, { taper: 0.3 });
  // small fold lines in the skirt
  for (const f of [0.05, 0.22]) stroke(ctx, quad([cx + wb * f, top + H * 0.66], [cx + wb * (f + 0.04), top + H * 0.8], [cx + wb * f, bot - H * 0.08], 10), u * 0.006, seed + 30 + f * 10, { taper: 0.45 });
  // hem
  ctx.fillStyle = '#fbfaf8'; ctx.fillRect(cx - wb, bot - H * 0.075, wb * 2, H * 0.08);
  const hem = []; for (let i = 0; i <= 14; i++) hem.push([cx - wb / 2 + (i / 14) * wb, bot - H * 0.075 + Math.sin(i * 1.9 + seed) * u * 0.004]);
  stroke(ctx, hem, u * 0.006, seed + 40, { taper: 0.1 });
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
function drawLegion(ctx, B, cx, top, bot, wt, wb, u, seed) {
  drawTunic(ctx, B, cx, top, bot, wt, wb, u, PAL.red, seed, null);
  const H = bot - top;
  ctx.save(); path(ctx, B, true); ctx.clip();
  // muscled bronze cuirass
  const C = jitter([[cx - wt * 0.56, top - u * 0.01], [cx + wt * 0.56, top - u * 0.01], [cx + wb * 0.56, top + H * 0.56], [cx, top + H * 0.6], [cx - wb * 0.56, top + H * 0.56]], u * 0.002, seed + 3);
  paint(ctx, C, { base: PAL.bronze, light: 'rgba(255,240,180,0.75)', dark: 'rgba(70,45,5,0.6)', shadow: 'rgba(70,45,5,0.35)', hi: 'rgba(255,255,235,0.85)', hiX: 0.3, hiY: 0.25, hiW: 0.14, hiH: 0.16 });
  const mm = (pts, w) => stroke(ctx, pts, w, seed + pts[0][0], { taper: 0.5, color: 'rgba(60,40,8,0.85)' });
  mm(quad([cx - wt * 0.36, top + H * 0.17], [cx - wt * 0.15, top + H * 0.27], [cx - wt * 0.02, top + H * 0.18], 10), u * 0.006);
  mm(quad([cx + wt * 0.36, top + H * 0.17], [cx + wt * 0.15, top + H * 0.27], [cx + wt * 0.02, top + H * 0.18], 10), u * 0.006);
  mm([[cx, top + H * 0.22], [cx, top + H * 0.52]], u * 0.005);
  for (const yy of [0.34, 0.43]) { mm(quad([cx - wt * 0.2, top + H * yy], [cx - wt * 0.1, top + H * (yy + 0.03)], [cx - wt * 0.02, top + H * yy], 8), u * 0.004); mm(quad([cx + wt * 0.2, top + H * yy], [cx + wt * 0.1, top + H * (yy + 0.03)], [cx + wt * 0.02, top + H * yy], 8), u * 0.004); }
  outline(ctx, C, u * 0.007, seed + 4);
  // pteruges: leather strips with white tips and red trim
  const py = top + H * 0.58, n = 12;
  for (let i = 0; i < n; i++) {
    const x0 = cx - wb * 0.55 + (i + 0.5) * (wb * 1.1 / n), sw = wb * 1.1 / n * 0.72;
    const S = jitter([[x0 - sw / 2, py], [x0 + sw / 2, py], [x0 + sw / 2, py + H * 0.2], [x0 - sw / 2, py + H * 0.2]], u * 0.0015, seed + i);
    paint(ctx, S, { base: '#f4efe6', light: 'rgba(255,255,255,0.4)', dark: 'rgba(80,60,40,0.35)' });
    ctx.fillStyle = PAL.red; ctx.fillRect(x0 - sw / 2, py + H * 0.16, sw, H * 0.04);
    outline(ctx, S, u * 0.004, seed + i);
  }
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
const EXPR = {
  neutral: { brow: 0.15 }, angry: { brow: 0.55 }, worried: { brow: -0.45 }, shocked: { brow: -0.2, mouth: 'O', eye: 1.3 },
  happy: { brow: -0.05, mouth: 'D' }, yell: { brow: 0.55, mouth: 'D' }, smug: { brow: 0.0, mouth: 'smirk', lid: true }, sad: { brow: -0.4, mouth: 'frown' },
};
function drawHairSides(ctx, hx, hy, R, col, seed, u) {
  ctx.save(); path(ctx, ellipsePts(hx, hy, R, R, 64), true); ctx.clip();
  for (const sd of [-1, 1]) {
    const P = jitter(ellipsePts(hx + sd * R * 0.98, hy - R * 0.22, R * 0.44, R * 0.56, 40, 0.06, seed + sd), u * 0.002, seed + sd);
    paint(ctx, P, { base: col, light: 'rgba(255,255,255,0.28)', dark: 'rgba(0,0,0,0.35)' });
    for (let i = 0; i < 9; i++) { const yy = hy - R * 0.6 + i * R * 0.11;
      stroke(ctx, quad([hx + sd * R * 0.58, yy], [hx + sd * R * 0.66, yy + R * 0.05], [hx + sd * R * 0.8, yy + R * 0.09], 6), u * 0.003, seed + i, { taper: 0.5, color: 'rgba(40,40,40,0.35)' }); }
    // soft edge where hair meets skin
    ctx.save(); ctx.filter = `blur(${u * 0.004}px)`; ctx.strokeStyle = 'rgba(60,60,60,0.35)'; ctx.lineWidth = u * 0.006; path(ctx, P, true); ctx.stroke(); ctx.restore();
  }
  ctx.restore();
}
function drawHairCap(ctx, hx, hy, R, col, fringe, seed, u) {
  const pts = [];
  pts.push(...ellipsePts(hx, hy, R * 1.04, R * 1.04, 30, 0, 0, Math.PI * 1.0, Math.PI * 2.0));
  const n = 18; for (let i = 0; i <= n; i++) { const v = i / n, x = hx + R * 1.02 - v * R * 2.04;
    const base = hy - R * fringe + Math.pow(Math.abs(v - 0.5) * 2, 2.2) * R * (0.55 + fringe * 0.3);
    pts.push([x, base + (i % 2 ? R * 0.08 : -R * 0.03) * (0.6 + hsh(seed + i))]); }
  ctx.save(); path(ctx, ellipsePts(hx, hy, R, R, 64), true); ctx.clip();
  paint(ctx, jitter(pts, u * 0.0015, seed), { base: col, light: 'rgba(255,255,255,0.3)', dark: 'rgba(0,0,0,0.4)', hi: 'rgba(255,255,255,0.35)', hiX: 0.35, hiY: 0.3 });
  for (let i = 0; i < 12; i++) { const a = Math.PI * (1.15 + i * 0.06);
    stroke(ctx, quad([hx + Math.cos(a) * R * 0.9, hy + Math.sin(a) * R * 0.9], [hx + Math.cos(a) * R * 0.7, hy + Math.sin(a) * R * 0.62], [hx + Math.cos(a) * R * 0.55, hy - R * fringe + R * 0.05], 6), u * 0.0035, seed + i, { taper: 0.5, color: 'rgba(0,0,0,0.25)' }); }
  ctx.restore();
}
function drawFace(ctx, hx, hy, R, s, u) {
  const E = EXPR[s.expr] || EXPR.neutral, lx = (s.look?.[0] || 0) * R * 0.12, ly = (s.look?.[1] || 0) * R * 0.08;
  const ex = R * 0.3, ey = hy + R * 0.08 + ly, er = R * 0.075 * (E.eye || 1);
  for (const sd of [-1, 1]) {
    ctx.fillStyle = INK; ctx.beginPath(); ctx.ellipse(hx + sd * ex + lx, ey, er * 0.92, er * 1.08, 0, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = 'rgba(255,255,255,0.55)'; ctx.beginPath(); ctx.arc(hx + sd * ex + lx - er * 0.3, ey - er * 0.35, er * 0.22, 0, Math.PI * 2); ctx.fill();
    const bx = hx + sd * ex + lx * 0.6, by = ey - R * 0.19, L = R * 0.15, k = L * E.brow;
    stroke(ctx, quad([bx + sd * L, by - k], [bx, by - L * 0.12], [bx - sd * L, by + k], 8), R * 0.085, s.seed + sd, { taper: 0.35 });
  }
  if (E.lid) for (const sd of [-1, 1]) { ctx.fillStyle = s.skin || PAL.skin; ctx.fillRect(hx + sd * ex + lx - er * 1.4, ey - er * 1.6, er * 2.8, er * 1.4); stroke(ctx, [[hx + sd * ex + lx - er * 1.3, ey - er * 0.2], [hx + sd * ex + lx + er * 1.3, ey - er * 0.2]], R * 0.03, sd); }
  if (s.wrinkles) for (let i = 0; i < 2; i++) stroke(ctx, quad([hx - R * 0.28, hy - R * (0.34 + i * 0.1)], [hx, hy - R * (0.39 + i * 0.1)], [hx + R * 0.28, hy - R * (0.34 + i * 0.1)], 8), R * 0.018, i, { taper: 0.5, color: 'rgba(90,55,35,0.35)' });
  if (s.beard) {
    ctx.save(); path(ctx, ellipsePts(hx, hy, R, R, 64), true); ctx.clip();
    const P = [[hx - R * 1.1, hy + R * 0.2], ...quad([hx - R * 0.55, hy + R * 0.42], [hx, hy + R * 0.28], [hx + R * 0.55, hy + R * 0.42], 14), [hx + R * 1.1, hy + R * 0.2], [hx + R * 1.1, hy + R * 1.2], [hx - R * 1.1, hy + R * 1.2]];
    paint(ctx, jitter(P, u * 0.002, 3), { base: s.beard, light: 'rgba(255,255,255,0.25)', dark: 'rgba(0,0,0,0.35)' });
    for (let i = 0; i < 10; i++) { const x = hx - R * 0.7 + i * R * 0.15; stroke(ctx, [[x, hy + R * 0.5], [x + R * 0.03, hy + R * 0.75]], u * 0.003, i, { taper: 0.5, color: 'rgba(0,0,0,0.3)' }); }
    ctx.restore();
  }
  const my = hy + R * 0.5 + ly, mx = hx + lx * 0.8;
  if (E.mouth === 'O') { const P = ellipsePts(mx, my, R * 0.12, R * 0.17, 24, 0.05, 2); paint(ctx, P, { base: '#5a1219', dark: 'rgba(0,0,0,0.4)' }); outline(ctx, P, R * 0.03, 2); }
  if (E.mouth === 'D') {
    const top = quad([mx - R * 0.27, my - R * 0.1], [mx, my - R * 0.03], [mx + R * 0.27, my - R * 0.1], 12), bot = quad([mx + R * 0.27, my - R * 0.1], [mx + R * 0.05, my + R * 0.42], [mx - R * 0.27, my - R * 0.1], 14);
    const P = top.concat(bot.slice(1, -1));
    paint(ctx, P, { base: '#5a1219' });
    ctx.save(); path(ctx, P, true); ctx.clip(); const T = ellipsePts(mx, my + R * 0.27, R * 0.17, R * 0.11, 20); paint(ctx, T, { base: '#e46f8b', light: 'rgba(255,255,255,0.3)' }); ctx.restore();
    outline(ctx, P, R * 0.035, 5);
  }
  if (E.mouth === 'smirk') stroke(ctx, quad([mx - R * 0.15, my + R * 0.02], [mx + R * 0.05, my + R * 0.08], [mx + R * 0.18, my - R * 0.05], 10), R * 0.045, 7, { taper: 0.4 });
  if (E.mouth === 'frown') stroke(ctx, quad([mx - R * 0.14, my + R * 0.06], [mx, my - R * 0.05], [mx + R * 0.14, my + R * 0.06], 10), R * 0.045, 8, { taper: 0.4 });
  if (s.beard && !E.mouth) stroke(ctx, [[mx - R * 0.1, my], [mx + R * 0.1, my]], R * 0.035, 9, { taper: 0.4, color: 'rgba(0,0,0,0.6)' });
}
function drawHelmet(ctx, hx, hy, R, u, crest, seed) {
  if (crest) {   // horsehair crest: many tapered strands front-to-back
    for (let i = 0; i < 46; i++) {
      const v = i / 45, a = Math.PI * (1.18 + v * 0.66), r0 = R * 1.02, r1 = R * (1.3 + 0.05 * Math.sin(v * 9 + seed));
      const p0 = [hx + Math.cos(a) * r0, hy - R * 0.12 + Math.sin(a) * r0], p1 = [hx + Math.cos(a + 0.05) * r1, hy - R * 0.12 + Math.sin(a + 0.05) * r1];
      stroke(ctx, quad(p0, [(p0[0] + p1[0]) / 2 + R * 0.04, (p0[1] + p1[1]) / 2], p1, 6), R * (0.1 + 0.03 * hsh(i)), seed + i, { taper: 0.5, color: i % 3 === 0 ? shade(crest, -0.35) : i % 3 === 1 ? crest : shade(crest, 0.15) });
    }
  }
  const dome = jitter([...ellipsePts(hx, hy - R * 0.08, R * 1.07, R * 1.1, 40, 0, 0, Math.PI * 1.0, Math.PI * 2.0), [hx + R * 1.07, hy - R * 0.05], [hx - R * 1.07, hy - R * 0.05]], u * 0.0015, seed);
  paint(ctx, dome, { base: PAL.bronze, light: 'rgba(255,242,190,0.85)', dark: 'rgba(80,50,5,0.6)', shadow: 'rgba(80,50,5,0.35)', hi: 'rgba(255,255,240,0.9)', hiX: 0.3, hiY: 0.3, hiW: 0.12, hiH: 0.16 });
  outline(ctx, dome, u * 0.008, seed);
  const brim = jitter([[hx - R * 1.08, hy - R * 0.13], [hx + R * 1.08, hy - R * 0.13], [hx + R * 1.06, hy - R * 0.01], [hx - R * 1.06, hy - R * 0.01]], u * 0.0015, seed + 1);
  paint(ctx, brim, { base: shade(PAL.bronze, -0.05), light: 'rgba(255,240,190,0.6)', dark: 'rgba(80,50,5,0.6)' }); outline(ctx, brim, u * 0.007, seed + 1);
  for (const sd of [-1, 1]) {
    const g = jitter([[hx + sd * R * 1.0, hy + R * 0.0], [hx + sd * R * 0.66, hy + R * 0.02], [hx + sd * R * 0.6, hy + R * 0.48], [hx + sd * R * 0.78, hy + R * 0.58], [hx + sd * R * 0.98, hy + R * 0.32]], u * 0.0015, seed + sd);
    paint(ctx, g, { base: PAL.bronze, light: 'rgba(255,240,190,0.7)', dark: 'rgba(80,50,5,0.55)', hi: 'rgba(255,255,240,0.6)' }); outline(ctx, g, u * 0.007, seed + sd);
    ctx.fillStyle = '#7a5a20'; ctx.beginPath(); ctx.arc(hx + sd * R * 0.8, hy + R * 0.28, R * 0.035, 0, Math.PI * 2); ctx.fill();
  }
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
const POSES = {
  down: [[0.12, 0.5], [0.18, 0.95]], up: [[0.45, -0.4], [0.4, -0.95]], wave: [[0.6, -0.15], [0.7, -0.7]],
  point: [[0.75, 0.05], [1.35, -0.05]], hips: [[0.42, 0.32], [0.1, 0.58]], shrug: [[0.55, 0.2], [0.85, -0.15]],
  out: [[0.6, 0.3], [1.05, 0.4]], hold: [[0.3, 0.45], [0.55, 0.35]],
};
function drawArm(ctx, sx, sy, side, pose, L, u, wob, seed) {
  const P = Array.isArray(pose) ? pose : (POSES[pose] || POSES.down);
  const e = [sx + side * P[0][0] * L, sy + P[0][1] * L + wob], h = [sx + side * P[1][0] * L, sy + P[1][1] * L + wob * 1.6];
  stroke(ctx, quad([sx, sy], e, h, 16).length ? [...quad([sx, sy], [(sx + e[0]) / 2, (sy + e[1]) / 2], e, 6), ...quad(e, [(e[0] + h[0]) / 2, (e[1] + h[1]) / 2], h, 6).slice(1)] : [], u * 0.013, seed, { taper: 0.18 });
}

// ---------------- person ----------------
export function drawPerson(ctx, x, y, H, spec, t = 0) {
  const s = Object.assign({ outfit: 'toga', expr: 'neutral', arms: ['down', 'down'], skin: PAL.skin, seed: 1 }, spec);
  const u = H, R = H * 0.255, bob = Math.sin(t * 2 + s.seed) * H * 0.005;
  const hx = x + (s.lean || 0) * H * 0.05, hy = y - H + R + bob;
  const legs = s.outfit === 'toga' ? 0 : H * 0.06;
  const top = hy + R * 0.6, bot = y - legs, wt = H * 0.38, wb = H * 0.42;
  softShadow(ctx, x, y, wb * 0.66, H * 0.025, 0.3);
  if (s.cloak) drawCloak(ctx, x, top, y - H * 0.015, wt, wb, u, s.cloak, Math.sin(t * 1.5) * H * 0.01, s.seed);
  if (legs) { const Lg = jitter([[x - wb * 0.3, bot - H * 0.02], [x + wb * 0.3, bot - H * 0.02], [x + wb * 0.3, y], [x - wb * 0.3, y]], u * 0.0015, s.seed);
    paint(ctx, Lg, { base: s.skin, dark: 'rgba(120,70,40,0.35)' }); outline(ctx, Lg, u * 0.008, s.seed); }
  const B = bodyPts(x, top, bot, wt, wb, u, s.seed);
  if (s.outfit === 'toga') drawToga(ctx, B, x, top, bot, wt, wb, u, s.stripe ?? PAL.stripe, s.seed);
  else if (s.outfit === 'legion') drawLegion(ctx, B, x, top, bot, wt, wb, u, s.seed);
  else drawTunic(ctx, B, x, top, bot, wt, wb, u, s.color || '#c46a3a', s.seed, s.belt || null);
  outline(ctx, B, u * 0.009, s.seed);
  // soft shadow of the head on the body
  ctx.save(); path(ctx, B, true); ctx.clip(); softShadow(ctx, hx + R * 0.15, hy + R * 0.95, R * 0.85, R * 0.18, 0.28); ctx.restore();
  const L = H * 0.26, sy = top + H * 0.1, wob = Math.sin(t * 3 + s.seed) * H * 0.004;
  drawArm(ctx, x - wt * 0.42, sy, -1, s.arms[0], L, u, wob, s.seed + 1);
  drawArm(ctx, x + wt * 0.42, sy, 1, s.arms[1], L, u, -wob, s.seed + 2);
  // head
  const HP = jitter(ellipsePts(hx, hy, R, R, 72, 0.012, s.seed), u * 0.0012, s.seed);
  if (s.hairBack) { const hb = ellipsePts(hx, hy + R * 0.25, R * 1.08, R * 1.15, 50, 0.02, s.seed); paint(ctx, hb, { base: s.hairBack, dark: 'rgba(0,0,0,0.4)' }); outline(ctx, hb, u * 0.008, s.seed); }
  paint(ctx, HP, { base: s.skin, light: 'rgba(255,250,240,0.45)', dark: 'rgba(150,95,60,0.28)', shadow: 'rgba(150,95,60,0.18)', shadowW: 0.18 });
  if (s.hair === 'sides') drawHairSides(ctx, hx, hy, R, s.hairCol || PAL.hairGrey, s.seed, u);
  if (s.hair === 'short' || s.hair === 'bun') drawHairCap(ctx, hx, hy, R, s.hairCol || PAL.hairDark, s.fringe ?? 0.45, s.seed, u);
  drawFace(ctx, hx, hy, R, s, u);
  outline(ctx, HP, u * 0.009, s.seed + 9);
  if (s.bunTop) { const bn = jitter(ellipsePts(hx + R * 0.1, hy - R * 1.02, R * 0.3, R * 0.28, 30), u * 0.001, 4);
    paint(ctx, bn, { base: s.hairCol || PAL.hairDark, light: 'rgba(255,255,255,0.3)', dark: 'rgba(0,0,0,0.4)' }); outline(ctx, bn, u * 0.008, 4); }
  if (s.helmet === 'legion') drawHelmet(ctx, hx, hy, R, u, s.crest ?? '#b8312b', s.seed);
  if (s.wreath) drawWreath(ctx, hx, hy, R, u);
}

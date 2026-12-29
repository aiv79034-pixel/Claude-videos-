// pegdolls.js — painted wooden peg-doll characters in the CineShorts reference look:
// big rounded-square head, dot eyes, tiny mouth, barrel body with finely painted costume details,
// stick arms, thin dark outline, soft top-left light, subtle wood/paint grain. Drawn procedurally.
// drawPeg(ctx, x, y, H, spec, t): (x, y) = bottom centre, H = full height in px.
import { INK, hsh, stroke } from './ink.js';

const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const shade = (hex, k) => { const n = parseInt(hex.slice(1), 16), r = n >> 16, g = (n >> 8) & 255, b = n & 255;
  const f = (c) => Math.round(k < 0 ? c * (1 + k) : c + (255 - c) * k); return `rgb(${f(r)},${f(g)},${f(b)})`; };
// rounded superellipse path (head / body silhouettes)
function supEll(ctx, cx, cy, rx, ry, n = 3.2) {
  ctx.beginPath();
  for (let i = 0; i <= 96; i++) { const a = (i / 96) * Math.PI * 2, c = Math.cos(a), s = Math.sin(a);
    const x = cx + rx * Math.sign(c) * Math.pow(Math.abs(c), 2 / n), y = cy + ry * Math.sign(s) * Math.pow(Math.abs(s), 2 / n);
    i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); }
  ctx.closePath();
}
function barrel(ctx, cx, top, bot, wt, wb, r) {
  ctx.beginPath();
  ctx.moveTo(cx - wt / 2 + r, top); ctx.lineTo(cx + wt / 2 - r, top); ctx.quadraticCurveTo(cx + wt / 2, top, cx + wt / 2 + (wb - wt) * 0.1, top + r);
  ctx.quadraticCurveTo(cx + wb / 2 + (wb - wt) * 0.15, (top + bot) / 2, cx + wb / 2, bot - r * 0.5); ctx.quadraticCurveTo(cx + wb / 2, bot, cx + wb / 2 - r, bot);
  ctx.lineTo(cx - wb / 2 + r, bot); ctx.quadraticCurveTo(cx - wb / 2, bot, cx - wb / 2, bot - r * 0.5);
  ctx.quadraticCurveTo(cx - wb / 2 - (wb - wt) * 0.15, (top + bot) / 2, cx - wt / 2 - (wb - wt) * 0.1, top + r); ctx.quadraticCurveTo(cx - wt / 2, top, cx - wt / 2 + r, top);
  ctx.closePath();
}
// painted volume: fill + top-left light + bottom-right core shadow + fine grain, clipped to the current path
function paintCurrent(ctx, base, x0, y0, w, h, o = {}) {
  ctx.save(); ctx.fillStyle = base; ctx.fill(); ctx.clip();
  const g = ctx.createLinearGradient(x0, y0, x0 + w, y0 + h);
  g.addColorStop(0, `rgba(255,250,240,${o.light ?? 0.28})`); g.addColorStop(0.45, 'rgba(255,255,255,0)'); g.addColorStop(1, `rgba(20,10,0,${o.dark ?? 0.32})`);
  ctx.fillStyle = g; ctx.fillRect(x0 - 2, y0 - 2, w + 4, h + 4);
  if (o.rim !== false) { ctx.filter = `blur(${w * 0.05}px)`; ctx.strokeStyle = `rgba(20,10,0,${o.rimA ?? 0.25})`; ctx.lineWidth = w * 0.12; ctx.strokeRect(x0 + w * 0.15, y0 - h * 0.1, w * 0.95, h * 1.2); ctx.filter = 'none'; }
  ctx.globalAlpha = 0.05; for (let i = 0; i < 120; i++) { ctx.fillStyle = i % 2 ? '#fff' : '#000'; const r = w * (0.004 + 0.006 * hsh(i + 2)); ctx.beginPath(); ctx.arc(x0 + hsh(i * 3.1 + w) * w, y0 + hsh(i * 7.7 + h) * h, r, 0, 7); ctx.fill(); }
  ctx.restore();
}
const lineW = (H) => Math.max(1.2, H * 0.011);

// ---------------- costumes ----------------
const COSTUMES = {
  napoleon(ctx, cx, top, bot, wt, wb, H, f) {
    const h = bot - top;
    barrel(ctx, cx, top, bot, wt, wb, wt * 0.16); paintCurrent(ctx, '#1f2d55', cx - wb / 2, top, wb, h);
    ctx.save(); barrel(ctx, cx, top, bot, wt, wb, wt * 0.16); ctx.clip();
    // white waistcoat + breeches (V opening)
    ctx.beginPath(); ctx.moveTo(cx - wt * 0.2 + f * wt * 0.05, top); ctx.lineTo(cx + wt * 0.2 + f * wt * 0.05, top); ctx.lineTo(cx + wb * 0.22, bot); ctx.lineTo(cx - wb * 0.22, bot); ctx.closePath();
    paintCurrent(ctx, '#f1ede4', cx - wb * 0.22, top, wb * 0.44, h, { light: 0.2, dark: 0.18, rim: false });
    ctx.strokeStyle = INK; ctx.lineWidth = lineW(H) * 0.7; ctx.stroke();
    // lapels with red piping
    for (const s of [-1, 1]) { ctx.beginPath(); ctx.moveTo(cx + s * wt * 0.2, top); ctx.lineTo(cx + s * wt * 0.42, top + h * 0.08); ctx.lineTo(cx + s * wt * 0.24, top + h * 0.45); ctx.closePath(); ctx.fillStyle = '#c0392b'; ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = lineW(H) * 0.6; ctx.stroke(); }
    // gold buttons
    for (let i = 0; i < 5; i++) for (const s of [-1, 1]) { const bx = cx + s * wt * 0.27, by = top + h * (0.12 + i * 0.1); ctx.fillStyle = '#e2b84a'; ctx.beginPath(); ctx.arc(bx, by, H * 0.011, 0, 7); ctx.fill(); ctx.strokeStyle = 'rgba(80,50,0,0.7)'; ctx.lineWidth = H * 0.003; ctx.stroke(); }
    // red sash diagonal
    ctx.save(); ctx.globalAlpha = 0.9; ctx.strokeStyle = '#b3242c'; ctx.lineWidth = h * 0.06; ctx.beginPath(); ctx.moveTo(cx - wb * 0.6, top + h * 0.1); ctx.lineTo(cx + wb * 0.6, top + h * 0.55); ctx.stroke(); ctx.restore();
    ctx.restore();
    // gold epaulettes (fringed)
    for (const s of [-1, 1]) { const ex = cx + s * wt * 0.47, ey = top + h * 0.04;
      ctx.fillStyle = '#e2b84a'; ctx.strokeStyle = '#6b4c0c'; ctx.lineWidth = lineW(H) * 0.6;
      ctx.beginPath(); ctx.ellipse(ex, ey, wt * 0.16, h * 0.05, 0, 0, 7); ctx.fill(); ctx.stroke();
      for (let i = 0; i < 7; i++) { const fx = ex - wt * 0.14 + i * wt * 0.047; ctx.beginPath(); ctx.moveTo(fx, ey + h * 0.03); ctx.lineTo(fx + s * wt * 0.01, ey + h * 0.1); ctx.strokeStyle = '#d0a038'; ctx.lineWidth = H * 0.006; ctx.stroke(); } }
  },
  magistrate(ctx, cx, top, bot, wt, wb, H, f) {
    const h = bot - top;
    barrel(ctx, cx, top, bot, wt, wb * 1.05, wt * 0.16); paintCurrent(ctx, '#1b1b20', cx - wb / 2, top, wb, h, { light: 0.22 });
    ctx.save(); barrel(ctx, cx, top, bot, wt, wb * 1.05, wt * 0.16); ctx.clip();
    for (const fx of [-0.22, 0.05, 0.3]) { ctx.strokeStyle = 'rgba(255,255,255,0.12)'; ctx.lineWidth = H * 0.008; ctx.beginPath(); ctx.moveTo(cx + fx * wb, top + h * 0.35); ctx.quadraticCurveTo(cx + fx * wb + wb * 0.04, top + h * 0.7, cx + fx * wb, bot); ctx.stroke(); }
    ctx.restore();
    // white falling-band collar (two tabs)
    for (const s of [-1, 1]) { ctx.beginPath(); ctx.moveTo(cx + s * wt * 0.02 + f * wt * 0.06, top + h * 0.01); ctx.lineTo(cx + s * wt * 0.16 + f * wt * 0.06, top + h * 0.01); ctx.lineTo(cx + s * wt * 0.13 + f * wt * 0.06, top + h * 0.2); ctx.lineTo(cx + s * wt * 0.03 + f * wt * 0.06, top + h * 0.2); ctx.closePath();
      ctx.fillStyle = '#f5f3ee'; ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = lineW(H) * 0.6; ctx.stroke(); }
    // fur trim on the shoulders
    for (const s of [-1, 1]) { ctx.fillStyle = '#5a4634'; ctx.beginPath(); ctx.ellipse(cx + s * wt * 0.36, top + h * 0.06, wt * 0.18, h * 0.07, s * 0.3, 0, 7); ctx.fill(); }
  },
  swiss(ctx, cx, top, bot, wt, wb, H, f) {
    const h = bot - top;
    barrel(ctx, cx, top, bot, wt, wb, wt * 0.16); paintCurrent(ctx, '#c4262e', cx - wb / 2, top, wb, h);
    ctx.save(); barrel(ctx, cx, top, bot, wt, wb, wt * 0.16); ctx.clip();
    // dark trousers lower part + white crossbelts
    ctx.fillStyle = '#2a2c33'; ctx.fillRect(cx - wb, top + h * 0.72, wb * 2, h); ctx.strokeStyle = INK; ctx.lineWidth = lineW(H) * 0.6; ctx.beginPath(); ctx.moveTo(cx - wb, top + h * 0.72); ctx.lineTo(cx + wb, top + h * 0.72); ctx.stroke();
    ctx.strokeStyle = '#f2f0ea'; ctx.lineWidth = h * 0.06;
    ctx.beginPath(); ctx.moveTo(cx - wt * 0.45, top); ctx.lineTo(cx + wb * 0.45, top + h * 0.7); ctx.moveTo(cx + wt * 0.45, top); ctx.lineTo(cx - wb * 0.45, top + h * 0.7); ctx.stroke();
    ctx.restore();
    // white Swiss cross badge on the chest
    const bx = cx + f * wt * 0.08, by = top + h * 0.36, s = h * 0.13;
    ctx.fillStyle = '#d52b1e'; ctx.strokeStyle = '#fff'; ctx.lineWidth = H * 0.006; ctx.beginPath(); ctx.roundRect(bx - s, by - s, s * 2, s * 2, s * 0.25); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#fff'; ctx.fillRect(bx - s * 0.2, by - s * 0.62, s * 0.4, s * 1.24); ctx.fillRect(bx - s * 0.62, by - s * 0.2, s * 1.24, s * 0.4);
  },
};
const HATS = {
  bicorne(ctx, hx, hy, R, H, f) {
    const w = R * 2.5, hh = R * 0.95, y = hy - R * 0.78;
    ctx.save(); ctx.translate(hx + f * R * 0.05, y); ctx.rotate(-0.06 * f);
    ctx.beginPath(); ctx.moveTo(-w / 2, hh * 0.15); ctx.quadraticCurveTo(-w * 0.32, -hh * 0.75, 0, -hh * 0.95); ctx.quadraticCurveTo(w * 0.32, -hh * 0.75, w / 2, hh * 0.15); ctx.quadraticCurveTo(0, hh * 0.3, -w / 2, hh * 0.15); ctx.closePath();
    paintCurrent(ctx, '#18181c', -w / 2, -hh, w, hh * 1.3, { light: 0.25 }); ctx.strokeStyle = INK; ctx.lineWidth = lineW(H); ctx.stroke();
    ctx.strokeStyle = '#c9a040'; ctx.lineWidth = H * 0.008; ctx.beginPath(); ctx.moveTo(-w * 0.47, hh * 0.08); ctx.quadraticCurveTo(-w * 0.3, -hh * 0.65, 0, -hh * 0.84); ctx.quadraticCurveTo(w * 0.3, -hh * 0.65, w * 0.47, hh * 0.08); ctx.stroke();
    // tricolour cockade
    const cx = w * 0.16, cy = -hh * 0.35;
    for (const [r, c] of [[0.17, '#c0262e'], [0.11, '#ffffff'], [0.055, '#1f3f9a']]) { ctx.fillStyle = c; ctx.beginPath(); ctx.arc(cx, cy, hh * r, 0, 7); ctx.fill(); }
    ctx.restore();
  },
  skullcap(ctx, hx, hy, R, H) {
    ctx.save(); ctx.beginPath(); ctx.ellipse(hx, hy - R * 0.62, R * 0.72, R * 0.42, 0, Math.PI, 0); ctx.closePath();
    paintCurrent(ctx, '#141417', hx - R, hy - R * 1.1, R * 2, R * 0.6, { light: 0.3 }); ctx.strokeStyle = INK; ctx.lineWidth = lineW(H); ctx.stroke(); ctx.restore();
  },
  shako(ctx, hx, hy, R, H, f) {
    const w = R * 1.3, h = R * 1.0, y = hy - R * 0.45;
    ctx.save(); ctx.beginPath(); ctx.moveTo(hx - w / 2, y); ctx.lineTo(hx - w * 0.58, y - h); ctx.lineTo(hx + w * 0.58, y - h); ctx.lineTo(hx + w / 2, y); ctx.closePath();
    paintCurrent(ctx, '#1d1d22', hx - w * 0.6, y - h, w * 1.2, h, { light: 0.28 }); ctx.strokeStyle = INK; ctx.lineWidth = lineW(H); ctx.stroke();
    ctx.fillStyle = '#d4af37'; ctx.beginPath(); ctx.arc(hx + f * w * 0.08, y - h * 0.5, h * 0.13, 0, 7); ctx.fill();
    ctx.fillStyle = '#c4262e'; ctx.beginPath(); ctx.ellipse(hx, y - h - h * 0.12, w * 0.12, h * 0.16, 0, 0, 7); ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = lineW(H) * 0.7; ctx.stroke();
    // visor
    ctx.beginPath(); ctx.ellipse(hx + f * w * 0.2, y + h * 0.02, w * 0.48, h * 0.1, 0, 0, Math.PI); ctx.fillStyle = '#0d0d10'; ctx.fill();
    ctx.restore();
  },
};
function hairCap(ctx, hx, hy, R, f, col, fringe, backLen) {
  ctx.save(); supEll(ctx, hx, hy, R, R * 0.86); ctx.clip();
  ctx.fillStyle = col; ctx.beginPath();
  ctx.moveTo(hx - R * 1.1, hy - R);
  const N = 14; for (let i = 0; i <= N; i++) { const u = i / N, x = hx - R * 1.05 + u * R * 2.1;
    const back = f > 0 ? 1 - u : u;                          // 1 at the back of the head
    const y = hy - R * fringe + back * back * R * backLen + Math.sin(u * 23) * R * 0.025;
    ctx.lineTo(x, y); }
  ctx.lineTo(hx + R * 1.1, hy - R); ctx.closePath(); ctx.fill();
  ctx.strokeStyle = 'rgba(255,255,255,0.12)'; ctx.lineWidth = R * 0.03;
  for (let i = 0; i < 8; i++) { const x = hx - R * 0.8 + i * R * 0.22; ctx.beginPath(); ctx.moveTo(x, hy - R * 0.85); ctx.quadraticCurveTo(x + R * 0.08, hy - R * 0.65, x + f * R * 0.05, hy - R * fringe); ctx.stroke(); }
  ctx.restore();
}
const HAIR = {
  napoleon(ctx, hx, hy, R, f) { hairCap(ctx, hx, hy, R, f, '#3a271b', 0.42, 0.85);
    ctx.save(); ctx.fillStyle = '#3a271b'; ctx.beginPath(); ctx.moveTo(hx + f * R * 0.05, hy - R * 0.5); ctx.quadraticCurveTo(hx + f * R * 0.35, hy - R * 0.3, hx + f * R * 0.22, hy - R * 0.18); ctx.quadraticCurveTo(hx + f * R * 0.2, hy - R * 0.38, hx - f * R * 0.1, hy - R * 0.45); ctx.fill(); ctx.restore(); },
  grey(ctx, hx, hy, R, f, beard) { hairCap(ctx, hx, hy, R, f, '#9a958d', 0.62, 0.9);
    if (beard) { ctx.save(); supEll(ctx, hx, hy, R, R * 0.86); ctx.clip(); ctx.fillStyle = '#a19c94';
      ctx.beginPath(); ctx.moveTo(hx - R, hy + R * 0.42); ctx.quadraticCurveTo(hx + f * R * 0.3, hy + R * 0.62, hx + R, hy + R * 0.38); ctx.lineTo(hx + R, hy + R); ctx.lineTo(hx - R, hy + R); ctx.closePath(); ctx.fill();
      for (let i = 0; i < 12; i++) { ctx.strokeStyle = 'rgba(60,55,50,0.3)'; ctx.lineWidth = R * 0.018; const x = hx - R * 0.6 + i * R * 0.1; ctx.beginPath(); ctx.moveTo(x, hy + R * 0.6); ctx.lineTo(x + R * 0.02, hy + R * 0.82); ctx.stroke(); }
      ctx.restore(); } },
  short(ctx, hx, hy, R, f) { hairCap(ctx, hx, hy, R, f, '#6b4a2d', 0.5, 0.7); },
};
const EXPR = {
  neutral: { brow: 0, mouth: 'line' }, happy: { brow: -0.1, mouth: 'smile' }, smug: { brow: 0.25, mouth: 'smirk' },
  shocked: { brow: -0.3, mouth: 'O', eye: 1.25 }, angry: { brow: 0.45, mouth: 'line' }, worried: { brow: -0.4, mouth: 'wavy' },
  yell: { brow: 0.4, mouth: 'open' }, scared: { brow: -0.45, mouth: 'open', eye: 1.25 },
};
const ARMS = { down: [0.25, 0.9, 0.08], up: [0.7, -0.75, -0.1], point: [1.05, -0.25, 0.04], hips: [0.42, 0.5, 0.3], wave: [0.75, -0.6, -0.15], run: [0.85, 0.15, 0.1], none: null };

export function drawPeg(ctx, x, y, H, spec, t = 0) {
  const s = Object.assign({ costume: 'swiss', expr: 'neutral', facing: 0.5, arms: ['down', 'down'], seed: 1, skin: '#f6dfc8' }, spec);
  const f = s.facing, bob = Math.sin(t * (s.run ? 14 : 2.2) + s.seed) * H * (s.run ? 0.02 : 0.006), lean = (s.run ? 0.08 : 0) * f;
  const lw = lineW(H), R = H * 0.3, hx = x + f * R * 0.08, hy = y - H + R * 0.86 + bob;
  const top = hy + R * 0.66, bot = y + (s.run ? Math.abs(bob) : 0), wt = H * 0.5, wb = H * 0.56;
  ctx.save(); ctx.translate(x, y); ctx.rotate(lean); ctx.translate(-x, -y);
  // ground shadow
  ctx.save(); ctx.filter = `blur(${H * 0.02}px)`; ctx.fillStyle = 'rgba(0,0,0,0.35)'; ctx.beginPath(); ctx.ellipse(x, y + H * 0.01, wb * 0.6, H * 0.035, 0, 0, 7); ctx.fill(); ctx.restore();
  // body
  (COSTUMES[s.costume] || COSTUMES.swiss)(ctx, x, top, bot, wt, wb, H, f);
  barrel(ctx, x, top, bot, wt, s.costume === 'magistrate' ? wb * 1.05 : wb, wt * 0.16); ctx.strokeStyle = INK; ctx.lineWidth = lw; ctx.lineJoin = 'round'; ctx.stroke();
  // arms (stick lines, curved)
  const sy = top + (bot - top) * 0.16;
  [-1, 1].forEach((side, i) => { const a = ARMS[s.arms[i]]; if (!a) return; const L = H * 0.3, sx = x + side * wt * 0.48;
    let ax = a[0], ay = a[1]; if (s.run) { const sw = Math.sin(t * 14 + i * Math.PI) * 0.5; ax = 0.5 + sw * 0.4; ay = 0.4 - sw * 0.5; }
    const hx2 = sx + side * ax * L, hy2 = sy + ay * L, mx = (sx + hx2) / 2 - (hy2 - sy) * a[2] * side, my = (sy + hy2) / 2 + (hx2 - sx) * a[2] * side;
    stroke(ctx, [[sx, sy], [mx, my], [hx2, hy2]].reduce((acc, p, k, arr) => { if (k === 0) return [p]; const prev = arr[k - 1]; for (let j = 1; j <= 8; j++) acc.push([prev[0] + (p[0] - prev[0]) * j / 8, prev[1] + (p[1] - prev[1]) * j / 8]); return acc; }, []), H * 0.018, s.seed + i, { taper: 0.08 }); });
  // head (rounded square), skin painted
  supEll(ctx, hx, hy, R, R * 0.86); paintCurrent(ctx, s.skin, hx - R, hy - R, R * 2, R * 1.72, { light: 0.22, dark: 0.16, rimA: 0.12 });
  if (s.hair) (HAIR[s.hair] || (() => 0))(ctx, hx, hy, R, f, s.beard);
  // face
  const E = EXPR[s.expr] || EXPR.neutral, fx = hx + f * R * 0.3, fy = hy + R * 0.12, gap = R * 0.34 * (1 - Math.abs(f) * 0.2), er = R * 0.075 * (E.eye || 1);
  for (const sd of [-1, 1]) { const ex = fx + sd * gap;
    ctx.fillStyle = INK; ctx.beginPath(); ctx.ellipse(ex, fy, er * 0.9, er * 1.15, 0, 0, 7); ctx.fill();
    ctx.fillStyle = 'rgba(255,255,255,0.8)'; ctx.beginPath(); ctx.arc(ex - er * 0.3, fy - er * 0.4, er * 0.28, 0, 7); ctx.fill();
    if (E.brow) { ctx.save(); ctx.translate(ex, fy - R * 0.2); ctx.rotate(-E.brow * sd); ctx.fillStyle = INK; ctx.beginPath(); ctx.roundRect(-R * 0.11, -R * 0.03, R * 0.22, R * 0.06, R * 0.03); ctx.fill(); ctx.restore(); } }
  const my = fy + R * 0.3, mx = fx; ctx.strokeStyle = INK; ctx.lineWidth = R * 0.045; ctx.lineCap = 'round';
  if (E.mouth === 'line') { ctx.beginPath(); ctx.moveTo(mx - R * 0.08, my); ctx.lineTo(mx + R * 0.08, my); ctx.stroke(); }
  if (E.mouth === 'smile') { ctx.beginPath(); ctx.moveTo(mx - R * 0.13, my - R * 0.02); ctx.quadraticCurveTo(mx, my + R * 0.12, mx + R * 0.13, my - R * 0.02); ctx.stroke(); }
  if (E.mouth === 'smirk') { ctx.beginPath(); ctx.moveTo(mx - R * 0.1, my + R * 0.02); ctx.quadraticCurveTo(mx + R * 0.04, my + R * 0.06, mx + R * 0.14, my - R * 0.05); ctx.stroke(); }
  if (E.mouth === 'wavy') { ctx.beginPath(); for (let i = 0; i <= 6; i++) { const xx = mx - R * 0.12 + i * R * 0.04, yy = my + Math.sin(i * 1.6) * R * 0.02; i ? ctx.lineTo(xx, yy) : ctx.moveTo(xx, yy); } ctx.stroke(); }
  if (E.mouth === 'O' || E.mouth === 'open') { ctx.fillStyle = '#5a1a1a'; ctx.beginPath(); ctx.ellipse(mx, my + R * 0.04, R * (E.mouth === 'O' ? 0.07 : 0.12), R * (E.mouth === 'O' ? 0.09 : 0.1), 0, 0, 7); ctx.fill(); }
  supEll(ctx, hx, hy, R, R * 0.86); ctx.strokeStyle = INK; ctx.lineWidth = lw; ctx.stroke();
  if (s.hat) (HATS[s.hat] || (() => 0))(ctx, hx, hy, R, H, f);
  ctx.restore();
}

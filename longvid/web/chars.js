// LongVid cartoon characters: round heads, dot eyes + dash brows, stick arms, flat fills + thin dark outline.
// Our own designs in the "round-head history cartoon" genre. All drawing is procedural (canvas 2D).
// drawPerson(ctx, x, y, H, spec, t): (x, y) = feet centre on the ground, H = total height in px.
const OUT = '#141414';
const SKIN = '#ecd9c6', SKIN_SH = '#dcc4ae';
export const PAL = { toga: '#f4f3f1', togaSh: '#dcdad8', stripe: '#6f2448', red: '#b8322c', redSh: '#922520', bronze: '#d2ad5e',
  bronzeSh: '#a9843d', grey: '#7e7f83', hairGrey: '#8a8a8c', hairDark: '#3a2a22', hairBlond: '#d9b25b', green: '#4f8a3a', iron: '#9aa1a8' };

function rr(ctx, x, y, w, h, r) { ctx.beginPath(); ctx.roundRect(x, y, w, h, r); }
// rounded "pill-bottle" body path
function bodyPath(ctx, cx, top, bot, wt, wb, r) {
  ctx.beginPath();
  ctx.moveTo(cx - wt / 2 + r, top); ctx.lineTo(cx + wt / 2 - r, top); ctx.quadraticCurveTo(cx + wt / 2, top, cx + wt / 2, top + r);
  ctx.lineTo(cx + wb / 2, bot - r * 0.4); ctx.quadraticCurveTo(cx + wb / 2, bot, cx + wb / 2 - r * 0.4, bot);
  ctx.lineTo(cx - wb / 2 + r * 0.4, bot); ctx.quadraticCurveTo(cx - wb / 2, bot, cx - wb / 2, bot - r * 0.4);
  ctx.lineTo(cx - wt / 2, top + r); ctx.quadraticCurveTo(cx - wt / 2, top, cx - wt / 2 + r, top); ctx.closePath();
}
// deterministic noise
const hsh = (n) => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };

// ---------------- hair & headgear ----------------
function hairPatch(ctx, hx, hy, R, side, col, seed) {   // flat grey side patch (balding senator)
  ctx.save(); ctx.beginPath(); ctx.arc(hx, hy, R, 0, Math.PI * 2); ctx.clip();
  ctx.fillStyle = col; ctx.beginPath();
  const cx = hx + side * R * 1.02, cy = hy - R * 0.22;
  for (let i = 0; i <= 40; i++) {
    const a = (i / 40) * Math.PI * 2, rr2 = R * (0.5 + 0.035 * Math.sin(i * 2.7 + seed) + 0.02 * hsh(seed + i));
    ctx.lineTo(cx + Math.cos(a) * rr2 * 0.85, cy + Math.sin(a) * rr2 * 1.1);
  }
  ctx.closePath(); ctx.fill();
  ctx.fillStyle = 'rgba(255,255,255,0.08)'; ctx.beginPath(); ctx.ellipse(cx - side * R * 0.18, cy - R * 0.15, R * 0.18, R * 0.3, 0, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}
function hairCap(ctx, hx, hy, R, col, fringe, seed) {      // short hair cap with jagged fringe
  ctx.save(); ctx.beginPath(); ctx.arc(hx, hy, R, 0, Math.PI * 2); ctx.clip();
  ctx.fillStyle = col; ctx.beginPath(); ctx.moveTo(hx - R * 1.1, hy - R * 1.2); ctx.lineTo(hx + R * 1.1, hy - R * 1.2);
  ctx.lineTo(hx + R * 1.1, hy + R * 0.1);
  const n = 16; for (let i = n; i >= 0; i--) { const u = i / n, x = hx - R * 1.05 + u * R * 2.1;
    const base = hy - R * (fringe ?? 0.35) + Math.pow(Math.abs(u - 0.5) * 2, 2) * R * 0.45;
    ctx.lineTo(x, base + (i % 2 ? R * 0.07 : -R * 0.02) * (0.6 + hsh(seed + i))); }
  ctx.closePath(); ctx.fill(); ctx.restore();
}
function helmetLegion(ctx, hx, hy, R, lw, crest) {
  // bronze bowl + brim + cheek guard + crest
  if (crest) {
    ctx.save(); ctx.strokeStyle = crest; ctx.lineCap = 'round';
    for (let i = 0; i < 18; i++) { const a = Math.PI * (1.22 + i * 0.033), r0 = R * 1.0, r1 = R * (1.26 + 0.04 * hsh(i));
      ctx.lineWidth = R * 0.11; ctx.beginPath(); ctx.moveTo(hx + Math.cos(a) * r0, hy - R * 0.15 + Math.sin(a) * r0);
      ctx.lineTo(hx + Math.cos(a) * r1, hy - R * 0.15 + Math.sin(a) * r1); ctx.stroke(); }
    ctx.restore();
  }
  ctx.fillStyle = PAL.bronze; ctx.strokeStyle = OUT; ctx.lineWidth = lw;
  ctx.beginPath(); ctx.arc(hx, hy - R * 0.08, R * 1.04, Math.PI * 1.02, Math.PI * 1.98); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.fillStyle = PAL.bronzeSh; ctx.beginPath(); ctx.arc(hx, hy - R * 0.08, R * 1.04, Math.PI * 1.55, Math.PI * 1.98); ctx.lineTo(hx, hy - R * 0.08); ctx.closePath(); ctx.globalAlpha = 0.35; ctx.fill(); ctx.globalAlpha = 1;
  ctx.fillStyle = PAL.bronze; rr(ctx, hx - R * 1.12, hy - R * 0.18, R * 2.24, R * 0.2, R * 0.1); ctx.fill(); ctx.stroke();       // brim
  ctx.beginPath(); ctx.moveTo(hx - R * 0.98, hy - R * 0.02); ctx.lineTo(hx - R * 0.72, hy + R * 0.05); ctx.lineTo(hx - R * 0.66, hy + R * 0.52);
  ctx.quadraticCurveTo(hx - R * 0.9, hy + R * 0.5, hx - R * 0.99, hy + R * 0.2); ctx.closePath(); ctx.fill(); ctx.stroke();       // cheek guard
  ctx.beginPath(); ctx.moveTo(hx + R * 0.98, hy - R * 0.02); ctx.lineTo(hx + R * 0.72, hy + R * 0.05); ctx.lineTo(hx + R * 0.66, hy + R * 0.52);
  ctx.quadraticCurveTo(hx + R * 0.9, hy + R * 0.5, hx + R * 0.99, hy + R * 0.2); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.fillStyle = PAL.bronze; ctx.beginPath(); ctx.arc(hx, hy - R * 1.12, R * 0.12, 0, Math.PI * 2); ctx.fill(); ctx.stroke();      // knob
}
function wreath(ctx, hx, hy, R, lw) {
  ctx.save(); ctx.strokeStyle = OUT; ctx.lineWidth = lw * 0.6;
  for (const side of [-1, 1]) for (let i = 0; i < 7; i++) {
    const a = Math.PI * 1.5 + side * (0.25 + i * 0.17), px = hx + Math.cos(a) * R * 0.98, py = hy + Math.sin(a) * R * 0.98 + R * 0.12;
    ctx.save(); ctx.translate(px, py); ctx.rotate(a + side * 0.9); ctx.fillStyle = i % 2 ? '#5e9a42' : '#4a8233';
    ctx.beginPath(); ctx.ellipse(0, 0, R * 0.17, R * 0.07, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); ctx.restore();
  }
  ctx.restore();
}

// ---------------- face ----------------
const EXPR = {
  neutral: { brow: [0.12, -0.12], mouth: null },
  angry: { brow: [0.42, -0.42], mouth: null },
  worried: { brow: [-0.38, 0.38], mouth: null },
  shocked: { brow: [-0.15, 0.15], mouth: 'O', eye: 1.35 },
  happy: { brow: [-0.05, 0.05], mouth: 'D' },
  yell: { brow: [0.42, -0.42], mouth: 'D' },
  smug: { brow: [0.0, -0.3], mouth: 'smirk', lid: true },
  sad: { brow: [-0.3, 0.3], mouth: 'frown' },
};
function face(ctx, hx, hy, R, expr, look, beard) {
  const E = EXPR[expr] || EXPR.neutral, lx = (look?.[0] || 0) * R * 0.12, ly = (look?.[1] || 0) * R * 0.08;
  const ex = R * 0.3, ey = hy + R * 0.06 + ly, er = R * 0.075 * (E.eye || 1);
  ctx.fillStyle = OUT;
  for (const s of [-1, 1]) { ctx.beginPath(); ctx.arc(hx + s * ex + lx, ey, er, 0, Math.PI * 2); ctx.fill(); }
  // eyebrows: thick short dashes
  ctx.strokeStyle = OUT; ctx.lineCap = 'round'; ctx.lineWidth = R * 0.085;
  const ang = E.brow[0];
  for (const sd of [-1, 1]) {
    const bx = hx + sd * ex + lx * 0.6, by = ey - R * 0.17, L = R * 0.15, k = L * ang * 1.2;
    ctx.beginPath(); ctx.moveTo(bx + sd * L, by - k); ctx.lineTo(bx - sd * L, by + k); ctx.stroke();
  }
  if (E.lid) { ctx.fillStyle = SKIN; for (const s of [-1, 1]) { ctx.beginPath(); ctx.rect(hx + s * ex + lx - er * 1.4, ey - er * 1.6, er * 2.8, er * 1.4); ctx.fill(); } ctx.strokeStyle = OUT; ctx.lineWidth = R * 0.03; for (const s of [-1, 1]) { ctx.beginPath(); ctx.moveTo(hx + s * ex + lx - er * 1.3, ey - er * 0.2); ctx.lineTo(hx + s * ex + lx + er * 1.3, ey - er * 0.2); ctx.stroke(); } }
  if (beard) {
    ctx.save(); ctx.beginPath(); ctx.arc(hx, hy, R, 0, Math.PI * 2); ctx.clip(); ctx.fillStyle = beard;
    ctx.beginPath(); ctx.moveTo(hx - R, hy + R * 0.2); ctx.quadraticCurveTo(hx - R * 0.55, hy + R * 0.42, hx - R * 0.28, hy + R * 0.38);
    ctx.quadraticCurveTo(hx, hy + R * 0.33, hx + R * 0.28, hy + R * 0.38); ctx.quadraticCurveTo(hx + R * 0.55, hy + R * 0.42, hx + R, hy + R * 0.2);
    ctx.lineTo(hx + R, hy + R); ctx.lineTo(hx - R, hy + R); ctx.closePath(); ctx.fill(); ctx.restore();
  }
  const my = hy + R * 0.46 + ly, mx = hx + lx * 0.8;
  if (beard && !E.mouth) { ctx.strokeStyle = 'rgba(0,0,0,0.55)'; ctx.lineWidth = R * 0.035; ctx.beginPath(); ctx.moveTo(mx - R * 0.12, my); ctx.lineTo(mx + R * 0.12, my); ctx.stroke(); }
  if (E.mouth === 'O') { ctx.fillStyle = '#5a1018'; ctx.beginPath(); ctx.ellipse(mx, my, R * 0.12, R * 0.17, 0, 0, Math.PI * 2); ctx.fill(); ctx.strokeStyle = OUT; ctx.lineWidth = R * 0.025; ctx.stroke(); }
  if (E.mouth === 'D') {
    ctx.fillStyle = '#5a1018'; ctx.beginPath(); ctx.moveTo(mx - R * 0.26, my - R * 0.08); ctx.quadraticCurveTo(mx, my - R * 0.02, mx + R * 0.26, my - R * 0.08);
    ctx.quadraticCurveTo(mx + R * 0.2, my + R * 0.3, mx, my + R * 0.3); ctx.quadraticCurveTo(mx - R * 0.2, my + R * 0.3, mx - R * 0.26, my - R * 0.08); ctx.closePath(); ctx.fill();
    ctx.save(); ctx.clip(); ctx.fillStyle = '#e8708a'; ctx.beginPath(); ctx.ellipse(mx, my + R * 0.27, R * 0.16, R * 0.1, 0, 0, Math.PI * 2); ctx.fill(); ctx.restore();
    ctx.strokeStyle = OUT; ctx.lineWidth = R * 0.025; ctx.stroke();
  }
  if (E.mouth === 'smirk') { ctx.strokeStyle = OUT; ctx.lineWidth = R * 0.04; ctx.beginPath(); ctx.moveTo(mx - R * 0.15, my + R * 0.02); ctx.quadraticCurveTo(mx + R * 0.05, my + R * 0.07, mx + R * 0.18, my - R * 0.05); ctx.stroke(); }
  if (E.mouth === 'frown') { ctx.strokeStyle = OUT; ctx.lineWidth = R * 0.04; ctx.beginPath(); ctx.moveTo(mx - R * 0.14, my + R * 0.06); ctx.quadraticCurveTo(mx, my - R * 0.05, mx + R * 0.14, my + R * 0.06); ctx.stroke(); }
}

// ---------------- outfits ----------------
function toga(ctx, cx, top, bot, wt, wb, lw, stripe, seed) {
  bodyPath(ctx, cx, top, bot, wt, wb, wt * 0.18); ctx.fillStyle = PAL.toga; ctx.fill();
  ctx.save(); ctx.clip();
  const H = bot - top, Wd = wb;
  ctx.fillStyle = PAL.togaSh; ctx.globalAlpha = 0.6; ctx.beginPath(); ctx.moveTo(cx + Wd * 0.28, top); ctx.quadraticCurveTo(cx + Wd * 0.2, top + H * 0.6, cx + Wd * 0.34, bot); ctx.lineTo(cx + Wd, bot); ctx.lineTo(cx + Wd, top); ctx.fill(); ctx.globalAlpha = 1;
  ctx.lineCap = 'round';
  // U-shaped drapes hanging from the left shoulder to the right side (sinus folds)
  const drape = (y0, y1, depth, w) => {
    if (stripe) { ctx.strokeStyle = stripe; ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(cx - Wd * 0.42, y0); ctx.bezierCurveTo(cx - Wd * 0.3, y0 + depth, cx + Wd * 0.25, y1 + depth * 0.7, cx + Wd * 0.55, y1); ctx.stroke(); }
    ctx.strokeStyle = OUT; ctx.lineWidth = lw * 0.75; ctx.beginPath(); ctx.moveTo(cx - Wd * 0.42, y0 + w * 0.75); ctx.bezierCurveTo(cx - Wd * 0.3, y0 + depth + w * 0.75, cx + Wd * 0.25, y1 + depth * 0.7 + w * 0.75, cx + Wd * 0.55, y1 + w * 0.75); ctx.stroke();
  };
  drape(top + H * 0.12, top + H * 0.06, H * 0.3, H * 0.085);
  drape(top + H * 0.34, top + H * 0.3, H * 0.3, H * 0.075);
  // vertical edge of the toga falling down the left side
  if (stripe) { ctx.strokeStyle = stripe; ctx.lineWidth = H * 0.07; ctx.beginPath(); ctx.moveTo(cx - Wd * 0.34, top); ctx.quadraticCurveTo(cx - Wd * 0.4, top + H * 0.5, cx - Wd * 0.33, bot); ctx.stroke(); }
  ctx.strokeStyle = OUT; ctx.lineWidth = lw * 0.75; ctx.beginPath(); ctx.moveTo(cx - Wd * 0.24, top + H * 0.02); ctx.quadraticCurveTo(cx - Wd * 0.3, top + H * 0.5, cx - Wd * 0.23, bot - H * 0.1); ctx.stroke();
  // a couple of fold lines in the lower body
  ctx.beginPath(); ctx.moveTo(cx + Wd * 0.05, top + H * 0.62); ctx.quadraticCurveTo(cx + Wd * 0.1, top + H * 0.75, cx + Wd * 0.06, bot - H * 0.12); ctx.stroke();
  // hem
  ctx.fillStyle = '#ffffff'; ctx.fillRect(cx - Wd, bot - H * 0.09, Wd * 2, H * 0.09);
  ctx.strokeStyle = OUT; ctx.lineWidth = lw * 0.7; ctx.beginPath();
  for (let i = 0; i <= 12; i++) { const x = cx - Wd / 2 + (i / 12) * Wd, y = bot - H * 0.09 + Math.sin(i * 1.9 + seed) * H * 0.01; i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); } ctx.stroke();
  ctx.restore();
  bodyPath(ctx, cx, top, bot, wt, wb, wt * 0.18); ctx.strokeStyle = OUT; ctx.lineWidth = lw; ctx.stroke();
}
function tunic(ctx, cx, top, bot, wt, wb, lw, col, colSh, belt) {
  bodyPath(ctx, cx, top, bot, wt, wb, wt * 0.18); ctx.fillStyle = col; ctx.fill();
  ctx.save(); ctx.clip(); const H = bot - top;
  ctx.fillStyle = colSh; ctx.globalAlpha = 0.6; ctx.fillRect(cx + wt * 0.15, top, wb, H); ctx.globalAlpha = 1;
  ctx.strokeStyle = 'rgba(0,0,0,0.45)'; ctx.lineWidth = lw * 0.6;
  for (const f of [-0.22, 0.05, 0.28]) { ctx.beginPath(); ctx.moveTo(cx + wt * f, top + H * 0.55); ctx.lineTo(cx + wb * f * 1.1, bot - H * 0.04); ctx.stroke(); }
  if (belt) { ctx.fillStyle = belt; ctx.fillRect(cx - wb, top + H * 0.46, wb * 2, H * 0.07); ctx.strokeStyle = OUT; ctx.lineWidth = lw * 0.6; ctx.strokeRect(cx - wb, top + H * 0.46, wb * 2, H * 0.07); }
  ctx.restore();
  bodyPath(ctx, cx, top, bot, wt, wb, wt * 0.18); ctx.strokeStyle = OUT; ctx.lineWidth = lw; ctx.stroke();
}
function legionary(ctx, cx, top, bot, wt, wb, lw) {
  tunic(ctx, cx, top, bot, wt, wb, lw, PAL.red, PAL.redSh, null);
  const H = bot - top;
  ctx.save(); bodyPath(ctx, cx, top, bot, wt, wb, wt * 0.18); ctx.clip();
  // segmented iron armour bands
  for (let i = 0; i < 4; i++) { const y = top + H * (0.06 + i * 0.12);
    ctx.fillStyle = i % 2 ? '#a9b0b7' : PAL.iron; ctx.fillRect(cx - wt, y, wt * 2, H * 0.12);
    ctx.strokeStyle = OUT; ctx.lineWidth = lw * 0.55; ctx.beginPath(); ctx.moveTo(cx - wt, y); ctx.lineTo(cx + wt, y); ctx.stroke(); }
  ctx.fillStyle = '#c8cfd6'; ctx.globalAlpha = 0.5; ctx.fillRect(cx - wt * 0.45, top, wt * 0.18, H * 0.54); ctx.globalAlpha = 1;
  // belt + pteruges
  ctx.fillStyle = '#5a3a22'; ctx.fillRect(cx - wb, top + H * 0.54, wb * 2, H * 0.06);
  for (let i = -3; i <= 3; i++) { ctx.fillStyle = '#6b4a2e'; ctx.fillRect(cx + i * wb * 0.11 - wb * 0.03, top + H * 0.6, wb * 0.06, H * 0.2);
    ctx.fillStyle = PAL.bronze; ctx.beginPath(); ctx.arc(cx + i * wb * 0.11, top + H * 0.8, wb * 0.025, 0, Math.PI * 2); ctx.fill(); }
  ctx.restore();
  bodyPath(ctx, cx, top, bot, wt, wb, wt * 0.18); ctx.strokeStyle = OUT; ctx.lineWidth = lw; ctx.stroke();
}
function cloak(ctx, cx, top, bot, wt, wb, lw, col, sway) {
  ctx.fillStyle = col; ctx.strokeStyle = OUT; ctx.lineWidth = lw;
  ctx.beginPath(); ctx.moveTo(cx - wt * 0.52, top + (bot - top) * 0.02); ctx.quadraticCurveTo(cx - wb * 0.75 + sway, (top + bot) / 2, cx - wb * 0.62 + sway, bot);
  ctx.lineTo(cx + wb * 0.62 + sway, bot); ctx.quadraticCurveTo(cx + wb * 0.75 + sway, (top + bot) / 2, cx + wt * 0.52, top + (bot - top) * 0.02); ctx.closePath(); ctx.fill(); ctx.stroke();
}

// ---------------- arms (stick lines) ----------------
const POSES = {   // [elbow, hand] as multiples of arm length; x positive = outward from the body
  down: [[0.12, 0.5], [0.18, 0.95]], up: [[0.45, -0.4], [0.4, -0.95]], wave: [[0.6, -0.15], [0.7, -0.7]],
  point: [[0.75, 0.05], [1.35, -0.05]], hips: [[0.42, 0.32], [0.1, 0.58]], shrug: [[0.55, 0.2], [0.85, -0.15]],
  out: [[0.6, 0.3], [1.05, 0.4]], hold: [[0.3, 0.45], [0.55, 0.35]],
};
function arm(ctx, sx, sy, side, pose, L, lw, wob) {
  const P = Array.isArray(pose) ? pose : (POSES[pose] || POSES.down);
  ctx.strokeStyle = OUT; ctx.lineWidth = lw; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  ctx.beginPath(); ctx.moveTo(sx, sy);
  ctx.lineTo(sx + side * P[0][0] * L, sy + P[0][1] * L + wob);
  ctx.lineTo(sx + side * P[1][0] * L, sy + P[1][1] * L + wob * 1.6);
  ctx.stroke();
}

export function drawPerson(ctx, x, y, H, spec, t = 0) {
  const s = Object.assign({ outfit: 'toga', expr: 'neutral', arms: ['down', 'down'], hair: null, skin: SKIN }, spec);
  const lw = Math.max(1.2, H * 0.010), R = H * 0.255, bob = Math.sin(t * 2 + (s.seed || 0)) * H * 0.006;
  const hx = x + (s.lean || 0) * H * 0.05, hy = y - H + R + bob;
  const top = hy + R * 0.6, bot = y, wt = H * 0.38, wb = H * 0.42;
  // shadow
  ctx.fillStyle = 'rgba(0,0,0,0.18)'; ctx.beginPath(); ctx.ellipse(x, y, wb * 0.62, H * 0.03, 0, 0, Math.PI * 2); ctx.fill();
  if (s.cloak) cloak(ctx, x, top, bot - H * 0.02, wt, wb, lw, s.cloak, Math.sin(t * 1.5) * H * 0.01);
  // arms behind? (drawn after body so they read as sticks in front, like the genre)
  if (s.outfit === 'toga') toga(ctx, x, top, bot, wt, wb, lw, s.stripe ?? PAL.stripe, s.seed || 0);
  else if (s.outfit === 'legion') legionary(ctx, x, top, bot, wt, wb, lw);
  else tunic(ctx, x, top, bot, wt, wb, lw, s.color || '#c46a3a', s.colorSh || '#a5532a', s.belt || null);
  const L = H * 0.26, sy = top + H * 0.1, wob = Math.sin(t * 3 + (s.seed || 0)) * H * 0.004;
  arm(ctx, x - wt * 0.42, sy, -1, s.arms[0], L, lw * 1.15, wob);
  arm(ctx, x + wt * 0.42, sy, 1, s.arms[1], L, lw * 1.15, -wob);
  // head
  if (s.hairBack) { ctx.fillStyle = s.hairBack; ctx.strokeStyle = OUT; ctx.lineWidth = lw; ctx.beginPath(); ctx.ellipse(hx, hy + R * 0.25, R * 1.08, R * 1.15, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); }
  ctx.fillStyle = s.skin; ctx.beginPath(); ctx.arc(hx, hy, R, 0, Math.PI * 2); ctx.fill();
  ctx.save(); ctx.clip(); ctx.fillStyle = SKIN_SH; ctx.globalAlpha = 0.5; ctx.beginPath(); ctx.arc(hx + R * 0.35, hy + R * 0.2, R * 0.95, -0.4, 1.9); ctx.lineTo(hx + R, hy + R); ctx.fill(); ctx.restore(); ctx.globalAlpha = 1;
  if (s.hair === 'sides') { hairPatch(ctx, hx, hy, R, -1, s.hairCol || PAL.hairGrey, 3); hairPatch(ctx, hx, hy, R, 1, s.hairCol || PAL.hairGrey, 7); }
  if (s.hair === 'short') hairCap(ctx, hx, hy, R, s.hairCol || PAL.hairDark, s.fringe ?? 0.45, s.seed || 1);
  if (s.hair === 'bun') { hairCap(ctx, hx, hy, R, s.hairCol || PAL.hairDark, 0.5, 9); }
  if (s.wrinkles) { ctx.strokeStyle = 'rgba(0,0,0,0.18)'; ctx.lineWidth = R * 0.02; for (let i = 0; i < 2; i++) { ctx.beginPath(); ctx.moveTo(hx - R * 0.3, hy - R * (0.32 + i * 0.1)); ctx.quadraticCurveTo(hx, hy - R * (0.36 + i * 0.1), hx + R * 0.3, hy - R * (0.32 + i * 0.1)); ctx.stroke(); } }
  face(ctx, hx, hy, R, s.expr, s.look, s.beard);
  ctx.strokeStyle = OUT; ctx.lineWidth = lw; ctx.beginPath(); ctx.arc(hx, hy, R, 0, Math.PI * 2); ctx.stroke();
  if (s.bunTop) { ctx.fillStyle = s.hairCol || PAL.hairDark; ctx.beginPath(); ctx.arc(hx + R * 0.1, hy - R * 1.02, R * 0.3, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); }
  if (s.helmet === 'legion') helmetLegion(ctx, hx, hy, R, lw, s.crest ?? '#c0392b');
  if (s.wreath) wreath(ctx, hx, hy, R, lw);
}

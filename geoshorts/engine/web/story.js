// STORY engine — cartoon storytelling layer (16:9 story videos).
// Characters: original stick-figure cast in the style of the user's reference images (big white round head,
// very thick black outline, heavy brows + half-lidded eyes, black stick limbs with round ends, coloured tunic,
// beards / helmets / crowns / shields). Everything is drawn procedurally on Canvas2D in head units (D = 1).
// Backgrounds, lighting and grading live in storybg.js.

const TAU = Math.PI * 2;
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, k) => a + (b - a) * k;
const smooth = (k) => { k = clamp(k); return k * k * (3 - 2 * k); };
function rng(seed) { let s = seed >>> 0 || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }
const INK = '#141414';


// ---------------------------------------------------------------- hand-drawn primitives
// Shapes are sampled to point lists, displaced by smooth low-frequency noise (no perfect circles / straight
// edges) and outlined with a pressure-varying brush: thicker on the shadow side (lower right), thinner on the lit
// side, tapered ends on open strokes — like a vector brush in a hand-animated cartoon.
function wobbler(seed) {
  const r = rng(seed), ph = [r() * TAU, r() * TAU, r() * TAU], fq = [2 + Math.floor(r() * 2), 4 + Math.floor(r() * 3), 7 + Math.floor(r() * 3)];
  return (u) => 0.55 * Math.sin(fq[0] * u * TAU + ph[0]) + 0.3 * Math.sin(fq[1] * u * TAU + ph[1]) + 0.15 * Math.sin(fq[2] * u * TAU + ph[2]);
}
export function blobPts(cx, cy, rx, ry, seed, amp = 0.025, n = 64, egg = 0.04) {
  const w = wobbler(seed), pts = [];
  for (let i = 0; i < n; i++) {
    const u = i / n, a = u * TAU, sy = Math.sin(a);
    const k = 1 + amp * w(u) + egg * sy;          // egg: a little fuller at the bottom
    pts.push([cx + Math.cos(a) * rx * k, cy + sy * ry * k]);
  }
  return pts;
}
export function polyPts(corners, seed, amp = 0.012, per = 10, round = 0.35) {   // wobbly polygon with softly rounded corners
  const w = wobbler(seed), pts = [], n = corners.length;
  for (let i = 0; i < n; i++) {
    const a = corners[i], b = corners[(i + 1) % n];
    const len = Math.hypot(b[0] - a[0], b[1] - a[1]), nx = -(b[1] - a[1]) / (len || 1), ny = (b[0] - a[0]) / (len || 1);
    for (let j = 0; j < per; j++) {
      const k = j / per, bow = Math.sin(Math.PI * k) * amp * 1.4 * (0.5 + w((i + 0.37) / n));
      const d = amp * 0.6 * w((i + k) / n);
      pts.push([lerp(a[0], b[0], k) + nx * (bow + d), lerp(a[1], b[1], k) + ny * (bow + d)]);
    }
  }
  return chaikin(pts, round > 0 ? 2 : 0, true);
}
function chaikin(pts, it, closed) {
  for (let r = 0; r < it; r++) {
    const o = [], n = pts.length;
    for (let i = 0; i < (closed ? n : n - 1); i++) {
      const a = pts[i], b = pts[(i + 1) % n];
      o.push([0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]], [0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]]);
    }
    if (!closed) { o.unshift(pts[0]); o.push(pts[n - 1]); }
    pts = o;
  }
  return pts;
}
export function ptsPath(pts, closed = true) { const p = new Path2D(); pts.forEach((q, i) => (i ? p.lineTo(q[0], q[1]) : p.moveTo(q[0], q[1]))); if (closed) p.closePath(); return p; }
// pressure brush along a polyline. light = direction the light comes from (thin side).
export function inkLine(ctx, pts, w, { closed = true, taper = 0, color = INK, light = [-0.6, -0.8], vary = 0.45 } = {}) {
  const n = pts.length; if (n < 2) return;
  ctx.save(); ctx.fillStyle = color;
  const L = [], R = [];
  for (let i = 0; i < n; i++) {
    const a = pts[closed ? (i - 1 + n) % n : Math.max(0, i - 1)], b = pts[closed ? (i + 1) % n : Math.min(n - 1, i + 1)];
    let tx = b[0] - a[0], ty = b[1] - a[1]; const tl = Math.hypot(tx, ty) || 1; tx /= tl; ty /= tl;
    const nx = -ty, ny = tx;
    // outward normal facing away from the light = shadow side -> thicker
    const shade = 0.5 - 0.5 * (nx * light[0] + ny * light[1]);
    let k = 1 - vary / 2 + vary * shade;
    if (!closed && taper) { const u = i / (n - 1); k *= Math.min(1, (0.25 + u * 3) * (taper > 1 ? 1 : 1), (0.25 + (1 - u) * 3)); }
    const hw = (w * k) / 2;
    L.push([pts[i][0] + nx * hw, pts[i][1] + ny * hw]); R.push([pts[i][0] - nx * hw, pts[i][1] - ny * hw]);
  }
  const p = new Path2D();
  if (closed) { L.forEach((q, i) => (i ? p.lineTo(q[0], q[1]) : p.moveTo(q[0], q[1]))); p.closePath(); R.slice().reverse().forEach((q, i) => (i ? p.lineTo(q[0], q[1]) : p.moveTo(q[0], q[1]))); p.closePath(); ctx.fill(p, 'evenodd'); }
  else { L.forEach((q, i) => (i ? p.lineTo(q[0], q[1]) : p.moveTo(q[0], q[1]))); R.slice().reverse().forEach((q) => p.lineTo(q[0], q[1])); p.closePath(); ctx.fill(p);
    for (const e of [pts[0], pts[n - 1]]) { ctx.beginPath(); ctx.arc(e[0], e[1], w * (taper ? 0.2 : 0.5), 0, TAU); ctx.fill(); } }
  ctx.restore();
}
// tapered, slightly bowed limb from a to b (via optional elbow c)
export function limbPts(a, b, bow, seed) {
  const w = wobbler(seed), pts = [], n = 14;
  const nx = -(b[1] - a[1]), ny = b[0] - a[0], l = Math.hypot(nx, ny) || 1;
  for (let i = 0; i <= n; i++) { const k = i / n, o = Math.sin(Math.PI * k) * bow + 0.006 * w(k); pts.push([lerp(a[0], b[0], k) + nx / l * o, lerp(a[1], b[1], k) + ny / l * o]); }
  return pts;
}
export function fillInk(ctx, pts, fill, w, opts = {}) { const p = ptsPath(pts); if (fill) { ctx.fillStyle = fill; ctx.fill(p); } if (w) inkLine(ctx, pts, w, opts); return p; }

// ---------------------------------------------------------------- expressions
// brow: [inner y-offset, outer y-offset, tilt] ; lid: 0 open .. 1 closed ; mouth shape ; pupil look
export const EXPR = {
  // eyes: 'one' = far brow dash + near round eye (flat lid top, lower-lid crease) — the reference's default deadpan face
  //       'two' = both round eyes ; 'angry' = two black wedges under a V of brows ; 'closed' = two little arcs ; 'squint' = >_<
  // lid: 0 open .. 1 shut (flat cut from the top) ; tilt: brow angle (+ = angry inner-down) ; mouth: blob shapes
  neutral:   { eyes: 'one', lid: 0.30, tilt: 0.00, mouth: 'none' },
  bored:     { eyes: 'one', lid: 0.48, tilt: -0.05, mouth: 'none' },
  annoyed:   { eyes: 'one', lid: 0.45, tilt: 0.18, mouth: 'flat' },
  angry:     { eyes: 'angry', lid: 0.30, tilt: 0.45, mouth: 'none' },
  furious:   { eyes: 'angry', lid: 0.20, tilt: 0.6, mouth: 'shout' },
  happy:     { eyes: 'closed', lid: 0, tilt: -0.15, mouth: 'smile' },
  smug:      { eyes: 'one', lid: 0.58, tilt: 0.12, mouth: 'smirk' },
  sad:       { eyes: 'two', lid: 0.35, tilt: -0.4, mouth: 'frown' },
  worried:   { eyes: 'two', lid: 0.05, tilt: -0.35, mouth: 'wavy', sweat: true },
  shocked:   { eyes: 'two', lid: 0.00, tilt: -0.2, mouth: 'O', big: 1.12 },
  confused:  { eyes: 'one', lid: 0.15, tilt: -0.3, mouth: 'wavy' },
  sleepy:    { eyes: 'one', lid: 0.75, tilt: -0.05, mouth: 'none' },
  shouting:  { eyes: 'angry', lid: 0.15, tilt: 0.5, mouth: 'shout' },
  laughing:  { eyes: 'squint', lid: 1, tilt: -0.1, mouth: 'laugh' },
};

// ---------------------------------------------------------------- props
function pathRound(ctx, x, y, w, h, r) { ctx.beginPath(); ctx.roundRect(x, y, w, h, r); }

function drawSword(ctx, len, lw) {   // along +x from the grip
  ctx.lineJoin = 'round';
  // grip + pommel
  ctx.fillStyle = '#5a3a22'; pathRound(ctx, -0.16, -0.035, 0.2, 0.07, 0.03); ctx.fill(); ctx.lineWidth = lw * 0.6; ctx.strokeStyle = INK; ctx.stroke();
  ctx.beginPath(); ctx.arc(-0.18, 0, 0.045, 0, TAU); ctx.fillStyle = '#c9a24a'; ctx.fill(); ctx.stroke();
  // crossguard
  ctx.fillStyle = '#8b8f96'; pathRound(ctx, 0.03, -0.13, 0.06, 0.26, 0.02); ctx.fill(); ctx.stroke();
  // blade
  const g = ctx.createLinearGradient(0, -0.05, 0, 0.05); g.addColorStop(0, '#e8ecf0'); g.addColorStop(0.5, '#b9c0c8'); g.addColorStop(1, '#7d868f');
  ctx.beginPath(); ctx.moveTo(0.09, -0.05); ctx.lineTo(len - 0.12, -0.05); ctx.lineTo(len, 0); ctx.lineTo(len - 0.12, 0.05); ctx.lineTo(0.09, 0.05); ctx.closePath();
  ctx.fillStyle = g; ctx.fill(); ctx.lineWidth = lw * 0.7; ctx.stroke();
  ctx.beginPath(); ctx.moveTo(0.12, 0); ctx.lineTo(len - 0.16, 0); ctx.lineWidth = lw * 0.25; ctx.strokeStyle = 'rgba(20,20,20,0.55)'; ctx.stroke();
}
function drawSpear(ctx, len, lw) {
  ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(-len * 0.35, 0); ctx.lineTo(len * 0.65, 0); ctx.lineWidth = lw * 1.25; ctx.strokeStyle = INK; ctx.stroke();
  ctx.lineWidth = lw * 0.55; ctx.strokeStyle = '#7a5433'; ctx.stroke();
  ctx.beginPath(); ctx.moveTo(len * 0.62, -0.07); ctx.lineTo(len * 0.82, 0); ctx.lineTo(len * 0.62, 0.07); ctx.lineTo(len * 0.66, 0); ctx.closePath();
  ctx.fillStyle = '#b9c0c8'; ctx.fill(); ctx.lineWidth = lw * 0.6; ctx.strokeStyle = INK; ctx.stroke();
}
function drawAxe(ctx, len, lw) {
  ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(-0.1, 0); ctx.lineTo(len, 0); ctx.lineWidth = lw * 1.25; ctx.strokeStyle = INK; ctx.stroke();
  ctx.lineWidth = lw * 0.55; ctx.strokeStyle = '#7a5433'; ctx.stroke();
  ctx.beginPath(); ctx.moveTo(len - 0.08, -0.02); ctx.quadraticCurveTo(len + 0.02, -0.22, len + 0.12, -0.24); ctx.quadraticCurveTo(len + 0.05, -0.05, len + 0.1, 0.12);
  ctx.quadraticCurveTo(len, 0.06, len - 0.08, 0.04); ctx.closePath(); ctx.fillStyle = '#aab1b9'; ctx.fill(); ctx.lineWidth = lw * 0.6; ctx.strokeStyle = INK; ctx.stroke();
}
function drawRoundShield(ctx, r, lw, c1 = '#8d6670', c2 = '#cfc8c2') {
  ctx.save(); ctx.beginPath(); ctx.arc(0, 0, r, 0, TAU); ctx.clip();
  ctx.fillStyle = c2; ctx.fillRect(-r, -r, 2 * r, 2 * r); ctx.fillStyle = c1; ctx.fillRect(-r, -r, r, r); ctx.fillRect(0, 0, r, r);
  const g = ctx.createRadialGradient(-r * 0.3, -r * 0.4, r * 0.1, 0, 0, r * 1.1); g.addColorStop(0, 'rgba(255,255,255,0.18)'); g.addColorStop(1, 'rgba(0,0,0,0.22)');
  ctx.fillStyle = g; ctx.fillRect(-r, -r, 2 * r, 2 * r); ctx.restore();
  inkLine(ctx, blobPts(0, 0, r, r, 991, 0.02, 60, 0), lw);
  const bo = blobPts(0, 0, r * 0.18, r * 0.17, 993, 0.05, 24, 0); ctx.fillStyle = '#9a9ea4'; ctx.fill(ptsPath(bo)); inkLine(ctx, bo, lw * 0.6);
}
function drawKiteShield(ctx, s, lw) {
  ctx.beginPath(); ctx.moveTo(-0.32 * s, -0.42 * s); ctx.quadraticCurveTo(0, -0.52 * s, 0.32 * s, -0.42 * s); ctx.quadraticCurveTo(0.34 * s, 0.15 * s, 0, 0.62 * s);
  ctx.quadraticCurveTo(-0.34 * s, 0.15 * s, -0.32 * s, -0.42 * s); ctx.closePath();
  const g = ctx.createLinearGradient(-0.3 * s, -0.4 * s, 0.3 * s, 0.5 * s); g.addColorStop(0, '#f6ead2'); g.addColorStop(1, '#d9c7a3'); ctx.fillStyle = g; ctx.fill();
  ctx.save(); ctx.clip(); ctx.fillStyle = '#c8473b'; ctx.fillRect(-0.045 * s, -0.6 * s, 0.09 * s, 1.3 * s); ctx.fillRect(-0.4 * s, -0.12 * s, 0.8 * s, 0.09 * s); ctx.restore();
  ctx.beginPath(); ctx.arc(0, -0.075 * s, 0.07 * s, 0, TAU); ctx.fillStyle = '#e1b54a'; ctx.fill();
  ctx.beginPath(); ctx.moveTo(-0.32 * s, -0.42 * s); ctx.quadraticCurveTo(0, -0.52 * s, 0.32 * s, -0.42 * s); ctx.quadraticCurveTo(0.34 * s, 0.15 * s, 0, 0.62 * s);
  ctx.quadraticCurveTo(-0.34 * s, 0.15 * s, -0.32 * s, -0.42 * s); ctx.closePath(); ctx.lineWidth = lw; ctx.strokeStyle = INK; ctx.lineJoin = 'round'; ctx.stroke();
}
function drawScroll(ctx, lw) {
  ctx.fillStyle = '#efe0b8'; pathRound(ctx, -0.02, -0.16, 0.34, 0.32, 0.03); ctx.fill(); ctx.lineWidth = lw * 0.6; ctx.strokeStyle = INK; ctx.stroke();
  for (const x of [-0.04, 0.34]) { pathRound(ctx, x - 0.035, -0.2, 0.07, 0.4, 0.035); ctx.fillStyle = '#c9a77a'; ctx.fill(); ctx.stroke(); }
  ctx.lineWidth = lw * 0.2; ctx.strokeStyle = 'rgba(60,40,20,0.6)';
  for (let i = 0; i < 4; i++) { ctx.beginPath(); ctx.moveTo(0.05, -0.08 + i * 0.055); ctx.lineTo(0.26 - (i % 2) * 0.05, -0.08 + i * 0.055); ctx.stroke(); }
}
function drawTorch(ctx, lw, t) {
  ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0.5, 0); ctx.lineWidth = lw * 1.2; ctx.strokeStyle = INK; ctx.stroke(); ctx.lineWidth = lw * 0.55; ctx.strokeStyle = '#6b4a2c'; ctx.stroke();
  const f = 0.04 * Math.sin(t * 23) + 0.03 * Math.sin(t * 37);
  ctx.save(); ctx.translate(0.56, 0); ctx.rotate(-Math.PI / 2);
  const g = ctx.createRadialGradient(0, 0.05, 0.01, 0, 0.08, 0.3); g.addColorStop(0, '#fff6c0'); g.addColorStop(0.4, '#ffb52e'); g.addColorStop(1, 'rgba(255,90,20,0)');
  ctx.beginPath(); ctx.moveTo(-0.09, 0); ctx.quadraticCurveTo(-0.12, 0.18 + f, 0, 0.32 + f * 2); ctx.quadraticCurveTo(0.12, 0.18 - f, 0.09, 0); ctx.closePath(); ctx.fillStyle = g; ctx.fill();
  ctx.restore();
}
export const PROPS = { sword: drawSword, spear: drawSpear, axe: drawAxe, scroll: drawScroll, torch: drawTorch };

// ---------------------------------------------------------------- the character
// opts: {x, y (feet, px), size (head diameter px), facing 1|-1, skin, tunic:{color, trim, pattern:'mail'|'plain'|'robe', belt},
//        cape, beard:{style:'full'|'curly'|'short'|'goatee'|null, color}, mustache, hair:{style:'sides'|'long'|'bun'|'curly'|null, color},
//        hat:'nasal'|'soldier'|'horned'|'crown'|'hood'|'laurel'|'headband'|null, hatColor,
//        props:{R:'sword'|..., L:'shield-round'|'shield-kite'|...}, expr track [[t, name]], talk [[t0,t1]], pose track [[t, pose]],
//        moves [{t0,t1,x,y}], look track}
export const POSES = {   // shoulder angle (rad, 0 = straight down, + forward) and elbow bend per arm; legs spread
  idle:    { R: [0.18, 0.15], L: [-0.18, -0.15], legs: 0.10 },
  hips:    { R: [0.95, -2.2], L: [-0.95, 2.2], legs: 0.12 },
  raise:   { R: [2.75, 0.2], L: [-0.2, -0.1], legs: 0.12 },      // weapon raised high (R)
  point:   { R: [1.55, 0.0], L: [-0.2, -0.15], legs: 0.10 },
  shrug:   { R: [0.9, 1.6], L: [-0.9, -1.6], legs: 0.10 },
  cheer:   { R: [2.6, 0.3], L: [-2.6, -0.3], legs: 0.16 },
  guard:   { R: [0.7, 0.9], L: [-0.65, -1.1], legs: 0.2 },        // shield up (L), weapon ready (R)
  hold:    { R: [0.55, 1.2], L: [-0.55, -1.2], legs: 0.10 },
  facepalm:{ R: [2.2, 2.4], L: [-0.2, -0.15], legs: 0.10 },
  think:   { R: [1.2, 2.5], L: [-0.6, -1.6], legs: 0.10 },
};

export class Character {
  constructor(o) {
    Object.assign(this, { x: 0, y: 0, size: 200, facing: 1, skin: '#ffffff', tunic: { color: '#6e6a64', trim: null, pattern: 'plain', belt: '#6b4a2c' },
      cape: null, beard: null, mustache: null, hair: null, hat: null, props: {}, expr: [[0, 'neutral']], talk: [], pose: [[0, 'idle']],
      moves: [], look: [[0, [0, 0]]], seed: 1, t0: -1e9, t1: 1e9, blinkEvery: 3.6, shade: true }, o);
    this.r = rng(this.seed * 7919);
    this.asym = [this.r(), this.r(), this.r(), this.r(), this.r(), this.r()];
    this.blinks = []; let bt = this.r() * 2; for (let i = 0; i < 200; i++) { this.blinks.push(bt); bt += this.blinkEvery * (0.6 + 0.8 * this.r()); }
  }
  track(tr, t) { let v = tr[0][1], tv = tr[0][0], prev = v; for (const [tt, n] of tr) if (t >= tt) { prev = v; v = n; tv = tt; } return [v, tv, prev]; }
  pos(t) {
    let x = this.x, y = this.y, walk = 0;
    for (const m of this.moves) {
      if (t >= m.t1) { x = m.x ?? x; y = m.y ?? y; }
      else if (t > m.t0) { const k = smooth((t - m.t0) / (m.t1 - m.t0)); x = lerp(x, m.x ?? x, k); y = lerp(y, m.y ?? y, k); walk = (t - m.t0) * (m.speed || 9); break; }
    }
    return [x, y, walk];
  }
  draw(ctx, t, o = {}) {
    if (t < this.t0 || t > this.t1) return;
    const [x, y, walk] = this.pos(t);
    const D = this.size, lw = 0.065;
    const [en, et, eprev] = this.track(this.expr, t), E0 = EXPR[eprev] || EXPR.neutral, E1 = EXPR[en] || EXPR.neutral, ek = smooth((t - et) / 0.18);
    const [pn, pt, pprev] = this.track(this.pose, t), P0 = POSES[pprev] || POSES.idle, P1 = POSES[pn] || POSES.idle, pk = smooth((t - pt) / 0.28);
    const talking = this.talk.some(([a, b]) => t >= a && t <= b);
    const breathe = Math.sin(t * 2.1 + this.seed) * 0.012;
    ctx.save(); ctx.translate(x, y); ctx.scale(D * this.facing, D); ctx.rotate((this.asym[5] - 0.5) * 0.05);
    ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    // soft contact shadow
    ctx.save(); ctx.scale(1, 0.18); ctx.beginPath(); ctx.arc(0, 0, 0.62, 0, TAU); ctx.fillStyle = 'rgba(0,0,0,0.28)'; ctx.filter = `blur(${(D * 0.03).toFixed(1)}px)`; ctx.fill(); ctx.restore();
    const legL = 0.78, torsoH = 0.86 * (1 + breathe), torsoW = 0.62, headR = 0.5;
    const hipY = -legL, shY = hipY - torsoH, headY = shY - headR * 0.78;
    const P = { R: [lerp(P0.R[0], P1.R[0], pk), lerp(P0.R[1], P1.R[1], pk)], L: [lerp(P0.L[0], P1.L[0], pk), lerp(P0.L[1], P1.L[1], pk)], legs: lerp(P0.legs, P1.legs, pk) };
    // ---- cape (behind)
    if (this.cape) {
      ctx.beginPath(); ctx.moveTo(-torsoW * 0.62, shY + 0.05); ctx.quadraticCurveTo(-torsoW * 0.85, hipY + 0.2, -torsoW * 0.75, hipY + 0.45);
      ctx.lineTo(torsoW * 0.75, hipY + 0.45); ctx.quadraticCurveTo(torsoW * 0.85, hipY + 0.2, torsoW * 0.62, shY + 0.05); ctx.closePath();
      ctx.fillStyle = this.cape; ctx.fill(); ctx.lineWidth = lw; ctx.strokeStyle = INK; ctx.stroke();
    }
    // ---- back arm
    this.arm(ctx, 'L', P.L, torsoW, shY, lw, t, -1);
    // ---- legs
    const sw = walk ? Math.sin(walk) * 0.38 : 0;
    for (const [s, ph] of [[-1, 1], [1, -1]]) {
      const ang = s * P.legs + ph * sw;
      const hx = s * torsoW * 0.22;
      const fx = hx + Math.sin(ang) * legL, fy = hipY + Math.cos(ang) * legL;
      const lp = limbPts([hx, hipY - 0.05], [fx, fy - 0.03], 0.012 * s * (this.asym[2] - 0.5) * 2, this.seed * 13 + s);
      this.limb(ctx, lp, 0.135, 0.11);
      ctx.fillStyle = INK; ctx.fill(ptsPath(blobPts(fx + 0.035, fy - 0.035, 0.095, 0.052, this.seed * 17 + s, 0.08, 24, 0)));
    }
    // ---- torso / tunic
    const tu = this.tunic;
    const rob = tu.pattern === 'robe', sk = (this.asym[0] - 0.5) * 0.05;
    const tPts = polyPts([[-torsoW / 2 + sk, shY + 0.02], [torsoW / 2 + sk, shY - 0.01], [torsoW / 2 + (rob ? 0.08 : 0.035), hipY + (rob ? 0.32 : 0.06)], [-torsoW / 2 - (rob ? 0.08 : 0.04), hipY + (rob ? 0.33 : 0.07)]], this.seed * 3 + 1, 0.014, 12);
    const tPath = ptsPath(tPts);
    const torso = () => { ctx.beginPath(); ctx.rect(-5, -5, 10, 10); };   // (kept for older call sites)
    ctx.fillStyle = tu.color; ctx.fill(tPath);
    ctx.save(); ctx.clip(tPath);
    if (tu.pattern === 'mail') {      // chainmail rings
      ctx.lineWidth = 0.018; ctx.strokeStyle = 'rgba(20,20,20,0.75)';
      for (let yy = shY + 0.04; yy < hipY + 0.1; yy += 0.065) for (let xx = -torsoW / 2 - 0.05 + ((Math.round((yy - shY) / 0.065) % 2) * 0.04); xx < torsoW / 2 + 0.05; xx += 0.08) {
        const jr = Math.sin(xx * 91 + yy * 57) * 0.006; ctx.beginPath(); ctx.arc(xx + jr, yy - jr, 0.03 + jr * 0.5, (0.08 + jr * 3) * Math.PI, (0.92 - jr * 3) * Math.PI); ctx.stroke(); }
    }
    if (tu.trim) { ctx.fillStyle = tu.trim; ctx.fill(ptsPath(polyPts([[-0.035, shY - 0.1], [0.03, shY - 0.1], [0.04, hipY + 0.5], [-0.028, hipY + 0.5]], this.seed + 41, 0.008, 8)));
      const ty = hipY - 0.02 + (rob ? 0.26 : 0); ctx.fill(ptsPath(polyPts([[-0.8, ty], [0.8, ty - 0.01], [0.8, ty + 0.06], [-0.8, ty + 0.065]], this.seed + 43, 0.008, 10))); }
    if (tu.belt) { const by = hipY - 0.2 + sk * 0.3; const bp = polyPts([[-0.8, by + 0.01], [0.8, by - 0.015], [0.8, by + 0.07], [-0.8, by + 0.085]], this.seed + 47, 0.01, 10); ctx.fillStyle = tu.belt; ctx.fill(ptsPath(bp));
      const kp = polyPts([[-0.055, by - 0.015], [0.05, by - 0.02], [0.055, by + 0.09], [-0.05, by + 0.095]], this.seed + 49, 0.01, 4); ctx.fillStyle = '#d6b24c'; ctx.fill(ptsPath(kp)); inkLine(ctx, kp, 0.018); }
    if (tu.sash) { ctx.fillStyle = tu.sash; ctx.beginPath(); ctx.moveTo(-torsoW / 2, shY + 0.05); ctx.lineTo(-torsoW / 2 + 0.14, shY); ctx.lineTo(torsoW / 2, hipY - 0.1); ctx.lineTo(torsoW / 2 - 0.12, hipY - 0.02); ctx.closePath(); ctx.fill(); }
    // cel shading: darker side away from the key light + soft rim
    const g = ctx.createLinearGradient(-torsoW / 2, 0, torsoW / 2, 0); g.addColorStop(0, 'rgba(255,255,255,0.10)'); g.addColorStop(0.55, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,0.30)');
    ctx.fillStyle = g; ctx.fillRect(-1, shY, 2, 2); ctx.restore();
    inkLine(ctx, tPts, lw * 1.05);
    const raisedR = P.R[0] > 1.7 || P.R[0] + P.R[1] > 2.4;
    if (!raisedR) this.arm(ctx, 'R', P.R, torsoW, shY, lw, t, 1);
    // ---- head
    ctx.save(); ctx.translate(0, headY + breathe * 0.3);
    const tilt = this.headTilt ? this.headTilt(t) : 0; ctx.rotate(tilt);
    // long hair behind
    if (this.hair && this.hair.style === 'long') {
      ctx.beginPath(); ctx.ellipse(0, 0.12, headR * 1.12, headR * 1.08, 0, 0, TAU); ctx.fillStyle = this.hair.color; ctx.fill(); ctx.lineWidth = lw; ctx.strokeStyle = INK; ctx.stroke();
    }
    // head disc
    const hPts = blobPts(0, 0, headR * (1 + (this.asym[1] - 0.5) * 0.05), headR * 0.96, this.seed * 7 + 3, 0.022, 72, 0.035);
    const hPath = ptsPath(hPts);
    ctx.fillStyle = this.skin; ctx.fill(hPath);
    ctx.save(); ctx.clip(hPath);
    const hg = ctx.createRadialGradient(-0.12, -0.2, 0.05, 0.05, 0.05, 0.62); hg.addColorStop(0, 'rgba(255,255,255,0)'); hg.addColorStop(0.7, 'rgba(0,0,0,0.03)'); hg.addColorStop(1, 'rgba(40,50,70,0.22)');
    ctx.fillStyle = hg; ctx.fillRect(-1, -1, 2, 2); ctx.restore();
    inkLine(ctx, hPts, lw * 1.15, { vary: 0.6 });
    // face (reference grammar: small features clustered toward the facing side, lots of white head)
    const lookT = this.track(this.look, t)[0];
    const blink = this.blinks.some((b) => t >= b && t < b + 0.12);
    const E = ek < 0.5 ? E0 : E1;
    const lid = blink ? 1 : lerp(E0.lid, E1.lid, ek), btl = lerp(E0.tilt, E1.tilt, ek), big = lerp(E0.big || 1, E1.big || 1, ek);
    const fx = 0.1 + (this.asym[3] - 0.5) * 0.03, fy = -0.09;         // face centre (3/4 view)
    const wf = wobbler(this.seed * 19 + 7);
    const brow = (cx, cy, len, ang, thick) => {   // short lumpy dash
      const pts = []; for (let i = 0; i <= 10; i++) { const k = i / 10 - 0.5; pts.push([cx + Math.cos(ang) * k * len, cy + Math.sin(ang) * k * len + Math.sin((k + 0.5) * Math.PI) * -0.008]); }
      this.limb(ctx, pts, thick * (0.95 + 0.1 * wf(0.2)), thick * (0.8 + 0.1 * wf(0.7)));
    };
    const eye = (cx, cy, r, lidK, crease) => {     // round black eye, flat lid cut, optional lower crease
      const pts = blobPts(cx, cy, r, r * 1.05, this.seed * 23 + Math.round(cx * 100), 0.05, 28, 0);
      ctx.save(); ctx.beginPath(); ctx.rect(cx - r * 2, cy - r * 1.1 + 2.1 * r * lidK, r * 4, r * 4); ctx.clip();
      ctx.fillStyle = INK; ctx.fill(ptsPath(pts)); ctx.restore();
      if (lidK > 0.04) inkLine(ctx, [[cx - r * 1.05, cy - r * 1.1 + 2.1 * r * lidK + 0.004], [cx, cy - r * 1.1 + 2.1 * r * lidK - 0.004], [cx + r * 1.05, cy - r * 1.1 + 2.1 * r * lidK + 0.002]], 0.028, { closed: false, taper: 1 });
      if (crease) inkLine(ctx, [[cx - r * 0.55, cy + r * 1.35], [cx, cy + r * 1.55], [cx + r * 0.55, cy + r * 1.38]], 0.022, { closed: false, taper: 1 });
    };
    const lx = lookT[0] * 0.025, ly = lookT[1] * 0.02;
    if (E.eyes === 'one') {
      brow(fx - 0.2, fy - 0.02 - btl * 0.03, 0.2, -btl * 0.6 + (this.asym[4] - 0.5) * 0.2, 0.085);          // far side: only the brow
      eye(fx + 0.04 + lx, fy + ly, 0.082 * big, lid, true);
      if (Math.abs(btl) > 0.1) brow(fx + 0.06, fy - 0.13 - Math.max(0, -btl) * 0.03, 0.16, btl * 0.6, 0.07);
    } else if (E.eyes === 'two') {
      for (const [s, rr] of [[-1, 0.072], [1, 0.08]]) {
        const ex = fx + (s < 0 ? -0.16 : 0.05) + lx, ey = fy + ly;
        eye(ex, ey, rr * big, lid, false);
        brow(ex, ey - 0.14 - (btl < 0 ? 0.03 : 0), 0.15, s * btl * 0.7, 0.065);
      }
    } else if (E.eyes === 'angry') {
      for (const s of [-1, 1]) {
        const ex = fx + (s < 0 ? -0.14 : 0.05), ey = fy + 0.01;
        // wedge: black blob whose top edge slopes down toward the nose
        const w = [[ex - 0.07, ey - 0.03 + (s > 0 ? 0.035 : -0.01)], [ex + 0.07, ey - 0.03 + (s < 0 ? 0.035 : -0.01)], [ex + 0.055, ey + 0.05], [ex - 0.055, ey + 0.05]];
        ctx.fillStyle = INK; ctx.fill(ptsPath(polyPts(w, this.seed * 29 + s, 0.006, 4)));
        brow(ex + s * -0.005, ey - 0.08, 0.19, s * -btl * 0.75, 0.085);
      }
    } else if (E.eyes === 'closed') {
      for (const s of [-1, 1]) { const ex = fx + (s < 0 ? -0.15 : 0.05); inkLine(ctx, [[ex - 0.06, fy + 0.01], [ex, fy - 0.035], [ex + 0.06, fy + 0.01]], 0.035, { closed: false, taper: 1 }); }
    } else if (E.eyes === 'squint') {
      for (const s of [-1, 1]) { const ex = fx + (s < 0 ? -0.15 : 0.05); inkLine(ctx, [[ex - 0.06 * s, fy - 0.04], [ex + 0.05 * s, fy], [ex - 0.06 * s, fy + 0.04]], 0.035, { closed: false, taper: 1 }); }
    }
    if (E.sweat && ek > 0.5) { const sp = [[0.42, -0.3], [0.46, -0.18], [0.41, -0.14], [0.37, -0.18]]; ctx.fillStyle = '#9fd8ff'; ctx.fill(ptsPath(chaikin(sp, 2, true))); inkLine(ctx, chaikin(sp, 2, true), 0.02); }
    const faceX = fx;
    // nose: small black bump, only when there is no moustache/beard covering it
    if (this.nose !== false && !this.beard && !this.mustache) { ctx.fillStyle = INK; ctx.fill(ptsPath(blobPts(fx + 0.0, fy + 0.13, 0.04, 0.045, this.seed + 3, 0.08, 16, 0))); }
    // beard (drawn before mouth so the mouth sits on top)
    if (this.beard) this.drawBeard(ctx, faceX, lw);
    if (this.mustache) this.drawMustache(ctx, faceX, lw);
    // mouth
    const mouth = talking ? (Math.sin(t * 22) + Math.sin(t * 13.7) > 0.2 ? 'talkO' : 'talkM') : E.mouth;
    if (mouth !== 'none') this.drawMouth(ctx, mouth, faceX - 0.02, this.beard ? 0.3 : 0.25);
    // hair on top / sides
    if (this.hair) this.drawHair(ctx, lw);
    // headgear
    if (this.hat) this.drawHat(ctx, lw, t);
    ctx.restore();
    // ---- raised front arm (+ prop) goes over the head
    if (raisedR) this.arm(ctx, 'R', P.R, torsoW, shY, lw, t, 1);
    ctx.restore();
  }
  shadeFill(ctx, f, a) { ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = '#000'; ctx.globalCompositeOperation = 'source-atop'; f(); ctx.restore(); }
  arm(ctx, side, [sh, el], torsoW, shY, lw, t, front) {
    const sx = (side === 'R' ? 1 : -1) * torsoW * 0.44, sy = shY + 0.1;
    const up = 0.4, fo = 0.38;
    const a1 = sh * (side === 'R' ? 1 : 1);
    const ex = sx + Math.sin(a1) * up, ey = sy + Math.cos(a1) * up;
    const a2 = a1 + el;
    const hx = ex + Math.sin(a2) * fo, hy = ey + Math.cos(a2) * fo;
    const prop = this.props[side];
    // shields are worn on the back arm in front of the body
    if (prop && prop.startsWith('shield') && side === 'L') {
      this.limb(ctx, [...limbPts([sx, sy], [ex, ey], 0.01, this.seed * 5 + 2).slice(0, -1), ...limbPts([ex, ey], [hx, hy], -0.008, this.seed * 9 + 4)], 0.125, 0.1);
      ctx.save(); ctx.translate((ex + hx) / 2 + 0.1, (ey + hy) / 2);
      if (prop === 'shield-kite') drawKiteShield(ctx, 0.95, 0.06); else drawRoundShield(ctx, 0.42, 0.06, ...(this.shieldColors || []));
      ctx.restore(); return;
    }
    this.limb(ctx, [...limbPts([sx, sy], [ex, ey], 0.01, this.seed * 5 + (side === 'R' ? 1 : 2)).slice(0, -1), ...limbPts([ex, ey], [hx, hy], -0.008, this.seed * 9 + (side === 'R' ? 3 : 4))], 0.125, 0.1);
    if (prop && PROPS[prop]) {
      ctx.save(); ctx.translate(hx, hy); ctx.rotate(Math.PI / 2 - a2 - (this.propTilt || 0.35));
      PROPS[prop](ctx, prop === 'spear' ? 2.3 : prop === 'axe' ? 0.9 : 1.15, 0.06, t); ctx.restore();
    }
    ctx.fillStyle = INK; ctx.fill(ptsPath(blobPts(hx, hy, 0.088, 0.078, this.seed * 11 + (side === 'R' ? 5 : 6), 0.09, 20, 0)));
  }
  limb(ctx, pts, w0, w1) {   // tapered black stick: thick at the root, thinner at the end
    const n = pts.length, L = [], R = [];
    for (let i = 0; i < n; i++) { const a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)]; let tx = b[0] - a[0], ty = b[1] - a[1]; const l = Math.hypot(tx, ty) || 1;
      const hw = lerp(w0, w1, i / (n - 1)) / 2; L.push([pts[i][0] - ty / l * hw, pts[i][1] + tx / l * hw]); R.push([pts[i][0] + ty / l * hw, pts[i][1] - tx / l * hw]); }
    const p = new Path2D(); L.forEach((q, i) => (i ? p.lineTo(q[0], q[1]) : p.moveTo(q[0], q[1]))); R.reverse().forEach((q) => p.lineTo(q[0], q[1])); p.closePath();
    ctx.fillStyle = INK; ctx.fill(p);
    ctx.beginPath(); ctx.arc(pts[0][0], pts[0][1], w0 / 2, 0, TAU); ctx.arc(pts[n - 1][0], pts[n - 1][1], w1 / 2, 0, TAU); ctx.fill();
  }
  drawBeard(ctx, fx, lw) {
    const b = this.beard, r = rng(this.seed * 31 + 5);
    ctx.save(); ctx.translate(fx * 0.5, 0);
    const R = 0.5;
    if (b.style === 'goatee') {
      ctx.beginPath(); ctx.moveTo(-0.1, 0.3); ctx.quadraticCurveTo(-0.13, 0.5, -0.04, 0.66); ctx.lineTo(0.0, 0.7); ctx.lineTo(0.05, 0.66); ctx.quadraticCurveTo(0.14, 0.5, 0.1, 0.3); ctx.closePath();
      ctx.fillStyle = b.color; ctx.fill(); ctx.lineWidth = lw * 0.9; ctx.strokeStyle = INK; ctx.stroke(); ctx.restore(); return;
    }
    const ext = b.style === 'short' ? 0.03 : b.style === 'curly' ? 0.16 : 0.13, a0 = 0.06 * Math.PI, a1 = 0.94 * Math.PI, n = 22;
    const bp = new Path2D(); const c2 = { moveTo: (x, y) => bp.moveTo(x, y), lineTo: (x, y) => bp.lineTo(x, y), quadraticCurveTo: (a, b2, c, d) => bp.quadraticCurveTo(a, b2, c, d) };
    for (let i = 0; i <= n; i++) {          // outer edge: along the jaw, bulging below the chin, scalloped
      const a = a0 + (a1 - a0) * i / n, sc = (b.style === 'curly' ? 0.03 : 0.018) * Math.sin(i * 2.4 + 1);
      const rr = R + 0.012 + ext * Math.pow(Math.sin(a), 2.2) + sc * Math.sin(a);
      const x = Math.cos(a) * rr, y = Math.sin(a) * rr * (1 + 0.15 * Math.sin(a) * (ext > 0.05 ? 1 : 0));
      if (i === 0) c2.moveTo(x, y); else c2.lineTo(x, y);
    }
    // inner edge: up the cheek and under the mouth (mouth sits on the beard)
    c2.quadraticCurveTo(-0.38, 0.12, -0.2, 0.17); c2.quadraticCurveTo(0, 0.13, 0.2, 0.17); c2.quadraticCurveTo(0.38, 0.12, Math.cos(a0) * (R + 0.012), Math.sin(a0) * (R + 0.012));
    bp.closePath(); ctx.fillStyle = b.color; ctx.fill(bp);
    ctx.save(); ctx.clip(bp); const g = ctx.createLinearGradient(-0.5, 0, 0.5, 0.4); g.addColorStop(0, 'rgba(255,255,255,0.10)'); g.addColorStop(1, 'rgba(0,0,0,0.28)'); ctx.fillStyle = g; ctx.fillRect(-1, -1, 2, 2);
    ctx.lineWidth = 0.022; ctx.strokeStyle = 'rgba(20,20,20,0.65)';
    for (let i = 0; i < (b.style === 'curly' ? 10 : 7); i++) {
      const xx = (r() - 0.5) * 0.75, yy = 0.3 + r() * 0.32;
      ctx.beginPath(); if (b.style === 'curly') ctx.arc(xx, yy, 0.035, 0.2, Math.PI * 1.4); else { ctx.moveTo(xx, yy); ctx.quadraticCurveTo(xx + 0.02, yy + 0.05, xx - 0.01, yy + 0.09); } ctx.stroke();
    }
    ctx.restore(); ctx.lineWidth = lw; ctx.strokeStyle = INK; ctx.stroke(bp);
    ctx.restore();
  }
  drawMustache(ctx, fx, lw) {
    const c = this.mustache === true ? INK : this.mustache;
    ctx.save(); ctx.translate(fx - 0.01, 0.12);
    for (const s of [-1, 1]) {      // fat lobe sweeping out and down, tip curling back up (hand-inked)
      const lobe = [];
      for (let i = 0; i <= 18; i++) { const u = i / 18, a = Math.PI * 2 * u;
        const rx = 0.115, ry = 0.048 * (1 - 0.35 * Math.cos(a));
        lobe.push([s * (0.105 + Math.cos(a) * rx) , 0.035 + Math.sin(a) * ry + s * 0 + 0.03 * Math.cos(a) * 0.6]); }
      const pts = lobe.map(([x, y]) => [x, y + (Math.abs(x) - 0.1) * 0.35]);
      ctx.fillStyle = c; ctx.fill(ptsPath(pts)); if (c !== INK) inkLine(ctx, pts, 0.03);
      const curl = []; for (let i = 0; i <= 10; i++) { const a = Math.PI * 0.1 + i / 10 * Math.PI * 1.1; curl.push([s * (0.215 + 0.035 * Math.sin(a)), 0.08 - 0.045 * (1 - Math.cos(a)) * 0.6]); }
      inkLine(ctx, curl, c !== INK ? 0.03 : 0.045, { closed: false, taper: 1, color: INK });
    }
    ctx.restore();
  }
  drawMouth(ctx, m, x, y) {
    ctx.save(); ctx.translate(x, y); ctx.fillStyle = INK;
    const blob = (rx, ry, sd, tongue) => { const b = blobPts(0, 0, rx, ry, this.seed * 37 + sd, 0.1, 20, 0.05); ctx.fill(ptsPath(b));
      if (tongue) { ctx.save(); ctx.clip(ptsPath(b)); ctx.fillStyle = '#c95b6a'; ctx.fill(ptsPath(blobPts(0.01, ry * 0.75, rx * 0.7, ry * 0.5, sd + 5, 0.1, 16, 0))); ctx.restore(); } };
    const line = (pts, w = 0.035) => inkLine(ctx, pts, w, { closed: false, taper: 1 });
    switch (m) {
      case 'flat': line([[-0.06, 0.004], [-0.02, -0.004], [0.025, 0.002], [0.065, -0.006]]); break;
      case 'smile': line([[-0.07, -0.02], [-0.03, 0.025], [0.03, 0.028], [0.075, -0.015]]); break;
      case 'smirk': line([[-0.06, 0.012], [0, 0.018], [0.05, 0.0], [0.08, -0.03]]); break;
      case 'frown': line([[-0.07, 0.025], [-0.02, -0.012], [0.03, -0.014], [0.07, 0.02]]); break;
      case 'wavy': line([[-0.08, 0], [-0.045, -0.018], [-0.01, 0.012], [0.025, -0.015], [0.06, 0.01], [0.085, -0.005]], 0.03); break;
      case 'O': blob(0.045, 0.055, 1, false); break;
      case 'shout': blob(0.095, 0.085, 2, true); break;
      case 'laugh': blob(0.09, 0.06, 3, true); break;
      case 'talkO': blob(0.055, 0.05, 4, true); break;
      case 'talkM': blob(0.045, 0.025, 5, false); break;
    }
    ctx.restore();
  }
  drawHair(ctx, lw) {
    const h = this.hair;
    ctx.fillStyle = h.color; ctx.strokeStyle = INK; ctx.lineWidth = lw;
    if (h.style === 'sides') {
      for (const s of [-1, 1]) { ctx.beginPath(); ctx.ellipse(s * 0.46, 0.02, 0.12, 0.24, s * 0.15, 0, TAU); ctx.fill(); ctx.stroke(); }
    } else if (h.style === 'curly' || h.style === 'long') {
      ctx.beginPath(); ctx.moveTo(-0.5, -0.05);
      for (let i = 0; i <= 8; i++) { const a = Math.PI + (i / 8) * Math.PI; ctx.quadraticCurveTo(Math.cos(a - 0.2) * 0.62, Math.sin(a - 0.2) * 0.6 - 0.02, Math.cos(a) * 0.53, Math.sin(a) * 0.52 - 0.02); }
      ctx.quadraticCurveTo(0.3, -0.38, 0.05, -0.33); ctx.quadraticCurveTo(-0.25, -0.3, -0.5, -0.05); ctx.closePath(); ctx.fill(); ctx.stroke();
    } else if (h.style === 'bun') {
      ctx.beginPath(); ctx.arc(0, -0.5, 0.15, 0, TAU); ctx.fill(); ctx.stroke();
      ctx.beginPath(); ctx.arc(0, -0.05, 0.5, Math.PI * 1.08, Math.PI * 1.92); ctx.quadraticCurveTo(0.1, -0.3, -0.48, -0.15); ctx.closePath(); ctx.fill(); ctx.stroke();
    }
  }
  drawHat(ctx, lw, t) {
    const hat = this.hat; ctx.strokeStyle = INK; ctx.lineWidth = lw;
    const steel = () => { const g = ctx.createLinearGradient(-0.4, -0.6, 0.4, 0); g.addColorStop(0, '#c9ccd0'); g.addColorStop(0.55, '#9a9ea4'); g.addColorStop(1, '#6f747a'); return g; };
    if (hat === 'nasal' || hat === 'soldier' || hat === 'horned') {
      if (hat === 'soldier') {   // deep helmet: dark face opening + dome
        ctx.save(); ctx.beginPath(); ctx.arc(0, 0, 0.56, 0, TAU); ctx.arc(0.06, 0.04, 0.42, 0, TAU, true); ctx.fillStyle = '#585c62'; ctx.fill('evenodd'); ctx.restore();
        ctx.beginPath(); ctx.arc(0, 0, 0.56, 0, TAU); ctx.lineWidth = lw * 1.1; ctx.stroke();
        ctx.beginPath(); ctx.arc(0.06, 0.04, 0.42, 0, TAU); ctx.lineWidth = lw * 0.6; ctx.stroke(); ctx.lineWidth = lw;
      }
      const dome = []; const wd = wobbler(this.seed + 71);
      for (let i = 0; i <= 40; i++) { const a = Math.PI + Math.PI * i / 40; const k = 1 + 0.025 * wd(i / 40); dome.push([Math.cos(a) * 0.56 * k, -0.09 + Math.sin(a) * 0.6 * k]); }
      dome.push([0.55, -0.06]); dome.push([-0.56, -0.05]);
      ctx.fillStyle = steel(); ctx.fill(ptsPath(dome)); inkLine(ctx, dome, lw);
      inkLine(ctx, [[0.025, -0.66], [0.035, -0.45], [0.03, -0.22], [0.04, -0.1]], lw * 0.7, { closed: false, taper: 1 });
      // gold band with rivets / fleur studs
      const band = polyPts([[-0.57, -0.17], [0.57, -0.165], [0.56, -0.075], [-0.565, -0.07]], this.seed + 73, 0.008, 10);
      ctx.fillStyle = '#d8b24a'; ctx.fill(ptsPath(band)); inkLine(ctx, band, lw * 0.7);
      ctx.fillStyle = INK; for (const xx of [-0.4, -0.2, 0.2, 0.4]) { ctx.beginPath(); ctx.arc(xx, -0.22, 0.035, 0, TAU); ctx.fill(); ctx.fillRect(xx - 0.012, -0.22, 0.024, 0.06); }
      // nose guard
      const ng = polyPts([[0.02, -0.13], [0.09, -0.135], [0.095, 0.15], [0.025, 0.14]], this.seed + 75, 0.006, 6); ctx.fillStyle = '#8c9197'; ctx.fill(ptsPath(ng)); inkLine(ctx, ng, lw * 0.6);
      if (hat === 'horned') {
        for (const s of [-1, 1]) {
          ctx.beginPath(); ctx.moveTo(s * 0.45, -0.3); ctx.bezierCurveTo(s * 0.75, -0.35, s * 0.85, -0.7, s * 0.68, -0.95); ctx.bezierCurveTo(s * 0.7, -0.68, s * 0.6, -0.5, s * 0.42, -0.45); ctx.closePath();
          ctx.fillStyle = '#e7dccb'; ctx.fill(); ctx.lineWidth = lw * 0.8; ctx.stroke();
        }
        // spectacle mask over the eyes
        ctx.beginPath(); ctx.moveTo(-0.5, -0.12); ctx.lineTo(0.56, -0.12); ctx.lineTo(0.5, 0.05); ctx.quadraticCurveTo(0.07, 0.22, -0.45, 0.04); ctx.closePath();
        ctx.fillStyle = '#7d8288'; ctx.fill(); ctx.lineWidth = lw * 0.8; ctx.stroke();
        ctx.save(); ctx.globalCompositeOperation = 'source-over';
        for (const s of [-1, 1]) { ctx.beginPath(); ctx.ellipse(0.07 + s * 0.17, -0.03, 0.09, 0.055, 0, 0, TAU); ctx.fillStyle = this.skin; ctx.fill(); ctx.lineWidth = lw * 0.5; ctx.stroke();
          ctx.beginPath(); ctx.ellipse(0.07 + s * 0.17, -0.025, 0.04, 0.035, 0, 0, TAU); ctx.fillStyle = INK; ctx.fill(); }
        ctx.restore();
      }
    } else if (hat === 'crown') {
      const cp = polyPts([[-0.33, -0.35], [-0.39, -0.63], [-0.19, -0.49], [0.01, -0.72], [0.2, -0.5], [0.37, -0.64], [0.35, -0.34]], this.seed + 61, 0.012, 5, 0);
      const g = ctx.createLinearGradient(0, -0.7, 0, -0.36); g.addColorStop(0, '#ffe27a'); g.addColorStop(1, '#c9932c'); ctx.fillStyle = g; ctx.fill(ptsPath(cp)); inkLine(ctx, cp, lw);
      ctx.beginPath(); ctx.moveTo(0, -0.7); ctx.lineTo(0, -0.86); ctx.moveTo(-0.07, -0.79); ctx.lineTo(0.07, -0.79); ctx.lineWidth = lw * 1.4; ctx.stroke(); ctx.lineWidth = lw * 0.7; ctx.strokeStyle = '#f2c94c'; ctx.stroke();
      ctx.fillStyle = '#c73b3b'; ctx.beginPath(); ctx.arc(0, -0.45, 0.045, 0, TAU); ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = 0.015; ctx.stroke();
    } else if (hat === 'hood') {
      ctx.beginPath(); ctx.arc(0, 0.02, 0.6, Math.PI * 0.85, Math.PI * 2.15); ctx.arc(0.06, 0.04, 0.44, Math.PI * 2.1, Math.PI * 0.9, true); ctx.closePath();
      ctx.fillStyle = this.hatColor || '#6b5a48'; ctx.fill(); ctx.stroke();
    } else if (hat === 'laurel') {
      ctx.lineWidth = lw * 0.5;
      for (let i = 0; i < 9; i++) { for (const s of [-1, 1]) { const a = -Math.PI / 2 + s * (0.35 + i * 0.16); const cx = Math.cos(a) * 0.5, cy = Math.sin(a) * 0.48;
        ctx.save(); ctx.translate(cx, cy); ctx.rotate(a + s * 0.6); ctx.beginPath(); ctx.ellipse(0, 0, 0.08, 0.035, 0, 0, TAU); ctx.fillStyle = '#7da34a'; ctx.fill(); ctx.stroke(); ctx.restore(); } }
    } else if (hat === 'headband') {
      ctx.beginPath(); ctx.roundRect(-0.52, -0.3, 1.04, 0.08, 0.03); ctx.fillStyle = this.hatColor || '#e7d7b0'; ctx.fill(); ctx.lineWidth = lw * 0.7; ctx.stroke();
    }
  }
}

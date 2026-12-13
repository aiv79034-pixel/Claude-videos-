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

// ---------------------------------------------------------------- expressions
// brow: [inner y-offset, outer y-offset, tilt] ; lid: 0 open .. 1 closed ; mouth shape ; pupil look
export const EXPR = {
  neutral:   { brow: [0.00, 0.00], lid: 0.42, mouth: 'flat' },
  bored:     { brow: [0.03, 0.03], lid: 0.58, mouth: 'flat' },
  annoyed:   { brow: [0.06, -0.03], lid: 0.55, mouth: 'flat' },
  angry:     { brow: [0.09, -0.05], lid: 0.40, mouth: 'grit' },
  furious:   { brow: [0.12, -0.07], lid: 0.30, mouth: 'shout' },
  happy:     { brow: [-0.03, -0.02], lid: 0.30, mouth: 'smile' },
  smug:      { brow: [0.02, -0.04], lid: 0.62, mouth: 'smirk' },
  sad:       { brow: [-0.06, 0.05], lid: 0.50, mouth: 'frown' },
  worried:   { brow: [-0.07, 0.04], lid: 0.25, mouth: 'wavy', sweat: true },
  shocked:   { brow: [-0.10, -0.10], lid: 0.00, mouth: 'O', eye: 1.25 },
  confused:  { brow: [-0.08, 0.06], lid: 0.30, mouth: 'wavy' },
  sleepy:    { brow: [0.02, 0.04], lid: 0.85, mouth: 'flat' },
  shouting:  { brow: [0.08, -0.04], lid: 0.20, mouth: 'shout' },
  laughing:  { brow: [-0.05, -0.04], lid: 1.00, mouth: 'laugh' },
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
  ctx.beginPath(); ctx.arc(0, 0, r, 0, TAU); ctx.lineWidth = lw; ctx.strokeStyle = INK; ctx.stroke();
  ctx.beginPath(); ctx.arc(0, 0, r * 0.18, 0, TAU); ctx.fillStyle = '#9a9ea4'; ctx.fill(); ctx.lineWidth = lw * 0.6; ctx.stroke();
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
    ctx.save(); ctx.translate(x, y); ctx.scale(D * this.facing, D);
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
      ctx.beginPath(); ctx.moveTo(hx, hipY - 0.05); ctx.lineTo(fx, fy - 0.02); ctx.lineWidth = 0.13; ctx.strokeStyle = INK; ctx.stroke();
      ctx.beginPath(); ctx.ellipse(fx + 0.04 * this.facing * 0, fy - 0.03, 0.09, 0.05, 0, 0, TAU); ctx.fillStyle = INK; ctx.fill();
    }
    // ---- torso / tunic
    const tu = this.tunic;
    const torso = () => { ctx.beginPath(); ctx.moveTo(-torsoW / 2, shY + 0.06); ctx.quadraticCurveTo(-torsoW / 2, shY, -torsoW / 2 + 0.08, shY);
      ctx.lineTo(torsoW / 2 - 0.08, shY); ctx.quadraticCurveTo(torsoW / 2, shY, torsoW / 2, shY + 0.06);
      ctx.lineTo(torsoW / 2 + (tu.pattern === 'robe' ? 0.08 : 0.03), hipY + (tu.pattern === 'robe' ? 0.32 : 0.06)); ctx.lineTo(-torsoW / 2 - (tu.pattern === 'robe' ? 0.08 : 0.03), hipY + (tu.pattern === 'robe' ? 0.32 : 0.06)); ctx.closePath(); };
    torso(); ctx.fillStyle = tu.color; ctx.fill();
    ctx.save(); torso(); ctx.clip();
    if (tu.pattern === 'mail') {      // chainmail rings
      ctx.lineWidth = 0.018; ctx.strokeStyle = 'rgba(20,20,20,0.75)';
      for (let yy = shY + 0.04; yy < hipY + 0.1; yy += 0.065) for (let xx = -torsoW / 2 - 0.05 + ((Math.round((yy - shY) / 0.065) % 2) * 0.04); xx < torsoW / 2 + 0.05; xx += 0.08) {
        ctx.beginPath(); ctx.arc(xx, yy, 0.032, 0.1 * Math.PI, 0.9 * Math.PI); ctx.stroke(); }
    }
    if (tu.trim) { ctx.fillStyle = tu.trim; ctx.fillRect(-0.03, shY, 0.06, torsoH + 0.4); ctx.fillRect(-1, hipY - 0.02 + (tu.pattern === 'robe' ? 0.26 : 0), 2, 0.06); }
    if (tu.belt) { ctx.fillStyle = tu.belt; ctx.fillRect(-1, hipY - 0.2, 2, 0.08); ctx.fillStyle = '#d6b24c'; ctx.fillRect(-0.05, hipY - 0.21, 0.1, 0.1); }
    if (tu.sash) { ctx.fillStyle = tu.sash; ctx.beginPath(); ctx.moveTo(-torsoW / 2, shY + 0.05); ctx.lineTo(-torsoW / 2 + 0.14, shY); ctx.lineTo(torsoW / 2, hipY - 0.1); ctx.lineTo(torsoW / 2 - 0.12, hipY - 0.02); ctx.closePath(); ctx.fill(); }
    // cel shading: darker side away from the key light + soft rim
    const g = ctx.createLinearGradient(-torsoW / 2, 0, torsoW / 2, 0); g.addColorStop(0, 'rgba(255,255,255,0.10)'); g.addColorStop(0.55, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,0.30)');
    ctx.fillStyle = g; ctx.fillRect(-1, shY, 2, 2); ctx.restore();
    torso(); ctx.lineWidth = lw; ctx.strokeStyle = INK; ctx.stroke();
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
    ctx.beginPath(); ctx.ellipse(0, 0, headR, headR * 0.97, 0, 0, TAU); ctx.fillStyle = this.skin; ctx.fill();
    ctx.save(); ctx.clip();
    const hg = ctx.createRadialGradient(-0.12, -0.2, 0.05, 0.05, 0.05, 0.62); hg.addColorStop(0, 'rgba(255,255,255,0)'); hg.addColorStop(0.7, 'rgba(0,0,0,0.03)'); hg.addColorStop(1, 'rgba(40,50,70,0.22)');
    ctx.fillStyle = hg; ctx.fillRect(-1, -1, 2, 2); ctx.restore();
    ctx.lineWidth = lw * 1.1; ctx.strokeStyle = INK; ctx.stroke();
    // face
    const lookT = this.track(this.look, t)[0];
    const blink = this.blinks.some((b) => t >= b && t < b + 0.13);
    const lid = blink ? 1 : lerp(E0.lid, E1.lid, ek), eyeS = lerp(E0.eye || 1, E1.eye || 1, ek);
    const lb = [lerp(E0.brow[0], E1.brow[0], ek), lerp(E0.brow[1], E1.brow[1], ek)];
    const faceX = 0.07;   // face sits slightly toward the facing side (3/4 look)
    for (const s of [-1, 1]) {
      const ex = faceX + s * 0.165, ey = -0.04;
      const rx = 0.074 * eyeS, ry = 0.09 * eyeS;
      if (lid < 0.98) {
        ctx.save(); ctx.beginPath(); ctx.ellipse(ex + lookT[0] * 0.03, ey + lookT[1] * 0.02, rx, ry, 0, 0, TAU); ctx.fillStyle = INK; ctx.fill();
        // lid: skin-coloured cut from the top + lid line
        const cut = ey - ry + 2 * ry * lid;
        ctx.clip(); ctx.fillStyle = this.skin; ctx.fillRect(ex - 0.2, ey - 0.25, 0.4, cut - (ey - 0.25)); ctx.restore();
        ctx.beginPath(); ctx.rect(ex - 0.2, ey - 0.25, 0.4, Math.max(0, cut - (ey - 0.25))); ctx.fillStyle = this.skin; ctx.save(); ctx.beginPath(); ctx.ellipse(ex + lookT[0] * 0.03, ey + lookT[1] * 0.02, rx + 0.01, ry + 0.01, 0, 0, TAU); ctx.clip(); ctx.fillRect(ex - 0.2, ey - 0.25, 0.4, Math.max(0, cut - (ey - 0.25))); ctx.restore();
        if (lid > 0.05) { ctx.beginPath(); ctx.moveTo(ex - rx * 1.25, cut); ctx.lineTo(ex + rx * 1.25, cut); ctx.lineWidth = 0.03; ctx.strokeStyle = INK; ctx.stroke(); }
        ctx.beginPath(); ctx.arc(ex - rx * 0.3 + lookT[0] * 0.03, Math.max(cut + 0.025, ey - ry * 0.3), 0.016 * eyeS, 0, TAU); ctx.fillStyle = 'rgba(255,255,255,0.85)'; if (lid < 0.7) ctx.fill();
      } else { ctx.beginPath(); ctx.arc(ex, ey + 0.01, 0.065, Math.PI * 0.1, Math.PI * 0.9); ctx.lineWidth = 0.03; ctx.strokeStyle = INK; ctx.stroke(); }
      // brow: thick tapered bar
      const bi = lb[0], bo = lb[1];
      const x0 = faceX + s * 0.07, x1 = faceX + s * 0.27, yb = ey - 0.082 + 0.05 * Math.max(0, lid - 0.4);
      ctx.beginPath(); ctx.moveTo(x0, yb + bi); ctx.lineTo(x1, yb + bo); ctx.lineWidth = 0.075; ctx.strokeStyle = INK; ctx.stroke();
    }
    if (E1.sweat && ek > 0.5) { ctx.beginPath(); ctx.moveTo(0.36, -0.28); ctx.quadraticCurveTo(0.43, -0.15, 0.37, -0.12); ctx.quadraticCurveTo(0.31, -0.15, 0.36, -0.28); ctx.fillStyle = '#9fd8ff'; ctx.fill(); ctx.lineWidth = 0.02; ctx.strokeStyle = INK; ctx.stroke(); }
    // nose (small dark oval) for helmeted / clean-shaven faces
    if (this.nose !== false && !this.beard) { ctx.beginPath(); ctx.ellipse(faceX + 0.03, 0.1, 0.035, 0.03, 0, 0, TAU); ctx.fillStyle = INK; ctx.fill(); }
    // beard (drawn before mouth so the mouth sits on top)
    if (this.beard) this.drawBeard(ctx, faceX, lw);
    if (this.mustache) this.drawMustache(ctx, faceX, lw);
    // mouth
    const mouth = talking ? (Math.sin(t * 22) + Math.sin(t * 13.7) > 0.2 ? 'talkO' : 'talkM') : E1.mouth;
    this.drawMouth(ctx, mouth, faceX + 0.02, this.beard ? 0.25 : 0.24);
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
      ctx.beginPath(); ctx.moveTo(sx, sy); ctx.lineTo(ex, ey); ctx.lineTo(hx, hy); ctx.lineWidth = 0.12; ctx.strokeStyle = INK; ctx.stroke();
      ctx.save(); ctx.translate((ex + hx) / 2 + 0.1, (ey + hy) / 2);
      if (prop === 'shield-kite') drawKiteShield(ctx, 0.95, 0.06); else drawRoundShield(ctx, 0.42, 0.06, ...(this.shieldColors || []));
      ctx.restore(); return;
    }
    ctx.beginPath(); ctx.moveTo(sx, sy); ctx.lineTo(ex, ey); ctx.lineTo(hx, hy); ctx.lineWidth = 0.12; ctx.strokeStyle = INK; ctx.stroke();
    if (prop && PROPS[prop]) {
      ctx.save(); ctx.translate(hx, hy); ctx.rotate(Math.PI / 2 - a2 - (this.propTilt || 0.35));
      PROPS[prop](ctx, prop === 'spear' ? 2.3 : prop === 'axe' ? 0.9 : 1.15, 0.06, t); ctx.restore();
    }
    ctx.beginPath(); ctx.arc(hx, hy, 0.085, 0, TAU); ctx.fillStyle = INK; ctx.fill();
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
    ctx.save(); ctx.translate(fx + 0.02, 0.17);
    for (const s of [-1, 1]) {
      ctx.beginPath(); ctx.moveTo(0, -0.02); ctx.bezierCurveTo(s * 0.08, -0.07, s * 0.2, -0.02, s * 0.22, 0.04); ctx.bezierCurveTo(s * 0.26, 0.09, s * 0.17, 0.11, s * 0.16, 0.06);
      ctx.bezierCurveTo(s * 0.1, 0.03, s * 0.05, 0.05, 0, 0.03); ctx.closePath(); ctx.fillStyle = c; ctx.fill(); ctx.lineWidth = 0.02; ctx.strokeStyle = INK; ctx.stroke();
    }
    ctx.restore();
  }
  drawMouth(ctx, m, x, y) {
    ctx.save(); ctx.translate(x, y); ctx.fillStyle = INK; ctx.strokeStyle = INK; ctx.lineWidth = 0.035;
    const pinkO = (rx, ry) => { ctx.beginPath(); ctx.ellipse(0, 0, rx, ry, 0, 0, TAU); ctx.fill(); ctx.save(); ctx.clip(); ctx.beginPath(); ctx.ellipse(0, ry * 0.7, rx * 0.8, ry * 0.55, 0, 0, TAU); ctx.fillStyle = '#d46a78'; ctx.fill(); ctx.restore(); };
    switch (m) {
      case 'flat': ctx.beginPath(); ctx.moveTo(-0.06, 0); ctx.lineTo(0.06, 0); ctx.stroke(); break;
      case 'smile': ctx.beginPath(); ctx.arc(0, -0.04, 0.08, 0.2 * Math.PI, 0.8 * Math.PI); ctx.stroke(); break;
      case 'smirk': ctx.beginPath(); ctx.moveTo(-0.06, 0.01); ctx.quadraticCurveTo(0.02, 0.02, 0.08, -0.03); ctx.stroke(); break;
      case 'frown': ctx.beginPath(); ctx.arc(0, 0.06, 0.07, 1.2 * Math.PI, 1.8 * Math.PI); ctx.stroke(); break;
      case 'wavy': ctx.beginPath(); ctx.moveTo(-0.08, 0); ctx.bezierCurveTo(-0.04, -0.03, -0.01, 0.03, 0.02, 0); ctx.bezierCurveTo(0.05, -0.03, 0.07, 0.02, 0.09, 0); ctx.stroke(); break;
      case 'grit': ctx.beginPath(); ctx.roundRect(-0.09, -0.035, 0.18, 0.07, 0.02); ctx.fillStyle = '#fff'; ctx.fill(); ctx.stroke(); ctx.beginPath(); ctx.moveTo(-0.09, 0); ctx.lineTo(0.09, 0); ctx.lineWidth = 0.015; ctx.stroke(); break;
      case 'O': pinkO(0.055, 0.07); break;
      case 'shout': pinkO(0.1, 0.085); break;
      case 'laugh': ctx.beginPath(); ctx.moveTo(-0.1, -0.02); ctx.quadraticCurveTo(0, 0.16, 0.1, -0.02); ctx.closePath(); ctx.fill(); break;
      case 'talkO': pinkO(0.06, 0.055); break;
      case 'talkM': pinkO(0.06, 0.025); break;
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
      ctx.beginPath(); ctx.moveTo(-0.55, -0.08); ctx.bezierCurveTo(-0.55, -0.7, 0.55, -0.7, 0.55, -0.08); ctx.closePath(); ctx.fillStyle = steel(); ctx.fill(); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(0.03, -0.6); ctx.lineTo(0.03, -0.1); ctx.lineWidth = lw * 0.7; ctx.stroke();
      // gold band with rivets / fleur studs
      ctx.beginPath(); ctx.roundRect(-0.56, -0.16, 1.12, 0.09, 0.03); ctx.fillStyle = '#d8b24a'; ctx.fill(); ctx.lineWidth = lw * 0.7; ctx.stroke();
      ctx.fillStyle = INK; for (const xx of [-0.4, -0.2, 0.2, 0.4]) { ctx.beginPath(); ctx.arc(xx, -0.22, 0.035, 0, TAU); ctx.fill(); ctx.fillRect(xx - 0.012, -0.22, 0.024, 0.06); }
      // nose guard
      ctx.beginPath(); ctx.roundRect(0.02, -0.12, 0.07, 0.26, 0.02); ctx.fillStyle = '#8c9197'; ctx.fill(); ctx.lineWidth = lw * 0.6; ctx.stroke();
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
      ctx.beginPath(); ctx.moveTo(-0.34, -0.36); ctx.lineTo(-0.38, -0.62); ctx.lineTo(-0.2, -0.5); ctx.lineTo(0, -0.7); ctx.lineTo(0.2, -0.5); ctx.lineTo(0.38, -0.62); ctx.lineTo(0.34, -0.36); ctx.closePath();
      const g = ctx.createLinearGradient(0, -0.7, 0, -0.36); g.addColorStop(0, '#ffe27a'); g.addColorStop(1, '#c9932c'); ctx.fillStyle = g; ctx.fill(); ctx.stroke();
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

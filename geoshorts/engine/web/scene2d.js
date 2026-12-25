// GeoShorts 2D component library (Canvas2D). All sizes are fractions of frame width W so a project renders
// identically at 1080x1920 and 1440x2560. Every component is a pure function of time t (deterministic,
// sub-frame safe for motion blur). Measurements come from REFERENCE_ANALYSIS.md.
import { project, pxPerKm, ll2v, v2ll, v3 } from './camera.js';

export async function loadImage(url) {
  const r = await fetch(url); if (!r.ok) throw new Error('missing ' + url);
  return await createImageBitmap(await r.blob());
}
export const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
export const lerp = (a, b, f) => a + (b - a) * f;
export const smooth = (x) => { x = clamp(x); return x * x * (3 - 2 * x); };
export const ramp = (t, t0, t1, ease = smooth) => ease(clamp((t - t0) / Math.max(t1 - t0, 1e-6)));
// pop-in scale: 0 -> 1.12 -> 1 over d seconds (measured 6 frames overshoot)
export function popScale(t, t0, d = 0.24) {
  const x = (t - t0) / d; if (x <= 0) return 0; if (x >= 1) return 1;
  return x < 0.6 ? smooth(x / 0.6) * 1.12 : 1.12 - 0.12 * smooth((x - 0.6) / 0.4);
}
function hash(n) { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); }

// ============================ FLAG CHARACTER ============================
// Reference: flag rectangle (3:2 typical), thick black outline (~4.5 % of flag height), googly eyes with black
// pupils, black brows, small mouth, thin black noodle arms from the sides, soft drop shadow, subtle cloth wave.
// Expressions: neutral happy sad confused angry shocked nervous celebrating smug sleepy.
const EXPR = {
  neutral:     { brow: [0, 0], lid: 0, mouth: 'smile0', arms: 'down' },
  happy:       { brow: [-0.08, -0.08], lid: 0, mouth: 'smile', arms: 'down' },
  sad:         { brow: [0.35, 0.35], lid: 0.25, mouth: 'frown', arms: 'droop', look: [0, 0.35] },
  confused:    { brow: [-0.35, 0.25], lid: 0, mouth: 'wavy', arms: 'shrug', look: [0.4, -0.3] },
  angry:       { brow: [-0.45, -0.45], lid: 0.15, mouth: 'grit', arms: 'fists' },
  shocked:     { brow: [-0.25, -0.25], lid: 0, mouth: 'O', arms: 'up', eyeScale: 1.18, pupil: 0.62 },
  nervous:     { brow: [0.28, 0.28], lid: 0.1, mouth: 'wavy', arms: 'droop', sweat: true, look: [-0.4, 0] },
  celebrating: { brow: [-0.15, -0.15], lid: 0, mouth: 'grin', arms: 'cheer', bounce: 1 },
  smug:        { brow: [-0.2, 0.1], lid: 0.5, mouth: 'smirk', arms: 'hips' },
  sleepy:      { brow: [0.1, 0.1], lid: 0.6, mouth: 'flat', arms: 'down' },
  chomp:       { brow: [-0.45, -0.45], lid: 0.05, mouth: 'chomp', arms: 'fists', eyeScale: 1.08 },   // eating a neighbour (R2 'takes a bite')
};
// flags that are not rectangles: outline in unit coordinates, face centre and scale, shift of the right arm (fractions of width, height)
const SHAPES = { nepal: { poly: [[0, 0], [0.95, 0.49], [0.345, 0.49], [0.96, 1], [0, 1]], aspect: 1280 / 1560, face: [0.275, 0.355, 0.54], arm: [-0.09, -0.08], armScale: 0.72 } };
export class FlagChar {
  // opts: {img, lon, lat, size (fraction of W, flag width), aspect, t0 (appear), t1 (disappear),
  //        expr: [[t, name], ...], moves: [{t0, t1, lon, lat, arc}], talk: [[t0, t1]], bounce: [t...],
  //        label: [{t0, t1, text}], anchor: [ax, ay] screen fraction when lon is null (screen-locked)}
  constructor(o) { Object.assign(this, { size: 0.15, aspect: 1.5, t0: 0, t1: 1e9, expr: [[0, 'neutral']], moves: [], talk: [], bounce: [], label: [], zoomGain: 0.18, refSpan: null }, o); this.sh = SHAPES[o.shape]; if (this.sh) this.aspect = this.sh.aspect; }
  exprAt(t) { let e = this.expr[0][1], te = this.expr[0][0]; for (const [tt, n] of this.expr) if (t >= tt) { e = n; te = tt; } return [EXPR[e] || EXPR.neutral, te, e]; }
  posAt(t) {
    let lon = this.lon, lat = this.lat;
    for (const m of this.moves) {
      if (t >= m.t1) { lon = m.lon; lat = m.lat; }
      else if (t > m.t0) { const f = smooth((t - m.t0) / (m.t1 - m.t0)); lon = lerp(lon, m.lon, f); lat = lerp(lat, m.lat, f); return [lon, lat, Math.sin(Math.PI * f) * (m.arc ?? 0.06)]; }
    }
    return [lon, lat, 0];
  }
  draw(ctx, t, cam) {
    if (t < this.t0 || t > this.t1 + 0.3) return;
    const W = cam.W;
    let [lon, lat, hop] = this.posAt(t);
    let x, y;
    if (lon === null || lon === undefined) { x = this.anchor[0] * W; y = this.anchor[1] * cam.H; }
    else { const p = project(cam, lon, lat); if (!p[2]) return; [x, y] = p; }
    let s = popScale(t, this.t0) * (t > this.t1 ? 1 - smooth((t - this.t1) / 0.25) : 1);
    if (s <= 0.001) return;
    // flags grow slightly when the camera zooms in (measured ~ span^-0.18), constant otherwise
    if (this.refSpan) s *= clamp(Math.pow(this.refSpan / cam.state.span, this.zoomGain), 0.55, 2.4);
    const [E, te, ename] = this.exprAt(t);
    const fw = this.size * W * s, fh = fw / this.aspect;
    // bounce / celebrating hop
    let by = -hop * cam.H * 0.5;
    for (const b of this.bounce) { const k = (t - b) / 0.42; if (k > 0 && k < 1) by -= Math.sin(Math.PI * k) * fh * 0.35; }
    if (E.bounce) by -= Math.abs(Math.sin((t - te) * 7.5)) * fh * 0.18;
    // reaction squash for 0.15 s after an expression change
    const rk = clamp((t - te) / 0.18); const sq = 1 + 0.08 * Math.sin(rk * Math.PI);
    ctx.save(); ctx.translate(x, y + by); ctx.scale(sq, 2 - sq);
    const lw = Math.max(1.5, fh * 0.055);
    // shadow
    ctx.save(); ctx.filter = `blur(${(fh * 0.08).toFixed(1)}px)`; ctx.fillStyle = 'rgba(0,0,0,0.35)';
    const outline = () => {   // shaped flags: finely sampled so that it follows the wave
      const P = this.sh.poly; ctx.beginPath();
      P.forEach((a, i) => { const b = P[(i + 1) % P.length]; for (let k = 0; k < 16; k++) { const u = lerp(a[0], b[0], k / 16), v = lerp(a[1], b[1], k / 16); ctx.lineTo(-fw / 2 + u * fw, -fh / 2 + v * fh + Math.sin(t * 4.2 - u * 5.5) * fh * 0.028 * u); } }); ctx.closePath(); };
    if (this.sh) { ctx.translate(fh * 0.06, fh * 0.12); outline(); ctx.fill(); } else ctx.fillRect(-fw / 2 + fh * 0.06, -fh / 2 + fh * 0.12, fw, fh); ctx.restore();
    // arms (behind flag)
    this.drawArms(ctx, E.arms, fw, fh, lw, t, te);
    // cloth: draw in vertical strips with a travelling sine for wave + shading
    const strips = 24, amp = fh * 0.028;
    if (this.sh) { outline(); ctx.lineJoin = 'round'; ctx.lineWidth = lw * 1.9; ctx.strokeStyle = '#111'; ctx.stroke(); ctx.save(); outline(); ctx.clip(); }   // black edge outside, so the flag's own blue border stays visible
    for (let i = 0; i < strips; i++) {
      const u0 = i / strips, u1 = (i + 1) / strips;
      const ph = t * 4.2 - u0 * 5.5, dy = Math.sin(ph) * amp * u0;
      const sx = u0 * this.img.width, sw = (u1 - u0) * this.img.width + 0.6;
      ctx.drawImage(this.img, sx, 0, sw, this.img.height, -fw / 2 + u0 * fw, -fh / 2 + dy, (u1 - u0) * fw + 0.6, fh);
      const sh = Math.cos(ph) * 0.09;
      ctx.fillStyle = sh > 0 ? `rgba(255,255,255,${sh})` : `rgba(0,0,0,${-sh})`;
      ctx.fillRect(-fw / 2 + u0 * fw, -fh / 2 + dy, (u1 - u0) * fw + 0.6, fh);
    }
    if (this.sh) ctx.restore();
    // outline following the wave
    ctx.beginPath();
    if (this.sh) outline(); else for (let i = 0; i <= strips; i++) { const u = i / strips; ctx.lineTo(-fw / 2 + u * fw, -fh / 2 + Math.sin(t * 4.2 - u * 5.5) * amp * u); }
    if (!this.sh) for (let i = strips; i >= 0; i--) { const u = i / strips; ctx.lineTo(-fw / 2 + u * fw, fh / 2 + Math.sin(t * 4.2 - u * 5.5) * amp * u); }
    ctx.closePath(); ctx.lineJoin = 'round'; ctx.lineWidth = lw; ctx.strokeStyle = '#111'; if (!this.sh) ctx.stroke();
    // face (centred, slightly above middle, rides the wave at u=0.5)
    const fy = Math.sin(t * 4.2 - 0.5 * 5.5) * amp * 0.5;
    if (this.sh) { const [u, v, k] = this.sh.face; ctx.save(); ctx.translate((u - 0.5) * fw, (v - 0.5) * fh); ctx.scale(k, k); this.drawFace(ctx, E, ename, fw, fh, fy, t, te); ctx.restore(); }
    else this.drawFace(ctx, E, ename, fw, fh, fy, t, te);
    ctx.restore();
    // speech label
    for (const L of this.label) if (t >= L.t0 && t <= L.t1) drawSpeech(ctx, L.text, x, y + by - fh / 2 - fh * 0.15, fh, t - L.t0, L.t1 - t, W, L.color);
  }
  drawArms(ctx, pose, fw, fh, lw, t, te) {
    ctx.save(); ctx.strokeStyle = '#111'; ctx.lineWidth = lw * 0.75; ctx.lineCap = 'round';
    const wig = Math.sin(t * 6) * 0.06;
    for (const side of [-1, 1]) {
      const sx = side * fw / 2, sy = fh * 0.05;
      ctx.save(); if (this.sh) { if (side > 0) ctx.translate(this.sh.arm[0] * fw, this.sh.arm[1] * fh); ctx.translate(sx, sy); ctx.scale(this.sh.armScale, this.sh.armScale); ctx.translate(-sx, -sy); }
      let c1, e;
      switch (pose) {
        case 'cheer': c1 = [side * fw * 0.70, -fh * 0.20]; e = [side * fw * 0.66, -fh * (0.78 + wig)]; break;
        case 'up': c1 = [side * fw * 0.72, -fh * 0.05]; e = [side * fw * 0.70, -fh * 0.55]; break;
        case 'shrug': c1 = [side * fw * 0.68, fh * 0.15]; e = [side * fw * 0.75, -fh * 0.22]; break;
        case 'fists': c1 = [side * fw * 0.70, fh * 0.30]; e = [side * fw * 0.58, fh * 0.05]; break;
        case 'hips': c1 = [side * fw * 0.72, fh * 0.20]; e = [side * fw * 0.52, fh * 0.30]; break;
        case 'droop': c1 = [side * fw * 0.58, fh * 0.35]; e = [side * fw * 0.57, fh * 0.70]; break;
        default: c1 = [side * fw * 0.62, fh * 0.28]; e = [side * fw * 0.64 + side * wig * fw * 0.1, fh * 0.62];
      }
      ctx.beginPath(); ctx.moveTo(sx, sy); ctx.quadraticCurveTo(c1[0], c1[1], e[0], e[1]); ctx.stroke();
      ctx.beginPath(); ctx.fillStyle = '#111'; ctx.arc(e[0], e[1], lw * 0.75, 0, Math.PI * 2); ctx.fill(); ctx.restore();
    }
    ctx.restore();
  }
  drawFace(ctx, E, ename, fw, fh, fy, t, te) {
    const er = fh * 0.17 * (E.eyeScale || 1), gap = fh * 0.23, ey = -fh * 0.06 + fy;
    const blink = ((t * 0.9 + (this.seed || 0)) % 3.7) < 0.09 ? 0.9 : 0;
    const lid = Math.max(E.lid, blink);
    const look = E.look || [Math.sin(t * 0.7 + (this.seed || 0)) * 0.25, 0];
    const lw = Math.max(1, fh * 0.03);
    for (const side of [-1, 1]) {
      const cx = side * gap;
      ctx.beginPath(); ctx.ellipse(cx, ey, er, er * 1.08, 0, 0, Math.PI * 2);
      ctx.fillStyle = '#fff'; ctx.fill(); ctx.lineWidth = lw; ctx.strokeStyle = '#111'; ctx.stroke();
      const pr = er * (E.pupil || 0.48);
      ctx.save(); ctx.beginPath(); ctx.ellipse(cx, ey, er, er * 1.08, 0, 0, Math.PI * 2); ctx.clip();
      ctx.beginPath(); ctx.arc(cx + look[0] * (er - pr), ey + look[1] * (er - pr) + er * 0.08, pr, 0, Math.PI * 2); ctx.fillStyle = '#111'; ctx.fill();
      ctx.beginPath(); ctx.arc(cx + look[0] * (er - pr) - pr * 0.35, ey + look[1] * (er - pr) - pr * 0.25, pr * 0.28, 0, Math.PI * 2); ctx.fillStyle = '#fff'; ctx.fill();
      if (lid > 0) { ctx.fillStyle = this.lidColor || '#d9d9d9'; ctx.fillRect(cx - er, ey - er * 1.1, er * 2, er * 2.16 * lid); ctx.beginPath(); ctx.moveTo(cx - er, ey - er * 1.1 + er * 2.16 * lid); ctx.lineTo(cx + er, ey - er * 1.1 + er * 2.16 * lid); ctx.lineWidth = lw; ctx.stroke(); }
      ctx.restore();
      // brow
      const ang = E.brow[side < 0 ? 0 : 1];
      ctx.save(); ctx.translate(cx, ey - er * 1.45); ctx.rotate(-side * ang);
      ctx.beginPath(); ctx.moveTo(-er * 0.85, 0); ctx.quadraticCurveTo(0, -er * 0.25, er * 0.85, 0);
      ctx.lineWidth = lw * 1.6; ctx.lineCap = 'round'; ctx.stroke(); ctx.restore();
    }
    // mouth
    const my = ey + er * 1.55, mw = fh * 0.14 * (E.mouth === 'chomp' ? this.mouthScale || 1 : 1);
    const talking = this.talk.some(([a, b]) => t >= a && t <= b);
    let m = E.mouth; if (talking) m = (Math.sin(t * 22) > 0) ? 'O' : 'smile0';
    ctx.save(); ctx.lineWidth = lw * 1.3; ctx.lineCap = 'round'; ctx.strokeStyle = '#111'; ctx.fillStyle = '#111';
    ctx.beginPath();
    switch (m) {
      case 'smile': ctx.moveTo(-mw, my - mw * 0.2); ctx.quadraticCurveTo(0, my + mw * 0.75, mw, my - mw * 0.2); ctx.stroke(); break;
      case 'smile0': ctx.moveTo(-mw * 0.6, my); ctx.quadraticCurveTo(0, my + mw * 0.4, mw * 0.6, my); ctx.stroke(); break;
      case 'grin': ctx.moveTo(-mw * 1.1, my - mw * 0.25); ctx.quadraticCurveTo(0, my + mw * 1.3, mw * 1.1, my - mw * 0.25); ctx.closePath(); ctx.fill();
        ctx.beginPath(); ctx.fillStyle = '#e0464f'; ctx.ellipse(0, my + mw * 0.45, mw * 0.45, mw * 0.2, 0, 0, Math.PI * 2); ctx.fill(); break;
      case 'frown': ctx.moveTo(-mw * 0.8, my + mw * 0.35); ctx.quadraticCurveTo(0, my - mw * 0.45, mw * 0.8, my + mw * 0.35); ctx.stroke(); break;
      case 'O': ctx.ellipse(0, my + mw * 0.2, mw * 0.45, mw * 0.6, 0, 0, Math.PI * 2); ctx.fill(); break;
      case 'wavy': ctx.moveTo(-mw, my); for (let i = 1; i <= 8; i++) ctx.lineTo(-mw + i * mw / 4, my + Math.sin(i * Math.PI / 2) * mw * 0.18); ctx.stroke(); break;
      case 'grit': ctx.rect(-mw * 0.8, my - mw * 0.1, mw * 1.6, mw * 0.5); ctx.fillStyle = '#fff'; ctx.fill(); ctx.stroke(); ctx.beginPath(); ctx.moveTo(-mw * 0.8, my + mw * 0.15); ctx.lineTo(mw * 0.8, my + mw * 0.15); ctx.lineWidth = lw; ctx.stroke(); break;
      case 'smirk': ctx.moveTo(-mw * 0.7, my + mw * 0.1); ctx.quadraticCurveTo(mw * 0.2, my + mw * 0.3, mw * 0.8, my - mw * 0.25); ctx.stroke(); break;
      case 'chomp': {   // big mouth opening and snapping shut, two rows of teeth, red tongue
        const o = 0.12 + 0.88 * Math.abs(Math.sin((t - te) * 10.5)), w2 = mw * 1.15, h2 = mw * 1.25 * o, cy = my + mw * 0.35;
        ctx.beginPath(); ctx.ellipse(0, cy, w2, Math.max(h2, mw * 0.12), 0, 0, Math.PI * 2); ctx.fillStyle = '#2a0c0c'; ctx.fill();
        ctx.save(); ctx.clip();
        ctx.fillStyle = '#e0464f'; ctx.beginPath(); ctx.ellipse(0, cy + h2 * 0.75, w2 * 0.6, h2 * 0.45, 0, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = '#fff'; const n = 5, tw = (w2 * 2) / n, th = Math.min(h2 * 0.55, mw * 0.42);
        for (let i = 0; i < n; i++) { const x0 = -w2 + i * tw;
          ctx.beginPath(); ctx.moveTo(x0, cy - h2 - 1); ctx.lineTo(x0 + tw, cy - h2 - 1); ctx.lineTo(x0 + tw / 2, cy - h2 + th); ctx.closePath(); ctx.fill();
          ctx.beginPath(); ctx.moveTo(x0, cy + h2 + 1); ctx.lineTo(x0 + tw, cy + h2 + 1); ctx.lineTo(x0 + tw / 2, cy + h2 - th); ctx.closePath(); ctx.fill(); }
        ctx.restore(); ctx.beginPath(); ctx.ellipse(0, cy, w2, Math.max(h2, mw * 0.12), 0, 0, Math.PI * 2); ctx.lineWidth = lw * 1.1; ctx.strokeStyle = '#111'; ctx.stroke(); break; }
      default: ctx.moveTo(-mw * 0.6, my + mw * 0.1); ctx.lineTo(mw * 0.6, my + mw * 0.1); ctx.stroke();
    }
    ctx.restore();
    if (E.sweat) {
      const k = ((t - te) % 1.2) / 1.2, sx = fw * 0.36, sy = ey - er * 1.2 + k * fh * 0.35;
      ctx.save(); ctx.globalAlpha = 1 - k; ctx.fillStyle = '#9fdcff'; ctx.strokeStyle = '#111'; ctx.lineWidth = lw * 0.8;
      ctx.beginPath(); ctx.moveTo(sx, sy - er * 0.6); ctx.quadraticCurveTo(sx + er * 0.45, sy, sx, sy + er * 0.25); ctx.quadraticCurveTo(sx - er * 0.45, sy, sx, sy - er * 0.6); ctx.fill(); ctx.stroke(); ctx.restore();
    }
  }
}

// ============================ SPEECH LABEL (character line) ============================
// Reference: small bold white sans text with dark outline, a thin vertical tick down to the speaker.
// speech-label look: 'pill' (default, Lexend on a dark pill) or 'flow' (user rule 2026-12-22: Roboto Black in a
// highlighter colour, soft shadow, never a box behind text). Set from a timeline: SPEECH.style = 'flow'.
export const SPEECH = { style: 'pill', colors: ['#ffe83d', '#3ff0ff', '#ff5fd2', '#9dff4a', '#ffa630'] };
function drawSpeechFlow(ctx, text, x, y, fh, age, left, W, color) {
  const a = clamp(age / 0.1) * clamp(left / 0.1), n = Math.max(1, Math.ceil(clamp(age / 0.35) * text.length));
  const fs = W * 0.045, pop = 1 + 0.25 * Math.max(0, 1 - age / 0.18);
  ctx.save(); ctx.globalAlpha = a; ctx.font = `900 ${fs}px Roboto`; ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic'; ctx.lineJoin = 'round';
  const tw = ctx.measureText(text).width, ty = y - fh * 0.45, x0 = x; x = Math.min(Math.max(x, tw / 2 + W * 0.04), W * 0.96 - tw / 2);
  ctx.translate(x, ty); ctx.scale(pop, pop); const s = text.slice(0, n);
  ctx.shadowColor = 'rgba(0,0,0,0.85)'; ctx.shadowBlur = fs * 0.3; ctx.lineWidth = fs * 0.14; ctx.strokeStyle = 'rgba(10,12,20,0.75)'; ctx.strokeText(s, 0, 0);
  ctx.shadowColor = color; ctx.shadowBlur = fs * 0.35; ctx.fillStyle = color; ctx.fillText(s, 0, 0); ctx.restore();
}
// 'round' (user rule 2026-12-23): rounded bold white, thick black outline, appears word by word, two lines when long.
function drawSpeechRound(ctx, text, x, y, fh, age, left, W) {
  const words = text.split(' '), n = Math.max(1, Math.ceil(clamp(age / 0.45) * words.length)), fs = W * 0.052, half = Math.ceil(words.length / 2);
  const rows = text.length > 16 ? [words.slice(0, half), words.slice(half)] : [words];
  ctx.save(); ctx.globalAlpha = clamp(age / 0.08) * clamp(left / 0.1); ctx.font = `700 ${fs}px "Arial Rounded MT Bold", Lexend`; ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic'; ctx.lineJoin = 'round';
  ctx.lineWidth = fs * 0.26; ctx.strokeStyle = '#111'; ctx.fillStyle = '#fff'; const tws = rows.map((r) => ctx.measureText(r.join(' ')).width), tw = Math.max(...tws);
  x = Math.min(Math.max(x, tw / 2 + W * 0.05), W * 0.95 - tw / 2); let k = 0;
  rows.forEach((r, i) => { const s = r.slice(0, Math.max(0, n - k)).join(' '); k += r.length; if (!s) return;
    const tx = x - tws[i] / 2, ty = y - fh * 0.28 - (rows.length - 1 - i) * fs * 1.08; ctx.strokeText(s, tx, ty); ctx.fillText(s, tx, ty); });
  ctx.restore();
}
export function drawSpeech(ctx, text, x, y, fh, age, left, W, color) {   // x may be shifted to keep the label on screen
  if (SPEECH.style === 'round') return drawSpeechRound(ctx, text, x, y, fh, age, left, W);
  if (SPEECH.style === 'flow') return drawSpeechFlow(ctx, text, x, y, fh, age, left, W, color || SPEECH.colors[0]);
  const a = clamp(age / 0.1) * clamp(left / 0.1);
  const n = Math.max(1, Math.ceil(clamp(age / 0.35) * text.length));     // typed in over 0.35 s
  const fs = W * 0.030;
  ctx.save(); ctx.globalAlpha = a; ctx.font = `700 ${fs}px Lexend`; ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
  ctx.lineWidth = fs * 0.22; ctx.strokeStyle = 'rgba(10,10,10,0.95)'; ctx.lineJoin = 'round';
  const s = text.slice(0, n), ty = y - fh * 0.45;
  // dark pill behind the text so reactions stay readable on bright ground (desert, ice, clouds)
  const tw = ctx.measureText(text).width, ph = fs * 1.35, pw = tw + fs * 0.9;
  const x0 = x; x = Math.min(Math.max(x, pw / 2 + W * 0.03), W * 0.97 - pw / 2);   // keep the whole label on screen
  ctx.save(); ctx.fillStyle = 'rgba(12,16,22,0.62)'; ctx.beginPath(); ctx.roundRect(x - pw / 2, ty - ph * 0.78, pw, ph, ph / 2); ctx.fill(); ctx.restore();
  ctx.strokeText(s, x, ty); ctx.fillStyle = '#fff'; ctx.fillText(s, x, ty);
  ctx.beginPath(); ctx.moveTo(x, ty + fs * 0.25); ctx.lineTo(x0, y); ctx.lineWidth = Math.max(1.5, W * 0.0022); ctx.strokeStyle = '#fff'; ctx.stroke();
  ctx.restore();
}

// ============================ CAPTIONS ============================
// Reference: white Lexend SemiBold, em = 2.7 % of H, centre at 80.5 % H, 1-4 word chunks, soft dark halo,
// no plate; chunk fades in over 3 frames, hard swap. Italic for character dialogue.
export class Captions {
  constructor(chunks, o = {}) { this.chunks = chunks; Object.assign(this, { y: 0.805, size: 0.027, fadeIn: 0.1 }, o); }
  draw(ctx, t, W, H) {
    const c = this.chunks.find((k) => t >= k.t0 && t < k.t1); if (!c) return;
    const fs = this.size * H, a = clamp((t - c.t0) / this.fadeIn);
    ctx.save(); ctx.globalAlpha = a;
    ctx.font = `${c.italic ? 'italic ' : ''}600 ${fs}px Lexend`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.shadowColor = 'rgba(0,0,0,0.75)'; ctx.shadowBlur = fs * 0.32; ctx.shadowOffsetY = fs * 0.04;
    ctx.lineWidth = fs * 0.10; ctx.strokeStyle = 'rgba(0,0,0,0.35)'; ctx.lineJoin = 'round';
    ctx.strokeText(c.text, W / 2, this.y * H);
    ctx.shadowBlur = fs * 0.15; ctx.fillStyle = '#fff'; ctx.fillText(c.text, W / 2, this.y * H);
    ctx.restore();
  }
}

// ============================ COUNTER (serif HUD block) ============================
// Reference (R1): "DAY 98" small caps tracked serif (2.2 % H), "08:57" tiny, big bold serif number
// (cap 3.6 % H), "countries left" serif (2.0 % H); block centred at x, top at 8.5 % H; soft shadow.
export class Counter {
  constructor(o) { Object.assign(this, { x: 0.5, y: 0.085, title: null, sub: null, unit: '', value: () => 0, format: (v) => Math.round(v).toLocaleString('en-US'), t0: 0, t1: 1e9 }, o); }
  draw(ctx, t, W, H) {
    if (t < this.t0 || t > this.t1 + 0.3) return;
    const a = clamp((t - this.t0) / 0.25) * (t > this.t1 ? 1 - clamp((t - this.t1) / 0.3) : 1);
    const x = this.x * W; let y = this.y * H;
    ctx.save(); ctx.globalAlpha = a; ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic'; ctx.fillStyle = '#fff';
    ctx.shadowColor = 'rgba(0,0,0,0.55)'; ctx.shadowBlur = H * 0.006; ctx.shadowOffsetY = H * 0.0012;
    if (this.title) { const fs = H * 0.026; ctx.font = `600 ${fs}px Playfair`; ctx.letterSpacing = `${fs * 0.08}px`; ctx.fillText(this.title(t), x, y + fs * 0.8); y += fs * 1.25; ctx.letterSpacing = '0px'; }
    if (this.sub) { const fs = H * 0.014; ctx.font = `500 ${fs}px Playfair`; ctx.letterSpacing = `${fs * 0.12}px`; ctx.fillText(this.sub(t), x, y + fs * 0.9); y += fs * 1.7; ctx.letterSpacing = '0px'; }
    const v = this.value(t), txt = this.format(v);
    // tick pop when the displayed value changes
    const prev = this.format(this.value(t - 1 / 30));
    if (prev !== txt) this._tick = t; const k = this._tick ? clamp((t - this._tick) / 0.12) : 1;
    const fs = H * 0.052 * (1 + 0.06 * (1 - k));
    ctx.font = `800 ${fs}px Playfair`; ctx.fillText(txt, x, y + fs * 0.80); y += fs * 1.02;
    if (this.unit) { const f2 = H * 0.0215; ctx.font = `500 ${f2}px Playfair`; ctx.fillText(this.unit, x, y + f2 * 0.85); }
    ctx.restore();
  }
}

// ============================ MAP LABEL (serif / sans label on the ground) ============================
export function drawLabel(ctx, cam, lon, lat, text, t, t0, t1, o = {}) {
  if (t < t0 || t > t1 + 0.25) return;
  const p = project(cam, lon, lat); if (!p[2]) return;
  const W = cam.W, fs = (o.size || 0.034) * W;
  const a = clamp((t - t0) / 0.2) * (t > t1 ? 1 - clamp((t - t1) / 0.25) : 1);
  const sp = (o.track ?? 0.15) * (1 - smooth(clamp((t - t0) / 0.5)));      // tracking collapse
  ctx.save(); ctx.globalAlpha = a; ctx.font = `${o.weight || 700} ${fs}px ${o.font || 'Playfair'}`;
  ctx.letterSpacing = `${fs * ((o.spacing || 0.04) + sp)}px`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = fs * 0.3; ctx.fillStyle = o.color || '#fff';
  ctx.fillText(text, p[0] + (o.dx || 0) * W, p[1] + (o.dy || 0) * W); ctx.restore();
}

// ============================ HIGHLIGHT PULSE ============================
export function drawPulse(ctx, cam, lon, lat, t, t0, o = {}) {
  const p = project(cam, lon, lat); if (!p[2]) return;
  const W = cam.W;
  for (let k = 0; k < (o.rings || 2); k++) {
    const x = (t - t0 - k * 0.25) / (o.dur || 0.9); if (x < 0 || x > 1) continue;
    const r = (o.r0 || 0.02) * W + smooth(x) * (o.r1 || 0.12) * W;
    ctx.save(); ctx.globalAlpha = (1 - x) * 0.9; ctx.strokeStyle = o.color || '#fff'; ctx.lineWidth = W * 0.004 * (1 - x * 0.6);
    ctx.shadowColor = o.color || '#fff'; ctx.shadowBlur = W * 0.01;
    ctx.beginPath(); ctx.arc(p[0], p[1], r, 0, Math.PI * 2); ctx.stroke(); ctx.restore();
  }
}

// ============================ TRUE-SIZE GHOST (geographical comparison) ============================
// Moves a country's real outline across the sphere by a rotation (area-preserving) so sizes compare
// honestly anywhere on the globe. polys: [[ [lon,lat]... ] ...] outer rings (simplified).
function rotTo(a, b) {           // rotation matrix taking unit vector a to b (Rodrigues)
  const v = v3.cross(a, b), s = v3.len(v), c = v3.dot(a, b);
  if (s < 1e-9) return (p) => p;
  const k = v3.mul(v, 1 / s);
  return (p) => v3.add(v3.add(v3.mul(p, c), v3.mul(v3.cross(k, p), s)), v3.mul(k, v3.dot(k, p) * (1 - c)));
}
export class TrueSizeGhost {
  constructor(o) { Object.assign(this, { color: '#e8463a', alpha: 0.55, t0: 0, t1: 1e9 }, o); }
  draw(ctx, t, cam) {
    if (t < this.t0 || t > this.t1 + 0.3) return;
    const f = this.move ? smooth(clamp((t - this.move.t0) / (this.move.t1 - this.move.t0))) : 1;
    const from = ll2v(this.from[0], this.from[1]);
    const target = this.move ? v2ll(v3.norm(v3.add(v3.mul(from, 1 - f), v3.mul(ll2v(this.to[0], this.to[1]), f)))) : this.to;
    const rot = rotTo(from, ll2v(target[0], target[1]));
    const a = this.alpha * clamp((t - this.t0) / 0.25) * (t > this.t1 ? 1 - clamp((t - this.t1) / 0.3) : 1);
    const fl = popScale(t, this.t0, 0.3);
    ctx.save(); ctx.beginPath();
    for (const ring of this.polys) {
      let first = true;
      for (const [lo, la] of ring) {
        const q = v2ll(rot(ll2v(lo, la))); const p = project(cam, q[0], q[1]);
        if (!p[2]) { first = true; continue; }
        if (first) ctx.moveTo(p[0], p[1]); else ctx.lineTo(p[0], p[1]); first = false;
      }
      ctx.closePath();
    }
    ctx.globalAlpha = a * (fl > 1 ? 1 : fl); ctx.fillStyle = this.color; ctx.fill('evenodd');
    ctx.globalAlpha = Math.min(1, a * 1.6); ctx.lineWidth = Math.max(1.5, cam.W * 0.0022); ctx.strokeStyle = '#fff'; ctx.lineJoin = 'round'; ctx.stroke();
    ctx.restore();
  }
}

// ============================ PARTICLE FX ============================
// Deterministic particles (seeded): fire, smoke, dust, cloud, sparkle, impact, water ripple, snow.
// All are anchored to lon/lat (follow the camera) and sized in km so they scale with zoom like the map.
export class Particles {
  constructor(o) { Object.assign(this, { kind: 'fire', n: 40, radiusKm: 50, sizeKm: 12, t0: 0, t1: 1e9, seed: 1, intensity: 1 }, o); }
  draw(ctx, t, cam) {
    if (t < this.t0 || t > this.t1 + 1.5) return;
    const ppk = pxPerKm(cam), age = t - this.t0;
    const fade = clamp(age / 0.4) * (t > this.t1 ? 1 - clamp((t - this.t1) / 1.2) : 1);
    ctx.save(); ctx.globalCompositeOperation = this.kind === 'fire' || this.kind === 'sparkle' ? 'lighter' : 'source-over';
    for (let i = 0; i < this.n; i++) {
      const h1 = hash(this.seed * 31 + i), h2 = hash(this.seed * 17 + i * 3.1), h3 = hash(i * 7.7 + this.seed);
      const ang = h1 * Math.PI * 2, rr = Math.sqrt(h2) * this.radiusKm;
      const lon = this.lon + rr * Math.cos(ang) / (111.3 * Math.cos(this.lat * Math.PI / 180)), lat = this.lat + rr * Math.sin(ang) / 111.3;
      const p = project(cam, lon, lat); if (!p[2]) continue;
      const life = this.kind === 'fire' ? 0.9 : this.kind === 'smoke' ? 2.6 : this.kind === 'cloud' ? 6 : 1.6;
      const k = ((age + h3 * life) % life) / life;
      const sz = this.sizeKm * ppk * (0.6 + h3 * 0.8);
      let x = p[0], y = p[1], r = sz, col, al;
      switch (this.kind) {
        case 'fire': y -= k * sz * 2.2; r = sz * (1 - k * 0.7); al = (1 - k) * 0.85; col = `rgba(255,${Math.round(150 - k * 110)},${Math.round(40 - k * 30)},`; break;
        case 'smoke': y -= k * sz * 3.5; x += Math.sin(k * 3 + i) * sz * 0.4; r = sz * (0.7 + k * 1.6); al = (1 - k) * 0.38; col = 'rgba(70,66,62,'; break;
        case 'dust': x += (k - 0.5) * sz * 3; r = sz * (0.8 + k); al = (1 - k) * 0.35; col = 'rgba(214,186,140,'; break;
        case 'cloud': x += k * sz * 1.5; r = sz * 2.2; al = Math.sin(k * Math.PI) * 0.75; col = 'rgba(250,252,255,'; break;
        case 'sparkle': r = sz * 0.35 * Math.sin(k * Math.PI); al = Math.sin(k * Math.PI); col = 'rgba(255,250,220,'; break;
        case 'snow': y += k * sz * 4; r = sz * 0.25; al = Math.sin(k * Math.PI) * 0.9; col = 'rgba(255,255,255,'; break;
        case 'ripple': {
          const rad = sz * 0.5 + k * sz * 3; ctx.globalAlpha = (1 - k) * 0.6 * fade * this.intensity; ctx.strokeStyle = '#d8f6ff'; ctx.lineWidth = Math.max(1, sz * 0.08);
          ctx.beginPath(); ctx.ellipse(x, y, rad, rad * 0.55, 0, 0, Math.PI * 2); ctx.stroke(); continue;
        }
      }
      const g = ctx.createRadialGradient(x, y, 0, x, y, Math.max(r, 0.5));
      g.addColorStop(0, col + (al * fade * this.intensity).toFixed(3) + ')'); g.addColorStop(1, col + '0)');
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, Math.max(r, 0.5), 0, Math.PI * 2); ctx.fill();
    }
    ctx.restore();
  }
}
// impact: expanding ring + shock flash + debris dots
export function drawImpact(ctx, cam, lon, lat, t, t0, o = {}) {
  const x = (t - t0) / (o.dur || 0.6); if (x < 0 || x > 1) return;
  const p = project(cam, lon, lat); if (!p[2]) return; const W = cam.W, R = (o.r || 0.18) * W;
  ctx.save(); ctx.globalAlpha = (1 - x); ctx.strokeStyle = '#fff'; ctx.lineWidth = W * 0.008 * (1 - x);
  ctx.beginPath(); ctx.arc(p[0], p[1], R * smooth(x), 0, Math.PI * 2); ctx.stroke();
  const g = ctx.createRadialGradient(p[0], p[1], 0, p[0], p[1], R * 0.6);
  g.addColorStop(0, `rgba(255,255,240,${0.7 * (1 - x)})`); g.addColorStop(1, 'rgba(255,255,240,0)');
  ctx.fillStyle = g; ctx.beginPath(); ctx.arc(p[0], p[1], R * 0.6, 0, Math.PI * 2); ctx.fill();
  for (let i = 0; i < 14; i++) { const a = hash(i + 3) * 6.283, d = R * (0.2 + x * (0.6 + hash(i) * 0.6)); ctx.fillStyle = '#f3eee0'; ctx.beginPath(); ctx.arc(p[0] + Math.cos(a) * d, p[1] + Math.sin(a) * d, W * 0.004 * (1 - x), 0, 6.283); ctx.fill(); }
  ctx.restore();
}

// ============================ CHARACTER SCENE ============================
// Painted background + painted characters (supplied via REQUIRED_IMAGE_PROMPTS.md, never drawn here).
// Characters: idle breathing squash, hop on lines, small rotation sway, contact shadow, engine-drawn
// noodle arms and expression overlays are optional. Entry: zoom-through from the map (radial blur).
export class CharacterScene {
  constructor(o) { Object.assign(this, { t0: 0, t1: 1e9, chars: [], bg: null, zoomIn: 0.35 }, o); }
  draw(ctx, t, W, H) {
    if (t < this.t0 || t > this.t1) return false;
    const age = t - this.t0;
    const z = 1 + 0.6 * (1 - smooth(clamp(age / this.zoomIn)));          // arrives from the zoom-through
    const push = 1 + 0.015 * age;                                          // slow Ken-Burns push
    ctx.save(); ctx.translate(W / 2, H / 2); ctx.scale(z * push, z * push); ctx.translate(-W / 2, -H / 2);
    const s = Math.max(W / this.bg.width, H / this.bg.height);
    ctx.drawImage(this.bg, (W - this.bg.width * s) / 2, (H - this.bg.height * s) / 2, this.bg.width * s, this.bg.height * s);
    for (const c of this.chars) {
      const ch = c.h * H, cw = ch * c.img.width / c.img.height;
      let x = c.x * W, y = c.y * H;
      const br = 1 + 0.012 * Math.sin(age * 3.1 + (c.phase || 0));
      let hop = 0; for (const b of c.hops || []) { const k = (t - b) / 0.35; if (k > 0 && k < 1) hop += Math.sin(Math.PI * k) * ch * 0.05; }
      ctx.save(); ctx.fillStyle = 'rgba(0,0,0,0.28)'; ctx.filter = `blur(${(ch * 0.02).toFixed(1)}px)`;
      ctx.beginPath(); ctx.ellipse(x, y, cw * 0.42, ch * 0.035, 0, 0, Math.PI * 2); ctx.fill(); ctx.restore();
      ctx.save(); ctx.translate(x, y - hop); ctx.rotate(Math.sin(age * 1.7 + (c.phase || 0)) * 0.012); ctx.scale(1 / br, br);
      ctx.drawImage(c.img, -cw / 2, -ch, cw, ch); ctx.restore();
      for (const L of c.lines || []) if (t >= L.t0 && t <= L.t1) drawSpeech(ctx, L.text, x, y - ch * 1.02, ch * 0.2, t - L.t0, L.t1 - t, W);
    }
    ctx.restore();
    return true;
  }
}

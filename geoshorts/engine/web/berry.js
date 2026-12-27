// BERRY kit: flag characters + topic visuals. Proportions measured on 144 stills (1080x1920) of the reference channel (2026-12-27) and 8 local clips.
//   flag     rectangle 1.62:1, black frame 4.5 % of its height, NO cloth wave; 0.11-0.20 W in a crowd, 0.22-0.40 W when it talks
//   face     tall eyes (rx .165, ry .19 of the height, centres +-.215), big pupil with two highlights, tapered brows, lens-shaped dark red mouth
//   speech   Fredoka One, white, thick black outline, straight on the map, word by word, max 2 lines, small white tick above the flag
//   name     Archivo Black caps, cream, thick extrusion in a dark shade of the country colour; the letters that matter turn gold
//   caption  Roboto Bold 44 px, white, soft shadow, y 0.803
import { CAM } from './camera.js';
import { makeTales } from './globetales.js';
export const TINT = { rose: '#c9566f', mustard: '#c2a31c', purple: '#8a62b8', orange: '#cf8420', brick: '#bd4a34', pink: '#f0808f', blue: '#4d72c4', teal: '#58c4ae', yellow: '#f2c93a' };
export function makeBerry(api, o = {}) {
  const f0 = CAM.fovY, G = makeTales(api, o); if (o.globe) CAM.fovY = f0;   // globe: true = curved world with sky, normal lens (reference openings)
  const { W, H, u, clamp, lerp, sm, back, life, P } = G, SH = o.shapes || {};
  const shade = (hex, k) => { const n = parseInt(hex.slice(1), 16); return `rgb(${[n >> 16, (n >> 8) & 255, n & 255].map((v) => Math.round(v * k)).join(',')})`; };
  const step = (l, t, d) => { let v = d, t0 = -9; for (const [tt, x] of l || []) if (t >= tt) { v = x; t0 = tt; } return [v, t0]; };
  const MOOD = { calm: { b: 0, lid: 0 }, happy: { b: 0.05, lid: 0, m: 'smile' }, angry: { b: -0.5, lid: 0, m: 'flat' }, sad: { b: 0.4, lid: 0.12, m: 'frown' }, smug: { b: 0.02, lid: 0.45, m: 'smirk' }, bored: { b: 0.04, lid: 0.45, m: 'flat' }, shocked: { b: 0.22, lid: 0, m: 'open', p: 0.8 } };
  // o: {img, lon, lat, dx, dy, w (fraction of W), t0, t1, mood: [[t, name]], arms: [[t, 'down'|'up'|'wide']], look: [[t, x, y]], talk: [[a, b]], rot, seed, hat(ctx, w, h)}
  function flag(ctx, cs, t, o) {
    const a = life(t, o.t0, o.t1, 0.06, 0.18); if (a <= 0) return null; const p = o.lon === undefined ? [o.x * W, o.y * H] : P(cs, o.lon, o.lat), k = back((t - o.t0) / 0.34, 1.9);
    const talking = (o.talk || []).some(([x, y]) => t >= x && t <= y), fw = o.w * W * k * (1 + (talking ? 0.012 * Math.sin(t * 13) : 0)), fh = fw / 1.62, [mn, mt] = step(o.mood, t, 'calm'), M = MOOD[mn], arms = step(o.arms, t, 'down')[0], fr = fh * 0.045;
    const x = p[0] + (o.dx || 0) * u, y = p[1] + (o.dy || 0) * u - Math.abs(Math.sin((t + (o.seed || 0)) * 2.1)) * fh * 0.02; let lx = 0.25, ly = 0.1; for (const [tt, q, r] of o.look || []) { const s = sm((t - tt) / 0.16); lx = lerp(lx, q, s); ly = lerp(ly, r, s); }
    ctx.save(); ctx.globalAlpha = a; ctx.translate(x, y); ctx.rotate(((o.rot || 0) + (talking ? 1.6 * Math.sin(t * 9) : 0.7 * Math.sin((t + (o.seed || 0)) * 1.7))) * Math.PI / 180); ctx.scale(1 + 0.05 * Math.sin(clamp((t - mt) / 0.2) * Math.PI), 1 - 0.05 * Math.sin(clamp((t - mt) / 0.2) * Math.PI)); ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.strokeStyle = '#15110f';
    for (const s of [-1, 1]) { const w = Math.sin(t * 5 + s) * 0.02, sx = s * fw * 0.5, sy = fh * 0.12, A = { down: [[0.62, 0.22], [0.58 + w, 0.62]], up: [[0.74, 0.08], [0.72 + w, -0.72]], wide: [[0.62, 0.3], [0.92, -0.1 + w]] }[arms]; ctx.lineWidth = fh * 0.04; ctx.beginPath(); ctx.moveTo(sx, sy); ctx.quadraticCurveTo(s * fw * A[0][0], fh * A[0][1], s * fw * A[1][0], fh * A[1][1]); ctx.stroke(); }
    ctx.save(); ctx.shadowColor = 'rgba(0,0,0,0.5)'; ctx.shadowBlur = fh * 0.09; ctx.shadowOffsetX = fh * 0.06; ctx.shadowOffsetY = fh * 0.07; ctx.fillStyle = '#15110f'; ctx.fillRect(-fw / 2 - fr, -fh / 2 - fr, fw + 2 * fr, fh + 2 * fr); ctx.restore(); ctx.drawImage(o.img, -fw / 2, -fh / 2, fw, fh);
    const rx = fh * 0.165, ry = fh * 0.19, ey = -fh * 0.09, bl = ((t + (o.seed || 0) * 1.31) % 3.4) < 0.1 ? 1 : M.lid;
    for (const s of [-1, 1]) {
      const ex = s * fh * 0.215; ctx.save(); ctx.beginPath(); ctx.ellipse(ex, ey, rx, ry, 0, 0, 7); ctx.fillStyle = '#fff'; ctx.fill(); ctx.save(); ctx.clip(); const pr = rx * 0.56 * (M.p || 1), qx = ex + lx * rx * 0.42, qy = ey + ry * (0.12 + ly * 0.3); ctx.fillStyle = '#120f0e'; ctx.beginPath(); ctx.arc(qx, qy, pr, 0, 7); ctx.fill(); ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(qx + pr * 0.3, qy - pr * 0.34, pr * 0.36, 0, 7); ctx.arc(qx - pr * 0.32, qy + pr * 0.3, pr * 0.15, 0, 7); ctx.fill();
      if (bl > 0) { ctx.fillStyle = '#d3d7de'; ctx.fillRect(ex - rx, ey - ry, rx * 2, ry * 2 * bl); ctx.lineWidth = fh * 0.022; ctx.beginPath(); ctx.moveTo(ex - rx, ey - ry + ry * 2 * bl); ctx.lineTo(ex + rx, ey - ry + ry * 2 * bl); ctx.stroke(); } ctx.restore(); ctx.lineWidth = fh * 0.02; ctx.stroke(); ctx.restore();
      ctx.save(); ctx.translate(ex, ey - ry * 1.36); ctx.rotate(s * M.b); ctx.beginPath(); ctx.moveTo(-rx * 0.95, rx * 0.2); ctx.quadraticCurveTo(0, -rx * 0.3, rx * 0.95, rx * 0.2); ctx.quadraticCurveTo(0, -rx * 0.02, -rx * 0.95, rx * 0.2); ctx.fillStyle = '#15110f'; ctx.fill(); ctx.lineWidth = fh * 0.008; ctx.stroke(); ctx.restore();
    }
    const my = fh * 0.27, mw = fh * 0.15; ctx.lineWidth = fh * 0.026; ctx.beginPath();
    if (talking || M.m === 'open') { const h = talking ? 0.25 + 0.75 * Math.abs(Math.sin(t * 15)) * (0.6 + 0.4 * Math.sin(t * 6.1)) : 0.9; ctx.moveTo(-mw, my); ctx.quadraticCurveTo(0, my - mw * 0.7 * h, mw, my); ctx.quadraticCurveTo(0, my + mw * 1.1 * h, -mw, my); ctx.fillStyle = '#4a0d10'; ctx.fill(); ctx.stroke(); }
    else { const c = { smile: 0.8, frown: -0.7, smirk: 0.5 }[M.m] || 0, d = M.m === 'smirk' ? -0.3 : 0; ctx.moveTo(-mw, my - c * mw * 0.4); ctx.quadraticCurveTo(0, my + c * mw * 0.9, mw, my - c * mw * 0.4 + d * mw); ctx.stroke(); }
    if (o.hat) o.hat(ctx, fw, fh, t); ctx.restore(); return { x, y, fw, fh };
  }
  // words appear one by one. o: {lines: ['Does anybody', 'have a snack?'], t0, dur, t1, size, dy}
  function speech(ctx, t, box, o) {
    if (!box) return; const a = life(t, o.t0, o.t1, 0.01, 0.16); if (a <= 0) return; const fs = (o.size || 64) * u, lh = fs * 1.1, n = o.lines.length, all = o.lines.join(' ').split(' '), seen = Math.ceil(clamp((t - o.t0) / (o.dur || 0.8) + 0.02) * all.length); let i = 0;
    const by = o.below ? box.y + box.fh * 0.5 + fs * 1.3 : box.y - box.fh * 0.5 - fs * 0.95; ctx.save(); ctx.globalAlpha = a; ctx.font = `400 ${fs}px FredokaOne`; ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left'; ctx.lineJoin = 'round';
    const wid = Math.max(...o.lines.map((l) => ctx.measureText(l).width)), cx = clamp(box.x + (o.dx || 0) * u, wid / 2 + 34 * u, W - wid / 2 - 34 * u); const put = [];
    o.lines.forEach((l, j) => { let x = cx - ctx.measureText(l).width / 2; const y = o.below ? by + j * lh : by - (n - 1 - j) * lh; for (const w of l.split(' ')) { const age = i - seen; if (i < seen) put.push([w, x, y, i === seen - 1 ? clamp(((t - o.t0) / (o.dur || 0.8) * all.length - i) / 0.5) : 1]); x += ctx.measureText(w + ' ').width; i++; } });
    ctx.strokeStyle = '#15110f'; ctx.lineWidth = fs * 0.27; for (const [w, x, y, k] of put) { ctx.globalAlpha = a * k; ctx.strokeText(w, x, y); } ctx.fillStyle = '#fff'; for (const [w, x, y, k] of put) { ctx.globalAlpha = a * k; ctx.fillText(w, x, y); }
    ctx.globalAlpha = a; ctx.lineWidth = 6 * u; ctx.lineCap = 'round'; ctx.strokeStyle = '#fff'; ctx.beginPath(); const s = o.below ? 1 : -1; ctx.moveTo(box.x, box.y + s * (box.fh * 0.5 + fs * 0.2)); ctx.lineTo(box.x, box.y + s * (box.fh * 0.5 + fs * 0.5)); ctx.stroke(); ctx.restore();
  }
  // o: {text, hi: [from, to) letters that turn gold at hiT, fall: letters outside hi drop away at fallT, lon, lat, dx, dy, size, ext, t0, t1}
  function name(ctx, cs, t, o) {
    const a = life(t, o.t0, o.t1, 0.05, 0.2); if (a <= 0) return; const p = P(cs, o.lon, o.lat), fs = o.size * u, ext = o.ext || '#5a2430'; ctx.save(); ctx.translate(p[0] + (o.dx || 0) * u, p[1] + (o.dy || 0) * u); ctx.rotate((o.rot || 0) * Math.PI / 180); ctx.font = `400 ${fs}px Archivo`; ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic'; ctx.lineJoin = 'round';
    const L = [...o.text], sp = fs * 0.045, w = L.map((c) => ctx.measureText(c).width + sp), T = w.reduce((x, y) => x + y, 0); let x = -T / 2; const D = [];
    L.forEach((c, i) => { const k = back((t - o.t0 - i * 0.03) / 0.3, 1.8), on = o.hi && i >= o.hi[0] && i < o.hi[1], g = on ? clamp((t - o.hiT) / 0.18) : 0, f = !on && o.fallT ? Math.max(0, t - o.fallT - i * 0.04) : 0, hop = on ? Math.sin(clamp((t - o.hiT - (i - o.hi[0]) * 0.05) / 0.3) * Math.PI) * fs * 0.22 : 0; if (k > 0) D.push([c, x + w[i] / 2, -hop + f * f * 2600 * u, f * (i % 2 ? 3 : -2.4), k, g, 1 - clamp(f / 0.55)]); x += w[i]; });
    const each = (fn) => { for (const d of D) { if (d[6] <= 0) continue; ctx.save(); ctx.globalAlpha = a * d[6]; ctx.translate(d[1], d[2]); ctx.rotate(d[3]); ctx.scale(d[4], d[4]); fn(d); ctx.restore(); } };
    each((d) => { ctx.shadowColor = 'rgba(0,0,0,0.55)'; ctx.shadowBlur = fs * 0.12; ctx.shadowOffsetY = fs * 0.12; ctx.fillStyle = ext; ctx.fillText(d[0], fs * 0.03, fs * 0.12); });
    each((d) => { const n = 9, ex = d[5] > 0.5 ? (o.extHi || '#8a4a12') : ext; ctx.fillStyle = ex; ctx.strokeStyle = '#1b1113'; ctx.lineWidth = fs * 0.035; ctx.strokeText(d[0], 0, 0); ctx.strokeText(d[0], fs * 0.035, fs * 0.13); for (let i = n; i > 0; i--) ctx.fillText(d[0], fs * 0.035 * i / n, fs * 0.13 * i / n); });
    each((d) => { const g = ctx.createLinearGradient(0, -fs * 0.74, 0, 0), m = d[5]; g.addColorStop(0, m > 0.5 ? '#fff0b0' : '#fffdf6'); g.addColorStop(1, m > 0.5 ? '#f5b52e' : '#efe5cd'); ctx.fillStyle = g; ctx.fillText(d[0], 0, 0); }); ctx.restore();
  }
  // topic prop: "HELLO my name is" sticker slapped onto the map. o: {text, lon, lat, dx, dy, w (px), rot, t0, t1}
  function tag(ctx, cs, t, o) {
    const a = life(t, o.t0, o.t1, 0.04, 0.2); if (a <= 0) return; const p = P(cs, o.lon, o.lat), k = lerp(2.1, 1, sm((t - o.t0) / 0.16)) * (1 + 0.06 * Math.sin(clamp((t - o.t0 - 0.16) / 0.2) * Math.PI)), w = o.w * u, h = w * 0.66, r = w * 0.07;
    ctx.save(); ctx.globalAlpha = a; ctx.translate(p[0] + (o.dx || 0) * u, p[1] + (o.dy || 0) * u); ctx.rotate((o.rot ?? -6) * Math.PI / 180); ctx.scale(k, k); ctx.shadowColor = 'rgba(0,0,0,0.5)'; ctx.shadowBlur = w * 0.06; ctx.shadowOffsetY = w * 0.035; ctx.fillStyle = o.color || '#d8232f'; ctx.beginPath(); ctx.roundRect(-w / 2, -h / 2, w, h, r); ctx.fill(); ctx.shadowColor = 'transparent'; ctx.lineWidth = w * 0.022; ctx.strokeStyle = '#15110f'; ctx.stroke();
    ctx.fillStyle = '#fff'; ctx.fillRect(-w / 2 + w * 0.011, -h * 0.1, w * 0.978, h * 0.42); ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.font = `400 ${w * 0.17}px Archivo`; ctx.fillText('HELLO', 0, -h * 0.335); ctx.font = `700 ${w * 0.075}px Roboto`; ctx.fillText('my name is', 0, -h * 0.175); const n = Math.ceil(clamp((t - o.t0 - 0.2) / 0.3) * o.text.length); ctx.fillStyle = '#17171c'; ctx.font = `400 ${Math.min(w * 0.3, w * 1.25 / Math.max(2.6, o.text.length))}px Marker`; ctx.fillText(o.text.slice(0, n), 0, h * 0.125); ctx.restore();
  }
  // a country cut out of the map: flag inside its borders, white edge, shadow that moves away with the height
  // o: {key, img, x, y (px, centre), w (px width), rot, lift 0..1, alpha, sq}
  const LM = {}; const local = (key) => { if (LM[key]) return LM[key]; const mY = (la) => Math.log(Math.tan(Math.PI / 4 + la * Math.PI / 360)) * 180 / Math.PI, R = SH[key].map((r) => r.map(([a, b]) => [a, -mY(b)])), xs = R.flat().map((q) => q[0]), ys = R.flat().map((q) => q[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys); return (LM[key] = { R: R.map((r) => r.map(([a, b]) => [(a - (x0 + x1) / 2) / (x1 - x0), (b - (y0 + y1) / 2) / (x1 - x0)])), h: (y1 - y0) / (x1 - x0), lon: (x0 + x1) / 2, lat: (2 * Math.atan(Math.exp(-(y0 + y1) / 2 * Math.PI / 180)) - Math.PI / 2) * 180 / Math.PI, x0, x1 }); };
  function piece(ctx, o) {
    const L = local(o.key), path = () => { ctx.beginPath(); for (const r of L.R) { r.forEach((q, i) => i ? ctx.lineTo(q[0] * o.w, q[1] * o.w) : ctx.moveTo(q[0] * o.w, q[1] * o.w)); ctx.closePath(); } }, li = o.lift || 0;
    ctx.save(); ctx.globalAlpha = o.alpha ?? 1; ctx.save(); ctx.translate(o.x + li * 60 * u, o.y + li * 120 * u); ctx.rotate((o.rot || 0) * Math.PI / 180); ctx.scale(1, o.sq || 1); ctx.filter = `blur(${(3 + li * 14) * u}px)`; ctx.fillStyle = `rgba(0,0,0,${0.5 - 0.2 * li})`; path(); ctx.fill('evenodd'); ctx.restore();
    ctx.translate(o.x, o.y); ctx.rotate((o.rot || 0) * Math.PI / 180); ctx.scale(1, o.sq || 1); if (o.under) o.under(ctx, o.w, o.w * L.h); path(); ctx.save(); ctx.clip('evenodd'); const h = o.w * L.h, k = Math.max(o.w / o.img.width, h / o.img.height) * 1.02; ctx.drawImage(o.img, -o.img.width * k / 2, -o.img.height * k / 2, o.img.width * k, o.img.height * k); const g = ctx.createLinearGradient(-o.w / 2, -h / 2, o.w / 2, h / 2); g.addColorStop(0, 'rgba(255,255,255,0.22)'); g.addColorStop(0.5, 'rgba(255,255,255,0)'); g.addColorStop(1, 'rgba(0,0,0,0.25)'); ctx.fillStyle = g; ctx.fillRect(-o.w, -h, o.w * 2, h * 2); ctx.restore(); ctx.lineJoin = 'round'; ctx.lineWidth = 3.5 * u; ctx.strokeStyle = '#fff'; ctx.stroke(); ctx.restore();
  }
  // picture on the map. o: {img, lon, lat | x, y (0..1), dx, dy, h (px), rot, sx, sy, t0, t1}
  function pic(ctx, cs, t, o) { const a = life(t, o.t0, o.t1, 0.05, 0.18); if (a <= 0) return; const p = o.lon === undefined ? [o.x * W, o.y * H] : P(cs, o.lon, o.lat), k = back((t - o.t0) / 0.32, 1.9), h = o.h * u * k, w = h * o.img.width / o.img.height; ctx.save(); ctx.globalAlpha = a * (o.alpha ?? 1); ctx.translate(p[0] + (o.dx || 0) * u, p[1] + (o.dy || 0) * u); ctx.rotate((o.rot || 0) * Math.PI / 180); ctx.scale(o.sx || 1, o.sy || 1); ctx.shadowColor = 'rgba(0,0,0,0.45)'; ctx.shadowBlur = 16 * u; ctx.shadowOffsetY = 8 * u; ctx.drawImage(o.img, -w / 2, -h / 2, w, h); ctx.restore(); }
  function captions(words) { const c = G.captions(words, []); return { draw(ctx, t) { c.draw(ctx, t); } }; }
  function cap(ctx, text) { ctx.save(); ctx.font = `700 ${44 * u}px Roboto`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.shadowColor = 'rgba(0,0,0,0.9)'; ctx.shadowBlur = 9 * u; ctx.shadowOffsetY = 2 * u; ctx.fillStyle = '#fff'; ctx.fillText(text, W / 2, 0.803 * H); ctx.fillText(text, W / 2, 0.803 * H); ctx.restore(); }
  return { ...G, G, piece, local, pic, flag, speech, name, tag, cap, shade, TINT };
}

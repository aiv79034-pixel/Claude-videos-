// Munch kit: countries that really get eaten. Flag characters whose whole flag is a jaw, satellite-textured land pieces
// (the ground itself moves, not only the highlight), noodle slurp, inhale into chunks, crumbs. Pure functions of t.
// The hole that stays behind is drawn by the shader: st.sea(code, amount, {bites, refill}) + st.params.bites.
import { project } from './camera.js';
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), lerp = (a, b, f) => a + (b - a) * f;
const smooth = (x) => { x = clamp(x); return x * x * (3 - 2 * x); }, minjerk = (x) => { x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10); };
const rnd = (i) => { const s = Math.sin(i * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };

export function makeMunch(api, { shapes }) {
  const { W, H, S2, manifest } = api, cache = {}, u = W / 1080;
  const rings = {}; const ringsOf = (k) => (rings[k] = rings[k] || (() => { const R = shapes[k], x = R.flat().map((p) => p[0]), wrap = Math.max(...x) - Math.min(...x) > 300; return R.map((r) => r.map(([a, b]) => [wrap && a < 0 ? a + 360 : a, b])); })());
  const box = (R) => { let a = 1e9, b = -1e9, c = 1e9, d = -1e9; for (const r of R) for (const [x, y] of r) { a = Math.min(a, x); b = Math.max(b, x); c = Math.min(c, y); d = Math.max(d, y); } return [a, b, c, d]; };
  const img = (n) => (cache[n] = cache[n] || api.image(`/build/${api.projectName}/tex/${n}.jpg`));

  // satellite ground of a country, tinted exactly like the shader does it. sub = ring list (default: the whole country)
  async function land(key, color, alpha = 0.66, { sub, max = 1400, cap = 9 } = {}) {
    const R = sub || ringsOf(key), bb = box(R), pad = Math.max(bb[1] - bb[0], bb[3] - bb[2]) * 0.03, b = [bb[0] - pad, bb[1] + pad, bb[2] - pad, bb[3] + pad];
    let best = null, bs = 1e9; for (const r of manifest.regions) { const q = r.bbox, dp = (q[1] - q[0]) / r.size[0]; if (q[0] <= bb[0] && q[1] >= bb[1] && q[2] <= bb[2] && q[3] >= bb[3] && dp < bs) { best = r; bs = dp; } }
    best = best || { name: 'globe', bbox: [-180, 180, -90, 90], size: [8192, 4096] }; const I = await img(best.name), q = best.bbox, kx = I.width / (q[1] - q[0]), ky = I.height / (q[3] - q[2]);
    const w = (b[1] - b[0]) * kx, h = (b[3] - b[2]) * ky, s = Math.min(1, max / Math.max(w, h)), c = new OffscreenCanvas(Math.max(8, Math.ceil(w * s)), Math.max(8, Math.ceil(h * s))), g = c.getContext('2d', { willReadFrequently: true });
    g.imageSmoothingQuality = 'high'; for (const o of best.name === 'globe' ? [0, 360] : [0]) g.drawImage(I, (q[0] + o - b[0]) * kx * s, (b[3] - q[3]) * ky * s, I.width * s, I.height * s);
    if (color) { const n = parseInt(color.slice(1), 16), C = [n >> 16 & 255, n >> 8 & 255, n & 255], D = g.getImageData(0, 0, c.width, c.height), d = D.data;
      for (let i = 0; i < d.length; i += 4) { const L = Math.min(cap, (0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2]) / 255), k = 0.5 + 0.48 * L / 0.36; for (let j = 0; j < 3; j++) d[i + j] = Math.min(255, lerp(d[i + j], C[j] * k, alpha) * 1.04); }
      g.putImageData(D, 0, 0); }
    return { c, box: b, rings: R, color: color || '#8a7a55', center: [(bb[0] + bb[1]) / 2, (bb[2] + bb[3]) / 2] };
  }
  const trace = (ctx, R, map) => { for (const r of R) { r.forEach((ll, i) => { const p = map(ll); i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]); }); ctx.closePath(); } };
  // image mesh: every cell is placed by `map(lon,lat)`, so the ground bends with any warp
  function mesh(ctx, L, map, n = 14, win = null) {
    const [a, b, c, d] = L.box, iw = L.c.width / n, ih = L.c.height / n, P = [];
    for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) P.push(map([lerp(a, b, i / n), lerp(d, c, j / n)]));
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
      if (win && (lerp(a, b, (i + 1) / n) < win[0] || lerp(a, b, i / n) > win[1] || lerp(d, c, j / n) < win[2] || lerp(d, c, (j + 1) / n) > win[3])) continue;
      const p = P[j * (n + 1) + i], q = P[j * (n + 1) + i + 1], r = P[(j + 1) * (n + 1) + i], s = P[(j + 1) * (n + 1) + i + 1];
      const ax = (q[0] - p[0] + s[0] - r[0]) / 2, ay = (q[1] - p[1] + s[1] - r[1]) / 2, bx = (r[0] - p[0] + s[0] - q[0]) / 2, by = (r[1] - p[1] + s[1] - q[1]) / 2; if (Math.hypot(ax, ay) < 0.05 && Math.hypot(bx, by) < 0.05) continue;
      const e = 0.8, ex = 1 + 2 * e / Math.max(Math.hypot(ax, ay), 1), ey = 1 + 2 * e / Math.max(Math.hypot(bx, by), 1), mx = (p[0] + q[0] + r[0] + s[0]) / 4, my = (p[1] + q[1] + r[1] + s[1]) / 4;
      ctx.save(); ctx.transform(ax * ex / iw, ay * ex / iw, bx * ey / ih, by * ey / ih, mx - (ax * ex + bx * ey) / 2, my - (ay * ex + by * ey) / 2); ctx.drawImage(L.c, i * iw, j * ih, iw, ih, 0, 0, iw, ih); ctx.restore();
    }
  }
  function piece(ctx, L, map, { shadow = 0, n = 14, line = 3 } = {}) {
    const path = new Path2D(); trace(path, L.rings, map);   // Path2D: a plain canvas path is corrupted by the mesh transforms
    if (shadow > 0) { ctx.save(); ctx.filter = `blur(${(5 + 16 * shadow) * u}px)`; ctx.fillStyle = `rgba(0,0,0,${0.5 * Math.min(1, shadow)})`; ctx.translate(14 * shadow * u, 46 * shadow * u); ctx.fill(path, 'evenodd'); ctx.restore(); }
    ctx.save(); ctx.save(); ctx.clip(path, 'evenodd'); mesh(ctx, L, map, n); ctx.restore();
    if (line) { ctx.lineJoin = 'round'; ctx.strokeStyle = 'rgba(255,255,255,0.95)'; ctx.lineWidth = line * u; ctx.stroke(path); } ctx.restore();
  }
  // noodle: the piece is pulled into the point M; s 0..1. Near the mouth it is squeezed thin and wiggles
  function noodle(cam, t, M, L, s) {
    const pr = (ll) => project(cam, ll[0], ll[1]), c = pr(L.center), ang = Math.atan2(c[1] - M[1], c[0] - M[0]), ca = Math.cos(ang), sa = Math.sin(ang); let far = 1; for (const r of L.rings) for (const ll of r) { const p = pr(ll); far = Math.max(far, (p[0] - M[0]) * ca + (p[1] - M[1]) * sa); }
    const S = s * (far + 10 * u), Z = far * 0.75;
    return (ll) => { const p = pr(ll), dx = p[0] - M[0], dy = p[1] - M[1], a0 = dx * ca + dy * sa, b0 = -dx * sa + dy * ca, a = Math.max(0, a0 - S), k = smooth(s / 0.16), q = lerp(1, (0.07 + 0.93 * smooth(a / Z)) * (1 - 0.5 * s), k), b = b0 * q + Math.sin(a / (46 * u) - t * 26) * 10 * u * k * (1 - smooth(a / Z)) * (a > 0 ? 1 : 0);
      return [M[0] + a * ca - b * sa, M[1] + a * sa + b * ca]; };
  }
  // inhale: jittered cells of the country fly into the mouth, nearest first. front(t) = radius in km already loose
  function inhale(L, nx, ny, from) {
    const [a, b, c, d] = L.box, V = []; for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) { const k = j * 97 + i, e = i === 0 || i === nx || j === 0 || j === ny ? 0 : 0.36; V.push([lerp(a, b, (i + (rnd(k) - 0.5) * 2 * e) / nx), lerp(d, c, (j + (rnd(k + 500) - 0.5) * 2 * e) / ny)]); }
    const cells = []; for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const q = [V[j * (nx + 1) + i], V[j * (nx + 1) + i + 1], V[(j + 1) * (nx + 1) + i + 1], V[(j + 1) * (nx + 1) + i]], bx = box([q]), m = [(bx[0] + bx[1]) / 2, (bx[2] + bx[3]) / 2];
      const inside = L.rings.some((r) => r.some(([x, y]) => x > bx[0] && x < bx[1] && y > bx[2] && y < bx[3]) || pip(m, r)); if (inside) cells.push({ q, bx, m, km: api.gcDistKm(from, m), i: cells.length }); }
    const far = Math.max(...cells.map((k) => k.km)) + 1;
    return { far, draw(ctx, cam, t, t0, t1, M) {
      const pr = (ll) => project(cam, ll[0], ll[1]), all = new Path2D(); trace(all, L.rings, pr); const T = (k) => lerp(t0, t1 - 0.55, k.km / far) + rnd(k.i) * 0.06;
      const still = new Path2D(), loose = []; for (const k of cells) { const x = (t - T(k)) / 0.55; if (x <= 0) trace(still, [k.q], pr); else if (x < 1) loose.push([k, x]); }
      ctx.save(); ctx.clip(all, 'evenodd'); ctx.save(); ctx.clip(still); mesh(ctx, L, pr, 26); ctx.restore(); ctx.strokeStyle = 'rgba(255,255,255,0.9)'; ctx.lineWidth = 2.4 * u; ctx.stroke(still); ctx.restore();
      loose.sort((p, q) => p[1] - q[1]);
      for (const [k, x] of loose) { const c = pr(k.m), e = x * x * (1.6 - 0.6 * x), up = Math.sin(Math.PI * Math.min(1, x * 1.15)) * 90 * u * (rnd(k.i + 9) - 0.3), z = (1 + 0.18 * Math.sin(Math.PI * Math.min(1, x * 2))) * (1 - 0.86 * e);
        const cell = new Path2D(); trace(cell, [k.q], pr); ctx.save(); ctx.translate(lerp(c[0], M[0], e), lerp(c[1], M[1], e) - up); ctx.rotate((rnd(k.i + 3) - 0.5) * 5 * e); ctx.scale(z, z); ctx.translate(-c[0], -c[1]);
        ctx.clip(all, 'evenodd'); ctx.save(); ctx.clip(cell); mesh(ctx, L, pr, 26, k.bx); ctx.restore(); ctx.lineWidth = 3.4 * u; ctx.strokeStyle = 'rgba(255,240,215,0.95)'; ctx.stroke(cell); ctx.restore(); } } };
  }
  const pip = (p, r) => { let o = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) if ((r[i][1] > p[1]) !== (r[j][1] > p[1]) && p[0] < (r[j][0] - r[i][0]) * (p[1] - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]) o = !o; return o; };

  // crumbs that spray out of a bite. o: {t0, x, y, color, n, seed, size, dir}
  function crumbs(ctx, t, o) {
    const a = t - o.t0; if (a < 0 || a > 0.95) return; const sz = (o.size || 1) * u; ctx.save(); ctx.lineJoin = 'round';
    for (let i = 0; i < (o.n || 16); i++) { const s = o.seed * 31 + i, an = (o.dir ?? -Math.PI / 2) + (rnd(s) - 0.5) * 3.4, v = (420 + 760 * rnd(s + 1)) * sz, x = o.x + Math.cos(an) * v * a * (1 - 0.35 * a), y = o.y + Math.sin(an) * v * a + 1500 * sz * a * a, r = (7 + 19 * rnd(s + 2)) * sz * (1 - smooth((a - 0.55) / 0.4)); if (r < 0.4) continue;
      ctx.save(); ctx.translate(x, y); ctx.rotate(a * (rnd(s + 3) - 0.5) * 18); ctx.beginPath(); for (let k = 0; k < 6; k++) { const q = k / 6 * 2 * Math.PI, rr = r * (0.7 + 0.5 * rnd(s * 7 + k)); k ? ctx.lineTo(Math.cos(q) * rr, Math.sin(q) * rr) : ctx.moveTo(rr, 0); } ctx.closePath();
      ctx.fillStyle = i % 4 === 0 ? '#e9cd9a' : o.color; ctx.fill(); ctx.lineWidth = 2.2 * u; ctx.strokeStyle = 'rgba(20,14,8,0.75)'; ctx.stroke(); ctx.restore(); }
    ctx.restore();
  }

  // the eater: the flag is a pair of jaws hinged at the back. o: {img, x, y, w, open 0..1, flip, rot, fat 0..1, mood, inside(ctx, cx, cy, r), drool, lick, legs, sq}
  function eater(ctx, t, o) {
    const w = o.w * (o.s ?? 1), h = w / 1.5; if (w < 2) return; const open = clamp(o.open || 0), fat = o.fat || 0, lw = Math.max(1.6 * u, h * 0.045), hx = -w * 0.4, up = open * 0.62, dn = open * 0.5, sq = 1 + (o.sq || 0);
    const bul = (q) => 1 + fat * 0.42 * Math.sin(Math.PI * clamp(q)); ctx.save(); ctx.translate(o.x, o.y); ctx.rotate(o.rot || 0); if (o.flip) ctx.scale(-1, 1); ctx.scale(sq, 2 - sq); ctx.lineJoin = ctx.lineCap = 'round';
    ctx.save(); ctx.filter = `blur(${h * 0.09}px)`; ctx.fillStyle = 'rgba(0,0,0,0.38)'; ctx.beginPath(); ctx.ellipse(h * 0.08, h * 0.16, w * 0.53, h * 0.52 * bul(0.5) * (1 + open * 0.35), 0, 0, 7); ctx.fill(); ctx.restore();
    const run = (o.legs ?? 1) * Math.sin(t * 24); ctx.strokeStyle = '#111'; ctx.lineWidth = lw * 1.05;   // stubby legs + arms
    for (const s of [-1, 1]) { const bx = s * w * 0.16 - w * 0.05, by = h * 0.42 * bul(0.5); ctx.beginPath(); ctx.moveTo(bx, by); ctx.lineTo(bx + s * run * w * 0.05, by + h * 0.3); ctx.lineTo(bx + s * run * w * 0.05 + w * 0.06, by + h * 0.3); ctx.stroke(); }
    ctx.beginPath(); ctx.moveTo(-w * 0.44, h * 0.02); ctx.quadraticCurveTo(-w * 0.68, -h * 0.05, -w * 0.62, -h * (0.42 + 0.1 * Math.sin(t * 13))); ctx.stroke();
    const strips = 26, half = (dir) => {   // dir -1 = upper jaw, 1 = lower jaw
      ctx.save(); ctx.translate(hx, 0); ctx.rotate(dir < 0 ? -up : dn); ctx.translate(-hx, 0); const ih = o.img.height / 2, edge = (q) => dir * h / 2 * bul(q);
      const n = 6, th = h * 0.17 * smooth(open * 5); if (th > 0.5) { ctx.fillStyle = '#fff'; ctx.strokeStyle = '#111'; ctx.lineWidth = lw * 0.55; for (let i = 0; i < n; i++) { const x0 = lerp(-w * 0.2, w * 0.49, (i + (dir > 0 ? 0.12 : 0)) / n), tw = w * 0.105; ctx.beginPath(); ctx.moveTo(x0, dir * h * 0.01); ctx.lineTo(x0 + tw, dir * h * 0.01); ctx.quadraticCurveTo(x0 + tw * 0.75, -dir * th * 0.8, x0 + tw * 0.5, -dir * th); ctx.quadraticCurveTo(x0 + tw * 0.25, -dir * th * 0.8, x0, dir * h * 0.01); ctx.fill(); ctx.stroke(); } }
      for (let i = 0; i < strips; i++) { const q0 = i / strips, q1 = (i + 1) / strips, s0 = o.flip ? 1 - q1 : q0, e = edge((q0 + q1) / 2), x0 = -w / 2 + q0 * w, sw = w / strips + 0.7;
        ctx.save(); if (o.flip) { ctx.translate(x0 * 2 + w / strips, 0); ctx.scale(-1, 1); } ctx.drawImage(o.img, s0 * o.img.width, dir < 0 ? 0 : ih, o.img.width / strips, ih, x0, Math.min(0, e), sw, Math.abs(e)); ctx.restore();
        const sh = Math.cos(t * 4.2 - q0 * 5.5) * 0.08 - fat * 0.25 * (Math.abs(q0 - 0.42) - 0.2); ctx.fillStyle = sh > 0 ? `rgba(255,255,255,${sh})` : `rgba(0,0,0,${-sh})`; ctx.fillRect(x0, Math.min(0, e), sw, Math.abs(e)); }
      ctx.beginPath(); ctx.moveTo(-w / 2, 0); for (let i = 0; i <= strips; i++) ctx.lineTo(-w / 2 + i / strips * w, edge(i / strips)); ctx.lineTo(w / 2, 0); ctx.closePath(); ctx.lineWidth = lw; ctx.strokeStyle = '#111'; ctx.stroke();
      if (dir < 0) face(ctx, t, o, w, h, lw, bul(0.5)); ctx.restore(); };
    if (open > 0.015) { const tip = (a, r) => [hx + Math.cos(a) * r, Math.sin(a) * r], R = w * 0.9, A = tip(-up, R), B = tip(dn, R), mth = () => { ctx.beginPath(); ctx.moveTo(-w * 0.47, -h * 0.06); ctx.lineTo(...A); ctx.quadraticCurveTo(w * 0.42, 0, ...B); ctx.lineTo(-w * 0.47, h * 0.06); ctx.closePath(); };
      mth(); const g = ctx.createLinearGradient(-w * 0.4, 0, w * 0.5, 0); g.addColorStop(0, '#1c0407'); g.addColorStop(1, '#8c1c26'); ctx.fillStyle = g; ctx.fill(); ctx.lineWidth = lw; ctx.strokeStyle = '#111'; ctx.stroke();
      ctx.save(); mth(); ctx.clip(); ctx.save(); ctx.translate(hx, 0); ctx.rotate(dn * 0.72); ctx.fillStyle = '#ec5b6b'; ctx.beginPath(); ctx.ellipse(w * 0.36, h * 0.03, w * 0.36, h * 0.1, 0, 0, 7); ctx.fill(); ctx.restore();
      if (o.inside) { ctx.save(); if (o.flip) ctx.scale(-1, 1); o.inside(ctx, (o.flip ? -1 : 1) * w * 0.15, 0, h * Math.sin(up + dn) * 0.62); ctx.restore(); } ctx.restore(); }
    half(1); half(-1);
    if (open <= 0.03) { ctx.beginPath(); ctx.moveTo(-w * 0.2, 0); ctx.quadraticCurveTo(w * 0.15, h * 0.05, w * 0.5, -h * 0.01); ctx.lineWidth = lw * 1.1; ctx.strokeStyle = '#111'; ctx.stroke(); }
    if (o.lick) { const k = Math.sin(t * 9) * 0.5 + 0.5; ctx.beginPath(); ctx.moveTo(w * 0.24, h * 0.01); ctx.quadraticCurveTo(w * (0.36 + 0.12 * k), h * 0.34, w * (0.42 + 0.1 * k), h * (0.16 - 0.24 * k)); ctx.quadraticCurveTo(w * 0.4, h * 0.05, w * 0.4, 0); ctx.closePath(); ctx.fillStyle = '#ec5b6b'; ctx.fill(); ctx.lineWidth = lw * 0.7; ctx.stroke(); }
    if (o.drool) for (const i of [0, 1]) { const a = (t * 1.1 + i * 0.5) % 1, x = w * (0.34 + 0.1 * i), y = h * (0.02 + 0.5 * a * a), r = h * 0.05 * (1 - 0.4 * a); ctx.beginPath(); ctx.moveTo(x, y - r * 2.4); ctx.quadraticCurveTo(x + r * 1.5, y, x, y + r); ctx.quadraticCurveTo(x - r * 1.5, y, x, y - r * 2.4); ctx.fillStyle = 'rgba(150,215,255,0.95)'; ctx.fill(); ctx.lineWidth = lw * 0.4; ctx.stroke(); }
    ctx.restore();
  }
  const MOOD = { hungry: [0.32, 0.5, 0.35, 0], happy: [-0.1, 0.52, 0.1, 0], full: [-0.15, 0.4, 0, 0.5], nervous: [-0.42, 0.26, 0.3, 0], shocked: [-0.25, 0.3, 0, 0], evil: [0.42, 0.42, 0.45, 0.26] };
  function face(ctx, t, o, w, h, lw, b) {
    const [br, pu, lk, lid0] = MOOD[o.mood || 'hungry'] || MOOD.hungry, er = h * 0.15, y = -h * 0.29 * b, lid = Math.max(lid0, ((t * 0.9 + (o.seed || 0)) % 3.7) < 0.09 ? 0.92 : 0);
    for (const s of [-1, 1]) { const x = w * 0.1 + s * h * 0.19; const eye = () => { ctx.beginPath(); ctx.ellipse(x, y, er, er * 1.1, 0, 0, 7); };
      eye(); ctx.fillStyle = '#fff'; ctx.fill(); ctx.save(); ctx.clip(); ctx.fillStyle = '#111'; ctx.beginPath(); ctx.arc(x + lk * er * 0.9, y + er * 0.12, er * pu, 0, 7); ctx.fill(); ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(x + lk * er * 0.9 - er * 0.16, y - er * 0.06, er * pu * 0.3, 0, 7); ctx.fill();
      if (lid) { ctx.fillStyle = '#d9d9d9'; ctx.fillRect(x - er, y - er * 1.15, er * 2, er * 2.3 * lid); ctx.fillStyle = '#111'; ctx.fillRect(x - er, y - er * 1.15 + er * 2.3 * lid, er * 2, lw * 0.5); } ctx.restore(); eye(); ctx.lineWidth = lw * 0.6; ctx.strokeStyle = '#111'; ctx.stroke();
      ctx.save(); ctx.translate(x, y - er * 1.42); ctx.rotate(-s * br); ctx.beginPath(); ctx.moveTo(-er * 0.95, 0); ctx.quadraticCurveTo(0, -er * 0.25, er * 0.95, 0); ctx.lineWidth = lw * 1.05; ctx.stroke(); ctx.restore(); }
  }
  // bite schedule: bites [{t, lon, lat, km, w}] -> where the eater is and how far its mouth is open (snaps shut exactly at each t)
  function chomp(t, B, o) {   // o: {t0, lon, lat, w} start; returns {lon, lat, w, open, flip, dir}
    let a = { t: o.t0, lon: o.lon, lat: o.lat, w: o.w }, i = 0; while (i < B.length && t >= B[i].t) a = B[i++]; const b = B[Math.min(i, B.length - 1)], x = i < B.length ? clamp((t - a.t) / (b.t - a.t)) : 1, e = minjerk(x), since = i ? t - B[i - 1].t : 9;
    const open = i < B.length ? smooth(x / 0.45) * (1 - Math.pow(clamp((x - 0.72) / 0.28), 3)) : 0;
    return { lon: lerp(a.lon, b.lon, e), lat: lerp(a.lat, b.lat, e), w: lerp(a.w, b.w, e), open, n: i, since, sq: 0.16 * Math.sin(since * 22) * Math.exp(-since * 9) };
  }
  const bitesAt = (t, B) => B.filter((b) => t >= b.t).map((b) => ({ lon: b.lon, lat: b.lat, km: b.km * (1 - Math.pow(1 - clamp((t - b.t) / 0.09), 2)) }));
  return { ringsOf, land, piece, mesh, noodle, inhale, crumbs, eater, chomp, bitesAt, rnd, smooth, minjerk, clamp, lerp };
}

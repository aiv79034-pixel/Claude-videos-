// Atlas kit ("map puzzle" style, Dec 2026). Built from measurements of 99 still frames of the user's reference channel:
//   camera      flat Mercator, ~14 deg tilt, 3-4.5 deg roll, always gliding (no cuts)
//   map         same NASA imagery through a fitted colour transform (assets/grade/mapclean.json), borders thin blue-white
//   highlight   colour floods the country from one point with a soft edge, then a white (or yellow) edge with a glow in the
//               fill colour, and a drop shadow so the country looks lifted
//   labels      Title Case, Libre Franklin / Montserrat ExtraBold, white, soft dark drop shadow, lying with the map roll,
//               fade in place (~0.2 s, tiny scale)
//   numbers     yellow Montserrat Black; route stops = navy disc, white ring, yellow digit
//   routes      thick yellow tube with dark edge, or a cream line with orange glow and a bright head
//   captions    Roboto SemiBold 52 px @1920, baseline block at 0.7125 H, the whole chunk fades in
// Only the in-between frames prove the fades and wipes; their exact durations are our choice until a real clip is measured.
export const AC = { red: '#d5101f', blue: '#0b7fb8', navy: '#17457c', green: '#1fc022', gold: '#e3bf16', yellow: '#ffea00', dark: '#0a1420' };

export function makeAtlas(api, { shapes = {}, images = {} } = {}) {
  const { W, H } = api, u = H / 1920;
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), lerp = (a, b, k) => a + (b - a) * k;
  const sm = (x) => { x = clamp(x); return x * x * (3 - 2 * x); }, out3 = (x) => 1 - (1 - clamp(x)) ** 3;
  const back = (x, s = 1.7) => { x = clamp(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2; };
  const life = (t, t0, t1 = 1e9, fi = 0.2, fo = 0.25) => clamp((t - t0) / fi) * (1 - clamp((t - t1) / fo));
  const P = (cam, lo, la) => api.project(cam, lo, la);
  const rings = (k) => shapes[k] || [];
  function path(ctx, cam, key) { ctx.beginPath(); for (const r of rings(key)) { r.forEach(([a, b], i) => { const p = P(cam, a, b); i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]); }); ctx.closePath(); } }
  const mapAngle = (cam, lo, la) => { const a = P(cam, lo - 0.2, la), b = P(cam, lo + 0.2, la); return Math.atan2(b[1] - a[1], b[0] - a[0]); };

  // ---------- smooth camera: keys are joined by eased moves, then the whole track is low-pass filtered, so it never stops dead ----------
  function camera(keys, dur, sigma = 0.22) {
    const mY = (la) => Math.log(Math.tan(Math.PI / 4 + la * Math.PI / 360)), iY = (y) => (2 * Math.atan(Math.exp(y)) - Math.PI / 2) * 180 / Math.PI;
    const F = 60, n = Math.ceil(dur * F) + 2, f = ['lon', 'y', 's', 'tilt', 'roll'], K = keys.map((k) => ({ tilt: 14, roll: 0, ...k, y: mY(k.lat), s: Math.log(k.span / Math.cos(k.lat * Math.PI / 180)) }));
    const raw = Array.from({ length: n }, (_, i) => {
      const t = i / F; let j = 0; while (j < K.length - 1 && K[j + 1].t <= t) j++;
      const a = K[j], b = K[Math.min(j + 1, K.length - 1)], k = b === a ? 0 : sm((t - a.t) / (b.t - a.t));
      const o = f.map((q) => lerp(a[q], b[q], k)); if (b.hop && b !== a) o[2] += b.hop * Math.sin(Math.PI * k) ** 2; return o;
    });
    const R = Math.ceil(sigma * 3 * F), w = Array.from({ length: 2 * R + 1 }, (_, i) => Math.exp(-(((i - R) / F / sigma) ** 2) / 2)), ws = w.reduce((a, b) => a + b, 0);
    const T = raw.map((_, i) => f.map((__, c) => { let s = 0; for (let j = -R; j <= R; j++) s += w[j + R] * raw[clamp(i + j, 0, n - 1)][c]; return s / ws; }));
    return { at(t) {
      const x = clamp(t * F, 0, n - 1.001), i = Math.floor(x), k = x - i, v = f.map((_, c) => lerp(T[i][c], T[i + 1][c], k)), lat = iY(v[1]);
      return { lon: v[0], lat, span: Math.exp(v[2]) * Math.cos(lat * Math.PI / 180) * (1 + 0.006 * Math.sin(t * 0.9)), tilt: v[3], roll: v[4] + 0.35 * Math.sin(t * 0.55), heading: 0 };
    } };
  }

  // ---------- highlight ----------
  // shader part: colour floods out of `seed`. o: {code, color, seed, t0, t1, alpha, r (km to cover), dur, flag, bbox}
  const mixHex = (a, b, k) => { const p = (h) => { const n = parseInt(h.slice(1), 16); return [n >> 16, n >> 8 & 255, n & 255]; }, x = p(a), y = p(b); return '#' + x.map((v, i) => Math.round(lerp(v, y[i], k)).toString(16).padStart(2, '0')).join(''); };
  // o.color may be a list of [time, colour]: the country changes colour in place (0.35 s), it never goes bare
  const colAt = (c, t) => { if (!Array.isArray(c)) return c; let v = c[0][1]; for (let i = 1; i < c.length; i++) if (t > c[i][0]) v = mixHex(v, c[i][1], sm((t - c[i][0]) / 0.35)); return v; };
  function flood(st, t, o) {
    const a = life(t, o.t0, o.t1, 0.12, o.fo ?? 0.3); if (a <= 0) return;
    const r = o.r * out3((t - o.t0) / (o.dur ?? 0.7)) * 1.12;
    if (o.flag !== undefined) st.flagFill(o.code, o.flag, 0.96 * a, 1.0, o.bbox, 0.35); else st.fill(o.code, colAt(o.color, t), (o.alpha ?? 0.92) * a);
    st.grow(o.code, { seed: o.seed, radius: r, noise: o.r * 0.05, feather: o.r * (o.soft ?? 0.11) });
  }
  // 2D part: drop shadow outside the shape + glow + edge. o: {key, t0, t1, glow, edge, w, lift}
  function edge(ctx, cam, t, o) {
    const a = life(t, o.t0, o.t1, 0.35, 0.3) * (o.alpha ?? 1); if (a <= 0) return;
    ctx.save(); ctx.lineJoin = 'round';
    if (o.lift !== 0) {
      ctx.save(); path(ctx, cam, o.key); ctx.rect(-50, -50, W + 100, H + 100); ctx.clip('evenodd');
      ctx.globalAlpha = a; ctx.shadowColor = 'rgba(0,0,0,0.75)'; ctx.shadowBlur = 22 * u; ctx.shadowOffsetX = 5 * u; ctx.shadowOffsetY = 12 * u * (o.lift ?? 1); path(ctx, cam, o.key); ctx.fillStyle = '#000'; ctx.fill(); ctx.restore();
    }
    if (o.paint) { ctx.save(); ctx.globalAlpha = a * 0.8; ctx.fillStyle = o.paint; path(ctx, cam, o.key); ctx.fill('evenodd'); ctx.restore(); }
    const w = (o.w ?? 4) * u; if (o.glow) o = { ...o, glow: colAt(o.glow, t) };
    if (o.glow) { ctx.globalAlpha = a * 0.85; ctx.shadowColor = o.glow; ctx.shadowBlur = 26 * u; ctx.strokeStyle = o.glow; ctx.lineWidth = w * 1.9; path(ctx, cam, o.key); ctx.stroke(); ctx.shadowBlur = 12 * u; ctx.stroke(); }
    ctx.globalAlpha = a; ctx.shadowColor = o.glow || 'rgba(255,255,255,0.5)'; ctx.shadowBlur = 5 * u; ctx.strokeStyle = o.edge || '#fff'; ctx.lineWidth = w; path(ctx, cam, o.key); ctx.stroke();
    ctx.restore();
  }

  // ---------- text ----------
  function text(ctx, s, x, y, o = {}) {
    const fs = (o.size ?? 64) * u; ctx.save(); ctx.globalAlpha = o.alpha ?? 1; ctx.translate(x, y); if (o.rot) ctx.rotate(o.rot); if (o.scale) ctx.scale(o.scale, o.scale);
    ctx.font = `${o.italic ? 'italic ' : ''}${o.weight ?? 800} ${fs}px ${o.font || 'Franklin'}`; ctx.textAlign = o.align || 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = o.color || '#fff';
    ctx.shadowColor = 'rgba(0,0,0,0.75)'; ctx.shadowBlur = fs * 0.20; ctx.shadowOffsetX = fs * 0.03; ctx.shadowOffsetY = fs * 0.07; ctx.fillText(s, 0, 0);
    ctx.shadowColor = 'rgba(0,0,0,0.9)'; ctx.shadowBlur = fs * 0.05; ctx.shadowOffsetX = fs * 0.02; ctx.shadowOffsetY = fs * 0.045; ctx.fillText(s, 0, 0);
    const w = ctx.measureText(s).width; ctx.restore(); return w;
  }
  // name lying with the map. o: {text, lon, lat, t0, t1, size, color, turn (deg), dx, dy, type (s: letters type on)}
  function label(ctx, cam, t, o) {
    const a = life(t, o.t0, o.t1, 0.2, 0.22); if (a <= 0) return; const p = P(cam, o.lon, o.lat);
    const s = o.type ? o.text.slice(0, Math.ceil(o.text.length * clamp((t - o.t0) / o.type))) : o.text;
    text(ctx, s, p[0] + (o.dx || 0) * u, p[1] + (o.dy || 0) * u, { size: o.size, color: o.color, font: o.font, weight: o.weight, alpha: a, scale: 0.9 + 0.1 * out3((t - o.t0) / 0.28), rot: mapAngle(cam, o.lon, o.lat) + (o.turn || 0) * Math.PI / 180 });
  }
  // yellow number + white words, optional hand-drawn yellow underline ("2 US states"). o: {num, text, lon, lat, t0, t1, size, under (t)}
  function stat(ctx, cam, t, o) {
    const a = life(t, o.t0, o.t1, 0.18, 0.25); if (a <= 0) return; const p = P(cam, o.lon, o.lat), fs = (o.size ?? 90), k = 0.75 + 0.25 * back((t - o.t0) / 0.32);
    ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(mapAngle(cam, o.lon, o.lat)); ctx.scale(k, k);
    ctx.font = `900 ${fs * 1.35 * u}px Montserrat`; const w1 = ctx.measureText(o.num).width; ctx.font = `800 ${fs * u}px Franklin`; const w2 = ctx.measureText(o.text).width, g = fs * 0.24 * u, x = -(w1 + g + w2) / 2;
    text(ctx, o.num, x, 0, { size: fs * 1.35, font: 'Montserrat', weight: 900, color: AC.yellow, align: 'left', alpha: a }); text(ctx, o.text, x + w1 + g, fs * 0.05 * u, { size: fs, align: 'left', alpha: a });
    if (o.under && t > o.under) { const q = out3((t - o.under) / 0.4), L = w1 + g + w2; ctx.globalAlpha = a; ctx.strokeStyle = AC.yellow; ctx.lineCap = 'round'; ctx.lineWidth = 6 * u; ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = 6 * u; ctx.shadowOffsetY = 3 * u; ctx.beginPath(); ctx.moveTo(x, fs * 0.86 * u); ctx.quadraticCurveTo(x + L * q * 0.5, fs * 0.74 * u, x + L * q, fs * 0.80 * u); ctx.stroke(); }
    ctx.restore();
  }
  // route stop: navy disc, white ring, yellow digit
  function badge(ctx, cam, t, o) {
    const a = life(t, o.t0, o.t1, 0.12, 0.25); if (a <= 0) return; const p = P(cam, o.lon, o.lat), r = (o.r ?? 42) * u * back((t - o.t0) / 0.3, 2);
    ctx.save(); ctx.globalAlpha = a; ctx.translate(p[0] + (o.dx || 0) * u, p[1] + (o.dy || 0) * u); ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = 12 * u; ctx.shadowOffsetY = 5 * u;
    ctx.beginPath(); ctx.arc(0, 0, r, 0, 7); ctx.fillStyle = AC.dark; ctx.fill(); ctx.shadowColor = 'transparent'; ctx.lineWidth = r * 0.10; ctx.strokeStyle = '#fff'; ctx.stroke();
    ctx.fillStyle = AC.yellow; ctx.font = `900 ${r * (String(o.n).length > 1 ? 0.98 : 1.22)}px Montserrat`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(o.n, 0, r * 0.06); ctx.restore();
  }

  // ---------- routes ----------
  // stops: [[code|'', lon, lat], ...]; times: {code: time the pen is there}. Returns a sampler over a Catmull-Rom curve.
  // dense = true: stops is already a dense [[lon, lat], ...] line and times index into it (used for long computed routes)
  function route(stops, times, dense = false) {
    const n = dense ? 1 : 24, pts = dense ? stops.slice(0, -1) : []; if (dense) stops = stops.map((p) => ['', p[0], p[1]]); const q = stops.map((s) => [s[1], s[2]]);
    if (!dense) for (let i = 0; i < q.length - 1; i++) { const a = q[Math.max(i - 1, 0)], b = q[i], c = q[i + 1], d = q[Math.min(i + 2, q.length - 1)];
      for (let k = 0; k < n; k++) { const x = k / n; pts.push([0, 1].map((j) => 0.5 * (2 * b[j] + (-a[j] + c[j]) * x + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * x * x + (-a[j] + 3 * b[j] - 3 * c[j] + d[j]) * x ** 3))); } }
    pts.push(q[q.length - 1]);
    const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot((pts[i][0] - pts[i - 1][0]) * Math.cos(pts[i][1] * Math.PI / 180), pts[i][1] - pts[i - 1][1]));
    const keys = times.map(([idx, t]) => [t, L[Math.min(idx * n, L.length - 1)]]);
    // monotone smoothing of the pen speed (Fritsch-Carlson): no stop-start at every country
    const m = keys.map((_, i) => { const s = (a, b) => (keys[b][1] - keys[a][1]) / Math.max(keys[b][0] - keys[a][0], 1e-3); if (i === 0 || i === keys.length - 1) return 0; const a = s(i - 1, i), b = s(i, i + 1); return a * b <= 0 ? 0 : 2 * a * b / (a + b); });
    const dist = (t) => { if (t <= keys[0][0]) return 0; for (let i = 0; i < keys.length - 1; i++) if (t < keys[i + 1][0]) { const [t0, y0] = keys[i], [t1, y1] = keys[i + 1], h = t1 - t0, x = (t - t0) / h; return (2 * x ** 3 - 3 * x * x + 1) * y0 + (x ** 3 - 2 * x * x + x) * h * m[i] + (-2 * x ** 3 + 3 * x * x) * y1 + (x ** 3 - x * x) * h * m[i + 1]; } return keys[keys.length - 1][1]; };
    const at = (d) => { let i = 1; while (i < L.length - 1 && L[i] < d) i++; const k = clamp((d - L[i - 1]) / Math.max(L[i] - L[i - 1], 1e-9)); return [lerp(pts[i - 1][0], pts[i][0], k), lerp(pts[i - 1][1], pts[i][1], k)]; };
    const upto = (d) => { const o = []; for (let i = 0; i < pts.length && L[i] < d; i++) o.push(pts[i]); o.push(at(d)); return o; };
    return { at: (t) => at(dist(t)), upto: (t) => upto(dist(t)), dist, total: L[L.length - 1], atD: at, pts, lenAt: (i) => L[Math.min(i * n, L.length - 1)] };
  }
  const trace = (ctx, cam, ll) => { ctx.beginPath(); ll.forEach(([a, b], i) => { const p = P(cam, a, b); i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]); }); };
  function tube(ctx, cam, ll, o = {}) {   // yellow marker tube with dark edge and a light streak
    if (ll.length < 2) return; const w = (o.w ?? 20) * u, c = o.color || ['#f5d800', '#ffee1c', '#fff9a8'];
    ctx.save(); ctx.globalAlpha = o.alpha ?? 1; ctx.lineCap = ctx.lineJoin = 'round'; trace(ctx, cam, ll);
    ctx.shadowColor = 'rgba(0,0,0,0.55)'; ctx.shadowBlur = 14 * u; ctx.shadowOffsetY = 9 * u; ctx.strokeStyle = 'rgba(40,34,0,0.95)'; ctx.lineWidth = w + 6 * u; ctx.stroke(); ctx.shadowColor = 'transparent';
    ctx.strokeStyle = c[0]; ctx.lineWidth = w; ctx.stroke(); ctx.strokeStyle = c[1]; ctx.lineWidth = w * 0.74; ctx.stroke(); ctx.translate(-w * 0.08, -w * 0.12); ctx.strokeStyle = c[2]; ctx.lineWidth = w * 0.26; ctx.stroke(); ctx.restore();
  }
  function glowLine(ctx, cam, ll, o = {}) {   // cream core, orange glow, bright head
    if (ll.length < 2) return; const a = o.alpha ?? 1; ctx.save(); ctx.lineCap = ctx.lineJoin = 'round'; trace(ctx, cam, ll);
    ctx.globalAlpha = a * 0.8; ctx.shadowColor = '#ff8a00'; ctx.shadowBlur = 26 * u; ctx.strokeStyle = '#ff9a1a'; ctx.lineWidth = 15 * u; ctx.stroke();
    ctx.globalAlpha = a; ctx.shadowBlur = 8 * u; ctx.strokeStyle = '#ffc04a'; ctx.lineWidth = 10 * u; ctx.stroke(); ctx.shadowColor = 'transparent'; ctx.strokeStyle = '#fffbe8'; ctx.lineWidth = 6 * u; ctx.stroke();
    if (o.head !== false) flare(ctx, P(cam, ...ll[ll.length - 1]), a); ctx.restore();
  }
  function flare(ctx, p, a = 1, r = 46) { const R = r * u, g = ctx.createRadialGradient(p[0], p[1], 0, p[0], p[1], R); g.addColorStop(0, 'rgba(255,255,240,1)'); g.addColorStop(0.18, 'rgba(255,230,130,0.95)'); g.addColorStop(0.45, 'rgba(255,150,20,0.45)'); g.addColorStop(1, 'rgba(255,120,0,0)'); ctx.save(); ctx.globalAlpha = a; ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = g; ctx.fillRect(p[0] - R, p[1] - R, 2 * R, 2 * R); ctx.restore(); }
  function dot(ctx, cam, t, o) {   // red dot with white ring + pulsing thin yellow ring
    const a = life(t, o.t0, o.t1, 0.12, 0.25); if (a <= 0) return; const p = P(cam, o.lon, o.lat), r = 15 * u * back((t - o.t0) / 0.3, 2);
    ctx.save(); ctx.globalAlpha = a; ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = 8 * u; ctx.beginPath(); ctx.arc(p[0], p[1], r, 0, 7); ctx.fillStyle = '#fff'; ctx.fill(); ctx.shadowColor = 'transparent'; ctx.beginPath(); ctx.arc(p[0], p[1], r * 0.68, 0, 7); ctx.fillStyle = '#ef1f3d'; ctx.fill();
    const k = ((t - o.t0) / 1.1) % 1; ctx.globalAlpha = a * (1 - k) * 0.9; ctx.strokeStyle = AC.yellow; ctx.lineWidth = 5 * u; ctx.beginPath(); ctx.arc(p[0], p[1], (20 + 46 * out3(k)) * u, 0, 7); ctx.stroke(); ctx.restore();
  }
  // yellow border line that grows from its middle to both ends (shared borders)
  function grow2(ctx, cam, t, o) {
    const a = life(t, o.t0, o.t1, 0.08, 0.25); if (a <= 0) return; const L = o.line, n = L.length - 1, k = sm((t - o.t0) / (o.dur ?? 0.55)), m = n / 2, ll = L.slice(Math.max(0, Math.floor(m - m * k)), Math.min(n, Math.ceil(m + m * k)) + 1); if (ll.length < 2) return;
    ctx.save(); ctx.globalAlpha = a; ctx.lineCap = ctx.lineJoin = 'round'; trace(ctx, cam, ll); ctx.shadowColor = '#ffe600'; ctx.shadowBlur = 16 * u; ctx.strokeStyle = 'rgba(60,50,0,0.9)'; ctx.lineWidth = 14 * u; ctx.stroke(); ctx.shadowColor = 'transparent'; ctx.strokeStyle = '#ffee1c'; ctx.lineWidth = 9 * u; ctx.stroke(); ctx.restore();
  }
  // thin yellow circle drawn on by one stroke, ends do not quite meet. rx/ry in px @1920
  function ring(ctx, cam, t, o) {
    const a = life(t, o.t0, o.t1, 0.05, 0.25); if (a <= 0) return; const p = P(cam, o.lon, o.lat), k = sm((t - o.t0) / 0.5), n = 80, m = Math.max(2, Math.round(n * k));
    ctx.save(); ctx.globalAlpha = a; ctx.lineCap = 'round'; ctx.beginPath(); for (let i = 0; i <= m; i++) { const f = i / n, th = -0.9 - f * 2 * Math.PI * 1.04, w = 1 + 0.05 * f + 0.02 * Math.sin(f * 9); ctx.lineTo(p[0] + Math.cos(th) * o.rx * u * w, p[1] + Math.sin(th) * (o.ry ?? o.rx) * u * w); }
    ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = 5 * u; ctx.strokeStyle = 'rgba(60,50,0,0.8)'; ctx.lineWidth = 11 * u; ctx.stroke(); ctx.shadowColor = 'transparent'; ctx.strokeStyle = o.color || '#ffea1c'; ctx.lineWidth = 7 * u; ctx.stroke(); ctx.restore();
  }
  // red cross drawn in two strokes
  function cross(ctx, cam, t, o) {
    const a = life(t, o.t0, o.t1, 0.05, 0.25); if (a <= 0) return; const p = P(cam, o.lon, o.lat), r = (o.r ?? 50) * u, k1 = out3((t - o.t0) / 0.16), k2 = out3((t - o.t0 - 0.13) / 0.16);
    ctx.save(); ctx.globalAlpha = a; ctx.translate(p[0], p[1]); ctx.lineCap = 'round'; for (const [c, w] of [['#fff', 30], [o.dark ? AC.dark : '#d5102a', 19]]) { ctx.strokeStyle = c; ctx.lineWidth = w * r / 50; ctx.shadowColor = c === '#fff' ? 'rgba(0,0,0,0.6)' : 'transparent'; ctx.shadowBlur = 12 * u; ctx.beginPath(); ctx.moveTo(-r, -r); ctx.lineTo(-r + 2 * r * k1, -r + 2 * r * k1); ctx.stroke(); if (k2 > 0) { ctx.beginPath(); ctx.moveTo(r, -r); ctx.lineTo(r - 2 * r * k2, -r + 2 * r * k2); ctx.stroke(); } } ctx.restore();
  }
  function prop(ctx, cam, t, o) {   // picture pinned to the map, pops up
    const a = life(t, o.t0, o.t1, 0.1, 0.2); if (a <= 0) return; const im = images[o.img], p = P(cam, o.lon, o.lat), h = (o.h ?? 120) * u, w = h * im.width / im.height, k = back((t - o.t0) / 0.34, 2.2);
    ctx.save(); ctx.globalAlpha = a; ctx.translate(p[0] + (o.dx || 0) * u, p[1] + (o.dy || 0) * u); ctx.rotate(((o.rot ?? -6) + (o.shakeAt && t > o.shakeAt ? 12 * Math.sin((t - o.shakeAt) * 34) * Math.exp(-(t - o.shakeAt) * 6) : 0)) * Math.PI / 180); ctx.scale(k, k); ctx.shadowColor = 'rgba(0,0,0,0.55)'; ctx.shadowBlur = 16 * u; ctx.shadowOffsetY = 9 * u; ctx.drawImage(im, -w / 2, -h / 2, w, h); ctx.restore();
  }
  // hand with pencil. tip on (x, y) px; lift 0..1 raises it off the paper; the arm must leave the frame on the right (checked by reach())
  function hand(ctx, x, y, t, o) {
    const im = images.hand, s = o.scale * u * (1 + 0.05 * (o.lift || 0)), a = o.alpha ?? 1; if (a <= 0) return; const L = o.lift || 0, wob = Math.sin(t * 11) * 0.5 + Math.sin(t * 17.3) * 0.3;
    if (!im.sh) { const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const q = c.getContext('2d'); q.drawImage(im, 0, 0); q.globalCompositeOperation = 'source-in'; q.fillStyle = '#000'; q.fillRect(0, 0, c.width, c.height); im.sh = c; }
    const put = (img, dx, dy) => { ctx.save(); ctx.translate(x + dx, y + dy); ctx.rotate((wob * (o.wobble ?? 1) + (o.rot || 0)) * Math.PI / 180); ctx.scale(s, s); ctx.drawImage(img, -o.tip[0], -o.tip[1]); ctx.restore(); };
    ctx.save(); ctx.globalAlpha = a * 0.42; ctx.filter = `blur(${Math.max(1, Math.round((10 + 14 * L) * u))}px)`; put(im.sh, (10 + 34 * L) * u, (16 + 60 * L) * u); ctx.restore();
    ctx.save(); ctx.globalAlpha = a; put(im, 0, -46 * L * u); ctx.restore();
  }
  function captions(chunks, o = {}) {
    return { draw(ctx, t) { const c = chunks.find((c, i) => t >= c.t0 && t < Math.min(c.t1 + 0.04, chunks[i + 1] ? chunks[i + 1].t0 : 1e9)); if (!c) return;
      text(ctx, c.text, W / 2, (o.y ?? 0.7125) * H, { size: 52, font: 'RobotoV', weight: 600, alpha: clamp((t - c.t0) / 0.1) }); } };
  }
  return { u, W, H, clamp, lerp, sm, out3, back, life, P, mapAngle, camera, flood, edge, text, label, stat, badge, route, tube, glowLine, flare, dot, grow2, ring, cross, prop, hand, captions, trace };
}

// GlobeTales kit. Measured on the user's 9 local clips (refs/new5/f1-f9, all from the reference channel) and 144 stills of its 48 newest
// Shorts (2026-12-26): camera tracked frame by frame against the NASA map (tools/camtrack.py).
//   camera   flat Mercator, After-Effects 50 mm lens (fovY 65), tilt 0-25 deg. Position/zoom moves are SHORT (fly 1.3 s cubic in-out, zoom pop
//            0.65 s with a fast start) with still holds between them; ROLL is a separate curve that never stops (3-12 deg/s, swings up to +-40)
//   words    Libre Franklin 800-900, white, soft shadow; they start inside the lens, recede in 0.45 s, stay pinned to the map
//   fills    colour over the terrain (alpha ~0.8), thin white edge
//   faces    countries get cartoon eyes, brows and a mouth, and speak in italics
//   captions Rubik 550, 58 px, 0.703 H, the spoken word turns yellow
import { CAM } from './camera.js';
import { makeAtlas, AC } from './atlas.js';
import { makeFlow } from './flow.js';
export { AC };
export function makeTales(api, { shapes = {}, images = {} } = {}) {
  CAM.fovY = 65;
  const A = makeAtlas(api, { shapes, images }), F = makeFlow(api, { shapes, images }), { W, H, u, clamp, lerp, sm, out3, back, life, P } = A;
  const cubic = (x) => { x = clamp(x); return x < 0.5 ? 4 * x ** 3 : 1 - (-2 * x + 2) ** 3 / 2; };
  const pop = (() => { const n = 256, c = [0]; for (let i = 1; i <= n; i++) { const x = (i - 0.5) / n; c.push(c[i - 1] + x ** 1.1 * (1 - x) ** 3); } return (x) => { x = clamp(x) * n; const i = Math.min(n - 1, Math.floor(x)); return (c[i] + (c[i + 1] - c[i]) * (x - i)) / c[n]; }; })();
  // keys: {t: arrival, d: duration, lon, lat, span, tilt, ease}; rolls: [[t, deg], ...] eased between extremes, running on its own
  function camera(keys, rolls, { anchor = false } = {}) { // anchor: on big zooms the place moves with the zoom, so it never leaves the picture
    const mY = (la) => Math.log(Math.tan(Math.PI / 4 + la * Math.PI / 360)), iY = (y) => (2 * Math.atan(Math.exp(y)) - Math.PI / 2) * 180 / Math.PI;
    const K = keys.map((k) => ({ tilt: 18, d: 1.3, ...k, y: mY(k.lat), s: Math.log(k.span / Math.cos(k.lat * Math.PI / 180)) }));
    const roll = (t) => { if (t <= rolls[0][0]) return rolls[0][1]; for (let i = 1; i < rolls.length; i++) if (t < rolls[i][0]) { const [a, x] = rolls[i - 1], [b, y] = rolls[i], k = (t - a) / (b - a); return lerp(x, y, 0.5 * k + 0.5 * sm(k)); } return rolls[rolls.length - 1][1]; };
    return { at(t) {
      let i = 0; while (i < K.length - 1 && t >= K[i + 1].t - K[i + 1].d) i++;
      const b = K[i], a = K[Math.max(0, i - 1)], k = i ? (b.ease === 'pop' ? pop : cubic)((t - b.t + b.d) / b.d) : 1, dr = (b.drift ?? -1.2) / 100 * Math.max(0, t - b.t), da = i ? (a.drift ?? -1.2) / 100 * Math.max(0, b.t - b.d - a.t) : 0;
      let q = k; if (anchor && i) { const s0 = a.s + da, D = b.s - s0, m = sm((Math.abs(D) - 0.8) / 0.8); if (m > 0) q = lerp(k, (Math.exp(lerp(s0, b.s, k)) - Math.exp(s0)) / (Math.exp(b.s) - Math.exp(s0)), m); } const lat = iY(lerp(a.y, b.y, q)); return { lon: lerp(a.lon, b.lon, q), lat, span: Math.exp(lerp(a.s + da, b.s, k) + dr) * Math.cos(lat * Math.PI / 180), tilt: lerp(a.tilt, b.tilt, k), roll: roll(t), heading: 0 };
    } };
  }
  const kmPx = (cs, lo, la) => { const a = P(cs, lo, la), b = P(cs, lo, la + 0.05); return Math.hypot(a[0] - b[0], a[1] - b[1]) / 5.56; };
  // big word out of the lens. o: {text, lon, lat, t0, t1, size (px @1920), rz, color}
  function word(ctx, cs, t, o) { F.flyWord(ctx, cs, t, { font: String(o.weight || 800), family: 'Franklin', fill: o.color || '#fff', rz: (o.rz ?? -4) + A.mapAngle(cs, o.lon, o.lat) * 180 / Math.PI * (o.lie ?? 0.6), ry: o.ry ?? 6, ...o, size: (o.size || 110) / 1920, dx: (o.dx || 0) / 1080, dy: (o.dy || 0) / 1920 }); }
  // cartoon face. o: {lon, lat, km (eye distance) | px, t0, t1, look: [[t, x, y]], brow: 'flat'|'angry'|'sad'|'up', mouth: 'flat'|'open'|'smile'|'sad', talk: [[a, b]]}
  function face(ctx, cs, t, o) {
    const a = life(t, o.t0, o.t1, 0.12, 0.2); if (a <= 0) return; const p = P(cs, o.lon, o.lat), R = (o.px ? o.px * u : clamp(o.km * kmPx(cs, o.lon, o.lat), (o.min || 14) * u, (o.max || 150) * u)) * back((t - o.t0) / 0.32, 2.2);
    let lx = 0, ly = 0; for (const [tt, x, y] of o.look || []) { const k = sm((t - tt) / 0.18); lx = lerp(lx, x, k); ly = lerp(ly, y, k); }
    const shut = (o.shut || []).some(([x, y]) => t >= x && t <= y), blink = shut || ((t + (o.seed || 0) * 1.7) % 3.1) < 0.12 ? 0.12 : 1, at = (l, d) => { let v = d; for (const [tt, x] of Array.isArray(l) ? l : [[0, l ?? d]]) if (t >= tt) v = x; return v; }, brow = at(o.brow, 'up'), mouth = at(o.mouth, 'flat'), talking = (o.talk || []).some(([x, y]) => t >= x && t <= y);
    ctx.save(); ctx.globalAlpha = a; ctx.translate(p[0] + (o.dx || 0) * u, p[1] + (o.dy || 0) * u); ctx.rotate(A.mapAngle(cs, o.lon, o.lat) * 0.5 + (o.rot || 0)); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    for (const s of [-1, 1]) {
      const ex = s * R * 0.62, r = R * 0.5; ctx.save(); ctx.translate(ex, 0); ctx.scale(1, blink); ctx.beginPath(); ctx.ellipse(0, 0, r, r * 1.04, 0, 0, 7); ctx.fillStyle = '#fff'; ctx.fill(); ctx.lineWidth = R * 0.055; ctx.strokeStyle = '#0c0c0c'; ctx.stroke(); ctx.clip();
      ctx.beginPath(); ctx.arc(lx * r * 0.42, ly * r * 0.42, r * 0.52, 0, 7); ctx.fillStyle = '#0c0c0c'; ctx.fill(); ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(lx * r * 0.42 - r * 0.16, ly * r * 0.42 - r * 0.2, r * 0.16, 0, 7); ctx.arc(lx * r * 0.42 + r * 0.18, ly * r * 0.42 + r * 0.12, r * 0.08, 0, 7); ctx.fill(); ctx.restore();
      const by = -R * (brow === 'up' ? 0.82 : 0.66), tl = { angry: 0.42, sad: -0.4, flat: 0.04, up: -0.08 }[brow] * -s; ctx.save(); ctx.translate(ex, by); ctx.rotate(tl); ctx.beginPath(); ctx.moveTo(-r * 0.82, r * 0.1); ctx.quadraticCurveTo(0, -r * 0.22, r * 0.82, r * 0.1); ctx.quadraticCurveTo(0, r * 0.12, -r * 0.82, r * 0.1); ctx.fillStyle = '#0c0c0c'; ctx.fill(); ctx.lineWidth = R * 0.07; ctx.strokeStyle = '#0c0c0c'; ctx.stroke(); ctx.restore();
    }
    ctx.translate(0, R * 0.92); ctx.strokeStyle = '#0c0c0c'; ctx.lineWidth = R * 0.075;
    if (talking || mouth === 'open') { const o2 = talking ? 0.12 + 0.16 * Math.abs(Math.sin(t * 17)) * (0.6 + 0.4 * Math.sin(t * 7.3)) : 0.2; ctx.beginPath(); ctx.ellipse(0, 0, R * 0.24, R * o2, 0, 0, 7); ctx.fillStyle = '#3a0a10'; ctx.fill(); ctx.stroke(); ctx.save(); ctx.clip(); ctx.fillStyle = '#e0405a'; ctx.beginPath(); ctx.ellipse(0, R * o2, R * 0.16, R * o2 * 0.6, 0, 0, 7); ctx.fill(); ctx.restore(); }
    else { ctx.beginPath(); const c = { flat: 0, smile: 0.16, sad: -0.16 }[mouth]; ctx.moveTo(-R * 0.3, -R * c * 0.4); ctx.quadraticCurveTo(0, R * c * 1.6, R * 0.3, -R * c * 0.4); ctx.stroke(); }
    ctx.restore();
  }
  // dashed route with a moving head; o: {pts: [[lon, lat], ...], t0, dur, t1, color}
  function dash(ctx, cs, t, o) {
    const a = life(t, o.t0, o.t1, 0.05, 0.25); if (a <= 0) return; const r = A.route(o.pts.map((q) => ['', ...q]), [[0, o.t0], [o.pts.length - 1, o.t0 + o.dur]]), ll = r.upto(t); if (ll.length < 2) return;
    ctx.save(); ctx.globalAlpha = a; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; A.trace(ctx, cs, ll); ctx.setLineDash([26 * u, 20 * u]); ctx.lineDashOffset = -t * 60 * u; ctx.shadowColor = 'rgba(0,0,0,0.65)'; ctx.shadowBlur = 8 * u; ctx.shadowOffsetY = 4 * u; ctx.strokeStyle = o.color || '#ffe21a'; ctx.lineWidth = 10 * u; ctx.stroke(); ctx.setLineDash([]); ctx.restore();
    const e = P(cs, ...ll[ll.length - 1]), b = P(cs, ...ll[Math.max(0, ll.length - 4)]), an = Math.atan2(e[1] - b[1], e[0] - b[0]); ctx.save(); ctx.globalAlpha = a; ctx.translate(e[0], e[1]); ctx.rotate(an); ctx.fillStyle = o.color || '#ffe21a'; ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = 8 * u; ctx.beginPath(); ctx.moveTo(34 * u, 0); ctx.lineTo(-14 * u, -24 * u); ctx.lineTo(-14 * u, 24 * u); ctx.closePath(); ctx.fill(); ctx.restore();
  }
  // captions with the spoken word in yellow; quips: [{t0, t1, text}] in italics
  function captions(words, quips = [], o = {}) {
    const ch = []; let c = []; const fl = () => { if (c.length) ch.push(c); c = []; };
    words.forEach((w, i) => { const n = words[i + 1]; c.push(w); const len = c.reduce((s, x) => s + x.w.length + 1, 0); if (/[.,?!]$/.test(w.w) || c.length >= 4 || len > 19 || (n && len + n.w.length > 23) || (n && n.line !== w.line)) fl(); }); fl();
    const L = ch.map((c, i) => ({ c, t0: c[0].t0, t1: Math.min(ch[i + 1] ? ch[i + 1][0].t0 : 1e9, c[c.length - 1].t1 + 0.45) }));
    return { draw(ctx, t) {
      const y = 0.703 * H, fs = 58 * u; ctx.save(); ctx.textBaseline = 'middle'; ctx.textAlign = 'left';
      const put = (parts, a) => { const ws = parts.map((p) => ctx.measureText(p.s).width), sp = ctx.measureText(' ').width * 0.82; let x = W / 2 - (ws.reduce((s, v) => s + v, 0) + sp * (parts.length - 1)) / 2; parts.forEach((p, i) => { ctx.globalAlpha = a; ctx.shadowColor = 'rgba(0,0,0,0.7)'; ctx.shadowBlur = 9 * u; ctx.shadowOffsetY = 3 * u; ctx.fillStyle = '#fff'; ctx.fillText(p.s, x, y); if (p.k > 0) { ctx.shadowColor = 'transparent'; ctx.globalAlpha = a * p.k; ctx.fillStyle = '#f0cf4e'; ctx.fillText(p.s, x, y); } x += ws[i] + sp; }); };
      const q = quips.find((q) => t >= q.t0 - 0.03 && t < q.t1 + 0.12);
      if (q) { ctx.font = `italic 550 ${fs}px Rubik`; put([{ s: q.text, k: 0 }], clamp((t - q.t0 + 0.03) / 0.1)); }
      else { const g = L.find((g) => t >= g.t0 && t < g.t1); if (g) { ctx.font = `550 ${fs}px Rubik`; put(g.c.map((w, i) => { const e = g.c[i + 1] ? g.c[i + 1].t0 : w.t1 + 0.1; return { s: w.w.replace(/[.,]$/, ''), k: clamp((t - w.t0) / 0.07) * (1 - clamp((t - e) / 0.16)) }; }), clamp((t - g.t0) / 0.1)); } }
      ctx.restore();
    } };
  }
  // one of the reference channel's map looks. k 0..1 fades it in over the satellite map.
  //   satellite (default) | parchment (old times: tan land, teal sea) | dark (19th-century politics) | white (blank map for comparisons)
  //   | sheet (the whole world as one printed sheet on a blueprint table; dive in from it)
  function look(st, name, k = 1) {
    const i = { parchment: 0, dark: 1, white: 2 }[name], m = (st.params.mapStyle || [0, 0, 0, 0]).slice(); if (i !== undefined) { m[i] = k; st.params.mapStyle = m; }
    if (name === 'sheet') st.params.sheet = 14 * k;
  }
  return { ...A, look, F, A, camera, word, face, dash, captions, kmPx, border: F.border };
}

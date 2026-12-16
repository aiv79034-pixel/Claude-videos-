// MOONLAUNCH — "Imagine that every country with a Moon on its flag got launched to the Moon." (~39 s)
// Countries are cut out of the globe (true outline, flag inside, thick earth edge), shake, ignite and fly to the Moon
// (top-right), leaving a dark hole. Nepal orbits the Earth instead. The other Moon-flag countries rise at the end.
export async function build(api) {
  const { S2, EASE } = api;
  const { FlagChar, Captions, Particles, drawLabel, drawPulse, ramp, smooth, clamp, lerp } = S2;
  const PR = '/projects/moonlaunch/';
  const words = await (await fetch(PR + 'audio/script_words.json')).json();
  const caps = await (await fetch(PR + 'audio/captions.json')).json();
  const lines = await (await fetch(PR + 'audio/lines.json')).json();
  const RE = (await (await fetch(PR + 'reactions.json')).json()).reactions;
  const E = (i) => lines[i].t1, S = (i) => lines[i].t0;
  const wt = (w, n = 1) => { let k = 0; for (const x of words) if (x.w.replace(/[^A-Za-z0-9]/g, '') === w && ++k === n) return x.t0; throw new Error('word ' + w + ' ' + n); };
  const T = {
    moon: wt('Moon'), launched: wt('launched'), turkey: wt('Turkey'), goes: wt('goes'), istanbul: wt('Istanbul'), only: wt('famous'),
    two: wt('two'), continents: wt('continents'), zero: wt('zero'), azerbaijan: wt('Azerbaijan'), turkmenistan: wt('Turkmenistan'),
    blast: wt('blast'), caspian: wt('Caspian'), two2: wt('two', 2), five: wt('five'), africa: wt('Africa'), algeria: wt('Algeria'),
    libya: wt('Libya'), leave: wt('leave'), congo: wt('Congo'), biggest: wt('biggest'), malaysia: wt('Malaysia'), singapore: wt('Singapore'),
    launch: wt('launch'), twin: wt('twin'), kuala: wt('Kuala'), winner: wt('winner'), nepal: wt('Nepal'), moon3: wt('Moon', 3),
    sun: wt('Sun'), decide: wt('decide'), orbiting: wt('orbiting'), everest: wt('Everest'), japan: wt('Japan'), rising: wt('Rising'),
    looks: wt('looks'), half: wt('half'), asia2: wt('Asia', 2),
  };
  const END = E(8) + 1.2;
  const W = api.W, H = api.H;

  // ---------------- assets ----------------
  const CODES = { TUR: 'tr', AZE: 'az', TKM: 'tm', DZA: 'dz', LBY: 'ly', MYS: 'my', SGP: 'sg', NPL: 'np', JPN: 'jp',
    PAK: 'pk', UZB: 'uz', MNG: 'mn', LAO: 'la', TUN: 'tn', MRT: 'mr', MDV: 'mv', COM: 'km', PLW: 'pw' };
  const FL = await api.flags(Object.values(CODES).map((c) => c.toUpperCase()));
  const IMG = {}; for (const [k, c] of Object.entries(CODES)) IMG[k] = await api.image(`/assets/flags/${c}.png`);
  for (const c of ['ir', 'cd']) IMG[c] = await api.image(`/assets/flags/${c}.png`);
  const MOON = await api.image('/assets/props/moon_lroc.png');
  const SH = api.manifest.shapes;
  const LOOK = { alpha: 0.85, wave: 2.0, terrain: 0.3 };
  const bbox = (code) => { let a = 1e9, b = -1e9, c = 1e9, d = -1e9; for (const r of SH[code]) for (const [lo, la] of r) { a = Math.min(a, lo); b = Math.max(b, lo); c = Math.min(c, la); d = Math.max(d, la); } return [a, b, c, d]; };
  const BB = {}; for (const k of Object.keys(CODES)) BB[k] = bbox(k);
  const ctr = (k) => [(BB[k][0] + BB[k][1]) / 2, (BB[k][2] + BB[k][3]) / 2];

  // launch schedule: shake from t0, lift-off at tl, arrive at the Moon after dur
  const L = {
    TUR: { t0: T.goes - 0.1, tl: wt('takes') - 0.05, dur: 1.5, labels: [['ISTANBUL', 28.98, 41.01]] },
    AZE: { t0: T.blast - 0.35, tl: T.blast + 0.05, dur: 1.5 }, TKM: { t0: T.blast - 0.35, tl: T.blast + 0.12, dur: 1.5 },
    DZA: { t0: T.leave - 0.5, tl: T.leave - 0.1, dur: 1.6 }, LBY: { t0: T.leave - 0.45, tl: T.leave, dur: 1.6 },
    MYS: { t0: T.launch - 0.4, tl: T.launch, dur: 4.4, labels: [['KUALA LUMPUR', 101.69, 3.14]], towers: [101.69, 3.14] },
    SGP: { t0: T.launch - 0.35, tl: T.launch + 0.06, dur: 4.2 },
    NPL: { t0: T.decide - 0.4, tl: T.decide, dur: 1.4, orbit: true, labels: [['EVEREST', 86.93, 27.99]] },
  };
  ['PAK', 'UZB', 'MNG', 'LAO', 'TUN', 'MRT', 'MDV', 'COM', 'PLW'].forEach((k, i) => (L[k] = { t0: T.half - 0.35 + i * 0.06, tl: T.half + i * 0.07, dur: 1.5, late: true }));

  // ---------------- camera ----------------
  const cam = api.camera([
    { t: 0, lon: 50, lat: 28, globe: 0.4 },
    { from: 0.1, t: E(0), lon: 55, lat: 30, globe: 0.46, ease: 'soft', path: 'direct', drift: { pan: [0.4, 0] } },
    { from: E(0) + 0.05, t: T.turkey + 0.3, lon: 35.2, lat: 39.2, span: 2300, ease: 'dive', drift: { zoom: 1.5 } },
    { from: E(2) + 0.05, t: T.azerbaijan + 0.2, lon: 53.5, lat: 40.5, span: 2500, ease: 'ref', rho: 1.2, drift: { zoom: 1.5 } },
    { from: E(3) + 0.05, t: T.africa + 0.35, lon: 16, lat: 6, span: 7600, ease: 'ref', rho: 1.3, drift: { zoom: 1.5 } },
    { from: E(4) + 0.05, t: T.malaysia + 0.25, lon: 107.5, lat: 3.2, span: 2700, ease: 'ref', rho: 1.3, drift: { zoom: 1.5 } },
    { from: E(5) + 0.05, t: T.nepal + 0.3, lon: 84.2, lat: 28.3, span: 1300, ease: 'ref', rho: 1.3, drift: { zoom: 1.5 } },
    { from: T.orbiting - 0.6, t: T.orbiting + 0.4, lon: 84, lat: 22, globe: 0.42, ease: 'soft', path: 'direct' },
    { from: E(7) + 0.05, t: T.japan + 0.35, lon: 138, lat: 37, span: 2600, ease: 'ref', rho: 1.2, drift: { zoom: 1.5 } },
    { from: T.looks - 0.1, t: T.half + 0.5, lon: 105, lat: 26, globe: 0.44, ease: 'soft', path: 'direct', drift: { pan: [0.3, 0] } },
  ]);

  // ---------------- characters (written reactions) ----------------
  let sd = 1; const fc = (o) => new FlagChar(Object.assign({ size: 0.11, seed: sd++ }, o));
  const R = (c) => RE.find((r) => r.country === c);
  const say = (c, t0, t1) => ({ label: [{ t0, t1, text: R(c).text }] });
  const chars = [
    fc({ img: IMG.ir, lon: 55.5, lat: 32.5, t0: T.caspian, t1: E(3) + 0.3, refSpan: 2500, expr: [[0, 'neutral'], [T.two2, 'confused']], ...say('IRN', T.five, E(3) + 0.3) }),
    fc({ img: IMG.cd, lon: 27.5, lat: -7.0, t0: T.congo, t1: E(4) + 0.4, refSpan: 7600, size: 0.12, expr: [[0, 'happy'], [T.biggest, 'smug']], ...say('COD', T.biggest, E(4) + 0.4) }),
    fc({ img: IMG.JPN, lon: 139.5, lat: 36.0, t0: T.japan, t1: END + 1, refSpan: 2600, expr: [[0, 'neutral'], [T.looks, 'shocked'], [T.asia2, 'smug']], ...say('JPN', T.asia2 - 0.1, END + 1) }),
  ];
  const captions = new Captions(caps);
  const smoke = Object.entries(L).filter(([k, l]) => !l.late).map(([k, l], i) => new Particles({ kind: 'smoke', lon: ctr(k)[0], lat: ctr(k)[1], n: 26, radiusKm: Math.max(60, (BB[k][1] - BB[k][0]) * 40), sizeKm: Math.max(40, (BB[k][1] - BB[k][0]) * 18), t0: l.tl, t1: l.tl + 1.6, seed: i + 3 }));

  // ---------------- HUD moon ----------------
  const MOONP = () => [W * 0.83, H * 0.09], MOONR = W * 0.075;
  function drawMoon(ctx, t) {
    const a = clamp((t - 0.2) / 0.5); if (a <= 0) return;
    const [mx, my] = MOONP(), r = MOONR * (1 + 0.04 * Math.sin(t * 0.8));
    ctx.save(); ctx.globalAlpha = a;
    const g = ctx.createRadialGradient(mx, my, r * 0.8, mx, my, r * 1.9); g.addColorStop(0, 'rgba(230,235,255,0.35)'); g.addColorStop(1, 'rgba(230,235,255,0)');
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(mx, my, r * 1.9, 0, Math.PI * 2); ctx.fill();
    ctx.drawImage(MOON, mx - r, my - r, r * 2, r * 2); ctx.restore();
  }

  // ---------------- cut-out country flying off the globe ----------------
  function projRings(camera, code) {
    const out = []; for (const ring of SH[code]) { const pr = []; for (const [lo, la] of ring) { const p = api.project(camera, lo, la); if (p[2]) pr.push([p[0], p[1]]); } if (pr.length > 2) out.push(pr); } return out;
  }
  const frozen = {};   // screen polygon frozen at lift-off (so camera moves after lift-off don't deform it)
  const hsh = (n) => { const v = Math.sin(n * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); };
  // where the cut-out is at time tq (translation, scale, rotation, lift 0..1)
  function motion(l, tq, cx, cy, size) {
    let tx = cx, ty = cy, sc = 1, rot = 0, lift = 0;
    if (tq < l.tl) { const sh = clamp((tq - l.t0) / (l.tl - l.t0)); tx += Math.sin(tq * 90) * W * 0.004 * sh; ty += Math.cos(tq * 77) * W * 0.003 * sh; return { tx, ty, sc, rot, lift: 0 }; }
    if (l.orbit) {
      const up = EASE.soft(clamp((tq - l.tl) / 0.9)); lift = up;
      const ph = Math.max(0, tq - l.tl - 0.9), gc = [W * 0.5, H * 0.5], rad = W * 0.43, ang = -Math.PI / 2 - ph * 1.15;
      const ox = gc[0] + Math.cos(ang) * rad, oy = gc[1] + Math.sin(ang) * rad * 0.75, o = tq - l.tl < 0.9 ? 0 : smooth(clamp((tq - l.tl - 0.9) / 0.6));
      return { tx: lerp(cx, ox, o), ty: lerp(cy - up * H * 0.06, oy, o), sc: lerp(1 + up * 0.15, (W * 0.13) / size, o), rot: Math.sin(tq * 2) * 0.06, lift };
    }
    const fly = clamp((tq - l.tl) / l.dur), e = fly * fly * (1.6 - 0.6 * fly), [mx, my] = MOONP();   // slow start, accelerating (real lift-off)
    return { tx: lerp(cx, mx, e), ty: lerp(cy, my, e) - Math.sin(e * Math.PI) * H * 0.1, sc: lerp(1.08, Math.min(1.2, (MOONR * 0.55) / size), e), rot: Math.sin(fly * 5) * 0.05, lift: clamp(fly * 5) };
  }
  const apply = (m, cx, cy, x, y) => { const c = Math.cos(m.rot), s = Math.sin(m.rot), dx = (x - cx) * m.sc, dy = (y - cy) * m.sc; return [m.tx + dx * c - dy * s, m.ty + dx * s + dy * c]; };
  // one realistic booster: white cylinder with shading, black bands, nose cone, fins, nozzle
  function booster(ctx, x, y, w, h) {
    const g = ctx.createLinearGradient(x - w / 2, 0, x + w / 2, 0);
    g.addColorStop(0, '#8b9096'); g.addColorStop(0.25, '#f4f6f8'); g.addColorStop(0.5, '#ffffff'); g.addColorStop(0.8, '#b9bec4'); g.addColorStop(1, '#6d7278');
    ctx.fillStyle = g; ctx.fillRect(x - w / 2, y - h, w, h);
    ctx.beginPath(); ctx.moveTo(x - w / 2, y - h); ctx.quadraticCurveTo(x - w / 2, y - h - w * 1.1, x, y - h - w * 1.5); ctx.quadraticCurveTo(x + w / 2, y - h - w * 1.1, x + w / 2, y - h); ctx.closePath(); ctx.fill();
    ctx.fillStyle = 'rgba(25,25,30,0.85)'; ctx.fillRect(x - w / 2, y - h * 0.62, w, h * 0.07); ctx.fillRect(x - w / 2, y - h * 0.2, w, h * 0.05);
    const fg = ctx.createLinearGradient(x - w, 0, x + w, 0); fg.addColorStop(0, '#5a5f66'); fg.addColorStop(0.5, '#c8ccd2'); fg.addColorStop(1, '#4d5258');
    ctx.fillStyle = fg;
    ctx.beginPath(); ctx.moveTo(x - w / 2, y - h * 0.28); ctx.lineTo(x - w * 1.05, y + w * 0.1); ctx.lineTo(x - w / 2, y); ctx.closePath(); ctx.fill();
    ctx.beginPath(); ctx.moveTo(x + w / 2, y - h * 0.28); ctx.lineTo(x + w * 1.05, y + w * 0.1); ctx.lineTo(x + w / 2, y); ctx.closePath(); ctx.fill();
    ctx.fillStyle = '#2b2d31'; ctx.beginPath(); ctx.moveTo(x - w * 0.32, y); ctx.lineTo(x + w * 0.32, y); ctx.lineTo(x + w * 0.45, y + w * 0.45); ctx.lineTo(x - w * 0.45, y + w * 0.45); ctx.closePath(); ctx.fill();
  }
  // realistic exhaust flame: many additive, flickering blobs (white core -> yellow -> orange -> red), plus heat glow
  function flame(ctx, x, y, w, len, t, seed, power) {
    if (power <= 0) return;
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    const glow = ctx.createRadialGradient(x, y + len * 0.2, 0, x, y + len * 0.2, len * 0.9);
    glow.addColorStop(0, `rgba(255,170,60,${0.35 * power})`); glow.addColorStop(1, 'rgba(255,90,20,0)');
    ctx.fillStyle = glow; ctx.beginPath(); ctx.arc(x, y + len * 0.2, len * 0.9, 0, Math.PI * 2); ctx.fill();
    const n = 26;
    for (let i = 0; i < n; i++) {
      const u = ((t * 3.1 + hsh(seed + i)) % 1), d = u * len * power;
      const jx = (hsh(seed + i * 3.7 + Math.floor(t * 30)) - 0.5) * w * (0.25 + u * 0.9), r = w * (0.55 - u * 0.25) * (0.7 + 0.5 * hsh(i + seed));
      const col = u < 0.15 ? [255, 252, 235] : u < 0.38 ? [255, 214, 110] : u < 0.65 ? [255, 140, 40] : [235, 60, 15];
      const al = (1 - u) * 0.55 * power;
      const g = ctx.createRadialGradient(x + jx, y + d, 0, x + jx, y + d, Math.max(r, 0.5));
      g.addColorStop(0, `rgba(${col[0]},${col[1]},${col[2]},${al.toFixed(3)})`); g.addColorStop(1, `rgba(${col[0]},${col[1]},${col[2]},0)`);
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x + jx, y + d, Math.max(r, 0.5), 0, Math.PI * 2); ctx.fill();
    }
    const core = ctx.createLinearGradient(x, y, x, y + len * 0.45 * power);   // bright Mach core
    core.addColorStop(0, 'rgba(255,255,255,0.95)'); core.addColorStop(1, 'rgba(255,240,200,0)');
    ctx.fillStyle = core; ctx.beginPath(); ctx.moveTo(x - w * 0.22, y); ctx.quadraticCurveTo(x, y + len * 0.55 * power, x + w * 0.22, y); ctx.closePath(); ctx.fill();
    ctx.restore();
  }
  // exhaust smoke: puffs emitted from each nozzle over time, left behind in the air, growing and fading
  function smokeTrail(ctx, l, k, t, cx, cy, size, nozzles) {
    const start = l.t0 + (l.tl - l.t0) * 0.4, dt = 0.03, life = 1.8;
    ctx.save();
    for (let te = Math.max(start, t - life); te <= t; te += dt) {
      const m = motion(l, te, cx, cy, size), age = t - te, u = age / life;
      if (l.orbit && te > l.tl + 1.2) continue;
      nozzles.forEach(([nx, ny], j) => {
        const p = apply(m, cx, cy, nx, ny), seed = Math.floor(te / dt) * 7 + j;
        const spread = (hsh(seed) - 0.5) * size * m.sc * 0.25 * u, down = age * H * (te < l.tl ? 0.02 : 0.08);
        const r = size * m.sc * (0.05 + 0.2 * Math.sqrt(u)) * (0.7 + 0.6 * hsh(seed + 1)) + W * 0.004;
        const x = p[0] + spread + (te < l.tl ? (hsh(seed + 2) - 0.5) * size * u * 0.9 : 0), y = p[1] + down;
        const hot = Math.max(0, 1 - age / 0.25), a = 0.32 * (1 - u) * (te < l.tl ? 0.8 : 1);
        const g = ctx.createRadialGradient(x - r * 0.3, y - r * 0.3, r * 0.1, x, y, r);
        const c0 = hot > 0 ? `rgba(255,${Math.round(200 - hot * 60)},${Math.round(150 - hot * 110)},${a.toFixed(3)})` : `rgba(236,234,230,${a.toFixed(3)})`;
        g.addColorStop(0, c0); g.addColorStop(0.7, `rgba(190,188,184,${(a * 0.6).toFixed(3)})`); g.addColorStop(1, 'rgba(160,158,155,0)');
        ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
      });
    }
    ctx.restore();
  }
  // burning edges of the hole left behind: glowing embers along the outline, cooling to scorched black
  function burnHole(ctx, camera, k, l, t) {
    if (t < l.tl || t > l.tl + 4.5) return;
    const rings = projRings(camera, k); if (!rings.length) return;
    const age = t - l.tl, heat = Math.max(0, 1 - age / 4.5), fl = 0.75 + 0.25 * Math.sin(t * 23 + k.length);
    ctx.save(); ctx.lineJoin = 'round';
    const path = () => { ctx.beginPath(); for (const r of rings) { r.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath(); } };
    ctx.filter = `blur(${W * 0.006}px)`; ctx.globalCompositeOperation = 'lighter';
    path(); ctx.strokeStyle = `rgba(255,110,20,${(0.85 * heat * fl).toFixed(3)})`; ctx.lineWidth = W * 0.016; ctx.stroke();
    ctx.filter = 'none';
    path(); ctx.strokeStyle = `rgba(255,220,120,${(0.9 * heat * heat * fl).toFixed(3)})`; ctx.lineWidth = W * 0.004; ctx.stroke();
    ctx.globalCompositeOperation = 'source-over';
    for (const r of rings) for (let i = 0; i < r.length; i += 3) {     // sparks / embers drifting up
      const h1 = hsh(i + k.length * 13), u = ((age * 0.9 + h1) % 1); if (h1 > heat + 0.2) continue;
      const [x, y] = r[i]; ctx.fillStyle = `rgba(255,${Math.round(150 + 90 * (1 - u))},60,${((1 - u) * heat).toFixed(3)})`;
      ctx.beginPath(); ctx.arc(x + (hsh(i * 3.3) - 0.5) * W * 0.02 * u, y - u * H * 0.03, W * 0.0025, 0, Math.PI * 2); ctx.fill();
    }
    ctx.restore();
  }
  function cutout(ctx, camera, k, t) {
    const l = L[k]; if (t < l.t0) return;
    const fly = clamp((t - l.tl) / l.dur);
    if (!l.orbit && fly >= 1) return;
    let rings = t < l.tl ? projRings(camera, k) : (frozen[k] ||= projRings(camera, k));
    if (!rings.length) return;
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (const r of rings) for (const [x, y] of r) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, size = Math.max(x1 - x0, y1 - y0, 4);
    const m = motion(l, t, cx, cy, size), { tx, ty, sc, rot, lift } = m;
    const a = l.orbit ? 1 - smooth(clamp((t - E(7) - 0.2) / 0.3)) + smooth(clamp((t - T.looks - 0.2) / 0.4)) : 1 - smooth(clamp((fly - 0.82) / 0.18));
    if (a <= 0.01) return;
    // boosters: 3-4 along the underside
    const nB = size > W * 0.12 ? 4 : 3, bw = Math.min(W * 0.013, Math.max(W * 0.006, size * 0.045)), bh = bw * 5.2, th = Math.max(3, size * 0.05);
    const ign = clamp((t - l.t0) / Math.max(0.1, l.tl - l.t0));     // engines spool up during the shake
    const xs = Array.from({ length: nB }, (_, i) => x0 + (x1 - x0) * (0.18 + 0.64 * i / (nB - 1)));
    const bottomAt = (x) => {   // lowest point of the outline on the vertical line through x (scanline), main ring only
      let main = rings[0], best = 0; for (const r of rings) { let a2 = 0; for (let i = 0; i < r.length; i++) { const [ax, ay] = r[i], [bx, by] = r[(i + 1) % r.length]; a2 += ax * by - bx * ay; } if (Math.abs(a2) > best) { best = Math.abs(a2); main = r; } }
      let yb = -1e9; for (let i = 0; i < main.length; i++) { const [ax, ay] = main[i], [bx, by] = main[(i + 1) % main.length];
        if ((ax - x) * (bx - x) <= 0 && ax !== bx) { const yy = ay + (by - ay) * (x - ax) / (bx - ax); yb = Math.max(yb, yy); } }
      return yb > -1e9 ? yb : y1; };
    const nozzles = xs.map((x, i) => [x, bottomAt(x) + th * 0.6 + bh * 0.75 + (i % 2) * bw * 0.3]);
    ctx.save(); ctx.globalAlpha = a; smokeTrail(ctx, l, k, t, cx, cy, size, nozzles); ctx.restore();
    ctx.save(); ctx.globalAlpha = a;
    ctx.translate(tx, ty); ctx.rotate(rot); ctx.scale(sc, sc); ctx.translate(-cx, -cy);
    const path = () => { ctx.beginPath(); for (const r of rings) { r.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath(); } };
    const power = t < l.tl ? 0.35 + 0.4 * ign : 1;
    nozzles.forEach(([nx, ny], i) => flame(ctx, nx, ny, bw * 1.15, bh * (2.4 + 0.3 * Math.sin(t * 31 + i * 2)), t, i * 11 + k.length, power * Math.min(1, ign * 1.5)));
    nozzles.forEach(([nx, ny]) => booster(ctx, nx, ny - bw * 0.45, bw, bh));
    // earth thickness under the cut-out (only once it is off the ground)
    const lt = Math.min(1, lift * 3 + (t >= l.tl ? 0.2 : 0));
    if (lt > 0) { ctx.save(); ctx.translate(0, th * lt); path(); ctx.fillStyle = '#3f3124'; ctx.fill(); ctx.restore(); ctx.save(); ctx.translate(0, th * 0.5 * lt); path(); ctx.fillStyle = '#5e4a35'; ctx.fill(); ctx.restore(); }
    ctx.save(); path(); ctx.clip();
    ctx.fillStyle = k === 'NPL' ? '#dc143c' : '#ffffff'; ctx.fillRect(x0, y0, x1 - x0, y1 - y0);
    const img = IMG[k], ar = img.width / img.height, w = Math.max(x1 - x0, (y1 - y0) * ar), h = w / ar;
    ctx.drawImage(img, cx - w / 2, cy - h / 2, w, h);
    const lg = ctx.createLinearGradient(0, y1, 0, y0); lg.addColorStop(0, `rgba(255,140,40,${(0.3 * power).toFixed(3)})`); lg.addColorStop(0.4, 'rgba(255,140,40,0)');   // flame light on the underside
    ctx.fillStyle = lg; ctx.fillRect(x0, y0, x1 - x0, y1 - y0);
    ctx.restore();
    path(); ctx.lineWidth = Math.max(1.5, W * 0.003) / sc; ctx.strokeStyle = '#ffffff'; ctx.lineJoin = 'round'; ctx.stroke();
    for (const [txt, lo, la] of l.labels || []) {
      const p = frozen[k] && t >= l.tl ? (l._lp ||= {})[txt] ||= api.project(camera, lo, la) : api.project(camera, lo, la);
      if (!p[2]) continue; const fs = W * 0.034 / Math.max(0.6, sc);
      ctx.font = `800 ${fs}px Playfair`; ctx.textAlign = 'center'; ctx.lineWidth = fs * 0.18; ctx.strokeStyle = 'rgba(0,0,0,0.65)'; ctx.fillStyle = '#ffe08a';
      ctx.strokeText(txt, p[0], p[1] - fs * 0.6); ctx.fillText(txt, p[0], p[1] - fs * 0.6);
      ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(p[0], p[1], fs * 0.16, 0, Math.PI * 2); ctx.fill();
    }
    if (l.towers) {
      const p = frozen[k] && t >= l.tl ? (l._tp ||= api.project(camera, l.towers[0], l.towers[1])) : api.project(camera, l.towers[0], l.towers[1]);
      if (p[2] && t > T.twin - 0.2) { const hh = W * 0.07 / Math.max(0.6, sc), ww = hh * 0.12, k2 = smooth(clamp((t - T.twin + 0.2) / 0.3));
        for (const dx of [-ww * 1.1, ww * 1.1]) { ctx.fillStyle = '#c9ced6'; ctx.strokeStyle = '#222'; ctx.lineWidth = hh * 0.03;
          ctx.beginPath(); ctx.moveTo(p[0] + dx - ww / 2, p[1]); ctx.lineTo(p[0] + dx - ww / 2, p[1] - hh * k2 * 0.85); ctx.lineTo(p[0] + dx, p[1] - hh * k2); ctx.lineTo(p[0] + dx + ww / 2, p[1] - hh * k2 * 0.85); ctx.lineTo(p[0] + dx + ww / 2, p[1]); ctx.closePath(); ctx.fill(); ctx.stroke(); }
        ctx.fillRect(p[0] - ww * 1.1, p[1] - hh * k2 * 0.55, ww * 2.2, hh * 0.04); }
    }
    ctx.restore();
    if (l.orbit && t > T.everest - 0.25 && t < E(7) + 0.6) {
      const txt = R('NPL').text, fs = W * 0.034, a2 = clamp((t - T.everest + 0.25) / 0.2) * (t > E(7) + 0.3 ? 1 - clamp((t - E(7) - 0.3) / 0.3) : 1);
      ctx.save(); ctx.globalAlpha = a2; ctx.font = `700 ${fs}px Lexend`; const tw = ctx.measureText(txt).width;
      const px = clamp(tx, tw / 2 + W * 0.04, W - tw / 2 - W * 0.04), py = ty - W * 0.11;
      ctx.fillStyle = 'rgba(12,16,22,0.7)'; ctx.beginPath(); ctx.roundRect(px - tw / 2 - fs * 0.5, py - fs * 0.85, tw + fs, fs * 1.4, fs * 0.5); ctx.fill();
      ctx.fillStyle = '#fff'; ctx.textAlign = 'center'; ctx.fillText(txt, px, py + fs * 0.1); ctx.restore();
    }
  }
  // countries that already reached the Moon float around it
  function moonCrew(ctx, t) {
    const [mx, my] = MOONP(); const arrived = Object.entries(L).filter(([k, l]) => !l.orbit && t > l.tl + l.dur);
    arrived.forEach(([k], i) => {
      const ang = i * 2.399 + t * 0.35, rr = MOONR * (1.25 + 0.18 * (i % 3)), x = mx + Math.cos(ang) * rr, y = my + Math.sin(ang) * rr * 0.6, s = W * 0.028;
      const img = IMG[k], ar = img.width / img.height;
      ctx.save(); ctx.translate(x, y); ctx.rotate(Math.sin(t + i) * 0.2); ctx.drawImage(img, -s * ar / 2, -s / 2, s * ar, s);
      ctx.strokeStyle = 'rgba(255,255,255,0.8)'; ctx.lineWidth = 1.5; ctx.strokeRect(-s * ar / 2, -s / 2, s * ar, s); ctx.restore();
    });
  }
  function counter(ctx, t, t0, t1, label, from, to, tSwitch) {
    if (t < t0 || t > t1 + 0.3) return;
    const a = clamp((t - t0) / 0.2) * (t > t1 ? 1 - clamp((t - t1) / 0.3) : 1), v = t < tSwitch ? from : to, pop = 1 + 0.25 * (1 - smooth(clamp((t - tSwitch) / 0.3))) * (t >= tSwitch ? 1 : 0);
    ctx.save(); ctx.globalAlpha = a; ctx.textAlign = 'center'; ctx.shadowColor = 'rgba(0,0,0,0.65)'; ctx.shadowBlur = H * 0.008;
    ctx.fillStyle = '#fff'; ctx.font = `700 ${H * 0.022}px Playfair`; ctx.fillText(label, W / 2, H * 0.19);
    ctx.font = `800 ${H * 0.06 * pop}px Playfair`; ctx.fillStyle = t < tSwitch ? '#fff' : '#ffd34d'; ctx.fillText(String(v), W / 2, H * 0.19 + H * 0.065);
    ctx.restore();
  }
  function crown(ctx, camera, t, lonA, latA, lonB, latB, t0, tMove, t1) {
    if (t < t0 || t > t1 + 0.3) return;
    const k = smooth(clamp((t - tMove) / 0.7)), lo = lerp(lonA, lonB, k), la = lerp(latA, latB, k) + Math.sin(k * Math.PI) * 6;
    const p = api.project(camera, lo, la); if (!p[2]) return;
    const s = W * 0.06, a = clamp((t - t0) / 0.25) * (t > t1 ? 1 - clamp((t - t1) / 0.3) : 1);
    ctx.save(); ctx.globalAlpha = a; ctx.translate(p[0], p[1] - s * 0.6); ctx.fillStyle = '#ffcf3a'; ctx.strokeStyle = '#7a5200'; ctx.lineWidth = s * 0.06;
    ctx.beginPath(); ctx.moveTo(-s * 0.5, s * 0.2); ctx.lineTo(-s * 0.5, -s * 0.15); ctx.lineTo(-s * 0.25, s * 0.02); ctx.lineTo(0, -s * 0.3); ctx.lineTo(s * 0.25, s * 0.02); ctx.lineTo(s * 0.5, -s * 0.15); ctx.lineTo(s * 0.5, s * 0.2); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.font = `800 ${W * 0.03}px Playfair`; ctx.textAlign = 'center'; ctx.fillStyle = '#fff'; ctx.shadowColor = 'rgba(0,0,0,0.7)'; ctx.shadowBlur = W * 0.01; ctx.fillText('LARGEST IN AFRICA', 0, s * 0.62); ctx.restore();
  }

  // ---------------- SFX ----------------
  const sfx = [{ t: 0.7, s: 'pop_soft', g: -18 }, { t: E(0) + 0.05, s: 'whoosh_soft', g: -9 }];
  for (const [k, l] of Object.entries(L)) if (!l.late || k === 'PAK') sfx.push({ t: l.tl, s: 'whoosh_light', g: l.late ? -12 : -13 });
  for (const t of [E(2) + 0.05, E(3) + 0.05, E(4) + 0.05, E(5) + 0.05, E(7) + 0.05]) sfx.push({ t, s: 'whoosh_soft', g: -9 });
  sfx.push({ t: T.congo, s: 'pop_soft', g: -15 });

  return {
    duration: END, camera: cam, sfx, T,
    update(t, st) {
      st.params.baseBorder = 0.45;
      for (const [k, l] of Object.entries(L)) {
        const tIn = l.late ? 0.6 + 0.05 * Object.keys(L).indexOf(k) : 0.6 + 0.12 * Object.keys(L).indexOf(k);
        if (t < tIn) continue;
        if (t < l.tl) {   // flag inside the country, pops in during the hook
          const a = smooth(clamp((t - tIn) / 0.35));
          st.flagFill(k, FL[CODES[k].toUpperCase()], LOOK.alpha * a, LOOK.wave, BB[k], LOOK.terrain); st.border(k, 1);
          if (t < tIn + 0.35) st.flash(k, 0.6 * (1 - (t - tIn) / 0.35));
        } else {          // a dark hole is left behind
          const h = smooth(clamp((t - l.tl) / 0.25));
          st.fill(k, '#17120e', 0.88 * h); st.border(k, 0.6);
        }
      }
      // Caspian shore countries glow, the two leaving ones go dark
      if (t > T.caspian - 0.1 && t < E(3) + 0.3) for (const c of ['RUS', 'KAZ', 'IRN']) { st.fill(c, '#7fd3ff', 0.22 * smooth(clamp((t - T.caspian) / 0.3))); st.border(c, 1); }
      // Japan's sun flag at the end
      if (t > T.japan - 0.05) { st.flagFill('JPN', FL.JP, LOOK.alpha * smooth(clamp((t - T.japan) / 0.4)), LOOK.wave, BB.JPN, LOOK.terrain); st.border('JPN', 1); }
      // DR Congo glows when it takes the crown
      if (t > T.congo && t < E(4) + 0.4) { st.fill('COD', '#ffd34d', 0.3 * smooth(clamp((t - T.congo) / 0.3))); st.border('COD', 1); }
    },
    drawWorld(t, ctx, camera) {
      const Lb = (lon, lat, text, a, b, o = {}) => drawLabel(ctx, camera, lon, lat, text, t, a, b, Object.assign({ size: 0.04 }, o));
      Lb(51.4, 42.2, 'CASPIAN SEA', T.caspian, E(3) + 0.2, { size: 0.036, color: '#bfe8ff' });
      crown(ctx, camera, t, 2.6, 28.0, 19.5, 1.5, T.africa + 0.2, T.congo - 0.2, E(4) + 0.3);
      if (t > T.everest - 0.3 && t < T.orbiting) drawPulse(ctx, camera, 86.93, 27.99, t, T.everest - 0.3, { r1: 0.05, rings: 2 });
      for (const k of Object.keys(L)) burnHole(ctx, camera, k, L[k], t);
      for (const k of Object.keys(L)) cutout(ctx, camera, k, t);
      for (const c of chars) c.draw(ctx, t, camera);
    },
    drawHud(t, ctx) {
      drawMoon(ctx, t); moonCrew(ctx, t);
      counter(ctx, t, T.two - 0.1, E(2) + 0.2, 'ISTANBUL: CONTINENTS', 2, 0, T.zero);
      counter(ctx, t, T.caspian, E(3) + 0.2, 'CASPIAN SEA SHORES', 5, 3, T.two2);
      captions.draw(ctx, t, W, H);
    },
  };
}

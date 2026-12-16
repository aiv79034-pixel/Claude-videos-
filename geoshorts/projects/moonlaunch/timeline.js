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
    moon: wt('Moon'), launched: wt('launched'), turkey: wt('Turkey'), goes: wt('goes'), istanbul: wt('Istanbul'), only: wt('only'),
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
  function cutout(ctx, camera, k, t) {
    const l = L[k]; if (t < l.t0) return;
    const fly = clamp((t - l.tl) / l.dur);
    if (!l.orbit && fly >= 1) return;
    let rings = t < l.tl ? projRings(camera, k) : (frozen[k] ||= projRings(camera, k));
    if (!rings.length) return;
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (const r of rings) for (const [x, y] of r) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, size = Math.max(x1 - x0, y1 - y0, 4);
    let tx = cx, ty = cy, sc = 1, rot = 0;
    const shake = t < l.tl ? clamp((t - l.t0) / (l.tl - l.t0)) : 0;
    if (shake > 0 && shake < 1) { tx += Math.sin(t * 90) * W * 0.004 * shake; ty += Math.cos(t * 77) * W * 0.003 * shake; }
    let lift = 0;
    if (t >= l.tl) {
      if (l.orbit) {      // Nepal: rise, then circle the globe in screen space
        const up = EASE.soft(clamp((t - l.tl) / 0.9)); lift = up;
        const ph = Math.max(0, t - l.tl - 0.9), gc = [W * 0.5, H * 0.5], rad = W * 0.43;
        const ang = -Math.PI / 2 - ph * 1.15;
        const ox = gc[0] + Math.cos(ang) * rad, oy = gc[1] + Math.sin(ang) * rad * 0.75;
        const o = t - l.tl < 0.9 ? 0 : smooth(clamp((t - l.tl - 0.9) / 0.6));
        tx = lerp(cx, ox, o); ty = lerp(cy - up * H * 0.06, oy, o); sc = lerp(1 + up * 0.15, (W * 0.13) / size, o); rot = Math.sin(t * 2) * 0.08;
      } else {
        const e = EASE.soft(fly), [mx, my] = MOONP();
        lift = clamp(fly * 4);
        tx = lerp(cx, mx, e); ty = lerp(cy, my, e) - Math.sin(e * Math.PI) * H * 0.12; sc = lerp(1.12, (MOONR * 0.55) / size, e); rot = Math.sin(fly * 6) * 0.08;
      }
    }
    const a = l.orbit ? 1 - smooth(clamp((t - E(7) - 0.2) / 0.3)) + smooth(clamp((t - T.looks - 0.2) / 0.4)) : 1 - smooth(clamp((fly - 0.82) / 0.18));
    if (a <= 0.01) return;
    ctx.save(); ctx.globalAlpha = a;
    ctx.translate(tx, ty); ctx.rotate(rot); ctx.scale(sc, sc); ctx.translate(-cx, -cy);
    const path = () => { ctx.beginPath(); for (const r of rings) { r.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath(); } };
    const th = Math.max(3, size * 0.06) * lift;
    if (lift > 0) {   // rocket flame + glow under the cut-out
      const fx = cx, fy = y1 + th * 0.8, base = Math.min(size * 0.5, Math.max(size * 0.16, W * 0.02 / sc));
      // smoke trail (puffs trailing below, growing and fading)
      for (let i = 0; i < 7; i++) { const u = ((t * 2.2 + i / 7) % 1), r = base * (0.5 + u * 1.6), yy = fy + base * (0.6 + u * 3.2), xx = fx + Math.sin(i * 2.1 + t * 3) * base * 0.35 * u;
        ctx.fillStyle = `rgba(225,222,215,${(0.45 * (1 - u) * lift).toFixed(3)})`; ctx.beginPath(); ctx.arc(xx, yy, r, 0, Math.PI * 2); ctx.fill(); }
      const fl = base * (2.2 + 0.35 * Math.sin(t * 47) + 0.2 * Math.sin(t * 83)) * lift;
      const flame = (w, len, c0, c1) => { const g = ctx.createLinearGradient(fx, fy, fx, fy + len); g.addColorStop(0, c0); g.addColorStop(1, c1);
        ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(fx - w, fy); ctx.bezierCurveTo(fx - w, fy + len * 0.45, fx - w * 0.15, fy + len * 0.8, fx, fy + len); ctx.bezierCurveTo(fx + w * 0.15, fy + len * 0.8, fx + w, fy + len * 0.45, fx + w, fy); ctx.closePath(); ctx.fill(); };
      ctx.save(); ctx.globalCompositeOperation = 'lighter';
      flame(base * 0.75, fl * 1.1, 'rgba(255,90,20,0.75)', 'rgba(255,40,0,0)');
      flame(base * 0.5, fl * 0.85, 'rgba(255,190,60,0.95)', 'rgba(255,120,20,0)');
      flame(base * 0.24, fl * 0.55, 'rgba(255,255,235,1)', 'rgba(255,230,140,0)');
      ctx.restore();
      ctx.save(); ctx.translate(0, th); path(); ctx.fillStyle = '#4a3a2a'; ctx.fill(); ctx.restore();       // earth edge (thickness)
      ctx.save(); ctx.translate(0, th * 0.5); path(); ctx.fillStyle = '#6b543b'; ctx.fill(); ctx.restore();
    }
    ctx.save(); path(); ctx.clip();
    ctx.fillStyle = k === 'NPL' ? '#dc143c' : '#ffffff'; ctx.fillRect(x0, y0, x1 - x0, y1 - y0);
    const img = IMG[k], ar = img.width / img.height, w = Math.max(x1 - x0, (y1 - y0) * ar), h = w / ar;
    ctx.drawImage(img, cx - w / 2, cy - h / 2, w, h);
    ctx.restore();
    path(); ctx.lineWidth = Math.max(1.5, W * 0.003) / sc; ctx.strokeStyle = '#ffffff'; ctx.lineJoin = 'round'; ctx.stroke();
    for (const [txt, lo, la] of l.labels || []) {      // city / mountain labels ride along
      const p = frozen[k] && t >= l.tl ? (l._lp ||= {})[txt] ||= api.project(camera, lo, la) : api.project(camera, lo, la);
      if (!p[2]) continue; const fs = W * 0.034 / Math.max(0.6, sc);
      ctx.font = `800 ${fs}px Playfair`; ctx.textAlign = 'center'; ctx.lineWidth = fs * 0.18; ctx.strokeStyle = 'rgba(0,0,0,0.65)'; ctx.fillStyle = '#ffe08a';
      ctx.strokeText(txt, p[0], p[1] - fs * 0.6); ctx.fillText(txt, p[0], p[1] - fs * 0.6);
      ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(p[0], p[1], fs * 0.16, 0, Math.PI * 2); ctx.fill();
    }
    if (l.towers) {     // two little towers riding on the cut-out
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
      for (const s of smoke) s.draw(ctx, t, camera);
      Lb(51.4, 42.2, 'CASPIAN SEA', T.caspian, E(3) + 0.2, { size: 0.036, color: '#bfe8ff' });
      crown(ctx, camera, t, 2.6, 28.0, 19.5, 1.5, T.africa + 0.2, T.congo - 0.2, E(4) + 0.3);
      if (t > T.everest - 0.3 && t < T.orbiting) drawPulse(ctx, camera, 86.93, 27.99, t, T.everest - 0.3, { r1: 0.05, rings: 2 });
      for (const k of Object.keys(L)) cutout(ctx, camera, k, t);
      for (const c of chars) c.draw(ctx, t, camera);
    },
    drawHud(t, ctx) {
      drawMoon(ctx, t); moonCrew(ctx, t);
      counter(ctx, t, T.two - 0.1, E(2) + 0.2, 'CITIES ON TWO CONTINENTS', 1, 0, T.zero);
      counter(ctx, t, T.caspian, E(3) + 0.2, 'CASPIAN SEA SHORES', 5, 3, T.two2);
      captions.draw(ctx, t, W, H);
    },
  };
}

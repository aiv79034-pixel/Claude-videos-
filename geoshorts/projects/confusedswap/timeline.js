// CONFUSEDSWAP — "Imagine that every country on Earth swapped places with the country people always confuse it with."
// Countries are cut out (true outline, flag inside, earth edge) and fly in 3D (true km size, arc altitude) to their
// partner's place. Props are the user's ChatGPT art (assets/props/confusedswap, chroma-keyed).
export async function build(api) {
  const { S2, EASE } = api;
  const { FlagChar, Captions, drawLabel, drawPulse, clamp, lerp, smooth } = S2;
  const W = api.W, H = api.H, PR = '/projects/confusedswap/';
  const get = async (f) => (await fetch(PR + f)).json();
  const words = await get('audio/script_words.json'), caps = await get('audio/captions.json'), lines = await get('audio/lines.json');
  const RT = await get('audio/reactions_timed.json');
  const E = (i) => lines[i].t1, S = (i) => lines[i].t0;
  const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
  const at = (w, after = 0) => { for (const x of words) if (x.t0 >= after && norm(x.w) === norm(w)) return x.t0; throw new Error('word ' + w); };
  const T = {
    austria: at('Austria'), lands: at('lands'), everything: at('everything'), kill: at('kill'),
    australia: at('Australia', S(2)), drops: at('drops'), covers: at('covers'), germany: at('Germany'), kangaroos: at('kangaroos'),
    slovakia: at('Slovakia'), swap: at('swap', S(3)), nobody: at('nobody', S(3)), noteven: at('Not', S(3)),
    sweden: at('Sweden'), flat: at('flatpack', S(4)), mountain: at('mountain'),
    guineas: at('Guineas'), whos: at('nobody', S(5)), spinning: at('spinning'),
    winner: at('winner'), dominica: at('Dominica'), swaps2: at('swaps', S(7)), sixty: at('sixtyfive'), bigger: at('bigger', S(7)),
    outback: at('outback', S(8)), tshirt: at('Tshirt', S(8)), lie: at('lie'),
  };
  const R = (c, n = 1) => { let k = 0; for (const r of RT) if (r.country === c && ++k === n) return r; return null; };
  const END = Math.max(E(8), RT[RT.length - 1].t1) + 1.4;
  // a line 'ends' only after the reactions that follow it
  const A = (i) => Math.max(E(i), ...RT.filter((r) => r.after_line === i).map((r) => r.t1)) + 0.05;

  // ---------------- assets ----------------
  const CODES = { AUT: 'at', AUS: 'au', SVK: 'sk', SVN: 'si', SWE: 'se', CHE: 'ch', GIN: 'gn', GNB: 'gw', GNQ: 'gq', PNG: 'pg', DMA: 'dm', DOM: 'do', DEU: 'de' };
  const FL = await api.flags(Object.values(CODES).map((c) => c.toUpperCase()));
  const IMG = {}; for (const [k, c] of Object.entries(CODES)) IMG[k] = await api.image(`/assets/flags/${c}.png`);
  const P = {}; for (const n of ['kangaroo_hop', 'kangaroo_stand', 'spider', 'snake', 'crocodile', 'flatpack_box', 'screw', 'tshirt_austria', 'dust_puff']) P[n] = await api.image(`/assets/props/confusedswap/${n}.png`);
  const SH = api.manifest.shapes, LOOK = { alpha: 0.86, wave: 1.8, terrain: 0.3 };
  const KM = 111.32, D2R = Math.PI / 180;
  const ringArea = (r) => { let a = 0; for (let i = 0; i < r.length; i++) { const [x1, y1] = r[i], [x2, y2] = r[(i + 1) % r.length]; a += x1 * y2 - x2 * y1; } return Math.abs(a / 2); };
  // country shape in local km around the centre of its main ring (keeps the biggest islands only)
  const SHAPE = {};
  for (const k of Object.keys(CODES)) {
    const rings = SH[k].slice().sort((a, b) => ringArea(b) - ringArea(a)), big = ringArea(rings[0]);
    const keep = rings.filter((r) => ringArea(r) > big * 0.015).slice(0, 8);
    let a = 1e9, b = -1e9, c = 1e9, d = -1e9; for (const [lo, la] of rings[0]) { a = Math.min(a, lo); b = Math.max(b, lo); c = Math.min(c, la); d = Math.max(d, la); }
    const ctr = [(a + b) / 2, (c + d) / 2];
    let A = 1e9, B = -1e9, C = 1e9, Dd = -1e9; for (const r of keep) for (const [lo, la] of r) { A = Math.min(A, lo); B = Math.max(B, lo); C = Math.min(C, la); Dd = Math.max(Dd, la); }
    SHAPE[k] = { ctr, bb: [A, B, C, Dd], km: keep.map((r) => r.map(([lo, la]) => [(lo - ctr[0]) * KM * Math.cos(la * D2R), (la - ctr[1]) * KM])) };
  }
  const BB = (k) => SHAPE[k].bb;
  const ll2v = (lo, la) => [Math.cos(la * D2R) * Math.cos(lo * D2R), Math.cos(la * D2R) * Math.sin(lo * D2R), Math.sin(la * D2R)];
  const v2ll = (v) => [Math.atan2(v[1], v[0]) / D2R, Math.asin(Math.max(-1, Math.min(1, v[2]))) / D2R];
  function slerp(a, b, u) {
    const A = ll2v(...a), B = ll2v(...b), dot = Math.max(-1, Math.min(1, A[0] * B[0] + A[1] * B[1] + A[2] * B[2])), om = Math.acos(dot);
    if (om < 1e-6) return a; const s0 = Math.sin((1 - u) * om) / Math.sin(om), s1 = Math.sin(u * om) / Math.sin(om);
    return v2ll([A[0] * s0 + B[0] * s1, A[1] * s0 + B[1] * s1, A[2] * s0 + B[2] * s1]);
  }
  const gcKm = (a, b) => { const A = ll2v(...a), B = ll2v(...b); return Math.acos(Math.max(-1, Math.min(1, A[0] * B[0] + A[1] * B[1] + A[2] * B[2]))) * 6371; };

  // ---------------- swaps: [t0 pop/wobble, tl lift-off, dur, to] ----------------
  const ctr = (k) => SHAPE[k].ctr;
  const AUT_LAND = [133.6, -24.2];
  const GC = [-6.5, 6.5];   // centre of the Guinea spin (Gulf of Guinea coast)
  const SW = {
    AUT: { t0: T.austria + 0.2, tl: T.austria + 0.75, dur: 2.2, to: AUT_LAND, h: 0.16 },
    AUS: { t0: T.australia - 0.1, tl: T.australia + 0.35, dur: 2.3, to: ctr('AUT'), h: 0.2, hole: 0.5 },
    SVK: { t0: S(3) + 0.3, tl: T.swap - 0.1, dur: 1.2, to: ctr('SVN'), h: 0.012, pop: true },
    SVN: { t0: S(3) + 0.4, tl: T.swap - 0.1, dur: 1.2, to: ctr('SVK'), h: 0.018, pop: true },
    SWE: { t0: T.sweden - 0.3, tl: T.sweden + 0.15, dur: 1.6, to: [ctr('CHE')[0] + 0.6, ctr('CHE')[1] - 0.2], h: 0.05, pop: true },
    CHE: { t0: T.sweden - 0.3, tl: T.sweden + 0.15, dur: 1.6, to: [16.5, 62.5], h: 0.04, pop: true },
    PNG: { t0: S(5) + 0.1, tl: S(5) + 0.4, dur: 1.7, to: [GC[0] + 9, GC[1] - 2], h: 0.18 },
    GIN: { t0: 0, tl: 1e9, to: null }, GNB: { t0: 0, tl: 1e9, to: null }, GNQ: { t0: 0, tl: 1e9, to: null },
    DMA: { t0: T.swaps2 - 0.2, tl: T.swaps2 + 0.3, dur: 1.4, to: ctr('DOM'), h: 0.03 },
    DOM: { t0: T.swaps2 - 0.2, tl: T.swaps2 + 0.3, dur: 1.4, to: ctr('DMA'), h: 0.02 },
  };
  const SPIN = { t0: T.guineas + 0.3, fast: T.spinning, list: ['GIN', 'GNB', 'GNQ', 'PNG'] };
  const ease = (u) => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);
  // geographic pose (centre, altitude, extra rotation in rad) of a country at time t
  function pose(k, t) {
    const s = SW[k], home = ctr(k);
    if (SPIN.list.includes(k) && k !== 'PNG' && t <= SPIN.t0) return { c: home, alt: 0, rot: 0, on: false };
    if (SPIN.list.includes(k) && t > SPIN.t0) {
      const st = k === 'PNG' ? SW.PNG.to : home, r0 = [st[0] - GC[0], st[1] - GC[1]], R0 = Math.hypot(...r0), a0 = Math.atan2(r0[1], r0[0]);
      const tt = t - SPIN.t0, ang = a0 + 0.6 * tt * tt + (t > SPIN.fast ? 3.0 * (t - SPIN.fast) * (t - SPIN.fast) : 0);
      const rad = lerp(R0, 7.5, smooth(clamp(tt / 0.8)));
      return { c: [GC[0] + Math.cos(ang) * rad * 1.15, GC[1] + Math.sin(ang) * rad], alt: 0.006 * smooth(clamp(tt / 0.5)), rot: -(ang - a0) * 0.6, on: true };
    }
    if (t < s.t0) return { c: home, alt: 0, rot: 0, on: false };
    if (t < s.tl) { const w = clamp((t - s.t0) / Math.max(0.05, s.tl - s.t0)); return { c: home, alt: s.pop ? 0.004 * smooth(w) : 0, rot: Math.sin(t * 40) * 0.02 * w, on: true, wob: w }; }
    const u = clamp((t - s.tl) / s.dur), e = ease(u);
    return { c: slerp(home, s.to, e), alt: Math.sin(Math.PI * u) * s.h + (s.pop ? 0.004 : 0), rot: Math.sin(u * Math.PI * 2) * 0.05, on: true, landed: u >= 1, u };
  }
  const geo = (c, dx, dy, rot) => { const cr = Math.cos(rot), sr = Math.sin(rot), x = dx * cr - dy * sr, y = dx * sr + dy * cr;
    const la = c[1] + y / KM; return [c[0] + x / (KM * Math.max(0.05, Math.cos(la * D2R))), la]; };
  function screenRings(camera, k, ps) {
    const out = [];
    for (const r of SHAPE[k].km) { const pr = []; let vis = 0; for (const [dx, dy] of r) { const [lo, la] = geo(ps.c, dx, dy, ps.rot); const p = api.project(camera, lo, la, ps.alt); if (p[2]) vis++; pr.push([p[0], p[1]]); } if (vis > r.length * 0.6) out.push(pr); }
    return out;
  }
  function drawCut(ctx, camera, k, t) {
    const ps = pose(k, t); if (!ps.on) return;
    const pc = api.project(camera, ps.c[0], ps.c[1], ps.alt); if (!pc[2]) return;
    const rings = screenRings(camera, k, ps); if (!rings.length) return;
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (const r of rings) for (const [x, y] of r) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    const size = Math.max(x1 - x0, y1 - y0); if (size < 2) return;
    const path = (dy = 0) => { ctx.beginPath(); for (const r of rings) { r.forEach(([x, y], i) => (i ? ctx.lineTo(x, y + dy) : ctx.moveTo(x, y + dy))); ctx.closePath(); } };
    const lifted = ps.alt > 0.0005 || (SW[k].pop && t > SW[k].t0), pop = SW[k].pop ? smooth(clamp((t - SW[k].t0) / 0.3)) : 1;
    const fade = k === 'AUS' && t > A(2) ? 1 - 0.72 * smooth(clamp((t - A(2)) / 0.6)) : 1;
    ctx.save(); ctx.globalAlpha = pop * fade;
    if (ps.alt > 0.002) {   // ground shadow
      const gs = screenRings(camera, k, { c: ps.c, alt: 0, rot: ps.rot });
      ctx.save(); ctx.filter = `blur(${Math.max(2, size * 0.03)}px)`; ctx.fillStyle = `rgba(0,0,0,${0.35 * clamp(ps.alt / 0.02)})`;
      ctx.beginPath(); for (const r of gs) { r.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath(); } ctx.fill(); ctx.restore();
    }
    const th = Math.max(2.5, Math.min(W * 0.012, size * 0.05)) * (lifted ? 1 : 0);
    if (th > 0) { path(th); ctx.fillStyle = '#3f3124'; ctx.fill(); path(th * 0.5); ctx.fillStyle = '#5e4a35'; ctx.fill(); }
    ctx.save(); path(); ctx.clip(); ctx.fillStyle = '#fff'; ctx.fillRect(x0, y0, x1 - x0, y1 - y0);
    const img = IMG[k], ar = img.width / img.height, w = Math.max(x1 - x0, (y1 - y0) * ar), h = w / ar;
    ctx.drawImage(img, (x0 + x1) / 2 - w / 2, (y0 + y1) / 2 - h / 2, w, h);
    const sh = ctx.createLinearGradient(x0, y0, x1, y1); sh.addColorStop(0, 'rgba(255,255,255,0.18)'); sh.addColorStop(1, 'rgba(0,0,0,0.18)'); ctx.fillStyle = sh; ctx.fillRect(x0, y0, x1 - x0, y1 - y0);
    ctx.restore();
    path(); ctx.lineJoin = 'round'; ctx.lineWidth = Math.max(1.5, W * 0.0035); ctx.strokeStyle = '#fff'; ctx.stroke();
    ctx.restore();
    // landing dust
    if (SW[k].dur && t > SW[k].tl + SW[k].dur && t < SW[k].tl + SW[k].dur + 0.8 && !SPIN.list.includes(k)) {
      const u = (t - SW[k].tl - SW[k].dur) / 0.8, s2 = Math.max(W * 0.12, size * 0.5) * (0.7 + 0.5 * u), im = P.dust_puff;
      ctx.save(); ctx.globalAlpha = 0.9 * (1 - u);
      for (const sx of [-1, 1]) ctx.drawImage(im, (sx < 0 ? x0 - s2 * 0.55 : x1 - s2 * 0.45), y1 - s2 * im.height / im.width * 0.8, s2, s2 * im.height / im.width);
      ctx.restore();
    }
  }
  // props anchored to the ground (lon/lat), popping in, optional hop path
  function prop(ctx, camera, t, img, o) {
    if (t < o.t0 || t > (o.t1 ?? 1e9) + 0.3) return;
    let lo = o.lon, la = o.lat, hop = 0;
    if (o.path) { const u = ((t - o.t0) * (o.speed || 0.35)) % 1, n = o.path.length - 1, f = u * n, i = Math.floor(f), g = f - i;
      lo = lerp(o.path[i][0], o.path[i + 1][0], g); la = lerp(o.path[i][1], o.path[i + 1][1], g); }
    if (o.hop) hop = Math.abs(Math.sin((t - o.t0) * (o.hopRate || 5) + (o.ph || 0)));
    const p = api.project(camera, lo, la); if (!p[2]) return;
    const k = clamp((t - o.t0) / 0.25), pop = k < 1 ? (k < 0.7 ? lerp(0.2, 1.15, k / 0.7) : lerp(1.15, 1, (k - 0.7) / 0.3)) : 1;
    const a = t > (o.t1 ?? 1e9) ? 1 - clamp((t - o.t1) / 0.3) : 1, w = W * o.size * pop, h = w * img.height / img.width;
    ctx.save(); ctx.globalAlpha = a; ctx.translate(p[0], p[1] - hop * H * (o.hopH || 0.025)); ctx.rotate((o.rot || 0) + (o.wig ? Math.sin(t * 9) * 0.06 : 0)); if (o.flip) ctx.scale(-1, 1);
    ctx.shadowColor = 'rgba(0,0,0,0.45)'; ctx.shadowBlur = W * 0.012; ctx.shadowOffsetY = W * 0.006;
    ctx.drawImage(img, -w / 2, -h, w, h); ctx.restore();
  }
  // dashed great-circle arcs between the confused pairs (hook)
  function pairArc(ctx, camera, t, a, b, t0, t1, h = 0.08) {
    if (t < t0 || t > t1 + 0.3) return;
    const k = CEASEc(clamp((t - t0) / 0.7)), al = t > t1 ? 1 - clamp((t - t1) / 0.3) : 1, pts = [];
    for (let i = 0; i <= 48 * k; i++) { const u = i / 48, c = slerp(a, b, u), p = api.project(camera, c[0], c[1], Math.sin(Math.PI * u) * h); if (p[2]) pts.push(p); }
    if (pts.length < 2) return;
    ctx.save(); ctx.globalAlpha = al; ctx.strokeStyle = '#ffe14a'; ctx.lineWidth = W * 0.006; ctx.setLineDash([W * 0.018, W * 0.012]); ctx.lineCap = 'round';
    ctx.shadowColor = 'rgba(0,0,0,0.5)'; ctx.shadowBlur = W * 0.01;
    ctx.beginPath(); pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.stroke(); ctx.setLineDash([]);
    if (k >= 1) { const m = pts[Math.floor(pts.length / 2)], fs = W * 0.06 * (1 + 0.1 * Math.sin(t * 6));
      ctx.font = `${fs}px Archivo`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineWidth = fs * 0.16; ctx.strokeStyle = '#000'; ctx.strokeText('?', m[0], m[1]); ctx.fillStyle = '#ffe14a'; ctx.fillText('?', m[0], m[1]); }
    ctx.restore();
  }
  const CEASEc = (x) => 1 - Math.pow(1 - x, 3);
  function bigText(ctx, t, txt, t0, t1, y, size, color = '#fff', rot = -4) {
    if (t < t0 || t > t1 + 0.3) return;
    const k = clamp((t - t0) / 0.25), pop = k < 1 ? lerp(1.6, 1, CEASEc(k)) : 1, a = clamp((t - t0) / 0.12) * (t > t1 ? 1 - clamp((t - t1) / 0.3) : 1), fs = W * size;
    ctx.save(); ctx.globalAlpha = a; ctx.translate(W / 2, H * y); ctx.rotate(rot * D2R); ctx.scale(pop, pop);
    ctx.font = `${fs}px Archivo`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    ctx.lineWidth = fs * 0.18; ctx.strokeStyle = '#000'; ctx.strokeText(txt, 0, 0); ctx.fillStyle = color; ctx.fillText(txt, 0, 0); ctx.restore();
  }
  function tshirt(ctx, t) {
    const t0 = T.tshirt - 0.1, t1 = END; if (t < t0) return;
    const k = clamp((t - t0) / 0.35), im = P.tshirt_austria, w = W * 0.5 * lerp(0.3, 1, CEASEc(k)), h = w * im.height / im.width;
    const x = W / 2, y = H * 0.2 + Math.sin(t * 1.5) * H * 0.004, rot = -0.05 + Math.sin(t * 1.2) * 0.015;
    ctx.save(); ctx.globalAlpha = clamp((t - t0) / 0.2) * (t > T.lie + 2.6 ? 1 - clamp((t - T.lie - 2.6) / 0.4) : 1); ctx.translate(x, y); ctx.rotate(rot);
    ctx.shadowColor = 'rgba(0,0,0,0.5)'; ctx.shadowBlur = W * 0.03; ctx.shadowOffsetY = W * 0.01; ctx.drawImage(im, -w / 2, -h / 2, w, h); ctx.shadowColor = 'transparent';
    // "NO" crossed out with a red marker, then a red stamp
    const s = clamp((t - T.lie + 0.15) / 0.3);
    if (s > 0) { const nx0 = -w * 0.205, nx1 = -w * 0.105, ny = -h * 0.255;   // the word "NO" on the shirt
      ctx.strokeStyle = '#e0141e'; ctx.lineWidth = w * 0.022; ctx.lineCap = 'round';
      ctx.beginPath(); ctx.moveTo(nx0 - w * 0.02, ny + h * 0.03); ctx.lineTo(lerp(nx0 - w * 0.02, nx1 + w * 0.02, s), lerp(ny + h * 0.03, ny - h * 0.03, s)); ctx.stroke(); }
    const st = clamp((t - T.lie - 0.25) / 0.25);
    if (st > 0) { const sc = lerp(2.2, 1, CEASEc(st)), fs = w * 0.11; ctx.save(); ctx.translate(w * 0.12, h * 0.46); ctx.rotate(-0.22); ctx.scale(sc, sc); ctx.globalAlpha *= st;
      ctx.font = `${fs}px Archivo`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; const tw = ctx.measureText('OFFICIALLY A LIE').width;
      ctx.strokeStyle = '#e0141e'; ctx.lineWidth = fs * 0.12; ctx.strokeRect(-tw / 2 - fs * 0.35, -fs * 0.75, tw + fs * 0.7, fs * 1.5);
      ctx.fillStyle = '#e0141e'; ctx.fillText('OFFICIALLY A LIE', 0, fs * 0.05); ctx.restore(); }
    ctx.restore();
  }

  // ---------------- camera (9:16) ----------------
  const cam = api.camera([
    { t: 0, lon: 30, lat: 20, globe: 0.5, drift: { pan: [3, 0] } },
    { from: 0.4, t: E(0), lon: 55, lat: 18, globe: 0.53, ease: 'soft', path: 'direct', drift: { pan: [2, 0] } },
    { from: A(0), t: T.austria + 0.6, lon: 14.2, lat: 47.6, span: 1500, tilt: 18, ease: 'dive', drift: { zoom: 1.5 } },
    { from: SW.AUT.tl + 0.1, t: SW.AUT.tl + SW.AUT.dur + 0.15, lon: AUT_LAND[0], lat: AUT_LAND[1] - 1, span: 3600, tilt: 14, ease: 'ref', rho: 1.5, drift: { zoom: 1.5 } },
    { from: SW.AUS.tl - 0.1, t: SW.AUS.tl + SW.AUS.dur + 0.2, lon: 14, lat: 46, span: 5600, tilt: 10, ease: 'ref', rho: 1.5, drift: { zoom: 1.2 } },
    { from: A(2), t: T.slovakia + 0.3, lon: 16.8, lat: 47.6, span: 1250, tilt: 18, ease: 'dive', drift: { zoom: 1.5 } },
    { from: A(3), t: T.sweden + 0.2, lon: 12.5, lat: 55, span: 3300, tilt: 10, ease: 'ref', rho: 1.2 },
    { from: SW.SWE.tl + SW.SWE.dur - 0.2, t: T.flat + 0.2, lon: 8.6, lat: 46.6, span: 1700, tilt: 16, ease: 'soft', path: 'direct', drift: { zoom: 1.5 } },
    { from: A(4), t: T.guineas + 0.2, lon: GC[0] + 1, lat: GC[1] - 1, span: 4600, tilt: 10, ease: 'ref', rho: 1.4, drift: { zoom: 1.2 } },
    { from: A(5), t: T.dominica + 0.2, lon: -66.4, lat: 17.0, span: 1500, tilt: 14, ease: 'ref', rho: 1.4, drift: { zoom: 1.5 } },
    { from: A(7), t: T.outback + 0.3, lon: AUT_LAND[0], lat: AUT_LAND[1] + 2.6, span: 2300, tilt: 18, ease: 'ref', rho: 1.5, drift: { zoom: 1.5 } },
  ]);

  // ---------------- characters (voiced reactions, written above) ----------------
  let sd = 1; const fc = (o) => new FlagChar(Object.assign({ size: 0.11, seed: sd++ }, o));
  const say = (r, extra = 0.4) => (r ? { talk: [[r.t0, r.t1]], label: [{ t0: r.t0, t1: r.t1 + extra, text: r.text }] } : {});
  const a1 = R('Austria', 1), de = R('Germany'), au = R('Australia'), sk = R('Slovakia'), si = R('Slovenia'), se = R('Sweden'), pg = R('Papua New Guinea'), dr = R('Dominican Republic'), a2 = R('Austria', 2);
  const chars = [
    fc({ img: IMG.AUT, lon: AUT_LAND[0] + 1.5, lat: AUT_LAND[1] + 4.5, t0: T.everything, t1: E(1) + 1.8, refSpan: 3600, expr: [[0, 'nervous'], [a1.t0, 'scared']], ...say(a1) }),
    fc({ img: IMG.DEU, lon: 9.0, lat: 51.5, t0: T.germany, t1: au.t1 + 0.4, refSpan: 7600, expr: [[0, 'shocked']], ...say(de) }),
    fc({ img: IMG.AUS, lon: 22.5, lat: 44.5, t0: au.t0 - 0.5, t1: au.t1 + 0.5, refSpan: 7600, expr: [[0, 'happy']], ...say(au) }),
    fc({ img: IMG.SVK, lon: ctr('SVN')[0] - 0.3, lat: ctr('SVN')[1] + 1.3, t0: sk.t0 - 0.4, t1: si.t1 + 0.5, refSpan: 1250, size: 0.1, expr: [[0, 'confused']], ...say(sk) }),
    fc({ img: IMG.SVN, lon: ctr('SVK')[0] + 0.3, lat: ctr('SVK')[1] + 1.3, t0: sk.t0 - 0.4, t1: si.t1 + 0.5, refSpan: 1250, size: 0.1, expr: [[0, 'neutral']], ...say(si) }),
    fc({ img: IMG.SWE, lon: 10.6, lat: 47.9, t0: se.t0 - 0.4, t1: se.t1 + 0.5, refSpan: 1700, expr: [[0, 'neutral']], ...say(se) }),
    fc({ img: IMG.PNG, lon: GC[0], lat: GC[1] + 9.5, t0: pg.t0 - 0.4, t1: pg.t1 + 0.5, refSpan: 4600, expr: [[0, 'angry']], ...say(pg) }),
    fc({ img: IMG.DOM, lon: -61.4, lat: 17.4, t0: dr.t0 - 0.4, t1: dr.t1 + 0.5, refSpan: 1500, expr: [[0, 'angry']], ...say(dr) }),
    fc({ img: IMG.AUT, lon: AUT_LAND[0] + 2.2, lat: AUT_LAND[1] + 1.6, t0: T.outback, t1: END + 1, refSpan: 1900, expr: [[0, 'neutral'], [T.lie, 'shocked'], [a2.t0, 'nervous']], ...say(a2, 1.5) }),
  ];
  const captions = new Captions(caps);

  // ---------------- SFX ----------------
  const sfx = [{ t: 0.6, s: 'pop_soft', g: -17 }];
  for (const k of ['AUT', 'AUS', 'SVK', 'SWE', 'PNG', 'DMA']) sfx.push({ t: SW[k].tl, s: 'whoosh_light', g: -12 });
  for (const k of ['AUT', 'AUS', 'SVK', 'SWE', 'DMA']) sfx.push({ t: SW[k].tl + SW[k].dur, s: 'pop_soft', g: -15 });
  for (const t of [A(0), A(2), A(4), A(5), A(7)]) sfx.push({ t, s: 'whoosh_soft', g: -10 });
  sfx.push({ t: T.sixty, s: 'pop_soft', g: -13 }, { t: T.lie, s: 'pop_soft', g: -12 });

  return {
    duration: END, camera: cam, sfx, T,
    update(t, st) {
      st.params.baseBorder = 0.45;
      const hookIn = (i) => 0.5 + 0.18 * i;
      Object.keys(SW).forEach((k, i) => {
        const s = SW[k], tin = hookIn(i);
        if (t < tin) return;
        if (t < s.tl && !(SPIN.list.includes(k) && t > SPIN.t0)) {   // flag inside the country
          const a = smooth(clamp((t - tin) / 0.35)); st.flagFill(k, FL[CODES[k].toUpperCase()], LOOK.alpha * a, LOOK.wave, BB(k), LOOK.terrain); st.border(k, 1);
          if (t < tin + 0.35) st.flash(k, 0.5 * (1 - (t - tin) / 0.35));
        } else {     // the ground it left behind
          const h = smooth(clamp((t - Math.min(s.tl, SPIN.list.includes(k) ? SPIN.t0 : 1e9)) / 0.3));
          st.fill(k, '#2a1f16', (s.hole ?? 0.8) * h); st.border(k, 0.7);
        }
      });
    },
    drawWorld(t, ctx, camera) {
      // hook: the confused pairs
      const pairs = [['AUT', 'AUS', 0.14], ['SVK', 'SVN', 0.02], ['SWE', 'CHE', 0.04], ['DMA', 'DOM', 0.03], ['GIN', 'PNG', 0.2]];
      pairs.forEach(([a, b, h], i) => pairArc(ctx, camera, t, ctr(a), ctr(b), 0.9 + i * 0.35, E(0) - 0.1, h));
      // landed / resting cut-outs first, flying ones on top
      const order = Object.keys(SW).filter((k) => SW[k].to || SPIN.list.includes(k)).sort((a, b) => pose(a, t).alt - pose(b, t).alt);
      for (const k of order) drawCut(ctx, camera, k, t);
      // Australia: everything is trying to kill Austria
      prop(ctx, camera, t, P.spider, { lon: AUT_LAND[0] + 7.0, lat: AUT_LAND[1] + 0.2, t0: T.everything, t1: E(1) + 1.6, size: 0.27, wig: true });
      prop(ctx, camera, t, P.snake, { lon: AUT_LAND[0] - 7.0, lat: AUT_LAND[1] - 3.0, t0: T.everything + 0.25, t1: E(1) + 1.6, size: 0.24, wig: true });
      prop(ctx, camera, t, P.crocodile, { lon: AUT_LAND[0] + 2.0, lat: AUT_LAND[1] - 7.5, t0: T.kill - 0.05, t1: E(1) + 1.6, size: 0.33, rot: -0.04 });
      // Europe: kangaroos in Germany's garden
      [[[0, 50], [12, 54]], [[20, 55], [26, 47]], [[4, 45], [18, 44]]].forEach((path, i) =>
        prop(ctx, camera, t, P.kangaroo_hop, { path, speed: 0.22, t0: T.kangaroos - 0.1 + i * 0.15, t1: au.t1 + 0.4, size: 0.2, hop: true, ph: i, hopH: 0.03, flip: path[1][0] < path[0][0] }));
      // Slovakia / Slovenia: nobody notices
      if (t > T.nobody && t < si.t1 + 0.5) for (const [k, o] of [['SVK', 0], ['SVN', 0.2]]) {
        const ps = pose(k, t), p = api.project(camera, ps.c[0], ps.c[1], ps.alt); if (!p[2]) continue;
        const kk = clamp((t - T.nobody - o) / 0.25), fs = W * 0.09 * (kk < 1 ? lerp(0.3, 1.15, kk) : 1);
        ctx.save(); ctx.globalAlpha = kk * (t > si.t1 + 0.2 ? 1 - clamp((t - si.t1 - 0.2) / 0.3) : 1); ctx.font = `${fs}px Archivo`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.lineWidth = fs * 0.16; ctx.strokeStyle = '#000'; ctx.strokeText('?', p[0], p[1]); ctx.fillStyle = '#ffe14a'; ctx.fillText('?', p[0], p[1]); ctx.restore();
      }
      // Sweden flat-packs a mountain
      if (t > T.mountain - 0.2 && t < se.t1 + 0.6) {
        prop(ctx, camera, t, P.flatpack_box, { lon: 9.6, lat: 45.75, t0: T.mountain - 0.1, t1: se.t1 + 0.4, size: 0.46, rot: -0.06 });
        const sk2 = clamp((t - se.t0 + 0.2) / 1.2);
        if (sk2 > 0) prop(ctx, camera, t, P.screw, { lon: lerp(10.6, 12.6, sk2), lat: lerp(45.6, 45.2, sk2), t0: se.t0 - 0.2, t1: se.t1 + 0.4, size: 0.16, rot: sk2 * 9 });
      }
      // Dominica: glow + ring before the swap
      if (t > T.dominica - 0.1 && t < SW.DMA.tl) drawPulse(ctx, camera, ctr('DMA')[0], ctr('DMA')[1], t, T.dominica - 0.1, { r1: 0.1, rings: 3 });
      drawLabel(ctx, camera, ctr('DMA')[0] - 1.7, ctr('DMA')[1] - 0.9, 'DOMINICA', t, T.dominica - 0.05, SW.DMA.tl, { size: 0.05, color: '#ffe08a' });
      drawLabel(ctx, camera, ctr('DOM')[0], ctr('DOM')[1] + 1.6, 'DOMINICAN REPUBLIC', t, T.dominica + 0.2, SW.DMA.tl, { size: 0.034 });
      // the outback, again: kangaroos everywhere
      for (let i = 0; i < 6; i++) {
        const a0 = i * 1.05, path = [[AUT_LAND[0] + Math.cos(a0) * 5, AUT_LAND[1] + Math.sin(a0) * 3.2], [AUT_LAND[0] + Math.cos(a0 + 2.2) * 5, AUT_LAND[1] + Math.sin(a0 + 2.2) * 3.2]];
        prop(ctx, camera, t, i % 3 === 2 ? P.kangaroo_stand : P.kangaroo_hop, { path: i % 3 === 2 ? [path[0], path[0]] : path, speed: 0.25, t0: T.lie + 0.3 + i * 0.22, t1: END + 1, size: 0.15, hop: i % 3 !== 2, ph: i, flip: path[1][0] < path[0][0] });
      }
      for (const c of chars) c.draw(ctx, t, camera);
    },
    drawHud(t, ctx) {
      bigText(ctx, t, 'SWAP!', E(0) - 1.2, E(0) + 0.15, 0.17, 0.16, '#ffe14a');
      bigText(ctx, t, '×65', T.sixty - 0.05, E(7) + 0.3, 0.2, 0.2, '#ffe14a', -6);
      tshirt(ctx, t);
      captions.draw(ctx, t, W, H);
    },
  };
}

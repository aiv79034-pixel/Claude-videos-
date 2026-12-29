// WAKEGERMANY — countryball dialogue short (format of reference video 2, own wording).
// Flat colour map of Europe drawn in 2D (Mercator, Natural Earth 50m), countryballs drawn in code,
// props (rifles, helmets, hats) from user images in /assets/props/cb/ with drawn fallbacks.
export async function build(api) {
  const { S2 } = api; const { clamp, lerp, smooth } = S2;
  const W = api.W, H = api.H, PR = '/projects/wakegermany/';
  const EU = await (await fetch(PR + 'europe.json')).json();
  const DLG = await (await fetch(PR + 'audio/dlg.json')).json();
  const LINES = (await (await fetch(PR + 'lines.json')).json()).lines;
  // dialogue placement (s)
  const AT = { ge1: 0.15, fr1: 2.15, de2: 3.95, us1: 5.45, su1: 6.75, de3: 8.0, na1: 11.55, na2: 14.45 };
  const L = {}; for (const l of LINES) L[l.id] = { ...l, t0: AT[l.id], t1: AT[l.id] + DLG[l.id].dur };
  const END = 24.0;
  const P1 = 3.9, P2 = 5.4, P3 = 7.7, P4 = 11.45, P5 = 16.7;   // phase starts

  // ---------------- images ----------------
  const FL = {}; for (const c of ['fr', 'gb', 'us', 'ru', 'de', 'ch', 'be', 'nl', 'pl', 'at', 'it', 'dk', 'cz']) FL[c] = await api.image(`/assets/flags/${c}.png`);
  const PROP = {};
  for (const n of ['rifle_ww1', 'rifle_modern', 'rifle_ak', 'helmet_steel_grey', 'helmet_us_green', 'helmet_tactical', 'ushanka', 'crown', 'sunglasses'])
    if (await api.exists(`/assets/props/cb/${n}.png`)) PROP[n] = await api.image(`/assets/props/cb/${n}.png`);

  // ---------------- projection + camera ----------------
  const R = 6378.137, D2R = Math.PI / 180;
  const M = (lon, lat) => [R * lon * D2R, -R * Math.log(Math.tan(Math.PI / 4 + lat * D2R / 2))];
  const CK = [   // t, lon, lat, width km, move duration
    [0, 6, 49.6, 2300], [2.0, 4.5, 48.8, 2100, 0.6], [P1, 11, 50.5, 3300, 0.45], [P2, 12, 50, 3000, 0.4],
    [P3, 10.4, 50.6, 1500, 0.7], [P4, 12.5, 50.4, 2700, 0.35], [14.4, 17, 50.8, 3300, 1.2],
    [P5, 10.4, 50.8, 1150, 0.22], [18.0, 20, 51.2, 2700, 1.1], [19.6, 21, 51.4, 1900, 0.8], [21.6, 17, 51, 3200, 1.6]];
  // Camera measured on the reference (ORB affine per frame): every ~0.5 s a snappy "punch" - most of the move in the
  // first 2-3 frames, then an exponential settle (expo-out, ~0.4 s) - alternating in (~x1.15) and out; big punch
  // (~x1.4) on key beats; framing moves between speakers use the same expo-out snap.
  const expo = (u) => (u <= 0 ? 0 : u >= 1 ? 1 : 1 - Math.pow(2, -10 * u));
  const PUNCH = [];   // [time, zoom level]
  { const add = (t, z) => PUNCH.push([t, z]);
    for (const id of Object.keys(AT)) { const t0 = AT[id], d = DLG[id].dur; let k = 0; for (let tt = t0; tt < t0 + d + 0.2; tt += 0.52, k++) add(tt, k % 2 ? 1.0 : 1.14); }
    add(10.0, 0.94); add(P4, 1.18); add(P5, 1.42); add(P5 + 0.5, 1.12);
    let k = 0; for (let tt = P5 + 1.0; tt < END - 0.3; tt += 60 / 129, k++) add(tt, k % 2 ? 1.0 : 1.1);
    PUNCH.sort((x, y) => x[0] - y[0]); }
  function punch(t) { let z = 1, prev = 1; for (const [tp, lv] of PUNCH) { if (tp > t) break; z = lerp(prev, lv, expo((t - tp) / 0.42)); prev = z; } return z; }
  function cam(t) {
    let c = { lon: CK[0][1], lat: CK[0][2], w: CK[0][3] };
    for (let i = 1; i < CK.length; i++) { const [tk, lo, la, w, d] = CK[i]; if (t < tk) break;
      const u = expo(clamp((t - tk) / Math.max(0.35, d * 0.8))); c = { lon: lerp(c.lon, lo, u), lat: lerp(c.lat, la, u), w: Math.exp(lerp(Math.log(c.w), Math.log(w), u)) }; }
    const z = punch(t) * (0.82 + 0.18 * expo(t / 0.4)); c.w /= z;   // opening punch-in at 0
    c.lon += Math.sin(t * 0.35) * c.w * 0.00012; let sx = 0, sy = 0;
    for (const [ti, a] of [[5.62, 1], [6.92, 1], [P5, 0.8], [11.5, 0.5]]) { const k = t - ti; if (k > 0 && k < 0.35) { const e = (1 - k / 0.35) * a; sx += Math.sin(k * 90) * e * W * 0.012; sy += Math.cos(k * 77) * e * W * 0.012; } }
    const [x, y] = M(c.lon, c.lat); return { x, y, s: W / c.w, sx, sy, z };
  }
  const S = (c, ll, km) => { const [x, y] = km ? ll : M(ll[0], ll[1]); return [(x - c.x) * c.s + W / 2 + c.sx, (y - c.y) * c.s + H * 0.5 + c.sy]; };

  // ---------------- map colours per phase ----------------
  const OCEAN = '#5b6987', LAND = '#dcdfe5';
  const dist = (a, b) => Math.hypot(EU[a].lab[0] - EU[b].lab[0], EU[a].lab[1] - EU[b].lab[1]);
  const C1914 = { DEU: '#2b2b30', FRA: '#2a4fb5', GBR: '#c9c9cf', IRL: '#c9c9cf', BEL: '#e3c337', NLD: '#e9893a', LUX: '#2b2b30', CHE: '#e0e0e4',
    AUT: '#d99a2b', HUN: '#d99a2b', CZE: '#d99a2b', SVK: '#d99a2b', SVN: '#d99a2b', HRV: '#d99a2b', BIH: '#d99a2b',
    RUS: '#5c7a4a', BLR: '#5c7a4a', UKR: '#5c7a4a', LTU: '#5c7a4a', LVA: '#5c7a4a', EST: '#5c7a4a', FIN: '#5c7a4a', MDA: '#5c7a4a',
    ITA: '#4fa85a', ESP: '#d9cf8f', PRT: '#c9b27a', DNK: '#e9a3b0', NOR: '#b3c6e0', SWE: '#9fb7d6', ROU: '#e0c060', SRB: '#b8768a', BGR: '#8fbf7a', GRC: '#8fc6e6', TUR: '#9a6b4a', ALB: '#c47a5a', MNE: '#b8768a', MKD: '#9a6b4a', POL: '#5c7a4a' };
  const WW2 = ['DEU', 'AUT', 'CZE', 'POL', 'FRA', 'BEL', 'NLD', 'LUX', 'DNK', 'NOR', 'SVK', 'SVN', 'HRV', 'BIH', 'SRB', 'MNE', 'GRC', 'LTU', 'LVA', 'EST', 'BLR', 'UKR'];
  const CMOD = { DEU: '#c99234', FRA: '#2a4fb5', POL: '#e8b8c8', CZE: '#8fa6d8', AUT: '#e6e6ea', CHE: '#e6e6ea', NLD: '#e9893a', BEL: '#e3c337', DNK: '#e9a3b0',
    ITA: '#4fa85a', ESP: '#d9cf8f', GBR: '#c9c9cf', RUS: '#b52a35', BLR: '#7a6a6a', UKR: '#e9d65a' };
  const NATO = ['FRA', 'GBR', 'POL', 'CZE', 'NLD', 'BEL', 'LUX', 'DNK', 'NOR', 'ITA', 'ESP', 'PRT', 'SVK', 'HUN', 'ROU', 'BGR', 'GRC', 'TUR', 'LTU', 'LVA', 'EST', 'FIN', 'SWE', 'SVN', 'HRV', 'ALB', 'MNE', 'MKD', 'ISL'];
  const hexRGB = (h) => { const n = parseInt(h.slice(1), 16); return [n >> 16 & 255, n >> 8 & 255, n & 255]; };
  const mixc = (a, b, k) => { if (k <= 0) return a; if (k >= 1) return b; const p = hexRGB(a), q = hexRGB(b); return `rgb(${p.map((v, i) => Math.round(v + (q[i] - v) * k)).join(',')})`; };
  function colour(code, t) {
    const base = C1914[code] || LAND;
    if (t < P1) return base;
    let c = base;
    if (WW2.includes(code)) { const d0 = P1 + 0.05 + dist(code, 'DEU') / 2600; c = mixc(base, '#33343a', clamp((t - d0) / 0.25)); }   // the dark spread
    if (t >= P2 && WW2.includes(code) && code !== 'DEU') {   // pushed back: west by USA (olive), east by USSR (red)
      const east = EU[code].lab[0] > EU.DEU.lab[0] + 250; const d0 = P2 + 0.15 + (east ? 1.3 : 0) + (2400 - dist(code, 'DEU')) / 4000;
      c = mixc('#33343a', east ? '#b52a35' : '#6f7d4a', clamp((t - d0) / 0.3)); }
    if ((code === 'RUS' || code === 'BLR') && t >= P2 + 1.2) c = mixc(base, '#b52a35', clamp((t - P2 - 1.2) / 0.3));
    if (t >= P3) { const k = clamp((t - P3) / 0.5); c = mixc(typeof c === 'string' && c[0] === '#' ? c : '#888888', CMOD[code] || LAND, k); }
    if (t >= P4) {
      if (NATO.includes(code)) { const d0 = P4 + 0.1 + dist(code, 'DEU') / 5000; c = mixc(CMOD[code] || LAND, '#2c4f9a', clamp((t - d0) / 0.3)); }
      if (code === 'UKR') c = mixc('#e9d65a', '#b52a35', clamp((t - 14.6) / 1.4) * 0.55);
    }
    return c;
  }
  const shapes = Object.entries(EU).map(([code, v]) => ({ code, rings: v.rings }));
  function drawMap(ctx, c, t) {
    ctx.fillStyle = OCEAN; ctx.fillRect(0, 0, W, H);
    // faint sea texture
    ctx.save(); ctx.globalAlpha = 0.06; ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 2;
    for (let i = -2; i < 14; i++) { const y = ((i * H / 10 - c.y * c.s * 0.15) % (H * 1.2)); ctx.beginPath(); ctx.moveTo(0, y); ctx.bezierCurveTo(W * 0.3, y - 30, W * 0.6, y + 30, W, y); ctx.stroke(); }
    ctx.restore();
    ctx.lineJoin = 'round';
    for (const s of shapes) {
      ctx.beginPath();
      for (const r of s.rings) { r.forEach((p, i) => { const x = (p[0] - c.x) * c.s + W / 2 + c.sx, y = (p[1] - c.y) * c.s + H / 2 + c.sy; i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); }); ctx.closePath(); }
      ctx.fillStyle = colour(s.code, t); ctx.fill();
      ctx.strokeStyle = 'rgba(40,44,60,0.16)'; ctx.lineWidth = Math.max(1, W * 0.0012); ctx.stroke();
    }
    // coast glow
    ctx.save(); ctx.globalCompositeOperation = 'source-over'; ctx.restore();
  }

  // ---------------- countryballs + dialogue text: shared kit (engine/web/cball.js) ----------------
  const { makeKit } = await import('/engine/web/cball.js');
  const K = makeKit({ W, FL, PROP });
  const ball = (ctx, b, t) => K.ball(ctx, { ...b, t });
  const speech = (ctx, l, x, y, t) => K.say(ctx, l, x, y, t);
  const talk = (id, t) => t > L[id].t0 && t < L[id].t1 ? Math.abs(Math.sin((t - L[id].t0) * 15)) : 0;
  const pop = (t, t0, d = 0.3) => { const u = clamp((t - t0) / d); return u <= 0 ? 0 : 1 + 0.25 * Math.sin(u * Math.PI) * (1 - u) * 2 - 0 * u; };
  const back = (x) => { x = clamp(x); const c = 1.7; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };

  // ---------------- cast per frame ----------------
  function cast(c, t) {
    const B = [], at = (ll) => S(c, ll), Rm = W * 0.17 * c.z, Rs = W * 0.085 * c.z;
    if (t < P1 + 0.15) {   // 1914
      const k = t > P1 - 0.1 ? 1 - clamp((t - P1 + 0.1) / 0.25) : 1;
      B.push({ ...xy(at([-1.8, 52.8])), r: Rs, f: 'gb', hats: ['crown'], eyes: 'open', look: 0.6, a: k, seed: 0.3 });
      B.push({ ...xy(at([4.6, 50.7])), r: Rs * 0.8, f: 'be', eyes: t > L.ge1.t0 ? 'wide' : 'open', look: 0.5, a: k, sweat: t > 1, seed: 0.5 });
      B.push({ ...xy(at([8.2, 46.7])), r: Rs * 0.75, f: 'ch', eyes: 'half', look: -0.3, a: k, seed: 0.7 });
      B.push({ ...xy(at([16, 48])), r: Rs, f: 'at', eyes: 'open', look: -0.6, a: k, seed: 0.1 });
      const g = at([10.5, 51.2]), fr = at([2.4, 46.9]);
      B.push({ x: g[0], y: g[1] - talk('ge1', t) * W * 0.012, r: Rm, f: 'empire', eyes: 'angry', look: -0.8, face: -1, gun: 'rifle_ww1', a: k, squash: talk('ge1', t) * 0.08, seed: 0.2 });
      B.push({ x: fr[0], y: fr[1] - talk('fr1', t) * W * 0.012, r: Rm * 0.95, f: 'fr', eyes: t > L.fr1.t0 - 0.1 ? 'smug' : 'open', look: 0.8, face: 1, gun: 'rifle_ww1', a: k, squash: talk('fr1', t) * 0.08, seed: 0.9 });
    } else if (t < P3 + 0.1) {   // WW2 round two + the squash
      const k = t > P3 - 0.15 ? 1 - clamp((t - P3 + 0.15) / 0.25) : 1;
      const g = at([10.5, 51.0]); const hitU = t > 5.62 ? 1 : 0, hitS = t > 6.92 ? 1 : 0;
      const sh = (hitU + hitS) * 0.18;
      B.push({ x: g[0], y: g[1], r: Rm * back((t - P1) / 0.35) * (1 - sh * 0.6), f: 'empire', hats: hitU ? [] : ['helmet_steel_grey'], eyes: hitU ? 'closed' : 'angry', look: 0, gun: hitU ? null : 'rifle_ww1', face: 1, squash: hitU ? 0.35 + 0.1 * Math.sin(t * 20) * Math.exp(-(t - 5.62) * 4) : talk('de2', t) * 0.08, a: k, sweat: hitU, seed: 0.2 });
      // USA from the west, USSR from the east
      const ua = clamp((t - 5.3) / 0.32), sa = clamp((t - 6.6) / 0.32);
      if (t > 5.3) { const p0 = [g[0] - W * 0.75, g[1] + W * 0.05], p1 = [g[0] - Rm * 1.55, g[1] + W * 0.02]; B.push({ x: lerp(p0[0], p1[0], smooth(ua)), y: lerp(p0[1], p1[1], smooth(ua)) - talk('us1', t) * W * 0.01, r: Rm * 0.9, f: 'us', hats: ['helmet_us_green', 'sunglasses'], eyes: 'angry', look: 0.8, face: 1, gun: 'rifle_ww1', a: k, seed: 0.4 }); }
      if (t > 6.6) { const p0 = [g[0] + W * 0.75, g[1] - W * 0.02], p1 = [g[0] + Rm * 1.55, g[1] - W * 0.01]; B.push({ x: lerp(p0[0], p1[0], smooth(sa)), y: lerp(p0[1], p1[1], smooth(sa)) - talk('su1', t) * W * 0.01, r: Rm * 0.9, f: 'ussr', hats: [], eyes: 'angry', look: -0.8, face: -1, gun: 'rifle_ak', a: k, seed: 0.6 }); }
    } else if (t < P5) {   // modern: sleepy Germany, then NATO wakes him
      const g = at([10.4, 51.0]); const ink = back((t - P3) / 0.4);
      const shake = t > P4 + 0.3 ? Math.sin(t * 38) * W * 0.012 * (0.6 + 0.4 * Math.sin(t * 3)) : 0;
      const breathe = 1 + 0.025 * Math.sin(t * 2.2);
      B.push({ ...xy(at([2.5, 47])), r: Rs, f: 'fr', eyes: 'half', look: 0.6, a: clamp((t - P3 - 0.3) / 0.3) * (1 - clamp((t - P4) / 0.2)), seed: 0.1 });
      B.push({ ...xy(at([19.2, 52])), r: Rs, f: 'pl', eyes: 'open', look: -0.6, a: clamp((t - P3 - 0.4) / 0.3) * (1 - clamp((t - P4) / 0.2)), seed: 0.8 });
      if (t > P4) {
        const ring = [[-1.25, -0.55], [1.25, -0.5], [-1.35, 0.75], [1.3, 0.8], [0, -1.55]];
        ring.forEach(([dx, dy], i) => { const ti = P4 + 0.05 + i * 0.12, u = back((t - ti) / 0.3); if (u <= 0) return;
          const id = i % 2 ? 'na2' : 'na1';
          B.push({ x: g[0] + dx * Rm * 1.25 + Math.sin(t * 30 + i) * W * 0.004, y: g[1] + dy * Rm * 1.1 - talk(id, t) * W * 0.008, r: Rs * 1.15 * u, f: 'nato', hats: ['helmet_tactical'], eyes: t > 14.45 ? 'wide' : 'angry', look: -dx * 0.6, face: dx > 0 ? -1 : 1, gun: 'rifle_modern', gunBack: true, sweat: t > 14.45, seed: i * 0.21 }); });
      }
      B.push({ x: g[0] + shake, y: g[1] - talk('de3', t) * W * 0.006, r: Rm * 1.05 * ink * breathe, f: 'de', eyes: t > 10.2 || t > P4 ? 'closed' : 'half', look: 0, seed: 0.2, squash: t > P4 ? 0.06 * Math.sin(t * 38) : 0 });
    } else {   // awake: Germany vs Russia, NATO lines up
      const tg = clamp((t - 18.0) / 1.4), g0 = M(10.4, 51.0), g1 = M(16.2, 51.4), gp = S(c, [lerp(g0[0], g1[0], smooth(tg)), lerp(g0[1], g1[1], smooth(tg))], 1);
      const tr = clamp((t - 18.1) / 1.5), r0 = M(42, 54), r1 = M(27.2, 52.2), rp = S(c, [lerp(r0[0], r1[0], smooth(tr)), lerp(r0[1], r1[1], smooth(tr))], 1);
      const beat = (t - P5) % (60 / 129) < 0.09 ? 0.06 : 0;
      if (t > 21.2) [[13.5, 54.2], [12.6, 48.6], [9.2, 52.8], [9.8, 49.3], [6.5, 51.2]].forEach((ll, i) => { const u = back((t - 21.3 - i * 0.12) / 0.3); if (u > 0) { const p = at(ll);
        B.push({ x: p[0], y: p[1], r: Rs * u, f: 'nato', hats: ['helmet_tactical'], eyes: 'angry', look: 0.8, face: 1, gun: 'rifle_modern', seed: i * 0.3 }); } });
      B.push({ x: rp[0], y: rp[1], r: Rm * 0.95 * (1 + beat * 0.5), f: 'ru', hats: ['ushanka'], eyes: 'angry', look: -0.9, face: -1, gun: 'rifle_ak', seed: 0.6, squash: beat });
      const snap = back((t - P5) / 0.25);
      B.push({ x: gp[0], y: gp[1], r: Rm * (0.95 + 0.12 * snap) * (1 + beat * 0.5), f: 'de', eyes: 'angry', look: tr > 0 ? 0.9 : 0, face: 1, gun: t > P5 + 0.45 ? 'rifle_modern' : null, hats: t > P5 + 0.45 ? ['helmet_tactical'] : [], seed: 0.2, squash: beat });
    }
    return B;
  }
  const xy = (p) => ({ x: p[0], y: p[1] });
  // gaze: everyone looks at whoever is talking; the talker looks at the nearest big ball
  const WHO = { ge1: 'empire', fr1: 'fr', de2: 'empire', us1: 'us', su1: 'ussr', de3: 'de', na1: 'nato', na2: 'nato' };
  function gaze(B, t) {
    let sp = null; for (const id of Object.keys(L)) if (t > L[id].t0 - 0.2 && t < L[id].t1 + 0.4) sp = WHO[id];
    const spk = B.filter((b) => b.f === sp).sort((a, b) => b.r - a.r)[0];
    for (const b of B) {
      let tg = null;
      if (spk && b !== spk && b.f !== sp) tg = spk;
      else { let best = 1e9; for (const o of B) if (o !== b && o.f !== b.f) { const d = Math.hypot(o.x - b.x, o.y - b.y) / Math.max(o.r, 1); if (d < best) { best = d; tg = o; } } }
      if (!tg) { b.look = 0; continue; }
      const dx = tg.x - b.x; b.look = Math.abs(dx) < b.r * 0.3 ? 0 : Math.sign(dx) * Math.min(1, 0.55 + Math.abs(dx) / (W * 0.6));
      if (b.face && b.gun) b.face = Math.sign(dx) || b.face;
    }
    return B;
  }

  // ---------------- sound ----------------
  const sfx = [{ t: 0.05, s: 'pop_soft', g: -16 }, { t: P1 - 0.1, s: 'whoosh_light', g: -15 }, { t: 5.55, s: 'impact', g: -12 }, { t: 6.86, s: 'impact', g: -12 },
    { t: P3 - 0.1, s: 'whoosh_soft', g: -16 }, { t: P4, s: 'pop_soft', g: -15 }, { t: P5 - 0.05, s: 'impact', g: -11 }, { t: 18.0, s: 'whoosh_light', g: -16 }, { t: 21.25, s: 'pop_soft', g: -17 }];

  return {
    duration: END, camera: api.camera([{ t: 0, lon: 10, lat: 50, globe: 0.5 }]), sfx, T: AT, flat: false,
    update(t, st) { st.scene = false; },
    drawWorld(t, ctx) {
      const c = cam(t); drawMap(ctx, c, t);
      const B = gaze(cast(c, t), t); B.sort((a, b) => a.y - b.y); for (const b of B) ball(ctx, b, t);
      // impact bursts
      for (const [ti, side] of [[5.62, -1], [6.92, 1]]) { const k = (t - ti) / 0.4; if (k > 0 && k < 1) { const g = S(c, [10.5, 51.0]); const x = g[0] + side * W * 0.15, y = g[1];
        ctx.save(); ctx.globalAlpha = 1 - k; ctx.fillStyle = '#fff6c0'; ctx.beginPath(); for (let i = 0; i < 16; i++) { const a = i / 16 * Math.PI * 2, rr = (i % 2 ? 0.45 : 1) * W * 0.12 * (0.5 + k); ctx.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr); } ctx.closePath(); ctx.fill(); ctx.restore(); } }
      // sleep: dim + Zzz
      if (t > 10.0 && t < P4 + 0.3) { const d = clamp((t - 10.0) / 1.0) * (1 - clamp((t - P4) / 0.25));
        ctx.save(); ctx.fillStyle = `rgba(6,8,20,${0.72 * d})`; ctx.fillRect(0, 0, W, H);
        const g = S(c, [10.4, 51.0]); ctx.font = `${W * 0.07}px Archivo`; ctx.fillStyle = '#ffffff'; ctx.textAlign = 'center';
        for (let i = 0; i < 3; i++) { const u = ((t - 10.0) * 0.7 + i / 3) % 1; ctx.globalAlpha = d * Math.sin(u * Math.PI); ctx.font = `${W * (0.05 + 0.03 * u)}px Archivo`; ctx.fillText('Z', g[0] + W * (0.12 + 0.1 * u), g[1] - W * (0.15 + 0.3 * u)); }
        ctx.restore(); }
      // eyes-open flash
      if (t > P5 && t < P5 + 0.3) { ctx.save(); ctx.globalAlpha = (1 - (t - P5) / 0.3) * 0.7; ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H); ctx.restore(); }
    },
    drawHud(t, ctx) {
      const c = cam(t), B = cast(c, t);
      const who = { ge1: 'empire', fr1: 'fr', de2: 'empire', us1: 'us', su1: 'ussr', de3: 'de', na1: 'nato', na2: 'nato' };
      const ids = Object.keys(L).sort((a, b) => L[a].t0 - L[b].t0);
      for (const [n, id] of ids.entries()) { const l = L[id]; const nx = ids[n + 1] ? L[ids[n + 1]].t0 - 0.03 : 99; if (t < l.t0 - 0.05 || t > Math.min(l.t1 + 0.55, nx)) continue;
        let b = B.filter((q) => q.f === who[id]); if (id === 'na2') b = b.slice(1); const q = b.sort((a, b2) => b2.r - a.r)[0]; if (!q) continue;
        speech(ctx, l, q.x, q.y - q.r * 1.25 - W * 0.02, t); }
    },
  };
}

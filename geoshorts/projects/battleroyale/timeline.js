// BATTLE ROYALE — "Imagine that every country on Earth swallows any neighbour smaller than itself…"
// Eaters chomp (FlagChar 'chomp'), the victim country lifts off whole and flies into the eater's mouth,
// then a gulp: the victim takes the eater's flag (palette). Who-eats-whom comes from real land borders (plan.json).
export async function build(api) {
  const { S2 } = api;
  const { FlagChar, Captions, drawLabel, drawPulse, clamp, lerp, smooth } = S2;
  const W = api.W, H = api.H, PR = '/projects/battleroyale/';
  const get = async (f) => (await fetch(PR + f)).json();
  const words = await get('audio/script_words.json'), caps = await get('audio/captions.json'), lines = await get('audio/lines.json');
  const RT = await get('audio/reactions_timed.json'), PLAN = await get('plan.json');
  const E = (i) => lines[i].t1, S = (i) => lines[i].t0;
  const A = (i) => Math.max(E(i), ...RT.filter((r) => r.after_line === i).map((r) => r.t1)) + 0.05;
  const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
  const at = (w, after = 0) => { for (const x of words) if (x.t0 >= after && norm(x.w) === norm(w)) return x.t0; throw new Error('word ' + w); };
  const T = {
    russia: at('Russia'), eats: at('eats'), china: at('China'), mongolia: at('Mongolia'), kazakh: at('Kazakhstan'), most: at('most', S(1)), gone: at('gone'),
    algeria: at('Algeria'), swallows1: at('swallows', S(2)), continent: at('continent'), touches: at('touches'), egypt: at('Egypt'), eaten: at('eaten'),
    europe: at('Europe'), uk: at('UK'), ireland: at('Ireland'), neighbour: at('neighbour', S(3)),
    winner: at('winner'), canada: at('Canada', S(4)), slightly: at('slightly'), usa: at('USA'), eatsit: at('eats', S(5)), first: at('first', S(5)), rest: at('rest', S(5)),
    versus: at('versus'), planet: at('planet'),
    north: at('north', S(7)), france: at('France', S(7)), secret: at('secret'), brazil: at('Brazil', S(7)), guiana: at('Guiana'),
    americas2: at('Americas', S(8)), islands: at('islands', S(8)), uk2: at('UK', S(8)), channel: at('Channel', S(8)), again: at('Again', S(8)),
  };
  const R = (c, n = 1) => { let k = 0; for (const r of RT) if (r.country === c && ++k === n) return r; return null; };
  const END = Math.max(E(8), RT[RT.length - 1].t1) + 1.3;

  // ---------------- assets ----------------
  const FC = { RUS: 'ru', CHN: 'cn', MNG: 'mn', KAZ: 'kz', DZA: 'dz', MLI: 'ml', EGY: 'eg', GBR: 'gb', IRL: 'ie', CAN: 'ca', USA: 'us', MEX: 'mx', BRA: 'br', FRA: 'fr',
    AUS: 'au', JPN: 'jp', NZL: 'nz', ISL: 'is', MDG: 'mg', LKA: 'lk', PHL: 'ph' };
  const FL = await api.flags(Object.values(FC).map((c) => c.toUpperCase()));
  const fl = (k) => FL[FC[k].toUpperCase()];
  const IMG = {}; for (const [k, c] of Object.entries(FC)) IMG[k] = await api.image(`/assets/flags/${c}.png`);
  const BB = (c) => PLAN.bbox[c] || [-180, 180, -60, 80];
  const SH = api.manifest.shapes, LOOK = { alpha: 0.86, wave: 1.8, terrain: 0.3 };

  // ---------------- who owns what, when ----------------
  // own[c] = [[t, eater], ...]  (eater key in FC)
  const own = {};
  const take = (c, t, by) => { (own[c] ||= []).push([t, by]); };
  const spread = (list, t0, t1, by) => list.forEach((c, i) => take(c, lerp(t0, t1, list.length > 1 ? i / (list.length - 1) : 0), by));
  // featured bites: [victim, eater, [[lon, lat, rKm, t], ...], gulp]
  // featured swallows: [victim, eater, -, -, -, start, gulp, eater character lon/lat]
  const BITES = [
    ['CHN', 'RUS', 0, 0, 0, T.russia + 0.35, T.china + 0.55, [112, 60]],
    ['MLI', 'DZA', 0, 0, 0, T.swallows1 + 0.05, T.swallows1 + 1.15, [2.5, 28.5]],
    ['IRL', 'GBR', 0, 0, 0, T.ireland - 0.15, T.ireland + 1.0, [-1.6, 53.0]],
    ['USA', 'CAN', 0, 0, 0, T.usa + 0.05, T.first + 0.35, [-105, 60]],
  ];
  take('MNG', T.mongolia + 0.15, 'RUS'); take('KAZ', T.kazakh + 0.25, 'RUS');
  for (const b of BITES) take(b[0], b[6], b[1]);
  const FEAT = new Set(BITES.map((b) => b[0]));
  spread(PLAN.asia, T.most, E(1) + 0.4, 'RUS');
  spread(PLAN.africa_dza.filter((c) => c !== 'MLI'), T.swallows1 + 1.2, T.touches - 0.1, 'DZA');
  spread(PLAN.africa_rus, T.eaten - 0.35, E(2) + 0.7, 'RUS');
  spread(PLAN.europe, S(3) + 0.1, E(3) + 0.2, 'RUS');
  spread(PLAN.americas, T.rest - 0.1, E(5) + 0.7, 'CAN');
  spread(PLAN.americas_rus, T.americas2 - 0.6, T.islands - 0.2, 'RUS');
  for (const c in own) own[c].sort((a, b) => a[0] - b[0]);
  const ownerAt = (c, t) => { let o = null, te = 0; for (const [tt, by] of own[c] || []) if (t >= tt) { o = by; te = tt; } return [o, te]; };
  const eatenSov = Object.keys(own).filter((c) => PLAN.sov[c] !== false);
  const countLeft = (t) => 195 - eatenSov.filter((c) => own[c][0][0] <= t).length;

  // ---------------- camera (9:16) ----------------
  const cam = api.camera([
    { t: 0, lon: 60, lat: 32, globe: 0.5, drift: { pan: [3, 0] } },
    { from: 0.4, t: E(0), lon: 80, lat: 35, globe: 0.52, ease: 'soft', path: 'direct', drift: { pan: [2, 0] } },
    { from: A(0), t: T.russia + 0.45, lon: 116, lat: 51, span: 3900, tilt: 14, ease: 'dive', drift: { zoom: 1.2 } },
    { from: T.china + 0.35, t: T.kazakh + 0.1, lon: 90, lat: 48, span: 6200, tilt: 10, ease: 'soft', path: 'direct' },
    { from: T.most - 0.2, t: T.most + 1.2, lon: 85, lat: 30, globe: 0.5, ease: 'soft', path: 'direct', drift: { pan: [2, 0] } },
    { from: A(1), t: T.swallows1 + 0.05, lon: 1.5, lat: 22.5, span: 4300, tilt: 14, ease: 'ref', rho: 1.3, drift: { zoom: 1.2 } },
    { from: T.continent - 0.5, t: T.continent + 0.6, lon: 12, lat: 10, span: 9200, tilt: 10, ease: 'soft', path: 'direct', drift: { zoom: 1.2 } },
    { from: T.touches - 0.2, t: T.egypt + 0.6, lon: 22, lat: 12, span: 10500, tilt: 8, ease: 'soft', path: 'direct' },
    { from: A(2), t: T.europe + 0.4, lon: 12, lat: 52, span: 5200, tilt: 10, ease: 'ref', rho: 1.3 },
    { from: T.uk - 0.1, t: T.ireland + 0.2, lon: -5.5, lat: 53.8, span: 1500, tilt: 18, ease: 'dive', drift: { zoom: 1.5 } },
    { from: A(3), t: T.canada + 0.3, lon: -100, lat: 49, span: 7000, tilt: 10, ease: 'ref', rho: 1.4, drift: { zoom: 1.2 } },
    { from: T.rest - 0.2, t: T.rest + 1.2, lon: -82, lat: 15, globe: 0.5, ease: 'soft', path: 'direct', drift: { pan: [-2, 0] } },
    { from: A(5), t: T.versus + 0.3, lon: -35, lat: 38, globe: 0.47, ease: 'soft', path: 'direct', drift: { pan: [2, 0] } },
    { from: E(6) + 0.05, t: T.north + 0.5, lon: -172, lat: 63, globe: 0.55, tilt: 0, ease: 'ref', rho: 1.2 },
    { from: T.france - 0.15, t: T.guiana + 0.2, lon: -55, lat: 4.5, span: 2600, tilt: 16, ease: 'ref', rho: 1.5, drift: { zoom: 1.5 } },
    { from: A(7), t: T.americas2 + 0.6, lon: -60, lat: 10, globe: 0.5, ease: 'soft', path: 'direct', drift: { pan: [3, 0] } },
    { from: T.islands - 0.1, t: T.islands + 0.9, lon: 110, lat: -5, globe: 0.5, ease: 'soft', path: 'direct', drift: { pan: [3, 0] } },
    { from: T.uk2 - 0.2, t: T.channel + 0.3, lon: -0.5, lat: 51.2, span: 1000, tilt: 18, ease: 'dive', drift: { zoom: 1.5 } },
  ]);

  // ---------------- characters ----------------
  let sd = 1; const fc = (o) => new FlagChar(Object.assign({ size: 0.12, seed: sd++ }, o));
  const say = (r, extra = 0.4) => (r ? { talk: [[r.t0, r.t1]], label: [{ t0: r.t0, t1: r.t1 + extra, text: r.text }] } : {});
  const cn = R('China'), dz = R('Algeria'), ie = R('Ireland'), us = R('USA'), ca1 = R('Canada', 1), ru = R('Russia'), ca2 = R('Canada', 2), gb = R('UK');
  const chars = [
    fc({ img: IMG.RUS, lon: 112, lat: 60, t0: T.russia, t1: T.most + 0.2, refSpan: 3900, expr: [[0, 'smug'], [T.russia + 0.3, 'chomp'], [T.china + 0.6, 'happy'], [T.mongolia, 'chomp'], [T.kazakh + 0.6, 'smug']] }),
    fc({ img: IMG.CHN, lon: 112, lat: 40, t0: T.russia + 0.2, t1: cn.t1 + 0.5, refSpan: 3900, expr: [[0, 'neutral'], [T.russia + 0.5, 'shocked'], [cn.t0, 'sad']], ...say(cn) }),
    fc({ img: IMG.DZA, lon: 2.5, lat: 28.5, t0: T.algeria - 0.1, t1: dz.t1 + 0.5, refSpan: 4300, expr: [[0, 'smug'], [T.swallows1, 'chomp'], [T.swallows1 + 1.2, 'happy'], [T.continent + 0.6, 'celebrating'], [T.touches + 0.2, 'shocked'], [dz.t0, 'sad']], ...say(dz) }),
    fc({ img: IMG.RUS, lon: 33, lat: 34, t0: T.touches, t1: E(2) + 0.6, refSpan: 9200, size: 0.11, expr: [[0, 'chomp']] }),
    fc({ img: IMG.GBR, lon: -1.6, lat: 53.0, t0: T.uk - 0.1, t1: ie.t1 + 0.5, refSpan: 1500, expr: [[0, 'smug'], [T.ireland - 0.3, 'chomp'], [T.ireland + 1.1, 'smug']] }),
    fc({ img: IMG.IRL, lon: -8.2, lat: 52.6, t0: T.uk, t1: ie.t1 + 0.5, refSpan: 1500, expr: [[0, 'neutral'], [T.ireland, 'shocked'], [ie.t0, 'angry']], ...say(ie) }),
    fc({ img: IMG.CAN, lon: -105, lat: 60, t0: T.canada - 0.1, t1: ca1.t1 + 0.4, refSpan: 7000, expr: [[0, 'happy'], [T.usa - 0.1, 'chomp'], [T.first + 0.45, 'happy'], [ca1.t0, 'nervous']], ...say(ca1) }),
    fc({ img: IMG.USA, lon: -98, lat: 38, t0: T.usa - 0.2, t1: us.t1 + 0.5, refSpan: 7000, expr: [[0, 'confused'], [T.usa + 0.15, 'shocked']], ...say(us) }),
    fc({ img: IMG.RUS, lon: -49.5, lat: 8.8, t0: T.guiana - 0.1, t1: ru.t1 + 0.4, refSpan: 2600, expr: [[0, 'smug']], ...say(ru) }),
    fc({ img: IMG.CAN, lon: -60.5, lat: -1.5, t0: T.guiana, t1: ca2.t1 + 0.5, refSpan: 2600, expr: [[0, 'shocked'], [ca2.t0, 'angry']], ...say(ca2) }),
    fc({ img: IMG.GBR, lon: -1.2, lat: 52.2, t0: T.uk2, t1: END + 1, refSpan: 1000, expr: [[0, 'neutral'], [T.channel, 'smug'], [gb.t0, 'celebrating']], ...say(gb, 1.2) }),
  ];
  const captions = new Captions(caps);

  // ---------------- drawing helpers ----------------
  const hsh = (n) => { const v = Math.sin(n * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); };
  function projRings(camera, code) {
    const out = []; for (const ring of SH[code]) { const pr = []; let vis = 0; for (const [lo, la] of ring) { const p = api.project(camera, lo, la); if (p[2]) vis++; pr.push([p[0], p[1]]); } if (vis > ring.length * 0.5 && pr.length > 2) out.push(pr); } return out;
  }
  const kmPx = (camera, lon, lat, km) => { const a = api.project(camera, lon, lat), b = api.project(camera, lon, lat + km / 111.32); return Math.hypot(b[0] - a[0], b[1] - a[1]); };
  const scallop = (ctx, x, y, r, n = 9) => { ctx.moveTo(x + r, y); for (let i = 1; i <= n * 6; i++) { const a = (i / (n * 6)) * Math.PI * 2, rr = r * (1 - 0.09 * Math.pow(Math.abs(Math.sin(a * n / 2)), 0.6)); ctx.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr); } ctx.closePath(); };
  // WHOLE-country swallow (user, 2026-12-18): the victim lifts off the map with its flag, flies into the eater's
  // open mouth and vanishes; its land takes the eater's flag.
  function bites(ctx, camera, t) {
    for (const [v, e, lo, la, km, tb, g, ec] of BITES) {
      if (t < tb || t > g + 0.05) continue;
      const rings = projRings(camera, v); if (!rings.length) continue;
      let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (const r of rings) for (const [x, y] of r) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
      { // flags are mapped to the mainland (largest ring), like the map fills (Alaska must not stretch the US flag)
        const ar2 = (r) => { let q = 0; for (let i = 0; i < r.length; i++) { const [ax, ay] = r[i], [bx, by] = r[(i + 1) % r.length]; q += ax * by - bx * ay; } return Math.abs(q); };
        const main = rings.reduce((m, r) => (ar2(r) > ar2(m) ? r : m)); x0 = 1e9; x1 = -1e9; y0 = 1e9; y1 = -1e9;
        for (const [x, y] of main) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } }
      const cxv = (x0 + x1) / 2, cyv = (y0 + y1) / 2, u = t - tb, dur = g - tb;
      const path = () => { ctx.beginPath(); for (const rr of rings) { rr.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath(); } };
      const flagOver = (img) => ctx.drawImage(img, x0, y0, x1 - x0, y1 - y0);   // stretched to the country, like the map fills
      // the land left behind takes the eater's flag
      const ha = smooth(clamp((u - 0.25) / 0.35));
      if (ha > 0) { ctx.save(); path(); ctx.clip(); ctx.globalAlpha = ha * LOOK.alpha; flagOver(IMG[e]); ctx.restore(); }
      // the whole country: lifts, wobbles, flies into the eater's mouth, shrinks and vanishes
      const tl = 0.3, tf = Math.max(0.5, dur - 0.45);
      if (u < tl + tf) {
        const lift = smooth(clamp(u / tl)), fly = clamp((u - tl) / tf), fe = fly * fly * (3 - 2 * fly);
        const m = api.project(camera, ec[0], ec[1]), mx = m[0], my = m[1] + W * 0.022;
        const cx = lerp(cxv, mx, fe), cy = lerp(cyv - lift * W * 0.035, my, fe) - Math.sin(fe * Math.PI) * W * 0.05;
        const sc = (1 + 0.06 * lift) * lerp(1, 0.04, fe), rot = Math.sin(u * 18) * 0.03 * (1 - fe) + fe * 0.5, al = 1 - smooth(clamp((fly - 0.88) / 0.12));
        ctx.save(); ctx.globalAlpha = al; ctx.translate(cx, cy); ctx.rotate(rot); ctx.scale(sc, sc); ctx.translate(-cxv, -cyv);
        ctx.save(); path(); ctx.shadowColor = 'rgba(0,0,0,0.55)'; ctx.shadowBlur = W * 0.04 * lift; ctx.shadowOffsetY = W * 0.03 * lift; ctx.fillStyle = '#3f3124'; ctx.fill(); ctx.restore();
        ctx.save(); path(); ctx.clip(); flagOver(IMG[v]); ctx.restore();
        path(); ctx.lineJoin = 'round'; ctx.lineWidth = W * 0.006 / Math.max(sc, 0.15); ctx.strokeStyle = '#ffffff'; ctx.stroke();
        ctx.restore();
      }
    }
  }
  const CE = (x) => 1 - Math.pow(1 - x, 3);
  function bigText(ctx, t, txt, t0, t1, y, size, color = '#fff', rot = -4) {
    if (t < t0 || t > t1 + 0.3) return;
    const k = clamp((t - t0) / 0.25), pop = k < 1 ? lerp(1.6, 1, CE(k)) : 1, a = clamp((t - t0) / 0.12) * (t > t1 ? 1 - clamp((t - t1) / 0.3) : 1), fs = W * size;
    ctx.save(); ctx.globalAlpha = a; ctx.translate(W / 2, H * y); ctx.rotate(rot * Math.PI / 180); ctx.scale(pop, pop);
    ctx.font = `${fs}px Archivo`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    ctx.lineWidth = fs * 0.18; ctx.strokeStyle = '#000'; ctx.strokeText(txt, 0, 0); ctx.fillStyle = color; ctx.fillText(txt, 0, 0); ctx.restore();
  }
  let lastN = 195;
  function counter(ctx, t) {
    if (t < 0.6 || t > T.islands + 3.5) return;
    const n = countLeft(t), a = clamp((t - 0.6) / 0.3) * (t > T.islands + 3.2 ? 1 - clamp((t - T.islands - 3.2) / 0.3) : 1);
    const recent = eatenSov.some((c) => t - own[c][0][0] >= 0 && t - own[c][0][0] < 0.15), pop = recent ? 1.12 : 1;
    ctx.save(); ctx.globalAlpha = a; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    const cx = W / 2, cy = H * 0.085, fs = W * 0.034;
    ctx.fillStyle = 'rgba(10,14,22,0.6)'; ctx.beginPath(); ctx.roundRect(cx - W * 0.2, cy - fs * 1.1, W * 0.4, fs * 3.3, fs * 0.5); ctx.fill();
    ctx.font = `700 ${fs}px Lexend`; ctx.fillStyle = '#fff'; ctx.fillText('COUNTRIES LEFT', cx, cy);
    ctx.font = `${fs * 1.9 * pop}px Archivo`; ctx.fillStyle = n < 60 ? '#ff5a4a' : '#ffe14a'; ctx.lineWidth = fs * 0.25; ctx.strokeStyle = '#000'; ctx.strokeText(String(n), cx, cy + fs * 1.45); ctx.fillText(String(n), cx, cy + fs * 1.45);
    ctx.restore();
  }
  function sizeBars(ctx, t) {   // Canada vs USA area
    const t0 = T.slightly - 0.1, t1 = T.eatsit - 0.1; if (t < t0 || t > t1 + 0.3) return;
    const a = clamp((t - t0) / 0.25) * (t > t1 ? 1 - clamp((t - t1) / 0.3) : 1), k = CE(clamp((t - t0) / 0.7));
    ctx.save(); ctx.globalAlpha = a; const x0 = W * 0.1, y0 = H * 0.2, bw = W * 0.62, bh = H * 0.032, fs = W * 0.036;
    ctx.fillStyle = 'rgba(10,14,22,0.65)'; ctx.beginPath(); ctx.roundRect(x0 - W * 0.04, y0 - fs * 1.6, W * 0.88, bh * 2 + fs * 4.6, fs * 0.5); ctx.fill();
    [['CAN', 'CANADA', 9.98, '#ffd34d'], ['USA', 'USA', 9.83, '#ffffff']].forEach(([k2, name, v, col], i) => {
      const y = y0 + i * (bh + fs * 1.9), w = bw * (v / 10) * k;
      ctx.drawImage(IMG[k2], x0, y - fs * 1.05, fs * 1.2, fs * 0.8);
      ctx.font = `700 ${fs}px Lexend`; ctx.fillStyle = '#fff'; ctx.textBaseline = 'middle'; ctx.fillText(name, x0 + fs * 1.5, y - fs * 0.62);
      ctx.fillStyle = col; ctx.fillRect(x0, y, w, bh);
      ctx.font = `800 ${fs * 0.95}px Lexend`; ctx.fillText((v * k).toFixed(2) + ' M km²', x0 + w + fs * 0.3, y + bh / 2);
    });
    ctx.restore();
  }

  // ---------------- SFX ----------------
  const sfx = [{ t: 0.6, s: 'pop_soft', g: -17 }];
  for (const b of BITES) { sfx.push({ t: b[6] - 0.4, s: 'bite', g: -9 }); sfx.push({ t: b[6], s: 'pop_soft', g: -13 }); }
  for (const t of [A(0), A(1), A(2), A(3), A(5), A(7), T.uk2 - 0.2]) sfx.push({ t, s: 'whoosh_soft', g: -10 });
  sfx.push({ t: T.eaten - 0.3, s: 'whoosh_light', g: -12 }, { t: T.guiana, s: 'pop_soft', g: -12 });

  const MAIN = ['RUS', 'CHN', 'MNG', 'KAZ', 'DZA', 'MLI', 'EGY', 'GBR', 'IRL', 'CAN', 'USA', 'MEX', 'BRA', 'FRA'];
  const SURV = ['AUS', 'JPN', 'NZL', 'ISL', 'MDG', 'LKA', 'PHL'];
  return {
    duration: END, camera: cam, sfx, T,
    update(t, st) {
      st.params.baseBorder = 0.45;
      // the contenders wave their own flags from the hook on
      MAIN.forEach((c, i) => { const tin = 0.6 + 0.12 * i; if (t < tin) return; const [o] = ownerAt(c, t); if (o) return;
        st.flagFill(c, fl(c), LOOK.alpha * smooth(clamp((t - tin) / 0.35)), LOOK.wave, BB(c), LOOK.terrain); st.border(c, 1); });
      // eaten countries wear the eater's flag
      for (const c in own) {
        const [o, te] = ownerAt(c, t); if (!o) continue;
        const feat = FEAT.has(c);   // swallowed whole on screen: the overlay already shows the eater's flag
        st.flagFill(c, fl(o), LOOK.alpha * (feat ? 1 : smooth(clamp((t - te) / 0.3))), LOOK.wave, BB(c), LOOK.terrain); st.border(c, 1);
        if (!feat && t < te + 0.3) st.flash(c, 0.6 * (1 - (t - te) / 0.3));
      }
      // survivors: the islands glow at the end
      if (t > T.islands - 0.2) SURV.forEach((c, i) => { const tin = T.islands - 0.1 + i * 0.12; if (t < tin) return;
        st.flagFill(c, fl(c), LOOK.alpha * smooth(clamp((t - tin) / 0.3)), LOOK.wave, BB(c), LOOK.terrain); st.border(c, 1); if (t < tin + 0.35) st.flash(c, 0.6); });
      if (t > T.uk2 - 0.2) { st.flagFill('GBR', fl('GBR'), LOOK.alpha, LOOK.wave, BB('GBR'), LOOK.terrain); st.border('GBR', 1); }
    },
    drawWorld(t, ctx, camera) {
      bites(ctx, camera, t);
      // French Guiana: France's piece of South America, now Russian
      if (t > T.france - 0.1 && t < T.islands) {
        const pr = PLAN.guiana.map(([lo, la]) => api.project(camera, lo, la)).filter((q) => q[2]);
        if (pr.length > 3) { let gx0 = 1e9, gx1 = -1e9, gy0 = 1e9, gy1 = -1e9; for (const [x, y] of pr) { gx0 = Math.min(gx0, x); gx1 = Math.max(gx1, x); gy0 = Math.min(gy0, y); gy1 = Math.max(gy1, y); }
          const a2 = smooth(clamp((t - T.guiana + 0.4) / 0.3)), im = IMG.RUS;
          ctx.save(); ctx.globalAlpha = a2; ctx.beginPath(); pr.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath();
          ctx.save(); ctx.clip(); const w = Math.max(gx1 - gx0, (gy1 - gy0) * 1.5); ctx.drawImage(im, (gx0 + gx1) / 2 - w / 2, (gy0 + gy1) / 2 - w / 3, w, w / 1.5); ctx.restore();
          ctx.lineWidth = W * 0.006 * (1 + 0.4 * Math.sin(t * 8)); ctx.strokeStyle = '#ffe14a'; ctx.lineJoin = 'round'; ctx.stroke(); ctx.restore(); }
      }
      // French Guiana reveal
      if (t > T.france - 0.1 && t < A(7)) {
        drawPulse(ctx, camera, -53.1, 4.0, t, T.guiana - 0.3, { r1: 0.09, rings: 3 });
        drawLabel(ctx, camera, -49.6, 5.4, 'FRENCH GUIANA', t, T.guiana - 0.25, A(7) - 0.2, { size: 0.045, color: '#ffe14a' });
        drawLabel(ctx, camera, -49.6, 4.5, '(France)', t, T.guiana - 0.1, A(7) - 0.2, { size: 0.032 });
      }
      drawLabel(ctx, camera, -2.2, 50.25, 'ENGLISH CHANNEL', t, T.channel - 0.1, END + 1, { size: 0.042, color: '#ffe14a' });
      drawLabel(ctx, camera, -171, 65.9, 'BERING STRAIT', t, T.north - 0.4, T.france - 0.2, { size: 0.04, color: '#bfe8ff' });
      for (const c of chars) c.draw(ctx, t, camera);
    },
    drawHud(t, ctx) {
      bigText(ctx, t, 'BATTLE ROYALE', 1.0, E(0) - 0.1, 0.2, 0.11, '#ffe14a');
      bigText(ctx, t, 'FINAL', T.versus - 0.2, T.planet + 0.6, 0.17, 0.15, '#ff5a4a');
      bigText(ctx, t, 'SURVIVORS', T.islands, T.uk2 - 0.3, 0.2, 0.12, '#7cff8a');
      counter(ctx, t); sizeBars(ctx, t);
      captions.draw(ctx, t, W, H);
    },
  };
}

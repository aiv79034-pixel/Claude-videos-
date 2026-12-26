// ONEBORDER - "Pick any country on Earth. I can get you to the ocean by crossing just one border."  GlobeTales style.
import { makeTales, AC } from '/engine/web/globetales.js';
export async function build(api) {
  const PR = '/projects/oneborder/', get = async (f) => (await fetch(PR + f)).json(), W = api.W, H = api.H, u = H / 1920;
  const words = await get('audio/script_words.json'), SH = await get('shapes.json'), RT = await get('audio/reactions_timed.json'); RT[0].text = "Don't look at me.";
  const images = {}; for (const k of ['sailboat', 'beach', 'mountain', 'snowflake', 'desert']) images[k] = await api.image(`/assets/props/oneborder/${k}.png`);
  const G = makeTales(api, { shapes: SH, images }), { clamp, lerp, sm, out3, life } = G, P = (ll, cs) => api.project(cs, ll[0], ll[1]);
  const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, ''), LN = (i) => words.find((w) => w.line === i).t0, at = (w, l) => { for (const x of words) if (x.line >= l && norm(x.w) === norm(w)) return x.t0; throw new Error('word ' + w); };
  const [q1, q2, q3] = RT, END = at('comments', 8) + 1.9;
  const T = { any: at('any', 0), get: at('get', 0), ocean: at('ocean', 0), cross: at('crossing', 0), one: at('one', 0), che: at('Switzerland', 1), noo: at('No', 1), mou: at('mountains', 1), ita: at('Italy', 1), beach: at('beach', 1), npl: at('Nepal', 2), high: at('highest', 2), ind: at('India', 2), there: at('there', 2),
    kaz: at('Kazakhstan', 3), big: at('biggest', 3), rus: at('Russia', 3), tech: at('technically', 3), fro: at('frozen', 3), forty: at('forty', 4), all: at('all', 4), just: at('one', 4), alm: LN(5) - 0.27, two: at('two', 5), rule: at('rule', 5), tiny: at('tiny', 5), lie: at('Liechtenstein', 5), nb: at('neighbors', 5), nei: at('neither', 5),
    sec: LN(6), uzb: at('Uzbekistan', 6), five: at('five', 6), notone: at('single', 6), sad: LN(7), used: at('used', 7), own: at('beach', 7), aral: at('Aral', 7), then: at('then', 7), dried: at('dried', 7), so: LN(8), how: at('how', 8), you: at('you', 8), tell: at('Tell', 8) };
  const C = { CHE: [8.2, 46.8], ITA: [11.4, 44.2], NPL: [83.9, 28.3], IND: [79.5, 22.8], KAZ: [67.5, 48.3], RUS: [70, 61], LIE: [9.555, 47.15], AUT: [13.8, 47.45], UZB: [64.0, 41.2], TKM: [59.3, 38.9], AFG: [66.2, 34.0], TJK: [71.0, 38.7], KGZ: [74.6, 41.4] };

  // ---------- camera: short moves, still holds; roll never stops ----------
  const cam = G.camera([
    { t: 0, lon: 20, lat: 18, span: 17500, tilt: 0, drift: 2.5 }, { t: T.ocean + 0.1, d: 1.0, lon: 24, lat: 22, span: 12500, tilt: 8, ease: 'pop', drift: 1.5 },
    { t: T.che + 0.1, d: 1.35, lon: 8.4, lat: 46.6, span: 600, tilt: 22, drift: 1.6 }, { t: T.ita + 0.35, d: 0.75, lon: 9.6, lat: 45.0, span: 1000, tilt: 22, ease: 'pop' },
    { t: T.npl + 0.6, d: 1.05, lon: 84.2, lat: 28.1, span: 1050, tilt: 24, drift: 1.6 }, { t: T.ind + 0.35, d: 0.75, lon: 84.5, lat: 24.4, span: 2100, tilt: 20, ease: 'pop' },
    { t: T.kaz + 0.3, d: 1.1, lon: 67.5, lat: 47.0, span: 3300, tilt: 20, drift: 1.4 }, { t: T.rus + 0.4, d: 0.85, lon: 68, lat: 60, span: 5200, tilt: 12, ease: 'pop' },
    { t: LN(4) + 0.95, d: 1.0, lon: 22, lat: 20, span: 15000, tilt: 4, drift: -1.5 }, { t: T.just + 0.4, d: 0.8, lon: 22, lat: 20, span: 12500, tilt: 8, ease: 'pop' },
    { t: T.two + 0.5, d: 1.1, lon: 38, lat: 43, span: 6200, tilt: 14 }, { t: T.lie - 0.1, d: 1.25, lon: 9.55, lat: 47.15, span: 62, tilt: 22, drift: 2 }, { t: T.nb + 0.35, d: 0.8, lon: 10.9, lat: 47.1, span: 900, tilt: 20, ease: 'pop' },
    { t: T.uzb + 0.15, d: 1.35, lon: 64.2, lat: 41.4, span: 1900, tilt: 22, drift: 1.4 }, { t: T.five + 0.45, d: 0.7, lon: 66.0, lat: 41.3, span: 3500, tilt: 18, ease: 'pop' }, { t: q2.t0 + 0.05, d: 0.6, lon: 64.4, lat: 41.0, span: 1900, tilt: 20, ease: 'pop' },
    { t: T.used + 0.3, d: 1.3, lon: 59.9, lat: 44.9, span: 560, tilt: 24, drift: 1.8 }, { t: q3.t0 + 0.1, d: 0.6, lon: 59.9, lat: 44.5, span: 420, tilt: 24, ease: 'pop' },
    { t: T.so + 0.75, d: 1.3, lon: 22, lat: 20, span: 15500, tilt: 2, drift: 2.2 },
  ], [[0, -9], [2.6, 7], [5.4, 13], [10.0, -14], [15.0, 12], [20.5, -16], [26, 8], [31.4, -10], [35.5, 14], [38.6, 17], [43.2, -9], [47.2, 12], [51.6, -13], [END + 0.5, 6]]);

  // ---------- colours ----------
  const F = [], E = [], fill = (c, color, t0, t1, r, o = {}) => { F.push({ code: c, color, seed: o.seed || C[c], t0, t1, r, dur: o.dur ?? 0.55, alpha: o.alpha ?? 0.8, fo: 0.3 }); if (SH[c]) E.push({ key: c, t0: t0 + 0.04, t1, glow: o.glow === undefined ? null : o.glow, edge: '#fff', w: o.w ?? 3, lift: o.lift ?? 0.7 }); };
  // opening: random countries wake up with a face
  const PICK = [['BRA', -52, -9, '#1fa84a'], ['USA', -98, 39.5, '#2f6fd6'], ['DZA', 2.8, 28, '#e08a1e'], ['CHN', 103, 35.5, '#d8342a'], ['IND', 79, 22.5, '#f0a21c'], ['AUS', 134, -25, '#e67a1c'], ['COD', 23.5, -3, '#7a4bd0'], ['SAU', 45, 24, '#2aa86a'], ['KAZ', 67, 48, '#26a9b8'], ['ARG', -65, -35, '#4aa3e0'], ['ZAF', 24.5, -29, '#c7a51d'], ['MNG', 104, 47, '#b23fae'], ['TCD', 18.7, 15.5, '#3b7de0'], ['ETH', 39.5, 8.7, '#d6457a'], ['CAN', -105, 60, '#d83a35'], ['RUS', 95, 63, '#3e6fb0']];
  const wake = (t0, t1, gap) => PICK.map(([c, lo, la, col], i) => ({ c, lo, la, col, t0: t0 + i * gap, t1 })), W1 = wake(T.any - 0.1, T.che - 1.35, 0.075), W2 = wake(T.how - 0.05, 1e9, 0.06);
for (const [t0, t1, col] of [[T.kaz + 0.25, LN(4) - 0.05, '#c81a26'], [T.five + 0.25, T.sad - 0.05, '#3a78d8']]) E.push({ key: 'KAB', t0, t1, paint: col, edge: 'rgba(0,0,0,0)', w: 0.01, lift: 0 });
  for (const w of [...W1, ...W2]) F.push({ code: w.c, color: w.col, seed: [w.lo, w.la], t0: w.t0, t1: w.t1, r: w.c === 'IND' ? 1000 : 3600, soft: w.c === 'IND' ? 0.42 : undefined, dur: 0.6, alpha: 0.78, fo: 0.3 });
  fill('CHE', AC.red, T.che - 0.15, T.npl - 0.4, 260, { glow: '#ff5a5a', w: 4 }); fill('ITA', '#1fae4b', T.ita - 0.1, T.npl - 0.4, 950, { seed: [8.6, 45.9], glow: '#5dff92' });
  fill('NPL', AC.red, T.npl - 0.05, T.kaz - 0.78, 520, { glow: '#ff5a5a', w: 4 }); F.push({ code: 'IND', color: '#f0971c', seed: [86.5, 21.5], t0: T.ind - 0.1, t1: T.kaz - 0.78, r: 1150, dur: 0.6, alpha: 0.85, fo: 0.3, soft: 0.42 });
  fill('KAZ', AC.red, T.kaz - 0.05, LN(4) - 0.05, 1700, { glow: '#ff5a5a', w: 4 }); fill('RUS', '#2f6fd6', T.rus - 0.1, LN(4) - 0.05, 4800, { seed: [68, 54], glow: '#8ab8ff' });
  const LL = SH._LL, t40 = T.forty - 0.35; LL.forEach((c, i) => { const keep = c === 'UZB' || c === 'LIE'; F.push({ code: c, color: keep ? [[0, '#f2b21b'], [T.two, AC.red]] : '#f2b21b', seed: [0, 0], t0: t40 + i * 0.03, t1: keep ? T.lie - 0.9 : T.two - 0.15 + (i % 9) * 0.05, r: 21000, dur: 0.02, alpha: 0.88, fo: 0.3 }); });
  E.push({ key: 'UZB', t0: T.two, t1: T.lie - 0.9, glow: '#ff3b3b', w: 4 });
  E.push({ key: 'LIE', t0: T.lie - 0.45, t1: T.uzb - 1.25, glow: '#ff5a5a', edge: '#fff', w: 5, paint: AC.red }); fill('CHE', '#2f6fd6', T.nb - 0.05, T.uzb - 1.25, 330, { seed: [9.4, 47.1], glow: '#8ab8ff' }); fill('AUT', '#2f6fd6', T.nb + 0.12, T.uzb - 1.25, 640, { seed: [9.7, 47.15], glow: '#8ab8ff' });
  fill('UZB', AC.red, T.uzb - 0.3, T.sad + 0.45, 950, { glow: '#ff5a5a', w: 4 });
  const FIVE = ['KAZ', 'KGZ', 'TJK', 'AFG', 'TKM'], R5 = { KAZ: 1700, KGZ: 520, TJK: 420, AFG: 800, TKM: 700 }, NM = { KAZ: 'Kazakhstan', KGZ: 'Kyrgyzstan', TJK: 'Tajikistan', AFG: 'Afghanistan', TKM: 'Turkmenistan' }, t5 = (i) => T.five - 0.05 + i * 0.2;
  const S5 = { KAZ: [65, 43.6], KGZ: [72.5, 41], TJK: [68.8, 39.4], AFG: [66.8, 37], TKM: [60.5, 41] }; FIVE.forEach((c, i) => fill(c, '#2f6fd6', t5(i), T.sad - 0.05, R5[c], { seed: S5[c], glow: '#8ab8ff', w: 2.6 }));
  fill('UZB', '#c98a2e', T.used - 0.5, T.so - 0.4, 950, { alpha: 0.35, w: 3 });

  const WORDS = [
    { text: 'ANY', lon: 24, lat: 47, t0: T.any - 0.05, t1: T.get + 0.1, size: 230, color: '#ffe21a', weight: 900, rz: -7 }, { text: '1 border', lon: 24, lat: 47, t0: T.one - 0.1, t1: T.che - 1.4, size: 165, weight: 900, rz: -6 },
    { text: 'Switzerland', lon: 8.2, lat: 46.95, dy: -210, t0: T.che - 0.05, t1: T.npl - 0.42, size: 120 }, { text: 'Italy', lon: 11.6, lat: 43.6, t0: T.ita - 0.05, t1: T.npl - 0.42, size: 130 },
    { text: 'Nepal', lon: 83.9, lat: 28.6, dy: -190, t0: T.npl + 0.2, t1: T.kaz - 0.78, size: 130, rz: -14 }, { text: 'India', lon: 79.6, lat: 22.8, t0: T.ind - 0.05, t1: T.kaz - 0.78, size: 170 },
    { text: 'Kazakhstan', lon: 67, lat: 47.6, t0: T.kaz, t1: T.rus - 0.25, size: 138, dy: -60 }, { text: 'Russia', lon: 66, lat: 59.6, t0: T.rus - 0.05, t1: LN(4) - 0.08, size: 170 },
    { text: '40+', lon: 22, lat: 50, t0: T.forty - 0.05, t1: T.just - 0.45, size: 230, color: '#ffe21a', weight: 900 }, { text: '1 border away', lon: 22, lat: 50, t0: T.just - 0.05, t1: T.alm - 0.4, size: 124, weight: 900 }, { text: 'Almost...', lon: 22, lat: 50, t0: T.alm, t1: T.two - 0.3, size: 180, weight: 900, color: '#ffe21a' },
    { text: '2 countries', lon: 38, lat: 60, t0: T.two - 0.05, t1: T.lie - 1.25, size: 150, weight: 900 },
    { text: 'Liechtenstein', lon: 9.555, lat: 47.15, dy: -400, t0: T.lie, t1: T.nb - 0.35, size: 118 }, { text: 'Switzerland', lon: 8.1, lat: 46.7, dy: 105, t0: T.nb, t1: q1.t1 + 0.2, size: 74 }, { text: 'Austria', lon: 13.6, lat: 47.4, dy: -70, t0: T.nb + 0.15, t1: q1.t1 + 0.2, size: 84 },
    { text: 'Uzbekistan', lon: 64.0, lat: 41.4, dy: -190, t0: T.uzb, t1: T.five - 0.25, size: 132 },
    { text: 'Aral Sea', lon: 60.0, lat: 45.15, t0: T.aral - 0.05, t1: q3.t0 - 0.2, size: 140, rz: -8 },
    { text: 'How many?', lon: 24, lat: 47, t0: T.how - 0.05, t1: 1e9, size: 175, weight: 900, color: '#ffe21a' },
  ];
  const FACES = [
    ...[...W1, ...W2].map((w, i) => ({ lon: w.lo, lat: w.la, km: 620, min: 26, max: 62, t0: w.t0 + 0.1, t1: w.t1, seed: i, look: [[w.t0 + 0.7, i % 3 - 1, (i % 2) - 0.4], [w.t0 + 1.7, 0, 0.2]], mouth: i % 3 ? 'smile' : 'open' })),
    { lon: 8.2, lat: 46.98, km: 58, t0: T.che + 0.35, t1: T.npl - 0.42, seed: 1, brow: [[0, 'flat'], [T.noo, 'sad'], [T.ita, 'up']], mouth: [[0, 'flat'], [T.noo, 'sad'], [T.ita, 'smile']], look: [[T.noo, 0, 0.6], [T.ita, 0.5, 0.9]] },
    { lon: 83.7, lat: 28.35, dx: -20, dy: -8, km: 58, t0: T.npl + 0.6, t1: T.kaz - 0.78, seed: 2, brow: [[0, 'sad'], [T.ind, 'up']], mouth: [[0, 'sad'], [T.ind, 'smile']], look: [[T.npl + 0.5, 0.3, -1], [T.ind, 0.2, 1]] },
    { lon: 67.5, lat: 48.2, dy: 100, km: 260, max: 92, t0: T.kaz + 0.35, t1: LN(4) - 0.08, seed: 3, brow: [[0, 'flat'], [T.rus, 'up'], [T.fro - 0.1, 'sad']], mouth: [[0, 'flat'], [T.rus, 'smile'], [T.fro - 0.1, 'sad']], look: [[T.rus, 0, -1], [T.fro, 0, 0.3]] },
    { lon: 9.555, lat: 47.13, km: 4.6, max: 100, t0: T.lie + 0.35, t1: T.nb + 0.05, seed: 4, brow: 'sad', mouth: 'flat', look: [[T.lie + 0.7, -0.8, 0], [T.lie + 1.05, 0.8, 0]] },
    { lon: 8.1, lat: 46.95, km: 62, t0: T.nb + 0.35, t1: q1.t1 + 0.25, seed: 5, brow: [[0, 'flat'], [q1.t0 - 0.1, 'up']], mouth: 'flat', look: [[T.nei, 0.8, 0], [q1.t0 - 0.15, -1, -0.5]], talk: [[q1.t0, q1.t1]] }, { lon: 14.0, lat: 47.3, dy: 30, km: 58, t0: T.nb + 0.5, t1: q1.t1 + 0.25, seed: 6, brow: 'sad', mouth: 'flat', look: [[T.nei, -0.8, 0], [q1.t0, 0.9, 0.1]] },
    { lon: 64.2, lat: 41.1, km: 165, t0: T.uzb + 0.3, t1: T.sad - 0.1, seed: 7, brow: [[0, 'up'], [T.notone, 'sad'], [q2.t0 - 0.1, 'angry']], mouth: [[0, 'smile'], [T.notone, 'sad']], look: [[T.five, 0.4, -0.9], [T.five + 0.35, 0.95, 0.1], [T.five + 0.7, 0.3, 0.95], [T.five + 1.05, -0.9, 0.3], [q2.t0 - 0.1, 0, 0]], talk: [[q2.t0, q2.t1]] },
    ...FIVE.map((c, i) => ({ lon: C[c][0], lat: C[c][1], dy: 62, km: 105, max: 58, t0: c === 'KAZ' || c === 'AFG' ? t5(i) + 0.2 : T.notone - 0.05, t1: T.sad - 0.1, seed: 10 + i, brow: [[0, 'up'], [q2.t0, 'sad']], mouth: [[0, 'smile'], [T.notone, 'flat']], look: [[T.notone, [0, -0.8, -0.8, -0.2, 0.8][i], [0.9, 0.1, -0.4, -0.9, -0.3][i]], [q2.t0 + 0.5, [0.8, 0.9, 0.9, 0.7, -0.9][i], -0.7]] })),
    { lon: 59.5, lat: 42.7, dy: 50, km: 26, max: 112, t0: T.used + 0.4, t1: T.so - 0.45, seed: 20, brow: [[0, 'up'], [T.then + 0.2, 'sad'], [q3.t0 - 0.05, 'angry']], mouth: [[0, 'smile'], [T.then + 0.2, 'sad']], look: [[T.own, 0, -0.9], [q3.t0 - 0.1, 0, -0.6]], talk: [[q3.t0, q3.t1]] },
  ];
  const DASH = [{ pts: [[8.6, 46.6], [8.7, 45.5], [8.95, 44.35]], t0: T.ita - 0.35, dur: 0.75, t1: T.npl - 0.42 }, { pts: [[84.6, 27.6], [86.6, 25.0], [88.6, 21.3]], t0: T.ind - 0.35, dur: 0.8, t1: T.kaz - 0.78 }, { pts: [[67.5, 51.5], [69.5, 60], [73.0, 69.2], [74, 73.2]], t0: T.rus - 0.3, dur: 1.0, t1: LN(4) - 0.08 }];
  // the Aral Sea: the 1960 shoreline full of water, then eaten from the edges
  let sea = null; function aral(ctx, cs, t) {
    const a = life(t, T.used - 0.2, T.so - 0.35, 0.35, 0.3); if (a <= 0) return; if (!sea) { sea = document.createElement('canvas'); sea.width = W; sea.height = H; }
    const x = sea.getContext('2d'), k = sm((t - T.then - 0.1) / (T.dried + 0.55 - T.then)), tr = () => { x.beginPath(); for (const r of SH.ARAL_OLD) { r.forEach(([lo, la], i) => { const p = P([lo, la], cs); i ? x.lineTo(p[0], p[1]) : x.moveTo(p[0], p[1]); }); x.closePath(); } };
    x.setTransform(1, 0, 0, 1, 0, 0); x.globalCompositeOperation = 'source-over'; x.clearRect(0, 0, W, H); tr(); const c = P([60, 45], cs), R = 260 * G.kmPx(cs, 60, 45), g = x.createRadialGradient(c[0], c[1], R * 0.1, c[0], c[1], R); g.addColorStop(0, '#0d4a5e'); g.addColorStop(1, '#2b8d98'); x.fillStyle = g; x.fill('evenodd');
    if (k > 0) { x.globalCompositeOperation = 'destination-out'; x.lineJoin = 'round'; x.lineWidth = 2 * k * 118 * G.kmPx(cs, 60, 45); x.strokeStyle = '#000'; tr(); x.stroke(); }
    ctx.save(); ctx.globalAlpha = a; if (k > 0) { ctx.fillStyle = `rgba(232,205,150,${0.55 * k})`; ctx.beginPath(); for (const r of SH.ARAL_OLD) { r.forEach(([lo, la], i) => { const p = P([lo, la], cs); i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]); }); ctx.closePath(); } ctx.fill('evenodd'); }
    ctx.shadowColor = 'rgba(190,240,245,0.9)'; ctx.shadowBlur = 10 * u; ctx.drawImage(sea, 0, 0); ctx.restore();
  }
  const cap = G.captions(words, RT);
  function update(t, st) { st.params.baseBorder = 0.35; st.params.borderPx = 1.4; st.params.exposure = 1; st.params.vignette = 0.1; st.params.vigTB = [0.12, 0.25]; for (const o of F) G.flood(st, t, o); st.params.dim = 0.25 * Math.max(life(t, T.che, T.npl - 0.5, 0.3, 0.3), life(t, T.uzb, T.sad - 0.1, 0.3, 0.3), life(t, T.lie - 0.3, T.uzb - 1.3, 0.3, 0.3)); }
  function drawWorld(t, ctx, cs) {
    aral(ctx, cs, t); for (const o of E) G.edge(ctx, cs, t, o);
    G.border(ctx, cs, t, { key: 'UZB', t0: T.uzb - 0.2, t1: T.sad, run: 1.3, settle: false, glow: '#ff6a6a' }); G.border(ctx, cs, t, { key: 'CHE', t0: T.che - 0.1, t1: T.npl - 0.4, run: 1.2, settle: false, glow: '#ff6a6a' });
    for (const d of DASH) G.dash(ctx, cs, t, d);
    const pr = (img, ll, t0, t1, h, o = {}) => G.prop(ctx, cs, t, { img, lon: ll[0], lat: ll[1], t0, t1, h, rot: 0, ...o });
    [[7.3, 46.05], [8.3, 46.15], [9.5, 46.35]].forEach((p, i) => pr('mountain', p, T.mou - 0.1 + i * 0.09, T.ita - 0.3, 120)); pr('beach', [8.95, 44.1], T.ita + 0.5, T.npl - 0.42, 200);
    [[81.0, 30.5], [82.7, 29.8], [86.0, 28.5], [87.7, 28.1]].forEach((p, i) => pr('mountain', p, T.high - 0.1 + i * 0.09, T.ind - 0.3, 140)); pr('beach', [88.7, 20.9], T.ind + 0.55, T.kaz - 0.78, 200);
    [[62, 70.5], [73, 74], [84, 74.6], [52, 70], [95, 77]].forEach((p, i) => pr('snowflake', p, T.tech + 0.15 + i * 0.12, LN(4) - 0.08, 185));
    if (t < T.lie - 0.8) { G.ring(ctx, cs, t, { lon: 9.55, lat: 47.15, rx: 62, t0: T.two + 0.25, t1: T.lie - 1.0 }); G.ring(ctx, cs, t, { lon: 64.2, lat: 41.4, rx: 150, ry: 105, t0: T.two + 0.45, t1: T.lie - 1.0 }); }
    FIVE.forEach((c, i) => G.cross(ctx, cs, t, { lon: C[c][0], lat: C[c][1], t0: T.notone + i * 0.12, t1: q2.t0 - 0.1, r: 40 }));
    pr('beach', [58.95, 43.95], T.own - 0.05, T.then + 0.3, 170);
    for (const f of FACES) G.face(ctx, cs, t, f);
    FIVE.forEach((c, i) => G.label(ctx, cs, t, { text: NM[c], lon: C[c][0], lat: C[c][1], dx: { TKM: -70, TJK: 95, KGZ: 80 }[c] || 0, dy: { KAZ: -38, KGZ: -50, TJK: 6, AFG: -30, TKM: 0 }[c], t0: t5(i), t1: T.notone - 0.1, size: 50 }));
    { const s = T.then + 0.3, k = sm((t - s) / 1.0), bob = Math.sin(t * 3) * (1 - k); G.prop(ctx, cs, t, { img: 'sailboat', lon: 59.6, lat: 44.6, t0: T.aral + 0.35, t1: T.so - 0.4, h: 210, dy: -20 + 8 * bob, rot: 3 * bob + 24 * k }); }
    for (const w of WORDS) G.word(ctx, cs, t, w);
  }
  const drawHud = (t, ctx) => cap.draw(ctx, t);
  const sfx = [{ t: 0.05, s: 'whoosh_soft' }, ...W1.filter((_, i) => i % 2 === 0).map((w) => ({ t: w.t0 + 0.1, s: 'pop_soft', g: -7 })), { t: T.one - 0.1, s: 'whoosh_light' }, { t: T.che - 1.2, s: 'whoosh_soft' }, { t: T.che, s: 'boom_soft', g: -4 }, { t: T.mou, s: 'pop_soft' }, { t: T.ita - 0.2, s: 'whoosh_light' }, { t: T.beach, s: 'pop_soft' }, { t: T.npl - 0.42, s: 'whoosh_soft' }, { t: T.high, s: 'pop_soft' }, { t: T.ind - 0.2, s: 'whoosh_light' }, { t: T.there, s: 'pop_soft' }, { t: T.kaz - 0.78, s: 'whoosh_soft' }, { t: T.rus - 0.3, s: 'whoosh_light' }, { t: T.fro, s: 'pop_soft' },
    { t: LN(4) - 0.3, s: 'whoosh_soft' }, { t: T.forty, s: 'pop_soft' }, { t: T.just, s: 'pop_soft' }, { t: T.alm, s: 'boom_soft' }, { t: T.two - 0.4, s: 'whoosh_light' }, { t: T.lie - 1.2, s: 'whoosh_soft' }, { t: T.lie, s: 'boom_soft', g: -4 }, { t: T.nb - 0.3, s: 'whoosh_light' }, { t: T.uzb - 1.1, s: 'whoosh_soft' }, { t: T.uzb, s: 'boom_soft', g: -4 }, ...FIVE.map((_, i) => ({ t: t5(i), s: 'pop_soft', g: -3 })), ...FIVE.map((_, i) => ({ t: T.notone + i * 0.12, s: 'pop_soft', g: -4 })), { t: T.used - 0.9, s: 'whoosh_soft' }, { t: T.own, s: 'pop_soft' }, { t: T.aral, s: 'pop_soft' }, { t: T.then + 0.2, s: 'whoosh_light' }, { t: T.so - 0.4, s: 'whoosh_soft' }, { t: T.how, s: 'pop_soft' }];
  return { duration: END, camera: cam, update, drawWorld, drawHud, sfx: sfx.map((c) => ({ g: 0, ...c })), T, flat: true, sharp: true };
}

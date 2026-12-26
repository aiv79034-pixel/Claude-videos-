// ONELINE - "I bet you can't draw one line through every country in South America."  Atlas (map puzzle) style.
import { makeAtlas, AC } from '/engine/web/atlas.js';
export async function build(api) {
  const PR = '/projects/oneline/', get = async (f) => (await fetch(PR + f)).json(), W = api.W, H = api.H, u = H / 1920;
  const words = await get('audio/script_words.json'), caps = await get('audio/captions.json'), SH = await get('shapes.json'), BD = await get('borders.json'), RT = await get('routes.json');
  const images = { hand: await api.image('/assets/props/oneline/hand_pencil.png'), lock: await api.image('/assets/props/oneline/lock.png') };
  const TIP = (await (await fetch('/assets/props/oneline/hand_pencil.json')).json()).tip;
  const A = makeAtlas(api, { shapes: SH, images }), { clamp, lerp, sm, out3 } = A;
  const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, ''), at = (w, after = 0) => { for (const x of words) if (x.t0 >= after && norm(x.w) === norm(w)) return x.t0; throw new Error('word ' + w + ' after ' + after); };
  const LN = (i) => words.find((w) => w.line === i).t0;
  const T = { one: at('one'), every: at('every'), rules: at('two'), lift: at('lift'), touch: at('touch'), twice: at('twice.'), start: at('start'), brazil: at('Brazil,'), touches: at('touches'),
    peru: at('Peru,'), stuck: at('stuck.'), back: at('back', LN(4)), brazil2: at('Brazil.', LN(4)), traps: at('traps'), uru: at('Uruguay', LN(5)), uArg: at('Argentina', LN(5)), uBra: at('Brazil,', LN(5)),
    guf: at('French', LN(5)), gSur: at('Suriname', LN(5)), gBra: at('Brazil', at('Suriname', LN(5))), so: LN(6), first: at('first', LN(6)), those: at('those'), go: LN(7), look: LN(8), next: at('next'), perfect: at('perfect'), only: at('only', LN(8)),
    funny: LN(9), guf2: at('French', LN(9)), isnt: at("isn't"), france: at('France.'), last: LN(10), around: at('around'), europe: at('Europe.') };
  const END = T.europe + 1.75;
  const FL = await api.flags(['FR']), FRBOX = [-5.2, 8.4, 42.0, 51.2], GBOX = [-54.7, -51.5, 2.0, 5.9];
  const NAME = { BRA: 'Brazil', PER: 'Peru', ECU: 'Ecuador', COL: 'Colombia', VEN: 'Venezuela', GUY: 'Guyana', SUR: 'Suriname', GUF: 'French Guiana', CHL: 'Chile', BOL: 'Bolivia', PRY: 'Paraguay', ARG: 'Argentina', URY: 'Uruguay' };
  const ALL = Object.keys(NAME), C = { BRA: [-52, -10], PER: [-75.2, -9.6], ECU: [-78.4, -1.4], COL: [-73.2, 3.8], VEN: [-65.8, 7.2], GUY: [-59, 5], SUR: [-56, 4.1], GUF: [-53.1, 3.9], CHL: [-70.5, -30], BOL: [-64.7, -17], PRY: [-58.4, -23.3], ARG: [-65, -35.5], URY: [-56, -32.9] };
  const REACH = { BRA: 3100, PER: 1300, ECU: 560, COL: 1050, VEN: 950, GUY: 560, SUR: 400, GUF: 330, CHL: 2900, BOL: 1000, PRY: 750, ARG: 2400, URY: 420 };
  const RGB = (h, a) => { const n = parseInt(h.slice(1), 16); return `rgba(${n >> 16},${n >> 8 & 255},${n & 255},${a})`; };

  // ---------- the pen: wrong way, right way ----------
  const idx = (r, c, n = 1) => { let k = 0; return r.findIndex((s) => s[0] === c && ++k === n); };
  const Wt = { PER: T.peru, ECU: at('Ecuador,', LN(3)), COL: at('Colombia,', LN(3)), VEN: at('Venezuela,', LN(3)), GUY: at('Guyana', LN(3)), SUR: at('Suriname', LN(3)), GUF: at('French', LN(3)) + 0.15 };
  const wrong = A.route(RT.wrong, [[0, LN(3) - 0.05], ...Object.entries(Wt).map(([c, t]) => [idx(RT.wrong, c), t + 0.12])]);
  const L7 = LN(7), Rt = { GUF: at('French', L7), SUR: at('Suriname,', L7), GUY: at('Guyana', L7), VEN: at('Venezuela,', L7), COL: at('Colombia,', L7), ECU: at('Ecuador', L7), PER: at('Peru,', L7), CHL: at('Chile,', L7), BOL: at('Bolivia', L7), PRY: at('Paraguay,', L7), ARG: at('Argentina,', L7), URY: at('Uruguay.', L7) };
  const right = A.route(RT.right, [[0, L7 - 0.05], ...Object.entries(Rt).map(([c, t]) => [idx(RT.right, c), t + 0.12]), [RT.right.length - 1, at('Brazil.', LN(8)) + 0.15]]);
  // hook: a loose doodle over the paper map
  const DOOD = [['', -47, -8], ['', -58, -4], ['', -68, -1], ['', -73, -7], ['', -70, -14], ['', -63, -17], ['', -59, -24], ['', -65, -31], ['', -69, -40]];
  const dood = A.route(DOOD, [[0, 0.1], [4, 1.5], [8, 3.0]]);
  const loop2 = A.route([['', -69, -40], ['', -66.5, -44], ['', -64, -38], ['', -66.5, -31], ['', -71, -33]], [[0, T.touch - 0.35], [4, T.twice + 0.05]]);

  // ---------- camera: one continuous glide ----------
  const FULL = { lon: -58.5, lat: -23, span: 5900 };
  const cam = A.camera([
    { t: 0, lon: -60, lat: -15, span: 4300, tilt: 18, roll: -4 }, { t: 3.3, ...FULL, span: 5750, tilt: 14, roll: -3 }, { t: LN(2) + 0.1, ...FULL, span: 5450, tilt: 14, roll: -1.5 },
    { t: T.brazil + 0.5, lon: -55.5, lat: -11.5, span: 4350, tilt: 15, roll: 2.6 }, { t: LN(3) - 0.1, lon: -57, lat: -11.5, span: 4750, tilt: 14, roll: 3.4 },
    { t: Wt.PER + 0.2, lon: -70, lat: -8.5, span: 3000, tilt: 16, roll: 3 }, { t: Wt.COL + 0.1, lon: -70.5, lat: 0, span: 2900, tilt: 16, roll: 1 }, { t: Wt.VEN + 0.4, lon: -63.5, lat: 3.6, span: 2700, tilt: 16, roll: -2 },
    { t: Wt.GUF + 0.3, lon: -55, lat: 3.0, span: 1900, tilt: 17, roll: -4 }, { t: T.stuck + 0.3, lon: -54, lat: 2.6, span: 1650, tilt: 17, roll: -4.4 }, { t: T.brazil2 + 0.2, lon: -55, lat: -5, span: 3400, tilt: 15, roll: -2 },
    { t: T.traps + 0.4, ...FULL, span: 5700, tilt: 14, roll: 1.5 }, { t: T.uru + 0.35, lon: -56.4, lat: -32.4, span: 1900, tilt: 17, roll: 3.6 }, { t: T.uBra + 0.35, lon: -56, lat: -32.0, span: 1650, tilt: 17, roll: 4.2 },
    { t: T.guf + 0.85, lon: -53.7, lat: 3.2, span: 1500, tilt: 17, roll: -3, hop: 0.75 }, { t: T.gBra + 0.35, lon: -53.6, lat: 3.0, span: 1330, tilt: 17, roll: -4 },
    { t: T.first - 0.1, ...FULL, lat: -17, span: 5300, tilt: 14, roll: 2 }, { t: L7 - 0.15, lon: -57, lat: -13, span: 5000, tilt: 14, roll: 3 },
    { t: Rt.GUF + 0.35, lon: -55.5, lat: 1.5, span: 2500, tilt: 16, roll: 1.5 }, { t: Rt.GUY + 0.1, lon: -58.5, lat: 3.6, span: 2350, tilt: 16, roll: -1 }, { t: Rt.VEN + 0.35, lon: -65, lat: 4.5, span: 2650, tilt: 16, roll: -2.6 },
    { t: Rt.COL + 0.1, lon: -70.5, lat: 1.0, span: 2850, tilt: 16, roll: -2 }, { t: Rt.PER + 0.1, lon: -71.5, lat: -8.5, span: 3000, tilt: 16, roll: 0.5 }, { t: Rt.BOL, lon: -65.5, lat: -19.5, span: 2900, tilt: 16, roll: 2.6 },
    { t: Rt.PRY + 0.2, lon: -62.5, lat: -23.5, span: 2900, tilt: 16, roll: 3 }, { t: Rt.ARG + 0.3, lon: -61.5, lat: -31, span: 3000, tilt: 16, roll: 2 }, { t: Rt.URY + 0.4, lon: -57.5, lat: -31, span: 2700, tilt: 16, roll: 0 },
    { t: T.next + 0.5, ...FULL, span: 5600, tilt: 14, roll: -2 }, { t: LN(9) - 0.1, ...FULL, span: 5950, tilt: 14, roll: -3.4 },
    { t: T.guf2 + 0.45, lon: -53.4, lat: 3.4, span: 1400, tilt: 17, roll: -2 }, { t: T.france - 0.12, lon: -53.3, lat: 3.6, span: 1180, tilt: 17, roll: -3 },
    { t: T.last + 0.05, lon: -53.3, lat: 3.5, span: 1120, tilt: 17, roll: -3.3 }, { t: T.around + 0.95, lon: -36, lat: 6, span: 11500, tilt: 8, roll: 0 }, { t: END, lon: -35, lat: 7, span: 11000, tilt: 8, roll: 1.6 },
  ], END + 1);

  // ---------- who is coloured when ----------
  const F = [], E = [];   // floods (shader) and edges (2D)
  const hl = (c, color, t0, t1, o = {}) => { F.push({ code: c, color, seed: o.seed || C[c], t0, t1, r: REACH[c], dur: o.dur ?? 0.65, alpha: o.alpha, fo: o.fo }); E.push({ key: c, t0: t0 + 0.05, t1, glow: o.glow === null ? null : (o.glow || color), edge: o.edge || '#fff', w: o.w, lift: o.lift }); };
  // hook: four pencil colours
  const MAPC = { BRA: AC.green, PER: AC.red, ECU: '#2b7fd0', COL: AC.gold, VEN: AC.red, GUY: AC.gold, SUR: AC.red, GUF: '#2b7fd0', CHL: AC.green, BOL: AC.gold, PRY: AC.red, ARG: '#2b7fd0', URY: AC.gold };
  const order = ['COL', 'VEN', 'ECU', 'GUY', 'SUR', 'PER', 'GUF', 'BRA', 'BOL', 'PRY', 'CHL', 'URY', 'ARG'], t0c = T.every - 0.25;
  order.forEach((c, i) => F.push({ code: c, color: MAPC[c], seed: C[c], t0: t0c + i * 0.085, t1: LN(2) - 0.05, r: REACH[c], dur: 0.8, alpha: 0.93, fo: 0.35 }));
  const NB = ['VEN', 'GUY', 'SUR', 'GUF', 'COL', 'PER', 'BOL', 'PRY', 'ARG', 'URY'];
  NB.forEach((c, i) => hl(c, AC.blue, T.touches - 0.05 + i * 0.09, LN(3) - 0.05, { alpha: 0.8, w: 3 }));
  // wrong way: done = blue, now = red
  const seqW = ['BRA', ...Object.keys(Wt)], tw = { BRA: LN(3) - 0.1, ...Wt }, wEnd = T.brazil2 + 0.75;
  seqW.forEach((c, i) => { const nx = i + 1 < seqW.length ? tw[seqW[i + 1]] : 1e9;
    if (c === 'BRA') hl(c, [[0, AC.red], [LN(3) - 0.1, AC.blue], [T.back + 0.1, AC.red]], T.brazil - 0.2, wEnd, { w: 3.5 });
    else hl(c, c === 'GUF' ? AC.red : [[0, AC.red], [nx + 0.02, AC.blue]], tw[c] - 0.12, wEnd, { dur: 0.45, w: 3.5 }); });
  // the two traps
  hl('URY', AC.red, T.traps, T.go - 0.2); hl('GUF', AC.red, T.traps + 0.18, T.go - 0.2);
  hl('ARG', AC.blue, T.uArg - 0.1, T.guf + 0.1, { seed: [-58.5, -33], alpha: 0.85, w: 3 }); hl('BRA', AC.navy, T.uBra - 0.1, T.guf + 0.1, { seed: [-54, -31], alpha: 0.85, w: 3, glow: '#3f86e0' });
  hl('SUR', AC.blue, T.gSur - 0.1, T.so + 0.1, { alpha: 0.85, w: 3 }); hl('BRA', AC.navy, T.gBra - 0.1, T.so + 0.2, { seed: [-53, 1.5], alpha: 0.85, w: 3, glow: '#3f86e0' });
  hl('BRA', AC.blue, T.so + 0.45, T.go - 0.2, { alpha: 0.75, w: 3 });
  // right way
  const seqR = ['BRA', ...Object.keys(Rt)], tr = { BRA: L7 - 0.1, ...Rt }, rEnd = T.funny + 0.1;
  seqR.forEach((c, i) => { const nx = i + 1 < seqR.length ? tr[seqR[i + 1]] : T.look; hl(c, i ? [[0, AC.red], [nx + 0.02, AC.blue]] : AC.blue, i ? tr[c] - 0.12 : tr.BRA, rEnd, { dur: i ? 0.45 : 0.6, w: 3.5 }); });
  // the punchline
  hl('GUF', AC.blue, T.guf2 - 0.1, T.france - 0.02, { fo: 0.5 });
  const FLG = [{ code: 'GUF', flag: FL.FR, bbox: GBOX, seed: C.GUF, t0: T.france - 0.12, t1: 1e9, r: 420, dur: 0.6 }, { code: 'FRA', flag: FL.FR, bbox: FRBOX, seed: [2.4, 47], t0: T.around + 0.1, t1: 1e9, r: 750, dur: 0.9 }];
  E.push({ key: 'GUF', t0: T.france - 0.1, t1: 1e9, glow: '#7fb4ff', edge: '#fff', w: 2.6 }, { key: 'FRA', t0: T.around + 0.1, t1: 1e9, glow: '#7fb4ff', edge: '#fff', w: 2.6 });
  ALL.filter((c) => c !== 'GUF').forEach((c, i) => hl(c, AC.blue, T.last + 0.25 + i * 0.05, 1e9, { alpha: 0.8, w: 2.5, glow: null, lift: 0.4 }));

  const LB = []; const lab = (c, t0, t1, o = {}) => LB.push({ text: NAME[c] || o.text, lon: (o.at || C[c])[0], lat: (o.at || C[c])[1], t0, t1, size: 62, ...o });
  lab('BRA', T.brazil - 0.05, LN(3) + 0.1, { size: 104 });
  Object.entries(Wt).forEach(([c, t], i, a) => { const next = a[i + 1] ? a[i + 1][1] : wEnd; const o = { PER: [10, 100], ECU: [40, -64], COL: [-70, -84], VEN: [-30, -70], GUY: [-70, 96], SUR: [-150, -74], GUF: [-10, 120] }[c]; lab(c, t - 0.05, c === 'GUF' ? T.back + 0.2 : c === 'COL' ? next - 0.35 : next + 0.05, { dx: o[0], dy: o[1], size: 64 }); });
  lab('BRA', T.back + 0.1, wEnd, { size: 96, at: [-48.8, -7.5] }); LB.push({ text: 'Already used', lon: -48.4, lat: -11.4, t0: T.brazil2 - 0.1, t1: wEnd, size: 60, color: AC.yellow });
  lab('URY', T.uru - 0.05, T.guf, { size: 62, at: [-56, -32.7] }); lab('ARG', T.uArg - 0.05, T.guf, { size: 60, at: [-61.5, -35.1] }); lab('BRA', T.uBra - 0.05, T.guf, { size: 60, at: [-53, -29.0] });
  lab('GUF', T.guf + 0.45, T.so + 0.1, { size: 56, at: [-51.0, 6.4] }); lab('SUR', T.gSur - 0.05, T.so + 0.1, { size: 58, at: [-56.1, 3.7] }); lab('BRA', T.gBra - 0.05, T.so + 0.1, { size: 60, at: [-53.4, 0.2] });
  lab('BRA', T.so + 0.75, T.go - 0.2, { size: 92, at: [-52, -12] }); lab('GUF', T.first, T.go - 0.2, { size: 48, at: [-49, 8.6] }); lab('URY', T.first + 0.1, T.go - 0.2, { size: 48, at: [-49.8, -37.5] });
  const OFF = { GUF: [96, -84], SUR: [0, 104], GUY: [-10, -112], VEN: [10, -76], COL: [-10, -76], ECU: [120, 70], PER: [30, 78], CHL: [-118, 30], BOL: [20, -78], PRY: [70, 80], ARG: [-10, 82], URY: [90, 84] };
  Object.entries(Rt).forEach(([c, t], i, a) => { const st = RT.right[idx(RT.right, c)], next = a[i + 1] ? a[i + 1][1] : T.look + 0.2; lab(c, t - 0.05, c === 'GUF' ? next - 0.1 : next + 0.45, { at: [st[1], st[2]], dx: OFF[c][0], dy: OFF[c][1], size: 60 }); });
  lab('BRA', T.look + 1.4, T.funny, { size: 88, at: [-50, -11] });
  lab('GUF', T.guf2 - 0.05, T.france - 0.1, { size: 78, at: [-53.1, 3.8] });
  LB.push({ text: 'France', lon: -53.1, lat: 3.8, t0: T.france - 0.02, t1: T.last + 0.25, size: 104, dy: 230 }, { text: 'France', lon: 5, lat: 40.2, t0: T.around + 0.5, t1: 1e9, size: 58 }, { text: 'South America', lon: -57.5, lat: -12, t0: T.around + 0.5, t1: 1e9, size: 58 }, { text: 'Europe', lon: -9, lat: 59, t0: T.europe - 0.02, t1: 1e9, size: 92, color: AC.yellow, font: 'Montserrat' });

  const capt = A.captions(caps), P = (ll, cs) => api.project(cs, ll[0], ll[1]);
  const handScale = 0.70;
  function update(t, st) {
    st.params.baseBorder = 0.55; st.params.borderPx = 1.7; st.params.exposure = 1.0; st.params.vignette = 0.12; st.params.vigTB = [0.54, 0.83];
    if (t < T.start + 1.6) st.params.paper = { lon: -52, lat: -10, r: t < T.start - 0.15 ? -900 : 7200 * sm((t - T.start + 0.15) / 1.35) - 900, on: 1, px: 1130 };
    for (const o of F) A.flood(st, t, o); for (const o of FLG) A.flood(st, t, o);
    st.params.dim = 0.22 * Math.max(A.life(t, T.uru, T.guf, 0.4, 0.4), A.life(t, T.guf + 0.5, T.so, 0.4, 0.4), A.life(t, T.guf2, T.last, 0.4, 0.4));
  }
  function drawWorld(t, ctx, cs) {
    for (const o of E) A.edge(ctx, cs, t, o);
    // --- hook on paper
    const da = 1 - clamp((t - (LN(2) - 0.15)) / 0.4);
    if (da > 0) {
      A.tube(ctx, cs, dood.upto(t), { alpha: da, w: 22 });
      if (t > T.touch - 0.35) A.tube(ctx, cs, loop2.upto(t), { alpha: da, w: 22 });
      A.stat(ctx, cs, t, { num: '1', text: 'line', lon: -57, lat: 19.5, t0: T.one - 0.05, t1: LN(1) - 0.05, size: 108, under: T.one + 0.45 });
      A.stat(ctx, cs, t, { num: '2', text: 'rules', lon: -57, lat: 19.5, t0: T.rules - 0.05, t1: LN(2) - 0.1, size: 100, under: T.rules + 0.35 });
      A.label(ctx, cs, t, { text: "Don't lift the pencil", lon: -47.5, lat: -45, t0: T.lift - 0.1, t1: LN(2) - 0.1, size: 52 });
      A.label(ctx, cs, t, { text: 'No country twice', lon: -47.5, lat: -48.6, t0: T.touch - 0.1, t1: LN(2) - 0.1, size: 52 });
      A.cross(ctx, cs, t, { lon: -73.6, lat: -38.5, t0: T.twice + 0.05, t1: LN(2) - 0.15, r: 46 });
    }
    // --- start
    A.stat(ctx, cs, t, { num: '10', text: 'neighbors', lon: -54, lat: 16.5, t0: T.touches + 0.25, t1: LN(3) - 0.1, size: 88, under: T.touches + 0.6 });
    // --- wrong way
    const wa = A.life(t, LN(3) - 0.05, wEnd, 0.05, 0.35);
    if (wa > 0) { A.tube(ctx, cs, wrong.upto(t), { alpha: wa, w: 21 }); A.dot(ctx, cs, t, { lon: RT.wrong[0][1], lat: RT.wrong[0][2], t0: LN(3) - 0.2, t1: wEnd }); }
    // --- traps
    A.ring(ctx, cs, t, { lon: -56, lat: -32.8, rx: 92, ry: 84, t0: T.traps + 0.1, t1: T.uru + 0.1 }); A.ring(ctx, cs, t, { lon: -53.1, lat: 3.9, rx: 78, ry: 70, t0: T.traps + 0.35, t1: T.uru + 0.1 });
    A.grow2(ctx, cs, t, { line: BD['URY|ARG'], t0: T.uArg, t1: T.guf + 0.1 }); A.grow2(ctx, cs, t, { line: BD['URY|BRA'], t0: T.uBra, t1: T.guf + 0.1 });
    A.grow2(ctx, cs, t, { line: BD['GUF|SUR'], t0: T.gSur, t1: T.so + 0.1 }); A.grow2(ctx, cs, t, { line: BD['GUF|BRA'], t0: T.gBra, t1: T.so + 0.1 });
    A.badge(ctx, cs, t, { n: 1, lon: -61.5, lat: -33.2, t0: T.uArg + 0.2, t1: T.guf + 0.05, r: 46 }); A.badge(ctx, cs, t, { n: 2, lon: -53, lat: -27.2, t0: T.uBra + 0.2, t1: T.guf + 0.05, r: 46 });
    A.badge(ctx, cs, t, { n: 1, lon: -56.1, lat: 4.9, t0: T.gSur + 0.2, t1: T.so + 0.1, r: 46 }); A.badge(ctx, cs, t, { n: 2, lon: -53.4, lat: 1.3, t0: T.gBra + 0.2, t1: T.so + 0.1, r: 46 });
    // --- the only two first moves
    for (const [d, t0] of [[[[-53.5, -6], [-52.2, -1.5], [-52.8, 2.6]], T.first], [[[-53.5, -14], [-50.8, -22], [-54.6, -30.6]], T.first + 0.2]]) { const r = A.route(d.map((q) => ['', ...q]), [[0, t0], [2, t0 + 0.6]]), a = A.life(t, t0, T.go - 0.2, 0.05, 0.3); if (a > 0) A.tube(ctx, cs, r.upto(t), { alpha: a, w: 18 }); }
    A.stat(ctx, cs, t, { num: '1st', text: 'move', lon: -56, lat: 18, t0: T.first, t1: T.go - 0.2, size: 100, under: T.first + 0.4 });
    // --- right way
    const ra = A.life(t, L7 - 0.05, 1e9, 0.05), off = 1 - A.life(t, T.guf2 - 0.2, T.last + 0.3, 0.3, 0.4);
    if (ra * off > 0) {
      A.glowLine(ctx, cs, right.upto(t), { alpha: ra * off, head: t < T.next + 1.2 });
      if (t > T.next + 0.7) { const d = ((t - T.next - 0.7) / 1.5 % 1) * right.total; A.flare(ctx, P(right.atD(d), cs), ra * off, 54); }
      A.dot(ctx, cs, t, { lon: RT.right[0][1], lat: RT.right[0][2], t0: L7 - 0.2, t1: T.guf2 - 0.2 });
      seqR.forEach((c, i) => { if (!i) return; const s = RT.right[idx(RT.right, c)]; A.badge(ctx, cs, t, { n: i + 1, lon: s[1], lat: s[2], t0: tr[c] + 0.16, t1: T.guf2 - 0.25, r: (c === 'GUF' || c === 'SUR' || c === 'GUY') && t > T.look ? 25 : lerp(38, 31, sm((t - T.look) / 1)) }); });
    }
    A.stat(ctx, cs, t, { num: '1', text: 'loop', lon: -43.4, lat: -31.5, t0: T.perfect, t1: T.funny - 0.05, size: 104, under: T.only - 0.1 });
    // --- punchline: French Guiana -> France
    const fa = A.life(t, T.last + 0.35, 1e9, 0.1);
    if (fa > 0) { const r = A.route([['', -53, 4.5], ['', -40, 22], ['', -20, 38], ['', -1.2, 46.4]], [[0, T.last + 0.35], [3, T.around + 1.05]]); A.tube(ctx, cs, r.upto(t), { w: 15, alpha: fa }); A.dot(ctx, cs, t, { lon: -53.1, lat: 3.9, t0: T.last + 0.1 });  }
    for (const l of LB) A.label(ctx, cs, t, l);
    A.prop(ctx, cs, t, { img: 'lock', lon: -51.3, lat: 6.3, h: 150, t0: T.stuck - 0.05, t1: T.back + 0.1, shakeAt: T.stuck + 0.3 });
    A.ring(ctx, cs, t, { lon: -53.1, lat: 3.9, rx: 150, ry: 135, t0: T.stuck + 0.05, t1: T.back });
    { const a = A.life(t, T.isnt, T.france - 0.12, 0.05, 0.1); if (a > 0) { const p = P([-53.1, 3.8], cs), k = out3((t - T.isnt) / 0.25), hw = 300 * u; ctx.save(); ctx.globalAlpha = a; ctx.translate(p[0], p[1]); ctx.rotate(A.mapAngle(cs, -53.1, 3.8) - 0.03); ctx.lineCap = 'round'; ctx.strokeStyle = '#ef1f3d'; ctx.lineWidth = 15 * u; ctx.shadowColor = 'rgba(0,0,0,.7)'; ctx.shadowBlur = 8 * u; ctx.beginPath(); ctx.moveTo(-hw, 0); ctx.lineTo(-hw + 2 * hw * k, 0); ctx.stroke(); ctx.restore(); } }
    // --- the hand (on top of everything on the map)
    let hp = null, lift = 0, al = 1;
    if (t < LN(2) + 0.3) {
      const q = t < T.touch - 0.35 ? dood.at(t) : loop2.at(t); hp = P(q, cs); lift = A.life(t, T.lift - 0.05, T.touch - 0.55, 0.25, 0.25); al = 1; const out = sm((t - (LN(2) - 0.25)) / 0.5); hp = [hp[0] + out * W, hp[1] + out * 200 * u];
    } else if (t > LN(3) - 0.45 && t < T.stuck + 0.6) { const q = wrong.at(t); hp = P(q, cs); const o = 1 - sm((t - LN(3) + 0.45) / 0.45), out = sm((t - T.stuck) / 0.55); hp = [hp[0] + Math.max(o, out) * W, hp[1] + o * 160 * u + out * 120 * u]; lift = Math.max(o, out); }
    if (hp) { A.hand(ctx, hp[0], hp[1], t, { scale: handScale, tip: TIP, lift, alpha: al }); const gap = W - (hp[0] + (1340 * handScale - 25) * u); if (gap > 0) console.error('arm end visible at', t.toFixed(2), gap.toFixed(0)); }
  }
  const drawHud = (t, ctx) => capt.draw(ctx, t);
  const sfx = [{ t: 0.1, s: 'pencil' }, { t: T.one, s: 'pop_soft' }, { t: T.rules, s: 'pop_soft' }, { t: T.touch - 0.3, s: 'pencil_short' }, { t: T.start, s: 'whoosh_soft' }, { t: T.brazil - 0.1, s: 'pop_soft' }, { t: T.touches + 0.25, s: 'pop_soft' },
    { t: LN(3), s: 'pencil' }, { t: Wt.VEN, s: 'pencil' }, { t: T.stuck, s: 'boom_soft' }, { t: T.traps - 0.3, s: 'whoosh_soft' }, { t: T.traps + 0.1, s: 'pencil_short' }, { t: T.uru - 0.2, s: 'whoosh_light' }, { t: T.uArg + 0.2, s: 'pop_soft' }, { t: T.uBra + 0.2, s: 'pop_soft' }, { t: T.guf, s: 'whoosh_soft' }, { t: T.gSur + 0.2, s: 'pop_soft' }, { t: T.gBra + 0.2, s: 'pop_soft' },
    { t: T.so + 0.3, s: 'whoosh_light' }, { t: T.first, s: 'pop_soft' }, { t: L7, s: 'whoosh_soft' }, ...Object.values(Rt).map((x) => ({ t: x + 0.16, s: 'pop_soft', g: -3 })), { t: T.look + 0.4, s: 'whoosh_soft' }, { t: T.perfect, s: 'boom_soft' }, { t: T.guf2 - 0.3, s: 'whoosh_soft' }, { t: T.france - 0.1, s: 'boom_soft' }, { t: T.last, s: 'whoosh_soft' }, { t: T.europe, s: 'pop_soft' }];
  return { duration: END, camera: cam, update, drawWorld, drawHud, sfx: sfx.map((c) => ({ g: 0, ...c })), T, flat: true };
}

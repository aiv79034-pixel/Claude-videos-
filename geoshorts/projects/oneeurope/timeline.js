// ONEEUROPE - "I bet you can't draw one line through every country in Europe."  Atlas (map puzzle) style, part 2 of oneline.
import { makeAtlas, AC } from '/engine/web/atlas.js';
export async function build(api) {
  const PR = '/projects/oneeurope/', get = async (f) => (await fetch(PR + f)).json(), W = api.W, H = api.H, u = H / 1920;
  const words = await get('audio/script_words.json'), caps = await get('audio/captions.json'), SH = await get('shapes.json'), BD = await get('borders.json'), D = await get('data.json');
  const images = { hand: await api.image('/assets/props/oneline/hand_pencil.png'), lock: await api.image('/assets/props/oneline/lock.png') };
  const TIP = (await (await fetch('/assets/props/oneline/hand_pencil.json')).json()).tip;
  const A = makeAtlas(api, { shapes: SH, images }), { clamp, lerp, sm, out3 } = A;
  const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, ''), at = (w, after = 0) => { for (const x of words) if (x.t0 >= after - 0.001 && norm(x.w) === norm(w)) return x.t0; throw new Error('word ' + w + ' after ' + after); };
  const LN = (i) => words.find((w) => w.line === i).t0;
  const T = { one: at('one'), every: at('every'), rules: at('rules.'), lift: at('lift'), touch: at('touch'), twice: at('twice.'), pick: at('pick'), start: at('start.'), know: at('know'), fail: at('fail.'), watch: LN(3), next: at('next', LN(3)), here: at('here.'), prt: at('Portugal.', LN(3)),
    only: at('only', LN(4)), spain: at('Spain.'), leave: at('leave.'), okay: LN(5), save: at('save'), end: at('end.', LN(5)), smart: at('Smart.'), last: at('last', LN(5)), dnk: at('Denmark'), dead: at('dead', LN(6)), mco: at('Monaco.'), smr: at('San'), vat: at('Vatican.'),
    five: at('five'), oneL: at('one', LN(7)), twoE: at('two', LN(7)), imp: at('impossible.'), how: LN(8), comp: at('computer'), best: at('best'), n37: at('37'), n41: at('41.'), more: LN(9), thousand: at('thousand'), every9: at('every', LN(9)), prt9: at('Portugal', LN(9)),
    turn: LN(10), where: at('Where', LN(10)), many: at('many', LN(10)), tell: at('Tell', LN(10)), comments: at('comments.'), any: LN(11), n38: at('38,'), lying: at('lying.') };
  const END = T.lying + 1.7;
  const NAMES = Object.keys(D.col), C = { ...D.cen, RUS: [37, 56.5] };
  const span = (c) => { let a = 1e9, b = -1e9, y0 = 1e9, y1 = -1e9; for (const [x, y] of SH[c][0]) { a = Math.min(a, x); b = Math.max(b, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } const k = Math.cos((y0 + y1) / 2 * Math.PI / 180) * 111; return Math.max(...[[a, y0], [a, y1], [b, y0], [b, y1]].map(([x, y]) => Math.hypot((x - C[c][0]) * k, (y - C[c][1]) * 111))) * 1.05; };
  const REACH = Object.fromEntries(NAMES.map((c) => [c, c === 'RUS' ? 3600 : span(c)]));
  const MICRO = { MCO: [7.42, 43.74], SMR: [12.46, 43.94], VAT: [12.45, 41.9] };

  // ---------- routes ----------
  const win = D.routes.win, fail = D.routes.fail, N = (r) => r.codes.length;
  const f0 = T.watch + 0.35, f1 = T.here + 0.25, w0 = T.how + 0.2, w1 = T.n37 + 0.35;
  const failR = A.route(fail.pts, [[0, f0], [Math.round(fail.pts.length * 0.12), f0 + 0.9], [Math.round(fail.pts.length * 0.55), lerp(f0, f1, 0.62)], [fail.pts.length - 1, f1]], true);
  const winR = A.route(win.pts, [[0, w0], [Math.round(win.pts.length * 0.5), lerp(w0, w1, 0.5)], [win.pts.length - 1, w1]], true);
  const arrive = (r, R, a, b) => r.enter.map((i) => { const d = R.dist, goal = i / (r.pts.length - 1) ; let lo = a, hi = b; const Ls = R.lenAt(i); for (let k = 0; k < 30; k++) { const m = (lo + hi) / 2; d(m) < Ls ? (lo = m) : (hi = m); } return hi; });
  const tF = arrive(fail, failR, f0, f1), tW = arrive(win, winR, w0, w1);
  const alts = D.alts.map((p) => A.route(p, [[0, 0], [p.length - 1, 1]], true));
  // hook doodle over the paper map
  const dood = A.route([['', -4, 40.3], ['', 2.5, 46.5], ['', 9.5, 50.8], ['', 19, 52], ['', 26, 46], ['', 18.5, 45.2], ['', 13.5, 47.4], ['', 11.5, 43.5]], [[0, 0.1], [3, 1.4], [7, 2.85]]);
  const loop2 = A.route([['', 11.5, 43.5], ['', 13.8, 41.6], ['', 16.5, 44.8], ['', 13.5, 48.3], ['', 9.8, 50.2]], [[0, T.touch - 0.35], [4, T.twice + 0.05]]);

  // ---------- camera ----------
  const FULL = { lon: 15.5, lat: 47.5, span: 4350 };
  const tc = (r, ts, k) => ts[k], pt = (p) => ({ lon: p[0], lat: p[1] });
  const cam = A.camera([
    { t: 0, lon: 11, lat: 47.5, span: 3000, tilt: 17, roll: -4 }, { t: 3.0, ...FULL, span: 4300, tilt: 14, roll: -3 }, { t: LN(2) + 0.1, ...FULL, span: 4050, tilt: 14, roll: -1.5 },
    { t: T.start + 0.3, lon: 14, lat: 49.5, span: 3500, tilt: 15, roll: 2.4 }, { t: T.watch - 0.1, lon: 13, lat: 49.8, span: 3000, tilt: 15, roll: 3.2 },
    { t: lerp(f0, f1, 0.3), lon: 20.5, lat: 48.5, span: 2350, tilt: 16, roll: 2.6 }, { t: lerp(f0, f1, 0.55), lon: 20.5, lat: 43, span: 2050, tilt: 16, roll: 0 }, { t: lerp(f0, f1, 0.8), lon: 8, lat: 44, span: 2300, tilt: 16, roll: -2.5 },
    { t: T.prt + 0.15, lon: -5.5, lat: 40.6, span: 1500, tilt: 17, roll: -3.6 }, { t: T.leave + 0.35, lon: -6.6, lat: 40.0, span: 1250, tilt: 17, roll: -4.3 },
    { t: T.end + 0.3, lon: -3.5, lat: 42.2, span: 2150, tilt: 16, roll: 0.5 }, { t: T.dnk - 0.35, lon: -3.0, lat: 42.4, span: 2000, tilt: 16, roll: 2 },
    { t: T.dead + 0.1, lon: 10.2, lat: 54.4, span: 1150, tilt: 17, roll: 3.4 }, { t: T.mco - 0.35, lon: 10.2, lat: 54.1, span: 1080, tilt: 17, roll: 4 },
    { t: T.mco + 0.65, lon: 9.3, lat: 43.0, span: 1000, tilt: 17, roll: -1.5 }, { t: T.vat + 0.45, lon: 10.8, lat: 42.4, span: 900, tilt: 17, roll: -3.2 },
    { t: T.dead + 5.1, ...FULL, lon: 12.5, lat: 46.5, span: 3900, tilt: 14, roll: 1 }, { t: T.how - 0.1, ...FULL, lon: 13, span: 4050, tilt: 14, roll: 2 },
    { t: w0 + 0.4, lon: 4, lat: 45.5, span: 2900, tilt: 15, roll: 2 }, { t: lerp(w0, w1, 0.45), lon: 16, lat: 45.5, span: 2900, tilt: 15, roll: 0 }, { t: lerp(w0, w1, 0.75), lon: 22, lat: 50, span: 3200, tilt: 15, roll: -1.5 }, { t: w1 + 0.3, ...FULL, span: 4250, tilt: 14, roll: -2.5 },
    { t: T.every9 - 0.2, ...FULL, span: 4100, tilt: 14, roll: -1 }, { t: T.prt9 + 0.35, lon: -2.5, lat: 42.5, span: 2300, tilt: 16, roll: 2.5 }, { t: T.turn + 0.9, ...FULL, span: 4350, tilt: 14, roll: 1 }, { t: END, ...FULL, span: 4000, tilt: 14, roll: -2 },
  ], END + 1);

  // ---------- colours ----------
  const F = [], E = [], LB = [];
  const hl = (c, color, t0, t1, o = {}) => { F.push({ code: c, color, seed: o.seed || C[c], t0, t1, r: REACH[c], dur: o.dur ?? 0.6, alpha: o.alpha, fo: o.fo }); E.push({ key: c, t0: t0 + 0.05, t1, glow: o.glow === null ? null : (o.glow || color), edge: '#fff', w: o.w ?? 3, lift: o.lift }); };
  const PAL = [AC.red, AC.green, AC.gold, '#2b7fd0'], order = [...NAMES].sort((a, b) => Math.hypot(C[a][0] - 5, (C[a][1] - 47) * 1.5) - Math.hypot(C[b][0] - 5, (C[b][1] - 47) * 1.5));
  order.forEach((c, i) => F.push({ code: c, color: PAL[D.col[c]], seed: C[c], t0: T.every - 0.45 + i * 0.03, t1: LN(2) - 0.05, r: REACH[c], dur: 0.7, alpha: 0.93, fo: 0.35 }));
  // "pick any country": the choice jumps around, then stops on Germany
  const PICK = ['FRA', 'SWE', 'ITA', 'ROU', 'NOR', 'ESP', 'POL', 'FIN', 'GRC', 'UKR', 'AUT'], p0 = T.pick + 0.35, pd = 0.17;
  PICK.forEach((c, i) => hl(c, AC.blue, p0 + i * pd, p0 + (i + 1) * pd - 0.02, { dur: 0.12, fo: 0.14, w: 4 }));
  ['FRA', 'POL', 'SWE', 'ITA', 'ROU', 'DEU', 'NOR', 'GRC', 'UKR', 'ESP', 'FIN', 'AUT', 'BGR', 'BLR', 'HUN', 'CZE', 'HRV'].forEach((c, i) => hl(c, [AC.red, AC.blue, AC.gold, AC.green][i % 4], T.where + i * 0.23, T.where + i * 0.23 + 0.5, { dur: 0.25, fo: 0.3, w: 3 }));
  const gT = p0 + PICK.length * pd, fEnd = T.okay + 0.1;
  // the attempt: red = now, blue = done
  fail.codes.forEach((c, i) => { const nx = i + 1 < N(fail) ? tF[i + 1] : 1e9; hl(c, i === N(fail) - 1 ? AC.red : [[0, AC.red], [nx, AC.blue]], i ? tF[i] - 0.06 : gT, c === 'PRT' ? T.dnk - 0.4 : fEnd, { dur: 0.35, w: 3, lift: 0.6 }); });
  F.push({ code: 'PRT', color: [[0, AC.red], [T.end - 0.1, AC.green]], seed: C.PRT, t0: T.okay, t1: T.dnk - 0.4, r: REACH.PRT, dur: 0.01 }); E.push({ key: 'PRT', t0: T.end - 0.1, t1: T.dnk - 0.4, glow: AC.green, w: 4 });
  hl('DNK', AC.red, T.dnk - 0.2, T.how - 0.1); hl('DEU', AC.navy, T.dead - 0.1, T.mco - 0.3, { seed: [9.5, 54.4], glow: '#3f86e0', alpha: 0.85 });
  hl('PRT', AC.red, T.five - 0.3, T.how - 0.1); hl('ITA', AC.navy, T.mco + 0.2, T.five - 0.2, { glow: '#3f86e0', alpha: 0.75, dur: 0.8 }); hl('FRA', AC.navy, T.mco - 0.2, T.five - 0.2, { seed: [7, 44], glow: '#3f86e0', alpha: 0.75, dur: 0.8 });
  // the best line
  const wEnd = T.turn - 0.05;
  win.codes.forEach((c, i) => hl(c, [[0, AC.red], [Math.max(tW[Math.min(i + 1, N(win) - 1)], tW[i] + 0.12), AC.blue]], tW[i] - 0.05, c === 'PRT' ? wEnd : wEnd, { dur: 0.3, w: 2.6, glow: null, lift: 0.4 }));
  F.push({ code: 'PRT', color: AC.red, seed: C.PRT, t0: T.prt9 - 0.15, t1: wEnd, r: REACH.PRT, dur: 0.4 }); E.push({ key: 'PRT', t0: T.prt9 - 0.1, t1: wEnd, glow: AC.red, w: 5 });

  const lab = (text, ll, t0, t1, o = {}) => LB.push({ text, lon: ll[0], lat: ll[1], t0, t1, size: 60, ...o });
  lab('Portugal', [-8.1, 39.6], T.prt - 0.05, T.okay + 0.2, { size: 58, dx: -70, dy: 100 }); lab('Spain', [-3.6, 40.3], T.spain - 0.05, T.okay, { size: 92 });
  lab('Last stop', [-8.6, 43.6], T.end - 0.05, T.dnk - 0.5, { size: 72, color: AC.yellow }); lab('Portugal', [-9.0, 35.9], T.save, T.dnk - 0.5, { size: 60 });
  lab('Denmark', [9.4, 57.75], T.dnk - 0.05, T.mco - 0.35, { size: 84 }); lab('Germany', [10.3, 52.1], T.dead, T.mco - 0.35, { size: 76 });
  lab('Monaco', [6.6, 42.85], T.mco - 0.05, T.five - 0.25, { size: 64 }); lab('San Marino', [13.0, 44.95], T.smr - 0.05, T.five - 0.25, { size: 64 }); lab('Vatican', [10.4, 41.1], T.vat - 0.05, T.five - 0.25, { size: 64 });
  lab('Portugal', [-8.1, 39.6], T.prt9 - 0.05, wEnd, { size: 80, dx: 10, dy: -215 });

  const capt = A.captions(caps), P = (ll, cs) => api.project(cs, ll[0], ll[1]), handScale = 0.70, TOP = { lon: 6, lat: 68.8 };
  const count = (ts, t) => ts.filter((x) => t >= x).length;
  function update(t, st) {
    st.params.baseBorder = 0.55; st.params.borderPx = 1.7; st.params.exposure = 1.0; st.params.vignette = 0.12; st.params.vigTB = [0.54, 0.83];
    if (t < LN(2) + 1.6) st.params.paper = { lon: 12, lat: 49, r: t < LN(2) - 0.15 ? -900 : 7200 * sm((t - LN(2) + 0.15) / 1.35) - 900, on: 1, px: 1300 };
    for (const o of F) A.flood(st, t, o);
    st.params.dim = 0.22 * Math.max(A.life(t, T.prt, T.okay, 0.4, 0.4), A.life(t, T.dnk, T.five, 0.4, 0.4), A.life(t, T.prt9 - 0.2, wEnd, 0.3, 0.3));
  }
  function drawWorld(t, ctx, cs) {
    for (const o of E) A.edge(ctx, cs, t, o);
    const S = (o) => A.stat(ctx, cs, t, { ...TOP, size: 104, ...o });
    // --- hook on paper
    const da = 1 - clamp((t - (LN(2) - 0.15)) / 0.4);
    if (da > 0) { A.tube(ctx, cs, dood.upto(t), { alpha: da, w: 22 }); if (t > T.touch - 0.35) A.tube(ctx, cs, loop2.upto(t), { alpha: da, w: 22 }); A.cross(ctx, cs, t, { lon: 5.5, lat: 48.2, t0: T.twice + 0.05, t1: LN(2) - 0.15, r: 46 }); }
    S({ num: '1', text: 'line', lon: 0, lat: 66.6, t0: T.one - 0.05, t1: LN(1) - 0.05, under: T.one + 0.45 }); S({ num: '2', text: 'rules', t0: T.rules - 0.05, t1: LN(2) - 0.1, under: T.rules + 0.35 });
    // --- the attempt
    const fa = A.life(t, f0, fEnd, 0.05, 0.35);
    if (fa > 0) { A.tube(ctx, cs, failR.upto(t), { alpha: fa, w: 20 }); A.dot(ctx, cs, t, { lon: fail.pts[0][0], lat: fail.pts[0][1], t0: gT + 0.1, t1: fEnd }); }
    { const a = A.life(t, T.end - 0.15, T.dnk - 0.4, 0.05, 0.3); if (a > 0) { const n = fail.pts.length, i0 = Math.round(n * 0.86), k = sm((t - T.end + 0.15) / 0.8); A.tube(ctx, cs, fail.pts.slice(i0, Math.max(i0 + 2, Math.round(lerp(i0, n, k)))), { alpha: a, w: 21 }); } }
    A.cross(ctx, cs, t, { dark: true, lon: C.DEU[0], lat: C.DEU[1], t0: T.fail - 0.05, t1: T.watch - 0.15, r: 74 });
    if (t > f0 && t < T.prt) hudCount = { n: count(tF, t), a: A.life(t, f0, T.here, 0.15, 0.3), of: null }; else if (t > T.five - 0.05 && t < T.oneL + 0.3) hudCount = { n: 5, a: A.life(t, T.five, T.oneL + 0.05, 0.12, 0.2), t2: 'dead ends' }; else if (t > T.twoE - 0.05 && t < w0 - 0.06) hudCount = { n: 2, a: A.life(t, T.twoE, T.how - 0.1, 0.12, 0.2), t2: 'ends' }; else if (t > w0 - 0.05 && t < wEnd + 0.4) hudCount = { n: count(tW, t), a: A.life(t, w0, wEnd, 0.15, 0.25), of: 41, big: t > w1 }; else if (t > T.where && t < T.any + 0.2) hudCount = { n: '?', a: A.life(t, T.where, T.any - 0.05, 0.15, 0.2), of: 41, big: true }; else if (t > T.n38 - 0.1) hudCount = { n: 38, a: A.life(t, T.n38 - 0.05, 1e9, 0.15), of: 41, big: true, strike: T.n38 + 0.45 }; else hudCount = null;
    A.grow2(ctx, cs, t, { line: BD['PRT|ESP'], t0: T.only, t1: T.okay }); A.prop(ctx, cs, t, { img: 'lock', lon: -9.9, lat: 41.9, h: 170, t0: T.leave - 0.1, t1: T.okay + 0.1, shakeAt: T.leave + 0.25 });
    A.ring(ctx, cs, t, { lon: -8.1, lat: 39.6, rx: 74, ry: 105, t0: T.last - 0.1, t1: T.dnk - 0.5 });
    // --- dead ends
    A.grow2(ctx, cs, t, { line: BD['DNK|DEU'], t0: T.dead + 0.05, t1: T.mco - 0.3 });
    for (const [k, t0] of [['MCO', T.mco], ['SMR', T.smr], ['VAT', T.vat]]) { A.dot(ctx, cs, t, { lon: MICRO[k][0], lat: MICRO[k][1], t0: t0 - 0.05, t1: T.how - 0.1 }); A.ring(ctx, cs, t, { lon: MICRO[k][0], lat: MICRO[k][1], rx: 52, t0, t1: T.five - 0.2 }); }
    [[[-8.1, 39.6]], [[9.3, 56.2]], [MICRO.MCO], [MICRO.SMR], [MICRO.VAT]].forEach(([p], i) => A.badge(ctx, cs, t, { n: i + 1, lon: p[0], lat: p[1], dx: [0, 0, -52, 52, 0][i], dy: [0, 0, 24, -28, 56][i], t0: T.five - 0.15 + i * 0.1, t1: T.how - 0.1, r: 34 }));
   
    // --- the best line, then other winners
    const wa = A.life(t, w0, wEnd, 0.05, 0.3);
    if (wa > 0) {
      const v0 = T.more + 0.1, vd = 0.82, k = Math.floor((t - v0) / vd), inA = t > v0 && k < alts.length, f = clamp(((t - v0) / vd) % 1);
      const col = [null, ['#23c9ff', '#8ae9ff', '#f0fdff'], ['#ff4fa3', '#ff9bcb', '#fff0f7'], ['#59e04a', '#a5f59b', '#f3fff1'], ['#f5d800', '#ffee1c', '#fff9a8']];
      if (!inA && t < v0) { A.glowLine(ctx, cs, winR.upto(t), { alpha: wa, head: t < w1 }); A.dot(ctx, cs, t, { lon: win.pts[0][0], lat: win.pts[0][1], t0: w0 - 0.05, t1: v0 }); }
      else { const i = Math.min(Math.max(k, 0), alts.length - 1), last = k >= alts.length; if (i > 0 || last) A.tube(ctx, cs, alts[last ? i : i - 1].upto(1), { w: 13, color: col[last ? i + 1 : i], alpha: last ? wa : wa * (1 - f) }); else A.glowLine(ctx, cs, win.pts, { alpha: wa * (1 - f), head: false }); if (!last) A.tube(ctx, cs, alts[i].upto(out3(f * 1.25)), { w: 13, color: col[i + 1], alpha: wa }); }
    }
    A.ring(ctx, cs, t, { lon: -8.1, lat: 39.6, rx: 105, ry: 165, t0: T.prt9 + 0.05, t1: wEnd });
    for (const l of LB) A.label(ctx, cs, t, l);
    // --- 38? no.
    // --- the hand
    let hp = null, lift = 0; const hs = handScale + 0.03 * (1 - sm(t / 0.95));   // a little bigger in the first second: the wrist stays outside the frame
    if (t < LN(2) + 0.3) { hp = P(t < T.touch - 0.35 ? dood.at(t) : loop2.at(t), cs); lift = A.life(t, T.lift - 0.05, T.touch - 0.55, 0.25, 0.25); const out = sm((t - (LN(2) - 0.25)) / 0.5); hp = [hp[0] + out * W, hp[1] + out * 200 * u]; }
    else if (t > T.watch - 0.25 && t < T.prt + 0.75) { hp = P(failR.at(t), cs); const o = 1 - sm((t - T.watch + 0.25) / 0.5), out = sm((t - T.prt - 0.15) / 0.55); hp = [hp[0] + Math.max(o, out) * W, hp[1] + o * 160 * u + out * 120 * u]; lift = Math.max(o, out, 0); }
    else if (t > T.turn + 0.2 && t < T.any + 0.4) { const o = 1 - sm((t - T.turn - 0.2) / 0.55), out = sm((t - T.any + 0.15) / 0.5), k = t - T.turn; hp = P([8 + 5.5 * Math.sin(k * 0.9), 47.5 + 2.2 * Math.sin(k * 1.5)], cs); hp = [hp[0] + Math.max(o, out) * W, hp[1]]; lift = 0.75; }
    if (hp) { A.hand(ctx, hp[0], hp[1], t, { scale: hs, tip: TIP, lift }); const gap = W - (hp[0] + (1340 * hs - 25) * u); if (gap > 0) console.error('arm end visible at', t.toFixed(2), gap.toFixed(0)); }
  }
  let hudCount = null;
  // big running counter, fixed at the top: "23 countries" / "37 / 41"
  function drawHud(t, ctx) {
    if (hudCount && hudCount.a > 0) {
      const { n, a, of, big, strike, t2: own } = hudCount, fs = big ? 150 : 128, y = 235 * u, s = String(n), t2 = own || (of ? `/ ${of}` : (n === 1 ? 'country' : 'countries'));
      ctx.save(); ctx.font = `900 ${fs * u}px Montserrat`; const w1 = ctx.measureText(s).width; ctx.font = `800 ${fs * 0.62 * u}px Franklin`; const w2 = ctx.measureText(t2).width; ctx.restore(); const g = 26 * u, x = W / 2 - (w1 + g + w2) / 2;
      A.text(ctx, s, x, y, { size: fs, font: 'Montserrat', weight: 900, color: AC.yellow, align: 'left', alpha: a }); A.text(ctx, t2, x + w1 + g, y + fs * 0.08 * u, { size: fs * 0.62, align: 'left', alpha: a });
      if (n === '?') A.text(ctx, 'Comment your score', W / 2, y + 140 * u, { size: 66, alpha: a * A.life(t, T.tell - 0.05, 1e9, 0.2) });
      if (strike && t > strike) { const k = out3((t - strike) / 0.22), hw = 330 * u; ctx.save(); ctx.translate(W / 2, y); ctx.rotate(-0.05); ctx.lineCap = 'round'; ctx.strokeStyle = '#ef1f3d'; ctx.lineWidth = 20 * u; ctx.shadowColor = 'rgba(0,0,0,.7)'; ctx.shadowBlur = 8 * u; ctx.beginPath(); ctx.moveTo(-hw, 0); ctx.lineTo(-hw + 2 * hw * k, 0); ctx.stroke(); ctx.restore(); }
      if (of && typeof n === 'number' && n === 37 && t > T.n41 - 0.1) A.text(ctx, 'countries connected by land', W / 2, y + 118 * u, { size: 40, weight: 700, alpha: a * A.life(t, T.n41 - 0.1, T.every9, 0.2, 0.3) });
    }
    capt.draw(ctx, t);
  }
  const sfx = [{ t: 0.1, s: 'pencil' }, { t: T.one, s: 'pop_soft' }, { t: T.rules, s: 'pop_soft' }, { t: T.touch - 0.3, s: 'pencil_short' }, { t: LN(2), s: 'whoosh_soft' }, ...PICK.map((_, i) => ({ t: p0 + i * pd, s: 'pop_soft', g: -7 })), { t: gT, s: 'pop_soft' }, { t: T.fail, s: 'boom_soft' },
    { t: f0, s: 'pencil' }, { t: f0 + 1.9, s: 'pencil' }, { t: f0 + 3.6, s: 'pencil_short' }, { t: T.prt - 0.3, s: 'whoosh_soft' }, { t: T.spain, s: 'pop_soft' }, { t: T.leave, s: 'boom_soft' }, { t: T.okay + 0.3, s: 'whoosh_light' }, { t: T.end, s: 'pop_soft' }, { t: T.dnk - 0.3, s: 'whoosh_soft' }, { t: T.dead, s: 'pop_soft' }, { t: T.mco - 0.3, s: 'whoosh_soft' }, { t: T.mco, s: 'pop_soft' }, { t: T.smr, s: 'pop_soft' }, { t: T.vat, s: 'pop_soft' },
    { t: T.five - 0.3, s: 'whoosh_light' }, { t: T.five, s: 'pop_soft' }, { t: T.twoE, s: 'pop_soft' }, { t: T.imp, s: 'boom_soft' }, { t: w0, s: 'whoosh_soft' }, ...tW.filter((_, i) => i % 3 === 0).map((x) => ({ t: x, s: 'pop_soft', g: -8 })), { t: w1, s: 'boom_soft' }, ...[0, 1, 2, 3].map((i) => ({ t: T.more + 0.1 + i * 0.82, s: 'whoosh_light', g: -3 })), { t: T.prt9 - 0.1, s: 'whoosh_soft' }, { t: T.turn + 0.2, s: 'whoosh_soft' }, { t: T.where, s: 'pop_soft' }, { t: T.tell, s: 'pop_soft' }, { t: T.n38, s: 'pop_soft' }, { t: T.n38 + 0.45, s: 'boom_soft' }];
  return { duration: END, camera: cam, update, drawWorld, drawHud, sfx: sfx.map((c) => ({ g: 0, ...c })), T, flat: true };
}

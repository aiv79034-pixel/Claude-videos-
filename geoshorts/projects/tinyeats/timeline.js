// TINYEATS v2 - "Imagine that every country got eaten by its smallest neighbour." Clean flat map, small flag characters:
// a bite leaves tooth marks in the border, the piece flies into the eater's mouth, the eaten land takes the eater's colour.
import { makeMunch } from '/engine/web/munch.js';
import { pose } from '/engine/web/camera.js';

export async function build(api) {
  const { S2, W, H } = api, { FlagChar, clamp, lerp, smooth } = S2; S2.SPEECH.style = 'round';
  const PR = '/projects/tinyeats/', get = async (f) => (await fetch(PR + f)).json();
  const words = await get('audio/script_words.json'), caps = await get('audio/captions.json'), lines = await get('audio/lines.json'), RT = await get('audio/reactions_timed.json');
  const SH = await get('shapes.json'), BT = await get('bites.json'), MCOL = await get('mapcolor.json'), M = makeMunch(api, { shapes: SH });
  const S = (i) => lines[i].t0, A = (i) => Math.max(lines[i].t1, ...RT.filter((r) => r.after_line === i).map((r) => r.t1)) + 0.05;
  const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
  const at = (w, after = 0) => { for (const x of words) if (x.t0 >= after - 0.02 && norm(x.w) === norm(w)) return x.t0; throw new Error('word ' + w); };
  const R = (c) => RT.find((r) => r.country === c), Q = { us: R('USA'), ie: R('Ireland'), fr: R('France'), ee: R('Estonia'), in: R('India'), kp: R('North Korea') };
  const T = { eaten: at('eaten'), two: at('two', S(1)), mex: at('Mexico', S(1)), opens: at('opens', S(1)), states: at('states', S(1)),
    bri: at('Britain', S(2)), one: at('one', S(2)), ire: at('Ireland', S(2)), long: at('long', S(2)), slurp: at('this', S(2)) + 0.3,
    fra: at('France', S(3)), mon: at('Monaco', S(3)), ctry: at('country', S(3)), cen: at('Central', S(3)), park: at('Park', S(3)),
    rus: at('Russia', S(4)), dis: at('disappears', S(4)), est: at('Estonia', S(4)),
    bhu: at('Bhutan', S(5)), ind: at("India's", S(5)), chi: at("China's", S(5)), eats: at('eats', S(5)), both: at('both', S(5)), live: at('live', S(5)),
    prob: at('problem', S(6)), needs: at('needs', S(6)), and: at('And', S(6)), kor: at('North', S(6)) };
  const END = Q.kp.t1 + 1.25;
  const IMG = {}; for (const c of ['us', 'mx', 'ca', 'de', 'lu', 'fr', 'pl', 'gb', 'ie', 'mc', 'ru', 'ee', 'bt', 'in', 'cn', 'kp']) IMG[c] = await api.image(`/assets/flags/${c}.png`);
  const PAL = ['#c49a2c', '#5673ad', '#4f9450', '#b9573b', '#8063a6', '#7fa9cc', '#d0903f'], COL = { USA: '#5673ad', MEX: '#4f9450', CAN: '#b9573b', DEU: '#c49a2c', LUX: '#3fa3b5', FRA: '#5673ad', BEL: '#d0903f', NLD: '#b9573b', POL: '#b9573b', CZE: '#7fa9cc', AUT: '#8063a6', CHE: '#b9573b', ITA: '#4f9450', DNK: '#8063a6', ESP: '#b9573b', GBR: '#8063a6', GRL: '#c9d6de', IRL: '#4f9450', MCO: '#c4504f', RUS: '#8063a6', EST: '#3fa3b5', IND: '#4f9450', CHN: '#b9573b', BTN: '#d0903f', PRK: '#c4504f', NPL: '#7fa9cc', BGD: '#5673ad', KAZ: '#c49a2c', MNG: '#7fa9cc', KOR: '#5673ad', MMR: '#c49a2c', PAK: '#5673ad', FIN: '#c49a2c', LVA: '#c49a2c', LTU: '#4f9450', UKR: '#4f9450', BLR: '#d0903f', JPN: '#4f9450' };
  const colorOf = (c) => COL[c] || PAL[(MCOL[c] || 1) - 1], CODES = Object.keys(api.manifest.registry.countries).filter((c) => c !== 'ATA');
  const P = (cam, lo, la) => api.project(cam, lo, la), mj = M.minjerk;

  // Central Park next to Monaco: same span in both cities, so the two shapes are at true relative size
  const NY = { lon: -73.9656, lat: 40.7826 }, PK = { lon: 7.4535, lat: 43.7300 }, MC = { lon: 7.4365, lat: 43.7345, span: 7.4 };
  const PKL = T.cen - 0.05, OUTF = T.park + 1.05, GULP = OUTF + 1.25;
  const cam = api.camera([
    { t: 0, lon: 12, lat: 34, globe: 0.46 },
    { from: 0.25, t: 1.15, lon: 9.2, lat: 50.4, span: 1180, ease: 'dive', drift: { zoom: 2.2 } },
    { from: lines[0].t1 + 0.7, t: S(1) + 0.75, lon: -98, lat: 38.5, span: 4900, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 1.6 } },
    { from: T.mex - 0.2, t: T.opens, lon: -100, lat: 33, span: 4100, ease: 'soft', path: 'direct', drift: { zoom: 1.0 } },
    { from: T.opens + 0.45, t: T.states + 0.5, lon: -97, lat: 37, span: 4800, ease: 'soft', path: 'direct', drift: { zoom: 1.6 } },
    { from: A(1), t: T.bri + 0.55, lon: -4.4, lat: 54.4, span: 1380, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 1.6 } },
    { from: A(2), t: T.fra + 0.3, lon: 3.2, lat: 46.6, span: 1500, ease: 'soft', path: 'direct', drift: { zoom: 1.2 } },
    { from: T.mon - 0.5, t: T.mon + 0.4, lon: 7.428, lat: 43.7375, span: 6.0, ease: 'dive', drift: { zoom: 1.5 } },
    { from: T.ctry + 0.1, t: T.cen + 0.15, lon: MC.lon, lat: MC.lat, span: MC.span, ease: 'soft', path: 'direct', drift: { zoom: 1.6 } },
    { from: OUTF, t: OUTF + 0.8, lon: 3.6, lat: 46.2, span: 1600, ease: 'dive', drift: { zoom: 1.2 } },
    { from: A(3), t: T.rus + 0.6, lon: 92, lat: 60, span: 8600, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 1.4 } },
    { from: A(4), t: T.bhu + 0.25, lon: 90.4, lat: 27.2, span: 1150, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 2 } },
    { from: T.ind - 0.35, t: T.ind + 0.55, lon: 85, lat: 24, span: 3900, ease: 'soft', path: 'direct', drift: { zoom: 1 } },
    { from: T.chi - 0.35, t: T.chi + 0.6, lon: 98.5, lat: 29, span: 5900, ease: 'soft', path: 'direct', drift: { zoom: 1.2 } },
    { from: T.and - 0.25, t: T.kor + 0.3, lon: 121.5, lat: 40, span: 2700, ease: 'soft', path: 'direct', drift: { zoom: 2.4 } },
  ]);

  // ---------------- one eater: a small flag that hops from bite to bite ----------------
  // o: {own, victims, img, t0 (appears), home [lon, lat], bites: [t...], size [from, to], rest [lon, lat], t1, last}
  async function eater(o) {
    const B = BT[o.own], LD = []; for (const b of B) { const L = []; for (const p of b.parts) L.push(await M.land(p.c, colorOf(o.recolor || p.c), 0.78, { sub: p.rings, max: 700, cap: 0.4 })); LD.push(L); }
    const n = B.length, bt = o.bites, gap = n > 1 ? bt[1] - bt[0] : 1, eat = Math.min(0.44, gap * 0.62), ch = new FlagChar({ img: o.img, seed: 3 + n, size: o.size[0], t0: o.t0, t1: o.t1 ?? 1e9, lon: null, anchor: [0, 0], mouthScale: 2.1, talk: [], expr: [[0, 'happy'], [bt[0] - 0.55, 'smug'], ...bt.map((t) => [t - 0.2, 'chomp']), [bt[n - 1] + 0.7, o.after || 'celebrating'], ...(o.mood || [])].flat(0) });
    const stop = (i) => (i < 0 ? o.home : [lerp(B[i].lon, (i ? B[i - 1].lon : o.home[0]), i > 2 ? 0.8 : 0.5), lerp(B[i].lat, (i ? B[i - 1].lat : o.home[1]), i > 2 ? 0.8 : 0.5)]);
    const posAt = (t, c) => { let i = 0; while (i < n && t >= bt[i]) i++; let a = stop(i - 1), b = i < n ? stop(i) : o.rest, ta = i ? bt[i - 1] + Math.min(eat * 0.9, gap * 0.4) : bt[0] - 0.42, tb = i < n ? bt[i] : bt[n - 1] + 0.75; if (i === 0) ta = bt[0] - 0.42; if (i === n) ta = bt[n - 1] + eat;
      const e = mj((t - ta) / (tb - ta)), p = P(c, ...a), q = P(c, ...b); return [lerp(p[0], q[0], e), lerp(p[1], q[1], e) - Math.sin(Math.PI * e) * 0.035 * H]; };
    const sizeAt = (t) => { let k = 0; bt.forEach((b) => (k += smooth((t - b - eat) / 0.18))); return lerp(o.size[0], o.size[1], k / n); };
    return { ch, bt, bites: (t) => B.map((b, i) => ({ lon: b.lon, lat: b.lat, km: t < bt[i] ? 0 : b.km * (1 + 0.05 * Math.sin(clamp((t - bt[i]) / 0.24) * Math.PI)) * smooth((t - bt[i]) / 0.07) })), end: bt[n - 1] + 0.1, posAt,
      draw(ctx, t, c) {
        if (t < o.t0 || t > (o.t1 ?? 1e9) + 0.3) return; const p = posAt(t, c), sz = sizeAt(t), fh = sz * W / 1.5, mouth = [p[0], p[1] + fh * 0.24];
        const chew = bt.some((b) => t > b + eat * 0.6 && t < b + eat + 0.12) ? 0.05 * Math.sin(t * 50) : 0; ch.size = sz * (1 + chew); ch.anchor = [p[0] / W, p[1] / H]; ch.draw(ctx, t, c);
        for (let i = 0; i < n; i++) { const x = (t - bt[i]) / eat; if (x < 0 || x >= 1 || !LD[i].length) continue; const m = P(c, B[i].lon, B[i].lat), e = mj((x - 0.12) / 0.88), z = (1 + 0.1 * Math.sin(Math.PI * Math.min(1, x * 3))) * (1 - 0.94 * smooth((x - 0.1) / 0.62)), k = 0.5 * Math.sin(Math.PI * x) * (i % 2 ? 1 : -1) * 0.5;
          for (const L of LD[i]) M.piece(ctx, L, (ll) => { const q = P(c, ...ll), a = (q[0] - m[0]) * z, b = (q[1] - m[1]) * z; return [lerp(m[0], mouth[0], e) + a * Math.cos(k) - b * Math.sin(k), lerp(m[1], mouth[1], e) + a * Math.sin(k) + b * Math.cos(k) - Math.sin(Math.PI * x) * 0.03 * H]; }, { n: 10, shadow: 0.55 * Math.sin(Math.PI * x), line: 3 }); }
        for (let i = 0; i < n; i++) M.crumbs(ctx, t, { t0: bt[i] + eat - 0.03, x: mouth[0], y: mouth[1], color: colorOf(B[i].parts[0].c), n: 9, seed: 11 + i, size: 0.5 });
      } };
  }
  const k0 = T.opens + 0.35, k1 = T.states + 0.45;
  const lux = await eater({ own: 'LUX', img: IMG.lu, t0: 0.95, t1: lines[0].t1 + 0.65, home: [6.1, 49.75], rest: [10.4, 51], bites: [T.eaten + 0.1, T.eaten + 0.78], size: [0.115, 0.19] });
  const mex = await eater({ own: 'MEX', img: IMG.mx, t0: T.mex - 0.05, home: [-102.5, 24.2], rest: [-98, 37.6], bites: BT.MEX.map((b, i) => lerp(k0, k1, i / 3)), size: [0.17, 0.25], t1: A(1) + 0.05 });

  const est = await eater({ own: 'EST', img: IMG.ee, t0: T.rus + 0.75, home: [26, 58.8], rest: [92, 62], bites: BT.EST.map((b, i) => lerp(T.dis + 0.05, T.est + 1.2, i / 4)), size: [0.14, 0.29], t1: A(4) + 0.05 });
  const bhu = await eater({ own: 'BTN', img: IMG.bt, t0: T.bhu - 0.1, home: [90.4, 27.45], rest: [98, 34], bites: BT.BTN.map((b, i) => lerp(T.eats + 0.05, T.live + 0.1, i / 4)), size: [0.15, 0.27], t1: END, mood: [[T.prob - 0.1, 'confused'], [T.needs, 'nervous'], [T.kor, 'shocked']] });
  const kor = await eater({ own: 'PRK', img: IMG.kp, t0: T.kor - 0.1, home: [127.2, 40.3], rest: [126, 43.2], bites: [Q.kp.t1 + 0.3], size: [0.2, 0.26], t1: END + 1, after: 'smug', recolor: 'BTN' });
  let sd = 1; const fc = (o) => new FlagChar({ seed: sd++, size: 0.17, ...o }), chars = [
    fc({ img: IMG.de, lon: 10.8, lat: 51.5, size: 0.16, t0: 0.85, t1: lux.bt[1] - 0.05, expr: [[0, 'happy'], [T.eaten - 0.05, 'shocked']] }),
    fc({ img: IMG.fr, lon: 4.6, lat: 47.6, size: 0.12, t0: 1.05, t1: S(1) - 0.1, expr: [[0, 'happy'], [T.eaten + 0.2, 'shocked']] }),
    fc({ img: IMG.pl, lon: 16.8, lat: 52.2, size: 0.12, t0: 1.15, t1: S(1) - 0.1, expr: [[0, 'happy'], [T.eaten + 0.3, 'nervous']] }),
    fc({ img: IMG.ca, lon: -104, lat: 54.5, size: 0.15, t0: T.two - 0.05, t1: A(1) + 0.05, expr: [[0, 'happy'], [T.mex, 'smug'], [k0, 'shocked'], [Q.us.t0 - 0.3, 'nervous']] }),
    fc({ img: IMG.gb, lon: -1.7, lat: 53.0, size: 0.19, t0: T.bri + 0.15, t1: T.slurp + 0.05, expr: [[0, 'smug'], [T.ire + 0.3, 'nervous'], [T.long + 0.15, 'shocked']] }),
    fc({ img: IMG.fr, lon: 2.4, lat: 46.9, size: 0.22, t0: T.fra, t1: T.mon - 0.1, expr: [[0, 'smug'], [T.mon - 0.4, 'confused']] }),
    fc({ img: IMG.mc, lon: 7.4215, lat: 43.7462, size: 0.17, t0: T.mon + 0.25, t1: T.ctry + 0.35, expr: [[0, 'happy'], [T.ctry, 'smug']] }),
    fc({ img: IMG.fr, lon: 1.6, lat: 47.3, size: 0.2, t0: OUTF + 0.45, t1: GULP + 0.02, expr: [[0, 'confused'], [GULP - 0.35, 'shocked']] }),
    fc({ img: IMG.ru, lon: 96, lat: 63, size: 0.24, t0: T.rus + 0.25, t1: est.bt[2] - 0.05, expr: [[0, 'smug'], [T.dis - 0.1, 'shocked']] }),
    fc({ img: IMG.cn, lon: 105, lat: 35, size: 0.2, t0: T.chi + 0.1, t1: bhu.bt[3] - 0.05, expr: [[0, 'smug'], [T.eats, 'shocked']] }),
  ];
  // Ireland slurps Britain like a noodle; Monaco swallows France in one piece
  const LGB = await M.land('GBR', colorOf('GBR'), 0.78, { cap: 0.4 }), LFR = await M.land('FRA', colorOf('FRA'), 0.78, { cap: 0.4 }), LPK = await M.land('CPARK', '#5fae4a', 0.2);
  const SL = 1.25, slurp = (t) => { const x = clamp((t - T.slurp) / SL); return x * x * (1.4 - 0.4 * x); };
  const ire = fc({ img: IMG.ie, lon: null, anchor: [0, 0], size: 0.17, t0: T.ire - 0.05, t1: A(2) + 0.05, mouthScale: 2.1, talk: [[Q.ie.t0, Q.ie.t1]], expr: [[0, 'happy'], [T.long, 'smug'], [T.slurp - 0.3, 'chomp'], [T.slurp + SL + 0.12, 'smug']] });
  const ireAt = (t, c) => { const g = mj((t - T.slurp - SL - 0.05) / 0.5), a = P(c, -8, 53.2), b = P(c, -2.4, 53.6); ire.size = lerp(0.17, 0.24, smooth((t - T.slurp - 0.2) / SL)); return [lerp(a[0], b[0], g), lerp(a[1], b[1], g) - Math.sin(Math.PI * g) * 0.04 * H]; };
  const mon = fc({ img: IMG.mc, lon: null, anchor: [0, 0], size: 0.13, t0: OUTF + 0.5, t1: A(3) + 0.05, mouthScale: 2.1, expr: [[0, 'smug'], [GULP - 0.2, 'chomp'], [GULP + 0.85, 'celebrating']] });
  const monAt = (t, c) => { const g = mj((t - GULP - 0.62) / 0.45), a = P(c, 7.3, 43.75), b = P(c, 2.6, 46.6); mon.size = lerp(0.13, 0.25, smooth((t - GULP - 0.45) / 0.25)); return [lerp(a[0], b[0], g), lerp(a[1], b[1], g) - Math.sin(Math.PI * g) * 0.04 * H]; };
  const fra2 = fc({ img: IMG.fr, lon: -1.6, lat: 48.6, size: 0.13, t0: GULP + 0.95, t1: A(3) + 0.05, expr: [[0, 'shocked'], [Q.fr.t1 - 0.1, 'annoyed']], talk: [[Q.fr.t0, Q.fr.t1]] });
  const ind = fc({ img: IMG.in, lon: null, anchor: [0, 0], size: 0.19, t0: T.ind + 0.1, t1: T.and + 0.1, expr: [[0, 'happy'], [T.eats - 0.1, 'shocked'], [bhu.bt[2], 'nervous'], [Q.in.t0 - 0.2, 'sad']], talk: [[Q.in.t0, Q.in.t1]] });
  const indAt = (t, c) => { const g = mj((t - bhu.bt[0] + 0.25) / 0.45), a = P(c, 78.5, 22), b = P(c, 77.3, 12.5); ind.size = lerp(0.19, 0.14, g); return [Math.max(0.1 * W, lerp(a[0], b[0], g)), lerp(a[1], b[1], g)]; };

  const usa = fc({ img: IMG.us, lon: null, anchor: [0, 0], size: 0.19, t0: S(1) + 0.4, t1: A(1) + 0.05, expr: [[0, 'smug'], [T.mex + 0.3, 'confused'], [T.opens, 'shocked'], [k1, 'nervous']], talk: [[Q.us.t0, Q.us.t1]] });
  const usaAt = (t, c) => { const g = mj((t - mex.bt[2] + 0.5) / 0.5), a = P(c, -96, 40.8), b = P(c, -76.5, 42); usa.size = lerp(0.19, 0.13, g); return [lerp(a[0], b[0], g), lerp(a[1], b[1], g) - Math.sin(Math.PI * g) * 0.03 * H]; };

  function update(t, st) {
    const far = smooth((Math.log(cam.at(t).span) - Math.log(60)) / Math.log(8)); st.params.baseBorder = 0.75 * far;   // cities: real satellite picture, no flat colours
    st.params.borderPx = 2.0; st.params.exposure = 1.0; st.params.tintMax = 0.4;
    const k = smooth((t - 0.3) / 0.5); for (const c of CODES) st.fill(c, colorOf(c), 0.78 * k * far);
    const pulse = (c, t0) => { const a = smooth((t - t0) / 0.1) * (1 - smooth((t - t0 - 0.12) / 0.35)); if (a > 0) st.flash(c, 0.8 * a); };
    pulse('LUX', 0.95); pulse('USA', S(1) + 0.4); pulse('CAN', T.two - 0.05); pulse('MEX', T.mex - 0.05); pulse('GBR', T.bri + 0.1); pulse('IRL', T.ire - 0.05); pulse('FRA', T.fra); pulse('RUS', T.rus + 0.2); pulse('EST', T.rus + 0.75); pulse('BTN', T.bhu - 0.1); pulse('IND', T.ind); pulse('CHN', T.chi); pulse('PRK', T.kor - 0.1);
    if (t > T.mon - 0.4 && t < OUTF + 0.3) { const a = 1 - far; st.fill('MCO_GB', COL.MCO, 0.62 * a).border('MCO_GB', a); }
    const all = (vs, own) => { for (const v of vs) { st.fill(v, colorOf(own), 0.78 * far); st.owner(v, own); } };
    const eat = (e, vs, own) => { if (t < e.bt[0]) return; if (t > e.end) all(vs, own); else { st.params.bites = e.bites(t); for (const v of vs) st.bitten(v, colorOf(own)); st.bitten(own, colorOf(own), 0.78, 1, 0); } };
    if (t < S(1) - 0.05) eat(lux, ['DEU'], 'LUX'); else if (t < A(1) + 0.55) eat(mex, ['USA'], 'MEX');
    else if (t < A(2) + 0.35) { if (t > T.slurp) all(['GBR'], 'IRL'); }
    else if (t < A(3) + 0.55) { if (t > GULP) all(['FRA'], 'MCO'); }
    else if (t < A(4) + 0.55) eat(est, ['RUS'], 'EST');
    else { eat(bhu, ['IND', 'CHN'], 'BTN'); if (t > kor.bt[0]) { st.params.bites = kor.bites(t); for (const v of ['CHN', 'PRK']) st.bitten(v, COL.PRK, 0.78, 1, v === 'CHN' ? 1 : 0); } }
  }
  function name(ctx, camera, t, o) {
    if (t < o.t0 || t > o.t1 + 0.2) return; const p = o.xy ? [...o.xy, true] : api.project(camera, o.ll[0], o.ll[1]); if (!p[2]) return;
    const fs = (o.size || 0.036) * H, coral = o.coral, n = o.pop ? o.text.length : Math.ceil(clamp((t - o.t0) / 0.4) * o.text.length), pop = o.pop ? 1 + 0.35 * (1 - clamp((t - o.t0) / 0.2)) ** 2 : 1;
    ctx.save(); ctx.font = `${fs}px Archivo`; ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round'; ctx.letterSpacing = `${fs * 0.03}px`;
    const sx = 1.1, w = ctx.measureText(o.text).width * sx, fit = Math.min(1, 0.9 * W / w), hw = w * fit / 2;
    const x = clamp(p[0] + (o.dx || 0) * W, hw + 0.04 * W, 0.96 * W - hw), y = p[1] + (o.dy || 0) * H, s = o.text.slice(0, n);
    ctx.globalAlpha = clamp((t - o.t0) / 0.06) * (1 - clamp((t - o.t1) / 0.2)); ctx.translate(x, y); ctx.rotate((o.rz ?? -1.5) * Math.PI / 180); ctx.scale(sx * fit * pop, fit * pop);
    const x0 = -w / sx / 2, D = Math.round(fs * (coral ? 0.15 : 0.09));
    ctx.shadowColor = 'rgba(0,0,0,0.55)'; ctx.shadowBlur = fs * 0.22; ctx.shadowOffsetY = fs * 0.08; ctx.fillStyle = coral ? '#7c1f1b' : '#3a3f45'; ctx.fillText(s, x0 + D * 0.3, D); ctx.shadowColor = 'transparent';
    for (let i = D; i > 0; i--) ctx.fillText(s, x0 + i * 0.3, i);
    const g = ctx.createLinearGradient(0, -fs * 0.4, 0, fs * 0.4); g.addColorStop(0, coral ? '#ff9c88' : '#ffffff'); g.addColorStop(1, coral ? '#e85a48' : '#e6e9ec'); ctx.fillStyle = g; ctx.fillText(s, x0, 0); ctx.restore();
  }
  const NAMES = [
    { text: 'AMERICA', ll: [-98, 39], dy: 0.085, t0: S(1) + 0.45, t1: T.mex - 0.3, size: 0.04 },
    { text: 'MEXICO', ll: [-102.5, 24], dy: 0.068, t0: T.mex, t1: k0 - 0.2, size: 0.036 },
    { text: 'MEXICO', ll: [-98, 37.6], dy: 0.105, t0: k1 + 0.45, t1: A(1), size: 0.056, pop: 1 },
    { text: 'BRITAIN', ll: [-1.8, 53], dy: 0.075, t0: T.bri + 0.2, t1: T.ire - 0.1, size: 0.036 },
    { text: 'IRELAND', ll: [-8, 53.2], dy: 0.072, t0: T.ire, t1: T.slurp - 0.1, size: 0.034 },
    { text: 'IRELAND', ll: [-2.4, 53.6], dy: 0.1, t0: T.slurp + SL + 0.3, t1: A(2), size: 0.05, pop: 1 },
    { text: 'FRANCE', ll: [2.4, 46.9], dy: 0.085, t0: T.fra + 0.05, t1: T.mon - 0.35, size: 0.042 },
    { text: 'MONACO', ll: [7.4245, 43.7375], dy: 0.14, t0: T.mon + 0.2, t1: T.ctry + 0.2, size: 0.046 },
    { text: 'MONACO', ll: [7.4245, 43.7375], dy: -0.165, t0: T.cen - 0.3, t1: OUTF, size: 0.03 },
    { text: '2 KM\u00b2', ll: [7.4245, 43.7375], dy: -0.128, t0: T.park + 0.3, t1: OUTF, size: 0.034, coral: 1, pop: 1 },
    { text: 'CENTRAL PARK', ll: [PK.lon, PK.lat], dx: 0.02, dy: 0.185, t0: T.cen, t1: OUTF, size: 0.03 },
    { text: '3.4 KM\u00b2', ll: [PK.lon, PK.lat], dx: 0.02, dy: 0.222, t0: T.park + 0.45, t1: OUTF, size: 0.034, coral: 1, pop: 1 },
    { text: 'MONACO', ll: [2.6, 46.6], dy: 0.1, t0: GULP + 0.95, t1: A(3), size: 0.05, pop: 1 },
    { text: 'RUSSIA', ll: [96, 63], dy: 0.09, t0: T.rus + 0.35, t1: T.dis - 0.1, size: 0.046 },
    { text: 'ESTONIA', ll: [92, 62], dy: 0.105, t0: T.est + 1.65, t1: A(4), size: 0.05, pop: 1 },
    { text: 'BHUTAN', ll: [90.4, 27.4], dy: 0.085, t0: T.bhu, t1: T.ind - 0.3, size: 0.044 },
    { text: 'INDIA', ll: [78.5, 22], dy: 0.07, t0: T.ind + 0.15, t1: T.chi - 0.3, size: 0.036 },
    { text: 'CHINA', ll: [105, 35], dy: 0.072, t0: T.chi + 0.15, t1: T.eats - 0.1, size: 0.036 },
    { text: 'BHUTAN', ll: [98, 34], dy: 0.1, t0: T.live + 0.95, t1: Q.in.t0 - 0.15, size: 0.052, pop: 1 },
    { text: 'NORTH KOREA', ll: [127.2, 40.3], dy: 0.085, t0: T.kor, t1: Q.kp.t0 - 0.1, size: 0.034 },
  ];
  // Central Park just shows up beside Monaco (no trip to New York): real ground, true relative size, small pop
  const dst = (ll) => [PK.lon + (ll[0] - NY.lon) * Math.cos(NY.lat * Math.PI / 180) / Math.cos(PK.lat * Math.PI / 180), PK.lat + ll[1] - NY.lat];
  const parkAt = (t, c) => { const x = clamp((t - PKL) / 0.38), z = smooth(x / 0.7) * (1 + 0.1 * Math.sin(Math.PI * clamp((x - 0.35) / 0.65))), m = P(c, PK.lon, PK.lat); return { up: 0.35, map: (ll) => { const p = P(c, ...dst(ll)); return [m[0] + (p[0] - m[0]) * z, m[1] + (p[1] - m[1]) * z]; } }; };
  const place = (ch, p) => { ch.anchor = [p[0] / W, p[1] / H]; };
  const say = (ctx, t, q, p, size, t1) => { if (t > q.t0 && t < t1) S2.drawSpeech(ctx, q.text, p[0], p[1] - size * W / 1.5 * 0.68, W * 0.125, t - q.t0, t1 - t, W); };
  function drawWorld(t, ctx, c) {
    if (t > T.slurp && t < T.slurp + SL) { const p = ireAt(t, c), m = [p[0] + 0.01 * W, p[1] + ire.size * W * 0.16]; M.piece(ctx, LGB, M.noodle(c, t, m, LGB, slurp(t)), { n: 26, shadow: 0.35, line: 1.6 }); }
    for (const k of chars) k.draw(ctx, t, c);
    lux.draw(ctx, t, c);
    if (t >= usa.t0 && t < A(1) + 0.4) { const p = usaAt(t, c); place(usa, p); if (t < k1) usa.draw(ctx, t, c); mex.draw(ctx, t, c); if (t >= k1) usa.draw(ctx, t, c); say(ctx, t, Q.us, p, usa.size, A(1) + 0.1); }
    if (t >= ire.t0 && t < A(2) + 0.4) { const p = ireAt(t, c); place(ire, p); ire.draw(ctx, t, c); for (let i = 0; i < 5; i++) M.crumbs(ctx, t, { t0: T.slurp + 0.2 + i * 0.22, x: p[0], y: p[1] + ire.size * W * 0.16, color: colorOf('GBR'), n: 5, seed: 60 + i, size: 0.45 }); say(ctx, t, Q.ie, p, ire.size, A(2) + 0.1); }
    if (t > PKL && t < OUTF + 0.45) { const p = parkAt(t, c); M.piece(ctx, LPK, p.map, { shadow: p.up, n: 8, line: 4 }); }
    if (t >= mon.t0 && t < A(3) + 0.4) { const p = monAt(t, c); place(mon, p); mon.draw(ctx, t, c); const x = (t - GULP) / 0.62, m = P(c, ...LFR.center), mo = [p[0], p[1] + mon.size * W * 0.16];
      if (x > 0 && x < 1) { const e = mj((x - 0.25) / 0.75), z = (1 + 0.12 * Math.sin(Math.PI * Math.min(1, x * 3))) * (1 - 0.95 * smooth((x - 0.25) / 0.65)), k = 0.35 * e; M.piece(ctx, LFR, (ll) => { const q = P(c, ...ll), a = (q[0] - m[0]) * z, b = (q[1] - m[1]) * z; return [lerp(m[0], mo[0], e) + a * Math.cos(k) - b * Math.sin(k), lerp(m[1], mo[1], e) + a * Math.sin(k) + b * Math.cos(k) - 0.03 * H * Math.sin(Math.PI * x)]; }, { n: 12, shadow: 0.7 * Math.sin(Math.PI * x), line: 3 }); }
      M.crumbs(ctx, t, { t0: GULP + 0.58, x: mo[0], y: mo[1], color: colorOf('FRA'), n: 16, seed: 71, size: 0.6 }); fra2.draw(ctx, t, c); if (t > Q.fr.t0) say(ctx, t, Q.fr, P(c, fra2.lon, fra2.lat), fra2.size, A(3) + 0.1); }
    est.draw(ctx, t, c); if (t > Q.ee.t0 - 0.1 && t < A(4) + 0.1) say(ctx, t, Q.ee, est.posAt(t, c), 0.29, A(4) + 0.1);
    if (t >= ind.t0 && t < ind.t1 + 0.4) { const p = indAt(t, c); place(ind, p); if (t < bhu.bt[0]) ind.draw(ctx, t, c); bhu.draw(ctx, t, c); if (t >= bhu.bt[0]) ind.draw(ctx, t, c); say(ctx, t, Q.in, p, ind.size, A(5) + 0.1); } else bhu.draw(ctx, t, c);
    kor.draw(ctx, t, c); say(ctx, t, Q.kp, kor.posAt(t, c), 0.2, kor.bt[0] - 0.02);
    for (const n of NAMES) name(ctx, c, t, n);
    if (t > T.both && t < A(5)) { const v = 2.8 * smooth((t - T.both) / (T.live + 0.3 - T.both)); name(ctx, c, t, { text: v.toFixed(1) + ' BILLION', xy: [W / 2, H * 0.125], t0: T.both, t1: A(5) - 0.2, size: 0.048, coral: 1, pop: 1, rz: 0 }); name(ctx, c, t, { text: 'PEOPLE IN BHUTAN', xy: [W / 2, H * 0.168], t0: T.both + 0.1, t1: A(5) - 0.2, size: 0.025, rz: 0 }); }
  }
  function drawHud(t, ctx) {
    const c = caps.find((k) => t >= k.t0 && t < k.t1); if (!c) return; const fs = 0.0235 * H;
    ctx.save(); ctx.globalAlpha = clamp((t - c.t0) / 0.1); ctx.font = `700 ${fs}px Roboto`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    ctx.shadowColor = 'rgba(0,0,0,0.7)'; ctx.shadowBlur = fs * 0.2; ctx.lineWidth = fs * 0.12; ctx.strokeStyle = 'rgba(0,0,0,0.55)'; ctx.strokeText(c.text, W / 2, 0.803 * H); ctx.fillStyle = '#fff'; ctx.fillText(c.text, W / 2, 0.803 * H); ctx.restore();
  }


  const q = (t, s, g) => ({ t, s, g });
  const sfx = [q(0.3, 'whoosh_soft', -13), ...[...lux.bt, ...mex.bt, ...est.bt, ...bhu.bt, ...kor.bt].map((t, i) => q(t, i % 2 ? 'crunch_b' : 'crunch_a', -9)), q(lux.bt[1] + 0.4, 'gulp', -11), q(k1 + 0.42, 'gulp', -9), q(est.bt[4] + 0.42, 'gulp', -9), q(bhu.bt[4] + 0.42, 'gulp', -9),
    q(T.slurp, 'slurp', -7), q(T.slurp + SL, 'gulp', -9), q(T.mon - 0.3, 'whoosh_soft', -13), q(PKL + 0.05, 'pop_soft', -11), q(T.park + 0.3, 'pop_soft', -14), q(T.park + 0.45, 'pop_soft', -14), q(OUTF, 'whoosh_light', -14), q(GULP, 'crunch_big', -7), q(GULP + 0.6, 'gulp', -9),
    ...[S(1) - 0.35, A(1), A(2), A(3), A(4), T.and].map((t) => q(t, 'whoosh_light', -14))];
  window.GS_MOTION = () => { const o = {}, pc = (t) => pose(cam.at(t), W, H); 
    for (const [k, f, a, b] of [['mex', mex.posAt, k0 - 0.6, A(1)], ['ire', ireAt, T.ire + 0.4, A(2)], ['mon', monAt, OUTF + 0.9, A(3)], ['est', est.posAt, T.dis - 0.4, A(4)], ['bhu', bhu.posAt, T.eats - 0.5, A(5)]]) { o[k] = []; for (let t = a; t < b; t += 1 / 30) o[k].push([t, ...f(t, pc(t)).slice(0, 2)]); } return o; };
  return { duration: END, camera: cam, sfx, T: { ...T, OUTF, GULP, PKL, mexb: mex.bt, estb: est.bt, bhub: bhu.bt, END }, update, drawWorld, drawHud };
}

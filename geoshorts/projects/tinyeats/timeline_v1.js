// TINYEATS - "Imagine that every country got eaten by its smallest neighbour." Own engine, own script; look as moveaway.
// The eaters are flags with jaws (engine/web/munch.js); eaten ground is really gone (shader sea) until the eater swells over it.
import { makeFlow } from '/engine/web/flow.js';
import { makeMunch } from '/engine/web/munch.js';
import { pose } from '/engine/web/camera.js';

export async function build(api) {
  const { S2, W, H } = api, { FlagChar, clamp, lerp, smooth } = S2; S2.SPEECH.style = 'round';
  const PR = '/projects/tinyeats/', get = async (f) => (await fetch(PR + f)).json();
  const words = await get('audio/script_words.json'), caps = await get('audio/captions.json'), lines = await get('audio/lines.json'), RT = await get('audio/reactions_timed.json');
  const SH = await get('shapes.json'), F = makeFlow(api, { shapes: SH }), M = makeMunch(api, { shapes: SH });
  const S = (i) => lines[i].t0, A = (i) => Math.max(lines[i].t1, ...RT.filter((r) => r.after_line === i).map((r) => r.t1)) + 0.05;
  const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
  const at = (w, after = 0) => { for (const x of words) if (x.t0 >= after - 0.02 && norm(x.w) === norm(w)) return x.t0; throw new Error('word ' + w); };
  const R = (c) => RT.find((r) => r.country === c), Q = { us: R('USA'), ie: R('Ireland'), fr: R('France'), ee: R('Estonia'), in: R('India'), kp: R('North Korea') };
  const T = { eaten: at('eaten'), two: at('two', S(1)), mex: at('Mexico', S(1)), opens: at('opens', S(1)), swal: at('swallows', S(1)), states: at('states', S(1)),
    bri: at('Britain', S(2)), one: at('one', S(2)), ire: at('Ireland', S(2)), long: at('long', S(2)), slurp: at('this', S(2)) + 0.35,
    fra: at('France', S(3)), mon: at('Monaco', S(3)), ctry: at('country', S(3)), cen: at('Central', S(3)), park: at('Park', S(3)),
    rus: at('Russia', S(4)), big: at('biggest', S(4)), dis: at('disappears', S(4)), est: at('Estonia', S(4)),
    bhu: at('Bhutan', S(5)), ind: at("India's", S(5)), chi: at("China's", S(5)), eats: at('eats', S(5)), both: at('both', S(5)), third: at('third', S(5)), live: at('live', S(5)),
    prob: at('problem', S(6)), needs: at('needs', S(6)), and: at('And', S(6)), kor: at('North', S(6)) };
  const END = Q.kp.t1 + 0.95;
  const IMG = {}; for (const c of ['us', 'mx', 'ca', 'gb', 'ie', 'fr', 'mc', 'ru', 'ee', 'bt', 'in', 'cn', 'kp', 'de', 'lu']) IMG[c] = await api.image(`/assets/flags/${c}.png`);
  const FL = await api.flags(['mx', 'ie', 'mc', 'ee', 'bt', 'lu', 'kp']);
  const COL = { USA: '#4a78c2', MEX: '#3f9e5c', CAN: '#c9484f', GBR: '#c8553d', IRL: '#3f9e5c', FRA: '#5b74c9', RUS: '#c8553d', EST: '#3f7fc4', BTN: '#e08a2c', IND: '#e0902c', CHN: '#c9484f', PRK: '#c9484f', DEU: '#c9a227', LUX: '#3f9ed0', MCO: '#d9484f', CPARK: '#4fae4a' };
  const LG = { deu: await M.land('DEU', COL.DEU), gbr: await M.land('GBR', COL.GBR), fra: await M.land('FRA', COL.FRA), rus: await M.land('RUS', COL.RUS, 0.62, { max: 2600 }), ala: await M.land('ALASKA', COL.USA), haw: await M.land('HAWAII', COL.USA), park: await M.land('CPARK', COL.CPARK, 0.22) };
  const P = (cam, lo, la) => api.project(cam, lo, la);

  // ---- places used by the Central Park comparison: same span in both cities, so the two shapes are at true relative size
  const NY = { lon: -73.9656, lat: 40.7826 }, PK = { lon: 7.4535, lat: 43.7300 }, MC = { lon: 7.4365, lat: 43.7345, span: 7.4 };
  const FLYP = [T.park + 0.42, T.park + 1.72], OUTF = FLYP[1] + 0.95, GULP = OUTF + 1.12;
  const cam = api.camera([
    { t: 0, lon: 12, lat: 34, globe: 0.46 },
    { from: 0.25, t: 1.15, lon: 9.4, lat: 50.6, span: 1750, ease: 'dive', drift: { zoom: 2 } },
    { from: lines[0].t1 + 0.75, t: S(1) + 0.75, lon: -99, lat: 39, span: 5600, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 1.5 } },
    { from: T.mex - 0.2, t: T.opens, lon: -101, lat: 34, span: 4700, ease: 'soft', path: 'direct', drift: { zoom: 0.6 } },
    { from: T.opens + 0.2, t: T.states + 0.2, lon: -98, lat: 37.5, span: 5400, ease: 'soft', path: 'direct', drift: { zoom: 1.4 } },
    { from: A(1), t: T.bri + 0.55, lon: -4.6, lat: 54.3, span: 1300, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 1.6 } },
    { from: T.slurp - 0.2, t: T.slurp + 1.3, lon: -5.2, lat: 54.0, span: 1180, ease: 'soft', path: 'direct', drift: { zoom: 1.6 } },
    { from: A(2), t: T.fra + 0.3, lon: 2.6, lat: 46.6, span: 1650, ease: 'soft', path: 'direct', drift: { zoom: 1.2 } },
    { from: T.mon - 0.5, t: T.mon + 0.4, lon: 7.428, lat: 43.7375, span: 6.0, ease: 'dive', drift: { zoom: 1.5 } },
    { from: T.ctry + 0.05, t: T.cen + 0.25, lon: NY.lon, lat: NY.lat, span: MC.span, ease: 'soft', rho: 1.3 },
    { from: FLYP[0], t: FLYP[1], lon: MC.lon, lat: MC.lat, span: MC.span, ease: 'soft', rho: 1.3, drift: { zoom: 1.6 } },
    { from: OUTF, t: OUTF + 0.8, lon: 3.4, lat: 46.2, span: 1750, ease: 'dive', drift: { zoom: 1.2 } },
    { from: A(3), t: T.rus + 0.55, lon: 82, lat: 60, span: 10400, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 1.2 } },
    { from: T.est + 0.7, t: Q.ee.t0 + 0.1, lon: 66, lat: 60, span: 9000, ease: 'soft', path: 'direct', drift: { zoom: 1.5 } },
    { from: A(4), t: T.bhu + 0.25, lon: 90.4, lat: 27.6, span: 900, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 2 } },
    { from: T.ind - 0.35, t: T.ind + 0.55, lon: 86, lat: 25, span: 4300, ease: 'soft', path: 'direct', drift: { zoom: 1 } },
    { from: T.chi - 0.35, t: T.chi + 0.6, lon: 97, lat: 30, span: 6700, ease: 'soft', path: 'direct', drift: { zoom: 1.4 } },
    { from: T.and - 0.25, t: T.kor + 0.25, lon: 121, lat: 39.5, span: 3300, ease: 'soft', path: 'direct', drift: { zoom: 2.4 } },
  ]);

  // ---------------- bite schedules ----------------
  const B1 = [[7.9, 50.9, 260, 0.3], [11.4, 50.2, 420, 0.36]].map(([lon, lat, km, w], i) => ({ t: T.eaten + 0.12 + i * 0.42, lon, lat, km, w }));
  const k0 = T.opens + 0.42, k1 = T.states + 0.42, B2 = [[-99, 30.5, 720, 0.34], [-111, 35, 880, 0.38], [-118.5, 44, 1000, 0.42], [-102, 45, 1000, 0.45], [-90, 36, 950, 0.48], [-77, 41, 1250, 0.5]].map(([lon, lat, km, w], i, a) => ({ t: lerp(k0, k1, i / (a.length - 1)), lon, lat, km, w }));
  const j0 = T.eats + 0.12, j1 = T.live + 0.1, B5 = [[88, 25, 700, 0.27], [80, 24, 980, 0.31], [77.5, 14.5, 1000, 0.34], [84, 33, 1050, 0.38], [84, 42, 1200, 0.42], [101, 37, 1250, 0.46], [110, 28, 1250, 0.49], [121, 44, 1600, 0.53]].map(([lon, lat, km, w], i, a) => ({ t: lerp(j0, j1, i / (a.length - 1)), lon, lat, km, w }));
  const crumbSet = [[B1, COL.DEU], [B2, COL.USA], [B5.slice(0, 3), COL.IND], [B5.slice(3), COL.CHN]];

  // ---------------- small characters ----------------
  let sd = 1; const fc = (o) => new FlagChar({ seed: sd++, size: 0.2, ...o }), chars = [
    fc({ img: IMG.de, lon: 10.6, lat: 51.4, size: 0.19, t0: 0.95, t1: B1[1].t - 0.3, expr: [[0, 'happy'], [T.eaten - 0.1, 'shocked']] }),
    fc({ img: IMG.us, lon: -98, lat: 41.5, size: 0.24, t0: S(1) + 0.35, t1: B2[3].t - 0.32, expr: [[0, 'smug'], [T.mex + 0.2, 'confused'], [T.opens, 'shocked']] }),
    fc({ img: IMG.ca, lon: -104, lat: 57.5, size: 0.19, t0: T.two, t1: T.opens + 0.4, expr: [[0, 'happy'], [T.mex, 'smug']] }),
    fc({ img: IMG.gb, lon: -1.5, lat: 52.7, size: 0.2, t0: T.bri + 0.2, t1: T.slurp + 0.1, expr: [[0, 'smug'], [T.ire + 0.3, 'nervous'], [T.long + 0.2, 'shocked']] }),
    fc({ img: IMG.fr, lon: 2.4, lat: 46.8, size: 0.24, t0: T.fra, t1: T.mon + 0.2, expr: [[0, 'smug'], [T.mon - 0.35, 'confused']] }),
    fc({ img: IMG.mc, lon: 7.4215, lat: 43.7462, size: 0.17, t0: T.mon + 0.25, t1: T.cen, expr: [[0, 'happy'], [T.ctry, 'smug']] }),
    fc({ img: IMG.fr, lon: 2.4, lat: 46.9, size: 0.24, t0: OUTF + 0.35, t1: GULP - 0.1, expr: [[0, 'confused'], [OUTF + 0.75, 'shocked']] }),
    fc({ img: IMG.ru, lon: 92, lat: 62, size: 0.27, t0: T.rus + 0.2, t1: T.dis + 0.75, expr: [[0, 'smug'], [T.dis - 0.1, 'shocked']] }),
    fc({ img: IMG.in, lon: 78.5, lat: 22.5, size: 0.19, t0: T.ind + 0.1, t1: B5[1].t - 0.22, expr: [[0, 'happy'], [T.eats - 0.15, 'shocked']] }),
    fc({ img: IMG.cn, lon: 104, lat: 35.5, size: 0.21, t0: T.chi + 0.1, t1: B5[5].t - 0.25, expr: [[0, 'smug'], [T.eats, 'shocked']] }),
  ];
  // the victim's face, still alive inside the mouth
  const swallowed = (img, q) => { const f = fc({ img, lon: null, anchor: [0, 0], t0: 0, expr: [[0, 'nervous']], talk: [[q.t0, q.t1]] }); return (ctx, cx, cy, r) => { if (r < 4) return; f.size = r * 1.5 / W * 1.25; f.anchor = [cx / W, cy / H]; f.draw(ctx, NOW, { W, H, state: { span: 1 } }); }; };
  let NOW = 0; const IN = { us: swallowed(IMG.us, Q.us), fr: swallowed(IMG.fr, Q.fr), in: swallowed(IMG.in, Q.in) };
  const peek = (t, q) => 0.62 * smooth((t - q.t0 + 0.16) / 0.16) * (1 - smooth((t - q.t1 - 0.02) / 0.14));   // mouth opens while the swallowed one speaks
  const gulpSq = (t, t0) => 0.13 * Math.sin((t - t0) * 20) * Math.exp(-(t - t0) * 7) * (t > t0 ? 1 : 0);
  const pop = (t, t0) => (t < t0 ? 0 : 1 + 0.28 * Math.sin(clamp((t - t0) / 0.32) * Math.PI) * (1 - clamp((t - t0) / 0.32)) - (1 - smooth((t - t0) / 0.14)));
  const gone = (t, t1) => 1 - smooth((t - t1) / 0.22);

  // where every eater is; each returns eater() options or null
  const EAT = {
    lux(t, c) { if (t < 1.0 || t > S(1) + 0.2) return null; const k = M.chomp(t, B1, { t0: T.eaten - 0.4, lon: 6.1, lat: 49.7, w: 0.17 }), p = P(c, k.lon, k.lat); const e = k.n === 2 ? 1 : 0;
      return { img: IMG.lu, x: p[0] - 0.24 * k.w * W * (k.n < 2 ? 1 : 1 - smooth(k.since / 0.3)), y: p[1], w: k.w * W * pop(t, 1.0), open: k.open, sq: k.sq, fat: 0.8 * smooth(k.since / 0.2) * e, mood: e ? 'happy' : 'hungry', legs: e ? 0 : 1, lick: e && k.since > 0.35 }; },
    mex(t, c) { if (t < T.mex - 0.05 || t > A(1) + 0.3) return null; const k = M.chomp(t, B2, { t0: T.opens - 0.1, lon: -102.5, lat: 23.6, w: 0.25 }), all = k.n === B2.length, m = all ? M.minjerk((t - B2[5].t - 0.1) / 0.45) : 0, prev = k.n ? B2[k.n - 1].lon : -110, next = B2[Math.min(k.n, 5)].lon, flip = !all && next < prev - 1;
      const lon = lerp(k.lon, -99, m), lat = lerp(k.lat, 37.5, m), p = P(c, lon, lat), pk = peek(t, Q.us), pc = all ? POPC(t) : 0;
      return { img: IMG.mx, x: p[0] + (all ? 0 : (flip ? 1 : -1) * 0.2 * k.w * W * clamp(t - T.opens + 0.1, 0, 0.3) / 0.3), y: p[1], w: (k.w - 0.06 * m) * W * pop(t, T.mex - 0.05), open: Math.max(k.open, pk, pc), sq: k.sq + gulpSq(t, Q.us.t1 + 0.12) + gulpSq(t, HAW[1]), flip, fat: (0.16 * k.n) * 0.95, mood: all ? 'happy' : 'hungry', legs: all ? 0 : k.n || t > T.opens ? 1 : 0, drool: t > T.mex + 0.4 && t < k0 - 0.2, inside: t > Q.us.t0 - 0.2 ? IN.us : null, s: gone(t, A(1) + 0.02) }; },
    ire(t, c) { if (t < T.ire - 0.1 || t > A(2) + 0.3) return null; const p = P(c, -8.1, 53.3), s = slurp(t), full = t > T.slurp + 1.2, g = smooth((t - T.slurp) / 1.2), m = M.minjerk((t - T.slurp - 1.25) / 0.45), p2 = P(c, -4.4, 53.9);
      return { img: IMG.ie, x: lerp(p[0], p2[0], m), y: lerp(p[1], p2[1], m), w: (0.27 + 0.1 * g + 0.12 * m) * W * pop(t, T.ire - 0.1), open: Math.max(t < T.slurp ? 0.1 + 0.62 * smooth((t - T.slurp + 0.35) / 0.3) : full ? 0.55 * (1 - smooth((t - T.slurp - 1.18) / 0.1)) : 0.42 + 0.14 * Math.sin(t * 30), 0) * (t < T.slurp - 0.35 ? 0 : 1) + (t > Q.ie.t0 && t < Q.ie.t1 ? 0.12 * Math.abs(Math.sin(t * 15)) : 0),
        fat: 0.85 * g, mood: t < T.slurp ? 'hungry' : full ? 'happy' : 'evil', legs: 0, drool: t < T.slurp - 0.3, lick: t > Q.ie.t1 - 0.1, sq: gulpSq(t, T.slurp + 1.24), s: gone(t, A(2) + 0.02) }; },
    mon(t, c) { if (t < OUTF + 0.3 || t > A(3) + 0.3) return null; const h = P(c, 7.42, 43.74), f = P(c, 2.6, 46.7), g = M.minjerk((t - GULP + 0.62) / 0.42), b = M.minjerk((t - GULP - 0.12) / 0.4), pk = peek(t, Q.fr), op = smooth((t - GULP + 0.55) / 0.4) * (1 - clamp((t - GULP + 0.09) / 0.09) ** 2);
      return { img: IMG.mc, x: lerp(lerp(h[0], f[0] + 0.05 * W, g), lerp(h[0], f[0], 0.55), b), y: lerp(lerp(h[1], f[1], g), lerp(h[1], f[1], 0.55), b), w: lerp(lerp(0.075, 1.02, g), 0.46, b) * W * pop(t, OUTF + 0.3), open: Math.max(op, pk), flip: true, fat: t > GULP ? 1 : 0, mood: t > GULP ? 'happy' : 'hungry', legs: 0, sq: gulpSq(t, GULP), inside: t > GULP ? IN.fr : null, s: gone(t, A(3) + 0.02) }; },
    est(t, c) { if (t < T.dis - 0.9 || t > A(4) + 0.3) return null; const h = P(c, 25.5, 58.8), g = smooth((t - INH[0] - 0.3) / (INH[1] - INH[0])), m = M.minjerk((t - INH[1] - 0.02) / 0.5), q = P(c, 66, 60), on = t > INH[0] - 0.35 && t < INH[1], tk = t > Q.ee.t0 && t < Q.ee.t1;
      return { img: IMG.ee, x: lerp(h[0] + 0.05 * W * g, q[0], m), y: lerp(h[1], q[1], m), w: (0.17 + 0.2 * g + 0.07 * m) * W * pop(t, T.dis - 0.9), open: on ? smooth((t - INH[0] + 0.35) / 0.3) * (0.92 + 0.06 * Math.sin(t * 40)) : tk ? 0.16 * Math.abs(Math.sin(t * 14)) : t >= INH[1] ? 0.9 * (1 - clamp((t - INH[1]) / 0.08)) : 0, fat: 1.1 * g, mood: on ? 'evil' : t > INH[1] ? 'full' : 'hungry', legs: 0, sq: gulpSq(t, INH[1] + 0.06) + (on ? 0.025 * Math.sin(t * 45) : 0), s: gone(t, A(4) + 0.02) }; },
    bhu(t, c) { if (t < T.bhu - 0.1) return null; const k = M.chomp(t, B5, { t0: T.eats - 0.2, lon: 90.4, lat: 27.5, w: 0.2 }), all = k.n === B5.length, m = all ? M.minjerk((t - B5[7].t - 0.1) / 0.5) : 0, prev = k.n ? B5[k.n - 1].lon : 90.4, next = B5[Math.min(k.n, 7)].lon, flip = !all && next < prev - 1;
      const p = P(c, lerp(k.lon, 97, m), lerp(k.lat, 31, m)), nk = smooth((t - T.and) / 0.5), pk = peek(t, Q.in), bite = clamp((t - T.eats + 0.2) / 0.3);
      return { img: IMG.bt, x: p[0] + (all ? 0 : (flip ? 1 : -1) * 0.2 * k.w * W * bite), y: p[1] - 0.055 * H * (1 - bite) - 0.02 * H * m, w: (k.w - 0.13 * m) * W * pop(t, T.bhu - 0.1), open: Math.max(k.open, pk), sq: k.sq + gulpSq(t, Q.in.t1 + 0.12), flip, fat: 0.13 * k.n, mood: t > T.needs ? (nk > 0.3 ? 'shocked' : 'nervous') : all ? 'happy' : k.n || t > T.chi + 0.4 ? 'hungry' : 'happy', legs: all || t < T.eats ? 0 : 1, drool: t > T.chi + 0.35 && t < T.eats, inside: t > Q.in.t0 - 0.2 && t < Q.in.t1 + 0.3 ? IN.in : null }; },
    kor(t, c) { if (t < T.kor - 0.1) return null; const p = P(c, 127.2, 40.3), g = smooth((t - T.kor - 0.6) / 1.6), tk = t > Q.kp.t0 && t < Q.kp.t1; return { img: IMG.kp, flip: true, x: p[0] - 0.02 * W, y: p[1], w: (0.24 + 0.14 * g) * W * pop(t, T.kor - 0.1), open: Math.max(tk ? 0.22 * Math.abs(Math.sin(t * 15)) : 0, 0.95 * smooth((t - Q.kp.t1 - 0.05) / 0.25)), mood: 'evil', legs: 0, drool: t > T.kor + 0.6 && t < Q.kp.t0 }; },
  };
  // keep the whole eater on screen (soft)
  const eat = (k, t, c) => { const e = EAT[k](t, c); if (e && e.w < 0.9 * W) { const m = (0.5 + 0.1 * (e.open || 0)) * e.w * (e.s ?? 1) + 0.03 * W; e.x = clamp(e.x, Math.min(m, W / 2), Math.max(W - m, W / 2)); } return e; };
  const slurp = (t) => { const x = clamp((t - T.slurp) / 1.2); return x * x * (1.35 - 0.35 * x); };
  const ALA = [B2[5].t + 0.15, B2[5].t + 0.72], HAW = [B2[5].t + 0.32, B2[5].t + 0.92], POPC = (t) => 0.8 * smooth((t - ALA[0] - 0.1) / 0.2) * (1 - clamp((t - HAW[1]) / 0.07));
  const INH = [T.dis + 0.1, T.est + 1.05], RIN = M.inhale(LG.rus, 26, 7, [25.5, 58.8]);

  // ---------------- palette ----------------
  const paint = (st, t, c, color, t0, t1 = 1e9, a = 0.66, fl = 0.85) => { if (t < t0 || t > t1 + 0.3) return; const k = smooth(clamp((t - t0) / (fl < 0.8 ? 0.22 : 0.12))), o = 1 - clamp((t - t1) / 0.3);
    st.fill(c, color, a * smooth(clamp((t - t0) / 0.3)) * o); st.flash(c, fl * k * (1 - smooth(clamp((t - t0 - 0.12) / 0.34)))); st.border(c, o); };
  // the eater's flag swells over the eaten land from a seed. BX = flag box shared by eater and victims, so it is one cloth
  const swell = (st, t, codes, flag, bx, seed, t0, km, o = {}) => { const r = km * (1 - Math.pow(1 - clamp((t - t0) / 0.42), 3)); for (const c of codes) { st.flagFill(c, FL[flag], 0.92, 1.4, bx, 0.5); st.border(c, 1); if (o.sea !== false && c !== o.self) st.sea(c, 1, { refill: { lon: seed[0], lat: seed[1], km: r } }); } };
  function update(t, st) {
    st.params.baseBorder = t > T.mon - 0.1 && t < OUTF + 0.5 ? 0 : 0.4;
    if (t < S(1) + 0.5) { paint(st, t, 'DEU', COL.DEU, 0.85); paint(st, t, 'LUX', COL.LUX, 0.95); st.params.bites = M.bitesAt(t, B1);
      if (t > B1[1].t + 0.1) swell(st, t, ['DEU', 'LUX'], 'lu', [5.8, 15.1, 47.2, 55.1], [6.1, 49.7], B1[1].t + 0.12, 900, { self: 'LUX' }); else if (t > B1[0].t) st.sea('DEU', 1, { bites: 1 }); }
    else if (t < A(1) + 0.5) { paint(st, t, 'USA', COL.USA, S(1) + 0.4); paint(st, t, 'CAN', COL.CAN, T.two, T.opens + 0.3, 0.5, 0.6); paint(st, t, 'MEX', COL.MEX, T.two + 0.25, 1e9, 0.62, 0.6); st.params.bites = M.bitesAt(t, B2);
      if (t > HAW[1] + 0.02) swell(st, t, ['USA', 'MEX'], 'mx', [-126, -66, 13, 50], [-100, 25], HAW[1] + 0.02, 6500, { self: 'MEX' }); else if (t > B2[5].t + 0.09) st.sea('USA', 1); else if (t > B2[0].t) st.sea('USA', 1, { bites: 1 }); }
    else if (t < A(2) + 0.4) { paint(st, t, 'GBR', COL.GBR, T.bri + 0.1); paint(st, t, 'IRL', COL.IRL, T.one, 1e9, 0.62, 0.6);
      if (t > T.slurp + 1.28) swell(st, t, ['GBR', 'IRL'], 'ie', [-10.6, 1.9, 49.8, 59], [-7, 53.3], T.slurp + 1.28, 1100, { self: 'IRL' }); else if (t > T.slurp) st.sea('GBR', 1); }
    else if (t < A(3) + 0.4) { paint(st, t, 'FRA', COL.FRA, T.fra - 0.05); paint(st, t, 'MCO_GB', COL.MCO, T.mon - 0.2, 1e9, 0.6, 0.6); if (t > T.mon + 0.1 && t < OUTF + 0.2) st.fill('FRA', COL.FRA, 0.18).border('FRA', 0);
      paint(st, t, 'CPARK', COL.CPARK, T.cen - 0.1, 1e9, 0.22, 0.7); if (t > PKL) st.sea('CPARK', 1);
      if (t > GULP + 0.3) swell(st, t, ['FRA'], 'mc', [-5, 9.6, 41.3, 51.2], [7.4, 43.7], GULP + 0.3, 1500); else if (t > GULP - 0.03) st.sea('FRA', 1); }
    else if (t < A(4) + 0.4) { paint(st, t, 'RUS', COL.RUS, T.rus + 0.1, 1e9, 0.62); paint(st, t, 'EST', COL.EST, T.rus + 0.5, 1e9, 0.7, 0.6);
      if (t > INH[1] + 0.05) swell(st, t, ['RUS', 'EST'], 'ee', [20, 180, 41, 78], [25.5, 58.8], INH[1] + 0.05, 8200, { self: 'EST' }); else if (t > INH[0]) st.sea('RUS', 1); }
    else { paint(st, t, 'BTN', COL.BTN, T.bhu - 0.15); paint(st, t, 'IND', COL.IND, T.ind, 1e9, 0.6, 0.6); paint(st, t, 'CHN', COL.CHN, T.chi, 1e9, 0.6, 0.6); st.params.bites = M.bitesAt(t, B5); paint(st, t, 'PRK', COL.PRK, T.and + 0.35, 1e9, 0.72);
      if (t > B5[7].t + 0.1) swell(st, t, ['IND', 'CHN', 'BTN'], 'bt', [68, 135, 7, 54], [90.4, 27.5], B5[7].t + 0.12, 5200, { self: 'BTN' }); else if (t > B5[0].t) for (const c of ['IND', 'CHN', 'BTN']) st.sea(c, 1, { bites: 1 }); }
  }

  // ---------------- 3D place names ----------------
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
    { text: 'MEXICO', ll: [-102.5, 23.6], dy: 0.085, t0: T.mex, t1: k0 - 0.25, size: 0.044 },
    { text: 'IRELAND', ll: [-8, 53.2], dy: 0.115, t0: T.ire, t1: T.slurp - 0.1, size: 0.04 },
    { text: 'FRANCE', ll: [2.6, 46.6], dy: 0.12, t0: T.fra + 0.05, t1: T.mon - 0.35, size: 0.044 },
    { text: 'MONACO', ll: [7.4245, 43.7375], dy: 0.14, t0: T.mon + 0.2, t1: T.ctry + 0.1, size: 0.046 },
    { text: 'CENTRAL PARK', ll: [NY.lon, NY.lat], dy: 0.24, t0: T.cen - 0.05, t1: FLYP[0] - 0.05, size: 0.04 },
    { text: 'MONACO', ll: [7.4245, 43.7375], dy: -0.165, t0: FLYP[1] - 0.25, t1: OUTF, size: 0.03 },
    { text: '2 KM\u00b2', ll: [7.4245, 43.7375], dy: -0.128, t0: FLYP[1] + 0.1, t1: OUTF, size: 0.034, coral: 1, pop: 1 },
    { text: 'CENTRAL PARK', ll: [PK.lon, PK.lat], dx: 0.02, dy: 0.185, t0: FLYP[1] - 0.25, t1: OUTF, size: 0.03 },
    { text: '3.4 KM\u00b2', ll: [PK.lon, PK.lat], dx: 0.02, dy: 0.222, t0: FLYP[1] + 0.25, t1: OUTF, size: 0.034, coral: 1, pop: 1 },
    { text: 'BHUTAN', ll: [90.4, 27.5], dy: 0.1, t0: T.bhu, t1: T.ind - 0.2, size: 0.046 },
  ];
  // Central Park: the real ground lifts out of Manhattan and lands next to Monaco, same scale, one smooth curve
  const PKL = FLYP[0] - 0.42, camA = pose(cam.at(FLYP[0]), W, H), camB = pose(cam.at(FLYP[1]), W, H), dst = (ll) => [PK.lon + (ll[0] - NY.lon) * Math.cos(NY.lat * Math.PI / 180) / Math.cos(PK.lat * Math.PI / 180), PK.lat + ll[1] - NY.lat];
  const parkAt = (t, c) => { const e = M.minjerk((t - FLYP[0]) / (FLYP[1] - FLYP[0])), up = M.minjerk((t - PKL) / 0.4) * (1 - M.minjerk((t - FLYP[1] + 0.22) / 0.34)), arc = Math.sin(Math.PI * e), raw = (ll) => { if (e <= 0) return P(c, ...ll); if (e >= 1) return P(c, ...dst(ll)); const a = P(camA, ...ll), b = P(camB, ...dst(ll)); return [lerp(a[0], b[0], e), lerp(a[1], b[1], e)]; }, m = raw([NY.lon, NY.lat]), z = 1 + 0.12 * up - 0.12 * arc, rot = 0.16 * arc;
    return { up, map: (ll) => { const p = raw(ll), x = (p[0] - m[0]) * z, y = (p[1] - m[1]) * z; return [m[0] + x * Math.cos(rot) - y * Math.sin(rot), m[1] + x * Math.sin(rot) + y * Math.cos(rot) - 0.035 * H * up]; } }; };
  // Alaska and Hawaii are thrown in like popcorn
  function popcorn(ctx, c, t, L, [t0, t1], from, seed, scale) { if (t < t0 || t > t1) return; const x = (t - t0) / (t1 - t0), m = eat('mex', t, c), to = [m.x + m.w * 0.12, m.y], px = lerp(from[0] * W, to[0], x), py = lerp(from[1] * H, to[1], x) - Math.sin(Math.PI * x) * 0.13 * H, z = scale * (1 - 0.45 * x ** 3), cc = Math.cos(L.center[1] * Math.PI / 180), k = W * 0.3 / ((L.box[1] - L.box[0]) * cc), r = x * 6 * seed;
    M.piece(ctx, L, (ll) => { const a = (ll[0] - L.center[0]) * cc * k * z, b = -(ll[1] - L.center[1]) * k * z; return [px + a * Math.cos(r) - b * Math.sin(r), py + a * Math.sin(r) + b * Math.cos(r)]; }, { shadow: 0.5, n: 8 }); }
  function wind(ctx, t, m) {   // inhale streaks
    const a = smooth((t - INH[0] + 0.3) / 0.3) * (1 - smooth((t - INH[1]) / 0.12)); if (a <= 0) return; ctx.save(); ctx.lineCap = 'round';
    for (let i = 0; i < 26; i++) { const x = (t * (1.1 + M.rnd(i)) + M.rnd(i + 40)) % 1, r0 = (1 - x) ** 1.4, an = (M.rnd(i + 80) - 0.5) * 1.5, L = 0.95 * W, p = (r) => [m.x + m.w * 0.2 + Math.cos(an * (0.5 + 0.5 * r)) * L * r, m.y + Math.sin(an * (0.5 + 0.5 * r)) * L * r]; const A1 = p(r0), A2 = p(Math.min(1, r0 + 0.09)); ctx.globalAlpha = a * 0.5 * Math.sin(Math.PI * x); ctx.lineWidth = W * 0.0045; ctx.strokeStyle = '#fff'; ctx.beginPath(); ctx.moveTo(...A1); ctx.lineTo(...A2); ctx.stroke(); }
    ctx.restore(); }
  const speech = (ctx, t, q, m, extra = 0.35) => { if (!m || t < q.t0 || t > q.t1 + extra) return; const h = m.w / 1.5; S2.drawSpeech(ctx, q.text, m.x, m.y - h * (0.62 + 0.24 * (m.fat || 0) + 0.45 * (m.open || 0)), W * 0.15, t - q.t0, q.t1 + extra - t, W); };

  function drawWorld(t, ctx, c) {
    NOW = t; const E = {}; for (const k of Object.keys(EAT)) E[k] = eat(k, t, c);
    if (t > T.slurp && t < T.slurp + 1.24) { const m = E.ire; M.piece(ctx, LG.gbr, M.noodle(c, t, [m.x + m.w * 0.1, m.y + m.w * 0.01], LG.gbr, slurp(t)), { n: 26, shadow: 0.4 }); }
    if (t > INH[0] && t < INH[1] + 0.05) RIN.draw(ctx, c, t, INH[0], INH[1], [E.est.x + E.est.w * 0.12, E.est.y]);
    for (const k of chars) k.draw(ctx, t, c);
    if (t > PKL && t < OUTF + 0.6) { const p = parkAt(t, c); M.piece(ctx, LG.park, p.map, { shadow: p.up, n: 8, line: 4 }); }
    popcorn(ctx, c, t, LG.ala, ALA, [-0.12, 0.3], 1, 1.1); popcorn(ctx, c, t, LG.haw, HAW, [-0.1, 0.62], -1, 0.7);
    if (E.est) wind(ctx, t, E.est);
    // Monaco's giant bite: France lifts off and disappears between the teeth
    for (const k of ['lux', 'mex', 'ire', 'mon', 'est', 'bhu', 'kor']) if (E[k]) M.eater(ctx, t, E[k]);
    let sdd = 1; for (const [B, col] of crumbSet) for (const b of B) { sdd++; if (t >= b.t && t < b.t + 1) { const p = P(c, b.lon, b.lat); M.crumbs(ctx, t, { t0: b.t, x: p[0], y: p[1], color: col, n: 20, seed: sdd, size: 0.7 + b.w }); } }
    if (t >= GULP && t < GULP + 1) { const p = P(c, 2.6, 46.7); M.crumbs(ctx, t, { t0: GULP - 0.02, x: p[0], y: p[1], color: COL.FRA, n: 46, seed: 77, size: 1.7 }); }
    for (let i = 0; i < 6; i++) { const t0 = T.slurp + 0.15 + i * 0.18; if (E.ire) M.crumbs(ctx, t, { t0, x: E.ire.x + E.ire.w * 0.2, y: E.ire.y, color: COL.GBR, n: 5, seed: 90 + i, size: 0.6 }); const t2 = INH[0] + 0.3 + i * 0.3; if (E.est && t2 < INH[1]) M.crumbs(ctx, t, { t0: t2, x: E.est.x + E.est.w * 0.2, y: E.est.y, color: COL.RUS, n: 8, seed: 120 + i, size: 0.7 }); }
    for (const n of NAMES) name(ctx, c, t, n);
    if (t > T.both && t < A(5) - 1.1) { const v = 2.8 * smooth((t - T.both) / (T.live + 0.3 - T.both)); name(ctx, c, t, { text: v.toFixed(1) + ' BILLION', xy: [W / 2, H * 0.135], t0: T.both, t1: A(5) - 1.35, size: 0.05, coral: 1, pop: 1, rz: 0 }); name(ctx, c, t, { text: 'PEOPLE IN BHUTAN', xy: [W / 2, H * 0.18], t0: T.both + 0.1, t1: A(5) - 1.35, size: 0.026, rz: 0 }); }
    speech(ctx, t, Q.us, E.mex, 0.2); speech(ctx, t, Q.ie, E.ire); speech(ctx, t, Q.fr, E.mon, 0.2); speech(ctx, t, Q.ee, E.est, 0.1); speech(ctx, t, Q.in, E.bhu, 0.2); speech(ctx, t, Q.kp, E.kor, 0.1);
  }
  function drawHud(t, ctx) {
    { const x = clamp((t - Q.kp.t1 - 0.22) / 0.26), k = x * x; if (k > 0) for (const s of [-1, 1]) {   // last bite: jaws shut on the viewer
      const y = s < 0 ? lerp(-0.12, 0.5, k) * H : lerp(1.12, 0.5, k) * H, n = 6, tw = W / n; ctx.fillStyle = '#fff'; ctx.strokeStyle = '#111'; ctx.lineWidth = W * 0.008; for (let i = -1; i <= n; i++) { const a = (i + (s > 0 ? 0.5 : 0)) * tw; ctx.beginPath(); ctx.moveTo(a, y); ctx.lineTo(a + tw, y); ctx.quadraticCurveTo(a + tw * 0.8, y - s * tw * 0.75, a + tw / 2, y - s * tw); ctx.quadraticCurveTo(a + tw * 0.2, y - s * tw * 0.75, a, y); ctx.fill(); ctx.stroke(); }
      ctx.fillStyle = '#1c0407'; ctx.fillRect(0, s < 0 ? 0 : y - 2, W, s < 0 ? y + 2 : H - y + 2); } if (x >= 1) { ctx.fillStyle = '#1c0407'; ctx.globalAlpha = clamp((t - Q.kp.t1 - 0.48) / 0.12); ctx.fillRect(0, 0, W, H); ctx.globalAlpha = 1; } }
    const c = caps.find((k) => t >= k.t0 && t < k.t1); if (!c) return; const fs = 0.0235 * H;
    ctx.save(); ctx.globalAlpha = clamp((t - c.t0) / 0.1); ctx.font = `700 ${fs}px Roboto`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    ctx.shadowColor = 'rgba(0,0,0,0.7)'; ctx.shadowBlur = fs * 0.2; ctx.lineWidth = fs * 0.12; ctx.strokeStyle = 'rgba(0,0,0,0.55)'; ctx.strokeText(c.text, W / 2, 0.803 * H); ctx.fillStyle = '#fff'; ctx.fillText(c.text, W / 2, 0.803 * H); ctx.restore();
  }


  const q = (t, s, g) => ({ t, s, g });
  const sfx = [q(0.3, 'whoosh_soft', -13), ...[...B1, ...B2, ...B5].map((b, i) => q(b.t, i % 2 ? 'crunch_b' : 'crunch_a', -9)), q(ALA[1], 'crunch_a', -13), q(HAW[1], 'crunch_b', -12), q(Q.us.t1 + 0.12, 'gulp', -9),
    q(T.slurp, 'slurp', -7), q(T.slurp + 1.24, 'gulp', -9), q(T.mon - 0.3, 'whoosh_soft', -13), q(T.ctry + 0.1, 'whoosh_light', -13), q(PKL, 'pop_soft', -13), q(FLYP[0] + 0.2, 'whoosh_soft', -13), q(FLYP[1], 'land', -11), q(OUTF, 'whoosh_light', -14), q(GULP, 'crunch_big', -6), q(GULP + 0.02, 'impact', -13),
    q(INH[0], 'inhale', -9), ...[0.5, 0.95, 1.35].map((d, i) => q(INH[0] + d, i % 2 ? 'crunch_b' : 'crunch_a', -15)), q(INH[1] + 0.06, 'gulp', -8), q(Q.in.t1 + 0.12, 'gulp', -11), q(Q.kp.t1 + 0.46, 'crunch_big', -6), ...[A(1), A(2), A(3), A(4), T.and].map((t) => q(t, 'whoosh_light', -15))];
  window.GS_MOTION = () => { const o = { park: [] }; for (let t = PKL; t < FLYP[1] + 0.5; t += 1 / 30) o.park.push([t, ...parkAt(t, pose(cam.at(t), W, H)).map([NY.lon, NY.lat])]);
    for (const k of Object.keys(EAT)) { o[k] = []; for (let t = 0; t < END; t += 1 / 30) { const e = eat(k, t, pose(cam.at(t), W, H)); if (e) o[k].push([t, e.x, e.y]); } } return o; };
  return { duration: END, camera: cam, sfx, T: { ...T, B1, B2, B5, FLYP, OUTF, GULP, INH, PKL, ALA, HAW, END }, update, drawWorld, drawHud };
}

// MOVEAWAY - "Imagine that every country could pack up and move away from its worst neighbour."
// Look: same as newplaces (flat country colours, coral 3D names, rounded white quips, small captions, smooth F.flight). Own engine, own script.
import { makeFlow } from '/engine/web/flow.js';
import { makeMunch } from '/engine/web/munch.js';
import { pose } from '/engine/web/camera.js';

export async function build(api) {
  const { S2, W, H } = api, { FlagChar, clamp, lerp, smooth } = S2; S2.SPEECH.style = 'round';
  const PR = '/projects/moveaway/', get = async (f) => (await fetch(PR + f)).json();
  const words = await get('audio/script_words.json'), caps = await get('audio/captions.json'), lines = await get('audio/lines.json'), RT = await get('audio/reactions_timed.json');
  const SH = await get('shapes.json'), F = makeFlow(api, { shapes: SH }), MK = makeMunch(api, { shapes: SH });
  const S = (i) => lines[i].t0, E = (i) => lines[i].t1;
  const A = (i) => Math.max(E(i), ...RT.filter((r) => r.after_line === i).map((r) => r.t1)) + 0.05;
  const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
  const at = (w, after = 0) => { for (const x of words) if (x.t0 >= after - 0.02 && norm(x.w) === norm(w)) return x.t0; throw new Error('word ' + w); };
  const R = (c) => RT.find((r) => r.country === c);
  const T = {
    every: at('every'), pack: at('pack'), move: at('move'), worst: at('worst'),
    ire: at('Ireland'), lifts: at('lifts', S(1)), sails: at('sails', S(1)), britain: at('Britain', S(1)), get: at('get', S(1)),
    kor: at('South', S(2)), island: at('island', S(2)), snaps: at('snaps', S(2)), floats: at('floats', S(2)), away: at('away', S(2)),
    gre: at('Greece', S(3)), islands: at('islands', S(3)), runs: at('runs', S(3)), turkey: at('Turkey', S(3)), runs2: at('runs', at('Turkey', S(3))), same: at('same', S(3)), spot: at('spot', S(3)),
    por: at('Portugal', S(4)), lets: at('lets', S(4)), spain: at('Spain', S(4)), drifts: at('drifts', S(4)), brazil: at('Brazil', S(4)), portu: at('Portuguese', S(4)),
    ant: at('Antarctica', S(5)), none: at('no', S(5)), evb: at('everybody', S(5)), there: at('there', S(5)), morning: at('morning', S(6)), next: at('next', S(6)), again: at('again', S(6)),
  };
  const END = RT[RT.length - 1].t1 + 1.0;
  const ctr = (k) => { let a = 1e9, b = -1e9, c = 1e9, d = -1e9; for (const r of SH[k]) for (const [x, y] of r) { a = Math.min(a, x); b = Math.max(b, x); c = Math.min(c, y); d = Math.max(d, y); } return [(a + b) / 2, (c + d) / 2]; };
  const C = {}; for (const k of Object.keys(SH)) C[k] = ctr(k);
  const IMG = {}; for (const c of ['ie', 'gb', 'kr', 'kp', 'gr', 'tr', 'pt', 'es', 'br', 'aq', 'fr', 'de', 'us', 'in', 'au', 'jp']) IMG[c] = await api.image(`/assets/flags/${c}.png`);

  const FLY = { IRL: [T.sails - 0.1, T.britain + 0.1], KOR: [T.snaps + 0.3, T.away + 0.45], GRC: [T.runs - 0.35, T.turkey + 0.45], TUR: [T.runs2 - 0.1, T.spot + 0.15], PRT: [T.lets + 0.1, T.brazil + 0.35] };
  // ---------------- camera: always moving ----------------
  const cam = api.camera([
    { t: 0, lon: -20, lat: 34, globe: 0.46 },
    { from: 0.35, t: 1.3, lon: 6, lat: 48.5, span: 2500, ease: 'dive', drift: { zoom: 1.6 } },
    { from: S(1) - 0.55, t: T.ire + 0.3, lon: -5.6, lat: 53.6, span: 1050, ease: 'ref', drift: { zoom: 1.2 } },
    { from: FLY.IRL[0], t: FLY.IRL[1], lon: -10.4, lat: 53.0, span: 1950, tilt: 6, ease: 'soft', path: 'direct', drift: { zoom: 1.2 } },
    { from: A(1), t: T.kor + 0.6, lon: 128, lat: 37.4, span: 1150, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 1.4 } },
    { from: FLY.KOR[0], t: FLY.KOR[1], lon: 127.6, lat: 34.6, span: 1750, tilt: 6, ease: 'soft', path: 'direct', drift: { zoom: 1.2 } },
    { from: A(2), t: T.gre + 0.5, lon: 30.2, lat: 38.4, span: 2750, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 1.0 } },
    { from: FLY.GRC[0], t: FLY.GRC[1], lon: 29.0, lat: 37.4, span: 2800, tilt: 6, ease: 'soft', path: 'direct', drift: { zoom: 0.6 } },
    { from: FLY.TUR[0], t: FLY.TUR[1], lon: 25.4, lat: 36.4, span: 2500, tilt: 6, ease: 'soft', path: 'direct', drift: { zoom: 1.4 } },
    { from: A(3), t: T.por + 0.5, lon: -6.6, lat: 39.9, span: 1250, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 1.4 } },
    { from: FLY.PRT[0], t: FLY.PRT[1], lon: -36.6, lat: -8.6, span: 2500, tilt: 6, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 1.4 } },
    { from: A(4), t: T.ant + 0.25, lon: -30, lat: -83, span: 7400, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 1.0 } },
    { from: T.evb - 0.1, t: END + 0.6, lon: -30, lat: -89.4, span: 4300, ease: 'soft', path: 'direct' },
  ]);

  const COL = { IRL: '#3f9e5c', GBR: '#c8553d', KOR: '#3f7fc4', PRK: '#c9484f', GRC: '#3f7fc4', TUR: '#d9483b', PRT: '#3f9e5c', ESP: '#d9b32c', BRA: '#c9a227', ATA: '#6fb3dc', FRA: '#5b74c9', DEU: '#c9a227', ITA: '#3f9e5c', POL: '#c9484f', AUT: '#e08a2c', CHE: '#8b62c9', BEL: '#e08a2c', NLD: '#d9483b', CZE: '#3f9e9a' };
  const rgba = (h, a) => { const n = parseInt(h.slice(1), 16); return `rgba(${n >> 16 & 255},${n >> 8 & 255},${n & 255},${a})`; };
  const TO = { IRL: [-19.2, 51.6], KOR: [125.6, 30.9], GRC: [21.6, 34.9], TUR: [26.6, 34.7], PRT: [-33.2, -8.6] };
  const LG = {}; for (const k of Object.keys(TO)) LG[k] = await MK.land(k, COL[k]);
  const TR = {}; for (const k of Object.keys(TO)) TR[k] = F.flight({ rings: SH[k], center: C[k], to: TO[k], track: cam, tl: FLY[k][0] - (k === 'IRL' ? 0.45 : 0.25), t0: FLY[k][0], t1: FLY[k][1], color: rgba(COL[k], 0.88), ground: (ctx, map) => MK.piece(ctx, LG[k], map, { n: 12, line: 3.2 }) });
  const LAND = Object.fromEntries(Object.entries(TR).map(([k, v]) => [k, v.land]));
  const SHOW = { IRL: [TR.IRL.tl, A(1)], KOR: [TR.KOR.tl, A(2)], TUR: [TR.TUR.tl, A(3)], GRC: [TR.GRC.tl, A(3)], PRT: [TR.PRT.tl, A(4)] };

  // ---------------- characters ----------------
  let sd = 1; const fc = (o) => new FlagChar({ seed: sd++, size: 0.2, ...o });
  const say = (c, extra = 0.6) => { const r = R(c); return { talk: [[r.t0, r.t1]], quips: [{ t0: r.t0, t1: Math.min(r.t1 + extra, r.after_line === 6 ? END + 1 : A(r.after_line) + 0.1), text: r.text }] }; };
  // a character that rides on a flying country: same curve, so both move as one
  const follow = (ch, key, dlon, dlat) => { const ll = [C[key][0] + dlon, C[key][1] + dlat], draw = ch.draw.bind(ch); ch.lon = null; ch.anchor = [0.5, 0.5]; ch.place = (t, camera) => TR[key].at(t, camera, ll);
    ch.draw = (ctx, t, camera) => { const p = ch.place(t, camera); ch.anchor = [p[0] / W, p[1] / H]; draw(ctx, t, camera); }; return ch; };
  const chars = [
    fc({ img: IMG.fr, lon: 1.6, lat: 46.6, t0: T.every + 0.75, t1: S(1) - 0.45, expr: [[0, 'happy'], [T.worst - 0.2, 'angry']] }),
    fc({ img: IMG.de, lon: 10.6, lat: 51.4, t0: T.every + 0.95, t1: S(1) - 0.45, expr: [[0, 'happy'], [T.worst, 'angry']] }),
    follow(fc({ img: IMG.ie, t0: T.ire, t1: A(1), expr: [[0, 'happy'], [T.lifts, 'smug'], [LAND.IRL, 'celebrating']] }), 'IRL', -0.6, 3.1),
    fc({ img: IMG.gb, lon: -1.6, lat: 52.6, t0: T.ire + 0.5, t1: A(1), expr: [[0, 'happy'], [T.sails + 0.2, 'shocked'], [R('UK').t0, 'nervous']], ...say('UK') }),
    follow(fc({ img: IMG.kr, t0: T.kor + 0.35, t1: A(2), expr: [[0, 'happy'], [T.snaps, 'smug'], [LAND.KOR, 'celebrating']] }), 'KOR', 3.9, -0.5),
    fc({ img: IMG.kp, lon: 126.6, lat: 40.2, t0: T.kor + 0.5, t1: A(2), expr: [[0, 'smug'], [T.snaps + 0.2, 'shocked'], [R('North Korea').t0, 'nervous']], ...say('North Korea') }),
    follow(fc({ img: IMG.tr, t0: T.gre + 0.7, t1: A(3), expr: [[0, 'smug'], [T.runs, 'confused'], [T.runs2, 'nervous'], [LAND.TUR, 'angry']] }), 'TUR', 3.2, 0.2),
    follow(fc({ img: IMG.gr, t0: T.gre + 0.3, t1: A(3), expr: [[0, 'happy'], [T.runs, 'nervous'], [LAND.GRC, 'happy'], [T.spot, 'angry']], ...say('Greece') }), 'GRC', -2.6, 4.4),
    follow(fc({ img: IMG.pt, t0: T.por + 0.3, t1: A(4), expr: [[0, 'happy'], [T.lets, 'smug'], [LAND.PRT, 'celebrating']] }), 'PRT', 0.2, 4.4),
    fc({ img: IMG.es, lon: -3.4, lat: 40.1, t0: T.por + 0.6, t1: T.drifts + 0.3, expr: [[0, 'happy'], [T.lets, 'shocked']] }),
    fc({ img: IMG.br, lon: -42.6, lat: -9.6, t0: T.brazil - 0.1, t1: A(4), expr: [[0, 'happy'], [LAND.PRT, 'shocked']], ...say('Brazil') }),
  ];
  const penguin = fc({ img: IMG.aq, lon: null, anchor: [0.5, 0.48], t0: T.ant + 0.1, t1: END + 1, expr: [[0, 'happy'], [T.none, 'smug'], [T.evb + 0.4, 'nervous'], [T.next, 'shocked'], [R('Antarctica').t0, 'angry']], ...say('Antarctica', 2) });

  // ---------------- everybody lands on Antarctica: each piece glides in from its own side and stops shoulder to shoulder ----------------
  const sm = (x) => { x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10); };
  const SPOT = [['USA', -0.33, -0.36, 'us'], ['FRA', -0.11, -0.38], ['IRL', 0.11, -0.37], ['DEU', 0.33, -0.36, 'de'], ['GRC', -0.13, -0.56], ['GBR', 0.13, -0.56], ['MEX', -0.36, -0.17], ['JPN', 0.37, -0.17], ['IND', -0.37, 0.03, 'in'], ['EGY', 0.37, 0.03],
    ['BRA', -0.35, 0.22, 'br'], ['ITA', -0.12, 0.2], ['TUR', 0.12, 0.2], ['AUS', 0.35, 0.22, 'au'], ['KOR', -0.24, 0.39], ['PRT', 0, 0.37], ['ZAF', 0.24, 0.39]];
  const CC = ['#c8553d', '#5b74c9', '#3f9e5c', '#c9a227', '#3f7fc4', '#c9484f', '#3f9e9a', '#d9483b', '#e08a2c', '#8b62c9', '#3f9e5c', '#7fae3a', '#d9483b', '#c9a227', '#3f7fc4', '#3f9e5c', '#e08a2c'];
  const CL = {}; for (let i = 0; i < SPOT.length; i++) CL[SPOT[i][0]] = await MK.land(SPOT[i][0], CC[i], 0.7, { max: 420 });
  const crowd = SPOT.map(([k, x, y, flag], i) => { const c = C[k], cc = Math.cos(c[1] * Math.PI / 180), pts = SH[k].map((r) => r.map(([a, b]) => [(a - c[0]) * cc, c[1] - b]));
    let m = 0; for (const r of pts) for (const p of r) m = Math.max(m, Math.abs(p[0]), Math.abs(p[1])); const s = 0.115 * W / m, L = Math.hypot(x, y) || 1, t0 = T.evb - 0.1 + i * 0.06, t1 = t0 + 1.4;
    const ch = flag ? fc({ img: IMG[flag], size: 0.105, lon: null, anchor: [0, 0], t0, t1: END + 1, expr: [[0, 'happy'], [T.next, 'confused'], [T.again, 'annoyed']] }) : null;
    return { k, x: x * W, y: y * W, dx: x / L * W * 1.25, dy: y / L * W * 1.25, t0, t1, color: CC[i], ch, cc, s, c, rings: pts.map((r) => r.map((p) => [p[0] * s, p[1] * s])) }; });
  const crowdAt = (o, t) => { const e = 1 - sm((t - o.t0) / (o.t1 - o.t0)), sq = 1 - 0.05 * sm((t - T.next) / 0.8); return [W / 2 + (o.x + o.dx * e) * sq, H / 2 - 0.02 * H + (o.y + o.dy * e) * sq]; };
  function drawCrowd(ctx, t) {
    for (const o of crowd) { if (t < o.t0) continue; const [x, y] = crowdAt(o, t), up = 1 - sm((t - o.t1 + 0.3) / 0.35), q = Math.max(0, t - o.t1 - 0.04), w = 0.08 * Math.sin(15 * q) * Math.exp(-6 * q), z = 1 + 0.12 * up;
      const path = (dx, dy) => { ctx.beginPath(); for (const r of o.rings) { r.forEach((p, i) => { const a = x + p[0] * z * (1 + w) + dx, b = y + p[1] * z * (1 - w) + dy; i ? ctx.lineTo(a, b) : ctx.moveTo(a, b); }); ctx.closePath(); } };
      ctx.save(); ctx.fillStyle = 'rgba(0,0,0,0.3)'; ctx.filter = `blur(${W * (0.004 + 0.01 * up)}px)`; path(W * 0.006, W * (0.008 + 0.03 * up)); ctx.fill('evenodd'); ctx.restore();
      MK.piece(ctx, CL[o.k], (ll) => [x + (ll[0] - o.c[0]) * o.cc * o.s * z * (1 + w), y + (o.c[1] - ll[1]) * o.s * z * (1 - w)], { n: 2, line: 3 }); }
    for (const o of crowd) if (o.ch && t >= o.t0) { const [x, y] = crowdAt(o, t); o.ch.anchor = [x / W, y / H]; o.ch.draw(ctx, t, { W, H, state: { span: 1 } }); }
  }

  // ---------------- palette ----------------
  const paint = (st, t, c, color, t0, t1 = 1e9, a = 0.66, fl = 0.85) => { if (t < t0 || t > t1 + 0.3) return; const k = smooth(clamp((t - t0) / (fl < 0.8 ? 0.22 : 0.12))), o = 1 - clamp((t - t1) / 0.3);
    st.fill(c, color, a * smooth(clamp((t - t0) / 0.3)) * o); st.flash(c, fl * k * (1 - smooth(clamp((t - t0 - 0.12) / 0.34)))); st.border(c, o); };
  const EU = ['FRA', 'DEU', 'ITA', 'ESP', 'POL', 'AUT', 'CHE', 'BEL', 'NLD', 'CZE', 'GBR'];
  function update(t, st) {
    st.params.baseBorder = 0.4;
    EU.forEach((c, i) => paint(st, t, c, COL[c], T.every + 0.7 + i * 0.09, c === 'GBR' ? A(1) : S(1) - 0.4, 0.6, 0.5));
    paint(st, t, 'IRL', COL.IRL, T.ire - 0.05, TR.IRL.tl);
    paint(st, t, 'KOR', COL.KOR, T.kor + 0.35, TR.KOR.tl); paint(st, t, 'PRK', COL.PRK, T.kor + 0.5, A(2), 0.6, 0.5);
    paint(st, t, 'GRC', COL.GRC, T.gre + 0.3, TR.GRC.tl); paint(st, t, 'TUR', COL.TUR, T.gre + 0.7, TR.TUR.tl, 0.66, 0.5);
    paint(st, t, 'PRT', COL.PRT, T.por + 0.3, TR.PRT.tl); paint(st, t, 'ESP', COL.ESP, T.por + 0.6, T.drifts + 0.4, 0.55, 0.5);
    paint(st, t, 'BRA', COL.BRA, T.brazil - 0.15, A(4), 0.6, 0.5);
    for (const [k, , t1] of HOLES) if (t >= TR[k].tl && t < t1 + 0.6) st.sea(k, 1);   // the ground went with the country: open sea stays behind
    paint(st, t, 'ATA', COL.ATA, T.ant + 0.1, END + 1, 0.35, 0.3);
  }

  // ---------------- 3D place names ----------------
  function name(ctx, camera, t, o) {
    if (t < o.t0 || t > o.t1 + 0.2) return; const p = o.xy ? [...o.xy, true] : o.key ? TR[o.key].at(t, camera) : api.project(camera, o.ll[0], o.ll[1]); if (!p[2]) return;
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
    { text: 'IRELAND', ll: C.IRL, dy: 0.125, t0: T.ire + 0.05, t1: T.lifts + 0.1, size: 0.044 },
    { text: 'SOUTH KOREA', ll: C.KOR, dy: 0.12, t0: T.kor + 0.4, t1: T.island - 0.25, size: 0.04 },
    { text: 'ISLAND?', ll: C.KOR, dy: 0.12, t0: T.island, t1: T.snaps + 0.35, coral: 1, pop: 1, size: 0.044 },
    { text: 'GREECE', ll: [23.6, 38.6], dy: 0.12, t0: T.gre + 0.35, t1: T.islands + 0.35, size: 0.042 },
    { text: 'SAME SPOT', ll: [25.4, 36.4], dy: -0.215, t0: T.same, t1: A(3), coral: 1, pop: 1, size: 0.046 },
    { text: 'PORTUGAL', ll: [-8.2, 39.6], dy: 0.17, t0: T.por + 0.35, t1: T.lets, size: 0.042 },
    { text: 'BRAZIL', ll: [-40.5, -9], dy: 0.13, t0: T.brazil + 0.1, t1: A(4), size: 0.044 },
  ];
  const HOLES = Object.keys(TR).map((k) => [k, FLY[k][0], k === 'PRT' ? T.drifts + 0.6 : SHOW[k][1]]);

  function drawWorld(t, ctx, camera) {
    for (const [k, [a, b]] of Object.entries(SHOW)) TR[k].draw(ctx, camera, t, a, b);
    drawCrowd(ctx, t);
    for (const c of chars) c.draw(ctx, t, camera);
    penguin.draw(ctx, t, camera);
    for (const n of NAMES) name(ctx, camera, t, n);
    name(ctx, { project: 1 }, t, { text: 'ANTARCTICA', xy: [W / 2, H * 0.35], t0: T.ant + 0.15, t1: T.evb - 0.1, size: 0.044 });
    for (const c of [...chars, penguin]) for (const L of c.quips || []) if (t >= L.t0 && t <= L.t1) { const p = c === penguin ? [W / 2, H * 0.48, true] : c.place ? c.place(t, camera) : api.project(camera, c.lon, c.lat), fh = c.size * W / c.aspect; if (p[2]) S2.drawSpeech(ctx, L.text, p[0], p[1] - fh * 0.65, fh, t - L.t0, L.t1 - t, W); }
  }
  function drawHud(t, ctx) {
    const c = caps.find((k) => t >= k.t0 && t < k.t1); if (!c) return; const fs = 0.0235 * H;
    ctx.save(); ctx.globalAlpha = clamp((t - c.t0) / 0.1); ctx.font = `700 ${fs}px Roboto`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    ctx.shadowColor = 'rgba(0,0,0,0.7)'; ctx.shadowBlur = fs * 0.2; ctx.lineWidth = fs * 0.12; ctx.strokeStyle = 'rgba(0,0,0,0.55)'; ctx.strokeText(c.text, W / 2, 0.803 * H); ctx.fillStyle = '#fff'; ctx.fillText(c.text, W / 2, 0.803 * H); ctx.restore();
  }

  const q = (t, s, g) => ({ t, s, g });
  const sfx = [q(0.35, 'whoosh_soft', -13), q(T.lifts, 'pop_soft', -15), q(FLY.IRL[0], 'whoosh_soft', -14), q(LAND.IRL, 'splash', -16), q(T.island, 'pop_soft', -15), q(T.snaps, 'bite', -15), q(FLY.KOR[0] + 0.1, 'whoosh_soft', -14), q(LAND.KOR, 'splash', -16),
    q(FLY.GRC[0], 'whoosh_soft', -14), q(LAND.GRC, 'land', -12), q(FLY.TUR[0], 'whoosh_soft', -14), q(LAND.TUR, 'impact', -12), q(FLY.PRT[0], 'whoosh_soft', -13), q(LAND.PRT, 'land', -11),
    q(T.evb, 'whoosh_soft', -13), ...[2, 6, 10, 14, 16].map((i) => q(crowd[i].t1, 'pop_soft', -15)), ...[S(1) - 0.5, A(1), A(2), A(3), A(4)].map((t) => q(t, 'whoosh_light', -15))];
  window.GS_MOTION = () => { const o = {}; for (const k of Object.keys(TR)) { o[k] = []; for (let t = FLY[k][0] - 0.4; t < FLY[k][1] + 0.7; t += 1 / 30) { const p = TR[k].at(t, pose(cam.at(t), W, H)); o[k].push([t, p[0], p[1]]); } }
    for (const c of crowd) { o['c' + c.k] = []; for (let t = c.t0; t < END; t += 1 / 30) o['c' + c.k].push([t, ...crowdAt(c, t)]); } return o; };
  return { duration: END, camera: cam, sfx, T, update, drawWorld, drawHud };
}

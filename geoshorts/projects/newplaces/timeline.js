// NEWPLACES - "Imagine that every place called "New" had to move back in with the old one."
// Look (user, 2026-12-23): flat translucent country colours after a white flash, coral 3D names, rounded white quips, small
// Roboto captions, fast blurred flights, no glowing words. All drawing is our own engine.
import { makeFlow } from '/engine/web/flow.js';
import { pose } from '/engine/web/camera.js';

export async function build(api) {
  const { S2, W, H } = api, { FlagChar, clamp, lerp, smooth } = S2; S2.SPEECH.style = 'round';
  const PR = '/projects/newplaces/', get = async (f) => (await fetch(PR + f)).json();
  const words = await get('audio/script_words.json'), caps = await get('audio/captions.json'), lines = await get('audio/lines.json'), RT = await get('audio/reactions_timed.json');
  const SH = await get('shapes.json'), F = makeFlow(api, { shapes: SH });
  const S = (i) => lines[i].t0, E = (i) => lines[i].t1;
  const A = (i) => Math.max(E(i), ...RT.filter((r) => r.after_line === i).map((r) => r.t1)) + 0.05;
  const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
  const at = (w, after = 0) => { for (const x of words) if (x.t0 >= after - 0.02 && norm(x.w) === norm(w)) return x.t0; throw new Error('word ' + w); };
  const R = (c) => RT.find((r) => r.country === c);
  const T = {
    called: at('called'), move: at('move'), slides: at('slides', S(1)), border: at('border', S(1)), mexico: at('Mexico', at('into', S(1))),
    nova: at('Nova', S(2)), nscot: at('New', at('Latin', S(2))), sails: at('sails', S(2)), parks: at('parks', S(2)), glasgow: at('Glasgow', S(2)),
    ncal: at('New', S(3)), nscot2: at('New', at('means', S(3))), floats: at('floats', S(3)), pacific: at('Pacific', S(3)),
    papua: at('Papua', S(4)), drifts: at('drifts', S(4)), lands: at('lands', S(4)), guinea: at('Guinea', at('lands', S(4))),
    zee: at('Zeeland', S(5)), nz: at('New', at('province', S(5))), hundred: at('hundred', S(5)), it: at('it', at('bigger', S(5))), top: at('top', S(5)),
    zee2: at('Zeeland', S(6)), below: at('below', S(6)), sea: at('sea', S(6)),
  };
  const END = RT[RT.length - 1].t1 + 0.9;
  const ctr = (k) => { let a = 1e9, b = -1e9, c = 1e9, d = -1e9; for (const r of SH[k]) for (const [x, y] of r) { a = Math.min(a, x); b = Math.max(b, x); c = Math.min(c, y); d = Math.max(d, y); } return [(a + b) / 2, (c + d) / 2]; };
  const C = {}; for (const k of Object.keys(SH)) C[k] = ctr(k);
  const IMG = {}; for (const [k, c] of Object.entries({ USA: 'us', MEX: 'mx', CAN: 'ca', SCO: 'gb-sct', PNG: 'pg', GIN: 'gn', NLD: 'nl', NZL: 'nz' })) IMG[k] = await api.image(`/assets/flags/${c}.png`);

  const FLY = { NM: [T.slides - 0.05, T.mexico + 0.1], NS: [T.sails + 0.2, T.glasgow + 0.05], NCL: [T.floats + 0.05, T.pacific + 0.45], PNG: [T.drifts + 0.25, T.guinea + 0.0], NZL: [T.hundred + 0.62, T.top + 0.02] };
  // ---------------- camera: always moving, long fast flights ----------------
  const cam = api.camera([
    { t: 0, lon: -70, lat: 30, globe: 0.46 },
    { from: 0.35, t: 1.25, lon: -105, lat: 28.6, span: 2400, ease: 'dive', drift: { zoom: 1.6 } },
    { from: FLY.NM[0], t: FLY.NM[1], lon: -104, lat: 26.4, span: 2650, tilt: 6, ease: 'soft', path: 'direct', drift: { zoom: 1.0 } },
    { from: A(1), t: T.nova + 0.1, lon: -63.2, lat: 45.4, span: 1150, ease: 'ref', drift: { zoom: 1.4 } },
    { from: FLY.NS[0], t: FLY.NS[1], lon: -7.4, lat: 56.6, span: 1350, tilt: 6, ease: 'ref', rho: 1.2, drift: { zoom: 1.2 } },
    { from: E(2) + 0.02, t: T.ncal + 0.95, lon: 165.8, lat: -21.2, span: 900, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 1.4 } },
    { from: FLY.NCL[0], t: FLY.NCL[1], lon: -3.6, lat: 56.9, span: 1650, tilt: 6, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 1.4 } },
    { from: A(3), t: T.papua + 0.55, lon: 147, lat: -6.4, span: 2500, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 1.4 } },
    { from: FLY.PNG[0], t: FLY.PNG[1], lon: -10.5, lat: 9.5, span: 2600, tilt: 6, ease: 'soft', path: 'level', rho: 0.95, drift: { zoom: 1.6 } },
    { from: A(4), t: T.zee - 0.05, lon: 4.1, lat: 51.65, span: 330, ease: 'ref', drift: { zoom: 2.0 } },
    { from: T.nz - 0.7, t: T.nz + 0.5, lon: 172.7, lat: -41, span: 1900, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 1.0 } },
    { from: FLY.NZL[0], t: FLY.NZL[1], lon: 1.6, lat: 51.0, span: 2200, tilt: 6, ease: 'soft', path: 'level', rho: 0.95 },
    { from: T.top + 0.3, t: END + 0.6, lon: 1.4, lat: 50.8, span: 1800, tilt: 6, ease: 'soft', path: 'direct' },
  ]);

  const COL = { NM: '#e08a2c', MEX: '#c9a227', USA: '#c8553d', NS: '#8b62c9', SCO: '#3f7fc4', NCL: '#e0564a', PNG: '#d9483b', GIN: '#d9b32c', NLD: '#e08a2c', ZEE: '#8b62c9', NZL: '#c9484f' };
  const rgba = (h, a) => { const n = parseInt(h.slice(1), 16); return `rgba(${n >> 16 & 255},${n >> 8 & 255},${n & 255},${a})`; };
  const TO = { NM: [-102.3, 24.3], NS: [-10.6, 55.6], NCL: [2.0, 57.2], PNG: [-6.6, 11.0], NZL: [0.6, 49.7] };
  const TR = {}; for (const k of Object.keys(TO)) TR[k] = F.flight({ rings: SH[k], center: C[k], to: TO[k], track: cam, tl: FLY[k][0] - 0.25, t0: FLY[k][0], t1: FLY[k][1], color: rgba(COL[k], 0.86) });
  const LAND = Object.fromEntries(Object.entries(TR).map(([k, v]) => [k, v.land]));
  const SHOW = { NM: [TR.NM.tl, A(1)], NS: [TR.NS.tl, A(3)], NCL: [TR.NCL.tl, A(3)], PNG: [TR.PNG.tl, A(4)], NZL: [TR.NZL.tl, END + 1] };

  // ---------------- characters ----------------
  let sd = 1; const fc = (o) => new FlagChar({ seed: sd++, size: 0.2, ...o });
  const say = (c, extra = 0.5) => { const r = R(c); return { talk: [[r.t0, r.t1]], quips: [{ t0: r.t0, t1: Math.min(r.t1 + extra, r.after_line === 6 ? END : A(r.after_line) - 0.02), text: r.text }] }; };
  // a character that rides on a flying country: same curve, so both move as one
  const follow = (ch, key, dlon, dlat) => { const ll = [C[key][0] + dlon, C[key][1] + dlat], draw = ch.draw.bind(ch); ch.lon = null; ch.anchor = [0.5, 0.5]; ch.place = (t, camera) => TR[key].at(t, camera, ll);
    ch.draw = (ctx, t, camera) => { const p = ch.place(t, camera); ch.anchor = [p[0] / W, p[1] / H]; draw(ctx, t, camera); }; return ch; };
  const chars = [
    fc({ img: IMG.USA, lon: -99.5, lat: 38.6, t0: 1.0, t1: A(1), expr: [[0, 'happy'], [T.slides, 'shocked'], [R('USA').t0, 'angry']], ...say('USA') }),
    fc({ img: IMG.MEX, lon: -110.6, lat: 21.2, t0: T.move - 0.1, t1: A(1), expr: [[0, 'happy'], [LAND.NM, 'celebrating']], ...say('Mexico') }),
    fc({ img: IMG.CAN, lon: -64.4, lat: 46.9, t0: T.nova - 0.05, t1: T.sails + 0.6, expr: [[0, 'happy'], [T.sails - 0.1, 'shocked']] }),
    fc({ img: IMG.SCO, lon: -3.9, lat: 57.4, t0: T.parks - 0.1, t1: E(2) + 0.1, expr: [[0, 'happy'], [LAND.NS, 'confused']] }),
    fc({ img: IMG.SCO, lon: -3.9, lat: 57.4, t0: T.pacific - 0.1, t1: A(3), expr: [[0, 'nervous'], [LAND.NCL, 'shocked']], ...say('Scotland') }),
    follow(fc({ img: IMG.PNG, t0: T.papua + 0.35, t1: A(4), expr: [[0, 'happy'], [T.drifts, 'nervous'], [LAND.PNG, 'smug']] }), 'PNG', 1.5, 2.6),
    fc({ img: IMG.GIN, lon: -11.2, lat: 4.6, t0: T.lands - 0.1, t1: A(4), expr: [[0, 'nervous'], [LAND.PNG, 'shocked']], ...say('Guinea') }),
    fc({ img: IMG.NLD, lon: 5.15, lat: 52.15, t0: T.zee - 0.25, t1: T.nz - 0.2, expr: [[0, 'happy'], [T.zee + 0.5, 'smug']] }),
    follow(fc({ img: IMG.NZL, t0: T.nz + 0.35, t1: END + 1, expr: [[0, 'happy'], [T.hundred, 'smug'], [LAND.NZL, 'celebrating'], [T.below, 'nervous']], ...say('New Zealand', 1) }), 'NZL', -6.4, 1.2),
  ];

  // ---------------- palette: white flash -> flat colour ----------------
  const paint = (st, t, c, color, t0, t1 = 1e9, a = 0.66, fl = 0.85) => { if (t < t0 || t > t1 + 0.3) return; const k = smooth(clamp((t - t0) / (fl < 0.8 ? 0.22 : 0.12))), o = 1 - clamp((t - t1) / 0.3);
    st.fill(c, color, a * smooth(clamp((t - t0) / 0.3)) * o); st.flash(c, fl * k * (1 - smooth(clamp((t - t0 - 0.12) / 0.34)))); st.border(c, o); };
  function update(t, st) {
    st.params.baseBorder = 0.4;
    paint(st, t, 'NEWMEX', COL.NM, T.called - 0.05, TR.NM.tl);
    paint(st, t, 'USA', COL.USA, T.slides - 0.1, A(1), 0.5, 0.2);
    paint(st, t, 'MEX', COL.MEX, T.move, A(1), 0.66, 0.45);
    paint(st, t, 'NOVASC', COL.NS, T.nova, TR.NS.tl);
    paint(st, t, 'SCOTLAND', COL.SCO, T.parks - 0.05, E(2) + 0.1, 0.85); paint(st, t, 'SCOTLAND', COL.SCO, T.floats + 0.3, A(3), 0.85);
    paint(st, t, 'NCL', COL.NCL, T.ncal + 0.75, TR.NCL.tl);
    paint(st, t, 'PNG', COL.PNG, T.papua + 0.3, TR.PNG.tl);
    paint(st, t, 'GIN', COL.GIN, T.lands - 0.15, A(4));
    paint(st, t, 'NLD', COL.NLD, T.zee - 0.35, T.nz - 0.2, 0.5);
    paint(st, t, 'ZEEL', COL.ZEE, T.zee - 0.05, T.nz - 0.2, 0.8);
    paint(st, t, 'NLD', COL.NLD, T.top - 0.3, END + 1, 0.55);
    paint(st, t, 'NZL', COL.NZL, T.nz + 0.3, TR.NZL.tl);
  }

  // ---------------- 3D place names: wide heavy capitals, white = real name, coral = what it really means ----------------
  function name(ctx, camera, t, o) {
    if (t < o.t0 || t > o.t1 + 0.2) return; const p = o.key ? TR[o.key].at(t, camera) : api.project(camera, o.ll[0], o.ll[1]); if (!p[2]) return;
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
    { text: 'NEW MEXICO', ll: C.NM, key: 'NM', dy: -0.006, t0: T.called, t1: LAND.NM - 0.05, size: 0.034 },
    { text: 'MEXICO', ll: [-99.6, 19.9], t0: LAND.NM, t1: A(1), coral: 1, pop: 1, size: 0.044 },
    { text: 'NOVA SCOTIA', ll: C.NS, dy: 0.10, t0: T.nova + 0.05, t1: T.nscot - 0.2 },
    { text: 'NEW SCOTLAND', ll: C.NS, dy: 0.10, t0: T.nscot, t1: T.sails + 0.45, coral: 1, pop: 1 },
    { text: 'SCOTLAND', ll: [-3.9, 57.4], dy: -0.085, t0: T.parks, t1: E(2) + 0.1 },
    { text: 'NEW CALEDONIA', ll: C.NCL, dy: -0.13, t0: T.ncal + 0.8, t1: T.nscot2 - 0.2 },
    { text: 'NEW SCOTLAND', ll: C.NCL, dy: -0.13, t0: T.nscot2, t1: T.floats + 0.35, coral: 1, pop: 1 },
    { text: 'NEW SCOTLAND', ll: [-12.6, 58.9], t0: T.pacific + 0.3, t1: R('Scotland').t0 - 0.2, coral: 1, pop: 1, size: 0.021 },
    { text: 'NEW SCOTLAND', ll: [4.0, 55.0], t0: LAND.NCL, t1: A(3), coral: 1, pop: 1, size: 0.021 },
    { text: 'PAPUA NEW GUINEA', ll: C.PNG, dy: 0.125, t0: T.papua + 0.4, t1: T.drifts + 0.45 },
    { text: 'GUINEA', ll: [-9.5, 10.2], dy: -0.17, t0: LAND.PNG, t1: A(4), coral: 1, pop: 1, size: 0.044 },
    { text: 'ZEELAND', ll: C.ZEE, dy: 0.10, t0: T.zee, t1: T.nz - 0.25, size: 0.044 },
    { text: 'NEW ZEALAND', ll: C.NZL, dy: -0.25, t0: T.nz + 0.35, t1: FLY.NZL[0] + 0.15, size: 0.042 },
    { text: '100x BIGGER', ll: C.NZL, dy: 0.21, t0: T.hundred - 0.3, t1: FLY.NZL[0] + 0.15, coral: 1, pop: 1, size: 0.042 },
    { text: 'ZEELAND', ll: [1.4, 50.8], dy: -0.27, t0: LAND.NZL, t1: T.sea - 0.1, coral: 1, pop: 1, size: 0.05 },
    { text: 'BELOW SEA LEVEL', ll: [1.4, 50.8], dy: -0.27, t0: T.sea, t1: END + 1, coral: 1, pop: 1, size: 0.04 },
  ];
  const HOLES = [['NM', FLY.NM[0], A(1)], ...['NS', 'NCL', 'PNG', 'NZL'].map((k) => [k, FLY[k][0] - 0.05, FLY[k][0] + 0.8])];

  // the sea rises over the country that has just landed
  function flood(ctx, camera, t) {
    const k = smooth(clamp((t - T.below + 0.05) / 1.6)); if (k <= 0) return; const c = C.NZL, tr = TR.NZL;
    const pts = SH.NZL.map((r) => r.map((ll) => tr.at(t, camera, ll)));
    let y0 = 1e9, y1 = -1e9; for (const r of pts) for (const p of r) { y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }
    const y = lerp(y1, y0 + (y1 - y0) * 0.5, k); ctx.save(); ctx.beginPath(); for (const r of pts) { r.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.closePath(); } ctx.clip();
    const wave = (off) => { ctx.beginPath(); ctx.moveTo(0, H); for (let x = 0; x <= W; x += W / 60) ctx.lineTo(x, y + off + Math.sin(x / W * 26 + t * 5) * H * 0.0035); ctx.lineTo(W, H); ctx.closePath(); };
    wave(0); ctx.fillStyle = 'rgba(32,104,150,0.86)'; ctx.fill(); wave(0); ctx.lineWidth = H * 0.003; ctx.strokeStyle = 'rgba(225,245,255,0.95)'; ctx.stroke(); ctx.restore();
  }
  function drawWorld(t, ctx, camera) {
    for (const [k, t0, t1] of HOLES) F.tint(ctx, camera, t, { key: k, t0, t1, colors: ['rgba(10,16,24,0.95)', 'rgba(10,16,24,0.75)'], alpha: 0.5, fi: 0.2 });
    for (const [k, [a, b]] of Object.entries(SHOW)) TR[k].draw(ctx, camera, t, a, b);
    flood(ctx, camera, t);
    for (const c of chars) c.draw(ctx, t, camera);
    for (const n of NAMES) name(ctx, camera, t, n);
    for (const c of chars) for (const L of c.quips || []) if (t >= L.t0 && t <= L.t1) { const [lo, la] = c.posAt(t), p = c.place ? c.place(t, camera) : api.project(camera, lo, la), fh = c.size * W / c.aspect; if (p[2]) S2.drawSpeech(ctx, L.text, p[0], p[1] - fh * 0.65, fh, t - L.t0, L.t1 - t, W); }
  }
  function drawHud(t, ctx) {
    const c = caps.find((k) => t >= k.t0 && t < k.t1); if (!c) return; const fs = 0.0235 * H;
    ctx.save(); ctx.globalAlpha = clamp((t - c.t0) / 0.1); ctx.font = `700 ${fs}px Roboto`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    ctx.shadowColor = 'rgba(0,0,0,0.7)'; ctx.shadowBlur = fs * 0.2; ctx.lineWidth = fs * 0.12; ctx.strokeStyle = 'rgba(0,0,0,0.55)'; ctx.strokeText(c.text, W / 2, 0.803 * H); ctx.fillStyle = '#fff'; ctx.fillText(c.text, W / 2, 0.803 * H); ctx.restore();
  }

  const q = (t, s, g) => ({ t, s, g });
  const sfx = [q(0.35, 'whoosh_soft', -13), q(T.slides, 'slide', -15), q(LAND.NM, 'land', -12), q(T.nscot, 'pop_soft', -15), q(T.sails + 0.1, 'whoosh_soft', -14), q(LAND.NS, 'land', -12),
    q(T.nscot2, 'pop_soft', -15), q(T.floats, 'whoosh_soft', -14), q(LAND.NCL, 'land', -12), q(T.drifts + 0.1, 'whoosh_soft', -14), q(LAND.PNG, 'land', -10), q(T.hundred, 'pop_soft', -14),
    q(FLY.NZL[0], 'whoosh_soft', -13), q(LAND.NZL, 'impact', -11), q(T.below, 'splash', -14), ...[A(1), E(2), A(3), A(4), T.nz - 0.5].map((t) => q(t, 'whoosh_light', -15))];
  window.GS_MOTION = () => { const o = {}; for (const k of Object.keys(TR)) { o[k] = []; for (let t = FLY[k][0] - 0.4; t < FLY[k][1] + 0.7; t += 1 / 30) { const p = TR[k].at(t, pose(cam.at(t), W, H)); o[k].push([t, p[0], p[1]]); } } return o; };
  return { duration: END, camera: cam, sfx, T, update, drawWorld, drawHud };
}

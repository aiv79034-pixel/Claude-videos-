// BLOCKED - "Imagine that every country could block one neighbour, and whoever gets blocked disappears from the map."
// Look of tinyeats: flat colours, small flags. A block = red no-sign slams on the victim, its land shrinks away, open sea stays.
import { makeMunch } from '/engine/web/munch.js';
import { pose } from '/engine/web/camera.js';

export async function build(api) {
  const { S2, W, H } = api, { FlagChar, clamp, lerp, smooth } = S2; S2.SPEECH.style = 'round';
  const PR = '/projects/blocked/', get = async (f) => (await fetch(PR + f)).json();
  const words = await get('audio/script_words.json'), caps = await get('audio/captions.json'), lines = await get('audio/lines.json'), RT = await get('audio/reactions_timed.json');
  const SH = await get('shapes.json'), MCOL = await get('mapcolor.json'), M = makeMunch(api, { shapes: SH }), mj = M.minjerk;
  const S = (i) => lines[i].t0, A = (i) => Math.max(lines[i].t1, ...RT.filter((r) => r.after_line === i).map((r) => r.t1)) + 0.05;
  const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
  const at = (w, after = 0) => { for (const x of words) if (x.t0 >= after - 0.02 && norm(x.w) === norm(w)) return x.t0; throw new Error('word ' + w); };
  const Q = RT.slice().sort((a, b) => a.after_line - b.after_line), [qK, qN, qC, qR, qZ, qH] = Q;
  const T = { block: at('block', S(0)), blocked: at('blocked', S(0)), dis0: at('disappears', S(0)),
    nk: at('North', S(1)), blk1: at('blocks', S(1)), but: at('But', S(1)), sec: at('second', S(1)), gone: at('gone', S(1)),
    ind: at('India', S(2)), pak: at('Pakistan', S(2)), taps: at('taps', S(2)), holes: at('holes', S(2)), nep: at('Nepal', S(2)), beach: at('beach', S(2)),
    can: at('Canada', S(3)), us: at('America', S(3)), ter: at('terrible', S(3)), blk3: at('blocks', S(3)), any: at('anyway', S(3)),
    rus: at('Russia', S(4)), four: at('fourteen', S(4)), thir: at('thirteen', S(4)), reach: at('reach', S(4)), button: at('button', S(4)), dark: at('dark', S(4)),
    nz: at('New', S(5)), nob: at('Nobody', S(5)), they: at('they', S(6)), forgot: at('forgot', S(6)), draw: at('draw', S(6)), map: at('map', S(6)) };
  const END = qH.t1 + 1.3;
  const IMG = {}; for (const c of ['fr', 'be', 'kp', 'kr', 'in', 'pk', 'np', 'ca', 'us', 'ru', 'no', 'fi', 'pl', 'kz', 'mn', 'cn', 'nz', 'au']) IMG[c] = await api.image(`/assets/flags/${c}.png`);
  const PAL = ['#c49a2c', '#5673ad', '#4f9450', '#b9573b', '#8063a6', '#7fa9cc', '#d0903f'], COL = { USA: '#5673ad', MEX: '#4f9450', CAN: '#b9573b', DEU: '#c49a2c', LUX: '#3fa3b5', FRA: '#5673ad', BEL: '#d0903f', NLD: '#b9573b', POL: '#b9573b', CZE: '#7fa9cc', AUT: '#8063a6', CHE: '#b9573b', ITA: '#4f9450', DNK: '#8063a6', ESP: '#b9573b', GBR: '#8063a6', GRL: '#c9d6de', IRL: '#4f9450', MCO: '#c4504f', RUS: '#8063a6', EST: '#3fa3b5', IND: '#4f9450', CHN: '#b9573b', BTN: '#d0903f', PRK: '#c4504f', NPL: '#7fa9cc', BGD: '#5673ad', KAZ: '#c49a2c', MNG: '#7fa9cc', KOR: '#5673ad', MMR: '#c49a2c', PAK: '#5673ad', FIN: '#c49a2c', LVA: '#c49a2c', LTU: '#4f9450', UKR: '#4f9450', BLR: '#d0903f', JPN: '#4f9450' };
  Object.assign(COL, { PAK: '#c49a2c', NZL: '#c49a2c', AUS: '#b9573b', KOR: '#5673ad', NPL: '#c4504f', KAS: '#c49a2c' });
  const colorOf = (c) => COL[c] || PAL[(MCOL[c] || 1) - 1], CODES = Object.keys(api.manifest.registry.countries).filter((c) => c !== 'ATA');
  const P = (cam, lo, la) => api.project(cam, lo, la);

  // when each country goes: [stamp hits, land shrinks away]
  const G = { BEL: T.dis0 + 0.1, PRK: T.gone - 0.05, KOR: T.gone - 0.05, IND: T.taps + 0.45, PAK: T.taps, USA: T.blk3 + 0.55, RUS: T.dark - 0.15, NZL: T.draw };
  const DUR = 0.75, HIT = 0.42;
  const cam = api.camera([
    { t: 0, lon: 8, lat: 34, globe: 0.46 },
    { from: 0.25, t: 1.15, lon: 4, lat: 48.6, span: 1150, ease: 'dive', drift: { zoom: 2.0 } },
    { from: A(0) + 0.1, t: T.nk + 0.55, lon: 127.4, lat: 37.9, span: 1250, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 1.6 } },
    { from: A(1), t: T.ind + 0.6, lon: 76.5, lat: 24.5, span: 3500, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 1.4 } },
    { from: T.nep - 0.35, t: T.nep + 0.6, lon: 84.1, lat: 27.6, span: 1100, ease: 'soft', path: 'direct', drift: { zoom: 1.8 } },
    { from: A(2), t: T.can + 0.7, lon: -98, lat: 47, span: 5600, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 1.4 } },
    { from: A(3), t: T.rus + 0.65, lon: 92, lat: 56, span: 8800, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 1.2 } },
    { from: A(4), t: T.nz + 0.6, lon: 172.8, lat: -41, span: 1900, ease: 'soft', path: 'level', rho: 1.0, drift: { zoom: 1.6 } },
    { from: A(5), t: T.forgot, lon: 156, lat: -33, span: 4900, ease: 'soft', path: 'direct', drift: { zoom: 1.2 } },
  ]);

  const L = {}; for (const c of ['PRK', 'KOR', 'IND', 'PAK', 'USA', 'RUS', 'NZL']) L[c] = await M.land(c, colorOf(c), 0.78, { cap: 0.4 });
  const PIV = { PRK: [127, 40.2], KOR: [127.8, 36.4], IND: [79, 22.5], PAK: [69.5, 30], USA: [-99, 40], RUS: [96, 62], NZL: [172.5, -41.5] };
  let sd = 1; const fc = (o) => new FlagChar({ seed: sd++, size: 0.17, ...o });
  const chars = [
    fc({ img: IMG.fr, lon: 2.0, lat: 46.9, size: 0.2, t0: 0.9, t1: A(0) + 0.15, expr: [[0, 'happy'], [T.block, 'smug'], [G.BEL + 0.5, 'celebrating']] }),
    fc({ img: IMG.be, lon: 4.7, lat: 50.75, size: 0.13, t0: 1.05, t1: G.BEL + 0.3, expr: [[0, 'happy'], [T.blocked, 'confused'], [G.BEL - HIT, 'shocked']] }),
    fc({ img: IMG.kp, lon: 126.6, lat: 40.3, size: 0.19, t0: T.nk - 0.05, t1: G.PRK + 0.25, expr: [[0, 'smug'], [T.blk1 - 0.1, 'angry'], [T.but + 0.3, 'confused'], [T.sec, 'shocked']] }),
    fc({ img: IMG.in, lon: 79, lat: 21.5, size: 0.2, t0: T.ind, t1: G.IND + 0.25, expr: [[0, 'smug'], [T.taps - 0.5, 'angry'], [G.IND - 0.2, 'shocked']] }),
    fc({ img: IMG.pk, lon: 68.3, lat: 29.8, size: 0.17, t0: T.pak, t1: G.PAK + 0.25, expr: [[0, 'smug'], [T.taps - 0.5, 'angry'], [G.PAK - 0.2, 'shocked']] }),
    fc({ img: IMG.np, lon: 84.1, lat: 28.3, size: 0.23, shape: 'nepal', t0: T.nep, t1: A(2) + 0.1, expr: [[0, 'confused'], [T.beach - 0.05, 'celebrating']], talk: [[qN.t0, qN.t1]] }),
    fc({ img: IMG.ca, lon: -104, lat: 57, size: 0.2, t0: T.can, t1: A(3) + 0.05, expr: [[0, 'happy'], [T.us - 0.2, 'confused'], [T.ter - 0.4, 'sad'], [T.blk3 - 0.05, 'nervous'], [qC.t0, 'sad']], talk: [[qC.t0, qC.t1]] }),
    fc({ img: IMG.us, lon: -98, lat: 40, size: 0.2, t0: T.us, t1: G.USA + 0.25, expr: [[0, 'happy'], [T.ter, 'smug'], [G.USA - HIT, 'shocked']] }),
    fc({ img: IMG.nz, lon: 172.4, lat: -42.2, size: 0.2, t0: T.nz + 0.1, t1: 1e9, expr: [[0, 'confused'], [T.nob, 'happy'], [qZ.t0 - 0.15, 'celebrating'], [S(6), 'confused'], [T.forgot, 'nervous'], [G.NZL, 'shocked'], [qH.t0 - 0.1, 'sad']], talk: [[qZ.t0, qZ.t1], [qH.t0, qH.t1]], moves: [{ t0: S(6) - 0.05, t1: S(6) + 0.75, lon: 161.5, lat: -45, arc: 0.03 }] }),
    fc({ img: IMG.au, lon: 144, lat: -26, size: 0.17, t0: T.forgot - 0.35, t1: 1e9, expr: [[0, 'smug'], [G.NZL + 0.3, 'confused']] }),
    ...[['pl', 19, 50.5], ['fi', 24, 66], ['kz', 66, 46], ['mn', 104, 44.5], ['cn', 122, 36]].map(([c, lo, la], i) => fc({ img: IMG[c], lon: lo, lat: la, size: 0.115, t0: T.four + 0.1 + i * 0.13, t1: A(4) + 0.1, expr: [[0, 'happy'], [T.reach - 0.2 + i * 0.05, 'angry'], [G.RUS + 0.4, 'celebrating']] })),
  ];
  // two that stay for one more line after their land is gone: they hang over the sea
  const kr = fc({ img: IMG.kr, lon: 128, lat: 35.9, size: 0.18, t0: T.nk + 0.3, t1: qK.t1 + 0.1, expr: [[0, 'happy'], [T.blk1, 'shocked'], [T.but, 'angry'], [T.sec + 0.1, 'smug'], [G.KOR, 'shocked']], talk: [[qK.t0, qK.t1]] });
  const ru = fc({ img: IMG.ru, lon: 96, lat: 62, size: 0.22, t0: T.rus + 0.15, t1: qR.t1 + 0.1, expr: [[0, 'smug'], [T.thir, 'confused'], [T.reach, 'nervous'], [G.RUS - 0.3, 'shocked']], talk: [[qR.t0, qR.t1]] }); chars.push(kr, ru);
  const STAMP = [['BEL', 4.7, 50.75, 0.12, T.blocked], ['KOR', 128, 35.9, 0.15, T.blk1 + 0.15], ['PRK', 126.6, 40.3, 0.15, T.sec], ['PAK', 68.3, 29.8, 0.15], ['IND', 79, 21.5, 0.17], ['USA', -98, 40, 0.18], ['RUS', 96, 62, 0.2, T.button]];

  function update(t, st) {
    st.params.baseBorder = 0.75; st.params.borderPx = 2.0; st.params.exposure = 1.0; st.params.tintMax = 0.4;
    const k = smooth((t - 0.3) / 0.5); for (const c of CODES) st.fill(c, colorOf(c), 0.78 * k);
    const pulse = (c, t0) => { const a = smooth((t - t0) / 0.1) * (1 - smooth((t - t0 - 0.12) / 0.35)); if (a > 0) st.flash(c, 0.8 * a); };
    pulse('FRA', 0.9); pulse('PRK', T.nk - 0.05); pulse('KOR', T.nk + 0.3); pulse('IND', T.ind); pulse('PAK', T.pak); pulse('NPL', T.nep); pulse('CAN', T.can); pulse('USA', T.us); pulse('RUS', T.rus + 0.15); pulse('NZL', T.nz + 0.1);
    for (const c in G) if (t >= G[c]) { st.fill(c, colorOf(c), 0); st.sea(c, 1); }
    if (t >= G.IND) st.sea('KAS', 1);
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
    { text: 'NORTH KOREA', ll: [126.6, 40.3], dy: 0.078, t0: T.nk, t1: T.sec - 0.2, size: 0.032 },
    { text: 'SOUTH KOREA', ll: [128, 35.9], dy: 0.078, t0: T.nk + 0.35, t1: T.sec - 0.2, size: 0.032 },
    { text: 'INDIA', ll: [79, 21.5], dy: 0.078, t0: T.ind + 0.05, t1: G.PAK - 0.25, size: 0.038 },
    { text: 'PAKISTAN', ll: [68.3, 29.8], dx: 0.03, dy: 0.062, t0: T.pak + 0.05, t1: G.PAK - 0.25, size: 0.03 },
    { text: 'NEPAL', ll: [84.1, 28.3], dy: 0.135, t0: T.nep + 0.1, t1: A(2) - 0.05, size: 0.05, pop: 1 },
    { text: 'CANADA', ll: [-104, 57], dy: 0.078, t0: T.can + 0.05, t1: T.blk3, size: 0.04 },
    { text: 'AMERICA', ll: [-98, 40], dy: 0.078, t0: T.us + 0.05, t1: G.USA - HIT, size: 0.04 },
    { text: 'RUSSIA', ll: [96, 62], dy: -0.072, t0: T.rus + 0.2, t1: T.reach, size: 0.04 },
    { text: '14 NEIGHBOURS', xy: [W / 2, H * 0.135], t0: T.four, t1: T.thir - 0.2, size: 0.044, pop: 1, rz: 0 },
    { text: '13 NEIGHBOURS', xy: [W / 2, H * 0.135], t0: T.thir, t1: T.button, size: 0.044, coral: 1, pop: 1, rz: 0 },
    { text: 'NEW ZEALAND', ll: [172.4, -42.2], dy: 0.105, t0: T.nz + 0.15, t1: S(6) - 0.1, size: 0.044 },
  ];
  // the no-sign: lands with a slam, then leaves together with the country
  function stamp(ctx, c, t, [code, lo, la, size, t0]) {
    const s0 = t0 ?? G[code] - HIT, e = G[code] + 0.25; if (t < s0 || t > e) return; const p = P(c, lo, la); if (!p[2]) return;
    const a = clamp((t - s0) / 0.16), z = (1 + 1.5 * (1 - a) ** 2) * (1 + 0.1 * Math.sin(clamp((t - s0 - 0.16) / 0.2) * Math.PI)) * (1 - smooth((t - G[code]) / 0.25)), r = size * W * 0.5 * z; if (r < 1) return;
    ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(-0.12); ctx.globalAlpha = a; const g = () => { ctx.beginPath(); ctx.arc(0, 0, r, 0, 7); ctx.moveTo(-r * 0.7, -r * 0.7); ctx.lineTo(r * 0.7, r * 0.7); };
    ctx.shadowColor = 'rgba(0,0,0,0.5)'; ctx.shadowBlur = r * 0.2; g(); ctx.lineWidth = r * 0.34; ctx.strokeStyle = '#111'; ctx.stroke(); ctx.shadowColor = 'transparent'; g(); ctx.lineWidth = r * 0.23; ctx.strokeStyle = '#ef3b2f'; ctx.stroke(); ctx.restore();
  }
  const say = (ctx, t, q, ll, size, asp, t1, c) => { if (t > q.t0 && t < t1) { const p = P(c, ...ll); S2.drawSpeech(ctx, q.text, p[0], p[1] - size * W / asp * 0.68, W * 0.125, t - q.t0, t1 - t, W); } };
  function drawWorld(t, ctx, c) {
    for (const k in L) { const x = (t - G[k]) / DUR; if (x < 0 || x >= 1) continue; const m = P(c, ...PIV[k]), z = (1 + 0.09 * Math.sin(Math.PI * clamp(x / 0.3))) * (1 - smooth((x - 0.15) / 0.85)), a = 0.5 * mj(x) * (k === 'PRK' || k === 'PAK' ? -1 : 1), ca = Math.cos(a) * z, sa = Math.sin(a) * z;
      M.piece(ctx, L[k], (ll) => { const p = P(c, ...ll), u = p[0] - m[0], v = p[1] - m[1]; return [m[0] + u * ca - v * sa, m[1] + u * sa + v * ca]; }, { n: 16, shadow: 0.5 * Math.sin(Math.PI * x), line: 2.4 }); }
    for (const k of chars) k.draw(ctx, t, c);
    for (const s of STAMP) stamp(ctx, c, t, s);
    say(ctx, t, qK, [128, 35.9], 0.18, 1.5, qK.t1 + 0.15, c); say(ctx, t, qN, [84.1, 28.3], 0.23, 0.8, A(2) + 0.1, c); say(ctx, t, qC, [-104, 57], 0.2, 1.5, A(3) + 0.05, c);
    say(ctx, t, qR, [96, 62], 0.22, 1.5, qR.t1 + 0.15, c); say(ctx, t, qZ, [172.4, -42.2], 0.2, 1.5, A(5) + 0.05, c); say(ctx, t, qH, [161.5, -45], 0.2, 1.5, END + 1, c);
    for (const n of NAMES) name(ctx, c, t, n);
  }
  function drawHud(t, ctx) {
    const c = caps.find((k) => t >= k.t0 && t < k.t1); if (!c) return; const fs = 0.0235 * H;
    ctx.save(); ctx.globalAlpha = clamp((t - c.t0) / 0.1); ctx.font = `700 ${fs}px Roboto`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    ctx.shadowColor = 'rgba(0,0,0,0.7)'; ctx.shadowBlur = fs * 0.2; ctx.lineWidth = fs * 0.12; ctx.strokeStyle = 'rgba(0,0,0,0.55)'; ctx.strokeText(c.text, W / 2, 0.803 * H); ctx.fillStyle = '#fff'; ctx.fillText(c.text, W / 2, 0.803 * H); ctx.restore();
  }
  const q = (t, s, g) => ({ t, s, g });
  const sfx = [q(0.3, 'whoosh_soft', -13), ...STAMP.map((s) => q(s[4] ?? G[s[0]] - HIT, 'pop_soft', -10)), ...['BEL', 'PRK', 'PAK', 'IND', 'USA', 'RUS', 'NZL'].map((c) => q(G[c] + 0.1, 'popslide', -12)), q(G.PRK, 'boom_soft', -13), q(G.RUS, 'boom_soft', -11),
    ...[A(0), A(1), T.nep - 0.35, A(2), A(3), A(4), A(5)].map((t) => q(t, 'whoosh_light', -14))];
  return { duration: END, camera: cam, sfx, T: { ...T, G, END }, update, drawWorld, drawHud };
}

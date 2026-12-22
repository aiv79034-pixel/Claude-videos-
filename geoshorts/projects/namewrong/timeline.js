// NAMEWRONG — "Imagine that every country on Earth grew every time someone got its name wrong."
// Our GeoShorts look (globe, flags flowing into countries, flag characters) + the GeoFlow fonts (user rule 2026-12-22):
// pencil highlighter place names, glowing Roboto/Poppins words out of the camera, Roboto captions, no text boxes.
import { makeFlow, FC as FCOL, HL } from '/engine/web/flow.js';

export async function build(api) {
  const { S2 } = api;
  const { FlagChar, clamp, lerp, smooth } = S2; const back = (x, s = 2.2) => { x = Math.min(1, Math.max(0, x)); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2; };
  S2.SPEECH.style = 'flow';
  const W = api.W, H = api.H, PR = '/projects/namewrong/';
  const get = async (f) => (await fetch(PR + f)).json();
  const words = await get('audio/script_words.json'), caps = await get('audio/captions.json'), lines = await get('audio/lines.json');
  const RT = await get('audio/reactions_timed.json');
  const E = (i) => lines[i].t1, S = (i) => lines[i].t0;
  const A = (i) => Math.max(E(i), ...RT.filter((r) => r.after_line === i).map((r) => r.t1)) + 0.05;
  const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
  const at = (w, after = 0) => { for (const x of words) if (x.t0 >= after && norm(x.w) === norm(w)) return x.t0; throw new Error('word ' + w); };
  const R = (c) => RT.find((r) => r.country === c);
  const T = {
    wrong: at('wrong'),
    england: at('England', S(1)), england2: at('England', at('UK') + 0.1), swallows: at('swallows', S(1)), scotland: at('Scotland', S(1)), wales: at('Wales', S(1)), nireland: at('Northern', S(1)),
    nl: at('Netherlands', S(2)), holland: at('Holland', S(2)), puffs: at('puffs', S(2)), belgium: at('Belgium', S(2)),
    japan: at('Japan', S(3)), nippon: at('Nippon', S(3)), japan2: at('Japan', at('says', S(3))), china: at('China', S(3)),
    germany: at('Germany', S(4)), deutsch: at('Deutschland', S(4)), allem: at('Allemagne', S(4)), alem: at('Alemania', S(4)),
    everyone: at('Everyone', S(5)), grows5: at('grows', S(5)),
    austria: at('Austria', S(6)), australia: at('Australia', S(6)), australia2: at('Australia', at('Australia', S(6)) + 0.1), vienna: at('Vienna', S(6)),
    usa: at('USA', S(7)), america: at('America', S(7)), canada: at('Canada', S(8)), brazil: at('Brazil', S(8)),
    america2: at('America', S(9)), right: at('right', S(9)),
  };
  const END = Math.max(E(9), RT[RT.length - 1].t1) + 1.6;
  const SH = await get('shapes.json');
  const F = makeFlow(api, { shapes: SH });
  const ctr = (k) => { let a = 1e9, b = -1e9, c = 1e9, d = -1e9; for (const r of SH[k]) for (const [x, y] of r) { a = Math.min(a, x); b = Math.max(b, x); c = Math.min(c, y); d = Math.max(d, y); } return [(a + b) / 2, (c + d) / 2]; };
  const C = {}; for (const k of Object.keys(SH)) C[k] = ctr(k);

  // ---------------- flags ----------------
  const FCODE = { ENGLAND: 'gb-eng', SCOTLAND: 'gb-sct', WALES: 'gb-wls', UK: 'gb', NLD: 'nl', BEL: 'be', JPN: 'jp', CHN: 'cn', DEU: 'de', FRA: 'fr', AUT: 'at', AUS: 'au', USA: 'us', BRA: 'br' };
  const FL = await api.flags(['GB-ENG', 'NL', 'JP', 'DE', 'AU', 'US']);
  const IMG = {}; for (const [k, c] of Object.entries(FCODE)) IMG[k] = await api.image(`/assets/flags/${c}.png`);
  const LOOK = { alpha: 0.88, wave: 1.8, terrain: 0.3 };
  const BB = { ENG: [-6.5, 2.0, 49.8, 60.9], NLD: [3.2, 7.3, 49.4, 53.6], JPN: [104, 146, 22, 46], DEU: [-2, 24, 42, 57], AUS: [9.4, 17.3, 46.3, 49.1], AUSL: [113, 154, -44, -10], USA: [-130, -60, -40, 60] };

  // ---------------- camera (our GeoShorts style) ----------------
  const cam = api.camera([
    { t: 0, lon: 0, lat: 40, globe: 0.5, drift: { pan: [3, 0] } },
    { from: 0.4, t: E(0), lon: -2, lat: 48, globe: 0.55, ease: 'soft', path: 'direct' },
    { from: E(0) + 0.05, t: T.england + 0.4, lon: -3.0, lat: 54.6, span: 1250, tilt: 14, ease: 'dive', drift: { zoom: 1.0 } },
    { from: A(1), t: T.nl + 0.4, lon: 5.0, lat: 51.7, span: 640, tilt: 16, ease: 'ref', rho: 1.4, drift: { zoom: 1.2 } },
    { from: A(2), t: T.japan + 0.4, lon: 126, lat: 36.5, span: 3700, tilt: 12, ease: 'ref', rho: 1.3, drift: { zoom: 1.0 } },
    { from: A(3), t: T.germany + 0.4, lon: 10.4, lat: 50.6, span: 1900, tilt: 14, ease: 'ref', rho: 1.3, drift: { zoom: 0.8 } },
    { from: T.everyone - 0.1, t: T.grows5 + 0.6, lon: 10.4, lat: 50.2, span: 2800, tilt: 12, ease: 'soft', path: 'direct', drift: { zoom: 0.8 } },
    { from: A(5), t: T.austria + 0.4, lon: 134, lat: -26, span: 5000, tilt: 10, ease: 'ref', rho: 1.3, drift: { zoom: 0.8 } },
    { from: T.australia2 + 0.15, t: T.vienna + 0.4, lon: 15, lat: 46, span: 5600, tilt: 10, ease: 'ref', rho: 1.4, drift: { zoom: 1.0 } },
    { from: A(6), t: T.usa + 0.4, lon: -97, lat: 38, span: 5200, tilt: 10, ease: 'ref', rho: 1.3, drift: { zoom: 0.8 } },
    { from: S(8) - 0.1, t: T.brazil + 0.4, lon: -78, lat: 8, globe: 0.6, ease: 'soft', path: 'direct', drift: { pan: [-0.6, 0] } },
  ]);

  // ---------------- characters (react with written + voiced quips) ----------------
  let sd = 1; const fc = (o) => new FlagChar(Object.assign({ seed: sd++ }, o, { size: (o.size || 0.12) * 1.6 }));
  const say = (r, color, extra = 0.45) => (r ? { talk: [[r.t0, r.t1]], label: [{ t0: r.t0, t1: r.t1 + extra, text: r.text, color }] } : {});
  const chars = [
    fc({ img: IMG.SCOTLAND, lon: -4.2, lat: 57.0, t0: T.scotland - 0.1, t1: A(1), refSpan: 1250, expr: [[0, 'nervous'], [R('Scotland').t0, 'angry']], ...say(R('Scotland'), HL.cyan) }),
    fc({ img: IMG.ENGLAND, lon: -1.3, lat: 52.6, t0: T.england - 0.1, t1: A(1), refSpan: 1250, expr: [[0, 'happy'], [T.swallows, 'smug']], ...say(R('England'), HL.yellow) }),
    fc({ img: IMG.BEL, lon: 3.3, lat: 50.0, t0: T.belgium - 0.2, t1: A(2), refSpan: 640, expr: [[0, 'nervous'], [R('Belgium').t0, 'angry']], ...say(R('Belgium'), HL.yellow) }),
    fc({ img: IMG.NLD, lon: 5.6, lat: 52.5, moves: [{ t0: T.puffs + 0.4, t1: T.belgium + 0.05, lon: 4.6, lat: 51.4, arc: 0.12 }], t0: T.nl - 0.1, t1: A(2), refSpan: 640, expr: [[0, 'happy'], [T.puffs, 'smug']], ...say(R('Netherlands'), HL.orange) }),
    fc({ img: IMG.CHN, lon: 108, lat: 31, t0: T.china - 0.3, t1: A(3), refSpan: 3700, expr: [[0, 'shocked'], [R('China').t0, 'confused']], ...say(R('China'), HL.yellow) }),
    fc({ img: IMG.JPN, lon: 138.5, lat: 37.5, moves: [{ t0: T.china - 0.6, t1: T.china + 0.3, lon: 129, lat: 37.5 }], t0: T.japan - 0.1, t1: A(3), refSpan: 3700, expr: [[0, 'happy'], [T.japan2, 'smug']], ...say(R('Japan'), HL.pink) }),
    fc({ img: IMG.FRA, lon: 2.4, lat: 47.5, t0: T.everyone, t1: A(5), refSpan: 2800, expr: [[0, 'shocked']], ...say(R('France'), HL.cyan) }),
    fc({ img: IMG.DEU, lon: 10.4, lat: 51.3, t0: T.germany - 0.1, t1: A(5), refSpan: 2800, expr: [[0, 'happy'], [T.grows5, 'smug']], ...say(R('Germany'), HL.yellow) }),
    fc({ img: IMG.AUS, lon: 134, lat: -25, t0: T.australia - 0.1, t1: T.australia2 + 0.3, refSpan: 5000, expr: [[0, 'celebrating']] }),
    fc({ img: IMG.AUT, lon: 9.5, lat: 50.5, t0: T.vienna - 0.2, t1: A(6), refSpan: 5600, expr: [[0, 'shocked'], [R('Austria').t0, 'angry']], ...say(R('Austria'), HL.pink) }),
    fc({ img: IMG.AUS, lon: 19.5, lat: 45.5, t0: R('Australia').t0 - 0.3, t1: A(6), refSpan: 5600, expr: [[0, 'smug']], ...say(R('Australia'), HL.yellow) }),
    fc({ img: IMG.USA, lon: -98, lat: 39, t0: T.usa - 0.1, t1: END + 1, refSpan: 5200, expr: [[0, 'happy'], [S(8), 'celebrating']], ...say(R('USA'), HL.cyan) }),
    fc({ img: IMG.BRA, lon: -48, lat: -16, t0: T.brazil - 0.2, t1: END + 1, refSpan: 9000, expr: [[0, 'shocked'], [R('Brazil').t0, 'angry']], ...say(R('Brazil'), HL.lime) }),
  ];
  const captions = F.captions(caps);

  // ---------------- palette (flags flowing into countries, growth fronts) ----------------
  const CA = ['MEX', 'GTM', 'BLZ', 'HND', 'SLV', 'NIC', 'CRI', 'PAN', 'CUB', 'DOM', 'HTI', 'JAM', 'BHS'];
  const SA = ['COL', 'VEN', 'GUY', 'SUR', 'ECU', 'PER', 'BRA', 'BOL', 'PRY', 'URY', 'ARG', 'CHL'];
  const DE_N = ['FRA', 'POL', 'CZE', 'AUT', 'CHE', 'NLD', 'BEL', 'LUX', 'DNK', 'ITA', 'SVK', 'HUN', 'SVN', 'HRV', 'LTU', 'LVA', 'SWE', 'GBR', 'ESP', 'BLR', 'UKR', 'ROU', 'SRB', 'BIH', 'IRL', 'NOR'];
  const has = (c) => { try { api.id(c); return true; } catch (e) { return false; } };
  const grows = (st, codes, flag, bb, seed, r, noise = 120) => { for (const c of codes) { if (!has(c)) continue; st.flagFill(c, flag, LOOK.alpha, LOOK.wave, bb, LOOK.terrain); st.grow(c, { seed, radius: r, noise, feather: 40 }); st.border(c, 1); } };
  const flagIn = (st, t, c, flag, t0, bb, t1 = 1e9) => { if (t < t0 || t > t1) return; st.flagFill(c, flag, LOOK.alpha * smooth(clamp((t - t0) / 0.35)) * (t > t1 - 0.3 ? clamp((t1 - t) / 0.3) : 1), LOOK.wave, bb, LOOK.terrain); st.border(c, 1); };

  // lift times (the country is picked up off the map and does exactly what the narrator says)
  const LIFT = { ENG: T.swallows - 0.15, NLD: T.puffs - 0.1, JPN: T.japan2 - 0.05, DEU: T.grows5 - 0.2, AUS: T.australia2 - 0.1, USA: S(8) - 0.05 };
  function update(t, st) {
    st.params.baseBorder = 0.45;
    flagIn(st, t, 'ENGLAND', FL['GB-ENG'], T.england - 0.1, BB.ENG, LIFT.ENG + 0.05);
    flagIn(st, t, 'NLD', FL.NL, T.nl - 0.1, BB.NLD, LIFT.NLD + 0.05);
    flagIn(st, t, 'JPN', FL.JP, T.japan - 0.1, BB.JPN, LIFT.JPN + 0.05);
    flagIn(st, t, 'DEU', FL.DE, T.germany - 0.1, BB.DEU, LIFT.DEU + 0.05);
    flagIn(st, t, 'AUS', FL.AU, T.australia - 0.1, BB.AUSL, LIFT.AUS + 0.05);
    flagIn(st, t, 'USA', FL.US, T.usa - 0.1, BB.USA, LIFT.USA + 0.05);
  }

  // the lifted countries: keyframes [{t, at, sx, sy, lift}] in the shape's own km (pivot = its centre)
  const K = (t, at, s, lift, extra = {}) => ({ t, at, sx: Array.isArray(s) ? s[0] : s, sy: Array.isArray(s) ? s[1] : s, lift, ...extra });
  const L = LIFT, ENGC = C.ENG;
  const SHAPES = [
    // 1. England eats Scotland, Wales and N. Ireland (each one gets sucked in), gulping bigger each time
    { key: 'SCO', img: IMG.SCOTLAND, t0: T.england, t1: T.scotland + 0.6, keys: [K(0, C.SCO, 1, 0), K(T.scotland, C.SCO, 1, 0.3), K(T.scotland + 0.5, ENGC, 0.05, 0.6, { ease: 'out' })] },
    { key: 'WLS', img: IMG.WALES, t0: T.england, t1: T.wales + 0.6, keys: [K(0, C.WLS, 1, 0), K(T.wales, C.WLS, 1, 0.3), K(T.wales + 0.5, ENGC, 0.05, 0.6, { ease: 'out' })] },
    { key: 'NIR', img: IMG.UK, t0: T.england, t1: T.nireland + 0.7, keys: [K(0, C.NIR, 1, 0), K(T.nireland, C.NIR, 1, 0.3), K(T.nireland + 0.6, ENGC, 0.05, 0.6, { ease: 'out' })] },
    { key: 'ENG', img: IMG.ENGLAND, t0: L.ENG, t1: A(1) + 0.2, keys: [K(L.ENG, ENGC, 1, 0), K(L.ENG + 0.3, ENGC, 1.06, 0.5),
      K(T.scotland + 0.5, ENGC, 1.12, 0.5), K(T.scotland + 0.65, ENGC, [1.22, 1.16], 0.5, { ease: 'back' }),
      K(T.wales + 0.5, ENGC, 1.24, 0.5), K(T.wales + 0.65, ENGC, [1.34, 1.28], 0.5, { ease: 'back' }),
      K(T.nireland + 0.6, ENGC, 1.36, 0.5), K(T.nireland + 0.8, [-2.4, 53.6], [1.5, 1.45], 0.2, { ease: 'back' })] },
    // 2. the Netherlands puffs up and sits right on Belgium (lift, inflate, carry, squash-land)
    { key: 'NLD', img: IMG.NLD, t0: L.NLD, t1: A(2) + 0.2, keys: [K(L.NLD, C.NLD, 1, 0), K(L.NLD + 0.3, C.NLD, 1.35, 1, { ease: 'out' }),
      K(L.NLD + 0.55, C.NLD, 1.95, 1, { ease: 'back' }), K(T.belgium - 0.05, [4.6, 50.75], 1.9, 1),
      K(T.belgium + 0.12, [4.6, 50.6], [2.15, 1.6], 0, { ease: 'out' }), K(T.belgium + 0.4, [4.6, 50.65], 1.9, 0, { ease: 'back' })] },
    // 3. Japan grows with every tourist who says "Japan", then pushes into China
    { key: 'JPN', img: IMG.JPN, t0: L.JPN, t1: A(3) + 0.2, keys: [K(L.JPN, C.JPN, 1, 0), K(L.JPN + 0.15, C.JPN, 1.2, 0.4, { ease: 'back' }),
      K(L.JPN + 0.4, C.JPN, 1.4, 0.45, { ease: 'back' }), K(L.JPN + 0.65, C.JPN, 1.6, 0.5, { ease: 'back' }), K(L.JPN + 0.9, C.JPN, 1.8, 0.5, { ease: 'back' }),
      K(T.china - 0.5, [134, 36.5], 1.9, 0.5), K(T.china + 0.2, [124, 36], 2.3, 0.15, { ease: 'out' })] },
    // 4. Germany grows in every direction at once
    { key: 'DEU', img: IMG.DEU, t0: L.DEU, t1: A(5) + 0.2, keys: [K(L.DEU, C.DEU, 1, 0), K(L.DEU + 0.3, C.DEU, 1.12, 0.4), K(L.DEU + 1.8, C.DEU, 3.0, 0.35, { ease: 'out' })] },
    // 5. Australia grows and flies all the way to Vienna
    { key: 'AUS', img: IMG.AUS, t0: L.AUS, t1: A(6) + 0.2, keys: [K(L.AUS, C.AUS, 1, 0), K(L.AUS + 0.35, C.AUS, 1.15, 1, { ease: 'out' }),
      K(T.vienna - 0.1, [16.37, 47.0], 1.15, 1), K(T.vienna + 0.15, [16.37, 46.8], [1.3, 1.0], 0, { ease: 'out' }), K(T.vienna + 0.45, [16.37, 46.9], 1.18, 0, { ease: 'back' })] },
    // 6. the USA stretches from Canada all the way down to Brazil
    { key: 'USA', img: IMG.USA, t0: L.USA, t1: END + 1, keys: [K(L.USA, C.USA, 1, 0), K(L.USA + 0.3, C.USA, 1.05, 0.4),
      K(T.canada + 0.1, [-98, 47], [1.15, 1.9], 0.4, { ease: 'out' }), K(T.brazil + 0.3, [-90, 27], [1.3, 3.6], 0.3, { ease: 'out' }), K(T.brazil + 0.6, [-90, 27], [1.28, 3.5], 0.2, { ease: 'back' })] },
  ];
  const HOLES = [['NLD', L.NLD + 0.25, A(2)], ['JPN', T.china - 0.4, A(3)], ['AUS', L.AUS + 0.3, T.australia2 + 1.2]];
  const TOURIST = [[0, 141, 43], [0.25, 136, 33.5], [0.5, 144, 38], [0.75, 131, 36]];   // "Japan!" bubbles around Japan

  // ---------------- 2D: pencil place names, words out of the camera ----------------
  function drawWorld(t, ctx, camera) {
    const place = (text, ll, t0, t1, color, size = 0.034) => {
      if (t < t0 || t > t1 + 0.3) return; const p = api.project(camera, ll[0], ll[1]); if (!p[2]) return;
      const k = clamp((t - t0) / 0.45), n = Math.ceil(text.length * k), fade = 1 - clamp((t - t1) / 0.3);
      F.pencilText(ctx, text.slice(0, n), p[0], p[1], Math.round(size * H), color, { alpha: fade });
    };
    for (const [k, t0, t1] of HOLES) F.tint(ctx, camera, t, { key: k, t0, t1, colors: ['rgba(8,14,24,0.95)', 'rgba(8,14,24,0.7)'], alpha: 0.55, fi: 0.3 });
    for (const sh of SHAPES) F.liftShape(ctx, camera, t, { ...sh, center: C[sh.key] });
    TOURIST.forEach(([dt, lo, la], i) => {   // tourists keep saying "Japan"
      const t0 = LIFT.JPN + dt; if (t < t0 || t > t0 + 0.9) return; const p = api.project(camera, lo, la); if (!p[2]) return;
      const k = back((t - t0) / 0.2), a = 1 - clamp((t - t0 - 0.6) / 0.3);
      F.mainText(ctx, '"Japan!"', p[0], p[1] - (t - t0) * 40 * api.H / 1920, Math.max(1, Math.round(0.034 * api.H * k)), [HL.yellow, HL.cyan, HL.pink, HL.lime][i], { alpha: a });
    });
    place('England', [-0.6, 51.1], T.england, A(1), HL.yellow, 0.04);
    place('Scotland', [-2.6, 55.7], T.scotland, A(1), HL.cyan, 0.04);
    place('Wales', [-5.3, 51.35], T.wales, A(1), HL.lime, 0.034);
    place('N. Ireland', [-7.2, 54.0], T.nireland, A(1), HL.pink, 0.034);
    place('Netherlands', [6.9, 53.55], T.nl, A(2), HL.orange, 0.04);
    place('Belgium', [4.5, 49.75], T.belgium, A(2), HL.cyan, 0.04);
    place('Japan', [141.5, 41.5], T.japan, A(3), HL.yellow, 0.042);
    place('China', [110, 30], T.china, A(3), HL.cyan, 0.042);
    place('Germany', [12.2, 49.3], T.germany, A(5), HL.yellow, 0.04);
    place('Australia', [134, -29], T.australia, T.australia2 + 0.4, HL.yellow, 0.04);
    place('Austria', [12.2, 46.75], T.vienna - 0.2, A(6), HL.pink, 0.04);
    place('Vienna', [16.8, 47.35], T.vienna, A(6), HL.yellow, 0.034);
    place('USA', [-96, 33.5], T.usa, END + 1, HL.yellow, 0.044);
    place('Canada', [-104, 57], T.canada, END + 1, HL.cyan, 0.034);
    place('Brazil', [-52, -14], T.brazil, END + 1, HL.lime, 0.034);
    for (const ch of chars) ch.draw(ctx, t, camera);
    // words out of the camera / typed with glow
    F.flyWord(ctx, camera, t, { text: 'WRONG?', lon: -2, lat: 48, dy: -0.12, t0: T.wrong - 0.05, t1: E(0) - 0.1, glow: FCOL.glowRed, size: 0.095, rz: -4 });
    F.flyWord(ctx, camera, t, { text: '"ENGLAND"', lon: -2.5, lat: 55.5, dy: -0.14, t0: T.england2 - 0.05, t1: T.swallows + 0.6, glow: FCOL.glowRed, size: 0.075, rz: -4 });
    F.flyWord(ctx, camera, t, { text: '"HOLLAND"', lon: 5.0, lat: 52.2, dy: -0.22, t0: T.holland - 0.05, t1: T.belgium - 0.2, glow: '#ff8a00', fill: '#fff3d6', size: 0.075, rz: -4 });
    F.typeWord(ctx, camera, t, { text: 'NIPPON', lon: 138, lat: 39.5, dy: -0.15, t0: T.nippon - 0.05, t1: T.china - 0.2, glow: FCOL.glowRed, size: 0.06, rz: -5, halo: 'rgba(255,40,60,0.45)' });
    F.typeWord(ctx, camera, t, { text: 'Deutschland', lon: 10.4, lat: 53.6, t0: T.deutsch - 0.05, t1: A(4), glow: FCOL.glowCyan, size: 0.045, rz: -6 });
    F.typeWord(ctx, camera, t, { text: 'Allemagne', lon: 5.0, lat: 48.4, t0: T.allem - 0.05, t1: A(4), glow: FCOL.glowBlue, size: 0.045, rz: 4 });
    F.typeWord(ctx, camera, t, { text: 'Alemania', lon: 15.5, lat: 47.6, t0: T.alem - 0.05, t1: A(4), glow: '#ff9d00', size: 0.045, rz: -3 });
    F.flyWord(ctx, camera, t, { text: 'AUSTRIA?', lon: 134, lat: -22, dy: -0.16, t0: T.austria - 0.05, t1: T.australia2 - 0.1, glow: FCOL.glowRed, size: 0.08, rz: -4 });
    F.flyWord(ctx, camera, t, { text: '"AMERICA"', lon: -97, lat: 38, dy: -0.15, t0: T.america - 0.05, t1: S(8) + 0.4, glow: FCOL.glowBlue, size: 0.08, rz: -4 });
    F.typeWord(ctx, camera, t, { text: 'FINALLY RIGHT', lon: -78, lat: 8, dy: -0.02, t0: T.right - 0.2, t1: END + 1, glow: '#22e36b', size: 0.055, rz: -4, halo: 'rgba(40,230,110,0.45)' });
  }
  function drawHud(t, ctx) { captions.draw(ctx, t); }

  // ---------------- sound (Mixkit roles) ----------------
  const C_ = (t, s, g) => ({ t, s, g });
  const sfx = [C_(T.wrong - 0.08, 'whoosh_soft', -13), C_(T.england2 - 0.08, 'whoosh_soft', -14), C_(T.holland - 0.08, 'whoosh_soft', -14),
    C_(T.austria - 0.08, 'whoosh_soft', -14), C_(T.america - 0.08, 'whoosh_soft', -13),
    ...[T.nippon, T.deutsch, T.allem, T.alem, T.right].map((t) => C_(t - 0.05, 'popslide', -16)),
    ...[T.scotland + 0.4, T.wales + 0.4, T.nireland + 0.5].map((t) => C_(t, 'bite', -14)), C_(T.puffs - 0.1, 'boing', -15), C_(T.belgium + 0.05, 'land', -12),
    ...TOURIST.map(([dt]) => C_(LIFT.JPN + dt, 'pop_soft', -17)), C_(T.china - 0.5, 'slide', -15), C_(T.grows5 - 0.1, 'riser', -16),
    C_(T.australia2, 'whoosh_soft', -13), C_(T.vienna + 0.1, 'land', -11), C_(S(8), 'riser', -16), C_(T.brazil + 0.3, 'land', -13),
    ...[E(0) + 0.05, A(1), A(2), A(3), A(5), T.australia2 + 0.2, A(6)].map((t) => C_(t, 'whoosh_light', -16))];
  return { duration: END, camera: cam, sfx, T, update, drawWorld, drawHud };
}

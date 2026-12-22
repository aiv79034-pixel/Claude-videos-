// NAMEWRONG — "Imagine that every country on Earth grew every time someone got its name wrong."
// Our GeoShorts look (globe, flags flowing into countries, flag characters) + the GeoFlow fonts (user rule 2026-12-22):
// pencil highlighter place names, glowing Roboto/Poppins words out of the camera, Roboto captions, no text boxes.
import { makeFlow, FC as FCOL, HL } from '/engine/web/flow.js';

export async function build(api) {
  const { S2 } = api;
  const { FlagChar, clamp, lerp, smooth } = S2;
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
  const F = makeFlow(api, {});

  // ---------------- flags ----------------
  const FCODE = { ENGLAND: 'gb-eng', SCOTLAND: 'gb-sct', NLD: 'nl', BEL: 'be', JPN: 'jp', CHN: 'cn', DEU: 'de', FRA: 'fr', AUT: 'at', AUS: 'au', USA: 'us', BRA: 'br' };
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
    { from: T.australia2 + 0.2, t: T.vienna + 0.5, lon: 14.6, lat: 47.7, span: 950, tilt: 16, ease: 'ref', rho: 1.5, drift: { zoom: 1.2 } },
    { from: A(6), t: T.usa + 0.4, lon: -97, lat: 38, span: 5200, tilt: 10, ease: 'ref', rho: 1.3, drift: { zoom: 0.8 } },
    { from: S(8) - 0.1, t: T.brazil + 0.4, lon: -78, lat: 8, globe: 0.6, ease: 'soft', path: 'direct', drift: { pan: [-0.6, 0] } },
  ]);

  // ---------------- characters (react with written + voiced quips) ----------------
  let sd = 1; const fc = (o) => new FlagChar(Object.assign({ seed: sd++ }, o, { size: (o.size || 0.12) * 1.6 }));
  const say = (r, color, extra = 0.45) => (r ? { talk: [[r.t0, r.t1]], label: [{ t0: r.t0, t1: r.t1 + extra, text: r.text, color }] } : {});
  const chars = [
    fc({ img: IMG.SCOTLAND, lon: -4.2, lat: 57.0, t0: T.scotland - 0.1, t1: A(1), refSpan: 1250, expr: [[0, 'nervous'], [R('Scotland').t0, 'angry']], ...say(R('Scotland'), HL.cyan) }),
    fc({ img: IMG.ENGLAND, lon: -1.3, lat: 52.6, t0: T.england - 0.1, t1: A(1), refSpan: 1250, expr: [[0, 'happy'], [T.swallows, 'smug']], ...say(R('England'), HL.yellow) }),
    fc({ img: IMG.BEL, lon: 4.6, lat: 50.5, t0: T.belgium - 0.2, t1: A(2), refSpan: 640, expr: [[0, 'nervous'], [R('Belgium').t0, 'angry']], ...say(R('Belgium'), HL.yellow) }),
    fc({ img: IMG.NLD, lon: 5.6, lat: 52.5, t0: T.nl - 0.1, t1: A(2), refSpan: 640, expr: [[0, 'happy'], [T.puffs, 'smug']], ...say(R('Netherlands'), HL.orange) }),
    fc({ img: IMG.CHN, lon: 112, lat: 35, t0: T.china - 0.3, t1: A(3), refSpan: 3700, expr: [[0, 'shocked'], [R('China').t0, 'confused']], ...say(R('China'), HL.yellow) }),
    fc({ img: IMG.JPN, lon: 138.5, lat: 37.5, t0: T.japan - 0.1, t1: A(3), refSpan: 3700, expr: [[0, 'happy'], [T.japan2, 'smug']], ...say(R('Japan'), HL.pink) }),
    fc({ img: IMG.FRA, lon: 2.4, lat: 47.5, t0: T.everyone, t1: A(5), refSpan: 2800, expr: [[0, 'shocked']], ...say(R('France'), HL.cyan) }),
    fc({ img: IMG.DEU, lon: 10.4, lat: 51.3, t0: T.germany - 0.1, t1: A(5), refSpan: 2800, expr: [[0, 'happy'], [T.grows5, 'smug']], ...say(R('Germany'), HL.yellow) }),
    fc({ img: IMG.AUS, lon: 134, lat: -25, t0: T.australia - 0.1, t1: T.australia2 + 0.4, refSpan: 5000, expr: [[0, 'celebrating']] }),
    fc({ img: IMG.AUT, lon: 13.3, lat: 47.5, t0: T.vienna - 0.2, t1: A(6), refSpan: 950, expr: [[0, 'shocked'], [R('Austria').t0, 'angry']], ...say(R('Austria'), HL.pink) }),
    fc({ img: IMG.AUS, lon: 16.0, lat: 48.6, t0: R('Australia').t0 - 0.3, t1: A(6), refSpan: 950, size: 0.1, expr: [[0, 'smug']], ...say(R('Australia'), HL.yellow) }),
    fc({ img: IMG.USA, lon: -98, lat: 39, t0: T.usa - 0.1, t1: END + 1, refSpan: 5200, expr: [[0, 'happy'], [S(8), 'celebrating']], ...say(R('USA'), HL.cyan) }),
    fc({ img: IMG.BRA, lon: -52, lat: -10, t0: T.brazil - 0.2, t1: END + 1, refSpan: 9000, expr: [[0, 'shocked'], [R('Brazil').t0, 'angry']], ...say(R('Brazil'), HL.lime) }),
  ];
  const captions = F.captions(caps);

  // ---------------- palette (flags flowing into countries, growth fronts) ----------------
  const CA = ['MEX', 'GTM', 'BLZ', 'HND', 'SLV', 'NIC', 'CRI', 'PAN', 'CUB', 'DOM', 'HTI', 'JAM', 'BHS'];
  const SA = ['COL', 'VEN', 'GUY', 'SUR', 'ECU', 'PER', 'BRA', 'BOL', 'PRY', 'URY', 'ARG', 'CHL'];
  const DE_N = ['FRA', 'POL', 'CZE', 'AUT', 'CHE', 'NLD', 'BEL', 'LUX', 'DNK', 'ITA', 'SVK', 'HUN', 'SVN', 'HRV', 'LTU', 'LVA', 'SWE', 'GBR', 'ESP', 'BLR', 'UKR', 'ROU', 'SRB', 'BIH', 'IRL', 'NOR'];
  const has = (c) => { try { api.id(c); return true; } catch (e) { return false; } };
  const grows = (st, codes, flag, bb, seed, r, noise = 120) => { for (const c of codes) { if (!has(c)) continue; st.flagFill(c, flag, LOOK.alpha, LOOK.wave, bb, LOOK.terrain); st.grow(c, { seed, radius: r, noise, feather: 40 }); st.border(c, 1); } };
  const flagIn = (st, t, c, flag, t0, bb, t1 = 1e9) => { if (t < t0 || t > t1) return; st.flagFill(c, flag, LOOK.alpha * smooth(clamp((t - t0) / 0.35)) * (t > t1 - 0.3 ? clamp((t1 - t) / 0.3) : 1), LOOK.wave, bb, LOOK.terrain); st.border(c, 1); };

  function update(t, st) {
    st.params.baseBorder = 0.45;
    // 1. England, then the whole UK
    flagIn(st, t, 'ENGLAND', FL['GB-ENG'], T.england - 0.1, BB.ENG, A(1) + 0.3);
    if (t > T.swallows - 0.1 && t < A(1) + 0.3) grows(st, ['SCOTLAND', 'WALES', 'NIRL'], FL['GB-ENG'], BB.ENG, [-0.12, 51.5], 1100 * smooth(clamp((t - T.swallows + 0.1) / 1.6)), 60);
    // 2. Netherlands puffs up over Belgium
    flagIn(st, t, 'NLD', FL.NL, T.nl - 0.1, BB.NLD, A(2) + 0.3);
    if (t > T.puffs - 0.1 && t < A(2) + 0.3) grows(st, ['BEL', 'LUX'], FL.NL, BB.NLD, [4.9, 52.4], 380 * smooth(clamp((t - T.puffs + 0.1) / 1.2)), 30);
    // 3. Japan grows into Korea and China
    flagIn(st, t, 'JPN', FL.JP, T.japan - 0.1, BB.JPN, A(3) + 0.3);
    if (t > T.japan2 && t < A(3) + 0.3) grows(st, ['KOR', 'PRK', 'CHN'], FL.JP, BB.JPN, [131, 33.5], 2400 * smooth(clamp((t - T.japan2) / 2.2)), 160);
    // 4-5. Germany grows in every direction
    flagIn(st, t, 'DEU', FL.DE, T.germany - 0.1, BB.DEU, A(5) + 0.3);
    if (t > T.grows5 - 0.2 && t < A(5) + 0.3) grows(st, DE_N, FL.DE, BB.DEU, [10.4, 51.1], 1300 * smooth(clamp((t - T.grows5 + 0.2) / 2.0)), 110);
    // 6. Australia, then Austria turns Australian
    flagIn(st, t, 'AUS', FL.AU, T.australia - 0.1, BB.AUSL, T.australia2 + 0.6);
    if (t > T.vienna - 0.3 && t < A(6) + 0.3) grows(st, ['AUT'], FL.AU, BB.AUS, [16.37, 48.2], 700 * smooth(clamp((t - T.vienna + 0.3) / 1.2)), 40);
    // 7-9. the USA grows over the Americas
    flagIn(st, t, 'USA', FL.US, T.usa - 0.1, BB.USA);
    if (t > S(8) - 0.1) grows(st, ['CAN', ...CA, ...SA], FL.US, BB.USA, [-98, 39], 9000 * smooth(clamp((t - S(8) + 0.1) / 2.8)), 220);
  }

  // ---------------- 2D: pencil place names, words out of the camera ----------------
  function drawWorld(t, ctx, camera) {
    const place = (text, ll, t0, t1, color, size = 0.034) => {
      if (t < t0 || t > t1 + 0.3) return; const p = api.project(camera, ll[0], ll[1]); if (!p[2]) return;
      const k = clamp((t - t0) / 0.45), n = Math.ceil(text.length * k), fade = 1 - clamp((t - t1) / 0.3);
      F.pencilText(ctx, text.slice(0, n), p[0], p[1], Math.round(size * H), color, { alpha: fade });
    };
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
    ...[T.swallows, T.puffs, T.japan2, T.grows5, T.vienna - 0.3, S(8)].map((t) => C_(t, 'fill', -15)),
    ...[E(0) + 0.05, A(1), A(2), A(3), A(5), T.australia2 + 0.2, A(6)].map((t) => C_(t, 'whoosh_light', -16))];
  return { duration: END, camera: cam, sfx, T, update, drawWorld, drawHud };
}

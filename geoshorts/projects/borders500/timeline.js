// BORDERS500 — "What if every country on Earth went back to its borders from exactly 500 years ago?" (1526)
// Narration: the user's cloned narrator voice (tools/narrate.py). Key times from audio/script_words.json.
// Shot list: SCENE_PLAN.md.
export async function build(api) {
  const { S2, EASE } = api;
  const { FlagChar, Captions, Counter, TrueSizeGhost, Particles, drawLabel, drawPulse, drawImpact, ramp, smooth, clamp, popScale } = S2;
  const words = await (await fetch('/projects/borders500/audio/script_words.json')).json();
  const caps = await (await fetch('/projects/borders500/audio/captions.json')).json();
  const wt = (w, n = 1) => { let k = 0; for (const x of words) if (x.w.replace(/[^A-Za-z0-9]/g, '') === w && ++k === n) return x.t0; throw new Error('word ' + w + ' ' + n); };
  const T = {
    country: wt('country'), y500: wt('500'), ago: wt('ago'), united: wt('United'), disappear: wt('disappear'),
    spain: wt('Spain'), conquered: wt('conquered'), aztecs: wt('Aztecs'), inca: wt('Inca'), stretching: wt('stretching'), andes: wt('Andes'),
    meanwhile: wt('Meanwhile'), portugal: wt('Portugal'), florida: wt('Florida'), half: wt('half'), treaty: wt('treaty'), spain2: wt('Spain', 2),
    europe: wt('Europe'), germany: wt('Germany'), shatter: wt('shatter'), states: wt('states'), italy: wt('Italy'), kingdoms: wt('kingdoms'), republics: wt('republics'),
    ottoman: wt('Ottoman'), continents: wt('continents'), summer: wt('summer'), crush: wt('crush'), hungary: wt('Hungary'), mohacs: wt('Mohcs'),
    russia: wt('Russia'), shrink: wt('shrink'), moscow: wt('Moscow'), siberia: wt('Siberia'), india: wt('India'), babur: wt('Babur'), mughal: wt('Mughal'),
    china: wt('China'), ming: wt('Ming'), japan: wt('Japan'), tearing: wt('tearing'), war: wt('war'),
    but: wt('But'), britain: wt('Britain'), scotland: wt('Scotland'), king: wt('king'), englands: wt('Englands'), ireland: wt('Ireland'), dublin: wt('Dublin'),
    australia: wt('Australia'), not: wt('Not'), continent: wt('continent'), people: wt('people'), fifty: wt('fifty'), years: wt('years', 2),
  };
  const END = words[words.length - 1].t1 + 0.7;

  // ---------------- assets ----------------
  const F = {};
  for (const c of ['us', 'es', 'pt', 'de', 'it', 'tr', 'hu', 'ru', 'in', 'cn', 'jp', 'gb-sct', 'gb-eng', 'ie', 'au']) F[c] = await api.image(`/assets/flags/${c}.png`);
  const frags = api.manifest.fragments;
  const C = { USA: '#5f80b4', AZTEC: '#e3a33a', SPAIN: '#c94f4f', INCA: '#e9964c', PRT: '#3aa35a', DEU: '#b78c0f', OTT: '#b5453a', HUN: '#4a6a96',
    RUS: '#b78c0f', MUGHAL: '#3aa35a', MING: '#c94f4f', SCOT: '#4a6a96', ENG: '#c94f4f', IRL: '#3aa35a', AUS: '#e29f3f' };
  const FRAG_COLS = ['#896ba1', '#b78c0f', '#438b40', '#5f80b4', '#be6962', '#aa8d17', '#436853', '#4a6a96', '#917299', '#ae7519', '#c94f4f', '#4a8f8c', '#e9964c'];
  const hash = (i) => { const s = Math.sin(i * 127.1 + 3.7) * 43758.5453; return s - Math.floor(s); };
  const ITALY = [['IT_SAVOY', '#896ba1'], ['IT_MILAN', '#b78c0f'], ['IT_VENICE', '#4a8f8c'], ['IT_GENOA', '#be6962'], ['IT_FLORENCE', '#e9964c'],
    ['IT_PAPAL', '#e3c34a'], ['IT_NAPLES', '#5f80b4'], ['IT_SICILY', '#c94f4f'], ['IT_SARDINIA', '#c94f4f'], ['IT_TRENTO', '#917299']];
  const OTTOMAN = ['TUR', 'GRC', 'BGR', 'ALB', 'MKD', 'SRB', 'KOS', 'BIH', 'MNE', 'SYR', 'LBN', 'ISR', 'PSX', 'JOR', 'EGY'];

  // ---------------- camera ----------------
  // Camera rule: arrive on a place just after its name is spoken, STAY until that sentence ends (lines.json t1),
  // and only then travel (`from` = end of the previous place's line).
  const lines = await (await fetch('/projects/borders500/audio/lines.json')).json();
  const E = (i) => lines[i].t1;
  const cam = api.camera([
    { t: 0, lon: -42, lat: 24, globe: 0.40 },
    { from: 0.3, t: E(0) + 0.3, lon: -55, lat: 30, globe: 0.50, ease: 'soft', path: 'direct' },
    { from: E(0) + 0.35, t: T.united + 0.5, lon: -98, lat: 38, span: 5200, ease: 'dive', drift: { zoom: 1.5 } },
    { from: E(1) + 0.05, t: T.spain + 0.35, lon: -99, lat: 19.6, span: 2300, ease: 'ref', drift: { zoom: 2.0 } },
    { from: E(2) + 0.05, t: T.inca - 0.1, lon: -77.5, lat: -3.0, span: 2000, ease: 'ref', rho: 1.3 },
    { from: T.inca + 0.2, t: E(3), lon: -69.0, lat: -27.0, span: 2600, ease: 'soft', path: 'direct' },
    { from: E(3) + 0.05, t: T.portugal + 0.05, lon: -12.0, lat: 39.4, span: 2600, ease: 'ref', rho: 1.4, drift: { zoom: 1.5 } },
    { from: T.half - 0.25, t: T.treaty - 0.1, lon: -36, lat: 8, globe: 0.48, ease: 'dive', drift: { pan: [-2.5, 0] } },
    { from: E(4) + 0.05, t: T.germany + 0.1, lon: 10.4, lat: 50.6, span: 1600, ease: 'dive', drift: { zoom: 1.5 } },
    { from: E(5) + 0.02, t: T.italy + 0.4, lon: 12.6, lat: 42.6, span: 1500, ease: 'ref', drift: { zoom: 1.5 } },
    { from: E(6) + 0.05, t: T.ottoman + 0.35, lon: 30, lat: 35.5, span: 4300, ease: 'ref' },
    { from: T.summer, t: T.crush + 0.2, lon: 19.6, lat: 45.6, span: 1400, ease: 'ref', drift: { zoom: 2.5 } },
    { from: E(7) + 0.45, t: T.russia + 0.45, lon: 62, lat: 58, span: 7800, ease: 'ref', rho: 1.3 },
    { from: T.moscow - 0.2, t: T.moscow + 0.7, lon: 48, lat: 58, span: 6200, ease: 'soft', path: 'direct', drift: { zoom: 1.0 } },
    { from: E(8) + 0.05, t: T.india + 0.45, lon: 74.5, lat: 29.8, span: 2000, ease: 'ref', rho: 1.3, drift: { zoom: 1.5 } },
    { from: E(9) + 0.05, t: T.china + 0.5, lon: 113, lat: 33, span: 4700, ease: 'ref' },
    { from: T.japan - 0.2, t: T.japan + 0.7, lon: 130, lat: 35, span: 3600, ease: 'soft', path: 'direct', drift: { zoom: 1.0 } },
    { from: E(10) + 0.05, t: T.britain - 0.05, lon: -4.6, lat: 54.8, span: 1300, ease: 'ref', rho: 1.45, drift: { zoom: 1.5 } },
    { from: T.ireland, t: T.dublin + 0.2, lon: -6.8, lat: 53.6, span: 650, ease: 'ref', path: 'direct' },
    { from: E(13) + 0.05, t: T.australia + 0.5, lon: 134, lat: -25.5, globe: 0.50, ease: 'ref', rho: 1.3, drift: { pan: [1.5, 0] } },
  ]);

  // ---------------- flags ----------------
  let sd = 1; const fl = (o) => new FlagChar(Object.assign({ size: 0.14, seed: sd++ }, o));
  const flags = [
    fl({ img: F.us, lon: -99, lat: 39.5, t0: T.united, t1: T.disappear + 0.55, refSpan: 5200, expr: [[0, 'neutral'], [T.disappear - 0.1, 'shocked']] }),
    fl({ img: F.es, lon: -95.6, lat: 21.6, size: 0.13, t0: T.spain, t1: T.inca - 0.4, refSpan: 2300, expr: [[0, 'happy'], [T.aztecs, 'celebrating']] }),
    fl({ img: F.pt, lon: -8.1, lat: 39.6, size: 0.13, t0: T.portugal, t1: T.europe, refSpan: 2600, zoomGain: 0.25, expr: [[0, 'neutral'], [T.half, 'celebrating']] }),
    fl({ img: F.es, lon: -3.7, lat: 40.2, size: 0.13, t0: T.treaty - 0.1, t1: T.europe, refSpan: 2600, zoomGain: 0.25, expr: [[0, 'smug']] }),
    fl({ img: F.de, lon: 10.2, lat: 49.6, t0: T.germany, t1: T.italy - 0.2, refSpan: 1600, expr: [[0, 'neutral'], [T.shatter, 'shocked'], [T.states, 'confused']] }),
    fl({ img: F.it, lon: 13.2, lat: 41.0, size: 0.13, t0: T.italy, t1: T.ottoman - 0.2, refSpan: 1500, expr: [[0, 'neutral'], [T.kingdoms, 'confused']] }),
    fl({ img: F.tr, lon: 35.0, lat: 39.0, size: 0.12, t0: T.ottoman + 0.1, t1: T.russia - 0.2, refSpan: 4300, expr: [[0, 'smug'], [T.crush, 'angry']], moves: [{ t0: T.summer, t1: T.crush, lon: 21.0, lat: 44.2 }] }),
    fl({ img: F.hu, lon: 19.3, lat: 47.3, size: 0.12, t0: T.hungary - 0.1, t1: T.russia - 0.2, refSpan: 1400, expr: [[0, 'nervous'], [T.mohacs, 'shocked']] }),
    fl({ img: F.ru, lon: 90, lat: 61, size: 0.12, t0: T.russia, t1: T.india - 0.2, refSpan: 7800, zoomGain: 0.2, expr: [[0, 'neutral'], [T.shrink, 'shocked'], [T.siberia, 'sad']], moves: [{ t0: T.shrink, t1: T.moscow, lon: 40.5, lat: 57.0 }] }),
    fl({ img: F.in, lon: 79.0, lat: 24.5, size: 0.13, t0: T.india, t1: E(9) + 0.3, refSpan: 2000, expr: [[0, 'neutral'], [T.mughal, 'happy']] }),
    fl({ img: F.cn, lon: 113, lat: 30.5, size: 0.12, t0: T.ming - 0.05, t1: T.but, refSpan: 4700, zoomGain: 0.15, expr: [[0, 'smug']] }),
    fl({ img: F.jp, lon: 138.4, lat: 36.4, size: 0.10, t0: T.japan, t1: T.but, refSpan: 4700, zoomGain: 0.15, expr: [[0, 'nervous'], [T.tearing, 'angry']] }),
    fl({ img: F['gb-sct'], lon: -4.2, lat: 56.9, size: 0.13, t0: T.scotland + 0.05, t1: T.australia - 0.3, refSpan: 1300, expr: [[0, 'happy'], [T.king, 'celebrating']] }),
    fl({ img: F['gb-eng'], lon: -1.6, lat: 52.6, size: 0.13, t0: T.englands, t1: T.australia - 0.3, refSpan: 1300, expr: [[0, 'smug'], [T.dublin, 'nervous']] }),
    fl({ img: F.ie, lon: -9.3, lat: 52.6, size: 0.13, t0: T.ireland, t1: T.australia - 0.3, refSpan: 1300, expr: [[0, 'smug']] }),
    fl({ img: F.au, lon: 134, lat: -25, size: 0.10, t0: T.australia + 0.1, t1: T.not + 0.15, expr: [[0, 'neutral'], [T.not - 0.1, 'shocked']] }),
  ];

  // ---------------- HUD: year counter (2026 -> 1526 on "500 years ago", then stays) ----------------
  const year = new Counter({ t0: 0.25, t1: END + 1, title: () => 'YEAR', unit: '',
    value: (t) => 2026 - 500 * EASE.ref(clamp((t - T.y500) / (T.ago + 0.45 - T.y500))), format: (v) => String(Math.round(v)) });
  const captions = new Captions(caps);
  const florida = new TrueSizeGhost({ polys: api.manifest.shapes.Florida, from: [-81.6, 28.1], to: [-14.6, 37.6], color: '#d4a017', alpha: 0.75,
    t0: T.portugal + 0.15, t1: T.half + 0.35, move: { t0: T.portugal + 0.2, t1: T.florida + 0.05 } });
  const fire = new Particles({ kind: 'fire', lon: 137.8, lat: 36.2, n: 46, radiusKm: 480, sizeKm: 55, t0: T.tearing, t1: T.but + 0.3, seed: 8 });
  const smoke = new Particles({ kind: 'smoke', lon: 18.68, lat: 45.99, n: 26, radiusKm: 70, sizeKm: 28, t0: T.mohacs, t1: T.russia, seed: 3 });
  const dust = new Particles({ kind: 'dust', lon: 10.4, lat: 51, n: 34, radiusKm: 330, sizeKm: 34, t0: T.shatter, t1: T.states + 0.6, seed: 4 });

  // ---------------- helpers ----------------
  const appear = (st, code, t, t0, col, alpha = 0.80) => {
    if (t < t0) return false;
    const k = (t - t0) / 0.10;
    st.fill(code, col, alpha * smooth(clamp((t - t0 - 0.06) / 0.36))).border(code, clamp(k));
    st.flash(code, k < 1 ? 0.9 : 0.9 * (1 - smooth(clamp((t - t0 - 0.10) / 0.30))));
    return true;
  };
  const fadeOut = (st, code, t, t0, d = 0.6) => {   // remove a country (fill + border) progressively
    const k = clamp((t - t0) / d); if (k <= 0) return;
    const o = (1 * 4096 + api.id(code)) * 4; const R = api.renderer;
    R.palData[(0 * 4096 + api.id(code)) * 4 + 3] *= 1 - k; R.palData[o + 2] *= 1 - k;
  };
  const growMask = (st, code, t, t0, t1, seed, rFrom, rTo, col, alpha = 0.8, noise = 80, freq = 0.4) => {
    if (t < t0) return;
    const r = rFrom + (rTo - rFrom) * EASE.ref(clamp((t - t0) / (t1 - t0)));
    st.grow(code, { seed, radius: r, noise, color: col, alpha, freq });
  };

  // ---------------- SFX ----------------
  const sfx = [
    { t: 0.0, s: 'globe_air', g: -14 }, ...Array.from({ length: 8 }, (_, i) => ({ t: T.y500 + i * 0.18, s: 'tick', g: -17 })),
    { t: T.united - 0.8, s: 'dive', g: -6 }, { t: T.united, s: 'fill', g: -10 }, { t: T.united + 0.05, s: 'pop', g: -13 }, { t: T.disappear, s: 'fall', g: -12 },
    { t: T.spain - 0.1, s: 'arrive', g: -11 }, { t: T.spain, s: 'pop', g: -13 }, { t: T.spain + 0.05, s: 'fill', g: -11 }, { t: T.conquered, s: 'impact', g: -13 },
    { t: T.aztecs - 0.4, s: 'travel', g: -7 }, { t: T.inca, s: 'fill', g: -10 }, { t: T.stretching, s: 'riser', g: -16 },
    { t: T.meanwhile - 0.3, s: 'zoomout', g: -7 }, { t: T.portugal, s: 'fill', g: -10 }, { t: T.portugal + 0.05, s: 'pop', g: -13 }, { t: T.florida - 0.1, s: 'ghost', g: -11 },
    { t: T.half - 0.2, s: 'zoomout', g: -8 }, { t: T.half, s: 'sparkle', g: -13 }, { t: T.treaty, s: 'land', g: -10 },
    { t: T.europe - 0.6, s: 'dive', g: -6 }, { t: T.germany, s: 'fill', g: -10 }, { t: T.shatter, s: 'impact', g: -11 },
    ...Array.from({ length: 10 }, (_, i) => ({ t: T.shatter + 0.08 + i * 0.12, s: 'pop', g: -18 })),
    { t: T.italy - 0.2, s: 'arrive', g: -12 }, ...Array.from({ length: 6 }, (_, i) => ({ t: T.kingdoms - 0.3 + i * 0.27, s: 'bubble', g: -16 })),
    { t: T.ottoman - 0.3, s: 'arrive', g: -11 }, { t: T.ottoman, s: 'fill', g: -9 }, { t: T.continents, s: 'pop', g: -14 },
    { t: T.summer - 0.1, s: 'travel', g: -9 }, { t: T.crush, s: 'impact', g: -7 }, { t: T.mohacs, s: 'shock', g: -10 },
    { t: T.russia - 0.4, s: 'travel', g: -7 }, { t: T.russia, s: 'fill', g: -10 }, { t: T.shrink, s: 'fall', g: -11 }, { t: T.siberia, s: 'meh', g: -14 },
    { t: T.india - 0.4, s: 'travel', g: -8 }, { t: T.babur, s: 'impact', g: -11 }, { t: T.mughal, s: 'sparkle', g: -14 },
    { t: T.china - 0.3, s: 'arrive', g: -11 }, { t: T.ming, s: 'fill', g: -10 }, { t: T.tearing, s: 'fire', g: -12 }, { t: T.war, s: 'impact', g: -14 },
    { t: T.but - 0.2, s: 'travel', g: -7 }, { t: T.scotland, s: 'fill', g: -10 }, { t: T.king, s: 'cheer', g: -13 }, { t: T.englands, s: 'fill', g: -10 },
    { t: T.ireland, s: 'fill', g: -11 }, { t: T.dublin, s: 'shock', g: -12 },
    { t: T.australia - 0.5, s: 'zoomout', g: -7 }, { t: T.australia, s: 'fill', g: -11 }, { t: T.not, s: 'meh', g: -13 },
    { t: T.fifty - 0.3, s: 'riser', g: -14 }, { t: T.years + 0.2, s: 'final', g: -11 },
  ];

  return {
    duration: END, camera: cam, sfx, T,
    update(t, st) {
      const P = st.params;
      const on = (a, b) => ramp(t, a, a + 0.5) * (1 - ramp(t, b - 0.3, b + 0.2));
      P.baseBorder = 0.5 * Math.max(on(T.country - 0.2, T.united + 0.2), on(T.half - 0.2, T.europe), on(T.australia - 0.3, T.not));
      // USA appears, then vanishes
      if (appear(st, 'USA', t, T.united, C.USA)) { fadeOut(st, 'USA', t, T.disappear + 0.05, 0.7); if (t > T.disappear) st.shrink('USA', 380 * EASE.ref(clamp((t - T.disappear) / 0.8))); }
      // Aztecs conquered by Spain
      if (appear(st, 'AZTEC', t, T.spain + 0.05, C.AZTEC)) growMask(st, 'AZTEC', t, T.conquered, T.aztecs + 0.5, [-96.1, 19.2], 0, 900, C.SPAIN, 0.82, 70, 0.6);
      // Inca Empire lights up north -> south along the Andes as the camera flies
      if (t >= T.inca) { st.fill('INCA', C.INCA, 0).border('INCA', clamp((t - T.inca) / 0.2)); growMask(st, 'INCA', t, T.inca, T.andes + 0.3, [-78.5, 0.8], 0, 4800, C.INCA, 0.82, 120, 0.5);
        if (t < T.inca + 0.4) st.flash('INCA', 0.5 * (1 - (t - T.inca) / 0.4)); }
      // Portugal + Tordesillas
      appear(st, 'PRT', t, T.portugal, C.PRT);
      if (t > T.half - 0.1) P.band = { lon: -46.6, fill: ramp(t, T.half - 0.1, T.half + 0.6) * (1 - ramp(t, T.europe - 0.4, T.europe + 0.1)),
        line: ramp(t, T.treaty - 0.2, T.treaty + 0.2) * (1 - ramp(t, T.europe - 0.4, T.europe + 0.1)), px: 6, east: '#3aa35a', west: '#d4a017' };
      // Germany shatters into hundreds of states
      if (t >= T.germany && t < T.shatter + 0.15) appear(st, 'DEU', t, T.germany, C.DEU);
      if (t >= T.shatter) {
        frags.DEUF.forEach((code, i) => {
          const t0 = T.shatter + hash(i) * (T.states - T.shatter + 0.3);
          if (appear(st, code, t, t0, FRAG_COLS[Math.floor(hash(i + 50) * FRAG_COLS.length)], 0.78)) st.owner(code, code);
        });
      }
      // Italy: the real 1526 states, appearing on "kingdoms, duchies and city republics"
      ITALY.forEach(([code, col], i) => appear(st, code, t, T.kingdoms - 0.35 + i * (T.republics - T.kingdoms + 0.2) / ITALY.length, col));
      // Ottoman Empire across three continents (merged, no internal borders), then Mohacs
      OTTOMAN.forEach((code, i) => { if (appear(st, code, t, T.ottoman + i * 0.035, C.OTT)) st.owner(code, 'TUR'); });
      if (appear(st, 'HUN', t, T.hungary, C.HUN)) growMask(st, 'HUN', t, T.mohacs, T.mohacs + 1.0, [18.68, 45.99], 0, 220, C.OTT, 0.82, 40, 1.2);
      // Russia shrinks to Muscovy
      if (t >= T.russia) {
        const k = (t - T.russia) / 0.1;
        st.fill('RUS', C.RUS, 0).border('RUS', 0);
        const r = t < T.shrink ? 12000 : 12000 + (1350 - 12000) * EASE.ref(clamp((t - T.shrink) / (T.moscow + 0.3 - T.shrink)));
        st.grow('RUS', { seed: [37.6, 55.75], radius: r, noise: 260, color: C.RUS, alpha: 0.82 * smooth(clamp((t - T.russia) / 0.3)), freq: 0.5 });
        st.flash('RUS', k < 1 ? 0.8 : 0.8 * (1 - smooth(clamp((t - T.russia - 0.1) / 0.3))));
      }
      // Mughal Empire born at Panipat
      if (t >= T.babur) for (const code of ['IND', 'PAK', 'AFG']) {
        st.fill(code, C.MUGHAL, 0); growMask(st, code, t, T.babur, T.mughal + 0.3, [76.97, 29.39], 0, 920, C.MUGHAL, 0.84, 90, 0.7); st.owner(code, 'IND');
      }
      // Ming China + Japan in civil war (fragments flickering between rival colours)
      appear(st, 'MING', t, T.ming - 0.1, C.MING);
      if (t >= T.japan) frags.JPNF.forEach((code, i) => {
        const t0 = T.japan + hash(i + 9) * 0.8; if (t < t0) return;
        const flip = Math.floor((t - t0) * (1.2 + hash(i) * 1.6) + hash(i + 3) * 4);
        appear(st, code, t, t0, FRAG_COLS[(i * 5 + flip * 3) % FRAG_COLS.length], 0.8); st.owner(code, code);
      });
      // Britain 1526
      appear(st, 'SCOTLAND', t, T.scotland, C.SCOT);
      appear(st, 'ENGLAND', t, T.englands, C.ENG);
      if (t >= T.ireland) { appear(st, 'IRL', t, T.ireland, C.IRL); appear(st, 'NIRL', t, T.ireland, C.IRL); st.owner('NIRL', 'IRL');
        if (appear(st, 'PALE', t, T.dublin - 0.15, C.IRL)) growMask(st, 'PALE', t, T.dublin - 0.1, T.dublin + 0.6, [-6.26, 53.35], 0, 110, C.ENG, 0.85, 8, 3); }
      // Australia: no country at all
      if (appear(st, 'AUS', t, T.australia, C.AUS)) fadeOut(st, 'AUS', t, T.not, 0.5);
    },
    drawWorld(t, ctx, camera) {
      florida.draw(ctx, t, camera);
      const L = (lon, lat, text, a, b, o = {}) => drawLabel(ctx, camera, lon, lat, text, t, a, b, Object.assign({ size: 0.042 }, o));
      L(-98.6, 18.2, 'AZTEC EMPIRE', T.aztecs - 0.3, T.inca - 0.6, { dy: 0.05 });
      L(-73.5, -12.5, 'INCA EMPIRE', T.inca + 0.2, T.meanwhile - 0.3);
      L(-8.1, 38.4, 'PORTUGAL', T.florida - 0.1, T.half + 0.3, { size: 0.036, dy: 0.06, font: 'Lexend' });
      L(-14.6, 37.6, 'FLORIDA', T.florida - 0.1, T.half + 0.3, { size: 0.036, dy: 0.06, font: 'Lexend' });
      L(-46.6, 2, 'TREATY OF TORDESILLAS', T.treaty - 0.1, T.europe - 0.3, { size: 0.03 });
      L(12.4, 45.5, 'VENICE', T.republics - 0.3, T.ottoman - 0.3, { size: 0.026 });
      L(12.3, 42.6, 'PAPAL STATES', T.republics - 0.2, T.ottoman - 0.3, { size: 0.026 });
      L(15.6, 40.6, 'NAPLES', T.republics - 0.1, T.ottoman - 0.3, { size: 0.026 });
      L(22, 42, 'EUROPE', T.continents - 0.1, T.summer, { size: 0.026, font: 'Lexend' });
      L(36, 38.5, 'ASIA', T.continents, T.summer, { size: 0.026, font: 'Lexend' });
      L(30, 26.5, 'AFRICA', T.continents + 0.1, T.summer, { size: 0.026, font: 'Lexend' });
      L(18.68, 45.99, 'MOHÁCS 1526', T.mohacs, T.russia - 0.3, { size: 0.04, dy: 0.07 });
      L(37.6, 55.75, 'MUSCOVY', T.moscow, T.india - 0.4, { size: 0.044, dy: -0.07 });
      L(98, 62, 'SIBERIA', T.siberia - 0.1, T.india - 0.4, { size: 0.046, color: '#e6eef2' });
      L(72.5, 31.8, 'MUGHAL EMPIRE', T.mughal - 0.1, E(9) + 0.3, { size: 0.048 });
      L(76.97, 29.39, 'PANIPAT 1526', T.babur + 0.1, T.mughal - 0.2, { size: 0.034, dy: 0.06, font: 'Lexend' });
      L(112, 28.5, 'MING DYNASTY', T.ming, T.but - 0.1, { size: 0.032 });
      L(-6.26, 53.35, 'THE PALE', T.dublin + 0.2, T.australia - 0.3, { size: 0.04, dy: 0.06 });
      L(134, -31, '50,000+ YEARS', T.fifty, END + 1, { size: 0.06 });
      drawImpact(ctx, camera, -96.1, 19.2, t, T.conquered, { r: 0.12 });
      drawImpact(ctx, camera, 18.68, 45.99, t, T.crush + 0.05, { r: 0.22, dur: 0.8 });
      drawImpact(ctx, camera, 76.97, 29.39, t, T.babur, { r: 0.15 });
      for (const [lo, la, d] of [[22, 42, 0], [36, 38.5, 0.12], [30, 26.5, 0.24]]) if (t > T.continents - 0.2 && t < T.summer) drawPulse(ctx, camera, lo, la, t, T.continents - 0.1 + d, { r1: 0.05, rings: 1 });
      dust.draw(ctx, t, camera); smoke.draw(ctx, t, camera); fire.draw(ctx, t, camera);
      for (const f of flags) f.draw(ctx, t, camera);
    },
    drawHud(t, ctx) {
      captions.draw(ctx, t, api.W, api.H);
      year.draw(ctx, t, api.W, api.H);
    },
  };
}

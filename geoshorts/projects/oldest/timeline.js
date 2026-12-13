// OLDEST — "Imagine every country snapped back to the borders of its first great empire." (51.5 s, cloned narrator;
// country quips voiced in the same voice, sound tags sigh/chuckle/gasp/sarcastic/laugh, Italy in Italian).
// Empire fills use historical / reconstructed flags (assets/flags/hist-*.png, licences in ASSET_LIBRARY.json).
// Camera rule: stay on a subject until its sentence (and its quip) ends.
export async function build(api) {
  const { S2, EASE } = api;
  const { FlagChar, Captions, Particles, drawLabel, drawPulse, ramp, smooth, clamp, lerp } = S2;
  const words = await (await fetch('/projects/oldest/audio/script_words.json')).json();
  const caps = await (await fetch('/projects/oldest/audio/captions.json')).json();
  const lines = await (await fetch('/projects/oldest/audio/lines.json')).json();
  const E = (i) => lines[i].t1, S = (i) => lines[i].t0;
  const wt = (w, n = 1) => { let k = 0; for (const x of words) if (x.w.replace(/[^A-Za-z0-9]/g, '') === w && ++k === n) return x.t0; throw new Error('word ' + w + ' ' + n); };
  const T = {
    empire: wt('empire'), india: wt('India'), maurya: wt('Maurya'), afghanistan: wt('Afghanistan'), bangladesh: wt('Bangladesh'),
    capital: wt('capital'), delhi: wt('Delhi'), patna: wt('Patna'), china: wt('China'), shrinks: wt('shrinks'), qin: wt('Qin'),
    tibet: wt('Tibet'), xinjiang: wt('Xinjiang'), manchuria: wt('Manchuria'), america: wt('America'), ends: wt('ends'),
    mississippi: wt('Mississippi'), texas: wt('Texas'), california: wt('California'), hollywood: wt('Hollywood'),
    roman: wt('Roman'), london: wt('London'), paris: wt('Paris'), istanbul: wt('Istanbul'), ciao: wt('Ciao'),
    mongolia: wt('Mongolia'), horses: wt('horses'), genghis: wt('Genghis'), biggest: wt('biggest'), china3: wt('China', 2),
    swallowed: wt('swallowed'), seriously: wt('Seriously'), giddy: wt('Giddy'),
  };
  const END = E(15) + 0.8;

  // ---------------- assets ----------------
  const HIST = ['HIST-MAURYA', 'HIST-QIN', 'HIST-US1777', 'HIST-ROMAN', 'HIST-MONGOL'];
  const FL = await api.flags(HIST);
  const F = {}; for (const c of ['bd', 'in', 'cn', 'us', 'it', 'mn']) F[c] = await api.image(`/assets/flags/${c}.png`);
  const LOOK = { alpha: 0.82, wave: 2.4, terrain: 0.35 };
  const BB = { MAURYA: [61.2, 92.4, 13.0, 35.8], CHINA: [73.5, 134.8, 18.2, 53.6], USA: [-125, -66.9, 24.5, 49.4],
    ROMAN: [-10, 48, 22, 55.1], MONGOL: [27, 140, 20.6, 59.5] };
  const P = { patna: [85.14, 25.6], delhi: [77.21, 28.61], xianyang: [108.7, 34.3], philly: [-75.16, 39.95], rome: [12.5, 41.9],
    karakorum: [102.8, 47.2], london: [-0.13, 51.5], paris: [2.35, 48.86], istanbul: [28.98, 41.0], hollywood: [-118.33, 34.1] };

  // ---------------- camera ----------------
  const cam = api.camera([
    { t: 0, lon: 66, lat: 30, globe: 0.42 },
    { from: 0.15, t: E(0) + 0.2, lon: 74, lat: 27, globe: 0.50, ease: 'soft', path: 'direct' },
    { from: E(0) + 0.05, t: T.india + 0.4, lon: 77.0, lat: 24.0, span: 4300, ease: 'dive', drift: { zoom: 1.5 } },
    { from: T.afghanistan - 0.1, t: T.bangladesh + 0.3, lon: 82.5, lat: 23.6, span: 3900, ease: 'soft', path: 'direct', drift: { zoom: 1.5 } },
    { from: E(2) + 0.05, t: T.delhi + 0.2, lon: 81.3, lat: 26.6, span: 2100, ease: 'soft', path: 'direct', drift: { zoom: 1.5 } },
    { from: E(4) + 0.05, t: T.china + 0.35, lon: 104, lat: 35.5, span: 5600, ease: 'ref', rho: 1.3, drift: { zoom: 1.5 } },
    { from: T.qin, t: T.tibet + 0.3, lon: 100, lat: 36.5, span: 6500, ease: 'soft', path: 'direct', drift: { zoom: 1.2 } },
    { from: T.manchuria - 0.2, t: E(6), lon: 107, lat: 35.5, span: 5200, ease: 'soft', path: 'direct', drift: { zoom: 1.5 } },
    { from: E(6) + 0.05, t: T.america + 0.3, lon: -98, lat: 38.0, span: 5300, ease: 'ref', rho: 1.3, drift: { zoom: 1.5 } },
    { from: T.texas - 0.2, t: T.hollywood + 0.3, lon: -104, lat: 37.5, span: 4800, ease: 'soft', path: 'direct', drift: { zoom: 1.5 } },
    { from: E(8) + 0.05, t: T.roman + 0.25, lon: 16, lat: 41.5, span: 5600, ease: 'ref', rho: 1.3, drift: { zoom: 1.5 } },
    { from: T.london - 0.2, t: T.istanbul + 0.3, lon: 13, lat: 45, span: 5000, ease: 'soft', path: 'direct', drift: { zoom: 1.5 } },
    { from: E(10) + 0.05, t: T.mongolia + 0.3, lon: 103, lat: 46.5, span: 2700, ease: 'ref', rho: 1.3, drift: { zoom: 1.5 } },
    { from: T.horses - 0.3, t: E(11), lon: 103.5, lat: 46.4, span: 2000, ease: 'soft', path: 'direct', drift: { zoom: 1.5 } },
    { from: E(11) + 0.05, t: T.genghis + 0.7, lon: 82, lat: 42, globe: 0.62, ease: 'soft', path: 'direct', drift: { pan: [0.6, 0] } },
    { from: E(12) + 0.05, t: T.china3 + 0.35, lon: 106, lat: 38, span: 6400, ease: 'soft', path: 'direct', drift: { zoom: 1.5 } },
    { from: E(13) + 0.05, t: END - 0.1, lon: 104, lat: 40, span: 5600, ease: 'soft', path: 'direct' },
  ]);

  // ---------------- flag characters (voiced quips: talk = their line) ----------------
  let sd = 1; const fc = (o) => new FlagChar(Object.assign({ size: 0.12, seed: sd++ }, o));
  const talk = (i) => [[S(i), E(i)]];
  // voiced quip: mouth moves + the spoken line written above the character (same style as the earlier reactions)
  const quip = (i) => ({ talk: talk(i), label: [{ t0: S(i), t1: E(i) + 0.45, text: lines[i].text }] });
  const chars = [
    fc({ img: F.in, lon: 78.5, lat: 22.0, size: 0.06, t0: 1.2, t1: E(0) + 0.3, expr: [[0, 'happy']] }),
    fc({ img: F.cn, lon: 104, lat: 34, size: 0.06, t0: 1.4, t1: E(0) + 0.3, expr: [[0, 'smug']] }),
    fc({ img: F.mn, lon: 103, lat: 47, size: 0.06, t0: 1.6, t1: E(0) + 0.3, expr: [[0, 'happy']] }),
    // India / Bangladesh
    fc({ img: F.bd, lon: 90.4, lat: 23.6, size: 0.10, t0: T.bangladesh, t1: E(2) + 0.3, refSpan: 4300, expr: [[0, 'neutral'], [S(2), 'sad']], ...quip(2) }),
    fc({ img: F.in, lon: 79.0, lat: 21.5, size: 0.11, t0: T.india, t1: E(4) + 0.3, refSpan: 4300, zoomGain: 0.1, expr: [[0, 'happy'], [T.maurya, 'celebrating'], [S(4), 'shocked']], ...quip(4),
      moves: [{ t0: E(2), t1: T.delhi, lon: 79.5, lat: 23.6 }] }),
    // China (Qin)
    fc({ img: F.cn, lon: 111, lat: 31.5, size: 0.11, t0: T.china, t1: E(6) + 0.3, refSpan: 5600, expr: [[0, 'smug'], [T.shrinks + 0.3, 'shocked'], [S(6), 'angry']], ...quip(6) }),
    // USA
    fc({ img: F.us, lon: -104.5, lat: 42.5, size: 0.11, t0: T.ends, t1: E(8) + 0.3, refSpan: 5300, expr: [[0, 'nervous'], [T.hollywood, 'shocked'], [S(8), 'confused']], ...quip(8) }),
    // Italy -> London
    fc({ img: F.it, lon: 12.6, lat: 43.2, size: 0.11, t0: T.roman, t1: E(10) + 0.3, refSpan: 5600, expr: [[0, 'happy'], [T.london, 'celebrating'], [S(10), 'smug']], ...quip(10),
      moves: [{ t0: T.london - 0.1, t1: T.istanbul + 0.5, lon: -9.5, lat: 47.2, arc: 0.06 }] }),
    // Mongolia (to the end)
    fc({ img: F.mn, lon: 103.5, lat: 46.6, size: 0.12, t0: T.mongolia, t1: END + 1, refSpan: 2700, zoomGain: 0.12, expr: [[0, 'happy'], [T.horses, 'smug'], [T.genghis, 'celebrating'], [S(15), 'celebrating']], ...quip(15) }),
    fc({ img: F.cn, lon: 113, lat: 31, size: 0.11, t0: T.china3, t1: END + 1, refSpan: 6400, expr: [[0, 'neutral'], [T.swallowed, 'shocked'], [S(14), 'angry']], ...quip(14) }),
  ];
  const captions = new Captions(caps);
  const sparkle = new Particles({ kind: 'sparkle', lon: P.patna[0], lat: P.patna[1], n: 22, radiusKm: 120, sizeKm: 18, t0: T.patna, t1: E(4) + 0.3, seed: 4 });

  // ---------------- helpers ----------------
  // flag flows in from a seed; retreats back to it after tOut (camera leaving)
  const flow = (st, t, codes, idx, bbox, t0, seed, r1, dur = 0.8, feather = 260, tOut = 1e9, r0 = 0) => {
    if (t < t0) return;
    let r = r0 + (r1 - r0) * EASE.soft(clamp((t - t0) / dur));
    if (t > tOut) r *= 1 - EASE.soft(clamp((t - tOut) / 0.8));
    for (const c of codes) { st.flagFill(c, idx, LOOK.alpha, LOOK.wave, bbox, LOOK.terrain); st.grow(c, { seed, radius: r, noise: 0, feather }); st.border(c, 1); }
  };
  function banner(ctx, t, t0, t1, text, sub) {
    if (t < t0 || t > t1 + 0.3) return;
    const W = api.W, H = api.H, a = clamp((t - t0) / 0.2) * (t > t1 ? 1 - clamp((t - t1) / 0.3) : 1);
    const fs = H * 0.034 * (1 + 0.12 * (1 - smooth(clamp((t - t0) / 0.3))));
    ctx.save(); ctx.globalAlpha = a; ctx.textAlign = 'center'; ctx.fillStyle = '#fff'; ctx.shadowColor = 'rgba(0,0,0,0.65)'; ctx.shadowBlur = H * 0.008;
    ctx.font = `800 ${fs}px Playfair`; ctx.letterSpacing = `${fs * 0.06}px`; ctx.fillText(text, W / 2, H * 0.12);
    if (sub) { const f2 = H * 0.024; ctx.font = `600 ${f2}px Playfair`; ctx.letterSpacing = `${f2 * 0.12}px`; ctx.fillStyle = '#ffe2a0'; ctx.fillText(sub, W / 2, H * 0.12 + fs * 1.05); }
    ctx.restore();
  }
  // map label with an animated red strike-through
  function struck(ctx, camera, lon, lat, text, t, t0, t1, ts, o = {}) {
    drawLabel(ctx, camera, lon, lat, text, t, t0, t1, Object.assign({ size: 0.04 }, o));
    if (t < ts || t > t1 + 0.25) return;
    const p = api.project(camera, lon, lat); if (!p[2]) return;
    const fs = (o.size || 0.04) * camera.W, w = text.length * fs * 0.66, k = EASE.soft(clamp((t - ts) / 0.25));
    const a = t > t1 ? 1 - clamp((t - t1) / 0.25) : 1;
    ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = '#ff3b3b'; ctx.lineWidth = fs * 0.14; ctx.lineCap = 'round'; ctx.shadowColor = 'rgba(0,0,0,0.5)'; ctx.shadowBlur = fs * 0.2;
    ctx.beginPath(); ctx.moveTo(p[0] - w / 2, p[1] + fs * 0.05); ctx.lineTo(p[0] - w / 2 + w * k, p[1] - fs * 0.05); ctx.stroke(); ctx.restore();
  }
  const MISS = [[-95.2, 47.2], [-93.1, 45.0], [-91.2, 43.5], [-91.0, 41.5], [-90.2, 38.6], [-89.2, 37.0], [-89.6, 35.0], [-91.1, 32.3], [-91.3, 31.0], [-90.1, 29.95], [-89.3, 29.1]];
  function riverGlow(ctx, camera, t, t0, t1) {
    if (t < t0 || t > t1 + 0.3) return;
    const a = clamp((t - t0) / 0.3) * (t > t1 ? 1 - clamp((t - t1) / 0.3) : 1), k = EASE.soft(clamp((t - t0) / 0.7));
    const n = Math.max(2, Math.ceil(MISS.length * k)); const pts = MISS.slice(0, n).map(([lo, la]) => api.project(camera, lo, la)).filter((p) => p[2]);
    if (pts.length < 2) return;
    ctx.save(); ctx.globalAlpha = a; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    for (const [w, c, b] of [[0.03, 'rgba(120,200,255,0.35)', 0.03], [0.011, '#8fd3ff', 0.015], [0.004, '#ffffff', 0]]) {
      ctx.strokeStyle = c; ctx.lineWidth = camera.W * w; ctx.shadowColor = '#4ab8ff'; ctx.shadowBlur = camera.W * b;
      ctx.beginPath(); pts.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.stroke();
    }
    ctx.restore();
  }

  // ---------------- SFX (soft palette) ----------------
  const sfx = [
    { t: 1.2, s: 'pop_soft', g: -17 },
    { t: E(0) + 0.05, s: 'whoosh_soft', g: -8 }, { t: T.maurya, s: 'whoosh_light', g: -13 },
    { t: E(2) + 0.05, s: 'whoosh_light', g: -13 }, { t: T.patna, s: 'pop_soft', g: -14 },
    { t: E(4) + 0.05, s: 'whoosh_soft', g: -8 }, { t: T.shrinks, s: 'whoosh_light', g: -13 },
    { t: E(6) + 0.05, s: 'whoosh_soft', g: -8 }, { t: T.ends, s: 'whoosh_light', g: -13 },
    { t: E(8) + 0.05, s: 'whoosh_soft', g: -8 }, { t: T.roman, s: 'whoosh_light', g: -13 },
    { t: E(10) + 0.05, s: 'whoosh_soft', g: -8 }, { t: T.mongolia + 0.1, s: 'pop_soft', g: -14 },
    { t: T.genghis - 0.1, s: 'whoosh_light', g: -12 }, { t: T.swallowed, s: 'boom_soft', g: -11 },
  ];

  return {
    duration: END, camera: cam, sfx, T,
    update(t, st) {
      const Pm = st.params;
      const on = (a, b) => ramp(t, a, a + 0.5) * (1 - ramp(t, b - 0.3, b + 0.2));
      Pm.baseBorder = 0.42 * Math.max(on(0.3, E(0) + 0.5), on(E(0), E(4) + 0.3), on(E(4), E(6) + 0.3), on(E(6), E(8) + 0.3), on(E(8), E(10) + 0.3), on(E(10), END + 1));
      // India -> Maurya Empire (flows out from Pataliputra/Patna)
      flow(st, t, ['MAURYA'], FL['HIST-MAURYA'], BB.MAURYA, T.maurya - 0.1, P.patna, 3300, 1.1, 300, E(4) + 0.05);
      // China: Qin flag over all of China, then everything outside Qin's borders falls away
      if (t >= T.china - 0.05 && t < E(6) + 0.9) {
        flow(st, t, ['QIN'], FL['HIST-QIN'], BB.CHINA, T.china - 0.05, P.xianyang, 4300, 0.6, 300, E(6) + 0.05);
        let r = 4300 * EASE.soft(clamp((t - T.china + 0.05) / 0.6));
        r *= 1 - EASE.soft(clamp((t - T.shrinks - 0.25) / 1.1));     // the rest retreats to the core
        st.flagFill('CHN', FL['HIST-QIN'], LOOK.alpha, LOOK.wave, BB.CHINA, LOOK.terrain); st.grow('CHN', { seed: P.xianyang, radius: r, noise: 0, feather: 300 }); st.border('CHN', 1);
      }
      // USA: 1777 flag over the whole country, then everything west of the Mississippi falls away
      if (t >= T.america - 0.05 && t < E(8) + 0.9) {
        flow(st, t, ['USA1783'], FL['HIST-US1777'], BB.USA, T.america - 0.05, P.philly, 5200, 0.6, 300, E(8) + 0.05);
        let r = 5200 * EASE.soft(clamp((t - T.america + 0.05) / 0.6));
        r *= 1 - EASE.soft(clamp((t - T.mississippi - 0.15) / 1.0));
        st.flagFill('USA', FL['HIST-US1777'], LOOK.alpha, LOOK.wave, BB.USA, LOOK.terrain); st.grow('USA', { seed: P.philly, radius: r, noise: 0, feather: 300 }); st.border('USA', 1);
      }
      // Italy -> Roman Empire (flows out from Rome)
      flow(st, t, ['ROMAN'], FL['HIST-ROMAN'], BB.ROMAN, T.roman - 0.05, P.rome, 3900, 1.2, 300, E(10) + 0.05);
      // Mongol Empire from Karakorum; then China gets swallowed too
      flow(st, t, ['MONGOL'], FL['HIST-MONGOL'], BB.MONGOL, T.genghis - 0.05, P.karakorum, 7000, 1.6, 400);
      flow(st, t, ['QIN', 'CHN'], FL['HIST-MONGOL'], BB.MONGOL, T.swallowed - 0.05, [104, 47], 4200, 0.9, 350);
    },
    drawWorld(t, ctx, camera) {
      const L = (lon, lat, text, a, b, o = {}) => drawLabel(ctx, camera, lon, lat, text, t, a, b, Object.assign({ size: 0.04 }, o));
      // India
      struck(ctx, camera, P.delhi[0], P.delhi[1] + 0.9, 'DELHI', t, T.delhi - 0.1, E(4) + 0.2, T.patna, { size: 0.042 });
      if (t > T.patna - 0.1 && t < E(4) + 0.3) drawPulse(ctx, camera, P.patna[0], P.patna[1], t, T.patna, { r1: 0.07, rings: 2 });
      L(P.patna[0], P.patna[1] - 1.0, 'PATNA', T.patna, E(4) + 0.2, { size: 0.048, color: '#ffe08a' });
      sparkle.draw(ctx, t, camera);
      // China
      L(87.5, 32.2, 'TIBET', T.tibet, E(6) + 0.3, { size: 0.04, color: '#ffd6d6' });
      L(85.0, 41.5, 'XINJIANG', T.xinjiang, E(6) + 0.3, { size: 0.04, color: '#ffd6d6' });
      L(126.5, 46.0, 'MANCHURIA', T.manchuria, E(6) + 0.3, { size: 0.04, color: '#ffd6d6' });
      // USA
      riverGlow(ctx, camera, t, T.mississippi - 0.1, E(8) + 0.2);
      struck(ctx, camera, -99.0, 31.5, 'TEXAS', t, T.texas, E(8) + 0.2, T.texas + 0.2, { size: 0.042 });
      struck(ctx, camera, -116.2, 38.6, 'CALIFORNIA', t, T.california, E(8) + 0.2, T.california + 0.2, { size: 0.04 });
      if (t > T.hollywood - 0.1 && t < E(8) + 0.3) drawPulse(ctx, camera, P.hollywood[0], P.hollywood[1], t, T.hollywood, { r1: 0.05, rings: 1 });
      struck(ctx, camera, P.hollywood[0] + 4.2, P.hollywood[1] - 1.7, 'HOLLYWOOD', t, T.hollywood, E(8) + 0.2, T.hollywood + 0.25, { size: 0.036 });
      // Rome
      L(P.london[0], P.london[1] + 1.4, 'LONDON', T.london, E(10) + 0.3, { size: 0.04 });
      L(P.paris[0] + 1.5, P.paris[1] - 1.4, 'PARIS', T.paris, E(10) + 0.3, { size: 0.04 });
      L(P.istanbul[0] + 1.0, P.istanbul[1] + 1.6, 'ISTANBUL', T.istanbul, E(10) + 0.3, { size: 0.04 });
      for (const [k, w] of [['london', T.london], ['paris', T.paris], ['istanbul', T.istanbul]]) if (t > w - 0.1 && t < E(10)) drawPulse(ctx, camera, P[k][0], P[k][1], t, w, { r1: 0.045, rings: 1 });
      // Mongolia
      if (t > T.mongolia - 0.1 && t < T.genghis) drawPulse(ctx, camera, 103.5, 46.6, t, T.mongolia, { r1: 0.16, rings: 2 });
      L(103.5, 44.0, 'MONGOLIA', T.mongolia, T.genghis, { size: 0.055, color: '#ffffff' });
      for (const c of chars) c.draw(ctx, t, camera);
    },
    drawHud(t, ctx) {
      banner(ctx, t, T.maurya - 0.05, E(4) + 0.2, 'MAURYA EMPIRE', '250 BC');
      banner(ctx, t, T.qin - 0.05, E(6) + 0.2, 'QIN DYNASTY', '221 BC');
      banner(ctx, t, T.ends - 0.1, E(8) + 0.2, 'UNITED STATES', '1783');
      banner(ctx, t, T.roman - 0.05, E(10) + 0.2, 'ROMAN EMPIRE', 'AD 117');
      banner(ctx, t, T.horses - 0.1, E(11) + 0.1, 'MORE HORSES THAN PEOPLE');
      banner(ctx, t, T.genghis - 0.05, END + 1, 'MONGOL EMPIRE', '1279');
      captions.draw(ctx, t, api.W, api.H);
    },
  };
}

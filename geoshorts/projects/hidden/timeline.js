// HIDDEN — "Imagine every country turned into the word hiding inside its name." (68 s, narrator clone + voiced reactions)
// Every country being talked about gets its flag masked inside its borders (house look: flows in, waves, ~80 %).
// Chad's map shape is filled with the Gigachad face (texture assets/flags/x-gigachad-td.png) — nothing floats over
// other countries. Reaction lines are voiced (charvoices.py) AND written above the speaking character.
export async function build(api) {
  const { S2, EASE } = api;
  const { FlagChar, Captions, Counter, drawLabel, drawPulse, drawSpeech, ramp, smooth, clamp, lerp } = S2;
  const P = await import('/engine/web/props.js');
  const words = await (await fetch('/projects/hidden/audio/script_words.json')).json();
  const caps = await (await fetch('/projects/hidden/audio/captions.json')).json();
  const lines = await (await fetch('/projects/hidden/audio/lines.json')).json();
  const RX = await (await fetch('/projects/hidden/audio/reactions_timed.json')).json();
  const E = (i) => lines[i].t1, S = (i) => lines[i].t0;
  const R = (c) => RX.find((r) => r.country === c);
  const wt = (w, n = 1) => { let k = 0; for (const x of words) if (x.w.replace(/[^A-Za-z0-9]/g, '') === w && ++k === n) return x.t0; throw new Error('word ' + w + ' ' + n); };
  const T = {
    spain: wt('Spain'), pain: wt('pain'), stubs: wt('stubs'), toe: wt('toe'), look: wt('look'), toe2: wt('toe', 2), portugal: wt('Portugal'),
    germany: wt('Germany'), germs: wt('germs'), spreading: wt('spreading'), poland: wt('Poland'),
    finland: wt('Finland'), fin: wt('fin'), circles: wt('circles'), sweden: wt('Sweden'), swims: wt('swims'), baltic: wt('Baltic'), happened: wt('happened'),
    brazil: wt('Brazil'), letters: wt('letters'), bra: wt('bra'), half: wt('half'), america: wt('America'),
    chad: wt('Chad'), gigachad: wt('Gigachad'), mogs: wt('mogs'), six: wt('six'),
    turkey: wt('Turkey'), bird: wt('bird'), america2: wt('America', 2), thanksgiving: wt('Thanksgiving'),
  };
  const BRA_T = [T.letters + 0.62, T.letters + 0.95, T.letters + 1.28];   // B, R, A pop one by one while they are spelled
  const END = RX[RX.length - 1].t1 + 0.8;

  // ---------------- assets ----------------
  const FC = ['ES', 'PT', 'DE', 'PL', 'FI', 'SE', 'BR', 'TD', 'TR', 'US', 'X-GIGACHAD-TD', 'X-ROAST-TR'];
  const FL = await api.flags(FC);
  const F = {}; for (const c of ['es', 'pt', 'de', 'pl', 'fi', 'se', 'br', 'ar', 'td', 'ly', 'tr', 'us']) F[c] = await api.image(`/assets/flags/${c}.png`);
  const IMG = { bra: await api.image('/assets/props/bra_brazil.png'), fin: await api.image('/assets/props/shark_fin.png') };
  const LOOK = { alpha: 0.82, wave: 2.4, terrain: 0.35 };
  const BB = { ESP: [-9.4, 3.4, 36.0, 43.8], PRT: [-9.6, -6.2, 36.9, 42.2], DEU: [5.9, 15.0, 47.3, 55.1], POL: [14.1, 24.2, 49.0, 54.9],
    FIN: [20.5, 31.6, 59.8, 70.1], SWE: [11.1, 24.2, 55.3, 69.1], BRA: [-74.0, -34.8, -33.8, 5.3], TCD: [13.47, 24.0, 7.44, 23.45], TUR: [26.0, 44.8, 35.8, 42.1], USA: [-125, -66.9, 24.5, 49.4] };
  const GERM_N = ['POL', 'FRA', 'AUT', 'CZE', 'NLD', 'BEL', 'DNK', 'CHE', 'LUX'];
  const CHAD_N = ['LBY', 'SDN', 'CAF', 'CMR', 'NGA', 'NER'];

  // ---------------- camera ----------------
  const cam = api.camera([
    { t: 0, lon: -48, lat: 24, globe: 0.5 },
    { from: 0.1, t: E(0) + 0.1, lon: -8, lat: 31, globe: 0.55, ease: 'soft', path: 'direct' },                       // globe spin
    { from: E(0) + 0.05, t: T.spain + 0.35, lon: -4.2, lat: 40.0, span: 1500, ease: 'dive', drift: { zoom: 1.5 } },
    { from: T.pain - 0.1, t: T.pain + 0.5, lon: -4.4, lat: 40.1, span: 1200, ease: 'soft', path: 'direct' },          // punch on "pain"
    { from: T.look - 0.1, t: T.portugal + 0.2, lon: -7.6, lat: 39.7, span: 950, ease: 'soft', path: 'direct', drift: { zoom: 1.5 } },
    { from: R('Spain').t0 - 0.05, t: R('Spain').t0 + 0.6, lon: -5.8, lat: 39.9, span: 1300, ease: 'soft', path: 'direct' },   // back to Spain yelling
    { from: R('Portugal').t0 - 0.05, t: R('Portugal').t0 + 0.6, lon: -7.7, lat: 39.7, span: 900, ease: 'soft', path: 'direct' }, // Portugal laughing
    { from: R('Portugal').t1 + 0.05, t: T.germany + 0.3, lon: 13.0, lat: 51.0, span: 1900, ease: 'ref', rho: 1.3, drift: { zoom: 1.5 } },
    { from: T.germs - 0.1, t: T.germs + 0.5, lon: 10.8, lat: 51.1, span: 1450, ease: 'soft', path: 'direct' },           // push on "germs"
    { from: T.spreading, t: T.spreading + 1.0, lon: 13.6, lat: 50.6, span: 2600, ease: 'soft', path: 'direct' },      // pull out as they spread
    { from: R('Germany').t0 - 0.05, t: R('Germany').t0 + 0.6, lon: 11.0, lat: 51.2, span: 1900, ease: 'soft', path: 'direct' },
    { from: R('Poland').t0 - 0.1, t: R('Poland').t0 + 0.6, lon: 18.6, lat: 52.0, span: 1700, ease: 'soft', path: 'direct' },  // Poland panics
    { from: R('Poland').t1 + 0.05, t: T.finland + 0.3, lon: 20.6, lat: 61.2, span: 1650, ease: 'ref', rho: 1.3, drift: { zoom: 1.2 } },
    { from: T.swims, t: T.happened + 0.8, lon: 17.5, lat: 58.4, span: 1750, ease: 'soft', path: 'direct' },
    { from: R('Sweden').t1 + 0.05, t: T.brazil + 0.3, lon: -58, lat: -16, span: 7200, ease: 'ref', rho: 1.4, drift: { zoom: 1.2 } },
    { from: T.letters + 0.5, t: T.letters + 1.3, lon: -56, lat: -13, span: 6400, ease: 'soft', path: 'direct' },       // lean in while spelling
    { from: T.bra, t: T.bra + 0.45, lon: -56, lat: -14, span: 5600, ease: 'soft', path: 'direct' },                    // punch on the impact
    { from: R('Brazil').t0 - 0.05, t: R('Brazil').t0 + 0.6, lon: -55, lat: -16, span: 6800, ease: 'soft', path: 'direct' },
    { from: R('Argentina').t0 - 0.1, t: R('Argentina').t0 + 0.7, lon: -62, lat: -29, span: 5200, ease: 'soft', path: 'direct' },   // look at Argentina
    { from: R('Argentina').t1 + 0.05, t: T.chad + 0.3, lon: 18.6, lat: 15.8, span: 4300, ease: 'ref', rho: 1.4, drift: { zoom: 1.5 } },
    { from: T.gigachad - 0.1, t: T.mogs + 0.2, lon: 18.8, lat: 15.6, span: 3300, ease: 'soft', path: 'direct' },
    { from: T.mogs + 0.25, t: T.mogs + 1.0, lon: 18.6, lat: 16.5, span: 4400, ease: 'soft', path: 'direct' },          // show the mogged neighbours
    { from: R('Chad').t0 - 0.05, t: R('Chad').t0 + 0.6, lon: 18.7, lat: 16.0, span: 3500, ease: 'soft', path: 'direct' },
    { from: R('Libya').t0 - 0.1, t: R('Libya').t0 + 0.7, lon: 18.2, lat: 22.0, span: 3700, ease: 'soft', path: 'direct' },    // Libya stares
    { from: R('Libya').t1 + 0.05, t: T.turkey + 0.35, lon: 35.0, lat: 39.0, span: 2400, ease: 'ref', rho: 1.3, drift: { zoom: 1.5 } },
    { from: T.bird, t: T.america2 - 0.4, lon: 35.0, lat: 39.3, span: 1900, ease: 'soft', path: 'direct' },
    { from: T.america2 - 0.35, t: T.america2 + 0.75, lon: -92, lat: 41, span: 6200, ease: 'ref', rho: 1.3, drift: { zoom: 1.2 } },
    { from: R('Turkey').t0 - 0.15, t: R('Turkey').t0 + 1.0, lon: -38, lat: 42, globe: 0.55, ease: 'soft', path: 'direct' },
  ]);

  // ---------------- flag characters (labels = their voiced lines) ----------------
  const fc = (o) => new FlagChar(Object.assign({ size: 0.12 }, o));
  const say = (c) => { const r = R(c); return { talk: [[r.t0, r.t1]], label: [{ t0: r.t0, t1: r.t1 + 0.5, text: r.text }] }; };
  const chars = [
    fc({ img: F.es, lon: -3.2, lat: 40.6, t0: T.spain, t1: R('Portugal').t1 + 0.3, refSpan: 1500, zoomGain: 0.1,
      expr: [[0, 'happy'], [T.stubs, 'shocked'], [R('Spain').t0, 'angry']], bounce: [R('Spain').t0, R('Spain').t0 + 0.45, R('Spain').t0 + 0.9], ...say('Spain') }),
    fc({ img: F.pt, lon: -8.05, lat: 39.75, size: 0.1, t0: T.portugal, t1: R('Portugal').t1 + 0.3, refSpan: 950, zoomGain: 0.05, expr: [[0, 'smug'], [R('Portugal').t0, 'celebrating']], ...say('Portugal') }),
    fc({ img: F.de, lon: 10.2, lat: 51.4, t0: T.germany, t1: R('Poland').t1 + 0.3, refSpan: 1900, expr: [[0, 'neutral'], [T.germs, 'shocked'], [R('Germany').t0, 'smug']], ...say('Germany') }),
    fc({ img: F.pl, lon: 19.6, lat: 52.3, size: 0.11, t0: T.poland, t1: R('Poland').t1 + 0.3, refSpan: 1900, expr: [[0, 'nervous'], [R('Poland').t0, 'shocked']], ...say('Poland') }),
    fc({ img: F.se, lon: 15.3, lat: 62.6, size: 0.11, t0: T.sweden, t1: R('Sweden').t1 + 0.3, refSpan: 1650, expr: [[0, 'nervous'], [R('Sweden').t0, 'shocked']], ...say('Sweden') }),
    fc({ img: F.br, lon: -41.5, lat: -15.5, size: 0.11, t0: T.brazil, t1: R('Argentina').t1 + 0.3, refSpan: 7200, zoomGain: 0, expr: [[0, 'happy'], [T.bra, 'shocked'], [R('Brazil').t0, 'angry']], ...say('Brazil') }),
    fc({ img: F.ar, lon: -64.5, lat: -35.5, size: 0.1, t0: T.bra + 0.4, t1: R('Argentina').t1 + 0.3, refSpan: 7200, zoomGain: 0, expr: [[0, 'nervous']], look: [[0, [-1, 0]]], ...say('Argentina') }),
    fc({ img: F.ly, lon: 18.0, lat: 28.2, size: 0.1, t0: T.mogs - 0.2, t1: R('Libya').t1 + 0.3, refSpan: 3300, zoomGain: 0, expr: [[0, 'sad'], [R('Libya').t0, 'shocked']], ...say('Libya') }),
    fc({ img: F.tr, lon: 29.0, lat: 41.6, size: 0.1, t0: T.turkey, t1: END + 1, refSpan: 2400, zoomGain: 0.1, expr: [[0, 'happy'], [T.bird, 'nervous']], moves: [{ t0: R('Turkey').t0 - 0.15, t1: R('Turkey').t0 + 0.9, lon: 33.5, lat: 46.5 }], look: [[0, [-1, 0]]], ...say('Turkey') }),
  ];
  const captions = new Captions(caps);
  const mogged = new Counter({ t0: T.mogs, t1: R('Libya').t1 + 0.2, y: 0.07, title: () => 'MOGGED', value: (t) => Math.min(6, Math.floor(1 + (t - T.mogs) / 0.18)), format: (v) => `${v}/6` });
  const share = new Counter({ t0: T.half - 0.1, t1: R('Argentina').t1 + 0.2, y: 0.07, title: () => 'BRAZIL', value: (t) => 47 * EASE.soft(clamp((t - T.half + 0.1) / 0.9)), format: (v) => `${Math.round(v)}%`, unit: 'OF SOUTH AMERICA' });

  // ---------------- helpers ----------------
  const flow = (st, t, codes, idx, bbox, t0, seed, r1, dur = 0.8, feather = 220, tOut = 1e9, o = {}) => {
    if (t < t0) return;
    let r = r1 * EASE.soft(clamp((t - t0) / dur));
    if (t > tOut) r *= 1 - EASE.soft(clamp((t - tOut) / 0.8));
    for (const c of codes) { st.flagFill(c, idx, o.alpha ?? LOOK.alpha, o.wave ?? LOOK.wave, bbox, o.terrain ?? LOOK.terrain); st.grow(c, { seed, radius: r, noise: 0, feather }); st.border(c, 1); }
  };
  // country name with the hidden word lit up (hook)
  function hiddenName(ctx, camera, lon, lat, name, a, b, t, t0, t1) {
    if (t < t0 || t > t1 + 0.3) return;
    const p = api.project(camera, lon, lat); if (!p[2]) return;
    const k = EASE.soft(clamp((t - t0) / 0.3)), fade = t > t1 ? 1 - clamp((t - t1) / 0.3) : 1, fs = camera.W * 0.05 * (0.6 + 0.4 * k);
    ctx.save(); ctx.globalAlpha = fade * k; ctx.font = `800 ${fs}px Lexend`; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    const wTot = ctx.measureText(name).width; let x = p[0] - wTot / 2;
    for (let i = 0; i < name.length; i++) {
      const ch = name[i], hi = i >= a && i < b, w = ctx.measureText(ch).width;
      ctx.lineWidth = fs * 0.2; ctx.strokeStyle = '#141414'; ctx.strokeText(ch, x, p[1]);
      ctx.fillStyle = hi && t > t0 + 0.35 ? '#ffcf3a' : '#ffffff'; ctx.fillText(ch, x, p[1]); x += w;
    }
    ctx.restore();
  }
  const finRoute = [[21.6, 63.6], [19.6, 62.4], [19.3, 61.0], [20.6, 60.3], [22.3, 61.4], [21.9, 63.2], [20.0, 62.6], [19.7, 61.0], [19.9, 59.7], [19.6, 58.3], [18.6, 57.0], [17.2, 55.9], [15.3, 55.3], [13.0, 55.0]];
  const spl = (k) => { const n = finRoute.length - 1, x = Math.max(0, Math.min(n - 1e-6, k)), i = Math.floor(x), f = x - i;
    const Q = [finRoute[Math.max(0, i - 1)], finRoute[i], finRoute[i + 1], finRoute[Math.min(n, i + 2)]];
    const cr = (j) => 0.5 * (2 * Q[1][j] + (-Q[0][j] + Q[2][j]) * f + (2 * Q[0][j] - 5 * Q[1][j] + 4 * Q[2][j] - Q[3][j]) * f * f + (-Q[0][j] + 3 * Q[1][j] - 3 * Q[2][j] + Q[3][j]) * f * f * f);
    return [cr(0), cr(1)]; };
  // loop finishes around "swims", the exit runs through the Baltic until the reaction ends
  const finK = (tt) => tt < T.swims ? 8 * clamp((tt - T.fin + 0.2) / (T.swims - T.fin + 0.2)) : 8 + 5 * clamp((tt - T.swims) / (R('Sweden').t1 - T.swims));

  // ---------------- SFX ----------------
  const sfx = [
    { t: 0.5, s: 'pop_soft', g: -16 }, { t: 1.1, s: 'pop_soft', g: -16 }, { t: 1.7, s: 'pop_soft', g: -16 }, { t: 2.3, s: 'pop_soft', g: -16 },
    { t: E(0) + 0.05, s: 'whoosh_soft', g: -8 }, { t: T.stubs, s: 'impact', g: -12 }, { t: T.look - 0.1, s: 'whoosh_light', g: -14 },
    { t: R('Portugal').t1 + 0.05, s: 'whoosh_soft', g: -8 }, { t: T.germs, s: 'bubble', g: -13 }, { t: T.spreading, s: 'bubble', g: -14 },
    { t: R('Poland').t1 + 0.05, s: 'whoosh_soft', g: -8 }, { t: T.fin - 0.2, s: 'splash', g: -13 },
    { t: R('Sweden').t1 + 0.05, s: 'whoosh_soft', g: -8 }, ...BRA_T.map((t) => ({ t, s: 'pop_soft', g: -13 })), { t: T.bra - 0.08, s: 'boing', g: -12 },
    { t: R('Argentina').t1 + 0.05, s: 'whoosh_soft', g: -8 }, { t: T.gigachad, s: 'sparkle', g: -12 }, { t: T.mogs, s: 'boom_soft', g: -11 },
    { t: R('Libya').t1 + 0.05, s: 'whoosh_soft', g: -8 }, { t: T.thanksgiving - 0.6, s: 'pop_soft', g: -13 }, { t: R('Turkey').t0 - 0.1, s: 'tick', g: -16 },
  ];

  return {
    duration: END, camera: cam, sfx, T,
    update(t, st) {
      const Pm = st.params;
      const on = (a, b) => ramp(t, a, a + 0.5) * (1 - ramp(t, b - 0.3, b + 0.2));
      Pm.baseBorder = 0.45 * Math.max(on(0.3, E(0) + 0.5), on(E(0), R('Portugal').t1 + 0.3), on(R('Portugal').t1, R('Poland').t1 + 0.3),
        on(R('Poland').t1, R('Sweden').t1 + 0.3), on(R('Sweden').t1, R('Argentina').t1 + 0.3), on(R('Argentina').t1, R('Libya').t1 + 0.3), on(R('Libya').t1, END + 1));
      // Spain, then Portugal (the throbbing pinky toe)
      flow(st, t, ['ESP'], FL.ES, BB.ESP, T.spain, [3.5, 42], 1300, 0.7, 160, R('Portugal').t1);
      flow(st, t, ['PRT'], FL.PT, BB.PRT, T.portugal - 0.1, [-6.0, 39.5], 600, 0.5, 60, R('Portugal').t1);
      if (t > T.stubs && t < R('Portugal').t1) { const k = 0.5 + 0.5 * Math.sin((t - T.stubs) * 9); st.flash('PRT', 0.35 * k * (t < T.portugal ? 1 : 0.6)); }
      // Germany, then the germs spread into the neighbours (sickly green front)
      flow(st, t, ['DEU'], FL.DE, BB.DEU, T.germany - 0.05, [10.4, 51.1], 700, 0.6, 90, R('Poland').t1);
      if (t > T.spreading - 0.1 && t < R('Poland').t1 + 0.9) {
        let r = 1300 * EASE.soft(clamp((t - T.spreading + 0.1) / 2.6)); if (t > R('Poland').t1) r *= 1 - EASE.soft(clamp((t - R('Poland').t1) / 0.8));
        for (const c of GERM_N) { st.grow(c, { seed: [10.4, 51.1], radius: r, noise: 80, color: '#86c93c', alpha: 0.55, freq: 1.2 }); st.border(c, 1); }
      }
      // Finland + Sweden
      flow(st, t, ['FIN'], FL.FI, BB.FIN, T.finland - 0.05, [28, 66], 1100, 0.7, 120, R('Sweden').t1);
      flow(st, t, ['SWE'], FL.SE, BB.SWE, T.sweden - 0.05, [15, 63], 1200, 0.7, 120, R('Sweden').t1);
      // Brazil
      flow(st, t, ['BRA'], FL.BR, BB.BRA, T.brazil - 0.05, [-47, -12], 3800, 0.9, 260, R('Argentina').t1);
      // Chad: own flag, then the Gigachad face flows into the same borders; the six neighbours dim (mogged)
      if (t < T.gigachad) flow(st, t, ['TCD'], FL.TD, BB.TCD, T.chad - 0.05, [18.7, 15.4], 1300, 0.6, 120);
      else flow(st, t, ['TCD'], FL['X-GIGACHAD-TD'], BB.TCD, T.gigachad, [18.7, 15.0], 1300, 0.55, 90, R('Libya').t1, { alpha: 0.97, wave: 0.5, terrain: 0.08 });
      if (t > T.gigachad && t < T.gigachad + 0.4) st.flash('TCD', 0.9 * (1 - (t - T.gigachad) / 0.4));
      if (t > T.mogs - 0.05 && t < R('Libya').t1 + 0.9) { CHAD_N.forEach((c, i) => { const k = clamp((t - T.mogs - i * 0.18) / 0.4) * (t > R('Libya').t1 ? 1 - clamp((t - R('Libya').t1) / 0.8) : 1);
        st.fill(c, '#10141a', 0.6 * k); st.border(c, 1); }); }
      // Turkey
      if (t < T.bird) flow(st, t, ['TUR'], FL.TR, BB.TUR, T.turkey - 0.05, [35, 39], 1100, 0.6, 120);
      else flow(st, t, ['TUR'], FL['X-ROAST-TR'], BB.TUR, T.bird - 0.05, [35, 39], 1100, 0.55, 90, 1e9, { alpha: 0.97, wave: 0.4, terrain: 0.08 });
      if (t > T.bird - 0.05 && t < T.bird + 0.35) st.flash('TUR', 0.8 * (1 - (t - T.bird + 0.05) / 0.4));
      flow(st, t, ['USA'], FL.US, BB.USA, T.america2 + 0.15, [-77, 39], 4600, 0.8, 300);
    },
    drawWorld(t, ctx, camera) {
      const W = camera.W;
      // hook: names with the hidden word
      hiddenName(ctx, camera, -3.7, 41.2, 'SPAIN', 1, 5, t, 0.45, E(0) + 0.1);
      hiddenName(ctx, camera, 10.4, 52.2, 'GERMANY', 0, 4, t, 1.05, E(0) + 0.1);
      hiddenName(ctx, camera, 26.0, 63.5, 'FINLAND', 0, 3, t, 1.65, E(0) + 0.1);
      hiddenName(ctx, camera, -44, -6, 'BRAZIL', 0, 3, t, 2.25, E(0) + 0.1);
      hiddenName(ctx, camera, 18.7, 15.4, 'CHAD', 0, 4, t, 2.6, E(0) + 0.1);
      hiddenName(ctx, camera, 35.0, 40.5, 'TURKEY', 0, 6, t, 2.95, E(0) + 0.1);
      // Spain: S-PAIN label, impact on Portugal
      if (t > T.pain - 0.1 && t < T.stubs + 0.6) hiddenName(ctx, camera, -3.5, 42.6, 'SPAIN', 1, 5, t, T.pain - 0.1, T.stubs + 0.4);
      { const p = api.project(camera, -8.2, 39.5); P.drawImpact(ctx, p[0], p[1], W * 0.14, t, T.stubs, 'OUCH!'); }
      if (t > T.portugal && t < R('Portugal').t1) drawPulse(ctx, camera, -8.0, 39.6, t, T.portugal, { r1: 0.08, rings: 2 });
      // germs marching out of Germany
      if (t > T.germs - 0.1 && t < R('Poland').t1 + 0.4) {
        const ends = [[19.0, 52.2], [3.0, 47.6], [14.6, 47.6], [15.4, 49.8], [5.7, 52.2], [5.9, 50.7], [16.4, 51.0], [9.6, 55.2]];
        const fade = t > R('Poland').t1 ? 1 - clamp((t - R('Poland').t1) / 0.4) : 1;
        ctx.save(); ctx.globalAlpha = fade;
        ends.forEach(([lo, la], i) => { const k = EASE.soft(clamp((t - T.spreading - i * 0.15) / 2.2)), pop = clamp((t - T.germs - i * 0.08) / 0.3);
          if (pop <= 0) return; const p = api.project(camera, 10.4 + (lo - 10.4) * k, 51.0 + (la - 51.0) * k);
          P.drawGerm(ctx, p[0], p[1], W * 0.075 * pop, t, i + 1, { form: i % 3 === 0 }); });
        ctx.restore();
      }
      // shark fin: loop near Sweden, then off into the Baltic
      if (t > T.fin - 0.25 && t < R('Sweden').t1 + 0.3) {
        const path = (tt) => { const q = spl(finK(tt)); return api.project(camera, q[0], q[1]); };
        ctx.save(); ctx.globalAlpha = t > R('Sweden').t1 ? 1 - clamp((t - R('Sweden').t1) / 0.3) : 1;
        P.drawFinImage(ctx, IMG.fin, path, W * 0.17, t, T.fin - 0.25); ctx.restore();
      }
      // Brazil: B R A + the bra drop
      if (t > T.letters && t < R('Argentina').t1 + 0.3) {
        ctx.save(); ctx.globalAlpha = t > R('Argentina').t1 ? 1 - clamp((t - R('Argentina').t1) / 0.3) : 1;
        ctx.globalAlpha *= 1 - clamp((t - T.half + 0.35) / 0.3);
        P.drawPopLetters(ctx, W / 2, camera.H * 0.2, W * 0.2, [{ ch: 'B', t: BRA_T[0] }, { ch: 'R', t: BRA_T[1] }, { ch: 'A', t: BRA_T[2] }], t);
        ctx.globalAlpha = t > R('Argentina').t1 ? 1 - clamp((t - R('Argentina').t1) / 0.3) : 1;
        const a = api.project(camera, -74, -12), b = api.project(camera, -34.8, -12), c = api.project(camera, -55.5, -13.5);
        const bw = Math.hypot(b[0] - a[0], b[1] - a[1]) * 1.35; P.drawBraImage(ctx, IMG.bra, c[0], c[1] + bw * 0.33, bw, t, T.bra - 0.5);
        ctx.restore();
      }
      // Chad speaks from inside its own borders (no flag character on top of the face)
      { const r = R('Chad'); if (t >= r.t0 && t <= r.t1 + 0.5) { const p = api.project(camera, 18.7, 23.0); drawSpeech(ctx, r.text, p[0], p[1], W * 0.06, t - r.t0, r.t1 + 0.5 - t, W); } }
      // steam rising off the roast Turkey
      { const p = api.project(camera, 35, 39.6); if (p[2]) P.drawSteam(ctx, p[0], p[1], camera.W * 0.2 * Math.min(1, 2400 / camera.state.span), t, T.bird + 0.2); }
      // Thanksgiving calendar over the USA
      { const p = api.project(camera, -82, 60); if (p[2]) P.drawCalendar(ctx, p[0], p[1] - W * 0.06, W * 0.2 * Math.min(1.25, Math.max(0.75, Math.pow(6200 / camera.state.span, 0.25))), t, T.thanksgiving - 0.6, { label: 'THANKSGIVING' }); }
      for (const ch of chars) ch.draw(ctx, t, camera);
    },
    drawHud(t, ctx) {
      share.draw(ctx, t, api.W, api.H); mogged.draw(ctx, t, api.W, api.H);
      captions.draw(ctx, t, api.W, api.H);
    },
  };
}

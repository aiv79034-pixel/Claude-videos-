// DEMO30 - 30-second training demo. Narration (audio/lines.json) is the master timeline; every event below
// is keyed to a spoken word (times from audio/script_words.json). See SCENE_PLAN.md for the shot list.
export async function build(api) {
  const { S2, EASE } = api;
  const { FlagChar, Captions, Counter, TrueSizeGhost, Particles, CharacterScene, drawLabel, drawPulse, ramp, smooth, clamp, popScale } = S2;
  const words = await (await fetch('/projects/demo30/audio/script_words.json')).json();
  const caps = await (await fetch('/projects/demo30/audio/captions.json')).json();
  const W_ = (i) => words[i].t0;                         // time of the i-th script word
  const wt = (w, n = 1) => { let k = 0; for (const x of words) if (x.w.replace(/[^A-Za-z]/g, '') === w && ++k === n) return x.t0; throw new Error('word ' + w); };

  // ---------------- key times (from narration) ----------------
  const T = {
    earth: wt('Earth'), trade: wt('trade'), europe: wt('Europe'), swiss: wt('Switzerland'), beach: wt('beach'),
    italy: wt('Italy'), slide: wt('slide'), sea: wt('sea'), meanwhile: wt('Meanwhile'), east: wt('east'),
    japan: wt('Japan'), land: wt('land', 2), shrinks: wt('shrinks'), hour: wt('hour'), zoom: wt('Zoom'),
    smaller: wt('smaller'), switz2: wt('Switzerland', 2), tokyo: wt('Tokyo'), chef: wt('chef'), impressed: wt('impressed'),
    planet: wt('planet'), same: wt('same'), before: wt('before'),
  };

  // ---------------- assets ----------------
  const flagImg = {};
  for (const c of ['ch', 'it', 'jp', 'fr', 'de', 'at']) flagImg[c] = await api.image(`/assets/flags/${c}.png`);
  const flagTex = await api.flags(['CH']);
  // character scene: only if the ChatGPT-generated assets exist (REQUIRED_IMAGE_PROMPTS.md)
  const need = ['/assets/backgrounds/tokyo_sushi_bar.png', '/assets/characters/jp_sushi_chef.png', '/assets/characters/ch_swiss_tourist.png'];
  const haveChars = (await Promise.all(need.map(api.exists))).every(Boolean);
  let charScene = null;
  if (haveChars) {
    const [bg, chef, swiss] = await Promise.all(need.map(api.image));
    charScene = new CharacterScene({ t0: T.tokyo + 0.05, t1: T.planet - 0.12, bg, chars: [
      { img: chef, x: 0.30, y: 0.90, h: 0.40, phase: 0, lines: [{ t0: T.impressed - 0.1, t1: T.planet - 0.2, text: 'Hmph.' }] },
      { img: swiss, x: 0.71, y: 0.91, h: 0.40, phase: 1.3, hops: [T.chef] },
    ] });
  }

  // ---------------- camera (CAMERA_SYSTEM.md) ----------------
  const tGlobeEnd = T.europe - 0.55, tDiveEnd = T.europe + 0.55;
  const tTravel0 = T.meanwhile - 0.95, tTravel1 = T.japan - 0.45;
  const tOut0 = T.zoom - 0.05, tOut1 = T.zoom + 1.25;
  const tTokyo0 = T.tokyo - 0.1, tTokyo1 = T.tokyo + 0.75;
  const tFinal0 = T.planet - 0.20, tFinal1 = T.planet + 1.0;
  const cam = api.camera([
    { t: 0, lon: -30, lat: 18, globe: 0.40 },
    { t: tGlobeEnd, lon: 7, lat: 38, globe: 0.50, ease: 'soft', path: 'direct', hold: 0.05 },
    { t: tDiveEnd, lon: 9.2, lat: 46.0, span: 2500, ease: 'dive', hold: 0.25, drift: { zoom: 1.5 } },
    { t: T.italy - 0.2, lon: 8.7, lat: 45.9, span: 1150, ease: 'ref', drift: { zoom: 1.2 } },
    { t: T.sea + 0.3, lon: 8.95, lat: 44.95, span: 860, ease: 'soft', drift: { zoom: 2.0, pan: [0, -0.04] } },
    { t: tTravel0 - 0.01, lon: 8.95, lat: 44.92, span: 840 },
    { t: tTravel1, lon: 137.6, lat: 37.2, span: 1850, ease: 'ref', rho: 1.45, drift: { zoom: 2.0 } },
    { t: T.zoom - 0.1, lon: 137.9, lat: 36.9, span: 1500, ease: 'soft', path: 'direct' },
    { t: tOut1, lon: 74, lat: 39, globe: 0.46, ease: 'dive', hold: 0.15, drift: { pan: [0.6, 0] } },
    { t: T.switz2 + 1.5, lon: 136.0, lat: 37.6, span: 1350, ease: 'ref', drift: { zoom: 2.5 } },
    { t: tTokyo1, lon: 139.72, lat: 35.62, span: 380, ease: 'dive', drift: { zoom: 3.0 } },
    { t: tFinal0, lon: 139.72, lat: 35.64, span: 340 },
    { t: tFinal1, lon: 62, lat: 30, globe: 0.48, ease: 'dive', drift: { pan: [-5, 0], heading: 0 } },
  ]);

  // ---------------- flag characters (CHARACTER_SYSTEM.md) ----------------
  const corridorEnd = [8.92, 44.52];
  const fCH = new FlagChar({ img: flagImg.ch, lon: 8.2, lat: 46.75, size: 0.15, t0: T.swiss, refSpan: 1150, seed: 1,
    expr: [[0, 'happy'], [T.beach - 0.05, 'celebrating'], [T.italy, 'happy'], [T.sea, 'celebrating'], [T.meanwhile - 1.0, 'happy']],
    moves: [{ t0: T.slide - 0.1, t1: T.sea, lon: 8.75, lat: 45.25, arc: 0.0 }],
    label: [{ t0: T.beach + 0.15, t1: T.italy - 0.2, text: 'A beach!' }, { t0: T.sea + 0.25, t1: T.meanwhile - 0.9, text: 'Finally!' }] });
  const fIT = new FlagChar({ img: flagImg.it, lon: 12.3, lat: 42.6, size: 0.15, t0: T.swiss + 0.55, refSpan: 1150, seed: 2,
    expr: [[0, 'neutral'], [T.italy, 'confused'], [T.slide + 0.4, 'nervous'], [T.sea + 0.2, 'sad']] });
  const fFR = new FlagChar({ img: flagImg.fr, lon: 2.6, lat: 46.6, size: 0.13, t0: T.swiss + 0.30, refSpan: 1150, seed: 3, expr: [[0, 'neutral'], [T.sea, 'shocked']] });
  const fDE = new FlagChar({ img: flagImg.de, lon: 10.3, lat: 50.6, size: 0.13, t0: T.swiss + 0.40, refSpan: 1150, seed: 4, expr: [[0, 'neutral'], [T.slide, 'confused']] });
  const fAT = new FlagChar({ img: flagImg.at, lon: 14.4, lat: 47.5, size: 0.13, t0: T.swiss + 0.48, refSpan: 1150, seed: 5, expr: [[0, 'smug'], [T.sea, 'shocked']] });
  const fJP = new FlagChar({ img: flagImg.jp, lon: 138.25, lat: 36.45, size: 0.15, t0: T.japan + 0.05, refSpan: 1700, seed: 6, zoomGain: 0.22,
    expr: [[0, 'nervous'], [T.shrinks, 'sad'], [T.hour, 'shocked'], [T.zoom + 0.2, 'sad'], [T.tokyo + 0.6, 'sleepy']],
    moves: [{ t0: T.tokyo - 0.3, t1: T.tokyo + 0.5, lon: 139.70, lat: 35.69, arc: 0.0 }],
    label: haveChars ? [] : [{ t0: T.impressed - 0.05, t1: T.planet - 0.25, text: 'Hmph.' }] });
  // tiny flags on the opening / final globe (billboards, constant size)
  const gCH = new FlagChar({ img: flagImg.ch, lon: 8.2, lat: 46.8, size: 0.07, t0: T.trade, t1: tGlobeEnd + 0.45, seed: 7, expr: [[0, 'happy']] });
  const gIT = new FlagChar({ img: flagImg.it, lon: 12.5, lat: 42.8, size: 0.07, t0: T.trade + 0.12, t1: tGlobeEnd + 0.45, seed: 8, expr: [[0, 'neutral']] });
  const gJP = new FlagChar({ img: flagImg.jp, lon: 138.2, lat: 36.4, size: 0.07, t0: T.trade + 0.24, t1: tGlobeEnd + 0.2, seed: 9, expr: [[0, 'neutral']] });
  const eCH = new FlagChar({ img: flagImg.ch, lon: 8.4, lat: 46.2, size: 0.085, t0: T.same - 0.25, seed: 10, expr: [[0, 'celebrating']] });
  const eJP = new FlagChar({ img: flagImg.jp, lon: 138.2, lat: 36.4, size: 0.085, t0: T.same - 0.10, seed: 11, expr: [[0, 'sleepy']] });
  const worldFlags = [fFR, fDE, fAT, fIT, fCH, fJP, gCH, gIT, gJP, eCH, eJP];

  // ---------------- shrink + counter ----------------
  const jpFull = api.areaAt('JPN', 0), JP_OFFICIAL = 377975;     // scale baked raster area to the official figure
  const shrinkEndKm = api.kmForArea('JPN', 36500 * jpFull / JP_OFFICIAL);
  const tS0 = T.land, tS1 = T.switz2 - 0.05;
  const shrinkKm = (t) => shrinkEndKm * EASE.soft(clamp((t - tS0) / (tS1 - tS0)));
  const counter = new Counter({ t0: T.japan + 0.15, t1: T.tokyo - 0.25, title: () => 'JAPAN',
    sub: (t) => `HOUR ${Math.max(1, Math.floor(1 + 47 * clamp((t - tS0) / (tS1 - tS0))))}`,
    value: (t) => api.areaAt('JPN', shrinkKm(t)) * JP_OFFICIAL / jpFull, unit: 'km² left' });
  const ghost = new TrueSizeGhost({ polys: api.manifest.shapes.CHE, from: [8.23, 46.8], to: [134.2, 39.3], color: '#617fac', alpha: 0.75,
    t0: T.smaller - 0.15, move: { t0: T.smaller, t1: T.switz2 + 0.2 } });
  const splash = new Particles({ kind: 'ripple', lon: 8.92, lat: 44.33, n: 8, radiusKm: 18, sizeKm: 9, t0: T.sea - 0.05, t1: T.sea + 1.2, seed: 3 });
  const sparkle = new Particles({ kind: 'sparkle', lon: 8.9, lat: 44.6, n: 22, radiusKm: 45, sizeKm: 10, t0: T.sea, t1: T.sea + 1.0, seed: 5 });
  const dust = new Particles({ kind: 'dust', lon: 138.0, lat: 36.3, n: 26, radiusKm: 170, sizeKm: 22, t0: T.shrinks, t1: T.zoom, seed: 9, intensity: 0.8 });
  const captions = new Captions(caps);

  // ---------------- palette (ref-measured) ----------------
  const COL = { CHE: '#5f80b4', FRA: '#896ba1', DEU: '#b78c0f', ITA: '#438b40', AUT: '#be6962', LIE: '#c8a25a', JPN: '#c94f4f', SVN: '#4a8f8c' };
  const appear = (st, code, t, t0, col, alpha = 0.78) => {     // white silhouette flash (3 f) -> colour (12 f)
    if (t < t0) return;
    const k = (t - t0) / 0.10;
    st.fill(code, col, alpha * smooth(clamp((t - t0 - 0.06) / 0.36))).border(code, clamp(k));
    st.flash(code, k < 1 ? 0.9 : 0.9 * (1 - smooth(clamp((t - t0 - 0.10) / 0.30))));
  };
  const chBbox = [5.9, 10.6, 44.1, 47.85];

  // ---------------- SFX cue sheet (SOUND_DESIGN_GUIDE.md) -> mixed by tools/mix.py ----------------
  const sfx = [
    { t: 0.0, s: 'globe_air', g: -14 },
    { t: T.trade, s: 'pop', g: -12 }, { t: T.trade + 0.12, s: 'pop', g: -14 }, { t: T.trade + 0.24, s: 'pop', g: -15 },
    { t: tGlobeEnd - 0.25, s: 'dive', g: -6 },
    { t: T.swiss, s: 'fill', g: -10 }, { t: T.swiss + 0.3, s: 'pop', g: -15 }, { t: T.swiss + 0.4, s: 'pop', g: -16 }, { t: T.swiss + 0.48, s: 'pop', g: -16 }, { t: T.swiss + 0.55, s: 'pop', g: -15 },
    { t: T.beach, s: 'cheer', g: -12 },
    { t: T.slide - 0.15, s: 'slide', g: -10 },
    { t: T.sea - 0.05, s: 'splash', g: -9 }, { t: T.sea + 0.05, s: 'sparkle', g: -14 },
    { t: tTravel0 + 0.05, s: 'travel', g: -5 },
    { t: tTravel1 - 0.15, s: 'arrive', g: -11 },
    { t: T.japan, s: 'fill', g: -10 }, { t: T.japan + 0.05, s: 'pop', g: -13 },
    { t: tS0, s: 'fall', g: -13 },
    ...Array.from({ length: 12 }, (_, i) => ({ t: tS0 + 0.25 + i * 0.36, s: 'tick', g: -17 })),
    { t: T.hour, s: 'shock', g: -12 },
    { t: tOut0, s: 'zoomout', g: -7 },
    { t: T.smaller, s: 'ghost', g: -11 }, { t: T.switz2 + 0.15, s: 'land', g: -9 },
    { t: tTokyo0 - 0.1, s: 'dive', g: -7 },
    { t: T.impressed + 0.1, s: 'meh', g: -12 },
    { t: tFinal0 - 0.25, s: 'riser', g: -12 }, { t: tFinal0, s: 'zoomout', g: -7 },
    { t: T.same - 0.25, s: 'pop', g: -14 }, { t: T.same - 0.1, s: 'pop', g: -15 },
    { t: T.before + 0.15, s: 'final', g: -10 },
  ];

  return {
    duration: 30.0, camera: cam, sfx, T, haveChars,
    update(t, st) {
      const P = st.params;
      // thin white borders on the globe (opener + finale), off on close maps
      P.baseBorder = 0.5 * ramp(t, T.earth - 0.1, T.earth + 0.5) * (1 - ramp(t, tGlobeEnd, tDiveEnd)) + 0.45 * ramp(t, tFinal0 + 0.4, tFinal1);
      // Europe: flash -> fill, staggered like the references
      appear(st, 'CHE', t, T.swiss, COL.CHE);
      appear(st, 'FRA', t, T.swiss + 0.30, COL.FRA); appear(st, 'DEU', t, T.swiss + 0.40, COL.DEU);
      appear(st, 'AUT', t, T.swiss + 0.48, COL.AUT); appear(st, 'ITA', t, T.swiss + 0.55, COL.ITA);
      appear(st, 'LIE', t, T.swiss + 0.45, COL.LIE); appear(st, 'SVN', t, T.swiss + 0.60, COL.SVN);
      // corridor: Italian territory that changes hands with a noisy front sweeping south
      if (t >= T.swiss + 0.55) {
        st.fill('CHE_CORRIDOR', COL.ITA, 0.78 * smooth(clamp((t - T.swiss - 0.61) / 0.36))).border('CHE_CORRIDOR', 1);
        const done = t >= T.sea + 0.02;
        st.owner('CHE_CORRIDOR', done ? 'CHE' : 'ITA');
        const r = 290 * EASE.ref(clamp((t - (T.slide - 0.1)) / (T.sea - T.slide + 0.1)));
        st.grow('CHE_CORRIDOR', { seed: [8.7, 46.45], radius: t < T.slide - 0.1 ? -1 : r, noise: 28, color: COL.CHE, alpha: 0.78, freq: 1.3 });
        if (done) st.flash('CHE_CORRIDOR', 0.85 * (1 - smooth(clamp((t - T.sea) / 0.35))));
      }
      // Swiss flag fill over the new, larger Switzerland (ownership moment, R5/R7 technique)
      const ff = smooth(clamp((t - T.sea - 0.35) / 0.6));
      if (ff > 0) { st.flagFill('CHE', flagTex.CH, ff, 1, chBbox); st.flagFill('CHE_CORRIDOR', flagTex.CH, ff, 1, chBbox); }
      // Japan: appear, then shrink from every coast; the counter reads the same distance field
      appear(st, 'JPN', t, T.japan, COL.JPN);
      if (t >= T.japan) st.shrink('JPN', shrinkKm(t));
      // radial punch for the zoom-through into the character scene
      if (haveChars) {
        st.radial = 0.22 * (ramp(t, T.tokyo - 0.35, T.tokyo + 0.05) - ramp(t, T.tokyo + 0.05, T.tokyo + 0.4));
        st.radialC = [0.5, 0.48];
        if (t >= T.tokyo + 0.05 && t < T.planet - 0.12) st.scene = false;
      }
    },
    drawWorld(t, ctx, camera, st) {
      if (!st.scene && charScene) { charScene.draw(ctx, t, api.W, api.H); return; }
      ghost.draw(ctx, t, camera);
      if (t > T.switz2 - 0.1 && t < T.tokyo) drawLabel(ctx, camera, 134.2, 39.3, 'SWITZERLAND', t, T.switz2 - 0.05, T.tokyo - 0.35, { size: 0.030, dy: -0.075 });
      if (!haveChars) drawLabel(ctx, camera, 139.72, 35.69, 'TOKYO', t, T.tokyo + 0.35, T.planet - 0.35, { size: 0.036, dy: 0.13 });
      splash.draw(ctx, t, camera); sparkle.draw(ctx, t, camera); dust.draw(ctx, t, camera);
      for (const f of worldFlags) f.draw(ctx, t, camera);
      if (t > T.same - 0.3) { drawPulse(ctx, camera, 8.4, 46.6, t, T.same - 0.25, { r1: 0.07, color: '#cfe8ff' }); drawPulse(ctx, camera, 138.2, 36.4, t, T.same - 0.1, { r1: 0.07, color: '#ffd9d0' }); }
    },
    drawHud(t, ctx) {
      captions.draw(ctx, t, api.W, api.H);
      counter.draw(ctx, t, api.W, api.H);
    },
  };
}

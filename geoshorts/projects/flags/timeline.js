// FLAGS — "Imagine every country was taken over by the country with the most similar flag (oldest official wins)."
// Narration: user's cloned voice (52.4 s). House flag look: flag flows into the country, waves, ~80 % opaque.
// Flag characters have no voice: expressions + short written reactions.
// Camera rule: stay on a subject until its sentence ends (from = line end).
export async function build(api) {
  const { S2, EASE } = api;
  const { FlagChar, Captions, Counter, Particles, drawLabel, drawPulse, ramp, smooth, clamp, lerp } = S2;
  const words = await (await fetch('/projects/flags/audio/script_words.json')).json();
  const caps = await (await fetch('/projects/flags/audio/captions.json')).json();
  const lines = await (await fetch('/projects/flags/audio/lines.json')).json();
  const E = (i) => lines[i].t1, S = (i) => lines[i].t0;
  const wt = (w, n = 1) => { let k = 0; for (const x of words) if (x.w.replace(/[^A-Za-z0-9]/g, '') === w && ++k === n) return x.t0; throw new Error('word ' + w + ' ' + n); };
  const T = {
    similar: wt('similar'), official: wt('official'), first: wt('first'), romania: wt('Romania'), thousands: wt('thousands'),
    africa: wt('Africa'), chad: wt('Chad'), same: wt('same'), darker: wt('darker'), blue: wt('blue'), older: wt('older'),
    chad2: wt('Chad', 2), romanian: wt('Romanian'), ireland: wt('Ireland'), west: wt('West'), flipped: wt('flipped'),
    ivory: wt('Ivory'), irish: wt('Irish'), russias: wt('Russias'), slovakias: wt('Slovakias'), slovenias: wt('Slovenias'),
    wake: wt('wake'), russian: wt('Russian'), australia: wt('Australia'), zealand: wt('Zealand'), arguing: wt('arguing'),
    copied: wt('copied'), southeast: wt('Southeast'), indonesias: wt('Indonesias'), identical: wt('identical'), tiny: wt('tiny'),
    monaco: wt('Monaco'), monaco2: wt('Monaco', 2), y1881: wt('1881'), second: wt('second'), rule: wt('rule'), n280: wt('280'),
    people: wt('people'), casino: wt('casino'),
  };
  const END = words[words.length - 1].t1 + 0.75;

  // ---------------- assets ----------------
  const CODES = ['RO', 'TD', 'IE', 'CI', 'RU', 'SK', 'SI', 'AU', 'NZ', 'ID', 'MC'];
  const FL = await api.flags([...CODES.filter((c) => c !== 'MC'), 'MC_FILL']); FL.MC = FL.MC_FILL;   // texture array needs 3:2 layers
  const F = {}; for (const c of CODES) F[c.toLowerCase()] = await api.image(`/assets/flags/${c.toLowerCase()}.png`);
  const LOOK = { alpha: 0.80, wave: 2.4, terrain: 0.35 };          // approved house look
  const BB = { ROU: [20.2, 29.7, 43.6, 48.3], TCD: [13.5, 24.0, 7.4, 23.5], IRL: [-10.5, -6.0, 51.4, 55.4], CIV: [-8.6, -2.5, 4.3, 10.7],
    RUS: [27, 180, 41.2, 78], SVK: [16.8, 22.6, 47.7, 49.6], SVN: [13.4, 16.6, 45.4, 46.9], SKSI: [13.4, 22.6, 45.4, 49.6],
    AUS: [113, 154, -44, -10.6], NZL: [166.4, 178.6, -47.3, -34.4], IDN: [95, 141.1, -11, 6.1], MCO: [7.405, 7.44, 43.722, 43.753] };
  const MC = [7.4215, 43.7375];

  // ---------------- camera ----------------
  const cam = api.camera([
    { t: 0, lon: 8, lat: 24, globe: 0.40 },
    { from: 0.15, t: E(0) + 0.3, lon: 12, lat: 30, globe: 0.47, ease: 'soft', path: 'direct' },
    { from: E(1) + 0.03, t: T.romania + 0.3, lon: 25.0, lat: 45.6, span: 1500, ease: 'dive', drift: { zoom: 1.5 } },
    // "thousands of km away, in the middle of Africa" -> pull out until Romania AND Chad share the frame
    { from: E(2) + 0.05, t: T.chad + 0.2, lon: 21.5, lat: 33.0, span: 5600, ease: 'ref', drift: { zoom: 1.2 } },
    // Chad becomes Romanian: lean in on Chad
    { from: T.chad2 - 0.2, t: T.romanian + 0.4, lon: 19.5, lat: 19.0, span: 3300, ease: 'soft', path: 'direct', drift: { zoom: 1.5 } },
    { from: E(5) + 0.05, t: T.ireland + 0.35, lon: -8.0, lat: 53.3, span: 1300, ease: 'ref', rho: 1.4, drift: { zoom: 1.5 } },
    // "its own flag in West Africa" -> pull out to show Ireland + Ivory Coast
    { from: T.ireland + 0.65, t: T.west + 0.3, lon: -7.0, lat: 30.0, span: 6600, ease: 'ref', drift: { zoom: 1.2 } },
    { from: E(6) + 0.05, t: T.ivory + 0.25, lon: -5.6, lat: 7.6, span: 1700, ease: 'dive', drift: { zoom: 1.5 } },
    { from: E(7) + 0.05, t: T.russias + 0.35, lon: 45, lat: 53, globe: 0.62, ease: 'ref', rho: 1.3, drift: { pan: [0.6, 0] } },
    { from: T.slovakias - 0.15, t: T.slovenias + 0.55, lon: 21.5, lat: 49.0, span: 2700, ease: 'soft', path: 'direct', drift: { zoom: 1.5 } },
    { from: E(9) + 0.05, t: T.australia + 0.3, lon: 149, lat: -32, span: 7600, ease: 'ref', rho: 1.3, drift: { zoom: 1.5 } },
    { from: E(10) + 0.05, t: T.southeast + 0.25, lon: 118, lat: -2.5, span: 5400, ease: 'ref', drift: { zoom: 1.5 } },
    // "Monaco." — dive across the world into the micro-state
    { from: E(12) + 0.02, t: T.monaco + 0.75, lon: MC[0] + 0.004, lat: MC[1] - 0.003, span: 9.5, ease: 'ref', rho: 1.6, drift: { zoom: 1.2 } },
    // "would suddenly rule over 280 million" -> zoom-out back to Indonesia
    { from: E(14) + 0.05, t: T.rule + 0.25, lon: 117, lat: -2.0, span: 5200, ease: 'ref', rho: 1.6, drift: { zoom: 1.5 } },
  ]);

  // ---------------- flag characters ----------------
  let sd = 1; const fc = (o) => new FlagChar(Object.assign({ size: 0.12, seed: sd++ }, o));
  const chars = [
    // hook: look-alike pairs pop on the globe
    fc({ img: F.ro, lon: 25, lat: 46, size: 0.06, t0: T.similar - 0.3, t1: E(1) + 0.3, expr: [[0, 'happy'], [T.official, 'smug']] }),
    fc({ img: F.td, lon: 18.5, lat: 15.5, size: 0.06, t0: T.similar - 0.22, t1: E(1) + 0.3, expr: [[0, 'neutral'], [T.official, 'nervous']] }),
    fc({ img: F.ie, lon: -8, lat: 53, size: 0.06, t0: T.similar - 0.14, t1: E(1) + 0.3, expr: [[0, 'happy']] }),
    fc({ img: F.ci, lon: -5.5, lat: 7.5, size: 0.06, t0: T.similar - 0.06, t1: E(1) + 0.3, expr: [[0, 'confused']] }),
    fc({ img: F.mc, lon: 7.4, lat: 43.7, size: 0.05, aspect: 1.25, t0: T.similar + 0.02, t1: E(1) + 0.3, expr: [[0, 'smug']] }),
    fc({ img: F.ru, lon: 38, lat: 55, size: 0.06, t0: T.similar + 0.1, t1: E(1) + 0.3, expr: [[0, 'smug']] }),
    // Romania
    fc({ img: F.ro, lon: 25.0, lat: 46.2, t0: T.romania, t1: E(5) + 0.3, refSpan: 1500, expr: [[0, 'happy'], [T.chad, 'shocked'], [T.older, 'smug'], [T.chad2, 'celebrating']],
      moves: [{ t0: T.chad2 - 0.1, t1: T.romanian - 0.05, lon: 18.9, lat: 21.0, arc: 0.08 }],
      label: [{ t0: T.same + 0.15, t1: E(3) + 0.2, text: 'Hey, that\'s MY flag!' }, { t0: T.romanian + 0.05, t1: E(5) + 0.3, text: 'Mine now!' }] }),
    fc({ img: F.td, lon: 18.4, lat: 11.8, t0: T.chad, t1: E(5) + 0.3, refSpan: 5600, zoomGain: 0.1, expr: [[0, 'happy'], [T.same + 0.2, 'confused'], [T.older + 0.2, 'nervous'], [T.romanian, 'shocked']],
      label: [{ t0: T.darker - 0.1, t1: E(4) + 0.2, text: 'Darker blue!' }, { t0: T.romanian + 0.1, t1: E(5) + 0.3, text: 'NOOO!' }] }),
    // Ireland -> Ivory Coast
    fc({ img: F.ie, lon: -8.0, lat: 53.5, t0: T.ireland - 0.05, t1: E(7) + 0.3, refSpan: 1300, zoomGain: 0.12, expr: [[0, 'happy'], [T.west, 'shocked'], [T.ivory, 'celebrating']],
      moves: [{ t0: T.flipped - 0.25, t1: E(6) + 0.6, lon: -3.4, lat: 10.4, arc: 0.07 }],
      label: [{ t0: T.west + 0.25, t1: T.flipped - 0.25, text: 'Is that... me?' }] }),
    fc({ img: F.ci, lon: -7.0, lat: 6.4, t0: T.west - 0.05, t1: E(7) + 0.3, refSpan: 6600, zoomGain: 0.1, expr: [[0, 'happy'], [T.flipped, 'confused'], [T.irish - 0.25, 'shocked']],
      label: [{ t0: T.irish - 0.1, t1: E(7) + 0.3, text: 'Top of the morning?!' }] }),
    // Russia -> Slovakia + Slovenia
    fc({ img: F.ru, lon: 42, lat: 56, size: 0.13, t0: T.russias, t1: E(9) + 0.3, refSpan: 9000, zoomGain: 0.0, expr: [[0, 'smug'], [T.wake, 'celebrating']],
      moves: [{ t0: T.slovakias - 0.1, t1: T.slovenias + 0.5, lon: 26.2, lat: 50.2, arc: 0.05 }] }),
    fc({ img: F.sk, lon: 19.4, lat: 50.4, size: 0.10, t0: T.slovakias, t1: E(9) + 0.3, refSpan: 2700, expr: [[0, 'happy'], [T.wake, 'sleepy'], [T.russian, 'shocked']] }),
    fc({ img: F.si, lon: 12.6, lat: 47.6, size: 0.10, t0: T.slovenias, t1: E(9) + 0.3, refSpan: 2700, expr: [[0, 'happy'], [T.wake, 'sleepy'], [T.russian + 0.1, 'shocked']],
      label: [{ t0: T.russian + 0.15, t1: E(9) + 0.3, text: 'Privet?!' }] }),
    // Australia vs New Zealand
    fc({ img: F.au, lon: 137, lat: -24, size: 0.11, t0: T.australia, t1: E(10) + 0.3, expr: [[0, 'happy'], [T.arguing, 'angry']],
      label: [{ t0: T.arguing, t1: T.copied + 0.1, text: 'You copied ME!' }] }),
    fc({ img: F.nz, lon: 172.5, lat: -41.5, size: 0.10, t0: T.zealand, t1: E(10) + 0.3, expr: [[0, 'happy'], [T.arguing + 0.2, 'angry']],
      label: [{ t0: T.copied + 0.15, t1: E(10) + 0.3, text: 'No, YOU did!' }] }),
    // Indonesia + Monaco
    fc({ img: F.id, lon: 113.5, lat: -0.8, size: 0.12, t0: T.indonesias, t1: E(12) + 0.2, refSpan: 5400, expr: [[0, 'happy'], [T.identical, 'smug'], [T.tiny, 'confused']] }),
    fc({ img: F.mc, aspect: 1.25, lon: MC[0] + 0.005, lat: MC[1] + 0.0085, size: 0.13, t0: T.monaco + 0.35, t1: E(14) + 0.3, refSpan: 9.5, zoomGain: 0.0,
      expr: [[0, 'happy'], [T.monaco2, 'smug'], [T.y1881, 'celebrating']], label: [{ t0: T.y1881 - 0.05, t1: E(14) + 0.3, text: 'Since 1881!' }] }),
    fc({ img: F.mc, aspect: 1.25, lon: 110.8, lat: 3.6, size: 0.10, t0: T.rule - 0.1, t1: END + 1, refSpan: 5200, zoomGain: 0.0,
      expr: [[0, 'smug'], [T.people, 'celebrating'], [T.casino - 0.1, 'nervous']] }),
    fc({ img: F.id, lon: 123.5, lat: -3.0, size: 0.10, t0: T.rule - 0.05, t1: END + 1, refSpan: 5200, zoomGain: 0.0,
      expr: [[0, 'confused'], [T.n280, 'shocked'], [T.casino, 'confused']], label: [{ t0: T.casino - 0.1, t1: END + 1, text: 'Into the CASINO?!' }] }),
  ];
  const captions = new Captions(caps);
  const popCounter = new Counter({ t0: T.second, t1: END + 1, y: 0.075, title: () => 'MONACO', sub: () => 'POPULATION',
    value: (t) => { const k = EASE.soft(clamp((t - T.rule) / (T.people - T.rule + 0.25))); return 38000 * Math.pow(280e6 / 38000, k); } });
  const confetti = new Particles({ kind: 'sparkle', lon: 117, lat: -2, n: 40, radiusKm: 1500, sizeKm: 90, t0: T.people, t1: END + 1, seed: 5 });

  // ---------------- helpers ----------------
  const flow = (st, t, codes, idx, bbox, t0, seed, r0, r1, dur = 0.55, feather = 260, tOut = 1e9) => {
    if (t < t0) return;
    let r = r0 + (r1 - r0) * EASE.soft(clamp((t - t0) / dur));
    if (t > tOut) r *= 1 - EASE.soft(clamp((t - tOut) / 0.8));   // flag retreats to its seed as the camera leaves
    for (const c of codes) { st.flagFill(c, idx, LOOK.alpha, LOOK.wave, bbox, LOOK.terrain); st.grow(c, { seed, radius: r, noise: 0, feather }); st.border(c, 1); }
  };
  // HUD comparison card: two flags side by side, names, years (appear at yt), winner badge (at wt0)
  function card(ctx, t, t0, t1, A, B, yt, wt0, blueAt) {
    if (t < t0 || t > t1 + 0.3) return;
    const W = api.W, H = api.H;
    const a = clamp((t - t0) / 0.25) * (t > t1 ? 1 - clamp((t - t1) / 0.3) : 1);
    const slide = (1 - EASE.soft(clamp((t - t0) / 0.4))) * H * 0.04;
    const fw = W * 0.30, gap = W * 0.08, y = H * 0.05 - slide;
    ctx.save(); ctx.globalAlpha = a;
    [A, B].forEach((f, i) => {
      const x = W / 2 + (i ? gap / 2 : -gap / 2 - fw), fh = fw / (f.aspect || 1.5);
      const yy = y + (fw / 1.5 - fh) / 2;
      ctx.save(); ctx.shadowColor = 'rgba(0,0,0,0.5)'; ctx.shadowBlur = H * 0.012; ctx.shadowOffsetY = H * 0.004;
      ctx.fillStyle = '#fff'; ctx.fillRect(x - W * 0.008, yy - W * 0.008, fw + W * 0.016, fh + W * 0.016); ctx.restore();
      ctx.drawImage(f.img, x, yy, fw, fh);
      const win = wt0 !== null && t >= wt0 && f.win;
      if (win) { const k = clamp((t - wt0) / 0.25); ctx.save(); ctx.strokeStyle = '#ffd24a'; ctx.lineWidth = W * 0.009; ctx.shadowColor = '#ffc400'; ctx.shadowBlur = W * 0.03 * k;
        ctx.globalAlpha = a * k; ctx.strokeRect(x - W * 0.014, yy - W * 0.014, fw + W * 0.028, fh + W * 0.028); ctx.restore(); }
      if (blueAt && t >= blueAt) {  // highlight the blue stripe (left third)
        const k = clamp((t - blueAt) / 0.3), p = 0.6 + 0.4 * Math.sin((t - blueAt) * 8);
        ctx.save(); ctx.globalAlpha = a * k; ctx.strokeStyle = '#ffffff'; ctx.lineWidth = W * 0.006 * p; ctx.setLineDash([W * 0.012, W * 0.008]);
        ctx.strokeRect(x + W * 0.004, yy + W * 0.004, fw / 3 - W * 0.008, fh - W * 0.008); ctx.restore();
      }
      ctx.textAlign = 'center'; ctx.fillStyle = '#fff'; ctx.shadowColor = 'rgba(0,0,0,0.65)'; ctx.shadowBlur = H * 0.006;
      let fs = H * 0.022; ctx.font = `700 ${fs}px Playfair`; ctx.letterSpacing = `${fs * 0.08}px`;
      ctx.fillText(f.name, x + fw / 2, y + fw / 1.5 + H * 0.036);
      if (t >= yt) { const k = clamp((t - yt - i * 0.12) / 0.2); fs = H * 0.03 * (1 + 0.15 * (1 - k)); ctx.globalAlpha = a * k;
        ctx.font = `800 ${fs}px Playfair`; ctx.fillStyle = win ? '#ffd24a' : '#fff'; ctx.fillText(f.year, x + fw / 2, y + fw / 1.5 + H * 0.077); ctx.globalAlpha = a; }
      ctx.letterSpacing = '0px';
    });
    ctx.restore();
  }
  function banner(ctx, t, t0, t1, text, y = 0.16) {   // big centre title on the HUD
    if (t < t0 || t > t1 + 0.3) return;
    const W = api.W, H = api.H, a = clamp((t - t0) / 0.2) * (t > t1 ? 1 - clamp((t - t1) / 0.3) : 1);
    const fs = H * 0.036 * (1 + 0.12 * (1 - smooth(clamp((t - t0) / 0.3))));
    ctx.save(); ctx.globalAlpha = a; ctx.textAlign = 'center'; ctx.font = `800 ${fs}px Playfair`; ctx.letterSpacing = `${fs * 0.06}px`;
    ctx.fillStyle = '#fff'; ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = H * 0.008; ctx.fillText(text, W / 2, H * y); ctx.restore();
  }

  // ---------------- SFX (soft palette) ----------------
  const sfx = [
    { t: T.similar - 0.3, s: 'pop_soft', g: -16 },
    { t: E(1) + 0.03, s: 'whoosh_soft', g: -8 }, { t: T.romania, s: 'pop_soft', g: -14 },
    { t: E(2) + 0.05, s: 'whoosh_light', g: -11 }, { t: T.chad, s: 'pop_soft', g: -14 },
    { t: S(4), s: 'pop_soft', g: -16 }, { t: T.chad2 - 0.1, s: 'whoosh_light', g: -12 }, { t: T.romanian, s: 'boom_soft', g: -13 },
    { t: E(5) + 0.05, s: 'whoosh_soft', g: -9 }, { t: T.ireland + 0.65, s: 'whoosh_light', g: -13 },
    { t: E(6) + 0.05, s: 'whoosh_light', g: -11 }, { t: T.ivory, s: 'pop_soft', g: -14 },
    { t: E(7) + 0.05, s: 'whoosh_soft', g: -9 }, { t: T.slovakias - 0.15, s: 'whoosh_light', g: -13 }, { t: T.russian, s: 'boom_soft', g: -13 },
    { t: E(9) + 0.05, s: 'whoosh_soft', g: -8 },
    { t: E(10) + 0.05, s: 'whoosh_soft', g: -9 }, { t: T.indonesias, s: 'pop_soft', g: -14 },
    { t: E(12) + 0.02, s: 'whoosh_soft', g: -7 }, { t: T.monaco + 0.4, s: 'pop_soft', g: -13 },
    { t: E(14) + 0.05, s: 'whoosh_soft', g: -8 }, { t: T.rule + 0.1, s: 'boom_soft', g: -11 },
  ];

  return {
    duration: END, camera: cam, sfx, T,
    update(t, st) {
      const P = st.params;
      const on = (a, b) => ramp(t, a, a + 0.5) * (1 - ramp(t, b - 0.3, b + 0.2));
      P.baseBorder = 0.45 * Math.max(on(0.4, E(1) + 0.6), on(E(2), E(5) + 0.3), on(E(5), E(7) + 0.3), on(E(7), E(9) + 0.3), on(E(10), E(12) + 0.4), on(E(14), END + 1));
      // --- Romania, then Chad flies "the same" flag; Romania's (older) takes Chad ---
      flow(st, t, ['ROU'], FL.RO, BB.ROU, T.romania, [16, 46], 500, 1300, 0.45, 90, E(5) + 0.05);
      if (t < T.chad2 + 0.1) flow(st, t, ['TCD'], FL.TD, BB.TCD, T.chad, [19, 32], 700, 2700, 0.5, 160, E(5) + 0.05);
      else { flow(st, t, ['TCD'], FL.RO, BB.TCD, T.chad2 + 0.1, [19, 24.5], 200, 2700, 0.85, 220, E(5) + 0.05); st.owner('TCD', 'ROU'); }
      // --- Ireland, Ivory Coast's mirror flag, Ireland takes it ---
      flow(st, t, ['IRL'], FL.IE, BB.IRL, T.ireland, [-14, 53.5], 400, 1000, 0.4, 70, E(7) + 0.05);
      if (t < T.ivory) flow(st, t, ['CIV'], FL.CI, BB.CIV, T.west, [-12, 7.5], 300, 1100, 0.45, 90, E(7) + 0.05);
      else { flow(st, t, ['CIV'], FL.IE, BB.CIV, T.ivory, [-5.5, 13.5], 150, 1100, 0.6, 110, E(7) + 0.05); st.owner('CIV', 'IRL'); }
      // --- Russia, Slovakia, Slovenia -> Russian ---
      flow(st, t, ['RUS'], FL.RU, BB.RUS, T.russias, [20, 56], 1500, 9500, 0.9, 400, E(9) + 0.05);
      if (t < S(9) + 0.1) {
        flow(st, t, ['SVK'], FL.SK, BB.SVK, T.slovakias, [16.5, 48.7], 100, 650, 0.35, 50, E(9) + 0.05);
        flow(st, t, ['SVN'], FL.SI, BB.SVN, T.slovenias, [13.0, 46.1], 80, 400, 0.35, 40, E(9) + 0.05);
      } else { flow(st, t, ['SVK'], FL.RU, BB.SVK, S(9) + 0.1, [24.0, 49.3], 150, 900, 0.8, 120, E(9) + 0.05); flow(st, t, ['SVN'], FL.RU, BB.SVN, S(9) + 0.35, [19.0, 47.0], 100, 800, 0.8, 100, E(9) + 0.05); st.owner('SVK', 'RUS'); st.owner('SVN', 'RUS'); }
      // --- Australia, New Zealand (each keeps its own: still arguing) ---
      if (t < E(10) + 0.15) {
        flow(st, t, ['AUS'], FL.AU, BB.AUS, T.australia, [100, -28], 1500, 5200, 0.6, 300);
        flow(st, t, ['NZL'], FL.NZ, BB.NZL, T.zealand, [165, -40], 300, 1500, 0.45, 90);
      } else {   // un-flow (retreat to the seeds) as the camera leaves
        const k = EASE.soft(clamp((t - E(10) - 0.15) / 0.8));
        if (k < 1) { flow(st, t, ['AUS'], FL.AU, BB.AUS, 0, [100, -28], 5200 * (1 - k), 5200 * (1 - k), 1, 300); flow(st, t, ['NZL'], FL.NZ, BB.NZL, 0, [165, -40], 1500 * (1 - k), 1500 * (1 - k), 1, 90); }
      }
      // --- Indonesia; Monaco; Monaco's flag takes Indonesia ---
      if (t < T.rule) flow(st, t, ['IDN'], FL.ID, BB.IDN, T.indonesias, [90, 0], 800, 5500, 0.7, 300);
      else { flow(st, t, ['IDN'], FL.MC, BB.IDN, T.rule, [100, 8], 200, 5500, 0.9, 320); st.owner('IDN', 'MCO'); }
      if (t >= T.monaco + 0.3) {   // micro-state: no growth mask (float precision at 1 km scale) -> fade the flag in
        st.flagFill('MCO_GB', FL.MC, LOOK.alpha * smooth(clamp((t - T.monaco - 0.3) / 0.45)), LOOK.wave, BB.MCO, LOOK.terrain);
        st.grow('MCO_GB', { seed: MC, radius: -1, noise: 0 }); st.border('MCO_GB', 1);
      }
      st.owner('MCO', 'FRA');
    },
    drawWorld(t, ctx, camera) {
      const L = (lon, lat, text, a, b, o = {}) => drawLabel(ctx, camera, lon, lat, text, t, a, b, Object.assign({ size: 0.04 }, o));
      L(19.0, 47.1, 'RUSSIA', T.russian + 0.05, E(9) + 0.3, { size: 0.05, color: '#ffe2d8' });
      
      L(MC[0], MC[1] - 0.013, 'MONACO', T.monaco + 0.25, E(14) + 0.3, { size: 0.05 });
      L(117, -9.6, 'MONACO', T.rule + 0.4, END + 1, { size: 0.065, color: '#fff' });
      if (t > T.chad2 && t < E(5)) drawPulse(ctx, camera, 18.7, 15.5, t, T.romanian, { r1: 0.12, rings: 2 });
      if (t > T.ivory && t < E(7)) drawPulse(ctx, camera, -5.5, 7.5, t, T.irish, { r1: 0.10, rings: 2 });
      if (t > T.rule && t < END) drawPulse(ctx, camera, 117, -2, t, T.rule + 0.2, { r1: 0.18, rings: 2 });
      confetti.draw(ctx, t, camera);
      for (const c of chars) c.draw(ctx, t, camera);
    },
    drawHud(t, ctx) {
      banner(ctx, t, T.official, E(1) + 0.2, 'OLDEST FLAG WINS');
      banner(ctx, t, T.arguing, E(10) + 0.3, 'WHO COPIED WHO?!');
      card(ctx, t, S(4) - 0.1, T.chad2 - 0.15, { img: F.ro, name: 'ROMANIA', year: '1867', win: true }, { img: F.td, name: 'CHAD', year: '1959' },
        T.older - 0.05, T.older + 0.3, T.darker - 0.1);
      card(ctx, t, T.monaco2 - 0.2, E(14) + 0.25, { img: F.mc, aspect: 1.25, name: 'MONACO', year: '1881', win: true }, { img: F.id, name: 'INDONESIA', year: '1945' },
        T.y1881 - 0.1, T.y1881 + 0.3, null);
      popCounter.draw(ctx, t, api.W, api.H);
      captions.draw(ctx, t, api.W, api.H);
    },
  };
}

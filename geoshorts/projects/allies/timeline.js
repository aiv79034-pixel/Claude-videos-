// ALLIES — "What if every country united with its oldest ally?"  Narration: user's cloned voice (42.4 s).
// House flag look: flag flows into the country (R5) then waves, ~80 % opaque with terrain visible.
// Flag characters have no voice: they react with expressions + short written speech labels.
// Camera rule: stay on a subject until its sentence ends (from = previous line end).
export async function build(api) {
  const { S2, EASE } = api;
  const { FlagChar, Captions, Particles, drawLabel, drawPulse, ramp, smooth, clamp, lerp } = S2;
  const words = await (await fetch('/projects/allies/audio/script_words.json')).json();
  const caps = await (await fetch('/projects/allies/audio/captions.json')).json();
  const lines = await (await fetch('/projects/allies/audio/lines.json')).json();
  const E = (i) => lines[i].t1, S = (i) => lines[i].t0;
  const wt = (w, n = 1) => { let k = 0; for (const x of words) if (x.w.replace(/[^A-Za-z0-9]/g, '') === w && ++k === n) return x.t0; throw new Error('word ' + w + ' ' + n); };
  const T = {
    ally: wt('ally'), britain: wt('Britain'), portugal: wt('Portugal'), one: wt('one'), y1373: wt('1373'),
    sunny: wt('sunny'), holidays: wt('holidays'), america: wt('America'), france: wt('France'), helped: wt('helped'),
    independence: wt('independence'), britain3: wt('Britain', 3), britain4: wt('Britain', 4), uncomfortable: wt('uncomfortable'),
    pakistan: wt('Pakistan'), china: wt('China'), unite2: wt('unite', 2), arabian: wt('Arabian'), sea: wt('Sea'),
    australia: wt('Australia'), zealand: wt('Zealand'), enormous: wt('enormous'), pacific: wt('Pacific'),
    complicated: wt('complicated'), france2: wt('France', 2), scotland: wt('Scotland'), y1295: wt('1295'), existed: wt('existed'),
    scotland2: wt('Scotland', 2), independent: wt('independent'), france3: wt('France', 3), britain5: wt('Britain', 5),
    land: wt('land'), border: wt('border'), america2: wt('America', 2),
  };
  const END = words[words.length - 1].t1 + 0.75;

  // ---------------- assets ----------------
  const FL = await api.flags(['GB', 'PT', 'FR', 'CN', 'AU', 'PK', 'US', 'GB-SCT']);
  const F = {}; for (const c of ['gb', 'pt', 'fr', 'us', 'cn', 'pk', 'au', 'nz', 'gb-sct']) F[c] = await api.image(`/assets/flags/${c}.png`);
  const LOOK = { alpha: 0.80, wave: 2.4, terrain: 0.35 };          // approved house look
  const BB = { UK: [-8.2, 1.8, 49.9, 60.9], UKPT: [-10.0, 2.0, 36.9, 60.9], PT: [-9.6, -6.2, 36.9, 42.2], FR: [-5.2, 8.3, 42.3, 51.1],
    USA: [-125, -66.9, 24.5, 49.4], CNPK: [60.8, 134.8, 18.1, 53.6], PK: [60.8, 77.9, 23.6, 37.1], AUNZ: [113.1, 178.6, -47.3, -10.6],
    SCOT: [-7.7, -0.7, 54.6, 58.7] };
  const UKC = ['ENGLAND', 'NIRL', 'SCOTLAND', 'GBR'];

  // ---------------- camera ----------------
  const cam = api.camera([
    { t: 0, lon: -25, lat: 33, globe: 0.40 },
    { from: 0.15, t: E(0) + 0.3, lon: -18, lat: 42, globe: 0.50, ease: 'soft', path: 'direct' },
    { from: E(0) + 0.35, t: T.britain + 0.35, lon: -5.0, lat: 48.0, span: 2700, ease: 'dive', drift: { zoom: 1.5 } },
    { from: E(1) + 0.05, t: T.sunny - 0.1, lon: -8.0, lat: 38.4, span: 1150, ease: 'ref', drift: { zoom: 2.0 } },
    { from: E(2) + 0.1, t: T.america + 0.3, lon: -42, lat: 40, globe: 0.50, ease: 'ref', rho: 1.3, drift: { pan: [0.8, 0] } },
    { from: E(3) + 0.05, t: T.britain4 + 0.3, lon: -40, lat: 45, globe: 0.52, ease: 'ref', drift: { pan: [0.8, 0] } },
    { from: E(4) + 0.05, t: T.pakistan + 0.1, lon: 79, lat: 31.5, span: 4300, ease: 'ref', rho: 1.35, drift: { zoom: 1.5 } },
    { from: T.arabian - 0.65, t: T.sea + 0.35, lon: 64.5, lat: 26.0, span: 2300, ease: 'soft', path: 'direct', drift: { zoom: 2.0 } },
    { from: E(5) + 0.05, t: T.australia + 0.25, lon: 152, lat: -32, globe: 0.50, ease: 'ref', rho: 1.3, drift: { pan: [1.0, 0] } },
    { from: E(6) + 0.05, t: T.complicated, lon: -32, lat: 42, globe: 0.48, ease: 'soft', path: 'direct', drift: { pan: [0.8, 0] } },
    { from: E(7) + 0.05, t: T.scotland + 0.2, lon: -2.4, lat: 51.4, span: 1900, ease: 'dive', drift: { zoom: 1.5 } },
    { from: E(8) + 0.05, t: T.scotland2 + 0.3, lon: -3.6, lat: 55.9, span: 950, ease: 'ref', drift: { zoom: 1.5 } },
    { from: E(9) + 0.05, t: T.britain5 + 0.3, lon: -2.6, lat: 55.25, span: 640, ease: 'ref', drift: { zoom: 2.5 } },
  ]);

  // ---------------- flag characters (no voices: expressions + written reactions) ----------------
  let sd = 1; const fc = (o) => new FlagChar(Object.assign({ size: 0.13, seed: sd++ }, o));
  const chars = [
    // hook: the pairs pop on the globe
    fc({ img: F.gb, lon: -2, lat: 53, size: 0.065, t0: T.ally - 0.1, t1: E(0) + 0.6, expr: [[0, 'happy']] }),
    fc({ img: F.pt, lon: -8, lat: 39.5, size: 0.065, t0: T.ally - 0.02, t1: E(0) + 0.6, expr: [[0, 'happy']] }),
    fc({ img: F.us, lon: -98, lat: 39, size: 0.065, t0: T.ally + 0.06, t1: E(0) + 0.6, expr: [[0, 'smug']] }),
    fc({ img: F.fr, lon: 2.5, lat: 46.5, size: 0.065, t0: T.ally + 0.14, t1: E(0) + 0.6, expr: [[0, 'happy']] }),
    // Britain + Portugal
    fc({ img: F.gb, lon: -1.8, lat: 52.6, t0: T.britain, t1: E(2) + 0.3, refSpan: 2700, expr: [[0, 'neutral'], [T.one, 'happy'], [T.sunny - 0.3, 'celebrating']],
      moves: [{ t0: E(1) + 0.05, t1: T.sunny + 0.1, lon: -8.1, lat: 37.6 }], label: [{ t0: T.sunny + 0.15, t1: E(2) + 0.25, text: 'Finally, sunshine!' }] }),
    fc({ img: F.pt, lon: -8.0, lat: 39.8, t0: T.portugal, t1: E(1) + 0.3, refSpan: 2700, expr: [[0, 'happy'], [T.one, 'celebrating']] }),
    // America + France
    fc({ img: F.us, lon: -97, lat: 39.5, size: 0.09, t0: T.america, t1: E(4) + 0.2, expr: [[0, 'neutral'], [T.france, 'happy'], [T.independence, 'celebrating']] }),
    fc({ img: F.fr, lon: 2.4, lat: 46.6, size: 0.08, t0: T.france, t1: E(3) + 0.2, expr: [[0, 'happy'], [T.helped, 'smug']] }),
    fc({ img: F.gb, lon: -1.8, lat: 53.0, size: 0.11, t0: T.britain3 - 0.1, t1: E(4) + 0.25, expr: [[0, 'angry'], [T.britain4, 'nervous']],
      label: [{ t0: T.uncomfortable - 0.2, t1: E(4) + 0.25, text: 'Awkward...' }] }),
    // Pakistan + China
    fc({ img: F.pk, lon: 69.5, lat: 29.8, size: 0.11, t0: T.pakistan, t1: E(5) + 0.25, refSpan: 4300, expr: [[0, 'happy'], [T.unite2, 'celebrating']] }),
    fc({ img: F.cn, lon: 104, lat: 34.5, size: 0.11, t0: T.china, t1: E(5) + 0.25, refSpan: 4300, expr: [[0, 'smug'], [T.arabian, 'celebrating']],
      moves: [{ t0: T.arabian - 0.6, t1: T.sea + 0.3, lon: 64.4, lat: 26.6 }], label: [{ t0: T.sea + 0.3, t1: E(5) + 0.25, text: 'Hello, Arabian Sea!' }] }),
    // Australia + New Zealand
    fc({ img: F.au, lon: 134, lat: -25, size: 0.10, t0: T.australia, t1: E(6) + 0.2, expr: [[0, 'happy'], [T.enormous, 'celebrating']] }),
    fc({ img: F.nz, lon: 172.6, lat: -41.6, size: 0.085, t0: T.zealand, t1: E(6) + 0.2, expr: [[0, 'neutral'], [T.zealand + 0.4, 'shocked']],
      label: [{ t0: T.enormous, t1: E(6) + 0.2, text: 'Wait... what?!' }] }),
    // complicated
    fc({ img: F.gb, lon: -1.8, lat: 53.0, size: 0.07, t0: E(6) + 0.6, t1: E(7) + 0.3, expr: [[0, 'confused']], label: [{ t0: T.complicated, t1: E(7) + 0.3, text: 'Uh oh...' }] }),
    // France + Scotland
    fc({ img: F.fr, lon: 2.4, lat: 46.8, t0: T.france2, t1: E(8) + 0.3, refSpan: 1900, expr: [[0, 'happy'], [T.y1295, 'smug']] }),
    fc({ img: F['gb-sct'], lon: -4.2, lat: 57.0, t0: T.scotland, t1: END + 1, refSpan: 1900, zoomGain: 0.12, expr: [[0, 'happy'], [T.independent, 'celebrating'], [T.france3 + 0.2, 'happy']],
      label: [{ t0: T.france3 + 0.25, t1: E(9) + 0.4, text: 'Bonjour!' }] }),
    fc({ img: F.gb, lon: -1.6, lat: 53.2, t0: T.scotland, t1: END + 1, refSpan: 1900, zoomGain: 0.12, expr: [[0, 'neutral'], [T.independent, 'nervous'], [T.land, 'shocked']],
      label: [{ t0: T.border, t1: END + 1, text: 'WAIT, WHAT?!' }] }),
    fc({ img: F.us, lon: -3.0, lat: 55.75, size: 0.10, t0: T.border - 0.15, t1: END + 1, refSpan: 640, zoomGain: 0.0, expr: [[0, 'smug']],
      label: [{ t0: T.america2, t1: END + 1, text: 'Hi, neighbor!' }] }),
  ];
  const captions = new Captions(caps);
  const sparkle = new Particles({ kind: 'sparkle', lon: -8.2, lat: 37.3, n: 24, radiusKm: 90, sizeKm: 14, t0: T.sunny, t1: E(2) + 0.4, seed: 3 });
  const ripple = new Particles({ kind: 'ripple', lon: 63.5, lat: 25.0, n: 10, radiusKm: 120, sizeKm: 28, t0: T.sea - 0.1, t1: E(5) + 0.4, seed: 6 });

  // ---------------- helpers ----------------
  const flow = (st, t, codes, idx, bbox, t0, seed, r0, r1, dur = 0.55, feather = 260) => {
    if (t < t0) return;
    const r = r0 + (r1 - r0) * EASE.soft(clamp((t - t0) / dur));
    for (const c of codes) { st.flagFill(c, idx, LOOK.alpha, LOOK.wave, bbox, LOOK.terrain); st.grow(c, { seed, radius: r, noise: 0, feather }); st.border(c, 1); }
  };
  // great-circle "alliance" link: dashed glowing arc drawn on the globe surface, label at the middle
  function link(ctx, camera, t, a, b, t0, t1, text, at) {
    if (t < t0 || t > t1 + 0.3) return;
    const k = clamp((t - t0) / 0.6), fade = t > t1 ? 1 - clamp((t - t1) / 0.3) : 1;
    const N = 48, pts = [];
    for (let i = 0; i <= N * k; i++) { const f = i / N; const p = api.project(camera, lerp(a[0], b[0], f), lerp(a[1], b[1], f), 0.012 * Math.sin(Math.PI * f) * Math.min(1, api.gcDistKm(a, b) / 3000)); if (p[2]) pts.push(p); }
    if (pts.length < 2) return;
    ctx.save(); ctx.globalAlpha = fade; ctx.lineCap = 'round';
    ctx.shadowColor = '#ffe9a8'; ctx.shadowBlur = camera.W * 0.016; ctx.strokeStyle = '#fff3c4'; ctx.lineWidth = camera.W * 0.0065;
    ctx.setLineDash([camera.W * 0.014, camera.W * 0.009]); ctx.lineDashOffset = -t * camera.W * 0.03;
    ctx.beginPath(); pts.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.stroke(); ctx.restore();
    if (k >= 1 && text) { const m = at || [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; drawLabel(ctx, camera, m[0], m[1], text, t, t0 + 0.5, t1, { size: 0.036, dy: -0.03 }); }
  }
  function sun(ctx, camera, t) {
    if (t < T.sunny - 0.1 || t > E(2) + 0.6) return;
    const p = api.project(camera, -7.4, 37.0); if (!p[2]) return;
    const a = clamp((t - T.sunny + 0.1) / 0.35) * (t > E(2) ? 1 - clamp((t - E(2)) / 0.5) : 1);
    const R = camera.W * (0.10 + 0.01 * Math.sin(t * 5));
    ctx.save(); ctx.globalAlpha = a; ctx.globalCompositeOperation = 'lighter';
    const g = ctx.createRadialGradient(p[0], p[1], 0, p[0], p[1], R * 2.4);
    g.addColorStop(0, 'rgba(255,236,150,0.85)'); g.addColorStop(0.35, 'rgba(255,200,80,0.35)'); g.addColorStop(1, 'rgba(255,180,60,0)');
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(p[0], p[1], R * 2.4, 0, 6.283); ctx.fill(); ctx.restore();
  }
  const SCOT_BORDER = [[-3.07, 54.98], [-2.9, 55.05], [-2.6, 55.17], [-2.35, 55.33], [-2.2, 55.45], [-2.03, 55.8]];
  function borderGlow(ctx, camera, t) {
    if (t < T.land - 0.15) return;
    const a = clamp((t - T.land + 0.15) / 0.3), pulse = 0.75 + 0.25 * Math.sin((t - T.land) * 9);
    const pts = SCOT_BORDER.map(([lo, la]) => api.project(camera, lo, la)).filter((p) => p[2]); if (pts.length < 2) return;
    ctx.save(); ctx.globalAlpha = a; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    for (const [w, c, b] of [[0.05, 'rgba(255,210,70,0.40)', 0.04], [0.018, '#ffd24a', 0.02], [0.006, '#fffbe8', 0]]) {
      ctx.strokeStyle = c; ctx.lineWidth = camera.W * w * pulse; ctx.shadowColor = '#ffc400'; ctx.shadowBlur = camera.W * b;
      ctx.beginPath(); pts.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.stroke();
    }
    ctx.restore();
  }

  // ---------------- SFX (soft palette) ----------------
  const sfx = [
    { t: T.ally - 0.1, s: 'pop_soft', g: -16 },
    { t: E(0) + 0.35, s: 'whoosh_soft', g: -8 }, { t: T.britain, s: 'pop_soft', g: -14 }, { t: T.one, s: 'whoosh_light', g: -14 },
    { t: E(1) + 0.05, s: 'whoosh_light', g: -10 },
    { t: E(2) + 0.1, s: 'whoosh_soft', g: -9 }, { t: T.france, s: 'whoosh_light', g: -14 },
    { t: E(3) + 0.05, s: 'whoosh_light', g: -11 },
    { t: E(4) + 0.05, s: 'whoosh_soft', g: -9 }, { t: T.china, s: 'whoosh_light', g: -14 }, { t: T.arabian - 0.65, s: 'whoosh_light', g: -12 },
    { t: E(5) + 0.05, s: 'whoosh_soft', g: -9 }, { t: T.australia + 0.1, s: 'whoosh_light', g: -14 },
    { t: E(6) + 0.05, s: 'whoosh_soft', g: -9 },
    { t: E(7) + 0.05, s: 'whoosh_soft', g: -8 }, { t: T.scotland, s: 'pop_soft', g: -14 },
    { t: E(8) + 0.05, s: 'whoosh_light', g: -11 }, { t: T.france3, s: 'whoosh_light', g: -14 },
    { t: E(9) + 0.05, s: 'whoosh_light', g: -11 }, { t: T.land, s: 'boom_soft', g: -10 },
  ];

  return {
    duration: END, camera: cam, sfx, T,
    update(t, st) {
      const P = st.params;
      const on = (a, b) => ramp(t, a, a + 0.5) * (1 - ramp(t, b - 0.3, b + 0.2));
      P.baseBorder = 0.45 * Math.max(on(0.4, E(0) + 0.8), on(E(2) + 0.3, E(4) + 0.4), on(E(6) + 0.3, E(7) + 0.5));
      // --- Britain + Portugal: own flags first, then ONE flag across both (merge) ---
      if (t < T.one) {
        flow(st, t, UKC, FL.GB, BB.UK, T.britain, [-4, 70], 900, 2300, 0.5, 140);
        flow(st, t, ['PRT'], FL.PT, BB.PT, T.portugal, [-20, 39.5], 900, 1500, 0.45, 70);
      } else {
        flow(st, t, UKC, FL.GB, BB.UK, T.britain, [-4, 70], 900, 2300, 0.5, 140);
        flow(st, t, ['PRT'], FL.GB, BB.PT, T.one, [-8, 46], 400, 1100, 0.6, 90);   // Portugal takes the same flag (one country)
        st.owner('PRT', 'ENGLAND');
      }
      if (t >= T.one) for (const c of UKC) st.owner(c, 'ENGLAND');
      // --- America + France: France's flag flows into the USA (R5 move) ---
      if (t >= T.france) {
        flow(st, t, ['FRA'], FL.FR, BB.FR, T.france - 0.05, [20, 47], 1100, 2600, 0.4, 120);
        flow(st, t, ['USA'], FL.FR, BB.USA, T.france, [-40, 37], 2900, 9000, 0.6, 260);
        st.owner('USA', 'FRA');
      }
      // --- Pakistan + China under one flag ---
      if (t >= T.pakistan && t < T.china) flow(st, t, ['PAK'], FL.PK, BB.PK, T.pakistan, [85, 30], 600, 1800, 0.4, 120);
      if (t >= T.china) { flow(st, t, ['CHN', 'PAK'], FL.CN, BB.CNPK, T.china, [150, 35], 1300, 8200, 0.75, 380); st.owner('PAK', 'CHN'); }
      // --- Australia + New Zealand ---
      if (t >= T.australia) { flow(st, t, ['AUS', 'NZL'], FL.AU, BB.AUNZ, T.australia, [95, -28], 1500, 9000, 0.8, 380); st.owner('NZL', 'AUS'); }
      // --- Scotland: independent (Saltire) then joins France (French flag) ---
      if (t >= T.independent - 0.1) {
        const scotFlag = t < T.france3 ? FL['GB-SCT'] : FL.FR;
        const t0 = t < T.france3 ? T.independent - 0.1 : T.france3;
        flow(st, t, ['SCOTLAND'], scotFlag, BB.SCOT, t0, t < T.france3 ? [-4, 66] : [6, 56.5], 900, 1500, 0.5, 90);
        st.owner('SCOTLAND', t < T.france3 ? 'SCOTLAND' : 'FRA');
      }
    },
    drawWorld(t, ctx, camera) {
      sun(ctx, camera, t); sparkle.draw(ctx, t, camera); ripple.draw(ctx, t, camera);
      link(ctx, camera, t, [-9.14, 38.72], [-0.13, 51.5], T.y1373 - 0.55, E(1) + 0.2, 'SINCE 1373');
      link(ctx, camera, t, [2.35, 48.86], [-77.04, 38.9], T.helped - 0.1, E(3) + 0.2, '');
      link(ctx, camera, t, [2.35, 48.86], [-3.19, 55.95], T.y1295 - 0.55, E(8) + 0.2, 'SINCE 1295', [-6.2, 49.6]);
      const L = (lon, lat, text, a, b, o = {}) => drawLabel(ctx, camera, lon, lat, text, t, a, b, Object.assign({ size: 0.04 }, o));
      L(-8.6, 48.6, 'USA: FOUNDED 1776', T.existed - 0.55, E(8) + 0.2, { size: 0.036, font: 'Lexend' });
      L(63.0, 23.2, 'ARABIAN SEA', T.arabian, E(5) + 0.3, { size: 0.04, color: '#e6f4ff' });
      L(-1.6, 55.2, 'LAND BORDER', T.border, END + 1, { size: 0.04, dy: 0.075, color: '#ffe2d8' });
      borderGlow(ctx, camera, t);
      for (const [lo, la, d] of [[-98, 39, 0], [2.4, 46.6, 0.15]]) if (t > T.france && t < E(3)) drawPulse(ctx, camera, lo, la, t, T.france + d, { r1: 0.06, rings: 1 });
      for (const c of chars) c.draw(ctx, t, camera);
    },
    drawHud(t, ctx) { captions.draw(ctx, t, api.W, api.H); },
  };
}

// SMALLEST — "What if every country gave its entire territory to its smallest neighbor?"
// User-supplied voice-over (audio/voice_raw.wav) is the master timeline; key times come from
// audio/script_words.json via wt('Word', n). Shot list: SCENE_PLAN.md.
export async function build(api) {
  const { S2, EASE } = api;
  const { FlagChar, Captions, Counter, TrueSizeGhost, Particles, CharacterScene, drawLabel, drawPulse, drawImpact, ramp, smooth, clamp, popScale, lerp } = S2;
  const words = await (await fetch('/projects/smallest/audio/script_words.json')).json();
  const caps = await (await fetch('/projects/smallest/audio/captions.json')).json();
  const wt = (w, n = 1) => { let k = 0; for (const x of words) if (x.w.replace(/[^A-Za-z0-9]/g, '') === w && ++k === n) return x.t0; throw new Error('word ' + w + ' ' + n); };
  const T = {
    country: wt('country'), smallest: wt('smallest'), america: wt('America'), mexico: wt('Mexico'), border: wt('border'), useless: wt('useless'),
    meanwhile: wt('Meanwhile'), monaco: wt('Monaco'), france: wt('France'), going: wt('going'), central: wt('Central'), to1: wt('to', 2), largest: wt('largest'), weurope: wt('Western'),
    united: wt('United'), ireland: wt('Ireland'), well2: wt('Well', 2), british: wt('British'), but: wt('But'), asia: wt('Asia'),
    nkorea: wt('North'), russia: wt('Russia'), kim: wt('Kim'), test: wt('test'), missiles: wt('missiles'), japan: wt('Japan'),
    meanwhile2: wt('Meanwhile', 2), china: wt('China'), bhutan: wt('Bhutan'), making: wt('making'), europe2: wt('Europe', 3),
    australia: wt('Australia'), nothing: wt('nothing'), noland: wt('no'), but2: wt('But', 2), vatican: wt('Vatican'), italy: wt('Italy'),
    roughly: wt('roughly'), times: wt('times'), size: wt('size', 2), since: wt('since'), toItaly: wt('Italy', 2), italians: wt('Italians'),
    smaller2: wt('smaller', 2), football: wt('football'), complex: wt('complex'),
  };
  const END = words[words.length - 1].t1 + 0.55;

  // ---------------- assets ----------------
  const F = {};
  for (const c of ['us', 'mx', 'mc', 'fr', 'gb', 'ie', 'kp', 'ru', 'jp', 'cn', 'bt', 'au', 'va', 'it']) F[c] = await api.image(`/assets/flags/${c}.png`);
  const wall = api.manifest.borders['USA|MEX'];
  const need = ['/assets/backgrounds/vatican_square.png', '/assets/characters/it_italian_sad.png', '/assets/characters/va_pope.png'];
  const haveChars = (await Promise.all(need.map(api.exists))).every(Boolean);
  let charScene = null;
  if (haveChars) {
    const [bg, it, pope] = await Promise.all(need.map(api.image));
    charScene = new CharacterScene({ t0: T.italians + 0.1, t1: END, bg, chars: [
      { img: pope, x: 0.29, y: 0.90, h: 0.40, phase: 0, hops: [T.smaller2] },
      { img: it, x: 0.71, y: 0.91, h: 0.40, phase: 1.1, lines: [{ t0: T.football, t1: END, text: 'This is it?!' }] }] });
  }

  // ---------------- palette (reference-measured hues) ----------------
  const C = { USA: '#5f80b4', MEX: '#438b40', MCO: '#c94f4f', FRA: '#896ba1', GBR: '#4a6a96', IRL: '#3aa35a', PRK: '#be6962', RUS: '#b78c0f',
    CHN: '#aa8d17', BTN: '#e9964c', AUS: '#e29f3f', VAT: '#e3c34a', ITA: '#438b40', JPN: '#c94f4f' };

  // ---------------- camera (CAMERA_SYSTEM.md) ----------------
  const MC = [7.4188, 43.7350], VA = [12.4534, 41.9032];
  const cam = api.camera([
    { t: 0, lon: -55, lat: 22, globe: 0.40 },
    { t: T.america - 0.6, lon: -98, lat: 34, globe: 0.50, ease: 'soft', path: 'direct', hold: 0.05 },
    { t: T.america + 0.45, lon: -100, lat: 33, span: 4300, ease: 'dive', hold: 0.6, drift: { zoom: 1.5 } },
    { t: T.border + 0.45, lon: -106.2, lat: 31.6, span: 1500, ease: 'ref', drift: { zoom: 2.0, pan: [0.15, 0] } },
    { t: T.meanwhile - 0.45, lon: -105.9, lat: 31.6, span: 1420 },
    { t: T.monaco + 0.25, lon: MC[0] + 0.004, lat: MC[1] - 0.004, span: 9.5, ease: 'ref', rho: 1.6, hold: 0.0, drift: { zoom: 1.2 } },
    { t: T.to1 - 0.05, lon: MC[0] + 0.004, lat: MC[1] - 0.006, span: 8.6, ease: 'soft', path: 'direct' },
    { t: T.largest + 0.1, lon: MC[0], lat: MC[1] - 0.2, span: 300, ease: 'ref', path: 'direct' },
    { t: T.weurope + 0.4, lon: 2.6, lat: 46.4, span: 1550, ease: 'soft', path: 'direct', drift: { zoom: 1.5 } },
    { t: T.united + 0.35, lon: -4.6, lat: 54.4, span: 1150, ease: 'ref', drift: { zoom: 2.0 } },
    { t: T.but - 0.05, lon: -5.0, lat: 54.2, span: 1000, ease: 'soft', path: 'direct' },
    { t: T.but + 0.95, lon: 40, lat: 48, globe: 0.48, ease: 'dive' },
    { t: T.nkorea - 0.05, lon: 105, lat: 52, globe: 0.50, ease: 'soft', path: 'direct', hold: 1.9, drift: { pan: [0.8, 0] } },
    { t: T.test - 0.1, lon: 122, lat: 54, span: 7200, ease: 'ref', drift: { zoom: 1.0 } },
    { t: T.japan + 0.6, lon: 126, lat: 50, span: 6800, ease: 'soft', path: 'direct' },
    { t: T.bhutan + 0.1, lon: 90.4, lat: 27.5, span: 950, ease: 'ref', rho: 1.4, hold: 0.45, drift: { zoom: 1.5 } },
    { t: T.europe2 + 0.2, lon: 100, lat: 34, span: 7400, ease: 'ref', path: 'direct' },
    { t: T.australia + 0.95, lon: 134, lat: -25.5, globe: 0.50, ease: 'ref', rho: 1.3, hold: T.but2 - T.australia - 0.95, drift: { pan: [1.2, 0] } },
    { t: T.but2 + 0.95, lon: 14, lat: 41, globe: 0.50, ease: 'soft', path: 'direct', hold: 0.05 },
    { t: T.vatican + 0.35, lon: VA[0], lat: VA[1] - 0.0015, span: 3.4, ease: 'dive', drift: { zoom: 1.5 } },
    { t: T.italy + 0.1, lon: VA[0], lat: VA[1] - 0.0015, span: 3.2 },
    { t: T.times - 0.05, lon: VA[0], lat: VA[1], span: 320, ease: 'ref', path: 'direct' },
    { t: T.size + 0.3, lon: 12.6, lat: 42.4, span: 1500, ease: 'soft', path: 'direct', hold: 0.5, drift: { zoom: 1.5 } },
    { t: T.toItaly - 0.15, lon: VA[0], lat: VA[1] - 0.001, span: 3.4, ease: 'ref', path: 'direct', drift: { zoom: 1.8 } },
  ]);

  // ---------------- flag characters ----------------
  const fl = (o) => new FlagChar(Object.assign({ size: 0.14, seed: Math.random() * 10 }, o));
  const flags = [
    // hook globe
    fl({ img: F.us, lon: -99, lat: 39.5, size: 0.075, t0: T.smallest - 0.05, t1: T.america + 0.2, expr: [[0, 'neutral']] }),
    fl({ img: F.mx, lon: -102.5, lat: 23.8, size: 0.075, t0: T.smallest + 0.1, t1: T.america + 0.2, expr: [[0, 'happy']] }),
    // America -> Mexico
    fl({ img: F.us, lon: -99, lat: 39.8, t0: T.america + 0.05, t1: T.meanwhile + 0.3, refSpan: 4300, expr: [[0, 'neutral'], [T.mexico, 'shocked'], [T.border, 'sad']] }),
    fl({ img: F.mx, lon: -102.5, lat: 23.6, t0: T.mexico, t1: T.meanwhile + 0.3, refSpan: 4300, expr: [[0, 'happy'], [T.mexico + 0.4, 'celebrating'], [T.useless - 0.2, 'smug']] }),
    // Monaco
    fl({ img: F.mc, lon: MC[0] + 0.006, lat: MC[1] + 0.0105, size: 0.13, t0: T.monaco + 0.1, t1: T.united - 0.3, refSpan: 9, zoomGain: 0.0,
      expr: [[0, 'happy'], [T.france, 'shocked'], [T.to1, 'celebrating']], moves: [{ t0: T.to1, t1: T.weurope, lon: 4.6, lat: 45.2 }],
      label: [{ t0: T.going + 0.1, t1: T.central + 0.6, text: 'Only 2 km²...' }] }),
    fl({ img: F.fr, lon: 2.4, lat: 47.0, size: 0.14, t0: T.largest - 0.1, t1: T.united - 0.3, refSpan: 1550, expr: [[0, 'shocked'], [T.weurope + 0.3, 'sad']] }),
    // UK -> Ireland
    fl({ img: F.gb, lon: -1.6, lat: 52.6, t0: T.united + 0.1, t1: T.but + 0.6, refSpan: 1150, expr: [[0, 'neutral'], [T.ireland, 'shocked'], [T.well2 + 0.2, 'sad']] }),
    fl({ img: F.ie, lon: -8.2, lat: 53.2, t0: T.ireland, t1: T.but + 0.6, refSpan: 1150, expr: [[0, 'happy'], [T.ireland + 0.3, 'celebrating'], [T.british - 0.2, 'smug']],
      label: [{ t0: T.british + 0.1, t1: T.but - 0.1, text: 'Payback.' }] }),
    // North Korea -> Russia
    fl({ img: F.kp, lon: 127.0, lat: 40.2, size: 0.085, t0: T.nkorea + 0.05, t1: T.meanwhile2 + 0.4, refSpan: 9000, zoomGain: 0.25, expr: [[0, 'happy'], [T.russia + 0.2, 'celebrating'], [T.test - 0.2, 'smug']] }),
    fl({ img: F.ru, lon: 95, lat: 62, size: 0.10, t0: T.russia, t1: T.meanwhile2 + 0.4, refSpan: 9000, zoomGain: 0.25, expr: [[0, 'shocked'], [T.kim, 'sad']] }),
    fl({ img: F.jp, lon: 138.3, lat: 36.5, size: 0.085, t0: T.japan - 0.05, t1: T.meanwhile2 + 0.4, refSpan: 7000, zoomGain: 0.25, expr: [[0, 'happy']], label: [{ t0: T.japan + 0.1, t1: T.meanwhile2 + 0.3, text: 'Finally, peace.' }] }),
    // China -> Bhutan
    fl({ img: F.cn, lon: 103, lat: 35.5, t0: T.china + 0.05, t1: T.australia + 0.2, refSpan: 950, zoomGain: 0.12, expr: [[0, 'neutral'], [T.bhutan + 0.2, 'shocked'], [T.making + 0.3, 'sad']] }),
    fl({ img: F.bt, lon: 90.45, lat: 27.45, size: 0.13, t0: T.bhutan, t1: T.australia + 0.2, refSpan: 950, zoomGain: 0.1, expr: [[0, 'happy'], [T.making, 'celebrating']], moves: [{ t0: T.making, t1: T.europe2, lon: 92.5, lat: 31.5 }] }),
    // Australia
    fl({ img: F.au, lon: 134.5, lat: -25.5, size: 0.11, t0: T.australia + 0.05, t1: T.but2 + 0.6, expr: [[0, 'smug'], [T.noland, 'happy']], label: [{ t0: T.nothing, t1: T.but2 - 0.1, text: 'Sorry, no neighbors.' }] }),
    // Vatican
    fl({ img: F.va, lon: VA[0] - 0.0005, lat: VA[1] + 0.0042, size: 0.12, t0: T.vatican + 0.15, t1: T.since + 0.2, refSpan: 3.4, zoomGain: 0.0,
      expr: [[0, 'happy'], [T.italy, 'shocked'], [T.roughly, 'celebrating']], moves: [{ t0: T.italy + 0.2, t1: T.size, lon: 12.6, lat: 42.35 }] }),
    fl({ img: F.it, lon: 15.9, lat: 40.5, size: 0.14, t0: T.italy + 0.4, t1: T.since - 0.2, refSpan: 1500, expr: [[0, 'shocked'], [T.times, 'sad']] }),
    fl({ img: F.it, lon: VA[0] - 0.0005, lat: VA[1] + 0.0035, size: 0.12, t0: T.toItaly + 0.05, refSpan: 3.4, zoomGain: 0.0,
      expr: [[0, 'confused'], [T.smaller2, 'shocked'], [T.football + 0.2, 'sad']], label: [{ t0: T.football, t1: END, text: 'This is it?!' }] }),
  ];

  // ---------------- comparison / counters ----------------
  const cp = [[-73.9731, 40.7644], [-73.9819, 40.7681], [-73.9581, 40.8006], [-73.9494, 40.7968], [-73.9731, 40.7644]];   // Central Park corners
  const centralPark = new TrueSizeGhost({ polys: [cp], from: [-73.9656, 40.7826], to: [7.4255, 43.7192], color: '#4f9a3e', alpha: 0.7, t0: T.central - 0.05, t1: T.to1 + 0.2 });
  const areaCounter = (title, t0, t1, a0, a1, g0, g1, unit = 'km²', fmt) => new Counter({ t0, t1, title: () => title, value: (t) => {
    const f = clamp((t - g0) / (g1 - g0)); const k = f * f * (3 - 2 * f); return a0 + (a1 - a0) * k * k; },
    format: fmt || ((v) => v < 100 ? v.toFixed(2) : Math.round(v).toLocaleString('en-US')), unit });
  const frontCounter = (title, t0, t1, a0, a1, fr, rFull) => new Counter({ t0, t1, title: () => title,
    value: (t) => a0 + (a1 - a0) * Math.min(1, Math.pow(fr(t) / rFull, 1.7)),
    format: (v) => v < 100 ? v.toFixed(2) : Math.round(v).toLocaleString('en-US'), unit: 'km²' });
  const counters = [
    frontCounter('MONACO', T.going, T.weurope + 0.7, 2.02, 2.02 + 551695, (t) => frontR(t, T.to1, T.weurope + 0.2, 1150, 0.42), 1000),
    frontCounter('BHUTAN', T.bhutan + 0.2, T.australia - 0.15, 38394, 38394 + 9596961, (t) => frontR(t, T.making, T.europe2, 5400, 0.32), 4300),
    frontCounter('VATICAN CITY', T.vatican + 0.3, T.since - 0.1, 0.49, 0.49 + 301340, (t) => frontR(t, T.italy + 0.15, T.size + 0.2, 1250, 0.42), 1000),
    frontCounter('ITALY', T.italians - 0.05, END + 1, 0.49, 0.49, () => 0, 1),
  ];
  const captions = new Captions(caps);
  const dust = new Particles({ kind: 'dust', lon: -106.4, lat: 31.6, n: 40, radiusKm: 260, sizeKm: 26, t0: T.useless - 0.05, t1: T.meanwhile - 0.2, seed: 4 });
  const sparkleIE = new Particles({ kind: 'sparkle', lon: -6.5, lat: 54.0, n: 18, radiusKm: 220, sizeKm: 26, t0: T.ireland + 0.3, t1: T.well2, seed: 7 });
  const ripples = new Particles({ kind: 'ripple', lon: 134, lat: -25.5, n: 14, radiusKm: 2300, sizeKm: 220, t0: T.noland - 0.1, t1: T.but2, seed: 2 });
  const sparkleVA = new Particles({ kind: 'sparkle', lon: VA[0], lat: VA[1], n: 26, radiusKm: 0.9, sizeKm: 0.12, t0: T.vatican + 0.1, t1: T.vatican + 1.1, seed: 5 });

  // border wall: grey slab drawn along the real US-Mexico border, rises, then crumbles on "useless"
  function drawWall(ctx, t, camera) {
    const a0 = T.border - 0.05, a1 = T.useless;
    if (t < a0 || t > a1 + 1.0) return;
    const grow = smooth(clamp((t - a0) / 0.55)), fall = smooth(clamp((t - a1) / 0.8));
    const W = camera.W, h = W * 0.016 * (1 - fall * 0.85);
    for (const line of wall) {
      const n = Math.max(2, Math.floor(line.length * grow));
      const pts = line.slice(0, n).map(([lo, la]) => api.project(camera, lo, la)).filter((p) => p[2]);
      if (pts.length < 2) continue;
      ctx.save(); ctx.globalAlpha = 1 - fall; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
      ctx.strokeStyle = 'rgba(0,0,0,0.45)'; ctx.lineWidth = h * 1.5; ctx.beginPath(); pts.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1] + h * 0.5) : ctx.moveTo(p[0], p[1] + h * 0.5))); ctx.stroke();
      ctx.strokeStyle = '#8b8f94'; ctx.lineWidth = h; ctx.beginPath(); pts.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1] - h * 0.3) : ctx.moveTo(p[0], p[1] - h * 0.3))); ctx.stroke();
      ctx.strokeStyle = '#d7dadd'; ctx.lineWidth = h * 0.28; ctx.beginPath(); pts.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1] - h * 0.75) : ctx.moveTo(p[0], p[1] - h * 0.75))); ctx.stroke();
      // posts
      ctx.fillStyle = '#5d6166';
      for (let i = 0; i < pts.length; i += 2) ctx.fillRect(pts[i][0] - h * 0.18, pts[i][1] - h * 0.95, h * 0.36, h * 1.2);
      ctx.restore();
    }
  }
  // missiles: 3D arcs above the sphere from North Korea into (former) Siberia, impact rings on landing
  const MS = [[106, 63], [134, 66.5], [152, 61.5]];
  function drawMissiles(ctx, t, camera) {
    MS.forEach(([lo, la], i) => {
      const t0 = T.missiles - 0.25 + i * 0.22, d = 1.15;
      const k = (t - t0) / d; if (k < 0 || k > 2.2) return;
      const p0 = [126.6, 40.3];
      const N = 40, pts = [];
      const kk = Math.min(k, 1);
      for (let j = 0; j <= N * kk; j++) {
        const f = j / N, lon = lerp(p0[0], lo, f), lat = lerp(p0[1], la, f), alt = 0.09 * Math.sin(Math.PI * f);
        const p = api.project(camera, lon, lat, alt); if (p[2] || alt > 0.01) pts.push(p);
      }
      ctx.save();
      if (k < 1.6 && pts.length > 1) {
        ctx.globalAlpha = k < 1 ? 1 : 1 - (k - 1) / 0.6; ctx.lineCap = 'round';
        ctx.strokeStyle = 'rgba(255,255,255,0.85)'; ctx.lineWidth = camera.W * 0.004; ctx.setLineDash([camera.W * 0.012, camera.W * 0.008]);
        ctx.beginPath(); pts.forEach((p, j) => (j ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.stroke();
        if (k < 1) {
          const hp = pts[pts.length - 1]; ctx.setLineDash([]);
          const g = ctx.createRadialGradient(hp[0], hp[1], 0, hp[0], hp[1], camera.W * 0.03);
          g.addColorStop(0, 'rgba(255,240,200,1)'); g.addColorStop(0.3, 'rgba(255,140,60,0.8)'); g.addColorStop(1, 'rgba(255,80,40,0)');
          ctx.fillStyle = g; ctx.beginPath(); ctx.arc(hp[0], hp[1], camera.W * 0.03, 0, 6.283); ctx.fill();
        }
      }
      ctx.restore();
      drawImpact(ctx, camera, lo, la, t, t0 + d, { r: 0.10, dur: 0.7 });
    });
  }

  // ---------------- helpers ----------------
  const appear = (st, code, t, t0, col, alpha = 0.80) => {
    if (t < t0) return;
    const k = (t - t0) / 0.10;
    st.fill(code, col, alpha * smooth(clamp((t - t0 - 0.06) / 0.36))).border(code, clamp(k));
    st.flash(code, k < 1 ? 0.9 : 0.9 * (1 - smooth(clamp((t - t0 - 0.10) / 0.30))));
  };
  // territory handover: growth front from the small neighbour, then ownership flips (internal border vanishes)
  // follow = k: the front radius tracks k x the camera's current view width, so the advancing edge stays in
  // frame during pull-outs (otherwise the screen is one flat colour while the camera catches up)
  const frontR = (t, t0, t1, rMax, follow = 0) => {
    if (t < t0) return 0;
    let r = rMax * EASE.ref(clamp((t - t0) / (t1 - t0)));
    if (follow) r = Math.min(rMax, Math.max(r * 0.15, follow * cam.at(t).span) * smooth(clamp((t - t0) / 0.25)));
    return r;
  };
  const handover = (st, t, code, toCode, seed, t0, t1, rMax, col, noise = 60, freq = 0.5, follow = 0) => {
    if (t < t0) return;
    const r = frontR(t, t0, t1, rMax, follow);
    st.grow(code, { seed, radius: r, noise, color: col, alpha: 0.80, freq });
    if (t > t1 + 0.05) st.owner(code, toCode);
  };

  // ---------------- SFX cue sheet ----------------
  const sfx = [
    { t: 0.0, s: 'globe_air', g: -14 }, { t: T.smallest, s: 'pop', g: -13 }, { t: T.smallest + 0.15, s: 'pop', g: -14 },
    { t: T.america - 0.75, s: 'dive', g: -6 }, { t: T.america + 0.05, s: 'fill', g: -10 }, { t: T.mexico, s: 'fill', g: -10 }, { t: T.mexico + 0.05, s: 'pop', g: -13 },
    { t: T.mexico + 0.1, s: 'slide', g: -12 }, { t: T.border, s: 'land', g: -9 }, { t: T.useless, s: 'impact', g: -12 }, { t: T.useless + 0.1, s: 'meh', g: -13 },
    { t: T.meanwhile - 0.4, s: 'travel', g: -5 }, { t: T.monaco + 0.05, s: 'arrive', g: -11 }, { t: T.monaco + 0.1, s: 'fill', g: -10 }, { t: T.monaco + 0.2, s: 'pop', g: -13 },
    { t: T.france, s: 'shock', g: -11 }, { t: T.central, s: 'ghost', g: -11 }, { t: T.to1, s: 'zoomout', g: -7 }, { t: T.to1 + 0.1, s: 'riser', g: -15 },
    { t: T.largest - 0.1, s: 'pop', g: -14 }, { t: T.weurope + 0.3, s: 'land', g: -11 },
    { t: T.united - 0.4, s: 'arrive', g: -10 }, { t: T.united + 0.1, s: 'fill', g: -10 }, { t: T.ireland, s: 'fill', g: -10 }, { t: T.ireland + 0.1, s: 'cheer', g: -12 }, { t: T.ireland + 0.3, s: 'sparkle', g: -15 },
    { t: T.british + 0.1, s: 'bubble', g: -13 },
    { t: T.but - 0.05, s: 'zoomout', g: -7 }, { t: T.nkorea, s: 'fill', g: -10 }, { t: T.nkorea + 0.05, s: 'pop', g: -13 }, { t: T.russia, s: 'fill', g: -9 }, { t: T.russia + 0.1, s: 'slide', g: -12 },
    { t: T.missiles - 0.25, s: 'missile', g: -10 }, { t: T.missiles - 0.03, s: 'missile', g: -12 }, { t: T.missiles + 0.19, s: 'missile', g: -13 },
    { t: T.missiles + 0.9, s: 'impact', g: -13 }, { t: T.missiles + 1.12, s: 'impact', g: -15 }, { t: T.missiles + 1.34, s: 'impact', g: -16 },
    { t: T.japan, s: 'pop', g: -13 },
    { t: T.meanwhile2 - 0.3, s: 'travel', g: -6 }, { t: T.china, s: 'fill', g: -10 }, { t: T.bhutan, s: 'fill', g: -10 }, { t: T.bhutan + 0.05, s: 'pop', g: -13 },
    { t: T.making, s: 'zoomout', g: -8 }, { t: T.making + 0.1, s: 'riser', g: -15 }, { t: T.europe2, s: 'land', g: -11 },
    ...Array.from({ length: 6 }, (_, i) => ({ t: T.making + 0.25 + i * 0.38, s: 'tick', g: -18 })),
    { t: T.australia - 0.4, s: 'travel', g: -7 }, { t: T.australia + 0.1, s: 'fill', g: -11 }, { t: T.australia + 0.15, s: 'pop', g: -13 }, { t: T.nothing, s: 'meh', g: -14 },
    { t: T.noland, s: 'water_amb', g: -10 },
    { t: T.but2 - 0.05, s: 'zoomout', g: -8 }, { t: T.vatican - 0.6, s: 'dive', g: -5 }, { t: T.vatican + 0.1, s: 'fill', g: -10 }, { t: T.vatican + 0.15, s: 'sparkle', g: -14 },
    { t: T.italy, s: 'fill', g: -9 }, { t: T.italy + 0.15, s: 'zoomout', g: -6 }, { t: T.italy + 0.2, s: 'riser', g: -13 }, { t: T.roughly + 0.4, s: 'final', g: -10 },
    ...Array.from({ length: 7 }, (_, i) => ({ t: T.italy + 0.4 + i * 0.4, s: 'tick', g: -18 })),
    { t: T.since - 0.15, s: 'dive', g: -7 }, { t: T.toItaly, s: 'fill', g: -10 }, { t: T.toItaly + 0.05, s: 'pop', g: -13 },
    { t: T.smaller2, s: 'fall', g: -12 }, { t: T.complex + 0.35, s: 'meh', g: -11 },
  ];

  return {
    duration: END, camera: cam, sfx, T, haveChars,
    update(t, st) {
      const P = st.params;
      const globeOn = (a, b) => ramp(t, a, a + 0.5) * (1 - ramp(t, b - 0.3, b + 0.2));
      P.baseBorder = 0.5 * Math.max(globeOn(T.country - 0.1, T.america - 0.1), globeOn(T.but + 0.6, T.nkorea + 1.2), globeOn(T.australia - 0.2, T.vatican - 0.6));
      // America -> Mexico
      appear(st, 'USA', t, T.america, C.USA); appear(st, 'MEX', t, T.mexico, C.MEX);
      handover(st, t, 'USA', 'MEX', [-104.5, 30.8], T.mexico + 0.05, T.useless - 0.3, 5600, C.MEX, 260, 0.35);
      // Monaco -> France (geoBoundaries outline at close range; the coarse NE Monaco pixels belong to France)
      appear(st, 'MCO_GB', t, T.monaco, C.MCO, 0.85); st.owner('MCO', 'FRA');
      if (t >= T.france) { appear(st, 'FRA', t, T.france, C.FRA); appear(st, 'MCO', t, T.france, C.FRA); }
      handover(st, t, 'FRA', 'MCO_GB', MC, T.to1, T.weurope + 0.2, 1150, C.MCO, 45, 1.2, 0.42);
      handover(st, t, 'MCO', 'MCO_GB', MC, T.to1, T.to1 + 0.2, 5, C.MCO, 0, 1);
      // UK -> Ireland
      appear(st, 'GBR', t, T.united, C.GBR); appear(st, 'IRL', t, T.ireland, C.IRL);
      handover(st, t, 'GBR', 'IRL', [-6.9, 54.35], T.ireland + 0.1, T.british, 1150, C.IRL, 70, 0.9);
      // North Korea -> Russia (front sweeps across 11 time zones)
      appear(st, 'PRK', t, T.nkorea, C.PRK); appear(st, 'RUS', t, T.russia, C.RUS);
      handover(st, t, 'RUS', 'PRK', [130.6, 42.5], T.russia + 0.1, T.test - 0.2, 9800, C.PRK, 420, 0.25);
      // China -> Bhutan
      appear(st, 'CHN', t, T.china, C.CHN); appear(st, 'BTN', t, T.bhutan, C.BTN);
      handover(st, t, 'CHN', 'BTN', [90.6, 28.0], T.making, T.europe2, 5400, C.BTN, 240, 0.35, 0.32);
      // Australia: nothing changes, glowing coast
      appear(st, 'AUS', t, T.australia, C.AUS);
      if (t > T.noland) st.flash('AUS', 0.35 * Math.sin(Math.PI * clamp((t - T.noland) / 0.6)));
      // Vatican -> Italy, then Vatican's land goes to Italy
      st.owner('VAT', 'ITA'); st.owner('SMR', 'SMR');
      appear(st, 'VAT_GB', t, T.vatican, C.VAT, 0.85);
      if (t >= T.italy) { appear(st, 'ITA', t, T.italy, C.ITA); appear(st, 'VAT', t, T.italy, C.ITA); }
      handover(st, t, 'ITA', 'VAT_GB', VA, T.italy + 0.15, T.size + 0.2, 1250, C.VAT, 30, 1.6, 0.42);
      handover(st, t, 'VAT', 'VAT_GB', VA, T.italy + 0.15, T.italy + 0.3, 3, C.VAT, 0, 1);
      if (t >= T.toItaly) {     // the old Vatican becomes the whole new "Italy"
        const k = (t - T.toItaly) / 0.1;
        st.fill('VAT_GB', C.ITA, 0.85).owner('VAT_GB', 'VAT_GB');
        st.flash('VAT_GB', k < 1 ? 0.9 : 0.9 * (1 - smooth(clamp((t - T.toItaly - 0.1) / 0.3))));
        st.owner('ITA', 'ITA').owner('VAT', 'ITA');
      }
      // character scene (only with user-supplied ChatGPT art)
      if (haveChars) {
        st.radial = 0.22 * (ramp(t, T.italians - 0.3, T.italians + 0.1) - ramp(t, T.italians + 0.1, T.italians + 0.45));
        if (t >= T.italians + 0.1) st.scene = false;
      }
    },
    drawWorld(t, ctx, camera, st) {
      if (!st.scene && charScene) { charScene.draw(ctx, t, api.W, api.H); return; }
      drawWall(ctx, t, camera); dust.draw(ctx, t, camera);
      centralPark.draw(ctx, t, camera);
      if (t > T.central - 0.1 && t < T.to1 + 0.3) {
        drawLabel(ctx, camera, 7.4255, 43.7192, 'CENTRAL PARK', t, T.central, T.to1, { size: 0.03, dy: 0.06, font: 'Lexend', weight: 700 });
        drawLabel(ctx, camera, 7.4188, 43.7395, 'MONACO', t, T.central + 0.15, T.to1, { size: 0.03, dy: -0.10, font: 'Lexend', weight: 700 });
      }
      drawMissiles(ctx, t, camera);
      sparkleIE.draw(ctx, t, camera); ripples.draw(ctx, t, camera); sparkleVA.draw(ctx, t, camera);
      if (t > T.nothing - 0.1 && t < T.but2) drawPulse(ctx, camera, 134, -25.5, t, T.nothing - 0.05, { r0: 0.15, r1: 0.25, rings: 2, dur: 1.1 });
      for (const f of flags) f.draw(ctx, t, camera);
    },
    drawHud(t, ctx) {
      captions.draw(ctx, t, api.W, api.H);
      for (const c of counters) c.draw(ctx, t, api.W, api.H);
      // "x 600,000" stamp under the Vatican counter
      if (t > T.roughly + 0.35 && t < T.since - 0.1) {
        const s = popScale(t, T.roughly + 0.35, 0.3) * (t > T.since - 0.4 ? 1 - clamp((t - T.since + 0.4) / 0.3) : 1);
        ctx.save(); ctx.translate(api.W / 2, api.H * 0.255); ctx.scale(s, s); ctx.rotate(-0.06);
        ctx.font = `800 ${api.H * 0.04}px Playfair`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = api.H * 0.01; ctx.fillStyle = '#ffe27a'; ctx.fillText('× 600,000', 0, 0); ctx.restore();
      }
      if (t > T.europe2 - 0.05 && t < T.australia - 0.15) {
        const a = clamp((t - T.europe2 + 0.05) / 0.25) * (1 - clamp((t - T.australia + 0.45) / 0.3));
        ctx.save(); ctx.globalAlpha = a; ctx.font = `500 ${api.H * 0.017}px Playfair`; ctx.textAlign = 'center'; ctx.fillStyle = '#fff';
        ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = api.H * 0.006; ctx.fillText('Europe ≈ 10,180,000 km²', api.W / 2, api.H * 0.245); ctx.restore();
      }
    },
  };
}

// BORDERS500B — "Imagine that every country on Earth snaps back to its borders from exactly 500 years ago. Part two."
// 43 s, cloned narrator. Flag-character reactions are written (not voiced) above the characters (reactions.json).
// Empire fills: Cross of Burgundy (Charles V), Safavid lion-and-sun, Dannebrog, Swedish flag, Polish colours,
// Songhai = gold fill (no historical flag). Camera rule: stay on a subject until its sentence ends.
export async function build(api) {
  const { S2, EASE } = api;
  const { FlagChar, Captions, drawLabel, drawPulse, ramp, smooth, clamp } = S2;
  const PR = '/projects/borders500b/';
  const words = await (await fetch(PR + 'audio/script_words.json')).json();
  const caps = await (await fetch(PR + 'audio/captions.json')).json();
  const lines = await (await fetch(PR + 'audio/lines.json')).json();
  const RE = (await (await fetch(PR + 'reactions.json')).json()).reactions;
  const E = (i) => lines[i].t1, S = (i) => lines[i].t0;
  const wt = (w, n = 1) => { let k = 0; for (const x of words) if (x.w.replace(/[^A-Za-z0-9]/g, '') === w && ++k === n) return x.t0; throw new Error('word ' + w + ' ' + n); };
  const T = {
    belgium: wt('Belgium'), netherlands: wt('Netherlands'), vanish: wt('vanish'), swallows: wt('swallows'), charles: wt('Charles'),
    spain: wt('Spain'), southern: wt('southern'), mexico: wt('Mexico'), france: wt('France'), surrounded: wt('surrounded'),
    single: wt('single'), king: wt('king'), prison: wt('prison'), sweden: wt('Sweden'), free: wt('free'), denmark: wt('Denmark'),
    norway: wt('Norway'), swallowed: wt('swallowed'), poland: wt('Poland'), lithuania: wt('Lithuania'), merge: wt('merge'),
    monster: wt('monster'), eats: wt('eats'), belarus: wt('Belarus'), kyiv: wt('Kyiv'), persia: wt('Persia'), grabs: wt('grabs'),
    iraq: wt('Iraq'), winner: wt('winner'), exist: wt('exist'), songhai: wt('Songhai'), niger: wt('Niger'), river: wt('River'),
    mali: wt('Mali'), niger2: wt('Niger', 2), timbuktu: wt('Timbuktu'), philippines: wt('Philippines'), cant: wt('cant'),
    prince: wt('prince'), named: wt('named'), born: wt('born'),
  };
  const END = E(10) + 1.1;

  // ---------------- assets ----------------
  const FL = await api.flags(['HIST-BURGUNDY', 'HIST-SAFAVID', 'SE', 'DK', 'PL', 'PH']);
  const F = {}; for (const c of ['nl', 'be', 'fr', 'se', 'no', 'dk', 'by', 'pl', 'lt', 'iq', 'ir', 'ml', 'ph', 'es']) F[c] = await api.image(`/assets/flags/${c}.png`);
  const PIC = { charles: await api.image('/assets/props/portrait_charles5.jpg'), philip: await api.image('/assets/props/portrait_philip2.jpg') };
  const LOOK = { alpha: 0.82, wave: 2.4, terrain: 0.35 };
  const BB = { LOW: [1.8, 7.4, 49.2, 53.7], ESP: [-9.6, 3.5, 35.9, 43.9], ITA: [8.0, 18.7, 36.5, 43.0], MEX: [-105.8, -93.8, 15.5, 23.0],
    SWE: [10.8, 31.8, 55.2, 70.2], NOR: [4.4, 31.2, 57.8, 71.3], DNK: [7.9, 19.2, 54.4, 58.0], PLLT: [14, 34, 47.5, 56.5], PERS: [38.7, 63.5, 25, 39.9], PHL: [116.5, 127, 4.5, 21] };
  const P = { brussels: [4.35, 50.85], madrid: [-3.7, 40.42], paris: [2.35, 48.86], naples: [14.27, 40.85], mexico: [-99.13, 19.43],
    stockholm: [18.07, 59.33], copenhagen: [12.57, 55.68], oslo: [10.75, 59.91], krakow: [19.94, 50.06], vilnius: [25.28, 54.69],
    kyiv: [30.52, 50.45], minsk: [27.56, 53.9], tabriz: [46.29, 38.08], baghdad: [44.36, 33.31], gao: [-0.04, 16.27],
    timbuktu: [-3.0, 16.77], manila: [120.98, 14.6] };
  const NIGER = [[-10.6, 10.2], [-9.4, 11.2], [-8.0, 12.4], [-6.3, 13.4], [-5.0, 14.1], [-4.2, 15.0], [-3.6, 16.0], [-3.0, 16.6], [-1.6, 16.8],
    [-0.05, 16.3], [0.6, 15.5], [1.5, 14.0], [2.1, 13.5], [2.8, 12.4], [3.6, 11.7], [4.4, 10.4], [5.3, 9.3], [6.6, 8.0], [6.7, 6.3], [6.3, 4.6]];

  // ---------------- camera ----------------
  const cam = api.camera([
    { t: 0, lon: 18, lat: 38, globe: 0.40 },
    { from: 0.15, t: E(0), lon: 10, lat: 44, globe: 0.50, ease: 'soft', path: 'direct', drift: { pan: [0.4, 0] } },
    { from: E(0) + 0.05, t: T.belgium + 0.35, lon: 5.0, lat: 51.4, span: 1150, ease: 'dive', drift: { zoom: 1.5 } },
    { from: T.swallows, t: T.charles + 0.2, lon: 4.6, lat: 51.0, span: 1000, ease: 'soft', path: 'direct' },
    { from: T.spain - 0.35, t: T.spain + 0.25, lon: 4, lat: 45, span: 3600, ease: 'soft', path: 'direct' },
    { from: T.southern + 0.05, t: T.mexico + 0.25, lon: -45, lat: 34, globe: 0.52, ease: 'soft', rho: 1.2 },
    { from: E(2) + 0.05, t: T.france + 0.3, lon: 3.2, lat: 47.0, span: 2900, ease: 'ref', rho: 1.2, drift: { zoom: 1.5 } },
    { from: T.king - 0.1, t: T.prison + 0.2, lon: 0.5, lat: 45.0, span: 2700, ease: 'soft', path: 'direct' },
    { from: E(3) + 0.05, t: T.sweden + 0.2, lon: 16, lat: 61.5, span: 2600, ease: 'ref', rho: 1.2, drift: { zoom: 1.5 } },
    { from: T.norway - 0.15, t: T.norway + 0.35, lon: 12.5, lat: 61.0, span: 2300, ease: 'soft', path: 'direct', drift: { zoom: 1.5 } },
    { from: E(4) + 0.05, t: T.poland + 0.25, lon: 22.5, lat: 52.3, span: 2000, ease: 'ref', rho: 1.2 },
    { from: T.eats - 0.15, t: T.eats + 0.35, lon: 25.0, lat: 52.0, span: 2300, ease: 'soft', path: 'direct', drift: { zoom: 1.5 } },
    { from: E(5) + 0.05, t: T.persia + 0.2, lon: 51.0, lat: 33.0, span: 3100, ease: 'ref', rho: 1.3 },
    { from: T.grabs, t: T.iraq + 0.25, lon: 50.0, lat: 33.2, span: 2950, ease: 'soft', path: 'direct', drift: { zoom: 1.5 } },
    { from: E(6) + 0.05, t: T.exist + 0.2, lon: 4, lat: 18, globe: 0.56, ease: 'soft', rho: 1.2, drift: { pan: [0.4, 0] } },
    { from: E(7) + 0.05, t: T.songhai + 0.35, lon: -1.0, lat: 17.0, span: 2700, ease: 'dive', drift: { zoom: 1.5 } },
    { from: T.mali - 0.2, t: T.timbuktu + 0.2, lon: -1.5, lat: 16.8, span: 2400, ease: 'soft', path: 'direct', drift: { zoom: 1.5 } },
    { from: E(8) + 0.05, t: T.philippines + 0.3, lon: 122.0, lat: 12.6, span: 2000, ease: 'ref', rho: 1.3 },
    { from: T.prince - 0.1, t: T.born + 0.2, lon: 122.2, lat: 12.2, span: 1800, ease: 'soft', path: 'direct', drift: { zoom: 1.5 } },
    { from: E(10) + 0.05, t: END, lon: 122.2, lat: 12.2, span: 1650, ease: 'soft', path: 'direct' },
  ]);

  // ---------------- flag characters (written reactions from reactions.json) ----------------
  let sd = 1; const fc = (o) => new FlagChar(Object.assign({ size: 0.11, seed: sd++ }, o));
  const R = (c) => RE.find((r) => r.country === c);
  const say = (c, t0, t1) => ({ label: [{ t0, t1, text: R(c).text }] });
  const chars = [
    fc({ img: F.nl, lon: 5.6, lat: 52.6, t0: T.netherlands, t1: T.spain - 0.2, refSpan: 1150, expr: [[0, 'neutral'], [T.vanish, 'shocked'], [T.charles, 'confused']], ...say('NLD', T.charles + 0.1, T.spain - 0.3) }),
    fc({ img: F.be, lon: 4.2, lat: 50.4, size: 0.09, t0: T.belgium, t1: T.spain - 0.2, refSpan: 1150, expr: [[0, 'neutral'], [T.vanish, 'shocked']] }),
    fc({ img: F.fr, lon: 2.0, lat: 46.6, t0: T.france, t1: E(3) + 0.3, refSpan: 2900, expr: [[0, 'neutral'], [T.surrounded, 'nervous'], [T.prison, 'sad']], ...say('FRA', T.prison - 0.05, E(3) + 0.3) }),
    fc({ img: F.se, lon: 17.0, lat: 63.5, t0: T.sweden, t1: E(4) + 0.3, refSpan: 2600, expr: [[0, 'happy'], [T.free, 'celebrating']], ...say('SWE', T.free + 0.1, T.norway - 0.05) }),
    fc({ img: F.no, lon: 9.0, lat: 61.6, t0: T.sweden + 0.2, t1: E(4) + 0.3, refSpan: 2600, expr: [[0, 'neutral'], [T.swallowed, 'shocked']], ...say('NOR', T.swallowed, E(4) + 0.3) }),
    fc({ img: F.dk, lon: 9.2, lat: 56.0, size: 0.08, t0: T.denmark, t1: E(4) + 0.3, refSpan: 2600, expr: [[0, 'angry'], [T.norway, 'smug']] }),
    fc({ img: F.by, lon: 27.6, lat: 54.3, t0: T.monster, t1: E(5) + 0.3, refSpan: 2300, expr: [[0, 'nervous'], [T.belarus, 'shocked'], [T.kyiv, 'confused']], ...say('BLR', T.belarus + 0.1, E(5) + 0.3) }),
    fc({ img: F.iq, lon: 42.3, lat: 35.2, size: 0.1, t0: T.persia, t1: E(6) + 0.4, refSpan: 2600, expr: [[0, 'neutral'], [T.grabs + 0.2, 'shocked']] }),
    fc({ img: F.ml, lon: -8.8, lat: 13.6, t0: T.mali, t1: E(8) + 0.4, refSpan: 2400, expr: [[0, 'confused'], [T.timbuktu, 'angry']], ...say('MLI', T.timbuktu + 0.05, E(8) + 0.4) }),
    fc({ img: F.ph, lon: 124.6, lat: 11.0, t0: T.philippines, t1: END + 1, refSpan: 2000, expr: [[0, 'happy'], [T.cant, 'shocked'], [T.born, 'sad']], ...say('PHL', T.born + 0.05, END + 1) }),
  ];
  const captions = new Captions(caps);

  // ---------------- helpers ----------------
  const flow = (st, t, codes, idx, bbox, t0, seed, r1, dur = 0.8, feather = 260, tOut = 1e9) => {
    if (t < t0) return;
    let r = r1 * EASE.soft(clamp((t - t0) / dur));
    if (t > tOut) r *= 1 - EASE.soft(clamp((t - tOut) / 0.8));
    for (const c of codes) { st.flagFill(c, idx, LOOK.alpha, LOOK.wave, bbox, LOOK.terrain); st.grow(c, { seed, radius: r, noise: 0, feather }); st.border(c, 1); }
  };
  const colorFlow = (st, t, codes, color, t0, seed, r1, dur = 1.0, feather = 220, alpha = 0.8) => {
    if (t < t0) return;
    const r = r1 * EASE.soft(clamp((t - t0) / dur));
    for (const c of codes) { st.fill(c, color, 0); st.grow(c, { seed, radius: r, noise: 40, color, alpha, feather }); st.border(c, 1); }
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
  function struck(ctx, camera, lon, lat, text, t, t0, t1, ts, o = {}) {
    drawLabel(ctx, camera, lon, lat, text, t, t0, t1, Object.assign({ size: 0.04 }, o));
    if (t < ts || t > t1 + 0.25) return;
    const p = api.project(camera, lon, lat); if (!p[2]) return;
    const fs = (o.size || 0.04) * camera.W, w = text.length * fs * 0.66, k = EASE.soft(clamp((t - ts) / 0.25));
    const a = t > t1 ? 1 - clamp((t - t1) / 0.25) : 1;
    ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = '#ff3b3b'; ctx.lineWidth = fs * 0.14; ctx.lineCap = 'round'; ctx.shadowColor = 'rgba(0,0,0,0.5)'; ctx.shadowBlur = fs * 0.2;
    ctx.beginPath(); ctx.moveTo(p[0] - w / 2, p[1] + fs * 0.05); ctx.lineTo(p[0] - w / 2 + w * k, p[1] - fs * 0.05); ctx.stroke(); ctx.restore();
  }
  function polyline(ctx, camera, pts, t, t0, t1, dur, styles) {
    if (t < t0 || t > t1 + 0.3) return;
    const a = clamp((t - t0) / 0.3) * (t > t1 ? 1 - clamp((t - t1) / 0.3) : 1), k = EASE.soft(clamp((t - t0) / dur));
    const n = Math.max(2, Math.ceil(pts.length * k)); const sp = pts.slice(0, n).map(([lo, la]) => api.project(camera, lo, la)).filter((p) => p[2]);
    if (sp.length < 2) return;
    ctx.save(); ctx.globalAlpha = a; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    for (const [w, c, b, dash] of styles) {
      ctx.setLineDash(dash ? dash.map((d) => d * camera.W) : []); ctx.strokeStyle = c; ctx.lineWidth = camera.W * w; ctx.shadowColor = c; ctx.shadowBlur = camera.W * b;
      ctx.beginPath(); sp.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.stroke();
    }
    ctx.restore();
  }
  // great-circle-ish arc between two points (for the king's way home)
  const arcPts = (a, b, h = 2.5, n = 24) => Array.from({ length: n + 1 }, (_, i) => { const u = i / n; return [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u + Math.sin(u * Math.PI) * h]; });
  const KINGWAY = arcPts(P.madrid, P.paris, 1.6);
  // "surrounded": short inward arrows from the Habsburg lands towards France
  function squeeze(ctx, camera, t, t0, t1) {
    if (t < t0 || t > t1 + 0.3) return;
    const a = clamp((t - t0) / 0.25) * (t > t1 ? 1 - clamp((t - t1) / 0.3) : 1), pulse = 0.5 + 0.5 * Math.sin((t - t0) * 7);
    const tgt = api.project(camera, 2.4, 46.8); if (!tgt[2]) return;
    for (const [lo, la] of [[-3.5, 41.6], [4.4, 51.2], [6.3, 47.2], [12.0, 44.0]]) {
      const p = api.project(camera, lo, la); if (!p[2]) continue;
      const dx = tgt[0] - p[0], dy = tgt[1] - p[1], L = Math.hypot(dx, dy), ux = dx / L, uy = dy / L;
      const s = p[0] + ux * L * (0.12 + 0.06 * pulse), sy = p[1] + uy * L * (0.12 + 0.06 * pulse), e = p[0] + ux * L * 0.42, ey = p[1] + uy * L * 0.42;
      const hw = camera.W * 0.022;
      ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = '#ffd34d'; ctx.fillStyle = '#ffd34d'; ctx.lineWidth = camera.W * 0.009; ctx.lineCap = 'round';
      ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = camera.W * 0.01;
      ctx.beginPath(); ctx.moveTo(s, sy); ctx.lineTo(e - ux * hw, ey - uy * hw); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(e, ey); ctx.lineTo(e - ux * hw * 1.6 - uy * hw, ey - uy * hw * 1.6 + ux * hw); ctx.lineTo(e - ux * hw * 1.6 + uy * hw, ey - uy * hw * 1.6 - ux * hw); ctx.closePath(); ctx.fill();
      ctx.restore();
    }
  }
  // framed portrait poster (HUD): pops in with overshoot + tilt, sways gently, shrinks out
  function poster(ctx, t, t0, t1, img, cx, cy, wf, rot, title, sub) {
    if (t < t0 || t > t1 + 0.3) return;
    const W = api.W, H = api.H, u = clamp((t - t0) / 0.45), back = (x) => 1 + 2.2 * Math.pow(x - 1, 3) + 1.2 * Math.pow(x - 1, 2);
    const out = t > t1 ? EASE.soft(clamp((t - t1) / 0.3)) : 0;
    const sc = (0.55 + 0.45 * back(u)) * (1 - 0.35 * out), a = clamp(u / 0.35) * (1 - out);
    const ang = (rot + (1 - EASE.soft(u)) * -10 + Math.sin((t - t0) * 1.6) * 0.8) * Math.PI / 180;
    const w = W * wf, ih = w * 4 / 3, fr = w * 0.07, ph = w * 0.3, fw = w + fr * 2, fh = ih + fr * 2 + ph;
    ctx.save(); ctx.globalAlpha = a; ctx.translate(W * cx, H * cy); ctx.rotate(ang); ctx.scale(sc, sc);
    // shadow + gold frame
    ctx.shadowColor = 'rgba(0,0,0,0.55)'; ctx.shadowBlur = W * 0.04; ctx.shadowOffsetY = W * 0.015;
    const g = ctx.createLinearGradient(-fw / 2, -fh / 2, fw / 2, fh / 2);
    g.addColorStop(0, '#f6d77a'); g.addColorStop(0.35, '#b8862b'); g.addColorStop(0.6, '#f1cd6a'); g.addColorStop(1, '#8a5f18');
    ctx.fillStyle = g; ctx.beginPath(); ctx.roundRect(-fw / 2, -fh / 2, fw, fh, fr * 0.5); ctx.fill();
    ctx.shadowColor = 'transparent';
    ctx.strokeStyle = 'rgba(70,40,5,0.7)'; ctx.lineWidth = fr * 0.18; ctx.strokeRect(-w / 2 - fr * 0.45, -fh / 2 + fr * 0.55, w + fr * 0.9, ih + fr * 0.9);
    // painting
    const x0 = -w / 2, y0 = -fh / 2 + fr;
    ctx.drawImage(img, x0, y0, w, ih);
    const v = ctx.createRadialGradient(0, y0 + ih * 0.45, w * 0.3, 0, y0 + ih * 0.45, w * 0.85);
    v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,0.35)'); ctx.fillStyle = v; ctx.fillRect(x0, y0, w, ih);
    ctx.strokeStyle = 'rgba(40,20,0,0.8)'; ctx.lineWidth = W * 0.003; ctx.strokeRect(x0, y0, w, ih);
    // name plate
    const py = y0 + ih + fr * 0.6, pw = w * 0.92;
    ctx.fillStyle = '#16120c'; ctx.beginPath(); ctx.roundRect(-pw / 2, py, pw, ph - fr * 0.2, ph * 0.12); ctx.fill();
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = '#ffffff'; ctx.font = `800 ${w * 0.115}px Playfair`; ctx.letterSpacing = `${w * 0.006}px`; ctx.fillText(title, 0, py + ph * 0.33);
    ctx.fillStyle = '#ffd34d'; ctx.font = `700 ${w * 0.075}px Lexend`; ctx.letterSpacing = '0px'; ctx.fillText(sub, 0, py + ph * 0.7);
    ctx.restore();
  }
  // badge (HUD): Philip II birth year
  function badge(ctx, t, t0, t1, l1, l2) {
    if (t < t0 || t > t1 + 0.3) return;
    const W = api.W, H = api.H, a = clamp((t - t0) / 0.2) * (t > t1 ? 1 - clamp((t - t1) / 0.3) : 1), s = 1 + 0.15 * (1 - EASE.soft(clamp((t - t0) / 0.35)));
    const w = W * 0.62, h = H * 0.085, x = W / 2, y = H * 0.215;
    ctx.save(); ctx.globalAlpha = a; ctx.translate(x, y); ctx.scale(s, s);
    ctx.fillStyle = 'rgba(12,16,22,0.72)'; ctx.beginPath(); ctx.roundRect(-w / 2, -h / 2, w, h, h * 0.22); ctx.fill();
    ctx.strokeStyle = '#ffd34d'; ctx.lineWidth = W * 0.004; ctx.stroke();
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = '#fff'; ctx.font = `700 ${H * 0.022}px Lexend`;
    ctx.fillText(l1, 0, -h * 0.2); ctx.fillStyle = '#ffd34d'; ctx.font = `800 ${H * 0.026}px Lexend`; ctx.fillText(l2, 0, h * 0.24);
    ctx.restore();
  }

  // ---------------- SFX (few, soft) ----------------
  const sfx = [
    { t: 0.3, s: 'pop_soft', g: -18 },
    { t: E(0) + 0.05, s: 'whoosh_soft', g: -9 }, { t: T.vanish, s: 'pop_soft', g: -15 },
    { t: T.swallows, s: 'whoosh_light', g: -13 }, { t: T.southern + 0.05, s: 'whoosh_light', g: -14 },
    { t: E(2) + 0.05, s: 'whoosh_soft', g: -9 },
    { t: E(3) + 0.05, s: 'whoosh_soft', g: -9 }, { t: T.swallowed, s: 'whoosh_light', g: -14 },
    { t: E(4) + 0.05, s: 'whoosh_soft', g: -9 }, { t: T.eats, s: 'boom_soft', g: -13 },
    { t: E(5) + 0.05, s: 'whoosh_soft', g: -9 }, { t: T.grabs, s: 'whoosh_light', g: -14 },
    { t: E(6) + 0.05, s: 'whoosh_soft', g: -9 }, { t: T.songhai, s: 'pop_soft', g: -15 },
    { t: E(8) + 0.05, s: 'whoosh_soft', g: -9 }, { t: T.cant, s: 'pop_soft', g: -16 },
  ];

  return {
    duration: END, camera: cam, sfx, T,
    update(t, st) {
      const Pm = st.params;
      Pm.baseBorder = 0.45;
      // 1) Belgium, Netherlands (+ Luxembourg) flash, then go dark: they don't exist
      if (t >= T.belgium - 0.05 && t < T.swallows) {
        const k = clamp((t - T.belgium) / 0.3);
        for (const c of ['BEL', 'NLD', 'LUX']) {
          const dark = smooth(clamp((t - T.vanish) / 0.5));
          st.fill(c, dark > 0 ? '#0e1218' : '#ffd34d', dark > 0 ? 0.65 * dark : 0.5 * k); st.border(c, 1 - dark * 0.7);
        }
      }
      // 2) Charles V: Cross of Burgundy flows out of Brussels, then Spain, southern Italy, Mexico
      flow(st, t, ['BEL', 'NLD', 'LUX'], FL['HIST-BURGUNDY'], BB.LOW, T.swallows - 0.05, P.brussels, 700, 0.7, 120);
      flow(st, t, ['CV_FRA'], FL['HIST-BURGUNDY'], [1.5, 7.6, 46.1, 51.2], T.swallows - 0.05, P.brussels, 700, 0.7, 120);
      for (const c of ['NLD', 'LUX', 'CV_FRA']) if (t >= T.swallows) st.owner(c, 'BEL');
      flow(st, t, ['ESP'], FL['HIST-BURGUNDY'], BB.ESP, T.spain - 0.05, P.madrid, 1300, 0.6, 200);
      flow(st, t, ['CV_ITA'], FL['HIST-BURGUNDY'], BB.ITA, T.southern - 0.05, P.naples, 900, 0.6, 160);
      flow(st, t, ['NSPAIN'], FL['HIST-BURGUNDY'], BB.MEX, T.mexico - 0.1, P.mexico, 1300, 0.6, 200);
      if (t > T.spain - 0.05 && t < T.spain + 0.35) st.flash('ESP', 0.6 * (1 - (t - T.spain + 0.05) / 0.4));
      // 3) France surrounded: France glows, the ring of Habsburg lands pulses
      if (t >= T.france - 0.05 && t < E(3) + 0.4) {
        const k = smooth(clamp((t - T.france) / 0.3)) * (1 - smooth(clamp((t - E(3)) / 0.4)));
        st.fill('FRA', '#3d6fd6', 0.35 * k); st.border('FRA', 1);
        if (t > T.surrounded) { const p = 0.5 + 0.5 * Math.sin((t - T.surrounded) * 7); for (const c of ['ESP', 'BEL', 'CV_ITA']) st.flash(c, 0.25 * p * k); }
      }
      // 4) Sweden breaks free (with Finland); Denmark takes Norway (+ Skåne, Gotland)
      if (t >= T.sweden - 0.1) {
        flow(st, t, ['DNK', 'SE_DK'], FL.DK, BB.DNK, T.denmark - 0.1, P.copenhagen, 450, 0.5, 120);
        flow(st, t, ['SWE', 'FIN'], FL.SE, BB.SWE, T.free - 0.1, P.stockholm, 1500, 0.8, 220);
        flow(st, t, ['NOR'], FL.DK, BB.NOR, T.swallowed - 0.1, P.oslo, 1800, 0.9, 220);
        if (t >= T.swallowed) { st.owner('NOR', 'DNK'); st.owner('SE_DK', 'DNK'); }
        if (t > T.free - 0.05 && t < T.free + 0.35) st.flash('SWE', 0.6 * (1 - (t - T.free + 0.05) / 0.4));
      }
      // 5) Poland + Lithuania: one monster that grows out of Krakow/Vilnius and eats Belarus and Kyiv
      if (t >= T.poland - 0.1) {
        const r = T.eats > t ? 520 * EASE.soft(clamp((t - T.poland + 0.1) / 0.9)) : 520 + 700 * EASE.soft(clamp((t - T.eats + 0.05) / 0.9));
        st.flagFill('PLLT', FL.PL, LOOK.alpha, LOOK.wave, BB.PLLT, LOOK.terrain); st.grow('PLLT', { seed: [23.0, 52.6], radius: r, noise: 50, feather: 160 }); st.border('PLLT', 1);
        if (t > T.merge && t < T.merge + 0.4) st.flash('PLLT', 0.6 * (1 - (t - T.merge) / 0.4));
      }
      // 6) Safavid Persia grabs Iraq
      flow(st, t, ['IRN'], FL['HIST-SAFAVID'], BB.PERS, T.persia - 0.1, P.tabriz, 2400, 0.7, 260);
      flow(st, t, ['IRQ'], FL['HIST-SAFAVID'], BB.PERS, T.grabs, [46.5, 33.0], 1000, 0.8, 160);
      if (t >= T.grabs) st.owner('IRQ', 'IRN');
      // 8) Songhai Empire rises along the Niger (gold, no flag)
      colorFlow(st, t, ['SONGHAI'], '#c98a2e', T.songhai - 0.05, P.gao, 1500, 1.3, 220, 0.62);
      if (t > T.mali && t < T.mali + 0.35) st.flash('SONGHAI', 0.5 * (1 - (t - T.mali) / 0.35));
      // 9-10) Philippines appears with its flag... then fades away (no name yet)
      if (t >= T.philippines - 0.1) {
        let r = 1500 * EASE.soft(clamp((t - T.philippines + 0.1) / 0.5));
        const out = 1 - smooth(clamp((t - T.cant - 0.1) / 0.9));
        const blink = t > T.cant && t < T.cant + 0.5 ? 0.6 + 0.4 * Math.sign(Math.sin((t - T.cant) * 40)) : 1;
        st.flagFill('PHL', FL.PH, LOOK.alpha * out * blink, LOOK.wave, BB.PHL, LOOK.terrain); st.grow('PHL', { seed: P.manila, radius: r, noise: 0, feather: 200 });
        st.border('PHL', 0.4 + 0.6 * out);
        if (t > T.cant + 0.3) st.fill('PHL', '#0e1218', 0.35 * (1 - out));
      }
    },
    drawWorld(t, ctx, camera) {
      const L = (lon, lat, text, a, b, o = {}) => drawLabel(ctx, camera, lon, lat, text, t, a, b, Object.assign({ size: 0.04 }, o));
      // Low Countries
      struck(ctx, camera, 4.6, 50.0, 'BELGIUM', t, T.belgium, T.swallows - 0.05, T.vanish + 0.1, { size: 0.042 });
      struck(ctx, camera, 5.6, 52.1, 'NETHERLANDS', t, T.netherlands, T.swallows - 0.05, T.vanish + 0.2, { size: 0.042 });
      L(P.madrid[0], P.madrid[1] + 1.4, 'SPAIN', T.spain, T.southern + 0.1, { size: 0.042, color: '#ffe08a' });
      L(15.8, 40.0, 'NAPLES', T.southern, E(2) + 0.2, { size: 0.03, color: '#ffe08a' });
      L(-100, 24.6, 'MEXICO', T.mexico, E(2) + 0.2, { size: 0.03, color: '#ffe08a' });
      if (t > T.mexico - 0.1 && t < E(2) + 0.3) drawPulse(ctx, camera, P.mexico[0], P.mexico[1], t, T.mexico, { r1: 0.06, rings: 2 });
      // France
      squeeze(ctx, camera, t, T.surrounded, T.king - 0.1);
      polyline(ctx, camera, KINGWAY, t, T.king, E(3) + 0.2, 0.9, [[0.008, 'rgba(255,255,255,0.9)', 0.01, [0.018, 0.014]]]);
      L(P.madrid[0] - 0.5, 35.9, 'MADRID PRISON', T.king, E(3) + 0.2, { size: 0.03, color: '#ffd6d6' });
      if (t > T.prison - 0.05 && t < E(3) + 0.3) drawPulse(ctx, camera, P.paris[0], P.paris[1], t, T.prison, { r1: 0.05, rings: 1 });
      // Scandinavia
      L(P.stockholm[0] + 1.5, P.stockholm[1] - 1.0, 'SWEDEN', T.sweden, E(4) + 0.2, { size: 0.04 });
      L(P.copenhagen[0] - 2.5, P.copenhagen[1] - 0.7, 'DENMARK', T.denmark, E(4) + 0.2, { size: 0.036 });
      // Poland-Lithuania
      L(19.3, 51.4, 'POLAND', T.poland, T.eats, { size: 0.038 });
      L(24.5, 55.4, 'LITHUANIA', T.lithuania, T.eats, { size: 0.036 });
      struck(ctx, camera, 27.6, 51.45, 'BELARUS', t, T.belarus, E(5) + 0.2, T.belarus + 0.3, { size: 0.036 });
      L(P.kyiv[0], P.kyiv[1] - 0.8, 'KYIV', T.kyiv, E(5) + 0.2, { size: 0.036, color: '#ffe08a' });
      if (t > T.kyiv - 0.05 && t < E(5) + 0.3) drawPulse(ctx, camera, P.kyiv[0], P.kyiv[1], t, T.kyiv, { r1: 0.05, rings: 1 });
      // Persia
      L(58.5, 34.6, 'PERSIA', T.persia, E(6) + 0.2, { size: 0.046 });
      L(P.baghdad[0] - 1.6, P.baghdad[1] - 1.5, 'BAGHDAD', T.iraq, E(6) + 0.2, { size: 0.03 });
      // big winner tease
      if (t > T.winner && t < E(7) + 0.1) drawPulse(ctx, camera, -1.5, 16.5, t, T.winner, { r1: 0.1, rings: 3, color: '#ffd34d' });
      L(-1.5, 16.5, '?', T.winner, E(7) + 0.1, { size: 0.16, color: '#ffffff' });
      // Songhai
      polyline(ctx, camera, NIGER, t, T.niger - 0.1, E(8) + 0.2, 0.8, [[0.03, 'rgba(120,200,255,0.35)', 0.03], [0.011, '#8fd3ff', 0.015], [0.004, '#ffffff', 0]]);
      L(-4.5, 21.0, 'MALI', T.mali, E(8) + 0.2, { size: 0.04 });
      L(5.0, 17.6, 'NIGER', T.niger2, E(8) + 0.2, { size: 0.04 });
      L(P.timbuktu[0] - 0.4, P.timbuktu[1] + 1.2, 'TIMBUKTU', T.timbuktu, E(8) + 0.2, { size: 0.04 });
      if (t > T.timbuktu - 0.05 && t < E(8) + 0.3) drawPulse(ctx, camera, P.timbuktu[0], P.timbuktu[1], t, T.timbuktu, { r1: 0.05, rings: 2 });
      // Philippines
      struck(ctx, camera, 124.6, 17.3, 'PHILIPPINES', t, T.philippines, END + 1, T.cant + 0.15, { size: 0.042 });
      for (const c of chars) c.draw(ctx, t, camera);
    },
    drawHud(t, ctx) {
      banner(ctx, t, 0.2, E(0) + 0.1, '500 YEARS AGO', 'PART 2');
      banner(ctx, t, T.charles - 0.05, E(2) + 0.2, 'CHARLES V', '1526');
      banner(ctx, t, T.king - 0.1, E(3) + 0.2, 'FRANCIS I, RELEASED', 'MARCH 1526');
      banner(ctx, t, T.free - 0.1, E(4) + 0.2, 'SWEDEN', 'INDEPENDENT SINCE 1523');
      banner(ctx, t, T.merge - 0.05, E(5) + 0.2, 'POLAND–LITHUANIA');
      banner(ctx, t, T.persia - 0.05, E(6) + 0.2, 'SAFAVID PERSIA');
      banner(ctx, t, T.songhai - 0.05, E(8) + 0.2, 'SONGHAI EMPIRE');
      poster(ctx, t, T.charles - 0.1, T.southern + 0.15, PIC.charles, 0.215, 0.36, 0.28, -4, 'CHARLES V', '1500 – 1558');
      poster(ctx, t, T.prince - 0.1, END + 1, PIC.philip, 0.24, 0.44, 0.3, -3, 'PHILIP II', 'BORN 1527');
      badge(ctx, t, T.prince - 0.05, END + 1, 'NAMED AFTER PRINCE PHILIP II', 'BORN 1527');
      captions.draw(ctx, t, api.W, api.H);
    },
  };
}

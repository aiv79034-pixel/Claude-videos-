// LEADERS2 - "Imagine every world leader on Earth went to war" in the STUDIO look (R1-R7 rules):
// close satellite map, light graded tints, flag characters + small leader portrait cards, serif data HUD (SIPRI facts),
// flag-soldier squads with the user's Gemini rifles + gunfire, glowing front lines, jets/fleets, final US sweep.
export async function build(api) {
  const { S2 } = api; const { FlagChar, Captions, Counter, drawImpact, clamp, lerp, smooth } = S2;
  const W = api.W, H = api.H, PR = '/projects/leaders2/';
  const get = async (f) => (await fetch(PR + f)).json();
  const words = await get('audio/script_words.json'), capsJ = await get('audio/captions.json'), lines = await get('audio/lines.json');
  const S = (i) => lines[i].t0, E = (i) => lines[i].t1;
  const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
  const at = (w, after = 0) => { for (const x of words) if (x.t0 >= after && norm(x.w) === norm(w)) return x.t0; throw new Error('word ' + w); };
  const T = {
    xi: at('Xi', S(1)), two: at('two', S(1)), modi: at('Modi', S(2)), zone: at('zone', S(2)), merz: at('Merz', S(3)), burnham: at('Burnham', S(3)), russia: at('Russia', S(3)),
    putin: at('Putin', S(4)), warheads: at('warheads', S(4)), backs: at('backs', S(4)), lula: at('Lula', S(5)), milei: at("Milei's", S(5)), falls: at('falls', S(5)),
    india: at('India', S(6)), europe2: at('Europe', S(6)), splits: at('splits', S(6)), trump: at('Trump', S(7)), budget: at('budget', S(7)), next: at('next', S(8)),
    jets: at('jets', S(9)), fleets: at('fleets', S(9)), every: at('every', S(9)), final: at('Final', S(10)), against: at('against', S(10)), smoke: at('smoke', S(11)), us: at('United', S(11)),
  };
  const END = E(11) + 1.4;
  const FL = {}; for (const c of ['in', 'cn', 'us', 'ru', 'de', 'gb', 'br', 'ar']) FL[c] = await api.image(`/assets/flags/${c}.png`);
  const PT = {}; for (const k of ['modi', 'xi', 'trump', 'putin', 'merz', 'burnham', 'lula', 'milei']) PT[k] = await api.image(`/assets/props/leaders/tok_${k}.png`);
  const GUN = { ak: await api.image('/assets/props/cb/rifle_ak.png'), m4: await api.image('/assets/props/cb/rifle_modern.png') };

  // ---------------- camera ----------------
  const cam = api.camera([
    { t: 0, lon: 40, lat: 30, globe: 0.5, drift: { pan: [7, 0] } },
    { from: S(1) - 0.4, t: S(1) + 0.9, lon: 88, lat: 30, span: 3900, tilt: 10, ease: 'ref', rho: 1.3, drift: { zoom: 0.6 } },
    { from: T.zone - 0.5, t: T.zone + 0.4, lon: 86, lat: 30.5, span: 3000, tilt: 14, ease: 'soft', drift: { zoom: 0.8 } },
    { from: S(3) - 0.4, t: S(3) + 0.9, lon: 5, lat: 51, span: 3000, tilt: 10, ease: 'ref', rho: 1.3, drift: { zoom: 0.6 } },
    { from: S(4) - 0.3, t: S(4) + 1.0, lon: 50, lat: 56, span: 8000, tilt: 8, ease: 'soft', drift: { zoom: 0.6 } },
    { from: S(5) - 0.4, t: S(5) + 0.9, lon: -58, lat: -24, span: 5400, tilt: 10, ease: 'ref', rho: 1.3, drift: { zoom: 0.6 } },
    { from: S(6) - 0.4, t: S(6) + 1.0, lon: 65, lat: 40, globe: 0.5, ease: 'ref', rho: 1.2, drift: { pan: [1.5, 0] } },
    { from: S(7) - 0.4, t: S(7) + 0.9, lon: -97, lat: 39, span: 5200, tilt: 8, ease: 'ref', rho: 1.3, drift: { zoom: 0.6 } },
    { from: S(9) - 0.3, t: S(9) + 0.9, lon: -160, lat: 33, globe: 0.5, ease: 'soft', path: 'direct', drift: { pan: [-6, 0] } },
    { from: T.fleets - 0.5, t: T.fleets + 0.6, lon: -42, lat: 40, globe: 0.5, ease: 'soft', path: 'direct' },
    { from: T.every - 0.6, t: T.every + 0.6, lon: 40, lat: 42, globe: 0.48, ease: 'soft', path: 'direct', drift: { pan: [5, 0] } },
    { from: S(10) - 0.3, t: S(10) + 0.9, lon: 170, lat: 30, globe: 0.5, ease: 'soft', path: 'direct', drift: { pan: [2, 0] } },
    { from: S(11) - 0.2, t: S(11) + 1.2, lon: -40, lat: 30, globe: 0.5, ease: 'soft', path: 'direct', drift: { pan: [6, 0] } },
  ]);

  // ---------------- territory (light tints, grow fronts) ----------------
  const C = { us: '#2f5bd3', cn: '#e0362c', in: '#ff9933', ru: '#1f3f8f', eu: '#a855f7', br: '#16a34a', ar: '#38bdf8' };
  const EUR = ['FRA', 'POL', 'CZE', 'AUT', 'BEL', 'NLD', 'LUX', 'DNK', 'CHE', 'ITA', 'ESP', 'PRT', 'HUN', 'SVK', 'ROU', 'BGR', 'GRC', 'LTU', 'LVA', 'EST', 'FIN', 'SWE', 'NOR', 'SVN', 'HRV', 'BIH', 'SRB', 'MNE', 'ALB', 'MKD', 'BLR', 'UKR', 'MDA', 'IRL'];
  const SA = ['COL', 'VEN', 'PER', 'BOL', 'CHL', 'PRY', 'URY', 'ECU', 'GUY', 'SUR'];
  const EV = [
    { t: S(0) + 1.2, codes: ['USA'], col: C.us, seed: [-98, 39], dur: 0.8 }, { t: S(0) + 1.6, codes: ['CHN'], col: C.cn, seed: [103, 35], dur: 0.8 },
    { t: S(0) + 2.0, codes: ['RUS'], col: C.ru, seed: [90, 60], dur: 0.9 }, { t: S(0) + 2.3, codes: ['IND'], col: C.in, seed: [79, 22], dur: 0.7 },
    { t: S(0) + 2.6, codes: ['DEU', 'GBR'], col: C.eu, seed: [5, 51], dur: 0.7 }, { t: S(0) + 2.9, codes: ['BRA'], col: C.br, seed: [-52, -10], dur: 0.8 },
    { t: S(0) + 3.1, codes: ['ARG'], col: C.ar, seed: [-65, -35], dur: 0.6 },
    { t: T.falls, codes: ['ARG', ...SA], col: C.br, seed: [-52, -10], dur: 1.6, r: 7000 },
    { t: T.india, codes: ['IND', 'PAK', 'NPL', 'BGD', 'BTN', 'LKA', 'MMR'], col: C.cn, seed: [90, 32], dur: 1.8, r: 4500 },
    { t: T.europe2, codes: ['DEU', 'GBR', ...EUR], col: C.ru, seed: [40, 55], dur: 2.0, r: 5500 },
    { t: T.every - 0.6, codes: ['ARG', 'BRA', ...SA], col: C.us, seed: [-70, 10], dur: 1.2, r: 8000 },
    { t: T.every - 0.2, codes: ['DEU', 'GBR', ...EUR], col: C.us, seed: [-15, 50], dur: 1.2, r: 6000 },
    { t: T.every + 0.3, codes: ['RUS'], col: C.us, seed: [30, 55], dur: 1.4, r: 9000 },
    { t: T.every + 0.7, codes: ['IND', 'PAK', 'NPL', 'BGD', 'BTN', 'LKA', 'MMR'], col: C.us, seed: [70, 15], dur: 1.2, r: 5000 },
    { t: T.smoke, codes: ['CHN', 'MNG', 'PRK', 'KOR', 'JPN', 'TWN', 'VNM', 'LAO', 'THA', 'KHM'], col: C.us, seed: [125, 35], dur: 1.6, r: 7000 },
  ].sort((a, b) => a.t - b.t);
  const CODES = [...new Set(EV.flatMap((e) => e.codes))];
  function owner(c, t) { let o = null, tk = null; for (const e of EV) { if (e.t > t) break; if (!e.codes.includes(c)) continue; const k = (t - e.t) / e.dur; tk = k < 1 ? { from: o, e, k } : null; o = e.col; } return { o, tk }; }
  const ALLC = Object.keys(await get('countries.json'));

  // ---------------- characters + portrait cards ----------------
  const fc = (img, lon, lat, t0, t1, ref, seed, expr, moves = []) => new FlagChar({ img, lon, lat, size: 0.16, t0, t1, refSpan: ref, seed, expr, moves });
  const chars = [
    fc(FL.cn, 103, 34.5, T.xi - 0.1, S(3) - 0.3, 3900, 1, [[0, 'angry']]), fc(FL.in, 78.5, 22.5, T.modi - 0.1, S(3) - 0.3, 3900, 2, [[0, 'smug'], [T.zone, 'angry']]),
    fc(FL.de, 10.4, 51, T.merz - 0.1, S(5) - 0.3, 3000, 3, [[0, 'smug'], [T.backs, 'nervous']], [{ t0: T.backs, t1: T.backs + 0.8, lon: 6, lat: 50.5 }]),
    fc(FL.gb, -2, 53, T.burnham - 0.1, S(5) - 0.3, 3000, 4, [[0, 'happy'], [T.backs, 'nervous']], [{ t0: T.backs, t1: T.backs + 0.8, lon: -4, lat: 53 }]),
    fc(FL.ru, 60, 58, T.putin - 0.1, S(5) - 0.3, 8000, 5, [[0, 'smug']]),
    fc(FL.br, -51, -10, T.lula - 0.1, S(6) - 0.3, 5400, 6, [[0, 'happy'], [T.falls, 'celebrating']]), fc(FL.ar, -64, -34, T.milei - 0.1, T.falls + 0.8, 5400, 7, [[0, 'angry'], [T.falls, 'shocked']]),
    fc(FL.us, -98, 39, T.trump - 0.1, S(9) - 0.2, 5200, 8, [[0, 'smug'], [T.next, 'celebrating']]),
    fc(FL.us, -150, 32, S(10) - 0.1, T.us - 0.3, null, 9, [[0, 'angry'], [T.smoke, 'celebrating']]),
    new FlagChar({ img: FL.us, lon: null, anchor: [0.5, 0.47], size: 0.34, t0: T.us - 0.2, t1: END, seed: 11, expr: [[0, 'celebrating']] }), fc(FL.cn, 125, 32, S(10) + 0.2, T.smoke + 0.4, null, 10, [[0, 'angry'], [T.smoke, 'shocked']]),
  ];
  const cards = [['xi', 103, 34.5, T.xi, S(3) - 0.3, '#de2910', 'XI JINPING'], ['modi', 78.5, 22.5, T.modi, S(3) - 0.3, '#ff9933', 'NARENDRA MODI'],
    ['merz', 10.4, 51, T.merz, T.backs, '#1f2937', 'FRIEDRICH MERZ'], ['burnham', -2, 53, T.burnham, T.backs, '#012169', 'ANDY BURNHAM'], ['putin', 60, 58, T.putin, S(5) - 0.3, '#1c3faa', 'VLADIMIR PUTIN'],
    ['lula', -51, -10, T.lula, S(6) - 0.3, '#009c3b', 'LULA DA SILVA'], ['milei', -64, -34, T.milei, T.falls + 0.6, '#38bdf8', 'JAVIER MILEI'], ['trump', -98, 39, T.trump, S(9) - 0.2, '#b22234', 'DONALD TRUMP'],
    ['trump', -150, 32, S(10), T.us - 0.3, '#b22234', 'DONALD TRUMP'], ['xi', 125, 32, S(10) + 0.2, T.smoke + 0.3, '#de2910', 'XI JINPING']];
  function card(ctx, camera, t, [k, lon, lat, t0, t1, col, name]) {
    if (t < t0 || t > t1 + 0.25) return; const p = api.project(camera, lon, lat); if (!p[2]) return;
    const a = clamp((t - t0 - 0.15) / 0.25) * (t > t1 ? 1 - clamp((t - t1) / 0.25) : 1), s = W * 0.13, x = p[0], y = p[1] - W * 0.19;
    ctx.save(); ctx.globalAlpha = a; ctx.translate(x, y + (1 - a) * W * 0.02);
    ctx.shadowColor = 'rgba(0,0,0,0.45)'; ctx.shadowBlur = s * 0.15; ctx.shadowOffsetY = s * 0.05;
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.roundRect(-s / 2 - s * 0.05, -s / 2 - s * 0.05, s * 1.1, s * 1.1, s * 0.14); ctx.fill(); ctx.shadowColor = 'transparent';
    ctx.save(); ctx.beginPath(); ctx.roundRect(-s / 2, -s / 2, s, s, s * 0.1); ctx.clip(); ctx.drawImage(PT[k], -s / 2, -s / 2, s, s); ctx.restore();
    const fs = s * 0.15; ctx.font = `600 ${fs}px Lexend`; ctx.letterSpacing = `${fs * 0.08}px`; const tw = ctx.measureText(name).width + fs * 1.2;
    ctx.fillStyle = col; ctx.beginPath(); ctx.roundRect(-tw / 2, s * 0.5, tw, fs * 1.7, fs * 0.4); ctx.fill();
    ctx.fillStyle = '#fff'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(name, 0, s * 0.5 + fs * 0.88); ctx.restore();
  }

  // ---------------- serif data HUD ----------------
  const hud = [
    new Counter({ t0: T.two - 0.6, t1: T.modi - 0.1, title: () => 'CHINA', sub: () => 'ACTIVE SOLDIERS', value: (t) => 2040000 * smooth(clamp((t - T.two + 0.6) / 1.2)), unit: 'largest army on Earth' }),
    new Counter({ t0: T.modi + 0.6, t1: T.zone, title: () => 'INDIA', sub: () => 'ACTIVE SOLDIERS', value: (t) => 1480000 * smooth(clamp((t - T.modi - 0.6) / 1.2)), unit: 'second largest' }),
    new Counter({ t0: T.russia - 1.2, t1: S(4) - 0.2, title: () => 'GERMANY + BRITAIN', sub: () => 'DEFENCE SPENDING 2025', value: (t) => 283 * smooth(clamp((t - T.russia + 1.2) / 1.0)), format: (v) => '$' + Math.round(v) + 'B', unit: 'Russia: $265B · SIPRI' }),
    new Counter({ t0: T.putin + 0.5, t1: T.backs + 0.6, title: () => 'RUSSIA', sub: () => 'NUCLEAR WARHEADS', value: (t) => 5450 * smooth(clamp((t - T.putin - 0.5) / 1.3)), unit: 'most on Earth · SIPRI 2026' }),
    new Counter({ t0: T.budget, t1: S(8) - 0.05, title: () => 'UNITED STATES', sub: () => 'MILITARY BUDGET 2025', value: (t) => 1.33 * smooth(clamp((t - T.budget) / 1.2)), format: (v) => '$' + v.toFixed(2) + 'T', unit: 'trillion dollars · SIPRI' }),
  ];
  // bar comparison: USA vs the next five combined (SIPRI 2025: 468 + 265 + 159 + 128 + 124 = 1144)
  function bars(ctx, t) {
    if (t < S(8) - 0.05 || t > S(9) + 0.3) return; const a = clamp((t - S(8) + 0.05) / 0.3) * (1 - clamp((t - S(9)) / 0.3)), k = smooth(clamp((t - S(8)) / 0.9));
    ctx.save(); ctx.globalAlpha = a; const x0 = W * 0.12, bw = W * 0.76, y0 = H * 0.1, bh = H * 0.032;
    ctx.fillStyle = 'rgba(4,14,22,0.55)'; ctx.beginPath(); ctx.roundRect(W * 0.06, y0 - H * 0.03, W * 0.88, H * 0.2, W * 0.03); ctx.fill();
    const rows = [['UNITED STATES', 1330, '#4f7ef0'], ['CHINA + RUSSIA + GERMANY + INDIA + UK', 1144, '#d9534f']];
    rows.forEach(([n, v, c], i) => { const y = y0 + i * H * 0.085; ctx.font = `600 ${H * 0.016}px Playfair`; ctx.fillStyle = '#fff'; ctx.textBaseline = 'alphabetic'; ctx.fillText(n, x0, y);
      ctx.fillStyle = 'rgba(255,255,255,0.15)'; ctx.fillRect(x0, y + H * 0.008, bw, bh); ctx.fillStyle = c; ctx.fillRect(x0, y + H * 0.008, bw * (v / 1330) * k, bh);
      ctx.font = `800 ${H * 0.02}px Playfair`; ctx.fillStyle = '#fff'; ctx.textAlign = 'right'; ctx.fillText('$' + Math.round(v * k).toLocaleString('en-US') + 'B', x0 + bw, y + H * 0.008 + bh * 0.78); ctx.textAlign = 'left'; });
    ctx.restore();
  }

  // ---------------- soldiers, front lines, jets, fleets ----------------
  const SHOTS = [];
  function squad(ctx, camera, t, flag, gun, from, to, t0, t1, n, dir, fire, fade = 0) {
    if (t < t0 || t > t1) return; const u = smooth(clamp((t - t0) / 1.2)), a = fade ? 1 - clamp((t - t1 + fade) / fade) : 1;
    for (let i = 0; i < n; i++) { const row = i % 3, colm = Math.floor(i / 3);
      const ll = [lerp(from[0], to[0], u) - dir * colm * 2.1, lerp(from[1], to[1], u) + (row - 1) * 1.9 + colm * 0.35]; const p = api.project(camera, ll[0], ll[1]); if (!p[2]) continue;
      const fw = W * 0.072, fh = fw / 1.5, bob = Math.abs(Math.sin(t * 8 + i)) * fh * 0.15 * (u < 1 ? 1 : 0.3);
      ctx.save(); ctx.globalAlpha = a; ctx.translate(p[0], p[1] - bob);
      ctx.fillStyle = 'rgba(0,0,0,0.3)'; ctx.beginPath(); ctx.ellipse(0, fh * 0.75, fw * 0.45, fh * 0.15, 0, 0, 7); ctx.fill();
      ctx.drawImage(flag, -fw / 2, -fh / 2, fw, fh); ctx.strokeStyle = 'rgba(20,20,20,0.8)'; ctx.lineWidth = fh * 0.06; ctx.strokeRect(-fw / 2, -fh / 2, fw, fh);
      const gw = fw * 1.15, gh = gw * gun.height / gun.width; ctx.save(); ctx.translate(dir * fw * 0.35, fh * 0.25); if (dir < 0) ctx.scale(-1, 1); if (gun === GUN.ak) ctx.scale(-1, 1); ctx.drawImage(gun, -gw * 0.35, -gh / 2, gw, gh); ctx.restore();
      if (fire && t > t0 + 1.2) { const ph = (t * 7 + i * 0.37) % 1; if (ph < 0.18) { const mx = dir * (fw * 0.35 + gw * 0.62), r = fh * 0.45 * (1 - ph / 0.18);
        ctx.fillStyle = '#ffd34d'; ctx.beginPath(); for (let k = 0; k < 10; k++) { const ang = k / 10 * 6.283, rr = k % 2 ? r * 0.4 : r; ctx.lineTo(mx + Math.cos(ang) * rr * 1.4 * dir, fh * 0.2 + Math.sin(ang) * rr); } ctx.closePath(); ctx.fill(); } }
      ctx.restore(); }
  }
  function front(ctx, camera, t, pts, t0, t1, col) {
    if (t < t0 || t > t1) return; const k = clamp((t - t0) / 0.8) * (1 - clamp((t - t1 + 0.4) / 0.4)); ctx.save(); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    ctx.beginPath(); let ok = true; pts.forEach((ll, i) => { const p = api.project(camera, ll[0], ll[1]); if (!p[2]) ok = false; i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]); }); if (!ok) { ctx.restore(); return; }
    ctx.setLineDash([W * 0.02, W * 0.012]); ctx.lineDashOffset = -t * W * 0.05; ctx.globalAlpha = k;
    ctx.shadowColor = col; ctx.shadowBlur = W * 0.03; ctx.strokeStyle = col; ctx.lineWidth = W * 0.008; ctx.stroke(); ctx.shadowBlur = 0; ctx.strokeStyle = '#fff8e0'; ctx.lineWidth = W * 0.003; ctx.stroke(); ctx.restore();
  }
  function jet(ctx, x, y, ang, s) { ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.fillStyle = '#e8eef7'; ctx.strokeStyle = '#1b2433'; ctx.lineWidth = s * 0.06;
    ctx.beginPath(); ctx.moveTo(s, 0); ctx.lineTo(-s * 0.6, -s * 0.18); ctx.lineTo(-s * 0.2, -s * 0.8); ctx.lineTo(-s * 0.45, -s * 0.8); ctx.lineTo(-s * 0.9, -s * 0.15); ctx.lineTo(-s, -s * 0.4); ctx.lineTo(-s * 1.1, -s * 0.4);
    ctx.lineTo(-s * 1.05, 0); ctx.lineTo(-s * 1.1, s * 0.4); ctx.lineTo(-s, s * 0.4); ctx.lineTo(-s * 0.9, s * 0.15); ctx.lineTo(-s * 0.45, s * 0.8); ctx.lineTo(-s * 0.2, s * 0.8); ctx.lineTo(-s * 0.6, s * 0.18); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.fillStyle = 'rgba(255,190,90,0.8)'; ctx.beginPath(); ctx.ellipse(-s * 1.25, 0, s * 0.25, s * 0.08, 0, 0, 7); ctx.fill(); ctx.restore(); }
  function ship(ctx, x, y, ang, s) { ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.fillStyle = '#5b6b7d'; ctx.strokeStyle = '#1b2433'; ctx.lineWidth = s * 0.06;
    ctx.beginPath(); ctx.moveTo(s, 0); ctx.lineTo(s * 0.6, -s * 0.25); ctx.lineTo(-s, -s * 0.25); ctx.lineTo(-s * 0.9, s * 0.25); ctx.lineTo(s * 0.6, s * 0.25); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#8796a8'; ctx.fillRect(-s * 0.3, -s * 0.15, s * 0.4, s * 0.3); ctx.strokeRect(-s * 0.3, -s * 0.15, s * 0.4, s * 0.3);
    ctx.strokeStyle = 'rgba(255,255,255,0.6)'; ctx.lineWidth = s * 0.08; ctx.beginPath(); ctx.moveTo(-s * 1.1, -s * 0.2); ctx.lineTo(-s * 2.2, -s * 0.45); ctx.moveTo(-s * 1.1, s * 0.2); ctx.lineTo(-s * 2.2, s * 0.45); ctx.stroke(); ctx.restore(); }
  function route(ctx, camera, t, a, b, t0, dur, n, kind) {
    if (t < t0 || t > t0 + dur + 0.6) return;
    for (let i = 0; i < n; i++) { const u = clamp((t - t0 - i * 0.18) / dur); if (u <= 0) continue; const f = smooth(u), g = Math.min(1, f + 0.02);
      const off = (i - (n - 1) / 2) * 3.5, ll = [lerp(a[0], b[0], f), lerp(a[1], b[1], f) + off], l2 = [lerp(a[0], b[0], g), lerp(a[1], b[1], g) + off];
      const p = api.project(camera, ll[0], ll[1]), q = api.project(camera, l2[0], l2[1]); if (!p[2]) continue; const ang = Math.atan2(q[1] - p[1], q[0] - p[0]);
      ctx.save(); ctx.globalAlpha = 1 - clamp((u - 0.9) / 0.1); (kind === 'jet' ? jet : ship)(ctx, p[0], p[1], ang, W * (kind === 'jet' ? 0.04 : 0.045)); ctx.restore(); }
  }
  // gunfire cues while squads shoot (3-shot bursts)
  const burstAt = (t0, t1, step = 0.55) => { for (let t = t0; t < t1; t += step) for (let k = 0; k < 3; k++) SHOTS.push(t + k * 0.11); };
  burstAt(T.zone - 0.2, S(3) - 0.5); burstAt(T.milei + 0.8, T.falls + 0.4); burstAt(T.against, T.smoke - 0.2, 0.5);

  // ---------------- captions ----------------
  const caps = new Captions(capsJ);

  // ---------------- sound: gunfire only (user: no other SFX) ----------------
  const sfx = SHOTS.map((t) => ({ t, s: 'gunshot', g: -15 }));

  return {
    duration: END, camera: cam, sfx, T,
    update(t, st) {
      st.params.baseBorder = 0.3;
      for (const c of ALLC) {
        try { api.id(c); } catch (e) { continue; }
        if (!CODES.includes(c)) continue;
        const { o, tk } = owner(c, t);
        if (tk) { st.fill(c, tk.from || '#000000', tk.from ? 0.5 : 0); st.grow(c, { seed: tk.e.seed, radius: (tk.e.r || 3500) * smooth(tk.k), noise: 140, color: tk.e.col, alpha: 0.5, freq: 0.6, feather: 60 }); }
        else if (o) st.fill(c, o, 0.5);
        if (o || tk) st.border(c, 0.9);
      }
    },
    drawWorld(t, ctx, camera) {
      // Himalaya front + squads
      front(ctx, camera, t, [[74, 35.5], [78, 33.8], [80.5, 31], [84, 29.5], [88, 28], [92, 27.8], [96, 28.5]], T.zone - 0.3, S(3) - 0.2, '#ff5a3c');
      squad(ctx, camera, t, FL.cn, GUN.ak, [94, 35], [87, 32], T.zone - 1.3, S(3) - 0.2, 6, -1, true, 0.3);
      squad(ctx, camera, t, FL.in, GUN.m4, [78, 23], [83, 26.2], T.zone - 1.3, S(3) - 0.2, 6, 1, true, 0.3);
      for (let i = 0; i < 5; i++) drawImpact(ctx, camera, 80 + i * 3.2, 29.8 - i * 0.4, t, T.zone + 0.2 + i * 0.4, { color: '#ffb347' });
      // South America
      squad(ctx, camera, t, FL.br, GUN.m4, [-52, -20], [-56.5, -27], T.lula + 0.6, T.falls + 0.9, 6, -1, true, 0.4);
      squad(ctx, camera, t, FL.ar, GUN.ak, [-64, -36], [-61, -30], T.milei - 0.4, T.falls + 0.5, 6, 1, true, 0.3);
      front(ctx, camera, t, [[-62, -22], [-58, -27], [-55, -30], [-53, -34]], T.milei, T.falls + 0.6, '#ffb347');
      // round two fronts
      front(ctx, camera, t, [[74, 35], [80, 30], [88, 27], [95, 27]], T.india, S(7) - 0.2, '#e0362c');
      front(ctx, camera, t, [[28, 70], [27, 60], [24, 52], [23, 46], [28, 42]], T.europe2, S(7) - 0.2, '#3d6bff');
      // jets across the Pacific, fleets across the Atlantic
      route(ctx, camera, t, [-125, 36], [-215, 32], T.jets - 0.3, 2.2, 4, 'jet');
      route(ctx, camera, t, [-70, 37], [-15, 45], T.fleets - 0.4, 2.0, 3, 'ship');
      // final round: Pacific front + squads
      front(ctx, camera, t, [[178, 52], [176, 40], [172, 28], [168, 15]], T.against - 0.2, T.smoke + 0.3, '#ff5a3c');
      squad(ctx, camera, t, FL.us, GUN.m4, [-160, 32], [-176, 34], S(10) + 0.2, T.smoke + 0.6, 6, -1, true, 0.4);
      squad(ctx, camera, t, FL.cn, GUN.ak, [150, 33], [163, 34], S(10) + 0.2, T.smoke + 0.2, 6, 1, true, 0.3);
      for (let i = 0; i < 4; i++) drawImpact(ctx, camera, 166 + i * 2, 25 + i * 5, t, T.against + 0.4 + i * 0.45, { color: '#ffb347' });
      for (const c of chars) c.draw(ctx, t, camera);
      for (const c of cards) card(ctx, camera, t, c);
    },
    drawHud(t, ctx) {
      const g = ctx.createLinearGradient(0, 0, 0, H * 0.3); g.addColorStop(0, 'rgba(4,14,22,0.62)'); g.addColorStop(1, 'rgba(4,14,22,0)'); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H * 0.3);
      // opening title (serif, gold)
      if (t < E(0) + 0.3) { const a = clamp((t - 0.2) / 0.4) * (t > E(0) ? 1 - clamp((t - E(0)) / 0.3) : 1);
        ctx.save(); ctx.globalAlpha = a; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = '#fff'; ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = H * 0.008;
        ctx.font = `600 ${H * 0.018}px Playfair`; ctx.letterSpacing = `${H * 0.004}px`; ctx.fillText('IMAGINE IF', W / 2, H * 0.075);
        ctx.font = `800 ${H * 0.042}px Playfair`; ctx.letterSpacing = '0px'; ctx.fillText('Every World Leader', W / 2, H * 0.115);
        ctx.fillStyle = '#f2c14e'; ctx.font = `italic 800 ${H * 0.046}px Playfair`; ctx.fillText('went to war', W / 2, H * 0.162); ctx.restore(); }
      for (const h of hud) h.draw(ctx, t, W, H);
      bars(ctx, t);
      // ending title
      if (t > T.us) { const a = clamp((t - T.us) / 0.5); ctx.save(); ctx.globalAlpha = a; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = '#fff'; ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = H * 0.008;
        ctx.font = `600 ${H * 0.018}px Playfair`; ctx.letterSpacing = `${H * 0.004}px`; ctx.fillText('THE LAST ONE STANDING', W / 2, H * 0.08);
        ctx.font = `800 ${H * 0.046}px Playfair`; ctx.letterSpacing = '0px'; ctx.fillStyle = '#f2c14e'; ctx.fillText('United States', W / 2, H * 0.125); ctx.restore(); }
      caps.draw(ctx, t, W, H);
    },
  };
}

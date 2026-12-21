// LEADERS - "Imagine every world leader on Earth went to war..." (parody). Narration only + meme beats + dense SFX.
// Real portraits from Wikimedia Commons (free licences, credits in YOUTUBE.md) in circle tokens on their countries.
export async function build(api) {
  const { S2 } = api; const { clamp, lerp, smooth } = S2;
  const W = api.W, H = api.H, PR = '/projects/leaders/';
  const get = async (f) => (await fetch(PR + f)).json();
  const words = await get('audio/script_words.json'), caps = await get('audio/captions.json'), lines = await get('audio/lines.json');
  const E = (i) => lines[i].t1, S = (i) => lines[i].t0;
  const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
  const at = (w, after = 0) => { for (const x of words) if (x.t0 >= after && norm(x.w) === norm(w)) return x.t0; throw new Error('word ' + w + ' after ' + after); };
  const T = {
    tariff: at('tariff', S(1)), back: at('back', S(2)), car: at('car', S(2)), shein: at('Sheinbaum', S(3)), continent: at('continent', S(3)),
    milei: at('Milei', S(4)), chainsaw: at('chainsaw', S(4)), four: at('four', S(5)), tool: at('tool', S(5)), gone: at('gone', S(5)),
    meeting: at('meeting', S(6)), seven: at('Seven', S(7)), coffee: at('coffee', S(7)), skipped: at('skipped', S(8)), countries: at('countries', S(8)),
    eyes: at('eyes', S(9)), begins: at('begins', S(9)), d1: at('one', S(10)), d2: at('two', S(10)), d3: at('three', S(10)), blinks: at('blinks', S(10)),
    strolls: at('strolls', S(11)), coast: at('coast', S(11)), putin: at('Putin', S(12)), zones: at('zones', S(12)), late: at('late', S(12)),
    albanese: at('Albanese', S(13)), spiders: at('spiders', S(13)), message: at('message', S(14)), word: at('word', S(14)), melodi: S(15),
    smiles: at('smiles', S(16)), blinks2: at('blinks', S(16)), xiwins: at('wins', S(16)), friend: at('friend', S(16)), erdogan: at('Erdogan', S(17)), through: at('through', S(17)),
    final: at('Final', S(18)), once: at('once', S(18)), knocked: at('knocked', S(19)), swiss: S(20), parmelin: at('Parmelin', S(20)), nobody: at('Nobody', S(20)),
  };
  const END = E(20) + 1.6;

  // ---------------- leaders ----------------
  const L = {
    trump: { code: 'USA', seed: [-98, 39], col: '#d62828', name: 'TRUMP' }, carney: { code: 'CAN', seed: [-102, 57], col: '#f4a261', name: 'CARNEY' },
    sheinbaum: { code: 'MEX', seed: [-102, 23.5], col: '#16a34a', name: 'SHEINBAUM' }, milei: { code: 'ARG', seed: [-65, -36], col: '#38bdf8', name: 'MILEI' },
    lula: { code: 'BRA', seed: [-51, -10], col: '#facc15', name: 'LULA' }, macron: { code: 'FRA', seed: [2.4, 46.6], col: '#2563eb', name: 'MACRON' },
    merz: { code: 'DEU', seed: [10.4, 51.1], col: '#6b7280', name: 'MERZ' }, burnham: { code: 'GBR', seed: [-2, 53.3], col: '#ef4444', name: 'BURNHAM' },
    meloni: { code: 'ITA', seed: [12.6, 42.6], col: '#10b981', name: 'MELONI' }, modi: { code: 'IND', seed: [78.5, 22], col: '#ff9933', name: 'MODI' },
    xi: { code: 'CHN', seed: [100, 34], col: '#e11d48', name: 'XI' }, takaichi: { code: 'JPN', seed: [138.5, 36.5], col: '#a855f7', name: 'TAKAICHI' },
    putin: { code: 'RUS', seed: [62, 60], col: '#1d4ed8', name: 'PUTIN' }, albanese: { code: 'AUS', seed: [134, -25], col: '#0ea5e9', name: 'ALBANESE' },
    erdogan: { code: 'TUR', seed: [34, 39.2], col: '#b91c1c', name: 'ERDOGAN' }, parmelin: { code: 'CHE', seed: [8.2, 46.8], col: '#ff1f1f', name: '???' },
  };
  for (const [k, v] of Object.entries(L)) v.im = await api.image(`/assets/props/leaders/tok_${k}.png`);
  const EM = {}; for (const c of ['1f341', '1f697', '1f4b8', '1f5ff', '1f60e', '2705', '1f480', '2615', '23f0', '1f441', '1f633', '1f92f', '1f577', '1f4f1', '1f48c', '1f970', '1f49e', '2764', '1f6a7', '1f62d', '1f525', '1f923', '2753', '1f4c8'])
    EM[c] = await api.image(`/assets/emoji/${c}.png`);
  const MELODI = '#ff4fa3';

  // ---------------- territory ownership (grow from seed) ----------------
  const NA = ['USA', 'CAN', 'MEX', 'GTM', 'BLZ', 'HND', 'SLV', 'NIC', 'CRI', 'PAN', 'CUB', 'HTI', 'DOM', 'JAM', 'BHS', 'PRI', 'GRL'];
  const EV = [
    { t: S(1) + 0.3, codes: ['USA'], col: L.trump.col, seed: L.trump.seed, dur: 0.9 }, { t: S(2) + 0.2, codes: ['CAN'], col: L.carney.col, seed: L.carney.seed, dur: 1.0 },
    { t: T.shein - 0.1, codes: ['MEX'], col: L.sheinbaum.col, seed: L.sheinbaum.seed, dur: 0.7 },
    { t: T.continent - 0.1, codes: NA.filter((c) => c !== 'MEX'), col: L.sheinbaum.col, seed: L.sheinbaum.seed, dur: 1.6, r: 9000 },
    { t: T.milei - 0.1, codes: ['ARG'], col: L.milei.col, seed: L.milei.seed, dur: 0.8 }, { t: S(5), codes: ['BRA'], col: L.lula.col, seed: L.lula.seed, dur: 0.9 },
    { t: T.gone - 0.05, codes: ['ARG', 'URY', 'PRY', 'BOL'], col: L.lula.col, seed: L.lula.seed, dur: 1.0, r: 6000 },
    { t: S(6) + 0.3, codes: ['FRA'], col: L.macron.col, seed: L.macron.seed, dur: 0.6 }, { t: S(6) + 0.6, codes: ['DEU'], col: L.merz.col, seed: L.merz.seed, dur: 0.6 },
    { t: S(6) + 0.9, codes: ['GBR'], col: L.burnham.col, seed: L.burnham.seed, dur: 0.6 }, { t: T.skipped - 0.2, codes: ['ITA'], col: L.meloni.col, seed: L.meloni.seed, dur: 0.6 },
    { t: T.countries - 0.1, codes: ['FRA', 'DEU', 'GBR', 'CHE', 'AUT', 'BEL', 'NLD', 'LUX'], col: L.meloni.col, seed: L.meloni.seed, dur: 1.1, r: 2500 },
    { t: S(9) + 0.3, codes: ['IND'], col: L.modi.col, seed: L.modi.seed, dur: 0.8 }, { t: S(9) + 0.7, codes: ['CHN'], col: L.xi.col, seed: L.xi.seed, dur: 0.9 },
    { t: T.strolls, codes: ['JPN'], col: L.takaichi.col, seed: L.takaichi.seed, dur: 0.6 },
    { t: T.coast - 0.1, codes: ['KOR', 'TWN', 'PHL', 'VNM'], col: L.takaichi.col, seed: L.takaichi.seed, dur: 1.2, r: 5000 },
    { t: T.putin, codes: ['RUS'], col: L.putin.col, seed: L.putin.seed, dur: 1.4, r: 9000 }, { t: T.albanese, codes: ['AUS'], col: L.albanese.col, seed: L.albanese.seed, dur: 1.0 },
    { t: T.friend - 0.2, codes: ['IND', 'ITA', 'FRA', 'DEU', 'GBR', 'CHE', 'AUT', 'BEL', 'NLD', 'LUX'], col: MELODI, seed: [45, 35], dur: 1.6, r: 9000 },
    { t: T.erdogan, codes: ['TUR'], col: L.erdogan.col, seed: L.erdogan.seed, dur: 0.6 },
  ];
  const CODES = [...new Set(EV.flatMap((e) => e.codes))];
  const ALL = Object.keys(await get('countries.json'));
  function owner(c, t) { let o = null, tk = null; for (const e of EV) { if (e.t > t) break; if (!e.codes.includes(c)) continue; const k = (t - e.t) / e.dur; tk = k < 1 ? { from: o, e, k } : null; o = e.col; } return { o, tk }; }
  EV.sort((a, b) => a.t - b.t);

  // ---------------- token visibility ----------------
  const VIS = {
    trump: [S(1), S(4)], carney: [S(2), S(4)], sheinbaum: [T.shein, S(4)], milei: [T.milei, T.gone + 0.6], lula: [S(5), S(6)],
    macron: [S(6) + 0.3, T.countries + 0.5], merz: [S(6) + 0.6, T.countries + 0.5], burnham: [S(6) + 0.9, T.countries + 0.5], meloni: [T.skipped - 0.2, S(9)],
    modi: [S(9) + 0.3, S(12)], xi: [S(9) + 0.7, S(12)], takaichi: [T.strolls - 0.3, S(12)], putin: [T.putin, S(13)], albanese: [T.albanese, S(14)],
    erdogan: [T.erdogan, S(18)], parmelin: [T.swiss, END],
  };
  const OUT = {};   // knocked out at the final
  // second appearances
  const VIS2 = { meloni: [S(14), T.knocked + 0.05], modi: [S(14), T.knocked + 0.05], xi: [S(16), T.knocked + 0.05], sheinbaum: [T.final, T.knocked + 0.05] };

  // ---------------- camera ----------------
  const cam = api.camera([
    { t: 0, lon: 10, lat: 25, globe: 0.5, drift: { pan: [6, 0] } },
    { from: S(1) - 0.5, t: S(1) + 0.8, lon: -96, lat: 45, span: 5600, tilt: 10, ease: 'ref', rho: 1.3, drift: { zoom: 0.8 } },
    { from: S(3) - 0.2, t: S(3) + 0.7, lon: -96, lat: 38, span: 9000, tilt: 8, ease: 'soft', drift: { zoom: 0.6 } },
    { from: S(4) - 0.4, t: S(4) + 0.8, lon: -58, lat: -25, span: 5600, tilt: 8, ease: 'ref', rho: 1.3, drift: { zoom: 0.8 } },
    { from: S(6) - 0.4, t: S(6) + 0.8, lon: 3, lat: 49.5, span: 2400, tilt: 10, ease: 'ref', rho: 1.3, drift: { zoom: 0.8 } },
    { from: S(8) - 0.2, t: S(8) + 0.6, lon: 7, lat: 47, span: 3000, tilt: 10, ease: 'soft', drift: { zoom: 0.6 } },
    { from: S(9) - 0.4, t: S(9) + 0.9, lon: 89, lat: 28, span: 5000, tilt: 8, ease: 'ref', rho: 1.3, drift: { zoom: 0.8 } },
    { from: S(11) - 0.2, t: S(11) + 0.8, lon: 116, lat: 29, span: 6000, tilt: 8, ease: 'soft', drift: { zoom: 0.6 } },
    { from: S(12) - 0.3, t: S(12) + 1.0, lon: 95, lat: 58, span: 9000, tilt: 8, ease: 'ref', rho: 1.2, drift: { zoom: 0.6 } },
    { from: S(13) - 0.4, t: S(13) + 0.9, lon: 134, lat: -26, span: 5200, tilt: 8, ease: 'ref', rho: 1.3, drift: { zoom: 0.8 } },
    { from: S(14) - 0.4, t: S(14) + 1.0, lon: 45, lat: 33, span: 10000, tilt: 8, ease: 'ref', rho: 1.2, drift: { zoom: 0.6 } },
    { from: S(18) - 0.3, t: S(18) + 0.9, lon: 0, lat: 22, globe: 0.48, ease: 'ref', rho: 1.2, drift: { pan: [1, 0] } },
    { from: T.swiss - 0.2, t: T.swiss + 0.8, lon: 8.2, lat: 46.8, span: 1400, tilt: 20, ease: 'dive' },
    { from: T.nobody - 0.1, t: T.nobody + 1.0, lon: 10, lat: 30, globe: 0.5, ease: 'soft', path: 'direct', drift: { pan: [4, 0] } },
  ]);

  // ---------------- drawing helpers ----------------
  const back = (x) => { x = clamp(x); const c = 1.7; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
  const P = (camera, ll) => api.project(camera, ll[0], ll[1]);
  const TR = W * 0.1;
  function token(ctx, x, y, r, v, o = {}) {
    ctx.save(); ctx.translate(x, y); ctx.globalAlpha = o.a ?? 1;
    ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = r * 0.35; ctx.shadowOffsetY = r * 0.1;
    ctx.fillStyle = v.col; ctx.beginPath(); ctx.arc(0, 0, r, 0, 7); ctx.fill(); ctx.shadowColor = 'transparent';
    ctx.save(); ctx.beginPath(); ctx.arc(0, 0, r * 0.88, 0, 7); ctx.clip(); ctx.drawImage(v.im, -r * 0.88, -r * 0.88, r * 1.76, r * 1.76); ctx.restore();
    ctx.lineWidth = r * 0.06; ctx.strokeStyle = '#fff'; ctx.beginPath(); ctx.arc(0, 0, r, 0, 7); ctx.stroke();
    if (o.name !== false) { const fs = r * 0.42, n = o.label || v.name; ctx.font = `${fs}px Bebas`; ctx.letterSpacing = `${fs * 0.06}px`; const tw = ctx.measureText(n).width + fs * 0.7;
      ctx.fillStyle = v.col; ctx.beginPath(); ctx.roundRect(-tw / 2, r * 0.82, tw, fs * 1.15, fs * 0.25); ctx.fill(); ctx.lineWidth = fs * 0.08; ctx.strokeStyle = '#fff'; ctx.stroke();
      ctx.fillStyle = '#fff'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(n, fs * 0.03, r * 0.82 + fs * 0.62); }
    ctx.restore();
  }
  function emoji(ctx, code, x, y, s, age, rot = 0) {
    if (age < 0) return; const p = back(age / 0.3); const im = EM[code]; if (!im) return;
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(p, p); ctx.drawImage(im, -s / 2, -s / 2, s, s); ctx.restore();
  }
  function stamp(ctx, text, x, y, fs, col, age, rot = -0.12, life = 99) {
    if (age < 0 || age > life) return; const p = 1 + 1.2 * Math.pow(1 - clamp(age / 0.18), 3), a = clamp(age / 0.06) * (1 - clamp((age - life + 0.25) / 0.25));
    ctx.save(); ctx.globalAlpha = a; ctx.translate(x, y); ctx.rotate(rot); ctx.scale(p, p); ctx.font = `${fs}px Anton`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    ctx.lineWidth = fs * 0.2; ctx.strokeStyle = '#fff'; ctx.strokeText(text, 0, 0); ctx.lineWidth = fs * 0.08; ctx.strokeStyle = '#000'; ctx.strokeText(text, 0, 0); ctx.fillStyle = col; ctx.fillText(text, 0, 0); ctx.restore();
  }
  function burst(ctx, x, y, r, k, col = '#fff') {
    if (k <= 0 || k >= 1) return;
    ctx.save(); ctx.globalAlpha = 1 - k; ctx.strokeStyle = col; ctx.lineWidth = r * 0.12 * (1 - k); ctx.beginPath(); ctx.arc(x, y, r * (0.6 + k * 1.8), 0, 7); ctx.stroke();
    for (let i = 0; i < 10; i++) { const a = i / 10 * Math.PI * 2 + 0.3, r0 = r * (0.8 + k * 1.2), r1 = r0 + r * 0.5 * (1 - k); ctx.beginPath(); ctx.moveTo(x + Math.cos(a) * r0, y + Math.sin(a) * r0); ctx.lineTo(x + Math.cos(a) * r1, y + Math.sin(a) * r1); ctx.stroke(); }
    ctx.restore();
  }
  const hsh = (n) => { const v = Math.sin(n * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); };

  // ---------------- battles: small armies march to the fronts and trade attacks (villains system) ----------------
  const AR = TR * 0.5;
  function shards(ctx, x, y, r, v, k) {
    for (let i = 0; i < 6; i++) { const a0 = i / 6 * Math.PI * 2, a1 = a0 + Math.PI / 3, am = (a0 + a1) / 2, d = k * r * 1.6, rot = (hsh(i) - 0.5) * 3 * k;
      ctx.save(); ctx.globalAlpha = 1 - k; ctx.translate(x + Math.cos(am) * d, y + Math.sin(am) * d + k * k * r); ctx.rotate(rot);
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.arc(0, 0, r, a0, a1); ctx.closePath(); ctx.clip(); ctx.fillStyle = v.col; ctx.fillRect(-r, -r, 2 * r, 2 * r); ctx.drawImage(v.im, -r * 0.9, -r * 0.9, r * 1.8, r * 1.8); ctx.restore(); }
  }
  const ATK = { trump: ['tariff', '#22c55e'], carney: ['tariff', '#f4a261'], milei: ['saw', '#f59e0b'], lula: ['orb', '#facc15'], macron: ['coffee'], merz: ['coffee'], burnham: ['coffee'],
    meloni: ['orb', '#34d399'], modi: ['orb', '#ff9933'], xi: ['orb', '#fb7185'], sheinbaum: ['orb', '#4ade80'] };
  const DUELS = [
    { a: 'trump', b: 'carney', t0: T.tariff, tw: T.continent, w: 'sheinbaum', n: 5 },
    { a: 'milei', b: 'lula', t0: T.chainsaw - 0.3, tw: T.gone, w: 'lula', n: 5 },
    { a: 'macron', b: 'merz', t0: T.seven - 0.2, tw: T.countries, w: 'meloni', n: 3 },
    { a: 'burnham', b: 'macron', t0: T.seven + 0.1, tw: T.countries, w: 'meloni', n: 3, off: 1 },
    { a: 'modi', b: 'xi', t0: T.eyes, tw: S(12) - 0.2, w: null, n: 5, stare: true },
  ];
  const LAT = [-2, -1, 0, 1, 2], DEP = [0, 1, 0, 1, 0];
  function slots(A, B, n, side, off = 0) {
    const dx = B[0] - A[0], dy = B[1] - A[1], Ln = Math.hypot(dx, dy) || 1, ux = dx / Ln, uy = dy / Ln, nx = -uy, ny = ux;
    const fx = (A[0] + B[0]) / 2, fy = (A[1] + B[1]) / 2, sg = side === 0 ? -1 : 1, res = [];
    for (let i = 0; i < n; i++) { const li = n === 3 ? [-1, 0, 1][i] : LAT[i], dep = AR * 1.25 + (n === 3 ? 0 : DEP[i]) * AR * 1.75, lat = li * AR * 2.05 + off * AR * 3;
      res.push([fx + sg * ux * dep + nx * lat, fy + sg * uy * dep + ny * lat]); }
    return { res, ux: ux * sg, uy: uy * sg };
  }
  function drawProj(ctx, kind, col, p, q, u, seed) {
    ctx.save();
    if (kind === 'saw') { const h = clamp(u * 1.4), tl = clamp(u * 1.4 - 0.55), dx = q[0] - p[0], dy = q[1] - p[1], Ln = Math.hypot(dx, dy) || 1, nx = -dy / Ln, ny = dx / Ln;
      ctx.shadowColor = col; ctx.shadowBlur = AR * 0.5; ctx.strokeStyle = col; ctx.lineWidth = AR * 0.16; ctx.lineCap = 'round'; ctx.beginPath();
      for (let i = 0; i <= 20; i++) { const f = lerp(tl, h, i / 20), w = ((i % 2) ? 1 : -1) * AR * 0.25; const x = p[0] + dx * f + nx * w, y = p[1] + dy * f + ny * w; i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); } ctx.stroke(); }
    else { const x = lerp(p[0], q[0], u), y = lerp(p[1], q[1], u) - Math.sin(u * Math.PI) * AR * (kind === 'orb' ? 0.8 : 2.0); ctx.translate(x, y);
      if (kind === 'tariff') { const sz = AR * 0.85; ctx.rotate(u * 7); ctx.fillStyle = '#b7791f'; ctx.strokeStyle = '#3b2410'; ctx.lineWidth = sz * 0.08; ctx.beginPath(); ctx.roundRect(-sz / 2, -sz / 2, sz, sz, sz * 0.1); ctx.fill(); ctx.stroke();
        ctx.fillStyle = col; ctx.font = `${sz * 0.7}px Anton`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('$', 0, sz * 0.04); }
      else if (kind === 'coffee') { const sz = AR * 0.9; ctx.rotate(u * 9); ctx.drawImage(EM['2615'], -sz / 2, -sz / 2, sz, sz); }
      else { const sz = AR * 0.42, g = ctx.createRadialGradient(0, 0, 0, 0, 0, sz * 1.8); g.addColorStop(0, '#ffffff'); g.addColorStop(0.35, col); g.addColorStop(1, 'rgba(0,0,0,0)'); ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, 0, sz * 1.8, 0, 7); ctx.fill(); } }
    ctx.restore();
  }
  function impact(ctx, q, k, col) {
    if (k <= 0 || k >= 1) return; ctx.save(); ctx.globalAlpha = (1 - k) * 0.9; const g = ctx.createRadialGradient(q[0], q[1], 0, q[0], q[1], AR * (0.5 + k)); g.addColorStop(0, '#ffffff'); g.addColorStop(0.4, col || '#fff'); g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(q[0], q[1], AR * (0.5 + k), 0, 7); ctx.fill(); ctx.restore(); burst(ctx, q[0], q[1], AR * 0.55, k, col || '#fff');
  }
  function drawDuel(ctx, camera, t, D, di) {
    const ta = D.t0 - 0.9, end = D.tw + 1.0; if (t < ta || t > end) return;
    const A = P(camera, L[D.a].seed), B = P(camera, L[D.b].seed); if (!A[2] || !B[2]) return;
    const sides = [D.a, D.b], pos = [];
    for (let sd = 0; sd < 2; sd++) {
      const k = sides[sd], home = sd ? B : A, { res, ux, uy } = slots(A, B, D.n, sd, D.off || 0), lose = D.w !== k, out = [];
      res.forEach((sl, i) => { const m = smooth(clamp((t - ta - i * 0.07) / 0.8)); let x = lerp(home[0], sl[0], m), y = lerp(home[1], sl[1], m), r = AR * (0.5 + 0.5 * m);
        if (t > D.t0 && t < D.tw && !D.stare) { const push = Math.sin(t * 2.6 + i * 1.3 + di) * AR * 0.22; x -= ux * push; y -= uy * push; }
        const die = D.w && lose ? D.tw + 0.05 + i * 0.1 : null, a = D.w ? 1 : 1 - clamp((t - D.tw) / 0.5); out.push([x, y, r, a, die]); });
      pos.push(out);
    }
    if (!D.stare && t > D.t0 - 0.1 && t < D.tw + 0.5) for (let j = 0; ; j++) {
      const tj = D.t0 + j * 0.22; if (tj > D.tw) break; const sd = j % 2, [kind, col] = ATK[sides[sd]], dur = kind === 'saw' ? 0.35 : 0.5;
      if (t < tj || t > tj + dur + 0.3) continue; const fa = pos[sd], fb = pos[1 - sd], p0 = fa[Math.floor(hsh(j * 3.1 + di) * fa.length)], q0 = fb[Math.floor(hsh(j * 7.7 + di) * fb.length)];
      const u = (t - tj) / dur; if (u < 1) drawProj(ctx, kind, col, p0, q0, u, j + di * 50); else impact(ctx, q0, (u - 1) * dur / 0.3, col);
    }
    for (let sd = 0; sd < 2; sd++) { const v = L[sides[sd]];
      pos[sd].forEach(([x, y, r, a, die], i) => { if (a <= 0) return;
        if (die != null && t > die) { const kk = (t - die) / 0.7; if (kk < 1) { shards(ctx, x, y, r, v, kk); burst(ctx, x, y, r, kk, (L[D.w] || {}).col || '#fff'); } return; }
        const shake = die != null && t > D.tw - 0.5 ? Math.sin(t * 60 + i) * r * 0.12 : 0;
        token(ctx, x + shake, y + Math.sin(t * 5 + i * 1.7) * r * 0.06, r, v, { a, name: false }); }); }
  }
  // sweeping armies: a winner's army runs across the map
  const SWEEPS = [
    { k: 'sheinbaum', from: [-102, 23.5], to: [-98, 48], t0: T.continent - 0.3, t1: T.continent + 1.6, n: 7 },
    { k: 'meloni', from: [12.6, 42.6], to: [4, 50], t0: T.countries - 0.3, t1: T.countries + 1.4, n: 6 },
    { k: 'takaichi', from: [96, 26], to: [128, 30], t0: T.strolls - 0.2, t1: T.coast + 1.2, n: 6, line: true },
    { k: 'putin', from: [150, 63], to: [70, 58], t0: T.putin, t1: T.late, n: 8, late: true },
  ];
  function drawSweeps(ctx, camera, t) {
    for (const sw of SWEEPS) { if (t < sw.t0 || t > sw.t1 + 0.5) continue; const u = smooth(clamp((t - sw.t0) / (sw.t1 - sw.t0))), fade = 1 - clamp((t - sw.t1) / 0.5);
      for (let i = 0; i < sw.n; i++) { const lag = i * 0.06, uu = clamp(u * 1.25 - lag), row = i % 3 - 1, col = Math.floor(i / 3);
        const ll = [lerp(sw.from[0], sw.to[0], uu) + row * 2.2 - col * 1.4, lerp(sw.from[1], sw.to[1], uu) + row * 1.6 + col * 0.8]; const p = P(camera, ll); if (!p[2]) continue;
        token(ctx, p[0], p[1] + Math.abs(Math.sin(t * 9 + i)) * -AR * 0.25, AR * 0.9, L[sw.k], { a: fade, name: false }); } }
  }
  function drawBattles(ctx, camera, t) { DUELS.forEach((D, i) => drawDuel(ctx, camera, t, D, i)); }
  // the final charge: four armies converge and explode
  function drawFinal(ctx, camera, t) {
    if (t < T.final - 0.2 || t > T.knocked + 0.05) return;
    const u = smooth(clamp((t - T.final + 0.2) / (T.knocked - T.final + 0.2)));
    for (const [k, from] of [['meloni', [12, 42]], ['modi', [78, 22]], ['xi', [100, 34]], ['sheinbaum', [-80, 22]]]) for (let i = 0; i < 5; i++) {
      const ll = [lerp(from[0], 20, u) + (i - 2) * 2.5 * (1 - u * 0.6), lerp(from[1], 20, u) + ((i % 2) - 0.5) * 3 * (1 - u * 0.6)]; const p = P(camera, ll); if (!p[2]) continue;
      token(ctx, p[0], p[1], AR * 0.85, L[k], { name: false }); }
  }

  // ---------------- captions (Anton, names coloured) ----------------
  const NAMECOL = { trump: L.trump.col, carney: L.carney.col, sheinbaum: '#4ade80', milei: L.milei.col, lula: L.lula.col, lulas: L.lula.col, macron: '#60a5fa', merz: '#d1d5db', burnham: '#f87171',
    meloni: '#34d399', modi: L.modi.col, xi: '#fb7185', takaichi: '#c084fc', putin: '#60a5fa', albanese: L.albanese.col, erdogan: '#f87171', parmelin: '#ff4d4d', melodi: MELODI, switzerlands: '#ff4d4d' };
  function captionsDraw(ctx, t) {
    const c = caps.find((k) => t >= k.t0 && t < k.t1); if (!c) return;
    const fs = H * 0.034, a = clamp((t - c.t0) / 0.08), pop = 1 + 0.08 * (1 - clamp((t - c.t0) / 0.15));
    const toks = c.text.toUpperCase().split(' ');
    ctx.save(); ctx.globalAlpha = a; ctx.translate(W / 2, H * 0.74); ctx.scale(pop, pop); ctx.font = `${fs}px Anton`; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    const sp = fs * 0.28, ws = toks.map((w) => ctx.measureText(w).width), tot = ws.reduce((s, w) => s + w, 0) + sp * (toks.length - 1); let x = -tot / 2;
    toks.forEach((w, i) => { const col = NAMECOL[norm(w)] || '#ffffff'; ctx.lineWidth = fs * 0.16; ctx.strokeStyle = '#000'; ctx.strokeText(w, x, 0); ctx.fillStyle = col; ctx.fillText(w, x, 0); x += ws[i] + sp; });
    ctx.restore();
  }

  // ---------------- sound: dense meme SFX ----------------
  const sfx = [];
  const add = () => {};   // user: no SFX, music only
  add(0.2, 'riser', -16); add(1.0, 'boing', -14); add(S(0) + 4.3, 'shock', -12);
  for (const i of [1, 4, 6, 9, 12, 13, 14, 18]) add(S(i) - 0.45, 'whoosh_light', -14);
  for (const [k, [a]] of Object.entries(VIS)) add(a, 'pop', -14);
  for (const [k, [a]] of Object.entries(VIS2)) if (k !== 'meloni' && k !== 'modi') add(a, 'pop', -15);
  add(T.tariff, 'impact', -10); add(T.back, 'impact', -10); add(T.car, 'sadtrombone', -12); add(T.continent, 'levelup', -13); add(T.continent + 0.3, 'slide', -14);
  add(T.chainsaw, 'missile', -12); add(T.chainsaw + 0.5, 'boing', -14); add(T.four, 'win', -12); add(T.tool, 'squeak', -12); add(T.gone, 'impact', -10);
  add(T.meeting, 'bubble', -13); add(T.seven, 'tick', -12); add(T.seven + 0.35, 'tick', -12); add(T.seven + 0.7, 'tick', -12); add(T.coffee, 'laugh', -16);
  add(T.skipped, 'slide', -13); add(T.countries, 'levelup', -12); add(T.countries + 0.1, 'impact', -12);
  add(T.eyes, 'shock', -12); add(T.begins, 'riser', -16); add(T.d1, 'tick', -10); add(T.d2, 'tick', -10); add(T.d3, 'tick', -10); add(T.blinks, 'meh', -12);
  add(T.strolls, 'squeak', -12); add(T.strolls + 0.4, 'squeak', -13); add(T.coast, 'slide', -13);
  add(T.putin, 'travel', -13); add(T.zones, 'tick', -12); add(T.zones + 0.15, 'tick', -12); add(T.zones + 0.3, 'tick', -12); add(T.late, 'wrong', -11);
  add(T.albanese, 'boing', -13); add(T.spiders, 'impact', -10); add(T.spiders + 0.4, 'laugh', -16);
  add(T.message, 'bubble', -11); add(T.word, 'bubble', -12); add(T.melodi, 'sparkle', -11); add(T.smiles, 'cheer', -13); add(T.blinks2, 'meh', -13); add(T.xiwins, 'win', -14);
  add(T.friend, 'sparkle', -12); add(T.through, 'cheer', -13); add(T.erdogan, 'pop', -14);
  add(T.final, 'riser', -11); add(T.once, 'missile', -12); add(T.knocked, 'final', -9); add(T.knocked + 0.1, 'impact', -10);
  add(T.swiss, 'dive', -13); add(T.swiss + 0.5, 'squeak', -12); add(T.parmelin, 'shock', -11); add(T.nobody, 'impact', -10); add(T.nobody + 0.3, 'laugh', -14);

  return {
    duration: END, camera: cam, sfx, T,
    update(t, st) {
      st.params.baseBorder = 0.35;
      // the Swiss flood at the very end
      const flood = t > T.nobody ? clamp((t - T.nobody) / 2.2) : 0;
      for (const c of ALL) {
        try { api.id(c); } catch (e) { continue; }
        if (flood > 0) { st.grow(c, { seed: L.parmelin.seed, radius: 22000 * smooth(flood), noise: 200, color: L.parmelin.col, alpha: 0.8, freq: 0.5, feather: 60 }); const { o } = owner(c, t); if (o) st.fill(c, o, 0.8); continue; }
        if (!CODES.includes(c)) continue;
        const { o, tk } = owner(c, t);
        if (tk) { st.fill(c, tk.from || '#000000', tk.from ? 0.8 : 0); st.grow(c, { seed: tk.e.seed, radius: (tk.e.r || 3500) * smooth(tk.k), noise: 160, color: tk.e.col, alpha: 0.8, freq: 0.6, feather: 50 }); }
        else if (o) st.fill(c, o, 0.8);
        if (o || tk) st.border(c, 0.8);
      }
    },
    drawWorld(t, ctx, camera) {
      const pos = (k) => P(camera, L[k].seed);
      drawBattles(ctx, camera, t); drawSweeps(ctx, camera, t); drawFinal(ctx, camera, t);
      // tokens
      const shown = (k) => { const a = VIS[k], b = VIS2[k]; return (t >= a[0] && t < a[1]) ? a[0] : (b && t >= b[0] && t < b[1]) ? b[0] : null; };
      // final charge: melodi pair, xi, sheinbaum converge to a centre point
      const C = P(camera, [20, 20]);
      const charge0 = (tt) => (tt > T.final - 0.2 ? smooth(clamp((tt - T.final + 0.2) / (T.knocked - T.final + 0.2))) : 0);
      for (const k of Object.keys(L)) {
        const t0 = shown(k); if (t0 == null) continue;
        let ll = L[k].seed;
        if (charge0(t) > 0 && ['meloni', 'modi', 'xi', 'sheinbaum'].includes(k)) { const off = { meloni: [-8, 6], modi: [8, 6], xi: [10, -6], sheinbaum: [-10, -6] }[k], u = charge0(t), e = 1 - u;
          ll = [lerp(ll[0], 20 + off[0] * e * 0.6, u), lerp(ll[1], 20 + off[1] * e * 0.6, u)]; }
        let [x, y, vis] = P(camera, ll); if (!vis) continue;
        if (k === 'takaichi' && t < T.coast) { const u = smooth(clamp((t - T.strolls + 0.3) / (T.coast - T.strolls + 0.3))); const a = P(camera, [96, 25]); x = lerp(a[0], x, u); y = lerp(a[1], y, u) + Math.abs(Math.sin(t * 9)) * -W * 0.01; }
        if (k === 'putin' && t < T.late) { const a = P(camera, [140, 62]); const u = smooth(clamp((t - T.putin) / (T.late - T.putin))); x = lerp(a[0], x, u); y = lerp(a[1], y, u); }
        if (t > T.knocked && VIS2[k] && t > VIS2[k][0]) continue;
        const shake = (k === 'trump' || k === 'carney') && t > T.back && t < T.back + 0.5 ? Math.sin(t * 70) * TR * 0.1 : 0;
        const r = TR * back((t - t0) / 0.4) * (k === 'parmelin' ? 0.7 + 0.5 * smooth(clamp((t - T.parmelin) / 0.5)) : 1);
        const label = k === 'parmelin' ? (t >= T.parmelin ? 'GUY PARMELIN' : '???') : undefined;
        token(ctx, x + shake, y, r, L[k], { label });
      }
      // knockout burst
      if (t > T.knocked && t < T.knocked + 1.0) { const k = (t - T.knocked) / 1.0; for (let i = 0; i < 4; i++) burst(ctx, C[0] + (i - 1.5) * TR * 0.6, C[1], TR * 1.2, k - i * 0.05, ['#fff', MELODI, L.xi.col, L.sheinbaum.col][i]); }
      // staring lightning between Modi and Xi
      if (t > T.eyes && t < S(12)) { const a = pos('modi'), b = pos('xi'); if (a[2] && b[2]) { ctx.save(); ctx.strokeStyle = '#fde047'; ctx.lineWidth = W * 0.006; ctx.shadowColor = '#fde047'; ctx.shadowBlur = W * 0.02; ctx.beginPath();
        for (let i = 0; i <= 10; i++) { const u = i / 10, j = (i % 2 ? 1 : -1) * W * 0.012 * Math.sin(t * 30 + i); ctx.lineTo(lerp(a[0], b[0], u) + j, lerp(a[1], b[1], u) - TR * 0.2 + j); } ctx.stroke(); ctx.restore();
        emoji(ctx, '1f441', a[0] + TR * 0.5, a[1] - TR * 1.3, TR * 0.7, t - T.eyes); emoji(ctx, '1f441', b[0] - TR * 0.5, b[1] - TR * 1.3, TR * 0.7, t - T.eyes); } }
      // spiders over Australia
      if (t > T.spiders - 0.2 && t < S(14)) { const c = pos('albanese'); if (c[2]) for (let i = 0; i < 14; i++) { const a = hsh(i) * 6.28 + t * (0.6 + hsh(i + 3)), d = TR * (0.6 + 1.6 * hsh(i + 7));
        emoji(ctx, '1f577', c[0] + Math.cos(a) * d, c[1] + Math.sin(a) * d * 0.7, TR * 0.45, t - T.spiders - i * 0.04, a); } }
      // Putin's eleven clocks
      if (t > T.zones - 0.1 && t < S(13)) { const c = pos('putin'); if (c[2]) for (let i = 0; i < 11; i++) { const a = i / 11 * 6.28 + t * 0.5; emoji(ctx, '23f0', c[0] + Math.cos(a) * TR * 2.1, c[1] + Math.sin(a) * TR * 1.4, TR * 0.42, t - T.zones - i * 0.05, Math.sin(t * 8 + i) * 0.3); } }
      // hearts between Modi and Meloni, then a heart road through Turkey
      if (t > T.smiles && t < T.final + 0.4) { const a = pos('modi'), b = pos('meloni'); if (a[2] && b[2]) for (let i = 0; i < 8; i++) { const u = ((t * 0.35 + i / 8) % 1); const code = i % 2 ? '2764' : '1f49e';
        emoji(ctx, code, lerp(a[0], b[0], u), lerp(a[1], b[1], u) - Math.sin(u * Math.PI) * H * 0.08, TR * 0.45, t - T.smiles - i * 0.06); } }
      // Takaichi's 🗿 + Sheinbaum's 🗿 sigma
      emoji(ctx, '1f5ff', ...xyOff(pos('sheinbaum'), TR * 1.1, -TR * 0.9), TR * 0.7, inWin(t, T.continent, S(4)));
      emoji(ctx, '1f5ff', ...xyOff(pos('takaichi'), TR * 1.1, -TR * 0.9), TR * 0.6, inWin(t, T.coast, S(12)));
      emoji(ctx, '1f60e', ...xyOff(pos('lula'), TR * 1.1, -TR * 0.9), TR * 0.6, inWin(t, T.tool, S(6)));
      emoji(ctx, '1f525', ...xyOff(pos('milei'), -TR * 1.1, -TR * 0.6), TR * 0.6, inWin(t, T.chainsaw, T.gone));
      emoji(ctx, '1f480', ...xyOff(pos('milei'), TR * 1.1, -TR * 0.9), TR * 0.6, inWin(t, T.gone, T.gone + 0.6));
      for (const [i, k] of ['macron', 'merz', 'burnham'].entries()) emoji(ctx, i === 1 ? '23f0' : '2615', ...xyOff(pos(k), TR * 0.9, -TR * 0.9), TR * 0.5, inWin(t, T.meeting + i * 0.15, T.countries));
      emoji(ctx, '1f633', ...xyOff(pos('xi'), TR * 1.2, TR * 0.1), TR * 0.6, inWin(t, T.blinks, S(11)));
      emoji(ctx, '1f633', ...xyOff(pos('modi'), -TR * 1.2, TR * 0.1), TR * 0.6, inWin(t, T.blinks, S(11)));
      emoji(ctx, '1f92f', ...xyOff(pos('putin'), TR * 1.1, -TR * 0.9), TR * 0.6, inWin(t, T.late, S(13)));
      emoji(ctx, '1f480', ...xyOff(pos('albanese'), TR * 1.1, -TR * 1.0), TR * 0.6, inWin(t, T.spiders, S(14)));
      emoji(ctx, '1f970', ...xyOff(pos('modi'), TR * 1.0, -TR * 1.0), TR * 0.65, inWin(t, T.smiles, T.final));
      emoji(ctx, '1f6a7', ...xyOff(pos('erdogan'), TR * 1.0, -TR * 0.9), TR * 0.6, inWin(t, T.erdogan, T.through));
      emoji(ctx, '2764', ...xyOff(pos('erdogan'), TR * 1.0, -TR * 0.9), TR * 0.6, inWin(t, T.through, S(18)));
      emoji(ctx, '1f5ff', ...xyOff(pos('parmelin'), TR * 1.0, -TR * 0.9), TR * 0.6, inWin(t, T.parmelin, END));
      // world-space stamps
      const st = (k, txt, col, t0, life, fs = W * 0.09, dx = 0, dy = -TR * 1.6) => { const p = pos(k); if (p[2]) stamp(ctx, txt, p[0] + dx, p[1] + dy, fs, col, t - t0, -0.12, life); };
      st('carney', '+100%', '#ef4444', T.tariff, T.car - 0.75 - T.tariff); st('trump', '+100%', '#f97316', T.back, T.car - 0.75 - T.back);
      st('lula', '4/4 ✓', '#22c55e', T.four, S(6) - T.four); st('meloni', 'W', '#22c55e', T.countries, S(9) - T.countries, W * 0.16);
      st('putin', 'LATE', '#ef4444', T.late, S(13) - T.late, W * 0.12); st('xi', 'W', '#22c55e', T.xiwins, T.friend - T.xiwins, W * 0.12);
      st('milei', 'BRRRRR', '#f59e0b', T.chainsaw, 1.4, W * 0.075, 0, TR * 1.7);
      function inWin(tt, a, b) { return tt >= a && tt < b ? tt - a : -1; }
      function xyOff(p, dx, dy) { return [p[0] + dx, p[1] + dy]; }
    },
    drawHud(t, ctx) {
      // maple syrup = car
      if (t > T.car - 0.7 && t < S(3) + 0.3) { const a = t - (T.car - 0.7); emoji(ctx, '1f341', W * 0.24, H * 0.17, W * 0.26, a); stamp(ctx, '>', W * 0.5, H * 0.17, W * 0.18, '#fff', t - T.car + 0.35, 0);
        emoji(ctx, '1f697', W * 0.76, H * 0.17, W * 0.26, t - T.car + 0.1); emoji(ctx, '1f4b8', W * 0.5, H * 0.07, W * 0.14, t - T.car - 0.1); }
      // seven-hour meeting clock
      if (t > T.seven && t < T.skipped) { const hrs = Math.min(7, Math.floor((t - T.seven) * 6)), m = Math.floor(((t - T.seven) * 360) % 60);
        stamp(ctx, `MEETING ${hrs}:${String(m).padStart(2, '0')}:00`, W / 2, H * 0.2, W * 0.085, '#facc15', t - T.seven, 0); }
      // DAY 1 / 2 / 3
      for (const [i, td] of [T.d1, T.d2, T.d3].entries()) { const nxt = [T.d2, T.d3, T.strolls][i]; if (t >= td && t < nxt) stamp(ctx, `DAY ${i + 1}`, W / 2, H * 0.2, W * 0.15, '#facc15', t - td, (i - 1) * 0.06); }
      // phone message "Melodi?"
      if (t > T.message - 0.1 && t < T.smiles) { const a = clamp((t - T.message + 0.1) / 0.25), y = lerp(-H * 0.1, H * 0.12, back(a));
        ctx.save(); ctx.translate(W / 2, y); const w = W * 0.8, h = H * 0.09; ctx.fillStyle = 'rgba(255,255,255,0.96)'; ctx.shadowColor = 'rgba(0,0,0,0.4)'; ctx.shadowBlur = W * 0.03;
        ctx.beginPath(); ctx.roundRect(-w / 2, -h / 2, w, h, W * 0.04); ctx.fill(); ctx.shadowColor = 'transparent';
        ctx.save(); ctx.beginPath(); ctx.arc(-w / 2 + h * 0.55, 0, h * 0.36, 0, 7); ctx.clip(); ctx.drawImage(L.meloni.im, -w / 2 + h * 0.19, -h * 0.36, h * 0.72, h * 0.72); ctx.restore();
        ctx.fillStyle = '#111'; ctx.font = `700 ${h * 0.26}px Roboto`; ctx.textBaseline = 'middle'; ctx.fillText('Giorgia 🇮🇹', -w / 2 + h * 1.05, -h * 0.17);
        ctx.fillStyle = '#444'; ctx.font = `500 ${h * 0.24}px Roboto`; ctx.fillText(t > T.melodi ? 'Melodi? 💌' : 'typing…', -w / 2 + h * 1.05, h * 0.17); ctx.restore(); }
      if (t > T.melodi && t < T.smiles + 0.3) { stamp(ctx, 'MELODI?', W / 2, H * 0.32, W * 0.17, MELODI, t - T.melodi, -0.06); emoji(ctx, '1f48c', W * 0.82, H * 0.27, W * 0.16, t - T.melodi - 0.1, 0.2); }
      if (t > T.friend && t < T.erdogan) stamp(ctx, 'MELODI ALLIANCE', W / 2, H * 0.2, W * 0.09, MELODI, t - T.friend, -0.05);
      // knockout flash
      if (t > T.knocked && t < T.knocked + 0.7) { ctx.save(); ctx.globalAlpha = Math.pow(1 - (t - T.knocked) / 0.7, 2); ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H); ctx.restore(); }
      if (t > T.nobody) stamp(ctx, 'WINNER', W / 2, H * 0.16, W * 0.16, '#ff1f1f', t - T.nobody, -0.05);
      // title on the hook
      if (t < E(0) + 0.2) { const fs = W * 0.1, a = clamp((t - 0.2) / 0.3) * (t > E(0) ? 1 - clamp((t - E(0)) / 0.2) : 1);
        ctx.save(); ctx.globalAlpha = a; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
        for (const [txt, y, f, c1, c2] of [['EVERY WORLD LEADER', H * 0.1, fs, '#ffffff', '#cbd5e1'], ['GOES TO WAR', H * 0.165, fs * 1.25, '#ffe76a', '#e0122e']]) {
          ctx.font = `${f}px Anton`; ctx.lineWidth = f * 0.16; ctx.strokeStyle = '#08060c'; ctx.strokeText(txt, W / 2, y); const g = ctx.createLinearGradient(0, y - f / 2, 0, y + f / 2); g.addColorStop(0, c1); g.addColorStop(1, c2); ctx.fillStyle = g; ctx.fillText(txt, W / 2, y); }
        ctx.restore(); }
      captionsDraw(ctx, t);
    },
  };
}

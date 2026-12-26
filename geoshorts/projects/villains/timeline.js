// VILLAINS — "Imagine that every supervillain on Earth went to war, until only one was left standing."
// Each continent: two villains grow their colour from a seed, clash, the loser's land flips. Round two crosses
// continents; Doctor Doom watches from Latveria and steals the Gauntlet at the end ("Welcome to Doomsday").
// Villain portraits sit in circle tokens; a roster bar at the top greys out the eliminated.
export async function build(api) {
  const { S2 } = api;
  const { drawSpeech, clamp, lerp, smooth } = S2;
  const W = api.W, H = api.H, PR = '/projects/villains/';
  const get = async (f) => (await fetch(PR + f)).json();
  const words = await get('audio/script_words.json'), caps = await get('audio/captions.json'), lines = await get('audio/lines.json');
  const RT = await get('audio/reactions_timed.json'), CT = await get('countries.json');
  const E = (i) => lines[i].t1, S = (i) => lines[i].t0;
  const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
  const at = (w, after = 0) => { for (const x of words) if (x.t0 >= after && norm(x.w) === norm(w)) return x.t0; throw new Error('word ' + w + ' after ' + after); };
  const R = (c) => RT.find((r) => r.country === c);
  const T = {
    goblin: at('Goblin', S(1)), joker1: at('Joker', S(1)), fake: at('fake', S(2)), pumpkin: at('pumpkin', S(2)),
    bane: at('Bane', S(3)), venom: at('Venom', S(3)), snaps: at('snaps', S(3)),
    lex: at('Lex', S(4)), magneto: at('Magneto', S(4)), metal: at('metal', S(4)),
    latveria: at('Latveria', S(5)), watches: at('watches', S(5)),
    loki: at('Loki', S(6)), fakeA: at('fake', S(6)), ultron: at('Ultrons', S(6)), heat: at('heat', S(6)),
    apoc: at('Apocalypse', S(7)), thanos: at('Thanos', S(7)), close: at('close', S(7)),
    venom2: at('Venom', S(8)), speaker: at('speaker', S(8)), done: at('done', S(8)),
    control: at('control', S(9)), turns: at('turns', S(9)), maker: at('maker', S(9)),
    three: at('Three', S(10)), team: at('team', S(10)),
    crushes: at('crushes', S(11)), gauntlet: at('Gauntlet', S(11)),
    flies: at('flies', S(12)), catches: at('catches', S(12)), grabs: at('grabs', S(12)),
    doom: at('Doctor', S(13)), snap: at('snap', S(14)), doomsday: at('Doomsday', S(14)),
  };
  const END = Math.max(E(14), RT[RT.length - 1].t1) + 1.6;

  // ---------------- villains ----------------
  const V = {
    goblin: { img: 'green_goblin', col: '#f07a1a', seed: [-78, 55], name: 'GREEN GOBLIN' },
    joker: { img: 'joker', col: '#8a3bd1', seed: [-98, 38], name: 'JOKER' },
    bane: { img: 'bane', col: '#e0457b', seed: [-72, 3], name: 'BANE' },
    venom: { img: 'venom', col: '#3d4250', seed: [-54, -12], name: 'VENOM' },
    lex: { img: 'lex_luthor', col: '#2d7fe0', seed: [1, 47], name: 'LEX LUTHOR' },
    magneto: { img: 'magneto', col: '#d6283a', seed: [45, 57], name: 'MAGNETO' },
    doom: { img: 'doom', col: '#1d7a46', seed: [21.5, 45.8], name: 'DOCTOR DOOM' },
    loki: { img: 'loki', col: '#2fcf74', seed: [78, 22], name: 'LOKI' },
    ultron: { img: 'ultron', col: '#9aa3ad', seed: [112, 34], name: 'ULTRON' },
    apoc: { img: 'apocalypse', col: '#3a52d6', seed: [31, 26], name: 'APOCALYPSE' },
    thanos: { img: 'thanos', col: '#f2b51b', seed: [25, -22], name: 'THANOS' },
  };
  for (const v of Object.values(V)) v.im = await api.image(`/assets/props/villains/tok_${v.img}.png`);
  const PUMP = await api.image('/assets/props/villains/tok_pumpkin_bomb.png'), GAUNT = await api.image('/assets/props/villains/tok_infinity_gauntlet.png');

  // ---------------- territories ----------------
  const D2R = Math.PI / 180;
  const gc = (a, b) => { const p1 = a[1] * D2R, p2 = b[1] * D2R, dl = (b[0] - a[0]) * D2R; return Math.acos(Math.min(1, Math.sin(p1) * Math.sin(p2) + Math.cos(p1) * Math.cos(p2) * Math.cos(dl))); };
  const CONT = { 'North America': ['goblin', 'joker'], 'South America': ['bane', 'venom'], Europe: ['lex', 'magneto'], Asia: ['loki', 'ultron'], Oceania: ['loki', 'ultron'], Africa: ['apoc', 'thanos'] };
  const half = {}; for (const k of Object.keys(V)) half[k] = [];
  for (const [c, o] of Object.entries(CT)) { const pair = CONT[o.cont]; if (!pair) continue;
    const [a, b] = pair, w = c === 'RUS' ? b : gc(o.lab, V[a].seed) <= gc(o.lab, V[b].seed) ? a : b; half[w].push(c); }
  if (half.goblin.includes('USA')) { half.goblin = half.goblin.filter((c) => c !== 'USA'); half.joker.push('USA'); }
  const all = (...ks) => ks.flatMap((k) => half[k]);
  const ev = [
    { t: T.goblin, codes: half.goblin, to: 'goblin', dur: 3.0 }, { t: T.joker1, codes: half.joker, to: 'joker', dur: 1.2 },
    { t: T.pumpkin + 0.3, codes: half.goblin, to: 'joker', dur: 1.3 },
    { t: T.bane, codes: half.bane, to: 'bane', dur: 2.4 }, { t: T.venom, codes: half.venom, to: 'venom', dur: 1.0 }, { t: T.snaps, codes: half.bane, to: 'venom', dur: 1.2 },
    { t: T.lex, codes: half.lex, to: 'lex', dur: 2.2 }, { t: T.magneto, codes: half.magneto, to: 'magneto', dur: 1.3 }, { t: T.metal, codes: half.lex, to: 'magneto', dur: 1.2 },
    { t: T.loki, codes: half.loki, to: 'loki', dur: 2.4 }, { t: T.ultron, codes: half.ultron, to: 'ultron', dur: 1.0 }, { t: T.heat, codes: half.loki, to: 'ultron', dur: 1.4 },
    { t: T.apoc, codes: half.apoc, to: 'apoc', dur: 1.6 }, { t: T.thanos, codes: half.thanos, to: 'thanos', dur: 1.2 }, { t: T.close, codes: half.apoc, to: 'thanos', dur: 1.2 },
    { t: T.done, codes: all('bane', 'venom'), to: 'joker', dur: 1.6, seed: [-80, 9] },
    { t: T.maker, codes: all('loki', 'ultron'), to: 'magneto', dur: 2.0, seed: [65, 50] },
    { t: T.snap + 0.25, codes: Object.keys(CT).filter((c) => CONT[CT[c].cont]), to: 'doom', dur: 2.6 },
  ].sort((a, b) => a.t - b.t);
  function ownerAt(c, t) {
    let o = null, tk = null;
    for (const e of ev) { if (e.t > t) break; if (!e.codes.includes(c)) continue; const k = (t - e.t) / e.dur; if (k < 1) tk = { from: o, to: e.to, k, seed: e.seed || V[e.to].seed, big: e.to === 'doom' }; o = e.to; }
    return { o, tk };
  }

  // ---------------- eliminations / token timing ----------------
  const OUT = { goblin: T.pumpkin + 0.3, bane: T.snaps, lex: T.metal, loki: T.heat, apoc: T.close, venom: T.done, ultron: T.maker, joker: T.snap + 0.2, magneto: T.snap + 0.2, thanos: T.snap + 0.2 };
  const IN = { goblin: T.goblin, joker: T.joker1, bane: T.bane, venom: T.venom, lex: T.lex, magneto: T.magneto, doom: T.latveria, loki: T.loki, ultron: T.ultron, apoc: T.apoc, thanos: T.thanos };
  const WIN = { goblin: 'joker', bane: 'venom', lex: 'magneto', loki: 'ultron', apoc: 'thanos', venom: 'joker', ultron: 'magneto' };

  // ---------------- camera ----------------
  const cam = api.camera([
    { t: 0, lon: -25, lat: 25, globe: 0.5, drift: { pan: [5, 0] } },
    { from: S(1) - 0.4, t: S(1) + 0.9, lon: -89, lat: 45, span: 5200, tilt: 8, ease: 'ref', rho: 1.3, drift: { zoom: 0.8 } },
    { from: S(3) - 0.4, t: S(3) + 0.9, lon: -63, lat: -5, span: 5600, tilt: 8, ease: 'ref', rho: 1.3, drift: { zoom: 0.8 } },
    { from: S(4) - 0.4, t: S(4) + 0.9, lon: 22, lat: 51, span: 4800, tilt: 10, ease: 'ref', rho: 1.3, drift: { zoom: 0.8 } },
    { from: S(5) - 0.1, t: T.latveria + 0.3, lon: 21.5, lat: 45.6, span: 1500, tilt: 22, ease: 'dive', drift: { zoom: 1.5 } },
    { from: S(6) - 0.4, t: S(6) + 0.9, lon: 95, lat: 29, span: 7400, tilt: 8, ease: 'ref', rho: 1.3, drift: { zoom: 0.8 } },
    { from: S(7) - 0.4, t: S(7) + 0.9, lon: 28, lat: 3, span: 7800, tilt: 8, ease: 'ref', rho: 1.3, drift: { zoom: 0.8 } },
    { from: S(8) - 0.4, t: S(8) + 1.0, lon: -78, lat: 10, globe: 0.56, ease: 'ref', rho: 1.2, drift: { pan: [1, 0] } },
    { from: S(9) - 0.4, t: S(9) + 1.0, lon: 75, lat: 45, globe: 0.56, ease: 'ref', rho: 1.2, drift: { pan: [1, 0] } },
    { from: S(10) - 0.4, t: S(10) + 1.0, lon: -10, lat: 28, globe: 0.44, ease: 'ref', rho: 1.2, drift: { pan: [1.2, 0] } },
    { from: S(12) - 0.3, t: T.grabs + 0.4, lon: -40, lat: 40, globe: 0.46, ease: 'soft', path: 'direct', drift: { pan: [1.0, 0] } },
    { from: S(14) - 0.3, t: T.doomsday + 0.6, lon: 15, lat: 25, globe: 0.5, ease: 'soft', path: 'direct', drift: { pan: [4, 0] } },
  ]);

  // ---------------- drawing helpers ----------------
  const ease = (x) => 1 - Math.pow(1 - clamp(x), 3);
  const back = (x) => { x = clamp(x); const c = 1.7; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
  const hsh = (n) => { const v = Math.sin(n * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); };
  function token(ctx, x, y, r, v, o = {}) {
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0); ctx.globalAlpha = o.a ?? 1;
    ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = r * 0.35; ctx.shadowOffsetY = r * 0.1;
    ctx.fillStyle = v.col; ctx.beginPath(); ctx.arc(0, 0, r, 0, 7); ctx.fill(); ctx.shadowColor = 'transparent';
    ctx.beginPath(); ctx.arc(0, 0, r * 0.86, 0, 7); ctx.save(); ctx.clip();
    const g = ctx.createRadialGradient(0, -r * 0.3, r * 0.1, 0, 0, r); g.addColorStop(0, '#2c3038'); g.addColorStop(1, '#0b0c10'); ctx.fillStyle = g; ctx.fillRect(-r, -r, 2 * r, 2 * r);
    if (o.grey) ctx.filter = 'grayscale(1) brightness(0.55)';
    ctx.drawImage(v.im, -r * 0.92, -r * 0.88, r * 1.84, r * 1.84); ctx.filter = 'none';
    if (o.mystery) { ctx.fillStyle = 'rgba(0,0,0,0.92)'; ctx.fillRect(-r, -r, 2 * r, 2 * r); ctx.fillStyle = v.col; ctx.font = `${r * 1.1}px Anton`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('?', 0, r * 0.05); }
    ctx.restore();
    ctx.lineWidth = r * 0.07; ctx.strokeStyle = 'rgba(255,255,255,0.9)'; ctx.beginPath(); ctx.arc(0, 0, r, 0, 7); ctx.stroke();
    if (o.cross) { ctx.strokeStyle = '#ff2e2e'; ctx.lineWidth = r * 0.16; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(-r * 0.6, -r * 0.6); ctx.lineTo(r * 0.6, r * 0.6); ctx.stroke(); }
    ctx.restore();
  }
  function shards(ctx, x, y, r, v, k) {   // token cracks into 6 wedges that fly apart and fade
    for (let i = 0; i < 6; i++) {
      const a0 = i / 6 * Math.PI * 2, a1 = a0 + Math.PI / 3, am = (a0 + a1) / 2, d = k * r * 1.6, rot = (hsh(i) - 0.5) * 3 * k;
      ctx.save(); ctx.globalAlpha = 1 - k; ctx.translate(x + Math.cos(am) * d, y + Math.sin(am) * d + k * k * r); ctx.rotate(rot);
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.arc(0, 0, r, a0, a1); ctx.closePath(); ctx.clip();
      ctx.fillStyle = v.col; ctx.fillRect(-r, -r, 2 * r, 2 * r); ctx.drawImage(v.im, -r * 0.92, -r * 0.88, r * 1.84, r * 1.84); ctx.restore();
    }
  }
  function burst(ctx, x, y, r, k, col = '#fff') {
    if (k <= 0 || k >= 1) return;
    ctx.save(); ctx.globalAlpha = 1 - k; ctx.strokeStyle = col; ctx.lineWidth = r * 0.12 * (1 - k); ctx.beginPath(); ctx.arc(x, y, r * (0.6 + k * 1.8), 0, 7); ctx.stroke();
    for (let i = 0; i < 10; i++) { const a = i / 10 * Math.PI * 2 + 0.3, r0 = r * (0.8 + k * 1.2), r1 = r0 + r * 0.5 * (1 - k);
      ctx.beginPath(); ctx.moveTo(x + Math.cos(a) * r0, y + Math.sin(a) * r0); ctx.lineTo(x + Math.cos(a) * r1, y + Math.sin(a) * r1); ctx.stroke(); }
    ctx.restore();
  }
  const P = (camera, ll) => api.project(camera, ll[0], ll[1]);
  const TR = W * 0.085;   // token radius
  // where a token is drawn (lunges towards its victim just before the kill)
  function tokenPos(camera, k, t) { return P(camera, V[k].seed); }

  // ---------------- battles: small armies march to the front and trade attacks ----------------
  const AR = TR * 0.47;
  const ATK = { goblin: ['pumpkin', '#ff9a1e'], joker: ['card', '#b56bff'], bane: ['rock', '#c98a4a'], venom: ['tendril', '#e8ecf4'],
    lex: ['laser', '#4fb3ff'], magneto: ['arc', '#ff3048'], loki: ['orb', '#3dff8a'], ultron: ['laser', '#ff3030'],
    apoc: ['orb', '#6f8bff'], thanos: ['orb', '#d07bff'] };
  const DUELS = [
    { a: 'goblin', b: 'joker', t0: T.joker1 + 0.5, w: 'joker', tw: T.pumpkin + 0.3 },
    { a: 'bane', b: 'venom', t0: T.venom + 0.4, w: 'venom', tw: T.snaps },
    { a: 'lex', b: 'magneto', t0: T.magneto + 0.4, w: 'magneto', tw: T.metal },
    { a: 'loki', b: 'ultron', t0: T.ultron + 0.4, w: 'ultron', tw: T.heat },
    { a: 'apoc', b: 'thanos', t0: T.thanos + 0.4, w: 'thanos', tw: T.close },
    { a: 'venom', b: 'joker', t0: S(8) + 0.7, w: 'joker', tw: T.done },
    { a: 'ultron', b: 'magneto', t0: S(9) + 0.7, w: 'magneto', tw: T.maker, turn: T.turns },
    { a: 'joker', b: 'thanos', t0: T.team + 0.2, w: 'thanos', tw: T.crushes + 0.25, keep: true },
    { a: 'magneto', b: 'thanos', t0: T.team + 0.2, w: 'thanos', tw: T.crushes + 0.25, keep: true },
  ];
  const LAT = [-2, -1, 0, 1, 2, -1.5, -0.5, 0.5, 1.5], DEP = [0, 1, 0, 1, 0, 2, 2, 2, 2];
  function armyN(k) { return k === 'ultron' ? 9 : 5; }
  function armySlots(A, B, k, side) {   // front positions of side's army (side 0 = A side)
    const dx = B[0] - A[0], dy = B[1] - A[1], L = Math.hypot(dx, dy) || 1, ux = dx / L, uy = dy / L, nx = -uy, ny = ux;
    const fx = (A[0] + B[0]) / 2, fy = (A[1] + B[1]) / 2, sg = side === 0 ? -1 : 1, n = armyN(k), r = k === 'ultron' ? AR * 0.72 : AR;
    const res = [];
    for (let i = 0; i < n; i++) { const dep = AR * 1.25 + DEP[i] * r * 1.75, lat = LAT[i] * r * 2.05;
      res.push([fx + sg * ux * dep + nx * lat, fy + sg * uy * dep + ny * lat, r]); }
    return { res, ux: ux * sg, uy: uy * sg };
  }
  function drawProj(ctx, kind, col, p, q, u, seed) {
    ctx.save();
    if (kind === 'laser') { const h = clamp(u * 1.7), tl = clamp(u * 1.7 - 0.7); const x1 = lerp(p[0], q[0], h), y1 = lerp(p[1], q[1], h), x0 = lerp(p[0], q[0], tl), y0 = lerp(p[1], q[1], tl);
      ctx.lineCap = 'round'; ctx.shadowColor = col; ctx.shadowBlur = AR * 0.6; ctx.strokeStyle = col; ctx.lineWidth = AR * 0.22; ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
      ctx.shadowBlur = 0; ctx.strokeStyle = '#ffffff'; ctx.lineWidth = AR * 0.08; ctx.stroke(); }
    else if (kind === 'arc') { const h = clamp(u * 1.4), tl = clamp(u * 1.4 - 0.55); const dx = q[0] - p[0], dy = q[1] - p[1], L = Math.hypot(dx, dy) || 1, nx = -dy / L, ny = dx / L;
      ctx.shadowColor = col; ctx.shadowBlur = AR * 0.5; ctx.strokeStyle = col; ctx.lineWidth = AR * 0.18; ctx.lineCap = 'round';
      for (const ph of [0, Math.PI]) { ctx.beginPath(); for (let i = 0; i <= 24; i++) { const f = lerp(tl, h, i / 24), w = Math.sin(f * 16 + ph + u * 10) * AR * 0.28;
        const x = p[0] + dx * f + nx * w, y = p[1] + dy * f + ny * w; i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); } ctx.stroke(); } }
    else if (kind === 'tendril') { const h = u < 0.6 ? u / 0.6 : 1 - (u - 0.6) / 0.4 * 0.6; const dx = q[0] - p[0], dy = q[1] - p[1], L = Math.hypot(dx, dy) || 1, nx = -dy / L, ny = dx / L;
      const bend = (hsh(seed) - 0.5) * L * 0.6; ctx.lineCap = 'round';
      const path = () => { ctx.beginPath(); ctx.moveTo(p[0], p[1]); for (let i = 1; i <= 16; i++) { const f = h * i / 16, b = Math.sin(f / Math.max(h, 0.01) * Math.PI) * bend * h;
        ctx.lineTo(p[0] + dx * f + nx * b, p[1] + dy * f + ny * b); } };
      path(); ctx.strokeStyle = '#e8ecf4'; ctx.lineWidth = AR * 0.32; ctx.stroke(); path(); ctx.strokeStyle = '#111318'; ctx.lineWidth = AR * 0.22; ctx.stroke(); }
    else { const x = lerp(p[0], q[0], u), y = lerp(p[1], q[1], u) - Math.sin(u * Math.PI) * AR * (kind === 'pumpkin' || kind === 'rock' ? 2.2 : 0.8);
      ctx.translate(x, y);
      if (kind === 'pumpkin') { const s = AR * 1.5; ctx.rotate(u * 8); ctx.drawImage(PUMP, -s / 2, -s / 2, s, s); }
      else if (kind === 'card') { const s = AR * 0.8; ctx.rotate(u * 14); ctx.fillStyle = '#fbfbf6'; ctx.strokeStyle = '#111'; ctx.lineWidth = s * 0.08; ctx.beginPath(); ctx.roundRect(-s * 0.36, -s * 0.5, s * 0.72, s, s * 0.08); ctx.fill(); ctx.stroke();
        ctx.fillStyle = '#d2102a'; ctx.font = `${s * 0.6}px Anton`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('J', 0, s * 0.03); }
      else if (kind === 'rock') { const s = AR * 0.55; ctx.rotate(u * 6); ctx.fillStyle = col; ctx.strokeStyle = '#2a1a0e'; ctx.lineWidth = s * 0.15; ctx.beginPath();
        for (let i = 0; i < 7; i++) { const a = i / 7 * Math.PI * 2, rr = s * (0.75 + 0.35 * hsh(seed + i)); i ? ctx.lineTo(Math.cos(a) * rr, Math.sin(a) * rr) : ctx.moveTo(Math.cos(a) * rr, Math.sin(a) * rr); } ctx.closePath(); ctx.fill(); ctx.stroke(); }
      else { const s = AR * 0.42; const g = ctx.createRadialGradient(0, 0, 0, 0, 0, s * 1.8); g.addColorStop(0, '#ffffff'); g.addColorStop(0.35, col); g.addColorStop(1, 'rgba(0,0,0,0)');
        ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, 0, s * 1.8, 0, 7); ctx.fill(); } }
    ctx.restore();
  }
  function impact(ctx, q, k, col) {
    if (k <= 0 || k >= 1) return;
    ctx.save(); ctx.globalAlpha = (1 - k) * 0.9; const g = ctx.createRadialGradient(q[0], q[1], 0, q[0], q[1], AR * (0.5 + k)); g.addColorStop(0, '#ffffff'); g.addColorStop(0.4, col); g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(q[0], q[1], AR * (0.5 + k), 0, 7); ctx.fill(); ctx.restore();
    burst(ctx, q[0], q[1], AR * 0.55, k, col);
  }
  function drawDuel(ctx, camera, t, D, di) {
    const ta = D.t0 - 0.9, end = D.tw + 1.6; if (t < ta || t > end) return;
    const A = P(camera, V[D.a].seed), B = P(camera, V[D.b].seed); if (!A[2] || !B[2]) return;
    const sides = [D.a, D.b], pos = [];
    for (let s = 0; s < 2; s++) {
      const k = sides[s], home = s ? B : A, other = s ? A : B, { res, ux, uy } = armySlots(A, B, k, s), lose = k !== D.w, out = [];
      res.forEach((sl, i) => {
        const m = smooth(clamp((t - ta - i * 0.07) / 0.8)); let x = lerp(home[0], sl[0], m), y = lerp(home[1], sl[1], m), a = 1, r = sl[2] * (0.5 + 0.5 * m);
        if (t > D.t0 && t < D.tw) { const push = Math.sin(t * 2.6 + i * 1.3 + di) * AR * 0.22; x -= ux * push; y -= uy * push; }
        if (t >= D.tw && !lose) { const v = smooth(clamp((t - D.tw - 0.15) / 1.0)); x = lerp(x, other[0] + (sl[0] - (s ? A : B)[0]) * 0, v) + (LAT[i] || 0) * AR * 0.9 * v; y = lerp(y, other[1], v) + (DEP[i] || 0) * AR * 0.5 * v; a = 1 - clamp((t - D.tw - 1.05) / 0.45); }
        out.push([x, y, r, a, lose ? D.tw + 0.05 + i * 0.11 : null]);
      });
      pos.push(out);
    }
    // projectiles
    if (t > D.t0 - 0.1 && t < D.tw + 0.5) {
      for (let j = 0; ; j++) {
        const tj = D.t0 + j * 0.2; if (tj > D.tw) break;
        let s = j % 2; if (D.turn && t > D.turn && s === 0) s = 1;
        const shooter = sides[s], [kind, col] = ATK[shooter] || ['orb', '#fff'], dur = kind === 'laser' ? 0.26 : kind === 'pumpkin' ? 0.55 : kind === 'tendril' ? 0.45 : 0.4;
        if (t < tj || t > tj + dur + 0.3) continue;
        const fa = pos[s], fb = pos[1 - s], i0 = Math.floor(hsh(j * 3.1 + di) * fa.length), i1 = Math.floor(hsh(j * 7.7 + di) * fb.length);
        const p = fa[i0], q = fb[i1]; if (p[4] && tj > p[4]) continue;
        const u = (t - tj) / dur; ctx.save(); ctx.globalAlpha = Math.min(p[3], 1);
        if (u < 1) drawProj(ctx, kind, col, p, q, u, j + di * 50); else if (kind !== 'tendril') impact(ctx, q, (u - 1) * dur / 0.3, col);
        ctx.restore();
      }
    }
    // army tokens (front rows first so the nearer ones overlap)
    for (let s = 0; s < 2; s++) {
      const v = V[sides[s]];
      pos[s].forEach(([x, y, r, a, die], i) => {
        if (a <= 0) return;
        if (die != null && t > die) { if (!(D.keep && false)) { const kk = (t - die) / 0.7; if (kk < 1) { shards(ctx, x, y, r, v, kk); burst(ctx, x, y, r, kk, ATK[D.w][1]); } } return; }
        const shake = die != null && t > D.tw - 0.5 ? Math.sin(t * 60 + i) * r * 0.12 : 0;
        token(ctx, x + shake, y + Math.sin(t * 5 + i * 1.7) * r * 0.06, r, v, { a });
      });
    }
  }
  function drawBattles(ctx, camera, t) { DUELS.forEach((D, i) => drawDuel(ctx, camera, t, D, i)); }

  // ---------------- captions: Anton, villain names in their colours ----------------
  const NAMECOL = { joker: V.joker.col, 'green': V.goblin.col, goblin: V.goblin.col, bane: '#ff6b9b', venom: '#c9ced8', lex: '#58a6ff', luthors: '#58a6ff', luthor: '#58a6ff', magneto: '#ff4b5c', doom: '#3fd07c', doctor: '#3fd07c', loki: V.loki.col, lokis: V.loki.col,
    ultron: '#c8d0d8', ultrons: '#c8d0d8', apocalypse: '#7d90ff', thanos: V.thanos.col, latveria: '#3fd07c', doomsday: '#3fd07c', gauntlet: '#ffd23a', infinity: '#ffd23a' };
  function captionsDraw(ctx, t) {
    const c = caps.find((k) => t >= k.t0 && t < k.t1); if (!c) return;
    const fs = H * 0.034, a = clamp((t - c.t0) / 0.08), pop = 1 + 0.08 * (1 - clamp((t - c.t0) / 0.15));
    const toks = c.text.toUpperCase().split(' ');
    ctx.save(); ctx.globalAlpha = a; ctx.translate(W / 2, H * 0.74); ctx.scale(pop, pop); ctx.font = `${fs}px Anton`; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    const sp = fs * 0.28, ws = toks.map((w) => ctx.measureText(w).width), tot = ws.reduce((s, w) => s + w, 0) + sp * (toks.length - 1);
    let x = -tot / 2;
    toks.forEach((w, i) => { const key = norm(w), col = NAMECOL[key] || '#ffffff';
      ctx.lineWidth = fs * 0.16; ctx.strokeStyle = '#000'; ctx.strokeText(w, x, 0); ctx.fillStyle = col; ctx.fillText(w, x, 0); x += ws[i] + sp; });
    ctx.restore();
  }

  // ---------------- sound ----------------
  const sfx = [{ t: 0.4, s: 'whoosh_soft', g: -15 }];
  for (const k of Object.keys(IN)) sfx.push({ t: IN[k], s: 'pop_soft', g: -15 });
  for (const k of Object.keys(OUT)) if (k !== 'joker' && k !== 'magneto' && k !== 'thanos') sfx.push({ t: OUT[k], s: 'boom_soft', g: -14 });
  for (const i of [1, 3, 4, 6, 7, 8, 9, 10]) sfx.push({ t: S(i) - 0.4, s: 'whoosh_light', g: -15 });
  sfx.push({ t: T.snap + 0.2, s: 'impact', g: -11 }, { t: T.grabs, s: 'whoosh_light', g: -13 }, { t: T.latveria - 0.2, s: 'whoosh_soft', g: -14 });

  for (const D of [T.joker1 + 0.5, T.venom + 0.4, T.magneto + 0.4, T.ultron + 0.4, T.thanos + 0.4, S(8) + 0.7, S(9) + 0.7, T.team + 0.2]) sfx.push({ t: D - 0.3, s: 'whoosh_light', g: -18 });
  const CODES = Object.keys(CT).filter((c) => CONT[CT[c].cont]);
  return {
    duration: END, camera: cam, sfx, T,
    update(t, st) {
      st.params.baseBorder = 0.35;
      for (const c of CODES) {
        try { api.id(c); } catch (e) { continue; }
        const { o, tk } = ownerAt(c, t);
        if (!o && !tk) continue;
        if (tk) {
          st.fill(c, tk.from ? V[tk.from].col : '#000000', tk.from ? 0.82 : 0);
          st.grow(c, { seed: tk.seed, radius: (tk.big ? 21000 : 7000) * smooth(tk.k), noise: 220, color: V[tk.to].col, alpha: 0.82, freq: 0.5, feather: 60 });
        } else st.fill(c, V[o].col, 0.82);
        st.border(c, 0.8);
      }
    },
    drawWorld(t, ctx, camera) {
      // Loki's fake armies + Ultron's drones
      if (t > T.fakeA - 0.2 && t < T.heat + 0.5) {
        const p = P(camera, V.loki.seed); const fade = t > T.heat ? 1 - clamp((t - T.heat) / 0.4) : clamp((t - T.fakeA + 0.2) / 0.4);
        if (p[2]) for (let i = 0; i < 7; i++) { const a = i / 7 * Math.PI * 2 + t * 0.4, d = TR * (2.0 + 0.4 * Math.sin(t * 3 + i));
          token(ctx, p[0] + Math.cos(a) * d, p[1] + Math.sin(a) * d * 0.8, TR * 0.45, V.loki, { a: fade * (0.35 + 0.25 * Math.sin(t * 9 + i)) }); }
      }
      if (t > T.control - 0.3 && t < T.maker + 0.6) {   // drones swarm Ultron, then dive into him
        const q = P(camera, V.ultron.seed), m = P(camera, V.magneto.seed), dive = smooth(clamp((t - T.turns) / (T.maker - T.turns)));
        if (q[2]) for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2 + t * 1.5, d = TR * 1.9 * (1 - dive) + TR * 0.2;
          const x = q[0] + Math.cos(a) * d, y = q[1] + Math.sin(a) * d * 0.8, s = TR * 0.22;
          ctx.save(); ctx.globalAlpha = 1 - clamp((t - T.maker) / 0.4); ctx.fillStyle = '#5d646c'; ctx.strokeStyle = '#000'; ctx.lineWidth = s * 0.2;
          ctx.beginPath(); ctx.arc(x, y, s, 0, 7); ctx.fill(); ctx.stroke(); ctx.fillStyle = t > T.turns ? '#ff4b5c' : '#ff2020'; ctx.beginPath(); ctx.arc(x, y, s * 0.4, 0, 7); ctx.fill(); ctx.restore(); }
        if (t > T.control && t < T.turns + 0.4 && m[2] && q[2]) { ctx.save(); ctx.strokeStyle = 'rgba(255,90,110,0.8)'; ctx.lineWidth = W * 0.004; ctx.setLineDash([W * 0.012, W * 0.008]); ctx.lineDashOffset = -t * W * 0.05;
          ctx.beginPath(); ctx.moveTo(m[0], m[1]); ctx.quadraticCurveTo((m[0] + q[0]) / 2, Math.min(m[1], q[1]) - H * 0.08, q[0], q[1]); ctx.stroke(); ctx.restore(); }
      }
      // pumpkin bombs: Joker hands them over, they blow up on the Goblin
      if (t > T.fake && t < T.pumpkin + 0.9) {
        const a = P(camera, V.joker.seed), b = P(camera, V.goblin.seed);
        for (let i = 0; i < 3; i++) { const t0 = T.fake + 0.25 + i * 0.35, u = clamp((t - t0) / (T.pumpkin + 0.25 - t0));
          if (u <= 0) continue;
          if (u < 1) { const x = lerp(a[0], b[0], u) + (i - 1) * TR * 0.5, y = lerp(a[1], b[1], u) - Math.sin(u * Math.PI) * H * 0.06, s = TR * 0.8;
            ctx.save(); ctx.translate(x, y); ctx.rotate(u * 6); ctx.drawImage(PUMP, -s / 2, -s / 2, s, s); ctx.restore(); }
          else burst(ctx, b[0] + (i - 1) * TR * 0.5, b[1], TR * 0.8, (t - T.pumpkin - 0.25) / 0.6, '#ffb030'); }
      }
      // speaker blasting at Venom
      if (t > T.speaker - 0.2 && t < T.done + 0.4) {
        const a = P(camera, V.joker.seed), b = P(camera, V.venom.seed), x = a[0] + TR * 1.3, y = a[1] + TR * 0.2, s = TR * 0.9;
        ctx.save(); ctx.globalAlpha = clamp((t - T.speaker + 0.2) / 0.2) * (1 - clamp((t - T.done) / 0.4));
        ctx.fillStyle = '#7a3fbf'; ctx.strokeStyle = '#000'; ctx.lineWidth = s * 0.06; ctx.beginPath(); ctx.roundRect(x - s * 0.4, y - s * 0.6, s * 0.8, s * 1.2, s * 0.08); ctx.fill(); ctx.stroke();
        ctx.fillStyle = '#1b1b1b'; for (const [cy, rr] of [[-0.28, 0.17], [0.18, 0.26]]) { ctx.beginPath(); ctx.arc(x, y + cy * s, rr * s, 0, 7); ctx.fill(); ctx.strokeStyle = '#9ad13c'; ctx.stroke(); }
        const ang = Math.atan2(b[1] - y, b[0] - x);
        for (let i = 0; i < 4; i++) { const ph = ((t * 2.2 + i / 4) % 1); ctx.strokeStyle = `rgba(160,255,90,${(1 - ph) * 0.9})`; ctx.lineWidth = s * 0.07;
          ctx.beginPath(); ctx.arc(x, y, s * (0.6 + ph * 3.2), ang - 0.45, ang + 0.45); ctx.stroke(); }
        ctx.restore();
      }
      drawBattles(ctx, camera, t);
      // tokens
      for (const k of Object.keys(V)) {
        const t0 = IN[k]; if (t < t0) continue;
        const [x, y, vis] = tokenPos(camera, k, t); if (!vis) continue;
        const out = OUT[k], pop = back((t - t0) / 0.45);
        let r = TR * pop * (k === 'doom' && t < T.grabs ? 0.85 : 1);
        if (k === 'doom' && t > T.grabs - 0.6 && t < T.doom + 0.6) {   // Doom swoops from Latveria to Joker's wrist
          const j = P(camera, V.joker.seed), u = smooth(clamp((t - T.grabs + 0.6) / 0.9)); const xx = lerp(x, j[0] + TR * 1.4, u), yy = lerp(y, j[1] - TR * 0.4, u);
          token(ctx, xx, yy, r, V.doom); continue;
        }
        if (k === 'doom' && t >= T.doom + 0.6) { const j = P(camera, V.joker.seed); token(ctx, j[0] + TR * 1.4, j[1] - TR * 0.4, r * (1 + 0.25 * smooth(clamp((t - T.snap) / 0.5))), V.doom); continue; }
        const shake = (k === 'joker' || k === 'magneto') && t > T.crushes && t < T.crushes + 0.8 ? Math.sin(t * 70) * TR * 0.12 : 0;
        if (out && t > out) { const kk = (t - out) / 0.8; if (kk < 1) { shards(ctx, x, y, r, V[k], kk); burst(ctx, x, y, r, kk); } continue; }
        token(ctx, x + shake, y, r, V[k], { a: clamp((y - H * 0.2) / (H * 0.08)) });
      }
      // Latveria label under Doom while he watches
      if (t > T.latveria - 0.2 && t < S(6) + 0.2) { const p = P(camera, V.doom.seed); if (p[2]) { const fs = W * 0.06, a2 = clamp((t - T.latveria + 0.2) / 0.3) * (1 - clamp((t - S(6)) / 0.2));
        ctx.save(); ctx.globalAlpha = a2; ctx.font = `${fs}px Bebas`; ctx.textAlign = 'center'; ctx.letterSpacing = `${fs * 0.12}px`; ctx.lineWidth = fs * 0.14; ctx.strokeStyle = '#000'; ctx.lineJoin = 'round';
        ctx.strokeText('LATVERIA', p[0], p[1] + TR * 1.6); ctx.fillStyle = '#3fd07c'; ctx.fillText('LATVERIA', p[0], p[1] + TR * 1.6); ctx.restore(); } }
      // the Infinity Gauntlet: Thanos -> Joker -> Doom
      if (t > T.gauntlet - 0.2 && t < T.snap + 0.6) {
        const th = P(camera, V.thanos.seed), j = P(camera, V.joker.seed), dm = [j[0] + TR * 1.4, j[1] - TR * 0.4];
        let x = th[0] + TR * 0.9, y = th[1] - TR * 0.9;
        const u = smooth(clamp((t - T.flies) / (T.catches - T.flies)));
        x = lerp(x, j[0] + TR * 0.7, u); y = lerp(y, j[1] - TR * 0.9, u) - Math.sin(u * Math.PI) * H * 0.12;
        const v2 = smooth(clamp((t - T.doom) / 0.6)); x = lerp(x, dm[0] + TR * 0.6, v2); y = lerp(y, dm[1] - TR * 1.0, v2);
        const s = TR * 1.15 * (1 + 0.15 * Math.sin(t * 6));
        ctx.save(); ctx.shadowColor = '#ffd23a'; ctx.shadowBlur = s * 0.6; ctx.translate(x, y); ctx.rotate(-0.2 + u * 6.28); ctx.drawImage(GAUNT, -s / 2, -s / 2, s, s); ctx.restore();
      }
      // reactions above tokens
      for (const r of RT) { const key = { Joker: 'joker', Joker2: 'joker', Venom: 'venom', 'Lex Luthor': 'lex', Loki: 'loki', Doom: 'doom' }[r.country]; if (!key) continue;
        if (t < r.t0 || t > r.t1 + 0.6) continue;
        let p = tokenPos(camera, key, t); if (key === 'doom') { const j = P(camera, V.joker.seed); p = [j[0] + TR * 1.4, j[1] - TR * 0.4, j[2]]; }
        if (key === 'lex' || key === 'loki') { const q = P(camera, V[key].seed); p = [q[0], q[1], q[2]]; }
        if (p[2]) drawSpeech(ctx, r.text, p[0], p[1] - TR * 1.05, TR * 1.4, t - r.t0, r.t1 + 0.6 - t, W); }
    },
    drawHud(t, ctx) {
      // snap flash
      if (t > T.snap && t < T.snap + 0.9) { ctx.save(); ctx.globalAlpha = Math.pow(1 - (t - T.snap) / 0.9, 2) * 0.9; ctx.fillStyle = '#fff6d0'; ctx.fillRect(0, 0, W, H); ctx.restore(); }
      // roster bar
      const keys = ['goblin', 'joker', 'bane', 'venom', 'lex', 'magneto', 'loki', 'ultron', 'apoc', 'thanos', 'doom'], r = W * 0.036, gap = W * 0.084, y0 = H * lerp(0.24, 0.205, smooth(clamp((t - E(0) - 0.1) / 0.5)));
      const ra = clamp((t - 0.6) / 0.4) * (1 - clamp((t - T.snap - 1.2) / 0.5));
      if (ra > 0) keys.forEach((k, i) => { const x = W / 2 + (i - (keys.length - 1) / 2) * gap; const out = OUT[k] && t > OUT[k];
        token(ctx, x, y0, r, V[k], { a: ra, grey: out, cross: out, mystery: k === 'doom' && t < T.latveria }); });
      // headline: kicker + "EVERY SUPERVILLAIN / WENT TO WAR" slam-in with shine
      if (t < E(0) + 0.35) {
        const a = t > E(0) ? 1 - clamp((t - E(0)) / 0.35) : 1;
        const slam = (d) => { const u = clamp((t - d) / 0.28); return { a: clamp(u * 2) * a, s: 1 + 0.9 * Math.pow(1 - u, 3) }; };
        const shine = (fs, txt, x0) => { const u = ((t - 0.9) % 2.2) / 0.7; if (u < 0 || u > 1) return; const w = ctx.measureText(txt).width;
          const sx = -w / 2 - fs + u * (w + 2 * fs); const g = ctx.createLinearGradient(sx - fs * 0.5, 0, sx + fs * 0.5, 0);
          g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(0.5, 'rgba(255,255,255,0.85)'); g.addColorStop(1, 'rgba(255,255,255,0)');
          ctx.save(); ctx.globalCompositeOperation = 'source-atop'; ctx.fillStyle = g; ctx.fillText(txt, 0, 0); ctx.restore(); };
        ctx.save(); ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
        // LAST VILLAIN
        { const k = slam(0.3), fs = W * 0.1; ctx.save(); ctx.globalAlpha = k.a; ctx.translate(W / 2, H * 0.085); ctx.scale(k.s, k.s); ctx.font = `${fs}px Anton`; ctx.letterSpacing = `${fs * 0.03}px`;
          ctx.lineWidth = fs * 0.16; ctx.strokeStyle = '#08060c'; ctx.strokeText('EVERY SUPERVILLAIN', 0, 0);
          const g = ctx.createLinearGradient(0, -fs / 2, 0, fs / 2); g.addColorStop(0, '#ffffff'); g.addColorStop(0.55, '#e6e9f0'); g.addColorStop(1, '#9aa3b5');
          ctx.fillStyle = g; ctx.fillText('EVERY SUPERVILLAIN', 0, 0); shine(fs, 'EVERY SUPERVILLAIN'); ctx.restore(); }
        // STANDING (fiery)
        { const k = slam(0.55), fs = W * 0.13; ctx.save(); ctx.globalAlpha = k.a; ctx.translate(W / 2, H * 0.155); ctx.scale(k.s, k.s); ctx.font = `${fs}px Anton`; ctx.letterSpacing = `${fs * 0.05}px`;
          ctx.lineWidth = fs * 0.15; ctx.strokeStyle = '#08060c'; ctx.shadowColor = 'rgba(255,60,30,0.85)'; ctx.shadowBlur = fs * 0.35; ctx.strokeText('WENT TO WAR', 0, 0); ctx.shadowColor = 'transparent';
          const g = ctx.createLinearGradient(0, -fs / 2, 0, fs / 2); g.addColorStop(0, '#ffe76a'); g.addColorStop(0.5, '#ff8a1e'); g.addColorStop(1, '#e0122e');
          ctx.fillStyle = g; ctx.fillText('WENT TO WAR', 0, 0); shine(fs, 'WENT TO WAR'); ctx.restore(); }
        ctx.restore(); }
      // finale title
      if (t > T.doomsday) { const a = clamp((t - T.doomsday) / 0.3), fs = W * 0.16, sc = 1 + 0.3 * (1 - ease((t - T.doomsday) / 0.5));
        ctx.save(); ctx.globalAlpha = a; ctx.translate(W / 2, H * 0.14); ctx.scale(sc, sc); ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
        ctx.save(); ctx.font = `${fs * 0.32}px Bebas`; ctx.letterSpacing = `${fs * 0.08}px`; ctx.lineWidth = fs * 0.05; ctx.strokeStyle = '#000'; ctx.strokeText('WELCOME TO', 0, -fs * 0.68); ctx.fillStyle = '#ffffff'; ctx.fillText('WELCOME TO', 0, -fs * 0.68); ctx.restore();
        ctx.font = `${fs}px Anton`; ctx.lineWidth = fs * 0.12; ctx.strokeStyle = '#000'; ctx.strokeText('DOOMSDAY', 0, 0);
        const g = ctx.createLinearGradient(0, -fs / 2, 0, fs / 2); g.addColorStop(0, '#9dffbf'); g.addColorStop(1, '#13a050'); ctx.fillStyle = g; ctx.shadowColor = '#2dff8a'; ctx.shadowBlur = fs * 0.4; ctx.fillText('DOOMSDAY', 0, 0); ctx.restore(); }
      captionsDraw(ctx, t);
    },
  };
}

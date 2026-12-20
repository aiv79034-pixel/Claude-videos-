// GERMANYHAND - countryball dialogue in the "vivid" style of reference v4 (own script, own palette).
// Shot-based: hard cut per speaker, each shot opens with a quick zoom-out settle (x1.13 -> 1 in 0.28 s, expo),
// shouted words pump in 4.5 %, gunfire shakes horizontally, shouting shakes vertically, map-only shots show captures.
export async function build(api) {
  const { S2 } = api; const { clamp, lerp } = S2;
  const W = api.W, H = api.H, PR = '/projects/germanyhand/';
  const ff = new FontFace('Poppins', 'url(/assets/fonts/Poppins-SemiBold.ttf)', { weight: '600' }); await ff.load(); document.fonts.add(ff);
  const WORLD = await (await fetch(PR + 'world.json')).json();
  const DLG = await (await fetch(PR + 'audio/dlgfx.json')).json();
  const LINES = (await (await fetch(PR + 'lines.json')).json()).lines;
  const FL = {}; for (const c of ['de', 'pl', 'fr', 'us', 'ru', 'it', 'gb']) FL[c] = await api.image(`/assets/flags/${c}.png`);
  const PROP = { rifle_ak: await api.image('/assets/props/cb/rifle_ak.png') };
  const { makeKit4 } = await import('/engine/web/cball4.js');
  const K = makeKit4({ W, H, FL, PROP });
  const expo = (u) => (u <= 0 ? 0 : u >= 1 ? 1 : 1 - Math.pow(2, -10 * u));

  // ---------------- cast ----------------
  const C = {   // flag, map focus (lon,lat), view width km, text colour
    de: { f: 'de', ll: [10.4, 51.0], w: 850, col: '#ff2b2b', hand: '#dd1d1d' },
    pl: { f: 'pl', ll: [19.3, 52.0], w: 850, col: '#ff3d63', hand: '#e8243c' },
    fr: { f: 'fr', ll: [2.4, 46.7], w: 1040, col: '#3563ff', hand: '#1f3f9c' },
    us: { f: 'us', ll: [-98, 39.5], w: 4000, col: '#ff2b2b', hand: '#c8102e' },
    ru: { f: 'ru', ll: [38, 55.5], w: 2100, col: '#2f6bff', hand: '#d52b1e' },
    it: { f: 'it', ll: [12.6, 42.9], w: 1000, col: '#22c55e', hand: '#0f8a3c' },
    uk: { f: 'gb', ll: [-1.6, 52.7], w: 810, col: '#3b82f6', hand: '#1f2f7a' },
  };
  // expression + gaze per line (speaker)
  const EX = { l00: ['open', 0.5], l01: ['open', -0.5], l02: ['happy', 0.5], l03: ['happy', -0.5], l04: ['meh', -0.5], l05: ['happy', 0.5], l06: ['tall', 0.3],
    l07: ['open', -0.5], l08: ['open', -0.7], l09: ['tall', -0.5], l10: ['tall', -0.3], l11: ['angry', 0.5], l12: ['open', -0.5], l13: ['meh', 0.5], l14: ['angry', 0.5],
    l15: ['angry', -0.5], l16: ['sad', -0.4], l17: ['meh', -0.5], l18: ['angry', -0.5], l19: ['angry', 0.5], l20: ['tall', -0.3], l21: ['angry', 0.5], l22: ['meh', -0.5],
    l23: ['open', -0.4], l24: ['open', -0.6], l25: ['open', -0.4], l26: ['angry', -0.5], l27: ['angry', 0.5], l28: ['sad', -0.3] };
  // ---------------- sequence (cuts) ----------------
  const MAPS = {
    fra: { ll: [4.6, 48.3], w: 1050, dur: 1.15, victim: 'FRA', poly: [[3.2, 50.4], [8.6, 49.2], [7.8, 47.4], [6.9, 46.4], [4.6, 46.6], [3.0, 47.6], [2.9, 49.4]], from: [8.3, 48.6], col: '#ff9a1f' },
    ukr: { ll: [29, 51.0], w: 2300, dur: 1.6, victim: 'UKR', poly: [[23.5, 52.4], [41, 53.5], [41, 49.6], [36, 49.9], [30.5, 50.1], [24.5, 50.6]], from: [29, 53.2], col: '#d62839' },
    uk: { ll: [0.2, 51.5], w: 640, dur: 1.1, victim: 'GBR', poly: [[-0.9, 51.75], [1.8, 51.6], [1.6, 50.8], [0.6, 50.6], [-0.9, 50.65]], from: [1.5, 51.2], col: '#ff9a1f' },
    wide: { ll: [24, 52.5], w: 3400, dur: 0.85 },
  };
  const ORDER = ['l00', 'l01', 'l02', 'l03', 'l04', 'l05', 'l06', 'l07', 'l08', 'l09', 'l10', 'M:fra', 'l11', 'l12', 'l13', 'l14', 'l15', 'M:ukr', 'l16', 'l17', 'l18', 'l19', 'l20', 'M:uk',
    'l21', 'l22', 'l23', 'l24', 'M:wide', 'l25', 'l26', 'l27', 'l28'];
  const LN = {}; for (const l of LINES) LN[l.id] = l;
  const SH = []; let t = 0.05;
  for (const id of ORDER) {
    if (id.startsWith('M:')) { const m = MAPS[id.slice(2)]; SH.push({ t0: t, t1: t + m.dur, map: id.slice(2) }); t += m.dur; continue; }
    const l = LN[id], d = DLG[id].dur, gun = id === 'l10' || id === 'l20';
    const extra = gun ? 0.5 : 0; const prev = SH[SH.length - 1];
    const sh = { t0: t, t1: t + d + extra + 0.07, id, who: l.who, text: l.text, v0: t + (id === 'l20' ? 0 : 0), d, gun };
    if (prev && prev.who === l.who && !prev.map) sh.same = true;   // same speaker continues: no new open-zoom
    SH.push(sh); t = sh.t1;
  }
  const END = t + 0.6;
  const VO = SH.filter((s) => s.id).map((s) => ({ id: s.id, t: s.v0 }));
  // gun bursts: 4 shots, 0.15 s apart
  const SHOTS = []; for (const s of SH) if (s.gun) { const b = s.v0 + 0.5; for (let i = 0; i < 5; i++) SHOTS.push(b + i * 0.167); }

  // ---------------- palette (our own) ----------------
  const PAL = { DEU: '#ff9a1f', POL: '#ff3d63', FRA: '#2ec4b6', GBR: '#2f4fd6', IRL: '#38b000', ESP: '#ffd23f', PRT: '#06d6a0', ITA: '#3ddc5a', NLD: '#157a3a', BEL: '#b5172f',
    LUX: '#ffd23f', DNK: '#ffc145', NOR: '#a01828', SWE: '#1e66d8', FIN: '#3943b7', CHE: '#ff3344', AUT: '#127a3a', CZE: '#a6d93b', SVK: '#7d3fbf', HUN: '#e0662b',
    SVN: '#4ade80', HRV: '#2a8ad8', BIH: '#ffb703', SRB: '#9b1b30', MNE: '#6a4c93', ALB: '#c1121f', MKD: '#f4a261', GRC: '#4cc9f0', BGR: '#2bb673', ROU: '#ff7f11',
    MDA: '#f15bb5', UKR: '#18c7a8', BLR: '#2d6a4f', RUS: '#d62839', LTU: '#ffbe0b', LVA: '#8338ec', EST: '#3a86ff', TUR: '#e63946', ISL: '#90e0ef',
    USA: '#ffd23f', CAN: '#e63946', MEX: '#3ddc5a', CUB: '#ff7f11', GTM: '#2ec4b6', MAR: '#e9c46a', DZA: '#f4a261', TUN: '#ff3344', LBY: '#2a9d8f', EGY: '#e9c46a',
    KAZ: '#00b4d8', GEO: '#ff5d8f', ARM: '#f77f00', AZE: '#2a9d8f', SYR: '#8ac926', IRQ: '#ffca3a', IRN: '#43aa8b', SAU: '#90be6d' };
  const others = ['#f94144', '#f3722c', '#f8961e', '#f9c74f', '#90be6d', '#43aa8b', '#577590', '#9d4edd', '#ff70a6', '#70d6ff'];
  const shapes = Object.entries(WORLD).map(([code, v], i) => ({ code, rings: v.rings, col: PAL[code] || others[i % others.length] }));
  const COL = {}; for (const s of shapes) COL[s.code] = s.col;
  const colourOf = (code) => COL[code];

  // ---------------- camera ----------------
  const R = 6378.137, D2R = Math.PI / 180, M = (lon, lat) => [R * lon * D2R, -R * Math.log(Math.tan(Math.PI / 4 + lat * D2R / 2))];
  const shotAt = (t) => { let s = SH[0]; for (const x of SH) if (t >= x.t0) s = x; return s; };
  const shout = (s) => /[A-Z]{3,}|!!|\?!/.test(s.text || '');
  function cam(t) {
    const s = shotAt(t), u = t - s.t0;
    const ll = s.map ? MAPS[s.map].ll : C[s.who].ll, w = s.map ? MAPS[s.map].w : C[s.who].w;
    let z = 1;
    if (!s.map && !s.same) z *= s.who === 'ru' && s.id === 'l15' ? lerp(0.55, 1, expo(u / 0.6)) : 1 + 0.13 * (1 - expo(u / 0.28));
    if (!s.map && shout(s)) z *= 1 + 0.045 * expo((u - 0.05) / 0.14);
    let sx = 0, sy = 0; const fr = Math.floor(t * 30);
    for (const ts of SHOTS) if (t > ts && t < ts + 0.13) { sx = (fr % 2 ? 1 : -1) * W * 0.022; sy = (fr % 3 - 1) * W * 0.01; }
    if ((s.id === 'l14' || s.id === 'l21') && u > 0.1 && u < s.d) sy = (fr % 2 ? 1 : -1) * W * 0.016;
    if (!s.map) sx += u * W * 0.02;
    const [x, y] = M(ll[0], ll[1]); return { x, y, s: W / w * z, sx, sy: sy, z };
  }

  // ---------------- words ----------------
  function wordAt(s, t) {
    const words = s.text.split(' '), tot = words.reduce((a, w) => a + w.length + 1.5, 0); let acc = 0;
    if (t < s.v0) return null;
    for (const w of words) { const a = s.v0 + (acc / tot) * s.d; acc += w.length + 1.5; const b = s.v0 + (acc / tot) * s.d; if (t < b || w === words[words.length - 1]) return { w, a }; }
    return null;
  }

  // ---------------- sound ----------------
  const sfx = []; for (const ts of SHOTS) sfx.push({ t: ts, s: 'gunshot', g: -9 });
  for (const s of SH) if (s.map) sfx.push({ t: s.t0 + 0.12, s: 'whoosh_light', g: -17 });

  return {
    duration: END, camera: api.camera([{ t: 0, lon: 10, lat: 50, globe: 0.5 }]), sfx, T: { VO, SH: SH.map((s) => ({ t0: s.t0, t1: s.t1, id: s.id, map: s.map })) },
    update(t, st) { st.scene = false; },
    drawWorld(t, ctx) {
      const c = cam(t), s = shotAt(t);
      const P = K.map(ctx, shapes, colourOf, c, t);
      // captures persist after their map shot
      for (const [k, m] of Object.entries(MAPS)) { if (!m.poly) continue; const ms = SH.find((x) => x.map === k); if (t < ms.t0) continue;
        const kk = expo((t - ms.t0 - 0.15) / 0.55); const poly = m.poly.map((ll) => P(M(ll[0], ll[1])));
        K.capture(ctx, WORLD[m.victim].rings, poly, m.col, kk, P(M(m.from[0], m.from[1])), P); }
      if (s.map) return;
      const ch = C[s.who], u = t - s.t0, [mode, look] = EX[s.id];
      const talk = t > s.v0 && t < s.v0 + s.d ? Math.abs(Math.sin((t - s.v0) * 14)) : 0;
      // flicker flash: 2 frames on / 3 off per shot, jittered; recoil + ball jitter
      let shot = 0, seed = 0; if (s.gun) for (const [n, ts] of SHOTS.entries()) if (t >= ts && t < ts + 0.1) { shot = 1; seed = n + 1; }
      const r = W * 0.325 * c.z * (s.same ? 1 : 1 + 0.1 * Math.exp(-u * 10) * Math.cos(u * 16));
      // the hand: gestures while talking; drifts off trembling on "my arm"; holds the rifle
      let hand = null, swing = 1, gunOn = false;
      if (talk > 0) hand = [-0.74 + 0.04 * Math.sin(t * 9), 0.42 - 0.08 * talk];
      if (s.id === 'l08') { const k = Math.min(1, Math.max(0, (t - s.v0 - 0.4) / 1.4)); hand = [-0.74 - 0.45 * k + 0.05 * Math.sin(t * 47), 0.42 - 0.75 * k + 0.04 * Math.cos(t * 39)]; }
      if (s.gun) { const ug = t - s.v0; if (ug > 0.25) { gunOn = true; swing = Math.min(1, (ug - 0.25) / 0.4); hand = [-0.5 - 0.04 * shot, 0.64]; } }
      let stretch = 0.02 * Math.sin(t * 4.2);
      if (talk > 0) stretch += 0.1 * Math.abs(Math.sin((t - s.v0) * Math.PI / 0.22));
      if (!s.same) stretch += 0.13 * Math.exp(-u * 8) * Math.cos(u * 21);
      if (s.id === 'l06' || s.id === 'l12') stretch -= 0.22 * Math.min(1, u / 0.06) * (1 - Math.min(1, Math.max(0, (u - 0.5) / 0.25)));
      if (s.gun) { const ug = t - s.v0; stretch = ug < 0.3 ? -0.3 * Math.min(1, ug / 0.05) : 0.12 * (1 - Math.min(1, (ug - 0.3) / 0.25)) - 0.05 * shot; }
      K.ball(ctx, { x: W / 2 + c.sx + (shot ? (seed % 2 ? 1 : -1) * W * 0.014 : 0), y: H * 0.505 + c.sy, r, f: ch.f, eyes: mode, look: s.id === 'l08' && t > s.v0 + 0.4 ? -0.9 : look, hand, handCol: ch.hand, gun: gunOn ? 'rifle_ak' : null, swing, shot, seed, stretch });
      // UK + France together on the final threat (as a pair)
    },
    drawHud(t, ctx) {
      const s = shotAt(t);
      if (s.id) { const wd = wordAt(s, t); if (wd) K.word(ctx, s.id === 'l10' || s.id === 'l20' ? wd.w.toUpperCase() : wd.w, W / 2, H * 0.745, C[s.who].col, t - wd.a); }
      if (t > END - 2.2) { const a = clamp((t - END + 2.2) / 0.3), fs = W * 0.085; ctx.save(); ctx.globalAlpha = a; ctx.font = `600 ${fs}px Poppins`; ctx.textAlign = 'center';
        ctx.lineWidth = fs * 0.14; ctx.strokeStyle = '#000'; ctx.lineJoin = 'round'; ctx.strokeText('TO BE CONTINUED...', W / 2, H * 0.12); ctx.fillStyle = '#fff'; ctx.fillText('TO BE CONTINUED...', W / 2, H * 0.12); ctx.restore(); }
    },
  };
}

// UCLMAP - "Only nine teams still own Europe": clubs take the land of the clubs they beat. Look = engine/web/turf.js (measured on the user's reference).
import { makeTurf } from '/engine/web/turf.js';
export async function build(api) {
  const { W, H } = api, PR = '/projects/uclmap/', get = async (f) => (await fetch(PR + f)).json(), D = await get('ucl.json'), caps = await get('captions.json'), NAMES = Object.keys(D.lands);
  const IM = { logo: {}, ball: [] }; for (const k of NAMES) IM.logo[k] = await api.image('/assets/logos/ucl/' + encodeURIComponent(D.lands[k].n.replace(/ /g, '_')) + '.png'); for (let i = 0; i < 24; i++) IM.ball.push(await api.image(`/assets/props/uclmap/ball_${String(i).padStart(2, '0')}.png`)); IM.night = await api.image('/build/uclmap_night.png'); IM.kit = { [ 'Real Madrid']: await api.image('/assets/logos/kits/Real_Madrid.png'), LASK: await api.image('/assets/logos/kits/LASK.png') }; IM.nightBox = await (await fetch('/build/uclmap_night.json')).json();
  const G = makeTurf(api, D, IM), { S, L, YEL, clamp, lerp, sm, out3, life } = G, RM = 'Real Madrid', BV = 'B. Dortmund', BAY = 'Bayern München', FCB = 'Barcelona';
  const COL = Object.fromEntries(NAMES.map((k) => [k, L[k].col])); Object.assign(COL, { [BV]: '#f3cf00', Paris: '#1d3fae', Lille: '#d8121f', Lens: '#f5821f', [FCB]: '#a3005f', [RM]: '#7350d8', Galatasaray: '#b34a16', 'Fenerbahçe': '#0f9a8c', Porto: '#2fa4ee', LASK: '#23262e', 'Man Utd': '#c4161c', Roma: '#8e1b30', Atleti: '#d6303a', Arsenal: '#e20520' });
  // ---------- who owns what after n decided matches ----------
  const HIST = [Object.fromEntries(NAMES.map((k) => [k, k]))]; for (const l of D.log) { const o = { ...HIST[HIST.length - 1] }; for (const k of l.took) o[k] = l.w; HIST.push(o); }
  const ix = (w, l) => { const i = D.log.findIndex((m) => m.w === w && m.l === l); if (i < 0) throw new Error(w + '-' + l); return i; }, LAST = HIST.length - 1, R1 = 16;
  const lands = (o, club) => NAMES.filter((k) => o[k] === club), NOW = HIST[LAST];
  for (const k of NAMES) if (NOW[k] !== D.own[k]) throw new Error('owner differs ' + k);
  const day = (i) => { const d = new Date(D.log[i].date + 'T12:00:00Z'); return ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][d.getUTCMonth()] + ' ' + d.getUTCDate(); };
  // ---------- camera ----------
  const ALL = { lon: 14.5, lat: 51.2, w: 78 }, OLY = [12.45485, 41.93392], BER = [-3.68835, 40.45303], CNOU = [2.12283, 41.38082], dv = (p, w) => ({ lon: p[0], lat: p[1], w });
  const at = (x, y, w, up = 0) => ({ lon: x, lat: G.iY(y + up * w), w });   // y in mercator degrees; up: share of the width that the target sits above the middle... (camera moves down)
  const END = 78.35, cam = G.glide([   // GeoGlobeTales camera: no cuts, no blur, the roll never stops
    { t: 0, ...at(13.0, 46.6, 24) }, { t: 1.75, d: 1.75, ...at(12.6, 45.6, 16) }, { t: 4.55, ...ALL }, { t: 6.95, ...at(-1, 63, 36) }, { t: 8.4, ...ALL }, { t: 10.8, d: 1.2, ...at(-4.4, 43.4, 15) }, { t: 12.1, d: 1.25, ...dv(BER, 0.0037), tilt: 21, dr: 0.05 }, { t: 13.9, d: 1.25, ...at(2.3, 45.4, 25 * Math.exp(-0.012 * 0.55)) }, { t: 18.35, ...ALL }, { t: 22.75, ...at(8.8, 54.4, 47), tilt: 16 },
    { t: 28.65, ...at(-1.9, 62.2, 18) }, { t: 30.5, ...ALL }, { t: 37.6, ...at(3.4, 56.2, 20) }, { t: 39.15, ...ALL }, { t: 41.3, ...at(4.5, 49.6, 43), tilt: 16 }, { t: 48.3, ...ALL }, { t: 57.35, d: 1.75, ...dv(CNOU, 0.0046), tilt: 21, dr: 0.05 }, { t: 61.0, d: 1.6, ...at(-3.6, 63.2, 22 * Math.exp(-0.012 * 0.05)) }, { t: 66.6, ...ALL }, { t: 71.0, ...at(3, 57.6, 50), tilt: 14 }, { t: 73.1, ...ALL, w: 79 }],
  [[0, -10], [2, -3], [4.4, 5], [6.9, -7], [8.5, 1], [11.2, 9], [13.4, -5], [16.7, 6], [18.5, -2], [21.2, 5], [22.9, -7], [26.8, 5], [28.7, -9], [30.7, 0], [34.2, 5], [37.6, -9], [39.3, 0], [41.4, 7], [46.8, -6], [48.4, 0], [51.5, 5], [55.4, -3], [57.3, 9], [59.4, 3], [61.1, -7], [64.9, 5], [66.7, -2], [69.3, 4], [71.2, -7], [73.2, 1], [78.5, -5]], END);
  // ---------- painting the lands ----------
  // o: {own, next (owner table), ts (time of the sweep), a, only (club list), dim (club list kept bright), fade [t0], badges, wipe}
  const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)), hx = (c) => '#' + c.map((v) => Math.round(v).toString(16).padStart(2, '0')).join('');
  // the land layer is one list of phases. Around every change of phase the two are blended over 0.6 s, so land never blinks out between two beats.
  // phase: {t (start), own, next, ts (sweep time, number or per land), show(k, a0, a1, t) -> 0..1, st (edge style), badge (0..1 or fn), rmin, rmax}
  const only = (...c) => (k, a0, a1) => (c.includes(a0) ? 1 : 0), i0 = ix(RM, 'Roma'), iM = ix('Paris', 'Man City'), iB = ix('Paris', FCB), iA = ix('Atleti', 'Man Utd'), iY2 = ix(BAY, 'Atleti'), iL = ix('Lille', BAY), iI = ix(RM, 'Inter'), iS = ix(RM, 'Arsenal');
  const ENG = ['Arsenal', 'Aston Villa', 'Liverpool', 'Man City', 'Man Utd'], ET = { 'Man City': 61.1, Arsenal: 61.9, Liverpool: 62.82, 'Man Utd': 63.36 }, glow = (c, w = 2.6) => ({ glow: c, ec: '#ffe45c', ew: w }), solo = (c) => ({ own: NOW, show: (k, a0) => (a0 === c ? 1 : 0.28), st: (k, a) => (a === c ? { ew: 2.8, glow: '#fff', ga: 0.6 } : {}), rmax: 58 });
  const PH = [
    { t: -1, own: HIST[i0], next: HIST[i0 + 1], ts: 2.72, show: (k) => (k === 'Roma' ? 1 : 0), badge: 0, st: () => ({ ew: 3 }) }, { t: 3.55, own: NOW },
    { t: 5.8, own: NOW, show: (k) => (ENG.includes(k) ? 1 : 0.28), st: (k) => (ENG.includes(k) ? { glow: '#ffd83a', ec: '#fff0a0', ew: 2.4 } : {}) }, { t: 7.5, own: HIST[0], show: () => 0 },
    { t: 8.5, own: HIST[0], show: (k, a0, a1, t) => sm((t - 8.75 - (L[k].c[0] + 16) / 62 * 0.75) / 0.25), rmin: 9 }, { t: 10.2, own: HIST[0], show: (k) => (k === RM ? 1 : 0.12), badge: (k) => (k === RM ? 1 : 0), rmax: 70, st: (k) => (k === RM ? { ew: 3 } : {}) },
    { t: 12.3, own: HIST[0], next: { ...HIST[0], Inter: RM }, ts: 15.8, show: (k) => (k === RM || k === 'Inter' ? 1 : 0), badge: 0, st: (k, a, p, t) => { const q = k === 'Inter' ? life(t, 14.15, 15.75, 0.15, 0.2) : 0; return q > 0 ? { ew: 3, ec: '#ffe45c', glow: '#ffd21f', ga: q } : { ew: 3 }; } },
    { t: 17.45, own: HIST[0], next: HIST[R1], ts: 19.15, rmin: 9 }, { t: 21.55, own: HIST[iM], show: only('Paris'), rmax: 64 }, { t: 23.35, own: HIST[iM], next: HIST[iM + 1], ts: 24.2, show: only('Paris', 'Man City'), rmax: 64 }, { t: 24.8, own: HIST[iB], next: HIST[iB + 1], ts: 25.4, show: only('Paris', FCB), rmax: 64 },
    { t: 26.35, own: HIST[iB + 1], show: only('Paris'), rmax: 64, st: () => glow('#5a8cff') }, { t: 27.85, own: HIST[iA], next: HIST[iA + 1], ts: 28.95, show: only('Man Utd', 'Atleti'), rmin: 0, rmax: 60, st: () => ({ ew: 2.8 }) }, { t: 29.75, own: HIST[iY2], next: HIST[iY2 + 1], ts: 30.55, show: only('Atleti', BAY), rmin: 0, rmax: 60 },
    { t: 31.4, own: HIST[iY2 + 1], show: only(BAY), rmax: 64, st: () => ({ glow: COL[BAY], ew: 2.6 }) }, { t: 32.95, own: HIST[iY2 + 1], show: only(BAY, 'Paris'), rmax: 64 }, { t: 34.7, own: HIST[iL], show: only(BAY), rmax: 64, st: () => glow('#ff5060') },
    { t: 36.95, own: HIST[iL], show: (k) => (k === 'Lille' ? 0.22 : 0), badge: 0, st: () => ({ ew: 3, ec: '#fff' }), tint: '#7d8596' }, { t: 38.05, own: HIST[iL], next: HIST[iL + 1], ts: 38.75, show: only(BAY), rmax: 64 }, { t: 40.0, own: NOW, show: only(RM), rmax: 64, st: () => ({ glow: '#ffffff', ga: 0.5, ew: 2.4 }) },
    { t: 42.45, own: HIST[iI], next: HIST[iI + 1], ts: 43.0, show: only(RM, 'Inter'), rmax: 60 }, { t: 43.5, own: HIST[iS], next: HIST[iS + 1], ts: 43.95, show: only(RM, 'Arsenal'), rmax: 60 }, { t: 44.7, own: HIST[iS + 1], show: only(RM), badge: 0, st: () => ({ ew: 2.6 }) },
    { t: 47.65, ...solo(BV) }, { t: 50.5, ...solo(FCB) }, { t: 56.1, own: { ...NOW, [FCB]: FCB }, next: NOW, ts: 58.05, show: (k) => (k === FCB ? 1 : 0.16), badge: 0, st: (k) => (k === FCB ? { ew: 3.2 } : { ew: 1.4 }) }, { t: 59.9, own: HIST[0], next: NOW, ts: (k) => ET[k] || 1e9, show: (k) => (ET[k] ? 1 : k === 'Aston Villa' ? 0.35 : 0), badge: 0, st: () => ({ ew: 2.6 }) }, { t: 64.75, own: NOW, show: (k) => (ENG.includes(k) ? 0.25 : 0), badge: 0 }, { t: 65.75, own: NOW, rmax: 54 },
    { t: 69.3, own: NOW, show: (k, a0) => (a0 === RM ? 1 : 0.4), rmax: 54, stripe: 1 }, { t: 72.25, own: NOW, rmax: 54 }];
  const BL = 0.3;   // half of the blend time
  function layer(ctx, cs, t, vis) {
    if (vis <= 0.003) return; const act = []; for (let i = 0; i < PH.length; i++) { const a = PH[i].t, b = i + 1 < PH.length ? PH[i + 1].t : 1e9, w = sm((t - a + BL) / (2 * BL)) * (1 - sm((t - b + BL) / (2 * BL))); if (w > 0.002) act.push([PH[i], w]); } const ws = act.reduce((s, q) => s + q[1], 0), dom = act.reduce((a, b) => (b[1] > a[1] ? b : a)), B = [], order = [];
    for (const k of NAMES) {
      let A = 0, C = [0, 0, 0], sw = null; for (const [ph, w0] of act) { const w = w0 / ws, a0 = ph.own[k], a1 = (ph.next || ph.own)[k], ts = typeof ph.ts === 'function' ? ph.ts(k) : (ph.ts ?? 1e9) + (typeof ph.ts === 'number' ? (L[k].c[0] + 24) / 75 * 0.28 : 0), p = a0 === a1 ? 0 : clamp((t - ts) / 0.44), a = w * (ph.show ? ph.show(k, a0, a1, t) : 1); if (a <= 0) { if (ph === dom[0]) sw = sw || { p, a0, a1, a: 0 }; continue; } const c = rgb(ph.tint || COL[p >= 0.5 ? a1 : a0]); A += a; for (let i = 0; i < 3; i++) C[i] += c[i] * a; if (ph === dom[0]) sw = { p, a0, a1, a }; }
      if (A > 0.004) { order.push([k, A, hx(C.map((v) => v / A)), sw]); if (sw) B.push([k, sw]); }
    }
    order.sort((x, y) => x[1] - y[1]); const D0 = dom[0], sty = clamp(dom[1] / ws * 2 - 1); for (const [k, A, c, sw] of order) { const st = D0.st ? D0.st(k, sw && sw.p > 0.5 ? sw.a1 : sw ? sw.a0 : D0.own[k], sw ? sw.p : 0, t) : {}, mid = sw && sw.p > 0 && sw.p < 1, o = { a: 0.86 * Math.min(1, A) * vis, from: mid ? COL[sw.a0] : c, to: mid ? COL[sw.a1] : c, p: mid ? sw.p : 0, edge: 0.95, ew: 1.9, ...st }; if (st.glow) o.ga = (st.ga ?? 1) * sty; if (st.ew) o.ew = lerp(1.9, st.ew, sty); if (D0.stripe && D0.own[k] === RM) Object.assign(o, { stripe: { col: COL.LASK, a: 0.92 * sty }, ew: 2.8 }); G.land(ctx, cs, k, o); }
    const top = {}; for (const [k, sw] of B) { const z = sw.a0 + sw.a1; if (sw.a > 0 && (!top[z] || L[k].rad > L[top[z]].rad)) top[z] = k; }
    for (const [k, sw] of B) { const bv = typeof D0.badge === 'function' ? D0.badge(k) : D0.badge ?? 1; if (!bv || sw.a <= 0.01) continue; const r = Math.min(D0.rmax || 46, L[k].rad * G.pxd(cs, ...L[k].c) / S * 0.62); if (r < (D0.rmin ?? 13) && top[sw.a0 + sw.a1] !== k) continue; const q = G.XY(cs, L[k].c[0], L[k].c[1]), who = D0.stripe && sw.a0 === RM ? 'LASK' : sw.p > 0.5 ? sw.a1 : sw.a0, z = sw.p > 0 && sw.p < 1 ? 0.8 + 0.2 * Math.abs(2 * sw.p - 1) : 1; G.badge(ctx, who, q[0], q[1], Math.max(17, r) * S, vis * bv * sty * clamp(sw.a / (dom[1] / ws)), z); }
  }
  const title = (ctx, t, n, s, t0, t1, o = {}) => G.text(ctx, t, [{ s: String(n), size: o.big || 112, col: o.nc || YEL, w: 900 }, { s, size: o.sm || 74, col: '#fff' }], W / 2, (o.y ?? 0.128) * H, { t0, t1, gap: 0.045 });
  const name = (ctx, t, s, t0, t1, y, size = 92, col = '#fff', rot) => G.text(ctx, t, { s, size, col }, W / 2, y * H, { t0, t1, rot });
  const terr = (n, t0) => ({ sub: [{ s: String(n), size: 62, col: YEL, w: 900 }, { s: n === 1 ? 'territory' : 'territories', size: 44 }], st: t0 });
  const card = (ctx, t, w, l, t0, t1, o = {}) => { const i = ix(w, l); G.score(ctx, t, { t0, t1, week: day(i), s: D.log[i].score, a: w, b: l, ...o }); };
  const duo = (ctx, t, t0, t1, a, b, y = 0.1, gap = 0.3) => [[a, W * 0.2, t0], [b, W * 0.82, t0 + gap]].forEach(([q, x, s]) => { if (t < s || t > t1 + 0.25) return; const al = life(t, s, t1, 0.1, 0.2); G.logo(ctx, q[0], x, y * H, 160 * S, al, G.back((t - s) / 0.28)); G.text(ctx, t, { s: q[1], size: 66 }, x, y * H + 152 * S, { t0: s + 0.06, t1 }); const k = out3((t - s - 0.15) / 0.3); ctx.save(); ctx.globalAlpha = al; ctx.fillStyle = q[2]; ctx.translate(x, y * H + 178 * S); ctx.rotate(-0.045); ctx.fillRect(-120 * S * k, 0, 240 * S * k, 10 * S); ctx.restore(); });
  const grey = (ctx, a) => { if (a > 0) { ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = '#3c4354'; ctx.fillRect(0, 0, W, H); ctx.restore(); } };
  const glowS = (col) => () => ({ glow: col, ec: '#ffe45c', ew: 2.6 });

  function update(t, st) {
    st.params.vigTB = [0.2, 0.2]; st.params.feather = 60; st.radial = 0;
  }
  function drawWorld(t, ctx, cs) {
    G.setA(cs); const w = cs.state.span / 111.195 / Math.cos(cs.state.lat * Math.PI / 180), far = sm((Math.log(w) - Math.log(1.5)) / 1.6), near = 1 - sm((Math.log(w) - Math.log(0.008)) / 2.6), pt = (p) => G.LL(cs, p[0], p[1]);
    const gy = 1 - sm((Math.log(w) - Math.log(0.03)) / 4.2); grey(ctx, 0.2 * gy); G.shade(ctx, 1 - 0.45 * gy); G.night(ctx, cs, Math.max(life(t, 34.6, 37.95, 0.8, 0.8), 0.92 * life(t, 60.2, 65.3, 0.7, 0.8), 0.75 * life(t, 72.1, 73.9, 0.7, 0.8)));
    G.borders(ctx, cs, 0.62 * far, 1.4); layer(ctx, cs, t, far);
    if (t < 3.9) { const s = pt(OLY), a = 1 - clamp((t - 3.5) / 0.3); G.dot(ctx, s[0], s[1], a); if (a > 0.5) G.ring(ctx, s[0], s[1], t, 1.12, 84); }
    if (t >= 7.2 && t < 8.95) { const k = (t - 7.45) / 1.15; G.ball(ctx, lerp(W * 1.32, -W * 0.34, k), H * (0.47 - 0.07 * Math.sin(k * 3.1)), lerp(470, 330, k) * S, -k * 34); }
    if (t > 10.4 && t < 13.9) { const s = pt(BER); G.dot(ctx, s[0], s[1], life(t, 10.5, 13.4, 0.2, 0.3) * clamp((w - 0.02) / 0.05), 11); if (t < 11.6) G.ring(ctx, s[0], s[1], t, 10.5, 130); G.pitch(ctx, cs, { lon: BER[0], lat: BER[1], rot: -1.5, text: 'REAL MADRID', col: '#2a2f86', logo: RM, a: near }); if (t > 12 && t < 12.9) G.ring(ctx, s[0], s[1], t, 12.0, 300, 0.75); }
    if (t >= 12.3 && t < 18) {   // Real Madrid - Inter: the rule
      const out = 1 - sm((t - 17.15) / 0.4), p = clamp((t - 15.8 - 0.13) / 0.44), a = G.XY(cs, L[RM].c[0], L[RM].c[1]), b = G.XY(cs, 10.2, 50.3); G.badge(ctx, RM, a[0], a[1], 74 * S, out * clamp((t - 13.35) / 0.2), G.back((t - 13.35) / 0.35)); G.badge(ctx, p > 0.5 ? RM : 'Inter', b[0], b[1], 66 * S, out * clamp((t - 13.5) / 0.15), G.back((t - 13.5) / 0.35) * (p > 0 && p < 1 ? 0.8 + 0.2 * Math.abs(2 * p - 1) : 1));
      G.text(ctx, t, { s: '2', size: 140, col: YEL, w: 900 }, a[0] + 128 * S, a[1] + 46 * S, { t0: 13.75, t1: 15.7 }); G.text(ctx, t, { s: '1', size: 120, w: 900 }, b[0] + 112 * S, b[1] + 40 * S, { t0: 13.85, t1: 15.7 }); G.cross(ctx, b[0], b[1], 74 * S, t, 14.55, 1 - clamp((t - 15.6) / 0.15)); G.arrow(ctx, [b[0] - 70 * S, b[1] - 60 * S], [a[0] + 60 * S, a[1] - 88 * S], 0.28, t, 16.25, 17.0);
    }
    if (t > 27.9 && t < 29.6) { const q = pt([-2.29, 53.46]); G.ring(ctx, q[0], q[1], t, 28.2, 90); }
    if (t > 55.7 && t < 60.8) {   // Barcelona: down to Camp Nou and back up in one move
      const s = pt(CNOU), na = clamp((near - 0.2) * 1.6), z = clamp(0.0046 / w * 1.04, 0.1, 1.15), k = (t - 58.05) / 0.35; G.pitch(ctx, cs, { lon: CNOU[0], lat: CNOU[1], rot: -22, text: t > 58.1 ? 'PARIS' : 'BARCELONA', col: t > 58.1 ? '#0f2d6e' : '#a50044', logo: null, a: near });
      G.dot(ctx, s[0], s[1], life(t, 55.75, 60.6, 0.25, 0.3) * clamp((w - 0.02) / 0.05), 11); if (t < 56.5) G.ring(ctx, s[0], s[1], t, 55.75, 120);
      G.logo(ctx, FCB, s[0], s[1], 250 * S, na * (1 - clamp(k * 1.8)), z); if (k > 0) { G.logo(ctx, 'Paris', s[0], s[1], 290 * S, na * clamp(k * 2), G.back(k) * z); const q = clamp((t - 58.35) / 0.9); ctx.save(); ctx.globalAlpha = (1 - q) * na; ctx.strokeStyle = '#ff2d4d'; ctx.lineWidth = 9 * S; ctx.beginPath(); ctx.arc(s[0], s[1], (180 + 140 * out3(q)) * S, 0, 7); ctx.stroke(); ctx.restore(); }
    }
    if (t >= 60.1 && t < 66) {   // the English teams
      const out = (1 - 0.75 * sm((t - 64.6) / 0.5)) * (1 - sm((t - 65.2) / 0.5)); for (const k of ['Man City', 'Arsenal', 'Liverpool', 'Man Utd']) { const p = clamp((t - ET[k]) / 0.44), c = k === 'Man Utd' ? pt([-2.29, 53.46]) : G.XY(cs, L[k].c[0], L[k].c[1]); G.badge(ctx, p > 0.5 ? NOW[k] : k, c[0], c[1], (k === 'Man Utd' ? 34 : k === 'Man City' ? 42 : 54) * S, out * clamp((t - 60.35) / 0.3), p > 0 && p < 1 ? 0.8 + 0.2 * Math.abs(2 * p - 1) : G.back((t - 60.35) / 0.4)); }
    }
  }
  function drawHud(t, ctx, cs) {
    G.setA(cs); const pt = (p) => G.LL(cs, p[0], p[1]);
    if (t < 1.65) { const k = clamp(t / 1.12), z = pt(OLY), e = sm(k) ** 1.3, x = lerp(W * 0.3, z[0], e), y = lerp(H * 0.66, z[1], e) - Math.sin(k * Math.PI) * 150 * S; if (t < 1.16) G.ball(ctx, x, y, lerp(640, 44, out3(k * 0.9) / out3(0.9)) * S, t * 26); G.flash(ctx, z[0], z[1], 150 * S, t, 1.1); }
    card(ctx, t, RM, 'Roma', 0.3, 2.45);
    if (t < 3.9) { const c = G.XY(cs, 12.4, 51.2), n = G.XY(cs, 12.4, 41.75), q = clamp((t - 2.85) / 0.3), out = 1 - clamp((t - 3.35) / 0.3), a = clamp((t - 1.3) / 0.15) * out; G.logo(ctx, 'Roma', c[0], c[1], 190 * S, a * (1 - q), G.back((t - 1.3) / 0.35)); G.logo(ctx, RM, c[0], c[1], 210 * S, q * out, G.back(q)); G.text(ctx, t, { s: 'Roma', size: 96 }, n[0], n[1], { t0: 1.45, t1: 2.75, fo: 0.12 }); G.text(ctx, t, { s: 'Real Madrid', size: 96 }, n[0], n[1], { t0: 2.86, t1: 3.4 }); }
    G.text(ctx, t, G.small('Dec 28, 2026'), W / 2, 0.082 * H, { t0: 4.15, t1: 5.75, gap: 0.02 }); title(ctx, t, 9, 'teams', 4.35, 5.75, { big: 136, sm: 84, y: 0.14 });
    title(ctx, t, 0, 'English teams', 6.05, 7.3, { big: 136, sm: 76, y: 0.13 });
    name(ctx, t, 'Day 1', 8.35, 9.35, 0.128, 104); title(ctx, t, 36, 'teams', 9.45, 10.3, { big: 128, sm: 80 });
    name(ctx, t, RM, 10.45, 11.35, 0.15, 108); name(ctx, t, 'Bernabéu', 11.5, 12.7, 0.15, 108); name(ctx, t, 'Real Madrid', 11.8, 12.7, 0.19, 56, YEL);
    G.text(ctx, t, G.small(day(ix(RM, 'Inter'))), W / 2, 0.09 * H, { t0: 13.4, t1: 15.7, gap: 0.02 }); if (t > 14.1 && t < 15.9) { const b = G.XY(cs, 10.2, 50.3); G.text(ctx, t, { s: 'Inter', size: 62 }, b[0], b[1] + 134 * S, { t0: 14.15, t1: 15.6 }); }
    name(ctx, t, RM, 16.3, 17.35, 0.14, 100); G.text(ctx, t, [{ s: '+1', size: 72, col: YEL, w: 900 }, { s: 'territory', size: 52 }], W / 2, 0.184 * H, { t0: 16.6, t1: 17.35 });
    G.text(ctx, t, G.small('Round 1'), W / 2, 0.082 * H, { t0: 17.9, t1: 21.1, gap: 0.02 }); title(ctx, t, 36, 'teams', 18.0, 19.2, { nc: '#fff', big: 128, sm: 80, y: 0.138 }); title(ctx, t, 20, 'left', 19.5, 21.1, { big: 136, sm: 84, y: 0.138 });
    name(ctx, t, 'Paris', 21.7, 23.1, 0.128, 112); G.text(ctx, t, [{ s: '2', size: 70, col: YEL, w: 900 }, { s: 'territories', size: 50 }], W / 2, 0.17 * H, { t0: 22.1, t1: 23.1 });
    card(ctx, t, 'Paris', 'Man City', 23.45, 24.75, terr(4, 24.35)); card(ctx, t, 'Paris', FCB, 24.95, 26.1, terr(6, 25.6));
    if (t > 26.2 && t < 27.8) { G.logo(ctx, 'Paris', W * 0.27, 0.115 * H, 200 * S, life(t, 26.25, 27.5), G.back((t - 26.25) / 0.3)); G.text(ctx, t, [{ s: '0', size: 136, col: YEL, w: 900 }, { s: 'defeats', size: 80 }], W * 0.62, 0.135 * H, { t0: 26.45, t1: 27.45, gap: 0.045 }); }
    card(ctx, t, 'Atleti', 'Man Utd', 27.85, 29.55); card(ctx, t, BAY, 'Atleti', 29.75, 31.15);
    duo(ctx, t, 31.5, 34.3, [BAY, '17.8%', COL[BAY]], ['Paris', '19.2%', '#4a78ff'], 0.085, 1.45);
    card(ctx, t, 'Lille', BAY, 34.65, 36.75);
    if (t > 36.9 && t < 38.4) { const a = life(t, 37.0, 37.95, 0.12, 0.2), c = [W / 2, H * 0.36]; G.text(ctx, t, { s: 'Sep 8 – Nov 25', size: 78 }, W / 2, 0.16 * H, { t0: 37.05, t1: 38.0 }); G.logo(ctx, 'Lille', c[0], c[1], 330 * S, a, G.back((t - 37.0) / 0.3)); G.oval(ctx, c[0], c[1], 260, 220, t, 37.3, 37.95, '#ff2d55', 8); title(ctx, t, 0, 'land', 37.4, 37.95, { big: 170, sm: 92, y: 0.6 }); }
    card(ctx, t, 'Lille', BAY, 38.45, 39.95, terr(4, 38.95)); G.callout(ctx, cs, t, { lon: 11.58, lat: 48.14, dx: -270, dy: 120, s: 'Munich', t0: 39.15, t1: 39.95, size: 66 });
    if (t > 40 && t < 42.6) { G.logo(ctx, RM, W * 0.27, 0.115 * H, 220 * S, life(t, 40.1, 42.2), G.back((t - 40.1) / 0.3)); G.text(ctx, t, [{ s: '6', size: 136, col: YEL, w: 900 }, { s: 'of 6 won', size: 78 }], W * 0.62, 0.135 * H, { t0: 40.75, t1: 42.2, gap: 0.05 }); }
    card(ctx, t, RM, 'Inter', 42.4, 43.38); card(ctx, t, RM, 'Arsenal', 43.45, 44.5);
    name(ctx, t, RM, 44.65, 47.4, 0.12, 100); G.callout(ctx, cs, t, { lon: 9.19, lat: 45.46, dx: 210, dy: -230, s: 'Milan', t0: 45.2, t1: 47.42, size: 72 }); G.callout(ctx, cs, t, { lon: 12.5, lat: 41.9, dx: 110, dy: 230, s: 'Rome', t0: 46.05, t1: 47.42, size: 72 }); G.callout(ctx, cs, t, { lon: -0.12, lat: 51.5, dx: -190, dy: -250, s: 'London', t0: 46.45, t1: 47.42, size: 72 });
    if (t > 47.6 && t < 50.6) { G.logo(ctx, BV, W / 2, 0.088 * H, 210 * S, life(t, 47.75, 50.2), G.back((t - 47.75) / 0.3)); G.text(ctx, t, [{ s: '7', size: 92, col: YEL, w: 900 }, { s: 'territories', size: 62 }], W / 2, 0.175 * H, { t0: 48.2, t1: 49.2 }); G.text(ctx, t, [{ s: '20.7%', size: 104, col: YEL, w: 900 }, { s: 'of Europe', size: 62 }], W / 2, 0.178 * H, { t0: 49.38, t1: 50.2 }); }
    if (t > 50.5 && t < 56) { G.logo(ctx, FCB, W / 2, 0.088 * H, 210 * S, life(t, 50.6, 55.6), G.back((t - 50.6) / 0.3)); G.text(ctx, t, [{ s: '3', size: 92, col: YEL, w: 900 }, { s: 'territories', size: 62 }], W / 2, 0.175 * H, { t0: 51.0, t1: 52.95 }); G.callout(ctx, cs, t, { lon: -1.9, lat: 52.48, dx: -20, dy: -300, s: 'Birmingham', t0: 53.08, t1: 55.6, size: 62 }); G.callout(ctx, cs, t, { lon: 3.22, lat: 51.21, dx: 170, dy: -190, s: 'Bruges', t0: 54.18, t1: 55.6, size: 62, tx: 20 }); G.callout(ctx, cs, t, { lon: 38, lat: 39.3, dx: -90, dy: -230, s: 'Turkey', t0: 54.72, t1: 55.72, size: 62 }); }
    name(ctx, t, 'Barcelona', 56.2, 59.5, 0.14, 112); name(ctx, t, 'Camp Nou', 57.05, 57.95, 0.182, 60, YEL); name(ctx, t, 'Paris’s land', 58.2, 59.5, 0.184, 72, YEL);
    if (t > 60.9 && t < 65.6) [['Man City', 61.0], ['Arsenal', 61.78], ['Liverpool', 62.7], ['Man Utd', 63.24]].forEach(([k, s], i) => { const x = W * (0.155 + 0.23 * i), a = life(t, s, 65.2); G.logo(ctx, k, x, 0.125 * H, 168 * S, a, G.back((t - s) / 0.28)); G.cross(ctx, x, 0.125 * H, 78 * S, t, 63.95 + i * 0.12, a); });
    if (t > 64.6 && t < 65.6) { const a = life(t, 64.78, 65.2, 0.05, 0.2), k = G.back((t - 64.78) / 0.25); ctx.save(); ctx.globalAlpha = a; ctx.translate(W / 2, H * 0.45); ctx.rotate(-0.05); ctx.scale(k, k); ctx.font = `900 ${430 * S}px Montserrat`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = YEL; ctx.shadowColor = 'rgba(0,0,0,.65)'; ctx.shadowBlur = 40 * S; ctx.shadowOffsetY = 16 * S; ctx.fillText('0', 0, 0); ctx.restore(); }
    G.text(ctx, t, { s: 'Jan 19, 2027', size: 58, col: YEL, f: 'RobotoV', w: 700 }, W / 2, 0.07 * H, { t0: 66.75, t1: 72.15, gap: 0.02 }); G.kit(ctx, t, { x: W * 0.18, y: H * 0.128, h: 275, kit: RM, rot: -5, t0: 66.85, t1: 72.15 }); G.text(ctx, t, { s: 'vs', size: 76 }, W * 0.5, 0.138 * H, { t0: 67.15, t1: 72.15 }); G.kit(ctx, t, { x: W * 0.82, y: H * 0.128, h: 262, kit: 'LASK', rot: 5, t0: 67.45, t1: 72.15 });
    name(ctx, t, 'If LASK wins', 69.1, 72.15, 0.77, 82, YEL); G.callout(ctx, cs, t, { lon: -0.12, lat: 51.5, dx: -170, dy: -190, s: 'London', t0: 70.6, t1: 72.0, size: 74 });
    if (t > 72.3 && t < 74.3) { const c = [W / 2, H * 0.44]; G.text(ctx, t, { s: '?', size: 230, w: 900 }, W / 2, 0.155 * H, { t0: 72.45, t1: 73.95, rot: 0 }); G.oval(ctx, c[0], c[1] - 14 * S, 518, 495, t, 72.75, 73.95, YEL, 8); }
    G.text(ctx, t, G.small('Dec 28, 2026'), W / 2, 0.082 * H, { t0: 74.35, gap: 0.02 }); G.text(ctx, t, { s: 'Whose land are you on?', size: 74 }, W / 2, 0.135 * H, { t0: 75.55, gap: 0.03 });
    G.captions(ctx, t, caps);
  }
  // point on a rotated pitch, metres (across, along) -> screen
  function P2(cs, lo, la, rot, x, y) { const c = api.project(cs, lo, la), n = api.project(cs, lo, la + 0.001), m = Math.hypot(n[0] - c[0], n[1] - c[1]) / 111.2, a = Math.atan2(n[0] - c[0], c[1] - n[1]) + rot * Math.PI / 180; return [c[0] + (x * Math.cos(a) + y * Math.sin(a)) * m, c[1] + (x * Math.sin(a) - y * Math.cos(a)) * m]; }
  const w = (t, g = 0) => ({ t, s: 'whoosh_soft', g }), l = (t, g = 0) => ({ t, s: 'whoosh_light', g }), p = (t, g = 0) => ({ t, s: 'pop_soft', g }), b = (t, g = 0) => ({ t, s: 'boom_soft', g });
  // like the reference: long soft whooshes only on the big camera moves, light ones on the land sweeps, quiet clicks for logos, hits only on punch lines
  const W0 = [3.2, 5.7, 9.6, 10.85, 12.65, 17.0, 21.35, 27.2, 29.05, 36.4, 39.85, 47.0, 55.65, 59.45, 65.25, 69.6, 71.85].map((t) => w(t)), L0 = [2.72, 7.6, 8.75, 15.8, 19.15, 24.2, 25.4, 28.75, 30.35, 38.6, 42.95, 43.9, 61.12, 61.9, 62.82, 63.36, 69.15].map((t) => l(t, -4)),
    P0 = [0.62, 2.05, 4.4, 6.1, 8.62, 9.5, 11.55, 12.6, 12.8, 13.3, 16.65, 19.5, 21.75, 23.55, 25.05, 26.3, 26.5, 27.9, 29.85, 31.5, 32.95, 34.75, 39.15, 40.1, 40.8, 42.45, 43.5, 45.2, 46.05, 46.72, 47.8, 49.4, 50.65, 53.08, 54.18, 55.0, 61.0, 61.78, 62.7, 63.24, 66.85, 67.45, 70.65, 72.5, 75.6].map((t) => p(t, -6)), B0 = [[1.1, -3], [14.55, -4], [37.35, -3], [58.06, -2], [64.8, 0]].map(([t, g]) => b(t, g));
  const sfx = [...W0, ...L0, ...P0, ...B0].sort((x, y) => x.t - y.t);
  return { duration: END, camera: cam, update, drawWorld, drawHud, sfx, flat: true, sharp: true };
}

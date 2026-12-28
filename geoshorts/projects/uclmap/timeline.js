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
  const ALL = { lon: 14.5, lat: 51.9, w: 74 }, OLY = [12.45485, 41.93392], BER = [-3.68835, 40.45303], CNOU = [2.12283, 41.38082], dv = (p, w) => ({ lon: p[0], lat: p[1], w });
  const at = (x, y, w, up = 0) => ({ lon: x, lat: G.iY(y + up * w), w });   // y in mercator degrees; up: share of the width that the target sits above the middle... (camera moves down)
  const cam = G.camera([
    { t: 0, ...dv([OLY[0], OLY[1]], 0.00105), r: -9, dr: 0 }, { t: 1.3, d: 1.3, ...dv(OLY, 0.0029), r: -3, dr: 0, e: 'out' }, { t: 2.12, d: 0.82, ...at(12.6, 45.4, 15), r: 0 },
    { t: 4.15, d: 0.7, ...ALL }, { t: 6.7, d: 1.0, ...at(-1, 64.5, 34, -0.04), r: -2 }, { t: 7.62, d: 0.7, ...ALL, dr: 0.004 },
    { t: 10.75, d: 0.95, ...at(-4.6, 44.6, 17), r: 2 }, { t: 11.75, d: 0.8, ...dv(BER, 0.0036), r: 3, dr: 0.09 },
    { t: 12.46, cut: 1, ...at(2.3, 45.0, 24), r: -2, rr: 0.35 }, { t: 17.95, d: 0.75, ...ALL },
    { t: 21.6, cut: 1, ...at(8, 52.5, 41), r: 2, dr: 0.02 }, { t: 24.0, d: 0.9, ...ALL, w: 72 }, { t: 28.0, d: 0.8, ...at(-1.9, 62.6, 12.5), r: -2 }, { t: 29.95, d: 0.75, ...ALL }, { t: 31.4, d: 0.8, ...ALL, w: 71 }, { t: 34.5, d: 0.7, ...ALL },
    { t: 37.3, d: 0.75, ...at(3.4, 56.6, 13), r: -3 }, { t: 38.65, d: 0.7, ...ALL }, { t: 40.35, d: 0.85, ...at(4.5, 50.4, 41), r: 1.5 }, { t: 47.8, d: 0.5, ...ALL }, { t: 50.7, d: 0.7, ...ALL, w: 72 },
    { t: 56.35, d: 0.75, ...at(2.12, 47.4, 13), r: 2 }, { t: 57.2, d: 0.8, ...dv(CNOU, 0.0043), r: -2, dr: 0.05 }, { t: 59.72, cut: 1, ...at(-3.6, 64.2, 21), r: -1.5, dr: 0.012 },
    { t: 65.7, d: 0.8, ...ALL }, { t: 70.55, d: 0.8, ...at(2, 58.5, 44), r: -2 }, { t: 72.55, d: 0.8, ...ALL, w: 75 }, { t: 74.3, d: 0.7, ...ALL, dr: 0.02 }]);
  // ---------- painting the lands ----------
  // o: {own, next (owner table), ts (time of the sweep), a, only (club list), dim (club list kept bright), fade [t0], badges, wipe}
  const px = (cs) => cs.A.k; const BIG = { [RM]: 1.05 };
  function paint(ctx, cs, t, o) {
    const A = o.a ?? 1; if (A <= 0.003) return; const list = []; for (const k of NAMES) {
      const a0 = o.own[k], a1 = (o.next || o.own)[k]; if (o.only && !o.only.includes(a0) && !(o.next && o.only.includes(a1))) continue; let p = a0 === a1 ? 1 : clamp((t - o.ts - (L[k].c[0] + 24) / 75 * 0.28) / 0.42); let a = A * (o.fa ? o.fa(k, a0, a1) : 1); if (o.wipe !== undefined) a *= sm((t - o.wipe - (L[k].c[0] + 16) / 62 * 0.75) / 0.2); if (a > 0.003) list.push([k, a0, a1, p, a]); }
    for (const [k, a0, a1, p, a] of list) G.land(ctx, cs, k, { a: 0.84 * a, from: COL[a0], to: COL[a1], p: a0 === a1 ? 0 : p, edge: 0.95, ew: o.ew || 1.9, ...(o.st ? o.st(k, a1, p) : {}) });
    const top = {}; for (const [k, a0, a1] of list) { const z = o.next ? a0 + a1 : a0; if (!top[z] || L[k].rad > L[top[z]].rad) top[z] = k; } if (o.badges === 0) return; for (const [k, a0, a1, p, a] of list) { const q = G.XY(cs, L[k].c[0], L[k].c[1]), r = Math.min(o.rmax || 46, L[k].rad * px(cs) / S * 0.62); if (r < (o.rmin ?? 13) && top[o.next ? a0 + a1 : a0] !== k) continue; const who = p > 0.5 ? a1 : a0, z = a0 === a1 ? 1 : 0.8 + 0.2 * Math.abs(2 * p - 1); G.badge(ctx, who, q[0], q[1], Math.max(17, r) * S, a * (o.ba ?? 1), z * (o.wipe !== undefined ? G.back(a / A) : 1)); }
  }
  const title = (ctx, t, n, s, t0, t1, o = {}) => G.text(ctx, t, [{ s: String(n), size: o.big || 112, col: o.nc || YEL, w: 900 }, { s, size: o.sm || 74, col: '#fff' }], W / 2, (o.y ?? 0.128) * H, { t0, t1, gap: 0.045 });
  const name = (ctx, t, s, t0, t1, y, size = 92, col = '#fff', rot) => G.text(ctx, t, { s, size, col }, W / 2, y * H, { t0, t1, rot });
  const terr = (n, t0) => ({ sub: [{ s: String(n), size: 62, col: YEL, w: 900 }, { s: n === 1 ? 'territory' : 'territories', size: 44 }], st: t0 });
  const card = (ctx, t, w, l, t0, t1, o = {}) => { const i = ix(w, l); G.score(ctx, t, { t0, t1, week: day(i), s: D.log[i].score, a: w, b: l, ...o }); };
  const duo = (ctx, t, t0, t1, a, b, y = 0.1, gap = 0.3) => [[a, W * 0.2, t0], [b, W * 0.82, t0 + gap]].forEach(([q, x, s]) => { if (t < s || t > t1 + 0.25) return; const al = life(t, s, t1, 0.1, 0.2); G.logo(ctx, q[0], x, y * H, 160 * S, al, G.back((t - s) / 0.28)); G.text(ctx, t, { s: q[1], size: 66 }, x, y * H + 152 * S, { t0: s + 0.06, t1 }); const k = out3((t - s - 0.15) / 0.3); ctx.save(); ctx.globalAlpha = al; ctx.fillStyle = q[2]; ctx.translate(x, y * H + 178 * S); ctx.rotate(-0.045); ctx.fillRect(-120 * S * k, 0, 240 * S * k, 10 * S); ctx.restore(); });
  const grey = (ctx, a) => { if (a > 0) { ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = '#3c4354'; ctx.fillRect(0, 0, W, H); ctx.restore(); } };
  const glowS = (col) => () => ({ glow: col, ec: '#ffe45c', ew: 2.6 });

  function update(t, st) {
    st.params.vigTB = [0.2, 0.2]; st.params.feather = 60; const v = Math.abs(cam.speed(t)); st.radial = clamp((v - 1.6) * 0.036, 0, 0.42); st.radialC = [0.5, 0.5];
  }
  function drawWorld(t, ctx, cs) {
    G.setA(cs); const w = cs.state.span / 111.195 / Math.cos(cs.state.lat * Math.PI / 180), far = sm((Math.log(w) - Math.log(1.5)) / 1.6), near = 1 - sm((Math.log(w) - Math.log(0.008)) / 2.6), pt = (p) => G.LL(cs, p[0], p[1]);
    const gy = 1 - sm((Math.log(w) - Math.log(0.03)) / 4.2); grey(ctx, 0.5 * gy); G.shade(ctx, 1 - 0.4 * gy); const nightK = Math.max(life(t, 34.75, 38.05, 0.4, 0.45), 0.92 * life(t, 60.0, 65.3, 0.35, 0.4), 0.75 * life(t, 72.3, 74.0, 0.35, 0.4)); G.night(ctx, cs, nightK);
    G.borders(ctx, cs, 0.62 * far, 1.4);
    if (t < 3.75) {   // Rome: Roma lose at home, Real Madrid take the land
      G.pitch(ctx, cs, { lon: OLY[0], lat: OLY[1], rot: -14, text: 'ROMA', col: '#8e1b30', logo: 'Roma', a: near }); const c = G.XY(cs, 12.4, 50.6), p = clamp((t - 2.72) / 0.45); G.land(ctx, cs, 'Roma', { a: 0.88 * far, from: COL.Roma, to: COL[RM], p, ew: 3 });
      if (far > 0) { const s = pt(OLY); G.dot(ctx, s[0], s[1], far); G.ring(ctx, s[0], s[1], t, 1.95, 74); }
    }
    if (t >= 3.45 && t < 8.6) { const a = life(t, 3.5, 7.35, 0.3, 0.3), eng = sm((t - 5.75) / 0.35), EN = ['Arsenal', 'Aston Villa', 'Liverpool', 'Man City', 'Man Utd']; paint(ctx, cs, t, { own: NOW, a, fa: (k) => (EN.includes(k) ? 1 : 1 - 0.72 * eng), st: (k) => (eng > 0 && EN.includes(k) ? { glow: '#ffd83a', ga: eng, ec: '#fff0a0', ew: 2.4 } : {}) }); }
    if (t >= 7.2 && t < 8.75) { const k = (t - 7.45) / 1.0; G.ball(ctx, lerp(W * 1.32, -W * 0.34, k), H * (0.47 - 0.07 * Math.sin(k * 3.1)), lerp(470, 330, k) * S, -k * 34); }
    if (t >= 8.6 && t < 12.46) { const f = sm((t - 10.05) / 0.45); paint(ctx, cs, t, { own: HIST[0], wipe: 8.72, a: far, fa: (k) => (k === RM ? 1 : 1 - 0.9 * f), ba: 1 - f, rmin: 9 }); const s = pt(BER); if (t > 10.2) { const a = clamp((t - 10.2) / 0.2) * clamp((w - 0.02) / 0.05); G.dot(ctx, s[0], s[1], a); } G.pitch(ctx, cs, { lon: BER[0], lat: BER[1], rot: -1.5, text: 'REAL MADRID', col: '#2a2f86', logo: RM, a: near }); if (t > 10.25) G.ring(ctx, W / 2, H / 2 + (t < 11.2 ? s[1] - H / 2 : 0), t, t < 11.4 ? 10.25 : 11.45, t < 11.4 ? 92 : 300, 1); }
    if (t >= 12.46 && t < 17.9) {   // Real Madrid - Inter: the rule
      const i = ix(RM, 'Inter'), out = 1 - sm((t - 17.3) / 0.35), lost = life(t, 14.15, 15.75, 0.15, 0.2), p = clamp((t - 15.8) / 0.5); G.land(ctx, cs, RM, { a: 0.88 * out, from: COL[RM], ew: 3 }); G.land(ctx, cs, 'Inter', { a: 0.88 * out, from: COL.Inter, to: COL[RM], p, ew: 3, ...(lost > 0 ? { ec: '#ffe45c', glow: '#ffd21f', ga: lost } : {}) });
      const a = G.XY(cs, L[RM].c[0], L[RM].c[1]), b = G.XY(cs, 10.2, 50.3); G.badge(ctx, RM, a[0], a[1], 74 * S, out, G.back((t - 12.55) / 0.3)); G.badge(ctx, p > 0.5 ? RM : 'Inter', b[0], b[1], 66 * S, out, G.back((t - 12.75) / 0.3) * (p > 0 && p < 1 ? 0.8 + 0.2 * Math.abs(2 * p - 1) : 1));
      G.text(ctx, t, { s: '2', size: 140, col: YEL, w: 900 }, a[0] + 128 * S, a[1] + 46 * S, { t0: 13.25, t1: 15.7 }); G.text(ctx, t, { s: '1', size: 120, w: 900 }, b[0] + 112 * S, b[1] + 40 * S, { t0: 13.4, t1: 15.7 }); G.cross(ctx, b[0], b[1], 74 * S, t, 14.55, 1 - clamp((t - 15.6) / 0.15)); G.arrow(ctx, [b[0] - 70 * S, b[1] - 60 * S], [a[0] + 60 * S, a[1] - 88 * S], 0.28, t, 16.15, 17.2);
    }
    if (t >= 17.55 && t < 21.6) paint(ctx, cs, t, { own: HIST[0], next: HIST[R1], ts: 19.15, a: life(t, 17.6, 21.25, 0.3, 0.3), rmin: 9 });
    if (t >= 21.6 && t < 27.75) {   // the Paris run
      const m = ix('Paris', 'Man City'), b = ix('Paris', FCB), step = t < 24.9; const own = step ? HIST[m] : HIST[b], next = step ? HIST[m + 1] : HIST[b + 1], ts = step ? 24.2 : 25.4, foe = step ? 'Man City' : FCB, fi = step ? 23.5 : 24.9;
      paint(ctx, cs, t, { own, next, ts, a: life(t, 21.55, 27.6, 0.05, 0.25), only: ['Paris', foe], fa: (k, a0) => (a0 === 'Paris' ? 1 : clamp((t - fi) / 0.3)), rmax: 64, st: t > 26.2 ? glowS('#5a8cff') : undefined });
    }
    if (t >= 27.6 && t < 31.35) { const m = ix('Atleti', 'Man Utd'), b = ix(BAY, 'Atleti'), first = t < 29.7, own = first ? HIST[m] : HIST[b], next = first ? HIST[m + 1] : HIST[b + 1]; paint(ctx, cs, t, { own, next, ts: first ? 28.75 : 30.35, only: first ? ['Man Utd', 'Atleti'] : ['Atleti', BAY], a: life(t, 27.65, 31.1, 0.2, 0.25), fa: (k, a0) => (a0 === BAY ? clamp((t - 29.7) / 0.25) : 1), rmin: 0, rmax: 60 }); const q = pt([-2.29, 53.46]); if (first) G.ring(ctx, q[0], q[1], t, 27.95, 80); }
    if (t >= 31.1 && t < 34.75) { const o = HIST[ix(BAY, 'Atleti') + 1]; paint(ctx, cs, t, { own: o, only: ['Paris', BAY], a: life(t, 31.15, 34.6, 0.3, 0.3), fa: (k, a0) => (a0 === BAY ? clamp((t - 31.5) / 0.3) : clamp((t - 32.9) / 0.3)), rmax: 64, st: (k, a) => ((a === BAY ? t < 32.9 : t > 32.95) ? { glow: COL[a], ew: 2.6 } : {}) }); }
    if (t >= 34.5 && t < 40.1) {   // Lille
      const i = ix('Lille', BAY), z = life(t, 36.75, 38.1, 0.3, 0.3); paint(ctx, cs, t, { own: HIST[i], next: HIST[i + 1], ts: 38.6, only: [BAY, 'Lille'], a: life(t, 34.6, 39.95, 0.3, 0.25) * (1 - z), rmax: 64, st: t < 38 ? glowS('#ff5060') : undefined }); if (z > 0) G.land(ctx, cs, 'Lille', { a: 0.2 * z, from: '#7d8596', edge: 0.9, ew: 3 });
    }
    if (t >= 39.9 && t < 47.8) {   // Real Madrid
      const i = ix(RM, 'Inter'), j = ix(RM, 'Arsenal'), A = life(t, 39.95, 47.6, 0.3, 0.25), F = 43.45, own = t < F ? (t < 42.4 ? NOW : HIST[i]) : HIST[j], next = t < F ? (t < 42.4 ? NOW : HIST[i + 1]) : HIST[j + 1];
      if (t < 42.4) paint(ctx, cs, t, { own: NOW, only: [RM], a: A * life(t, 39.95, 42.15, 0.3, 0.25), rmax: 64, st: () => ({ glow: '#ffffff', ga: 0.5, ew: 2.4 }) }); else paint(ctx, cs, t, { own, next, ts: t < F ? 42.95 : 43.9, only: [RM, t < F ? 'Inter' : 'Arsenal'], a: A * clamp((t - 42.4) / 0.2), fa: (k, a0, a1) => (t >= F && a0 !== 'Arsenal' && k !== RM && k !== 'Inter' ? clamp((t - F) / 0.25) : t >= F && a0 === 'Arsenal' ? clamp((t - F) / 0.2) : 1), rmax: 60, ba: 1 - clamp((t - 44.6) / 0.3) });
    }
    const solo = (club, t0, t1, bright) => { if (t < t0 || t > t1 + 0.3) return; const f = sm((t - bright) / 0.4); paint(ctx, cs, t, { own: NOW, a: life(t, t0, t1, 0.3, 0.3) * far, fa: (k, a0) => (a0 === club ? 1 : 1 - 0.72 * f), ba: 1, rmax: 58, st: (k, a) => (a === club ? { ew: 2.8, glow: '#fff', ga: 0.6 * f } : {}) }); };
    solo(BV, 47.55, 50.35, 47.9);
    if (t >= 50.35 && t < 59.72) { if (t < 57) solo(FCB, 50.35, 58, 50.9); G.pitch(ctx, cs, { lon: CNOU[0], lat: CNOU[1], rot: -22, text: t > 58.1 ? 'PARIS' : 'BARCELONA', col: t > 58.1 ? '#0f2d6e' : '#a50044', logo: null, a: near }); const s = pt(CNOU); if (t > 55.8) { G.dot(ctx, s[0], s[1], clamp((t - 55.8) / 0.2) * clamp((w - 0.02) / 0.05)); if (t < 56.5) G.ring(ctx, s[0], s[1], t, 55.9, 110); } if (near > 0.5) { const k = (t - 58.05) / 0.35; G.logo(ctx, FCB, s[0], s[1], 250 * S, clamp((near - 0.5) * 3) * (1 - clamp(k * 1.6)), 1); if (k > 0) { G.logo(ctx, 'Paris', s[0], s[1], 300 * S, clamp(k * 2), G.back(k)); const q = clamp((t - 58.4) / 0.9); ctx.save(); ctx.globalAlpha = 1 - q; ctx.strokeStyle = '#ff2d4d'; ctx.lineWidth = 9 * S; ctx.beginPath(); ctx.arc(s[0], s[1], (190 + 140 * out3(q)) * S, 0, 7); ctx.stroke(); ctx.restore(); } } }
    if (t >= 59.72 && t < 65.75) {   // the English teams
      const EN = [['Man City', 61.0], ['Arsenal', 61.78], ['Liverpool', 62.7], ['Man Utd', 63.24]], z = 1 - 0.75 * sm((t - 64.7) / 0.3), out = 1 - sm((t - 65.3) / 0.3); for (const [k, s] of [...EN, ['Aston Villa', 0]]) { const n = NOW[k], p = s ? clamp((t - s - 0.12) / 0.4) : 1; G.land(ctx, cs, k, { a: 0.9 * out * z * clamp((t - 59.72) / 0.1), from: COL[k], to: COL[n], p: s ? p : 0, ew: 2.6, ...(s ? {} : { a: 0.35 * z * out, from: '#4c5876' }) }); if (!s) continue; const c = k === 'Man Utd' ? pt([-2.29, 53.46]) : G.XY(cs, L[k].c[0], L[k].c[1]); G.badge(ctx, p > 0.5 ? n : k, c[0] + (k === 'Man Utd' ? 0 : 0), c[1], (k === 'Man Utd' ? 34 : k === 'Man City' ? 42 : 54) * S, out * z, p > 0 && p < 1 ? 0.8 + 0.2 * Math.abs(2 * p - 1) : G.back((t - 59.8) / 0.3)); }
    }
    if (t >= 65.5) {
      const go = life(t, 69.15, 72.1, 0.35, 0.3); paint(ctx, cs, t, { own: NOW, a: life(t, 65.6, 1e9, 0.35), fa: (k, a0) => (a0 === RM ? 1 : 1 - 0.6 * go), rmax: 54, ba: 1 - clamp(go) * 0.0, st: (k, a) => (a === RM && go > 0 ? { stripe: { col: COL.LASK, a: 0.92 * go }, ew: 2.8 } : {}) });
      if (go > 0) for (const k of lands(NOW, RM)) { const q = G.XY(cs, L[k].c[0], L[k].c[1]), r = Math.min(54, L[k].rad * px(cs) / S * 0.62); if (r > 13) G.badge(ctx, 'LASK', q[0], q[1], Math.max(17, r) * S, go, 1); }
    }
  }
  function drawHud(t, ctx, cs) {
    G.setA(cs); const pt = (p) => G.LL(cs, p[0], p[1]);
    // vignette is in the shader; the first shot carries the ball
    if (t < 1.35) { const k = clamp(t / 1.08), e = sm(k), z = P2(cs, OLY[0], OLY[1], -14, 0, 47), x = lerp(W * 0.4, z[0], e ** 1.4), y = lerp(H * 0.5, z[1], e ** 1.4) - Math.sin(k * Math.PI) * 60 * S; if (t < 1.14) G.ball(ctx, x, y, lerp(600, 60, out3(k * 0.92)) * S, t * 26); G.flash(ctx, z[0], z[1], 130 * S, t, 1.06); }
    card(ctx, t, RM, 'Roma', 0.5, 1.92);
    if (t > 1.9 && t < 3.9) { const c = G.XY(cs, 12.4, 51.6), n = G.XY(cs, 12.4, 41.75), q = clamp((t - 2.75) / 0.3), out = 1 - clamp((t - 3.5) / 0.2), a = clamp((t - 2.0) / 0.15) * out; G.logo(ctx, 'Roma', c[0], c[1] - 60 * S, 190 * S, a * (1 - q), G.back((t - 2.0) / 0.3)); G.logo(ctx, RM, c[0], c[1] - 60 * S, 210 * S, q * out, G.back(q)); G.text(ctx, t, { s: 'Roma', size: 96 }, n[0], n[1], { t0: 2.0, t1: 2.72, fo: 0.12 }); G.text(ctx, t, { s: 'Real Madrid', size: 96 }, n[0], n[1], { t0: 2.86, t1: 3.5 }); }
    G.text(ctx, t, G.small('Dec 28, 2026'), W / 2, 0.082 * H, { t0: 4.05, t1: 5.75, gap: 0.02 }); title(ctx, t, 9, 'teams', 4.35, 5.75, { big: 136, sm: 84, y: 0.14 });
    title(ctx, t, 0, 'English teams', 6.05, 7.3, { big: 136, sm: 76, y: 0.13 });
    name(ctx, t, 'Day 1', 8.35, 9.35, 0.128, 104); title(ctx, t, 36, 'teams', 9.45, 10.3, { big: 128, sm: 80 });
    name(ctx, t, RM, 10.45, 11.3, 0.155, 104); name(ctx, t, 'Bernabéu', 11.5, 12.36, 0.17, 100); name(ctx, t, 'Real Madrid', 11.75, 12.36, 0.205, 50, YEL);
    G.text(ctx, t, G.small(day(ix(RM, 'Inter'))), W / 2, 0.09 * H, { t0: 12.7, t1: 15.7, gap: 0.02 }); if (t > 14.1 && t < 15.9) { const b = G.XY(cs, 10.2, 50.3); G.text(ctx, t, { s: 'Inter', size: 62 }, b[0], b[1] + 134 * S, { t0: 14.15, t1: 15.6 }); }
    name(ctx, t, RM, 16.3, 17.35, 0.14, 100); G.text(ctx, t, [{ s: '+1', size: 72, col: YEL, w: 900 }, { s: 'territory', size: 52 }], W / 2, 0.184 * H, { t0: 16.6, t1: 17.35 });
    G.text(ctx, t, G.small('Round 1'), W / 2, 0.082 * H, { t0: 17.9, t1: 21.1, gap: 0.02 }); title(ctx, t, 36, 'teams', 18.0, 19.2, { nc: '#fff', big: 128, sm: 80, y: 0.138 }); title(ctx, t, 20, 'left', 19.5, 21.1, { big: 136, sm: 84, y: 0.138 });
    name(ctx, t, 'Paris', 21.7, 23.1, 0.128, 112); G.text(ctx, t, [{ s: '2', size: 70, col: YEL, w: 900 }, { s: 'territories', size: 50 }], W / 2, 0.17 * H, { t0: 22.1, t1: 23.1 });
    card(ctx, t, 'Paris', 'Man City', 23.45, 24.75, terr(4, 24.35)); card(ctx, t, 'Paris', FCB, 24.95, 26.1, terr(6, 25.6));
    if (t > 26.2 && t < 27.8) { G.logo(ctx, 'Paris', W * 0.27, 0.115 * H, 200 * S, life(t, 26.25, 27.5), G.back((t - 26.25) / 0.3)); G.text(ctx, t, [{ s: '0', size: 136, col: YEL, w: 900 }, { s: 'defeats', size: 80 }], W * 0.62, 0.135 * H, { t0: 26.45, t1: 27.5, gap: 0.045 }); }
    card(ctx, t, 'Atleti', 'Man Utd', 27.8, 29.6); card(ctx, t, BAY, 'Atleti', 29.75, 31.15);
    duo(ctx, t, 31.5, 34.3, [BAY, '17.8%', COL[BAY]], ['Paris', '19.2%', '#4a78ff'], 0.085, 1.45);
    card(ctx, t, 'Lille', BAY, 34.65, 36.75);
    if (t > 36.9 && t < 38.4) { const a = life(t, 37.0, 37.95, 0.12, 0.2), c = [W / 2, H * 0.36]; G.text(ctx, t, { s: 'Sep 8 – Nov 25', size: 78 }, W / 2, 0.16 * H, { t0: 37.0, t1: 37.95 }); G.logo(ctx, 'Lille', c[0], c[1], 330 * S, a, G.back((t - 37.0) / 0.3)); G.oval(ctx, c[0], c[1], 260, 220, t, 37.3, 37.95, '#ff2d55', 8); title(ctx, t, 0, 'land', 37.4, 37.95, { big: 170, sm: 92, y: 0.6 }); }
    card(ctx, t, 'Lille', BAY, 38.45, 39.95, terr(4, 38.95)); G.callout(ctx, cs, t, { lon: 11.58, lat: 48.14, dx: -270, dy: 120, s: 'Munich', t0: 39.15, t1: 39.95, size: 66 });
    if (t > 40 && t < 42.6) { G.logo(ctx, RM, W * 0.27, 0.115 * H, 220 * S, life(t, 40.1, 42.2), G.back((t - 40.1) / 0.3)); G.text(ctx, t, [{ s: '6', size: 136, col: YEL, w: 900 }, { s: 'of 6 won', size: 78 }], W * 0.62, 0.135 * H, { t0: 40.75, t1: 42.2, gap: 0.05 }); }
    card(ctx, t, RM, 'Inter', 42.4, 43.38); card(ctx, t, RM, 'Arsenal', 43.45, 44.5);
    name(ctx, t, RM, 44.65, 47.4, 0.12, 100); G.callout(ctx, cs, t, { lon: 9.19, lat: 45.46, dx: 210, dy: -230, s: 'Milan', t0: 45.2, t1: 47.42, size: 72 }); G.callout(ctx, cs, t, { lon: 12.5, lat: 41.9, dx: 110, dy: 230, s: 'Rome', t0: 46.05, t1: 47.42, size: 72 }); G.callout(ctx, cs, t, { lon: -0.12, lat: 51.5, dx: -190, dy: -250, s: 'London', t0: 46.45, t1: 47.42, size: 72 });
    if (t > 47.6 && t < 50.6) { G.logo(ctx, BV, W / 2, 0.088 * H, 210 * S, life(t, 47.75, 50.2), G.back((t - 47.75) / 0.3)); G.text(ctx, t, [{ s: '7', size: 92, col: YEL, w: 900 }, { s: 'territories', size: 62 }], W / 2, 0.175 * H, { t0: 48.2, t1: 49.2 }); G.text(ctx, t, [{ s: '20.7%', size: 104, col: YEL, w: 900 }, { s: 'of Europe', size: 62 }], W / 2, 0.178 * H, { t0: 49.38, t1: 50.2 }); }
    if (t > 50.5 && t < 56) { G.logo(ctx, FCB, W / 2, 0.088 * H, 210 * S, life(t, 50.6, 55.6), G.back((t - 50.6) / 0.3)); G.text(ctx, t, [{ s: '3', size: 92, col: YEL, w: 900 }, { s: 'territories', size: 62 }], W / 2, 0.175 * H, { t0: 51.0, t1: 52.95 }); G.callout(ctx, cs, t, { lon: -1.9, lat: 52.48, dx: -20, dy: -300, s: 'Birmingham', t0: 53.08, t1: 55.6, size: 62 }); G.callout(ctx, cs, t, { lon: 3.22, lat: 51.21, dx: 170, dy: -190, s: 'Bruges', t0: 54.18, t1: 55.6, size: 62, tx: 20 }); G.callout(ctx, cs, t, { lon: 38, lat: 39.3, dx: -90, dy: -230, s: 'Turkey', t0: 54.72, t1: 55.72, size: 62 }); }
    name(ctx, t, 'Barcelona', 56.1, 59.6, 0.15, 112); name(ctx, t, 'Camp Nou', 56.95, 57.95, 0.19, 58, YEL); name(ctx, t, 'Paris’s land', 58.08, 59.6, 0.193, 70, YEL);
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
  const W0 = [1.7, 3.7, 10.2, 11.3, 17.5, 23.4, 27.6, 34.4, 36.85, 47.4, 56.0, 56.75, 65.2, 70.1, 72.1].map((t) => w(t)), L0 = [2.72, 7.6, 8.75, 15.8, 19.15, 24.2, 25.4, 28.75, 30.35, 38.6, 42.95, 43.9, 61.12, 61.9, 62.82, 63.36, 69.15].map((t) => l(t, -4)),
    P0 = [0.62, 2.05, 4.4, 6.1, 8.62, 9.5, 11.55, 12.6, 12.8, 13.3, 16.65, 19.5, 21.75, 23.55, 25.05, 26.3, 26.5, 27.9, 29.85, 31.5, 32.95, 34.75, 39.15, 40.1, 40.8, 42.45, 43.5, 45.2, 46.05, 46.72, 47.8, 49.4, 50.65, 53.08, 54.18, 55.0, 61.0, 61.78, 62.7, 63.24, 66.85, 67.45, 70.65, 72.5, 75.6].map((t) => p(t, -6)), B0 = [[1.06, -3], [14.55, -4], [37.35, -3], [58.06, -2], [64.8, 0]].map(([t, g]) => b(t, g));
  const sfx = [...W0, ...L0, ...P0, ...B0].sort((x, y) => x.t - y.t);
  return { duration: 78.35, camera: cam, update, drawWorld, drawHud, sfx, flat: true, sharp: true };
}

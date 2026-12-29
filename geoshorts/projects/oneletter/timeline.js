// ONELETTER — "Imagine every country lost one letter of its name each day." Land goes to the longest-named neighbour.
// Ownership per day comes from sim.json (the rule simulated on real land borders). Pastel owner fills, big names that
// lose their last letter every day, DAY counter, takeovers grow out of the winner, flag characters react.
export async function build(api) {
  const { S2 } = api;
  const { FlagChar, Captions, clamp, lerp, smooth } = S2;
  const W = api.W, H = api.H, PR = '/projects/oneletter/';
  const get = async (f) => (await fetch(PR + f)).json();
  const words = await get('audio/script_words.json'), caps = await get('audio/captions.json'), lines = await get('audio/lines.json');
  const RT = await get('audio/reactions_timed.json'), SIM = await get('sim.json');
  const E = (i) => lines[i].t1, S = (i) => lines[i].t0;
  const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
  const at = (w, after = 0) => { for (const x of words) if (x.t0 >= after && norm(x.w) === norm(w)) return x.t0; throw new Error('word ' + w); };
  const R = (c) => RT.find((r) => r.country === c);
  const T = {
    gone: at('gone', S(1)), goes: at('goes', S(1)), longest: at('longest', S(1)),
    day5: at('Day', S(2)), sudan: at('Sudan', S(2)), sweeps: at('sweeps', S(2)), sahara: at('Sahara', S(2)),
    na: at('North', S(3)), canada: at('Canada', S(3)), twelve: at('twelve', S(3)),
    pole: at('pole', S(4)), biggest: at('biggest', S(4)), dry4: at('dry', S(4)),
    afghan: at('Afghanistan', S(5)),
    day22: at('Day', S(6)), dry6: at('dry', S(6)),
    goes7: at('goes', S(7)), congo7: at('Congo', S(7)),
    last: at('last', S(8)), saint: at('Saint', S(8)), six: at('six', S(8)),
  };
  const END = Math.max(E(8), RT[RT.length - 1].t1) + 1.6;
  const N = SIM.names, L = SIM.L, LAB = SIM.label;

  // ---------------- day clock (display) ----------------
  const DAYT = [[0.9, 1], [2.1, 2], [3.3, 3], [T.gone - 0.05, 4], [T.day5, 5], [T.twelve - 0.6, 6]];
  for (let d = 7; d <= 21; d++) DAYT.push([lerp(E(5) + 1.85, T.day22 - 0.08, (d - 7) / 15), d]);
  DAYT.push([T.day22, 22]);
  const dayAt = (t) => { let d = 0; for (const [tt, dd] of DAYT) if (t >= tt) d = dd; return d; };
  const dayStart = (d) => (DAYT.find((x) => x[1] === d) || [1e9])[0];

  // ---------------- ownership events with display times ----------------
  const AFG_BLOCK = new Set(['CHN', 'IND', 'RUS']);
  const evs = [];
  for (const e of SIM.events) {
    if (e.day > 22) continue;
    let te;
    if (e.from === 'TCD') te = T.goes;
    else if (['SDN', 'LBY', 'NER'].includes(e.from)) te = T.sweeps - 0.2;
    else if (AFG_BLOCK.has(e.from)) te = T.afghan;
    else if (['CAN', 'MEX'].includes(e.from)) te = T.twelve - 0.3;
    else if (e.from === 'CAF') te = T.goes7;
    else te = dayStart(e.day) + 0.05;
    evs.push({ ...e, te });
  }
  evs.sort((a, b) => a.te - b.te);
  const BIG = new Set(['TCD', 'SDN', 'LBY', 'NER', 'CHN', 'IND', 'RUS', 'CAN', 'MEX', 'CAF']);   // animated with a growth front
  // owner of land c at time t, plus an active takeover (for the growth front)
  function ownerAt(c, t) {
    let o = c, tk = null;
    for (const e of evs) { if (e.te > t) break; if (e.lands.includes(c)) { const age = t - e.te, dur = e.to === 'COD' ? 2.4 : BIG.has(e.from) ? 1.4 : 0.5;
      if (age < dur) tk = { from: o, to: e.to, k: age / dur, seed: e.to ? LAB[e.to] : null }; o = e.to; } }
    return { o, tk };
  }

  // ---------------- colours ----------------
  const PAL = ['#f2c21b', '#a07ee0', '#3fbfac', '#f27aa6', '#7cb342', '#ff9f2e', '#4fb3f0', '#c06fd8', '#5cbf6a', '#ffa64d', '#5c9ef0', '#ef6f9a', '#26b0a0', '#c9d63a'];
  const FIX = { CAF: '#e8667a', COD: '#9066dc', USA: '#e0603f', AFG: '#22a88e', SDN: '#3fbfac', LBY: '#f2c21b', NER: '#a07ee0', TCD: '#8d6fd8', CAN: '#7cb342', MEX: '#ff9f2e', RUS: '#e86a6a', VCT: '#f5d23a', CHN: '#f27aa6', IND: '#ffb13d', BIH: '#4fb3f0' };
  const hsh = (s) => { let h = 7; for (const ch of s) h = (h * 31 + ch.charCodeAt(0)) >>> 0; return h; };
  const col = (o) => (o == null ? '#2f353c' : FIX[o] || PAL[hsh(o) % PAL.length]);

  // ---------------- camera ----------------
  const cam = api.camera([
    { t: 0, lon: 30, lat: 18, globe: 0.5, drift: { pan: [3, 0] } },
    { from: 0.5, t: 1.9, lon: 21.5, lat: 15.0, span: 2300, tilt: 8, ease: 'dive', drift: { zoom: 1.0 } },
    { from: T.day5 - 0.1, t: T.sahara + 0.4, lon: 21, lat: 17, span: 3900, tilt: 8, ease: 'soft', path: 'direct', drift: { zoom: 0.6 } },
    { from: S(3) - 0.4, t: T.canada + 0.2, lon: -95, lat: 45, globe: 0.62, ease: 'ref', rho: 1.3, drift: { pan: [-1.0, 0] } },
    { from: T.pole - 0.6, t: T.biggest + 0.4, lon: 90, lat: 58, globe: 0.62, ease: 'ref', rho: 1.2, drift: { pan: [1.2, 0] } },
    { from: S(5) - 0.1, t: T.afghan + 0.3, lon: 75, lat: 42, globe: 0.6, ease: 'soft', path: 'direct', drift: { pan: [0.8, 0] } },
    { from: R('Afghanistan').t1 - 0.2, t: T.day22 + 0.2, lon: 30, lat: 18, globe: 0.5, ease: 'soft', path: 'direct', drift: { pan: [1.5, 0] } },
    { from: T.goes7 - 0.4, t: T.congo7 + 0.6, lon: 20, lat: 2, globe: 0.56, ease: 'soft', path: 'direct', drift: { pan: [-1.0, 0] } },
    { from: T.last - 0.4, t: T.saint + 0.4, lon: -20, lat: 6, globe: 0.4, ease: 'soft', path: 'direct', drift: { pan: [-1.5, 0] } },
  ]);

  // ---------------- name labels ----------------
  const SHOW = [
    // [code, t0, t1, size multiplier]
    ['TCD', 1.9, T.goes + 0.6, 1.15], ['LBY', 1.9, T.sweeps + 0.3, 0.8], ['NER', 1.9, T.sweeps + 0.3, 0.8], ['SDN', 1.9, T.sweeps + 0.3, 0.8], ['CAF', 1.9, S(3) - 0.4, 0.9],
    ['CAN', S(3), T.pole - 0.4, 0.9], ['USA', S(3), T.pole - 0.4, 0.9], ['VCT', R('Saint Vincent (off-screen)').t0 - 0.1, T.pole - 0.4, 0.45],
    ['RUS', T.pole - 0.3, T.afghan + 0.2, 1.0], ['AFG', T.afghan - 0.1, T.day22 - 0.2, 0.85],
    ['CAF', T.day22 - 0.3, T.goes7 + 0.3, 0.75], ['COD', T.dry6, END + 1, 0.7], ['VCT', T.last - 0.3, END + 1, 0.42],
  ];
  const lettersOf = (name) => name.toUpperCase();
  function shown(name, d) {   // drop letters from the end; spaces/hyphens are free
    const up = lettersOf(name); let keep = Math.max(0, name.replace(/[^A-Za-z]/g, '').length - d), out = '';
    for (const ch of up) { if (/[A-Z]/.test(ch)) { if (keep <= 0) break; keep--; } out += ch; }
    return out.trim();
  }
  function wrap(s) {
    const w = s.split(' '); if (s.length <= 11) return [s];
    const out = []; let cur = '';
    for (const x of w) { if ((cur + ' ' + x).trim().length > 13 && cur) { out.push(cur); cur = x; } else cur = (cur + ' ' + x).trim(); }
    if (cur) out.push(cur); return out;
  }
  function nameLabel(ctx, camera, code, t, t0, t1, mul) {
    if (t < t0 || t > t1 + 0.3) return;
    const p = api.project(camera, LAB[code][0], LAB[code][1]); if (!p[2]) return;
    const d = code === 'CAF' && t < T.dry6 ? Math.min(dayAt(t), 21) : dayAt(t), txt = shown(N[code], d), prev = shown(N[code], Math.max(0, d - 1));
    const a = clamp((t - t0) / 0.3) * (t > t1 ? 1 - clamp((t - t1) / 0.3) : 1); if (a <= 0) return;
    const fs = W * 0.088 * mul, ds = code === 'CAF' && d === 22 ? T.dry6 : dayStart(d), age = t - ds;
    ctx.save(); ctx.globalAlpha = a; ctx.font = `${fs}px Archivo`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    const rows = wrap(txt || ''), lh = fs * 1.02;
    rows.forEach((r, i) => { const y = p[1] + (i - (rows.length - 1) / 2) * lh;
      ctx.lineWidth = fs * 0.2; ctx.strokeStyle = 'rgba(0,0,0,0.55)'; ctx.strokeText(r, p[0], y + fs * 0.06);
      ctx.fillStyle = '#ffffff'; ctx.fillText(r, p[0], y); });
    // the letter that just fell off: pops up, spins and fades
    if (age < 0.7 && prev.length > txt.length && d > 0) {
      const ch = prev.replace(/\s+$/, '').slice(-1), rowsP = wrap(prev), last = rowsP[rowsP.length - 1] || '';
      const wLast = ctx.measureText(last).width, x0 = p[0] + wLast / 2 - ctx.measureText(ch).width / 2, y0 = p[1] + ((rowsP.length - 1) / 2) * lh;
      const k = age / 0.7;
      ctx.save(); ctx.globalAlpha = a * (1 - k); ctx.translate(x0 + k * fs * 0.9, y0 - Math.sin(k * Math.PI) * fs * 0.9 + k * k * fs * 1.2); ctx.rotate(k * 2.2);
      ctx.lineWidth = fs * 0.2; ctx.strokeStyle = 'rgba(0,0,0,0.55)'; ctx.strokeText(ch, 0, 0); ctx.fillStyle = '#ffe27a'; ctx.fillText(ch, 0, 0); ctx.restore();
    }
    ctx.restore();
  }

  // ---------------- characters ----------------
  const FC = { TCD: 'td', SDN: 'sd', CAF: 'cf', USA: 'us', CAN: 'ca', RUS: 'ru', AFG: 'af', COD: 'cd', VCT: 'vc', LBY: 'ly', NER: 'ne' };
  const IMG = {}; for (const [k, c] of Object.entries(FC)) IMG[k] = await api.image(`/assets/flags/${c}.png`);
  let sd = 1; const fc = (o) => new FlagChar(Object.assign({ size: 0.19, seed: sd++ }, o, { size: (o.size || 0.12) * 1.6 }));
  const say = (r, extra = 0.45) => (r ? { talk: [[r.t0, r.t1]], label: [{ t0: r.t0, t1: r.t1 + extra, text: r.text }] } : {});
  const sayN = (rs, extra = 0.45) => ({ talk: rs.map((r) => [r.t0, r.t1]), label: rs.map((r) => ({ t0: r.t0, t1: r.t1 + extra, text: r.text })) });
  const rSd = R('Sudan'), rCf = R('Central African Republic'), rUs = R('USA'), rSv = R('Saint Vincent (off-screen)'), rUs2 = R('USA2'),
    rRu = R('Russia'), rAf = R('Afghanistan'), rCf2 = R('Central African Republic 2'), rCd = R('DR Congo'), rSv2 = R('Saint Vincent and the Grenadines');
  const chars = [
    fc({ img: IMG.TCD, lon: 18.6, lat: 11.6, t0: 1.0, t1: T.gone + 0.2, refSpan: 2300, expr: [[0, 'nervous'], [3.3, 'sad'], [T.gone - 0.8, 'shocked']] }),
    fc({ img: IMG.SDN, lon: 30.0, lat: 15.5, t0: T.longest, t1: T.sweeps, refSpan: 2300, expr: [[0, 'angry'], [rCf.t1, 'sad']], ...say(rSd) }),
    fc({ img: IMG.CAF, lon: 17.6, lat: 10.6, t0: T.goes, t1: S(3) - 0.4, refSpan: 2300, expr: [[0, 'happy'], [rCf.t0, 'smug'], [T.sweeps, 'celebrating']], ...say(rCf) }),
    fc({ img: IMG.CAN, lon: -100, lat: 57, t0: T.canada - 0.1, t1: T.twelve, refSpan: 9000, expr: [[0, 'nervous']] }),
    fc({ img: IMG.USA, lon: -112, lat: 34, t0: T.twelve - 0.2, t1: T.pole - 0.3, refSpan: 9000, expr: [[0, 'celebrating'], [rSv.t0, 'confused'], [rUs2.t0, 'nervous']], ...sayN([rUs, rUs2]) }),
    fc({ img: IMG.VCT, lon: -61.2, lat: 13.25, t0: rSv.t0 - 0.1, t1: T.pole - 0.3, size: 0.07, refSpan: 9000, expr: [[0, 'smug']], ...say(rSv) }),
    fc({ img: IMG.RUS, lon: 95, lat: 62, t0: T.biggest - 0.3, t1: T.afghan + 0.2, refSpan: 9000, expr: [[0, 'happy'], [T.dry4, 'shocked']], ...say(rRu) }),
    fc({ img: IMG.AFG, lon: 63.5, lat: 26.5, t0: T.afghan - 0.1, t1: rAf.t1 + 0.6, size: 0.1, refSpan: 9000, expr: [[0, 'shocked']], ...say(rAf) }),
    fc({ img: IMG.CAF, lon: 21.0, lat: 12.5, t0: T.day22 + 0.2, t1: T.goes7 + 0.4, size: 0.1, refSpan: 11000, expr: [[0, 'celebrating'], [T.dry6, 'sad']], ...say(rCf2) }),
    fc({ img: IMG.COD, lon: 23.5, lat: -12.0, t0: T.goes7 + 0.2, t1: END + 1, size: 0.1, refSpan: 10000, expr: [[0, 'shocked'], [rCd.t0, 'celebrating'], [rSv2.t0, 'confused']], ...say(rCd) }),
    fc({ img: IMG.VCT, lon: -61.2, lat: 13.25, t0: rSv2.t0 - 0.1, t1: END + 1, size: 0.075, refSpan: 10000, expr: [[0, 'smug']], ...say(rSv2) }),
  ];
  const captions = new Captions(caps);

  // ---------------- sound ----------------
  const sfx = [{ t: 0.55, s: 'whoosh_soft', g: -15 }];
  for (const [tt] of DAYT) sfx.push({ t: tt, s: 'tick', g: tt > E(5) + 1.8 && tt < T.day22 ? -26 : -18 });
  for (const tt of [T.goes, T.sweeps - 0.2, T.twelve - 0.3, T.afghan, T.goes7]) sfx.push({ t: tt, s: 'whoosh_light', g: -14 });
  sfx.push({ t: S(3) - 0.4, s: 'whoosh_soft', g: -14 }, { t: T.pole - 0.6, s: 'whoosh_soft', g: -14 }, { t: T.day22 - 0.2, s: 'whoosh_soft', g: -15 });
  sfx.push({ t: T.gone - 0.05, s: 'pop_soft', g: -13 }, { t: T.dry4, s: 'pop_soft', g: -13 }, { t: T.dry6, s: 'pop_soft', g: -13 });

  const CODES = Object.keys(N);
  const FILL_IN = S(0) + 1.0;
  const F1 = new Set(['TCD', 'LBY', 'NER', 'SDN', 'CAF']), F2 = new Set(['USA']), F3 = new Set(['AFG']), F4 = new Set(['COD', 'CAF', 'VCT']);
  const FOCUS = (t) => (t < S(3) - 0.3 ? F1 : t < T.pole - 0.5 ? F2 : t < T.day22 - 0.3 ? F3 : F4);
  return {
    duration: END, camera: cam, sfx, T,
    update(t, st) {
      st.params.baseBorder = 0.5;
      const fa = 0.74 * smooth(clamp((t - FILL_IN) / 0.6));
      if (fa <= 0) return;
      for (const c of CODES) {
        let id; try { id = api.id(c); } catch (e) { continue; }
        const { o, tk } = ownerAt(c, t);
        if (o === c && !tk && !FOCUS(t).has(c)) continue;
        if (tk && tk.to) {
          st.fill(c, col(tk.from), tk.from == null ? 0.55 * fa : fa);
          const km = (tk.to === 'COD' ? 16000 : 9000) * smooth(tk.k);
          st.grow(c, { seed: tk.seed, radius: km, noise: 160, color: col(tk.to), alpha: fa, freq: 0.6, feather: 40 });
        } else if (tk && !tk.to) st.fill(c, col(null), lerp(fa, 0.55 * fa, smooth(tk.k)));
        else st.fill(c, col(o), o == null ? 0.55 * fa : fa);
        st.border(c, 1);
      }
    },
    drawWorld(t, ctx, camera) {
      for (const [c, t0, t1, mul] of SHOW) nameLabel(ctx, camera, c, t, t0, t1, mul);
      for (const ch of chars) ch.draw(ctx, t, camera);
    },
    drawHud(t, ctx) {
      const d = dayAt(t);
      if (d > 0) {
        const age = t - dayStart(d), pop = 1 + 0.18 * Math.max(0, 1 - age / 0.25), fs = W * 0.062, a = clamp((t - 0.9) / 0.3);
        ctx.save(); ctx.globalAlpha = a; ctx.translate(W / 2, H * 0.085); ctx.scale(pop, pop); ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.font = `800 ${fs}px Playfair`; ctx.shadowColor = 'rgba(0,0,0,0.75)'; ctx.shadowBlur = fs * 0.35; ctx.fillStyle = '#ffffff';
        ctx.fillText(`DAY ${d}`, 0, 0); ctx.restore();
      }
      captions.draw(ctx, t, W, H);
    },
  };
}

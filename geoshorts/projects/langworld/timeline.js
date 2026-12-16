// LANGWORLD — "What if every country owned every place that speaks its language?" (16:9, ~4 min, GeoShorts What-If style)
// Story spine: a midnight clock (11:59 -> 12:03), a "biggest countries" leaderboard, language blocs flowing in with flags,
// flag characters with voiced reactions (charvoices.py, written labels above them).
import { glowWord, mapTitle, yearStamp, labelChip, counter, vignette, glowRing, CEASE } from '/engine/web/cine.js';
export async function build(api) {
  const { S2, EASE } = api;
  const { FlagChar, Captions, drawLabel, drawPulse, clamp, lerp, smooth } = S2;
  const W = api.W, H = api.H, PR = '/projects/langworld/';
  const get = async (f, d = null) => { try { const r = await fetch(PR + f); return r.ok ? await r.json() : d; } catch (e) { return d; } };
  const words = await get('audio/script_words.json'), caps = await get('audio/captions.json'), lines = await get('audio/lines.json');
  const RT = (await get('audio/reactions_timed.json', [])) || [];
  const AREA = await get('areas.json'), BL = await get('blocs.json'), BBX = await get('bbox.json');
  // ---- phrase finder: first occurrence of a word sequence (after an optional time) ----
  const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
  const WN = words.map((w) => norm(w.w));
  function at(phrase, after = -1) {
    const q = phrase.split(/\s+/).map(norm).filter(Boolean);
    for (let i = 0; i < WN.length; i++) if (words[i].t0 > after && q.every((x, j) => WN[i + j] === x)) return words[i].t0;
    throw new Error('phrase not found: ' + phrase);
  }
  const LE = (phrase) => { const t = at(phrase); const ln = lines.find((l) => t >= l.t0 - 0.05 && t <= l.t1 + 0.05); return ln ? ln.t1 : t + 1; };
  const T = {
    normal: at('completely normal'), midnight: at('midnight'), kicks: at('kicks'), every: at('every country on earth now'), noWars: at('no wars'),
    just: at('just language'), by1201: at('by 1201'), disaster: at('disaster'),
    portugal: at('start with portugal'), small: at('really small'), drive: at('drive across'), at1200: at('at 1200'), owns: at('at 1201 it owns'),
    ninety: at('ninety times'), angola: at('then angola'), mozambique: at('then mozambique'), macau: at('and macau'), four: at('four continents'),
    spain: at('next door spain'), mexico: at('mexico cuba'), central: at('central america'), south: at('south america'), eqg: at('equatorial guinea'),
    twenty: at('about twenty'), y1550: at('1550'), numbers: at('checks the numbers'), twice: at('twice as many'), colombia: at('colombia has'), argentina: at('argentina is'),
    france: at('france wakes up'), drops: at('drops the coffee'), africanFr: at('more than twenty african'), senegal: at('senegal'), drc: at('the biggest of them all'),
    haiti: at('add haiti'), biggestFr: at('one of the biggest countries on earth'), mostAfrica: at('most of it is in africa'),
    barely: at('some countries barely'), russia: at('russia grabs'), showing: at('showing off'), arabic: at('arabic merges'),
    swiss: at('and then theres switzerland'), terrible: at('terrible idea'), deNorth: at('germany takes the north'), frWest: at('france takes the west'),
    itSouth: at('italy takes the south'), romansh: at('whats left'), ofCourse: at('of course you do'),
    mainEvent: at('the main event'), english: at('english'), ukWakes: at('the united kingdom wakes'), decades: at('after'), shot: at('without firing'),
    problem: at('heres the problem'), didnt: at('didnt start in england'), angles: at('a tribe called the angles'), angeln: at('its called angeln'),
    farms: at('mostly farms'), landOf: at('land of the angles'), at1202: at('so at 1202'),
    looks: at('just when the world'), latin: at('remembers latin'), grewOut: at('all grew out'), exactly: at('exactly one place'), vatican: at('the vatican'),
    golf: at('golf courses'), by1203: at('so by 1203'), bed: at('go back to bed'),
  };
  T.decades = at('after', T.ukWakes);
  const END = lines[lines.length - 1].t1 + 2.5;
  const R = (country, n = 1) => { let k = 0; for (const r of RT) if (r.country === country && ++k === n) return r; return null; };

  // ---------------- assets ----------------
  const FL = await api.flags(['PT', 'ES', 'FR', 'RU', 'SA', 'GB', 'VA', 'CH', 'DE', 'IT', 'X-ANGELN']);
  const IMG = {}; for (const c of ['pt', 'br', 'es', 'mx', 'fr', 'cd', 'eg', 'sa', 'ch', 'gb', 'us', 'dk', 'va', 'ru', 'x-angeln']) IMG[c] = await api.image(`/assets/flags/${c}.png`);
  const LOOK = { alpha: 0.86, wave: 1.6, terrain: 0.32 };
  const WORLD = [-180, 180, -60, 75];
  const BB = (c) => (c === 'CH_DE' ? BBX.CHE : BBX[c]) || WORLD;   // each country gets its own flag, fitted to its mainland
  const BLOC = { POR: BL.POR, ESP: BL.ESP, FRA: [...BL.FRA, 'QUEBEC', 'WALLONIA', 'CH_FR'], RUS: BL.RUS, ARA: BL.ARA, ENG: BL.ENG.filter((c) => c !== 'SSD'), CAN: ['CAN'] };
  const SEED = { PRT: [-8.5, 39.6], ESP: [-3.7, 40.4], FRA: [2.3, 46.8], RUS: [37.6, 55.7], SAU: [45, 24], GBR: [-1.5, 52.5], ANG: [9.75, 54.7], VAT: [12.45, 41.9] };

  // ---------------- camera (16:9; globe = radius fraction) ----------------
  const pt1 = R('Portugal', 1), br = R('Brazil'), pt2 = R('Portugal', 2), es = R('Spain'), mx = R('Mexico'), cd = R('DR Congo');
  const eg1 = R('Egypt', 1), sa = R('Saudi Arabia'), eg2 = R('Egypt', 2), ch = R('Switzerland'), uk = R('UK'), us = R('USA'), an = R('Angeln'), dk = R('Denmark'), va = R('Vatican');
  const KEYS = [
    { t: 0, lon: -22, lat: 22, globe: 0.2, tilt: 0, drift: { pan: [5, 0], zoom: 2.5 } },
    { from: T.every - 0.2, t: T.every + 1.5, lon: 0, lat: 25, globe: 0.245, ease: 'soft', path: 'direct', drift: { pan: [5, 0], zoom: 2 } },
    // Portugal
    { from: T.portugal - 0.1, t: T.portugal + 1.1, lon: -8.2, lat: 39.6, span: 1500, tilt: 22, ease: 'dive', drift: { zoom: 2 } },
    { from: T.owns - 0.2, t: T.owns + 1.4, lon: -28, lat: -2, span: 11500, tilt: 10, ease: 'ref', rho: 1.2, drift: { zoom: 1.5 } },
    { from: T.mozambique - 0.2, t: T.mozambique + 1.0, lon: 5, lat: -8, span: 13500, tilt: 8, ease: 'soft', path: 'direct' },
    { from: T.macau - 0.3, t: T.four + 0.3, lon: 82, lat: 8, globe: 0.255, ease: 'soft', path: 'direct', drift: { pan: [2, 0] } },
    // Spain
    { from: T.spain - 0.1, t: T.spain + 1.3, lon: -3.7, lat: 40.2, span: 1700, tilt: 22, ease: 'ref', rho: 1.3, drift: { zoom: 2 } },
    { from: T.mexico - 0.2, t: T.mexico + 1.3, lon: -78, lat: 0, globe: 0.26, ease: 'ref', rho: 1.2, drift: { pan: [-1.5, 0] } },
    { from: T.numbers - 0.1, t: T.numbers + 1.0, lon: -60, lat: 8, globe: 0.235, ease: 'soft', path: 'direct', drift: { pan: [-4, 0], zoom: 2 } },
    // France
    { from: T.france - 0.1, t: T.france + 1.2, lon: 2.4, lat: 46.6, span: 1700, tilt: 20, ease: 'ref', rho: 1.3, drift: { zoom: 2 } },
    { from: T.africanFr - 0.2, t: T.africanFr + 1.4, lon: 12, lat: 2, span: 8800, tilt: 10, ease: 'ref', rho: 1.2, drift: { zoom: 1.5 } },
    { from: T.haiti - 0.2, t: T.haiti + 1.3, lon: -30, lat: 25, globe: 0.255, ease: 'soft', path: 'direct', drift: { pan: [1.5, 0] } },
    { from: T.mostAfrica - 0.2, t: T.mostAfrica + 0.9, lon: 12, lat: 5, span: 9500, tilt: 8, ease: 'soft', path: 'direct' },
    // Russia / Arabic
    { from: T.russia - 0.2, t: T.russia + 1.2, lon: 55, lat: 50, span: 7800, tilt: 12, ease: 'ref', rho: 1.2, drift: { zoom: 1.5 } },
    { from: T.arabic - 0.2, t: T.arabic + 1.2, lon: 22, lat: 24, span: 8000, tilt: 12, ease: 'ref', rho: 1.2, drift: { zoom: 1.5 } },
    // Switzerland
    { from: T.swiss - 0.1, t: T.swiss + 1.3, lon: 8.2, lat: 46.8, span: 380, tilt: 26, ease: 'dive', drift: { zoom: 2 } },
    { from: T.romansh - 0.2, t: T.romansh + 1.3, lon: 9.7, lat: 46.68, span: 170, tilt: 32, ease: 'soft', path: 'direct', drift: { zoom: 2 } },
    // English
    { from: T.english - 0.1, t: T.english + 1.4, lon: -40, lat: 35, globe: 0.245, ease: 'ref', rho: 1.2 },
    { from: T.ukWakes + 0.4, t: T.decades, lon: 40, lat: 5, globe: 0.245, ease: 'soft', path: 'direct', drift: { pan: [4, 0] } },
    // Angeln
    { from: T.problem - 0.1, t: T.problem + 1.0, lon: -1.5, lat: 53, span: 1300, tilt: 20, ease: 'ref', rho: 1.2 },
    { from: T.angles - 0.1, t: T.angles + 1.6, lon: 5, lat: 54.5, span: 1100, tilt: 18, ease: 'soft', path: 'direct', drift: { pan: [1, 0] } },
    { from: T.angeln - 0.2, t: T.angeln + 1.2, lon: 9.72, lat: 54.62, span: 45, tilt: 34, ease: 'dive', drift: { zoom: 2 } },
    { from: T.at1202 - 0.1, t: T.at1202 + 1.6, lon: -40, lat: 25, globe: 0.255, ease: 'ref', rho: 1.4, drift: { pan: [2, 0] } },
    // Vatican
    { from: T.latin - 0.1, t: T.latin + 1.3, lon: 6, lat: 43, span: 3600, tilt: 16, ease: 'ref', rho: 1.3, drift: { zoom: 1.5 } },
    { from: T.exactly - 0.1, t: T.exactly + 1.4, lon: 12.47, lat: 41.9, span: 60, tilt: 26, ease: 'dive', drift: { zoom: 2 } },
    { from: T.vatican - 0.15, t: T.vatican + 0.8, lon: 12.454, lat: 41.9025, span: 2.8, tilt: 34, ease: 'dive', drift: { zoom: 2 } },
    { from: T.by1203 - 0.1, t: T.by1203 + 1.8, lon: -20, lat: 10, globe: 0.255, ease: 'ref', rho: 1.4, drift: { pan: [2, 0] } },
    { from: T.bed - 0.3, t: END, lon: -10, lat: 15, globe: 0.22, ease: 'soft', path: 'direct', drift: { pan: [2, 0] } },
  ];
  // frame every voiced exchange so both speakers are on screen
  if (pt1) KEYS.push({ from: pt1.t0 - 0.5, t: pt1.t0 + 0.3, lon: -28, lat: 12, globe: 0.25, ease: 'soft', path: 'direct', drift: { pan: [-1, 0] } });
  if (uk) KEYS.push({ from: uk.t0 - 0.5, t: uk.t0 + 0.4, lon: -45, lat: 40, globe: 0.25, ease: 'soft', path: 'direct', drift: { pan: [-1, 0] } });
  if (an) { KEYS.push({ from: an.t0 - 0.6, t: an.t0 + 0.4, lon: 9.6, lat: 54.9, span: 420, tilt: 26, ease: 'dive', drift: { zoom: 2 } });
            KEYS.push({ from: T.looks - 0.1, t: T.looks + 1.2, lon: -10, lat: 35, globe: 0.25, ease: 'dive', drift: { pan: [2, 0] } }); }
  KEYS.sort((a, b) => (a.from ?? a.t) - (b.from ?? b.t));
  const cam = api.camera(KEYS);

  // ---------------- characters (voiced reactions, label above) ----------------
  let sd = 1; const fc = (o) => new FlagChar(Object.assign({ size: 0.085, seed: sd++ }, o));
  const say = (r, extra = 0.4) => r ? { talk: [[r.t0, r.t1]], label: [{ t0: r.t0, t1: r.t1 + extra, text: r.text }] } : {};
  const win = (rs, pre = 0.6, post = 0.6) => { const v = rs.filter(Boolean); return v.length ? [Math.min(...v.map((r) => r.t0)) - pre, Math.max(...v.map((r) => r.t1)) + post] : [0, 0]; };
  const chars = [];
  if (pt1) { const [a, b] = win([pt1, br, pt2]);
    chars.push(fc({ img: IMG.pt, lon: -9, lat: 12, t0: a, t1: b, expr: [[0, 'smug'], [br.t0, 'shocked'], [pt2.t0, 'nervous']], talk: [[pt1.t0, pt1.t1], [pt2.t0, pt2.t1]], label: [{ t0: pt1.t0, t1: pt1.t1 + 0.3, text: pt1.text }, { t0: pt2.t0, t1: pt2.t1 + 0.4, text: pt2.text }] }));
    chars.push(fc({ img: IMG.br, lon: -50, lat: -10, t0: a, t1: b, expr: [[0, 'neutral'], [br.t0, 'smug']], ...say(br) })); }
  if (es) { const [a, b] = win([es, mx]);
    chars.push(fc({ img: IMG.es, lon: -40, lat: 32, t0: a, t1: b, expr: [[0, 'confused'], [mx.t0, 'shocked']], ...say(es) }));
    chars.push(fc({ img: IMG.mx, lon: -102, lat: 23, t0: a, t1: b, expr: [[0, 'smug']], ...say(mx) })); }
  if (cd) { const [a, b] = win([cd]); chars.push(fc({ img: IMG.cd, lon: 23, lat: -3, t0: a, t1: b, expr: [[0, 'smug']], ...say(cd) })); }
  if (eg1) { const [a, b] = win([eg1, sa, eg2]);
    chars.push(fc({ img: IMG.eg, lon: 30, lat: 26.5, t0: a, t1: b, expr: [[0, 'angry'], [eg2.t0, 'smug']], talk: [[eg1.t0, eg1.t1], [eg2.t0, eg2.t1]], label: [{ t0: eg1.t0, t1: eg1.t1 + 0.3, text: eg1.text }, { t0: eg2.t0, t1: eg2.t1 + 0.4, text: eg2.text }] }));
    chars.push(fc({ img: IMG.sa, lon: 45, lat: 23, t0: a, t1: b, expr: [[0, 'smug']], ...say(sa) })); }
  if (ch) { const [a, b] = win([ch], 0.8); chars.push(fc({ img: IMG.ch, lon: 9.9, lat: 46.62, t0: a, t1: b, expr: [[0, 'neutral']], ...say(ch), size: 0.09 })); }
  if (uk) { const [a, b] = win([uk, us]);
    chars.push(fc({ img: IMG.gb, lon: -2, lat: 53, t0: a, t1: b, expr: [[0, 'happy'], [us.t0, 'shocked']], ...say(uk) }));
    chars.push(fc({ img: IMG.us, lon: -98, lat: 39, t0: a, t1: b, expr: [[0, 'angry']], ...say(us) })); }
  if (an) { const [a, b] = win([an, dk]);
    chars.push(fc({ img: IMG['x-angeln'], lon: 9.72, lat: 54.64, t0: a, t1: b, expr: [[0, 'nervous']], ...say(an), size: 0.09 }));
    chars.push(fc({ img: IMG.dk, lon: 9.35, lat: 55.25, t0: a, t1: b, expr: [[0, 'smug']], ...say(dk), size: 0.09 })); }
  if (va) { const [a, b] = win([va], 0.6, 1.2); chars.push(fc({ img: IMG.va, lon: 12.45, lat: 42.2, t0: a, t1: b, expr: [[0, 'smug']], ...say(va) })); }
  const captions = new Captions(caps, { y: 0.885, size: 0.042 });

  // ---------------- helpers ----------------
  const ramp = (t, a, d = 0.4) => clamp((t - a) / d);
  // a language bloc: countries take the owner's flag one by one (stagger), flowing from the owner's seed
  function bloc(st, t, codes, flagIdx, t0, stagger, seed, tOff = 1e9) {
    codes.forEach((c, i) => {
      const ti = t0 + i * stagger; if (t < ti || t > tOff + 0.6) return;
      let a = ramp(t, ti, 0.35); if (t > tOff) a *= 1 - ramp(t, tOff, 0.5);
      try { st.flagFill(c, flagIdx, LOOK.alpha * a, LOOK.wave, BB(c), LOOK.terrain); st.border(c, 1); if (t < ti + 0.3) st.flash(c, 0.5 * (1 - (t - ti) / 0.3)); } catch (e) {}
    });
  }
  // the midnight clock
  function clock(ctx, t) {
    let txt = '11:59', pm = 'PM';
    if (t >= T.midnight) { txt = '12:00'; pm = 'AM'; }
    if (t >= T.by1201 || (t >= T.owns && t < T.at1202)) txt = '12:01';
    if (t >= T.at1200 && t < T.owns) txt = '12:00';
    if (t >= T.at1202) txt = '12:02';
    if (t >= T.by1203) txt = '12:03';
    const flip = [T.midnight, T.by1201, T.at1200, T.owns, T.at1202, T.by1203].some((x) => t > x && t < x + 0.25);
    const x = W * 0.035, y = H * 0.06, fs = H * 0.065;
    ctx.save(); ctx.fillStyle = 'rgba(8,12,20,0.62)'; ctx.beginPath(); ctx.roundRect(x, y, fs * 4.05, fs * 1.45, fs * 0.25); ctx.fill();
    ctx.font = `${fs}px Archivo`; ctx.textBaseline = 'middle'; ctx.fillStyle = flip ? '#ffe14a' : '#ff5a4a'; ctx.shadowColor = flip ? '#ffd000' : '#ff2a2a'; ctx.shadowBlur = fs * 0.35;
    ctx.fillText(txt, x + fs * 0.3, y + fs * 0.75); ctx.shadowBlur = 0; ctx.font = `700 ${fs * 0.38}px Roboto`; ctx.fillStyle = '#ffffff'; ctx.fillText(pm, x + fs * 3.3, y + fs * 0.8);
    ctx.restore();
  }
  // leaderboard: biggest "countries" (km2), updates as blocs form
  function board(t) {
    const rows = [
      { n: 'Russia', f: 'ru', v: t > T.russia + 0.5 ? AREA.Russia : AREA.Russia0 },
      { n: 'Canada', f: null, v: t > T.ukWakes + 1 ? 0 : AREA.Canada },
      { n: 'China', f: null, v: AREA.China }, { n: 'USA', f: 'us', v: t > T.ukWakes + 1 ? 0 : AREA.USA }, { n: 'Brazil', f: 'br', v: t > T.owns + 0.5 ? 0 : AREA.Brazil },
      { n: 'Portugal', f: 'pt', v: t > T.four - 0.5 ? AREA.Portugal : t > T.owns + 0.5 ? AREA.Brazil + AREA.Portugal0 : AREA.Portugal0 },
      { n: 'Spain', f: 'es', v: t > T.twenty - 0.3 ? AREA.Spain : AREA.Spain0 },
      { n: 'France', f: 'fr', v: t > T.biggestFr - 0.3 ? AREA.France : AREA.France0 },
      { n: 'Saudi Arabia', f: 'sa', v: t > T.arabic + 0.8 ? AREA.Arabia : AREA.Saudi0 },
      { n: 'UK', f: 'gb', v: t > T.at1202 ? 0 : t > T.ukWakes + 1 ? AREA.UK : AREA.UK0 },
      { n: 'Angeln', f: 'x-angeln', v: t > T.at1202 ? AREA.Angeln : 0 },
    ];
    if (t > T.by1203 + 0.5) { for (const r of rows) if (['Portugal', 'Spain', 'France'].includes(r.n)) r.v = 0; rows.push({ n: 'Vatican', f: 'va', v: AREA.Vatican }); }
    return rows.filter((r) => r.v > 0).sort((a, b) => b.v - a.v).slice(0, 5);
  }
  const LBSHOW = [[T.four - 0.6, T.spain - 0.2], [T.twenty - 0.4, T.y1550 - 0.1], [T.biggestFr - 0.4, T.mostAfrica + 1.5], [T.showing - 0.6, T.arabic + 2.5], [T.decades - 0.3, T.problem - 0.2], [T.at1202 + 0.8, T.looks - 0.2], [T.by1203 + 1.0, T.bed - 0.4]];
  const TALK = RT.map((r) => [r.t0 - 0.4, r.t1 + 0.6]);
  const talking = (t) => TALK.some(([a, b]) => t > a && t < b);
  function leaderboard(ctx, t) {
    const win = LBSHOW.find(([a, b]) => t > a && t < b + 0.4); if (!win) return;
    // hide while a character speaks (deterministic fade, both directions)
    let hide = 0; for (const [a, b] of TALK) hide = Math.max(hide, clamp((t - a) / 0.3) * clamp((b + 0.3 - t) / 0.3));
    const a = clamp((t - win[0]) / 0.3) * (t > win[1] ? 1 - clamp((t - win[1]) / 0.4) : 1) * (1 - hide);
    if (a <= 0.01) return;
    // deterministic row slide: average rank over the last 0.4 s
    const rankAt = (tt) => { const m = {}; board(tt).forEach((r, i) => (m[r.n] = i)); return m; };
    const hist = [0, 0.1, 0.2, 0.3, 0.4].map((d) => rankAt(t - d));
    const rows = board(t), max = rows[0].v, x0 = W * 0.785, y0 = H * 0.1, rh = H * 0.07, bw = W * 0.2;
    ctx.save(); ctx.globalAlpha = a;
    ctx.fillStyle = 'rgba(8,12,20,0.6)'; ctx.beginPath(); ctx.roundRect(x0 - W * 0.012, y0 - H * 0.06, bw + W * 0.024, rh * rows.length + H * 0.075, H * 0.02); ctx.fill();
    ctx.font = `700 ${H * 0.026}px Roboto`; ctx.fillStyle = '#ffe14a'; ctx.textBaseline = 'middle'; ctx.fillText('BIGGEST COUNTRIES (km²)', x0, y0 - H * 0.03);
    rows.forEach((r, i) => {
      const py = y0 + rh * hist.reduce((s, m) => s + (m[r.n] ?? 5), 0) / hist.length;
      const w = bw * 0.62 * (r.v / max), y = py + rh * 0.1;
      ctx.fillStyle = r.n === 'Vatican' || r.n === 'Angeln' ? '#ffd34d' : 'rgba(255,255,255,0.85)'; ctx.fillRect(x0 + bw * 0.12, y, Math.max(4, w), rh * 0.62);
      if (r.f && IMG[r.f]) { const im = IMG[r.f], hh = rh * 0.5; ctx.drawImage(im, x0, y + rh * 0.06, hh * 1.5, hh); }
      ctx.fillStyle = '#ffffff'; ctx.font = `700 ${H * 0.024}px Roboto`; ctx.fillText(r.n, x0 + bw * 0.12 + Math.max(4, w) + W * 0.006, y + rh * 0.2);
      ctx.font = `500 ${H * 0.02}px Roboto`; ctx.fillStyle = '#cfd6e0'; ctx.fillText((r.v / 1e6).toFixed(1) + ' M', x0 + bw * 0.12 + Math.max(4, w) + W * 0.006, y + rh * 0.48);
    });
    ctx.restore();
  }
  function popBars(ctx, t) {   // Spain vs Mexico / Colombia / Argentina speakers
    if (t < T.numbers || t > T.spain + 60 || t > (es ? es.t0 - 0.2 : T.france)) return;
    const data = [['Mexico', 'mx', 130, T.twice], ['Colombia', null, 52, T.colombia], ['Spain', 'es', 48, T.numbers], ['Argentina', null, 46, T.argentina]];
    const a = clamp((t - T.numbers) / 0.3), x0 = W * 0.025, y0 = H * 0.25, rh = H * 0.085, bw = W * 0.13;
    ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = 'rgba(8,12,20,0.6)'; ctx.beginPath(); ctx.roundRect(x0 - W * 0.01, y0 - H * 0.07, bw + W * 0.1, rh * 4 + H * 0.09, H * 0.02); ctx.fill();
    ctx.font = `700 ${H * 0.028}px Roboto`; ctx.fillStyle = '#ffe14a'; ctx.textBaseline = 'middle'; ctx.font = `700 ${H * 0.022}px Roboto`; ctx.fillText('SPANISH SPEAKERS (millions)', x0, y0 - H * 0.035);
    data.forEach(([n, f, v, t0], i) => { const k = CEASE.cine(clamp((t - t0) / 0.6)), w = bw * (v / 130) * k, y = y0 + i * rh;
      if (k <= 0) return; ctx.fillStyle = n === 'Spain' ? '#c60b1e' : '#ffffff'; ctx.fillRect(x0 + W * 0.062, y, w, rh * 0.6);
      ctx.fillStyle = '#fff'; ctx.font = `700 ${H * 0.024}px Roboto`; ctx.fillText(n, x0, y + rh * 0.3); ctx.fillText(Math.round(v * k), x0 + W * 0.066 + w, y + rh * 0.3); });
    ctx.restore();
  }
  function coffee(ctx, t) {    // France drops the coffee
    if (t < T.france || t > T.drops + 1.5) return;
    const k = clamp((t - T.drops) / 0.7), x = W * 0.42, y = H * 0.3 + k * k * H * 0.45, rot = k * 2.2, a = t > T.drops + 1.1 ? 1 - (t - T.drops - 1.1) / 0.4 : clamp((t - T.france) / 0.3);
    ctx.save(); ctx.globalAlpha = Math.max(0, a); ctx.translate(x, y); ctx.rotate(rot); const s = H * 0.09;
    ctx.fillStyle = '#f4f1ea'; ctx.strokeStyle = '#222'; ctx.lineWidth = s * 0.05; ctx.beginPath(); ctx.moveTo(-s * 0.5, -s * 0.5); ctx.lineTo(s * 0.5, -s * 0.5); ctx.lineTo(s * 0.42, s * 0.5); ctx.lineTo(-s * 0.42, s * 0.5); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.arc(s * 0.58, 0, s * 0.2, -1.2, 1.2); ctx.stroke(); ctx.fillStyle = '#5a3418'; ctx.beginPath(); ctx.ellipse(0, -s * 0.45, s * 0.46, s * 0.08, 0, 0, 7); ctx.fill();
    if (k > 0) for (let i = 0; i < 6; i++) { ctx.fillStyle = 'rgba(90,52,24,0.85)'; ctx.beginPath(); ctx.arc(-s * 0.4 + i * s * 0.16, -s * (0.7 + 0.5 * k + (i % 2) * 0.2), s * 0.07, 0, 7); ctx.fill(); }
    ctx.restore();
  }
  function cows(ctx, camera, t) {
    if (t < T.farms - 0.1 || t > T.at1202) return;
    const pts = [[9.6, 54.62], [9.82, 54.66], [9.7, 54.72], [9.9, 54.7]];
    pts.forEach(([lo, la], i) => { const p = api.project(camera, lo, la); if (!p[2]) return; const k = clamp((t - T.farms - i * 0.12) / 0.25), s = H * 0.075 * k;
      ctx.save(); ctx.translate(p[0], p[1]); ctx.fillStyle = '#fff'; ctx.strokeStyle = '#111'; ctx.lineWidth = s * 0.08;
      ctx.beginPath(); ctx.ellipse(0, 0, s * 0.6, s * 0.35, 0, 0, 7); ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#111'; ctx.beginPath(); ctx.ellipse(-s * 0.15, -s * 0.05, s * 0.18, s * 0.12, 0.4, 0, 7); ctx.fill(); ctx.beginPath(); ctx.ellipse(s * 0.25, s * 0.08, s * 0.12, s * 0.1, 0, 0, 7); ctx.fill();
      ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.ellipse(s * 0.65, -s * 0.15, s * 0.2, s * 0.17, 0, 0, 7); ctx.fill(); ctx.stroke();
      for (const lx of [-0.35, -0.15, 0.15, 0.35]) { ctx.beginPath(); ctx.moveTo(lx * s, s * 0.3); ctx.lineTo(lx * s, s * 0.6); ctx.stroke(); }
      ctx.restore(); });
  }
  function nightGrade(ctx, t) {   // cold open at night, and back to bed at the end
    let a = 1 - ramp(t, T.by1201, 0.8); a = Math.max(a, ramp(t, T.bed, 1.2));
    if (a <= 0) return;
    ctx.save(); ctx.globalAlpha = 0.55 * a; ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = '#1b2a5a'; ctx.fillRect(0, 0, W, H); ctx.restore();
    ctx.save(); ctx.globalAlpha = 0.6 * a; for (let i = 0; i < 90; i++) { const x = ((Math.sin(i * 91.7) + 1) / 2) * W, y = ((Math.sin(i * 37.3) + 1) / 2) * H * 0.9; ctx.fillStyle = '#fff'; ctx.fillRect(x, y, 2, 2); } ctx.restore();
  }

  // ---------------- SFX (soft) ----------------
  const sfx = [];
  const S = (t, s, g) => sfx.push({ t, s, g });
  S(T.midnight, 'pop_soft', -12); S(T.by1201, 'whoosh_soft', -10);
  for (const k of ['portugal', 'owns', 'spain', 'mexico', 'france', 'africanFr', 'haiti', 'russia', 'arabic', 'swiss', 'english', 'problem', 'angeln', 'at1202', 'exactly', 'by1203'])
    S(T[k] - 0.1, ['angeln', 'exactly', 'swiss', 'portugal'].includes(k) ? 'whoosh_light' : 'whoosh_soft', -11);
  for (const k of ['four', 'twenty', 'biggestFr', 'decades', 'at1202', 'by1203']) S(T[k], 'pop_soft', -15);
  S(T.drops + 0.6, 'pop_soft', -13);

  return {
    duration: END, camera: cam, sfx, T,
    update(t, st) {
      st.params.baseBorder = 0.48;
      // cold-open preview: every bloc flickers on at 12:01, then clears
      if (t > T.by1201 && t < T.portugal - 0.3) {
        const a = Math.sin(clamp((t - T.by1201) / (T.portugal - 0.3 - T.by1201)) * Math.PI);
        for (const [codes, f] of [[BLOC.POR, FL.PT], [BLOC.ESP, FL.ES], [BLOC.FRA, FL.FR], [BLOC.ENG, FL.GB], [BLOC.ARA, FL.SA], [BLOC.RUS, FL.RU]])
          for (const c of codes) { try { st.flagFill(c, f, 0.75 * a, LOOK.wave, BB(c), LOOK.terrain); } catch (e) {} }
      }
      const lateOff = T.by1203 + 0.2;    // Latin blocs switch to the Vatican at the end
      // Portugal
      if (t > T.portugal) { try { st.flagFill('PRT', FL.PT, LOOK.alpha * ramp(t, T.portugal), LOOK.wave, BB('PRT'), LOOK.terrain); st.border('PRT', 1); } catch (e) {} }
      bloc(st, t, ['BRA'], FL.PT, T.owns + 0.2, 0, SEED.PRT, lateOff);
      bloc(st, t, ['AGO', 'MOZ', 'CPV', 'GNB', 'STP'], FL.PT, T.angola, 0.18, SEED.PRT, lateOff);
      bloc(st, t, ['TLS', 'MAC'], FL.PT, T.macau - 0.3, 0.2, SEED.PRT, lateOff);
      // Spain
      bloc(st, t, ['ESP'], FL.ES, T.spain, 0, SEED.ESP, lateOff);
      bloc(st, t, ['MEX', 'CUB', 'DOM', 'PRI'], FL.ES, T.mexico, 0.15, SEED.ESP, lateOff);
      bloc(st, t, ['GTM', 'HND', 'SLV', 'NIC', 'CRI', 'PAN'], FL.ES, T.central, 0.1, SEED.ESP, lateOff);
      bloc(st, t, ['COL', 'VEN', 'ECU', 'PER', 'BOL', 'CHL', 'ARG', 'URY', 'PRY'], FL.ES, T.south, 0.1, SEED.ESP, lateOff);
      bloc(st, t, ['GNQ'], FL.ES, T.eqg, 0, SEED.ESP, lateOff);
      // France
      bloc(st, t, ['FRA'], FL.FR, T.france, 0, SEED.FRA, lateOff);
      bloc(st, t, ['SEN', 'MLI', 'NER', 'BFA', 'GIN', 'CIV', 'BEN', 'TGO', 'CMR', 'TCD', 'CAF', 'GAB', 'COG', 'COD', 'RWA', 'BDI', 'DJI', 'MDG', 'COM', 'SYC'], FL.FR, T.africanFr + 0.3, 0.12, SEED.FRA, lateOff);
      bloc(st, t, ['HTI', 'QUEBEC', 'WALLONIA', 'CH_FR', 'LUX'], FL.FR, T.haiti, 0.22, SEED.FRA, lateOff);
      if (t > T.drc && t < T.haiti) { try { st.flash('COD', 0.35 + 0.25 * Math.sin((t - T.drc) * 8)); } catch (e) {} }
      // Russia, Arabic
      bloc(st, t, ['RUS', 'BLR', 'KAZ', 'KGZ'], FL.RU, T.russia, 0.18, SEED.RUS);
      bloc(st, t, ['SAU', 'YEM', 'OMN', 'ARE', 'QAT', 'BHR', 'KWT', 'IRQ', 'JOR', 'SYR', 'LBN', 'PSX', 'EGY', 'SDN', 'LBY', 'TUN', 'DZA', 'MAR', 'SAH', 'MRT', 'SOM'], FL.SA, T.arabic, 0.09, SEED.SAU);
      // Switzerland splits
      if (t > T.swiss && t < T.deNorth) { for (const c of ['CH_DE', 'CH_FR', 'CH_IT', 'CH_RM', 'CH_RM2']) try { st.flagFill(c, FL.CH, LOOK.alpha * ramp(t, T.swiss), LOOK.wave, BBX.CHE, LOOK.terrain); st.border(c, 1); } catch (e) {} }
      const dim = t > T.romansh ? 1 - 0.35 * ramp(t, T.romansh, 0.5) : 1;
      if (t > T.deNorth - 0.05 && t < T.mainEvent + 0.6) { st.flagFill('CH_DE', FL.DE, LOOK.alpha * dim, LOOK.wave, BB('CH_DE'), LOOK.terrain); st.flagFill('DEU', FL.DE, LOOK.alpha * dim * ramp(t, T.deNorth), LOOK.wave, BB('DEU'), LOOK.terrain); st.border('CH_DE', 1); if (t < T.deNorth + 0.3) st.flash('CH_DE', 0.6); }
      if (t > T.frWest - 0.05 && t < T.mainEvent + 0.6) { st.flagFill('CH_FR', FL.FR, LOOK.alpha * dim, LOOK.wave, BB('CH_FR'), LOOK.terrain); st.border('CH_FR', 1); if (t < T.frWest + 0.3) st.flash('CH_FR', 0.6); }
      if (t > T.itSouth - 0.05 && t < T.mainEvent + 0.6) { st.flagFill('CH_IT', FL.IT, LOOK.alpha * dim, LOOK.wave, BB('CH_IT'), LOOK.terrain); st.flagFill('ITA', FL.IT, LOOK.alpha * dim * ramp(t, T.itSouth), LOOK.wave, BB('ITA'), LOOK.terrain); st.border('CH_IT', 1); if (t < T.itSouth + 0.3) st.flash('CH_IT', 0.6); }
      if (t > T.deNorth && t < T.mainEvent) for (const c of ['CH_RM', 'CH_RM2']) { st.flagFill(c, FL.CH, LOOK.alpha, LOOK.wave, BB(c), LOOK.terrain); st.border(c, 1); if (t > T.romansh && t < T.romansh + 0.6) st.flash(c, 0.4 * Math.sin((t - T.romansh) * 10)); }
      if (t > T.romansh + 0.2 && t < T.mainEvent) for (const c of ['CH_RM', 'CH_RM2']) st.border(c, 1);
      // English -> then Angeln takes it over
      const engF = t > T.at1202 ? FL['X-ANGELN'] : FL.GB;
      if (t > T.english) { try { st.flagFill('GBR', engF, LOOK.alpha * ramp(t, T.english), LOOK.wave, BB('GBR'), LOOK.terrain); st.border('GBR', 1); } catch (e) {} }
      bloc(st, t, ['USA', 'CAN', 'AUS', 'NZL', 'IRL', 'NGA', 'KEN', 'ZAF', 'GHA', 'UGA', 'ZMB', 'ZWE', 'BWA', 'NAM', 'LBR', 'SLE', 'GMB', 'MWI', 'TZA', 'JAM', 'BHS', 'GUY', 'BLZ', 'PNG'], engF, T.ukWakes + 0.4, 0.1, SEED.GBR);
      if (t > T.angeln - 0.1) { st.flagFill('ANGELN', FL['X-ANGELN'], LOOK.alpha * ramp(t, T.angeln), LOOK.wave, BB('ANGELN'), LOOK.terrain); st.border('ANGELN', 1); if (t < T.angeln + 0.4) st.flash('ANGELN', 0.6); }
      // Vatican takes all Latin lands
      if (t > T.vatican - 0.1) { try { st.flagFill('VAT', FL.VA, LOOK.alpha, LOOK.wave, BB('VAT'), 0.2); st.border('VAT', 1); if (t < T.vatican + 0.5) st.flash('VAT', 0.8); } catch (e) {} }
      if (t > lateOff) {
        const latin = [...BLOC.POR, ...BLOC.ESP, ...BLOC.FRA.filter((c) => c !== 'QUEBEC'), 'QUEBEC', 'ITA', 'ROU', 'MDA', 'CH_IT', 'SMR'];
        latin.forEach((c, i) => { const ti = lateOff + 0.2 + (i % 12) * 0.08; if (t < ti) return; try { st.flagFill(c, FL.VA, LOOK.alpha * ramp(t, ti, 0.3), LOOK.wave, BB(c), LOOK.terrain); st.border(c, 1); } catch (e) {} });
      }
      // end: everyone goes back to bed (fills fade)
      if (t > T.bed) st.params.baseBorder = 0.48;
    },
    drawWorld(t, ctx, camera) {
      const L = (lon, lat, text, a, b, o = {}) => drawLabel(ctx, camera, lon, lat, text, t, a, b, Object.assign({ size: 0.024 }, o));
      mapTitle(ctx, camera, t, { text: 'Portugal', lon: -8.1, lat: 40.6, t0: T.portugal + 0.2, t1: T.owns, size: 0.045, rot: -4 });
      if (t > T.drive && t < T.at1200 + 0.3) {      // a road across Portugal
        const p0 = api.project(camera, -9.1, 38.75), p1 = api.project(camera, -7.0, 38.85), k = CEASE.cine(clamp((t - T.drive) / 1.0));
        if (p0[2] && p1[2]) { ctx.save(); ctx.strokeStyle = '#ffe14a'; ctx.lineWidth = H * 0.008; ctx.setLineDash([H * 0.02, H * 0.012]); ctx.beginPath(); ctx.moveTo(p0[0], p0[1]); ctx.lineTo(lerp(p0[0], p1[0], k), lerp(p0[1], p1[1], k)); ctx.stroke(); ctx.restore(); }
        L(-8.05, 37.9, '≈ 2.5 h', T.drive + 0.4, T.at1200, { size: 0.032, color: '#ffe14a' });
      }
      L(102, 24, 'MACAU', T.macau, T.four + 0.6, { size: 0.022, color: '#ffe08a' }); L(125.8, -7.5, 'EAST TIMOR', T.macau - 0.2, T.four + 0.6, { size: 0.022, color: '#ffe08a' });
      if (t > T.drc && t < T.haiti) glowRing(ctx, camera, t, { lon: 23.6, lat: -2.8, t0: T.drc, t1: T.haiti - 0.2, r: 0.045, color: '#ffb000' });
      labelChip(ctx, camera, t, { text: 'DR Congo · ~105 M people', lon: 23.6, lat: -2.8, t0: T.drc + 0.3, t1: T.haiti - 0.2, off: [0.1, -0.12], size: 0.02 });
      labelChip(ctx, camera, t, { text: 'France · ~68 M', lon: 2.3, lat: 46.8, t0: T.drc + 0.9, t1: T.haiti - 0.2, off: [-0.1, 0.05], size: 0.02, bg: '#1d3b8a', fg: '#fff' });
      labelChip(ctx, camera, t, { text: 'Romansh', lon: 9.95, lat: 46.62, t0: T.romansh + 0.3, t1: T.mainEvent - 0.2, off: [0.06, -0.12], size: 0.026 });
      mapTitle(ctx, camera, t, { text: 'Angeln', sub: 'Schleswig-Holstein, Germany', lon: 9.75, lat: 54.5, t0: T.angeln, t1: T.at1202, size: 0.05, rot: -4, subColor: '#ffffff' });
      if (t > T.angles + 0.3 && t < T.angeln) {    // the Angles sail from Angeln to Britain
        const k = CEASE.cine(clamp((t - T.angles - 0.3) / 1.6)), a = 1 - ramp(t, T.angeln - 0.3, 0.3);
        const P = []; for (let i = 0; i <= 40 * k; i++) { const u = i / 40, lo = lerp(9.6, -0.2, u), la = lerp(54.65, 53.2, u) + Math.sin(u * Math.PI) * 1.4; const p = api.project(camera, lo, la); if (p[2]) P.push(p); }
        if (P.length > 1) { ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = '#ffe14a'; ctx.lineWidth = H * 0.007; ctx.setLineDash([H * 0.022, H * 0.014]); ctx.lineCap = 'round'; ctx.shadowColor = 'rgba(0,0,0,0.5)'; ctx.shadowBlur = H * 0.01;
          ctx.beginPath(); P.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.stroke(); ctx.setLineDash([]);
          const [x2, y2] = P[P.length - 1], [x1, y1] = P[Math.max(0, P.length - 4)], an = Math.atan2(y2 - y1, x2 - x1), h = H * 0.03;
          ctx.beginPath(); ctx.moveTo(x2 - h * Math.cos(an - 0.5), y2 - h * Math.sin(an - 0.5)); ctx.lineTo(x2, y2); ctx.lineTo(x2 - h * Math.cos(an + 0.5), y2 - h * Math.sin(an + 0.5)); ctx.stroke(); ctx.restore(); }
        L(9.7, 55.4, 'ANGLES', T.angles + 0.3, T.angeln - 0.2, { size: 0.02, color: '#ffe08a' });
      }
      cows(ctx, camera, t);
      if (t > T.exactly && t < T.by1203) labelChip(ctx, camera, t, { text: 'Vatican City · 0.49 km²', lon: 12.4534, lat: 41.9029, t0: T.vatican, t1: T.by1203 - 0.1, off: [0.08, -0.14], size: 0.028 });
      for (const c of chars) c.draw(ctx, t, camera);
    },
    drawHud(t, ctx) {
      nightGrade(ctx, t);
      vignette(ctx, W, H, 0.35);
      clock(ctx, t);
      leaderboard(ctx, t);
      counter(ctx, t, W, H, { from: 1, to: 92, prefix: '×', label: 'bigger than Portugal', t0: T.ninety - 0.05, t1: T.angola - 0.2, x: 0.5, y: 0.2, size: 0.075, dur: 0.8 });
      counter(ctx, t, W, H, { from: 1, to: 20, label: 'countries', t0: T.twenty - 0.05, t1: T.y1550 - 0.1, x: 0.5, y: 0.2, size: 0.075, dur: 0.8, color: '#ffd34d' });
      yearStamp(ctx, t, W, H, { text: '1550', t0: T.y1550 - 0.1, t1: T.numbers - 0.2, y: 0.32, size: 0.13, color: '#f4ead8' });
      popBars(ctx, t);
      coffee(ctx, t);
      glowWord(ctx, t, W, H, { text: 'EMPIRE RESTORED', t0: T.decades - 0.05, t1: (uk ? uk.t0 : T.problem) - 0.3, y: 0.22, size: 0.055, tilt: -4, glow: '#2f6bff' });
      glowWord(ctx, t, W, H, { text: 'LATIN', t0: T.latin + 0.15, t1: T.exactly - 0.2, y: 0.3, size: 0.12, tilt: 4, glow: '#ffbf2a' });
      captions.draw(ctx, t, W, H);
    },
  };
}

// HORIZON — "Imagine that every country on Earth can only keep the land it sees from the top of its tallest building."
// Real 3D towers (Sketchfab CC-BY glTF; Tour Odéon built in three.js) rise out of the globe at their true locations.
// From each top a horizon ring (3.57·√h km) expands; the country fades outside it, neighbours' land inside it
// switches flag. Flag characters react (voiced).
import { makeProps3D, buildTourOdeon } from '/engine/web/props3d.js';

export async function build(api) {
  const { S2 } = api;
  const { FlagChar, Captions, drawLabel, clamp, lerp, smooth } = S2;
  const W = api.W, H = api.H, PR = '/projects/horizon/';
  const get = async (f) => (await fetch(PR + f)).json();
  const words = await get('audio/script_words.json'), caps = await get('audio/captions.json'), lines = await get('audio/lines.json');
  const RT = await get('audio/reactions_timed.json');
  const E = (i) => lines[i].t1, S = (i) => lines[i].t0;
  const A = (i) => Math.max(E(i), ...RT.filter((r) => r.after_line === i).map((r) => r.t1)) + 0.05;
  const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
  const at = (w, after = 0) => { for (const x of words) if (x.t0 >= after && norm(x.w) === norm(w)) return x.t0; throw new Error('word ' + w); };
  const T = {
    russia: at('Russia', S(1)), stpete: at('Saint', S(1)), shrinks: at('shrinks', S(1)), loses: at('loses', S(1)), moscow: at('Moscow', S(1)),
    america: at('America', S(2)), climbs: at('climbs', S(2)), wtc: at('World', S(2)), circle: at('circle', S(2)), ny: at('New', S(2)),
    asia: at('Asia', S(3)), seoul: at('Seouls', S(3)), sees3: at('sees', S(3)), border: at('border', S(3)), bite: at('bite', S(3)),
    riviera: at('Riviera', S(4)), monaco: at('Monacos', S(4)), nice: at('Nice', S(4)), france: at('Frances', S(4)), paris: at('Paris', S(4)), belongs: at('belongs', S(4)),
    winner: at('winner', S(5)), vatican: at('Vatican', S(5)),
    italy: at('Italys', S(6)), milan: at('Milan', S(6)), dome: at('dome', S(6)), swallows: at('swallows', S(6)), rome: at('Rome', S(6)),
    uae: at('UAE', S(7)), tallestB: at('tallest', S(7)), sees7: at('sees', S(7)), capital: at('capital', S(7)),
  };
  const R = (c) => RT.find((r) => r.country === c);
  const END = Math.max(E(7), RT[RT.length - 1].t1) + 1.6;

  // ---------------- towers ----------------
  const hor = (hKm) => 3.57 * Math.sqrt(hKm * 1000);
  const TW = {
    lakhta: { lon: 30.178, lat: 59.987, h: 0.462, url: '/assets/models/lakhta_center/scene.gltf', name: 'Lakhta Center', rot: 20, keepRadius: 0.12 },
    owtc: { lon: -74.0134, lat: 40.713, h: 0.541, url: '/assets/models/one_wtc/scene.gltf', name: 'One World Trade Center', rot: 30 },
    lotte: { lon: 127.1025, lat: 37.5126, h: 0.555, url: '/assets/models/lotte_world_tower/scene.gltf', name: 'Lotte World Tower', rot: 0 },
    odeon: { lon: 7.4337, lat: 43.7466, h: 0.170, build: buildTourOdeon, name: 'Tour Odéon', rot: 200, hookScale: 0.1 },
    vatican: { lon: 12.4534, lat: 41.9022, h: 0.1366, url: '/assets/models/st_peters_vatican/scene.gltf', name: "St Peter's", rot: 180, fixedKm: 9, hookScale: 0.0 },
    burj: { lon: 55.2744, lat: 25.1972, h: 0.828, url: '/assets/models/burj_khalifa/scene.gltf', name: 'Burj Khalifa', rot: 0 },
  };
  for (const k in TW) TW[k].r = hor(TW[k].h);
  const P3 = await makeProps3D(api, { exaggeration: 300 });
  for (const [k, o] of Object.entries(TW)) await P3.add(k, { url: o.url, build: o.build, lon: o.lon, lat: o.lat, heightKm: o.h, rotDeg: o.rot, keepAbove: o.keepAbove, keepRadius: o.keepRadius });

  // ---------------- flags / shapes ----------------
  const FC = { RUS: 'ru', USA: 'us', CAN: 'ca', KOR: 'kr', PRK: 'kp', MCO: 'mc', FRA: 'fr', VAT: 'va', ITA: 'it', ARE: 'ae' };
  const FL = await api.flags(Object.values(FC).map((c) => c.toUpperCase()));
  const IMG = {}; for (const [k, c] of Object.entries(FC)) IMG[k] = await api.image(`/assets/flags/${c}.png`);
  const SH = api.manifest.shapes, LOOK = { alpha: 0.86, wave: 1.8, terrain: 0.3 };
  const ringArea = (r) => { let a = 0; for (let i = 0; i < r.length; i++) { const [x1, y1] = r[i], [x2, y2] = r[(i + 1) % r.length]; a += x1 * y2 - x2 * y1; } return Math.abs(a / 2); };
  const BBX = {}; for (const k of Object.keys(SH)) { if (!SH[k].length) continue; const m = SH[k].reduce((a, b) => (ringArea(b) > ringArea(a) ? b : a)); let a = 1e9, b = -1e9, c = 1e9, d = -1e9; for (const [lo, la] of m) { a = Math.min(a, lo); b = Math.max(b, lo); c = Math.min(c, la); d = Math.max(d, la); } BBX[k] = [a, b, c, d]; }
  BBX.RUS = [27, 180, 41, 78]; BBX.USA = [-125, -66, 24, 50]; BBX.FRA = [-5, 9.6, 41.3, 51.2];
  const BB = (k) => BBX[k] || [-180, 180, -60, 80];

  // ---------------- camera (9:16) ----------------
  const cam = api.camera([
    { t: 0, lon: 25, lat: 42, globe: 0.5, drift: { pan: [4, 0] } },
    { from: 0.3, t: E(0) - 0.4, lon: 38, lat: 44, globe: 0.56, ease: 'soft', path: 'direct' },
    { from: E(0) - 0.3, t: T.stpete + 0.4, lon: 30.3, lat: 59.55, span: 700, tilt: 38, ease: 'dive', drift: { zoom: 1.2 } },
    { from: T.loses - 0.5, t: T.moscow + 0.3, lon: 34.5, lat: 57.4, span: 1700, tilt: 26, ease: 'soft', path: 'direct', drift: { zoom: 0.8 } },
    { from: A(1), t: T.wtc + 0.2, lon: -74.0, lat: 40.25, span: 700, tilt: 38, ease: 'ref', rho: 1.5, drift: { zoom: 1.2 } },
    { from: T.circle - 0.1, t: T.ny + 0.6, lon: -78.5, lat: 41.5, span: 2600, tilt: 18, ease: 'soft', path: 'direct', drift: { zoom: 0.8 } },
    { from: A(2), t: T.seoul + 0.2, lon: 127.0, lat: 37.55, span: 720, tilt: 38, ease: 'ref', rho: 1.4, drift: { zoom: 1.2 } },
    { from: T.border - 0.3, t: T.bite + 0.2, lon: 126.8, lat: 37.85, span: 640, tilt: 34, ease: 'soft', path: 'direct', drift: { zoom: 1.0 } },
    { from: A(3), t: T.monaco + 0.2, lon: 7.35, lat: 43.55, span: 380, tilt: 40, ease: 'ref', rho: 1.4, drift: { zoom: 1.2 } },
    { from: T.france - 0.2, t: T.paris + 0.2, lon: 4.5, lat: 46.4, span: 1500, tilt: 18, ease: 'soft', path: 'direct' },
    { from: T.belongs - 0.2, t: T.belongs + 0.9, lon: 7.25, lat: 43.6, span: 360, tilt: 38, ease: 'soft', path: 'direct', drift: { zoom: 1.0 } },
    { from: A(4), t: T.vatican + 0.2, lon: 12.45, lat: 41.75, span: 330, tilt: 40, ease: 'ref', rho: 1.4, drift: { zoom: 1.5 } },
    { from: T.italy - 0.1, t: T.milan + 0.3, lon: 10.8, lat: 43.6, span: 1250, tilt: 20, ease: 'soft', path: 'direct' },
    { from: T.dome - 0.2, t: T.swallows + 0.5, lon: 12.45, lat: 41.72, span: 320, tilt: 40, ease: 'soft', path: 'direct', drift: { zoom: 1.0 } },
    { from: A(6), t: T.uae + 0.3, lon: 55.15, lat: 24.95, span: 620, tilt: 38, ease: 'ref', rho: 1.4, drift: { zoom: 1.0 } },
    { from: T.capital - 0.6, t: T.capital + 0.6, lon: 54.85, lat: 24.65, span: 560, tilt: 32, ease: 'soft', path: 'direct', drift: { zoom: 0.8 } },
  ]);

  // ---------------- characters ----------------
  let sd = 1; const fc = (o) => new FlagChar(Object.assign({ size: 0.12, seed: sd++ }, o));
  const say = (r, extra = 0.4) => (r ? { talk: [[r.t0, r.t1]], label: [{ t0: r.t0, t1: r.t1 + extra, text: r.text }] } : {});
  const ru = R('Russia'), ca = R('Canada'), nk = R('North Korea'), fr = R('France'), it = R('Italy'), ae = R('UAE');
  const chars = [
    fc({ img: IMG.RUS, lon: 41.0, lat: 54.6, t0: T.moscow - 0.2, t1: ru.t1 + 0.5, refSpan: 1700, expr: [[0, 'shocked'], [ru.t0, 'sad']], ...say(ru) }),
    fc({ img: IMG.CAN, lon: -79.0, lat: 45.6, t0: T.ny - 0.1, t1: ca.t1 + 0.5, refSpan: 2600, expr: [[0, 'neutral'], [ca.t0, 'celebrating']], ...say(ca) }),
    fc({ img: IMG.PRK, lon: 126.1, lat: 39.25, t0: T.bite - 0.1, t1: nk.t1 + 0.5, refSpan: 640, expr: [[0, 'shocked'], [nk.t0, 'angry']], ...say(nk) }),
    fc({ img: IMG.FRA, lon: 6.85, lat: 44.05, t0: T.belongs + 0.3, t1: fr.t1 + 0.5, refSpan: 360, expr: [[0, 'shocked'], [fr.t0, 'angry']], ...say(fr) }),
    fc({ img: IMG.ITA, lon: 12.95, lat: 42.18, t0: T.swallows, t1: it.t1 + 0.5, refSpan: 320, expr: [[0, 'shocked'], [it.t0, 'sad']], ...say(it) }),
    fc({ img: IMG.ARE, lon: 54.0, lat: 23.75, t0: T.capital - 0.2, t1: END + 1, refSpan: 560, expr: [[0, 'confused']], ...say(ae, 1.2) }),
  ];
  const captions = new Captions(caps);

  // ---------------- helpers ----------------
  const D2R = Math.PI / 180, R_KM = 6371;
  const proj = (camera, lo, la) => api.project(camera, lo, la);
  const back = (x) => { const c = 1.7; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
  const kmPx = (camera, lo, la, km) => { const a = proj(camera, lo, la), b = proj(camera, lo + km / (111.32 * Math.cos(la * D2R)), la); return Math.hypot(b[0] - a[0], b[1] - a[1]); };
  function circleLL(lon, lat, rKm, n = 96) {   // small circle on the sphere
    const out = [], d = rKm / R_KM, la1 = lat * D2R, lo1 = lon * D2R;
    for (let i = 0; i <= n; i++) { const b = i / n * Math.PI * 2;
      const la2 = Math.asin(Math.sin(la1) * Math.cos(d) + Math.cos(la1) * Math.sin(d) * Math.cos(b));
      const lo2 = lo1 + Math.atan2(Math.sin(b) * Math.sin(d) * Math.cos(la1), Math.cos(d) - Math.sin(la1) * Math.sin(la2));
      out.push([lo2 / D2R, la2 / D2R]); }
    return out;
  }
  function pathLL(camera, ring, P = new Path2D()) { let first = true; for (const [lo, la] of ring) { const q = proj(camera, lo, la); if (first) { P.moveTo(q[0], q[1]); first = false; } else P.lineTo(q[0], q[1]); } P.closePath(); return P; }
  function shapePath(camera, code) { const P = new Path2D(); for (const r of SH[code] || []) pathLL(camera, r, P); return P; }
  // the country fades to grey outside its horizon circle
  function dimOutside(ctx, camera, code, k, tw, rKm) {
    if (k <= 0) return;
    const P = shapePath(camera, code); pathLL(camera, circleLL(tw.lon, tw.lat, rKm).slice().reverse(), P);
    ctx.save(); ctx.globalAlpha = 0.78 * k; ctx.fillStyle = '#20252b'; ctx.fill(P, 'evenodd'); ctx.restore();
  }
  // a neighbour's land inside the circle takes the winner's flag
  function flagInside(ctx, camera, code, img, k, tw, rKm) {
    if (k <= 0) return;
    const c = pathLL(camera, circleLL(tw.lon, tw.lat, rKm)), s = shapePath(camera, code);
    const pts = circleLL(tw.lon, tw.lat, rKm, 24).map(([lo, la]) => proj(camera, lo, la));
    const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    ctx.save(); ctx.clip(c); ctx.clip(s); ctx.globalAlpha = 0.85 * k;
    const w = x1 - x0, h = w * img.height / img.width; ctx.drawImage(img, x0, (y0 + y1) / 2 - h / 2, w, Math.max(h, y1 - y0));
    ctx.globalAlpha = k; ctx.strokeStyle = '#fff'; ctx.lineWidth = W * 0.003; ctx.stroke(s); ctx.restore();
  }
  // glowing horizon ring that expands from the tower, with its radius label
  function ring(ctx, camera, tw, t, t0, t1, o = {}) {
    if (t < t0 || t > t1 + 0.4) return 0;
    const k = smooth(clamp((t - t0) / (o.dur || 1.0))), a = t > t1 ? 1 - clamp((t - t1) / 0.4) : 1, rKm = tw.r * Math.max(k, 0.02);
    const P = pathLL(camera, circleLL(tw.lon, tw.lat, rKm));
    ctx.save(); ctx.globalAlpha = a;
    ctx.fillStyle = 'rgba(255,240,160,0.10)'; ctx.fill(P);
    ctx.shadowColor = '#ffe27a'; ctx.shadowBlur = W * 0.02; ctx.strokeStyle = '#fff3b0'; ctx.lineWidth = W * 0.006; ctx.setLineDash([W * 0.018, W * 0.01]); ctx.lineDashOffset = -t * W * 0.03; ctx.stroke(P);
    ctx.setLineDash([]); ctx.shadowBlur = 0;
    // radius label below the ring: gold Playfair numerals, soft dark halo (house map-label style)
    if (k > 0.6) { const e = circleLL(tw.lon, tw.lat, tw.r * 1.22, 4)[2], q = proj(camera, e[0], e[1]), fs = W * 0.046;
      ctx.globalAlpha = a * clamp((k - 0.6) / 0.3); ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.font = `800 ${fs * 0.9}px Lexend`; ctx.shadowColor = 'rgba(0,0,0,0.85)'; ctx.shadowBlur = fs * 0.45; ctx.fillStyle = '#ffd76a';
      ctx.fillText(`${Math.round(tw.r)} km`, q[0], q[1]); ctx.shadowBlur = fs * 0.2; ctx.fillText(`${Math.round(tw.r)} km`, q[0], q[1]);
      ctx.font = `600 ${fs * 0.42}px Lexend`; ctx.letterSpacing = `${fs * 0.08}px`; ctx.fillStyle = '#ffffff'; ctx.fillText('HORIZON', q[0], q[1] - fs * 0.78); ctx.letterSpacing = '0px'; }
    ctx.restore();
    return k;
  }
  function pin(ctx, camera, lon, lat, text, t, t0, t1, o = {}) {   // city dot + Playfair label (red cross when lost)
    if (t < t0 || t > t1 + 0.3) return;
    const q = proj(camera, lon, lat); if (!q[2]) return;
    const a = clamp((t - t0) / 0.25) * (t > t1 ? 1 - clamp((t - t1) / 0.3) : 1), s = W * 0.011, fs = W * 0.038, sp = 0.25 * (1 - smooth(clamp((t - t0) / 0.5)));
    ctx.save(); ctx.globalAlpha = a;
    ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = s * 1.2;
    ctx.fillStyle = '#ffffff'; ctx.beginPath(); ctx.arc(q[0], q[1], s * 1.35, 0, 7); ctx.fill();
    ctx.fillStyle = o.lost ? '#e5392d' : '#1d2733'; ctx.beginPath(); ctx.arc(q[0], q[1], s * 0.75, 0, 7); ctx.fill();
    ctx.font = `700 ${fs}px Playfair`; ctx.letterSpacing = `${fs * (0.03 + sp)}px`; ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
    ctx.shadowColor = 'rgba(0,0,0,0.85)'; ctx.shadowBlur = fs * 0.35; ctx.fillStyle = '#ffffff'; ctx.fillText(text, q[0], q[1] - s * 2.4); ctx.letterSpacing = '0px';
    if (o.lostAt && t > o.lostAt) { const k = clamp((t - o.lostAt) / 0.25), L = s * 2.2 * k; ctx.shadowBlur = s; ctx.strokeStyle = '#ff3b2f'; ctx.lineWidth = s * 0.5; ctx.lineCap = 'round';
      ctx.beginPath(); ctx.moveTo(q[0] - L, q[1] - L); ctx.lineTo(q[0] + L, q[1] + L); ctx.moveTo(q[0] + L, q[1] - L); ctx.lineTo(q[0] - L, q[1] + L); ctx.stroke(); }
    ctx.restore();
  }
  // tower name tag floating above the top
  function tag(ctx, camera, key, st, t, t0, t1) {   // landmark title: Playfair name + gold height, gold leader line to the top
    if (t < t0 || t > t1 + 0.3) return;
    const q = P3.topScreen(camera, key, st); if (!q[2]) return;
    const a = clamp((t - t0) / 0.3) * (t > t1 ? 1 - clamp((t - t1) / 0.3) : 1), fs = W * 0.05, sp = 0.3 * (1 - smooth(clamp((t - t0) / 0.6)));
    const y = Math.max(fs * 2.6, q[1] - fs * 1.9), lead = clamp((t - t0) / 0.35);
    ctx.save(); ctx.globalAlpha = a;
    ctx.strokeStyle = '#ffd76a'; ctx.lineWidth = W * 0.0025; ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = W * 0.006;
    ctx.beginPath(); ctx.moveTo(q[0], q[1] - fs * 0.15); ctx.lineTo(q[0], lerp(q[1] - fs * 0.15, y + fs * 0.62, lead)); ctx.stroke();
    ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
    ctx.font = `800 ${fs}px Playfair`; ctx.letterSpacing = `${fs * (0.02 + sp)}px`; ctx.shadowColor = 'rgba(0,0,0,0.85)'; ctx.shadowBlur = fs * 0.4; ctx.fillStyle = '#ffffff';
    ctx.fillText(TW[key].name, q[0], y);
    ctx.font = `600 ${fs * 0.42}px Lexend`; ctx.letterSpacing = `${fs * 0.1}px`; ctx.fillStyle = '#ffd76a'; ctx.shadowBlur = fs * 0.3;
    ctx.fillText(`${Math.round(TW[key].h * 1000)} M TALL`, q[0], y + fs * 0.55); ctx.letterSpacing = '0px';
    ctx.restore();
  }
  // per-beat tower state: rise with overshoot, scaled to the view so it always reads as a landmark
  const BEAT = {
    lakhta: [T.stpete - 0.3, A(1)], owtc: [T.wtc - 0.3, A(2)], lotte: [T.seoul - 0.3, A(3)],
    odeon: [T.monaco - 0.2, A(4)], vatican: [T.vatican - 0.1, A(6)], burj: [T.uae, END + 1],
  };
  const TAGEND = { lakhta: T.moscow - 0.2, owtc: T.ny, lotte: T.bite - 0.2, odeon: T.belongs - 0.2, vatican: T.swallows, burj: T.capital - 0.4 };
  function towerStates(t, camera) {
    const out = {}, screenKm = H / api.pxPerKm(camera);
    for (const [k, [t0, t1]] of Object.entries(BEAT)) {
      let rise = 0;
      if (t < E(0) + 0.6) rise = back(clamp((t - 0.9 - Object.keys(BEAT).indexOf(k) * 0.22) / 0.7)) * (1 - smooth(clamp((t - E(0) + 0.2) / 0.5)));   // hook: all rise on the globe
      if (t >= t0 && t <= t1 + 0.6) rise = Math.max(rise, back(clamp((t - t0) / 0.8)) * (t > t1 ? 1 - smooth(clamp((t - t1) / 0.6)) : 1));
      if (rise <= 0.001) continue;
      const hook = t < E(0) + 0.6 && !(t >= t0);
      const showKm = hook ? screenKm * (TW[k].hookScale ?? 0.22) : (TW[k].fixedKm ?? Math.min(screenKm * 0.27, 3.2 * TW[k].r));
      if (showKm <= 0) continue;
      out[k] = { rise, exag: showKm / TW[k].h };
    }
    return out;
  }

  // ---------------- sound ----------------
  const sfx = [{ t: 0.9, s: 'whoosh_soft', g: -16 }];
  for (const tt of [T.stpete, T.wtc, T.seoul, T.monaco, T.vatican, T.uae]) sfx.push({ t: tt - 0.2, s: 'whoosh_light', g: -14 }, { t: tt + 0.45, s: 'land', g: -15 });
  for (const tt of [T.shrinks, T.circle, T.sees3, T.nice, T.dome, T.sees7]) sfx.push({ t: tt, s: 'whoosh_soft', g: -16 });
  sfx.push({ t: T.bite, s: 'pop_soft', g: -13 }, { t: T.belongs, s: 'pop_soft', g: -13 }, { t: T.swallows, s: 'pop_soft', g: -13 }, { t: T.moscow, s: 'pop_soft', g: -14 });

  return {
    duration: END, camera: cam, sfx, T,
    update(t, st) {
      st.params.baseBorder = 0.45;
      const flagIn = (c, t0, t1 = 1e9, a = 1) => { if (t < t0 || t > t1 + 0.5) return; const k = smooth(clamp((t - t0) / 0.35)) * (t > t1 ? 1 - smooth(clamp((t - t1) / 0.5)) : 1); st.flagFill(c, FL[FC[c].toUpperCase()], LOOK.alpha * a * k, LOOK.wave, BB(c), LOOK.terrain); st.border(c, 1); };
      flagIn('RUS', T.russia - 0.2, A(1)); flagIn('USA', T.america - 0.2, A(2)); flagIn('CAN', T.ny, A(2), 0.9);
      flagIn('KOR', T.asia, A(3)); flagIn('PRK', T.border - 0.2, A(3), 0.9);
      flagIn('MCO', T.riviera, A(4)); flagIn('FRA', T.nice - 0.3, A(4), 0.8);
      flagIn('VAT', T.winner, A(6)); flagIn('ITA', T.italy - 0.2, A(6), 0.85);
      flagIn('ARE', T.uae - 0.2, END + 1);
    },
    drawWorld(t, ctx, camera) {
      // ---- Russia: ring at St Petersburg, the rest of Russia fades, Moscow lost
      const kRu = ring(ctx, camera, TW.lakhta, t, T.stpete + 0.6, A(1), { dur: 1.1 });
      dimOutside(ctx, camera, 'RUS', smooth(clamp((t - T.shrinks) / 0.8)) * (t < A(1) + 0.4 ? 1 : 0), TW.lakhta, TW.lakhta.r * kRu);
      pin(ctx, camera, 37.62, 55.75, 'Moscow', t, T.loses - 0.3, A(1), { lost: true, lostAt: T.moscow });
      // ---- USA
      const kUs = ring(ctx, camera, TW.owtc, t, T.wtc + 0.6, A(2), { dur: 1.0 });
      dimOutside(ctx, camera, 'USA', smooth(clamp((t - T.circle + 0.3) / 0.8)) * (t < A(2) + 0.4 ? 1 : 0), TW.owtc, TW.owtc.r * kUs);
      // ---- Korea: the ring crosses the border and bites the North
      const kKr = ring(ctx, camera, TW.lotte, t, T.sees3, A(3), { dur: 1.1 });
      flagInside(ctx, camera, 'PRK', IMG.KOR, smooth(clamp((t - T.bite + 0.1) / 0.5)) * (t < A(3) + 0.4 ? 1 : 0), TW.lotte, TW.lotte.r * kKr);
      pin(ctx, camera, 126.55, 37.97, 'Kaesong', t, T.border, A(3));
      // ---- Monaco takes Nice
      const kMc = ring(ctx, camera, TW.odeon, t, T.monaco + 0.6, A(4), { dur: 1.0 });
      flagInside(ctx, camera, 'FRA', IMG.MCO, smooth(clamp((t - T.belongs) / 0.5)) * (t < A(4) + 0.4 ? 1 : 0), TW.odeon, TW.odeon.r * kMc);
      pin(ctx, camera, 7.262, 43.71, 'Nice', t, T.nice - 0.1, A(4));
      pin(ctx, camera, 2.35, 48.86, 'Paris', t, T.paris - 0.1, T.belongs);
      // ---- Vatican swallows Rome
      const kVa = ring(ctx, camera, TW.vatican, t, T.dome, A(6), { dur: 0.9 });
      flagInside(ctx, camera, 'ITA', IMG.VAT, smooth(clamp((t - T.swallows) / 0.6)) * (t < A(6) + 0.4 ? 1 : 0), TW.vatican, TW.vatican.r * kVa);
      pin(ctx, camera, 9.19, 45.46, 'Milan', t, T.milan - 0.1, T.dome);
      pin(ctx, camera, 12.50, 41.89, 'Rome', t, T.rome - 0.1, A(6));
      // ---- UAE: 103 km is not enough for Abu Dhabi (122 km)
      ring(ctx, camera, TW.burj, t, T.sees7, END + 1, { dur: 1.0 });
      pin(ctx, camera, 54.37, 24.47, 'Abu Dhabi', t, T.capital - 0.3, END + 1, { lost: true });
      // ---- 3D towers + name tags
      const ts = towerStates(t, camera);
      P3.draw(ctx, camera, ts);
      for (const k of Object.keys(BEAT)) if (ts[k] && t > BEAT[k][0] + 0.5) tag(ctx, camera, k, ts[k], t, BEAT[k][0] + 0.5, TAGEND[k]);
      for (const c of chars) c.draw(ctx, t, camera);
    },
    drawHud(t, ctx) {
      // hook title: small gold kicker + two Playfair lines, a gold rule draws on underneath
      if (t < E(0) + 0.4) { const a = clamp((t - 0.25) / 0.35) * (t > E(0) ? 1 - clamp((t - E(0)) / 0.4) : 1), fs = W * 0.068, rise = (1 - smooth(clamp((t - 0.25) / 0.6))) * H * 0.02;
        ctx.save(); ctx.globalAlpha = a; ctx.translate(W / 2, H * 0.135 + rise); ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
        ctx.shadowColor = 'rgba(0,0,0,0.75)'; ctx.shadowBlur = fs * 0.45;
        ctx.font = `600 ${fs * 0.34}px Lexend`; ctx.letterSpacing = `${fs * 0.16}px`; ctx.fillStyle = '#ffd76a'; ctx.fillText('THE NEW RULE', 0, -fs * 1.05);
        ctx.letterSpacing = `${fs * 0.01}px`; ctx.font = `800 ${fs}px Playfair`; ctx.fillStyle = '#ffffff';
        ctx.fillText('Your tallest building', 0, 0); ctx.font = `italic 700 ${fs}px Playfair`; ctx.fillText('is your border', 0, fs * 1.12);
        const L = W * 0.34 * smooth(clamp((t - 0.8) / 0.6)); ctx.shadowBlur = 0; ctx.strokeStyle = '#ffd76a'; ctx.lineWidth = W * 0.004; ctx.beginPath(); ctx.moveTo(-L, fs * 1.5); ctx.lineTo(L, fs * 1.5); ctx.stroke();
        ctx.restore(); }
      captions.draw(ctx, t, W, H);
    },
  };
}

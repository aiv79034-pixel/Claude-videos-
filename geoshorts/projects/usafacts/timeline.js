// "USA facts" 60 s test - GeoFlow style (refs/new5), on our 3D globe, written with engine/web/flow.js only.
import { makeFlow, FC, HL } from '/engine/web/flow.js';
import { CAM } from '/engine/web/camera.js';

export async function build(api) {
  const PR = '/projects/usafacts/';
  const get = async (f) => (await fetch(PR + f)).json();
  const SH = await get('shapes.json'), CAPS = await get('audio/captions.json'), WORDS = await get('audio/script_words.json');
  CAM.fovY = 30;
  const F = makeFlow(api, { shapes: SH });
  const { clamp, lerp, eIO } = F;
  const wt = (w, n = 1) => { let c = 0; for (const x of WORDS) if (x.w.replace(/[^\w.,']/g, '').startsWith(w) && ++c === n) return x.t0; throw new Error('word ' + w); };

  // ---------- camera: one continuous move, never static (measured ref: slow pull-back + roll while holding) ----------
  const D = (z, r = 0) => ({ zoom: z, roll: r });
  const camera = api.camera([
    { t: 0, lon: -151, lat: 63.5, span: 2300, tilt: 16, roll: -5, drift: D(-3.0, 0.5) },                       // inside Alaska
    { from: 1.45, t: 2.9, lon: -124, lat: 48, span: 4900, tilt: 0, roll: 32, ease: 'ref', drift: D(1.6, -0.3) },   // AK + lower 48
    { from: 3.3, t: 4.4, lon: -151, lat: 63.2, span: 2900, tilt: 8, roll: 3, ease: 'ref', drift: D(1.2, 0.3) },     // shapes land in AK
    { from: 7.7, t: 8.9, lon: -170, lat: 63.5, span: 3400, tilt: 6, roll: 7, ease: 'ref', drift: D(1.2, -0.4) },    // Russia + Alaska
    { from: 15.2, t: 16.4, lon: -170, lat: 61, span: 4000, tilt: 0, roll: -4, ease: 'ref', drift: D(1.0, 0.3) },    // N / W / E
    { from: 22.9, t: 24.5, lon: -117.4, lat: 36.0, span: 520, tilt: 42, roll: 18, ease: 'dive', path: 'direct', drift: D(1.6, -0.6) },  // Whitney / Death Valley, 3D tilt
    { from: 31.1, t: 32.3, lon: -109.05, lat: 37.0, span: 1050, tilt: 26, roll: -9, ease: 'ref', drift: D(2.2, 0.5) },               // Four Corners
    { from: 37.6, t: 38.9, lon: -83.5, lat: 45.2, span: 1700, tilt: 18, roll: 6, ease: 'ref', drift: D(1.4, -0.4) },                // Great Lakes
    { from: 41.9, t: 43.0, lon: -77.05, lat: 38.86, span: 150, tilt: 24, roll: -6, ease: 'dive', drift: D(2.0, 0.4) },             // Washington DC
    { from: 45.4, t: 47.0, lon: -140, lat: 29.5, span: 4900, tilt: 0, roll: -52, ease: 'dive', drift: D(1.2, -0.3) },                 // Hawaii <-> California
    { from: 51.3, t: 52.8, lon: -118, lat: 46, span: 9800, tilt: 6, roll: -2, ease: 'ref', drift: D(1.8, 0.4) },                  // the whole country
  ]);

  // ---------- helpers: move a state's outline somewhere else at true size (km-preserving) ----------
  const ctr = (rings) => { let x = 0, y = 0, n = 0; for (const r of rings) for (const [a, b] of r) { x += a; y += b; n++; } return [x / n, y / n]; };
  const moveRings = (rings, from, to, k, scale = 1) => {
    const c0 = Math.cos(from[1] * Math.PI / 180);
    const at = [lerp(from[0], to[0], k), lerp(from[1], to[1], k)], c1 = Math.cos(at[1] * Math.PI / 180);
    return rings.map((r) => r.map(([lo, la]) => [at[0] + ((lo - from[0]) * c0 / c1) * scale, at[1] + (la - from[1]) * scale]));
  };
  const C = { TX: ctr(SH.TX), CA: ctr(SH.CA), MT: ctr(SH.MT), RI: ctr(SH.RI) };
  const LAND = { TX: [-152.5, 64.6], CA: [-158.6, 61.0], MT: [-145.0, 66.6] };    // where each copy lands inside Alaska
  // Rhode Island copies on a grid inside mainland Alaska (spacing ~ sqrt(RI area)), revealed in a sweep
  const AKM = SH.AK[0];
  const inPoly = (x, y, r) => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) if ((r[i][1] > y) !== (r[j][1] > y) && x < ((r[j][0] - r[i][0]) * (y - r[i][1])) / (r[j][1] - r[i][1]) + r[i][0]) c = !c; return c; };
  const GRID = [];
  for (let la = 55; la < 71.5; la += 0.62) for (let lo = -168; lo < -130; lo += 0.62 / Math.cos(la * Math.PI / 180) * 1.0) if (inPoly(lo, la, AKM)) GRID.push([lo, la]);
  GRID.sort((a, b) => (a[0] + a[1] * 1.6) - (b[0] + b[1] * 1.6));

  const T = {
    alaska: wt('Alaska'), texas: wt('Texas'), cal: wt('California'), mont: wt('Montana'), comb: wt('combined'),
    rhode: wt('Rhode'), n400: wt('400'), bought: wt('bought'), russia: wt('Russia'), y1867: wt('1867'), m72: wt('7.2'),
    cents: wt('cents'), north: wt('northern'), west: wt('western'), east: wt('eastern'), merid: wt('180th'),
    now: wt('Now'), whitney: wt('Mount'), lowest: wt('lowest'), miles85: wt('85'), four: wt('four'), single: wt('single'),
    corners: wt('Corners'), lakes: wt('Great'), fifth: wt('fifth'), capital: wt('capital'), dc: wt('D.C'), isnt: wt('isn\'t'),
    hawaii: wt('Hawaii'), isolated: wt('isolated'), m2400: wt('2,400'), so: wt('So'), fifty: wt('fifty'), country: wt('country', 2),
  };

  const caps = F.captions(CAPS);

  function drawWorld(t, ctx, cam) {
    // ---- 1. Alaska vs Texas + California + Montana ----
    F.border(ctx, cam, t, { key: 'AK', t0: 0.15, t1: 22.9, run: 2.1 });
    F.tint(ctx, cam, t, { key: 'AK', t0: 0.4, t1: 22.9, colors: ['rgba(255,170,60,0.95)', 'rgba(240,120,20,0.35)'], alpha: 0.55, dir: [-0.6, -0.8] });
    F.border(ctx, cam, t, { key: 'AKW', t0: 15.5, t1: 22.9, run: 0.01, settleAt: 0, glow: FC.glowBlue });
    const st = [['TX', T.texas, FC.yellow], ['CA', T.cal, FC.green], ['MT', T.mont, FC.red]];
    st.forEach(([k, t0, col], i) => {
      const mk = eIO((t - (T.comb + 0.1 + i * 0.12)) / 1.0);
      SH[k + 'm'] = moveRings(SH[k], C[k], LAND[k], mk);
      F.tint(ctx, cam, t, { key: k + 'm', t0, t1: 5.65, colors: [col[0], col[1]], alpha: 0.72, dir: [0, -1] });
      F.border(ctx, cam, t, { key: k + 'm', t0, t1: 5.65, run: 0.7, heads: 1, tail: 0.6, glow: col[1] });
    });
    // Rhode Island x 400
    if (t > 5.4 && t < 7.9) {
      const n = Math.floor(clamp((t - 5.45) / (T.n400 + 0.45 - 5.45)) * GRID.length);
      SH.RIs = [];
      for (let i = 0; i < n; i++) SH.RIs.push(...moveRings(SH.RI, C.RI, GRID[i], 1));
      if (n) F.tint(ctx, cam, t, { key: 'RIs', t0: 5.4, t1: 7.6, colors: ['#ffffff', '#cfe9ff'], alpha: 0.9, fi: 0.05 });
    }
    // ---- 2. bought from Russia ----
    F.tint(ctx, cam, t, { key: ['RU1', 'RU2'], t0: T.russia - 0.1, t1: 15.2, colors: ['rgba(255,60,70,0.95)', 'rgba(200,20,40,0.4)'], alpha: 0.55, dir: [-1, 0] });
    F.border(ctx, cam, t, { key: ['RU1', 'RU2'], t0: T.russia - 0.2, t1: 15.2, run: 1.4, glow: FC.glowRed });
    F.line(ctx, cam, t, { a: [172, 64.5], b: [-160, 64.2], t0: T.russia + 0.1, t1: 15.2, dur: 0.8, dash: [16, 14], arrows: 1, width: 1.1 });
    // ---- 3. N / W / E + the 180th meridian ----
    F.pin(ctx, cam, t, { color: HL.cyan, main: true, text: 'Northernmost', lon: -156.79, lat: 71.39, t0: T.north, t1: 22.9, off: [0.02, -0.045], size: 0.026 });
    F.pin(ctx, cam, t, { color: HL.lime, main: true, text: 'Westernmost', lon: -179.1, lat: 51.3, t0: T.west, t1: 22.9, off: [0.17, 0.065], size: 0.026 });
    F.pin(ctx, cam, t, { color: HL.pink, main: true, text: 'Easternmost', lon: 179.6, lat: 51.95, t0: T.east, t1: 22.9, off: [-0.19, 0.045], size: 0.026 });
    F.line(ctx, cam, t, { path: Array.from({ length: 30 }, (_, i) => [179.999, 47 + i * 0.9]), t0: T.merid - 0.2, t1: 22.9, dur: 0.9, glow: FC.glowCyan, width: 0.8, label: '180°', side: -1, labelSize: 0.034 });
    // ---- 4. Mount Whitney / Death Valley ----
    F.pin(ctx, cam, t, { color: HL.yellow, subColor: HL.cyan, text: 'Mount Whitney', sub: '4,421 m', lon: -118.292, lat: 36.579, t0: T.whitney, t1: 31.2, off: [-0.1, -0.11], size: 0.03 });
    F.pin(ctx, cam, t, { color: HL.orange, subColor: HL.pink, text: 'Death Valley', sub: '−86 m', lon: -116.825, lat: 36.23, t0: T.lowest + 1.4, t1: 31.2, off: [0.13, 0.1], size: 0.03 });
    F.line(ctx, cam, t, { a: [-118.292, 36.579], b: [-116.825, 36.23], t0: T.miles85 - 0.5, t1: 31.2, dur: 0.6, arrows: 2, width: 1.1, label: '85 mi', sub: '136 km', side: -1, labelSize: 0.045 });
    // ---- 5. Four Corners ----
    [['UT', FC.yellow], ['CO', FC.green], ['AZ', FC.orange], ['NM', FC.red]].forEach(([k, col], i) => {
      F.tint(ctx, cam, t, { key: k, t0: T.four - 0.1 + i * 0.16, t1: 37.6, colors: [col[0], col[1]], alpha: 0.6, dir: [0, -1] });
      F.border(ctx, cam, t, { key: k, t0: T.four - 0.2 + i * 0.16, t1: 37.6, run: 1.0, heads: 1, tail: 0.5, glow: col[1] });
    });
    F.handCircle(ctx, cam, t, { lon: -109.045, lat: 36.999, color: HL.yellow, rx: 120, ry: 95, t0: T.single - 0.05, t1: 37.6, dur: 0.5 });
    // ---- 6. Great Lakes ----
    F.tint(ctx, cam, t, { key: 'LAKES', t0: T.lakes - 0.1, t1: 41.9, colors: ['rgba(120,240,255,1)', 'rgba(20,170,255,0.7)'], alpha: 0.7, dir: [0, -1] });
    F.border(ctx, cam, t, { key: 'LAKES', t0: T.lakes - 0.2, t1: 41.9, run: 1.5, glow: FC.glowCyan });
    // ---- 7. Washington DC ----
    F.tint(ctx, cam, t, { key: 'MD', t0: T.capital, t1: 45.4, colors: ['rgba(255,200,60,0.9)', 'rgba(255,160,30,0.4)'], alpha: 0.42, dir: [1, 0] });
    F.tint(ctx, cam, t, { key: 'VA', t0: T.capital + 0.1, t1: 45.4, colors: ['rgba(80,220,120,0.9)', 'rgba(40,180,90,0.4)'], alpha: 0.42, dir: [-1, 0] });
    F.border(ctx, cam, t, { key: 'DC', t0: T.capital + 0.3, t1: 45.4, run: 1.0, heads: 2, glow: FC.glowRed });
    F.tint(ctx, cam, t, { key: 'DC', t0: T.dc, t1: 45.4, colors: ['#ffffff', '#ffd6d6'], alpha: 0.45 });
    F.pin(ctx, cam, t, { color: HL.pink, text: 'Washington, D.C.', lon: -77.03, lat: 38.905, t0: T.dc - 0.25, t1: 45.4, off: [-0.14, -0.075], size: 0.03 });
    F.mapLabel(ctx, cam, t, { pencil: true, text: 'Maryland', lon: -76.55, lat: 39.32, km: 7, angle: -6, t0: T.capital + 0.2, t1: 45.4 });
    F.mapLabel(ctx, cam, t, { pencil: true, fill: HL.lime, text: 'Virginia', lon: -77.22, lat: 38.74, km: 7, angle: -6, t0: T.capital + 0.3, t1: 45.4 });
    // ---- 8. Hawaii ----
    F.border(ctx, cam, t, { key: 'HI', t0: T.hawaii - 0.2, t1: 51.3, run: 0.01, settleAt: 0.1 });
    F.tint(ctx, cam, t, { key: 'HI', t0: T.hawaii, t1: 51.3, colors: ['#ffe36a', '#ffb000'], alpha: 0.8 });
    F.handCircle(ctx, cam, t, { color: HL.pink, lon: -157.4, lat: 20.6, rx: 380, ry: 280, t0: T.hawaii + 0.1, t1: 51.3, dur: 0.55 });
    F.line(ctx, cam, t, { a: [-157.86, 21.31], b: [-122.42, 37.77], t0: T.m2400 - 0.35, t1: 51.3, dur: 0.8, dash: [18, 14], arrows: 2, width: 1.1, label: '2,400 mi', sub: '3,860 km', side: -1, labelSize: 0.042 });
    // ---- 9. outro: the whole country lights up ----
    F.border(ctx, cam, t, { key: ['US48', 'AK', 'HI'], t0: T.so - 0.1, t1: 99, run: 1.8, heads: 3 });
    F.tint(ctx, cam, t, { key: ['US48', 'AK', 'HI'], t0: T.fifty, t1: 99, colors: ['rgba(80,160,255,0.95)', 'rgba(40,110,255,0.3)'], alpha: 0.45, dir: [1, 0] });

    // ---- pencil place names (user rule: place names in pencil font, highlighter colours, write on letter by letter) ----
    const place = (text, ll, t0, t1, color, size = 0.03) => {
      if (t < t0 || t > t1 + 0.3) return; const p = api.project(cam, ll[0], ll[1]); if (!p[2]) return;
      const k = clamp((t - t0) / 0.45), n = Math.ceil(text.length * k), fade = 1 - clamp((t - t1) / 0.3);
      F.pencilText(ctx, text.slice(0, n), p[0], p[1], Math.round(size * api.H), color, { alpha: fade });
    };
    st.forEach(([k, t0], i) => {
      const mk = eIO((t - (T.comb + 0.1 + i * 0.12)) / 1.0), at = [lerp(C[k][0], LAND[k][0], mk), lerp(C[k][1], LAND[k][1], mk)];
      place(['Texas', 'California', 'Montana'][i], at, t0 + 0.1, 5.65, [HL.pink, HL.yellow, HL.cyan][i], 0.032);
    });
    place('Russia', [166, 66.5], T.russia, 15.2, HL.yellow, 0.034);
    place('Alaska', [-152, 63.2], T.bought, 15.2, HL.cyan, 0.034);
    place('Utah', [-111.6, 38.0], T.four, 37.6, HL.pink, 0.032);
    place('Colorado', [-105.6, 38.0], T.four + 0.15, 37.6, HL.yellow, 0.032);
    place('Arizona', [-111.7, 34.3], T.four + 0.3, 37.6, HL.cyan, 0.032);
    place('New Mexico', [-106.1, 34.4], T.four + 0.45, 37.6, HL.yellow, 0.032);
    place('Superior', [-87.6, 47.6], T.lakes + 0.2, 41.9, HL.yellow, 0.024);
    place('Michigan', [-87.0, 43.6], T.lakes + 0.35, 41.9, HL.pink, 0.024);
    place('Huron', [-82.3, 44.8], T.lakes + 0.5, 41.9, HL.yellow, 0.024);
    place('Erie', [-81.3, 42.2], T.lakes + 0.65, 41.9, HL.pink, 0.024);
    place('Ontario', [-77.9, 43.65], T.lakes + 0.8, 41.9, HL.yellow, 0.024);
    place('Hawaii', [-157.2, 17.6], T.hawaii + 0.2, 51.3, HL.yellow, 0.034);
    place('San Francisco', [-118.6, 36.4], T.m2400 + 0.3, 51.3, HL.cyan, 0.03);

    // ---- words out of the camera / counters (drawn last = on top) ----
    F.flyWord(ctx, cam, t, { text: 'Alaska', lon: -151, lat: 64.5, t0: T.alaska - 0.05, t1: T.texas - 0.15, glow: FC.glowBlue, size: 0.075, rz: -4 });
    F.flyWord(ctx, cam, t, { text: 'Combined?', lon: -151, lat: 71.2, t0: T.comb - 0.05, t1: T.rhode - 0.4, glow: FC.glowRed, size: 0.066, rz: -3, dy: -0.02 });
    F.typeWord(ctx, cam, t, { text: 'Rhode Island', lon: -151, lat: 67.4, t0: T.rhode - 0.05, t1: T.n400 - 0.45, glow: FC.glowCyan, size: 0.04, rz: -3 });
    F.stat(ctx, cam, t, { lon: -151, lat: 71.0, t0: T.n400 - 0.2, t1: T.bought - 0.2, from: 1, to: 400, prefix: '×', dur: 0.75, colors: FC.yellow, glow: FC.glowYellow, size: 0.085 });
    F.flyWord(ctx, cam, t, { text: '1867', lon: -175, lat: 66.0, t0: T.y1867 - 0.05, t1: T.m72 - 0.25, glow: FC.glowRed, size: 0.09, rz: -5, family: 'Poppins', font: '800' });
    F.stat(ctx, cam, t, { lon: -168, lat: 56.0, t0: T.m72 - 0.1, t1: T.cents - 0.75, from: 0, to: 7.2, dec: 1, prefix: '$', suffix: 'M', dur: 0.8, colors: FC.green, glow: '#21c45a', size: 0.085 });
    F.flyWord(ctx, cam, t, { text: '2¢ per acre', lon: -168, lat: 56.0, t0: T.cents - 0.3, t1: T.north - 1.1, glow: FC.glowYellow, fill: '#fff36a', size: 0.056, rz: -4, family: 'Poppins', font: '800' });
    F.typeWord(ctx, cam, t, { text: 'LOWER 48', lon: -117.2, lat: 39.4, t0: wt('lower') - 0.05, t1: T.whitney + 0.2, glow: FC.glowRed, size: 0.042, rz: -6, halo: 'rgba(255,40,60,0.55)' });
    F.flyWord(ctx, cam, t, { text: 'Four Corners', lon: -109.05, lat: 39.4, t0: T.corners - 0.05, t1: 37.4, glow: FC.glowRed, size: 0.066, rz: -4 });
    F.stat(ctx, cam, t, { lon: -86.5, lat: 50.6, dy: -0.085, t0: T.fifth - 0.15, t1: 41.8, from: 0, to: 21, suffix: '%', dur: 1.0, colors: FC.cyan, glow: FC.glowCyan, size: 0.085, sub: 'of Earth\'s fresh surface water', subColor: HL.yellow });
    F.flyWord(ctx, cam, t, { text: 'No State', lon: -77.03, lat: 38.86, t0: T.isnt - 0.05, t1: 45.3, glow: FC.glowRed, size: 0.075, rz: -4, dx: 0.13, dy: 0.16 });
    F.typeWord(ctx, cam, t, { text: 'MOST ISOLATED', lon: -157.4, lat: 20.6, dy: -0.075, t0: T.isolated - 0.05, t1: T.m2400 - 0.5, glow: FC.glowRed, size: 0.045, rz: -6, halo: 'rgba(255,40,60,0.55)' });
    F.stat(ctx, cam, t, { lon: -110, lat: 54, t0: T.fifty - 0.1, t1: 99, from: 0, to: 50, dur: 0.8, colors: FC.white, glow: FC.glowBlue, size: 0.1, sub: 'STATES', subColor: HL.cyan });
    F.flyWord(ctx, cam, t, { text: 'One Country', lon: -98, lat: 37.5, dy: 0.1, dx: -0.07, t0: T.country - 0.15, t1: 99, glow: FC.glowBlue, size: 0.06, rz: -3 });
  }

  function drawHud(t, ctx) { caps.draw(ctx, t); }

  // SFX cue sheet is added once the reference-matched sound library is in (see projects/usafacts/AUDIO_NOTES.md)
  // SFX (Mixkit library roles; the references' own sounds are not in Mixkit - see REF_ANALYSIS.md)
  const C_ = (t, s, g) => ({ t, s, g });
  const sfx = [
    // words flying out of the camera
    ...[T.alaska, T.comb, T.y1867, T.cents, T.corners, T.isnt, T.country].map((t) => C_(t - 0.08, 'whoosh_soft', -13)),
    // numbers / letter type-ons / labels popping in
    ...[T.n400, T.m72, T.fifth, T.fifty].map((t) => C_(t - 0.15, 'pop', -14)),
    ...[T.rhode, wt('lower'), T.isolated].map((t) => C_(t - 0.05, 'popslide', -16)),
    ...[T.north, T.west, T.east, T.whitney, T.lowest + 1.4, T.dc - 0.25].map((t) => C_(t, 'pop_soft', -17)),
    // borders lighting up
    ...[0.15, T.russia - 0.2, T.four - 0.2, T.lakes - 0.2, T.capital + 0.3, T.so - 0.1].map((t) => C_(t, 'sparkle', -20)),
    // shapes / lines landing
    C_(T.comb + 1.0, 'land', -16), C_(T.russia + 0.1, 'slide', -18), C_(T.merid - 0.2, 'slide', -18),
    C_(T.miles85 - 0.5, 'slide', -17), C_(T.m2400 - 0.35, 'slide', -17), C_(T.single - 0.05, 'tick', -16),
    // big camera moves
    ...[1.45, 7.7, 22.9, 31.1, 37.6, 41.9, 45.4, 51.3].map((t) => C_(t, 'whoosh_light', -19)),
  ];
  return { duration: 56.4, camera, sfx, T, update() {}, drawWorld, drawHud };
}

// GENEVATEST — CineShorts 30 s test: "Why is Geneva Swiss?" with engine-drawn peg dolls.
import { CEASE, CineCaptions, chunkWords, glowWord, mapTitle, yearStamp, labelChip, counter, cloudWipe, vignette, glowRing } from '/engine/web/cine.js';
import { drawPeg } from '/engine/web/pegdolls.js';
export async function build(api) {
  const W = api.W, H = api.H, PR = '/projects/genevatest/';
  const words = await (await fetch(PR + 'audio/script_words.json')).json();
  const lines = await (await fetch(PR + 'audio/lines.json')).json();
  const wt = (w, n = 1) => { let k = 0; for (const x of words) if (x.w.replace(/[^A-Za-z0-9]/g, '') === w && ++k === n) return x.t0; throw new Error('word ' + w); };
  const T = { geneva: wt('Geneva'), switz: wt('Switzerland'), but: wt('But'), map: wt('map'), surrounded: wt('surrounded'), france: wt('France'),
    hundred: wt('hundred'), france2: wt('France', 2), less: wt('less'), five: wt('five'), switz2: wt('Switzerland', 2), so: wt('So'), why: wt('why'), swiss: wt('Swiss'),
    centuries: wt('centuries'), geneva2: wt('Geneva', 2), republic: wt('republic'), then: wt('Then'), y1798: wt('1798'), napoleon: wt('Napoleon'), took: wt('took'),
    moment: wt('moment'), lost: wt('lost'), geneva3: wt('Geneva', 3), ran: wt('ran'), swiss2: wt('Swiss', 2), protection: wt('protection'), which: wt('Which'),
    city: wt('city'), wrapped: wt('wrapped'), france3: wt('France', 3) };
  const END = lines[lines.length - 1].t1 + 4.2;
  const FL = await api.flags(['X-HATCH-BLUE', 'CH', 'FR']);
  const G = [6.14, 46.2], VAUD = [6.2, 46.33], BERN = [7.45, 46.95];
  const cam = api.camera([
    { t: 0, lon: 6.13, lat: 46.17, span: 62, tilt: 40, roll: -6, drift: { zoom: 9.0, pan: [0.012, 0.004] } },
    { from: T.geneva - 0.1, t: T.geneva + 1.0, lon: G[0], lat: G[1] - 0.03, span: 48, tilt: 34, roll: 0, ease: CEASE.punch, path: 'direct', drift: { zoom: 9.0, pan: [0.012, 0.004] } },
    { from: T.but - 0.1, t: T.map + 0.9, lon: 6.25, lat: 46.22, span: 240, tilt: 22, roll: 5, ease: CEASE.cine, path: 'direct', drift: { zoom: -9.0, pan: [0.012, 0.004] } },
    { from: T.hundred - 0.15, t: T.hundred + 1.0, lon: 6.08, lat: 46.18, span: 95, tilt: 30, roll: -3, ease: CEASE.cine, path: 'direct', drift: { zoom: 9.0, pan: [0.012, 0.004] } },
    { from: T.less - 0.1, t: T.less + 1.0, lon: VAUD[0], lat: VAUD[1] - 0.02, span: 42, tilt: 38, roll: 4, ease: CEASE.punch, path: 'direct', drift: { zoom: 9.0, pan: [0.012, 0.004] } },
    { from: T.so - 0.15, t: T.so + 1.2, lon: 6.6, lat: 46.4, span: 520, tilt: 18, roll: -4, ease: CEASE.glide, path: 'direct', drift: { zoom: -9.0, pan: [0.012, 0.004] } },
    // under the clouds: the old republic, close-up again
    { from: T.centuries + 0.1, t: T.centuries + 0.8, lon: G[0], lat: G[1] - 0.03, span: 160, tilt: 28, roll: 0, ease: CEASE.inout, path: 'direct', drift: { zoom: 9.0, pan: [0.012, 0.004] } },
    { from: T.then - 0.1, t: T.napoleon + 0.3, lon: 5.92, lat: 46.12, span: 300, tilt: 24, roll: -5, ease: CEASE.cine, path: 'direct', drift: { zoom: 9.0, pan: [0.012, 0.004] } },
    { from: T.ran - 0.2, t: T.swiss2 + 0.6, lon: 6.85, lat: 46.55, span: 330, tilt: 22, roll: 4, ease: CEASE.cine, path: 'direct', drift: { zoom: 9.0, pan: [0.012, 0.004] } },
    { from: T.which - 0.1, t: T.which + 1.6, lon: 6.3, lat: 46.3, span: 520, tilt: 16, roll: 0, ease: CEASE.glide, path: 'direct', drift: { zoom: 9.0, pan: [0.012, 0.004] } },
    { from: T.wrapped - 0.1, t: T.wrapped + 1.0, lon: G[0], lat: G[1] - 0.02, span: 130, tilt: 30, roll: -3, ease: CEASE.punch, path: 'direct', drift: { zoom: 9.0, pan: [0.012, 0.004] } },
  ]);
  const captions = new CineCaptions(chunkWords(words, 3));
  const CL = { t0: T.centuries - 0.45, tc: T.centuries + 0.1, t1: T.geneva2 + 0.05, t2: T.republic + 0.3 };
  const PAST = [T.centuries + 0.1, T.which - 0.2];         // sepia era
  const sfx = [
    { t: T.geneva - 0.1, s: 'whoosh_soft', g: -11 }, { t: T.but - 0.1, s: 'whoosh_light', g: -13 }, { t: T.surrounded, s: 'pop_soft', g: -14 },
    { t: T.hundred, s: 'pop_soft', g: -15 }, { t: T.less, s: 'whoosh_light', g: -13 }, { t: T.why, s: 'pop_soft', g: -14 },
    { t: CL.t0, s: 'whoosh_soft', g: -10 }, { t: CL.t1, s: 'whoosh_light', g: -12 }, { t: T.napoleon, s: 'pop_soft', g: -14 },
    { t: T.ran, s: 'whoosh_light', g: -13 }, { t: T.which - 0.1, s: 'whoosh_soft', g: -11 }, { t: T.wrapped, s: 'whoosh_light', g: -13 },
  ];
  const ramp = (t, a, d = 0.3) => Math.min(1, Math.max(0, (t - a) / d));
  // peg doll anchored to the map, sized as a fraction of H, with a pop-in
  function peg(ctx, camera, t, lon, lat, t0, t1, hF, spec) {
    if (t < t0 || t > t1 + 0.3) return;
    const p = api.project(camera, lon, lat); if (!p[2]) return;
    const k = Math.min(1, (t - t0) / 0.3), pop = k < 1 ? (k < 0.7 ? 0.4 + 0.75 * k / 0.7 : 1.15 - 0.15 * (k - 0.7) / 0.3) : 1;
    const a = t > t1 ? 1 - (t - t1) / 0.3 : 1;
    ctx.save(); ctx.globalAlpha = Math.max(0, a); drawPeg(ctx, p[0], p[1], H * hF * pop, spec, t); ctx.restore();
  }
  return {
    duration: END, camera: cam, sfx, T,
    update(t, st) {
      st.params.baseBorder = 0.5;
      const past = t > PAST[0] && t < PAST[1];
      if (!past) {
        if (t > T.geneva - 0.05) { const a = ramp(t, T.geneva - 0.05); st.flagFill('GENEVA', FL.CH, 0.88 * a, 1.2, [5.95, 6.32, 46.12, 46.37], 0.3); st.border('GENEVA', 1); }
        if (t > T.france - 0.1) { const a = ramp(t, T.france - 0.1, 0.4); st.flagFill('FRA', FL['X-HATCH-BLUE'], 0.6 * a, 0, [5.6, 6.6, 46.0, 46.6], 0.45); st.border('FRA', 1); }
        if (t > T.switz2 - 0.1 && t < T.so + 1.2) { const a = ramp(t, T.switz2 - 0.1) * (1 - ramp(t, T.so + 0.8, 0.4)); st.fill('CHE', '#d52b1e', 0.35 * a); st.border('CHE', 1); }
        if (t > T.which) { st.fill('CHE', '#d52b1e', 0.3 * ramp(t, T.which, 0.5)); st.border('CHE', 1); }
      } else {
        // the past: Geneva a tiny republic -> French in 1798 -> Swiss in 1815
        if (t < T.napoleon) { st.fill('GENEVA', '#c9a24a', 0.8 * ramp(t, PAST[0] + 0.3)); st.border('GENEVA', 1); }
        else if (t < T.ran) { const a = ramp(t, T.took - 0.1); st.flagFill('GENEVA', FL.FR, 0.88 * a, 1.2, [5.95, 6.32, 46.12, 46.37], 0.3); if (a < 1) st.fill('GENEVA', '#c9a24a', 0.8 * (1 - a)); st.border('GENEVA', 1); if (t < T.took + 0.4) st.flash('GENEVA', 0.6 * (1 - ramp(t, T.took, 0.4))); }
        else { st.flagFill('GENEVA', FL.CH, 0.88 * ramp(t, T.swiss2 - 0.1), 1.2, [5.95, 6.32, 46.12, 46.37], 0.3); st.border('GENEVA', 1); st.fill('CHE', '#d52b1e', 0.35 * ramp(t, T.swiss2 - 0.1)); st.border('CHE', 1); }
      }
    },
    drawWorld(t, ctx, camera) {
      mapTitle(ctx, camera, t, { text: 'Geneva', lon: 6.12, lat: 46.33, t0: T.geneva, t1: T.but + 0.6, size: 0.11, rot: -5 });
      glowRing(ctx, camera, t, { lon: VAUD[0], lat: VAUD[1], t0: T.less, t1: T.so - 0.2, r: 0.07, color: '#ff3b3b' });
      labelChip(ctx, camera, t, { text: 'France', lon: 5.75, lat: 46.32, t0: T.france - 0.05, t1: T.hundred - 0.3, off: [-0.08, -0.18], bg: '#2f5fb5', fg: '#fff' });
      labelChip(ctx, camera, t, { text: 'Switzerland', lon: 6.32, lat: 46.42, t0: T.switz2 - 0.1, t1: T.so - 0.1, off: [0.12, -0.16], bg: '#d52b1e', fg: '#fff' });
      mapTitle(ctx, camera, t, { text: 'Republic of Geneva', lon: 6.13, lat: 46.29, t0: T.geneva2, t1: T.then, size: 0.075, rot: -4, color: '#2b1d10' });
      // peg dolls
      const magRun = t > T.ran;
      const mk = Math.max(0, Math.min(1, (t - T.ran) / 1.6)), magLon = magRun ? 6.3 + (6.75 - 6.3) * CEASE.inout(mk) : 6.3, magLat = magRun ? 46.2 + (46.48 - 46.2) * CEASE.inout(mk) : 46.2;
      peg(ctx, camera, t, magLon, magLat, T.republic - 0.2, T.which + 0.2, 0.12, { costume: 'magistrate', hat: 'skullcap', hair: 'grey', beard: true, facing: magRun ? 0.7 : -0.6, run: magRun && mk < 1,
        expr: t < T.napoleon ? 'happy' : t < T.ran ? 'scared' : mk < 1 ? 'scared' : 'happy', arms: t > T.napoleon && t < T.ran ? ['up', 'up'] : ['down', 'wave'], seed: 2 });
      const nk = Math.max(0, Math.min(1, (t - T.napoleon + 0.25) / 0.9)), nLost = t > T.lost;
      const nLon = 4.9 + (5.55 - 4.9) * CEASE.cine(nk) - (nLost ? (t - T.lost) * 0.9 : 0), nLat = 46.17;
      peg(ctx, camera, t, nLon, nLat, T.napoleon - 0.25, T.lost + 0.5, 0.13, { costume: 'napoleon', hat: 'bicorne', hair: 'napoleon', facing: nLost ? -0.7 : 0.6, run: nLost,
        expr: t < T.took ? 'smug' : nLost ? 'shocked' : 'happy', arms: t > T.took && !nLost ? ['hips', 'point'] : ['down', 'down'], seed: 5 });
      peg(ctx, camera, t, 7.25, 46.68, T.ran, T.which + 0.2, 0.12, { costume: 'swiss', hat: 'shako', hair: 'short', facing: -0.6, expr: 'happy', arms: t > T.swiss2 ? ['wave', 'down'] : ['down', 'down'], seed: 7 });
    },
    drawHud(t, ctx) {
      vignette(ctx, W, H, 0.42);
      glowWord(ctx, t, W, H, { text: 'SURROUNDED', t0: T.surrounded - 0.05, t1: T.hundred - 0.4, y: 0.27, size: 0.13, tilt: -6, glow: '#2f6bff' });
      counter(ctx, t, W, H, { from: 0, to: 100, dur: 0.6, fmt: (v) => v > 98.5 ? 100 : Math.round(v), suffix: '+ km', label: 'border with France', t0: T.hundred - 0.05, t1: T.less - 0.2, y: 0.2, size: 0.13, color: '#7fb0ff' });
      counter(ctx, t, W, H, { from: 100, to: 4.5, fmt: (v) => v < 5 ? '< 5' : Math.round(v), suffix: ' km', label: 'with the rest of Switzerland', t0: T.less - 0.05, t1: T.so - 0.2, y: 0.2, size: 0.13, color: '#ff5a4a', dur: 0.7 });
      glowWord(ctx, t, W, H, { text: 'WHY?', t0: T.why - 0.05, t1: CL.t0 + 0.2, y: 0.28, size: 0.22, tilt: 5 });
      // era grading: sepia in the past, lifted again for the present
      const sep = Math.min(ramp(Date.now() * 0 + t, PAST[0], 0.3), 1 - ramp(t, PAST[1], 0.6));
      if (sep > 0) { ctx.save(); ctx.globalAlpha = 0.3 * sep; ctx.globalCompositeOperation = 'color'; ctx.fillStyle = '#a8875a'; ctx.fillRect(0, 0, W, H); ctx.restore(); }
      cloudWipe(ctx, t, W, H, CL);
      yearStamp(ctx, t, W, H, { text: '1798', t0: T.y1798 - 0.1, t1: T.moment - 0.2, y: 0.24, size: 0.24, color: '#f4ead8' });
      yearStamp(ctx, t, W, H, { text: '1815', t0: T.lost + 0.1, t1: T.which - 0.3, y: 0.24, size: 0.24, color: '#f4ead8' });
      glowWord(ctx, t, W, H, { text: 'WRAPPED', t0: T.wrapped - 0.05, t1: END - 0.4, y: 0.27, size: 0.14, tilt: -5, glow: '#2f6bff', exit: 'fade' });
      captions.draw(ctx, t, W, H);
    },
  };
}

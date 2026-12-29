// CINETEST — first CineShorts test segment (Kaliningrad hook, ~16 s).
// Exercises: reference easing (cine/punch/whip), 3D tilt + roll, idle drift, glow word flying from the lens,
// world-anchored serif title, label chips with hand-drawn arrows, hatched fills + glow ring, volumetric cloud
// wipe into a "1945" year stamp, reference captions (Roboto, 0.71 H).
import { CEASE, CineCaptions, chunkWords, glowWord, mapTitle, yearStamp, labelChip, cloudWipe, vignette, glowRing } from '/engine/web/cine.js';
export async function build(api) {
  const W = api.W, H = api.H, PR = '/projects/cinetest/';
  const words = await (await fetch(PR + 'audio/script_words.json')).json();
  const lines = await (await fetch(PR + 'audio/lines.json')).json();
  const wt = (w, n = 1) => { let k = 0; for (const x of words) if (x.w.replace(/[^A-Za-z0-9]/g, '') === w && ++k === n) return x.t0; throw new Error('word ' + w); };
  const T = { tiny: wt('tiny'), russia: wt('Russia'), stuck: wt('stuck'), middle: wt('middle'), europe: wt('Europe'), kali: wt('Kaliningrad'),
    touch: wt('touch'), rest: wt('rest'), russia2: wt('Russia', 2), poland: wt('Poland'), lith: wt('Lithuania'), so: wt('So'), how: wt('how'),
    russia3: wt('Russia', 3), back: wt('back'), y1945: wt('1945') };
  const END = lines[lines.length - 1].t1 + 3.2;
  const FL = await api.flags(['X-HATCH-RED', 'X-HATCH-ORANGE']);
  const K = [20.5, 54.75];
  const cam = api.camera([
    { t: 0, lon: 16, lat: 50.5, span: 3900, tilt: 18, roll: -5, drift: { zoom: 4, pan: [0.25, 0.08] } },
    { from: T.tiny - 0.05, t: T.tiny + 1.15, lon: 20, lat: 53.5, span: 2300, tilt: 22, roll: 0, ease: CEASE.punch, path: 'direct', drift: { zoom: 4.8, pan: [0.12, 0.03] } },
    { from: T.middle - 0.1, t: T.europe + 0.6, lon: 15, lat: 51, span: 3300, tilt: 14, roll: 3, ease: CEASE.cine, path: 'direct', drift: { zoom: 4.3, pan: [0.12, 0.03] } },
    { from: T.kali - 0.25, t: T.kali + 1.1, lon: K[0], lat: K[1] - 0.6, span: 520, tilt: 38, roll: -6, ease: CEASE.punch, path: 'direct', drift: { zoom: 5.3, pan: [0.12, 0.03] } },
    { from: T.touch - 0.1, t: T.russia2 + 0.4, lon: 27, lat: 54.2, span: 1900, tilt: 24, roll: 4, ease: CEASE.whip, path: 'direct', drift: { zoom: 4.3, pan: [0.12, 0.03] } },
    { from: T.poland - 0.15, t: T.poland + 1.0, lon: 21.2, lat: 53.6, span: 1050, tilt: 30, roll: -3, ease: CEASE.cine, path: 'direct', drift: { zoom: 4.8, pan: [0.12, 0.03] } },
    { from: T.so - 0.1, t: T.russia3 + 0.5, lon: 24, lat: 53, span: 1700, tilt: 20, roll: 2, ease: CEASE.glide, path: 'direct', drift: { zoom: 4.0, pan: [0.12, 0.03] } },
    // under the clouds: re-target to the whole of Europe, top-down
    { from: T.back + 0.45, t: T.back + 1.15, lon: 17, lat: 51, span: 4300, tilt: 6, roll: 0, ease: CEASE.inout, path: 'direct', drift: { zoom: 4.8, pan: [0.12, 0.03] } },
  ]);
  const chunks = chunkWords(words, 3);
  const captions = new CineCaptions(chunks);
  const CL = { t0: T.back - 0.35, tc: T.back + 0.45, t1: T.y1945 + 0.55, t2: T.y1945 + 1.5 };
  const sfx = [
    { t: T.tiny - 0.05, s: 'whoosh_soft', g: -12 }, { t: T.stuck, s: 'pop_soft', g: -14 }, { t: T.kali - 0.25, s: 'whoosh_soft', g: -11 },
    { t: T.touch - 0.1, s: 'whoosh_light', g: -13 }, { t: T.poland, s: 'pop_soft', g: -16 }, { t: T.lith, s: 'pop_soft', g: -16 },
    { t: CL.t0, s: 'whoosh_soft', g: -10 }, { t: CL.t1, s: 'whoosh_light', g: -12 },
  ];
  return {
    duration: END, camera: cam, sfx, T,
    update(t, st) {
      st.params.baseBorder = 0.5;
      if (t > CL.tc) return;
      if (t > T.russia - 0.05) {
        const a = Math.min(1, (t - T.russia + 0.05) / 0.3);
        st.flagFill('KALI', FL['X-HATCH-RED'], 0.9 * a, 0, [19.2, 23.2, 54.2, 55.5], 0.25); st.border('KALI', 1);
        if (t < T.russia + 0.35) st.flash('KALI', 0.7 * (1 - (t - T.russia) / 0.35));
      }
      if (t > T.rest - 0.05) { const a = Math.min(1, (t - T.rest + 0.05) / 0.35); st.flagFill('RUS', FL['X-HATCH-RED'], 0.85 * a, 0, [26, 46, 50, 62], 0.25); st.border('RUS', 1); }
      if (t > T.poland - 0.05) { const a = Math.min(1, (t - T.poland + 0.05) / 0.3); st.fill('POL', '#e07b22', 0.8 * a); st.border('POL', 1); }
      if (t > T.lith - 0.05) { const a = Math.min(1, (t - T.lith + 0.05) / 0.3); st.fill('LTU', '#5fbf3a', 0.8 * a); st.border('LTU', 1); }
    },
    drawWorld(t, ctx, camera) {
      glowRing(ctx, camera, t, { lon: K[0], lat: K[1], t0: T.russia, t1: T.kali - 0.2, r: 0.09 });
      mapTitle(ctx, camera, t, { text: 'Kaliningrad', sub: 'Russia', lon: 20.9, lat: 54.85, t0: T.kali - 0.05, t1: T.touch + 0.2, size: 0.085, rot: -6 });
      labelChip(ctx, camera, t, { text: 'Russia', lon: 33, lat: 55.5, t0: T.russia2 - 0.1, t1: T.poland - 0.2, off: [-0.12, -0.2], bg: '#c82a30', fg: '#fff' });
      labelChip(ctx, camera, t, { text: 'Poland', lon: 19.4, lat: 52.1, t0: T.poland, t1: T.so, off: [-0.16, 0.16] });
      labelChip(ctx, camera, t, { text: 'Lithuania', lon: 24.0, lat: 55.3, t0: T.lith, t1: T.so, off: [0.14, -0.18] });
    },
    drawHud(t, ctx) {
      vignette(ctx, W, H, 0.42);
      glowWord(ctx, t, W, H, { text: 'STUCK', t0: T.stuck - 0.05, t1: T.kali - 0.35, y: 0.3, size: 0.2, tilt: -7 });
      glowWord(ctx, t, W, H, { text: 'HOW?', t0: T.how - 0.05, t1: T.back - 0.45, y: 0.3, size: 0.22, tilt: 5, glow: '#ff7a1a' });
      if (t > CL.tc) { ctx.save(); ctx.globalAlpha = 0.28 * Math.min(1, (t - CL.tc) / 0.3); ctx.globalCompositeOperation = 'color'; ctx.fillStyle = '#a8875a'; ctx.fillRect(0, 0, W, H); ctx.restore(); }   // sepia: going back in time
      cloudWipe(ctx, t, W, H, CL);
      yearStamp(ctx, t, W, H, { text: '1945', t0: CL.t1 - 0.1, t1: END, y: 0.33, size: 0.26, color: '#f4ead8' });
      captions.draw(ctx, t, W, H);
    },
  };
}

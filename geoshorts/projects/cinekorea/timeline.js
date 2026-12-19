// CineShorts v2 test (C6 Korea 0–29.8 s) written with the reusable style library engine/web/cine2.js.
// This file is also the TEMPLATE for new CineShorts v2 topics: copy it, replace shapes/images/camera/beats.
import { makeCine2, COL } from '/engine/web/cine2.js';
import { CAM } from '/engine/web/camera.js';

export async function build(api) {
  const { S2 } = api; const { clamp, lerp } = S2;
  const PR = '/projects/cinekorea/';
  const get = async (f) => (await fetch(PR + f)).json();
  const SH = await get('shapes.json'), CAPS = await get('audio/captions.json'), TRACK = await get('camtrack.json');
  const images = { kp: await api.image('/assets/flags/kp.png'), kr: await api.image('/assets/flags/kr.png'), us: await api.image('/assets/flags/us.png') };
  CAM.fovY = 32;
  const C = makeCine2(api, { shapes: SH, images });

  // camera: this test replays the track measured from the reference. A new topic uses hand keys instead, e.g.
  //   C.camera([{ t: 0, lon, lat, span: 8000, roll: -1 }, { from: 0.2, t: 2.8, lon, lat, span: 900, roll: 2, ease: 'cine' }, ...], tilts)
  const keys = TRACK.map((k, i) => (i === 0 ? { t: k.t, lon: k.lon, lat: k.lat, span: k.span, roll: k.roll, tilt: 0 }
    : { from: TRACK[i - 1].t + (k.t - TRACK[i - 1].t < 0.05 ? (k.t - TRACK[i - 1].t) * 0.9 : 0), t: k.t, lon: k.lon, lat: k.lat, span: k.span, roll: k.roll, tilt: 0, ease: 'linear', path: 'direct' }));
  const { camera } = C.camera(keys, [{ t0: 4.6, t1: 7.35, deg: 22 }]);
  const ease = C.ease;

  const CHIPS = [
    { text: 'North Korea', lon: 126.55, lat: 39.28, km: 46, tiltShrink: true, bg: COL.chipRed, t0: 0.78, t1: 10.9 },
    { text: 'South Korea', lon: 127.95, lat: 36.19, km: 46, tiltShrink: true, bg: COL.chipBlue, t0: 1.08, t1: 10.9 },
    { text: 'Korean Empire', lon: 126.5, lat: 38.45, km: 72, upright: true, bg: COL.chipPurple, t0: 12.75, t1: 14.26 },
    { text: 'Empire of Japan', lon: 136.78, lat: 37.89, km: 148, bg: COL.chipOrange, t0: 15.22, upright: true, t1: 23.2 },
    { text: 'USSR', lon: 128.68, lat: 49.49, km: 125, bg: COL.chipUssr, t0: 23.85, t1: 30, upright: true },
    { text: 'USA', lon: 129.46, lat: 21.6, km: 130, bg: COL.chipNavy, t0: 24.3, t1: 30, upright: true },
    { text: 'Japan', lon: 137.47, lat: 41.82, km: 150, bg: '#a4560f', t0: 27.55, t1: 30, upright: true },
  ];
  const FLAGS = [
    { img: 'kp', lon: 126.53, lat: 40.0, km: 185, t0: 0.72, t1: 7.45 },
    { img: 'kr', lon: 127.93, lat: 36.95, km: 175, t0: 1.02, t1: 7.45 },
  ];
  const ARROWS = [
    { from: [138.19, 49.98], to: [132.29, 53.01], t0: 15.95, t1: 17.7 },
    { from: [132.06, 42.43], to: [123.81, 43.66], t0: 16.05, t1: 17.7 },
    { from: [129.12, 32.43], to: [120.36, 30.58], t0: 16.15, t1: 17.7 },
  ];
  const BADGES = [
    { kind: 'sickle', from: [126.0, 47.5], to: [122.35, 42.97], t0: 23.75, dur: 3.0, km: 125 },
    { kind: 'sickle', from: [129.28, 45.56], to: [125.72, 43.08], t0: 23.85, dur: 3.0, km: 125 },
    { kind: 'sickle', from: [144.03, 49.48], to: [138.71, 48.65], t0: 23.9, dur: 3.2, km: 125 },
    { kind: 'flag', img: 'us', from: [126.18, 27.8], to: [124.5, 31.0], t0: 27.4, km: 175 },
    { kind: 'flag', img: 'us', from: [135.5, 28.3], to: [135.5, 32.87], t0: 27.5, km: 175 },
    { kind: 'flag', img: 'us', from: [143.0, 31.0], to: [146.5, 34.0], t0: 27.6, km: 175 },
  ];
  const WALL = { line: [[126.15, 37.74], [126.68, 37.95], [127.05, 38.25], [127.5, 38.31], [128.0, 38.28], [128.36, 38.62]], t0: 5.6, t1: 7.3, height: 125, panel: 62, wireMinLon: 126.3 };
  const FIGHT = { t0: 7.45, t1: 9.6, center: [127.3, 38.3], flagKm: 88, puffs: { lon: 126.0, lat: 37.2, dlon: 2.8, dlat: 1.45, n: 16 },
    flags: [{ img: 'kr', a: [127.15, 38.78], b: [127.5, 38.62], ph: 0, rot: 22, trail: true },
      { img: 'kp', a: [129.15, 38.72], b: [128.75, 38.55], ph: 1.7, rot: -10 },
      { img: 'kp', a: [125.75, 37.8], b: [126.1, 37.98], ph: 3.1, rot: -32 }] };

  function fills(ctx, cam, t) {
    if (t < 12.3) {
      const a = 0.9 * clamp((t + 0.1) / 0.3);
      C.fill(ctx, cam, ['PRK'], { color: COL.red, alpha: a, hatch: 0.72 });
      C.fill(ctx, cam, ['KOR'], { color: COL.blue, alpha: Math.min(1, a * 1.06), hatch: 0.6 });
    }
    if (t > 10.85 && t < 18.9) {   // one country again: purple grows from the middle (organic front)
      const r = 900 * ease(clamp((t - 10.85) / 1.3));
      C.fill(ctx, cam, ['PRK', 'KOR'], { color: COL.purple, alpha: 0.96, outline: 0, clip: t < 12.2 ? C.circlePath(cam, 127.4, 38.15, r, 72, 0.35) : null });
    }
    if (t > 14.1) C.fill(ctx, cam, ['JPN', 'TWN', 'KARAFUTO'], { color: COL.orange, alpha: 0.92 * clamp((t - 14.1) / 0.1), outline: 0.6 });
    if (t > 17.75) {   // annexed: S -> N wipe
      const front = lerp(33.0, 43.3, ease(clamp((t - 17.75) / 1.25)));
      C.fill(ctx, cam, ['PRK', 'KOR'], { color: COL.orange, alpha: 0.92, outline: 0, clip: t < 19.05 ? C.halfPlanePath(cam, front) : null });
    }
    if (t > 18.95) {
      const r = 2300 * ease(clamp((t - 18.95) / 1.6));
      C.fill(ctx, cam, t > 23.25 ? ['MANCH_S'] : ['MANCH'], { color: COL.orange, alpha: 0.88, outline: 0.5, clip: t < 20.6 ? C.circlePath(cam, 126.0, 41.0, r) : null });
    }
    if (t > 23.25) C.fill(ctx, cam, ['RUS', 'MNG', 'MANCH_N'], { color: COL.ussr, alpha: 0.96, outline: 0 });
  }

  const caps = C.captions(CAPS);
  return {
    flat: true, duration: 29.8, camera,
    shutter(t) { return (t > 0.2 && t < 1.7) || (t > 14.26 && t < 14.7) || (t > 23.23 && t < 23.6) ? 1 : 0.3; },
    sfx: [{ t: 0.05, s: 'whoosh_soft', g: -14 }, { t: 0.78, s: 'pop_soft', g: -16 }, { t: 1.08, s: 'pop_soft', g: -16 }, { t: 1.9, s: 'impact', g: -16 },
      { t: 4.22, s: 'whoosh_light', g: -16 }, { t: 5.6, s: 'land', g: -16 }, { t: 7.5, s: 'boom_soft', g: -18 }, { t: 8.3, s: 'boom_soft', g: -20 }, { t: 10.85, s: 'whoosh_soft', g: -16 },
      { t: 12.75, s: 'pop_soft', g: -16 }, { t: 14.26, s: 'whoosh_light', g: -12 }, { t: 14.5, s: 'impact', g: -15 }, { t: 15.22, s: 'pop_soft', g: -16 }, { t: 15.95, s: 'whoosh_soft', g: -16 },
      { t: 17.75, s: 'whoosh_soft', g: -16 }, { t: 18.95, s: 'whoosh_soft', g: -17 }, { t: 20.3, s: 'tick', g: -18 }, { t: 23.23, s: 'whoosh_light', g: -12 }, { t: 23.75, s: 'whoosh_soft', g: -16 },
      { t: 23.85, s: 'pop_soft', g: -16 }, { t: 27.4, s: 'pop_soft', g: -17 }, { t: 27.55, s: 'pop_soft', g: -17 }],
    update(t, st) { st.params.baseBorder = 0.0; },
    drawWorld(t, ctx, cam) {
      fills(ctx, cam, t);
      C.wall(ctx, cam, t, WALL);
      for (const f of FLAGS) C.flagCard(ctx, cam, t, f);
      for (const c of CHIPS) C.chip(ctx, cam, t, c);
      C.fight(ctx, cam, t, FIGHT);
      for (const a of ARROWS) C.dottedArrow(ctx, cam, t, a);
      C.timelineBar(ctx, cam, t, { t0: 19.85, t1: 23.2, drawT0: 20.3, drawDur: 1.9, from: [126.31, 47.25], to: [141.36, 44.6], labels: ['1910', '1945'], km: 115 });
      for (const b of BADGES) C.badge(ctx, cam, t, b);
      C.surrenderFlag(ctx, cam, t, { t0: 23.75, t1: 25.1, lon: 137.8, lat: 35.9, km: 640 });
      C.popWord(ctx, cam, t, { text: 'ENEMIES', t0: 1.9, t1: 4.22, lon: 127.45, lat: 38.42, size: 0.125 });
      C.flyNumber(ctx, t, { text: '1910', t0: 14.5, t1: 15.42 });
    },
    drawHud(t, ctx) { caps.draw(ctx, t, api.W, api.H); },
  };
}

// ALLIES — look test for the R5 "flag flows into the country" device (stills + short clip for approval).
export async function build(api) {
  const { S2, EASE } = api;
  const { FlagChar, clamp, smooth } = S2;
  const FL = await api.flags(['FR', 'GB', 'PT', 'CN', 'AU', 'US']);
  const img = {}; for (const c of ['us', 'gb', 'pt', 'pk', 'au', 'nz']) img[c] = await api.image(`/assets/flags/${c}.png`);
  const cam = api.camera([
    { t: 0, lon: -92, lat: 40, globe: 0.50, hold: 2.8, drift: { pan: [0.6, 0] } },
    { t: 3.4, lon: -5, lat: 47.5, span: 2700, ease: 'ref', hold: 2.6, drift: { zoom: 1.5 } },
    { t: 6.6, lon: 88, lat: 34, globe: 0.50, ease: 'ref', hold: 2.6, drift: { pan: [0.6, 0] } },
    { t: 9.8, lon: 150, lat: -30, globe: 0.50, ease: 'ref', hold: 3.0, drift: { pan: [0.6, 0] } },
  ]);
  // house look (user): waving + slightly transparent flag
  const LOOK = { alpha: 0.80, wave: 2.4, terrain: 0.35 };
  // R5 flow-in: the flag pours into the country from one side with a soft feathered edge (~0.55 s), then waves.
  const flow = (st, t, codes, flagIdx, bbox, t0, seed, r0, r1, dur = 0.55, feather = 260) => {
    if (t < t0) return;
    const r = r0 + (r1 - r0) * EASE.soft(clamp((t - t0) / dur));
    for (const c of codes) {
      st.flagFill(c, flagIdx, LOOK.alpha, LOOK.wave, bbox, LOOK.terrain);
      st.grow(c, { seed, radius: r, noise: 0, feather });
      st.border(c, 1);
    }
  };
  const chars = [
    new FlagChar({ img: img.us, lon: -98, lat: 39.5, size: 0.10, t0: 0.1, t1: 3.0, expr: [[0, 'neutral'], [0.9, 'shocked']] }),
    new FlagChar({ img: img.gb, lon: -1.8, lat: 52.6, size: 0.12, t0: 3.5, t1: 6.2, refSpan: 2700, expr: [[0, 'happy']] }),
    new FlagChar({ img: img.pt, lon: -8.0, lat: 39.7, size: 0.12, t0: 3.6, t1: 6.2, refSpan: 2700, expr: [[0, 'celebrating']] }),
    new FlagChar({ img: img.pk, lon: 69.5, lat: 29.5, size: 0.09, t0: 6.7, t1: 9.4, expr: [[0, 'happy']] }),
    new FlagChar({ img: img.nz, lon: 172.5, lat: -41.5, size: 0.08, t0: 9.9, t1: 13, expr: [[0, 'shocked']] }),
  ];
  return {
    duration: 12.8, camera: cam, sfx: [],
    update(t, st) {
      st.params.baseBorder = 0.45;
      // France's flag flows into the USA from the east coast (exactly the R5 Italy-over-USA move)
      flow(st, t, ['USA'], FL.FR, [-125, -66.9, 24.5, 49.4], 0.5, [-40, 37], 2900, 9000);
      // Britain and Portugal, each with its own flag
      flow(st, t, ['GBR'], FL.GB, [-8.2, 1.8, 49.9, 60.9], 3.6, [-4, 70], 900, 2300, 0.5, 120);
      flow(st, t, ['PRT'], FL.PT, [-9.6, -6.2, 36.9, 42.2], 4.0, [-20, 39.5], 900, 1500, 0.45, 60);
      // Pakistan + China united under one flag (one continuous flag across both)
      flow(st, t, ['CHN', 'PAK'], FL.CN, [60.8, 134.8, 18.1, 53.6], 6.9, [150, 35], 1300, 8200, 0.7, 380);
      if (t > 6.9) { st.owner('PAK', 'CHN'); }
      // Australia + New Zealand: one enormous country, one flag
      flow(st, t, ['AUS', 'NZL'], FL.AU, [113.1, 178.6, -47.3, -10.6], 10.1, [95, -28], 1500, 9000, 0.75, 380);
      if (t > 10.1) { st.owner('NZL', 'AUS'); }
    },
    drawWorld(t, ctx, camera) { for (const c of chars) c.draw(ctx, t, camera); },
    drawHud() {},
  };
}

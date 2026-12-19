// Props lab: every prop of the `hidden` video on the real map (for review before the video).
export async function build(api) {
  const P = await import('/engine/web/props.js?v=' + Date.now());
  const { FlagChar, drawLabel } = api.S2;
  const BRA = await api.image('/assets/props/bra_brazil.png'), FIN = await api.image('/assets/props/shark_fin.png'), GC = await api.image('/assets/props/gigachad_meme.png');
  const F = {}; for (const c of ['br', 'de', 'se', 'td', 'tr', 'pt', 'es', 'pl', 'ly', 'us']) F[c] = await api.image(`/assets/flags/${c}.png`);
  const cam = api.camera([
    { t: 0, lon: -58, lat: -17, span: 7200 },
    { from: 4.6, t: 5.0, lon: 13.5, lat: 50.6, span: 1700, ease: 'soft', path: 'direct' },
    { from: 8.1, t: 8.5, lon: 20.2, lat: 61.2, span: 1500, ease: 'soft', path: 'direct' },
    { from: 10.0, t: 11.5, lon: 16.5, lat: 57.5, span: 1700, ease: 'soft', path: 'direct' },
    { from: 11.6, t: 12.0, lon: 18.5, lat: 13.5, span: 3800, ease: 'soft', path: 'direct' },
    { from: 15.1, t: 15.5, lon: -62, lat: 36, globe: 0.62, ease: 'soft', path: 'direct' },
    { from: 18.6, t: 19.0, lon: -5.5, lat: 40, span: 1500, ease: 'soft', path: 'direct' },
  ]);
  const fc = (o) => new FlagChar(Object.assign({ size: 0.13 }, o));
  const chars = [
    fc({ img: F.br, lon: -45, lat: -3, t0: 3.0, t1: 4.8, expr: [[0, 'angry']], label: [{ t0: 3.1, t1: 4.8, text: 'Stop spelling me!' }] }),
    fc({ img: F.us, lon: -64, lat: -36, t0: 3.2, t1: 4.8, expr: [[0, 'nervous']] }),
    fc({ img: F.pl, lon: 20.5, lat: 52.6, size: 0.12, t0: 6.2, t1: 8.4, expr: [[0, 'nervous']], label: [{ t0: 6.6, t1: 8.4, text: 'Oh no. Not again!' }] }),
    fc({ img: F.de, lon: 10.2, lat: 51.2, size: 0.12, t0: 5.0, t1: 8.4, expr: [[0, 'smug']], label: [{ t0: 5.4, t1: 6.5, text: "Relax, it's just a little cold!" }] }),
    fc({ img: F.se, lon: 15.2, lat: 62.5, size: 0.12, t0: 9.0, t1: 11.8, expr: [[0, 'nervous']], label: [{ t0: 10.0, t1: 11.8, text: 'Is that... a fin?!' }] }),
    fc({ img: F.td, lon: 18.7, lat: 15.5, size: 0.15, t0: 12.1, t1: 12.75, expr: [[0, 'smug']] }),
    fc({ img: F.ly, lon: 17.0, lat: 28.5, size: 0.1, t0: 12.4, t1: 15.4, expr: [[0, 'shocked']], label: [{ t0: 13.4, t1: 15.4, text: 'How is his jawline that sharp?!' }] }),
    fc({ img: F.tr, lon: 35, lat: 39, size: 0.1, t0: 15.6, t1: 18.8, expr: [[0, 'nervous']], label: [{ t0: 16.8, t1: 18.8, text: "Please... don't look at me." }] }),
    fc({ img: F.es, lon: -3.5, lat: 40.2, size: 0.13, t0: 19.0, t1: 21, expr: [[0, 'angry']], bounce: [19.5, 19.9, 20.3], label: [{ t0: 19.55, t1: 21, text: '¡AY! ¡AY! ¡AY!' }] }),
    fc({ img: F.pt, lon: -8.2, lat: 39.0, size: 0.1, t0: 19.0, t1: 21, expr: [[0, 'celebrating']], label: [{ t0: 20.1, t1: 21, text: 'Ha! Finally! Revenge!' }] }),
  ];
  const germRoutes = [[19.5, 52.2], [2.8, 47.5], [14.8, 47.6], [15.6, 49.9], [5.6, 52.1], [6.0, 50.6], [16.5, 51.0]];
  return {
    duration: 21, camera: cam, sfx: [], T: {},
    update(t, st) {},
    drawWorld(t, ctx, camera) {
      const W = camera.W, H = camera.H;
      if (t < 4.9) {   // BRA
        P.drawPopLetters(ctx, W / 2, H * 0.2, W * 0.2, [{ ch: 'B', t: 0.3 }, { ch: 'R', t: 0.65 }, { ch: 'A', t: 1.0 }], t);
        const a = api.project(camera, -74, -12), b = api.project(camera, -34.8, -12), c = api.project(camera, -56, -14);
        const bw = Math.hypot(b[0] - a[0], b[1] - a[1]) * 1.4; P.drawBraImage(ctx, BRA, c[0], c[1] + bw * 0.33, bw, t, 1.3);
      } else if (t < 8.4) {   // GERMS
        const c0 = api.project(camera, 10.3, 51.1); const sz = W * 0.095;
        germRoutes.forEach(([lo, la], i) => { const k = Math.max(0, Math.min(1, (t - 5.3 - i * 0.18) / 2.2)); const p = api.project(camera, 10.3 + (lo - 10.3) * k, 51.1 + (la - 51.1) * k);
          P.drawGerm(ctx, p[0], p[1], sz * (0.75 + 0.1 * (i % 3)), t, i + 1, { form: i % 3 === 0 }); });
      } else if (t < 11.8) {   // FIN around Sweden (Gulf of Bothnia / Baltic loop)
        const WP = [[21.6, 63.6], [19.6, 62.4], [19.3, 61.0], [20.6, 60.3], [22.3, 61.4], [21.9, 63.2], [20.0, 62.6], [19.6, 61.0], [19.9, 59.6], [19.4, 58.1], [17.9, 56.6], [15.6, 55.6], [13.0, 55.2], [10.6, 55.9]];
        const spl = (k) => { const n = WP.length - 1, x = Math.max(0, Math.min(n - 1e-6, k)), i = Math.floor(x), f = x - i;
          const P0 = WP[Math.max(0, i - 1)], P1 = WP[i], P2 = WP[i + 1], P3 = WP[Math.min(n, i + 2)];
          const cr = (a, b, c, d) => 0.5 * (2 * b + (-a + c) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (-a + 3 * b - 3 * c + d) * f * f * f);
          return [cr(P0[0], P1[0], P2[0], P3[0]), cr(P0[1], P1[1], P2[1], P3[1])]; };
        const path = (tt) => { const q = spl((tt - 8.6) * 4.0); return api.project(camera, q[0], q[1]); };
        P.drawFinImage(ctx, FIN, path, W * 0.2, t, 8.6);
      } else if (t < 15.4) {   // GIGACHAD (overlay on the Chad flag character)
        
      } else if (t < 18.8) {   // THANKSGIVING calendar over the USA
        const p = api.project(camera, -98, 40); P.drawCalendar(ctx, p[0], p[1] - W * 0.05, W * 0.26, t, 15.9, { label: 'THANKSGIVING' });
      } else {   // IMPACT on Portugal (the pinky toe)
        const p = api.project(camera, -8.3, 39.6); P.drawImpact(ctx, p[0], p[1], W * 0.13, t, 19.4, 'OUCH!');
      }
      for (const c of chars) c.draw(ctx, t, camera);
      if (t > 12.5 && t < 15.4) { const p = api.project(camera, 18.7, 15.5); P.drawGigachadImage(ctx, GC, p[0], p[1] + W * 0.12, W * 0.5, t, 12.6, { rays: false, glow: false, shades: false }); }
    },
    drawHud() {},
  };
}

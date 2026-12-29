// All text methods of the reference on our map, 2.2 s each (engine/web/tales_text.js)
import { makeTales } from '/engine/web/globetales.js'; import { makeText } from '/engine/web/tales_text.js';
export async function build(api) {
  const SH = await (await fetch('/projects/texttest/shapes.json')).json(), G = makeTales(api, { shapes: SH }), X = makeText(G, api), { u } = G, D = 2.2, S = (i) => i * D, P = (cs, a, b) => api.project(cs, a, b), gb = await api.image('/assets/flags/gb.png'), it = await api.image('/assets/flags/it.png');
  const V = [[13.4, 47.6, 900], [28, 53.6, 1000], [10.4, 56, 900], [7, 47, 2600], [-73, -32, 4200], [-6, 44, 3000], [13.4, 47.6, 1100]], cam = G.camera(V.flatMap(([lon, lat, span], i) => [{ t: S(i) + 0.35, d: i ? 0.9 : 0.01, lon, lat, span, tilt: 14, drift: 3 }]), [[0, -8], [2.6, 6], [5, -7], [7.5, 8], [10, -6], [12.5, 7], [16, -8]]);
  const F = [['AUT', '#c81a26', 0], ['BLR', '#1fa84a', 1], ['DNK', '#c81a26', 2], ['CHL', '#c81a26', 4], ['AUT', '#c81a26', 6]];
  return { duration: S(7), flat: true, sharp: true, T: {}, sfx: [], camera: cam,
    update(t, st) { st.params.exposure = 1; st.params.baseBorder = 0.35; for (const [c, col, i] of F) { const k = G.life(t, S(i) + 0.3, S(i + 1) - 0.55, 0.05, 0.15); if (k > 0) { st.fill(c, col, 0.82 * k); st.flash(c, Math.max(0, 1 - (t - S(i) - 0.3) / 0.45)); st.border(c, k); } } },   // white flash that settles into the colour
    drawWorld(t, ctx, cs) {
      X.track(ctx, cs, t, { text: 'A|US|TRIA', lon: 14.2, lat: 47.6, size: 104, t0: S(0) + 0.45, t1: S(1) - 0.55, hiT: S(0) + 1.0 });
      X.plate(ctx, cs, t, { text: 'BELAR|US|', lon: 28, lat: 53.5, size: 78, t0: S(1) + 0.4, t1: S(2) - 0.55, hiT: S(1) + 1.1 });
      X.plate(ctx, cs, t, { text: 'Copenhagen', lon: 12.57, lat: 55.68, dy: -62, size: 50, dark: true, ping: true, t0: S(2) + 0.45, t1: S(3) - 0.55 }); X.blur(ctx, cs, t, { text: 'North Sea', lon: 5.6, lat: 56.6, size: 84, t0: S(2) + 0.6, t1: S(3) - 0.6, rot: -6 });
      X.stem(ctx, cs, t, { text: 'London', img: gb, lon: -0.12, lat: 51.5, size: 56, t0: S(3) + 0.4, t1: S(4) - 0.55 }); X.stem(ctx, cs, t, { text: 'Rome', img: it, lon: 12.5, lat: 41.9, size: 56, t0: S(3) + 0.75, t1: S(4) - 0.55 }); X.loop(ctx, cs, t, { lon: 12.5, lat: 41.9, rx: 90, ry: 62, t0: S(3) + 1.05, t1: S(4) - 0.55 });
      X.curve(ctx, cs, t, { text: 'LOOOOONG', pts: [[-78.5, -52], [-78, -45], [-77, -38], [-75.5, -30], [-74, -22], [-73.5, -17]], size: 96, gap: 0.07, t0: S(4) + 0.45, t1: S(5) - 0.55 });
      X.neon(ctx, cs, t, { text: 'Unpredictable', lon: -9, lat: 47, size: 118, t0: S(5) + 0.45, t1: S(6) - 0.55 });
      X.track(ctx, cs, t, { text: 'Austria', lon: 14, lat: 47.6, size: 92, t0: S(6) + 0.45, t1: 99 }); X.strike(ctx, cs, t, { lon: 14, lat: 47.6, w: 420, t0: S(6) + 1.1, t1: 99 }); if (t > S(6)) { const p = P(cs, 14, 47.6); X.arrow(ctx, t, { a: [p[0] - 200 * u, p[1] - 330 * u], b: [p[0] - 60 * u, p[1] - 80 * u], bend: -90, t0: S(6) + 1.35, t1: 99 }); X.blur(ctx, cs, t, { text: 'not this one', lon: 14, lat: 47.6, dx: -170, dy: -385, size: 72, t0: S(6) + 1.2, t1: 99, color: '#ffe21a' }); }
    }, drawHud() {} };
}

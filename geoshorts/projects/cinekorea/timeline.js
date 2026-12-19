// CINEKOREA — CineShorts v2 test: 1:1 style recreation of reference C6 0–29.3 s (camera = measured track).
export async function build(api) {
  const { S2 } = api; const { clamp, lerp, smooth } = S2;
  const W = api.W, H = api.H, PR = '/projects/cinekorea/';
  const get = async (f) => (await fetch(PR + f)).json();
  const TRACK = await get('camtrack.json');
  // camera: the measured reference track, linear between samples; a cut = two samples < 0.05 s apart
  const keys = TRACK.map((k, i) => (i === 0 ? { t: k.t, lon: k.lon, lat: k.lat, span: k.span, roll: k.roll, tilt: 0 }
    : { from: TRACK[i - 1].t + (k.t - TRACK[i - 1].t < 0.05 ? (k.t - TRACK[i - 1].t) * 0.9 : 0), t: k.t, lon: k.lon, lat: k.lat, span: k.span, roll: k.roll, tilt: 0, ease: 'linear', path: 'direct' }));
  const cam = api.camera(keys);
  return { flat: true, duration: 29.8, camera: cam, sfx: [], update(t, st) { st.params.baseBorder = 0.0; }, drawWorld() {}, drawHud() {} };
}

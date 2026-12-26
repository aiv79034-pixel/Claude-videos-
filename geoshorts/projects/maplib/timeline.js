// Map library demo: one still per second = one of the reference channel's map looks, all from the shared world (no project bake).
import { makeTales } from '/engine/web/globetales.js';
export async function build(api) {
  const G = makeTales(api, {}); G.setSharp = 1;
  const V = [
    { lon: 0, lat: 5, span: 34000, look: 'sheet', roll: 9 }, { lon: 20, lat: 10, span: 19000, look: 'satellite' }, { lon: 175, lat: 0, span: 15000, look: 'satellite' }, { lon: -95, lat: 28, span: 7500, look: 'parchment', tilt: 10 },
    { lon: 14, lat: 47, span: 5000, look: 'dark', tilt: 14 }, { lon: -75, lat: 5, span: 12000, look: 'white' }, { lon: 80, lat: 24, span: 4200, look: 'satellite', tilt: 20 }, { lon: -62, lat: -25, span: 6500, look: 'parchment', tilt: 8 }];
  const at = (t) => V[Math.min(V.length - 1, Math.max(0, Math.floor(t)))];
  return { duration: V.length, flat: true, sharp: true, camera: { at: (t) => { const v = at(t); return { lon: v.lon, lat: v.lat, span: v.span, tilt: v.tilt || 0, roll: v.roll ?? 4, heading: 0 }; } },
    update(t, st) { const v = at(t); st.params.exposure = 1; st.params.baseBorder = v.look === 'satellite' ? 0.35 : 0; G.look(st, v.look); if (v.look === 'parchment') { st.fill('USA', '#2f9fb0', 0.9); st.fill('MEX', '#d9822b', 0.9); st.fill('CAN', '#c02a2f', 0.9); st.fill('BRA', '#2fd12f', 0.9); st.fill('ARG', '#c01a20', 0.9); st.fill('PER', '#d9822b', 0.9); } if (v.look === 'white') { st.fill('BRA', '#e08a1e', 1); st.fill('USA', '#2f3ee0', 1); } },
    drawWorld() {}, drawHud() {}, sfx: [], T: {} };
}

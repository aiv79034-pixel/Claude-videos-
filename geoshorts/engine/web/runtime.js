// GeoShorts runtime: loads a project timeline, evaluates it per sub-frame, renders the 3D pass + the
// world-attached 2D layer per sub-frame (true motion blur, shutter 180 deg) and the HUD once per frame.
import { GlobeRenderer } from './globe.js';
import { CameraTrack, pose, project, gcDistKm, pxPerKm, R_KM, EASE, CAM } from './camera.js';
import * as S2 from './scene2d.js';

const fontsReady = (async () => {
  const faces = [
    ['Lexend', '/assets/fonts/Lexend.ttf', { weight: '100 900' }],
    ['Playfair', '/assets/fonts/PlayfairDisplay.ttf', { weight: '400 900' }],
    ['Caveat', '/assets/fonts/Caveat.ttf', { weight: '400 700' }],
    ['Fell', '/assets/fonts/IMFellEnglishSC.ttf', {}],
    ['Archivo', '/assets/fonts/ArchivoBlack.ttf', {}],
    ['Anton', '/assets/fonts/Anton-Regular.ttf', {}],
    ['Bebas', '/assets/fonts/BebasNeue-Regular.ttf', {}],
    ['Roboto', '/assets/fonts/Roboto-Medium.ttf', { weight: '500' }],
    ['Roboto', '/assets/fonts/Roboto-Bold.ttf', { weight: '700' }],
    ['Roboto', '/assets/fonts/Roboto-Black.ttf', { weight: '900' }],
    ['Roboto', '/assets/fonts/RobotoItalicVar.ttf', { weight: '100 900', style: 'italic' }],
    ['Poppins', '/assets/fonts/Poppins-SemiBold.ttf', { weight: '600' }],
    ['Poppins', '/assets/fonts/Poppins-Bold.ttf', { weight: '700' }],
    ['Poppins', '/assets/fonts/Poppins-ExtraBold.ttf', { weight: '800' }],
    ['Poppins', '/assets/fonts/Poppins-Black.ttf', { weight: '900' }],
    ['Franklin', '/assets/fonts/LibreFranklin.ttf', { weight: '100 900' }],
    ['Montserrat', '/assets/fonts/Montserrat.ttf', { weight: '100 900' }],
    ['Montserrat', '/assets/fonts/MontserratItalic.ttf', { weight: '100 900', style: 'italic' }],
    ['Rubik', '/assets/fonts/Rubik.ttf', { weight: '300 900' }],
    ['RobotoV', '/assets/fonts/RobotoVar.ttf', { weight: '100 900' }],
    ['Gochi', '/assets/fonts/GochiHand-Regular.ttf', {}],
    ['FredokaOne', '/assets/fonts/FredokaOne-Regular.ttf', {}],
    ['Marker', '/assets/fonts/PermanentMarker-Regular.ttf', {}],
  ];
  for (const [n, u, d] of faces) { const f = new FontFace(n, `url(${u})`, d); await f.load(); document.fonts.add(f); }
})();

export async function boot(projectName, W, H, FPS) {
  await fontsReady;
  const base = `/build/${projectName}/tex/`;
  const manifest = await (await fetch(base + 'manifest.json')).json();
  const glc = document.getElementById('gl'), wc = document.getElementById('world'), hc = document.getElementById('hud');
  wc.width = hc.width = W; wc.height = hc.height = H;
  const R = new GlobeRenderer(glc, W, H); window.GS_R = R;
  await R.load(base, manifest);
  const reg = manifest.registry;
  const api = {
    W, H, FPS, EASE, S2, R_KM, project, pxPerKm, gcDistKm,
    id(code) { const c = reg.countries[code] || reg.seas[code] || (reg.custom || {})[code]; if (!c) throw new Error('unknown feature ' + code); return c.id; },
    country(code) { return reg.countries[code]; },
    camera(keys) { return new CameraTrack(keys, W, H); },
    async image(url) { return await S2.loadImage(url); },
    async flags(codes) {  // flag textures for shader fills; returns {code: index}
      const urls = codes.map((c) => `/assets/flags/${c.toLowerCase()}.png`);
      await R.loadFlags(urls); const m = {}; codes.forEach((c, i) => (m[c] = i)); return m;
    },
    async exists(url) { try { const r = await fetch(url, { method: 'HEAD' }); return r.ok; } catch (e) { return false; } },
    renderer: R, manifest,
    areaAt(code, km) { const a = manifest.areas[code]; const i = km / a.step, k = Math.floor(i); if (k >= a.area.length - 1) return a.area[a.area.length - 1]; return a.area[k] + (a.area[k + 1] - a.area[k]) * (i - k); },
    kmForArea(code, area) { const a = manifest.areas[code].area, st = manifest.areas[code].step; for (let i = 1; i < a.length; i++) if (a[i] <= area) { return st * (i - 1 + (a[i - 1] - area) / Math.max(a[i - 1] - a[i], 1e-6)); } return st * a.length; },
  };
  const mod = await import(`/projects/${projectName}/timeline.js?v=${Date.now()}`);
  const tl = await mod.build(api);
  CAM.flat = !!tl.flat;
  const wctx = wc.getContext('2d'), hctx = hc.getContext('2d');

  // overlay state helper handed to timeline.update each sub-frame
  const hexRGB = (h) => { const n = parseInt(h.replace('#', ''), 16); return [(n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255]; };
  function makeState() {
    R.resetPalette(); R.params.band = null; R.params.paper = null; R.params.dim = 0; R.params.mapStyle = null; R.params.sheet = 0;
    const st = {
      scene: true, radial: 0, radialC: [0.5, 0.5], blur: 0,
      fill(code, color, alpha = 0.72) { const id = api.id(code); R.setPal(id, 0, [...hexRGB(color), alpha]); return st; },
      flash(code, a) { const id = api.id(code); const o = (1 * 4096 + id) * 4; R.palData[o + 1] = a; return st; },
      shrink(code, km) { const id = api.id(code); const o = (1 * 4096 + id) * 4; R.palData[o] = km; return st; },
      border(code, a = 1) { const id = api.id(code); const o = (1 * 4096 + id) * 4; R.palData[o + 2] = a; return st; },
      owner(code, ownerCode) { const id = api.id(code); const o = (1 * 4096 + id) * 4; R.palData[o + 3] = api.id(ownerCode); return st; },
      grow(code, { seed, radius, noise = 60, color, alpha = 0.72, freq = 0.6, feather = 0 }) {
        const id = api.id(code);
        R.setPal(id, 2, [seed[0], seed[1], radius, noise]);
        R.setPal(id, 3, color ? [...hexRGB(color), alpha] : [0, 0, 0, 0]);
        const o = (6 * 4096 + id) * 4; R.palData[o] = freq; R.palData[o + 1] = feather; return st;
      },
      flagFill(code, index, alpha = 1, ripple = 1, bbox, terrain = 0) {
        const id = api.id(code); R.setPal(id, 4, [index, alpha, ripple, terrain]);
        R.setPal(id, 5, bbox); return st;
      },
      params: R.params,
    };
    return st;
  }

  function camAt(t) { return pose(tl.camera.at(t), W, H); }
  let lastZoomDominant = false;
  function subframes(t) {
    if (tl.sharp) { lastZoomDominant = false; return 1; }   // reference channel has no camera motion blur
    const dt = 1 / FPS;
    const a = tl.camera.at(t - dt * 0.5), b = tl.camera.at(t + dt * 0.5);
    const ca = pose(a, W, H);
    const pan = gcDistKm([a.lon, a.lat], [b.lon, b.lat]) * pxPerKm(ca);
    const zoom = Math.abs(Math.log(b.span / a.span)) * Math.hypot(W, H) * 0.5;
    const rot = Math.abs((b.heading - a.heading) + (b.roll - a.roll)) * Math.PI / 180 * H * 0.5;
    const px = Math.max(pan * 0.5, zoom * 0.9, rot * 0.5);   // 180 deg shutter for pans, ~320 deg for zooms (ref dives streak hard)
    lastZoomDominant = zoom * 0.9 > pan * 0.5;
    return Math.max(1, Math.min(20, Math.ceil(px / (W / 360))));
  }

  window.GS = {
    duration: tl.duration,
    frame(t) {
      let n = subframes(t); const zoomDominant = lastZoomDominant;
      const probe = makeState(); tl.update(t, probe, api);
      if (probe.blur) n = Math.max(n, probe.blur);
      R.beginFrame();
      for (let i = 0; i < n; i++) {
        const sh = (zoomDominant ? 0.9 : 0.5) * (tl.shutter ? tl.shutter(t) : 1);
        const ts = n === 1 ? t : t + ((i + 0.5) / n - 0.5) * sh / FPS;
        const st = makeState(); tl.update(ts, st, api); R.uploadPalette();
        const cam = camAt(ts);
        const PN = tl.panels && tl.panels(ts);
        wctx.setTransform(1, 0, 0, 1, 0, 0); wctx.clearRect(0, 0, W, H);
        if (PN) {   // split screen: every panel has its own camera and its own world layer; later panels lie on top
          for (const p of PN) {
            const r = [p.r[0] * W, p.r[1] * H, p.r[2] * W, p.r[3] * H].map(Math.round); if (r[2] <= r[0] || r[3] <= r[1]) continue;
            const pc = pose(p.cam, W, H), dx = Math.round((p.c[0] - 0.5) * W), dy = Math.round((p.c[1] - 0.5) * H); R.drawScene(pc, ts, { dx, dy, r });
            wctx.save(); wctx.beginPath(); wctx.rect(r[0], r[1], r[2] - r[0], r[3] - r[1]); wctx.clip(); wctx.clearRect(r[0], r[1], r[2] - r[0], r[3] - r[1]); wctx.translate(dx, dy); tl.drawWorld(ts, wctx, pc, st, api, p); wctx.restore();
          }
        } else { if (st.scene) R.drawScene(cam, ts); tl.drawWorld(ts, wctx, cam, st, api); }
        R.accumulate(wc, 1 / n, st.scene);
      }
      const st = makeState(); tl.update(t, st, api);
      hctx.setTransform(1, 0, 0, 1, 0, 0); hctx.clearRect(0, 0, W, H);
      tl.drawHud(t, hctx, camAt(t), st, api);
      R.present(hc, st.radial, st.radialC);
      if (window.GS_DEBUG) { const gl = R.gl; console.log('[gs] glerr', gl.getError(), 'n', n); }
      return n;
    },
  };
  return { duration: tl.duration, regions: manifest.regions.map((r) => r.name), sfx: tl.sfx || [], T: tl.T || {}, haveChars: !!tl.haveChars };
}

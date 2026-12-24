// GeoFlow kit - written from scratch from the 9 "flow" references (refs/new5/f1-f9, measured 2026-12-21).
// Nothing here comes from cine2.js. Works on the 3D globe (or flat map): every world element is projected with
// api.project each sub-frame, so it rides the continuous camera.
//
// Measured reference behaviour this kit reproduces:
//  flyWord   word starts INSIDE the camera (~12x final size, rotated ~-12deg), recedes along z with ease-out-quad
//            in ~0.45 s (scale 1/z: 4.8x, 3.0x, 2.3x, 1.85x ... 1.0x on successive 30 fps frames), glow fades in
//            from 0.1 to 0.5 of the flight, rests with a slight 3D yaw/roll, pinned to a world point. Exit: it flies
//            back THROUGH the camera (grows + rises) in ~0.3 s. Real motion blur from sub-samples.
//  typeWord  letters pop one by one (L->R, 45 ms apart) with overshoot and a per-letter wobble, glow halo.
//  border    electric light: 2-3 bright heads with long fading tails race along the border (white core, blue
//            glow) ~2 s, then the settled outline (white 2.2 px @480 with soft white glow) fades in.
//  tint      translucent gradient fill (strong on one side, fading across), fades in 0.35 s.
//  stat      big Poppins number counting up, vertical gradient fill + same-colour glow, person icons pop in.
//  captions  Roboto Medium white, ~0.021 H, centred at 0.81 H, chunk fades in over 0.12 s.
import { pose } from './camera.js';
export const HL = { yellow: '#ffe83d', cyan: '#3ff0ff', pink: '#ff5fd2', lime: '#9dff4a', orange: '#ffa630' };   // pencil highlight colours
export const FC = {
  orange: ['#ffb347', '#f07a12'], cyan: ['#7ff3ff', '#17bfff'], yellow: ['#fff36a', '#ffd400'],
  red: ['#ff6b6b', '#ff2d3d'], green: ['#b6ff6a', '#39d353'], white: ['#ffffff', '#e8eef7'],
  glowBlue: '#5f86ff', glowRed: '#ff2440', glowCyan: '#19c8ff', glowYellow: '#ffd000',
};

export function makeFlow(api, { shapes = {}, images = {} } = {}) {
  const { W, H } = api; const u = H / 1920;
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), lerp = (a, b, k) => a + (b - a) * k;
  const eOut2 = (x) => 1 - (1 - clamp(x)) ** 2, eOut3 = (x) => 1 - (1 - clamp(x)) ** 3, eIn2 = (x) => clamp(x) ** 2;
  const eIO = (x) => { x = clamp(x); return x < 0.5 ? 4 * x * x * x : 1 - (-2 * x + 2) ** 3 / 2; };
  const back = (x, s = 2.2) => { x = clamp(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2; };
  const P = (cam, lon, lat, alt = 0) => api.project(cam, lon, lat, alt);
  const life = (t, t0, t1, fi = 0.3, fo = 0.3) => clamp((t - t0) / fi) * (t1 == null ? 1 : 1 - clamp((t - t1) / fo));
  const rnd = (n) => { const v = Math.sin(n * 91.7 + 13.3) * 43758.5453; return v - Math.floor(v); };

  // ---------- geometry helpers ----------
  const ringsOf = (key) => (Array.isArray(key) ? key.flatMap((k) => shapes[k] || []) : shapes[key] || []);
  function tracePath(ctx, cam, rings) {   // closed screen path; rings partly behind the globe are skipped
    ctx.beginPath(); let any = false;
    for (const r of rings) {
      let ok = true; const pts = r.map(([lo, la]) => { const p = P(cam, lo, la); if (!p[2]) ok = false; return p; });
      if (!ok) continue; any = true;
      pts.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.closePath();
    }
    return any;
  }
  // a little local map plane at (lon, lat): px per km along east / north (handles tilt + roll + globe curvature)
  function plane(cam, lon, lat) {
    const d = 0.05, c = P(cam, lon, lat), e = P(cam, lon + d / Math.cos(lat * Math.PI / 180), lat), n = P(cam, lon, lat + d);
    const km = d * 111.2;
    return { x: c[0], y: c[1], ok: c[2], ex: (e[0] - c[0]) / km, ey: (e[1] - c[1]) / km, nx: (n[0] - c[0]) / km, ny: (n[1] - c[1]) / km };
  }
  const ppk = (cam, lon, lat) => { const p = plane(cam, lon, lat); return Math.hypot(p.ex, p.ey); };

  // ---------- sprites (text pre-rendered once, with and without glow) ----------
  const cache = new Map();
  function textSprite(text, o) {
    const key = JSON.stringify([text, o.font, o.size, o.fill, o.glow, o.stroke]);
    if (cache.has(key)) return cache.get(key);
    const fs = o.size, pad = Math.ceil(fs * 0.9);
    const m = document.createElement('canvas').getContext('2d'); m.font = `${o.font} ${fs}px ${o.family || 'Roboto'}`;
    const tw = Math.ceil(m.measureText(text).width), w = tw + pad * 2, h = Math.ceil(fs * 1.25) + pad * 2;
    const mk = () => { const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'); x.font = m.font; x.textAlign = 'center'; x.textBaseline = 'middle'; return [c, x]; };
    const [tc, tx] = mk();
    if (o.shadow !== false) { tx.shadowColor = 'rgba(0,0,0,0.35)'; tx.shadowBlur = fs * 0.06; tx.shadowOffsetY = fs * 0.03; }
    if (o.stroke) { tx.lineJoin = 'round'; tx.lineWidth = fs * 0.12; tx.strokeStyle = o.stroke; tx.strokeText(text, w / 2, h / 2); }
    if (Array.isArray(o.fill)) { const g = tx.createLinearGradient(0, h / 2 - fs * 0.45, 0, h / 2 + fs * 0.45); g.addColorStop(0, o.fill[0]); g.addColorStop(1, o.fill[1]); tx.fillStyle = g; }
    else tx.fillStyle = o.fill || '#fff';
    tx.fillText(text, w / 2, h / 2);
    let gc = null;
    if (o.glow) {
      const [c, x] = mk(); gc = c; x.fillStyle = o.glow;
      for (const [b, a] of [[fs * 0.8, 0.8], [fs * 0.4, 0.9], [fs * 0.16, 1]]) { x.shadowColor = o.glow; x.shadowBlur = b; x.globalAlpha = a; x.fillText(text, w / 2, h / 2); }
      x.globalAlpha = 1; x.shadowBlur = 0; x.lineJoin = 'round'; x.lineWidth = fs * 0.1; x.strokeStyle = o.glow; x.strokeText(text, w / 2, h / 2);
    }
    const s = { tc, gc, w, h, tw };
    cache.set(key, s); return s;
  }

  // draw a sprite as a 3D card: centre (cx, cy) on screen at scale s, yaw ry / pitch rx / roll rz (radians).
  // Perspective comes from slicing the card into vertical strips, each drawn with its own affine map.
  function card3d(ctx, img, cx, cy, s, rz, ry, rx = 0, alpha = 1) {
    if (alpha <= 0.002 || s <= 0) return;
    const w = img.width, h = img.height, F = 1.6 * Math.max(w, h);   // focal in sprite px: mild perspective
    const cz = Math.cos(rz), sz = Math.sin(rz), cy_ = Math.cos(ry), sy = Math.sin(ry), cx_ = Math.cos(rx), sx = Math.sin(rx);
    const pr = (x, y) => {   // sprite coords (centred) -> screen
      let X = x * cy_, Z = x * sy, Y = y;                       // yaw
      const Y2 = Y * cx_ - Z * sx, Z2 = Y * sx + Z * cx_;       // pitch
      const k = F / (F + Z2), X3 = X * k, Y3 = Y2 * k;
      return [cx + s * (X3 * cz - Y3 * sz), cy + s * (X3 * sz + Y3 * cz)];
    };
    const N = Math.abs(ry) + Math.abs(rx) > 0.01 ? 24 : 1;
    ctx.save(); ctx.globalAlpha = alpha;
    for (let i = 0; i < N; i++) {
      const x0 = -w / 2 + (w * i) / N, x1 = -w / 2 + (w * (i + 1)) / N;
      const a = pr(x0, -h / 2), b = pr(x1, -h / 2), c = pr(x0, h / 2);
      const sw = x1 - x0 + (i < N - 1 ? 2 : 0);   // tiny overlap hides seams
      ctx.setTransform((b[0] - a[0]) / (x1 - x0), (b[1] - a[1]) / (x1 - x0), (c[0] - a[0]) / h, (c[1] - a[1]) / h, a[0], a[1]);
      ctx.drawImage(img, x0 + w / 2, 0, sw, h, 0, 0, sw, h);
    }
    ctx.restore();
  }

  // ---------- flyWord: out of the camera, rest pinned to the map, back through the camera ----------
  // o: {text, lon, lat, t0, t1, size (frac of H, default .062), font ('900'), glow colour, fill, rz (deg rest roll),
  //     ry (deg rest yaw), dur (.45), exit ('camera' | 'fade'), from: [x,y] frac start centre, dy (px frac offset)}
  let blurC = null;
  function flyWord(ctx, cam, t, o) {
    const t0 = o.t0, dur = o.dur || 0.45, t1 = o.t1 ?? 1e9, xd = o.exitDur || 0.32;
    if (t < t0 || t > t1 + xd) return;
    const spr = textSprite(o.text, { font: o.font || '900', size: Math.round((o.size || 0.062) * H), fill: o.fill || '#fff', glow: o.glow, family: o.family });
    const anchor = () => { const p = P(cam, o.lon, o.lat); return [p[0] + (o.dx || 0) * W, p[1] + (o.dy || 0) * H, p[2]]; };
    const state = (tt) => {
      const a = anchor(); const rz1 = (o.rz ?? -3) * Math.PI / 180, ry1 = (o.ry ?? 9) * Math.PI / 180;
      if (tt < t0 + dur) {
        const k = clamp((tt - t0) / dur), e = eOut2(k), z = lerp(0.075, 1, e);
        const st = o.from || [0.5, 0.4];
        return { x: lerp(st[0] * W, a[0], e), y: lerp(st[1] * H, a[1], e), s: 1 / z, rz: lerp(rz1 - 0.2, rz1, eOut3(k)), ry: lerp(ry1 + 0.12, ry1, e), g: clamp((k - 0.1) / 0.4), a: 1 };
      }
      const breathe = 1 - 0.03 * clamp((tt - t0 - dur) / 3);
      if (tt <= t1) return { x: a[0], y: a[1], s: breathe, rz: rz1, ry: ry1, g: 1, a: 1 };
      const k = clamp((tt - t1) / xd);
      if (o.exit === 'fade') return { x: a[0], y: a[1], s: breathe * (1 + 0.15 * k), rz: rz1, ry: ry1, g: 1 - k, a: 1 - k };
      const z = lerp(1, 0.12, eIn2(k));
      return { x: a[0], y: a[1] - eIn2(k) * 0.25 * H, s: breathe / z, rz: rz1 - 0.1 * k, ry: ry1 - 0.3 * k, g: 1, a: 1 - clamp((k - 0.6) / 0.4) };
    };
    const fast = (t > t0 + dur * 0.12 && t < t0 + dur * 0.8) || t > t1;
    const N = fast ? 5 : 1, sh = 0.22 / 30;
    let tgt = ctx;
    if (N > 1) {
      if (!blurC) { blurC = document.createElement('canvas'); blurC.width = W; blurC.height = H; }
      tgt = blurC.getContext('2d'); tgt.setTransform(1, 0, 0, 1, 0, 0); tgt.clearRect(0, 0, W, H); tgt.globalCompositeOperation = 'lighter';
    }
    for (let i = 0; i < N; i++) {
      const s = state(N > 1 ? t - sh / 2 + (sh * i) / (N - 1) : t);
      const al = s.a / (N > 1 ? N : 1);
      if (spr.gc && s.g > 0) card3d(tgt, spr.gc, s.x, s.y, s.s, s.rz, s.ry, 0, al * s.g);
      card3d(tgt, spr.tc, s.x, s.y, s.s, s.rz, s.ry, 0, al);
    }
    if (N > 1) { tgt.globalCompositeOperation = 'source-over'; ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.drawImage(blurC, 0, 0); ctx.restore(); }
  }

  // ---------- typeWord: letters pop in one by one, lying on the map ----------
  // o: {text, lon, lat, t0, t1, size, font, fill, glow, rz (deg), gap (s per letter), halo (colour), dx, dy}
  function typeWord(ctx, cam, t, o) {
    const t1 = o.t1 ?? 1e9; if (t < o.t0 || t > t1 + 0.3) return;
    const fs = Math.round((o.size || 0.05) * H), font = `${o.font || '900'} ${fs}px ${o.family || 'Roboto'}`;
    const p = P(cam, o.lon, o.lat); if (!p[2]) return;
    const x0 = p[0] + (o.dx || 0) * W, y0 = p[1] + (o.dy || 0) * H, out = clamp((t - t1) / 0.3);
    ctx.save(); ctx.font = font; const tw = ctx.measureText(o.text).width;
    if (o.halo) {   // big soft colour haze behind the word (RAINIEST place)
      const a = 0.55 * clamp((t - o.t0) / 0.4) * (1 - out), r = tw * 0.75, g = ctx.createRadialGradient(x0, y0, 0, x0, y0, r);
      g.addColorStop(0, o.halo); g.addColorStop(1, 'rgba(0,0,0,0)'); ctx.globalAlpha = a; ctx.fillStyle = g;
      ctx.save(); ctx.translate(x0, y0); ctx.scale(1, 0.55); ctx.translate(-x0, -y0); ctx.fillRect(x0 - r, y0 - r, 2 * r, 2 * r); ctx.restore(); ctx.globalAlpha = 1;
    }
    ctx.translate(x0, y0); ctx.rotate((o.rz ?? -4) * Math.PI / 180);
    let x = -tw / 2; const gap = o.gap || 0.045;
    [...o.text].forEach((ch, i) => {
      const cw = ctx.measureText(ch).width, k = (t - o.t0 - i * gap) / 0.2;
      if (k > 0 && ch !== ' ') {
        const sc = back(k, 2.6) * (1 - out * 0.3), wob = (rnd(i + fs) - 0.5) * 0.5 * (1 - clamp(k));
        const spr = textSprite(ch, { font: o.font || '900', size: fs, fill: o.fill || '#fff', glow: o.glow, family: o.family });
        ctx.save(); ctx.translate(x + cw / 2, -out * fs * 0.6); ctx.rotate(wob); ctx.scale(sc, sc); ctx.globalAlpha = clamp(k * 3) * (1 - out);
        if (spr.gc) ctx.drawImage(spr.gc, -spr.w / 2, -spr.h / 2);
        ctx.drawImage(spr.tc, -spr.w / 2, -spr.h / 2); ctx.restore();
      }
      x += cw;
    });
    ctx.restore();
  }

  // ---------- borders ----------
  const perim = new WeakMap();
  function ringLens(r) {
    if (perim.has(r)) return perim.get(r);
    const L = [0]; for (let i = 1; i < r.length; i++) { const c = Math.cos(r[i][1] * Math.PI / 180); L.push(L[i - 1] + Math.hypot((r[i][0] - r[i - 1][0]) * c, r[i][1] - r[i - 1][1])); }
    perim.set(r, L); return L;
  }
  // o: {key, t0, t1, run (s, 2.0), heads (2), tail (.42 of ring), glow, width, settle (true), settleAt, alpha}
  function border(ctx, cam, t, o) {
    const t1 = o.t1 ?? 1e9; if (t < o.t0 || t > t1 + 0.4) return;
    const rings = ringsOf(o.key), run = o.run ?? 2.0, heads = o.heads || 2, tail = o.tail || 0.42;
    const fade = (o.alpha ?? 1) * (1 - clamp((t - t1) / 0.4)), wd = (o.width || 1) * u;
    const glow = o.glow || FC.glowBlue, k = (t - o.t0) / run;
    const settleA = o.settle === false ? 0 : clamp((t - o.t0 - (o.settleAt ?? run * 0.75)) / 0.5);
    ctx.save(); ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    if (settleA > 0) {   // settled outline
      if (tracePath(ctx, cam, rings)) {
        ctx.globalAlpha = settleA * fade;
        ctx.shadowColor = 'rgba(255,255,255,0.9)'; ctx.shadowBlur = 16 * u; ctx.strokeStyle = 'rgba(255,255,255,0.55)'; ctx.lineWidth = 9 * wd; ctx.stroke();
        ctx.shadowBlur = 6 * u; ctx.strokeStyle = '#fff'; ctx.lineWidth = 4.6 * wd; ctx.stroke(); ctx.shadowBlur = 0;
      }
    }
    if (k < 1.25) {   // racing light
      const big = rings.map((r) => ringLens(r)).reduce((m, L) => Math.max(m, L[L.length - 1]), 0);
      rings.forEach((r, ri) => {
        const L = ringLens(r), tot = L[L.length - 1]; if (tot < big * 0.04) return;   // islands: settle only
        const pts = r.map(([lo, la]) => P(cam, lo, la));
        for (let hd = 0; hd < heads; hd++) {
          const head = (k * (1 + tail) + hd / heads + ri * 0.37) % 1 * tot * (1 + tail);
          const fadeH = (1 - clamp((k - 0.95) / 0.3)) * fade;
          const segs = 28;
          for (let sgi = 0; sgi < segs; sgi++) {   // tail as short pieces with rising alpha
            const s0 = head - tail * tot * (1 - sgi / segs), s1 = head - tail * tot * (1 - (sgi + 1) / segs);
            if (s1 < 0 || s0 > tot) continue;
            const a = (sgi + 1) / segs; ctx.beginPath(); let started = false, ok = true;
            for (let i = 0; i < r.length; i++) {
              if (L[i] < Math.max(0, s0) - 1e-9 || L[i] > Math.min(tot, s1)) continue;
              if (!pts[i][2]) { ok = false; break; }
              started ? ctx.lineTo(pts[i][0], pts[i][1]) : ctx.moveTo(pts[i][0], pts[i][1]); started = true;
            }
            if (!started || !ok) continue;
            ctx.globalAlpha = fadeH * a ** 1.4;
            ctx.shadowColor = glow; ctx.shadowBlur = 22 * u; ctx.strokeStyle = glow; ctx.lineWidth = 10 * wd; ctx.stroke();
            ctx.shadowBlur = 8 * u; ctx.strokeStyle = '#eef3ff'; ctx.lineWidth = 4.2 * wd; ctx.stroke();
          }
        }
      });
      ctx.shadowBlur = 0;
    }
    ctx.restore();
  }

  // ---------- tint: translucent gradient fill ----------
  // o: {key, t0, t1, colors [strong, weak] or one colour, alpha (.62), dir ([-1,0] = strong on the west side), grow}
  function tint(ctx, cam, t, o) {
    const t1 = o.t1 ?? 1e9; if (t < o.t0 || t > t1 + 0.4) return;
    const a = (o.alpha ?? 0.62) * life(t, o.t0, t1, o.fi || 0.35, 0.4); if (a <= 0) return;
    const rings = o.rings || ringsOf(o.key);
    ctx.save(); if (!tracePath(ctx, cam, rings)) { ctx.restore(); return; }
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    for (const r of rings) for (const [lo, la] of r) { const p = P(cam, lo, la); if (!p[2]) continue; x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }
    const cs = Array.isArray(o.colors) ? o.colors : [o.colors || '#f08a24', o.colors || '#f08a24'];
    const d = o.dir || [-1, 0], cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, R = Math.max(x1 - x0, y1 - y0) / 2;
    const g = ctx.createLinearGradient(cx + d[0] * R, cy + d[1] * R, cx - d[0] * R, cy - d[1] * R);
    g.addColorStop(0, cs[0]); g.addColorStop(1, cs[1]);
    if (o.grow) {   // radial reveal from a seed
      const sp = P(cam, o.grow[0], o.grow[1]), rr = Math.hypot(x1 - x0, y1 - y0) * eOut3((t - o.t0) / (o.growDur || 0.8));
      ctx.clip(); ctx.beginPath(); ctx.arc(sp[0], sp[1], Math.max(rr, 0.1), 0, 7);
    }
    ctx.globalAlpha = a; ctx.fillStyle = g; ctx.fill(o.grow ? 'nonzero' : 'evenodd');
    ctx.restore();
  }

  // ---------- stat: counting number with gradient + glow, optional person icons ----------
  // o: {lon, lat, t0, t1, from, to, dec, prefix, suffix, dur, colors, glow, size, icons, iconsDim, dx, dy, sub}
  function person(ctx, x, y, h, col) {
    ctx.fillStyle = col; ctx.beginPath(); ctx.arc(x, y - h * 0.78, h * 0.15, 0, 7); ctx.fill();
    const bw = h * 0.36, bt = y - h * 0.6; ctx.beginPath();
    ctx.moveTo(x - bw / 2, bt + h * 0.08); ctx.quadraticCurveTo(x - bw / 2, bt, x - bw / 2 + h * 0.08, bt); ctx.lineTo(x + bw / 2 - h * 0.08, bt);
    ctx.quadraticCurveTo(x + bw / 2, bt, x + bw / 2, bt + h * 0.08); ctx.lineTo(x + bw / 2, bt + h * 0.32); ctx.lineTo(x + bw * 0.28, bt + h * 0.32);
    ctx.lineTo(x + bw * 0.28, y); ctx.lineTo(x - bw * 0.28, y); ctx.lineTo(x - bw * 0.28, bt + h * 0.32); ctx.lineTo(x - bw / 2, bt + h * 0.32); ctx.closePath(); ctx.fill();
  }
  function stat(ctx, cam, t, o) {
    const t1 = o.t1 ?? 1e9; if (t < o.t0 || t > t1 + 0.3) return;
    const p = P(cam, o.lon, o.lat); if (!p[2]) return;
    const x = p[0] + (o.dx || 0) * W, y = p[1] + (o.dy || 0) * H, out = clamp((t - t1) / 0.3);
    const k = eOut3((t - o.t0) / (o.dur || 1.2)), v = lerp(o.from ?? 0, o.to, k);
    const txt = (o.prefix || '') + v.toFixed(o.dec || 0).replace(/\B(?=(\d{3})+(?!\d))/g, ',') + (o.suffix || '');
    const pop = back((t - o.t0) / 0.25, 2.4) * (1 - out * 0.4);
    const spr = textSprite(txt, { font: o.font || '800', family: 'Poppins', size: Math.round((o.size || 0.06) * H), fill: o.colors || FC.cyan, glow: o.glow || FC.glowCyan });
    ctx.save(); ctx.globalAlpha = 1 - out; ctx.translate(x, y); ctx.rotate((o.rz || 0) * Math.PI / 180); ctx.scale(pop, pop);
    if (spr.gc) { ctx.globalAlpha = (1 - out) * 0.85; ctx.drawImage(spr.gc, -spr.w / 2, -spr.h / 2); ctx.globalAlpha = 1 - out; }
    ctx.drawImage(spr.tc, -spr.w / 2, -spr.h / 2);
    if (o.sub) { const tr = ctx.getTransform(); mainText(ctx, o.sub, 0, spr.h * 0.36, Math.round(0.026 * H), o.subColor || HL.yellow, { m: [tr.a, tr.b, tr.c, tr.d, tr.e, tr.f], alpha: 1 - out }); }
    ctx.restore();
    if (o.icons) {
      const n = o.icons, ih = (o.iconH || 0.03) * H, gap = ih * 0.42, x0 = x - ((n - 1) * gap) / 2, yy = y + (o.size || 0.06) * H * 0.95;
      for (let i = 0; i < n; i++) {
        const kk = back((t - o.t0 - 0.15 - i * 0.05) / 0.22); if (kk <= 0) continue;
        ctx.save(); ctx.globalAlpha = 1 - out; ctx.translate(x0 + i * gap, yy); ctx.scale(kk, kk); ctx.shadowColor = 'rgba(0,0,0,0.45)'; ctx.shadowBlur = 4 * u;
        person(ctx, 0, 0, ih, i < (o.iconsDim ?? 0) ? 'rgba(255,255,255,0.45)' : '#fff'); ctx.restore();
      }
    }
  }

  // ---------- pencil layer: anything drawn inside gets a graphite grain (speckled, uneven coverage) ----------
  let pencilC = null, grain = null;
  function pencil(ctx, draw, amount = 0.5) {
    if (!pencilC) {
      pencilC = document.createElement('canvas'); pencilC.width = W; pencilC.height = H;
      const g = document.createElement('canvas'); g.width = g.height = 256; const gx = g.getContext('2d'), id = gx.createImageData(256, 256);
      for (let i = 0; i < 256 * 256; i++) {   // streaky paper/graphite noise: fine specks + short diagonal strands
        const x = i % 256, y = (i / 256) | 0, n = rnd(i * 1.37), st = Math.sin((x + y * 0.55) * 1.9 + rnd(y) * 6) * 0.5 + 0.5;
        id.data[i * 4 + 3] = Math.max(0, Math.min(255, (n * 0.75 + st * 0.35 - 0.3) * 255));
      }
      gx.putImageData(id, 0, 0); grain = g;
    }
    const x = pencilC.getContext('2d'); x.setTransform(1, 0, 0, 1, 0, 0); x.globalCompositeOperation = 'source-over'; x.globalAlpha = 1; x.clearRect(0, 0, W, H);
    draw(x);
    x.setTransform(1, 0, 0, 1, 0, 0); x.globalCompositeOperation = 'destination-out'; x.globalAlpha = amount;
    x.fillStyle = x.createPattern(grain, 'repeat'); x.fillRect(0, 0, W, H);
    x.globalCompositeOperation = 'source-over'; x.globalAlpha = 1;
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.drawImage(pencilC, 0, 0); ctx.restore();
  }

  // ---------- pencil circle around a place: two overlapping, slightly offset graphite passes ----------
  // o: {lon, lat, rx, ry (km), t0, t1, dur (.55), color}
  function handCircle(ctx, cam, t, o) {
    const t1 = o.t1 ?? 1e9; if (t < o.t0 || t > t1 + 0.3) return;
    const pl = plane(cam, o.lon, o.lat); if (!pl.ok) return;
    const fade = 1 - clamp((t - t1) / 0.3), col = o.color || HL.yellow;
    const pass = (x, k, seed, wMul, a0, ov) => {
      const end = k * (2 * Math.PI + ov), n = 110;
      let prev = null;
      for (let i = 0; i <= n; i++) {
        const a = a0 + (end * i) / n;
        const wob = 1 + 0.055 * Math.sin(a * 1.7 + seed) + 0.03 * Math.sin(a * 5.3 + seed * 2) + (a - a0 > 2 * Math.PI ? 0.07 : 0) + 0.01 * (rnd(i + seed * 50) - 0.5);
        const ek = Math.cos(a) * o.rx * wob, nk = Math.sin(a) * o.ry * wob;
        const X = pl.x + ek * pl.ex + nk * pl.nx, Y = pl.y + ek * pl.ey + nk * pl.ny;
        if (prev) {   // pressure: heavier in the middle of the stroke, light at start and end
          const f = i / n, pr = Math.sin(Math.PI * Math.min(1, f * 1.15)) * 0.65 + 0.35;
          x.lineWidth = (3.2 + 4.2 * pr) * u * wMul; x.globalAlpha = 0.75 + 0.25 * pr;
          x.beginPath(); x.moveTo(prev[0], prev[1]); x.lineTo(X, Y); x.stroke();
        }
        prev = [X, Y];
      }
    };
    pencil(ctx, (x) => {
      x.lineCap = 'round'; x.strokeStyle = col; x.globalAlpha = fade;
      const k = eIO((t - o.t0) / (o.dur || 0.55));
      pass(x, k, 1.0, 1.0, -2.2, 0.4);
      pass(x, eIO((t - o.t0 - 0.06) / (o.dur || 0.55)), 2.7, 0.7, -2.05, 0.25);
    }, 0.55 * fade + 0.0);
  }

  // main-font text (facts / data): Roboto, coloured, soft shadow, never a box behind it
  function mainText(ctx, text, x, y, fs, color, o = {}) {
    ctx.save(); ctx.setTransform(...(o.m || [1, 0, 0, 1, 0, 0])); ctx.globalAlpha = o.alpha ?? 1;
    ctx.font = `${o.weight || 900} ${fs}px Roboto`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.shadowColor = 'rgba(0,0,0,0.7)'; ctx.shadowBlur = fs * 0.18; ctx.shadowOffsetY = fs * 0.04; ctx.fillStyle = color; ctx.fillText(text, x, y); ctx.restore();
  }
  // pencil text (small side labels): Gochi Hand with graphite grain
  function pencilText(ctx, text, x, y, fs, color = '#fff', o = {}) {
    ctx.save(); ctx.setTransform(...(o.m || [1, 0, 0, 1, 0, 0])); ctx.font = `${fs}px Gochi`; ctx.textAlign = o.align || 'center'; ctx.textBaseline = 'middle';
    ctx.globalAlpha = (o.alpha ?? 1) * 0.7; ctx.shadowColor = 'rgba(0,0,0,0.85)'; ctx.shadowBlur = fs * 0.12; ctx.lineJoin = 'round';
    ctx.lineWidth = fs * 0.06; ctx.strokeStyle = 'rgba(10,15,25,0.45)'; ctx.strokeText(text, x, y); ctx.restore();   // soft dark bed: readable on any ground
    pencil(ctx, (c) => {
      c.setTransform(...(o.m || [1, 0, 0, 1, 0, 0]));
      c.font = `${fs}px Gochi`; c.textAlign = o.align || 'center'; c.textBaseline = 'middle'; c.fillStyle = color;
      c.globalAlpha = o.alpha ?? 1; c.fillText(text, x, y); c.globalAlpha = (o.alpha ?? 1) * 0.35; c.fillText(text, x + 0.8 * u, y + 0.5 * u);
    }, o.grain ?? 0.35);
  }

  // ---------- line between two places (great-circle), solid/dashed, glow, double arrow, label ----------
  // o: {a:[lon,lat], b, t0, t1, dur, dash, color, glow, width, arrows (0|1|2), label, sub, labelSize, side}
  function gcPts(a, b, n) {
    const r = Math.PI / 180, v = ([lo, la]) => [Math.cos(la * r) * Math.cos(lo * r), Math.cos(la * r) * Math.sin(lo * r), Math.sin(la * r)];
    const A = v(a), B = v(b), d = Math.acos(clamp(A[0] * B[0] + A[1] * B[1] + A[2] * B[2], -1, 1)), out = [];
    for (let i = 0; i <= n; i++) {
      const f = i / n; let p;
      if (d < 1e-6) p = A; else { const s1 = Math.sin((1 - f) * d) / Math.sin(d), s2 = Math.sin(f * d) / Math.sin(d); p = [A[0] * s1 + B[0] * s2, A[1] * s1 + B[1] * s2, A[2] * s1 + B[2] * s2]; }
      out.push([Math.atan2(p[1], p[0]) / r, Math.asin(clamp(p[2], -1, 1)) / r]);
    }
    return out;
  }
  function line(ctx, cam, t, o) {
    const t1 = o.t1 ?? 1e9; if (t < o.t0 || t > t1 + 0.3) return;
    const k = eIO((t - o.t0) / (o.dur || 0.6)), fade = 1 - clamp((t - t1) / 0.3);
    const ll = o.path || gcPts(o.a, o.b, 48), pts = ll.map(([lo, la]) => P(cam, lo, la));
    if (pts.some((p) => !p[2])) return;
    const n = Math.max(1, Math.floor(k * (pts.length - 1))), fr = k * (pts.length - 1) - n + 1;
    const vis = pts.slice(0, n + 1); if (n < pts.length - 1 && fr < 1) { const p0 = pts[n], p1 = pts[n + 1] || p0; vis.push([lerp(p0[0], p1[0], clamp(fr)), lerp(p0[1], p1[1], clamp(fr))]); }
    ctx.save(); ctx.globalAlpha = fade; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    const wd = (o.width || 1) * u, col = o.color || '#fff';
    const stroke = () => { ctx.beginPath(); vis.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.stroke(); };
    if (o.dash) ctx.setLineDash(o.dash.map((d) => d * u));
    if (o.glow) { ctx.shadowColor = o.glow; ctx.shadowBlur = 20 * u; ctx.strokeStyle = o.glow; ctx.lineWidth = 11 * wd; ctx.globalAlpha = fade * 0.7; stroke(); ctx.globalAlpha = fade; }
    ctx.shadowColor = o.glow || 'rgba(0,0,0,0.4)'; ctx.shadowBlur = (o.glow ? 8 : 6) * u; ctx.strokeStyle = col; ctx.lineWidth = 5.5 * wd; stroke();
    ctx.setLineDash([]);
    const head = (p, q) => {   // arrow head at p pointing away from q
      const ang = Math.atan2(p[1] - q[1], p[0] - q[0]), L = 26 * wd;
      ctx.beginPath(); ctx.moveTo(p[0] + Math.cos(ang) * L * 0.35, p[1] + Math.sin(ang) * L * 0.35);
      ctx.lineTo(p[0] + Math.cos(ang + 2.5) * L, p[1] + Math.sin(ang + 2.5) * L); ctx.lineTo(p[0] + Math.cos(ang - 2.5) * L, p[1] + Math.sin(ang - 2.5) * L); ctx.closePath();
      ctx.fillStyle = col; ctx.fill();
    };
    if (o.arrows && vis.length > 2) { head(vis[vis.length - 1], vis[vis.length - 3]); if (o.arrows === 2) head(vis[0], vis[2]); }
    if (o.label && k > 0.6) {   // label rides the middle of the line, rotated with it
      const mi = Math.max(0, Math.floor((pts.length - 1) / 2)), m2 = pts[mi + 1] || pts[mi], m = pts.length === 2 ? [(pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2] : pts[mi];
      let ang = Math.atan2(m2[1] - m[1], m2[0] - m[0]); if (ang > Math.PI / 2) ang -= Math.PI; if (ang < -Math.PI / 2) ang += Math.PI;
      const pop = back((t - o.t0 - (o.dur || 0.6) * 0.6) / 0.25), fs = Math.round((o.labelSize || 0.04) * H), side = (o.side ?? -1) * fs * 0.75;
      ctx.translate(m[0], m[1]); ctx.rotate(ang); ctx.translate(0, side); ctx.scale(pop, pop);
      ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = 8 * u; ctx.fillStyle = '#fff';
      ctx.font = `900 ${fs}px Roboto`; ctx.fillText(o.label, 0, 0);
      if (o.sub) { const tr = ctx.getTransform(); mainText(ctx, o.sub, 0, fs * 0.78, Math.round(fs * 0.5), o.subColor || HL.yellow, { m: [tr.a, tr.b, tr.c, tr.d, tr.e, tr.f], alpha: fade }); }
    }
    ctx.restore();
  }

  // ---------- label with a leader line to a dot ----------
  // o: {text, lon, lat, t0, t1, off [dx,dy] frac, size, color (text), chip (bg colour or null), sub}
  function pin(ctx, cam, t, o) {
    const t1 = o.t1 ?? 1e9; if (t < o.t0 || t > t1 + 0.3) return;
    const p = P(cam, o.lon, o.lat); if (!p[2]) return;
    const k = back((t - o.t0) / 0.28), fade = 1 - clamp((t - t1) / 0.3), off = o.off || [0, -0.05];
    const lx = p[0] + off[0] * W, ly = p[1] + off[1] * H, fs = Math.round((o.size || 0.03) * H), pf = Math.round(fs * 1.25);
    ctx.save(); ctx.globalAlpha = fade;
    ctx.shadowColor = 'rgba(0,0,0,0.5)'; ctx.shadowBlur = 6 * u;
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(p[0], p[1], 7 * u * clamp(k * 1.5), 0, 7); ctx.fill();
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 3 * u; ctx.beginPath(); ctx.moveTo(p[0], p[1]); ctx.lineTo(lerp(p[0], lx, clamp(k)), lerp(p[1], ly + pf * 0.55, clamp(k))); ctx.stroke();
    ctx.font = `${pf}px Gochi`; const tw = ctx.measureText(o.text).width;
    const m = [k, 0, 0, k, lx, ly];   // label transform (pop scale)
    // no chip / box behind labels (user rule 2026-12-21: text never sits on a background)
    ctx.restore();
    if (k <= 0) return;
    if (o.main) mainText(ctx, o.text, 0, 0, Math.round(fs * 0.95), o.color || HL.yellow, { m, alpha: fade });
    else pencilText(ctx, o.text, 0, 0, pf, o.color || HL.yellow, { m, alpha: fade });   // place names: pencil
    if (o.sub) mainText(ctx, o.sub, 0, pf * 0.95, Math.round(fs * 0.7), o.subColor || o.color || HL.yellow, { m, alpha: fade, weight: 800 });
  }

  // ---------- label lying flat in the map plane (Rocky Mountains style) ----------
  // o: {text, lon, lat, t0, t1, km (text height in km), angle (deg vs east), fill, stroke}
  function mapLabel(ctx, cam, t, o) {
    const t1 = o.t1 ?? 1e9; if (t < o.t0 || t > t1 + 0.3) return;
    const pl = plane(cam, o.lon, o.lat); if (!pl.ok) return;
    const fs = 100, a = (o.angle || 0) * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), sc = o.km / fs;
    const ex = (pl.ex * c - pl.nx * s) * sc, ey = (pl.ey * c - pl.ny * s) * sc, nx = (-pl.ex * s - pl.nx * c) * sc, ny = (-pl.ey * s - pl.ny * c) * sc;
    const k = clamp((t - o.t0) / 0.5), fade = 1 - clamp((t - t1) / 0.3);
    if (o.pencil) { const txt = o.text.slice(0, Math.ceil(o.text.length * eOut2(k))); pencilText(ctx, txt, 0, 0, fs * 1.3, o.fill || HL.yellow, { m: [ex, ey, nx, ny, pl.x, pl.y], alpha: fade, grain: 0.3 }); return; }
    ctx.save(); ctx.globalAlpha = fade; ctx.setTransform(ex, ey, nx, ny, pl.x, pl.y);
    ctx.font = `${o.font || '900'} ${fs}px Roboto`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    const txt = o.text.slice(0, Math.ceil(o.text.length * eOut2(k)));
    ctx.lineJoin = 'round'; ctx.lineWidth = fs * 0.16; ctx.strokeStyle = o.stroke || 'rgba(20,20,30,0.85)'; ctx.strokeText(txt, 0, 0);
    ctx.fillStyle = o.fill || '#fff'; ctx.fillText(txt, 0, 0); ctx.restore();
  }

  // ---------- image prop (user-supplied Gemini art): pops up with overshoot, pinned to the map ----------
  // o: {img, lon, lat, t0, t1, h (frac of H), dx, dy, rz}
  function prop(ctx, cam, t, o) {
    const img = typeof o.img === 'string' ? images[o.img] : o.img; if (!img) return;
    const t1 = o.t1 ?? 1e9; if (t < o.t0 || t > t1 + 0.3) return;
    const p = P(cam, o.lon, o.lat); if (!p[2]) return;
    const k = back((t - o.t0) / 0.32), out = clamp((t - t1) / 0.3), h = (o.h || 0.12) * H, w = h * img.width / img.height;
    ctx.save(); ctx.globalAlpha = 1 - out; ctx.translate(p[0] + (o.dx || 0) * W, p[1] + (o.dy || 0) * H); ctx.rotate((o.rz || 0) * Math.PI / 180); ctx.scale(k * (1 - out * 0.5), k * (1 - out * 0.5));
    ctx.shadowColor = 'rgba(0,0,0,0.4)'; ctx.shadowBlur = 14 * u; ctx.shadowOffsetY = 6 * u; ctx.drawImage(img, -w / 2, -h, w, h); ctx.restore();
  }

  // ---------- path helpers (lon/lat polylines) ----------
  function pathLen(path) { const L = [0]; for (let i = 1; i < path.length; i++) { const c = Math.cos(path[i][1] * Math.PI / 180); L.push(L[i - 1] + Math.hypot((path[i][0] - path[i - 1][0]) * c, path[i][1] - path[i - 1][1]) * 111.2); } return L; }
  function pathAt(path, L, d) {   // point + direction at distance d (km)
    d = clamp(d, 0, L[L.length - 1]); let i = 1; while (i < L.length - 1 && L[i] < d) i++;
    const k = (d - L[i - 1]) / Math.max(L[i] - L[i - 1], 1e-9), a = path[i - 1], b = path[i];
    return { ll: [lerp(a[0], b[0], k), lerp(a[1], b[1], k)], dir: [(b[0] - a[0]) * Math.cos(a[1] * Math.PI / 180), b[1] - a[1]] };
  }
  function offsetPath(path, km) {   // parallel polyline, + = left of travel direction
    return path.map((p, i) => {
      const a = path[Math.max(0, i - 1)], b = path[Math.min(path.length - 1, i + 1)], c = Math.cos(p[1] * Math.PI / 180);
      const dx = (b[0] - a[0]) * c, dy = b[1] - a[1], n = Math.hypot(dx, dy) || 1;
      return [p[0] + (-dy / n) * km / 111.2 / c, p[1] + (dx / n) * km / 111.2];
    });
  }

  // ---------- ships (or any top-down sprite) sailing along a path, nose along the travel direction ----------
  // o: {img, path, t0, t1, n, gapKm, speed (km/s), km (length), minPx, phase (km), fadeIn}
  function ships(ctx, cam, t, o) {
    const img = typeof o.img === 'string' ? images[o.img] : o.img; if (!img && !o.imgs) return;
    const t1 = o.t1 ?? 1e9; if (t < o.t0 || t > t1 + 0.4) return;
    const L = pathLen(o.path), tot = L[L.length - 1], fade = clamp((t - o.t0) / (o.fadeIn || 0.4)) * (1 - clamp((t - t1) / 0.4));
    const imgs = Array.isArray(o.imgs) ? o.imgs.map((k) => (typeof k === 'string' ? images[k] : k)) : null;
    for (let i = 0; i < (o.n || 6); i++) {
      const d = ((o.phase || 0) + (t - o.t0) * (o.speed || 3) + i * (o.gapKm || tot / (o.n || 6))) % tot;
      const q = pathAt(o.path, L, d), p = P(cam, q.ll[0], q.ll[1]); if (!p[2]) continue;
      const ahead = pathAt(o.path, L, Math.min(tot, d + 0.5)), p2 = P(cam, ahead.ll[0], ahead.ll[1]);
      const ang = Math.atan2(p2[1] - p[1], p2[0] - p[0]) + Math.PI / 2;   // sprite nose points up
      const len = Math.max((o.km || 6) * ppk(cam, q.ll[0], q.ll[1]), (o.minPx || 18) * u), im = imgs ? imgs[i % imgs.length] : img;
      const w = len * im.width / im.height, edge = clamp(d / 6) * clamp((tot - d) / 6);
      ctx.save(); ctx.globalAlpha = fade * edge; ctx.translate(p[0], p[1]); ctx.rotate(ang);
      ctx.shadowColor = 'rgba(0,0,0,0.45)'; ctx.shadowBlur = len * 0.08; ctx.shadowOffsetX = len * 0.04; ctx.shadowOffsetY = len * 0.04;
      ctx.drawImage(im, -w / 2, -len / 2, w, len); ctx.restore();
      if (o.wake !== false) {   // white wake behind the stern
        const st = pathAt(o.path, L, Math.max(0, d - (o.km || 6) * 0.5)), pw = P(cam, st.ll[0], st.ll[1]), wl = pathAt(o.path, L, Math.max(0, d - (o.km || 6) * 1.6)), pw2 = P(cam, wl.ll[0], wl.ll[1]);
        const g = ctx.createLinearGradient(pw[0], pw[1], pw2[0], pw2[1]); g.addColorStop(0, 'rgba(255,255,255,0.55)'); g.addColorStop(1, 'rgba(255,255,255,0)');
        ctx.save(); ctx.globalAlpha = fade * edge; ctx.strokeStyle = g; ctx.lineCap = 'round'; ctx.lineWidth = w * 0.7; ctx.beginPath(); ctx.moveTo(pw[0], pw[1]); ctx.lineTo(pw2[0], pw2[1]); ctx.stroke(); ctx.restore();
      }
    }
  }

  // ---------- lane band: translucent band of a given width in km along a path, with flowing chevrons ----------
  // o: {path, t0, t1, km (width), color, alpha, chevrons (true), flow (km/s), dir (1|-1), draw (s, draw-on time)}
  function lane(ctx, cam, t, o) {
    const t1 = o.t1 ?? 1e9; if (t < o.t0 || t > t1 + 0.4) return;
    const fade = 1 - clamp((t - t1) / 0.4), k = eIO((t - o.t0) / (o.draw || 0.8));
    const path = o.dir === -1 ? [...o.path].reverse() : o.path, L = pathLen(path), tot = L[L.length - 1], upto = tot * k;
    const pts = []; for (let d = 0; d <= upto; d += Math.max(tot / 80, 0.3)) { const q = pathAt(path, L, d); const p = P(cam, q.ll[0], q.ll[1]); if (p[2]) pts.push(p); }
    if (pts.length < 2) return;
    const mid = path[Math.floor(path.length / 2)], wpx = o.km * ppk(cam, mid[0], mid[1]);
    ctx.save(); ctx.globalAlpha = (o.alpha ?? 0.55) * fade; ctx.lineCap = 'butt'; ctx.lineJoin = 'round';
    const stroke = () => { ctx.beginPath(); pts.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.stroke(); };
    ctx.shadowColor = o.color; ctx.shadowBlur = 18 * u; ctx.strokeStyle = o.color; ctx.lineWidth = wpx; stroke();
    ctx.shadowBlur = 0; ctx.globalAlpha = 0.9 * fade; ctx.strokeStyle = 'rgba(255,255,255,0.85)'; ctx.lineWidth = 2.2 * u; ctx.setLineDash([14 * u, 10 * u]);
    for (const sd of [-0.5, 0.5]) {   // dashed edges
      const op = offsetPath(path, sd * o.km), Lo = pathLen(op), e = []; for (let d = 0; d <= Lo[Lo.length - 1] * k; d += Math.max(tot / 80, 0.3)) { const q = pathAt(op, Lo, d); const p = P(cam, q.ll[0], q.ll[1]); if (p[2]) e.push(p); }
      ctx.beginPath(); e.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.stroke();
    }
    ctx.setLineDash([]);
    if (o.chevrons !== false) {   // flowing chevrons
      const step = o.km * 2.2, sh = ((t - o.t0) * (o.flow || 2.5)) % step;
      for (let d = sh; d < upto - 0.5; d += step) {
        const q = pathAt(path, L, d), p = P(cam, q.ll[0], q.ll[1]), q2 = pathAt(path, L, d + 0.4), p2 = P(cam, q2.ll[0], q2.ll[1]); if (!p[2]) continue;
        const ang = Math.atan2(p2[1] - p[1], p2[0] - p[0]), s2 = wpx * 0.32;
        ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(ang); ctx.globalAlpha = 0.85 * fade * clamp(d / step) * clamp((upto - d) / step);
        ctx.strokeStyle = '#fff'; ctx.lineWidth = Math.max(2, wpx * 0.12); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
        ctx.beginPath(); ctx.moveTo(-s2 * 0.6, -s2); ctx.lineTo(s2 * 0.6, 0); ctx.lineTo(-s2 * 0.6, s2); ctx.stroke(); ctx.restore();
      }
    }
    ctx.restore();
  }

  // ---------- camera wrapper: adds a decaying shake at given times ----------
  function shake(track, hits) {   // hits: [{t, dur, amp (deg of lon/lat at span 1000 km scale), roll}]
    return { at(t) {
      const s = { ...track.at(t) };
      for (const h of hits) {
        const k = (t - h.t) / (h.dur || 0.6); if (k < 0 || k > 1) continue;
        const a = (1 - k) ** 2, f = 38;
        const sc = (s.span || 1000) / 1000 * (h.amp || 0.08);
        s.lon += Math.sin(t * f) * sc * a; s.lat += Math.cos(t * f * 1.3) * sc * a; s.roll = (s.roll || 0) + Math.sin(t * f * 0.9) * (h.roll ?? 2) * a;
      }
      return s;
    } };
  }

  // ---------- liftShape: a country picked up off the map (flag-textured), moved / inflated / squashed, put down ----------
  // o: {rings | key, img, center [lon,lat] (pivot, usually the centroid), t0, t1,
  //     keys: [{t, at:[lon,lat], sx, sy, lift (0..1), rot (deg)}]  interpolated with ease-in-out, extra keys = bounces}
  function liftShape(ctx, cam, t, o) {
    const t1 = o.t1 ?? 1e9; if (t < o.t0 || t > t1 + 0.3) return;
    const img = typeof o.img === 'string' ? images[o.img] : o.img, rings = o.rings || ringsOf(o.key), K = o.keys;
    let i = 0; while (i < K.length - 1 && K[i + 1].t <= t) i++;
    const a = K[i], b = K[Math.min(i + 1, K.length - 1)], k = b === a ? 0 : (b.ease === 'out' ? eOut3 : b.ease === 'back' ? (x) => back(x, 1.6) : eIO)(clamp((t - a.t) / Math.max(b.t - a.t, 1e-6)));
    const L = (p, q) => lerp(p ?? 1, q ?? p ?? 1, k);
    const at = [lerp(a.at[0], b.at[0], k), lerp(a.at[1], b.at[1], k)], sx = L(a.sx, b.sx), sy = L(a.sy, b.sy), lift = lerp(a.lift || 0, b.lift ?? a.lift ?? 0, k), rot = lerp(a.rot || 0, b.rot ?? a.rot ?? 0, k) * Math.PI / 180;
    const c = o.center, cc = Math.cos(c[1] * Math.PI / 180), cr = Math.cos(rot), sr = Math.sin(rot);
    const fade = clamp((t - o.t0) / 0.2) * (1 - clamp((t - t1) / 0.3));
    const pts = rings.map((r) => r.map(([lo, la]) => {
      let ex = (lo - c[0]) * cc * sx, ny = (la - c[1]) * sy; const ex2 = ex * cr - ny * sr, ny2 = ex * sr + ny * cr;
      const nl = at[1] + ny2, p = P(cam, at[0] + ex2 / Math.cos(nl * Math.PI / 180), nl); return p;
    }));
    { let n = 0, bad = 0; for (const r of pts) for (const p of r) { n++; if (!p[2]) bad++; } if (bad > n * 0.35) return; }   // tolerate a few points past the globe's limb
    const up = lift * 0.03 * H;
    const path = (dx, dy) => { ctx.beginPath(); for (const r of pts) { r.forEach((p, j) => (j ? ctx.lineTo(p[0] + dx, p[1] + dy) : ctx.moveTo(p[0] + dx, p[1] + dy))); ctx.closePath(); } };
    ctx.save(); ctx.globalAlpha = fade;
    if (lift > 0.01) { ctx.save(); ctx.filter = `blur(${Math.round(6 * u + lift * 14 * u)}px)`; ctx.fillStyle = `rgba(0,0,0,${0.25 + 0.3 * lift})`; path(up * 0.5, up * 0.35); ctx.fill('evenodd'); ctx.restore(); }
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (const r of pts) for (const p of r) { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }
    ctx.save(); path(0, -up); ctx.clip('evenodd');
    if (img) ctx.drawImage(img, x0, y0 - up, Math.max(1, x1 - x0), Math.max(1, y1 - y0)); else { ctx.fillStyle = o.color || '#f2c21b'; ctx.fillRect(x0, y0 - up, x1 - x0, y1 - y0); }
    const g = ctx.createLinearGradient(0, y0 - up, 0, y1 - up); g.addColorStop(0, 'rgba(255,255,255,0.22)'); g.addColorStop(0.5, 'rgba(255,255,255,0)'); g.addColorStop(1, 'rgba(0,0,0,0.18)');
    ctx.fillStyle = g; ctx.fillRect(x0, y0 - up, x1 - x0, y1 - y0); ctx.restore();
    path(0, -up); ctx.lineJoin = 'round'; ctx.strokeStyle = 'rgba(255,255,255,0.95)'; ctx.lineWidth = 3.2 * u; ctx.shadowColor = 'rgba(0,0,0,0.4)'; ctx.shadowBlur = 6 * u; ctx.stroke();
    ctx.restore();
  }

  // ---------- a country that flies (user rule 2026-12-23: never stutter) ----------
  // One minimum-jerk curve in SCREEN space from its old to its new place, so it stays smooth however fast the camera moves.
  // o: {rings, center, to, track (CameraTrack), tl (lift), t0, t1 (flight = the camera move), color}
  function flight(o) {
    const c = o.center, cc = Math.cos(c[1] * Math.PI / 180), sm = (x) => { x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10); };
    const dst = ([lo, la]) => { const nl = o.to[1] + la - c[1]; return [o.to[0] + (lo - c[0]) * cc / Math.cos(nl * Math.PI / 180), nl]; };
    let pa, pb; const camA = () => (pa = pa || pose(o.track.at(o.t0), W, H)), camB = () => (pb = pb || pose(o.track.at(o.t1), W, H));
    const raw = (t, cam, ll) => { const e = sm((t - o.t0) / (o.t1 - o.t0)), d = dst(ll);
      if (e <= 0) return P(cam, ll[0], ll[1]); if (e >= 1) return P(cam, d[0], d[1]);
      const a = P(camA(), ll[0], ll[1]), b = P(camB(), d[0], d[1]); return [lerp(a[0], b[0], e), lerp(a[1], b[1], e), true]; };
    const lift = (t) => sm((t - o.tl) / 0.4) * (1 - sm((t - o.t1 + 0.25) / 0.33));
    const form = (t) => { const e = sm((t - o.t0) / (o.t1 - o.t0)), L = lift(t), q = Math.max(0, t - o.t1 - 0.04), w = 0.1 * Math.sin(15 * q) * Math.exp(-6 * q), z = 1 + 0.1 * L + 0.1 * Math.sin(Math.PI * e);
      return { L, sx: z * (1 + w), sy: z * (1 - w), up: (0.03 * L + 0.035 * Math.sin(Math.PI * e)) * H, rot: -0.09 * Math.sin(Math.PI * e) }; };
    const at = (t, cam, ll = c) => { const m = raw(t, cam, c), p = raw(t, cam, ll), f = form(t), x = (p[0] - m[0]) * f.sx, y = (p[1] - m[1]) * f.sy, cr = Math.cos(f.rot), sr = Math.sin(f.rot);
      return [m[0] + x * cr - y * sr, m[1] + x * sr + y * cr - f.up, p[2]]; };
    const draw = (ctx, cam, t, t0, t1) => {
      if (t < t0 || t > t1 + 0.3 || !raw(t, cam, c)[2]) return; const f = form(t), R = o.rings.map((r) => r.map((ll) => at(t, cam, ll))); let y0 = 1e9, y1 = -1e9; for (const r of R) for (const p of r) { y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }
      const path = (dx, dy) => { ctx.beginPath(); for (const r of R) { r.forEach((p, i) => (i ? ctx.lineTo(p[0] + dx, p[1] + dy) : ctx.moveTo(p[0] + dx, p[1] + dy))); ctx.closePath(); } };
      ctx.save(); ctx.globalAlpha = (o.ground ? 1 : eOut2((t - t0) / 0.25)) * (1 - clamp((t - t1) / 0.3));
      if (f.L > 0.01) { ctx.save(); ctx.filter = `blur(${(6 + f.L * 14) * u}px)`; ctx.fillStyle = `rgba(0,0,0,${0.45 * f.L})`; path(f.up * 0.5, f.up * 1.35); ctx.fill('evenodd'); ctx.restore(); }
      if (o.ground) { o.ground(ctx, (ll) => at(t, cam, ll)); ctx.restore(); return; }   // real satellite ground (munch.js piece) instead of a flat colour
      path(0, 0); ctx.fillStyle = o.color; ctx.fill('evenodd');
      const g = ctx.createLinearGradient(0, y0, 0, y1); g.addColorStop(0, 'rgba(255,255,255,0.2)'); g.addColorStop(0.5, 'rgba(255,255,255,0)'); g.addColorStop(1, 'rgba(0,0,0,0.16)'); ctx.fillStyle = g; ctx.fill('evenodd');
      ctx.lineJoin = 'round'; ctx.strokeStyle = 'rgba(255,255,255,0.95)'; ctx.lineWidth = 3.2 * u; ctx.stroke(); ctx.restore();
    };
    return { at, draw, land: o.t1 + 0.05, tl: o.tl };
  }

  // ---------- captions ----------
  function captions(chunks, o = {}) {
    const y = (o.y ?? 0.81) * H, fs = Math.round((o.size ?? 0.0215) * H);
    return { draw(ctx, t) {
      const c = chunks.find((c) => t >= c.t0 && t < c.t1 + 0.04); if (!c) return;
      const a = clamp((t - c.t0) / 0.12);
      ctx.save(); ctx.globalAlpha = a; ctx.font = `500 ${fs}px Roboto`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.shadowColor = 'rgba(0,0,0,0.55)'; ctx.shadowBlur = fs * 0.25; ctx.shadowOffsetY = fs * 0.05; ctx.fillStyle = '#fff';
      ctx.fillText(c.text, W / 2, y); ctx.restore();
    } };
  }

  return { W, H, u, clamp, lerp, eOut2, eOut3, eIO, back, life, plane, ppk, tracePath, textSprite, card3d,
    flyWord, typeWord, border, tint, stat, handCircle, pencil, pencilText, mainText, ships, lane, shake, pathLen, pathAt, offsetPath, liftShape, line, pin, mapLabel, prop, captions, gcPts, flight };
}

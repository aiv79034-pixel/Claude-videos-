// CineShorts v2 test: 1:1 recreation of reference C6 (Korea) 0–29.8 s.
// Camera = measured track (camtrack.json, registered to the reference) + a perspective tilt beat (4.6–7.9 s).
// Everything that lives on the map (fills, hatch, flags, chips, arrows, timeline bar, badges, walls) is drawn in
// the map plane through a local affine of the projection, so it rotates / foreshortens with the 2.5D camera.
import { CineCaptions, CEASE } from '/engine/web/cine.js';
import { CAM, R_KM } from '/engine/web/camera.js';

export async function build(api) {
  const { S2, project } = api; const { clamp, lerp, smooth } = S2;
  const W = api.W, H = api.H, PR = '/projects/cinekorea/';
  const get = async (f) => (await fetch(PR + f)).json();
  const TRACK = await get('camtrack.json'), SH = await get('shapes.json'), CAPS = await get('audio/captions.json');
  const IMG = { kp: await api.image('/assets/flags/kp.png'), kr: await api.image('/assets/flags/kr.png'), us: await api.image('/assets/flags/us.png') };
  CAM.fovY = 32;   // wider lens: the reference's tilted beats show strong perspective

  // ---------------- camera ----------------
  const keys = TRACK.map((k, i) => (i === 0 ? { t: k.t, lon: k.lon, lat: k.lat, span: k.span, roll: k.roll, tilt: 0 }
    : { from: TRACK[i - 1].t + (k.t - TRACK[i - 1].t < 0.05 ? (k.t - TRACK[i - 1].t) * 0.9 : 0), t: k.t, lon: k.lon, lat: k.lat, span: k.span, roll: k.roll, tilt: 0, ease: 'linear', path: 'direct' }));
  const base = api.camera(keys);
  const SPANK = 0.1;
  const tiltAt = (t) => 22 * smooth(clamp((t - 4.6) / 1.1)) * (1 - smooth(clamp((t - 7.35) / 0.6)));
  const camera = { at(t) { const s = { ...base.at(t) }; s.tilt = tiltAt(t); s.span *= 1 - SPANK * s.tilt / 22; return s; } };

  // ---------------- helpers ----------------
  const ease = CEASE.cine, punch = CEASE.punch;
  const KM = 1 / R_KM;
  const fadeIO = (t, t0, t1, fi = 0.15, fo = 0.2) => clamp((t - t0) / fi) * (t1 != null && t > t1 ? 1 - clamp((t - t1) / fo) : 1);
  // local map-plane affine at lon/lat: units = km, x east, y south
  function plane(cam, lon, lat, alt = 0) {
    const p = project(cam, lon, lat, alt * KM);
    const dl = 10 / (111.32 * Math.cos(lat * Math.PI / 180)), dp = 10 / 110.57;
    const e = project(cam, lon + dl, lat, alt * KM), s = project(cam, lon, lat - dp, alt * KM);
    return { m: [(e[0] - p[0]) / 10, (e[1] - p[1]) / 10, (s[0] - p[0]) / 10, (s[1] - p[1]) / 10, p[0], p[1]], p, ok: p[2] };
  }
  const offLL = (lon, lat, ekm, nkm) => [lon + ekm / (111.32 * Math.cos(lat * Math.PI / 180)), lat + nkm / 110.57];
  function ringsPath(cam, rings) {
    const P = new Path2D();
    for (const r of rings) { r.forEach(([lo, la], i) => { const q = project(cam, lo, la); i ? P.lineTo(q[0], q[1]) : P.moveTo(q[0], q[1]); }); P.closePath(); }
    return P;
  }
  function circlePath(cam, lon, lat, rkm, n = 72, wob = 0) {   // wob > 0: organic (noisy) front
    const P = new Path2D();
    for (let i = 0; i <= n; i++) { const a = i / n * Math.PI * 2, rr = rkm * (1 + wob * (0.5 * Math.sin(a * 3 + 1.3) + 0.3 * Math.sin(a * 7 + 0.4) + 0.2 * Math.sin(a * 13))), [lo, la] = offLL(lon, lat, Math.cos(a) * rr, Math.sin(a) * rr); const q = project(cam, lo, la); i ? P.lineTo(q[0], q[1]) : P.moveTo(q[0], q[1]); }
    return P;
  }
  function halfPlanePath(cam, latFront, north = false) {   // everything south (or north) of a latitude
    const P = new Path2D(), a = north ? latFront : 0, b = north ? 80 : latFront;
    const pts = [[90, a], [180, a], [180, b], [90, b]].map(([lo, la]) => project(cam, lo, la));
    pts.forEach((q, i) => (i ? P.lineTo(q[0], q[1]) : P.moveTo(q[0], q[1]))); P.closePath(); return P;
  }
  const u = W / 480;   // reference pixel unit (refs are 480 wide)
  function fillShape(ctx, cam, codes, o) {
    const rings = codes.flatMap((c) => SH[c]); const P = ringsPath(cam, rings);
    ctx.save();
    if (o.clip) ctx.clip(o.clip);
    ctx.globalAlpha = o.alpha ?? 0.92; ctx.fillStyle = o.color; ctx.fill(P);
    if (o.hatch) {
      ctx.save(); ctx.clip(P); ctx.globalAlpha = (o.alpha ?? 0.92) * o.hatch;
      const roll = (cam.state.roll || 0) * Math.PI / 180, ang = -1.17 + roll, gap = 4.2 * u;
      ctx.translate(W / 2, H / 2); ctx.rotate(ang); ctx.strokeStyle = o.hatchColor || 'rgba(255,255,255,0.55)'; ctx.lineWidth = 1.5 * u;
      ctx.beginPath(); const R = Math.hypot(W, H); for (let x = -R; x < R; x += gap) { ctx.moveTo(x, -R); ctx.lineTo(x, R); } ctx.stroke(); ctx.restore();
    }
    if (o.outline === 0) { ctx.globalAlpha = o.alpha ?? 0.92; ctx.strokeStyle = o.color; ctx.lineWidth = 1.6 * u; ctx.stroke(P); }
    ctx.globalAlpha = (o.alpha ?? 0.92) * (o.outline ?? 0.9); ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 0.9 * u; ctx.lineJoin = 'round'; ctx.stroke(P);
    ctx.restore();
  }

  // chip: dark rectangle lying in the map plane, white Roboto Black, typed on letter by letter
  function chip(ctx, cam, t, o) {
    if (t < o.t0 || (o.t1 != null && t > o.t1 + 0.3)) return;
    const pl = plane(cam, o.lon, o.lat); if (!pl.ok) return;
    const n = o.text.length, k = clamp((t - o.t0) / (o.type ?? n * 0.035)), shown = o.text.slice(0, Math.ceil(n * k));
    const a = fadeIO(t, o.t0, o.t1, 0.06, 0.25);
    ctx.save(); if (o.upright) { const sc = Math.hypot(pl.m[0], pl.m[1]); ctx.setTransform(sc, 0, 0, sc, pl.p[0], pl.p[1]); } else ctx.setTransform(...pl.m); ctx.rotate((o.rot || 0) * Math.PI / 180);
    const fs = o.km * (o.tiltShrink ? 1 - 0.22 * tiltAt(t) / 22 : 1); ctx.font = `900 ${fs}px Roboto`; ctx.textBaseline = 'middle';
    const full = ctx.measureText(o.text).width, tw = ctx.measureText(shown).width, padx = fs * 0.28, ph = fs * 1.18;
    const bw = lerp(fs * 0.4, full, clamp(k * 1.08)) + padx * 2, x0 = -(full + padx * 2) / 2;
    ctx.globalAlpha = a;
    ctx.shadowColor = 'rgba(0,0,0,0.5)'; ctx.shadowBlur = fs * 0.35; ctx.shadowOffsetY = fs * 0.12;
    ctx.fillStyle = o.bg; ctx.fillRect(x0, -ph / 2, bw, ph);
    ctx.shadowColor = 'transparent';
    ctx.fillStyle = o.fg || '#ffffff'; ctx.textAlign = 'left';
    // last letter pops in
    const last = shown.length - 1;
    ctx.fillText(shown.slice(0, Math.max(0, last)), x0 + padx, fs * 0.04);
    if (last >= 0) { const lw = ctx.measureText(shown.slice(0, last)).width, lk = clamp((k * n - last)), s = lerp(1.35, 1, lk);
      ctx.save(); ctx.translate(x0 + padx + lw, fs * 0.04); ctx.scale(s, s); ctx.fillText(shown[last], 0, 0); ctx.restore(); }
    ctx.restore();
  }
  // flag card lying in the map plane with drop shadow (km sized)
  function flagCard(ctx, cam, t, o) {
    if (t < o.t0 || (o.t1 != null && t > o.t1 + 0.3)) return;
    const pl = plane(cam, o.lon, o.lat); if (!pl.ok) return;
    const img = IMG[o.img], w = o.km * (1 - 0.22 * tiltAt(t) / 22), h = w * img.height / img.width, k = punch(clamp((t - o.t0) / 0.28));
    const s = lerp(0.2, 1, k) * (k < 1 ? 1 + 0.08 * Math.sin(k * Math.PI) : 1), a = fadeIO(t, o.t0, o.t1, 0.08, 0.25);
    ctx.save(); ctx.setTransform(...pl.m); ctx.rotate((o.rot || 0) * Math.PI / 180); ctx.scale(s, s); ctx.globalAlpha = a;
    ctx.shadowColor = 'rgba(0,0,0,0.55)'; ctx.shadowBlur = w * 0.08; ctx.shadowOffsetX = w * 0.03; ctx.shadowOffsetY = w * 0.05;
    const b = o.border ? w * 0.03 : 0;
    if (b) { ctx.fillStyle = '#fff'; ctx.fillRect(-w / 2 - b, -h / 2 - b, w + 2 * b, h + 2 * b); ctx.shadowColor = 'transparent'; }
    ctx.drawImage(img, -w / 2, -h / 2, w, h);
    ctx.restore();
  }
  // ---------------- 3D wall along the DMZ ----------------
  const MDL = [[126.15, 37.74], [126.68, 37.95], [127.05, 38.25], [127.5, 38.31], [128.0, 38.28], [128.36, 38.62]];
  function lineSamples(line, step) {   // points every `step` km along a polyline
    const out = []; let carry = 0;
    for (let i = 0; i < line.length - 1; i++) {
      const [a, b] = [line[i], line[i + 1]], cl = Math.cos(a[1] * Math.PI / 180);
      const dx = (b[0] - a[0]) * 111.32 * cl, dy = (b[1] - a[1]) * 110.57, L = Math.hypot(dx, dy);
      for (let s = carry; s < L; s += step) out.push([a[0] + (b[0] - a[0]) * s / L, a[1] + (b[1] - a[1]) * s / L, dx / L, dy / L]);
      carry = (carry - L) % step; if (carry < 0) carry += step;
    }
    return out;
  }
  const WALLPTS = lineSamples(MDL, 62);
  function wall(ctx, cam, t) {
    if (t < 5.6 || t > 7.65) return;
    const HKM = 125;
    const segs = [];
    for (let i = 0; i < WALLPTS.length - 1; i++) {
      const k = ease(clamp((t - 5.6 - i * 0.07) / 0.4)) * (1 - smooth(clamp((t - 7.3 - i * 0.03) / 0.3)));
      if (k <= 0) continue; segs.push([WALLPTS[i], WALLPTS[i + 1], HKM * k]);
    }
    const P = (lo, la, h) => project(cam, lo, la, h * KM);
    // ground shadows first
    ctx.save(); ctx.fillStyle = 'rgba(0,0,0,0.18)'; ctx.filter = `blur(${2 * u}px)`;
    for (const [a, b, h] of segs) { const sh = h * 0.25; const q = [P(a[0], a[1], 0), P(b[0], b[1], 0), P(...offLL(b[0], b[1], sh * 0.3, -sh), 0), P(...offLL(a[0], a[1], sh * 0.3, -sh), 0)];
      ctx.beginPath(); q.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.fill(); }
    ctx.restore();
    for (const [a, b, h] of segs) {
      const A0 = P(a[0], a[1], 0), B0 = P(b[0], b[1], 0), A1 = P(a[0], a[1], h), B1 = P(b[0], b[1], h);
      // panel face (affine from 3 corners), diamond relief pattern
      ctx.save(); ctx.beginPath(); ctx.moveTo(A0[0], A0[1]); ctx.lineTo(B0[0], B0[1]); ctx.lineTo(B1[0], B1[1]); ctx.lineTo(A1[0], A1[1]); ctx.closePath(); ctx.clip();
      ctx.setTransform((B0[0] - A0[0]) / 100, (B0[1] - A0[1]) / 100, (A1[0] - A0[0]) / 100, (A1[1] - A0[1]) / 100, A0[0], A0[1]);
      const g = ctx.createLinearGradient(0, 0, 0, 100); g.addColorStop(0, '#b3b7bb'); g.addColorStop(1, '#7c8086');
      ctx.fillStyle = g; ctx.fillRect(0, 0, 100, 100);
      const nx = 4, ny = 3;
      for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
        const cx = (i + 0.5) * 100 / nx, cy = (j + 0.5) * 100 / ny, rx = 50 / nx * 0.92, ry = 50 / ny * 0.92;
        ctx.fillStyle = '#bfc2c5'; ctx.beginPath(); ctx.moveTo(cx, cy - ry); ctx.lineTo(cx + rx, cy); ctx.lineTo(cx, cy); ctx.closePath(); ctx.fill();
        ctx.fillStyle = '#8f9399'; ctx.beginPath(); ctx.moveTo(cx, cy + ry); ctx.lineTo(cx - rx, cy); ctx.lineTo(cx, cy); ctx.closePath(); ctx.fill();
        ctx.fillStyle = '#a9adb2'; ctx.beginPath(); ctx.moveTo(cx - rx, cy); ctx.lineTo(cx, cy - ry); ctx.lineTo(cx, cy); ctx.closePath(); ctx.fill();
        ctx.fillStyle = '#9da1a6'; ctx.beginPath(); ctx.moveTo(cx + rx, cy); ctx.lineTo(cx, cy + ry); ctx.lineTo(cx, cy); ctx.closePath(); ctx.fill();
      }
      ctx.restore();
      ctx.save(); ctx.strokeStyle = 'rgba(70,74,80,0.7)'; ctx.lineWidth = 0.7 * u; ctx.beginPath(); ctx.moveTo(A0[0], A0[1]); ctx.lineTo(B0[0], B0[1]); ctx.lineTo(B1[0], B1[1]); ctx.lineTo(A1[0], A1[1]); ctx.closePath(); ctx.stroke(); ctx.restore();
    }
    // posts (boxes) at the joints
    for (let i = 0; i < segs.length; i++) for (const end of (i === segs.length - 1 ? [0, 1] : [0])) {
      const [pt, , h] = [segs[i][end], 0, segs[i][2] * 1.1], hw = 6;
      const [px, py] = [-pt[3] * hw, pt[2] * hw];   // perpendicular (east,north) km
      const c = (s1, s2, hh) => P(...offLL(pt[0], pt[1], pt[2] * hw * s1 + px * s2, pt[3] * hw * s1 + py * s2), hh);
      const fr = [c(-1, -1, 0), c(1, -1, 0), c(1, -1, h), c(-1, -1, h)], top = [c(-1, -1, h), c(1, -1, h), c(1, 1, h), c(-1, 1, h)], side = [c(1, -1, 0), c(1, 1, 0), c(1, 1, h), c(1, -1, h)];
      for (const [q, col] of [[side, '#6c7177'], [fr, '#b9bcc0'], [top, '#dfe1e3']]) { ctx.fillStyle = col; ctx.beginPath(); q.forEach((p, j) => (j ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.closePath(); ctx.fill(); ctx.strokeStyle = 'rgba(60,64,70,0.6)'; ctx.lineWidth = 0.6 * u; ctx.stroke(); }
    }
    // barbed-wire coils on the south side, unrolling along the wall
    const ck = clamp((t - 6.0) / 0.5) * (1 - smooth(clamp((t - 7.3) / 0.3)));
    if (ck > 0) {
      const pts = lineSamples(MDL, 6).filter((p) => p[0] > 126.3), nP = Math.floor(pts.length * ck), r = 11;
      ctx.save(); ctx.shadowColor = 'rgba(0,0,0,0.75)'; ctx.shadowBlur = 2 * u; ctx.shadowOffsetY = 1 * u;
      for (let i = 0; i < nP; i++) { const [lo, la, ex, ny] = pts[i], off = 13 + 2 * Math.sin(i * 1.7);
        ctx.beginPath();
        for (let j = 0; j <= 24; j++) { const th = j / 24 * Math.PI * 2, along = Math.cos(th) * r * 0.9, up = (r + Math.sin(th) * r) * 2.6, side = Math.sin(th * 1) * 1.2;
          const [L1, L2] = offLL(lo, la, ny * (off + side) + ex * along, -ex * (off + side) + ny * along); const q = P(L1, L2, up); j ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]); }
        ctx.strokeStyle = 'rgba(50,54,60,0.55)'; ctx.lineWidth = 1.6 * u; ctx.stroke(); ctx.strokeStyle = 'rgba(214,218,224,1)'; ctx.lineWidth = 0.9 * u; ctx.stroke(); }
      ctx.restore();
    }
  }

  // ---------------- mini fight (7.5–9.3) ----------------
  const hsh = (n) => { const v = Math.sin(n * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); };
  function puff(ctx, x, y, r, a) {
    ctx.save(); ctx.globalAlpha = a;
    for (let i = 0; i < 5; i++) { const ang = i * 1.3, rr = r * (0.5 + 0.18 * (i % 3));
      ctx.fillStyle = '#5f6368'; ctx.beginPath(); ctx.arc(x + Math.cos(ang) * r * 0.45, y + Math.sin(ang) * r * 0.35, rr, 0, 7); ctx.fill(); }
    for (let i = 0; i < 5; i++) { const ang = i * 1.3, rr = r * (0.5 + 0.18 * (i % 3)) * 0.78;
      ctx.fillStyle = '#9a9ea3'; ctx.beginPath(); ctx.arc(x + Math.cos(ang) * r * 0.45 - r * 0.08, y + Math.sin(ang) * r * 0.35 - r * 0.1, rr, 0, 7); ctx.fill(); }
    ctx.restore();
  }
  const FIGHT = [
    { img: 'kr', a: [127.15, 38.78], b: [127.5, 38.62], ph: 0, rot: 22, trail: true },
    { img: 'kp', a: [129.15, 38.72], b: [128.75, 38.55], ph: 1.7, rot: -10 },
    { img: 'kp', a: [125.75, 37.8], b: [126.1, 37.98], ph: 3.1, rot: -32 },
  ];
  function fight(ctx, cam, t) {
    if (t < 7.45 || t > 9.95) return;
    const a = fadeIO(t, 7.45, 9.6, 0.1, 0.3), ppk = Math.hypot(plane(cam, 127.3, 38.3).m[0], plane(cam, 127.3, 38.3).m[1]);
    // smoke puffs
    for (let i = 0; i < 16; i++) { const t0 = 7.5 + i * 0.13, age = t - t0; if (age < 0 || age > 0.8) continue;
      const lo = 126.0 + hsh(i) * 2.8, la = 37.2 + hsh(i + 9) * 1.45, q = project(cam, lo, la);
      puff(ctx, q[0], q[1], (13 + 8 * hsh(i + 3)) * ppk * (0.6 + age), a * (1 - smooth(clamp((age - 0.35) / 0.35)))); }
    for (const f of FIGHT) {
      const s = (Math.sin((t - 7.45) * 5.2 + f.ph) + 1) / 2, lo = lerp(f.a[0], f.b[0], s), la = lerp(f.a[1], f.b[1], s);
      const q = project(cam, lo, la), q2 = project(cam, lerp(f.a[0], f.b[0], (Math.sin((t - 7.5) * 5.2 + f.ph) + 1) / 2), lerp(f.a[1], f.b[1], (Math.sin((t - 7.5) * 5.2 + f.ph) + 1) / 2));
      const vx = q[0] - q2[0], vy = q[1] - q2[1], vl = Math.hypot(vx, vy);
      // motion lines behind
      if (vl > 2 * u) { ctx.save(); ctx.globalAlpha = a * 0.9; ctx.strokeStyle = '#fff'; ctx.lineWidth = 1.4 * u; ctx.lineCap = 'round';
        const ux = vx / vl, uy = vy / vl; for (let j = -1; j <= 1; j++) { const ox = -uy * j * 6 * u, oy = ux * j * 6 * u;
          ctx.beginPath(); ctx.moveTo(q[0] - ux * 22 * u + ox, q[1] - uy * 22 * u + oy); ctx.lineTo(q[0] - ux * 40 * u + ox, q[1] - uy * 40 * u + oy); ctx.stroke(); } ctx.restore(); }
      if (f.trail) { ctx.save(); ctx.globalAlpha = a * 0.95; ctx.strokeStyle = '#fff'; ctx.lineWidth = 1.6 * u; ctx.lineCap = 'round';
        for (const d of [-1, 1]) { ctx.beginPath(); ctx.moveTo(q[0] + d * 4 * u, q[1] + 6 * u); ctx.lineTo(q[0] + 34 * u + d * 6 * u, q[1] + 78 * u); ctx.stroke(); } ctx.setLineDash([2.5 * u, 3 * u]); ctx.beginPath(); ctx.moveTo(q[0] - 10 * u, q[1] + 10 * u); ctx.lineTo(q[0] - 4 * u, q[1] + 80 * u); ctx.stroke(); ctx.setLineDash([]); ctx.restore(); }
      const img = IMG[f.img], w = 88 * ppk, h = w * img.height / img.width;
      ctx.save(); ctx.globalAlpha = a; ctx.translate(q[0], q[1]); ctx.rotate((f.rot + 18 * Math.sin((t - 7.45) * 9 + f.ph)) * Math.PI / 180);
      ctx.shadowColor = 'rgba(0,0,0,0.5)'; ctx.shadowBlur = 4 * u; ctx.shadowOffsetY = 2 * u;
      ctx.fillStyle = '#fff'; ctx.fillRect(-w / 2 - 1.5 * u, -h / 2 - 1.5 * u, w + 3 * u, h + 3 * u); ctx.shadowColor = 'transparent';
      ctx.drawImage(img, -w / 2, -h / 2, w, h); ctx.restore();
    }
  }

  // ---------------- screen typography ----------------
  // ENEMIES: letters pop L->R with red glow; out = tracking explodes along a curve
  function enemies(ctx, cam, t) {
    const T0 = 1.9, T1 = 4.22; if (t < T0 || t > T1 + 0.75) return;
    const q = project(cam, 127.45, 38.42), fs = W * 0.125, txt = 'ENEMIES';
    ctx.save(); ctx.translate(q[0], q[1]); ctx.rotate(-4 * Math.PI / 180 * clamp((t - T0) / 1.2)); ctx.scale(1 + 0.12 * clamp((t - T0) / 2.2), 1 + 0.12 * clamp((t - T0) / 2.2)); ctx.translate(-q[0], -q[1]);
    ctx.font = `900 ${fs}px Roboto`; ctx.textBaseline = 'middle'; ctx.textAlign = 'center';
    const ws = [...txt].map((c) => ctx.measureText(c).width), tot = ws.reduce((a, b) => a + b, 0);
    const ex = ease(clamp((t - T1) / 0.45));
    { const gk = clamp((t - T0) / 0.25) * (1 - clamp((t - T1) / 0.35)); if (gk > 0) { ctx.save(); ctx.globalAlpha = 0.6 * gk; ctx.filter = `blur(${fs * 0.28}px)`; ctx.fillStyle = '#ff1010';
      ctx.beginPath(); ctx.ellipse(q[0], q[1], tot * 0.7, fs * 0.8, 0, 0, 7); ctx.fill(); ctx.restore(); } }
    let x = -tot / 2;
    for (let i = 0; i < txt.length; i++) {
      const cx = x + ws[i] / 2; x += ws[i];
      const k = clamp((t - T0 - i * 0.025) / 0.1); if (k <= 0) continue;
      const pop = k < 1 ? (k < 0.6 ? lerp(0.2, 1.25, k / 0.6) : lerp(1.25, 1, (k - 0.6) / 0.4)) : 1;
      const xx = cx * (1 + ex * 2.6), yy = -Math.pow(Math.abs(cx / tot) * 2, 2) * ex * fs * 0.25 + ex * fs * 0.1;
      const sc = pop * lerp(1, 0.38, ex), al = clamp(k * 3) * (1 - smooth(clamp((t - T1 - 0.2) / 0.3)));
      ctx.save(); ctx.translate(q[0] + xx, q[1] + yy); ctx.scale(sc, sc); ctx.globalAlpha = al;
      ctx.shadowColor = '#ff1a1a'; ctx.fillStyle = '#ff2b2b'; for (const b of [0.9, 0.55, 0.3]) { ctx.shadowBlur = fs * b; ctx.fillText(txt[i], 0, 0); }
      ctx.shadowBlur = fs * 0.12; ctx.fillStyle = '#fff'; ctx.lineWidth = fs * 0.05; ctx.strokeStyle = '#e0141b'; ctx.strokeText(txt[i], 0, 0); ctx.fillText(txt[i], 0, 0);
      ctx.restore();
    }
    ctx.restore();
  }
  // 1910: extruded white numerals flying out of the camera; out = tracking explode
  function year1910(ctx, t) {
    const T0 = 14.5, T1 = 15.42; if (t < T0 || t > T1 + 0.7) return;
    const k = punch(clamp((t - T0) / 0.42)), ex = ease(clamp((t - T1) / 0.55));
    const sc = lerp(5.5, 1, k) * (1 + (t - T0) * 0.03) * lerp(1, 0.42, ex), fs = W * 0.135, txt = '1910';
    const al = clamp((t - T0) / 0.08) * (1 - smooth(clamp((t - T1 - 0.25) / 0.4)));
    ctx.save(); ctx.translate(W * lerp(0.5, 0.47, ex), H * lerp(0.335, 0.37, ex)); ctx.scale(sc, sc); ctx.globalAlpha = al;
    ctx.font = `900 ${fs}px Roboto`; ctx.textBaseline = 'middle'; ctx.textAlign = 'center';
    const ws = [...txt].map((c) => ctx.measureText(c).width), tot = ws.reduce((a, b) => a + b, 0) * 0.98;
    let x = -tot / 2;
    for (let i = 0; i < 4; i++) {
      const cx = (x + ws[i] / 2) * (1 + ex * 1.15); x += ws[i] * 0.98;
      ctx.save(); ctx.translate(cx, 0);
      ctx.shadowColor = 'rgba(0,0,0,0.45)'; ctx.shadowBlur = fs * 0.12; ctx.shadowOffsetY = fs * 0.06;
      for (let d = 7; d >= 1; d--) { ctx.fillStyle = `rgb(${118 + d * 4},${124 + d * 4},${134 + d * 4})`; ctx.fillText(txt[i], 0, d * fs * 0.009); if (d === 7) ctx.shadowColor = 'transparent'; }
      const g = ctx.createLinearGradient(0, -fs * 0.4, 0, fs * 0.4); g.addColorStop(0, '#ffffff'); g.addColorStop(1, '#e6e9ee');
      ctx.fillStyle = g; ctx.fillText(txt[i], 0, 0); ctx.restore();
    }
    ctx.restore();
  }

  // ---------------- arrows / timeline bar / badges / white flag ----------------
  function dottedArrow(ctx, cam, t, o) {
    if (t < o.t0 || t > o.t1 + 0.3) return;
    const k = ease(clamp((t - o.t0) / 0.55)), a = fadeIO(t, o.t0, o.t1, 0.05, 0.3);
    const A = project(cam, ...o.from), B0 = project(cam, ...o.to), B = [lerp(A[0], B0[0], k), lerp(A[1], B0[1], k)];
    const dx = B[0] - A[0], dy = B[1] - A[1], L = Math.hypot(dx, dy); if (L < 2) return;
    const ux = dx / L, uy = dy / L, hl = 27 * u, lw = 8.5 * u;
    ctx.save(); ctx.globalAlpha = a; ctx.shadowColor = 'rgba(0,0,0,0.45)'; ctx.shadowBlur = 3 * u; ctx.shadowOffsetY = 1.5 * u;
    ctx.strokeStyle = '#fff'; ctx.lineWidth = lw; ctx.lineCap = 'butt'; ctx.setLineDash([lw * 1.5, lw * 0.95]); ctx.lineDashOffset = -t * 30 * u;
    ctx.beginPath(); ctx.moveTo(A[0], A[1]); ctx.lineTo(B[0] - ux * hl * 0.6, B[1] - uy * hl * 0.6); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.moveTo(B[0] + ux * hl * 0.4, B[1] + uy * hl * 0.4); ctx.lineTo(B[0] - ux * hl * 0.6 - uy * hl * 0.62, B[1] - uy * hl * 0.6 + ux * hl * 0.62);
    ctx.lineTo(B[0] - ux * hl * 0.6 + uy * hl * 0.62, B[1] - uy * hl * 0.6 - ux * hl * 0.62); ctx.closePath(); ctx.fill(); ctx.restore();
  }
  function yearText(ctx, cam, lon, lat, txt, a, km) {
    const pl = plane(cam, lon, lat); ctx.save(); ctx.setTransform(...pl.m); ctx.globalAlpha = a;
    ctx.font = `900 ${km}px Roboto`; ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
    ctx.shadowColor = 'rgba(0,0,0,0.75)'; ctx.shadowBlur = km * 0.25; ctx.shadowOffsetY = km * 0.06;
    ctx.lineWidth = km * 0.09; ctx.strokeStyle = 'rgba(70,50,0,0.85)'; ctx.strokeText(txt, 0, -km * 0.28);
    ctx.shadowColor = 'transparent'; ctx.fillStyle = '#ffe11a'; ctx.fillText(txt, 0, -km * 0.28); ctx.restore();
  }
  function timelineBar(ctx, cam, t) {
    const T0 = 19.85, T1 = 23.2; if (t < T0 || t > T1 + 0.3) return;
    const a = fadeIO(t, T0, T1, 0.15, 0.25), k = ease(clamp((t - 20.3) / 1.9));
    const A = [126.31, 47.25], B = [141.36, 44.6], km = 115;
    const p0 = project(cam, ...A), p1r = project(cam, ...B), p1 = [p1r[0], p0[1]], q = [lerp(p0[0], p1[0], k), lerp(p0[1], p1[1], k)];
    ctx.save(); ctx.globalAlpha = a; ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = 2 * u;
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 2.4 * u; ctx.setLineDash([2.4 * u, 1.8 * u]); ctx.beginPath(); ctx.moveTo(p0[0], p0[1]); ctx.lineTo(q[0], q[1]); ctx.stroke(); ctx.setLineDash([]);
    const tick = (p) => { const dx = p1[0] - p0[0], dy = p1[1] - p0[1], L = Math.hypot(dx, dy) || 1, nx = -dy / L * 5 * u, ny = dx / L * 5 * u; ctx.lineWidth = 1.6 * u; ctx.beginPath(); ctx.moveTo(p[0] - nx, p[1] - ny); ctx.lineTo(p[0] + nx, p[1] + ny); ctx.stroke(); };
    // small minor ticks along the drawn part
    ctx.lineWidth = 0.9 * u; for (let i = 1; i < 30; i++) { const f = i / 30; if (f > k) break; const p = [lerp(p0[0], p1[0], f), lerp(p0[1], p1[1], f)]; ctx.beginPath(); ctx.moveTo(p[0], p[1] - 1.8 * u); ctx.lineTo(p[0], p[1] + 1.8 * u); ctx.stroke(); }
    tick(p0); if (k > 0.98) tick(p1);
    ctx.restore();
    const yt = (p, txt, al) => { const sc = Math.hypot(plane(cam, A[0], A[1]).m[0], plane(cam, A[0], A[1]).m[1]), f = km * sc; ctx.save(); ctx.globalAlpha = al;
      ctx.font = `900 ${f}px Roboto`; ctx.textAlign = 'center'; ctx.shadowColor = 'rgba(0,0,0,0.75)'; ctx.shadowBlur = f * 0.25; ctx.shadowOffsetY = f * 0.06;
      ctx.lineWidth = f * 0.09; ctx.strokeStyle = 'rgba(70,50,0,0.85)'; ctx.strokeText(txt, p[0], p[1] - f * 0.3); ctx.shadowColor = 'transparent'; ctx.fillStyle = '#ffe11a'; ctx.fillText(txt, p[0], p[1] - f * 0.3); ctx.restore(); };
    yt(p0, '1910', a * clamp((t - T0) / 0.15));
    if (k > 0.9) yt(p1, '1945', a * clamp((k - 0.9) / 0.1));
  }
  function sickle(ctx, r) {   // hammer & sickle + star, gold on red
    ctx.save(); ctx.fillStyle = '#ffcf2e'; ctx.strokeStyle = '#ffcf2e'; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    // sickle blade: crescent from the tip (upper left) clockwise round to the lower left
    const cx = r * 0.04, cy = r * 0.02, R1 = r * 0.46, R2 = r * 0.36;
    ctx.beginPath(); ctx.arc(cx, cy, R1, 1.18 * Math.PI, 2.72 * Math.PI, false); ctx.arc(cx + r * 0.05, cy - r * 0.04, R2, 2.7 * Math.PI, 1.2 * Math.PI, true); ctx.closePath(); ctx.fill();
    // sickle handle
    const hx = cx + Math.cos(2.72 * Math.PI) * R1 * 0.92, hy = cy + Math.sin(2.72 * Math.PI) * R1 * 0.92;
    ctx.lineWidth = r * 0.13; ctx.beginPath(); ctx.moveTo(hx, hy); ctx.lineTo(hx - r * 0.17, hy + r * 0.17); ctx.stroke();
    // hammer: handle bottom-right -> upper-left, head across the top end
    ctx.lineWidth = r * 0.11; ctx.beginPath(); ctx.moveTo(r * 0.36, r * 0.42); ctx.lineTo(-r * 0.12, -r * 0.08); ctx.stroke();
    ctx.save(); ctx.translate(-r * 0.15, -r * 0.11); ctx.rotate(Math.PI / 4); ctx.fillRect(-r * 0.26, -r * 0.09, r * 0.52, r * 0.18); ctx.restore();
    // star
    ctx.save(); ctx.translate(-r * 0.02, -r * 0.66); ctx.beginPath(); for (let i = 0; i < 10; i++) { const rr = i % 2 ? r * 0.065 : r * 0.16, an = -Math.PI / 2 + i * Math.PI / 5; ctx.lineTo(Math.cos(an) * rr, Math.sin(an) * rr); } ctx.closePath(); ctx.lineWidth = r * 0.035; ctx.stroke(); ctx.restore();
    ctx.restore();
  }
  function badge(ctx, cam, t, o) {
    if (t < o.t0) return;
    const k = ease(clamp((t - o.t0) / (o.dur || 1.8))), lon = lerp(o.from[0], o.to[0], k), lat = lerp(o.from[1], o.to[1], k);
    const pl = plane(cam, lon, lat); if (!pl.ok) return;
    const ppk = Math.hypot(pl.m[0], pl.m[1]), r = o.km * ppk, a = clamp((t - o.t0) / 0.15), pop = punch(clamp((t - o.t0) / 0.25));
    ctx.save(); ctx.translate(pl.p[0], pl.p[1]); ctx.scale(pop, pop); ctx.globalAlpha = a;
    ctx.shadowColor = 'rgba(0,0,0,0.55)'; ctx.shadowBlur = r * 0.35; ctx.shadowOffsetY = r * 0.12;
    ctx.fillStyle = o.kind === 'su' ? '#7a0b0b' : '#1d2a4a'; ctx.beginPath(); ctx.arc(0, 0, r, 0, 7); ctx.fill(); ctx.shadowColor = 'transparent';
    ctx.beginPath(); ctx.arc(0, 0, r * 0.86, 0, 7); ctx.save(); ctx.clip();
    if (o.kind === 'su') { ctx.fillStyle = '#d0121b'; ctx.fillRect(-r, -r, 2 * r, 2 * r); ctx.rotate(-0.1); sickle(ctx, r * 0.95); }
    else { const img = IMG.us, h = r * 2, w = h * img.width / img.height; ctx.drawImage(img, -r * 1.05, -r, w, h); }
    ctx.restore();
    const g = ctx.createLinearGradient(0, -r, 0, r); g.addColorStop(0, 'rgba(255,255,255,0.35)'); g.addColorStop(0.5, 'rgba(255,255,255,0)'); ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, 0, r * 0.86, 0, 7); ctx.fill();
    ctx.restore();
  }
  function whiteFlag(ctx, cam, t) {
    const T0 = 23.75, T1 = 25.1; if (t < T0 || t > T1 + 0.6) return;
    const pl = plane(cam, 137.8, 35.9), base = pl.p, ppk = Math.hypot(pl.m[0], pl.m[1]);
    const L = 640 * ppk, rise = ease(clamp((t - T0) / 0.45)) * (1 - ease(clamp((t - T1) / 0.55)));
    if (rise <= 0) return;
    const ph = (t - T0) * 8, sway = Math.sin(ph * 0.55) * 0.07;
    ctx.save(); ctx.translate(base[0], base[1]);
    ctx.beginPath(); ctx.rect(-L * 2, -L * 3, L * 4, L * 3); ctx.clip();     // the arm comes up out of the map
    ctx.translate(0, L * 0.75 * (1 - rise)); ctx.rotate(0.1 + sway);
    // forearm: tapered, rounded, shaded; short sleeve cuff at the bottom
    const aw0 = L * 0.07, aw1 = L * 0.055, ah = L * 0.4;
    const ga = ctx.createLinearGradient(-aw0, 0, aw0, 0); ga.addColorStop(0, '#9a5a36'); ga.addColorStop(0.4, '#d39770'); ga.addColorStop(0.7, '#c4865e'); ga.addColorStop(1, '#8c4f2e');
    ctx.fillStyle = ga; ctx.beginPath(); ctx.moveTo(-aw0, 0); ctx.bezierCurveTo(-aw0 * 1.05, -ah * 0.5, -aw1 * 1.1, -ah * 0.8, -aw1, -ah); ctx.lineTo(aw1, -ah); ctx.bezierCurveTo(aw1 * 1.15, -ah * 0.75, aw0 * 1.1, -ah * 0.4, aw0, 0); ctx.closePath(); ctx.fill();
    // pole behind the fist, leaning back-left
    ctx.save(); ctx.translate(0, -ah - L * 0.03); ctx.rotate(-0.22);
    const pg = ctx.createLinearGradient(-L * 0.014, 0, L * 0.014, 0); pg.addColorStop(0, '#6f5536'); pg.addColorStop(0.5, '#b7966a'); pg.addColorStop(1, '#6a5033');
    ctx.fillStyle = pg; ctx.fillRect(-L * 0.016, -L * 0.82, L * 0.032, L * 0.92);
    // cloth: hangs from the pole top, waves with travelling folds
    const cw = L * 0.78, ch = L * 0.52; ctx.save(); ctx.translate(L * 0.014, -L * 0.8); ctx.rotate(0.38 + 0.06 * Math.sin(ph * 0.7));
    const N = 16, top = [], bot = [];
    for (let i = 0; i <= N; i++) { const f = i / N, x = cw * f * (1 - 0.05 * Math.sin(ph)), w = Math.sin(ph - f * 4.2) * ch * 0.14 * f;
      top.push([x, w + f * ch * 0.06]); bot.push([x * (1 - 0.04 * f), ch * (1 - 0.12 * f) + w * 1.15]); }
    const path = new Path2D(); top.forEach(([x, y], i) => (i ? path.lineTo(x, y) : path.moveTo(x, y))); for (let i = N; i >= 0; i--) path.lineTo(...bot[i]); path.closePath();
    ctx.shadowColor = 'rgba(0,0,0,0.4)'; ctx.shadowBlur = L * 0.04; ctx.shadowOffsetX = L * 0.015; ctx.shadowOffsetY = L * 0.03; ctx.fillStyle = '#f4f4f1'; ctx.fill(path); ctx.shadowColor = 'transparent';
    ctx.save(); ctx.clip(path);
    for (let i = 0; i <= N; i++) { const f = i / N, sh = Math.cos(ph - f * 4.2) * f; if (Math.abs(sh) < 0.05) continue;
      ctx.fillStyle = sh > 0 ? `rgba(255,255,255,${0.35 * sh})` : `rgba(110,116,128,${-0.32 * sh})`; ctx.fillRect(cw * f - cw / N * 0.5, -ch, cw / N + 1, ch * 3); }
    ctx.restore(); ctx.strokeStyle = 'rgba(150,150,150,0.5)'; ctx.lineWidth = L * 0.004; ctx.stroke(path);
    ctx.restore(); ctx.restore();
    // fist wrapped round the pole: four finger rolls + thumb
    ctx.save(); ctx.translate(0, -ah - L * 0.02);
    const gf = ctx.createLinearGradient(-L * 0.08, 0, L * 0.08, 0); gf.addColorStop(0, '#a5633d'); gf.addColorStop(0.5, '#dba07a'); gf.addColorStop(1, '#985a35');
    ctx.fillStyle = gf; ctx.beginPath(); ctx.roundRect(-L * 0.072, -L * 0.075, L * 0.144, L * 0.11, L * 0.04); ctx.fill();
    ctx.strokeStyle = 'rgba(120,64,40,0.55)'; ctx.lineWidth = L * 0.006;
    for (let i = 0; i < 4; i++) { const y = -L * 0.06 + i * L * 0.026; ctx.beginPath(); ctx.moveTo(L * 0.005, y); ctx.quadraticCurveTo(L * 0.07, y + L * 0.006, L * 0.07, y + L * 0.02); ctx.stroke(); }
    ctx.fillStyle = '#c98d66'; ctx.beginPath(); ctx.ellipse(-L * 0.045, -L * 0.055, L * 0.028, L * 0.045, -0.5, 0, 7); ctx.fill(); ctx.stroke();
    ctx.restore();
    ctx.restore();
  }

  // ---------------- fills schedule ----------------
  const RED = '#d1121b', BLUE = '#2c6fd6', PURPLE = '#7b2df2', ORANGE = '#e8740c';
  function fills(ctx, cam, t) {
    const preCut = t < 14.26;
    // North / South Korea (0–12.2), hatched
    if (t < 12.3) {
      const a = 0.9 * clamp((t + 0.1) / 0.3);
      fillShape(ctx, cam, ['PRK'], { color: RED, alpha: a, hatch: 0.72 });
      fillShape(ctx, cam, ['KOR'], { color: '#1f56c8', alpha: Math.min(1, a * 1.06), hatch: 0.6 });
    }
    // Korean Empire: purple grows out from the middle of the peninsula (10.85–12.15)
    if (t > 10.85 && t < 18.9) {
      const r = 900 * ease(clamp((t - 10.85) / 1.3));
      fillShape(ctx, cam, ['PRK', 'KOR'], { color: '#7a2be0', alpha: 0.96, outline: 0, clip: t < 12.2 ? circlePath(cam, 127.4, 38.15, r, 72, 0.35) : null });
    }
    if (!preCut || t > 14.1) {
      fillShape(ctx, cam, ['JPN', 'TWN', 'KARAFUTO'], { color: ORANGE, alpha: 0.92 * clamp((t - 14.1) / 0.1), outline: 0.6 });
    }
    // annexation: Korea turns orange, wiping S -> N (17.75–18.75)
    if (t > 17.75) {
      const front = lerp(33.0, 43.3, ease(clamp((t - 17.75) / 1.25)));
      fillShape(ctx, cam, ['PRK', 'KOR'], { color: ORANGE, alpha: 0.92, outline: 0, clip: t < 19.05 ? halfPlanePath(cam, front) : null });
    }
    // Manchuria / occupied north China grows out of Korea (18.95–20.5)
    if (t > 18.95) {
      const r = 2300 * ease(clamp((t - 18.95) / 1.6));
      fillShape(ctx, cam, t > 23.25 ? ['MANCH_S'] : ['MANCH'], { color: ORANGE, alpha: 0.88, outline: 0.5, clip: t < 20.6 ? circlePath(cam, 126.0, 41.0, r) : null });
    }
    // USSR (+ Mongolia) floods in red (23.55)
    if (t > 23.25) fillShape(ctx, cam, ['RUS', 'MNG', 'MANCH_N'], { color: '#cf141b', alpha: 0.96, outline: 0 });
  }

  const caps = new CineCaptions(CAPS, { y: 0.71, size: 0.026 });
  const CHIPS = [
    { text: 'North Korea', lon: 126.55, lat: 39.28, km: 46, tiltShrink: true, bg: '#7d0d10', t0: 0.78, t1: 10.9 },
    { text: 'South Korea', lon: 127.95, lat: 36.19, km: 46, tiltShrink: true, bg: '#13307e', t0: 1.08, t1: 10.9 },
    { text: 'Korean Empire', lon: 126.5, lat: 38.45, km: 72, upright: true, bg: '#3d1478', t0: 12.75, t1: 14.26 },
    { text: 'Empire of Japan', lon: 136.78, lat: 37.89, km: 148, bg: '#9a520e', t0: 15.22, upright: true, t1: 23.2 },
    { text: 'USSR', lon: 128.68, lat: 49.49, km: 125, bg: '#8c0b0b', t0: 23.85, t1: 30, upright: true },
    { text: 'USA', lon: 129.46, lat: 21.6, km: 130, bg: '#0b1f6e', t0: 24.3, t1: 30, upright: true },
    { text: 'Japan', lon: 137.47, lat: 41.82, km: 150, bg: '#a4560f', t0: 27.55, t1: 30, upright: true },
  ];
  const FLAGS = [
    { img: 'kp', lon: 126.53, lat: 40.0, km: 185, t0: 0.72, t1: 7.45 },
    { img: 'kr', lon: 127.93, lat: 36.95, km: 175, t0: 1.02, t1: 7.45, border: false },
  ];
  const ARROWS = [
    { from: [138.19, 49.98], to: [132.29, 53.01], t0: 15.95, t1: 17.7 },
    { from: [132.06, 42.43], to: [123.81, 43.66], t0: 16.05, t1: 17.7 },
    { from: [129.12, 32.43], to: [120.36, 30.58], t0: 16.15, t1: 17.7 },
  ];
  const BADGES = [
    { kind: 'su', from: [126.0, 47.5], to: [122.35, 42.97], t0: 23.75, dur: 3.0, km: 125 },
    { kind: 'su', from: [129.28, 45.56], to: [125.72, 43.08], t0: 23.85, dur: 3.0, km: 125 },
    { kind: 'su', from: [144.03, 49.48], to: [138.71, 48.65], t0: 23.9, dur: 3.2, km: 125 },
    { kind: 'us', from: [126.18, 27.8], to: [124.5, 31.0], t0: 27.4, km: 175 },
    { kind: 'us', from: [135.5, 28.3], to: [135.5, 32.87], t0: 27.5, km: 175 },
    { kind: 'us', from: [143.0, 31.0], to: [146.5, 34.0], t0: 27.6, km: 175 },
  ];

  return {
    flat: true, duration: 29.8, camera, sfx: [],
    // reference shows streak blur on the opening push and right after the two cuts; elsewhere moves are crisp
    shutter(t) { return (t > 0.2 && t < 1.7) || (t > 14.26 && t < 14.7) || (t > 23.23 && t < 23.6) ? 1 : 0.3; },
    update(t, st) { st.params.baseBorder = 0.0; },
    drawWorld(t, ctx, cam) {
      fills(ctx, cam, t);
      wall(ctx, cam, t);
      for (const f of FLAGS) flagCard(ctx, cam, t, f);
      for (const c of CHIPS) chip(ctx, cam, t, c);
      fight(ctx, cam, t);
      for (const a of ARROWS) dottedArrow(ctx, cam, t, a);
      timelineBar(ctx, cam, t);
      for (const b of BADGES) badge(ctx, cam, t, b);
      whiteFlag(ctx, cam, t);
      enemies(ctx, cam, t);
      year1910(ctx, t);
    },
    drawHud(t, ctx) { caps.draw(ctx, t, W, H); },
  };
}

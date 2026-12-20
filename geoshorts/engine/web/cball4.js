// Countryball "vivid" kit - matched to the user's reference v4 (Germany's hand, 2026-12-20), measured frame by frame:
//  MAP   every country a saturated flat colour (our own palette, not the reference's), thick black borders
//        (~0.0085 W), bright blue sea with a radial gradient and a dark-navy blurred halo hugging every coast
//  BALL  big (r ~ 0.30 W) at screen centre ~0.47 H standing on its own country, thick black outline (~0.011 W),
//        3D shading (top-left sheen, dark rim bottom-right), large soft black contact shadow below
//  EYES  big white circles (r 0.205 r) nearly touching, shifted towards the gaze, black outline, a thin arc hugging
//        the lower-left of each eye; angry = circles cut by lids sloping down to the centre (V); lids for meh/sad
//  MOUTH only while talking: small dark-red circle on the lower side facing away from the gaze, pulsing
//  TEXT  ONE word at a time under the ball, Poppins bold, filled in the speaker's colour, darker outline + glow
//  GUN   rifle image held low on the side, muzzle flash star per shot, recoil; camera shake while firing
export function makeKit4({ W, H, FL, PROP }) {
  const INK = '#050505';
  const hexRGB = (h) => { const n = parseInt(h.slice(1), 16); return [n >> 16 & 255, n >> 8 & 255, n & 255]; };
  let halo = null;
  const shade = (h, k) => { const c = hexRGB(h); return `rgb(${c.map((v) => Math.round(v * (1 - k))).join(',')})`; };

  // ---------------- map ----------------
  function map(ctx, shapes, colourOf, cam, t) {
    const g = ctx.createRadialGradient(W * 0.5, H * 0.42, W * 0.1, W * 0.5, H * 0.5, H * 0.75);
    g.addColorStop(0, '#22c0ff'); g.addColorStop(1, '#0a6fd6'); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    const P = (p) => [(p[0] - cam.x) * cam.s + W / 2 + cam.sx, (p[1] - cam.y) * cam.s + H / 2 + cam.sy];
    // cull shapes whose bbox is off screen (with margin for the halo)
    for (const s of shapes) if (!s.bb) { let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (const r of s.rings) for (const p of r) { a = Math.min(a, p[0]); b = Math.min(b, p[1]); c = Math.max(c, p[0]); d = Math.max(d, p[1]); } s.bb = [a, b, c, d]; }
    const m = W * 0.15; shapes = shapes.filter((s) => { const [x0, y0] = P([s.bb[0], s.bb[1]]), [x1, y1] = P([s.bb[2], s.bb[3]]); return x1 > -m && x0 < W + m && y1 > -m && y0 < H + m; });
    const path = (rings) => { ctx.beginPath(); for (const r of rings) { r.forEach((p, i) => { const [x, y] = P(p); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); }); ctx.closePath(); } };
    // coast halo: all land, blurred dark navy - drawn at 1/4 resolution and upscaled (16x cheaper than a full-size blur)
    const q = 4, hw = Math.ceil(W / q), hh = Math.ceil(H / q);
    if (!halo) { halo = new OffscreenCanvas(hw, hh); }
    const hx = halo.getContext('2d'); hx.setTransform(1, 0, 0, 1, 0, 0); hx.clearRect(0, 0, hw, hh);
    hx.filter = `blur(${W * 0.034 / q}px)`; hx.fillStyle = 'rgba(0,30,110,0.95)';
    for (let k = 0; k < 2; k++) for (const s of shapes) { hx.beginPath(); for (const r of s.rings) { r.forEach((p, i) => { const [x, y] = P(p); i ? hx.lineTo(x / q, y / q) : hx.moveTo(x / q, y / q); }); hx.closePath(); } hx.fill(); }
    ctx.save(); ctx.imageSmoothingQuality = 'high'; ctx.drawImage(halo, 0, 0, hw * q, hh * q); ctx.restore();
    ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    for (const s of shapes) { path(s.rings); ctx.fillStyle = colourOf(s.code, t); ctx.fill(); }
    ctx.strokeStyle = INK; ctx.lineWidth = Math.max(2, W * 0.013);
    for (const s of shapes) { path(s.rings); ctx.stroke(); }
    return P;
  }
  // a captured area: polygon (projected points) clipped to the victim country, revealed by a wipe from `from`
  function capture(ctx, victimRings, poly, col, k, from, P) {
    if (k <= 0) return;
    ctx.save(); ctx.beginPath(); for (const r of victimRings) { r.forEach((p, i) => { const [x, y] = P(p); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); }); ctx.closePath(); } ctx.clip();
    ctx.beginPath(); poly.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.closePath(); ctx.clip();
    const R = Math.hypot(W, H) * k; ctx.beginPath(); ctx.arc(from[0], from[1], R, 0, 7); ctx.fillStyle = col; ctx.fill();
    ctx.restore();
    ctx.save(); ctx.strokeStyle = INK; ctx.lineWidth = Math.max(2, W * 0.0085); ctx.lineJoin = 'round';
    ctx.beginPath(); poly.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.closePath();
    ctx.save(); ctx.beginPath(); for (const r of victimRings) { r.forEach((p, i) => { const [x, y] = P(p); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); }); ctx.closePath(); } ctx.clip();
    ctx.beginPath(); ctx.arc(from[0], from[1], R, 0, 7); ctx.clip();
    ctx.beginPath(); poly.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.closePath(); ctx.globalAlpha = k > 0.98 ? 1 : 0.9; ctx.stroke();
    ctx.restore(); ctx.restore();
  }

  // ---------------- ball ----------------
  function flag(ctx, f, r) {
    if (typeof f === 'function') return f(ctx, r);
    const im = FL[f]; const ar = im.width / im.height, h = 2 * r, w = Math.max(2 * r, h * ar);
    ctx.drawImage(im, f === 'us' ? -r * 1.05 : -w / 2, -r, w, h);
  }
  function eyes(ctx, r, mode, look) {
    const er = r * 0.235, lw = r * 0.038, gx = look * r * 0.27, cy = -r * 0.1;
    for (const sg of [-1, 1]) {
      const cx = gx + sg * r * 0.262;
      ctx.save(); ctx.translate(cx, cy);
      // lid line (y of the cut at outer/inner edge), measured shapes: angry V, meh flat, sad droop
      let lid = null; const outer = sg * er, inner = -sg * er;
      if (mode === 'angry') lid = [[outer * 1.25, -er * 0.75], [inner * 1.25, er * 0.05]];
      if (mode === 'meh') lid = [[outer * 1.2, -er * 0.05], [inner * 1.2, -er * 0.05]];
      if (mode === 'sad') lid = [[outer * 1.2, er * 0.25], [inner * 1.2, -er * 0.45]];
      if (mode === 'happy') { ctx.strokeStyle = INK; ctx.lineWidth = lw * 1.5; ctx.lineCap = 'round'; ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(0, er * 0.35, er * 0.85, Math.PI * 1.08, Math.PI * 1.92); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.restore(); continue; }
      if (mode === 'closed') { ctx.strokeStyle = INK; ctx.lineWidth = lw * 1.3; ctx.lineCap = 'round'; ctx.beginPath(); ctx.arc(0, -er * 0.2, er * 0.85, Math.PI * 0.15, Math.PI * 0.85); ctx.stroke(); ctx.restore(); continue; }
      ctx.save();
      if (lid) { const [a, b] = lid; ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.lineTo(b[0], er * 2); ctx.lineTo(a[0], er * 2); ctx.closePath(); ctx.clip(); }
      ctx.beginPath(); if (mode === 'tall') ctx.ellipse(0, -er * 0.1, er * 0.8, er * 1.22, 0, 0, 7); else ctx.arc(0, 0, er, 0, 7); ctx.fillStyle = '#ffffff'; ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = lw; ctx.stroke();
      ctx.restore();
      if (lid) { ctx.save(); ctx.beginPath(); ctx.arc(0, 0, er + lw, 0, 7); ctx.clip(); ctx.strokeStyle = INK; ctx.lineWidth = lw; ctx.beginPath(); ctx.moveTo(lid[0][0], lid[0][1]); ctx.lineTo(lid[1][0], lid[1][1]); ctx.stroke(); ctx.restore(); }
      // the thin arc hugging the lower-left of each eye
      if (mode !== 'angry') { ctx.strokeStyle = INK; ctx.lineWidth = lw * 0.7; ctx.lineCap = 'round'; ctx.beginPath(); ctx.arc(-er * 0.12, er * 0.1, er * 1.25, Math.PI * 0.62, Math.PI * 1.05); ctx.stroke(); }
      ctx.restore();
    }
  }
  // b: {x, y, r, f, eyes, look, talk (0..1 mouth open), gun, gunSide (-1 left), shot (0..1 flash), a, squash}
  function ball(ctx, b) {
    const r = b.r; if ((b.a ?? 1) <= 0) return;
    ctx.save(); ctx.translate(b.x, b.y); ctx.globalAlpha = b.a ?? 1;
    // squash & stretch anchored at the bottom (measured: talk bounce ~0.22 s, h +-9 %, w -35 % of that; hop on cut; flinch squash)
    const st = b.stretch || 0, sx = 1 - 0.4 * st, sy = 1 + st;
    ctx.translate(0, r); ctx.scale(sx, sy); ctx.translate(0, -r);
    // contact shadow
    ctx.save(); ctx.filter = `blur(${r * 0.16}px)`; ctx.fillStyle = 'rgba(0,0,0,0.62)'; ctx.beginPath(); ctx.ellipse(r * 0.12, r * 0.86, r * 1.12, r * 0.3, 0, 0, 7); ctx.fill(); ctx.restore();
    if (b.gun && PROP[b.gun]) gun(ctx, r, b.gun, b.hand || [-0.85, 0.55], b.swing ?? 1, b.shot || 0, b.seed || 0);
    ctx.save(); ctx.beginPath(); ctx.arc(0, 0, r, 0, 7); ctx.clip();
    flag(ctx, b.f, r);
    let g = ctx.createRadialGradient(-r * 0.3, -r * 0.4, r * 0.05, -r * 0.1, -r * 0.15, r * 1.2);
    g.addColorStop(0, 'rgba(255,255,255,0.10)'); g.addColorStop(0.45, 'rgba(255,255,255,0.0)'); g.addColorStop(0.78, 'rgba(0,0,0,0.10)'); g.addColorStop(1, 'rgba(0,0,0,0.42)');
    ctx.fillStyle = g; ctx.fillRect(-r, -r, 2 * r, 2 * r);
    ctx.restore();
    ctx.strokeStyle = INK; ctx.lineWidth = W * 0.013 * (r / (W * 0.3)); ctx.beginPath(); ctx.arc(0, 0, r, 0, 7); ctx.stroke();
    eyes(ctx, r, b.eyes || 'open', b.look || 0);
    if (b.hand) {   // the little hand nub (also holds the rifle)
      const [hx, hy] = b.hand, hr = r * 0.1;
      ctx.fillStyle = b.handCol || '#d81e1e'; ctx.strokeStyle = INK; ctx.lineWidth = r * 0.024;
      ctx.beginPath(); ctx.arc(hx * r, hy * r, hr, 0, 7); ctx.fill(); ctx.stroke();
    }
    ctx.restore();
  }
  // rifle held at the hand, muzzle down-left ~35 deg, swung up by `swing` (0..1 -> +30 deg); flicker flash + recoil per shot
  function gun(ctx, r, name, hand, swing, shot, seed) {
    const im = PROP[name], w = r * 1.6, h = w * im.height / im.width;
    ctx.save(); ctx.translate(hand[0] * r, hand[1] * r); ctx.rotate(-1.1 + 0.5 * swing);
    ctx.translate(w * 0.05 * shot, 0);   // recoil along the barrel
    ctx.drawImage(im, -w * 0.62, -h * 0.42, w, h);
    if (shot > 0.01) {
      const mx = -w * 0.64, my = -h * 0.3, R = r * 0.34 * (0.75 + 0.5 * ((seed * 7.3) % 1));
      ctx.save(); ctx.translate(mx, my); ctx.rotate(seed * 2.1);
      ctx.fillStyle = '#ffcf33'; ctx.beginPath(); for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2, rr = i % 2 ? R * 0.42 : R * (0.75 + 0.45 * ((seed * 13 + i * 0.37) % 1)); ctx.lineTo(Math.cos(a) * rr * 1.3, Math.sin(a) * rr); } ctx.closePath(); ctx.fill();
      ctx.fillStyle = '#ff7a12'; ctx.beginPath(); ctx.arc(0, 0, R * 0.5, 0, 7); ctx.fill(); ctx.fillStyle = '#fffbe6'; ctx.beginPath(); ctx.arc(0, 0, R * 0.24, 0, 7); ctx.fill(); ctx.restore();
    }
    ctx.restore();
  }
  // ---------------- one-word text ----------------
  function word(ctx, w, x, y, col, age, fs = W * 0.115) {
    if (!w) return;
    const p = 1 + 0.18 * Math.max(0, 1 - age / 0.08);
    ctx.save(); ctx.translate(x, y); ctx.scale(p, p); ctx.font = `600 ${fs}px Poppins`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    ctx.shadowColor = 'rgba(0,0,0,0.5)'; ctx.shadowBlur = fs * 0.12; ctx.lineWidth = fs * 0.21; ctx.strokeStyle = shade(col, 0.88); ctx.strokeText(w, 0, 0);
    ctx.shadowBlur = 0; ctx.strokeText(w, 0, 0); ctx.fillStyle = col; ctx.fillText(w, 0, 0);
    ctx.restore();
  }
  return { map, capture, ball, word, gun, shade };
}

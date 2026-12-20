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
  const shade = (h, k) => { const c = hexRGB(h); return `rgb(${c.map((v) => Math.round(v * (1 - k))).join(',')})`; };

  // ---------------- map ----------------
  function map(ctx, shapes, colourOf, cam, t) {
    const g = ctx.createRadialGradient(W * 0.5, H * 0.42, W * 0.1, W * 0.5, H * 0.5, H * 0.75);
    g.addColorStop(0, '#22c0ff'); g.addColorStop(1, '#0a6fd6'); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    const P = (p) => [(p[0] - cam.x) * cam.s + W / 2 + cam.sx, (p[1] - cam.y) * cam.s + H / 2 + cam.sy];
    const path = (rings) => { ctx.beginPath(); for (const r of rings) { r.forEach((p, i) => { const [x, y] = P(p); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); }); ctx.closePath(); } };
    // coast halo: all land, blurred dark navy, drawn twice for density
    ctx.save(); ctx.filter = `blur(${W * 0.028}px)`; ctx.fillStyle = 'rgba(0,40,120,0.85)';
    for (const s of shapes) { path(s.rings); ctx.fill(); }
    ctx.restore();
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
    const er = r * 0.228, lw = r * 0.036, gx = look * r * 0.27, cy = -r * 0.1;
    for (const sg of [-1, 1]) {
      const cx = gx + sg * r * 0.238;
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
      ctx.beginPath(); ctx.arc(0, 0, er, 0, 7); ctx.fillStyle = '#ffffff'; ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = lw; ctx.stroke();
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
    ctx.save(); ctx.translate(b.x, b.y); ctx.globalAlpha = b.a ?? 1; const sq = b.squash || 0; ctx.scale(1 + sq * 0.2, 1 - sq * 0.2);
    // contact shadow
    ctx.save(); ctx.filter = `blur(${r * 0.16}px)`; ctx.fillStyle = 'rgba(0,0,0,0.62)'; ctx.beginPath(); ctx.ellipse(r * 0.12, r * 0.86, r * 1.12, r * 0.3, 0, 0, 7); ctx.fill(); ctx.restore();
    // gun behind the ball when held on the far side
    ctx.save(); ctx.beginPath(); ctx.arc(0, 0, r, 0, 7); ctx.clip();
    flag(ctx, b.f, r);
    let g = ctx.createRadialGradient(-r * 0.3, -r * 0.4, r * 0.05, -r * 0.1, -r * 0.15, r * 1.2);
    g.addColorStop(0, 'rgba(255,255,255,0.10)'); g.addColorStop(0.45, 'rgba(255,255,255,0.0)'); g.addColorStop(0.78, 'rgba(0,0,0,0.10)'); g.addColorStop(1, 'rgba(0,0,0,0.42)');
    ctx.fillStyle = g; ctx.fillRect(-r, -r, 2 * r, 2 * r);
    ctx.restore();
    ctx.strokeStyle = INK; ctx.lineWidth = W * 0.011 * (r / (W * 0.3)); ctx.beginPath(); ctx.arc(0, 0, r, 0, 7); ctx.stroke();
    eyes(ctx, r, b.eyes || 'open', b.look || 0);
    if (b.talk > 0.05) {   // mouth on the side away from the gaze
      const side = (b.look || 0) > 0.05 ? -1 : (b.look || 0) < -0.05 ? 1 : -1, mr = r * (0.055 + 0.04 * b.talk);
      ctx.fillStyle = 'rgba(170,20,20,0.9)'; ctx.strokeStyle = INK; ctx.lineWidth = r * 0.022;
      ctx.beginPath(); ctx.arc(side * r * 0.66, r * 0.33, mr, 0, 7); ctx.fill(); ctx.stroke();
    }
    if (b.gun && PROP[b.gun]) gun(ctx, r, b.gun, b.gunSide || -1, b.shot || 0);
    ctx.restore();
  }
  function gun(ctx, r, name, side, shot) {
    const im = PROP[name], w = r * 1.75, h = w * im.height / im.width;
    ctx.save(); ctx.translate(side * r * 0.95 - side * shot * r * 0.07, r * 0.6); ctx.rotate(side * 0.12);
    if (side > 0) ctx.scale(-1, 1);   // image points left
    ctx.drawImage(im, -w * 0.62, -h * 0.5, w, h);
    if (shot > 0.01) {   // muzzle flash at the left end of the image
      const mx = -w * 0.64, my = -h * 0.28, R = r * 0.22 * shot;
      ctx.fillStyle = '#ffd34d'; ctx.beginPath(); for (let i = 0; i < 14; i++) { const a = i / 14 * Math.PI * 2, rr = i % 2 ? R * 0.45 : R * (i % 4 ? 0.8 : 1.25); ctx.lineTo(mx + Math.cos(a) * rr * (Math.cos(a) < 0 ? 1.6 : 0.6), my + Math.sin(a) * rr); } ctx.closePath(); ctx.fill();
      ctx.fillStyle = '#ff7a1a'; ctx.beginPath(); ctx.arc(mx, my, R * 0.45, 0, 7); ctx.fill(); ctx.fillStyle = '#fff6c9'; ctx.beginPath(); ctx.arc(mx, my, R * 0.22, 0, 7); ctx.fill();
    }
    ctx.restore();
  }

  // ---------------- one-word text ----------------
  function word(ctx, w, x, y, col, age, fs = W * 0.1) {
    if (!w) return;
    const p = 1 + 0.18 * Math.max(0, 1 - age / 0.08);
    ctx.save(); ctx.translate(x, y); ctx.scale(p, p); ctx.font = `600 ${fs}px Poppins`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    ctx.shadowColor = col; ctx.shadowBlur = fs * 0.3; ctx.lineWidth = fs * 0.15; ctx.strokeStyle = shade(col, 0.78); ctx.strokeText(w, 0, 0);
    ctx.shadowBlur = 0; ctx.strokeText(w, 0, 0); ctx.fillStyle = col; ctx.fillText(w, 0, 0);
    ctx.restore();
  }
  return { map, capture, ball, word, gun, shade };
}

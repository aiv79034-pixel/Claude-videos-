// STUDIO style kit - our own "professional studio" look for what-if map shorts (2026-12-21):
//  * flat Mercator map, colour graded: warm paper land, deep teal sea gradient, light shallow-water halo along coasts
//  * pencil coastlines: graphite stroke + a second jittered, offset stroke (hand-drawn feel)
//  * highlighted countries: saturated flat fill + soft inner shadow + faint pencil hatching
//  * hand-drawn doodle faces (marker strokes), hand-lettered labels (Permanent Marker), captions (Luckiest Guy)
//  * finishing pass: warm/teal grade, vignette, animated film grain
export function makeStudio({ W, H }) {
  const INK = '#2a2622';
  const hsh = (n) => { const v = Math.sin(n * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); };
  // ----- cached textures -----
  const grainC = new OffscreenCanvas(256, 256); { const g = grainC.getContext('2d'), im = g.createImageData(256, 256);
    for (let i = 0; i < im.data.length; i += 4) { const v = 128 + (Math.random() - 0.5) * 255; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 255; } g.putImageData(im, 0, 0); }
  const hatchC = new OffscreenCanvas(48, 48); { const g = hatchC.getContext('2d'); g.strokeStyle = 'rgba(30,24,20,0.5)'; g.lineWidth = 1.4; g.lineCap = 'round';
    for (let k = -48; k < 96; k += 9) { g.beginPath(); g.moveTo(k, 48); g.lineTo(k + 48, 0); g.stroke(); } }
  let halo = null;

  function proj(cam) { return (p) => [(p[0] - cam.x) * cam.s + W / 2, (p[1] - cam.y) * cam.s + H / 2]; }
  function path(ctx, rings, P, jit = 0) {
    ctx.beginPath();
    for (let ri = 0; ri < rings.length; ri++) { const r = rings[ri];
      for (let i = 0; i < r.length; i++) { let [x, y] = P(r[i]); if (jit) { x += (hsh(i * 1.7 + ri) - 0.5) * jit; y += (hsh(i * 3.1 + ri + 9) - 0.5) * jit; } i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); }
      ctx.closePath(); }
  }
  function visible(s, P) {
    if (!s.bb) { let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (const r of s.rings) for (const p of r) { a = Math.min(a, p[0]); b = Math.min(b, p[1]); c = Math.max(c, p[0]); d = Math.max(d, p[1]); } s.bb = [a, b, c, d]; }
    const [x0, y0] = P([s.bb[0], s.bb[1]]), [x1, y1] = P([s.bb[2], s.bb[3]]), m = W * 0.2; return x1 > -m && x0 < W + m && y1 > -m && y0 < H + m;
  }
  // fills: {code: {col, a (0..1), hatch}}
  function map(ctx, shapes, cam, fills = {}) {
    const P = proj(cam), vis = shapes.filter((s) => visible(s, P));
    // sea: deep teal gradient
    const g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#2f7190'); g.addColorStop(1, '#1d4a63'); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    // shallow water halo (quarter-res blur)
    const q = 4, hw = Math.ceil(W / q), hh = Math.ceil(H / q); if (!halo) halo = new OffscreenCanvas(hw, hh);
    const hx = halo.getContext('2d'); hx.setTransform(1, 0, 0, 1, 0, 0); hx.clearRect(0, 0, hw, hh); hx.filter = `blur(${W * 0.022 / q}px)`; hx.fillStyle = 'rgba(150,214,220,0.75)';
    const Pq = (p) => { const [x, y] = P(p); return [x / q, y / q]; }; for (const s of vis) { path(hx, s.rings, Pq); hx.fill(); }
    ctx.drawImage(halo, 0, 0, hw * q, hh * q);
    // land (warm paper)
    ctx.fillStyle = '#ece2cc'; for (const s of vis) { path(ctx, s.rings, P); ctx.fill(); }
    // highlighted countries
    for (const s of vis) { const f = fills[s.code]; if (!f || f.a <= 0) continue;
      ctx.save(); path(ctx, s.rings, P); ctx.clip(); ctx.globalAlpha = f.a; ctx.fillStyle = f.col; ctx.fillRect(0, 0, W, H);
      // soft inner shadow
      ctx.globalAlpha = f.a * 0.55; ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = W * 0.03; ctx.lineWidth = W * 0.02; ctx.strokeStyle = 'rgba(0,0,0,0.35)'; path(ctx, s.rings, P); ctx.stroke(); ctx.shadowBlur = 0;
      if (f.hatch !== false) { ctx.globalAlpha = f.a * 0.18; ctx.fillStyle = ctx.createPattern(hatchC, 'repeat'); ctx.fillRect(0, 0, W, H); }
      ctx.restore(); }
    // pencil borders: graphite + jittered second pass
    ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    ctx.strokeStyle = 'rgba(42,38,34,0.75)'; ctx.lineWidth = Math.max(1.4, W * 0.0022); for (const s of vis) { path(ctx, s.rings, P); ctx.stroke(); }
    ctx.save(); ctx.translate(W * 0.0012, W * 0.001); ctx.strokeStyle = 'rgba(42,38,34,0.28)'; ctx.lineWidth = Math.max(1, W * 0.0015); for (const s of vis) { path(ctx, s.rings, P, W * 0.004); ctx.stroke(); } ctx.restore();
    // highlighted countries get a bolder ink outline
    for (const s of vis) { const f = fills[s.code]; if (!f || f.a <= 0) continue; ctx.globalAlpha = f.a; ctx.strokeStyle = INK; ctx.lineWidth = W * 0.0045; path(ctx, s.rings, P); ctx.stroke(); ctx.globalAlpha = 1; }
    return P;
  }
  // hand-drawn doodle face (marker strokes)
  function face(ctx, x, y, s, mood = 'smug', t = 0, seed = 0) {
    ctx.save(); ctx.translate(x, y); ctx.strokeStyle = '#141210'; ctx.fillStyle = '#141210'; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.lineWidth = s * 0.075;
    const w = (k) => (hsh(seed * 13 + k) - 0.5) * s * 0.04, blink = ((t * 0.31 + seed) % 1) < 0.04;
    for (const sg of [-1, 1]) { const ex = sg * s * 0.28, ey = -s * 0.08;
      if (blink || mood === 'happy') { ctx.beginPath(); ctx.arc(ex, ey + s * 0.04, s * 0.09, Math.PI * 1.1, Math.PI * 1.9); ctx.stroke(); }
      else if (mood === 'shock') { ctx.beginPath(); ctx.arc(ex, ey, s * 0.1, 0, 7); ctx.stroke(); ctx.beginPath(); ctx.arc(ex, ey, s * 0.035, 0, 7); ctx.fill(); }
      else { ctx.beginPath(); ctx.ellipse(ex + w(sg), ey, s * 0.045, s * 0.07, 0, 0, 7); ctx.fill(); }
      // brows
      const ang = { angry: 0.45, smug: 0.15, shock: -0.25, sad: -0.4, happy: -0.1 }[mood] || 0;
      ctx.beginPath(); ctx.moveTo(ex - s * 0.12, ey - s * 0.17 + sg * -ang * s * 0.1); ctx.lineTo(ex + s * 0.12, ey - s * 0.17 + sg * ang * s * 0.1); ctx.stroke(); }
    ctx.beginPath();
    if (mood === 'shock') { ctx.ellipse(0, s * 0.22, s * 0.08, s * 0.12, 0, 0, 7); ctx.fill(); }
    else if (mood === 'sad' || mood === 'angry') { ctx.arc(0, s * 0.34, s * 0.17, Math.PI * 1.2, Math.PI * 1.8); ctx.stroke(); }
    else if (mood === 'smug') { ctx.moveTo(-s * 0.18, s * 0.2); ctx.quadraticCurveTo(s * 0.02, s * 0.3, s * 0.2, s * 0.14); ctx.stroke(); }
    else { ctx.arc(0, s * 0.12, s * 0.18, Math.PI * 0.15, Math.PI * 0.85); ctx.stroke(); }
    ctx.restore();
  }
  // hand-lettered map label
  function label(ctx, text, x, y, fs, col = INK, a = 1) {
    ctx.save(); ctx.globalAlpha = a; ctx.font = `${fs}px PermanentMarker`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    ctx.lineWidth = fs * 0.28; ctx.strokeStyle = 'rgba(245,238,222,0.95)'; ctx.strokeText(text, x, y); ctx.fillStyle = col; ctx.fillText(text, x, y); ctx.restore();
  }
  // caption: Luckiest Guy, white with ink outline; keywords coloured
  function caption(ctx, text, t0, t, keys = {}) {
    const fs = W * 0.075, pop = 1 + 0.07 * (1 - Math.min(1, (t - t0) / 0.14)), words = text.toUpperCase().split(' ');
    ctx.save(); ctx.translate(W / 2, H * 0.73); ctx.scale(pop, pop); ctx.font = `${fs}px LuckiestGuy`; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    const sp = fs * 0.26, ws = words.map((w) => ctx.measureText(w).width), tot = ws.reduce((a, b) => a + b, 0) + sp * (words.length - 1); let x = -tot / 2;
    words.forEach((w, i) => { const k = w.replace(/[^A-Z0-9]/g, ''); ctx.shadowColor = 'rgba(0,0,0,0.45)'; ctx.shadowBlur = fs * 0.12; ctx.shadowOffsetY = fs * 0.06;
      ctx.lineWidth = fs * 0.18; ctx.strokeStyle = '#1b1712'; ctx.strokeText(w, x, 0); ctx.shadowColor = 'transparent'; ctx.fillStyle = keys[k] || '#fffaf0'; ctx.fillText(w, x, 0); x += ws[i] + sp; });
    ctx.restore();
  }
  // big stamp number / word
  function stamp(ctx, text, x, y, fs, col, age, rot = -0.08) {
    if (age < 0) return; const p = 1 + 0.9 * Math.pow(1 - Math.min(1, age / 0.2), 3);
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(p, p); ctx.font = `${fs}px LuckiestGuy`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    ctx.shadowColor = 'rgba(0,0,0,0.4)'; ctx.shadowBlur = fs * 0.15; ctx.shadowOffsetY = fs * 0.08; ctx.lineWidth = fs * 0.2; ctx.strokeStyle = '#1b1712'; ctx.strokeText(text, 0, 0);
    ctx.shadowColor = 'transparent'; ctx.fillStyle = col; ctx.fillText(text, 0, 0); ctx.restore();
  }
  // finishing pass: grade + vignette + grain
  function finish(ctx, t) {
    ctx.save(); ctx.globalCompositeOperation = 'soft-light'; ctx.fillStyle = 'rgba(255,190,120,0.22)'; ctx.fillRect(0, 0, W, H);
    ctx.globalCompositeOperation = 'source-over';
    const v = ctx.createRadialGradient(W / 2, H * 0.45, H * 0.28, W / 2, H * 0.5, H * 0.78); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(8,14,20,0.55)'); ctx.fillStyle = v; ctx.fillRect(0, 0, W, H);
    ctx.globalCompositeOperation = 'overlay'; ctx.globalAlpha = 0.07; const ox = Math.floor(hsh(Math.floor(t * 24)) * 256), oy = Math.floor(hsh(Math.floor(t * 24) + 5) * 256);
    ctx.translate(-ox, -oy); ctx.fillStyle = ctx.createPattern(grainC, 'repeat'); ctx.fillRect(ox, oy, W, H); ctx.restore();
  }
  return { map, face, label, caption, stamp, finish, proj };
}

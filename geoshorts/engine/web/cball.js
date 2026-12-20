// Countryball kit (matched to the user's countryball references, 2026-12-20):
//  - body: slightly squashed oval (rx 1.08 r, ry 0.94 r), flag straight inside, thick black outline (0.075 r),
//    soft inner rim shadow + faint top-left sheen, soft drop shadow down-right
//  - eyes: small, LOW (centre at +0.2 r) and close together (centres +-0.26 r); each a white "half-moon":
//    flat (or slanted) top lid, round bottom, black outline 0.05 r, grey gradient at the bottom of the white
//    modes: open | angry (lids slope down to the centre) | half (sleepy/smug: thin) | closed (arc) | wide (round O)
//  - props (hats, guns) are user images in /assets/props/cb/, anchored per prop
//  - dialogue text: uppercase heavy sans (Roboto 900), red #ff1d43 with black outline + drop shadow (ref 2),
//    or white with black outline (refs 1 and 3); words pop in one by one in sync with the voice.
export function makeKit({ W, FL, PROP }) {
  const INK = '#0d0d0f';
  function flag(ctx, f, r) {
    if (typeof f === 'function') return f(ctx, r);
    if (f === 'empire') { ['#141414', '#f6f6f6', '#dd1f2b'].forEach((col, i) => { ctx.fillStyle = col; ctx.fillRect(-r * 1.2, -r + i * 2 * r / 3, r * 2.4, 2 * r / 3 + 1); }); return; }
    if (f === 'ussr') { ctx.fillStyle = '#d0181f'; ctx.fillRect(-r * 1.2, -r, r * 2.4, 2 * r); ctx.save(); ctx.translate(-r * 0.42, -r * 0.5); ctx.strokeStyle = '#ffd21f'; ctx.fillStyle = '#ffd21f'; ctx.lineWidth = r * 0.045;
      ctx.beginPath(); for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r * 0.04 : r * 0.095; ctx.lineTo(Math.cos(a) * rr, Math.sin(a) * rr - r * 0.2); } ctx.closePath(); ctx.stroke();
      ctx.lineWidth = r * 0.065; ctx.lineCap = 'round'; ctx.beginPath(); ctx.arc(0, r * 0.04, r * 0.15, Math.PI * 0.95, Math.PI * 2.35); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-r * 0.12, r * 0.19); ctx.lineTo(r * 0.11, -r * 0.06); ctx.stroke(); ctx.lineWidth = r * 0.085; ctx.beginPath(); ctx.moveTo(r * 0.05, -r * 0.12); ctx.lineTo(r * 0.16, -r * 0.01); ctx.stroke(); ctx.restore(); return; }
    if (f === 'nato') { ctx.fillStyle = '#1b3a7c'; ctx.fillRect(-r * 1.2, -r, r * 2.4, 2 * r); ctx.save(); ctx.translate(0, -r * 0.2); ctx.strokeStyle = '#fff'; ctx.lineWidth = r * 0.03;
      ctx.beginPath(); ctx.arc(0, 0, r * 0.26, 0, 7); ctx.stroke(); for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2; ctx.beginPath(); ctx.moveTo(Math.cos(a) * r * 0.4, Math.sin(a) * r * 0.4); ctx.lineTo(Math.cos(a) * r * 0.72, Math.sin(a) * r * 0.72); ctx.stroke(); }
      for (let i = 0; i < 4; i++) { const a = -Math.PI / 2 + i * Math.PI / 2; ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(a) * r * 0.33, Math.sin(a) * r * 0.33); ctx.lineTo(Math.cos(a + 0.5) * r * 0.06, Math.sin(a + 0.5) * r * 0.06); ctx.closePath(); ctx.fill();
        ctx.fillStyle = '#8fa8d8'; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(a) * r * 0.33, Math.sin(a) * r * 0.33); ctx.lineTo(Math.cos(a - 0.5) * r * 0.06, Math.sin(a - 0.5) * r * 0.06); ctx.closePath(); ctx.fill(); }
      ctx.restore(); return; }
    const im = FL[f]; const ar = im.width / im.height, h = 2 * r, w = Math.max(2.3 * r, h * ar);
    ctx.drawImage(im, f === 'us' ? -r * 1.2 : -w / 2, -r, w, h);
  }
  // one eye; sg = -1 left, +1 right (from the viewer)
  function eye(ctx, r, sg, mode, look) {
    const cx = sg * r * 0.27 + look * r * 0.12, cy = r * 0.2, w = r * 0.22, lw = r * 0.05;
    ctx.save(); ctx.translate(cx, cy); ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    if (mode === 'closed') { ctx.strokeStyle = INK; ctx.lineWidth = lw * 1.2; ctx.beginPath(); ctx.moveTo(-w, -r * 0.02); ctx.quadraticCurveTo(0, r * 0.11, w, -r * 0.02); ctx.stroke(); ctx.restore(); return; }
    ctx.beginPath();
    if (mode === 'wide') ctx.ellipse(0, -r * 0.02, w * 0.78, r * 0.17, 0, 0, 7);
    else {
      const hgt = mode === 'half' ? r * 0.1 : r * 0.15;
      const inner = mode === 'angry' ? r * 0.07 : mode === 'smug' ? r * 0.02 : 0;   // inner end of the lid drops
      const yL = sg < 0 ? 0 : inner, yR = sg < 0 ? inner : 0;   // inner side = towards the centre
      ctx.moveTo(-w, -r * 0.035 + yL); ctx.lineTo(w, -r * 0.035 + yR);
      ctx.bezierCurveTo(w * 1.0, hgt * 0.9, w * 0.55, hgt * 1.25, 0, hgt * 1.25); ctx.bezierCurveTo(-w * 0.55, hgt * 1.25, -w * 1.0, hgt * 0.9, -w, -r * 0.035 + yL);
      ctx.closePath();
    }
    const g = ctx.createLinearGradient(0, -r * 0.05, 0, r * 0.2); g.addColorStop(0, '#ffffff'); g.addColorStop(0.6, '#f4f6f8'); g.addColorStop(1, '#c9ced6');
    ctx.fillStyle = g; ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = lw; ctx.stroke();
    ctx.restore();
  }
  function prop(ctx, name, r, face) {
    const im = PROP[name]; if (!im) return;
    ctx.save();
    if (name.startsWith('rifle')) {   // held across the lower front, muzzle towards `face`
      ctx.translate(face * r * 0.18, r * 0.86); ctx.rotate(face * -0.06); if (face < 0) ctx.scale(-1, 1);
      const w = r * (name === 'rifle_ww1' ? 2.2 : 1.7), h = w * im.height / im.width; if (name === 'rifle_ak') ctx.scale(-1, 1);
      ctx.drawImage(im, -w * 0.42, -h / 2, w, h); ctx.restore(); return;
    }
    const spec = { helmet_steel_grey: [2.05, -0.92, true], helmet_us_green: [2.05, -0.5], helmet_tactical: [1.95, -0.88, true], ushanka: [2.3, -0.58], crown: [0.95, -1.17], sunglasses: [1.2, 0.16] }[name];
    const w = r * spec[0], h = w * im.height / im.width; if (spec[2] && face > 0) ctx.scale(-1, 1);
    ctx.drawImage(im, -w / 2, r * spec[1] - h / 2, w, h); ctx.restore();
  }
  // b: {x, y, r, f, eyes, look, face, hats[], gun, gunBack, squash, rot, a, sweat}
  function ball(ctx, b) {
    const { r } = b; if (b.a !== undefined && b.a <= 0) return;
    const rx = r * 1.08, ry = r * 0.94, face = b.face || 1;
    ctx.save(); ctx.translate(b.x, b.y); ctx.globalAlpha = b.a ?? 1; const sq = b.squash || 0; ctx.translate(0, ry * sq * 0.25); ctx.scale(1 + sq * 0.22, 1 - sq * 0.25); ctx.rotate(b.rot || 0);
    // drop shadow
    ctx.save(); ctx.filter = `blur(${r * 0.08}px)`; ctx.fillStyle = 'rgba(0,0,0,0.38)'; ctx.beginPath(); ctx.ellipse(r * 0.1, r * 0.12, rx, ry, 0, 0, 7); ctx.fill(); ctx.restore();
    if (b.gun && b.gunBack) prop(ctx, b.gun, r, face);
    ctx.save(); ctx.beginPath(); ctx.ellipse(0, 0, rx, ry, 0, 0, 7); ctx.clip();
    flag(ctx, b.f, r);
    const g = ctx.createRadialGradient(-r * 0.15, -r * 0.25, r * 0.2, 0, 0, r * 1.1); g.addColorStop(0, 'rgba(255,255,255,0.10)'); g.addColorStop(0.62, 'rgba(0,0,0,0)'); g.addColorStop(0.9, 'rgba(0,0,0,0.16)'); g.addColorStop(1, 'rgba(0,0,0,0.38)');
    ctx.fillStyle = g; ctx.fillRect(-rx, -ry, 2 * rx, 2 * ry);
    ctx.restore();
    ctx.strokeStyle = INK; ctx.lineWidth = r * 0.075; ctx.beginPath(); ctx.ellipse(0, 0, rx, ry, 0, 0, 7); ctx.stroke();
    const blink = b.eyes !== 'closed' && ((b.t * 0.37 + (b.seed || 0)) % 1) < 0.03;
    for (const sg of [-1, 1]) eye(ctx, r, sg, blink ? 'closed' : (b.eyes || 'open'), b.look || 0);
    if (b.sweat) { ctx.fillStyle = '#9fdcff'; ctx.strokeStyle = INK; ctx.lineWidth = r * 0.03; ctx.beginPath(); ctx.moveTo(r * 0.72, -r * 0.35); ctx.quadraticCurveTo(r * 0.88, -r * 0.08, r * 0.72, -r * 0.04); ctx.quadraticCurveTo(r * 0.56, -r * 0.08, r * 0.72, -r * 0.35); ctx.fill(); ctx.stroke(); }
    for (const h of b.hats || []) prop(ctx, h, r, face);
    if (b.gun && !b.gunBack) prop(ctx, b.gun, r, face);
    ctx.restore();
  }
  // dialogue text: words pop in across [t0, t1]
  function say(ctx, { text, t0, t1 }, x, yBottom, t, o = {}) {
    if (t < t0 - 0.05 || t > t1 + 0.55) return;
    const fs = o.fs || W * 0.095, fill = o.fill || '#ff1d43', stroke = o.stroke || '#0d0d0f';
    const words = text.toUpperCase().split(' '), tot = words.reduce((s, w) => s + w.length + 2, 0);
    let acc = 0; const show = words.map((w) => { const ta = t0 + (acc / tot) * (t1 - t0) * 0.9; acc += w.length + 2; return ta; });
    ctx.save(); ctx.font = `900 ${fs}px Roboto`; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    const maxW = W * 0.86, sp = fs * 0.3, rows = [[]]; let rw = 0;
    words.forEach((w, i) => { const ww = ctx.measureText(w).width; if (rw + ww > maxW && rows[rows.length - 1].length) { rows.push([]); rw = 0; } rows[rows.length - 1].push(i); rw += ww + sp; });
    const lh = fs * 1.02, top = Math.max(W * 0.12, yBottom - rows.length * lh), fade = 1 - Math.min(1, Math.max(0, (t - t1 - 0.35) / 0.2));
    rows.forEach((row, ri) => {
      const ws = row.map((i) => ctx.measureText(words[i]).width), tw = ws.reduce((s, v) => s + v, 0) + sp * (row.length - 1);
      let cx = Math.min(Math.max(x, tw / 2 + W * 0.06), W - tw / 2 - W * 0.06) - tw / 2;
      row.forEach((i, k) => { const age = t - show[i]; if (age >= 0) { const p = 1 + 0.3 * Math.max(0, 1 - age / 0.1);
        ctx.save(); ctx.globalAlpha = fade * Math.min(1, age / 0.04); ctx.translate(cx + ws[k] / 2, top + ri * lh + lh / 2); ctx.scale(p, p); ctx.textAlign = 'center';
        ctx.shadowColor = 'rgba(0,0,0,0.45)'; ctx.shadowBlur = fs * 0.12; ctx.shadowOffsetY = fs * 0.05;
        ctx.lineWidth = fs * 0.14; ctx.strokeStyle = stroke; ctx.strokeText(words[i], 0, 0); ctx.shadowColor = 'transparent';
        ctx.fillStyle = fill; ctx.fillText(words[i], 0, 0); ctx.restore(); }
        cx += ws[k] + sp; });
    });
    ctx.restore();
  }
  return { ball, say, flag, eye, prop };
}

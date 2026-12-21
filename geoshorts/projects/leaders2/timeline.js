// LEADERS2 - style test for the "studio" look (refs R1-R7 rules): close satellite map, light graded tints,
// flag characters with small leader portrait cards, serif data HUD, small clean captions, flag-soldier squads with
// the user's Gemini rifles, glowing front line. 4 shots x 4 s (style frames only, no audio yet).
export async function build(api) {
  const { S2 } = api; const { FlagChar, Captions, Counter, drawImpact, clamp, lerp, smooth } = S2;
  const W = api.W, H = api.H;
  const FL = {}; for (const c of ['in', 'cn', 'us', 'ru']) FL[c] = await api.image(`/assets/flags/${c}.png`);
  const PT = {}; for (const k of ['modi', 'xi', 'trump', 'putin']) PT[k] = await api.image(`/assets/props/leaders/tok_${k}.png`);
  const GUN = { ak: await api.image('/assets/props/cb/rifle_ak.png'), m4: await api.image('/assets/props/cb/rifle_modern.png') };
  const SH = (i) => i * 4;   // shot starts
  const cam = api.camera([
    { t: 0, lon: 88, lat: 29, span: 3600, tilt: 10, drift: { zoom: 0.6 } },
    { from: SH(1) - 0.3, t: SH(1) + 0.4, lon: 70, lat: 58, span: 7000, tilt: 8, ease: 'soft', drift: { zoom: 0.6 } },
    { from: SH(2) - 0.3, t: SH(2) + 0.4, lon: -97, lat: 39, span: 5200, tilt: 8, ease: 'soft', drift: { zoom: 0.6 } },
    { from: SH(3) - 0.3, t: SH(3) + 0.4, lon: 88, lat: 31, span: 3000, tilt: 12, ease: 'soft', drift: { zoom: 0.8 } },
  ]);
  const chars = [
    new FlagChar({ img: FL.cn, lon: 103, lat: 34.5, size: 0.17, t0: 0.1, t1: 3.8, refSpan: 3600, seed: 1, expr: [[0, 'angry']] }),
    new FlagChar({ img: FL.in, lon: 78.5, lat: 22.5, size: 0.17, t0: 0.3, t1: 3.8, refSpan: 3600, seed: 2, expr: [[0, 'smug']] }),
    new FlagChar({ img: FL.ru, lon: 75, lat: 60, size: 0.17, t0: SH(1) + 0.1, t1: SH(2) - 0.2, refSpan: 7000, seed: 3, expr: [[0, 'smug']] }),
    new FlagChar({ img: FL.us, lon: -98, lat: 39, size: 0.18, t0: SH(2) + 0.1, t1: SH(3) - 0.2, refSpan: 5200, seed: 4, expr: [[0, 'celebrating']] }),
  ];
  const cards = [['xi', 103, 34.5, 0.1, 3.8, '#de2910', 'XI JINPING'], ['modi', 78.5, 22.5, 0.3, 3.8, '#ff9933', 'NARENDRA MODI'],
    ['putin', 75, 60, SH(1) + 0.1, SH(2) - 0.2, '#1c3faa', 'VLADIMIR PUTIN'], ['trump', -98, 39, SH(2) + 0.1, SH(3) - 0.2, '#b22234', 'DONALD TRUMP']];
  const caps = new Captions([
    { t0: 0, t1: 4, text: 'Xi has the biggest army on the planet.' }, { t0: 4, t1: 8, text: 'the biggest nuclear arsenal on Earth,' },
    { t0: 8, t1: 12, text: 'more than the next five countries combined.' }, { t0: 12, t1: 16, text: 'and the Himalayas become a war zone.' }]);
  const hud = [
    new Counter({ t0: 0.4, t1: 3.7, title: () => 'CHINA', sub: () => 'ACTIVE SOLDIERS', value: (t) => 2040000 * smooth(clamp((t - 0.4) / 1.4)), unit: 'largest army on Earth' }),
    new Counter({ t0: SH(1) + 0.4, t1: SH(2) - 0.3, title: () => 'RUSSIA', sub: () => 'NUCLEAR WARHEADS', value: (t) => 5450 * smooth(clamp((t - SH(1) - 0.4) / 1.4)), unit: 'SIPRI Yearbook 2026' }),
    new Counter({ t0: SH(2) + 0.4, t1: SH(3) - 0.3, title: () => 'UNITED STATES', sub: () => 'MILITARY BUDGET 2025', value: (t) => 1.33 * smooth(clamp((t - SH(2) - 0.4) / 1.4)), format: (v) => '$' + v.toFixed(2) + 'T', unit: 'trillion dollars · SIPRI 2026' }),
  ];
  // small portrait card above a flag character: rounded photo, white frame, name ribbon in the country colour
  function card(ctx, camera, t, [k, lon, lat, t0, t1, col, name]) {
    if (t < t0 || t > t1 + 0.25) return; const p = api.project(camera, lon, lat); if (!p[2]) return;
    const a = clamp((t - t0 - 0.15) / 0.25) * (t > t1 ? 1 - clamp((t - t1) / 0.25) : 1), s = W * 0.13, x = p[0], y = p[1] - W * 0.2;
    ctx.save(); ctx.globalAlpha = a; ctx.translate(x, y + (1 - a) * W * 0.02);
    ctx.shadowColor = 'rgba(0,0,0,0.45)'; ctx.shadowBlur = s * 0.15; ctx.shadowOffsetY = s * 0.05;
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.roundRect(-s / 2 - s * 0.05, -s / 2 - s * 0.05, s * 1.1, s * 1.1, s * 0.14); ctx.fill(); ctx.shadowColor = 'transparent';
    ctx.save(); ctx.beginPath(); ctx.roundRect(-s / 2, -s / 2, s, s, s * 0.1); ctx.clip(); ctx.drawImage(PT[k], -s / 2, -s / 2, s, s); ctx.restore();
    const fs = s * 0.15; ctx.font = `600 ${fs}px Lexend`; ctx.letterSpacing = `${fs * 0.08}px`; const tw = ctx.measureText(name).width + fs * 1.2;
    ctx.fillStyle = col; ctx.beginPath(); ctx.roundRect(-tw / 2, s * 0.5, tw, fs * 1.7, fs * 0.4); ctx.fill();
    ctx.fillStyle = '#fff'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(name, 0, s * 0.5 + fs * 0.88); ctx.restore();
  }
  // flag soldiers: tiny flag cards with a rifle, marching to a front and firing (muzzle flash)
  function squad(ctx, camera, t, flag, gun, from, to, t0, t1, n, dir, fire) {
    if (t < t0 || t > t1) return; const u = smooth(clamp((t - t0) / 1.2));
    for (let i = 0; i < n; i++) { const row = i % 3, colm = Math.floor(i / 3);
      const ll = [lerp(from[0], to[0], u) - dir * colm * 2.1, lerp(from[1], to[1], u) + (row - 1) * 1.9 + colm * 0.35]; const p = api.project(camera, ll[0], ll[1]); if (!p[2]) continue;
      const fw = W * 0.072, fh = fw / 1.5, bob = Math.abs(Math.sin(t * 8 + i)) * fh * 0.15 * (u < 1 ? 1 : 0.3);
      ctx.save(); ctx.translate(p[0], p[1] - bob);
      ctx.fillStyle = 'rgba(0,0,0,0.3)'; ctx.beginPath(); ctx.ellipse(0, fh * 0.75, fw * 0.45, fh * 0.15, 0, 0, 7); ctx.fill();
      ctx.drawImage(flag, -fw / 2, -fh / 2, fw, fh); ctx.strokeStyle = 'rgba(20,20,20,0.8)'; ctx.lineWidth = fh * 0.06; ctx.strokeRect(-fw / 2, -fh / 2, fw, fh);
      const gw = fw * 1.15, gh = gw * gun.height / gun.width; ctx.save(); ctx.translate(dir * fw * 0.35, fh * 0.25); if (dir < 0) ctx.scale(-1, 1);
      if (gun === GUN.ak) ctx.scale(-1, 1); ctx.drawImage(gun, -gw * 0.35, -gh / 2, gw, gh); ctx.restore();
      if (fire && t > t0 + 1.2) { const ph = (t * 7 + i * 0.37) % 1; if (ph < 0.18) { const mx = dir * (fw * 0.35 + gw * 0.62), r = fh * 0.4 * (1 - ph / 0.18);
        ctx.fillStyle = '#ffd34d'; ctx.beginPath(); for (let k = 0; k < 10; k++) { const a = k / 10 * 6.283, rr = k % 2 ? r * 0.4 : r; ctx.lineTo(mx + Math.cos(a) * rr * 1.4 * dir, fh * 0.2 + Math.sin(a) * rr); } ctx.closePath(); ctx.fill(); } }
      ctx.restore(); }
  }
  // glowing front line
  function front(ctx, camera, t, pts, t0, col) {
    if (t < t0) return; const k = clamp((t - t0) / 0.8); ctx.save(); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    ctx.beginPath(); pts.forEach((ll, i) => { const p = api.project(camera, ll[0], ll[1]); i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]); });
    ctx.setLineDash([W * 0.02, W * 0.012]); ctx.lineDashOffset = -t * W * 0.05; ctx.globalAlpha = k;
    ctx.shadowColor = col; ctx.shadowBlur = W * 0.03; ctx.strokeStyle = col; ctx.lineWidth = W * 0.008; ctx.stroke();
    ctx.shadowBlur = 0; ctx.strokeStyle = '#fff8e0'; ctx.lineWidth = W * 0.003; ctx.stroke(); ctx.restore();
  }
  const HIMA = [[74, 35.5], [78, 33.8], [80.5, 31], [84, 29.5], [88, 28], [92, 27.8], [96, 28.5]];
  return {
    duration: 16, camera: cam, sfx: [], T: {},
    update(t, st) {
      st.params.baseBorder = 0.3;
      const tint = (c, col, a, t0) => { const k = smooth(clamp((t - t0) / 0.6)); if (k > 0) { st.fill(c, col, 0.5 * k); st.border(c, 0.9 * k); } };
      if (t < SH(1) || t >= SH(3)) { tint('CHN', '#e0362c', 1, t < SH(1) ? 0 : SH(3)); tint('IND', '#ff9933', 1, t < SH(1) ? 0.2 : SH(3)); }
      if (t >= SH(1) && t < SH(2)) tint('RUS', '#2f5bd3', 1, SH(1));
      if (t >= SH(2) && t < SH(3)) tint('USA', '#2f5bd3', 1, SH(2));
    },
    drawWorld(t, ctx, camera) {
      if (t >= SH(3)) { front(ctx, camera, t, HIMA, SH(3) + 0.3, '#ff5a3c');
        squad(ctx, camera, t, FL.cn, GUN.ak, [94, 35], [87, 32], SH(3) + 0.2, 16, 6, -1, true);
        squad(ctx, camera, t, FL.in, GUN.m4, [78, 23], [83, 26.2], SH(3) + 0.2, 16, 6, 1, true);
        for (let i = 0; i < 5; i++) drawImpact(ctx, camera, 80 + i * 3.2, 29.8 - i * 0.4, t, SH(3) + 1.6 + i * 0.35, { color: '#ffb347' }); }
      for (const c of chars) c.draw(ctx, t, camera);
      for (const c of cards) card(ctx, camera, t, c);
    },
    drawHud(t, ctx) {
      // soft top scrim so the serif data block always reads (refs keep the HUD on dark ground)
      const g = ctx.createLinearGradient(0, 0, 0, H * 0.3); g.addColorStop(0, 'rgba(4,14,22,0.62)'); g.addColorStop(1, 'rgba(4,14,22,0)'); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H * 0.3);
      for (const h of hud) h.draw(ctx, t, W, H); caps.draw(ctx, t, W, H); },
  };
}

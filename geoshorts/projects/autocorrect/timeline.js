// AUTOCORRECT — "Imagine that every country on Earth got its name autocorrected."
// 3D-render props (user art, chroma-keyed) animated as rigs: whale body+tail, scooter body+spinning wheels, box open/closed,
// iron with steam, a rolling textured cube, a working group chat inside a phone.
export async function build(api) {
  const { S2 } = api;
  const { FlagChar, Captions, drawPulse, clamp, lerp, smooth } = S2;
  const W = api.W, H = api.H, PR = '/projects/autocorrect/';
  const get = async (f) => (await fetch(PR + f)).json();
  const words = await get('audio/script_words.json'), caps = await get('audio/captions.json'), lines = await get('audio/lines.json');
  const RT = await get('audio/reactions_timed.json');
  const E = (i) => lines[i].t1, S = (i) => lines[i].t0;
  const A = (i) => Math.max(E(i), ...RT.filter((r) => r.after_line === i).map((r) => r.t1)) + 0.05;
  const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
  const at = (w, after = 0) => { for (const x of words) if (x.t0 >= after && norm(x.w) === norm(w)) return x.t0; throw new Error('word ' + w); };
  const T = {
    wales: at('Wales'), whales: at('Whales'), swims: at('swims'), atlantic: at('Atlantic'),
    panama: at('Panama'), pajama: at('Pajama'), region: at('region'), bed: at('bed'),
    cuba: at('Cuba'), cube: at('Cube'), rolls: at('rolls'), florida: at('Florida'),
    iran: at('Iran'), iron: at('Iron'), irons: at('irons'), flat: at('flat'),
    togo: at('Togo'), togo2: at('To', S(5)), packed: at('packed'), box: at('box'), delivered: at('delivered'), nigeria: at('Nigeria'),
    chad: at('Chad', S(6)), chat: at('Chat'), adds: at('adds'), group: at('group'), admin: at('admin'),
    kuwait: at('Kuwait'), wait: at('Wait'), loading: at('loading'),
  };
  const R = (c) => RT.find((r) => r.country === c);
  const END = Math.max(E(8), RT[RT.length - 1].t1) + 1.6;

  // ---------------- assets ----------------
  const FC = { WALES: 'gb-wls', ENG: 'gb-eng', PAN: 'pa', CRI: 'cr', CUB: 'cu', USA: 'us', IRN: 'ir', ARE: 'ae', TGO: 'tg', NGA: 'ng', TCD: 'td', EGY: 'eg', KWT: 'kw' };
  const FL = await api.flags(Object.values(FC).map((c) => c.toUpperCase()));
  const fl = (k) => FL[FC[k].toUpperCase()];
  const IMG = {}; for (const [k, c] of Object.entries(FC)) IMG[k] = await api.image(`/assets/flags/${c}.png`);
  const P = {}; for (const n of ['whale_body', 'whale_tail', 'whale_breach', 'splash', 'nightcap', 'pajama_pattern', 'clothes_iron', 'takeaway_box_closed', 'takeaway_box_open', 'scooter_body', 'scooter_wheel', 'phone_frame']) P[n] = await api.image(`/assets/props/autocorrect/${n}.png`);
  const PHONE = (await (await fetch('/assets/props/autocorrect/phone_frame.json')).json()).screen;
  const SH = api.manifest.shapes, LOOK = { alpha: 0.86, wave: 1.8, terrain: 0.3 };
  const ringArea = (r) => { let a = 0; for (let i = 0; i < r.length; i++) { const [x1, y1] = r[i], [x2, y2] = r[(i + 1) % r.length]; a += x1 * y2 - x2 * y1; } return Math.abs(a / 2); };
  const BBX = {}; for (const k of Object.keys(SH)) { const m = SH[k].reduce((a, b) => (ringArea(b) > ringArea(a) ? b : a)); let a = 1e9, b = -1e9, c = 1e9, d = -1e9; for (const [lo, la] of m) { a = Math.min(a, lo); b = Math.max(b, lo); c = Math.min(c, la); d = Math.max(d, la); } BBX[k] = [a, b, c, d]; }
  BBX.WALES = [-5.35, -2.65, 51.35, 53.45];
  const BB = (k) => BBX[k] || [-180, 180, -60, 80];
  const CA = ['PAN', 'CRI', 'NIC', 'HND', 'SLV', 'GTM', 'BLZ'];
  const AFRICA = ['DZA', 'AGO', 'BEN', 'BWA', 'BFA', 'BDI', 'CPV', 'CMR', 'CAF', 'TCD', 'COM', 'COD', 'COG', 'CIV', 'DJI', 'EGY', 'GNQ', 'ERI', 'SWZ', 'ETH', 'GAB', 'GMB', 'GHA', 'GIN', 'GNB', 'KEN', 'LSO', 'LBR', 'LBY', 'MDG', 'MWI', 'MLI', 'MRT', 'MUS', 'MAR', 'MOZ', 'NAM', 'NER', 'NGA', 'RWA', 'STP', 'SEN', 'SYC', 'SLE', 'SOM', 'ZAF', 'SDS', 'SDN', 'TZA', 'TGO', 'TUN', 'UGA', 'ZMB', 'ZWE'];
  const NAMES = { DZA: 'Algeria', AGO: 'Angola', BEN: 'Benin', BWA: 'Botswana', BFA: 'Burkina Faso', BDI: 'Burundi', CPV: 'Cape Verde', CMR: 'Cameroon', CAF: 'C. African Rep.', COM: 'Comoros', COD: 'DR Congo', COG: 'Congo', CIV: 'Ivory Coast', DJI: 'Djibouti', EGY: 'Egypt', GNQ: 'Eq. Guinea', ERI: 'Eritrea', SWZ: 'Eswatini', ETH: 'Ethiopia', GAB: 'Gabon', GMB: 'Gambia', GHA: 'Ghana', GIN: 'Guinea', GNB: 'Guinea-Bissau', KEN: 'Kenya', LSO: 'Lesotho', LBR: 'Liberia', LBY: 'Libya', MDG: 'Madagascar', MWI: 'Malawi', MLI: 'Mali', MRT: 'Mauritania', MUS: 'Mauritius', MAR: 'Morocco', MOZ: 'Mozambique', NAM: 'Namibia', NER: 'Niger', NGA: 'Nigeria', RWA: 'Rwanda', STP: 'São Tomé', SEN: 'Senegal', SYC: 'Seychelles', SLE: 'Sierra Leone', SOM: 'Somalia', ZAF: 'South Africa', SDS: 'South Sudan', SDN: 'Sudan', TZA: 'Tanzania', TGO: 'Togo (to go)', TUN: 'Tunisia', UGA: 'Uganda', ZMB: 'Zambia', ZWE: 'Zimbabwe' };
  const hasId = (c) => { try { api.id(c); return true; } catch (e) { return false; } };

  // ---------------- camera (9:16) ----------------
  const cam = api.camera([
    { t: 0, lon: -20, lat: 30, globe: 0.5, drift: { pan: [3, 0] } },
    { from: 0.3, t: E(0), lon: -5, lat: 40, globe: 0.53, ease: 'soft', path: 'direct' },
    { from: E(0) + 0.05, t: T.wales + 0.4, lon: -4.2, lat: 52.3, span: 650, tilt: 18, ease: 'dive', drift: { zoom: 1.2 } },
    { from: T.swims - 0.2, t: A(1) - 0.2, lon: -9.5, lat: 52.2, span: 1250, tilt: 16, ease: 'soft', path: 'direct', drift: { pan: [-0.6, 0] } },
    { from: A(1), t: T.panama + 0.2, lon: -83.5, lat: 11.2, span: 1800, tilt: 14, ease: 'ref', rho: 1.5, drift: { zoom: 1.2 } },
    { from: A(2), t: T.cuba + 0.3, lon: -80.0, lat: 24.3, span: 1250, tilt: 16, ease: 'ref', rho: 1.3, drift: { zoom: 1.2 } },
    { from: A(3), t: T.iran + 0.3, lon: 52.5, lat: 28.0, span: 2300, tilt: 14, ease: 'ref', rho: 1.4, drift: { zoom: 1.2 } },
    { from: T.irons - 0.2, t: T.flat, lon: 51.5, lat: 26.8, span: 1500, tilt: 18, ease: 'soft', path: 'direct', drift: { zoom: 1.2 } },
    { from: A(4), t: T.togo + 0.3, lon: 3.0, lat: 8.2, span: 1100, tilt: 16, ease: 'ref', rho: 1.4, drift: { zoom: 1.2 } },
    { from: T.delivered - 0.4, t: T.nigeria + 0.4, lon: 5.0, lat: 7.6, span: 1150, tilt: 16, ease: 'soft', path: 'direct' },
    { from: A(5), t: T.chad + 0.3, lon: 18.5, lat: 13, span: 3400, tilt: 12, ease: 'ref', rho: 1.3, drift: { zoom: 1.2 } },
    { from: T.chat + 0.3, t: T.adds + 0.6, lon: 18, lat: 2, globe: 0.52, ease: 'soft', path: 'direct', drift: { pan: [1.5, 0] } },
    { from: A(7), t: T.kuwait + 0.4, lon: 47.7, lat: 29.3, span: 420, tilt: 20, ease: 'ref', rho: 1.5, drift: { zoom: 1.5 } },
  ]);

  // ---------------- characters ----------------
  let sd = 1; const fc = (o) => new FlagChar(Object.assign({ size: 0.12, seed: sd++ }, o));
  const say = (r, extra = 0.4) => (r ? { talk: [[r.t0, r.t1]], label: [{ t0: r.t0, t1: r.t1 + extra, text: r.text }] } : {});
  const en = R('England'), cr = R('Costa Rica'), us = R('USA'), ae = R('UAE'), ng = R('Nigeria'), eg = R('Egypt');
  const chars = [
    fc({ img: IMG.ENG, lon: -1.2, lat: 52.6, t0: T.whales, t1: en.t1 + 0.5, refSpan: 950, expr: [[0, 'shocked'], [en.t0, 'sad']], ...say(en) }),
    fc({ img: IMG.PAN, lon: -80.3, lat: 8.4, t0: T.panama - 0.1, t1: cr.t1 + 0.5, refSpan: 1800, expr: [[0, 'neutral'], [T.bed - 0.3, 'sleepy']] }),
    fc({ img: IMG.CRI, lon: -84.2, lat: 10.0, t0: T.region, t1: cr.t1 + 0.5, refSpan: 1800, expr: [[0, 'sleepy'], [cr.t0, 'confused']], ...say(cr) }),
    fc({ img: IMG.USA, lon: -81.6, lat: 28.6, t0: T.rolls, t1: us.t1 + 0.5, refSpan: 1250, expr: [[0, 'shocked'], [us.t0, 'nervous']], ...say(us) }),
    fc({ img: IMG.ARE, lon: 54.4, lat: 23.6, t0: T.irons, t1: ae.t1 + 0.5, refSpan: 1500, expr: [[0, 'shocked'], [ae.t0, 'angry']], ...say(ae) }),
    fc({ img: IMG.NGA, lon: 8.2, lat: 9.6, t0: T.delivered, t1: ng.t1 + 0.5, refSpan: 1150, expr: [[0, 'confused']], ...say(ng) }),
    fc({ img: IMG.TCD, lon: 18.7, lat: 15.5, t0: T.chad - 0.1, t1: T.chat + 0.5, refSpan: 3400, expr: [[0, 'celebrating']] }),
    fc({ img: IMG.KWT, lon: 47.95, lat: 29.95, t0: T.kuwait, t1: END + 1, refSpan: 420, expr: [[0, 'confused'], [T.wait + 0.3, 'sleepy']] }),
  ];
  const captions = new Captions(caps);

  // ---------------- helpers ----------------
  const D2R = Math.PI / 180, hsh = (n) => { const v = Math.sin(n * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); };
  const CE = (x) => 1 - Math.pow(1 - x, 3), back = (x) => { const c = 1.7; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
  const proj = (camera, lo, la) => api.project(camera, lo, la);
  const kmPx = (camera, lo, la, km) => { const a = proj(camera, lo, la), b = proj(camera, lo, la + km / 111.32); return Math.hypot(b[0] - a[0], b[1] - a[1]); };
  function rings(camera, code) { const out = []; for (const r of SH[code] || []) { const pr = []; let v = 0; for (const [lo, la] of r) { const p = proj(camera, lo, la); if (p[2]) v++; pr.push([p[0], p[1]]); } if (v > r.length * 0.5) out.push(pr); } return out; }
  const pathOf = (ctx, rs) => { ctx.beginPath(); for (const r of rs) { r.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath(); } };
  const bbOf = (rs) => { let a = 1e9, b = -1e9, c = 1e9, d = -1e9; for (const r of rs) for (const [x, y] of r) { a = Math.min(a, x); b = Math.max(b, x); c = Math.min(c, y); d = Math.max(d, y); } return [a, b, c, d]; };
  function img(ctx, im, x, y, w, o = {}) {   // anchor = centre (o.ay = vertical anchor 0..1), rotation, flip, alpha, shadow
    const h = w * im.height / im.width; ctx.save(); ctx.globalAlpha *= o.a ?? 1; ctx.translate(x, y); ctx.rotate(o.rot || 0); if (o.flip) ctx.scale(-1, 1); if (o.sy) ctx.scale(1, o.sy);
    if (o.shadow) { ctx.shadowColor = 'rgba(0,0,0,0.45)'; ctx.shadowBlur = w * 0.06; ctx.shadowOffsetY = w * 0.04; }
    ctx.drawImage(im, -w / 2, -h * (o.ay ?? 0.5), w, h); ctx.restore();
  }
  const popIn = (t, t0, d = 0.3) => { const k = clamp((t - t0) / d); return k <= 0 ? 0 : back(k); };
  // phone-keyboard autocorrect: the name is typed, the suggestion pill pops, the word is replaced
  function autocorrect(ctx, camera, t, lo, la, from, to, t0, tSwap, t1) {
    if (t < t0 || t > t1 + 0.3) return; const p = proj(camera, lo, la); if (!p[2]) return;
    const a = clamp((t - t0) / 0.15) * (t > t1 ? 1 - clamp((t - t1) / 0.3) : 1), fs = W * 0.062, x = p[0], y = p[1];
    const typed = t < tSwap ? from.slice(0, Math.max(1, Math.ceil(from.length * clamp((t - t0) / Math.max(0.2, (tSwap - t0) * 0.7))))) : to;
    ctx.save(); ctx.globalAlpha = a; ctx.font = `700 ${fs}px Roboto`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    const tw = ctx.measureText(typed).width, sw = t >= tSwap ? 1 + 0.25 * Math.sin(clamp((t - tSwap) / 0.25) * Math.PI) : 1;
    ctx.translate(x, y); ctx.scale(sw, sw);
    ctx.fillStyle = 'rgba(255,255,255,0.94)'; ctx.shadowColor = 'rgba(0,0,0,0.35)'; ctx.shadowBlur = fs * 0.4; ctx.beginPath(); ctx.roundRect(-tw / 2 - fs * 0.45, -fs * 0.72, tw + fs * 0.9, fs * 1.44, fs * 0.3); ctx.fill(); ctx.shadowColor = 'transparent';
    ctx.fillStyle = t >= tSwap ? '#0a66ff' : '#111'; ctx.fillText(typed, 0, fs * 0.04);
    if (t >= tSwap && t < tSwap + 0.6) { ctx.fillStyle = 'rgba(10,102,255,0.18)'; ctx.fillRect(-tw / 2 - fs * 0.1, -fs * 0.55, tw + fs * 0.2, fs * 1.1); }
    if (t < tSwap && Math.floor(t * 3) % 2 === 0) ctx.fillRect(tw / 2 + fs * 0.08, -fs * 0.45, fs * 0.07, fs * 0.9);   // caret
    // suggestion pill above, just before the swap
    const pk = popIn(t, tSwap - 0.35, 0.2) * (t > tSwap + 0.15 ? 1 - clamp((t - tSwap - 0.15) / 0.2) : 1);
    if (pk > 0) { ctx.save(); ctx.translate(0, -fs * 1.35); ctx.scale(pk, pk); ctx.font = `600 ${fs * 0.75}px Roboto`; const w2 = ctx.measureText('"' + to + '"').width;
      ctx.fillStyle = '#ffffff'; ctx.shadowColor = 'rgba(0,0,0,0.35)'; ctx.shadowBlur = fs * 0.3; ctx.beginPath(); ctx.roundRect(-w2 / 2 - fs * 0.5, -fs * 0.5, w2 + fs, fs, fs * 0.5); ctx.fill(); ctx.shadowColor = 'transparent';
      ctx.fillStyle = '#0a66ff'; ctx.fillText('"' + to + '"', 0, fs * 0.03); ctx.restore(); }
    ctx.restore();
  }
  // ---- whale rig: body + flapping tail; swims half-submerged with foam and wake
  function whale(ctx, x, y, w, t, ph, flip, sub = 0.42) {
    const bh = w * P.whale_body.height / P.whale_body.width, tw = w * 0.42, th = tw * P.whale_tail.height / P.whale_tail.width;
    const ang = Math.sin(t * 5.5 + ph) * 0.28, bob = Math.sin(t * 2.75 + ph) * w * 0.012;
    ctx.save(); ctx.translate(x, y + bob); if (flip) ctx.scale(-1, 1);
    const water = bh * (0.5 - sub) + bh * 0.08;   // waterline (body-local y)
    ctx.save(); ctx.beginPath(); ctx.rect(-w, -bh * 3, w * 2.2, bh * 3 + water); ctx.clip();
    // tail (behind), joint = body's left end (0.01 w, 0.44 h) ; tail's joint = its right end (0.99 tw, 0.73 th)
    const jx = -w / 2 + w * 0.012, jy = -bh / 2 + bh * 0.44;
    ctx.save(); ctx.translate(jx, jy); ctx.rotate(ang); ctx.drawImage(P.whale_tail, -tw * 0.99, -th * 0.73, tw, th); ctx.restore();
    ctx.drawImage(P.whale_body, -w / 2, -bh / 2, w, bh);
    ctx.restore();
    // foam ring at the waterline + wake behind
    ctx.strokeStyle = 'rgba(255,255,255,0.85)'; ctx.lineWidth = w * 0.012; ctx.beginPath(); ctx.ellipse(0, water, w * 0.5, bh * 0.07, 0, 0, Math.PI * 2); ctx.stroke();
    for (let i = 0; i < 4; i++) { const k = ((t * 1.2 + i / 4) % 1); ctx.strokeStyle = `rgba(255,255,255,${0.45 * (1 - k)})`; ctx.lineWidth = w * 0.008;
      ctx.beginPath(); ctx.ellipse(-w * (0.5 + k * 0.6), water, w * (0.12 + k * 0.35), bh * (0.05 + k * 0.08), 0, 0, Math.PI * 2); ctx.stroke(); }
    ctx.restore();
  }
  // ---- 3D cube with the flag on every face (orthographic, tilted view)
  const CULL = -1;
  function cube(ctx, x, y, s, rx, ry, flagImg, a = 1) {
    const V = [[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1], [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]];
    const F = [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6], [1, 2, 6, 5], [0, 3, 7, 4]];
    const rot = ([px, py, pz]) => { let y1 = py * Math.cos(rx) - pz * Math.sin(rx), z1 = py * Math.sin(rx) + pz * Math.cos(rx); let x2 = px * Math.cos(ry) + z1 * Math.sin(ry), z2 = -px * Math.sin(ry) + z1 * Math.cos(ry);
      // view tilt (camera looks down 35 deg)
      const tl = 0.62, y3 = y1 * Math.cos(tl) - z2 * Math.sin(tl), z3 = y1 * Math.sin(tl) + z2 * Math.cos(tl); return [x2, y3, z3]; };
    const P3 = V.map(rot), L = [-0.45, -0.7, 0.55];
    const faces = F.map((f) => { const q = f.map((i) => P3[i]), z = q.reduce((s2, p) => s2 + p[2], 0) / 4;
      const u = [q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2]], v = [q[3][0] - q[0][0], q[3][1] - q[0][1], q[3][2] - q[0][2]];
      const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], nl = Math.hypot(...n) || 1;
      return { q, z, nz: n[2] / nl, sh: Math.max(0, (n[0] * L[0] + n[1] * L[1] + n[2] * L[2]) / nl) }; });
    ctx.save(); ctx.globalAlpha *= a; ctx.translate(x, y);
    // contact shadow
    ctx.fillStyle = 'rgba(0,0,0,0.35)'; ctx.filter = `blur(${s * 0.15}px)`; ctx.beginPath(); ctx.ellipse(s * 0.1, s * 1.05, s * 1.3, s * 0.45, 0, 0, Math.PI * 2); ctx.fill(); ctx.filter = 'none';
    const sArea = (f) => { const q = f.q.map((p) => [p[0], -p[1]]); let A2 = 0; for (let i = 0; i < 4; i++) { const [x1, y1] = q[i], [x2, y2] = q[(i + 1) % 4]; A2 += x1 * y2 - x2 * y1; } return A2; };
    for (const f of faces.filter((f) => sArea(f) * CULL > 0).sort((a2, b2) => a2.z - b2.z)) {
      const [p0, p1, , p3] = f.q.map((p) => [p[0] * s, -p[1] * s]);
      ctx.save(); ctx.beginPath(); f.q.forEach((p, i) => (i ? ctx.lineTo(p[0] * s, -p[1] * s) : ctx.moveTo(p[0] * s, -p[1] * s))); ctx.closePath(); ctx.clip();
      ctx.setTransform(...(() => { const m = ctx.getTransform(); const a1 = (p1[0] - p0[0]) / flagImg.width, b1 = (p1[1] - p0[1]) / flagImg.width, c1 = (p3[0] - p0[0]) / flagImg.height, d1 = (p3[1] - p0[1]) / flagImg.height;
        return [m.a * a1 + m.c * b1, m.b * a1 + m.d * b1, m.a * c1 + m.c * d1, m.b * c1 + m.d * d1, m.a * p0[0] + m.c * p0[1] + m.e, m.b * p0[0] + m.d * p0[1] + m.f]; })());
      ctx.drawImage(flagImg, 0, 0); ctx.restore();
      ctx.save(); ctx.beginPath(); f.q.forEach((p, i) => (i ? ctx.lineTo(p[0] * s, -p[1] * s) : ctx.moveTo(p[0] * s, -p[1] * s))); ctx.closePath();
      ctx.fillStyle = `rgba(0,0,0,${(0.42 - 0.42 * f.sh).toFixed(3)})`; ctx.fill(); ctx.fillStyle = `rgba(255,255,255,${(0.16 * f.sh).toFixed(3)})`; ctx.fill();
      ctx.lineJoin = 'round'; ctx.lineWidth = s * 0.03; ctx.strokeStyle = 'rgba(30,20,10,0.55)'; ctx.stroke(); ctx.restore();
    }
    ctx.restore();
  }
  function steam(ctx, x, y, s, t, t0, t1) {
    if (t < t0 || t > t1 + 1.2) return;
    for (let i = 0; i < 26; i++) { const born = t0 + i * 0.09 + hsh(i) * 0.05; if (t < born || born > t1) continue; const u = (t - born) / 1.2; if (u > 1) continue;
      const px = x + (hsh(i + 3) - 0.5) * s * 0.8 + Math.sin(u * 4 + i) * s * 0.15, py = y - u * s * 1.6, r = s * (0.12 + u * 0.35);
      const g = ctx.createRadialGradient(px, py, 0, px, py, r); g.addColorStop(0, `rgba(255,255,255,${(0.55 * (1 - u)).toFixed(3)})`); g.addColorStop(1, 'rgba(255,255,255,0)');
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(px, py, r, 0, Math.PI * 2); ctx.fill(); }
  }
  function zzz(ctx, x, y, s, t, t0, seed) {
    if (t < t0) return; ctx.save(); ctx.font = `800 ${s}px Archivo`; ctx.textAlign = 'center';
    for (let i = 0; i < 3; i++) { const u = ((t - t0) * 0.6 + i / 3 + hsh(seed)) % 1; ctx.globalAlpha = Math.sin(u * Math.PI) * 0.95; ctx.fillStyle = '#ffffff'; ctx.strokeStyle = '#1b2a5a'; ctx.lineWidth = s * 0.14;
      const px = x + Math.sin(u * 5 + seed) * s * 0.5 + u * s * 0.6, py = y - u * s * 2.2, sz = 0.6 + u * 0.6; ctx.font = `800 ${s * sz}px Archivo`; ctx.strokeText('z', px, py); ctx.fillText('z', px, py); }
    ctx.restore();
  }
  // ---- the group chat inside the phone
  const ADD = AFRICA.filter((c) => c !== 'TCD');
  function chatPhone(ctx, t) {
    const t0 = T.chat - 0.05, t1 = A(7) - 0.1; if (t < t0 || t > t1 + 0.35) return;
    const k = popIn(t, t0, 0.4), out = t > t1 ? 1 - clamp((t - t1) / 0.35) : 1, pw = W * 0.6, ph = pw * P.phone_frame.height / P.phone_frame.width;
    const cx = W * 0.5, cy = H * 0.43 + (1 - out) * H * 0.3, sc = pw / P.phone_frame.width;
    ctx.save(); ctx.globalAlpha = out; ctx.translate(cx, cy); ctx.scale(k, k); ctx.rotate(-0.04 + Math.sin(t * 0.8) * 0.01);
    const sx0 = -pw / 2 + PHONE[0] * sc, sy0 = -ph / 2 + PHONE[1] * sc, sw = (PHONE[2] - PHONE[0]) * sc, sh = (PHONE[3] - PHONE[1]) * sc;
    ctx.save(); ctx.beginPath(); ctx.roundRect(sx0, sy0, sw, sh, sw * 0.09); ctx.clip();
    ctx.fillStyle = '#ece5dd'; ctx.fillRect(sx0, sy0, sw, sh);
    const fs = sw * 0.052, hh = sh * 0.11;
    // messages (system pills), scrolling up as members get added
    const msgs = [{ t: T.chat + 0.1, txt: 'Chad created group "Africa"' }];
    const tA = T.adds, tB = T.admin - 0.3;
    ADD.forEach((c, i) => msgs.push({ t: lerp(tA, tB, i / (ADD.length - 1)), txt: `Chad added ${NAMES[c]}`, c }));
    msgs.push({ t: T.admin, txt: 'Chad is now an admin', admin: true });
    const shown = msgs.filter((m) => t >= m.t), lineH = fs * 1.9, bottom = sy0 + sh - fs * 1.4 - (t >= eg.t0 ? fs * 4.2 : 0);
    ctx.font = `600 ${fs}px Roboto`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    shown.slice(-14).reverse().forEach((m, i) => { const y = bottom - i * lineH - lineH / 2, a2 = clamp((t - m.t) / 0.12); if (y < sy0 + hh) return;
      const tw = ctx.measureText(m.txt).width; ctx.globalAlpha = out * a2;
      ctx.fillStyle = m.admin ? '#ffe28a' : '#e1f3fb'; ctx.beginPath(); ctx.roundRect(sx0 + sw / 2 - tw / 2 - fs * 0.6, y - fs * 0.75, tw + fs * 1.2, fs * 1.5, fs * 0.5); ctx.fill();
      ctx.fillStyle = '#3b4a54'; ctx.fillText(m.txt, sx0 + sw / 2, y + fs * 0.03); });
    ctx.globalAlpha = out;
    if (t >= eg.t0) {   // Egypt's message
      const a2 = popIn(t, eg.t0, 0.25), by = sy0 + sh - fs * 4.6;
      ctx.save(); ctx.translate(sx0 + fs * 0.6, by); ctx.scale(a2, a2);
      ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.roundRect(fs * 2.2, 0, sw * 0.66, fs * 3.2, fs * 0.6); ctx.fill();
      ctx.drawImage(IMG.EGY, 0, fs * 0.2, fs * 1.8, fs * 1.2);
      ctx.textAlign = 'left'; ctx.fillStyle = '#d4443b'; ctx.font = `700 ${fs * 0.9}px Roboto`; ctx.fillText('Egypt', fs * 2.8, fs * 0.85);
      ctx.fillStyle = '#111'; ctx.font = `500 ${fs * 1.05}px Roboto`; ctx.fillText('Who added me?', fs * 2.8, fs * 2.2); ctx.restore();
    }
    // header
    ctx.fillStyle = '#075e54'; ctx.fillRect(sx0, sy0, sw, hh);
    ctx.save(); ctx.beginPath(); ctx.arc(sx0 + fs * 2.1, sy0 + hh * 0.58, hh * 0.3, 0, Math.PI * 2); ctx.clip(); ctx.drawImage(IMG.TCD, sx0 + fs * 2.1 - hh * 0.45, sy0 + hh * 0.28, hh * 0.9, hh * 0.6); ctx.restore();
    ctx.textAlign = 'left'; ctx.fillStyle = '#fff'; ctx.font = `700 ${fs * 1.15}px Roboto`; ctx.fillText('Africa', sx0 + fs * 3.6, sy0 + hh * 0.48);
    const nMem = 1 + ADD.filter((c, i) => t >= lerp(tA, tB, i / (ADD.length - 1))).length;
    ctx.font = `500 ${fs * 0.8}px Roboto`; ctx.fillStyle = '#cfe9e4'; ctx.fillText(`${nMem} members` + (t >= T.admin ? ' · admin: Chad' : ''), sx0 + fs * 3.6, sy0 + hh * 0.78);
    ctx.restore();
    ctx.drawImage(P.phone_frame, -pw / 2, -ph / 2, pw, ph);
    ctx.restore();
  }
  function spinner(ctx, x, y, r, t, a) {
    ctx.save(); ctx.globalAlpha = a; ctx.translate(x, y);
    ctx.fillStyle = 'rgba(15,20,30,0.7)'; ctx.beginPath(); ctx.roundRect(-r * 2.4, -r * 1.9, r * 4.8, r * 4.4, r * 0.6); ctx.fill();
    for (let i = 0; i < 12; i++) { const ang = (i / 12) * Math.PI * 2, act = ((Math.floor(t * 12) - i) % 12 + 12) % 12;
      ctx.strokeStyle = `rgba(255,255,255,${(1 - act / 12).toFixed(3)})`; ctx.lineWidth = r * 0.22; ctx.lineCap = 'round';
      ctx.beginPath(); ctx.moveTo(Math.cos(ang) * r * 0.55, Math.sin(ang) * r * 0.55 - r * 0.25); ctx.lineTo(Math.cos(ang) * r, Math.sin(ang) * r - r * 0.25); ctx.stroke(); }
    ctx.font = `700 ${r * 0.62}px Roboto`; ctx.textAlign = 'center'; ctx.fillStyle = '#fff'; ctx.fillText('Loading' + '.'.repeat(1 + Math.floor(t * 3) % 3), 0, r * 1.75);
    ctx.restore();
  }

  // ---------------- SFX ----------------
  const sfx = [{ t: 0.6, s: 'pop_soft', g: -17 }];
  for (const tt of [T.whales, T.pajama, T.cube, T.iron, T.togo2, T.chat, T.wait]) sfx.push({ t: tt, s: 'pop_soft', g: -12 });
  for (const tt of [E(0) + 0.05, A(1), A(2), A(3), A(4), A(5), A(7)]) sfx.push({ t: tt, s: 'whoosh_soft', g: -10 });
  sfx.push({ t: T.whales + 0.3, s: 'splash', g: -12 }, { t: T.swims + 0.6, s: 'splash', g: -16 }, { t: T.florida + 0.2, s: 'land', g: -12 }, { t: T.delivered, s: 'whoosh_light', g: -13 }, { t: T.admin, s: 'sparkle', g: -12 });

  // Cuba cube path
  const CUBA0 = [-79.3, 21.9], CUBA1 = [-81.4, 27.6];
  const WHALES = [[-4.1, 52.5, 0], [-3.4, 51.9, 1.7], [-3.9, 53.0, 3.1]];
  return {
    duration: END, camera: cam, sfx, T,
    update(t, st) {
      st.params.baseBorder = 0.45;
      const flagIn = (c, t0, a = 1) => { if (t < t0) return; st.flagFill(c, fl(c), LOOK.alpha * a * smooth(clamp((t - t0) / 0.35)), LOOK.wave, BB(c), LOOK.terrain); st.border(c, 1); };
      // hook: the countries about to be autocorrected
      ['WALES', 'PAN', 'CUB', 'IRN', 'TGO', 'TCD', 'KWT'].forEach((c, i) => {
        const t0 = 0.7 + i * 0.15, off = { WALES: T.whales, PAN: T.pajama, CUB: T.cube, IRN: T.iron, TGO: T.packed, TCD: 1e9, KWT: T.wait }[c];
        if (t < off) flagIn(c, t0);
      });
      // Wales becomes whales: the land turns to sea
      if (t >= T.whales) { st.fill('WALES', '#1f5f86', 0.92 * smooth(clamp((t - T.whales) / 0.4))); st.border('WALES', 0.4); }
      flagIn('ENG', 1e9);
      // Cuba becomes a cube: the island is gone
      if (t >= T.cube) { st.fill('CUB', '#1d6487', 0.95 * smooth(clamp((t - T.cube) / 0.3))); st.border('CUB', 0.3); }
      // Togo is packed: a hole
      if (t >= T.packed) { st.fill('TGO', '#2a1f16', 0.85 * smooth(clamp((t - T.packed) / 0.3))); st.border('TGO', 0.7); }
      // Persian Gulf ironed flat and shiny
      if (t > T.irons + 0.3) { st.fill('Persian Gulf', '#9fdcff', 0.45 * smooth(clamp((t - T.irons - 0.3) / 1.2))); }
      // Chad: winner glow, then every African country flashes as it is added to the chat
      if (t > T.chad - 0.1) flagIn('TCD', T.chad - 0.1);
      ADD.forEach((c, i) => { const ta = lerp(T.adds, T.admin - 0.3, i / (ADD.length - 1)); if (t > ta && t < ta + 0.5 && hasId(c)) { st.flash(c, 0.6 * (1 - (t - ta) / 0.5)); st.border(c, 1); } });
      // Kuwait greys out while it loads
      if (t >= T.wait) { st.fill('KWT', '#8a8f96', 0.75 * smooth(clamp((t - T.wait) / 0.4))); st.border('KWT', 1); }
    },
    drawWorld(t, ctx, camera) {
      // ---- Wales -> Whales
      autocorrect(ctx, camera, t, -3.6, 54.7, 'Wales', 'Whales', T.wales - 0.15, T.whales, T.swims + 0.3);
      if (t > T.whales && t < A(1) + 0.3) {
        WHALES.forEach(([lo0, la0, ph], i) => {
          const tb = T.whales + i * 0.2, u = clamp((t - tb) / 0.7);   // breach out of Wales
          const sw = clamp((t - T.swims - i * 0.15) / (A(1) - T.swims)), lo = lerp(lo0, lo0 - 7.5, CE(sw)), la = la0 - 2.0 * CE(sw) + Math.sin(sw * 3 + ph) * 0.12;
          const p = proj(camera, lo, la); if (!p[2]) return; const w = kmPx(camera, lo, la, 230) * (i === 1 ? 1.15 : 1);
          if (u < 1) {   // leap: breach pose arcs up and dives back, splash at entry
            const y = p[1] - Math.sin(u * Math.PI) * w * 0.55, rot = lerp(-0.5, 0.5, u);
            img(ctx, P.splash, p[0], p[1] + w * 0.05, w * 0.9 * (0.6 + u * 0.5), { ay: 0.8, a: Math.sin(u * Math.PI) });
            img(ctx, P.whale_breach, p[0] + (u - 0.5) * w * 0.4, y, w * 0.85, { rot, flip: true, a: clamp(u * 4) });
          } else {
            whale(ctx, p[0], p[1], w, t, ph, true);
            if (t - tb < 1.1) img(ctx, P.splash, p[0], p[1] + w * 0.05, w * 0.8, { ay: 0.8, a: 1 - clamp((t - tb - 0.7) / 0.4) });
          }
        });
      }
      // ---- Panama -> Pajama
      autocorrect(ctx, camera, t, -77.6, 11.6, 'Panama', 'Pajama', T.panama - 0.2, T.pajama, A(2) - 0.4);
      if (t > T.pajama) {
        const list = ['PAN', ...(t > T.region ? CA.slice(1) : [])];
        list.forEach((c, i) => { const t0 = c === 'PAN' ? T.pajama : T.region + i * 0.12; if (t < t0) return; const rs = rings(camera, c); if (!rs.length) return; const [x0, x1, y0, y1] = bbOf(rs);
          ctx.save(); pathOf(ctx, rs); ctx.clip(); ctx.globalAlpha = smooth(clamp((t - t0) / 0.35)); const s = Math.max(x1 - x0, y1 - y0) * 1.05;
          const ts = W * 0.12; for (let x = x0 - ts; x < x1 + ts; x += ts) for (let y = y0 - ts; y < y1 + ts; y += ts) ctx.drawImage(P.pajama_pattern, x, y, ts + 1, ts + 1);
          ctx.restore(); pathOf(ctx, rs); ctx.lineWidth = W * 0.004; ctx.strokeStyle = '#fff'; ctx.stroke(); });
        // nightcap pops onto Panama's head (follows the character)
        const p = proj(camera, -80.3, 8.4); if (p[2]) { const k = popIn(t, T.pajama + 0.1, 0.35); if (k > 0) img(ctx, P.nightcap, p[0] + W * 0.015, p[1] - W * 0.07, W * 0.13 * k, { rot: 0.25, ay: 0.7 }); }
        if (t > T.bed - 0.2) CA.forEach((c, i) => { const b = BB(c), q = proj(camera, (b[0] + b[1]) / 2, (b[2] + b[3]) / 2); if (q[2]) zzz(ctx, q[0], q[1] - W * 0.02, W * 0.045, t, T.bed - 0.2 + i * 0.1, i); });
      }
      // ---- Cuba -> Cube: rolls into Florida
      autocorrect(ctx, camera, t, -77.8, 22.9, 'Cuba', 'Cube', T.cuba - 0.15, T.cube, A(3) - 0.3);
      if (t > T.cube - 0.1 && t < A(3) + 0.4) {
        const form = smooth(clamp((t - T.cube + 0.1) / 0.35)), roll = clamp((t - T.rolls) / (T.florida + 0.25 - T.rolls)), re = roll;
        const lo = lerp(CUBA0[0], CUBA1[0], re), la = lerp(CUBA0[1], CUBA1[1], re), p = proj(camera, lo, la);
        if (p[2]) { const s = kmPx(camera, lo, la, 95) * (0.3 + 0.7 * form), nR = 4, ang = roll * nR * Math.PI / 2, hop = Math.abs(Math.sin(roll * nR * Math.PI)) * s * 0.42;
          const land = clamp((t - T.florida - 0.25) / 0.3), squash = land > 0 && land < 1 ? 1 - 0.12 * Math.sin(land * Math.PI) : 1;
          ctx.save(); ctx.translate(p[0], p[1] - hop); ctx.scale(1 / squash, squash); cube(ctx, 0, 0, s, -ang + 0.35, 0.6, IMG.CUB); ctx.restore(); }
      }
      // ---- Iran -> Iron: irons the Persian Gulf
      autocorrect(ctx, camera, t, 54.5, 33.0, 'Iran', 'Iron', T.iran - 0.15, T.iron, A(4) - 0.4);
      if (t > T.iron && t < A(4) + 0.4) {
        const k = popIn(t, T.iron + 0.05, 0.4), sweep = clamp((t - T.irons) / (A(4) - 0.3 - T.irons));
        const sweeps = [[49.5, 28.8], [55.5, 25.6], [50.2, 27.6], [54.5, 26.2], [51.8, 26.4]], f = sweep * (sweeps.length - 1), i = Math.min(sweeps.length - 2, Math.floor(f)), g = smooth(f - i);
        const start = [54.2, 31.0], pos = t < T.irons ? start : (sweep === 0 ? start : [lerp(sweeps[i][0], sweeps[i + 1][0], g), lerp(sweeps[i][1], sweeps[i + 1][1], g)]);
        const pull = clamp((t - T.irons + 0.4) / 0.4), lo = t < T.irons ? start[0] : lerp(start[0], pos[0], pull), la = t < T.irons ? start[1] : lerp(start[1], pos[1], pull);
        const p = proj(camera, lo, la);
        if (p[2]) { const w = W * 0.46 * k, dir = i % 2 === 0 ? 1 : -1, tilt = t > T.irons ? dir * 0.06 : -0.1;
          // pressed sheen trail on the gulf
          if (t > T.irons) { ctx.save(); ctx.globalAlpha = 0.35; ctx.strokeStyle = '#ffffff'; ctx.lineWidth = w * 0.16; ctx.lineCap = 'round'; ctx.beginPath();
            const pts = []; for (let s2 = 0; s2 <= f; s2 += 0.1) { const j = Math.min(sweeps.length - 2, Math.floor(s2)), gg = smooth(s2 - j), q = proj(camera, lerp(sweeps[j][0], sweeps[j + 1][0], gg), lerp(sweeps[j][1], sweeps[j + 1][1], gg)); if (q[2]) pts.push(q); }
            pts.forEach((q, n) => (n ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]))); ctx.stroke(); ctx.restore(); }
          steam(ctx, p[0] - dir * w * 0.3, p[1] - w * 0.05, w * 0.35, t, T.irons, A(4) - 0.3);
          img(ctx, P.clothes_iron, p[0], p[1], w, { ay: 0.85, flip: dir < 0, rot: tilt, shadow: true }); }
      }
      // ---- Togo -> To Go: packed into a takeaway box, delivered to Nigeria
      autocorrect(ctx, camera, t, 0.9, 10.6, 'Togo', 'To Go', T.togo - 0.15, T.togo2, T.packed + 0.6);
      if (t > T.togo2 && t < A(5) + 0.4) {
        const home = [1.0, 8.4], box = proj(camera, home[0], home[1] - 0.6);
        // the country lifts and drops into the open box
        const rs = rings(camera, 'TGO'), pk = clamp((t - T.packed) / 0.55);
        if (rs.length && pk < 1) { const [x0, x1, y0, y1] = bbOf(rs), cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, sc = lerp(1, 0.15, smooth(pk)), lift = Math.sin(pk * Math.PI) * W * 0.08 + popIn(t, T.togo2, 0.25) * W * 0.02;
          ctx.save(); ctx.translate(lerp(cx, box[0], smooth(pk)), lerp(cy, box[1] - W * 0.08, smooth(pk)) - lift); ctx.scale(sc, sc); ctx.rotate(pk * 0.6); ctx.translate(-cx, -cy);
          ctx.save(); pathOf(ctx, rs); ctx.shadowColor = 'rgba(0,0,0,0.5)'; ctx.shadowBlur = W * 0.03; ctx.fillStyle = '#3f3124'; ctx.fill(); ctx.restore();
          ctx.save(); pathOf(ctx, rs); ctx.clip(); ctx.drawImage(IMG.TGO, x0, y0, x1 - x0, y1 - y0); ctx.restore(); pathOf(ctx, rs); ctx.lineWidth = W * 0.005 / sc; ctx.strokeStyle = '#fff'; ctx.stroke(); ctx.restore(); }
        // box: open -> closes (squash) -> rides the scooter to Nigeria
        const tClose = T.packed + 0.6, drive = clamp((t - T.delivered + 0.3) / (T.nigeria + 0.5 - T.delivered + 0.3));
        const sStart = [-2.5, 8.0], sStop = [7.6, 8.6], arrive = proj(camera, lerp(home[0], sStop[0], CE(drive)), lerp(home[1] - 0.6, sStop[1] - 0.6, CE(drive)));
        const bw = W * 0.2, open = t < tClose, sq = t > tClose && t < tClose + 0.25 ? 1 - 0.15 * Math.sin((t - tClose) / 0.25 * Math.PI) : 1;
        // scooter rolls in from the west, picks up the box, rides east
        const come = clamp((t - (T.delivered - 0.9)) / 0.6), sp = drive > 0 ? arrive : proj(camera, lerp(sStart[0], home[0] - 0.2, CE(come)), lerp(sStart[1], home[1] - 0.7, CE(come)));
        if (t > T.delivered - 0.9 && sp[2]) { const sw = W * 0.42, sh2 = sw * P.scooter_body.height / P.scooter_body.width, v = drive > 0 && drive < 1 ? 1 : (come > 0 && come < 1 ? 1 : 0), bob = Math.sin(t * 30) * sw * 0.004 * v;
          const wheelR = sw * 0.13, spin = t * 18 * (v ? 1 : 0.05);
          ctx.save(); ctx.translate(sp[0] + sw * 0.05, sp[1] + bob);
          for (const wx of [-0.27, 0.35]) img(ctx, P.scooter_wheel, wx * sw, sh2 * 0.4, wheelR * 2, { rot: spin, shadow: true });
          img(ctx, P.scooter_body, 0, 0, sw, { shadow: true });
          if (drive > 0 && v) for (let i = 0; i < 6; i++) { const u = ((t * 2.5 + i / 6) % 1); ctx.fillStyle = `rgba(200,190,170,${(0.4 * (1 - u)).toFixed(3)})`; ctx.beginPath(); ctx.arc(-sw * (0.5 + u * 0.4), sh2 * 0.45 - u * sw * 0.05, sw * (0.03 + u * 0.06), 0, Math.PI * 2); ctx.fill(); }
          ctx.restore(); }
        const hand = smooth(clamp((t - (T.delivered - 0.35)) / 0.35)), swb = W * 0.42, shb = swb * P.scooter_body.height / P.scooter_body.width;
        const rx = sp[0] + swb * 0.05 - swb * 0.33, ry = sp[1] - shb * 0.28 + Math.sin(t * 30) * swb * 0.004 * (drive > 0 && drive < 1 ? 1 : 0);
        const bx = lerp(box[0], rx, hand), by = lerp(box[1], ry, hand) - Math.sin(hand * Math.PI) * W * 0.06;
        if (box[2]) img(ctx, open ? P.takeaway_box_open : P.takeaway_box_closed, bx, by, lerp(bw, bw * 0.55, hand) * popIn(t, T.togo2 + 0.1, 0.35), { ay: 0.95, sy: sq, shadow: true });
        // drop-off at Nigeria
        if (t > T.nigeria + 0.5) { const q = proj(camera, sStop[0] + 0.4, sStop[1] - 0.2); }
      }
      // ---- Chad winner + Chat
      autocorrect(ctx, camera, t, 18.7, 17.8, 'Chad', 'Chat', T.chad - 0.1, T.chat, T.adds + 0.3);
      if (t > T.chad - 0.1 && t < T.chat + 0.6) drawPulse(ctx, camera, 18.7, 15.4, t, T.chad - 0.1, { r1: 0.12, rings: 3 });
      // ---- Kuwait -> Wait
      autocorrect(ctx, camera, t, 47.6, 30.45, 'Kuwait', 'Wait', T.kuwait - 0.1, T.wait, END + 1);
      for (const c of chars) c.draw(ctx, t, camera);
      if (t > T.wait + 0.3) { const p = proj(camera, 47.7, 29.2); if (p[2]) spinner(ctx, p[0], p[1] + W * 0.06, W * 0.055, t, clamp((t - T.wait - 0.3) / 0.3)); }
      if (t > T.wait + 0.6) { const p = proj(camera, 47.95, 29.95); if (p[2]) {   // Kuwait's typing bubble
        const x = p[0] + W * 0.11, y = p[1] - W * 0.11, s = W * 0.05; ctx.save(); ctx.globalAlpha = clamp((t - T.wait - 0.6) / 0.2);
        ctx.fillStyle = '#fff'; ctx.shadowColor = 'rgba(0,0,0,0.4)'; ctx.shadowBlur = s * 0.4; ctx.beginPath(); ctx.roundRect(x - s * 1.2, y - s * 0.55, s * 2.4, s * 1.1, s * 0.55); ctx.fill(); ctx.shadowColor = 'transparent';
        for (let i = 0; i < 3; i++) { ctx.fillStyle = '#555'; ctx.beginPath(); ctx.arc(x + (i - 1) * s * 0.65, y - Math.max(0, Math.sin(t * 9 - i * 0.9)) * s * 0.18, s * 0.17, 0, Math.PI * 2); ctx.fill(); }
        ctx.restore(); } }
    },
    drawHud(t, ctx) {
      // hook title: typed with a caret, then autocorrected
      if (t < E(0) + 0.3) { const a = clamp((t - 0.4) / 0.2) * (t > E(0) ? 1 - clamp((t - E(0)) / 0.3) : 1), fs = W * 0.085, txt = t < 2.2 ? 'AUTOCORECT'.slice(0, Math.ceil(clamp((t - 0.4) / 1.4) * 10)) : 'AUTOCORRECT';
        ctx.save(); ctx.globalAlpha = a; ctx.translate(W / 2, H * 0.19); ctx.rotate(-0.05); ctx.font = `${fs}px Archivo`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
        ctx.lineWidth = fs * 0.18; ctx.strokeStyle = '#000'; ctx.strokeText(txt, 0, 0); ctx.fillStyle = t < 2.2 ? '#ffffff' : '#ffe14a'; ctx.fillText(txt, 0, 0);
        if (t < 2.2) { const tw = ctx.measureText(txt).width; ctx.strokeStyle = '#ff3b30'; ctx.lineWidth = fs * 0.06; ctx.beginPath(); for (let x = -tw / 2; x < tw / 2; x += fs * 0.2) ctx.lineTo(x, fs * 0.55 + Math.sin(x / fs * 15) * fs * 0.05); ctx.stroke(); }
        ctx.restore(); }
      // Panama & co. go to bed: dusk falls over the screen
      const night = smooth(clamp((t - T.bed + 0.3) / 0.6)) * (1 - smooth(clamp((t - A(2) + 0.2) / 0.4)));
      if (night > 0) { ctx.save(); ctx.globalAlpha = 0.42 * night; ctx.fillStyle = '#0b1640'; ctx.fillRect(0, 0, W, H); ctx.restore(); }
      chatPhone(ctx, t);
      captions.draw(ctx, t, W, H);
    },
  };
}

// Strait of Hormuz short - GeoFlow style (engine/web/flow.js) on our 3D globe. Props: assets/props/hormuz (user's Gemini art).
import { makeFlow, FC, HL } from '/engine/web/flow.js';
import { CAM } from '/engine/web/camera.js';

export async function build(api) {
  const PR = '/projects/hormuz/';
  const get = async (f) => (await fetch(PR + f)).json();
  const SH = await get('shapes.json'), CAPS = await get('audio/captions.json'), WORDS = await get('audio/script_words.json');
  const IM = {};
  for (const k of ['tanker_top', 'tanker_34', 'lng_top', 'barrel', 'oil_drop', 'price_up', 'pipe', 'eye']) IM[k] = await api.image(`/assets/props/hormuz/${k}.png`);
  CAM.fovY = 30;
  const F = makeFlow(api, { shapes: SH, images: IM });
  const { clamp, lerp, eIO, back } = F, W = api.W, H = api.H, u = H / 1920;
  const wt = (w, n = 1) => { let c = 0; for (const x of WORDS) if (x.w.replace(/[^\w.,']/g, '').startsWith(w) && ++c === n) return x.t0; throw new Error('word ' + w); };
  const T = {
    k33: wt('33'), strait: wt('Strait'), iran: wt('Iran'), oman: wt('Oman'), m20: wt('20'), fifth: wt('fifth'),
    saudi: wt('Saudi'), iraq: wt('Iraq'), kuwait: wt('Kuwait'), uae: wt('UAE'), qatar: wt('Qatar'), all: wt('all', 2), gap: wt('narrow'),
    tighter: wt('tighter'), lanes: wt('lanes'), k3: wt('3', 2), giant: wt('Giant'), iran2: wt('Iran', 2), close: wt('close'),
    ifh: wt('If'), explode: wt('explode'), why: wt('why'), pipelines: wt('pipelines'), uae2: wt('UAE', 2), small: wt('small'),
    so: wt('So'), world: wt('whole'), everyone: wt('everyone'), watching: wt('watching'),
  };
  const END = WORDS[WORDS.length - 1].t1 + 0.9;

  // ---------- camera: continuous, never static ----------
  const D = (z, r = 0, pan) => ({ zoom: z, roll: r, pan });
  const S0 = [56.32, 26.6];   // strait centre
  const track = api.camera([
    { t: 0, lon: 55.2, lat: 26.3, span: 1400, tilt: 14, roll: -4, drift: D(2.5, 0.6) },
    { from: 0.4, t: 2.8, lon: S0[0], lat: S0[1], span: 230, tilt: 30, roll: -8, ease: 'dive', drift: D(1.5, 0.4) },
    { from: 4.6, t: 6.0, lon: 56.35, lat: 26.65, span: 170, tilt: 34, roll: -4, ease: 'soft', drift: D(1.2, 0.3) },
    { from: 6.6, t: 7.8, lon: 56.4, lat: 26.7, span: 280, tilt: 26, roll: 3, ease: 'ref', drift: D(1.4, -0.3) },
    { from: 9.4, t: 10.9, lon: 53.6, lat: 26.4, span: 1200, tilt: 16, roll: -3, ease: 'ref', drift: D(1.2, 0.2) },
    { from: 13.3, t: 14.4, lon: 53, lat: 26, span: 3800, tilt: 0, roll: 2, ease: 'dive', drift: D(1.0, 0.2) },
    { from: 15.9, t: 17.0, lon: 51.0, lat: 26.8, span: 2050, tilt: 16, roll: 5, ease: 'dive', drift: D(1.0, -0.3) },
    { from: 21.6, t: 22.6, lon: S0[0], lat: 26.55, span: 320, tilt: 26, roll: -6, ease: 'dive', drift: D(1.5, 0.3) },
    { from: 23.6, t: 25.2, lon: 56.5, lat: 26.3, span: 135, tilt: 40, roll: 35, ease: 'ref', drift: D(1.0, -0.4, [-0.01, 0.006]) },
    { from: 32.9, t: 34.1, lon: 56.4, lat: 26.75, span: 175, tilt: 32, roll: -10, ease: 'ref', drift: D(1.2, 0.5) },
    { from: 37.4, t: 38.3, lon: 54.5, lat: 26, span: 3900, tilt: 0, roll: 0, ease: 'out', drift: D(0.8, 0.2) },
    { from: 38.9, t: 40.4, lon: 47.5, lat: 24.6, span: 2300, tilt: 20, roll: -4, ease: 'ref', drift: D(1.2, 0.3) },
    { from: 45.8, t: 47.4, lon: 58.5, lat: 27.5, span: 4100, tilt: 0, roll: 0, ease: 'ref', drift: D(1.0, 0.3) },
  ]);
  const camera = F.shake(track, [{ t: T.explode - 0.05, dur: 0.8, amp: 0.05, roll: 2.5 }]);

  // ---------- geometry ----------
  const LANE = [[57.0, 25.6], [56.72, 26.02], [56.53, 26.32], [56.38, 26.5], [56.15, 26.58], [55.8, 26.55], [55.4, 26.42]];   // TSS centre line (approx.)
  const IN = F.offsetPath(LANE, -3.2), OUT = F.offsetPath(LANE, 3.2);   // westbound (inbound) on the north/east side, outbound south/west (keep right)
  const ROUTE = [[58.4, 24.6], [57.3, 25.6], [56.8, 26.2], [56.45, 26.58], [56.0, 26.68], [55.0, 26.6], [53.5, 26.9], [52.0, 27.3], [50.6, 27.9], [49.6, 28.8]];
  const PIPE_EW = [[49.67, 25.94], [47.6, 25.4], [45.5, 24.9], [43.2, 24.55], [40.6, 24.3], [38.06, 24.09]];
  const PIPE_HF = [[53.7, 23.83], [54.6, 24.1], [55.5, 24.55], [56.05, 24.95], [56.33, 25.13]];
  const TERM = { SAU: [50.16, 26.64], IRQ: [48.8, 29.7], KWT: [48.2, 29.0], ARE: [52.7, 24.2], QAT: [51.55, 25.93] };
  const viaGulf = (a) => [a, [lerp(a[0], 54.8, 0.5), lerp(a[1], 26.6, 0.5) + 0.25], [55.6, 26.55], [56.35, 26.62]];
  const DEST = [['Europe', [10, 50]], ['India', [78, 22]], ['China & Japan', [118, 34]]];
  const arc = (a, b, n = 40, lift = 0.07) => F.gcPts(a, b, n).map((p, i) => [p[0], p[1] + Math.sin(Math.PI * i / n) * lift * Math.hypot(b[0] - a[0], b[1] - a[1])]);

  // ---------- colours (vivid highlights) ----------
  const COLS = {
    IRN: ['rgba(60,235,120,0.95)', 'rgba(20,170,80,0.45)'], OMN: ['rgba(255,70,80,0.95)', 'rgba(210,30,50,0.45)'],
    SAU: ['rgba(255,170,40,0.95)', 'rgba(240,120,10,0.4)'], IRQ: ['rgba(190,110,255,0.95)', 'rgba(140,60,230,0.4)'],
    KWT: ['rgba(60,230,255,0.95)', 'rgba(20,170,240,0.4)'], ARE: ['rgba(255,90,200,0.95)', 'rgba(230,40,160,0.4)'],
    QAT: ['rgba(255,235,60,0.95)', 'rgba(250,200,0,0.45)'],
  };
  const GLOW = { IRN: '#2bd96a', OMN: '#ff3a4a', SAU: '#ff9a1a', IRQ: '#b06bff', KWT: '#22d3ff', ARE: '#ff4fc3', QAT: '#ffe03a' };

  const caps = F.captions(CAPS);

  function drawWorld(t, ctx, cam) {
    const place = (text, ll, t0, t1, color, size = 0.03) => {
      if (t < t0 || t > t1 + 0.3) return; const p = api.project(cam, ll[0], ll[1]); if (!p[2]) return;
      const k = clamp((t - t0) / 0.45), n = Math.ceil(text.length * k), fade = 1 - clamp((t - t1) / 0.3);
      F.pencilText(ctx, text.slice(0, n), p[0], p[1], Math.round(size * H), color, { alpha: fade });
    };
    // ---- 1-3. the strait, Iran and Oman ----
    F.tint(ctx, cam, t, { key: 'IRN', t0: T.iran - 0.1, t1: 9.6, colors: COLS.IRN, alpha: 0.62, dir: [0, -1] });
    F.border(ctx, cam, t, { key: 'IRN', t0: T.strait - 0.1, t1: 9.6, run: 1.8, glow: FC.glowBlue });
    F.tint(ctx, cam, t, { key: 'OMN', t0: T.oman - 0.1, t1: 9.6, colors: COLS.OMN, alpha: 0.65, dir: [0, 1] });
    F.border(ctx, cam, t, { key: 'OMN', t0: T.strait, t1: 9.6, run: 1.6, glow: FC.glowBlue });
    F.line(ctx, cam, t, { a: [56.5, 26.5], b: [56.37, 26.83], t0: T.k33 + 0.5, t1: 6.4, dur: 0.6, arrows: 2, width: 1.1, label: '33 km', sub: '21 miles', side: 1, labelSize: 0.042, subColor: HL.yellow });
    place('Iran', [56.75, 27.02], T.iran, 9.6, HL.yellow, 0.036);
    place('Oman', [56.2, 26.12], T.oman, 9.6, HL.cyan, 0.036);
    // ---- 4. 20 million barrels: a line of tankers through the strait ----
    F.ships(ctx, cam, t, { imgs: ['tanker_top', 'tanker_top', 'lng_top'], path: ROUTE, t0: T.m20 - 0.6, t1: 15.8, n: 12, speed: 55, km: 34, minPx: 64 });
    // ---- 6. the Gulf exporters light up, routes to the strait ----
    [['SAU', T.saudi, 'Saudi Arabia', [45.5, 23.8]], ['IRQ', T.iraq, 'Iraq', [43.8, 32.6]], ['KWT', T.kuwait, 'Kuwait', [47.6, 29.45]],
      ['ARE', T.uae, 'UAE', [54.3, 23.4]], ['QAT', T.qatar, 'Qatar', [51.2, 25.3]]].forEach(([k, t0, name, ll]) => {
      F.tint(ctx, cam, t, { key: k, t0: t0 - 0.1, t1: 23.4, colors: COLS[k], alpha: 0.66, dir: [0, -1] });
      F.border(ctx, cam, t, { key: k, t0: t0 - 0.15, t1: 23.4, run: 1.1, heads: 2, glow: GLOW[k] });
      place(name, ll, t0 + 0.05, 23.4, HL.yellow, 0.03);
      F.line(ctx, cam, t, { path: viaGulf(TERM[k]), t0: T.all - 0.1 + Object.keys(TERM).indexOf(k) * 0.12, t1: 23.4, dur: 1.0, dash: [14, 10], glow: GLOW[k], width: 0.8, arrows: 1 });
    });
    F.handCircle(ctx, cam, t, { color: HL.yellow, lon: 56.35, lat: 26.62, rx: 70, ry: 55, t0: T.gap - 0.1, t1: 23.5, dur: 0.5 });
    // ---- 8-9. the shipping lanes, tankers nose to tail ----
    F.lane(ctx, cam, t, { path: IN, km: 3, color: '#22e36b', alpha: 0.5, t0: T.lanes - 0.15, t1: 37.3, flow: 2.2 });
    F.lane(ctx, cam, t, { path: OUT, dir: -1, km: 3, color: '#ff3b4f', alpha: 0.5, t0: T.lanes + 0.15, t1: 37.3, flow: 2.2 });
    F.line(ctx, cam, t, { path: [F.offsetPath(LANE, 1.7)[3], F.offsetPath(LANE, 4.7)[3]], t0: T.k3 - 0.2, t1: 29.2, dur: 0.4, arrows: 2, width: 0.9, label: '3 km', side: -1, labelSize: 0.04 });
    place('Inbound', F.offsetPath(LANE, -11)[1], T.lanes + 0.2, 29.2, HL.lime, 0.03);
    place('Outbound', F.offsetPath(LANE, 12)[2], T.lanes + 0.45, 29.2, HL.pink, 0.03);
    F.ships(ctx, cam, t, { imgs: ['tanker_top', 'lng_top', 'tanker_top'], path: IN, t0: T.giant - 0.5, t1: 37.3, n: 8, speed: 3.2, km: 5.5, minPx: 70, gapKm: 13, phase: 6 });
    F.ships(ctx, cam, t, { imgs: ['tanker_top', 'tanker_top', 'lng_top'], path: [...OUT].reverse(), t0: T.giant - 0.3, t1: 37.3, n: 8, speed: 3.2, km: 5.5, minPx: 70, gapKm: 13, phase: 2 });
    // ---- 10. Iran threatens to close it ----
    F.border(ctx, cam, t, { key: 'IRN', t0: T.iran2 - 0.1, t1: 37.3, run: 0.9, heads: 3, glow: FC.glowRed, settle: false });
    F.tint(ctx, cam, t, { key: 'IRN', t0: T.iran2, t1: 37.3, colors: ['rgba(255,40,60,0.9)', 'rgba(200,0,30,0.35)'], alpha: 0.42, dir: [0, -1] });
    F.line(ctx, cam, t, { path: [[56.35, 26.36], [56.37, 26.6], [56.36, 26.86]], t0: T.close - 0.1, t1: 37.3, dur: 0.45, color: '#ff2d3d', glow: '#ff2d3d', width: 2.4 });
    // ---- 12. pipelines around the strait ----
    F.line(ctx, cam, t, { path: PIPE_EW, t0: T.pipelines - 0.2, t1: 45.9, dur: 1.2, color: '#ffd23a', glow: '#ff9d00', width: 1.2, arrows: 1 });
    F.line(ctx, cam, t, { path: PIPE_HF, t0: T.uae2 + 0.2, t1: 45.9, dur: 0.8, color: '#ffd23a', glow: '#ff9d00', width: 1.2, arrows: 1 });
    F.tint(ctx, cam, t, { key: 'SAU', t0: T.why, t1: 45.9, colors: COLS.SAU, alpha: 0.35, dir: [0, -1] });
    F.tint(ctx, cam, t, { key: 'ARE', t0: T.uae2 - 0.1, t1: 45.9, colors: COLS.ARE, alpha: 0.45, dir: [0, -1] });
    F.prop(ctx, cam, t, { img: 'pipe', lon: 38.3, lat: 24.1, t0: T.pipelines + 0.9, t1: 45.9, h: 0.075 });
    F.prop(ctx, cam, t, { img: 'pipe', lon: 56.3, lat: 25.15, t0: T.uae2 + 0.9, t1: 45.9, h: 0.06 });
    place('Yanbu', [38.2, 23.0], T.pipelines + 1.1, 45.9, HL.yellow, 0.028);
    place('Fujairah', [57.4, 24.7], T.uae2 + 1.0, 45.9, HL.yellow, 0.028);
    place('Red Sea', [37.0, 21.8], T.pipelines + 1.3, 45.9, HL.cyan, 0.026);
    // ---- 14-15. the whole world depends on it ----
    DEST.forEach(([name, ll], i) => {   // routes leave the frame toward each buyer; eye + name ride the route ~1,000 km out
      const path = arc([56.35, 26.6], ll), L = F.pathLen(path), q = F.pathAt(path, L, Math.min(L[L.length - 1] * 0.9, 1050)).ll;
      F.line(ctx, cam, t, { path, t0: T.world + i * 0.2, t1: 99, dur: 0.9, color: '#ffe36a', glow: '#ffb000', width: 0.9, arrows: 1 });
      place('→ ' + name, [q[0], q[1] - 2.2], T.world + 0.6 + i * 0.2, 99, HL.yellow, 0.032);
      F.prop(ctx, cam, t, { img: 'eye', lon: q[0], lat: q[1] + 0.8, t0: T.everyone + i * 0.12, t1: 99, h: 0.06 });
    });

    // ---- fly-in words / stats (on top) ----
    F.flyWord(ctx, cam, t, { text: '33 km', lon: S0[0], lat: S0[1], dy: -0.1, t0: T.k33 - 0.05, t1: T.k33 + 1.9, glow: FC.glowRed, size: 0.09, rz: -4, family: 'Poppins', font: '800' });
    F.typeWord(ctx, cam, t, { text: 'Strait of Hormuz', lon: 56.38, lat: 26.62, dy: -0.12, t0: T.strait - 0.05, t1: T.iran - 0.3, glow: FC.glowCyan, size: 0.05, rz: -6, halo: 'rgba(30,200,255,0.45)' });
    F.stat(ctx, cam, t, { lon: 53.2, lat: 29.6, t0: T.m20 - 0.1, t1: T.fifth - 0.4, from: 0, to: 20000000, dur: 1.4, colors: FC.orange, glow: '#ff8a00', size: 0.055, sub: 'barrels of oil every day', subColor: HL.yellow });
    F.typeWord(ctx, cam, t, { text: 'ONE GAP', lon: 56.35, lat: 26.62, dy: -0.15, t0: T.gap + 0.1, t1: T.tighter - 0.3, glow: FC.glowRed, size: 0.06, rz: -5, halo: 'rgba(255,40,60,0.5)' });
    F.flyWord(ctx, cam, t, { text: 'CLOSED?', lon: 56.31, lat: 26.62, dy: -0.12, t0: T.close - 0.05, t1: T.ifh + 0.4, glow: FC.glowRed, size: 0.085, rz: -5 });
    F.flyWord(ctx, cam, t, { text: 'EXPLODE', lon: 54.5, lat: 26, dy: 0.12, t0: T.explode - 0.05, t1: 38.85, glow: FC.glowRed, size: 0.09, rz: -4, family: 'Poppins', font: '900' });
    F.flyWord(ctx, cam, t, { text: 'PIPELINES', lon: 46, lat: 26.5, dy: -0.06, t0: T.pipelines - 0.05, t1: T.small - 0.5, glow: '#ff9d00', fill: '#fff3b0', size: 0.07, rz: -4 });
    F.flyWord(ctx, cam, t, { text: 'WATCHING', lon: 58.5, lat: 27.5, dy: 0.2, t0: T.watching - 0.1, t1: 99, glow: FC.glowRed, size: 0.085, rz: -4 });
  }

  // ---------- HUD: one-fifth drops, price chart, pipeline bars, red flash ----------
  function drawHud(t, ctx) {
    const pop = (t0) => back((t - t0) / 0.3, 2.2);
    // "one fifth": 20% + five oil drops, one lit
    if (t > T.fifth - 0.15 && t < T.saudi - 0.2) {
      const out = clamp((t - (T.saudi - 0.5)) / 0.3), k = pop(T.fifth - 0.15) * (1 - out);
      ctx.save(); ctx.globalAlpha = 1 - out; ctx.translate(W / 2, H * 0.36); ctx.scale(k, k);
      const spr = F.textSprite('20%', { font: '800', family: 'Poppins', size: Math.round(0.11 * H), fill: FC.orange, glow: '#ff8a00' });
      ctx.drawImage(spr.gc, -spr.w / 2, -spr.h / 2); ctx.drawImage(spr.tc, -spr.w / 2, -spr.h / 2);
      F.mainText(ctx, "of all the world's oil", W / 2, H * 0.36 + 0.075 * H, Math.round(0.028 * H), HL.yellow, { alpha: 1 - out });
      ctx.restore();
      const dh = 0.075 * H, dw = dh * IM.oil_drop.width / IM.oil_drop.height;
      for (let i = 0; i < 5; i++) {
        const kk = back((t - T.fifth - 0.1 - i * 0.08) / 0.25) * (1 - out); if (kk <= 0) continue;
        ctx.save(); ctx.translate(W / 2 + (i - 2) * dw * 1.45, H * 0.52); ctx.scale(kk, kk); ctx.globalAlpha = (i === 2 ? 1 : 0.45) * (1 - out);
        if (i === 2) { ctx.shadowColor = '#ffb000'; ctx.shadowBlur = 30 * u; }
        ctx.drawImage(IM.oil_drop, -dw / 2, -dh / 2, dw, dh); ctx.restore();
      }
    }
    // explode: red flash + price chart prop
    if (t > T.explode - 0.4 && t < 39.2) {
      const a = clamp((t - (T.explode - 0.2)) / 0.15) * (1 - clamp((t - 38.6) / 0.5));
      const g = ctx.createRadialGradient(W / 2, H / 2, H * 0.1, W / 2, H / 2, H * 0.75); g.addColorStop(0, 'rgba(255,40,40,0)'); g.addColorStop(1, 'rgba(255,20,30,0.55)');
      ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = g; ctx.fillRect(0, 0, W, H); ctx.restore();
      const k = pop(T.explode - 0.35) * (1 - clamp((t - 38.9) / 0.3)), ph = 0.24 * H, pw = ph * IM.price_up.width / IM.price_up.height;
      ctx.save(); ctx.translate(W / 2, H * 0.36 + (1 - clamp((t - T.explode + 0.35) / 0.4)) * H * 0.1); ctx.scale(k, k); ctx.shadowColor = 'rgba(0,0,0,0.4)'; ctx.shadowBlur = 20 * u;
      ctx.drawImage(IM.price_up, -pw / 2, -ph / 2, pw, ph); ctx.restore();
    }
    // small part: bar chart strait vs pipelines (spare capacity, EIA)
    if (t > T.small - 0.5 && t < T.so - 0.1) {
      const out = clamp((t - (T.so - 0.45)) / 0.35), x0 = W * 0.2, y0 = H * 0.27, bw = W * 0.6, bh = H * 0.05;
      const g1 = eIO((t - T.small + 0.4) / 0.7), g2 = eIO((t - T.small - 0.1) / 0.5);
      ctx.save(); ctx.globalAlpha = 1 - out;
      const bar = (y, frac, k, col, glow) => { ctx.save(); ctx.shadowColor = glow; ctx.shadowBlur = 22 * u; ctx.fillStyle = col; ctx.beginPath(); ctx.roundRect(x0, y, Math.max(6 * u, bw * frac * k), bh, bh * 0.3); ctx.fill(); ctx.restore(); };
      bar(y0, 1, g1, '#ff9a1a', '#ff7a00'); bar(y0 + bh * 2.4, 2.6 / 20, g2, '#ffd23a', '#ffb000');
      F.mainText(ctx, 'Strait of Hormuz  ·  20 M barrels/day', W / 2, y0 - bh * 0.55, Math.round(0.024 * H), HL.yellow, { alpha: 1 - out, weight: 800 });
      F.mainText(ctx, 'Pipelines  ·  ~2.6 M spare', W / 2, y0 + bh * 1.85, Math.round(0.024 * H), HL.cyan, { alpha: (1 - out) * clamp((t - T.small) / 0.3), weight: 800 });
      const bp = back((t - T.small - 0.5) / 0.3); if (bp > 0) { const bh2 = 0.07 * H, bw2 = bh2 * IM.barrel.width / IM.barrel.height; ctx.save(); ctx.translate(x0 + bw * 2.6 / 20 + bw2 * 0.8, y0 + bh * 2.9); ctx.scale(bp, bp); ctx.drawImage(IM.barrel, -bw2 / 2, -bh2 / 2, bw2, bh2); ctx.restore(); }
      ctx.restore();
    }
    caps.draw(ctx, t);
  }

  const C_ = (t, s, g) => ({ t, s, g });
  const sfx = [
    ...[T.k33, T.close, T.pipelines, T.watching].map((t) => C_(t - 0.08, 'whoosh_soft', -13)),
    C_(T.explode - 0.1, 'boom_soft', -10), C_(T.explode - 0.05, 'impact', -14),
    ...[T.m20, T.fifth, T.small].map((t) => C_(t - 0.15, 'pop', -14)),
    ...[T.strait, T.gap].map((t) => C_(t - 0.05, 'popslide', -16)),
    ...[T.iran, T.oman, T.saudi, T.iraq, T.kuwait, T.uae, T.qatar].map((t) => C_(t - 0.1, 'pop_soft', -17)),
    ...[T.strait - 0.1, T.iran2 - 0.1].map((t) => C_(t, 'sparkle', -19)),
    C_(T.k33 + 0.5, 'slide', -17), C_(T.lanes - 0.15, 'slide', -17), C_(T.k3 - 0.2, 'slide', -18), C_(T.close - 0.1, 'slide', -15),
    C_(T.gap - 0.1, 'tick', -16), C_(T.giant - 0.3, 'water_amb', -24),
    ...[0.5, 9.4, 13.3, 15.9, 21.6, 23.6, 38.9, 45.8].map((t) => C_(t, 'whoosh_light', -19)),
  ];
  return { duration: END, camera, sfx, T, update() {}, drawWorld, drawHud };
}

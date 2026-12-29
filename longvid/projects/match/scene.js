import { drawPerson } from '../../web/chars.js';
// reference-scale comparison: senate crowd (854x480, head radius ~60 px), overlapping rows behind an olive rail
export async function build({ W, H }) {
  const k = H / 480, R = 60, HH = R / 0.255;
  const rows = [
    [[600, 40, 'cap'], [700, 30, 'bald'], [815, 45, 'cap']],
    [[555, 110, 'cap'], [675, 130, 'bald'], [790, 125, 'cap']],
    [[515, 228, 'bald'], [630, 252, 'cap'], [745, 275, 'cap'], [850, 302, 'bald']],
  ];
  return { duration: 1, draw(ctx, t) {
    ctx.fillStyle = '#d8d4cc'; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = '#c62020'; ctx.fillRect(560 * k, 0, 40 * k, 120 * k);
    const fl = ctx.createLinearGradient(0, 380 * k, 0, H); fl.addColorStop(0, '#8e8c88'); fl.addColorStop(1, '#a6a4a0'); ctx.fillStyle = fl; ctx.fillRect(0, 380 * k, W, H);
    let sd = 1;
    for (const row of rows) for (const [x, y, hair] of row)
      drawPerson(ctx, x * k, (y + HH - R) * k, HH * k, { hair, expr: 'worried', facing: -0.55, arms: ['none', 'none'], seed: sd++, extend: 700 * k }, t);
    // curved rail: convex band, top edge from ~y=300 (left) bowing down to ~y=370 (right), runs off the frame
    const top = (x) => (292 + Math.pow(x / 854, 2.2) * 120) * k, bot = (x) => (392 + Math.pow(x / 854, 2.2) * 120) * k;
    ctx.fillStyle = fl; ctx.beginPath(); ctx.moveTo(-10, bot(0)); for (let x = 0; x <= 880; x += 10) ctx.lineTo(x * k, bot(x)); ctx.lineTo(W + 10, H + 10); ctx.lineTo(-10, H + 10); ctx.closePath(); ctx.fill();
    ctx.beginPath(); ctx.moveTo(-10, top(0)); for (let x = 0; x <= 880; x += 10) ctx.lineTo(x * k, top(x)); for (let x = 880; x >= 0; x -= 10) ctx.lineTo(x * k, bot(x)); ctx.lineTo(-10, bot(0)); ctx.closePath();
    const g = ctx.createLinearGradient(0, 300 * k, 0, 560 * k); g.addColorStop(0, '#8a7a3a'); g.addColorStop(0.7, '#827334'); g.addColorStop(1, '#7a6c31');
    ctx.fillStyle = g; ctx.fill();
    ctx.save(); ctx.clip(); ctx.filter = `blur(${5 * k}px)`; ctx.strokeStyle = 'rgba(190,175,100,0.28)'; ctx.lineWidth = 14 * k; ctx.beginPath(); for (let x = 0; x <= 880; x += 10) ctx.lineTo(x * k, top(x) + 6 * k); ctx.stroke(); ctx.restore();
    ctx.save(); ctx.beginPath(); ctx.moveTo(-10, top(0)); for (let x = 0; x <= 880; x += 10) ctx.lineTo(x * k, top(x)); for (let x = 880; x >= 0; x -= 10) ctx.lineTo(x * k, bot(x)); ctx.closePath(); ctx.clip(); ctx.filter = `blur(${14 * k}px)`; ctx.strokeStyle = 'rgba(40,30,0,0.45)'; ctx.lineWidth = 30 * k; ctx.beginPath(); for (let x = 0; x <= 880; x += 10) ctx.lineTo(x * k, bot(x)); ctx.stroke(); ctx.restore();
    ctx.save(); ctx.filter = `blur(${10 * k}px)`; ctx.strokeStyle = 'rgba(0,0,0,0.35)'; ctx.lineWidth = 20 * k; ctx.beginPath(); for (let x = 0; x <= 880; x += 10) ctx.lineTo(x * k, bot(x) + 12 * k); ctx.stroke(); ctx.restore();
    ctx.strokeStyle = '#151515'; ctx.lineWidth = 2.5 * k; ctx.beginPath(); for (let x = 0; x <= 880; x += 10) ctx.lineTo(x * k, top(x)); ctx.stroke();
    ctx.lineWidth = 2 * k; ctx.beginPath(); for (let x = 0; x <= 880; x += 10) ctx.lineTo(x * k, bot(x)); ctx.stroke();
  } };
}

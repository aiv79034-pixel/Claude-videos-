import { drawPerson } from '../../web/chars.js';
// reference-scale comparison: senate crowd (854x480, head radius ~60 px), overlapping rows behind an olive rail
export async function build({ W, H }) {
  const k = H / 480, R = 60, HH = R / 0.255;
  const rows = [
    [[600, 40, 'cap'], [700, 30, 'bald'], [815, 45, 'cap']],
    [[555, 110, 'cap'], [675, 130, 'bald'], [790, 125, 'cap']],
    [[515, 225, 'bald'], [630, 250, 'cap'], [745, 265, 'cap'], [850, 290, 'bald']],
  ];
  return { duration: 1, draw(ctx, t) {
    ctx.fillStyle = '#d8d4cc'; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = '#c62020'; ctx.fillRect(560 * k, 0, 40 * k, 120 * k);
    let sd = 1;
    for (const row of rows) for (const [x, y, hair] of row)
      drawPerson(ctx, x * k, (y + HH - R) * k, HH * k, { hair, expr: 'worried', facing: -0.55, arms: ['none', 'none'], seed: sd++ }, t);
    // curved rail sloping down to the right, thick outline, soft shadow, grey floor
    const ry = (x) => (300 + (x / 854) * 70) * k;
    ctx.fillStyle = '#9c9a96'; ctx.fillRect(0, 400 * k, W, H);
    ctx.beginPath(); ctx.moveTo(0, ry(0)); for (let x = 0; x <= 854; x += 20) ctx.lineTo(x * k, ry(x) + Math.sin(x / 854 * Math.PI) * 10 * k);
    ctx.lineTo(W, (ry(854) + 70 * k)); for (let x = 854; x >= 0; x -= 20) ctx.lineTo(x * k, ry(x) + 90 * k + Math.sin(x / 854 * Math.PI) * 14 * k); ctx.closePath();
    const g = ctx.createLinearGradient(0, 300 * k, 0, 470 * k); g.addColorStop(0, '#8a7a3c'); g.addColorStop(0.7, '#7d6e34'); g.addColorStop(1, '#5c5026');
    ctx.fillStyle = g; ctx.fill(); ctx.strokeStyle = '#111'; ctx.lineWidth = 3 * k; ctx.stroke();
  } };
}

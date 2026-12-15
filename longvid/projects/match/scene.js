import { drawPerson } from '../../web/chars.js';
// reference-scale comparison: senate crowd (854x480, head radius ~60 px), overlapping rows behind an olive rail
export async function build({ W, H }) {
  const k = H / 480, R = 60, HH = R / 0.255;
  const rows = [
    [[600, 40, 'cap'], [700, 30, 'bald'], [815, 45, 'cap']],
    [[555, 110, 'cap'], [675, 130, 'bald'], [790, 125, 'cap']],
    [[515, 205, 'bald'], [630, 225, 'cap'], [745, 240, 'cap'], [850, 265, 'bald']],
  ];
  return { duration: 1, draw(ctx, t) {
    ctx.fillStyle = '#d8d4cc'; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = '#c62020'; ctx.fillRect(560 * k, 0, 40 * k, 120 * k);
    let sd = 1;
    for (const row of rows) for (const [x, y, hair] of row)
      drawPerson(ctx, x * k, (y + HH - R) * k, HH * k, { hair, expr: 'worried', facing: -0.55, arms: ['none', 'none'], seed: sd++ }, t);
    ctx.fillStyle = '#857439'; ctx.fillRect(0, 330 * k, W, 150 * k);
    ctx.fillStyle = '#6f6030'; ctx.fillRect(0, 330 * k, W, 8 * k);
    ctx.strokeStyle = '#111'; ctx.lineWidth = 2 * k; ctx.beginPath(); ctx.moveTo(0, 330 * k); ctx.lineTo(W, 330 * k); ctx.stroke();
  } };
}

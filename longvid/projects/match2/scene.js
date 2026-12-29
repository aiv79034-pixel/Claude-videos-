import { drawPerson } from '../../web/chars.js';
export async function build({ W, H }) {
  const k = H / 480;
  return { duration: 1, draw(ctx, t) {
    ctx.fillStyle = '#a9a9a7'; ctx.fillRect(0, 0, W, H);
    drawPerson(ctx, 402 * k, 418 * k, 262 * k, { hair: 'bald', expr: 'angry', facing: 0.85, arms: ['none', 'point'], seed: 3 }, t);
  } };
}

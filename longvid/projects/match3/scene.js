import { drawPerson } from '../../web/chars.js';
export async function build({ W, H }) {
  return { duration: 1, draw(ctx, t) {
    ctx.fillStyle = '#b4b4b2'; ctx.fillRect(0, 0, W, H);
    drawPerson(ctx, W * 0.15, H * 0.97, H * 0.62, { outfit: 'legion', helmet: 'legion', expr: 'worried', facing: 0.85, arms: ['none', 'none'], seed: 3 }, t);
    drawPerson(ctx, W * 0.53, H * 0.97, H * 0.62, { outfit: 'legion', helmet: 'legion', expr: 'worried', facing: -0.85, arms: ['none', 'none'], seed: 4 }, t);
    ctx.fillStyle = '#4a9a3a'; ctx.fillRect(W * 0.68, 0, W * 0.32, H);
    drawPerson(ctx, W * 0.84, H * 0.97, H * 0.7, { outfit: 'ally', helmet: 'legion', crest: null, expr: 'neutral', facing: 0.85, arms: ['none', 'none'], seed: 5, wrinkles: false }, t);
  } };
}

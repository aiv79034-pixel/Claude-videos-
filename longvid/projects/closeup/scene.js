import { drawPerson, PAL } from '../../web/chars.js';
import { grain } from '../../web/ink.js';
export async function build({ W, H }) {
  return { duration: 1, draw(ctx, t) {
    const bg = ctx.createLinearGradient(0, 0, 0, H); bg.addColorStop(0, '#d9bf8c'); bg.addColorStop(1, '#c49d62'); ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);
    drawPerson(ctx, W * 0.2, H * 0.95, H * 0.8, { hair: 'sides', wrinkles: true, expr: 'angry', facing: 0.6, arms: ['up', 'up'], seed: 3 }, t);
    drawPerson(ctx, W * 0.52, H * 0.95, H * 0.8, { outfit: 'legion', helmet: 'legion', expr: 'happy', facing: 0.5, arms: ['down', 'front'], seed: 5 }, t);
    drawPerson(ctx, W * 0.83, H * 0.95, H * 0.8, { hair: 'short', hairCol: '#2f241f', wreath: true, expr: 'skeptic', facing: -0.5, arms: ['point', 'hips'], outfit: 'tunic', color: PAL.red, belt: PAL.bronze, cloak: '#7a1420', seed: 7 }, t);
    grain(ctx, W, H, 0.06, t);
  } };
}

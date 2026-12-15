import { drawPerson } from '../../web/chars.js';
// reference-scale comparison: senate crowd heads at 854x480 (head radius ~50 px)
export async function build({ W, H }) {
  const k = H / 480;
  const crowd = [
    [600, 175, { hair: 'cap', facing: -0.3, seed: 1, expr: 'worried' }], [760, 170, { hair: 'bald', facing: -0.2, seed: 2, expr: 'worried' }],
    [700, 260, { hair: 'cap', facing: -0.25, seed: 3 }], [560, 300, { hair: 'bald', facing: -0.35, seed: 4 }],
    [830, 290, { hair: 'cap', facing: -0.2, seed: 5 }], [650, 380, { hair: 'cap', facing: -0.3, seed: 6, expr: 'angry' }],
    [790, 400, { hair: 'bald', facing: -0.3, seed: 7, expr: 'happy' }], [530, 420, { hair: 'cap', facing: -0.1, seed: 8, expr: 'shocked' }],
  ];
  return { duration: 1, draw(ctx, t) {
    ctx.fillStyle = '#e8e6e2'; ctx.fillRect(0, 0, W, H);
    for (const [x, y, s] of crowd) drawPerson(ctx, x * k, (y + 130) * k, 180 * k, Object.assign({ expr: 'neutral', arms: ['down', 'down'] }, s), t);
  } };
}

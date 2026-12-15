import { drawPerson, PAL } from '../../web/chars.js';
import { grain } from '../../web/ink.js';
export async function build({ W, H }) {
  const cast = [
    ['Senator', { hair: 'sides', wrinkles: true, expr: 'neutral' }],
    ['Senator (yelling)', { hair: 'sides', expr: 'yell', arms: ['up', 'up'], seed: 2 }],
    ['Consul', { hair: 'short', hairCol: '#4a3a30', expr: 'smug', arms: ['hips', 'down'], cloak: '#8e1f2a' }],
    ['General', { hair: 'short', hairCol: '#2f241f', wreath: true, expr: 'angry', arms: ['point', 'hips'], outfit: 'tunic', color: PAL.red, colorSh: PAL.redSh, belt: PAL.bronze, cloak: '#7a1420' }],
    ['Legionary', { outfit: 'legion', helmet: 'legion', expr: 'neutral', arms: ['down', 'hold'] }],
    ['Legionary (shocked)', { outfit: 'legion', helmet: 'legion', expr: 'shocked', arms: ['up', 'up'], seed: 4 }],
    ['Citizen', { hair: 'short', hairCol: '#5a3b26', outfit: 'tunic', color: '#c9773e', colorSh: '#a65f2e', belt: '#6b4a2e', expr: 'happy', arms: ['wave', 'down'] }],
    ['Citizen (woman)', { hair: 'bun', bunTop: true, hairCol: '#3a2a22', outfit: 'tunic', color: '#a6503f', colorSh: '#86402f', expr: 'worried', arms: ['shrug', 'shrug'] }],
    ['Gaul', { hair: 'short', hairCol: PAL.hairBlond, fringe: 0.25, beard: '#c99a45', outfit: 'tunic', color: '#3f7a4a', colorSh: '#2f5f38', belt: '#6b4a2e', expr: 'angry', arms: ['out', 'up'] }],
    ['Merchant', { hair: 'short', hairCol: '#2f241f', beard: '#2f241f', outfit: 'tunic', color: '#3d5f9a', colorSh: '#2d4777', belt: '#d2ad5e', expr: 'sad', arms: ['down', 'out'] }],
  ];
  return { duration: 1, draw(ctx, t) {
    const bg = ctx.createLinearGradient(0, 0, 0, H); bg.addColorStop(0, '#e2c99a'); bg.addColorStop(1, '#c9a46c'); ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = '#222'; ctx.font = `700 ${H * 0.04}px sans-serif`; ctx.textAlign = 'center'; ctx.fillText('CHARACTER SHEET v4', W / 2, H * 0.045);
    cast.forEach(([name, spec], i) => {
      const col = i % 5, row = Math.floor(i / 5), x = W * (0.12 + col * 0.19), y = H * (0.36 + row * 0.31), h = H * 0.22;
      drawPerson(ctx, x, y, h, Object.assign({ facing: col < 2 ? 0.55 : col > 2 ? -0.55 : 0.2 }, spec), t);
      ctx.fillStyle = '#333'; ctx.font = `600 ${H * 0.02}px sans-serif`; ctx.fillText(name, x, y + H * 0.035);
    });
    const ex = ['neutral', 'happy', 'angry', 'yell', 'shocked', 'worried', 'sad', 'smug', 'skeptic', 'talk'];
    ex.forEach((e, i) => { const x = W * (0.06 + i * 0.098), y = H * 0.95;
      drawPerson(ctx, x, y, H * 0.17, { hair: 'sides', expr: e, facing: 0.5, arms: ['down', 'down'], seed: i + 3 }, t);
      ctx.fillStyle = '#333'; ctx.font = `600 ${H * 0.018}px sans-serif`; ctx.fillText(e, x, H * 0.985); });
    grain(ctx, W, H, 0.06, t);
  } };
}

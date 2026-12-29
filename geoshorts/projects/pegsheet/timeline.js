import { drawPeg } from '/engine/web/pegdolls.js';
export async function build(api) {
  const W = api.W, H = api.H;
  return { duration: 1, camera: api.camera([{ t: 0, lon: 8, lat: 46.5, span: 1500 }]), sfx: [],
    update(t, st) { st.scene = true; }, drawWorld() {},
    drawHud(t, ctx) {
      ctx.fillStyle = 'rgba(20,30,40,0.35)'; ctx.fillRect(0, 0, W, H);
      drawPeg(ctx, W * 0.25, H * 0.42, H * 0.25, { costume: 'napoleon', hat: 'bicorne', hair: 'napoleon', expr: 'smug', facing: 0.6, arms: ['hips', 'point'] }, t);
      drawPeg(ctx, W * 0.72, H * 0.42, H * 0.25, { costume: 'magistrate', hat: 'skullcap', hair: 'grey', beard: true, expr: 'worried', facing: -0.6, arms: ['down', 'up'], seed: 2 }, t);
      drawPeg(ctx, W * 0.3, H * 0.82, H * 0.25, { costume: 'swiss', hat: 'shako', hair: 'short', expr: 'happy', facing: 0.5, arms: ['wave', 'down'], seed: 3 }, t);
      drawPeg(ctx, W * 0.72, H * 0.82, H * 0.25, { costume: 'magistrate', hat: 'skullcap', hair: 'grey', beard: true, expr: 'scared', facing: 0.7, arms: ['run', 'run'], run: true, seed: 4 }, t + 0.1);
    } };
}

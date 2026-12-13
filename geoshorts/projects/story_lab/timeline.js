// Character lab: line-ups that mirror the user's three reference images, for side-by-side comparison.
export async function build(api) {
  const { Character } = await import('/engine/web/story.js?v=' + Date.now());
  const W = api.W, H = api.H;
  const D = H * 0.36;   // head diameter like the close line-up (ref image 1)
  const g = H * 0.98;
  const lineup1 = [
    new Character({ x: W * 0.13, y: g, size: D, seed: 1, hat: 'crown', hatColor: '#8a5a33', beard: { style: 'full', color: '#9d7a5a' }, mustache: '#5a3f2b',
      tunic: { color: '#e9e3d6', pattern: 'robe', trim: '#caa25c', belt: '#7a5433' }, expr: [[0, 'bored']] }),
    new Character({ x: W * 0.36, y: g, size: D, seed: 2, hat: 'nasal', beard: { style: 'curly', color: '#b08c63' }, mustache: '#6b5038',
      tunic: { color: '#6f7177', pattern: 'mail', belt: '#5a3c25' }, cape: '#7e3438', expr: [[0, 'annoyed']] }),
    new Character({ x: W * 0.62, y: g, size: D, seed: 3, hair: { style: 'curly', color: '#7a5a3e' }, mustache: true,
      tunic: { color: '#b7b3aa', pattern: 'plain', sash: '#f1e6c8', belt: '#3c3a38' }, expr: [[0, 'neutral']] }),
    new Character({ x: W * 0.86, y: g, size: D, seed: 4, beard: { style: 'goatee', color: '#e3c597' }, tunic: { color: '#4b4947', pattern: 'plain', belt: '#2c2b2a' }, expr: [[0, 'annoyed']] }),
  ];
  // army scene (ref image 2)
  const army = [];
  let k = 10;
  for (let r = 0; r < 3; r++) for (let c = 0; c < 4 - (r === 2 ? 2 : 0); c++) {
    army.push(new Character({ x: W * (0.08 + c * 0.13 + r * 0.04), y: H * (0.55 + r * 0.17), size: H * 0.11, seed: k++, hat: 'soldier', tunic: { color: '#5d5f63', pattern: 'mail', belt: null },
      props: { R: 'spear', L: 'shield-kite' }, pose: [[0, 'guard']], expr: [[0, r % 2 ? 'shocked' : 'neutral']], propTilt: 0.9 }));
  }
  const king = new Character({ x: W * 0.66, y: H * 0.72, size: H * 0.12, seed: 30, facing: -1, hat: 'crown', hair: { style: 'sides', color: '#8a6a4a' }, mustache: true,
    tunic: { color: '#c0473d', trim: '#e7b54a', pattern: 'plain', belt: null }, props: { R: 'sword' }, pose: [[0, 'raise']], expr: [[0, 'angry']] });
  // vikings (ref image 3)
  const vik = [
    new Character({ x: W * 0.2, y: g, size: D * 0.8, seed: 40, hat: 'horned', beard: { style: 'full', color: '#b9a98f' }, tunic: { color: '#7d7f84', pattern: 'mail', belt: '#4a3a2a' },
      props: { R: 'sword' }, pose: [[0, 'cheer']], expr: [[0, 'angry']] }),
    new Character({ x: W * 0.5, y: g, size: D * 0.85, seed: 41, hat: 'nasal', beard: { style: 'curly', color: '#7a7470' }, tunic: { color: '#6b5560', pattern: 'mail', belt: '#3a2a22' },
      props: { R: 'sword', L: 'shield-round' }, pose: [[0, 'raise']], expr: [[0, 'angry']] }),
    new Character({ x: W * 0.8, y: g, size: D * 0.8, seed: 42, beard: { style: 'goatee', color: '#e3c597' }, tunic: { color: '#55524f', pattern: 'mail', belt: '#2c2b2a' },
      props: { R: 'spear', L: 'shield-round' }, pose: [[0, 'guard']], expr: [[0, 'angry']], propTilt: 1.3 }),
  ];
  const EXN = ['neutral', 'bored', 'annoyed', 'angry', 'furious', 'happy', 'smug', 'sad', 'worried', 'shocked', 'confused', 'laughing'];
  const exprs = EXN.map((e, i) => new Character({ x: W * (0.085 + (i % 6) * 0.166), y: H * (0.47 + Math.floor(i / 6) * 0.5), size: H * 0.17, seed: 60 + i,
    beard: i % 3 === 0 ? { style: 'full', color: '#8a6a4a' } : null, mustache: i % 3 === 1 ? true : null, hat: i % 4 === 2 ? 'nasal' : null,
    tunic: { color: ['#b8442f', '#4f6d8f', '#7d7f84'][i % 3], pattern: 'plain', belt: '#4a3a2a' }, expr: [[0, e]], pose: [[0, e === 'shocked' ? 'cheer' : e === 'angry' ? 'hips' : 'idle']] }));
  function bgSimple(ctx) {
    const sky = ctx.createLinearGradient(0, 0, 0, H); sky.addColorStop(0, '#6fa3e0'); sky.addColorStop(0.55, '#b9d3ef'); sky.addColorStop(1, '#cfe2f5'); ctx.fillStyle = sky; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = '#9ccf6e'; ctx.beginPath(); ctx.moveTo(0, H * 0.62); ctx.quadraticCurveTo(W * 0.5, H * 0.52, W, H * 0.6); ctx.lineTo(W, H); ctx.lineTo(0, H); ctx.fill();
  }
  return {
    duration: 12, camera: api.camera([{ t: 0, lon: 0, lat: 0, globe: 0.4 }]), sfx: [], T: {},
    update(t, st) { st.scene = false; },
    drawWorld(t, ctx) {
      bgSimple(ctx);
      const set = t < 3 ? lineup1 : t < 6 ? [...army, king] : t < 9 ? vik : exprs;
      for (const c of set) c.draw(ctx, t);
    },
    drawHud() {},
  };
}

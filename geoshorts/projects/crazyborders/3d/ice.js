// "you could walk from America to Russia, and from today into tomorrow. But please don't. It's not allowed."
import { bits } from '/engine/web/scene_bits.js';
export async function build(K, W, H, cv) {
  const { THREE } = K, F = new K.Film(cv, W, H, { passes: 5, perPass: 4, exposure: 1.12, lens: 0.02 }), b = bits(K, F); await F.sky('snow_field', { height: 1.8, radius: 60, rot: 0, env: 0.8, area: 7 }); F.shadowGround(60, 0.004, 0.36);
  const ln = b.border([0, 14], [0, -45], { color: [1, 0.25, 0.12], dash: 1.1, w: 0.11 }); const m = await K.loadAnimated('man8'); m.play('walk_in_place'); const g = K.place(m.scene, { h: 1.8, ry: Math.PI / 2 }); F.scene.add(g); const sg = K.place(await K.loadGLB('noentry'), { h: 2.3, x: 1.15, z: 0.25, ry: -1.0 }); F.scene.add(sg);
  const T1 = 5.9, cam = b.path([[0, [-2.2, 1.35, 7.4], [-1.9, 1.1, 0], 38], [5.6, [0.2, 1.45, 6.4], [0.1, 1.15, 0], 36], [8.4, [0.9, 1.5, 5.4], [0.6, 1.2, 0], 34]]); let mode = '';
  return { duration: 8.3, film: F, frame(t) { cam(t); ln.set(1); const st = t > T1; if (st !== mode) { mode = st; m.play(st ? 'man_idle' : 'walk_in_place'); } g.position.set(b.lerp(-4.6, 0.25, Math.min(t, T1) / T1), 0, 0.5); m.set(st ? t - T1 : t * 0.68); const k = b.clamp((t - T1 + 0.25) / 0.3); sg.visible = k > 0; sg.position.y = (1 - k * k) * 4; F.frame({ moving: true }); } };
}

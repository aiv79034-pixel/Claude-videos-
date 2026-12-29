// Afghanistan | China: one step, three and a half hours.
import { bits } from '/engine/web/scene_bits.js';
export async function build(K, W, H, cv) {
  const { THREE } = K, F = new K.Film(cv, W, H, { passes: 4, perPass: 4, exposure: 1.35, lens: 0.02 }), b = bits(K, F); await F.sky('champagne_castle_1', { height: 1.8, radius: 60, rot: 0.6, env: 0.75, area: 7 }); F.shadowGround(60, 0.004, 0.72);
  const ln = b.border([0, 14], [0, -40]); const m = await K.loadAnimated('man8'); m.play('walk_in_place'); const g = K.place(m.scene, { h: 1.8, ry: Math.PI / 2 }); F.scene.add(g); const ck = await K.loadGLB('wall_clock'), c1 = K.place(ck.clone(true), { h: 1.9, x: -2.5, z: -1.6, y: 0.0, ry: 0.22 }), c2 = K.place(ck, { h: 1.9, x: 2.5, z: -1.6, y: 0.0, ry: -0.22 }); F.scene.add(c1, c2);
  const X = (t) => b.lerp(-3.0, 2.6, t / 4.9); const cam = b.path([[0, [-1.0, 1.5, 7.2], [-0.5, 1.05, 0], 38], [5, [0.7, 1.45, 6.7], [0.35, 1.05, 0], 36]]);
  return { duration: 5.2, film: F, frame(t) { cam(t); ln.set(1); g.position.x = X(t); g.position.z = 0.6; m.set(t * 0.86); b.setClock(c1, 9 + t / 60, t * 6); b.setClock(c2, 12.5 + t / 60, t * 6); F.frame({ moving: true }); } };
}

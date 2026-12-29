// The Haskell library: a black line on the floor, the door side is the USA, the books are in Canada (free reconstruction in an old hall). Clip 0 = 232.05 s.
import { bits } from '/engine/web/scene_bits.js';
export async function build(K, W, H, cv) {
  const { THREE } = K, F = new K.Film(cv, W, H, { passes: 3, perPass: 4, exposure: 1.0, lens: 0.02 }), b = bits(K, F); await F.sky('old_hall', { height: 1.7, room: [6.4, 6.4, 5.6, 6.0, 9], rot: Math.PI, env: 0.85, area: 4 }); F.shadowGround(40, 0.004, 0.65);
  const tape = new THREE.Mesh(new THREE.PlaneGeometry(0.09, 16), new THREE.MeshBasicMaterial({ color: 0x030303 })); tape.rotation.x = -Math.PI / 2; tape.position.set(0, 0.012, 1); tape.receiveShadow = true; F.scene.add(tape); const gl = b.border([-0.0, 9], [0, -7], { w: 0.1, y: 0.006, power: 0.5 });
  const bc = await K.loadGLB('bookcase'), n = [[2.15, -3.4, 0], [4.45, -3.4, 0], [5.9, -1.6, -Math.PI / 2], [5.9, 0.7, -Math.PI / 2]]; for (const [x, z, ry] of n) F.scene.add(K.place(bc.clone(true), { h: 2.6, x, z, ry }));
  F.scene.add(K.place(await K.loadGLB('desk'), { h: 0.78, x: 2.7, z: -0.9, ry: 0.25 })); F.scene.add(K.place(await K.loadGLB('lamp'), { h: 0.5, x: 2.35, y: 0.78, z: -0.95 })); F.scene.add(K.place(await K.loadGLB('book_encyclopedia_set_01'), { w: 0.45, x: 3.0, y: 0.78, z: -0.85, ry: 0.4 }));
  F.scene.add(K.place(await K.loadGLB('door'), { h: 2.35, x: -2.9, z: -3.0, ry: 0.18 })); const us = await b.flagPole('/assets/flags/us.png', { x: -1.5, z: -3.1, h: 2.5 }), ca = await b.flagPole('/assets/flags/ca.png', { x: 0.35, z: -3.3, h: 2.5 });
  const cam = b.path([[0, [0.25, 0.34, 4.6], [0, 0.35, -1], 42], [2.7, [0.1, 1.35, 5.4], [0, 1.05, -2], 42], [4.1, [0.0, 1.45, 5.0], [-0.2, 1.05, -2], 42], [5.1, [-0.9, 1.45, 3.3], [-1.9, 1.1, -3], 42], [6.4, [1.0, 1.45, 3.5], [2.9, 1.15, -3], 44], [8, [1.3, 1.45, 3.2], [3.2, 1.15, -3], 44]]);
  return { duration: 7.2, film: F, frame(t) { cam(t); gl.set(b.sm((t + 0.2) / 1.0)); us.set(t); ca.set(t + 0.7); F.frame({ moving: false }); } };
}

// "Most borders are pretty boring. A line, a fence, maybe a guy checking your passport."  Real road photo (Poly Haven), models from Sketchfab.
export async function build(K, W, H, cv) {
  const { THREE } = K, F = new K.Film(cv, W, H, { passes: 5, perPass: 4, exposure: 1.55, lens: 0.022 }); await F.sky('rural_asphalt_road', { height: 1.9, radius: 45, rot: 0, env: 0.75, sun: 1, area: 13 }); F.shadowGround(60, 0.004, 0.7);
  F.scene.add(K.place(await K.loadGLB('gate2'), { h: 3.0, x: 1.2, z: 0 })); const gd = K.place(await K.loadGLB('guard'), { h: 1.82, x: -0.35, z: 1.25, ry: 0.35 }); F.scene.add(gd);
  const fe = await K.loadGLB('fence'); for (let i = 0; i < 8; i++) { const f = K.place(fe.clone(), { h: 1.45, x: i < 4 ? -6.4 - i * 3.6 : 5.9 + (i - 4) * 3.6, z: 0, ry: Math.PI / 2 }); F.scene.add(f); }
  const ln = new THREE.Mesh(new THREE.PlaneGeometry(40, 0.16), new THREE.MeshStandardMaterial({ color: '#f4f2ea', roughness: 0.85 })); ln.rotation.x = -Math.PI / 2; ln.position.set(0, 0.008, 0.55); ln.receiveShadow = true; F.scene.add(ln);
  const sm = (x) => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); }, C = F.camera, V = (a) => new THREE.Vector3(...a), KEY = [[0, [-7.5, 0.55, 4.6], [-2, 0.2, 0.4], 42], [2.3, [-7.0, 1.0, 5.4], [-5.5, 0.6, 0.2], 40], [3.7, [-3.6, 1.55, 6.4], [-0.3, 1.25, 0.6], 36], [7.5, [-2.2, 1.6, 5.6], [0.0, 1.3, 0.6], 34]];
  return { duration: 5.9, film: F, frame(t) { let i = 0; while (i < KEY.length - 2 && t >= KEY[i + 1][0]) i++; const a = KEY[i], b = KEY[i + 1], k = sm((t - a[0]) / (b[0] - a[0])); C.position.copy(V(a[1]).lerp(V(b[1]), k)); const tg = V(a[2]).lerp(V(b[2]), k); C.lookAt(tg); C.fov = a[3] + (b[3] - a[3]) * k; C.updateProjectionMatrix(); F.focus = C.position.distanceTo(tg); F.frame(); } };
}

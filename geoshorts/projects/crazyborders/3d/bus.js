// "Everyone else has to take the bus."
export async function build(K, W, H, cv) {
  const { THREE } = K, F = new K.Film(cv, W, H, { passes: 5, perPass: 4, exposure: 1.55, lens: 0.03 }); await F.sky('rural_asphalt_road', { height: 1.9, radius: 45, rot: 0, env: 0.75, area: 14 }); F.shadowGround(60, 0.004, 0.75); const b = K.place(await K.loadGLB('bus'), { h: 2.9, ry: -Math.PI / 2 }); F.scene.add(b); console.log('[s] bus', JSON.stringify(b.userData.size));
  return { duration: 2.2, film: F, frame(t) { b.position.set(-9 + t * 7.5, 0.012 * Math.sin(t * 31), 0.3); b.rotation.z = 0.004 * Math.sin(t * 23); const C = F.camera; C.fov = 36; C.position.set(5.5 - t * 1.2, 1.35, 10.5); C.lookAt(b.position.x * 0.45 + 0.5, 1.35, 0); C.updateProjectionMatrix(); F.focus = 10.5; F.frame({ moving: true }); } };
}

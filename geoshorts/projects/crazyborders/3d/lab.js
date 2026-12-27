// test bench: every model side by side (index = second)
const L = ['libroom', 'bookcase', 'bookcase2', 'stairw', 'dutchhouse', 'rowhouse', 'townhouse', 'house', 'guard', 'boots', 'wooden_bookshelf_worn', 'door'];
export async function build(K, W, H, cv) {
  const { THREE } = K, F = new K.Film(cv, W, H, { passes: 3, perPass: 3, exposure: 1.3 }); await F.sky('alps_field', { height: 1.7, radius: 40, area: 5, env: 0.8 }); F.shadowGround(40); let cur = null;
  const O = []; for (const n of L) { try { const a = await K.loadAnimated(n); if (a.clips.length) a.set(0.4); const g = K.place(a.scene, { h: 2 }); g.visible = false; F.scene.add(g); O.push(g); const nm = []; a.scene.traverse((m) => { if (m.isMesh) nm.push(m.name + ':' + m.material.name); }); console.log('[s]', n, JSON.stringify(g.userData.size.toArray().map((v) => +v.toFixed(2))), nm.slice(0, 14).join(' ')); } catch (e) { console.log('[s]', n, 'FAILED', String(e).slice(0, 100)); O.push(null); } }
  return { duration: L.length, film: F, frame(t) { O.forEach((o, i) => { if (o) o.visible = i === Math.floor(t); }); F.dirty = true; const o = O[Math.floor(t)], s = o ? Math.max(2, o.userData.size.x, o.userData.size.z) : 2; F.camera.fov = 35; F.camera.position.set(1.2 * s, 0.7 * s + 0.3, 1.9 * s); F.camera.lookAt(0, 0.9, 0); F.camera.updateProjectionMatrix(); F.frame(); } };
}

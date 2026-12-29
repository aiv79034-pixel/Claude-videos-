// Lighthouse on a rock in the sea (scan of Tillamook Rock Lighthouse stands in for Market). mode by time: look around first.
import { bits } from '/engine/web/scene_bits.js';
export async function build(K, W, H, cv) {
  const { THREE } = K, F = new K.Film(cv, W, H, { passes: 3, perPass: 4, exposure: 1.3 }), b = bits(K, F); await F.sky('kloofendal_48d_partly_cloudy_puresky', { ground: false, rot: 2.4, env: 0.9, area: 60 }); const wt = await b.sea({ y: 0.6, wave: 42, color: '#0c3a4a', strength: 0.7 }); const o = await K.loadGLB('rocklight'); o.traverse((m) => { if (m.isMesh && /EXPORT/.test(m.name)) m.visible = false; }); const g = K.place(o, { w: 140 }); F.scene.add(g);
  return { duration: 6, film: F, frame(t) { const C = F.camera, a = t * 1.05; C.fov = 40; C.position.set(Math.sin(a) * 75, 26, Math.cos(a) * 75); C.lookAt(0, 9, 0); C.updateProjectionMatrix(); wt.set(t); F.frame(); } };
}

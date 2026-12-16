// Brownstone street for the "jog home" montage. Local frame: sidewalk runs along x, facades at z = 0 facing +z.
import * as THREE from 'three';
import { pbr, slab, load, fit, fixSpecGloss } from './kit.js';
import { neonSign } from '../brand.js';

export const STREET_ORIGIN = new THREE.Vector3(400, 0, 0);

export async function buildStreet(scene) {
  const g = new THREE.Group(); g.name = 'street'; g.position.copy(STREET_ORIGIN); g.visible = false; scene.add(g);
  const [brown, lamp, tree] = await Promise.all(['brown15', 'lamp', 'trees3'].map((n) => load(`assets/models/${n}.glb`)));
  await fixSpecGloss(tree);
  const row = fit(brown.scene, { h: 15.5 }); const bb = new THREE.Box3().setFromObject(row); const rw = bb.max.x - bb.min.x, rd = bb.max.z - bb.min.z;
  for (const i of [-2, -1, 0, 1, 2]) { const r = i === 0 ? row : row.clone(true); r.position.set(i * (rw - 0.2), 0, -rd / 2 + 0.4); g.add(r); }
  const len = rw * 5;
  const walk = slab(len, 0.16, 4.6, pbr('PavingStones070', [1, 1], { roughness: 0.95 }), 1.6); walk.position.set(0, 0.0, 2.3); g.add(walk);
  const curb = slab(len, 0.2, 0.25, pbr('Concrete034', [1, 1], { color: 0xb8b2a8 }), 1); curb.position.set(0, 0.0, 4.7); g.add(curb);
  const road = slab(len, 0.1, 12, pbr('Concrete034', [1, 1], { color: 0x4a4a4c, roughness: 0.9 }), 3); road.position.set(0, -0.05, 10.8); g.add(road);
  const far = slab(len, 0.16, 4, pbr('PavingStones070', [1, 1], { roughness: 0.95 }), 1.6); far.position.set(0, 0, 18.8); g.add(far);
  const lampH = fit(lamp.scene, { h: 4.3 });
  const glowM = new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xffd08a, emissiveIntensity: 0 });
  const lamps = [];
  for (let x = -len / 2 + 6; x < len / 2; x += 11) {
    const l = lampH.clone(true); l.position.set(x, 0.08, 4.25); l.rotation.y = Math.PI; g.add(l);
    const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.13, 16, 12), glowM); bulb.position.set(x - 0.0, 3.95, 4.25 - 0.55); g.add(bulb);
    const pl = new THREE.PointLight(0xffc27a, 0, 12, 2); pl.position.copy(bulb.position); g.add(pl); lamps.push(pl);
  }
  const treeF = fit(tree.scene, { h: 7.5 });
  for (const x of [-34, -22, 9, 30]) { const t = treeF.clone(true); t.position.set(x, 0.08, 4.3); t.rotation.y = x * 0.7; g.add(t); }

  const signs = [];
  for (const x of [-30, -8, 4.5, 17.5]) { const n = neonSign(); n.position.set(x, 3.3, 0.9); g.add(n); signs.push(n);
    const pl = new THREE.PointLight(0xff2e88, 0, 6, 2); pl.position.set(x, 3.3, 1.6); g.add(pl); n.userData.light = pl; }
  const hemi = new THREE.HemisphereLight(0xbcd6ff, 0x6b5a48, 0.9); g.add(hemi);
  const sun = new THREE.DirectionalLight(0xfff0dc, 3.2); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -14, right: 14, top: 14, bottom: -14, near: 1, far: 80 }); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.03;
  g.add(sun); g.add(sun.target);
  return {
    group: g, signs, lamps, glowM, hemi, sun, len,
    // mood: 'day' | 'dusk' | 'night'; follow keeps the shadow frustum around x
    setMood(m, x = 0) {
      const day = m === 'day', dusk = m === 'dusk';
      sun.intensity = day ? 2.4 : dusk ? 1.5 : 0.0; sun.color.set(day ? 0xfff0dc : 0xff9c5a);
      sun.position.set(x - 12, day ? 22 : 6, 18); sun.target.position.set(x, 0, 2);
      hemi.intensity = day ? 0.9 : dusk ? 0.55 : 0.3; hemi.color.set(day ? 0xbcd6ff : dusk ? 0xffb38a : 0x3a4f7a);
      for (const n of signs) { n.material[4].emissiveIntensity = day ? 0.7 : 1.6; n.userData.light.intensity = day ? 0 : dusk ? 4 : 12; }
      for (const l of lamps) l.intensity = day ? 0 : dusk ? 6 : 28; glowM.emissiveIntensity = day ? 0 : dusk ? 3 : 6;
      return day ? [0x8fb6e8, 0.5] : dusk ? [0xe99a6c, 0.3] : [0x0b1426, 0.08];
    },
  };
}

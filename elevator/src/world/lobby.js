// Apartment lobby: elevator on the back wall (z = 0, doors face +z), long hall toward +z.
import * as THREE from 'three';
import { RectAreaLight } from 'three';
import { pbr, slab, load, fit } from './kit.js';
import { lobbySign } from '../brand.js';

const PI_ = Math.PI;
export const L = { W: 6.4, D: 17, H: 3.3, doorW: 1.1, doorH: 2.2, cabD: 1.6, cabW: 1.7, coffeeZ: 6.6, benchZ: 4.6 };

function digitTex(txt) {
  const c = document.createElement('canvas'); c.width = 128; c.height = 64; const g = c.getContext('2d');
  g.fillStyle = '#050505'; g.fillRect(0, 0, 128, 64); g.fillStyle = '#ff8a2a'; g.font = 'bold 46px monospace'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, 64, 34);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

export async function buildLobby(scene) {
  const g = new THREE.Group(); g.name = 'lobby'; scene.add(g);
  const { W, D, H, doorW, doorH, cabD, cabW } = L;
  const floorM = pbr('Tiles074', [1, 1], { roughness: 0.72, env: 0.9 });
  const woodM = pbr('Wood066', [1, 1], { roughness: 0.8, color: 0xc9b29a });
  const plasterM = pbr('Plaster001', [1, 1], { color: 0xe8dcc6, normalScale: 0.4 });
  const marbleM = pbr('Marble006', [1, 1], { roughness: 0.6, env: 1.3 });
  const steelM = pbr('Metal009', [1, 1], { metalness: 1, roughness: 0.9, metalMap: true, env: 1.4 });
  const cabWoodM = pbr('Wood049', [1, 1], { roughness: 0.75, color: 0xd8c0a0 });
  const ceilM = new THREE.MeshStandardMaterial({ color: 0xf2ede4, roughness: 0.9 });

  // floor + ceiling
  const floor = slab(W, 0.1, D + 2, floorM, 2); floor.position.set(0, -0.05, D / 2 - 1); g.add(floor);
  const ceil = slab(W, 0.1, D, ceilM); ceil.position.set(0, H + 0.05, D / 2); ceil.castShadow = false; g.add(ceil);
  // side walls: walnut wainscot + plaster
  for (const sx of [-1, 1]) {
    const lo = slab(0.06, 1.15, D, woodM, 1.5); lo.position.set(sx * (W / 2 - 0.03), 0.575, D / 2); g.add(lo);
    const rail = slab(0.09, 0.05, D, woodM, 1.5); rail.position.set(sx * (W / 2 - 0.045), 1.17, D / 2); g.add(rail);
    const hi = slab(0.04, H - 1.15, D, plasterM, 2); hi.position.set(sx * (W / 2 + 0.01), 1.15 + (H - 1.15) / 2, D / 2); g.add(hi);
    const base = slab(0.08, 0.12, D, new THREE.MeshStandardMaterial({ color: 0x1a1410, roughness: 0.5 })); base.position.set(sx * (W / 2 - 0.05), 0.06, D / 2); g.add(base);
  }
  // front wall with a glass entrance (daylight beyond)
  for (const sx of [-1, 1]) { const fw = slab(W / 2 - 0.9, H, 0.12, plasterM, 2); fw.position.set(sx * (0.9 + (W / 2 - 0.9) / 2), H / 2, D + 0.06); g.add(fw);
    const fl = slab(W / 2 - 0.9, 1.15, 0.04, woodM, 1.5); fl.position.set(sx * (0.9 + (W / 2 - 0.9) / 2), 0.575, D - 0.02); g.add(fl); }
  const ftop = slab(1.8, H - 2.5, 0.12, plasterM, 2); ftop.position.set(0, 2.5 + (H - 2.5) / 2, D + 0.06); g.add(ftop);
  const glass = new THREE.Mesh(new THREE.PlaneGeometry(1.8, 2.5), new THREE.MeshStandardMaterial({ color: 0x000000, emissive: 0xcfe3ff, emissiveIntensity: 0.45, roughness: 0.1 }));
  glass.position.set(0, 1.25, D + 0.08); glass.rotation.y = PI_; g.add(glass);
  for (const x of [-0.9, 0, 0.9]) { const m = slab(0.06, 2.5, 0.08, steelM, 0.5); m.position.set(x, 1.25, D + 0.02); g.add(m); }
  const mh = slab(1.86, 0.06, 0.08, steelM, 0.5); mh.position.set(0, 2.5, D + 0.02); g.add(mh);
  const dayL = new RectAreaLight(0xdbe8ff, 1.2, 1.8, 2.5); dayL.position.set(0, 1.25, D + 0.05); dayL.lookAt(0, 1.25, 0); g.add(dayL);
  // back wall (marble) with the elevator opening
  const side = (W - doorW - 0.3) / 2;
  for (const sx of [-1, 1]) { const p = slab(side, H, 0.12, marbleM, 1.6); p.position.set(sx * (doorW / 2 + 0.15 + side / 2), H / 2, -0.06); g.add(p); }
  const top = slab(doorW + 0.3, H - doorH - 0.15, 0.12, marbleM, 1.6); top.position.set(0, doorH + 0.15 + (H - doorH - 0.15) / 2, -0.06); g.add(top);
  // steel portal frame
  const fr = 0.15;
  for (const sx of [-1, 1]) { const j = slab(fr, doorH + fr, 0.16, steelM, 0.5); j.position.set(sx * (doorW / 2 + fr / 2), (doorH + fr) / 2, -0.04); g.add(j); }
  const head = slab(doorW + 2 * fr, fr, 0.16, steelM, 0.5); head.position.set(0, doorH + fr / 2, -0.04); g.add(head);
  // floor indicator + call buttons
  const ind = new THREE.Mesh(new THREE.PlaneGeometry(0.34, 0.17), new THREE.MeshBasicMaterial({ map: digitTex('1'), toneMapped: false }));
  ind.position.set(0, doorH + 0.42, 0.005); g.add(ind);
  const indF = slab(0.4, 0.22, 0.02, steelM, 0.3); indF.position.set(0, doorH + 0.42, -0.008); g.add(indF);
  const plate = slab(0.12, 0.3, 0.015, steelM, 0.3); plate.position.set(doorW / 2 + fr + 0.25, 1.15, 0.008); g.add(plate);
  const btnM = new THREE.MeshStandardMaterial({ color: 0x222222, emissive: 0xffb050, emissiveIntensity: 1.2, roughness: 0.3 });
  for (const y of [1.08, 1.22]) { const b = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.01, 24), btnM); b.rotation.x = Math.PI / 2; b.position.set(doorW / 2 + fr + 0.25, y, 0.018); g.add(b); }

  const sign = lobbySign(); sign.scale.setScalar(0.75); sign.position.set(0, 3.02, 0.01); g.add(sign);
  // sliding doors
  const doors = [];
  const dw = doorW / 2 + 0.03;
  for (const sx of [-1, 1]) {
    const d = slab(dw, doorH, 0.04, steelM, 0.5); d.userData.closedX = sx * dw / 2; d.userData.openX = sx * (dw / 2 + dw - 0.04); d.position.set(d.userData.closedX, doorH / 2, -0.15); g.add(d); doors.push(d);
  }
  // cab
  const cab = new THREE.Group(); cab.position.set(0, 0, -0.17); g.add(cab);
  const cf = slab(cabW, 0.06, cabD, pbr('Marble006', [1, 1], { roughness: 0.4 }), 1); cf.position.set(0, -0.03, -cabD / 2); cab.add(cf);
  const cc = slab(cabW, 0.06, cabD, ceilM); cc.position.set(0, 2.45, -cabD / 2); cab.add(cc);
  for (const sx of [-1, 1]) { const w = slab(0.05, 2.45, cabD, cabWoodM, 1.2); w.position.set(sx * cabW / 2, 1.225, -cabD / 2); cab.add(w); }
  const back = slab(cabW, 2.45, 0.05, cabWoodM, 1.2); back.position.set(0, 1.225, -cabD); cab.add(back);
  const mirror = new THREE.Mesh(new THREE.PlaneGeometry(cabW - 0.3, 1.3), new THREE.MeshStandardMaterial({ color: 0x9aa3a8, metalness: 1, roughness: 0.05, envMapIntensity: 1.6 }));
  mirror.position.set(0, 1.5, -cabD + 0.03); cab.add(mirror);
  for (const z of [-cabD + 0.06]) { const r = slab(cabW - 0.2, 0.04, 0.04, steelM, 0.3); r.position.set(0, 0.95, z); cab.add(r); }
  for (const sx of [-1, 1]) { const r = slab(0.04, 0.04, cabD - 0.2, steelM, 0.3); r.position.set(sx * (cabW / 2 - 0.06), 0.95, -cabD / 2); cab.add(r); }
  const panelM = new THREE.MeshStandardMaterial({ color: 0xfff1d8, emissive: 0xfff1d8, emissiveIntensity: 0.8, toneMapped: true });
  const cpan = new THREE.Mesh(new THREE.PlaneGeometry(cabW - 0.4, cabD - 0.4), panelM); cpan.rotation.x = Math.PI / 2; cpan.position.set(0, 2.415, -cabD / 2); cab.add(cpan);
  const cabLight = new RectAreaLight(0xffe2b8, 9, cabW - 0.4, cabD - 0.4); cabLight.position.set(0, 2.4, -cabD / 2); cabLight.lookAt(0, 0, -cabD / 2); cab.add(cabLight);
  const cabFill = new THREE.PointLight(0xffd9a8, 1.2, 4, 2); cabFill.position.set(0, 2.1, -0.8); cab.add(cabFill);

  // ceiling light panels down the hall
  const lights = [];
  const lpM = new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xfff0d6, emissiveIntensity: 0.6 });
  for (const z of [2.2, 6.4, 10.6, 14.8]) {
    const p = new THREE.Mesh(new THREE.PlaneGeometry(1.2, 1.2), lpM); p.rotation.x = Math.PI / 2; p.position.set(0, H - 0.005, z); g.add(p);
    const l = new RectAreaLight(0xffe6c4, 5, 1.2, 1.2); l.position.set(0, H - 0.01, z); l.lookAt(0, 0, z); g.add(l); lights.push(l);
  }
  // wall sconces (warm pools on the walls)
  const scM = new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xffc98a, emissiveIntensity: 0.7 });
  for (const sx of [-1, 1]) for (const z of [4.3, 8.5, 12.7]) {
    const s = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.09, 0.28, 24), scM); s.position.set(sx * (W / 2 - 0.1), 2.15, z); g.add(s);
    const pl = new THREE.PointLight(0xffb870, 1.0, 3.5, 2); pl.position.set(sx * (W / 2 - 0.25), 2.15, z); g.add(pl);
  }

  // props
  const [coffee, bench, plant, clock, news] = await Promise.all(['coffee4', 'bench9', 'plant', 'clock', 'news3'].map((n) => load(`assets/models/${n}.glb`)));
  const cof = fit(coffee.scene, { h: 1.75 }); cof.position.set(W / 2 - 0.4, 0, L.coffeeZ); cof.rotation.y = -Math.PI / 2; g.add(cof);
  const ben = fit(bench.scene, { w: 1.8 }); ben.scale.y = 1.2; ben.position.set(-W / 2 + 0.45, 0, L.benchZ); ben.rotation.y = Math.PI / 2; g.add(ben);
  for (const [x, z] of [[-W / 2 + 0.5, 0.6], [W / 2 - 0.5, 0.6], [-W / 2 + 0.5, 16.3]]) { const p = fit(plant.scene.clone(true), { h: 1.5 }); p.position.set(x, 0, z); g.add(p); }
  const clk = fit(clock.scene, { w: 0.42 }); clk.rotation.y = Math.PI / 2; clk.position.set(-W / 2 + 0.03, 2.35, 6.2); g.add(clk);
  const paper = fit(news.scene, { w: 0.42 }); paper.position.set(-W / 2 + 0.45, 0.47, L.benchZ + 0.6); paper.rotation.y = 0.3; g.add(paper);

  return {
    group: g, sign, plants: [], doors, cab, cabLight, cabFill, panelM, lights, coffee: cof, bench: ben, paper,
    setDoors(k) { for (const d of doors) d.position.x = d.userData.closedX + (d.userData.openX - d.userData.closedX) * k; },
  };
}

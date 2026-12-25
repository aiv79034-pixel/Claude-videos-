// Street + town valley: road along x in front of the cottage, street lamps (liftable), neighbour houses with
// emissive windows (they go dark), trees, fences, hills and painted mountains, gradient dusk sky with moon.
import * as THREE from 'three';
import { pbr, std, glow } from '../render/materials.js';
import { rbox, cyl, sph, streetLamp } from './props.js';
import { ink } from '../render/outline.js';
import { rng } from '../core/time.js';

const at = (m, x, y, z, ry = 0) => { m.position.set(x, y, z); m.rotation.y = ry; return m; };
export const LAMP_X = [-1.85, 0.05, 4.5, 9, 13.5, 18, 22.5, -6, -10.5, -15];
export const LAMP_Z = 3.4;

export function buildSky(scene) {
  const u = { top: { value: new THREE.Color(0x1b2a5e) }, mid: { value: new THREE.Color(0x6a5d9c) }, hor: { value: new THREE.Color(0xf0a07a) }, night: { value: 0 } };
  const m = new THREE.ShaderMaterial({
    uniforms: u, side: THREE.BackSide, depthWrite: false,
    vertexShader: `varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
    fragmentShader: `uniform vec3 top, mid, hor; uniform float night; varying vec3 vP;
      float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)))*43758.5453); }
      void main(){ float y = vP.y; vec3 c = mix(hor, mid, smoothstep(-0.02, 0.18, y)); c = mix(c, top, smoothstep(0.15, 0.6, y));
        // stars fade in with night
        vec2 g = floor(vec2(atan(vP.z, vP.x) * 260.0, y * 420.0)); float s = step(0.9975, h(g)) * smoothstep(0.12, 0.4, y) * night;
        c += vec3(s) * 0.9; gl_FragColor = vec4(c, 1.0); }`,
  });
  const sky = new THREE.Mesh(new THREE.SphereGeometry(400, 32, 16), m); sky.userData.noInk = true; sky.frustumCulled = false;
  scene.add(sky);
  const moon = new THREE.Mesh(new THREE.SphereGeometry(5, 24, 16), new THREE.MeshBasicMaterial({ color: 0xfff3d6 }));
  moon.position.set(-60, 70, -260); moon.userData.noInk = true; scene.add(moon);
  return { sky, u, moon };
}

function cottage(r, wallC, roofC, winMat) {
  const g = new THREE.Group();
  const w = 3.2 + r() * 1.6, d = 3 + r() * 1.2, h = 2.4 + r() * 1.3;
  g.add(at(rbox(w, h, d, std(wallC, 0.85), 0.04), 0, h / 2, 0));
  const roofM = std(roofC, 0.8);
  for (const s of [1, -1]) { const p = rbox(w + 0.4, 0.12, d * 0.62, roofM, 0.02); p.position.set(0, h + 0.55, s * d * 0.25); p.rotation.x = s * 0.6; g.add(p); }
  const sh = new THREE.Shape([new THREE.Vector2(-d / 2, 0), new THREE.Vector2(d / 2, 0), new THREE.Vector2(0, 1.05)]);
  for (const s of [1, -1]) { const gb = new THREE.Mesh(new THREE.ExtrudeGeometry(sh, { depth: 0.1, bevelEnabled: false }), std(wallC, 0.85)); gb.rotation.y = Math.PI / 2; gb.position.set(s * (w / 2) - 0.05, h, 0); g.add(gb); }
  // windows (front face +z) — warm emissive, shared material so the whole town dims together
  const nw = w > 4 ? 3 : 2;
  for (let i = 0; i < nw; i++) {
    const x = (i - (nw - 1) / 2) * (w / nw);
    g.add(at(rbox(0.7, 0.8, 0.08, std(0xf3ede2, 0.6), 0.02), x, h * 0.55, d / 2 + 0.02));
    const pane = new THREE.Mesh(new THREE.PlaneGeometry(0.56, 0.66), winMat); pane.position.set(x, h * 0.55, d / 2 + 0.065); pane.userData.noInk = true; g.add(pane);
  }
  g.add(at(rbox(0.8, 1.6, 0.08, std(0x7a4a2e, 0.6), 0.02), w / 2 - 0.7, 0.8, d / 2 + 0.02));
  if (r() > 0.4) g.add(at(rbox(0.4, 0.9, 0.4, std(0xa86a50, 0.8), 0.02), -w / 4, h + 0.9, -d / 6));
  return g;
}

function mountainGeo(rad, hgt, r) { // faceted, irregular peak
  const g = new THREE.ConeGeometry(rad, hgt, 18, 6); const p = g.attributes.position; const seed = r() * 100;
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i); const a = Math.atan2(z, x);
    const k = 1 + 0.22 * Math.sin(a * 3 + seed) + 0.12 * Math.sin(a * 7 + seed * 2) + 0.08 * Math.sin(y * 0.3 + a * 5);
    const top = y > hgt / 2 - 1e-3 ? 0 : 1; p.setXYZ(i, x * k, y + top * 0.06 * hgt * Math.sin(a * 4 + seed), z * k); }
  g.computeVertexNormals(); return g;
}
function tree(r, leafM, trunkM) {
  const g = new THREE.Group(); const s = 0.8 + r() * 0.7;
  g.add(at(cyl(0.09 * s, 0.14 * s, 1.4 * s, trunkM, 8), 0, 0.7 * s, 0));
  for (let i = 0; i < 4; i++) { const b = sph((0.65 - i * 0.08) * s, leafM, 14, 10); b.position.set((r() - 0.5) * 0.5 * s, (1.5 + i * 0.42) * s, (r() - 0.5) * 0.5 * s); g.add(b); }
  return g;
}
function pine(r, m, trunkM) {
  const g = new THREE.Group(); const s = 0.9 + r() * 0.9;
  g.add(at(cyl(0.08 * s, 0.1 * s, 0.6 * s, trunkM, 6), 0, 0.3 * s, 0));
  for (let i = 0; i < 3; i++) { const c = new THREE.Mesh(new THREE.ConeGeometry((0.9 - i * 0.22) * s, 1.1 * s, 9), m); c.position.y = (0.9 + i * 0.6) * s; c.castShadow = true; g.add(c); }
  return g;
}

export function buildTown(scene) {
  const out = {}; const r = rng(42);
  const g = new THREE.Group(); scene.add(g);
  // ground: grass everywhere, road + sidewalk + kerb
  const grass = pbr('Grass004', { color: 0x9fbf78, repeat: [60, 60], normal: 0.5 });
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), grass); ground.rotation.x = -Math.PI / 2; ground.position.y = -0.16; ground.receiveShadow = true; ground.userData.noInk = true; g.add(ground);
  // valley slope behind the town (houses/trees climb it)
  const slope = new THREE.Mesh(new THREE.PlaneGeometry(400, 60), grass); slope.rotation.x = -Math.PI / 2 + Math.atan(0.18); slope.position.set(0, -0.14 + 25 * 0.18 * 0.985, -35); slope.receiveShadow = true; slope.userData.noInk = true; g.add(slope);
  // garden plot around the cottage (raised to floor level)
  g.add(at(rbox(16, 0.2, 7.2, grass, 0.02), -0.3, -0.16, -0.8));
  const road = pbr('Asphalt026B', { color: 0x8c8a92, repeat: [30, 2], normal: 0.4 });
  const rd = new THREE.Mesh(new THREE.PlaneGeometry(120, 5), road); rd.rotation.x = -Math.PI / 2; rd.position.set(0, -0.13, 6.6); rd.receiveShadow = true; rd.userData.noInk = true; g.add(rd);
  const walk = pbr('Asphalt026B', { color: 0xe6dccb, repeat: [60, 1], normal: 0.3 });
  g.add(at(rbox(120, 0.12, 1.6, walk, 0.01), 0, -0.1, 3.7));
  g.add(at(rbox(120, 0.12, 1.6, walk, 0.01), 0, -0.1, 9.9));
  // dashed centre line
  for (let x = -60; x < 60; x += 3) { const l = new THREE.Mesh(new THREE.PlaneGeometry(1.4, 0.12), std(0xf1e6c8, 0.7)); l.rotation.x = -Math.PI / 2; l.position.set(x, -0.125, 6.6); l.userData.noInk = true; g.add(l); }
  // garden path from cottage to sidewalk + picket fence
  g.add(at(rbox(1.0, 0.06, 3.0, walk, 0.01), -0.9, -0.05, 1.6));
  const fenceM = std(0xf3ede2, 0.7);
  for (let x = -7; x <= 6.5; x += 0.35) { if (Math.abs(x + 0.9) < 0.6) continue; g.add(at(rbox(0.08, 0.75, 0.04, fenceM, 0.015), x, 0.3, 2.5)); }
  for (const y of [0.15, 0.5]) { g.add(at(rbox(6.0, 0.06, 0.03, fenceM, 0.01), -4.4, y, 2.48)); g.add(at(rbox(7.3, 0.06, 0.03, fenceM, 0.01), 3.0, y, 2.48)); }
  // mailbox + bushes + flowers in the garden
  const mb = new THREE.Group(); at(mb, 0.1, 0, 2.2); g.add(mb);
  mb.add(at(rbox(0.06, 1.0, 0.06, std(0x6b4a2e, 0.7), 0.01), 0, 0.5, 0)); mb.add(at(rbox(0.25, 0.22, 0.4, std(0x2d65c4, 0.5), 0.08), 0, 1.05, 0));
  const bushM = std(0x4f8a44, 0.75);
  for (const [x, z, s] of [[-4.6, 1.6, 0.6], [-5.6, 0.2, 0.75], [4.2, 1.8, 0.55], [5.4, 0.6, 0.7], [-3.4, 2.3, 0.45], [2.4, 2.3, 0.5]]) { const b = sph(s, bushM, 14, 10); b.scale.y = 0.75; b.position.set(x, s * 0.5, z); g.add(b); }
  const flowerC = [0xe3483b, 0xf2b51b, 0xf5f1ea, 0xd66fb0];
  for (let i = 0; i < 40; i++) { const f = sph(0.045, std(flowerC[i % 4], 0.6), 8, 6); f.position.set(-6.5 + r() * 13, 0.1, 1.0 + r() * 1.6); if (Math.abs(f.position.x + 0.9) < 0.7) continue; f.userData.noInk = true; g.add(f); }

  // street lamps (each liftable)
  out.lamps = LAMP_X.map((x) => { const l = streetLamp(); l.position.set(x, -0.04, LAMP_Z); g.add(l); return l; });

  // neighbour cottages: shared window material so "the whole town goes dark" is one uniform
  const winMat = glow(0xffb866, 2.2); out.winMat = winMat;
  const walls = [0xe9d6b8, 0xd7e0cf, 0xf0c9b0, 0xc9d8e6, 0xefe3c4, 0xe2c2c8];
  const roofs = [0xb2533f, 0x6f8a9e, 0x8a5a44, 0x4f6f5a, 0xc07a3e];
  const spots = [];
  for (const x of [-13, -22, 9.5, 18, 27, -31]) spots.push([x, -1.6, 0]);              // same side
  for (const x of [-26, -17, -8, 1, 10, 19, 28]) spots.push([x, 14.5, Math.PI]);        // across the road
  for (let i = 0; i < 26; i++) spots.push([-60 + i * 4.8 + r() * 2, -14 - r() * 30, (r() - 0.5) * 0.6]); // up the valley
  out.houses = spots.map(([x, z, ry], i) => { const h = cottage(r, walls[i % walls.length], roofs[i % roofs.length], winMat); at(h, x, -0.14 + (z < -10 ? (-z - 10) * 0.18 : 0), z, ry); g.add(h); return h; });
  // trees: round + pines, more on the hillside
  const leaf = std(0x5c9a4c, 0.8), leaf2 = std(0x7aae55, 0.8), pineM = std(0x3f7a52, 0.8), trunk = std(0x6b4a2e, 0.8);
  for (let i = 0; i < 70; i++) {
    const x = -55 + r() * 110, z = r() > 0.35 ? -8 - r() * 45 : 12 + r() * 10;
    if (z > 11 && z < 18 && (x % 9 + 9) % 9 < 4) continue;
    const t = r() > 0.5 ? tree(r, r() > 0.5 ? leaf : leaf2, trunk) : pine(r, pineM, trunk);
    at(t, x, -0.14 + (z < -10 ? (-z - 10) * 0.18 : 0), z); g.add(t);
  }
  for (const [x, z] of [[-6.5, -4.2], [5.2, -4.6], [-8, 1.4], [7.6, 1.2]]) { const t = tree(r, leaf, trunk); at(t, x, -0.06, z); g.add(t); }
  // hills (soft green mounds) + painted mountains far away
  const hillM = std(0x6f9e5a, 0.95);
  for (let i = 0; i < 9; i++) { const h = sph(18 + r() * 14, hillM, 28, 14); h.scale.y = 0.35; h.position.set(-80 + i * 20, -4, -55 - r() * 20); h.userData.noInk = true; h.receiveShadow = true; g.add(h); }
  const mtnM = std(0x8a90b8, 0.95), snow = std(0xf2f0f6, 0.9);
  for (let i = 0; i < 7; i++) {
    const hgt = 40 + r() * 35, m = new THREE.Mesh(mountainGeo(30 + r() * 15, hgt, r), mtnM); m.position.set(-120 + i * 40, hgt / 2 - 8, -150 - r() * 30); m.rotation.y = r(); g.add(m);
    const c = new THREE.Mesh(mountainGeo(10, hgt * 0.3, r), snow); c.position.set(m.position.x, m.position.y + hgt * 0.37, m.position.z); c.rotation.y = m.rotation.y; g.add(c);
    m.userData.noInk = c.userData.noInk = true;
  }
  ink(g, 3.6);
  g.traverse((m) => { if (m.isMesh && !m.userData.isHull && m !== ground) { m.castShadow = true; m.receiveShadow = true; } });
  out.group = g;
  return out;
}

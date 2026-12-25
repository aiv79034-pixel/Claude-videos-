// Reusable props. All are built at real-world scale (metres), rounded edges so ink hulls stay clean.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { std, pbr, canvasTex, glow } from '../render/materials.js';

export const rbox = (w, h, d, mat, r = 0.03, seg = 3) => {
  const m = new THREE.Mesh(new RoundedBoxGeometry(w, h, d, seg, Math.min(r, w / 2.1, h / 2.1, d / 2.1)), mat);
  m.castShadow = true; m.receiveShadow = true; return m;
};
export const cyl = (rt, rb, h, mat, seg = 20) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg), mat); m.castShadow = m.receiveShadow = true; return m; };
export const sph = (r, mat, ws = 20, hs = 14) => { const m = new THREE.Mesh(new THREE.SphereGeometry(r, ws, hs), mat); m.castShadow = m.receiveShadow = true; return m; };
const at = (m, x, y, z) => { m.position.set(x, y, z); return m; };

// ---------------- Fridge (the co-star) ----------------
// origin at floor centre of its back; door hinged on the left (from the front). Exposes .door pivot, .light.
export function fridge() {
  const g = new THREE.Group();
  const body = std(0xbfe0dc, 0.38, 0.05); // retro mint enamel
  const W = 0.78, H = 1.72, D = 0.7;
  const shell = rbox(W, H, D, body, 0.09, 4); at(shell, 0, H / 2 + 0.06, 0); g.add(shell);
  for (const x of [-0.3, 0.3]) for (const z of [-0.26, 0.26]) g.add(at(cyl(0.03, 0.03, 0.07, std(0x333333, 0.5)), x, 0.035, z));
  // interior cavity (visible when door opens): bright liner, shelves, food
  const liner = std(0xf4f7f6, 0.5);
  const cav = new THREE.Group(); cav.position.set(0, 0.06, D / 2 - 0.02); g.add(cav);
  const back = rbox(W - 0.12, H - 0.16, 0.02, liner, 0.005); at(back, 0, H / 2, -0.55); cav.add(back);
  const shelfM = new THREE.MeshPhysicalMaterial({ color: 0xdff3f5, roughness: 0.05, transmission: 0, opacity: 0.85, transparent: true });
  for (const y of [0.45, 0.85, 1.22]) cav.add(at(rbox(W - 0.14, 0.015, 0.5, shelfM, 0.005), 0, y, -0.29));
  // food: milk carton, jars, cheese wedge, eggs, bottle, a lone lemon
  const milk = new THREE.Group(); g.userData.milk = milk;
  const carton = rbox(0.1, 0.22, 0.1, std(0xf7f5ee, 0.6), 0.01); carton.position.y = 0.11; milk.add(carton);
  const roof = new THREE.Mesh(new THREE.CylinderGeometry(0.0, 0.075, 0.06, 4), std(0x4a8fd8, 0.6)); roof.rotation.y = Math.PI / 4; roof.position.y = 0.25; milk.add(roof);
  const band = rbox(0.102, 0.06, 0.102, std(0x4a8fd8, 0.6), 0.005); band.position.y = 0.15; milk.add(band);
  milk.position.set(-0.18, 0.86, -0.25); cav.add(milk);
  cav.add(at(cyl(0.05, 0.05, 0.12, std(0xd9442e, 0.4)), 0.12, 0.53, -0.3));
  cav.add(at(cyl(0.045, 0.045, 0.1, std(0x6bb04a, 0.4)), -0.05, 0.51, -0.35));
  const cheese = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.07, 3, 1, false, 0, Math.PI / 2), std(0xf3c33c, 0.6)); cheese.castShadow = true; at(cheese, 0.1, 0.9, -0.3); cav.add(cheese);
  for (let i = 0; i < 4; i++) { const e = sph(0.025, std(0xf2e8d8, 0.5), 12, 10); e.scale.y = 1.25; at(e, -0.2 + i * 0.06, 1.25, -0.2); cav.add(e); }
  cav.add(at(cyl(0.035, 0.04, 0.26, std(0x3f7f6a, 0.2, 0, { transparent: true, opacity: 0.9 })), 0.2, 1.36, -0.3));
  const lemon = sph(0.04, std(0xf2d64b, 0.5), 14, 10); lemon.scale.set(1.25, 1, 1); at(lemon, -0.15, 0.27, -0.3); cav.add(lemon);
  // light panel (emissive) inside top
  const lamp = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.02, 0.08), glow(0xdff4ff, 0)); lamp.position.set(0, H - 0.18, -0.15); cav.add(lamp); lamp.userData.noInk = true;
  g.userData.lamp = lamp;
  // door pivot at left front edge
  const piv = new THREE.Group(); piv.position.set(-W / 2 + 0.02, 0.06, D / 2); g.add(piv);
  const door = rbox(W, H - 0.02, 0.07, body, 0.035, 4); at(door, W / 2 - 0.02, H / 2, 0.035); piv.add(door);
  const handle = rbox(0.035, 0.42, 0.05, std(0xdcdcdc, 0.25, 0.9), 0.015); at(handle, W - 0.12, H * 0.62, 0.1); piv.add(handle);
  const badge = rbox(0.16, 0.04, 0.01, std(0xc9a14a, 0.3, 0.8), 0.008); at(badge, W / 2, H - 0.18, 0.073); piv.add(badge);
  // door shelves (inside face)
  for (const y of [0.45, 0.95]) { const s = rbox(W - 0.18, 0.06, 0.08, std(0xeaf2f1, 0.5), 0.01); at(s, W / 2, y, -0.04); piv.add(s); }
  const doorLiner = rbox(W - 0.1, H - 0.14, 0.01, liner, 0.004); at(doorLiner, W / 2, H / 2, -0.001); piv.add(doorLiner);
  // magnets + a drawing on the door (personality)
  const art = canvasTex(256, 320, (c, w, h) => {
    c.fillStyle = '#fffdf6'; c.fillRect(0, 0, w, h);
    c.lineWidth = 9; c.lineCap = 'round'; c.strokeStyle = '#2d65c4';
    c.strokeRect(60, 110, 120, 150); c.beginPath(); c.moveTo(60, 160); c.lineTo(180, 160); c.stroke();
    c.strokeStyle = '#f2b51b'; c.beginPath(); c.arc(200, 70, 30, 0, 7); c.stroke();
    c.strokeStyle = '#e3483b'; c.beginPath(); c.arc(95, 200, 12, 0, 7); c.arc(145, 200, 12, 0, 7); c.stroke();
    c.beginPath(); c.moveTo(90, 235); c.quadraticCurveTo(120, 255, 150, 235); c.stroke();
  });
  const paper = new THREE.Mesh(new THREE.PlaneGeometry(0.2, 0.25), new THREE.MeshStandardMaterial({ map: art, roughness: 0.9 }));
  paper.position.set(0.3, 1.1, 0.072); paper.rotation.z = 0.06; piv.add(paper); paper.userData.noInk = true;
  for (const [x, y, c] of [[0.3, 1.21, 0xe3483b], [0.55, 0.7, 0xf2b51b], [0.2, 0.62, 0x2d65c4]]) { const mg = sph(0.022, std(c, 0.3)); mg.scale.z = 0.5; at(mg, x, y, 0.08); piv.add(mg); }
  g.userData.door = piv;
  // cord + plug (unplugging gag hidden: cord stretches when dragged)
  g.userData.size = { W, H, D };
  return g;
}

// ---------------- Pendant bulb ----------------
export function pendant(len = 0.55) {
  const g = new THREE.Group();
  const rose = cyl(0.06, 0.07, 0.03, std(0xf0ece4, 0.6)); rose.position.y = -0.015; g.add(rose);
  const cord = cyl(0.006, 0.006, len, std(0x2a2522, 0.6), 6); cord.position.y = -len / 2; g.add(cord);
  const cap = cyl(0.03, 0.03, 0.06, std(0xb08a4c, 0.35, 0.8)); cap.position.y = -len - 0.03; g.add(cap);
  const glass = new THREE.MeshStandardMaterial({ color: 0xfff6e6, emissive: 0xffc77a, emissiveIntensity: 0, roughness: 0.2, transparent: true, opacity: 0.92 });
  const bulb = sph(0.065, glass, 24, 18); bulb.scale.y = 1.2; bulb.position.y = -len - 0.12; g.add(bulb);
  const fil = new THREE.Mesh(new THREE.TorusGeometry(0.018, 0.003, 6, 16, Math.PI), glow(0xffb050, 0)); fil.position.y = -len - 0.11; g.add(fil);
  [glass, fil.material].forEach(() => {});
  bulb.userData.noInk = false; fil.userData.noInk = true;
  g.userData = { glass, fil: fil.material, bulbY: -len - 0.12 };
  return g;
}

// ---------------- Light switch (rocker) ----------------
export function lightSwitch() {
  const g = new THREE.Group();
  g.add(rbox(0.1, 0.15, 0.02, std(0xf7f3ea, 0.45), 0.014));
  const rocker = rbox(0.045, 0.08, 0.024, std(0xffffff, 0.35), 0.01); rocker.position.z = 0.016; g.add(rocker);
  const led = new THREE.MeshStandardMaterial({ color: 0x331a00, emissive: 0xff9a2a, emissiveIntensity: 0, roughness: 0.4 });
  const dot = sph(0.007, led, 10, 8); dot.position.set(0, 0.058, 0.012); dot.userData.noInk = true; g.add(dot);
  g.userData.rocker = rocker; g.userData.led = led; // rotation.x: +0.3 = off (bottom pressed), -0.3 = on
  return g;
}

// ---------------- Street lamp (liftable; origin at base) ----------------
export function streetLamp() {
  const g = new THREE.Group();
  const iron = std(0x2b3a36, 0.55, 0.6);
  g.add(at(cyl(0.12, 0.16, 0.35, iron, 12), 0, 0.175, 0));
  g.add(at(cyl(0.05, 0.07, 3.4, iron, 12), 0, 1.9, 0));
  g.add(at(cyl(0.08, 0.08, 0.06, iron, 12), 0, 0.8, 0));
  // lantern head
  const head = new THREE.Group(); head.position.y = 3.65; g.add(head);
  head.add(at(cyl(0.05, 0.16, 0.1, iron, 6), 0, 0.33, 0));
  const glassM = new THREE.MeshStandardMaterial({ color: 0x111111, emissive: 0xffc070, emissiveIntensity: 3, roughness: 0.3 });
  const lant = cyl(0.15, 0.1, 0.3, glassM, 6); lant.position.y = 0.13; head.add(lant);
  head.add(at(cyl(0.11, 0.11, 0.05, iron, 6), 0, -0.04, 0));
  const top = new THREE.Mesh(new THREE.ConeGeometry(0.22, 0.14, 6), iron); top.position.y = 0.34; top.castShadow = true; head.add(top);
  head.add(at(sph(0.03, iron), 0, 0.43, 0));
  g.userData = { glassM, headY: 3.78 };
  return g;
}

// ---------------- Electricity meter (spinning disc gag) ----------------
export function meter() {
  const g = new THREE.Group();
  g.add(rbox(0.36, 0.5, 0.16, std(0x8d9a9b, 0.45, 0.5), 0.03));
  const glassF = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.13, 0.08, 28), new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.05, transmission: 0.9, thickness: 0.02, transparent: true, opacity: 0.35 }));
  glassF.rotation.x = Math.PI / 2; glassF.position.set(0, 0.05, 0.1); glassF.userData.noInk = true; g.add(glassF);
  const face = new THREE.Mesh(new THREE.CircleGeometry(0.12, 32), new THREE.MeshStandardMaterial({
    map: canvasTex(256, 256, (c, w, h) => {
      c.fillStyle = '#f4efe2'; c.fillRect(0, 0, w, h); c.fillStyle = '#222';
      for (let i = 0; i < 5; i++) { c.fillRect(38 + i * 38, 70, 30, 42); }
      c.fillStyle = '#f4efe2'; c.font = 'bold 30px sans-serif'; ['0', '4', '7', '1', '9'].forEach((d, i) => c.fillText(d, 45 + i * 38, 102));
      c.fillStyle = '#c33'; c.fillRect(40, 150, 176, 6);
    }), roughness: 0.6 }));
  face.position.set(0, 0.05, 0.081); face.userData.noInk = true; g.add(face);
  const disc = new THREE.Group(); disc.position.set(0, -0.02, 0.085); g.add(disc);
  const d = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.008, 32), std(0xb9c2c4, 0.25, 0.9)); d.rotation.x = Math.PI / 2; disc.add(d);
  const mark = rbox(0.06, 0.018, 0.01, std(0xd23a2a, 0.5), 0.003); mark.position.set(0.05, 0, 0.006); disc.add(mark);
  g.userData.disc = disc;
  // conduit going up
  g.add(at(cyl(0.025, 0.025, 0.8, std(0x6d7778, 0.5, 0.5), 10), 0, 0.65, 0));
  return g;
}

// ---------------- Book (opened, held) ----------------
export function book() {
  const g = new THREE.Group();
  const coverM = std(0xc8463a, 0.7);
  const pages = canvasTex(256, 192, (c, w, h) => {
    c.fillStyle = '#fbf6ea'; c.fillRect(0, 0, w, h); c.fillStyle = '#8b8378';
    for (let s = 0; s < 2; s++) for (let i = 0; i < 9; i++) c.fillRect(14 + s * 128, 22 + i * 17, 96 - (i % 3) * 14, 6);
    c.fillStyle = '#d8cfbf'; c.fillRect(126, 0, 4, h);
  });
  for (const s of [-1, 1]) {
    const p = new THREE.Group(); p.rotation.z = s * 0.16; g.add(p);
    const cv = rbox(0.17, 0.008, 0.23, coverM, 0.003); cv.position.set(s * 0.085, -0.004, 0); p.add(cv);
    const pg = rbox(0.16, 0.012, 0.22, std(0xfbf6ea, 0.9), 0.003); pg.position.set(s * 0.082, 0.006, 0); p.add(pg);
  }
  const top = new THREE.Mesh(new THREE.PlaneGeometry(0.33, 0.215), new THREE.MeshStandardMaterial({ map: pages, roughness: 0.9 }));
  top.rotation.x = -Math.PI / 2; top.position.y = 0.0135 + 0.012; top.userData.noInk = true; g.add(top);
  return g;
}

// ---------------- Accessories / FX ----------------
export function sunglasses() {
  const g = new THREE.Group(); const m = std(0x0c0c10, 0.15, 0.3); const fr = std(0x111111, 0.4);
  for (const s of [-1, 1]) { const l = rbox(0.12, 0.08, 0.02, m, 0.03); l.position.set(0.078 * s, 0, 0); g.add(l); }
  const br = rbox(0.05, 0.015, 0.015, fr, 0.005); br.position.y = 0.02; g.add(br);
  for (const s of [-1, 1]) { const arm = rbox(0.012, 0.012, 0.2, fr, 0.004); arm.position.set(0.14 * s, 0.015, -0.1); g.add(arm); }
  return g;
}
export function nightcap(stripeMat) {
  const g = new THREE.Group();
  const cg = new THREE.ConeGeometry(0.2, 0.5, 24, 10, true); const cp = cg.attributes.position; for (let i = 0; i < cp.count; i++) { const y = cp.getY(i) + 0.25; cp.setX(i, cp.getX(i) + y * y * 0.9); } cg.computeVertexNormals(); const c = new THREE.Mesh(cg, stripeMat); c.position.y = 0.25; c.castShadow = true; g.add(c);
  const brim = new THREE.Mesh(new THREE.TorusGeometry(0.2, 0.035, 8, 24), std(0xf3ede2, 0.9)); brim.rotation.x = Math.PI / 2; g.add(brim);
  const pom = sph(0.06, std(0xf3ede2, 0.95), 12, 10); pom.position.set(0.23, 0.5, 0); g.add(pom);
  return g;
}
// Puff particles (dust / steam / smoke): fixed pool, animated as a pure function of time since spawn.
export class Puffs {
  constructor(parent, color, n = 10, opacity = 0.8) {
    this.g = new THREE.Group(); parent.add(this.g); this.items = [];
    let seed = n * 97 + 13; const r = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    for (let i = 0; i < n; i++) {
      const m = new THREE.Mesh(new THREE.SphereGeometry(1, 12, 8), new THREE.MeshStandardMaterial({ color, roughness: 1, transparent: true, opacity, depthWrite: false }));
      m.userData.noInk = true; m.visible = false; this.g.add(m);
      this.items.push({ m, dir: new THREE.Vector3(r() - 0.5, 0.4 + r(), r() - 0.5).normalize(), sp: 0.4 + r() * 0.8, size: 0.6 + r() * 0.8, delay: r() * 0.12 });
    }
    this.op = opacity;
  }
  // bursts: [[t0, x, y, z, scale, life]] — each burst gets its own slice of the pool
  update(t, bursts, rise = 0, per = 6) {
    this.items.forEach((it) => (it.m.visible = false));
    let idx = 0;
    for (const [t0, x, y, z, sc = 0.1, life = 0.9] of bursts) {
      for (let j = 0; j < per; j++) {
        const it = this.items[idx++ % this.items.length];
        const age = t - t0 - it.delay; if (age < 0 || age > life) continue;
        const u = age / life, m = it.m;
        m.visible = true;
        m.position.set(x + it.dir.x * it.sp * sc * 4 * Math.sqrt(u), y + it.dir.y * it.sp * sc * 3 * Math.sqrt(u) + rise * age, z + it.dir.z * it.sp * sc * 4 * Math.sqrt(u));
        m.scale.setScalar(sc * it.size * (0.4 + u * 1.2));
        m.material.opacity = this.op * (1 - u) * Math.min(1, u * 8);
      }
    }
  }
}
export { glow };

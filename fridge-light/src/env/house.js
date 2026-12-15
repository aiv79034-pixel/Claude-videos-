// Pip's cottage: dollhouse cut-away (front wall removed) with bedroom (x -4..0) and kitchen (x 0..3.4).
// Back wall z=-3, open front z=0, ceiling 2.6 m. Exterior shell, roof, side walls, meter on the east wall.
import * as THREE from 'three';
import { pbr, std, canvasTex } from '../render/materials.js';
import { rbox, cyl, sph, fridge, pendant, lightSwitch, meter } from './props.js';
import { ink } from '../render/outline.js';

const at = (m, x, y, z, ry = 0) => { m.position.set(x, y, z); m.rotation.y = ry; return m; };
export const HOUSE = { x0: -4, x1: 3.4, z0: -3, z1: 0, h: 2.6, door: [-2.0, -1.0] /* z-range of partition doorway */ };

function frame(w, h, mat) { // picture frame w/ canvas art
  const g = new THREE.Group();
  g.add(rbox(w, h, 0.03, std(0x6b4a2e, 0.6), 0.008));
  return g;
}

export function buildHouse(scene) {
  const H = HOUSE; const out = {};
  const g = new THREE.Group(); scene.add(g); out.group = g;

  // ---- materials ----
  const floorBed = pbr('WoodFloor041', { color: 0xd9a77a, repeat: [3, 2.2], normal: 0.5 });
  const tile = new THREE.MeshStandardMaterial({ roughness: 0.42, map: canvasTex(512, 512, (c, w, h) => {
    for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) { c.fillStyle = (i + j) % 2 ? '#f1e8d8' : '#c4553c'; c.fillRect(i * 64, j * 64, 64, 64); }
    c.strokeStyle = 'rgba(80,50,40,0.25)'; c.lineWidth = 2; for (let i = 0; i <= 8; i++) { c.beginPath(); c.moveTo(i * 64, 0); c.lineTo(i * 64, h); c.stroke(); c.beginPath(); c.moveTo(0, i * 64); c.lineTo(w, i * 64); c.stroke(); }
  }, [1.7, 1.5]) });
  const wallBed = pbr('PaintedPlaster017', { color: 0x6f9fae, repeat: [2, 1.4], normal: 0.25 });   // dusty teal
  const wallKit = pbr('PaintedPlaster017', { color: 0xe9c98f, repeat: [2, 1.4], normal: 0.25 });   // butter yellow
  const ext = pbr('Plaster001', { color: 0xe7d6bd, repeat: [3, 1.5], normal: 0.4 });
  const trim = std(0xf3ede2, 0.55);
  const wood = pbr('Wood066', { color: 0xb07a4c, repeat: [1, 1], normal: 0.4 });
  const roofM = pbr('RoofingTiles013A', { color: 0xffb595, repeat: [4, 2], normal: 0.6 });
  const brick = pbr('Bricks059', { color: 0xd09a80, repeat: [3, 1], normal: 0.5 });
  out.mats = { wallBed, wallKit };

  // ---- shell ----
  const T = 0.18;
  const floorB = at(rbox(4, 0.12, 3, floorBed, 0.01), -2, -0.06, -1.5); g.add(floorB);
  const floorK = at(rbox(3.4, 0.12, 3, tile, 0.01), 1.7, -0.06, -1.5); g.add(floorK);
  // foundation plinth (brick) all round
  const plinth = at(rbox(7.4 + 2 * T, 0.45, 3 + T + 0.04, brick, 0.02), -0.3, -0.33, -1.5 - T / 2); g.add(plinth);
  // back walls (separate colours per room) with window holes via segments
  const wall = (x, z, w, h, d, m, y = h / 2) => { const b = at(rbox(w, h, d, m, 0.01, 1), x, y, z); g.add(b); return b; };
  // bedroom back wall with window (x -3.3..-2.1, y 1.0..2.0)
  wall(-3.65, H.z0 - T / 2, 0.7, H.h, T, wallBed);
  wall(-1.05, H.z0 - T / 2, 2.1, H.h, T, wallBed);
  wall(-2.7, H.z0 - T / 2, 1.2, 1.0, T, wallBed);
  wall(-2.7, H.z0 - T / 2, 1.2, 0.6, T, wallBed, 2.3);
  // kitchen back wall with window (x 0.4..1.4)
  wall(0.6, H.z0 - T / 2, 1.2, H.h, T, wallKit);
  wall(2.8, H.z0 - T / 2, 1.2, H.h, T, wallKit);
  wall(1.7, H.z0 - T / 2, 1.0, 1.1, T, wallKit);
  wall(1.7, H.z0 - T / 2, 1.0, 0.6, T, wallKit, 2.3);
  // side walls (cut at front)
  wall(H.x0 - T / 2, -1.5, T, H.h, 3 + T, wallBed);
  wall(H.x1 + T / 2, -1.5, T, H.h, 3 + T, wallKit);
  // partition with doorway (z -1.45..-0.45, height 2.05)
  wall(0, -2.5, 0.14, H.h, 1.0, wallBed);
  wall(0, -0.5, 0.14, H.h, 1.0, wallBed);
  wall(0, -1.5, 0.14, 0.55, 1.0, wallBed, 2.325);
  // door frame trim
  for (const z of [-2.0, -1.0]) g.add(at(rbox(0.2, 2.05, 0.06, trim, 0.01), 0, 1.025, z));
  g.add(at(rbox(0.2, 0.06, 1.06, trim, 0.01), 0, 2.07, -1.5));
  // exterior skins (behind / sides) so the house reads from outside
  const skin = (x, z, w, d) => at(rbox(w, H.h + 0.25, d, ext, 0.02, 1), x, (H.h + 0.25) / 2 - 0.12, z);
  g.add(skin(-0.3, H.z0 - T - 0.03, 7.4 + 2 * T + 0.06, 0.06));
  g.add(skin(H.x0 - T - 0.03, -1.5, 0.06, 3 + T + 0.06));
  g.add(skin(H.x1 + T + 0.03, -1.5, 0.06, 3 + T + 0.06));
  // ceiling slabs + cut-edge trim (the dollhouse section edge, painted cream)
  g.add(at(rbox(7.4 + 2 * T, 0.16, 3 + T, trim, 0.01), -0.3, H.h + 0.08, -1.5 - T / 2));
  // pitched roof (gable runs along x)
  const roof = new THREE.Group(); roof.position.set(-0.3, H.h + 0.16, -1.5 - T / 2); g.add(roof);
  for (const s of [1, -1]) {
    const p = rbox(8.3, 0.12, 2.35, roofM, 0.02); p.position.set(0, 0.62, s * 0.95); p.rotation.x = s * 0.62; roof.add(p);
  }
  const gableShape = new THREE.Shape([new THREE.Vector2(-1.8, 0), new THREE.Vector2(1.8, 0), new THREE.Vector2(0, 1.3)]);
  for (const s of [1, -1]) {
    const gab = new THREE.Mesh(new THREE.ExtrudeGeometry(gableShape, { depth: 0.12, bevelEnabled: false }), ext);
    gab.rotation.y = Math.PI / 2; gab.position.set(s * 3.95 - 0.06, 0, 0); gab.castShadow = true; roof.add(gab);
  }
  const chim = at(rbox(0.45, 1.2, 0.45, brick, 0.02), -2.2, 1.0, -0.6); roof.add(chim);
  roof.add(at(rbox(0.55, 0.08, 0.55, std(0x6b5a52, 0.7), 0.01), -2.2, 1.62, -0.6));
  // trim on the cut edge (front face of walls/ceiling) — reads like the reference's section line
  g.add(at(rbox(7.4 + 2 * T, 0.06, 0.04, std(0x2f2a2a, 0.7), 0.005), -0.3, H.h + 0.16, 0.0));
  // skirting boards
  g.add(at(rbox(4, 0.1, 0.03, trim, 0.008), -2, 0.05, H.z0 + 0.015));
  g.add(at(rbox(3.4, 0.1, 0.03, trim, 0.008), 1.7, 0.05, H.z0 + 0.015));

  // ---- windows (frames + glass + curtains) ----
  const glassM = new THREE.MeshPhysicalMaterial({ color: 0xbfd6ff, roughness: 0.05, transmission: 0.0, transparent: true, opacity: 0.18, metalness: 0 });
  const win = (cx, cy, w, h, curtain) => {
    const fr = new THREE.Group(); fr.position.set(cx, cy, H.z0 - T / 2); g.add(fr);
    for (const [x, y, ww, hh] of [[0, h / 2, w + 0.1, 0.08], [0, -h / 2, w + 0.16, 0.1], [-w / 2, 0, 0.07, h], [w / 2, 0, 0.07, h], [0, 0, 0.05, h], [0, 0, w, 0.05]]) fr.add(at(rbox(ww, hh, T + 0.04, trim, 0.012), x, y, 0));
    const gl = new THREE.Mesh(new THREE.PlaneGeometry(w, h), glassM); gl.userData.noInk = true; fr.add(gl);
    if (curtain) for (const s of [-1, 1]) {
      const cg = new THREE.Group(); cg.position.set(s * (w / 2 + 0.12), 0.1, T / 2 + 0.06); fr.add(cg);
      for (let i = 0; i < 4; i++) { const c = cyl(0.05, 0.07, h + 0.35, std(curtain, 0.9), 10); c.position.set(i * 0.06 * -s, 0, (i % 2) * 0.03); cg.add(c); }
      { const _m = at(cyl(0.015, 0.015, w + 0.7, std(0x6b4a2e, 0.5), 8), 0, h / 2 + 0.25, T / 2 + 0.06); _m.rotation.z = Math.PI / 2; fr.add(_m); }
    }
    return fr;
  };
  win(-2.7, 1.5, 1.2, 1.0, 0xd8664a);
  win(1.7, 1.65, 1.0, 0.8, 0x6d9c5a);

  // ---- bedroom furniture ----
  const bed = new THREE.Group(); at(bed, -3.0, 0, -2.0); g.add(bed); out.bed = bed;
  bed.add(at(rbox(1.15, 0.3, 2.0, wood, 0.03), 0, 0.25, 0));
  bed.add(at(rbox(1.2, 0.85, 0.08, wood, 0.03), 0, 0.42, -1.0));
  bed.add(at(rbox(1.2, 0.5, 0.08, wood, 0.03), 0, 0.3, 1.0));
  bed.add(at(rbox(1.05, 0.16, 1.9, std(0xf2ede4, 0.9), 0.06), 0, 0.46, 0));
  const duvet = rbox(1.12, 0.12, 1.3, pbr('Fabric045', { color: 0xe8a33d, repeat: [2, 2], normal: 0.6 }), 0.06); at(duvet, 0, 0.56, 0.3); bed.add(duvet); out.duvet = duvet;
  const pillow = rbox(0.62, 0.14, 0.36, std(0xfaf6ef, 0.9), 0.07); at(pillow, 0, 0.6, -0.72); pillow.rotation.x = 0.15; bed.add(pillow);
  // nightstand + alarm clock + glass of water
  const ns = at(rbox(0.45, 0.5, 0.4, wood, 0.03), -2.1, 0.25, -2.65); g.add(ns);
  const clock = new THREE.Group(); at(clock, -2.15, 0.56, -2.65); g.add(clock);
  { const _m = at(cyl(0.08, 0.08, 0.06, std(0xe3483b, 0.4), 20), 0, 0.08, 0); _m.rotation.x = Math.PI / 2; clock.add(_m); }
  for (const s of [-1, 1]) clock.add(at(sph(0.035, std(0xd9d9d9, 0.3, 0.8)), s * 0.06, 0.16, 0));
  // desk + chair + shelf + books + globe
  const desk = new THREE.Group(); at(desk, -0.95, 0, -2.6); g.add(desk);
  desk.add(at(rbox(1.2, 0.05, 0.6, wood, 0.01), 0, 0.75, 0));
  for (const x of [-0.55, 0.55]) for (const z of [-0.25, 0.25]) desk.add(at(rbox(0.05, 0.75, 0.05, wood, 0.01), x, 0.375, z));
  const globe = new THREE.Group(); at(globe, -0.35, 0.78, 0); desk.add(globe);
  globe.add(at(cyl(0.06, 0.08, 0.03, std(0x6b4a2e, 0.5), 14), 0, 0.015, 0));
  globe.add(at(sph(0.12, std(0x4c8fd6, 0.5), 24, 16), 0, 0.2, 0));
  desk.add(at(rbox(0.3, 0.02, 0.22, std(0xf0ece2, 0.9), 0.005), 0.2, 0.78, 0.05));
  const chair = new THREE.Group(); at(chair, -0.95, 0, -2.2, 0.15); g.add(chair);
  chair.add(at(rbox(0.45, 0.05, 0.45, wood, 0.01), 0, 0.45, 0));
  for (const x of [-0.19, 0.19]) for (const z of [-0.19, 0.19]) chair.add(at(rbox(0.04, 0.45, 0.04, wood, 0.01), x, 0.225, z));
  chair.add(at(rbox(0.45, 0.45, 0.04, wood, 0.01), 0, 0.72, 0.21));
  const shelf = at(rbox(1.0, 0.04, 0.22, wood, 0.01), -1.1, 1.85, -2.87); g.add(shelf);
  const bookCols = [0xd9442e, 0x2d65c4, 0xf2b51b, 0x3f8f5a, 0x8a4fb3, 0xe07b2e, 0x2b2b2b];
  for (let i = 0; i < 9; i++) { const h = 0.18 + ((i * 37) % 7) * 0.012; const b = rbox(0.045, h, 0.16, std(bookCols[i % 7], 0.7), 0.006); at(b, -1.5 + i * 0.055, 1.87 + h / 2, -2.87); if (i === 8) b.rotation.z = -0.35; g.add(b); }
  const plant = new THREE.Group(); at(plant, -0.75, 1.87, -2.87); g.add(plant);
  plant.add(at(cyl(0.07, 0.05, 0.12, std(0xc76a3c, 0.8), 14), 0, 0.06, 0));
  for (let i = 0; i < 6; i++) { const l = sph(0.05, std(0x4c9a4a, 0.6), 10, 8); l.scale.set(0.6, 1.4, 0.3); l.position.set(Math.cos(i) * 0.04, 0.17, Math.sin(i) * 0.04); l.rotation.z = Math.cos(i * 2) * 0.6; plant.add(l); }
  // poster: our own art (paper rocket) + wall clock
  const poster = new THREE.Mesh(new THREE.PlaneGeometry(0.55, 0.75), new THREE.MeshStandardMaterial({ roughness: 0.85, map: canvasTex(256, 350, (c, w, h) => {
    c.fillStyle = '#f3e6c4'; c.fillRect(0, 0, w, h); c.fillStyle = '#1f3b63'; c.fillRect(14, 14, w - 28, h - 28);
    c.fillStyle = '#f2b51b'; for (let i = 0; i < 30; i++) c.fillRect((i * 97) % 220 + 20, (i * 53) % 300 + 20, 3, 3);
    c.fillStyle = '#e9e4da'; c.beginPath(); c.moveTo(128, 60); c.quadraticCurveTo(175, 150, 160, 250); c.lineTo(96, 250); c.quadraticCurveTo(81, 150, 128, 60); c.fill();
    c.fillStyle = '#e3483b'; c.beginPath(); c.arc(128, 150, 18, 0, 7); c.fill(); c.fillRect(70, 220, 30, 40); c.fillRect(156, 220, 30, 40);
    c.fillStyle = '#f2b51b'; c.beginPath(); c.moveTo(100, 252); c.lineTo(128, 320); c.lineTo(156, 252); c.fill();
  }) }));
  at(poster, -3.55, 1.55, H.z0 + 0.01); poster.position.x = -1.65; poster.position.y = 1.35; poster.userData.noInk = true;
  const pf = rbox(0.6, 0.8, 0.02, std(0x2b2b2b, 0.6), 0.005); at(pf, -1.65, 1.35, H.z0 + 0.005); pf.visible = false;
  g.add(poster);
  const wclock = new THREE.Group(); at(wclock, -0.35, 2.15, H.z0 + 0.02); g.add(wclock);
  const cf = cyl(0.17, 0.17, 0.04, std(0xffffff, 0.5), 28); cf.rotation.x = Math.PI / 2; wclock.add(cf);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.17, 0.02, 8, 28), std(0x2d65c4, 0.4)); wclock.add(ring);
  const hand1 = rbox(0.015, 0.12, 0.01, std(0x111111, 0.5), 0.004); hand1.position.set(0, 0.05, 0.03); wclock.add(hand1);
  const hand2 = rbox(0.015, 0.08, 0.01, std(0x111111, 0.5), 0.004); hand2.geometry.translate(0, 0.04, 0); hand2.position.set(0, 0, 0.035); hand2.rotation.z = -2.1; wclock.add(hand2);
  // rug (round braided) + toy ball
  const rug = new THREE.Mesh(new THREE.CircleGeometry(0.95, 48), new THREE.MeshStandardMaterial({ roughness: 1, map: canvasTex(512, 512, (c, w, h) => {
    const cols = ['#c8463a', '#f0e3c6', '#e8a33d', '#f0e3c6', '#4f78ad'];
    for (let r = 256, i = 0; r > 0; r -= 18, i++) { c.fillStyle = cols[i % cols.length]; c.beginPath(); c.arc(256, 256, r, 0, 7); c.fill(); }
  }) }));
  rug.rotation.x = -Math.PI / 2; rug.position.set(-1.9, 0.005, -1.0); rug.receiveShadow = true; rug.userData.noInk = true; g.add(rug);
  const ballTex = canvasTex(128, 64, (c, w, h) => { c.fillStyle = '#f5f1ea'; c.fillRect(0, 0, w, h); c.fillStyle = '#e3483b'; c.fillRect(0, 24, w, 16); });
  const ball = sph(0.11, new THREE.MeshStandardMaterial({ map: ballTex, roughness: 0.5 }), 24, 16); at(ball, -3.6, 0.11, -0.4); g.add(ball);

  // pendant bulb (bedroom) + switch by the doorway on the partition (bedroom side)
  const bulb = pendant(0.6); at(bulb, -1.9, H.h, -1.3); g.add(bulb); out.bulb = bulb;
  const sw = lightSwitch(); sw.rotation.y = -Math.PI / 2; at(sw, -0.08, 1.0, -0.26, -Math.PI / 2); g.add(sw); out.switch = sw;

  // ---- kitchen ----
  const counterM = std(0x6aa58f, 0.55);
  const topM = pbr('Wood066', { color: 0xd9b48a, repeat: [2, 0.4], normal: 0.3 });
  const kit = new THREE.Group(); g.add(kit);
  kit.add(at(rbox(1.4, 0.86, 0.6, counterM, 0.02), 1.75, 0.43, -2.68));
  kit.add(at(rbox(1.46, 0.05, 0.64, topM, 0.01), 1.75, 0.885, -2.66));
  for (let i = 0; i < 2; i++) { kit.add(at(rbox(0.62, 0.7, 0.02, std(0x7fb8a2, 0.5), 0.01), 1.4 + i * 0.68, 0.43, -2.37)); kit.add(at(rbox(0.12, 0.025, 0.03, std(0xd8d8d8, 0.3, 0.9), 0.008), 1.4 + i * 0.68, 0.7, -2.35)); }
  // sink + tap
  kit.add(at(rbox(0.5, 0.03, 0.4, std(0xbfc6c8, 0.2, 0.9), 0.01), 1.7, 0.915, -2.66));
  const tap = cyl(0.015, 0.015, 0.3, std(0xd8d8d8, 0.2, 0.95), 8); at(tap, 1.7, 1.06, -2.88); kit.add(tap);
  const spout = cyl(0.015, 0.015, 0.16, std(0xd8d8d8, 0.2, 0.95), 8); spout.rotation.x = Math.PI / 2; at(spout, 1.7, 1.2, -2.8); kit.add(spout);
  // stove + kettle
  kit.add(at(rbox(0.62, 0.9, 0.62, std(0xf2ece0, 0.45), 0.03), 2.85, 0.45, -2.68));
  for (const x of [-0.14, 0.14]) for (const z of [-0.14, 0.12]) kit.add(at(cyl(0.08, 0.08, 0.02, std(0x222222, 0.5), 16), 2.85 + x, 0.91, -2.68 + z));
  const kettle = new THREE.Group(); at(kettle, 2.73, 0.92, -2.55); kit.add(kettle);
  { const _m = at(sph(0.11, std(0xe3483b, 0.35), 20, 14), 0, 0.1, 0); _m.scale.y = 0.85; kettle.add(_m); }
  const kh = new THREE.Mesh(new THREE.TorusGeometry(0.07, 0.012, 6, 16, Math.PI), std(0x222222, 0.5)); kh.position.y = 0.19; kettle.add(kh);
  // wall shelf with jars + plates, hanging pans on a rail
  kit.add(at(rbox(1.3, 0.04, 0.22, wood, 0.01), 2.3, 1.75, -2.87));
  const jarC = [0xe8a33d, 0xd9442e, 0x6bb04a, 0xf2ece0];
  for (let i = 0; i < 4; i++) { kit.add(at(cyl(0.06, 0.06, 0.16, std(jarC[i], 0.4), 14), 1.8 + i * 0.3, 1.85, -2.86)); kit.add(at(cyl(0.065, 0.065, 0.03, std(0x8a6a4a, 0.5), 14), 1.8 + i * 0.3, 1.945, -2.86)); }
  for (let i = 0; i < 3; i++) { const pl = cyl(0.13, 0.13, 0.02, std([0x2d65c4, 0xe8a33d, 0x6bb04a][i], 0.4), 24); pl.rotation.x = Math.PI / 2 - 0.15; at(pl, 1.75 + i * 0.32, 2.2, -2.88); kit.add(pl); }
  { const _m = at(cyl(0.012, 0.012, 1.1, std(0xb08a4c, 0.3, 0.9), 8), 2.4, 1.45, -2.9); _m.rotation.z = Math.PI / 2; kit.add(_m); }
  for (let i = 0; i < 3; i++) { const pan = cyl(0.11 - i * 0.015, 0.1 - i * 0.015, 0.05, std(0x3a3a3a, 0.4, 0.7), 18); pan.rotation.x = Math.PI / 2; at(pan, 2.05 + i * 0.32, 1.25 - i * 0.03, -2.86); kit.add(pan); }
  // kitchen table + 2 chairs + fruit bowl
  const tbl = new THREE.Group(); at(tbl, 1.9, 0, -0.85); g.add(tbl); out.table = tbl;
  tbl.add(at(cyl(0.48, 0.48, 0.05, topM, 28), 0, 0.74, 0));
  tbl.add(at(cyl(0.05, 0.08, 0.72, wood, 12), 0, 0.36, 0));
  tbl.add(at(cyl(0.25, 0.28, 0.03, wood, 20), 0, 0.015, 0));
  const bowl = cyl(0.15, 0.08, 0.08, std(0x2d65c4, 0.4), 20); at(bowl, 0, 0.8, 0); tbl.add(bowl);
  for (let i = 0; i < 4; i++) tbl.add(at(sph(0.05, std([0xe3483b, 0xf2b51b, 0x6bb04a, 0xe07b2e][i], 0.45)), Math.cos(i * 1.6) * 0.06, 0.86, Math.sin(i * 1.6) * 0.06));
  // kitchen pendant (stays off; a different lamp)
  const kp = new THREE.Group(); at(kp, 1.9, H.h, -0.85); g.add(kp);
  kp.add(at(cyl(0.006, 0.006, 0.7, std(0x2a2522, 0.6), 6), 0, -0.35, 0));
  const shade = new THREE.Mesh(new THREE.ConeGeometry(0.22, 0.18, 24, 1, true), std(0xc8463a, 0.5)); shade.material.side = THREE.DoubleSide; shade.position.y = -0.78; kp.add(shade);
  // fridge (starts in kitchen corner, back to the back wall, facing +z)
  const fr = fridge(); fr.position.set(0.55, 0, -2.6); g.add(fr); out.fridge = fr;
  // meter on east exterior wall (faces +x)
  const mt = meter(); mt.rotation.y = -Math.PI / 2; mt.position.set(H.x0 - T - 0.14, 1.35, -1.2); g.add(mt); out.meter = mt;

  ink(g, 4.0);
  g.traverse((m) => { if (m.isMesh && !m.userData.isHull) { m.receiveShadow = true; m.castShadow = true; } });
  return out;
}

// props3d.js — real 3D props (glTF models / procedural three.js models) standing on the globe or flat map.
// A three.js renderer whose camera is the engine camera (same P, f, r, u, fov), drawn into the world 2D layer every
// sub-frame (so it gets the same motion blur). An invisible depth-only Earth occludes props behind the globe.
// Models are normalised to height 1 with their base at the origin; heightKm × exaggeration sets the on-map size.
//
//   const P3 = await makeProps3D(api, { exaggeration: 120 });
//   await P3.add('burj', { url: '/assets/models/burj_khalifa/scene.gltf', lon, lat, heightKm: 0.828, rotDeg: 0 });
//   P3.add('odeon', { build: buildTourOdeon, lon, lat, heightKm: 0.170 });
//   drawWorld: P3.draw(ctx, cam, { burj: { rise: 0..1, exag } })      // only listed props are drawn
import * as THREE from './vendor/three/three.module.js';
import { GLTFLoader } from './vendor/three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from './vendor/three/addons/environments/RoomEnvironment.js';
import { CAM, ll2v, R_KM } from './camera.js';

export async function makeProps3D(api, opt = {}) {
  const W = api.W, H = api.H;
  const canvas = document.createElement('canvas'); canvas.width = W; canvas.height = H;
  const R = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, logarithmicDepthBuffer: true, preserveDrawingBuffer: true });
  R.setPixelRatio(1); R.setSize(W, H, false); R.setClearColor(0x000000, 0);
  R.outputColorSpace = THREE.SRGBColorSpace; R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = opt.exposure ?? 1.05;
  const scene = new THREE.Scene();
  const pm = new THREE.PMREMGenerator(R); scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture; scene.environmentIntensity = opt.env ?? 0.75;
  const hemi = new THREE.HemisphereLight(0xcfe6ff, 0x5a6b4a, 0.55); scene.add(hemi);
  const sun = new THREE.DirectionalLight(0xfff1dc, opt.sun ?? 2.6); scene.add(sun); scene.add(sun.target);
  // depth-only Earth (globe mode) so props behind the limb disappear
  const earth = new THREE.Mesh(new THREE.SphereGeometry(0.99999, 192, 96), new THREE.MeshBasicMaterial({ colorWrite: false }));
  earth.renderOrder = -1; scene.add(earth);
  const cam3 = new THREE.PerspectiveCamera(CAM.fovY, W / H, 1e-6, 10);
  const loader = new GLTFLoader();
  const props = {};
  const D2R = Math.PI / 180;

  function frame(lon, lat) {   // local tangent frame on the unit sphere: X east, Y up, Z south
    const N = new THREE.Vector3(...ll2v(lon, lat));
    const E = new THREE.Vector3(0, 1, 0).cross(N).normalize();
    const S = new THREE.Vector3().crossVectors(E, N).normalize();
    return { N, E, S };
  }
  function normalise(obj) {   // base centre at the origin, height 1
    const box = new THREE.Box3().setFromObject(obj), size = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3());
    const inner = new THREE.Group(); obj.position.set(-c.x, -box.min.y, -c.z); inner.add(obj);
    const k = 1 / size.y; inner.scale.setScalar(k);
    const g = new THREE.Group(); g.add(inner); g.userData.footprint = Math.max(size.x, size.z) * k; return g;
  }
  async function add(name, o) {
    let obj;
    if (o.url) { const g = await loader.loadAsync(o.url); obj = g.scene; }
    else obj = o.build(THREE);
    obj.traverse((m) => { if (m.isMesh) { m.frustumCulled = false; const mats = Array.isArray(m.material) ? m.material : [m.material];
      for (const mt of mats) { if (!mt) continue; if (o.tweak) o.tweak(mt, m); mt.needsUpdate = true; } } });
    if (o.keepAbove) {   // drop ground plates / podiums: meshes whose top is below keepAbove × total height
      obj.updateMatrixWorld(true); const all = new THREE.Box3().setFromObject(obj), Ht = all.max.y - all.min.y, kill = [];
      obj.traverse((m) => { if (m.isMesh) { const b = new THREE.Box3().setFromObject(m); if (b.max.y - all.min.y < o.keepAbove * Ht) kill.push(m); } });
      for (const m of kill) m.parent.remove(m);
    }
    if (o.keepRadius) {   // cut away a wide site / plaza: drop triangles farther than keepRadius × height from the tower axis
      obj.updateMatrixWorld(true); const all = new THREE.Box3().setFromObject(obj), Ht = all.max.y - all.min.y, ax = new THREE.Vector3(), v = new THREE.Vector3(); let na = 0;
      obj.traverse((m) => { if (!m.isMesh) return; const p = m.geometry.attributes.position; for (let i = 0; i < p.count; i += 7) { v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld); if (v.y > all.min.y + 0.6 * Ht) { ax.x += v.x; ax.z += v.z; na++; } } });
      ax.multiplyScalar(1 / Math.max(na, 1)); const Rk = o.keepRadius * Ht;
      obj.traverse((m) => { if (!m.isMesh) return; let g = m.geometry.index ? m.geometry.toNonIndexed() : m.geometry.clone(); const p = g.attributes.position, keep = [];
        const a3 = new THREE.Vector3(), b3 = new THREE.Vector3(), c3 = new THREE.Vector3();
        for (let i = 0; i < p.count; i += 3) { a3.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld); b3.fromBufferAttribute(p, i + 1).applyMatrix4(m.matrixWorld); c3.fromBufferAttribute(p, i + 2).applyMatrix4(m.matrixWorld);
          const cx = (a3.x + b3.x + c3.x) / 3 - ax.x, cz = (a3.z + b3.z + c3.z) / 3 - ax.z; if (Math.hypot(cx, cz) <= Rk) keep.push(i); }
        const ng = new THREE.BufferGeometry();
        for (const [name, attr] of Object.entries(g.attributes)) { const n = attr.itemSize, arr = new attr.array.constructor(keep.length * 3 * n);
          keep.forEach((i, j) => { for (let q = 0; q < 3 * n; q++) arr[j * 3 * n + q] = attr.array[i * n + q]; }); ng.setAttribute(name, new THREE.BufferAttribute(arr, n, attr.normalized)); }
        m.geometry = ng; });
    }
    const n = normalise(obj), holder = new THREE.Group(); holder.add(n); holder.matrixAutoUpdate = false; holder.visible = false; scene.add(holder);
    props[name] = { ...o, holder, footprint: n.userData.footprint };
    return props[name];
  }
  function place(p, st) {
    const { N, E, S } = frame(p.lon, p.lat), rise = st.rise ?? 1, exag = st.exag ?? opt.exaggeration ?? 100;
    const h = (p.heightKm * exag) / R_KM, sy = h * Math.max(rise, 1e-4), sxz = h * (st.widen ?? 1);
    const rot = ((p.rotDeg || 0) + (st.spin || 0)) * D2R;
    const e2 = E.clone().multiplyScalar(Math.cos(rot)).add(S.clone().multiplyScalar(-Math.sin(rot)));
    const s2 = E.clone().multiplyScalar(Math.sin(rot)).add(S.clone().multiplyScalar(Math.cos(rot)));
    const m = new THREE.Matrix4().makeBasis(e2.multiplyScalar(sxz), N.clone().multiplyScalar(sy), s2.multiplyScalar(sxz));
    m.setPosition(N.clone().multiplyScalar(1 + (st.lift || 0) / R_KM));
    p.holder.matrix.copy(m); p.holder.matrixWorldNeedsUpdate = true; p.holder.visible = true;
    return { N, h };
  }
  // draw the listed props into a 2D context with the engine camera
  function draw(ctx, cam, list) {
    let any = false, focus = null;
    for (const [k, p] of Object.entries(props)) {
      const st = list[k];
      if (!st || (st.rise ?? 1) <= 0.001) { p.holder.visible = false; continue; }
      const r = place(p, st); any = true; if (!focus) focus = r;
    }
    if (!any) return;
    earth.visible = !cam.flat;
    cam3.fov = CAM.fovY; cam3.aspect = W / H;
    const P = new THREE.Vector3(...cam.P), F = new THREE.Vector3(...cam.f), U = new THREE.Vector3(...cam.u);
    const dist = Math.max(P.length() - 1, 1e-5);
    cam3.near = dist * 0.02; cam3.far = dist * 4 + 3; cam3.updateProjectionMatrix();
    cam3.position.copy(P); cam3.up.copy(U); cam3.lookAt(P.clone().add(F));
    // key light from the screen's top-left and slightly behind the camera (house style), fill from the sky
    const Rv = new THREE.Vector3(...cam.r), dir = U.clone().multiplyScalar(1.1).add(Rv.clone().multiplyScalar(-0.9)).add(F.clone().multiplyScalar(-0.5)).normalize();
    const tgt = focus ? focus.N : P.clone().add(F.clone().multiplyScalar(dist)).normalize();
    sun.target.position.copy(tgt); sun.position.copy(tgt.clone().add(dir));
    hemi.position.copy(tgt.clone().multiplyScalar(2));
    R.render(scene, cam3);
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.drawImage(canvas, 0, 0); ctx.restore();
  }
  // screen position of a prop's top (for labels / reactions)
  function topScreen(cam, name, st = {}) {
    const p = props[name], h = (p.heightKm * (st.exag ?? opt.exaggeration ?? 100)) * (st.rise ?? 1);
    return api.project(cam, p.lon, p.lat, h / R_KM);
  }
  return { add, draw, topScreen, props, renderer: R, THREE };
}

// ---------------- Tour Odéon (Monaco) — procedural, not on Sketchfab ----------------
// Twin residential towers (170 m, 49 floors) with curved plans, white wrap-around balcony slabs, blue glass, a
// rounded crown and a glass link; podium with palms. Returned at any scale (normalised by props3d).
export function buildTourOdeon(THREE) {
  const g = new THREE.Group();
  const white = new THREE.MeshStandardMaterial({ color: 0xf4f3ee, roughness: 0.55, metalness: 0.0 });
  const glass = new THREE.MeshPhysicalMaterial({ color: 0x3a6d9c, roughness: 0.05, metalness: 0.35, reflectivity: 0.9, clearcoat: 1, clearcoatRoughness: 0.05 });
  const rail = new THREE.MeshStandardMaterial({ color: 0x9fb9cc, roughness: 0.15, metalness: 0.6, transparent: true, opacity: 0.55 });
  const stone = new THREE.MeshStandardMaterial({ color: 0xd9d1c2, roughness: 0.8 });
  const green = new THREE.MeshStandardMaterial({ color: 0x3f7a35, roughness: 0.9 });
  const trunk = new THREE.MeshStandardMaterial({ color: 0x7a5a3a, roughness: 0.9 });
  const FL = 49, FH = 3.4;                     // floors, floor height (m)
  function plan(scale, bulge) {                // curved "leaf" floor plan (metres)
    const s = new THREE.Shape(), n = 40, pts = [];
    for (let i = 0; i <= n; i++) { const a = Math.PI * i / n; pts.push([Math.cos(a) * 21 * scale, Math.sin(a) * (14 + bulge) * scale]); }
    for (let i = 0; i <= n; i++) { const a = Math.PI * (1 - i / n); pts.push([Math.cos(a) * 21 * scale, -Math.sin(a) * 6 * scale]); }
    s.moveTo(...pts[0]); for (const p of pts.slice(1)) s.lineTo(...p); return s;
  }
  function tower(x, z, rotY, mirror) {
    const t = new THREE.Group();
    for (let i = 0; i < FL; i++) {
      const y = 12 + i * FH, k = i / FL;
      const sc = 1 - 0.18 * Math.pow(k, 2.2), bulge = 2.5 * Math.sin(k * Math.PI);   // gentle taper + belly
      const slab = new THREE.Mesh(new THREE.ExtrudeGeometry(plan(sc * 1.08, bulge), { depth: 0.45, bevelEnabled: true, bevelSize: 0.25, bevelThickness: 0.12, bevelSegments: 2, curveSegments: 6 }), white);
      slab.rotation.x = -Math.PI / 2; slab.position.y = y; t.add(slab);
      const core = new THREE.Mesh(new THREE.ExtrudeGeometry(plan(sc * 0.97, bulge), { depth: FH - 0.5, bevelEnabled: false, curveSegments: 6 }), glass);
      core.rotation.x = -Math.PI / 2; core.position.y = y + 0.45; t.add(core);
      if (i % 1 === 0) { const r = new THREE.Mesh(new THREE.ExtrudeGeometry(plan(sc * 1.075, bulge), { depth: 1.05, bevelEnabled: false, curveSegments: 6 }), rail);
        r.rotation.x = -Math.PI / 2; r.position.y = y + 0.5; t.add(r); }
    }
    // crown: rounded glass cap with white ribs
    const topY = 12 + FL * FH, cap = new THREE.Mesh(new THREE.SphereGeometry(17, 48, 24, 0, Math.PI * 2, 0, Math.PI / 2), glass);
    cap.scale.set(1.05, 0.75, 0.62); cap.position.set(0, topY, 3.5); t.add(cap);
    for (let i = 0; i < 9; i++) { const rib = new THREE.Mesh(new THREE.TorusGeometry(17.2, 0.35, 6, 48, Math.PI), white);
      rib.rotation.y = i / 9 * Math.PI; rib.scale.set(1.05, 0.75, 0.62); rib.position.set(0, topY, 3.5); t.add(rib); }
    t.position.set(x, 0, z); t.rotation.y = rotY; if (mirror) t.scale.x = -1; g.add(t);
  }
  tower(-16, 0, 0.55, false); tower(16, 3, -0.55, true);
  // glass link between the towers
  const link = new THREE.Mesh(new THREE.BoxGeometry(9, FL * FH * 0.9, 8), glass); link.position.set(0, 12 + FL * FH * 0.45, -6); g.add(link);
  for (let i = 0; i < FL; i += 3) { const b = new THREE.Mesh(new THREE.BoxGeometry(9.4, 0.5, 8.4), white); b.position.set(0, 12 + i * FH, -6); g.add(b); }
  // podium + palms
  const pod = new THREE.Mesh(new THREE.BoxGeometry(86, 12, 52), stone); pod.position.y = 6; g.add(pod);
  for (let i = 0; i < 8; i++) {
    const px = -38 + i * 11, pz = 27;
    const tr = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.8, 11, 8), trunk); tr.position.set(px, 12 + 5.5, pz); g.add(tr);
    for (let j = 0; j < 8; j++) { const leaf = new THREE.Mesh(new THREE.SphereGeometry(1, 10, 6), green); leaf.scale.set(0.9, 0.25, 3.6);
      const a = j / 8 * Math.PI * 2; leaf.position.set(px + Math.cos(a) * 2.8, 12 + 10.4, pz + Math.sin(a) * 2.8); leaf.rotation.set(0, -a + Math.PI / 2, 0.35); g.add(leaf); }
  }
  return g;
}

// Shared loaders + PBR material helpers.
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

export const gltf = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const tl = new THREE.TextureLoader();
const cache = {};
export let ANISO = 8;

function tex(url, srgb, rep) {
  const k = url + rep.join(',');
  if (cache[k]) return cache[k];
  const t = tl.load(url); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rep[0], rep[1]); t.anisotropy = ANISO;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  return (cache[k] = t);
}
// ambientCG set in assets/tex: <name>_Color/NormalGL/Roughness(/Metalness).jpg
export function pbr(name, rep = [1, 1], o = {}) {
  const b = `assets/tex/${name}_`;
  const m = new THREE.MeshStandardMaterial({
    map: tex(b + 'Color.jpg', true, rep), normalMap: tex(b + 'NormalGL.jpg', false, rep), roughnessMap: tex(b + 'Roughness.jpg', false, rep),
    roughness: o.roughness ?? 1, metalness: o.metalness ?? 0, color: o.color ?? 0xffffff, envMapIntensity: o.env ?? 1,
  });
  if (o.metalMap) m.metalnessMap = tex(b + 'Metalness.jpg', false, rep);
  if (o.normalScale) m.normalScale.set(o.normalScale, o.normalScale);
  return m;
}
export const load = (url) => gltf.loadAsync(url);

// fit a loaded scene into a box: size {h} or {w} (metres), base on floor, centred in x/z
export function fit(scene, { h, w, d } = {}) {
  const g = new THREE.Group(); g.add(scene); scene.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(scene); const sz = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3());
  const s = h ? h / sz.y : w ? w / sz.x : d ? d / sz.z : 1;
  void c; scene.scale.multiplyScalar(s); scene.updateMatrixWorld(true);
  const b2 = new THREE.Box3().setFromObject(scene), c2 = b2.getCenter(new THREE.Vector3());
  scene.position.x -= c2.x; scene.position.y -= b2.min.y; scene.position.z -= c2.z;
  scene.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  return g;
}

// box with UVs scaled to world metres (so tiling textures keep their size)
export function slab(w, h, d, mat, uvScale = 1) {
  const g = new THREE.BoxGeometry(w, h, d); const uv = g.attributes.uv, n = g.attributes.normal;
  for (let i = 0; i < uv.count; i++) {
    const ax = Math.abs(n.getX(i)), ay = Math.abs(n.getY(i));
    const [U, V] = ax > 0.5 ? [d, h] : ay > 0.5 ? [w, d] : [w, h];
    uv.setXY(i, uv.getX(i) * U / uvScale, uv.getY(i) * V / uvScale);
  }
  const m = new THREE.Mesh(g, mat); m.castShadow = true; m.receiveShadow = true; return m;
}

// three dropped KHR_materials_pbrSpecularGlossiness: rebuild diffuse map + colour + roughness from the raw extension
export async function fixSpecGloss(g) {
  const jobs = [];
  g.scene.traverse((o) => {
    if (!o.isMesh) return;
    for (const m of [].concat(o.material)) {
      const e = m.userData.gltfExtensions && m.userData.gltfExtensions.KHR_materials_pbrSpecularGlossiness;
      if (!e || m.userData.sgFixed) continue; m.userData.sgFixed = true;
      if (e.diffuseFactor) { m.color.setRGB(e.diffuseFactor[0], e.diffuseFactor[1], e.diffuseFactor[2], THREE.SRGBColorSpace); m.opacity = e.diffuseFactor[3]; }
      m.roughness = 1 - (e.glossinessFactor ?? 0.2) * 0.6; m.metalness = 0;
      if (e.diffuseTexture) jobs.push(g.parser.getDependency('texture', e.diffuseTexture.index).then((t) => { t.colorSpace = THREE.SRGBColorSpace; m.map = t; m.needsUpdate = true; }));
    }
  });
  await Promise.all(jobs); return g;
}

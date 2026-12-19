// Physically based material library. Painted-toy look: PBR response (roughness / normal / AO) with
// hand-tinted albedo, low-amplitude normals and matte roughness so nothing reads plastic.
import * as THREE from 'three';

const loader = new THREE.TextureLoader();
const texCache = new Map();
const pending = [];
export const whenTexturesLoaded = () => Promise.all(pending);

function tex(path, srgb, repeat) {
  const key = path + repeat.join(',');
  if (texCache.has(key)) return texCache.get(key);
  let res;
  pending.push(new Promise((r) => (res = r)));
  const t = loader.load(path, () => res(), undefined, () => res());
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(repeat[0], repeat[1]);
  t.anisotropy = 8;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  texCache.set(key, t);
  return t;
}

// ambientCG set: assets/textures/<Name>/<Name>_1K-JPG_<Map>.jpg
export function pbr(name, { color = 0xffffff, repeat = [1, 1], normal = 0.35, rough = 1, ao = true, roughMul, ...rest } = {}) {
  const base = `assets/textures/${name}/${name}_1K-JPG_`;
  const m = new THREE.MeshStandardMaterial({
    map: tex(base + 'Color.jpg', true, repeat),
    normalMap: tex(base + 'NormalGL.jpg', false, repeat),
    normalScale: new THREE.Vector2(normal, normal),
    roughnessMap: tex(base + 'Roughness.jpg', false, repeat),
    roughness: rough,
    color,
    ...rest,
  });
  if (ao && ['WoodFloor041', 'Grass004', 'Asphalt026B', 'Fabric045', 'Bricks059', 'RoofingTiles013A'].includes(name)) {
    m.aoMap = tex(base + 'AmbientOcclusion.jpg', false, repeat); m.aoMapIntensity = 0.8;
  }
  return m;
}

export const std = (color, rough = 0.75, metal = 0, extra = {}) =>
  new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal, ...extra });

// Skin: physical material with sheen + a touch of transmission-free subsurface feel (warm sheen tint).
export const skin = (color) => new THREE.MeshPhysicalMaterial({
  color, roughness: 0.62, sheen: 0.6, sheenRoughness: 0.5, sheenColor: new THREE.Color(0xff9a7a), clearcoat: 0.05,
});

// Canvas-painted textures (stripes, posters, book pages) so props carry hand-made detail.
export function canvasTex(w, h, draw, repeat = [1, 1]) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...repeat);
  t.anisotropy = 8;
  return t;
}

export const glow = (color, intensity = 4) => new THREE.MeshStandardMaterial({
  color: 0x000000, emissive: color, emissiveIntensity: intensity, roughness: 1,
});

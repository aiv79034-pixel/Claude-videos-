// Lighting rig: HDR image-based fill (Poly Haven), sky/ground hemisphere, moonlight key (soft shadows),
// practicals: bedroom bulb (warm 2700 K spot + point fill), fridge interior (cool 6500 K spot w/ shadows),
// street lamps (warm points, nearest few only), borrowed-lamp cluster in the bedroom.
import * as THREE from 'three';
import { RGBELoader } from 'three/examples/jsm/loaders/RGBELoader.js';

export function kelvin(k) { // approx blackbody -> linear RGB
  const t = k / 100; let r, g, b;
  r = t <= 66 ? 255 : 329.7 * Math.pow(t - 60, -0.1332);
  g = t <= 66 ? 99.47 * Math.log(t) - 161.1 : 288.1 * Math.pow(t - 60, -0.0755);
  b = t >= 66 ? 255 : t <= 19 ? 0 : 138.5 * Math.log(t - 10) - 305.0;
  const c = new THREE.Color(Math.min(255, r) / 255, Math.min(255, g) / 255, Math.min(255, Math.max(0, b)) / 255);
  return c.convertSRGBToLinear();
}

export async function buildLights(renderer, scene) {
  const L = {};
  const pm = new THREE.PMREMGenerator(renderer);
  const hdr = await new RGBELoader().loadAsync('assets/hdri/kloofendal_48d_partly_cloudy_puresky.hdr');
  hdr.mapping = THREE.EquirectangularReflectionMapping;
  L.envTex = pm.fromEquirectangular(hdr).texture; hdr.dispose();
  scene.environment = L.envTex;
  scene.environmentIntensity = 0.25;

  L.hemi = new THREE.HemisphereLight(0x8fa6e0, 0x5a4636, 0.6); scene.add(L.hemi);

  // moon / dusk key from back-left, soft PCF shadows over the house + street
  const key = new THREE.DirectionalLight(0xaec0ff, 1.2);
  key.position.set(-14, 18, -12); key.target.position.set(0, 0, 0);
  key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  Object.assign(key.shadow.camera, { left: -14, right: 14, top: 12, bottom: -10, near: 1, far: 60 });
  key.shadow.bias = -0.0004; key.shadow.normalBias = 0.03; key.shadow.radius = 4;
  scene.add(key, key.target); L.key = key;

  // dusk rim from the west horizon (warm), no shadow
  L.rim = new THREE.DirectionalLight(0xffa070, 0.5); L.rim.position.set(30, 6, 20); scene.add(L.rim);

  // bedroom bulb: spot down (shadows) + small point fill
  const bulbC = kelvin(2700);
  L.bulbSpot = new THREE.SpotLight(bulbC, 0, 9, 1.25, 0.6, 2);
  L.bulbSpot.castShadow = true; L.bulbSpot.shadow.mapSize.set(1024, 1024); L.bulbSpot.shadow.bias = -0.0006; L.bulbSpot.shadow.radius = 6;
  L.bulbSpot.position.set(-1.9, 1.86, -1.3); L.bulbSpot.target.position.set(-1.9, 0, -1.3);
  scene.add(L.bulbSpot, L.bulbSpot.target);
  L.bulbFill = new THREE.PointLight(bulbC, 0, 7, 2); L.bulbFill.position.set(-1.9, 1.9, -1.3); scene.add(L.bulbFill);

  // fridge interior light (moves with the fridge)
  const fc = kelvin(7000);
  L.fridgeSpot = new THREE.SpotLight(fc, 0, 7, 1.1, 0.7, 2);
  L.fridgeSpot.castShadow = true; L.fridgeSpot.shadow.mapSize.set(1024, 1024); L.fridgeSpot.shadow.bias = -0.0008; L.fridgeSpot.shadow.radius = 5;
  scene.add(L.fridgeSpot, L.fridgeSpot.target);
  L.fridgeFill = new THREE.PointLight(fc, 0, 3, 2); scene.add(L.fridgeFill);

  // street lamp pool lights (only the nearest 3 are live to keep cost sane)
  L.street = [0, 1, 2].map(() => { const p = new THREE.PointLight(kelvin(2400), 0, 11, 1.6); scene.add(p); return p; });
  // borrowed lamps in the bedroom: one big warm fill (no shadow) + a shadow spot
  L.lampRoom = new THREE.PointLight(kelvin(2500), 0, 14, 1.5); L.lampRoom.position.set(-2, 2.2, -0.8); scene.add(L.lampRoom);
  return L;
}

// Elevator short — renderer, post chain, scene assembly. Driven by tools/render.cjs via window.renderAt(t).
import * as THREE from 'three';
import { RectAreaLightUniformsLib } from 'three/examples/jsm/lights/RectAreaLightUniformsLib.js';
import { RGBELoader } from 'three/examples/jsm/loaders/RGBELoader.js';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/examples/jsm/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import { buildLobby } from './world/lobby.js';
import { buildStreet } from './world/street.js';
import { load } from './world/kit.js';
import { MocapLib, Actor, RIG_MIXAMO, RIG_RENDERPEOPLE } from './anim/mocap.js';
import { Story } from './story.js';
import { Coffee } from './coffee.js';
import { GradeShader } from './post/grade.js';
import { loadFonts, drawOverlay } from './brand.js';

const q = new URLSearchParams(location.search);
const W = +q.get('w') || 1080, H = +q.get('h') || 1920;
RectAreaLightUniformsLib.init();
const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
renderer.setSize(W, H); renderer.setPixelRatio(1); document.body.appendChild(renderer.domElement);
renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 0.85;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const out = document.createElement('canvas'); out.width = W; out.height = H;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(35, W / H, 0.05, 400);
const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 }));
composer.addPass(new RenderPass(scene, camera));
const gtao = new GTAOPass(scene, camera, W, H); gtao.output = GTAOPass.OUTPUT.Default;
gtao.updateGtaoMaterial({ radius: 0.6, distanceExponent: 1.5, thickness: 1.5, scale: 1.2, samples: 12 });
gtao.blendIntensity = 0.85; composer.addPass(gtao);
const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), 0.1, 0.4, 1.0); composer.addPass(bloom);
composer.addPass(new OutputPass());
const grade = new ShaderPass(GradeShader); grade.uniforms.res.value.set(W, H); composer.addPass(grade);

async function init() {
  await loadFonts();
  const hdr = await new RGBELoader().loadAsync('assets/tex/lobby.hdr'); hdr.mapping = THREE.EquirectangularReflectionMapping;
  const pm = new THREE.PMREMGenerator(renderer); const env = pm.fromEquirectangular(hdr).texture; scene.environment = env; scene.environmentIntensity = 0.35;
  scene.background = new THREE.Color(0x0b0a09);
  const lobby = await buildLobby(scene);
  const street = await buildStreet(scene);
  const clips = ['104_01-jogthrough', '77_10-careful-run', '111_23-run', '104_35-slowwalk', '132_45-walk-slow', '105_29-normalwalk', '105_02-walkstraight', '115_06-picking-box-up-bending-knees', '111_17-pick-up', '79_41-sipping-coffee', '113_15-sit-in-chair-and-get-up', '114_05-sitting-in-chair', '137_28-normal-wait', '141_20-waiting', '113_21-standing-still', '139_03-looking-around', '104_55-startrun', '104_56-runstop'];
  const lib = await new MocapLib().load('assets/mocap', clips);
  const [xg, eg] = await Promise.all([load('assets/models/xander.glb'), load('assets/models/eric.glb')]);
  const xander = new Actor(lib, xg.scene, RIG_MIXAMO(), { height: 1.84, name: 'xander' });
  const eric = new Actor(lib, eg.scene, RIG_RENDERPEOPLE(), { height: 1.8, name: 'eric' });
  scene.add(xander.root, eric.root);
  window.story = new (q.get('story') === 'coffee' ? Coffee : Story)({ scene, camera, renderer, lobby, street, xander, eric, gtao, bloom, grade, env });
  window.ready = true;
}

window.renderAt = (t) => {
  window.story.update(t);
  composer.render();
  const g = out.getContext('2d'); g.drawImage(renderer.domElement, 0, 0); drawOverlay(g, W, H, window.story.overlay || {});
  return out.toDataURL('image/jpeg', 0.93);
};
init().catch((e) => console.log('ERR ' + e.stack));
window.dbgPos = (ts) => ts.map((t) => { window.story.update(t); const x = window.story.xander.wpos('hips'), e = window.story.eric.wpos('head'); return [t, +x.x.toFixed(2), +x.y.toFixed(2), +x.z.toFixed(2), +e.x.toFixed(2), +e.y.toFixed(2), +e.z.toFixed(2)]; });
window.clipTrack = (id, step = 0.25) => { const X = window.story.xander; const d = X.lib.clips[id].dur; X.seq([{ t0: 0, clip: id, place: { x: 0, z: 0, face: 0 } }]); const r = []; for (let t = 0; t < d; t += step) { X.update(t); const h = X.wpos('hips'); r.push([+t.toFixed(2), +h.x.toFixed(2), +h.y.toFixed(2), +h.z.toFixed(2)]); } return r; };
window.handHead = (id, step = 0.25) => { const X = window.story.xander; const d = X.lib.clips[id].dur; X.seq([{ t0: 0, clip: id, place: { x: 0, z: 0, face: 0 } }]); const r = []; for (let t = 0; t < d; t += step) { X.update(t); const h = X.wpos('head'); r.push([+t.toFixed(2), +X.wpos('handL').distanceTo(h).toFixed(2), +X.wpos('handR').distanceTo(h).toFixed(2)]); } return r; };

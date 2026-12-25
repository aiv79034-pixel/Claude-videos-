// Entry: builds the world once, then renderAt(frame) draws a deterministic frame (no wall-clock time).
import * as THREE from 'three';
import { FPS } from './core/time.js';
import { INK } from './render/outline.js';
import { whenTexturesLoaded } from './render/materials.js';
import { makePipeline } from './render/post.js';
import { buildLights } from './render/lights.js';
import { buildHouse } from './env/house.js';
import { buildTown, buildSky } from './env/town.js';
import { Character } from './characters/character.js';
import { Actor, ERIC_PROPS } from './characters/actor.js';
import { CameraRig } from './camera/rig.js';
import { Story } from './story/story.js';

const q = new URLSearchParams(location.search);
const W = +(q.get('w') || 1080), H = +(q.get('h') || 1920);

async function init() {
  const canvas = document.createElement('canvas'); document.body.appendChild(canvas);
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1); renderer.setSize(W, H, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.0;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  INK.res.set(W, H); INK.scale = H / 1920;

  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(0x6a5d9c, 40, 230);
  const camera = new THREE.PerspectiveCamera(40, W / H, 0.05, 900);
  const world = { scene, camera, renderer };
  world.sky = buildSky(scene);
  world.lights = await buildLights(renderer, scene);
  world.house = buildHouse(scene);
  world.town = buildTown(scene);
  world.pip = new Character({ puppet: ERIC_PROPS }); scene.add(world.pip.root);
  world.actor = await Actor.load('assets/models/eric/eric.glb'); scene.add(world.actor.root);
  world.post = makePipeline(renderer, scene, camera, W, H);
  const story = new Story(world);
  world.rig = new CameraRig(camera, story.cameraKeys());
  await whenTexturesLoaded();
  // scale ink width with output height
  scene.traverse((o) => { if (o.material && o.material.userData && o.material.userData.isInk) o.material.uniforms.px.value *= 1; });

  window.renderAt = (frame, opts = {}) => {
    const t = frame / FPS;
    story.update(t); world.actor.sync(world.pip);
    const cam = world.rig.update(t);
    if (window.DEBUGCAM) { const d = window.DEBUGCAM; camera.position.set(d[0], d[1], d[2]); camera.lookAt(d[3], d[4], d[5]); camera.fov = d[6] || 50; camera.updateProjectionMatrix(); cam.aperture = 0; }
    story.afterCamera(t, cam);
    world.post.composer.render();
    if (opts.noImage) return null;
    return canvas.toDataURL(opts.type || 'image/png', 0.92);
  };
  window.storyUpdate = (t) => { story.update(t); world.actor.sync(world.pip); world.rig.update(t); };
  window.duration = story.duration; window.cues = story.cues; window.world = world; window.TIMES = { ...story.T, ...story.A, DURATION: story.duration };
  window.ready = true;
}
init().catch((e) => { console.error(e); window.initError = String(e.stack || e); });

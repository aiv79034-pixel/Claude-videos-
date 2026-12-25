import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { WebGLPathTracer } from 'three-gpu-pathtracer';
const q = new URLSearchParams(location.search); const W = +q.get('w') || 270, H = +q.get('h') || 480;
const r = new THREE.WebGLRenderer({ preserveDrawingBuffer: true }); r.setSize(W, H); document.body.appendChild(r.domElement);
r.toneMapping = THREE.ACESFilmicToneMapping;
const s = new THREE.Scene(); s.background = new THREE.Color(0x202020); s.environment = null;
const room = new THREE.Mesh(new THREE.BoxGeometry(4, 3, 6), new THREE.MeshStandardMaterial({ color: 0xd8d0c0, side: THREE.BackSide, roughness: 0.8 })); room.position.y = 1.5; s.add(room);
const lamp = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshStandardMaterial({ emissive: 0xffffff, emissiveIntensity: 8 })); lamp.rotation.x = Math.PI / 2; lamp.position.set(0, 2.98, 0); s.add(lamp);
const cam = new THREE.PerspectiveCamera(40, W / H, 0.05, 50); cam.position.set(0.3, 1.5, 3); cam.lookAt(0, 1.1, 0);
new GLTFLoader().load('eric.glb', async (g) => {
  g.scene.scale.setScalar(0.0087); s.add(g.scene);
  const pt = new WebGLPathTracer(r); pt.tiles.set(1, 1); pt.minSamples = 0; pt.renderDelay = 0; pt.fadeDuration = 0;
  const t0 = performance.now(); pt.setScene(s, cam); const t1 = performance.now();
  window.times = { setScene: t1 - t0, samples: [] };
  window.pt = pt; window.sample = async (n) => { const a = performance.now(); const target = pt.samples + n; let guard = 0; while (pt.samples < target && guard++ < 100000) { pt.renderSample(); r.getContext().finish(); if (guard % 5 === 0) await new Promise((res) => setTimeout(res, 0)); } return [performance.now() - a, pt.samples]; };
  window.img = () => r.domElement.toDataURL('image/jpeg', 0.9);
  window.ready = true;
});

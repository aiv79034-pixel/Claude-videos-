import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MocapLib, Actor, RIG_MIXAMO, RIG_RENDERPEOPLE } from '../../src/anim/mocap.js';
const q = new URLSearchParams(location.search);
const W = 480, H = 640;
const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); r.setSize(W, H); document.body.appendChild(r.domElement);
r.outputColorSpace = THREE.SRGBColorSpace; r.toneMapping = THREE.ACESFilmicToneMapping; r.shadowMap.enabled = true;
const s = new THREE.Scene(); s.background = new THREE.Color(0x8899aa);
s.add(new THREE.HemisphereLight(0xffffff, 0x445566, 1.5)); const d = new THREE.DirectionalLight(0xffffff, 2.5); d.position.set(2, 4, 3); d.castShadow = true; s.add(d);
const g = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.MeshStandardMaterial({ color: 0x777777 })); g.rotation.x = -Math.PI / 2; g.receiveShadow = true; s.add(g);
s.add(new THREE.GridHelper(40, 40));
const cam = new THREE.PerspectiveCamera(35, W / H, 0.05, 200);
(async () => {
  const clips = q.get('clips').split(',');
  const lib = await new MocapLib().load('/assets/mocap', clips);
  const who = q.get('who') || 'xander';
  const gl = await new GLTFLoader().loadAsync(who === 'eric' ? '/assets/models/eric.glb' : '/assets/models/xander.glb');
  const a = new Actor(lib, gl.scene, who === 'eric' ? RIG_RENDERPEOPLE() : RIG_MIXAMO(), { height: who === 'eric' ? 1.8 : 1.86 });
  s.add(a.root);
  window.info = { ratio: a.ratio, srcScale: a.srcScale, mapped: Object.keys(a.tb).length, clips: clips.map((c) => [c, lib.clips[c].dur, lib.rootAt(c, 0), lib.rootAt(c, lib.clips[c].dur)]) };
  window.seq = (list) => a.seq(list); window.A = a;
  window.shot = (t, side) => {
    a.update(t); const p = a.wpos('hips');
    const o = side === 'f' ? [0, 1.1, 4] : side === 'b' ? [0, 1.1, -4] : [4, 1.1, 0];
    const fw = new THREE.Vector3(Math.sin(a.root.rotation.y), 0, Math.cos(a.root.rotation.y));
    cam.position.set(p.x + o[0], o[1], p.z + o[2]); cam.lookAt(p.x, 0.95, p.z); r.render(s, cam);
    return [r.domElement.toDataURL('image/jpeg', 0.85), [p.x, p.z, a.root.rotation.y]];
  };
  if (q.get('ik')) { const T = new THREE.Vector3(...q.get('ik').split(',').map(Number)); const m = new THREE.Mesh(new THREE.SphereGeometry(0.03), new THREE.MeshBasicMaterial({ color: 0xff0000 })); m.position.copy(T); s.add(m); a.post = (t, A) => A.ik('arm', 'R', T, new THREE.Vector3(T.x + 0.5, T.y - 1, T.z - 0.6), 1); }
  window.ready = true;
})().catch((e) => { console.log('ERR ' + e.stack); });
window.dbg = (id) => { const a = window.A; const o = a.groundOff(id); const c = a.lib.clips[id]; const act = a.actions[id]; const out = []; for (const k in a.actions) a.actions[k].setEffectiveWeight(0); act.enabled = true; act.setEffectiveWeight(1); for (let i = 0; i <= 10; i++) { act.time = c.dur * i / 10; a.mixer.update(0); a.sb.root.position.set(0,0,0); a.sb.root.quaternion.copy(a.srcRootQ); const p = a.sb.pelvis.getWorldPosition(new (a.root.position.constructor)()); out.push([+a.footY().toFixed(2), +p.y.toFixed(2)]); } return [o, a.srcRestY, out]; };

// CICADA 3301 — 30 s investigative documentary opening (1080x1920, 30 fps).
// Deterministic: window.renderAt(t) draws the frame at time t (s) and returns a JPEG data URL.
// Timing comes from the narration (audio/words.json, audio/lines.json).
import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import * as topojson from 'topojson-client';
import { geoEquirectangular, geoContains } from 'd3-geo';
import land110 from 'world-atlas/land-110m.json';
import { create as qrCreate } from 'qrcode';

const Q = new URLSearchParams(location.search);
const W = +(Q.get('w') || 1080), H = +(Q.get('h') || 1920);
const SUB = +(Q.get('sub') || 4);            // motion-blur sub-frames per output frame
const SHUTTER = 0.5 / 30;                    // 180° shutter at 30 fps
const DUR = 30.0;

// ------------------------------------------------------------------ palette / fonts
const C = {
  ink: '#050607', grey: '#8a9096', pale: '#d9dee3', cold: '#9fc3e6', cyan: '#bfe6ff', red: '#c23a2e', paper: '#e9e6df',
};
const F = {
  disp: (w, px) => `${w} ${px}px "Inter Tight"`,
  mono: (w, px) => `${w} ${px}px "Plex Mono"`,
  serif: (px, it = false) => `${it ? 'italic 300' : '400'} ${px}px "Newsreader"`,
  rune: (px) => `${px}px "Runic"`,
};

// ------------------------------------------------------------------ math
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, u) => a + (b - a) * u;
const rng = (t, a, b) => clamp((t - a) / (b - a));
const eio = (u) => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);
const eoexp = (u) => (u >= 1 ? 1 : 1 - Math.pow(2, -10 * u));
const eiexp = (u) => (u <= 0 ? 0 : Math.pow(2, 10 * u - 10));
const eos = (u) => Math.sin((u * Math.PI) / 2);
const eios = (u) => -(Math.cos(Math.PI * u) - 1) / 2;
const ss = (a, b, x) => { const u = clamp((x - a) / (b - a)); return u * u * (3 - 2 * u); };
const fade = (t, a, b, c, d) => Math.min(ss(a, b, t), 1 - ss(c, d, t));
function mulberry(s) { return () => { s |= 0; s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const V = (x, y, z) => new THREE.Vector3(x, y, z);

// ------------------------------------------------------------------ renderer + post
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.NoToneMapping;
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x030405);
scene.fog = new THREE.FogExp2(0x030405, 0.055);
const cam = new THREE.PerspectiveCamera(34, W / H, 0.01, 200);

const rtOpt = { type: THREE.HalfFloatType, depthBuffer: false };
const rtSub = new THREE.WebGLRenderTarget(W, H, rtOpt);
const rtAcc = new THREE.WebGLRenderTarget(W, H, rtOpt);
const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType }));
composer.renderToScreen = false;
composer.addPass(new RenderPass(scene, cam));
const bloom = new UnrealBloomPass(new THREE.Vector2(W / 2, H / 2), 0.55, 0.6, 0.62);
composer.addPass(bloom);
const gradePass = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, uCA: { value: 0.0 }, uDistort: { value: 0.0 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float uCA; uniform float uDistort; varying vec2 vUv;
    void main(){
      vec2 uv=vUv; vec2 d=uv-0.5;
      uv += d*dot(d,d)*uDistort;
      float ca=0.0012+uCA; vec2 o=d*ca;
      vec3 c=vec3(texture2D(tDiffuse,uv+o).r, texture2D(tDiffuse,uv).g, texture2D(tDiffuse,uv-o).b);
      float l=dot(c,vec3(0.2126,0.7152,0.0722));
      c=mix(vec3(l),c,0.78);                                   // muted
      c=c*vec3(0.94,0.99,1.06)+vec3(0.0004,0.0006,0.0009);      // cold, barely lifted blacks
      c=c/(c+vec3(0.85))*1.85;                                  // soft shoulder
      c=pow(max(c,0.0),vec3(1.06));
      gl_FragColor=vec4(c,1.0);
    }`,
});
composer.addPass(gradePass);

const fsGeo = new THREE.PlaneGeometry(2, 2);
const fsCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const accMat = new THREE.ShaderMaterial({
  uniforms: { tSrc: { value: null }, uW: { value: 1 } }, transparent: true, depthTest: false, depthWrite: false,
  blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
  vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }',
  fragmentShader: 'uniform sampler2D tSrc; uniform float uW; varying vec2 vUv; void main(){ gl_FragColor=vec4(texture2D(tSrc,vUv).rgb*uW,1.0); }',
});
const accScene = new THREE.Scene(); accScene.add(new THREE.Mesh(fsGeo, accMat));
const finMat = new THREE.ShaderMaterial({
  uniforms: { tSrc: { value: null }, uT: { value: 0 }, uFade: { value: 1 }, uVig: { value: 1 } }, depthTest: false, depthWrite: false,
  vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }',
  fragmentShader: `uniform sampler2D tSrc; uniform float uT; uniform float uFade; uniform float uVig; varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
    void main(){
      vec3 c=texture2D(tSrc,vUv).rgb;
      vec2 d=(vUv-0.5)*vec2(0.5625,1.0); float v=1.0-smoothstep(0.18,0.72,length(d))*0.62*uVig; c*=v;
      float g=h(vUv*vec2(1080.,1920.)+fract(uT*7.31)*vec2(317.,191.)) - 0.5;
      g+= (h(floor(vUv*vec2(540.,960.))+fract(uT*3.17)*vec2(91.,57.))-0.5)*0.6;
      c+= g*0.032*(0.35+0.65*(1.0-dot(c,vec3(0.33))));
      c*=uFade;
      gl_FragColor=vec4(pow(clamp(c,0.,1.),vec3(1.0/2.2)),1.0);
    }`,
});
const finScene = new THREE.Scene(); finScene.add(new THREE.Mesh(fsGeo, finMat));

// overlay (screen-space labels; ortho in px, origin top-left)
const ovScene = new THREE.Scene();
const ovCam = new THREE.OrthographicCamera(0, 1080, 0, -1920, -10, 10);

// ------------------------------------------------------------------ canvas textures
function canvasTex(w, h, draw) {
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
  const ctx = cv.getContext('2d'); draw(ctx, w, h);
  const tx = new THREE.CanvasTexture(cv); tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 8;
  tx.minFilter = THREE.LinearMipmapLinearFilter; tx.generateMipmaps = true;
  return { tex: tx, cv, ctx };
}
const textVS = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }';
const textFS = `uniform sampler2D map; uniform float opacity; uniform float reveal; uniform float soft; uniform float sweep; uniform vec3 sweepCol; uniform float gain; uniform float revealY;
  varying vec2 vUv;
  void main(){
    vec4 c=texture2D(map,vUv);
    float p = revealY>0.5 ? 1.0-vUv.y : vUv.x;
    float m = 1.0-smoothstep(reveal*(1.0+soft)-soft, reveal*(1.0+soft), p);
    float sw = exp(-pow((vUv.x - (sweep*1.6-0.3) + (vUv.y-0.5)*0.35)/0.06,2.0));
    vec3 col = c.rgb*gain + sweepCol*sw*c.a*1.6;
    gl_FragColor=vec4(col, c.a*m*opacity);
  }`;
function texMat(tex, extra = {}) {
  return new THREE.ShaderMaterial({
    uniforms: { map: { value: tex }, opacity: { value: 1 }, reveal: { value: 1 }, soft: { value: 0.12 }, sweep: { value: -1 }, sweepCol: { value: new THREE.Color(C.cyan) }, gain: { value: 1 }, revealY: { value: 0 } },
    vertexShader: textVS, fragmentShader: textFS, transparent: true, depthWrite: false, fog: false, ...extra,
  });
}
// a plane carrying a canvas; size in world units; ppu = canvas px per unit
const PLATES = [];
function plate(wu, hu, ppu, draw, parent = scene) {
  const t = canvasTex(Math.round(wu * ppu), Math.round(hu * ppu), draw);
  PLATES.push([t, draw]);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(wu, hu), texMat(t.tex));
  m.userData.t = t; parent.add(m); return m;
}
function setU(m, o) { for (const k in o) m.material.uniforms[k].value = o[k]; m.visible = (m.material.uniforms.opacity.value > 0.002); }

function spaced(ctx, text, x, y, track) { // letter-spaced text, left aligned
  ctx.letterSpacing = `${track}px`; ctx.fillText(text, x, y); ctx.letterSpacing = '0px';
}
function wrap(ctx, text, maxW) {
  const words = text.split(' '); const lines = []; let cur = '';
  for (const w of words) { const t = cur ? cur + ' ' + w : w; if (ctx.measureText(t).width > maxW && cur) { lines.push(cur); cur = w; } else cur = t; }
  if (cur) lines.push(cur); return lines;
}

// ------------------------------------------------------------------ timeline from narration
let WORDS = [], LINES = [];
const norm = (s) => s.toLowerCase().replace(/[^a-z0-9']/g, '');
function w(word, k = 0) { let n = 0; for (const x of WORDS) if (x.w === word) { if (n === k) return x.s; n++; } console.log('missing word', word, k); return 0; }
function we(word, k = 0) { let n = 0; for (const x of WORDS) if (x.w === word) { if (n === k) return x.e; n++; } return 0; }
let S = {}; // shot boundaries

// ------------------------------------------------------------------ assets
const CARD_W = 1.1, CARD_H = 0.82;
const CARD_TEXT = ['Hello.', 'We are looking for highly intelligent individuals. To find them, we have devised a test.',
  'There is a message hidden in this image.', 'Find it, and it will lead you on the road to finding us. We look forward to meeting the few that will make it all the way through.',
  'Good luck.', '3301'];
let PHRASE = null;  // bbox of "highly intelligent individuals." in card uv
function drawCard(ctx, cw, ch) {
  ctx.fillStyle = '#000'; ctx.fillRect(0, 0, cw, ch);
  const pad = cw * 0.075; let y = ch * 0.13; const fs = cw * 0.036, lh = fs * 1.42;
  ctx.fillStyle = '#f2f2f2'; ctx.font = F.serif(fs); ctx.textBaseline = 'alphabetic';
  for (const para of CARD_TEXT) {
    const ls = wrap(ctx, para, cw - pad * 2);
    for (const l of ls) {
      ctx.fillText(l, pad, y);
      const i = l.indexOf('highly intelligent');
      if (i >= 0) {
        const x0 = pad + ctx.measureText(l.slice(0, i)).width;
        const rest = l.slice(i); const j = rest.indexOf('individuals.');
        const x1 = x0 + ctx.measureText(j >= 0 ? rest.slice(0, j + 12) : rest).width;
        PHRASE = { u0: x0 / cw, u1: x1 / cw, v: 1 - (y - fs * 0.3) / ch, line: l, y, x0, fs };
      }
      y += lh;
    }
    y += lh * 0.45;
  }
}
const post = new THREE.Group(); scene.add(post);
// imageboard-style post frame (generic, recreation)
const frame = plate(1.24, 1.26, 900, (ctx, cw, ch) => {
  const g = ctx.createLinearGradient(0, 0, 0, ch); g.addColorStop(0, '#16191c'); g.addColorStop(1, '#0d0f11');
  ctx.fillStyle = g; ctx.fillRect(0, 0, cw, ch);
  ctx.strokeStyle = 'rgba(200,210,220,0.10)'; ctx.lineWidth = 3; ctx.strokeRect(1.5, 1.5, cw - 3, ch - 3);
  ctx.fillStyle = '#7f8a93'; ctx.font = F.mono(500, 26); spaced(ctx, 'ANONYMOUS', 46, 62, 3);
  ctx.fillStyle = '#5c656d'; ctx.font = F.mono(400, 26); spaced(ctx, '01/04/12', 260, 62, 2);
  ctx.fillStyle = '#3d454c'; ctx.fillRect(46, 84, cw - 92, 2);
  // fine noise for a physical, printed-screen feel
  const r = mulberry(7); for (let i = 0; i < 9000; i++) { ctx.fillStyle = `rgba(255,255,255,${r() * 0.025})`; ctx.fillRect(r() * cw, r() * ch, 2, 2); }
}, post);
frame.position.set(0, 0.07, -0.004);
const card = plate(CARD_W, CARD_H, 1600, drawCard, post);
card.position.set(0, -0.0, 0);
// phrase highlight (E)
const hl = plate(1, 0.05, 1600, (ctx, cw, ch) => {}, post);
function buildHighlight() {
  const P = PHRASE; const cw = Math.round(CARD_W * 1600), ch = Math.round(CARD_H * 1600);
  const wpx = (P.u1 - P.u0) * cw; const hpx = P.fs * 1.9;
  const t = canvasTex(Math.round(wpx + 40), Math.round(hpx), (ctx, w2, h2) => {
    ctx.font = F.serif(P.fs); ctx.textBaseline = 'alphabetic'; ctx.fillStyle = '#ffffff';
    ctx.shadowColor = 'rgba(160,215,255,0.9)'; ctx.shadowBlur = 18;
    ctx.fillText('highly intelligent individuals.', 20, h2 * 0.62);
    ctx.shadowBlur = 0; ctx.fillStyle = 'rgba(191,230,255,0.95)'; ctx.fillRect(20, h2 * 0.78, w2 - 40, 3);
  });
  hl.geometry.dispose(); hl.geometry = new THREE.PlaneGeometry((wpx + 40) / 1600, hpx / 1600);
  hl.material.uniforms.map.value = t.tex;
  hl.position.set(-CARD_W / 2 + (P.x0 - 20 + (wpx + 40) / 2) / 1600, CARD_H / 2 - (P.y - hpx * 0.62 + hpx / 2) / 1600, 0.002);
}

// pixel grid (A/B) — samples the card
const NX = 72, NY = 54, NP = NX * NY;
const pixGeo = new THREE.PlaneGeometry(CARD_W / NX * 0.86, CARD_H / NY * 0.86);
const pixMat = new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false, fog: true, toneMapped: false });
const pix = new THREE.InstancedMesh(pixGeo, pixMat, NP); pix.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
post.add(pix);
const pixBase = [], pixCol = [], pixHidden = [], pixDepth = [], pixJit = [];
function buildPixels() {
  const cv = card.userData.t.cv; const tmp = document.createElement('canvas'); tmp.width = NX; tmp.height = NY;
  const tc = tmp.getContext('2d'); tc.drawImage(cv, 0, 0, NX, NY); const d = tc.getImageData(0, 0, NX, NY).data;
  const r = mulberry(33);
  for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) {
    const k = j * NX + i, l = d[k * 4] / 255;
    pixBase.push(V(-CARD_W / 2 + (i + 0.5) * CARD_W / NX, CARD_H / 2 - (j + 0.5) * CARD_H / NY, 0.001));
    const hid = r() < 0.06; pixHidden.push(hid);
    const g = 0.035 + l * 0.85 + r() * 0.03;
    pixCol.push(new THREE.Color(g, g, g * 1.02));
    pixDepth.push((r() - 0.5)); pixJit.push(r());
    pix.setColorAt(k, pixCol[k]);
  }
  pix.instanceColor.needsUpdate = true;
}
const _m4 = new THREE.Matrix4(), _q = new THREE.Quaternion(), _s = new THREE.Vector3(), _p = new THREE.Vector3(), _c = new THREE.Color();
function pixelState(t) {
  // A: grid visible only while the camera is close; B: depth scatter + hidden bits glow
  const pa = 1 - ss(1.2, 2.6, t);                          // fade as we pull back
  const pb = ss(S.B0 - 0.6, S.B0 + 1.2, t);               // re-appears as we push in
  const scatter = eio(rng(t, S.B0 + 0.4, S.C0 + 0.2));
  const glow = ss(S.B0 + 0.3, S.B0 + 1.4, t);
  const vis = Math.max(pa, pb) * (1 - ss(S.C0 + 0.05, S.C0 + 0.25, t));
  pixMat.opacity = vis * (1 - 0.45 * scatter); pix.visible = vis > 0.003;
  if (!pix.visible) return;
  for (let k = 0; k < NP; k++) {
    const b = pixBase[k];
    const z = b.z + scatter * (pixDepth[k] * 2.4 - 0.4 + (pixHidden[k] ? 0.9 : 0));
    const rr = Math.hypot(b.x / 0.55, b.y / 0.3); const push = scatter * Math.max(0, 1.25 - rr) * 0.9;
    _p.set(b.x * (1 + scatter * 0.25) + Math.sign(b.x || 1) * push * 0.6, b.y * (1 + scatter * 0.25) + Math.sign(b.y || 1) * push * 0.35, z);
    const sc = 1 + scatter * (pixHidden[k] ? 0.6 : 0.15);
    _m4.compose(_p, _q, _s.set(sc, sc, sc)); pix.setMatrixAt(k, _m4);
    if (pixHidden[k]) {
      const flick = 0.75 + 0.25 * Math.sin(t * 9 + pixJit[k] * 40);
      const gA = (1 - ss(0.0, 2.2, t)) * 1.0;         // the frame-0 hook: hidden bits already glint
      const g = Math.max(glow, gA) * flick;
      _c.copy(pixCol[k]).lerp(new THREE.Color(0.45, 0.7, 1.0), g * 0.8); pix.setColorAt(k, _c);
    }
  }
  pix.instanceMatrix.needsUpdate = true; pix.instanceColor.needsUpdate = true;
}

// date / location typography around the post (A)
const dateT = plate(1.3, 0.16, 1100, () => {}, scene);
const DATE_STR = 'JANUARY 4, 2012';
let dateN = -1;
function drawDate(n) {
  if (n === dateN) return; dateN = n;
  const { ctx, cv } = dateT.userData.t; ctx.clearRect(0, 0, cv.width, cv.height);
  ctx.font = F.mono(500, 78); ctx.fillStyle = C.pale; ctx.textBaseline = 'middle';
  ctx.letterSpacing = '10px';
  const s = DATE_STR.slice(0, n); const tw = ctx.measureText(DATE_STR).width; const x = (cv.width - tw) / 2;
  ctx.fillText(s, x, cv.height / 2);
  if (n < DATE_STR.length) { const cx = x + ctx.measureText(s).width + 6; ctx.fillStyle = C.cold; ctx.fillRect(cx, cv.height / 2 - 40, 34, 80); }
  ctx.letterSpacing = '0px'; dateT.userData.t.tex.needsUpdate = true;
}
dateT.position.set(0, 0.92, 0.32);
const siteT = plate(1.3, 0.09, 1100, (ctx, cw, ch) => {
  ctx.font = F.disp(500, 46); ctx.fillStyle = '#8f99a2'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.letterSpacing = '14px'; ctx.fillText('POSTED ANONYMOUSLY  ·  4CHAN', cw / 2, ch / 2);
});
siteT.position.set(0, -0.78, 0.22);

// big type in space (B, C, D)
function bigType(lines, wu, hu, ppu = 900) {
  return plate(wu, hu, ppu, (ctx, cw, ch) => {
    ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
    for (const L of lines) { ctx.font = L.font; ctx.fillStyle = L.color || C.pale; ctx.letterSpacing = `${L.track || 0}px`; if (L.glow) { ctx.shadowColor = L.glow; ctx.shadowBlur = 30; } ctx.fillText(L.text, cw / 2, ch * L.y); ctx.shadowBlur = 0; }
    ctx.letterSpacing = '0px';
  });
}
const hiddenT = bigType([{ text: 'A HIDDEN', font: F.disp(300, 120), y: 0.42, track: 34, color: '#c7d3dd' }, { text: 'MESSAGE', font: F.disp(800, 210), y: 0.86, track: 6, color: '#eef4f8', glow: 'rgba(150,210,255,0.35)' }], 1.15, 0.55);
const notT = bigType([{ text: 'NOT LOOKING FOR', font: F.disp(500, 64), y: 0.25, track: 22, color: '#9aa6b0' }, { text: 'ORDINARY', font: F.disp(800, 190), y: 0.6, track: 4, color: '#eef3f6' }, { text: 'PEOPLE', font: F.disp(800, 190), y: 0.93, track: 4, color: '#eef3f6' }], 1.3, 0.78);
const howT = bigType([{ text: "HERE'S HOW", font: F.mono(500, 62), y: 0.3, track: 16, color: C.cold }], 1.2, 0.2);
const postT = bigType([{ text: 'ONE ANONYMOUS POST', font: F.disp(800, 104), y: 0.7, track: 6, color: '#eef3f6' }], 1.3, 0.22);
const mystT = bigType([{ text: 'THE STRANGEST', font: F.disp(300, 96), y: 0.24, track: 20, color: '#c3ced8' }, { text: 'MYSTERY', font: F.disp(800, 230), y: 0.62, track: 8, color: '#f0f5f8', glow: 'rgba(150,210,255,0.3)' }, { text: 'IN INTERNET HISTORY', font: F.disp(500, 70), y: 0.88, track: 18, color: '#9aa6b0' }], 1.3, 0.8);

// dots: pixels -> people -> network (C, D)
const ND = NP;
const dGeo = new THREE.BufferGeometry();
const dA = new Float32Array(ND * 3), dB = new Float32Array(ND * 3), dN = new Float32Array(ND * 3), dSel = new Float32Array(ND), dR = new Float32Array(ND);
const dPos = new Float32Array(ND * 3);
dGeo.setAttribute('position', new THREE.BufferAttribute(dPos, 3));
dGeo.setAttribute('aSel', new THREE.BufferAttribute(dSel, 1));
dGeo.setAttribute('aR', new THREE.BufferAttribute(dR, 1));
const dMat = new THREE.ShaderMaterial({
  uniforms: { uSize: { value: 0.018 * H }, uRound: { value: 1 }, uLit: { value: 0 }, uDim: { value: 0 }, uSweep: { value: -100 }, uOp: { value: 0 }, uFogD: { value: 0.09 } },
  transparent: true, depthWrite: false,
  vertexShader: `attribute float aSel; attribute float aR; uniform float uSize; uniform float uLit; uniform float uDim; uniform float uSweep; uniform float uFogD;
    varying float vB; varying float vSel; varying float vF;
    void main(){ vec4 mv=modelViewMatrix*vec4(position,1.0); gl_Position=projectionMatrix*mv;
      float d=-mv.z; gl_PointSize = uSize*(0.55+0.9*aR*0.5) / max(d,0.05) * (1.0+aSel*uLit*0.9);
      float sw = exp(-pow((position.z-uSweep)/0.9,2.0));
      vB = mix(0.42+0.25*aR, 0.42*(1.0-uDim*0.65), uDim) + sw*0.8;
      vSel = aSel*uLit; vF = exp(-d*uFogD); }`,
  fragmentShader: `uniform float uRound; uniform float uOp; varying float vB; varying float vSel; varying float vF;
    void main(){ vec2 p=gl_PointCoord-0.5; float r=length(p);
      float sq = 1.0-smoothstep(0.45,0.5,max(abs(p.x),abs(p.y)));
      float ci = 1.0-smoothstep(0.32,0.5,r);
      float a = mix(sq,ci,uRound);
      vec3 base=vec3(0.78,0.82,0.86)*vB;
      vec3 lit=vec3(0.75,0.92,1.25)*1.9;
      vec3 col=mix(base,lit,vSel);
      gl_FragColor=vec4(col, a*uOp*mix(vF,1.0,vSel)); }`,
});
const dots = new THREE.Points(dGeo, dMat); dots.frustumCulled = false; scene.add(dots);
const SELECTED = [];
function buildDots() {
  const r = mulberry(91);
  const cols = 64, rows = Math.ceil(ND / cols);
  for (let k = 0; k < ND; k++) {
    const b = pixBase[k];
    dA[k * 3] = b.x; dA[k * 3 + 1] = b.y; dA[k * 3 + 2] = b.z; // filled at runtime with scattered pos
    const i = k % cols, j = Math.floor(k / cols);
    const x = (i / (cols - 1) - 0.5) * 7.0 + (r() - 0.5) * 0.06;
    const z = -1.2 - j * 0.32 + (r() - 0.5) * 0.06;
    dB[k * 3] = x; dB[k * 3 + 1] = -1.05 + (r() - 0.5) * 0.02; dB[k * 3 + 2] = z;
    dN[k * 3] = x * 0.9 + (r() - 0.5) * 0.4; dN[k * 3 + 1] = -1.05 + 0.25 + r() * 2.6; dN[k * 3 + 2] = z + (r() - 0.5) * 0.4;
    dR[k] = r();
  }
  // a few lit dots, in view of the C camera
  const want = [[-0.35, 9], [0.42, 6], [-1.05, 13], [0.95, 11], [0.05, 16], [-0.6, 20], [1.4, 18]];
  for (const [x, jr] of want) { const i = Math.round((x / 7 + 0.5) * (cols - 1)); const k = jr * cols + i; dSel[k] = 1; SELECTED.push(k); }
  dGeo.attributes.aSel.needsUpdate = true; dGeo.attributes.aR.needsUpdate = true;
}
// network lines between lit nodes + neighbours (D)
const netMat = new THREE.LineBasicMaterial({ color: 0x9fd0f0, transparent: true, opacity: 0, depthWrite: false, fog: false });
let net, netPairs = [];
function buildNet() {
  const pts = []; const r = mulberry(5);
  const nodes = SELECTED.slice(); for (let i = 0; i < 160; i++) nodes.push(Math.floor(r() * ND));
  for (let a = 0; a < nodes.length; a++) {
    const dist = nodes.map((b, j) => [j, Math.hypot(dN[nodes[a] * 3] - dN[b * 3], dN[nodes[a] * 3 + 1] - dN[b * 3 + 1], dN[nodes[a] * 3 + 2] - dN[b * 3 + 2])]).filter((x) => x[0] !== a).sort((p, q) => p[1] - q[1]);
    for (let n = 0; n < 3; n++) if (dist[n][1] < 1.3) netPairs.push([nodes[a], nodes[dist[n][0]], a < SELECTED.length ? 1 : r()]);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(netPairs.length * 6), 3));
  net = new THREE.LineSegments(g, netMat); net.frustumCulled = false; scene.add(net);
}
function dotsState(t) {
  const m1 = eio(rng(t, S.C0 - 0.05, S.C0 + 1.25));       // pixels -> field
  const m2 = eio(rng(t, S.D0 + 0.4, S.D0 + 2.6));          // field -> network cloud
  const op = ss(S.C0 - 0.1, S.C0 + 0.15, t) * (1 - ss(S.E0 - 0.35, S.E0 - 0.05, t));
  dMat.uniforms.uOp.value = op; dots.visible = op > 0.002;
  dMat.uniforms.uRound.value = ss(S.C0 + 0.2, S.C0 + 0.9, t);
  dMat.uniforms.uLit.value = ss(w('people') - 0.1, w('people') + 0.5, t);
  dMat.uniforms.uDim.value = ss(w('ordinary') - 0.2, w('people') + 0.4, t) * (1 - m2 * 0.6);
  dMat.uniforms.uSweep.value = lerp(1, -14, rng(t, S.D0, S.D0 + 1.6));
  if (!dots.visible) { if (net) net.visible = false; return; }
  const scatter = 1; // dA = scattered pixel position at the end of B
  for (let k = 0; k < ND; k++) {
    const b = pixBase[k];
    const ax = b.x * 1.25, ay = b.y * 1.25, az = b.z + scatter * (pixDepth[k] * 2.4 - 0.4 + (pixHidden[k] ? 0.9 : 0));
    const stag = clamp(m1 * 1.25 - pixJit[k] * 0.25);
    const u = eio(stag);
    let x = lerp(ax, dB[k * 3], u), y = lerp(ay, dB[k * 3 + 1], u), z = lerp(az, dB[k * 3 + 2], u);
    const v = eio(clamp(m2 * 1.3 - dR[k] * 0.3));
    x = lerp(x, dN[k * 3], v); y = lerp(y, dN[k * 3 + 1], v); z = lerp(z, dN[k * 3 + 2], v);
    y += Math.sin(t * 0.9 + dR[k] * 20) * 0.012 * v;
    dPos[k * 3] = x; dPos[k * 3 + 1] = y; dPos[k * 3 + 2] = z;
  }
  dGeo.attributes.position.needsUpdate = true;
  if (net) {
    const no = ss(S.D0 + 1.4, S.D0 + 2.8, t) * (1 - ss(S.E0 - 0.35, S.E0 - 0.05, t));
    net.visible = no > 0.003; netMat.opacity = no * 0.55;
    const a = net.geometry.attributes.position.array; let i = 0;
    const grow = rng(t, S.D0 + 1.4, S.D0 + 3.4);
    for (const [p, q, o] of netPairs) {
      const u = clamp(grow * 1.6 - o * 0.6);
      a[i++] = dPos[p * 3]; a[i++] = dPos[p * 3 + 1]; a[i++] = dPos[p * 3 + 2];
      a[i++] = lerp(dPos[p * 3], dPos[q * 3], u); a[i++] = lerp(dPos[p * 3 + 1], dPos[q * 3 + 1], u); a[i++] = lerp(dPos[p * 3 + 2], dPos[q * 3 + 2], u);
    }
    net.geometry.attributes.position.needsUpdate = true;
  }
}

// quote (E)
const quoteT = plate(1.2, 0.36, 1000, (ctx, cw, ch) => {
  ctx.textAlign = 'center'; ctx.fillStyle = '#eef3f6'; ctx.font = F.serif(118, true);
  ctx.fillText('\u201Chighly intelligent', cw / 2, ch * 0.42); ctx.fillText('individuals.\u201D', cw / 2, ch * 0.82);
});

// terminal (F) — illustrative; the PGP body is redacted
const TERM = [
  ['$ outguess -r image.jpg message.txt', C.cold],
  ['', ''],
  ['-----BEGIN PGP SIGNED MESSAGE-----', '#d8dde2'],
  ['Hash: SHA1', '#8f99a2'],
  ['', ''],
  ['\u2588\u2588\u2588\u2588\u2588 \u2588\u2588\u2588 \u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2588 \u2588\u2588\u2588\u2588\u2588', '#5d666e'],
  ['\u2588\u2588\u2588\u2588\u2588\u2588\u2588 \u2588\u2588 \u2588\u2588\u2588 \u2588\u2588\u2588\u2588 \u2588\u2588\u2588\u2588\u2588\u2588', '#5d666e'],
  ['\u2588\u2588\u2588\u2588\u2588\u2588 \u2588\u2588\u2588\u2588\u2588\u2588\u2588 \u2588\u2588\u2588\u2588', '#5d666e'],
  ['', ''],
  ['-----BEGIN PGP SIGNATURE-----', '#d8dde2'],
];
const term = plate(0.98, 1.0, 1000, () => {}, scene);
let termN = -1;
function drawTerm(n, t) {
  const key = n * 2 + (Math.floor(t * 2.2) % 2); if (key === termN) return; termN = key;
  const { ctx, cv } = term.userData.t; const cw = cv.width, ch = cv.height;
  ctx.clearRect(0, 0, cw, ch);
  ctx.fillStyle = 'rgba(12,15,18,0.96)'; ctx.fillRect(0, 0, cw, ch);
  ctx.strokeStyle = 'rgba(160,190,215,0.16)'; ctx.lineWidth = 3; ctx.strokeRect(1.5, 1.5, cw - 3, ch - 3);
  ctx.fillStyle = '#1b2126'; ctx.fillRect(0, 0, cw, 70);
  for (let i = 0; i < 3; i++) { ctx.fillStyle = '#39424a'; ctx.beginPath(); ctx.arc(40 + i * 34, 35, 9, 0, 7); ctx.fill(); }
  ctx.fillStyle = '#6c7780'; ctx.font = F.mono(400, 26); ctx.textAlign = 'right'; ctx.fillText('terminal', cw - 34, 44); ctx.textAlign = 'left';
  ctx.font = F.mono(400, 36); let y = 160; let left = n;
  for (const [s, col] of TERM) {
    const k = Math.max(0, Math.min(s.length, left)); left -= s.length + 1;
    if (k > 0) { ctx.fillStyle = col; ctx.fillText(s.slice(0, k), 44, y); }
    if (k < s.length && left < 0 && left + s.length + 1 >= 0 && (Math.floor(t * 2.2) % 2 === 0)) {
      ctx.fillStyle = C.cold; ctx.fillRect(44 + ctx.measureText(s.slice(0, k)).width + 4, y - 30, 18, 38);
    }
    y += 64;
  }
  term.userData.t.tex.needsUpdate = true;
}
const TERM_LEN = TERM.reduce((a, [s]) => a + s.length + 1, 0);

// phone card (G)
const phone = plate(1.1, 0.62, 1000, (ctx, cw, ch) => {
  ctx.fillStyle = C.paper; ctx.fillRect(0, 0, cw, ch);
  const r = mulberry(12); for (let i = 0; i < 14000; i++) { ctx.fillStyle = `rgba(60,50,40,${r() * 0.05})`; ctx.fillRect(r() * cw, r() * ch, 2, 2); }
  ctx.fillStyle = '#5b5750'; ctx.font = F.mono(500, 32); spaced(ctx, 'CLUE 02  /  TELEPHONE', 60, 92, 6);
  ctx.fillStyle = '#9b958b'; ctx.fillRect(60, 118, cw - 120, 2);
  ctx.fillStyle = '#16181a'; ctx.font = F.mono(500, 92);
  ctx.fillText('(', 60, 300); ctx.fillText(')', 300, 300); ctx.fillText('-', 640, 300);
  const bar = (x, wv) => { ctx.fillStyle = '#141414'; ctx.fillRect(x, 222, wv, 92); };
  bar(118, 170); bar(388, 230); bar(712, 300);
  ctx.fillStyle = C.red; ctx.font = F.mono(500, 30); spaced(ctx, 'NUMBER WITHHELD', 60, 420, 6);
  ctx.fillStyle = '#6d685f'; ctx.font = F.mono(400, 27); ctx.fillText('A recorded message waited on the line.', 60, 480);
});
// map (H)
const MAP_W = 4.2, MAP_H = 2.1;
const CITIES = [['SEATTLE', -122.33, 47.61], ['WARSAW', 21.01, 52.23], ['TOKYO', 139.69, 35.68]];
let proj;
const map = plate(MAP_W, MAP_H, 700, (ctx, cw, ch) => {
  ctx.fillStyle = '#07090b'; ctx.fillRect(0, 0, cw, ch);
  const landF = topojson.feature(land110, land110.objects.land);
  proj = geoEquirectangular().fitExtent([[40, 40], [cw - 40, ch - 40]], { type: 'Sphere' });
  const step = 13;
  for (let y = step / 2; y < ch; y += step) for (let x = step / 2; x < cw; x += step) {
    const ll = proj.invert([x, y]); if (!ll) continue;
    if (geoContains(landF, ll)) { ctx.fillStyle = 'rgba(150,170,188,0.55)'; ctx.beginPath(); ctx.arc(x, y, 2.6, 0, 7); ctx.fill(); }
  }
  ctx.strokeStyle = 'rgba(150,170,188,0.08)'; ctx.lineWidth = 1;
  for (let lon = -180; lon <= 180; lon += 30) { const [x] = proj([lon, 0]); ctx.beginPath(); ctx.moveTo(x, 40); ctx.lineTo(x, ch - 40); ctx.stroke(); }
  for (let lat = -60; lat <= 60; lat += 30) { const [, y] = proj([0, lat]); ctx.beginPath(); ctx.moveTo(40, y); ctx.lineTo(cw - 40, y); ctx.stroke(); }
});
const pins = [];
function buildPins() {
  const cw = MAP_W * 700, ch = MAP_H * 700;
  for (const [name, lon, lat] of CITIES) {
    const [x, y] = proj([lon, lat]);
    const g = new THREE.Group();
    const dot = new THREE.Mesh(new THREE.CircleGeometry(0.022, 32), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, toneMapped: false, fog: false }));
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.03, 0.036, 48), new THREE.MeshBasicMaterial({ color: 0xbfe6ff, transparent: true, toneMapped: false, fog: false }));
    const stem = new THREE.Mesh(new THREE.PlaneGeometry(0.004, 0.32), new THREE.MeshBasicMaterial({ color: 0xbfe6ff, transparent: true, opacity: 0.6, fog: false }));
    stem.position.set(0, 0.16, 0.0);
    const lab = plate(0.6, 0.1, 900, (ctx, w2, h2) => { ctx.font = F.mono(500, 44); ctx.fillStyle = '#e8eef3'; ctx.letterSpacing = '8px'; ctx.textBaseline = 'middle'; ctx.fillText(name, 8, h2 / 2); }, g);
    lab.position.set(0.32, 0.34, 0.0);
    g.add(dot, ring, stem);
    g.position.set(-MAP_W / 2 + (x / cw) * MAP_W, MAP_H / 2 - (y / ch) * MAP_H, 0.01);
    map.add(g); pins.push({ g, dot, ring, stem, lab });
  }
}
// poster (H) — illustrative: cicada silhouette + QR (encodes the word RECREATION)
function drawCicada(ctx, cx, cy, s, col) {
  ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s); ctx.fillStyle = col; ctx.strokeStyle = col;
  // wings
  const wing = (sx, rot, len, wid, alpha) => { ctx.save(); ctx.scale(sx, 1); ctx.rotate(rot); ctx.globalAlpha = alpha; ctx.beginPath(); ctx.moveTo(0, 0); ctx.bezierCurveTo(wid, 10, wid * 1.1, len * 0.7, wid * 0.35, len); ctx.bezierCurveTo(0, len * 0.95, -6, len * 0.5, 0, 0); ctx.fill(); ctx.globalAlpha = 1;
    ctx.lineWidth = 1.6; ctx.strokeStyle = 'rgba(0,0,0,0.35)'; for (let i = 1; i < 5; i++) { ctx.beginPath(); ctx.moveTo(2, 6); ctx.quadraticCurveTo(wid * 0.25 * i, len * 0.4, wid * 0.12 * i + 4, len * 0.92); ctx.stroke(); } ctx.restore(); };
  for (const sx of [-1, 1]) { wing(sx, -0.42, 190, 62, 0.85); wing(sx, -0.95, 120, 46, 0.7); }
  ctx.beginPath(); ctx.ellipse(0, 40, 26, 78, 0, 0, 7); ctx.fill();               // body
  ctx.beginPath(); ctx.ellipse(0, -18, 34, 22, 0, 0, 7); ctx.fill();              // thorax
  ctx.beginPath(); ctx.ellipse(0, -44, 30, 15, 0, 0, 7); ctx.fill();              // head
  for (const sx of [-1, 1]) { ctx.beginPath(); ctx.arc(sx * 30, -48, 9, 0, 7); ctx.fill(); }
  ctx.restore();
}
const poster = plate(0.62, 0.86, 1100, (ctx, cw, ch) => {
  ctx.fillStyle = '#e4e1da'; ctx.fillRect(0, 0, cw, ch);
  const r = mulberry(3); for (let i = 0; i < 12000; i++) { ctx.fillStyle = `rgba(70,60,50,${r() * 0.06})`; ctx.fillRect(r() * cw, r() * ch, 2, 2); }
  drawCicada(ctx, cw / 2, ch * 0.33, 1.45, '#191a1b');
  const q = qrCreate('ILLUSTRATIVE RECREATION', { errorCorrectionLevel: 'M' });
  const n = q.modules.size, s = Math.floor((cw * 0.38) / n), x0 = (cw - n * s) / 2, y0 = ch * 0.62;
  ctx.fillStyle = '#e4e1da'; ctx.fillRect(x0 - s * 2, y0 - s * 2, n * s + s * 4, n * s + s * 4);
  ctx.fillStyle = '#161616';
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) if (q.modules.data[j * n + i]) ctx.fillRect(x0 + i * s, y0 + j * s, s, s);
  // tape
  ctx.fillStyle = 'rgba(230,225,200,0.55)'; ctx.save(); ctx.translate(cw * 0.5, 14); ctx.rotate(-0.04); ctx.fillRect(-90, -16, 180, 46); ctx.restore();
});
// runes (I/J) — illustrative runic page
const RUNES = 'ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛡᛠ';
function runePage(seed) {
  return (ctx, cw, ch) => {
    ctx.fillStyle = '#0c0e10'; ctx.fillRect(0, 0, cw, ch);
    ctx.strokeStyle = 'rgba(170,190,205,0.16)'; ctx.lineWidth = 3; ctx.strokeRect(30, 30, cw - 60, ch - 60);
    const r = mulberry(seed); ctx.font = F.rune(54); ctx.fillStyle = '#b9c6d0';
    let y = 130;
    while (y < ch - 90) { let x = 80; while (x < cw - 120) { const wl = 2 + Math.floor(r() * 6); let s = ''; for (let i = 0; i < wl; i++) s += RUNES[Math.floor(r() * RUNES.length)]; ctx.fillText(s, x, y); x += ctx.measureText(s).width + 26 + (r() < 0.2 ? 20 : 0); if (r() < 0.12) { ctx.fillText('•', x - 18, y); } } y += 84; }
  };
}
const rune = plate(0.9, 1.25, 900, runePage(17));
// chain of evidence (I): copies of the textures receding
const chain = new THREE.Group(); scene.add(chain);
const chainItems = [];
function buildChain() {
  const texs = [card.userData.t.tex, term.userData.t.tex, phone.userData.t.tex, poster.userData.t.tex, rune.material.uniforms.map.value];
  const sizes = [[1.1, 0.82], [1.12, 1.0], [1.1, 0.62], [0.62, 0.86], [0.9, 1.25]];
  const r = mulberry(77); const pts = [];
  for (let i = 0; i < 26; i++) {
    const k = i % 5; const m = new THREE.Mesh(new THREE.PlaneGeometry(...sizes[k]), texMat(texs[k]));
    const p = V((r() - 0.5) * 3.2, (r() - 0.5) * 2.4, -i * 1.15 - 0.6);
    m.position.copy(p); m.rotation.set((r() - 0.5) * 0.2, (r() - 0.5) * 0.5, (r() - 0.5) * 0.12);
    chain.add(m); chainItems.push(m); pts.push(p);
  }
  const lg = new THREE.BufferGeometry().setFromPoints(pts);
  const thread = new THREE.Line(lg, new THREE.LineBasicMaterial({ color: 0xc23a2e, transparent: true, opacity: 0.0, fog: false }));
  chain.add(thread); chain.userData.thread = thread;
}

// final title (J)
const titleT = bigType([{ text: 'CICADA', font: F.disp(300, 118), y: 0.2, track: 70, color: '#cdd6de' }, { text: '3301', font: F.disp(800, 400), y: 0.7, track: 14, color: '#f3f6f8', glow: 'rgba(190,60,45,0.25)' }], 1.2, 0.8, 1000);
const unkT = bigType([{ text: 'ITS CREATORS HAVE NEVER BEEN IDENTIFIED', font: F.mono(500, 34), y: 0.6, track: 8, color: '#8f99a2' }], 1.2, 0.1, 1000);
const lineT = new THREE.Mesh(new THREE.PlaneGeometry(1, 0.0035), new THREE.MeshBasicMaterial({ color: 0xc23a2e, transparent: true, fog: false })); scene.add(lineT);

// atmosphere: dust in the air
const NDU = 700; const duG = new THREE.BufferGeometry(); const duP = new Float32Array(NDU * 3); const duR = new Float32Array(NDU);
{ const r = mulberry(4); for (let i = 0; i < NDU; i++) { duP[i * 3] = (r() - 0.5) * 6; duP[i * 3 + 1] = (r() - 0.5) * 8; duP[i * 3 + 2] = 3 - r() * 30; duR[i] = r(); } }
duG.setAttribute('position', new THREE.BufferAttribute(duP, 3)); duG.setAttribute('aR', new THREE.BufferAttribute(duR, 1));
const duMat = new THREE.ShaderMaterial({
  uniforms: { uT: { value: 0 }, uOp: { value: 0.6 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  vertexShader: `attribute float aR; uniform float uT; varying float vA; void main(){ vec3 p=position; p.y+=sin(uT*0.2+aR*30.)*0.15+uT*0.02*(aR-0.5); p.x+=cos(uT*0.17+aR*17.)*0.12;
    vec4 mv=modelViewMatrix*vec4(p,1.0); gl_Position=projectionMatrix*mv; float d=-mv.z; gl_PointSize=(2.0+aR*5.0)*${(H / 1920).toFixed(3)}*clamp(3.0/d,0.3,3.0); vA=(0.25+0.75*aR)*exp(-d*0.08)*smoothstep(0.2,1.2,d); }`,
  fragmentShader: 'uniform float uOp; varying float vA; void main(){ float r=length(gl_PointCoord-0.5); gl_FragColor=vec4(vec3(0.75,0.85,0.95)*vA*uOp*(1.0-smoothstep(0.1,0.5,r)),1.0); }',
});
const dust = new THREE.Points(duG, duMat); dust.frustumCulled = false; scene.add(dust);

// overlay label: ILLUSTRATIVE RECREATION (top-left, inside the safe area)
function ovPlate(wpx, hpx, draw) {
  const t = canvasTex(wpx, hpx, draw); PLATES.push([t, draw]); const m = new THREE.Mesh(new THREE.PlaneGeometry(wpx, hpx), texMat(t.tex)); ovScene.add(m); m.userData.t = t; return m;
}
const recLab = ovPlate(560, 54, (ctx, cw, ch) => {
  ctx.fillStyle = 'rgba(194,58,46,0.95)'; ctx.fillRect(0, 14, 8, 26);
  ctx.font = F.mono(500, 24); ctx.fillStyle = '#c9d1d8'; ctx.letterSpacing = '5px'; ctx.textBaseline = 'middle'; ctx.fillText('ILLUSTRATIVE RECREATION', 22, ch / 2 + 1);
});
recLab.position.set(72 + 280, -170 - 27, 0);
const docLab = ovPlate(640, 54, (ctx, cw, ch) => {
  ctx.fillStyle = 'rgba(159,195,230,0.95)'; ctx.fillRect(0, 14, 8, 26);
  ctx.font = F.mono(500, 24); ctx.fillStyle = '#c9d1d8'; ctx.letterSpacing = '5px'; ctx.textBaseline = 'middle'; ctx.fillText('DOCUMENTED LOCATIONS (EXAMPLES)', 22, ch / 2 + 1);
});
docLab.position.set(72 + 320, -170 - 27, 0);

// ------------------------------------------------------------------ shots
function placeShots() {
  const L = LINES;
  S.A0 = 0;
  S.B0 = L[1].s - 0.35;
  S.C0 = L[2].s - 0.15;
  S.D0 = L[3].s - 0.3;
  S.E0 = L[4].s - 0.3;
  S.F0 = L[5].s - 0.2;
  S.G0 = w('phone') - 0.55;
  S.H0 = w('posters') - 0.35;
  S.I0 = L[6].s - 0.3;
  S.J0 = L[7].s - 0.2;
  S.BLACK = we('it', 2) + 0.12;       // "...who built it." -> silence
  S.TITLE = w('or') - 0.05;
  console.log('shots', JSON.stringify(S));
}

const look = new THREE.Vector3();
function setCam(pos, tgt, fov = 34, roll = 0) {
  cam.position.copy(pos); cam.fov = fov; cam.updateProjectionMatrix(); cam.up.set(Math.sin(roll), Math.cos(roll), 0); cam.lookAt(tgt);
}
// small hand-held drift so no shot is static
function drift(t, a = 1) { return V(Math.sin(t * 0.61) * 0.006 * a + Math.sin(t * 1.7) * 0.002 * a, Math.sin(t * 0.47 + 1) * 0.005 * a, 0); }

function camera(t) {
  if (t < S.B0) { // A: macro pull-back (speed ramp: fast then slow)
    const u = eoexp(rng(t, 0.0, 3.2)), u2 = rng(t, 0, S.B0);
    const p0 = V(0.2, 0.14, 0.16), p1 = V(0, 0.07, 3.45 - 0.15 * u2);
    setCam(p0.clone().lerp(p1, u).add(drift(t)), V(lerp(0.2, 0, u), lerp(0.14, 0.07, u), 0), 34, lerp(0.05, 0, u));
    return;
  }
  if (t < S.C0) { // B: push-through into the image
    const u = eiexp(rng(t, S.B0, S.C0 + 0.3)) * 0.85 + rng(t, S.B0, S.C0) * 0.15;
    const z = lerp(3.3, -0.55, u);
    setCam(V(0, lerp(0.07, 0.0, u), z).add(drift(t, 0.6)), V(0, 0.0, z - 2), lerp(34, 40, u), Math.sin(u * 2) * 0.02);
    return;
  }
  if (t < S.D0) { // C: glide forward over the field, tilting down a little
    const u = eios(rng(t, S.C0, S.D0));
    const p = V(0, lerp(0.0, -0.45, u), lerp(-0.55, -2.2, u));
    setCam(p.add(drift(t)), V(0, lerp(-0.2, -0.95, u), p.z - 3.0), lerp(40, 38, u), 0);
    return;
  }
  if (t < S.E0) { // D: crane up over the network, ending in a whip to the right
    const u = eios(rng(t, S.D0, S.E0 - 0.25));
    const p = V(lerp(0, 0.3, u), lerp(-0.45, 1.35, u), lerp(-2.2, -3.0, u));
    const tg = V(lerp(0, 0.25, u), lerp(-0.95, 0.2, u), p.z - 3.2);
    const wh = eiexp(rng(t, S.E0 - 0.3, S.E0));         // whip: yaw right fast
    const yaw = wh * 1.1;
    const d = tg.clone().sub(p); const dx = d.x * Math.cos(yaw) - d.z * Math.sin(yaw), dz = d.x * Math.sin(yaw) + d.z * Math.cos(yaw);
    setCam(p.add(drift(t)), V(p.x + dx, p.y + d.y, p.z + dz), 38, 0);
    return;
  }
  if (t < S.F0) { // E: whip lands on the image (from the left), tracking along the phrase
    const u = eoexp(rng(t, S.E0, S.E0 + 0.55)), v = eios(rng(t, S.E0, S.F0));
    const ph = hl.position.clone().add(post.position);
    const p = V(lerp(-0.12, 0.12, v), ph.y - 0.05, 2.25 - v * 0.25);
    const yaw = (1 - u) * -1.0;
    const tg = V(lerp(-0.08, 0.08, v), ph.y - 0.22, 0);
    const d = tg.clone().sub(p); const dx = d.x * Math.cos(yaw) - d.z * Math.sin(yaw), dz = d.x * Math.sin(yaw) + d.z * Math.cos(yaw);
    setCam(p.add(drift(t)), V(p.x + dx, p.y + d.y, p.z + dz), 36, 0.03 * (1 - v));
    return;
  }
  if (t < S.G0) { // F: the card slides off; slow push on the terminal
    const u = eios(rng(t, S.F0, S.G0));
    setCam(V(lerp(0.08, 0.0, u), lerp(0.05, 0.02, u), lerp(2.85, 2.5, u)).add(drift(t)), V(0, lerp(0.0, -0.05, u), -0.3), 34, 0);
    return;
  }
  if (t < S.H0) { // G: tilt down to the phone card
    const u = eio(rng(t, S.G0, S.G0 + 0.7)), v = rng(t, S.G0, S.H0);
    setCam(V(0, lerp(0.02, -1.55, u), lerp(2.5, 2.2, v)).add(drift(t)), V(0, lerp(-0.05, -1.62, u), -0.3), 34, 0);
    return;
  }
  if (t < S.I0) { // H: pull back and track across the map, Seattle -> Warsaw -> Tokyo
    const u = eoexp(rng(t, S.H0, S.H0 + 0.9)), v = eios(rng(t, S.H0 + 0.3, S.I0));
    const mp = map.position;
    const x = lerp(-1.35, 1.55, v);
    const p = V(mp.x + x, mp.y + lerp(0.0, 0.25, u), mp.z + lerp(1.0, 2.15, u));
    setCam(p.add(drift(t)), V(mp.x + x * 0.98, mp.y + 0.28, mp.z), 34, 0);
    return;
  }
  if (t < S.J0) { // I: speed-ramped pull back through the chain of evidence, landing on runes
    const u = rng(t, S.I0, S.J0);
    const ramp = u < 0.25 ? eiexp(u / 0.25) * 0.25 : 0.25 + eoexp((u - 0.25) / 0.75) * 0.75;
    const p = V(lerp(0.4, 0.1, ramp), lerp(0.9, 0.05, ramp), lerp(9.0, -27.0, ramp));
    setCam(p.add(drift(t)), V(lerp(0.3, 0.0, ramp), lerp(0.6, 0.0, ramp), p.z - 3), lerp(34, 40, Math.sin(Math.PI * ramp)), Math.sin(ramp * Math.PI) * 0.06);
    return;
  }
  // J: slow push on the runes, then black, then title
  const u = eios(rng(t, S.J0, S.BLACK));
  const rp = rune.position;
  if (t < S.TITLE) { setCam(V(rp.x, rp.y, rp.z + lerp(1.9, 1.45, u)).add(drift(t)), V(rp.x, rp.y, rp.z), 34, 0); return; }
  const v = eios(rng(t, S.TITLE, DUR));
  setCam(V(0, 0, 60 + lerp(2.6, 2.25, v)), V(0, 0, 60 - 1), 34, 0);
}

// ------------------------------------------------------------------ world state per time
function stage(t) {
  // A/B/E: the post and card
  const postA = t < S.C0 + 0.05 || (t >= S.E0 - 0.05 && t < S.G0);
  post.visible = postA;
  const cardOp = t < S.C0 ? (t < S.B0 + 0.4 ? 1 : 1 - ss(S.B0 + 0.6, S.B0 + 1.4, t)) : 1;
  setU(card, { opacity: cardOp * (t < 0.0 ? 0 : 1) });
  setU(frame, { opacity: (t < S.C0 ? (1 - ss(S.B0 + 0.3, S.B0 + 1.0, t)) * ss(0.9, 2.0, t) : 1) * (t >= S.E0 - 0.05 && t < S.F0 + 0.8 ? 1 : (t < S.C0 ? 1 : 0)) });
  // F: card + frame slide out to the left, revealing the terminal
  const out = eio(rng(t, S.F0, S.F0 + 0.75));
  post.position.set(-out * 1.75, 0, out * 0.25); post.rotation.y = -out * 0.35;
  setU(hl, { opacity: t >= S.E0 && t < S.F0 + 0.5 ? 1 : 0, reveal: eio(rng(t, w('highly') - 0.05, we('individuals') + 0.1)), sweep: rng(t, we('individuals'), we('individuals') + 0.9) });
  // date / site (A)
  drawDate(Math.round(clamp((t - w('january') + 0.1) / 0.06, 0, DATE_STR.length)));
  setU(dateT, { opacity: (t < S.B0 + 0.6 ? 1 : 1 - ss(S.B0 + 0.2, S.B0 + 0.7, t)) * ss(w('january') - 0.2, w('january'), t) });
  setU(siteT, { opacity: fade(t, w('appeared') - 0.1, w('appeared') + 0.4, S.B0 + 0.1, S.B0 + 0.5), reveal: eio(rng(t, w('appeared'), w('chan') + 0.4)), sweep: rng(t, w('chan'), w('chan') + 1.0) });
  pixelState(t);
  // B: "A HIDDEN MESSAGE" in the clearing behind the image plane
  hiddenT.position.set(0, -0.02, -2.0);
  setU(hiddenT, { opacity: fade(t, w('hidden') - 0.05, w('hidden') + 0.35, S.C0 - 0.05, S.C0 + 0.35), reveal: eio(rng(t, w('hidden') - 0.05, w('message') + 0.2)), sweep: rng(t, w('message'), w('message') + 0.9) });
  // C
  dotsState(t);
  notT.position.set(0, lerp(-0.3, -0.36, rng(t, S.C0, S.D0)), lerp(-4.4, -4.0, rng(t, S.C0, S.D0)));
  notT.lookAt(cam.position); notT.scale.setScalar(0.62);
  setU(notT, { opacity: fade(t, w('looking') - 0.2, w('looking') + 0.2, S.D0 + 0.1, S.D0 + 0.5), reveal: eio(rng(t, w('looking') - 0.2, w('people') + 0.2)), revealY: 1, soft: 0.2, sweep: rng(t, w('people') + 0.1, w('people') + 1.0) });
  // D
  const dp = V(0.25, 0.55, -6.6);
  howT.position.copy(dp).add(V(0, 0.42, 0)); postT.position.copy(dp).add(V(0, 0.22, 0)); mystT.position.copy(dp).add(V(0, -0.22, 0));
  for (const m of [howT, postT, mystT]) { m.lookAt(cam.position); m.scale.setScalar(0.8); }
  setU(howT, { opacity: fade(t, w("here's") - 0.1, w("here's") + 0.25, S.E0 - 0.4, S.E0 - 0.2), reveal: eio(rng(t, w("here's") - 0.1, w("here's") + 0.4)) });
  setU(postT, { opacity: fade(t, w('one') - 0.05, w('one') + 0.3, w('strangest') - 0.35, w('strangest') - 0.1), reveal: eio(rng(t, w('one') - 0.05, w('post') + 0.25)) });
  setU(mystT, { opacity: fade(t, w('strangest') - 0.15, w('strangest') + 0.2, S.E0 - 0.35, S.E0 - 0.15), reveal: eio(rng(t, w('strangest') - 0.15, w('history') + 0.1)), revealY: 1, soft: 0.25, sweep: rng(t, w('mysteries'), w('mysteries') + 1.0) });
  // E: quote under the card
  quoteT.position.set(0.05, -0.66, 0.28);
  setU(quoteT, { opacity: fade(t, w('highly') - 0.1, w('highly') + 0.3, S.F0 - 0.15, S.F0 + 0.2), reveal: eio(rng(t, w('highly') - 0.1, we('individuals') + 0.1)), soft: 0.2 });
  // F: terminal
  term.position.set(0, 0.0, -0.3);
  const tn = Math.round(clamp((t - S.F0 - 0.15) / ((w('then', 0) - S.F0 - 0.3) / TERM_LEN), 0, TERM_LEN));
  if (t > S.F0 - 0.3 && t < S.H0) drawTerm(tn, t);
  setU(term, { opacity: fade(t, S.F0 - 0.25, S.F0 + 0.05, S.H0 - 0.1, S.H0 + 0.25) });
  // G: phone card below
  phone.position.set(0, -1.62, -0.3);
  setU(phone, { gain: 0.6, opacity: fade(t, S.G0, S.G0 + 0.35, S.H0 - 0.05, S.H0 + 0.3), reveal: eio(rng(t, S.G0 + 0.2, S.G0 + 0.9)), sweep: rng(t, w('number') - 0.1, w('number') + 0.9), soft: 0.3 });
  // H: map + pins + poster
  map.position.set(0, -4.4, -1.6);
  const mo = fade(t, S.H0 - 0.15, S.H0 + 0.4, S.I0 + 0.4, S.I0 + 0.9);
  setU(map, { opacity: mo, reveal: eio(rng(t, S.H0 - 0.1, S.H0 + 0.9)), soft: 0.3 });
  pins.forEach((p, i) => {
    const t0 = w('cities') - 0.25 + i * 0.28; const a = ss(t0, t0 + 0.2, t) * mo;
    p.dot.material.opacity = a; p.stem.material.opacity = a * 0.6; p.stem.scale.y = eoexp(rng(t, t0, t0 + 0.4)) + 0.001; p.stem.position.y = 0.16 * p.stem.scale.y;
    const pr = rng(t, t0, t0 + 1.1); p.ring.material.opacity = a * (1 - pr); p.ring.scale.setScalar(1 + pr * 3.5);
    setU(p.lab, { opacity: a, reveal: eio(rng(t, t0 + 0.1, t0 + 0.6)) });
  });
  const pp = V(map.position.x + lerp(-0.55, 1.75, rng(t, S.H0, S.I0)), map.position.y - 0.32, map.position.z + 0.55);
  poster.position.copy(pp); poster.rotation.set(0.05, -0.25, 0.04);
  setU(poster, { gain: 0.55, opacity: fade(t, w('posters') - 0.1, w('posters') + 0.3, S.I0 + 0.2, S.I0 + 0.6), sweep: rng(t, w('posters'), w('posters') + 1.2) });
  // I: chain of evidence
  chain.visible = t > S.I0 - 0.1 && t < S.TITLE;
  const co = fade(t, S.I0 - 0.1, S.I0 + 0.4, S.J0 + 0.6, S.J0 + 1.2);
  chainItems.forEach((m, i) => { const d = Math.abs(cam.position.z - (m.position.z + 8.0)); m.material.uniforms.opacity.value = co * 0.9 * Math.exp(-Math.max(0, d - 2) * 0.12); m.material.uniforms.gain.value = (i % 5 === 2 || i % 5 === 3) ? 0.5 : 0.85; m.visible = co > 0.003; });
  chain.position.set(0, 0, 8.0);
  chain.userData.thread && (chain.userData.thread.material.opacity = co * 0.7);
  // J: rune page at the end of the chain
  rune.position.set(0.1, 0.05, -30.0);
  setU(rune, { opacity: fade(t, S.I0 + 0.8, S.J0, S.BLACK - 0.25, S.BLACK) * 0.95, sweep: rng(t, S.J0 + 0.3, S.J0 + 1.6), gain: 1 - 0.45 * rng(t, S.J0 + 0.4, S.BLACK) });
  // title
  titleT.position.set(0, 0.05, 59.0); unkT.position.set(0, -0.42, 59.0); lineT.position.set(0, -0.32, 59.0);
  setU(titleT, { opacity: ss(S.TITLE + 0.15, S.TITLE + 0.5, t), reveal: eio(rng(t, S.TITLE + 0.1, S.TITLE + 0.9)), revealY: 1, soft: 0.3, sweep: rng(t, S.TITLE + 0.8, S.TITLE + 2.0) });
  lineT.visible = t > S.TITLE; lineT.scale.x = eoexp(rng(t, S.TITLE + 0.6, S.TITLE + 1.4)) * 0.55 + 0.0001; lineT.material.opacity = 0.9;
  setU(unkT, { opacity: ss(S.TITLE + 1.0, S.TITLE + 1.4, t), reveal: eio(rng(t, S.TITLE + 1.0, S.TITLE + 1.9)) });
  // overlay labels
  const rec = (t < S.C0 - 0.1 ? ss(1.4, 1.8, t) : 0) + (t > S.E0 + 0.2 && t < S.H0 - 0.1 ? 1 : 0);
  setU(recLab, { opacity: Math.min(1, rec) * 0.9, reveal: 1 });
  setU(docLab, { opacity: fade(t, w('cities') - 0.2, w('cities') + 0.2, S.I0 - 0.1, S.I0 + 0.2) * 0.9 });
  // dust + fog
  duMat.uniforms.uT.value = t; duMat.uniforms.uOp.value = t < S.TITLE ? 0.7 : 0.35;
  dust.position.z = t < S.I0 ? 0 : (t < S.TITLE ? -18 : 58);
  scene.fog.density = t > S.I0 && t < S.TITLE ? 0.03 : 0.055;
  // post
  const whip = Math.max(ss(S.E0 - 0.25, S.E0, t) * (1 - ss(S.E0, S.E0 + 0.35, t)), 0);
  gradePass.uniforms.uCA.value = whip * 0.004 + (t > S.I0 + 0.3 && t < S.J0 ? 0.0015 : 0);
  gradePass.uniforms.uDistort.value = whip * 0.12;
  bloom.strength = t > S.TITLE ? 0.65 : 0.5;
  // global fade: in from black over the first 6 frames; dip to black for the silence
  let f = 1;
  f *= 1 - ss(S.BLACK - 0.2, S.BLACK, t) * (1 - ss(S.TITLE + 0.05, S.TITLE + 0.35, t));
  f *= 1 - ss(DUR - 0.25, DUR, t) * 0.0;
  finMat.uniforms.uFade.value = f;
}

// ------------------------------------------------------------------ frame
function renderSub(t) {
  camera(t); stage(t);
  composer.render();
  return composer.readBuffer;
}
window.renderAt = (t) => {
  renderer.setRenderTarget(rtAcc); renderer.setClearColor(0x000000, 1); renderer.clear();
  for (let k = 0; k < SUB; k++) {
    const tt = t + (SUB > 1 ? (k / (SUB - 1) - 0.5) * SHUTTER : 0);
    const rb = renderSub(Math.max(0, Math.min(DUR - 1e-4, tt)));
    accMat.uniforms.tSrc.value = rb.texture; accMat.uniforms.uW.value = 1 / SUB;
    renderer.setRenderTarget(rtAcc); renderer.autoClear = false; renderer.render(accScene, fsCam); renderer.autoClear = true;
  }
  stage(t);
  finMat.uniforms.tSrc.value = rtAcc.texture; finMat.uniforms.uT.value = t;
  renderer.setRenderTarget(null); renderer.render(finScene, fsCam);
  renderer.autoClear = false; renderer.render(ovScene, ovCam); renderer.autoClear = true;
  return renderer.domElement.toDataURL('image/jpeg', 0.94);
};

// ------------------------------------------------------------------ boot
(async () => {
  await Promise.all([F.disp(300, 40), F.disp(500, 40), F.disp(700, 40), F.disp(800, 40), F.mono(400, 40), F.mono(500, 40), F.serif(40), F.serif(40, true), F.rune(40)].map((f) => document.fonts.load(f, 'ᚠAa')));
  WORDS = await (await fetch('audio/words.json')).json(); LINES = await (await fetch('audio/lines.json')).json();
  for (const x of WORDS) x.w = norm(x.w);
  // re-draw the canvases now that fonts exist
  const redo = (m, draw) => { const t = m.userData.t; t.ctx.clearRect(0, 0, t.cv.width, t.cv.height); draw(t.ctx, t.cv.width, t.cv.height); t.tex.needsUpdate = true; };
  for (const [t, draw] of PLATES) { t.ctx.clearRect(0, 0, t.cv.width, t.cv.height); draw(t.ctx, t.cv.width, t.cv.height); t.tex.needsUpdate = true; }
  buildHighlight(); buildPixels(); buildDots(); buildNet(); buildPins(); buildChain();
  placeShots();
  window.ready = true;
})();

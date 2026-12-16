// Ink outlines: inverted-hull shells extruded in SCREEN space so the line keeps a constant pixel width
// (~5 px near, thinner far via the distance falloff) like the reference's hand-inked look.
import * as THREE from 'three';
import { mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

export const INK = {
  res: new THREE.Vector2(1080, 1920),
  scale: 1, // resolution scale (pixel params scale with height/1920)
  enabled: false, // realistic-actor look (like the comedy references): no ink lines
};

const hullCache = new WeakMap();
function hullGeometry(geo) {
  let h = hullCache.get(geo);
  if (h) return h;
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', geo.getAttribute('position').clone());
  if (geo.index) g.setIndex(geo.index.clone());
  h = mergeVertices(g, 1e-4);
  h.computeVertexNormals(); // smooth normals => no cracks on hard-edged shapes
  hullCache.set(geo, h);
  return h;
}

const mats = new Map();
export function inkMaterial(px = 4.5, color = 0x0b0708) {
  const key = px + ':' + color;
  if (mats.has(key)) return mats.get(key);
  const m = new THREE.ShaderMaterial({
    uniforms: { px: { value: px }, res: { value: INK.res }, color: { value: new THREE.Color(color) }, falloff: { value: 9.0 } },
    vertexShader: /* glsl */`
      uniform float px; uniform vec2 res; uniform float falloff;
      #include <common>
      #include <logdepthbuf_pars_vertex>
      void main(){
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vec4 clip = projectionMatrix * mv;
        vec3 n = normalize(normalMatrix * normal);
        vec2 d = (projectionMatrix * vec4(n, 0.0)).xy;
        float l = length(d); d = l > 1e-5 ? d / l : vec2(0.0);
        float dist = -mv.z;
        float w = px * mix(1.0, 0.55, clamp((dist - 1.5) / falloff, 0.0, 1.0)); // ~5px near -> ~3px far
        clip.xy += d * w * clip.w * 2.0 / res;
        clip.z += 0.0004 * clip.w; // keep hull behind the surface
        gl_Position = clip;
        #include <logdepthbuf_vertex>
      }`,
    fragmentShader: /* glsl */`uniform vec3 color; void main(){ gl_FragColor = vec4(color, 1.0); }`,
    side: THREE.BackSide,
  });
  m.userData.isInk = true;
  mats.set(key, m);
  return m;
}

// Add an ink hull to a mesh (or every mesh in a group). opts.px line width at 1080x1920.
export function ink(obj, px = 4.5, color) {
  if (!INK.enabled) return obj;
  obj.traverse((o) => {
    if (!o.isMesh || o.userData.noInk || o.userData.isHull) return;
    const hull = new THREE.Mesh(hullGeometry(o.geometry), inkMaterial(px, color));
    hull.userData.isHull = true;
    hull.castShadow = false; hull.receiveShadow = false;
    hull.renderOrder = -1;
    o.add(hull);
    o.userData.hull = hull;
  });
  return obj;
}

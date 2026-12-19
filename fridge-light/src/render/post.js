// Film pipeline: scene (MSAA 4, half-float HDR) > GTAO (ambient occlusion / contact shadow) > Bokeh DOF
// > Unreal bloom (only emissive highlights cross threshold) > ACES Filmic tone map + sRGB > colour grade.
import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/examples/jsm/postprocessing/GTAOPass.js';
import { BokehPass } from 'three/examples/jsm/postprocessing/BokehPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';

const GradeShader = {
  uniforms: {
    tDiffuse: { value: null },
    lift: { value: new THREE.Vector3(0.012, 0.010, 0.03) },   // violet-blue shadows
    gain: { value: new THREE.Vector3(1.03, 1.0, 0.96) },      // warm highlights
    gamma: { value: new THREE.Vector3(1.0, 1.0, 1.0) },
    sat: { value: 1.06 }, contrast: { value: 1.05 }, vignette: { value: 0.28 },
    fade: { value: 0 }, // to black (opening / ending)
    aspect: { value: 1080 / 1920 },
  },
  vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: /* glsl */`
    uniform sampler2D tDiffuse; uniform vec3 lift, gain, gamma; uniform float sat, contrast, vignette, fade, aspect;
    varying vec2 vUv;
    void main(){
      vec3 c = texture2D(tDiffuse, vUv).rgb;
      c = c * gain + lift * (1.0 - c);
      c = pow(max(c, 0.0), 1.0 / gamma);
      float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
      c = mix(vec3(l), c, sat);
      c = (c - 0.5) * contrast + 0.5 + 0.0;
      // split tone: cool shadows, warm highs
      c += (vec3(-0.01, 0.0, 0.025) * (1.0 - smoothstep(0.0, 0.45, l))) + (vec3(0.02, 0.008, -0.015) * smoothstep(0.55, 1.0, l));
      vec2 p = (vUv - 0.5) * vec2(aspect, 1.0) * 1.6;
      c *= 1.0 - vignette * smoothstep(0.35, 1.05, dot(p, p));
      c *= 1.0 - fade;
      gl_FragColor = vec4(clamp(c, 0.0, 1.0), 1.0);
    }`,
};

export function makePipeline(renderer, scene, camera, W, H) {
  const rt = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 });
  const composer = new EffectComposer(renderer, rt);
  composer.setPixelRatio(1); composer.setSize(W, H);
  const render = new RenderPass(scene, camera);
  composer.addPass(render);

  const gtao = new GTAOPass(scene, camera, W, H);
  gtao.output = GTAOPass.OUTPUT.Default;
  gtao.blendIntensity = 0.85;
  gtao.updateGtaoMaterial({ radius: 0.35, distanceExponent: 1.5, thickness: 1.2, scale: 1.0, samples: 12, distanceFallOff: 1.0 });
  gtao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 6, rings: 2, samples: 12 });
  composer.addPass(gtao);

  const bokeh = new BokehPass(scene, camera, { focus: 3, aperture: 0.0, maxblur: 0.008 });
  composer.addPass(bokeh);

  const bloom = new UnrealBloomPass(new THREE.Vector2(W / 2, H / 2), 0.22, 0.5, 1.0);
  composer.addPass(bloom);
  composer.addPass(new OutputPass());
  const grade = new ShaderPass(GradeShader);
  grade.uniforms.aspect.value = W / H;
  composer.addPass(grade);
  return { composer, gtao, bokeh, bloom, grade };
}

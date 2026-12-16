// Final display-space grade: gentle S-curve, warm/teal split, vignette, fade to black.
import * as THREE from 'three';
export const GradeShader = {
  uniforms: { tDiffuse: { value: null }, res: { value: new THREE.Vector2(1080, 1920) }, vig: { value: 0.32 }, fade: { value: 0 }, contrast: { value: 1.06 }, sat: { value: 1.05 }, warm: { value: 0.03 }, flash: { value: 0 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: `
    uniform sampler2D tDiffuse; uniform vec2 res; uniform float vig, fade, contrast, sat, warm, flash; varying vec2 vUv;
    void main(){
      vec3 c = texture2D(tDiffuse, vUv).rgb;
      float l = dot(c, vec3(0.2126,0.7152,0.0722));
      c = mix(vec3(l), c, sat);
      c = (c - 0.5) * contrast + 0.5;
      c += vec3(warm, warm*0.35, -warm*0.6) * smoothstep(0.35, 0.9, l) + vec3(-warm*0.4, warm*0.1, warm*0.5) * (1.0 - smoothstep(0.0, 0.35, l));
      vec2 p = (vUv - 0.5) * vec2(res.x/res.y, 1.0) * 1.6;
      c *= 1.0 - vig * smoothstep(0.35, 1.25, length(p));
      c = mix(c, vec3(1.0), flash);
      c *= 1.0 - fade;
      gl_FragColor = vec4(clamp(c, 0.0, 1.0), 1.0);
    }`,
};

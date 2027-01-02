import * as T from 'three';import {E} from './core.js';
// The sky is worked out once and kept as a picture all round
export function bakeSky(m){const W=4096,H=2048,rt=new T.WebGLRenderTarget(W,H,{type:T.HalfFloatType,minFilter:T.LinearFilter,magFilter:T.LinearFilter,depthBuffer:false,wrapS:T.RepeatWrapping});
 const mt=m.material.clone();mt.uniforms=m.material.uniforms;mt.side=2;mt.depthTest=false;mt.vertexShader='varying vec3 d;void main(){float a=(uv.x-.5)*6.2831853,b=(uv.y-.5)*3.14159265;d=vec3(0.);d.x=a;d.y=b;gl_Position=vec4(position.xy,0.,1.);}';mt.fragmentShader=mt.fragmentShader.replace('vec3 v=normalize(d);','vec3 v=vec3(cos(d.y)*sin(d.x),sin(d.y),cos(d.y)*cos(d.x));');
 const q=new T.Mesh(new T.PlaneGeometry(2,2),mt);q.frustumCulled=false;E.r.setRenderTarget(rt);E.r.render(q,new T.OrthographicCamera(-1,1,1,-1,0,1));E.r.setRenderTarget(null);
 const s=new T.ShaderMaterial({side:1,depthWrite:false,uniforms:{t:{value:rt.texture}},vertexShader:m.material.vertexShader,fragmentShader:'varying vec3 d;uniform sampler2D t;void main(){vec3 v=normalize(d);gl_FragColor=vec4(texture2D(t,vec2(atan(v.x,v.z)/6.2831853+.5,asin(clamp(v.y,-1.,1.))/3.14159265+.5)).rgb,1.);}'});
 const x=new T.Mesh(m.geometry,s);x.frustumCulled=false;x.renderOrder=-10;return x}

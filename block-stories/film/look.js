import * as T from 'three';import {E,V,K,look} from './core.js';
// Sky dome: gradient, sun and heaps of cloud drawn in the shader
import {bakeSky} from './bake.js';
export function sky(o={}){const m=new T.ShaderMaterial({side:1,depthWrite:false,uniforms:{top:{value:new T.Color(o.top||'#1257c4')},mid:{value:new T.Color(o.mid||'#4a97ea')},hor:{value:new T.Color(o.hor||'#bfdcf6')},cl:{value:o.cloud??1},sun:{value:V(...K.sun).normalize()},sh:{value:new T.Color(o.shade||'#aebfd8')},lt:{value:new T.Color(o.light||'#ffffff')},k:{value:o.k??1.15},low:{value:o.low??.02}},vertexShader:'varying vec3 d;void main(){d=position;vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position,1.);gl_Position=p.xyww;}',
 fragmentShader:`varying vec3 d;uniform vec3 top,mid,hor,sun,sh,lt;uniform float cl,k,low;float h(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
 float n(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z);}
 float fb(vec3 p){float a=.5,s=0.;for(int i=0;i<6;i++){s+=a*n(p);p=p*2.03+7.1;a*=.5;}return s;}
 float den(vec3 v){vec3 q=vec3(v.x,v.y*2.1,v.z)*3.1;float b=fb(q+11.);return smoothstep(.50,.66,b+.10*fb(q*3.)-.02-.20*smoothstep(.30,.75,v.y)+.10*smoothstep(.22,.02,v.y));}
 void main(){vec3 v=normalize(d);float y=max(v.y,0.);vec3 c=mix(hor,mid,smoothstep(0.,.22,y));c=mix(c,top,smoothstep(.15,.75,y));float g=max(dot(v,sun),0.);c+=vec3(1.,.9,.7)*(pow(g,900.)*8.+pow(g,24.)*.18);
 if(cl>0.&&v.y>low){float a=den(v)*smoothstep(low,low+.05,v.y);if(a>.001){vec3 s=normalize(v+sun*.055),s2=normalize(v+sun*.14);float o=(den(s)+den(s2))*.5;vec3 w=mix(lt,sh,clamp(o*.95-.12+.25*(1.-v.y*3.),0.,1.));c=mix(c,w,a*cl*.96);}}
 gl_FragColor=vec4(c*k,1.);}`});const x=new T.Mesh(new T.SphereGeometry(10,48,32),m);x.frustumCulled=false;x.renderOrder=-10;return bakeSky(x)}

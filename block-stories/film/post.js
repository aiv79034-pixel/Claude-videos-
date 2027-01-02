import * as T from 'three';import {E,K} from './core.js';
// Colour as in the town films: AgX with high contrast, then the "cinema" grade (local contrast, soft knee, warm lights, cool deep shadows)
export const cinema=new T.ShaderMaterial({depthTest:false,depthWrite:false,uniforms:{a:{value:null},b:{value:null},c:{value:null},ex:{value:1},px:{value:new T.Vector2(1/1080,1/1920)},vig:{value:.16},pow:{value:1.22},sat:{value:1.06}},vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:`varying vec2 v;uniform sampler2D a,b,c;uniform float ex,vig,pow_,sat;uniform vec2 px;
float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
const mat3 AI=mat3(.856627153315983,.137318972929847,.11189821299995,.0951212405381588,.761241990602591,.0767994186031903,.0482516061458583,.101439036467562,.811302368396859);
const mat3 AO=mat3(1.1271005818144368,-.1413297634984383,-.14132976349843826,-.11060664309660323,1.157823702216272,-.11060664309660294,-.016493938717834573,-.016493938717834257,1.2519364065950405);
const mat3 R2=mat3(.6274,.0691,.0164,.3293,.9195,.0880,.0433,.0113,.8956);const mat3 R7=mat3(1.6605,-.1246,-.0182,-.5876,1.1329,-.1006,-.0728,-.0083,1.1187);
vec3 agx(vec3 x){x=R2*x;x=AI*x;x=max(x,1e-10);x=clamp((log2(x)+12.47393)/16.5,0.,1.);vec3 q=x*x,z=q*q;x=15.5*z*q-40.14*z*x+31.96*z-6.868*q*x+.4298*q+.1191*x-.00232;float l=dot(x,vec3(.2126,.7152,.0722));x=pow(max(x,0.),vec3(POWV));l=dot(x,vec3(.2126,.7152,.0722));x=l+(x-l)*SATV;x=AO*x;x=pow(max(x,0.),vec3(2.2));x=R7*x;return pow(clamp(x,0.,1.),vec3(1./2.2));}
vec3 tone(vec2 u){return agx((texture2D(a,u).rgb+max(texture2D(b,u).rgb,0.)*.14)*ex);}
void main(){vec3 x=tone(v);float L=dot(x,vec3(.2126,.7152,.0722));
 // local contrast against a wide blur (taken from the small blurred picture)
 vec3 w=agx(texture2D(c,v).rgb*ex);float B=dot(w,vec3(.2126,.7152,.0722));float Ln=clamp(L+.30*(L-B)*(1.-abs(2.*L-1.)),0.,1.);x*=(Ln+1e-4)/(L+1e-4);
 vec3 s=x*x*(3.-2.*x);x+=.18*(s-x);x=(x-.004)/.996;x=pow(clamp(x,0.,1.),vec3(.96));
 L=dot(x,vec3(.2126,.7152,.0722));float gr=clamp((x.g-max(x.r,x.b))*4.,0.,1.);x=L+(x-L)*(1.05-.12*gr);x.r+=.04*gr*x.g;x=clamp(x,0.,1.);
 L=dot(x,vec3(.2126,.7152,.0722));float mx=max(x.r,max(x.g,x.b)),mn=min(x.r,min(x.g,x.b)),st=(mx-mn)/(mx+1e-4),q=.70;x=L+(x-L)*(q*(1.-exp(-st/q))+1e-4)/(st+1e-4)*1.10;x=.018+x*.982;
 float sky=clamp((x.b-max(x.r,x.g))*5.,0.,1.),wm=.05*(1.-sky)*clamp(L*2.,0.,1.);x.r*=1.+wm;x.b*=1.-wm;x.b+=.03*clamp(1.-L*3.,0.,1.);
 vec2 p=v-.5;x*=1.-vig*dot(p,p)*1.6;x+=(h(gl_FragCoord.xy)-.5)*.012;gl_FragColor=vec4(x,1.);}`.replace('POWV','1.16').replace('SATV','1.30')});

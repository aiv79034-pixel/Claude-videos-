// GeoShorts WebGL2 renderer: photoreal Earth + map in ONE continuous 3D space.
// Each pixel casts a ray from the perspective camera into the unit sphere -> lon/lat -> the finest baked
// texture that is not minified (LOD), then the country overlay (fills, borders, shrink fronts, growth
// masks, flag fills, white flash) is applied on the ground, so everything stays attached during rotation,
// dives and zooms. Outside the sphere: reference backdrop (teal -> navy) + halo + thin cyan rim.
import { pose } from './camera.js';

const MAXREG = 4, PAL_W = 4096, PAL_ROWS = 8, MAXFLAGS = 24;

const VS = `#version 300 es
in vec2 p; out vec2 uv; void main(){ uv = p*0.5+0.5; gl_Position = vec4(p,0.,1.); }`;

const FS = `#version 300 es
precision highp float; precision highp int; precision highp sampler2DArray;
in vec2 uv; out vec4 o;
uniform vec2 res, shift; uniform vec3 camP, camF, camR, camU; uniform float fpx, camC, time, flatMode;
uniform sampler2D gTex; uniform highp usampler2D gOv;
uniform sampler2D rTex0, rTex1, rTex2, rTex3; uniform highp usampler2D rOv0, rOv1, rOv2, rOv3;
uniform vec4 rBox[${MAXREG}]; uniform vec4 fineBase; uniform float featherPx; uniform vec2 fineCam, rOff[${MAXREG}]; uniform vec2 rSize[${MAXREG}]; uniform int nReg; uniform vec2 gSize;
uniform highp sampler2D pal; uniform sampler2DArray flags;
uniform float baseBorder, borderPx, fillMix, satDim, exposure, vignette, bgMix;
uniform vec3 bgTop, bgMid, bgBot, haloCol, rimCol;
uniform vec4 mstyle; uniform vec2 sheet;   // reference map looks: old parchment, dark political, blank white, blueprint (weights 0..1); sheet = (on, border px)
uniform vec4 paper; uniform float paperPx, dim; uniform vec2 vigTB;   // paper: lon, lat, radius km of the satellite reveal, on
uniform vec4 band; uniform vec3 bandE, bandW;   // band: lon of dividing meridian, fill alpha, line alpha, line px
const float PI = 3.14159265358979;

vec4 P(int id, int row){ return texelFetch(pal, ivec2(id, row), 0); }
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),f.x), mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x), f.y); }
float fbm(vec2 p){ float a=0.5, s=0.; for(int i=0;i<5;i++){ s+=a*noise(p); p*=2.03; a*=0.5; } return s; }

// overlay sample: id (16 bit) + distance km
void ovAt(highp usampler2D t, vec2 sz, vec2 tc, out int id, out float dkm){
  ivec2 q = ivec2(clamp(tc*sz, vec2(0.), sz-1.));
  uvec4 v = texelFetch(t, q, 0);
  id = int(v.r) | (int(v.g) << 8);
  dkm = float(v.b | (v.a << 8)) * 0.1;
}
// bilinear distance (smooth fronts) - manual since integer textures cannot be filtered
float distLin(highp usampler2D t, vec2 sz, vec2 tc){
  vec2 f = tc*sz - 0.5; vec2 i = floor(f); vec2 w = f - i;
  ivec2 a = ivec2(clamp(i, vec2(0.), sz-1.)), b = ivec2(clamp(i+1., vec2(0.), sz-1.));
  uvec4 v00=texelFetch(t,a,0), v10=texelFetch(t,ivec2(b.x,a.y),0), v01=texelFetch(t,ivec2(a.x,b.y),0), v11=texelFetch(t,b,0);
  float d00=float(v00.b|(v00.a<<8)), d10=float(v10.b|(v10.a<<8)), d01=float(v01.b|(v01.a<<8)), d11=float(v11.b|(v11.a<<8));
  return mix(mix(d00,d10,w.x), mix(d01,d11,w.x), w.y)*0.1;
}
int ownerOf(int id){ return id==0 ? 0 : int(P(id,1).w); }

float pixOf(float f){ return 1.0 / f; }
vec3 blueprint(vec2 minor, vec2 major, vec2 uv2){
  vec3 c = mix(vec3(0.075, 0.27, 0.50), vec3(0.115, 0.36, 0.60), smoothstep(0.9, 0.1, length(uv2 - vec2(0.5, 0.6))));
  c += vec3(0.10, 0.14, 0.17) * 0.55 * (1. - smoothstep(0.3, 1.3, min(minor.x, minor.y)));
  c += vec3(0.16, 0.20, 0.22) * 0.75 * (1. - smoothstep(0.4, 1.6, min(major.x, major.y))); return c; }
vec3 background(vec2 fc, float rayMiss, float halo){
  float y = fc.y / res.y;                          // 0 bottom .. 1 top
  vec3 c = y > 0.5 ? mix(bgMid, bgTop, smoothstep(0.5, 1.0, y)) : mix(bgBot, bgMid, smoothstep(0.0, 0.5, y));
  c = mix(c, haloCol, halo);
  // faint stars
  vec2 g = floor(fc / 3.0); float h = hash(g);
  if (h > 0.9965) c += vec3(0.25) * (h - 0.9965) / 0.0035 * (0.4 + 0.6 * hash(g + 7.));
  return c;
}

void main(){
  vec2 fc = uv * res - shift;   // shift: split-screen panel offset
  vec3 d = normalize(camF * fpx + camR * (fc.x - res.x*0.5) + camU * (fc.y - res.y*0.5));
  float b = dot(camP, d);
  float disc = b*b - camC;
  float pixAng = 1.0 / fpx;
  vec3 p; float mu, t, lon, lat; vec2 fineD = vec2(0.); bool fine = false;   // fine: offsets from the view centre (32-bit floats are too coarse below ~5 km)
  if (flatMode > 0.5) {   // flat Web-Mercator plane (z = 0)
    if (d.z >= -1e-4) { o = vec4(background(fc, 1., 0.), 1.); return; }
    t = -camP.z / d.z; vec3 q = camP + d * t;
    lon = q.x; lat = 2. * atan(exp(q.y)) - 1.5707963;
    if (fineBase.w > 0.5) { fine = true; vec2 g = fineCam + d.xy * t; float c0 = cos(radians(fineBase.y)), s0 = sin(radians(fineBase.y)); fineD = degrees(vec2(g.x, c0 * g.y * (1. - 0.5 * s0 * g.y - g.y * g.y * (1. - 2. * s0 * s0) / 6.))); }
    if (sheet.x > 0.) {   // the whole world as ONE printed sheet lying on a blueprint table
      vec2 e = vec2(3.14159265 - abs(q.x), 2.78 - abs(q.y + 0.10)); float ed = min(e.x, e.y), px = t * pixOf(fpx) ;
      float bw = sheet.y * px, k = smoothstep(-px, px, ed + bw) ;
      vec2 gq = q.xy * 5.0; vec2 gl2 = abs(fract(gq) - 0.5) / fwidth(gq), gb = abs(fract(gq / 5.) - 0.5) / fwidth(gq / 5.);
      vec3 bp = blueprint(gl2, gb, fc / res);
      bp *= 1. - 0.55 * smoothstep(0.22, 0., length(max(-(e + bw) + vec2(0., 0.03), 0.)));   // soft shadow of the sheet
      if (ed < -bw - px) { o = vec4(mix(vec3(0.), bp, 1.), 1.); return; }
      if (ed < 0.) { o = vec4(mix(bp, vec3(0.97), k), 1.); return; }
    }
    lon = mod(lon + 3.14159265, 6.2831853) - 3.14159265;
    p = vec3(cos(lat) * sin(lon), sin(lat), cos(lat) * cos(lon));
    mu = max(-d.z, 1e-3); t *= cos(lat);
  } else {
  // closest approach of ray to centre -> halo/rim outside the sphere
  float tc = -b; vec3 cpt = camP + d * max(tc, 0.); float rc = length(cpt);
  if (disc < 0. || -b < 0.) {
    float camDist = length(camP);
    float e = (rc - 1.0) / max(camDist * pixAng, 1e-6);          // pixels outside the limb
    float rPx = 1.0 / (camDist * pixAng);                          // globe radius in px (approx)
    float halo = exp(-max(rc - 1.0, 0.) / 0.085) * 0.75 + exp(-max(rc-1.,0.)/0.022)*0.35;
    vec3 c = background(fc, 1., clamp(halo, 0., 1.));
    c += rimCol * exp(-e / max(rPx*0.010, 1.2)) * 0.85;            // thin cyan rim
    o = vec4(c, 1.); return;
  }
  t = camC / (-b + sqrt(disc));                               // stable near-surface root
  p = normalize(camP + d * t);
  lon = atan(p.x, p.z); lat = asin(clamp(p.y, -1., 1.));
  mu = max(dot(p, -d), 1e-3);
  }
  float lonD = degrees(lon), latD = degrees(lat);
  // pixel footprint on ground (radians of arc) for LOD
  float foot = t * pixAng / mu;
  // ---------------- base texture (finest non-minified region, feathered) ----------------
  vec2 gtc = vec2((lonD + 180.) / 360., (90. - latD) / 180.);
  // seam-safe mip selection at the antimeridian: take derivatives of a coordinate that is continuous there
  vec2 gtc2 = vec2(fract(gtc.x + 0.5), gtc.y);
  vec2 dx1 = dFdx(gtc), dy1 = dFdy(gtc), dx2 = dFdx(gtc2), dy2 = dFdy(gtc2);
  vec2 ddx = abs(dx1.x) < abs(dx2.x) ? dx1 : dx2, ddy = abs(dy1.x) < abs(dy2.x) ? dy1 : dy2;
  vec3 col = textureGrad(gTex, gtc, ddx, ddy).rgb;
  int ovSrc = -1; vec2 ovTc = gtc; vec2 ovSz = gSize;
  float gTexel = radians(360.) / gSize.x;
  float bestTexel = gTexel;
  for (int k = ${MAXREG} - 1; k >= 0; k--) {   // coarse to fine, so that the soft edge of a fine picture shows the coarser one under it
    int i = k; if (i >= nReg) continue;
    vec4 bx = rBox[i];
    vec2 rtc = fine ? vec2((rOff[i].x + fineD.x) / (bx.y - bx.x), (rOff[i].y - fineD.y) / (bx.w - bx.z)) : vec2((lonD - bx.x) / (bx.y - bx.x), (bx.w - latD) / (bx.w - bx.z));
    if (rtc.x < 0. || rtc.x > 1. || rtc.y < 0. || rtc.y > 1.) continue;
    float texel = radians(bx.y - bx.x) / rSize[i].x;
    if (texel > bestTexel) continue;
    // LOD weight: use region when its texel is not much smaller than the pixel footprint
    float lod = smoothstep(0.12, 0.35, texel / foot);
    vec2 ed = min(rtc, 1. - rtc) * rSize[i];
    float feather = smoothstep(0., featherPx, min(ed.x, ed.y));
    float w = lod * feather;
    if (w <= 0.) continue;
    vec3 rc3 = i==0 ? texture(rTex0, rtc).rgb : i==1 ? texture(rTex1, rtc).rgb : i==2 ? texture(rTex2, rtc).rgb : texture(rTex3, rtc).rgb;
    col = mix(col, rc3, w);
    if (w > 0.5) { ovSrc = i; ovTc = rtc; ovSz = rSize[i]; bestTexel = texel; }
  }
  // ---------------- overlay ----------------
  int id; float dk;
  if (ovSrc == 0) ovAt(rOv0, ovSz, ovTc, id, dk); else if (ovSrc == 1) ovAt(rOv1, ovSz, ovTc, id, dk);
  else if (ovSrc == 2) ovAt(rOv2, ovSz, ovTc, id, dk); else if (ovSrc == 3) ovAt(rOv3, ovSz, ovTc, id, dk);
  else ovAt(gOv, ovSz, ovTc, id, dk);
  float dl = ovSrc == 0 ? distLin(rOv0, ovSz, ovTc) : ovSrc == 1 ? distLin(rOv1, ovSz, ovTc) : ovSrc == 2 ? distLin(rOv2, ovSz, ovTc) : ovSrc == 3 ? distLin(rOv3, ovSz, ovTc) : distLin(gOv, ovSz, ovTc);
  float kmPerPx = foot * 6371.0;
  // ---------------- paper atlas look (pencil-hatched sea, cream land), satellite revealed inside a radius ----------------
  float pk = 0., hatch = 0., litA = 0.;
  if (paper.w > 0.) {
    vec3 sp = vec3(cos(radians(paper.y))*sin(radians(paper.x)), sin(radians(paper.y)), cos(radians(paper.y))*cos(radians(paper.x)));
    float gd = acos(clamp(dot(sp, p), -1., 1.)) * 6371.0;
    pk = paper.w * smoothstep(paper.z - 90., paper.z + 90., gd + (fbm(vec2(lonD, latD) * 0.35) - 0.5) * 700.);
    vec2 m = vec2(lon, log(tan(0.7853982 + lat * 0.5))) * paperPx;             // map pixels: the strokes stick to the map
    vec2 h1 = vec2(m.x * 0.80 + m.y * 0.60, -m.x * 0.60 + m.y * 0.80);
    hatch = noise(vec2(h1.x * 0.018, h1.y * 0.30)) * 0.62 + noise(vec2(h1.x * 0.05, h1.y * 0.62) + 9.) * 0.38;
    float grain = noise(m * 0.55) * 0.5 + noise(m * 1.1) * 0.5;
    bool isLand = id > 0 && id < 1000 || id >= 1900;
    vec3 sea = vec3(0.545, 0.773, 0.827) * (0.93 + 0.14 * hatch) + (grain - 0.5) * 0.05;
    vec3 land = vec3(0.880, 0.850, 0.765) * (0.975 + 0.05 * grain);
    vec3 pc = isLand ? land : sea;
    vec2 gl = abs(fract(vec2(lonD, latD) / 10. + 0.5) - 0.5) * 10. * 111.32 / max(kmPerPx, 1e-6);
    pc *= 1. - 0.10 * (1. - smoothstep(0.4, 1.6, min(gl.x * cos(lat), gl.y)));   // faint graticule
    col = mix(col, pc, pk);
  }
  // ---------------- reference map looks ----------------
  float oldW = 0.;
  if (mstyle.x + mstyle.y + mstyle.z > 0.) {
    float L0 = dot(col, vec3(0.299, 0.587, 0.114)); float rel = clamp((dFdx(L0) - dFdy(L0)) * 1.5, -0.13, 0.13);   // relief from the satellite picture, lit from the upper left
    bool isLand2 = id > 0 && id < 1000 || id >= 1900; float wat = isLand2 ? smoothstep(1.35, 1.7, col.b / max(col.r, 0.02)) * smoothstep(0.42, 0.25, col.r) : 1.;   // lakes count as sea
    vec2 mm = vec2(lon, log(tan(0.7853982 + lat * 0.5))) * 900.; float gr = noise(mm * 0.9) * 0.6 + noise(mm * 2.3) * 0.4, bl = fbm(mm * 0.012 + 11.);
    vec2 gd2 = abs(fract(vec2(lonD, latD) / 10. + 0.5) - 0.5) * 10. * 111.32 / max(kmPerPx, 1e-6); float grat = 1. - smoothstep(0.3, 1.5, min(gd2.x * cos(lat), gd2.y));
    float shore = 0.;   // soft shadow of the coast on the sea (sea-to-sea lines between named seas must not show)
    if (!isLand2 && dl < kmPerPx * 9.) for (int k = 0; k < 8; k++) {
      float an = 0.785398 * float(k), of2 = kmPerPx * (k % 2 == 0 ? 8. : 5.) / 6371.0; float lo3 = lonD + degrees(cos(an) * of2 / max(cos(lat), 0.05)), la3 = latD + degrees(sin(an) * of2);
      vec2 tc3 = ovSrc >= 0 ? vec2((lo3 - rBox[ovSrc].x) / (rBox[ovSrc].y - rBox[ovSrc].x), (rBox[ovSrc].w - la3) / (rBox[ovSrc].w - rBox[ovSrc].z)) : vec2((lo3 + 180.) / 360., (90. - la3) / 180.); int id3; float d3;
      if (ovSrc == 0) ovAt(rOv0, ovSz, tc3, id3, d3); else if (ovSrc == 1) ovAt(rOv1, ovSz, tc3, id3, d3); else if (ovSrc == 2) ovAt(rOv2, ovSz, tc3, id3, d3); else if (ovSrc == 3) ovAt(rOv3, ovSz, tc3, id3, d3); else ovAt(gOv, ovSz, tc3, id3, d3);
      if (id3 > 0 && id3 < 1000 || id3 >= 1900) shore += 0.125; }
    vec3 pl = vec3(0.650, 0.595, 0.452) * (0.93 + 0.12 * bl + 0.07 * (gr - 0.5)) * (1. + rel * 1.25), ps = vec3(0.383, 0.545, 0.542) * (0.90 + 0.20 * bl + 0.05 * (gr - 0.5)) * (1. - 0.45 * shore);
    vec3 parch = mix(pl, ps, wat); parch *= 1. + 0.05 * grat;
    float hid = hash(vec2(float(ownerOf(id)), 3.7)); vec3 pal2 = hid < 0.17 ? vec3(0.47, 0.35, 0.31) : hid < 0.34 ? vec3(0.44, 0.42, 0.28) : hid < 0.5 ? vec3(0.42, 0.32, 0.36) : hid < 0.67 ? vec3(0.36, 0.33, 0.40) : hid < 0.84 ? vec3(0.45, 0.40, 0.27) : vec3(0.33, 0.38, 0.34);
    vec3 darkm = mix(pal2 * (0.86 + 0.16 * bl) * (1. + rel), vec3(0.205, 0.255, 0.250) * (0.86 + 0.26 * bl) * (1. - 0.5 * shore), wat); darkm *= 1. + 0.16 * grat;
    vec3 white = mix(vec3(0.985), vec3(0.885, 0.915, 0.915) + 0.02 * (gr - 0.5) + 0.05 * grat, wat);
    col = mix(col, parch, mstyle.x); col = mix(col, darkm, mstyle.y); col = mix(col, white, mstyle.z); oldW = clamp(mstyle.x + mstyle.y + mstyle.z, 0., 1.);
  }
  vec3 base = col;
  float baseL = dot(base, vec3(0.299, 0.587, 0.114));
  if (id > 0) {
    vec4 fill = P(id, 0), p1 = P(id, 1), grow = P(id, 2), take = P(id, 3), fl = P(id, 4), fb = P(id, 5), fx = P(id, 6);
    float shrinkKm = p1.x;
    // effective edge distance (km). Interior distance shrinks the region from every border/coast.
    float edge = dl - shrinkKm;
    float aa = kmPerPx * 0.9;
    float inside = smoothstep(-aa, aa, edge);
    // region growth mask (seeded, noisy front)
    float gm = 1.0;
    if (grow.z >= 0.) {
      vec3 sp = vec3(cos(radians(grow.y))*sin(radians(grow.x)), sin(radians(grow.y)), cos(radians(grow.y))*cos(radians(grow.x)));
      float gd = acos(clamp(dot(sp, p), -1., 1.)) * 6371.0;
      float n = (fbm(vec2(lonD, latD) * fx.x + 3.7) - 0.5) * grow.w;
      float fe = max(aa * 1.5, fx.y);                 // fx.y = feather (km): soft wipe edge (R5 flag flow-in)
      gm = smoothstep(grow.z + fe, grow.z - fe, gd + n);
    }
    vec4 c4 = fill;                    // c4.a = fill opacity
    // takeover colour inside growth mask (territory changes hands progressively)
    if (take.a > 0.) { c4.rgb = mix(c4.rgb, take.rgb, gm * step(0.0, grow.z)); c4.a = mix(c4.a, take.a, gm); }
    else c4.a *= gm;
    // terrain-preserving tint: colour carries the luminance detail of the satellite image underneath
    vec3 tint = c4.rgb * (0.50 + 0.48 * baseL / 0.36);   // calibrated: median ~= palette colour, terrain kept but softened (R1 look)
    tint = mix(tint, c4.rgb * (0.84 + 0.34 * hatch), pk);
    tint = mix(tint, c4.rgb * (mstyle.z > 0.5 ? vec3(1.) : clamp(base / vec3(0.650, 0.595, 0.452), 0.72, 1.22)), oldW);
    float a = c4.a * inside * fillMix;
    // flag fill: flag cut to the country, flowing in via the growth mask, waving like cloth.
    //   fl = (flagIndex, opacity, wave strength (1 = subtle R5, 2-3 = clearly waving), terrain show-through 0..1)
    if (fl.x >= 0. && fl.y > 0.) {
      vec2 ftc = vec2((lonD - fb.x) / (fb.y - fb.x), (fb.w - latD) / (fb.w - fb.z));
      float w = fl.z;
      float ph = ftc.x * 5.0 - time * 2.6 + ftc.y * 1.4;           // main travelling wave (left -> right)
      float ph2 = ftc.x * 9.5 - time * 3.7 - ftc.y * 2.1;          // secondary ripple
      float ph3 = ftc.y * 4.0 + time * 1.3;                        // slow vertical breathing
      vec2 dsp = vec2(0.004 * sin(ph3), 0.010 * sin(ph) + 0.004 * sin(ph2)) * w;
      vec3 fcol = texture(flags, vec3(clamp(ftc + dsp, 0.001, 0.999), fl.x)).rgb;
      // cloth shading from the slope of the wave: folds facing the light are brighter, the others darker
      float slope = cos(ph) + 0.45 * cos(ph2);
      float shade = 1.0 + 0.085 * w * slope;
      fcol *= shade;
      fcol += vec3(1.0) * pow(max(slope, 0.0) / 1.45, 6.0) * 0.06 * w;   // soft sheen on crests
      // terrain show-through (relief visible under the cloth)
      fcol = mix(fcol, fcol * (0.62 + 0.75 * baseL / 0.36), fl.w);
      float edgePx = edge / max(kmPerPx, 1e-6);
      fcol *= 0.86 + 0.14 * smoothstep(0.0, 5.0, edgePx);          // inner shadow at the border
      tint = mix(tint, fcol, 1.0);
      a = max(a, fl.y * inside * gm);
    }
    col = mix(col, tint, clamp(a, 0., 1.)); litA = clamp(a, 0., 1.);
    // white silhouette flash (polygon appearance)
    col = mix(col, vec3(0.96, 0.97, 0.98), p1.y * inside * max(gm, 0.0));
    // borders: thin white line at the (shrunk) edge if this feature has a visible owner border
    float bA = max(max(p1.z, baseBorder * step(float(id), 999.5)), oldW * step(float(id), 999.5)); bool coast = false;
    if (bA > 0.) {
      float wPx = borderPx;
      float lineD = abs(edge) / max(kmPerPx, 1e-6);
      float line = 1.0 - smoothstep(wPx * 0.5, wPx * 0.5 + 1.0, lineD);
      // merged features (same owner on both sides) hide their shared border: check neighbours
      if (line > 0. && shrinkKm <= 0.) {
        float off = max(wPx + 1.5, 1.5) * kmPerPx / 6371.0;   // radians
        int own = ownerOf(id); bool real = false;
        for (int k = 0; k < 4; k++) {
          vec2 dd = k==0 ? vec2(1,0) : k==1 ? vec2(-1,0) : k==2 ? vec2(0,1) : vec2(0,-1);
          float lo2 = lonD + degrees(dd.x * off / max(cos(lat), 0.05)), la2 = latD + degrees(dd.y * off);
          vec2 tc2 = ovSrc >= 0 ? vec2((lo2 - rBox[ovSrc].x) / (rBox[ovSrc].y - rBox[ovSrc].x), (rBox[ovSrc].w - la2) / (rBox[ovSrc].w - rBox[ovSrc].z))
                                : vec2((lo2 + 180.) / 360., (90. - la2) / 180.);
          int id2; float d2;
          if (ovSrc == 0) ovAt(rOv0, ovSz, tc2, id2, d2); else if (ovSrc == 1) ovAt(rOv1, ovSz, tc2, id2, d2);
          else if (ovSrc == 2) ovAt(rOv2, ovSz, tc2, id2, d2); else if (ovSrc == 3) ovAt(rOv3, ovSz, tc2, id2, d2);
          else ovAt(gOv, ovSz, tc2, id2, d2);
          if (ownerOf(id2) != own) real = true; if (id2 == 0 || id2 >= 1000 && id2 < 1900) coast = true;
        }
        if (!real) line = 0.;
      }
      col = mix(col, mix(vec3(0.80, 0.86, 0.90), mix(vec3(0.20, 0.19, 0.17), mstyle.z > 0.5 ? vec3(0.80, 0.83, 0.83) : vec3(0.16, 0.13, 0.09), oldW), max(pk, oldW)), line * mix(mix(bA, 0.85, pk), coast ? 0.75 : max(p1.z, baseBorder), oldW) * 0.92);
    }
  }
  // ---------------- meridian band (e.g. Treaty of Tordesillas): two half-world tints + glowing line ----------------
  if (band.y > 0. || band.z > 0.) {
    float dlon = mod(lonD - band.x + 540., 360.) - 180.;
    float bL = dot(col, vec3(0.299, 0.587, 0.114));
    vec3 bc = dlon > 0. ? bandE : bandW;
    col = mix(col, bc * (0.45 + 0.95 * bL / 0.36), band.y * 0.55);
    float distPx = abs(dlon) * 111.32 * max(cos(lat), 0.02) / max(kmPerPx, 1e-6);
    col = mix(col, vec3(1.0, 0.97, 0.85), band.z * (exp(-distPx / max(band.w, 0.5)) * 0.9 + exp(-distPx / (band.w * 6.)) * 0.25));
  }
  // ---------------- globe shading: limb darkening, haze, soft key light ----------------
  vec3 L = normalize(camR * -0.45 + camU * 0.55 - camF * 0.75);
  float diff = clamp(dot(p, L), 0., 1.);
  float limb = pow(mu, 0.45);
  float globeness = flatMode > 0.5 ? 0. : smoothstep(1.4, 4.5, length(camP) - 1.0);    // globe lighting only at globe framings (maps are flat-lit like the refs)
  vec3 lit = col * mix(1.0, (0.80 + 0.32 * diff) * mix(0.62, 1.04, limb), globeness);
  vec3 haze = vec3(0.30, 0.62, 0.78);
  lit = mix(lit, haze, globeness * pow(1. - mu, 3.0) * 0.45);
  lit *= exposure;
  lit *= 1.0 - dim * (1.0 - litA);
  lit *= 1.0 - vigTB.x * clamp(uv.y - 0.65, 0., 1.) - vigTB.y * clamp(0.30 - uv.y, 0., 1.);
  // map vignette (very light)
  vec2 q = uv - 0.5; lit *= 1.0 - vignette * dot(q, q) * 1.6;
  o = vec4(lit, 1.);
}`;

// composite: accumulate subframes (scene + world canvas), then present
const FS_ACC = `#version 300 es
precision highp float; in vec2 uv; out vec4 o;
uniform sampler2D scene, layer; uniform float w; uniform float useScene;
void main(){ vec4 l = texture(layer, vec2(uv.x, 1.-uv.y));
  vec3 s = useScene > 0.5 ? texture(scene, uv).rgb : vec3(0.);
  vec3 c = s * (1. - l.a) + l.rgb;  // layer is premultiplied
  o = vec4(c * w, w); }`;
const FS_OUT = `#version 300 es
precision highp float; in vec2 uv; out vec4 o; uniform sampler2D acc, hud;
uniform float radial; uniform vec2 rc;
void main(){
  vec3 c = texture(acc, uv).rgb;
  if (radial > 0.) {               // extra radial zoom blur (zoom-through punches)
    vec3 s = vec3(0.); float jt = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453); for (int i = 0; i < 16; i++) for (int j = 0; j < 3; j++) { float k = 1. - radial * (float(i * 3 + j) + jt) / 48.; s += texture(acc, rc + (uv - rc) * k).rgb / 3.; }
    c = s / 16.;
  }
  vec4 h = texture(hud, vec2(uv.x, 1.-uv.y));
  o = vec4(c * (1. - h.a) + h.rgb, 1.); }`;

function sh(gl, type, src) {
  const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) + '\n' + src.split('\n').map((l, i) => (i + 1) + ': ' + l).join('\n'));
  return s;
}
function prog(gl, fs) {
  const p = gl.createProgram();
  gl.attachShader(p, sh(gl, gl.VERTEX_SHADER, VS)); gl.attachShader(p, sh(gl, gl.FRAGMENT_SHADER, fs));
  gl.bindAttribLocation(p, 0, 'p'); gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  const u = {}; const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < n; i++) { const info = gl.getActiveUniform(p, i); const nm = info.name.replace('[0]', ''); u[nm] = gl.getUniformLocation(p, info.name); }
  return { p, u };
}
async function loadImage(url) {
  const r = await fetch(url); const b = await r.blob(); return await createImageBitmap(b, { imageOrientation: 'none', premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
}
const hex = (h) => { const n = parseInt(h.replace('#', ''), 16); return [(n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255]; };

export class GlobeRenderer {
  constructor(canvas, W, H) {
    this.W = W; this.H = H;
    canvas.width = W; canvas.height = H;
    const gl = canvas.getContext('webgl2', { antialias: false, preserveDrawingBuffer: true, alpha: false });
    if (!gl.getExtension('EXT_color_buffer_float')) throw new Error('no float fbo');
    this.floatLinear = !!gl.getExtension('OES_texture_float_linear'); gl.getExtension('EXT_float_blend');
    this.gl = gl;
    this.main = prog(gl, FS); this.acc = prog(gl, FS_ACC); this.out = prog(gl, FS_OUT);
    const vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    this.palData = new Float32Array(PAL_W * PAL_ROWS * 4);
    this.palTex = this.tex2d(PAL_W, PAL_ROWS, gl.RGBA32F, gl.RGBA, gl.FLOAT, null, gl.NEAREST);
    this.sceneFbo = this.fbo(gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE);
    this.accFbo = this.fbo(gl.RGBA32F, gl.RGBA, gl.FLOAT);
    this.layerTex = this.tex2d(W, H, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, null, gl.LINEAR);
    this.hudTex = this.tex2d(W, H, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, null, gl.LINEAR);
    this.regions = [];
    this.params = {
      baseBorder: 0, borderPx: 1.6, fillMix: 1, exposure: 1.04, vignette: 0.08,
      bgTop: '#004133', bgMid: '#0d4f55', bgBot: '#001d39', halo: '#1a6a78', rim: '#8fe6f2'
    };
    this.resetPalette();
  }
  tex2d(w, h, ifmt, fmt, type, data, filt) {
    const gl = this.gl, t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texImage2D(gl.TEXTURE_2D, 0, ifmt, w, h, 0, fmt, type, data);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filt); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filt);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return t;
  }
  fbo(ifmt, fmt, type) {
    const gl = this.gl; const lin = type !== gl.FLOAT || this.floatLinear;
    const t = this.tex2d(this.W, this.H, ifmt, fmt, type, null, lin ? gl.LINEAR : gl.NEAREST);
    const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); return { f, t };
  }
  async loadRGB(url, wrapS) {
    const gl = this.gl, img = await loadImage(url);
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB8, gl.RGB, gl.UNSIGNED_BYTE, img);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrapS || gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return { t, w: img.width, h: img.height };
  }
  async loadOv(url) {
    // RGBA8 overlay -> integer texture. Bytes must stay exact (alpha carries distance bits), so the
    // ImageBitmap is decoded without premultiplication / colour conversion and uploaded directly.
    const gl = this.gl, img = await loadImage(url);
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8UI, img.width, img.height, 0, gl.RGBA_INTEGER, gl.UNSIGNED_BYTE, img);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    return { t, w: img.width, h: img.height };
  }
  async load(base, manifest) {
    const gl = this.gl;
    this.manifest = manifest;
    const gb = (manifest.globe || {}).base || base;   // shared world library (build/_world_<grade>/)
    this.g = await this.loadRGB(gb + 'globe.jpg', gl.REPEAT);
    this.gov = await this.loadOv(gb + 'globe_ov.png');
    // finest first
    const regs = manifest.regions.slice().sort((a, b) => ((a.bbox[1] - a.bbox[0]) / a.size[0]) - ((b.bbox[1] - b.bbox[0]) / b.size[0]));
    for (const r of regs) {
      this.regions.push({ r, tex: await this.loadRGB((r.base || base) + r.name + '.jpg'), ov: await this.loadOv((r.base || base) + r.name + '_ov.png') });
    }
  }
  async loadFlags(urls) {
    // texture array of flags (index = position in urls), each resampled to 600x400
    const gl = this.gl, FW = 1200, FH = 800;
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D_ARRAY, t);
    gl.texImage3D(gl.TEXTURE_2D_ARRAY, 0, gl.RGBA8, FW, FH, Math.max(urls.length, 1), 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    const c = new OffscreenCanvas(FW, FH), x = c.getContext('2d');
    for (let i = 0; i < urls.length; i++) {
      const img = await loadImage(urls[i]); x.clearRect(0, 0, FW, FH); x.drawImage(img, 0, 0, FW, FH);
      gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, i, FW, FH, 1, gl.RGBA, gl.UNSIGNED_BYTE, c);
    }
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    this.flagTex = t;
  }
  // ---------------- palette ----------------
  resetPalette() {
    this.palData.fill(0);
    for (let id = 0; id < PAL_W; id++) {
      this.setPal(id, 1, [0, 0, 0, id]);        // owner = self
      this.setPal(id, 2, [0, 0, -1, 0]);        // no growth mask
      this.setPal(id, 4, [-1, 0, 0, 0]);        // no flag
      this.setPal(id, 6, [0.6, 0, 0, 0]);       // growth noise frequency
    }
  }
  setPal(id, row, v) { const o = (row * PAL_W + id) * 4; this.palData[o] = v[0]; this.palData[o + 1] = v[1]; this.palData[o + 2] = v[2]; this.palData[o + 3] = v[3]; }
  uploadPalette() {
    const gl = this.gl; gl.bindTexture(gl.TEXTURE_2D, this.palTex);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, PAL_W, PAL_ROWS, gl.RGBA, gl.FLOAT, this.palData);
  }
  // ---------------- drawing ----------------
  bindTex(unit, target, t, loc) { const gl = this.gl; gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(target, t); gl.uniform1i(loc, unit); }
  drawScene(cam, time, view = null) {   // view: {dx, dy, r: [x0, y0, x1, y1]} in canvas px, origin top left (split screen)
    const gl = this.gl, u = this.main.u, P = this.params;
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.sceneFbo.f); gl.viewport(0, 0, this.W, this.H);
    if (view) { const [x0, y0, x1, y1] = view.r; gl.enable(gl.SCISSOR_TEST); gl.scissor(x0, this.H - y1, Math.max(0, x1 - x0), Math.max(0, y1 - y0)); }
    gl.useProgram(this.main.p);
    gl.uniform2f(u.res, this.W, this.H); gl.uniform2f(u.shift, view ? view.dx : 0, view ? -view.dy : 0);
    gl.uniform3fv(u.camP, cam.P); gl.uniform3fv(u.camF, cam.f); gl.uniform3fv(u.camR, cam.r); gl.uniform3fv(u.camU, cam.u);
    gl.uniform1f(u.fpx, cam.fpx); gl.uniform1f(u.camC, cam.c); gl.uniform1f(u.time, time); gl.uniform1f(u.flatMode, cam.flat ? 1 : 0);
    this.bindTex(0, gl.TEXTURE_2D, this.g.t, u.gTex); this.bindTex(1, gl.TEXTURE_2D, this.gov.t, u.gOv);
    gl.uniform2f(u.gSize, this.gov.w, this.gov.h);
    const boxes = new Float32Array(16), sizes = new Float32Array(8), off = new Float32Array(8), fs = cam.state, fin = cam.flat && fs.span < 60;
    gl.uniform4f(u.fineBase, fs.lon, fs.lat, 0, fin ? 1 : 0); if (fin) { const y0 = Math.log(Math.tan(Math.PI / 4 + fs.lat * Math.PI / 360)); gl.uniform2f(u.fineCam, cam.P[0] - fs.lon * Math.PI / 180, cam.P[1] - y0); } else gl.uniform2f(u.fineCam, 0, 0);
    const active = this.pickRegions(cam);
    for (let i = 0; i < MAXREG; i++) {
      const R = active[i] || active[0];
      if (R) {
        this.bindTex(2 + i, gl.TEXTURE_2D, R.tex.t, u['rTex' + i]); this.bindTex(6 + i, gl.TEXTURE_2D, R.ov.t, u['rOv' + i]);
        boxes.set([R.r.bbox[0], R.r.bbox[1], R.r.bbox[2], R.r.bbox[3]], i * 4); sizes.set([R.ov.w, R.ov.h], i * 2); off.set([fs.lon - R.r.bbox[0], R.r.bbox[3] - fs.lat], i * 2);
      } else {
        this.bindTex(2 + i, gl.TEXTURE_2D, this.g.t, u['rTex' + i]); this.bindTex(6 + i, gl.TEXTURE_2D, this.gov.t, u['rOv' + i]);
      }
    }
    gl.uniform4fv(u.rBox, boxes); gl.uniform2fv(u.rSize, sizes); gl.uniform2fv(u.rOff, off); gl.uniform1i(u.nReg, active.length);
    this.bindTex(10, gl.TEXTURE_2D, this.palTex, u.pal);
    if (!this.flagTex) { this.flagTex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D_ARRAY, this.flagTex);
      gl.texImage3D(gl.TEXTURE_2D_ARRAY, 0, gl.RGBA8, 1, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4)); }
    this.bindTex(11, gl.TEXTURE_2D_ARRAY, this.flagTex, u.flags);
    gl.uniform1f(u.baseBorder, P.baseBorder); gl.uniform1f(u.borderPx, P.borderPx * this.W / 1080);
    gl.uniform1f(u.fillMix, P.fillMix); gl.uniform1f(u.exposure, P.exposure); gl.uniform1f(u.vignette, P.vignette);
    gl.uniform3fv(u.bgTop, hex(P.bgTop)); gl.uniform3fv(u.bgMid, hex(P.bgMid)); gl.uniform3fv(u.bgBot, hex(P.bgBot));
    gl.uniform3fv(u.haloCol, hex(P.halo)); gl.uniform3fv(u.rimCol, hex(P.rim));
    const pp = P.paper || { lon: 0, lat: 0, r: 0, on: 0, px: 1000 }; gl.uniform4f(u.paper, pp.lon, pp.lat, pp.r, pp.on); gl.uniform1f(u.paperPx, pp.px);
    gl.uniform4fv(u.mstyle, P.mapStyle || [0, 0, 0, 0]); gl.uniform2fv(u.sheet, P.sheet ? [1, P.sheet * this.W / 1080] : [0, 0]);
    gl.uniform1f(u.dim, P.dim || 0); gl.uniform1f(u.featherPx, P.feather || 40); gl.uniform2fv(u.vigTB, P.vigTB || [0, 0]);
    const B = P.band || { lon: 0, fill: 0, line: 0, px: 2, east: '#2e8b57', west: '#d4a017' };
    gl.uniform4f(u.band, B.lon, B.fill, B.line, (B.px || 2) * this.W / 1080);
    gl.uniform3fv(u.bandE, hex(B.east || '#2e8b57')); gl.uniform3fv(u.bandW, hex(B.west || '#d4a017'));
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); if (view) gl.disable(gl.SCISSOR_TEST);
  }
  // choose up to MAXREG regions for this view: intersecting the visible ground area and not hopelessly
  // minified (texel >= 0.12 x pixel footprint at the centre), finest first. Regions stay loaded; only binding changes.
  pickRegions(cam) {
    const st = cam.state, kmPx = st.span / this.W;
    const halfDeg = Math.min(180, st.span / 111.32 * 1.2 * (this.H / this.W));
    const lon0 = st.lon - halfDeg / Math.max(Math.cos(st.lat * Math.PI / 180), 0.2), lon1 = st.lon + halfDeg / Math.max(Math.cos(st.lat * Math.PI / 180), 0.2);
    const lat0 = st.lat - halfDeg, lat1 = st.lat + halfDeg;
    const out = [];
    for (const R of this.regions) {
      const [a, b, c, d] = R.r.bbox;
      if (b < lon0 || a > lon1 || d < lat0 || c > lat1) continue;
      const texKm = (b - a) / R.ov.w * 111.32 * Math.cos(((c + d) / 2) * Math.PI / 180);
      if (texKm < 0.12 * kmPx) continue;
      out.push(R);
      if (out.length === MAXREG) break;
    }
    return out;
  }
  beginFrame() {
    const gl = this.gl; gl.bindFramebuffer(gl.FRAMEBUFFER, this.accFbo.f); gl.viewport(0, 0, this.W, this.H);
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
  }
  // add one subframe: scene (if drawn) + world layer canvas, weight w
  accumulate(layerCanvas, w, useScene) {
    const gl = this.gl;
    gl.bindTexture(gl.TEXTURE_2D, this.layerTex);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, layerCanvas);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.accFbo.f); gl.viewport(0, 0, this.W, this.H);
    gl.useProgram(this.acc.p);
    this.bindTex(0, gl.TEXTURE_2D, this.sceneFbo.t, this.acc.u.scene); this.bindTex(1, gl.TEXTURE_2D, this.layerTex, this.acc.u.layer);
    gl.uniform1f(this.acc.u.w, w); gl.uniform1f(this.acc.u.useScene, useScene ? 1 : 0);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); gl.disable(gl.BLEND);
  }
  present(hudCanvas, radial = 0, rc = [0.5, 0.5]) {
    const gl = this.gl;
    gl.bindTexture(gl.TEXTURE_2D, this.hudTex);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, hudCanvas);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, this.W, this.H);
    gl.useProgram(this.out.p);
    this.bindTex(0, gl.TEXTURE_2D, this.accFbo.t, this.out.u.acc); this.bindTex(1, gl.TEXTURE_2D, this.hudTex, this.out.u.hud);
    gl.uniform1f(this.out.u.radial, radial); gl.uniform2f(this.out.u.rc, rc[0], 1 - rc[1]);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
}
export { pose };

# MAP_RENDERING_SYSTEM.md

## Pipeline
```
NASA GIBS BlueMarble_ShadedRelief_Bathymetry (500 m, public domain)   Natural Earth 10m (public domain)
        │ engine/bake/tiles.py (cached tiles)                               │ engine/bake/geo.py
        ▼                                                                   ▼
engine/bake/grade.py  (reference colour grade, land mask from NE)   overlay raster: feature id + distance field
        └───────────────────────────── engine/bake/bake.py ─────────────────┘
                         build/<project>/tex/{globe,<region>}.jpg + *_ov.png + manifest.json
                                              │
                         engine/web/globe.js  (WebGL2 ray-cast sphere, LOD, overlays, atmosphere)
```
Bake a project: `python3 -m engine.bake.bake projects/<p>/bake.json`
```json
{"project": "demo30",
 "regions": [["eu",-12,40,33,63,6], ["japan",127,146,29,46,7,["JPN"]]],
 "custom":  [{"code":"CHE_CORRIDOR","within":"ITA","poly":[[7.95,46.25], ...]}],
 "shapes":  ["CHE"]}
```
- Regions may also be objects: `{"name","bbox":[lon0,lon1,lat0,lat1],"z","source":"gibs|eox","areas":[...]}`.
  `source: "eox"` = Sentinel-2 cloudless 2016 (10 m, CC BY 4.0) via Web-Mercator tiles reprojected to equirect,
  graded with `grade_natural` (colour-based water detection) — use z15–16 for micro-states, z12–13 as an
  intermediate step. Any number of regions can be baked; the renderer binds the best 4 per frame
  (`pickRegions`: intersecting the view, not minified, finest first).
- Ocean normalisation is GLOBAL and fixed (ice-free GIBS percentiles 0.021–0.256) so neighbouring regions grade
  identically — per-region percentiles caused visible rectangles.
- `custom` entries can point to GeoJSON (`"geojson": "projects/<p>/geo/x.geojson"`); `"export": true` adds the
  outline to `manifest.shapes`. `"borders": [["USA","MEX"]]` exports shared boundary lines (`manifest.borders`).
- `globe` (8192×4096, ~4.9 km/px) is always baked. Regions: `[name, lon0, lon1, lat0, lat1, z]`, z = GIBS level
  (6 ≈ 0.98 km/px, 7 ≈ 0.49 km/px, max 8192 px per side). Bake a region for every place the camera gets closer
  than ~2× the globe texel. The shader picks, per pixel, the finest region whose texel is not minified (LOD
  weight `smoothstep(0.12, 0.35, texel/footprint)`) and feathers region edges over 40 texels → seamless zooms.
- Optional 7th element: codes for **area tables** (km² remaining vs shrink distance) used by counters.
- `custom`: extra territories (corridors, historic borders, claims) painted inside a host country.
- `shapes`: simplified outlines exported to the manifest for 2D components (true-size ghosts).

## Colour grade (`grade.py`, calibrated numerically)
Ocean luminance → teal ramp `#08304A → #145C74 → #328CA6` with bathymetric detail boosted ×1.35 (references show
shelves/trenches); land: saturation ×1.10, gain ×1.30, gamma 0.72, blue ×1.16, local contrast 0.30; snow kept.
Result vs references: ocean mean 32/108/132 (ref 31/108/132); vegetation 98/108/48 (ref 98/105/58).

## Overlay texture
RGBA8 per texel: R,G = feature id (16 bit: 1..N countries sorted by ADM0_A3, 1000+ seas, 1900+ custom);
B,A = distance to the feature's own boundary in km×10 (exact Euclidean distance transform; one EDT from all
boundaries gives each pixel the distance to its own region's border). Uploaded as an integer texture
(bytes must stay exact — never premultiply). The distance field gives anti-aliased borders at any zoom,
shrinking from every border/coast, and the area tables.

## Palette (per-frame state, 2048 ids × 8 rows, set from the timeline via `st.*`)
| call | effect |
|---|---|
| `st.fill(code, '#hex', alpha=0.72)` | semi-transparent fill that keeps terrain luminance (calibrated: output median ≈ palette colour) |
| `st.border(code, a)` | thin white border (1.6 px @1080) on the (shrunk) edge |
| `st.flash(code, a)` | white silhouette flash (appearance: 3 f white → colour 12 f; helper `appear()` in timelines) |
| `st.shrink(code, km)` | country shrinks from every border/coast by km (R1 technique) |
| `st.grow(code, {seed, radius, noise, color, alpha, freq})` | noisy front from a seed point: territory recoloured / taken over progressively (R2/R3) |
| `st.owner(code, ownerCode)` | merges: borders between features with the same owner disappear |
| `st.flagFill(code, idx, alpha, ripple, bbox)` | flag texture clipped to the country with cloth ripple (R5/R7); give merged parts the same bbox for one continuous flag |
| `st.params.baseBorder` | thin white borders on all countries (globe openers / finales) |
Transformation recipes: expand = `grow` on the neighbour with `color` = expanding country's colour then
`owner`; shrink = `shrink`; disappear = alpha→0 + shrink; merge = `owner` + same `flagFill` bbox; border moves =
custom territory + `grow`/`owner`; rising sea = negative fill of coasts via `shrink` on land + water colour;
counters read `api.areaAt(code, km)` so numbers always match the picture.

## Globe look (shader)
Background gradient `#004133` → `#0d4f55` → `#001d39`, halo `#1a6a78` (exp falloff 0.085 R + 0.022 R), cyan rim
`#8fe6f2` ~1 % of globe radius, faint stars; on the sphere: key light from upper-left, limb darkening
(mu^0.45), blue haze toward the limb, all faded out automatically as the camera gets close (map views flat).
Light vignette 10 %.

## Do / don't
- Never plain vector maps, road maps, flat oceans, thick cartoon borders or low-res textures.
- Re-bake a finer region instead of zooming past ~0.5 texel/px.
- Keep fills 0.72–0.80 alpha. Avoid more than ~8 simultaneous fills.

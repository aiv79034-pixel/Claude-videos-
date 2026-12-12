# MAP ANIMATION STYLE (benchmark: REF01)

## Base surface
- **Imagery:** real satellite mosaics only. Sources (license-checked): EOX *Sentinel-2 cloudless* (CC BY 4.0, attribution
  "Sentinel-2 cloudless – https://s2maps.eu by EOX IT Services GmbH (Contains modified Copernicus Sentinel data)"),
  NASA Blue Marble / GIBS (public domain), Natural Earth shaded relief + vectors (public domain). Never screen-record Google Earth.
- **Grade:** saturation ×0.30-0.40, luminance mean 0.14-0.25, land in grey-brown/charcoal with surviving relief detail,
  deserts stay pale (they read as light in REF01), vegetation desaturated green. Oceans: near-black teal (#0b1a1f-#12262b)
  with faint bathymetry. Contrast: lifted shadows avoided; deep blacks allowed.
- **Texture:** fine halftone/dot screen (≈3 px pitch at 1080p, 6-10 % opacity) + film grain + slight sharpen; spotlight
  vignette centred on the subject (corners −45 %).
- **Projection/camera:** a map plane in 3D (Web Mercator tiles reprojected per frame), perspective pitch 0-35°, roll allowed
  (up to ±35° on pullbacks). Zoom ranges continent → region (×8-10) inside one move. One continuous camera per chapter.

## Territories
- Fill colours (all 70-85 % opacity, multiply/overlay so terrain shows): danger/primary **red #b5121b**, secondary **teal #1f8f78**,
  transit **purple #4b2a8f**, destination/other **steel blue #1d3f7a**, origin highlight **cream #efe3c8**.
- Border: white, 2-3 px at 1080p, dashed (dash 14 px / gap 9 px at 1080p), soft outer glow (σ 4 px, 35 %), crisp inner line.
- Reveal: dash border draws on along its perimeter in 0.4-0.8 s, then fill fades/wipes in 0.3 s; a bright edge highlight
  runs once along the coast. Optional pseudo-extrusion: 1-2 px light rim on the sun-facing edge.
- Boundaries from Natural Earth admin-0 (1:10m / 1:50m); historical borders from CShapes 2.0 (CC BY-NC-SA — check use) or
  hand-digitised from public-domain historical maps; label the year.

## Routes
- Great-circle or curved Bézier between real lon/lat points, drawn progressively (ease-out), head = glowing dot or arrow.
- Styles: white/red alternating dash (smuggling), solid white thin (sea crossing), orange-gold flowing gradient with moving
  highlight (land route). Width 3-5 px at 1080p. Target rings (2 concentric circles) at endpoints.

## Overlays (always depth-integrated)
- **Location label:** white rounded rectangle, 1-px shadow, dark text (Inter/Roboto Medium), pointer to the exact lon/lat;
  pops with 0.2 s scale 0.8→1.
- **Stat card:** black panel (88 % opaque), 1-px light border, big red condensed number (Bebas/Anton) + red underline +
  small white caps line (Barlow/Inter). Lives in map perspective (tilted with the plane), swings in (see TRANSITION_LIBRARY).
- **Footage/photo panel:** white 6-px border, light streak on two edges, drop shadow on the map, tilt 8-20°; content
  inside plays (video) or has its own slow push.
- **Newspaper/article:** real article screenshot is NOT allowed unless licensed → recreate the page layout with the real
  headline and a cited, quoted fact; torn edge, paper texture, highlighter sweep (#f3e35a at 55 %), underline.
- **Counter:** top-left or centre, condensed, counts up with ease-out over 0.8-1.2 s; small caps caption beneath.
- **Pulsing dots:** red #e3232c core + 2 expanding rings, 1.2 s period, for many-location statements.

## Camera storytelling
1. Open on the whole region/globe, already moving (no static first frame).
2. Fly to the first place on its first mention (land ±0.3 s).
3. While narration describes it, hold with drift and let cards enter/leave.
4. Next place → whip or flight with blur; chapter change → dip to dark.
5. End on a pull-back to the global view (REF01 ends wide with dots).

## Implementation
- `scripts/maps/` (new): tile cache + style shader (numpy/OpenCV), GeoJSON → projected polygons, homography/3D plane
  render with depth-aware overlays; built on the repo's existing tile fetchers (`engine/basemap.py`, `engine/geo.py`).
- Overlays drawn in map space and transformed with the same camera → they stick to the terrain; cards use their own 3D pose.

## RULE: every place the narration names is highlighted on the map (user requirement, applies to every video)
- When the narrator says a country, state, region or city while a map is on screen, that place is highlighted **on that word**:
  border draws on (0.7 s, white dashed + glow) starting ~0.08 s before the word, red fill fades in under it, label callout appears.
  Cities get a pulsing pin + label instead of a fill.
- Implementation: `mapcam.highlight(frame, cam, name, t, t0, label_text=..., label_at=(lon, lat))` with `t0 = word_start - 0.08`.
  `name` = Natural Earth country name (e.g. "France") or a GeoJSON in `assets/maps/regions/` or `assets/maps/ne/` (e.g. "bavaria";
  sub-national shapes come from Natural Earth admin-1, public domain).
- Frame the camera so the whole highlighted area is visible and clear of titles; keep full-frame overlays (photo windows) off it
  for at least 0.6 s after the word.
- If a map is NOT on screen when a place is named, the next map shot must show it highlighted.
- Historical honesty: modern borders are only used when they match the narrated meaning; otherwise use a pin + label.

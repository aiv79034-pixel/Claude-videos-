# Map rendering system (`engine/earth.py`, `engine/geo.py`, `engine/overlay.py`)

## Imagery
- `tools/fetch_data.py base` -> `data/earth_base_10k.jpg`: NASA GIBS BlueMarble_ShadedRelief_Bathymetry,
  EPSG:4326 level 4 (10240x5120, ~3.9 km/px). Public domain (NASA).
- `tools/fetch_data.py region NAME lon0 lat0 lon1 lat1 6` -> ~1 km/px patches (Europe and Asia are fetched).
  Fetch more for close shots elsewhere (Americas, Africa, Oceania) when a shot goes below ~1.2 R altitude there.
- Textures are graded once (`earth.grade`: separate water/land tone curves quantile-matched to the references),
  stored as mip pyramids in `data/cache/`, sampled trilinearly by screen footprint; patches fade in with distance.

## Ray casting
Each pixel's ray is intersected with the unit sphere -> lat/lon, normal, 3D point. Lighting: soft key from
upper-left, limb darkening, cyan rim inside the limb, halo outside. Rendering 1080x1920 takes ~0.5 s per frame on CPU.

## Borders
Natural Earth admin-0 10m (public domain), `ADM0_A3` codes (note Palestine = `PSX`). Each polygon is rasterised
anti-aliased in its own lon/lat box (`geo.Part`), cached, and sampled through the frame's lat/lon, so every overlay
is glued to the globe during rotation and zoom. Sub-national pieces come from clipping with a lon/lat polygon
(`Region.of(["CHE"], clip=SWISS_DE)`).

## Transformations available
- reveal `fade` / instant with white flash, `grow` from an origin with a noisy front (expansion, invasion, flooding)
- hide (fade-out), pulse highlight, dispute hatch, flag-textured fill over any lon/lat box
- To add: erosion/shrink by distance to coast (r3), polygon interpolation for moving borders, sea-level masks.

## Food / liquid effects (`engine/food.py`, learned on the food video)
- `FoodLayer(region, "pizza", tile_deg, thickness, edge, gloss, bubbles, offset, melt, water_only)`: food texture
  glued to the globe with 3D side wall + drop shadow (wall extends DOWNWARDS: dilate with the anchor at the bottom row).
  Textures are made seamless automatically (offset cross-fade) and mip-mapped by screen footprint.
- Sea flows (cheese into the Mediterranean, curry into the Indian Ocean): a big lon/lat box as the region,
  `water_only=True`, `reveal=dict(mode="grow", radius_km, noise_km, noise_scale=6-7, limit=True)`.
  `limit=True` keeps the organic edge after the growth ends (without it the whole box appears).
- Region rasters are cached by name + geometry hash, so edited polygons are never served stale.
- `SoupOcean` (oceans -> soup, bubbles, floating pieces), `heat_fx` (summer), `steam_fx` (thin wisps).

# Visual style guide (binding for every video)

All values live in code in `engine/config.py`; this file explains them.

## Frame
- 9:16. Final delivery 1080x1920 (director request), 30 fps, H.264 high, yuv420p, AAC. Deliver a ~40-90 MB file (big files do not download in the Claude app).
- Safe zones: keep captions at 80 % height (above platform UI), counters in the top 8-20 %, nothing important in
  the right 12 % between 55-85 % height (Shorts buttons).

## Earth
- Space background gradient (0,67,52) -> (8,60,72) -> (0,28,56), soft radial lift behind the globe, faint sparkles.
- Globe: NASA Blue Marble shaded relief + bathymetry, graded to the reference palette (water median (39,123,147),
  land median (95,104,57)), mild unsharp mask, soft key light from upper-left, limb darkening, thin cyan rim
  (110,215,225) + soft halo. No clouds on the globe.
- Standard wide globe: altitude 8.6 R (diameter 86 % of width), centred slightly above middle (sy = -0.035).

## Territories (`engine/overlay.py`)
- Opacity 0.80-0.88; colour multiplied by terrain luminance so relief stays visible; flag textures lifted
  (no pure black) and rippling slowly.
- Thin white border (~1.4 px at 1080 w) with a faint dark halo outside.
- Every change starts with a white silhouette flash: 3 frames white, back to colour over 12 frames.
- Expansions grow from an origin with a wobbly front and a light leading edge; sequences (many countries)
  pop one after another, ~40-60 ms apart, each with a soft blip.
- Disputes: red diagonal hatching moving slowly.

## Flag characters (`engine/flagart.py`)
- 3:2 flags from the country-flag-icons set, cloth wave, shading bands, dark outline, soft drop shadow.
- Size: 5-8 % of width (flag height) on globe shots, 8-10 % on map shots, 15-16 % for hero moments.
- Emotions: neutral, happy, celebrate, sad, angry, shocked, confused, nervous, smug, proud. Poses: none, down,
  up, wave, hips, point, shrug. Pop in 0.22 s with 14 % overshoot; pop out 0.18 s; blink every ~3.3 s.
- Speech text: Fredoka Bold, white, black outline, small pointer; short (1-4 words); silent (narrator is the
  only voice unless the director asks for dialogue).

## Typography (`engine/text.py`)
- Captions: Roboto Bold, 4.6 % of width, centre 80.3 % height, soft shadow, 2-4 words per chunk,
  3-frame fade-in, hard swap.
- Map labels: Playfair Display Bold italic, white with soft shadow, glued to the map.
- Counters: Playfair Display Black numbers (10.5 % of width) with a small title above and unit below, top centre.

## Never
Plain vector maps, road maps, flat oceans, thick cartoon borders, countryballs, oversized TikTok captions,
word-bounce captions, PowerPoint wipes, random zooms, plastic-looking globe, generic 3D people.

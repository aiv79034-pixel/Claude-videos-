# VISUAL_STYLE_GUIDE.md

Format: vertical 9:16, 30 fps. Preview 1080×1920, final 1440×2560 (all sizes in the engine are fractions of
W/H, so both render identically). H.264 High, yuv420p, CRF 16 (1080) / 14 (1440); AAC 320 kb/s 48 kHz.

## Frame layout (fractions of height)
| zone | y | content |
|---|---|---|
| HUD counter | 0.085 – 0.20 | serif counter block (optional, only for running numbers) |
| subject | 0.25 – 0.72 | camera target, flags, transformations |
| captions | 0.785 – 0.825 | one line, centred |
| safe bottom | > 0.86 | platform UI — keep empty |

## Palette
Globe backdrop `#004133` → `#0d4f55` → `#001d39`, halo `#1a6a78`, rim `#8fe6f2`.
Country fills (reference-measured; pick neighbours with contrasting hues):
`#896ba1` purple · `#b78c0f` gold · `#438b40` green · `#5f80b4` steel blue · `#be6962` salmon · `#aa8d17` mustard ·
`#436853` deep teal · `#4a6a96` blue · `#917299` mauve · `#ae7519` orange-brown · `#c94f4f` red · `#a02f16` chili ·
`#e29f3f` amber · `#aa85a8` lilac · `#e9964c` orange · `#984a2c` rust · `#4a8f8c` sea green.
Borders white 1.6 px @1080 (0.92 alpha). Flash white `#f5f7fa`.

## Typography
- Captions: **Lexend SemiBold 600**, em 2.7 % H, white, centre 80.5 % H, dark halo (blur 0.32 em, 75 %) +
  faint 0.10 em dark stroke, no box, 1–3 words, fade-in 0.1 s, hard swap. Italic for quoted dialogue.
- Counter/HUD: **Playfair Display** — title 600 2.6 % H tracked 8 %, sub 500 1.4 % H tracked 12 %, number 800
  5.2 % H (tick pop +6 % on change), unit 500 2.15 % H.
- Map labels: Playfair 700, 3.0–3.6 % W, white, soft shadow, tracking collapse on entry.
- Speech labels: Lexend 700, 3 % W, white with 0.22 em dark outline, tick line to the speaker.
Never: oversized TikTok captions, word-by-word bouncing, coloured keyword captions.

## Motion
Pops 0→1.12→1 in 0.24 s, staggered 0.07–0.12 s; white flash 0.1 s → colour 0.36 s; text fade 0.1 s;
camera per CAMERA_SYSTEM.md; motion blur automatic. Visual change at least every ~1.5 s (move, pop, fill,
reaction, counter tick).

## Effects (scene2d.js `Particles`, `drawImpact`, `drawPulse`, shader growth fronts)
fire, smoke, dust, cloud, sparkle, snow, water ripples, impact ring + debris, highlight pulse rings,
glowing growth fronts, radial zoom blur, directional blur, speed ramps (easing). Effects are anchored to
lon/lat and sized in km so they belong to the map. Only when narrated; never full-screen particle spam.

## Forbidden
PowerPoint/slideshow motion, plain vector maps, plastic globe, thick cartoon borders, random hard cuts,
generic 3D humans, stick figures, stock footage, watermarks, black bars.

# itswobbletv: logos, banner, thumbnail
Drawn in three.js with the same ink look as the Shorts. Build next to `../landmine/film` (uses its `toon.js`, `cloth.js` and `fonts/`):
`esbuild brand.js --bundle --outfile=brand.b.js`, serve the folder on port 8126, then `node brand.cjs logo out.png 1 2 <1|2|3>` or `node brand.cjs banner out.png 1.4 1`.
- `minis.js`: small everyday things. `logos.js`: television town, planet, W sign, street banner.
- The name on the banner sits inside the middle 1546 x 423 that phones show.
- `description.txt`: channel description, keywords, and the texts for the landmine Short.

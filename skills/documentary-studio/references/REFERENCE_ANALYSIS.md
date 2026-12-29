# REFERENCE ANALYSIS

All three references were decoded and analysed with FFmpeg + OpenCV (scripts in `scripts/`):
every frame was decoded; camera motion was estimated per frame (Shi-Tomasi features → pyramidal LK flow →
RANSAC similarity fit: dx, dy, zoom, roll; residual outliers = independently moving composited layers);
shots/scenes were segmented twice (histogram+pixel cut score, then a 3-frame structural difference with adaptive
threshold) and every transition was classified from luminance, sharpness and motion around it. Frames were inspected
visually at 2 fps (contact sheets) and at full resolution at key moments. Audio: loudness envelope, spectral flux
onsets, <90 Hz impact detection, tempo by onset autocorrelation, word-level Whisper transcription.

Raw data: `analysis/REF0x_analysis.json`, `REF0x_scenes.json`, `REF0x_motion.npz` (per-frame camera),
`REF0x_words.json`, `camera_moves_measured.json`, `analysis/shots/*.jpg`, `analysis/REF0x_motion.png`.

## Limitations (honest)
- REF03 is a 476×268 window inside a vertical decorative layout (crop `124,506,476,268` on the 720×1280 file).
  Texture, grain and small-text measurements for REF03 are therefore approximate.
- REF01 narration is Hindi; transcription used the multilingual model (good enough for sync timing, not verbatim).
- Global-motion estimates during heavy compositing (cards flying over a moving map) mix camera and layer motion;
  cumulative zoom values over long takes (e.g. ×8.5) are indicative, not exact.
- Music stems are not separable; music characteristics are inferred from narration gaps.

---

## REF01 — maps benchmark (`5E337524…`, 960×720, 30 fps, 61.2 s, Hindi narration, 136 wpm)
Topic: "The World's Deadliest Routes" (human smuggling). **One continuous virtual camera** over a satellite globe:
only 4 scene segments in 61 s; changes happen through camera flights, blur/whip and zoom-throughs, never hard cuts.

| t (s) | Narration (Hindi) | Visual event |
|---|---|---|
| 0.0–2.0 | "India ke Gujarat aur Punjab se…" | dark globe → fast push (×8.5, ease-out, 1.9 s) onto India; India fills red; Gujarat cream; title card top-left "THE WORLD'S DEADLIEST ROUTES" (white condensed + red bar); 2 tilted footage cards pop on the map |
| 2.0–4.0 | "…Mexico border…" | whip with motion blur; red/white dashed route with glowing head flies across the dark globe |
| 4.0–6.5 | | USA fills deep blue with white dashed border; tilted footage card + black stat card "$15,000 PER FAMILY TO SMUGGLE" (red number) |
| 6.5–11.0 | "…Canada border, minus 40 degree…" | camera roll ~37° while pulling out; large tilted photo panel + stat card "❄ −40°C CANADA BORDER" swinging in |
| 11.5–16.5 | "…illegally border cross…" | world view, red pulsing location dots; BBC article page flips in (torn paper edge, highlighter sweeps on lines, underlines) |
| 17.0–20.5 | "…das billion dollar ki underground industry" | top-left counter "$10,000,000,000 · THE INDUSTRY THAT TRADES IN PEOPLE"; center glitch card "$10 BILLION UNDERGROUND HUMAN SMUGGLING", blur-out |
| 21.3–30.0 | "Libya se Italy… 30,000…" | push ×9.6 (7 s ease-out) to Mediterranean; Libya teal, Italy red (textured, terrain visible), white route line; footage card (drowning) + "30,000+ DEATHS AT SEA · SINCE 2014" |
| 30.0–40.6 | "…Darien Gap… Colombia, Panama… 100 km jungle" | dip/blur; Colombia green-tinted, Panama dark red; curved white route with target rings; "100 KM Darien Gap" card; 3 footage cards with depth |
| 40.6–50.5 | "…Balkans route, Turkey se Germany… 15,000 dollar" | pull-out ×0.16 with roll; Turkey purple, glowing orange flowing route to Germany (red); "$15,000 PER FAMILY TO SMUGGLE" |
| 51–61 | "Pahad nahi banate, samundar nahi banate, insaan banate hain" | world view, red dots; small video panel (red route globe); kinetic type "INSAAN BANATE HAIN" in glossy red/white |

**Look:** satellite relief strongly desaturated (sat ≈ 0.33) and dark (mean luma 0.14–0.25), oceans near-black teal,
a fine halftone/dot screen over everything, spotlight vignette on the subject region, grain (HF σ ≈ 13–15 on 8-bit).
Highlighted territories: saturated fill (red #c0111f-ish, teal #1f8f78, purple #4b2a8f, blue #1d3f7a, cream) blended
**multiply/overlay so terrain texture shows through**, crisp white 2–3 px dashed border with soft glow, light inner
edge highlight (pseudo-extrusion). Labels: white rounded callout + pointer, dark sans text. Cards: black, thin light
border, red condensed number with red underline + small white caps line; footage panels with white border, light
streaks, drop shadow, perspective tilt matching the map plane; occasional RGB-split glitch on hero numbers.

## REF02 — editing / typography / objects benchmark (`C97F1747…`, 1276×720, 23.976 fps, 30.5 s, English, 146 wpm)
Topic: the 1976 Société Générale heist in Nice. **Classic cutting**: 11 scenes, median 2.8 s; hard cuts (4),
blurred dissolves (4), one flash dissolve. Camera mostly locked or 1–2 s ease-in-out tracks; drama comes from objects and type.

| t (s) | Narration | Visual |
|---|---|---|
| 0.0–4.3 | "July 16th, 1976, Nice, France." | B&W engraved city map; distressed condensed white date types on letter-by-letter, slow push ×1.05 |
| 4.3–8.0 | "For two months a crew tunnels eight meters beneath the city" | bank facade at night; "For" white + "TWO MONTHS" red glowing, set **behind the roofline** (depth); fast tilt down (ease-in-out 0.9 s) to a cross-section: building + tunnel below, label "8 METERS BENEATH THE CITY" |
| 8.0–10.8 | "…straight into the vault of Société Générale" | dark blueprint floor plan; isometric extruded vault plan rises in 3 layers, one red; giant distressed "THE VAULT" with the blueprint visible through the letters; flash + blur transition |
| 10.8–14.3 | "Over the Bastille Day weekend…" | paper calendar in perspective, window-blind shadows; French tricolour stroke on 14; hatch on 15; hand-written red "BRAQUAGE" written on and circled; 1.9 s ease-in-out lateral track |
| 14.3–19.4 | "For two days they crack open more than 400 safety deposit boxes" | grey metal panel, 3 rolling number wheels turned by a black-gloved hand, brass plate "154" |
| 19.4–22.1 | "The haul: tens of millions of francs" | vault shelf, gold coins, bills; gold gradient "50M FRANCS" + italic "30M €" |
| 22.1–27.2 | "On the wall they leave a note: without weapons, nor hatred, nor violence" | white wall, hand-written black brush text written stroke by stroke inside a red dashed frame |
| 27.2–30.4 | "The heist of the century" | B&W newspaper portrait (Spaggiari) with red censor bar over the eyes, headline "Envolé Spaggiari" + "La casse DU SIECLE" |

**Look:** near-monochrome (sat 0.03–0.3), mid-dark, strong vignette, heavy grain (HF σ 7–15), paper/metal textures,
accents only red and gold. Type: condensed distressed sans (Bebas/Anton-like) with slight glow and grain inside the glyphs.

## REF03 — documentary production benchmark (`12E2B8EF…`, embedded 476×268 region, 30 fps, 81.2 s, English, 137 wpm)
Topic: Hitler's Führerbunker. **Composited continuous camera**: 6 segments, changes via ink-brush mask reveals,
paper/photo drops, push-throughs; 20 measured moves, median 1.7 s, ease-in-out with peak at ~36 %.

| t (s) | Narration (word times) | Visual (2 fps sheet + full-res checks) |
|---|---|---|
| 0.0–4.5 | "In Berlin (0.0), amid the turmoil of World War Two (0.9–2.8)…" | from black: cracked dark-red map slab of Berlin, explosions erupting from it; serif "Berlin" + small "1938–1939" |
| 4.5–8.0 | "…Adolf Hitler built a fortress that mirrored his own psyche (3.1–6.2), a place of power (6.5)…" | B&W cutout portrait over a neoclassical colonnade; red ink-brush strokes paint in behind him; propaganda fists revealed in the brush mask (6.5–8) |
| 8.0–10.0 | "…but also one of isolation and dread (7.7–9.7)" | whole frame tinted red; crouched lonely figure revealed in a second brush-masked window |
| 10.0–14.5 | "This massive, fortified compound (10.2–12.5), known as the Reich Chancellery (12.7–14.3)" | camera on a wooden table: the portrait print is replaced by a B&W photo of the Chancellery dropping in (10.5), slight dolly |
| 14.5–18.5 | "…became not only his office (14.5–16.0), but also his fortress of last resort (16.2–18.2)" | more prints on the table; red banner label "Reich Chancellery"; small red tags "office" / "last resort" appear on the words |
| 18.5–22.3 | "Hidden beneath its imposing walls (18.7–20.3), below the Chancellery Gardens (20.6–22.0)" | blue-tinted architectural 3D model of the compound, leader-line labels "beneath the conservatory"; garden area turns green with "below chancellery gardens" |
| 22.3–27.0 | "…was the Führerbunker (22.3–23.2), a shelter originally designed as a simple air raid bunker (23.6–26.8)" | white cross-section model of the bunker rooms; red banner "Führerbunker"; serif caption typed in sync |
| 27.0–29.5 | "But as the Allies advanced (26.8–28.3)" | B&W Allied leaders group photo, row of flags, red banner "Allied powers" |
| 29.5–35.0 | "…where Hitler would make his final stand (28.8–32.6). How did a dictator like Hitler end up in (33.1)…" | back to the bunker model; portrait in a torn black-paper frame with red ink splatter; question-mark motif (34) |
| 35.0–41.5 | "…such a confined, dark space (35.7–37.8), surrounded only by his closest aides and trusted guards (38.3–41.2)" | portrait with red censor bar over the eyes → corridor; framed print; evidence board with polaroids of aides pinned with red strings |
| 41.5–45.0 | "What was the Führerbunker like from the inside? (41.6–43.9)" | question marks pop over desk photos |
| 45.0–51.5 | "This bunker, buried under Berlin (44.3–46.2), was not only a hideaway (46.5)… symbol of his desperation (48.0)…" | bunker model on the desk among photos; model tinted red on "desperation/collapse" |
| 51.5–55.0 | "From the first steps he took into the Führerbunker to his last (51.9–54.8)" | figure seen from behind walking down a dim corridor to a heavy riveted door |
| 55.0–58.8 | "let's explore what really happened in those final weeks (55.0–57.8)" | magnifying glass sweeps over a calendar "April, 1945" |
| 58.8–63.8 | "…once the most feared man in Europe (58.8–60.3), was reduced to a cornered leader in an underground tomb (60.5–63.8)" | cutout portrait with huge red "FEARED" behind him; becomes "ORDERED"/grave crosses; red light leaks |
| 63.8–81.2 | (music only) | dip to black, then chapter card "Chapter I: Building the Bunker" (serif, red/white, glitch-typed) over monumental faces |

**Look:** warm-desaturated (sat 0.22–0.43), mid-dark, deep reds and wood browns, B&W photography inside colour
environments, ink-brush masks, torn paper, light leaks. Type: classic serif (Playfair-like) for titles + condensed caps for emphasis words.

## Cross-reference audio
| | REF01 | REF02 | REF03 |
|---|---|---|---|
| Narration rate | 136 wpm (Hindi) | 146 wpm | 137 wpm |
| Music bed vs speech (median, gaps vs words) | −11.4 dB | −10.5 dB | −10.9 dB |
| Music character | driving hybrid pulse (~88/176 BPM), bright | sparse, slow (~42 BPM pulse), tension | low drone-heavy (40 % energy <150 Hz), ~118 BPM pulse |
| Sub-bass impacts | at flights/cards (0.7, 4.6, 7.8–9.1, 16.7, 21.4–22.3, 30.4, 41.0, 42.4–43.9 s) | cluster on the vault reveal 7.9–8.8 s, on the dial 12.3–12.9 s, 17.9 s | at title/chapter beats (6.7, 7.1, 36, 41, 49, 60, 68.1–68.8, 71–79 s) |
| Impact vs visual | lands 0–0.15 s **before** the visual hit | on the transition frame | on title/brush reveals |

## What defines "premium" here (common denominators)
1. One clear visual idea per narration clause, landing within ±0.3 s of the keyword.
2. Continuous camera or object motion; almost never a static frame for >2 s (REF02 compensates with object animation).
3. Restricted palettes: desaturated base + 1 accent (red), secondary accent only for meaning (gold = money, teal/blue/purple = other territories).
4. Texture everywhere: grain, halftone, paper, metal, wood; strong vignettes.
5. Depth: cards and labels sit in the scene (perspective, shadows, text behind objects).
6. Sound: continuous music bed ~11 dB under the voice, hits pre-empting visual changes, mechanical foley for objects.

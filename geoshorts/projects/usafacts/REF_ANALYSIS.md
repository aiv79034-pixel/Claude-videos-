# refs/new5 (9 videos, 2026-12-21): what the GeoFlow kit copies

## Families
| refs | look |
|---|---|
| f1, f3, f5, f7, f8, f9 | Satellite map with glowing borders, words that fly out of the camera, coloured stats. **This is the test style.** |
| f6 | Dark, neon map. |
| f2, f4 | Parchment map with peg dolls; not used. |

## Camera
- Cuts (ffmpeg scene > 0.35): f8 has 0, f9 has 0, f3 has 0. f1 has 1, f5 has 2.
- f8 measured with ORB similarity per frame:
  - **Holding:** never still. Slow pull-back of about 3–5 % per 2 s, with ±1° roll.
  - **On key words:** dive ×1.5–1.7 or pull-out ×0.6 within about 1 s, and rolls of up to 28°.
  - **3D tilt:** perspective shots (the Rocky Mountains).

## Elements (measured at 30 fps)
- **Fly-in word (`flyWord`)**
  - Starts about 12× its final size, so the camera is inside the letters, rotated about −12°.
  - Scale per frame: 4.8×, 3.0×, 2.3×, 1.85×, 1.4×, 1.1×, 1.0× (1/z with z on ease-out-quad over about 0.45 s).
  - The glow (red, cyan or blue) fades in during the flight.
  - At rest it is pinned to the map with a slight 3D yaw.
  - Exit: it flies back through the camera, growing and rising.
- **Border (`border`):** 2–3 bright heads with long fading tails race along the border (white core, blue glow) for about 2 s. Then a settled white outline with a soft glow.
- **Fill (`tint`):** translucent gradient, strong on one side.
- **Numbers (`stat`):** Poppins ExtraBold, vertical gradient plus glow, counting up. Person icons pop in one by one.
- **Letter type-on (`typeWord`):** letters pop in left to right, about 45 ms apart, with a coloured halo (the "RAINIEST place" look).
- **Hand-drawn circle:** draws on in about 0.5 s with a small overshoot.
  - User rule: graphite pencil look in highlighter colours, never white.
- **Labels (user rules 2026-12-21)**
  - Place names use the pencil font (Gochi Hand, graphite grain) in highlighter colours.
  - Facts and data use the main font (Roboto Black/ExtraBold), coloured.
  - Never a box or background behind any text.
- **Captions:** Roboto Medium, white, about 0.021 H, centred at 0.81 H (f8). Each chunk fades in over 0.12 s.

## Audio search (exact-source fingerprinting)
**Method**
- Separated the voice with Demucs. The no-voice stems of f1, f5, f6, f8 and f9 were matched against all 3,400 Mixkit SFX (log-mel NCC).
- Each candidate was then verified with a waveform NCC.
- Positive control: Mixkit #2763 mixed into a ref → **0.956**.

**SFX:** best waveform NCC per ref:

| ref | best NCC | Mixkit ID |
|---|---|---|
| f8 | 0.33 | #3023 |
| f1 | 0.23 | — |
| f5 | 0.23 | — |
| f9 | 0.27 | — |

All are far below the control, so the SFX are **not Mixkit files**.

**Music:** at most 2 of 14 chunks are consistent against 1,341 Mixkit tracks (a real match gives 10). The music is **not Mixkit**.

These channels most likely use a paid library (Epidemic Sound, Artlist or Envato). The exact files can only be found from the music/SFX credits in the reference videos' descriptions.

## BGM choice (2026-12-21)
The user rejected "Investigations". I compared every Mixkit track with a CLAP model (laion/clap-htsat-unfused), using two scores:
- similarity to the refs' voice-removed music stems;
- match to the text "upbeat modern electronic background music for an educational explainer video", with a penalty for "elevator jazz".

**Chosen:** Mixkit #667, starting at 3 s (it has a quiet intro), mixed at −27 dB.
**Alternatives:** #564 is the closest to the refs; #616 is also a good fit.

## User rules (GeoFlow style, 2026-12-21)
- **Never show the Earth from outside.**
  - Start directly on the map (as the refs do) and end on the map.
  - Wide shots stay at span ≤ about 4,200 km with tilt 0, so the globe's edge never shows.
- **Text style**
  - Place names use the pencil font (Gochi Hand) in highlighter colours.
  - Facts and data use the main font (Roboto/Poppins), coloured.
  - Never a background or box behind any text.
  - Pencil circles are highlighter-coloured, never white.
- **"You see"** appears in scripts (the refs' voice). Never drop it.
- **Production:** after the first test the user does not want a stills sheet. Render the video directly, but self-QC the stills.
- **Close-ups:** high-res EOX regions at z11 or above, sized generously so tilted views never reach the region's edge.
- **Highlights:** vivid tints with alpha around 0.62–0.66.

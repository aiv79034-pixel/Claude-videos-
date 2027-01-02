# STYLE GUIDE: Premium Faceless Cinematic Storytelling

The identity is "intelligent mystery": photographic, quiet, deliberate. Every effect must carry meaning.
Adapt palette and devices to each topic; keep the standards below.

## 1. Image
- Photographic realism first. Generated images must read as photographs (lens, grain, real materials).
- Work in linear light; grade in display space at the end (`look()` + `post()` in the scene).
- Default palette for night/mind topics: deep midnight blue and muted teal shadows, natural skin, warm amber practicals.
  Dream/other-world material may lift into soft pastel highlights. Never neon, never oversaturated.
- Post chain (fixed order): restrained bloom (threshold 0.62, strength ≈0.14) → filmic highlight roll-off → 1 px lateral
  chromatic aberration → vignette 0.3 → film grain ≈0.02 (luma-weighted).
- Footage: pull warm skin slightly toward moonlight; never push saturation above 1.0.

## 2. Camera
- The camera is always motivated: push (curiosity), pull (reflection/doubt), lateral truck (survey), arc (comparison),
  roll (world changing). No random shake; `handheld()` drift only when a human POV is implied.
- Use eased curves (`Track` keys with io2/io3/expo); zooms interpolate in log space (`Track(..., log=True)`).
- 2.5D: depth-sliced parallax (Depth Anything V2 Base, 5–6 layers, inpainted). Dolly ≤ 0.65 of the nearest distance.
- Motion blur is real: sub-frame sampling over a 180° shutter (`Shot.motion()` returns samples; 4–6 on fast moves).
- 9:16 frames rotated by an arbitrary angle need cover-zoom compensation (`City.cover_zoom`).

## 3. Transitions (object-based, never template)
- `zoom_through`: into a pupil, window, doorway, light source, vanishing point; reversible for pull-outs.
- `light_wipe`: a band of light reveals the next world (use at emotional turns).
- Photo portal: a print in 3D flips edge-on, swaps texture, flies into the lens.
- X-ray radial reveal from a subject to its interior (science beats).
- Loop endings: reverse the opening action so the last frame equals frame 0.
- At most one "big" transition every ~3 s; plain cuts are allowed only as match cuts.

## 4. Typography
- Font: Inter Display (Bold for captions, SemiBold/Medium for labels). OFL licensed, in `assets/fonts/`.
- Captions: off-white #F2EEE6, accent muted amber #E8B15A on 1–2 key words per phrase; max 2 lines, balanced;
  phrase plan per script (`caption_phrases.json`); centre at 65.5% frame height (clear of platform UI),
  safe width 80%. Unspoken words in a phrase sit at 45% opacity; words light up as spoken.
- Integrated labels: wide tracking that settles (0.45 → 0.16 em), small size, no boxes. Science labels in teal.
- Honesty labels are mandatory for speculation ("SPECULATIVE IDEA — NOT SCIENTIFICALLY PROVEN") and illustrations
  ("ILLUSTRATION"); they appear exactly when the narration makes the claim.
- Final question as integrated typography after the spoken question ends; captions hide then.

## 5. Sound
- No background music in renders (creator adds platform music). Narration + sound design only.
- Every SFX cue names its visual event in the cue sheet. Impacts only at true turns (f0, portal burst).
- Reversed impacts/sweeps swell INTO cuts; silence is used before the final question (heartbeats only).
- SFX ducked up to 5 dB under the voice; master −14 LUFS integrated, true peak ≤ −1.5 dBTP.
- Verify intelligibility: Whisper must recover every narration word from the final mix.

## 6. Honesty & sourcing
- Never present speculation as fact; never invent data, charts, studies, headlines.
- Only commercially licensed assets (manifest with licence per file). Mixkit "personal use only" tiers are excluded.
- Generated people are fictional; no presenter, avatar or mascot.

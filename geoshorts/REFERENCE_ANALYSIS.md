# REFERENCE_ANALYSIS.md — the 7 benchmark Shorts

Source files (local only, not committed): `refs/R1.mp4 … R7.mp4` (480×854, 30 fps, H.264 + AAC 44.1 kHz stereo,
41–51 s). Raw measurements: `analysis/R*/metrics.json` (per frame: luma, saturation, colour, sharpness,
frame diff, histogram distance, optical-flow similarity transform dx/dy/scale/rotation), `analysis/camera_stats.json`,
`analysis/audio/audio_stats.json`, `analysis/audio/transcripts.json` (Whisper word timings).
Contact sheets every 0.2 s: `analysis/R*/sheet_XX.jpg`; detail crops `analysis/detail/`.
Tool: `tools/analyze_refs.py`.

| Ref | Topic ("Imagine that every … on Earth …") | Dur | Opener |
|---|---|---|---|
| R1 | …shrank 10 km every day; last one left wins | 45.6 s | map already moving (Europe) |
| R2 | …became exactly what its name says (Hungary hungry, Chile chili…) | 50.3 | map (Europe) |
| R3 | every SEA belonged to the country it's named after | 44.7 | map (W Europe) |
| R4 | …stole its neighbour's most famous place | 41.1 | map (Europe) |
| R5 | …belonged to whoever it's named after | 50.9 | small globe growing |
| R6 | …turned into its national dish | 43.7 | small globe -> dive at 0.8 s |
| R7 | …had to merge with the country with the same flag | 49.5 | small globe growing (whole video mostly globe) |

## 1. Global findings (all seven agree)

**Format.** Every video is ONE continuous camera over a photoreal Earth. Hard cuts measured: R7 0, R5 1, R6 1,
R1 2, R2 2, R3 2, R4 ~5 — and every one of those "cuts" is a disguised transition (radial-blur zoom-through into a
character scene, or the globe↔map swap at peak blur). Locations are never joined by a plain cut.

**Narration.** Hook formula "Imagine that every country on Earth …" (all 7), then 4–6 country beats joined by
travel connectors ("Meanwhile, …", "Thousands of kilometers south…", "Across the Pacific…", "Back in Europe…"),
short character quips (shown as speech labels above flags), ending on a punchline from a character.
Pace 2.41–2.82 words/s (mean 2.62). Speech starts at frame 0. No dead air > 0.6 s.

**Camera kinematics** (optical flow, 125 moves): move duration p10/p50/p90 = 0.23 / 0.60 / 1.52 s;
3–6 moves per 10 s; camera moving 24–42 % of runtime; holds median 0.4–1.4 s, longest hold up to 10 s only on
the globe (where the globe itself keeps rotating). Rotation (roll) ≤ 3–4° except whip pans.
Globe→map dive (R2 40.0–41.1 frame-by-frame): log-zoom per frame ramps 1.00→1.16 in 0.30 s (peak at ~38 % of
the move), then decays exponentially to 1.00 over ~0.55 s. Globe visibly curves past the frame edges mid-dive
(true perspective, not a 2D scale). The texture swap happens at peak velocity under radial blur.
Map→globe pull-out (R1 26.8–27.7): accelerating zoom-out 0.7 s (0.998→0.845/frame), globe then decelerates in
0.25 s. Opening globes grow from R = 0.39 w to 0.48 w in ~1–2 s while rotating toward the subject.

**Globe.** Radius 0.48 × frame width when holding (halo extends to 0.55 w), centre at 0.50 h. Backdrop is a
fixed vertical gradient: top `#004133` (teal-green) → mid `#0E5752` around the globe → `#154B63` → bottom
`#001D39` (navy), lighter halo around the disc, faint stars, a thin bright cyan rim at the limb, soft limb
darkening and blue haze toward the edge. Polar ice and Greenland bright white. No clouds on the globe.

**Map look.** Photoreal relief-shaded satellite (Blue-Marble style) with visible bathymetry; ocean teal
(measured mean RGB 31/108/132, p10 8/74/100, p90 44/126/152); vegetation olive-green (mean 98/105/58);
deserts pale tan; snow on high mountains. Thin white country borders (~1 px @480) appear when countries are
active; R1 also shows faint borders on idle land. No roads, no labels unless narrated.

**Country overlays.** Semi-transparent saturated fills (terrain detail stays visible) with thin white outline.
Measured fills: France `#896ba1`, Germany `#b78c0f`, Italy `#438b40`, Switzerland `#617fac`, Poland `#be6962`,
Czechia `#aa8d17`, Hungary `#436853`, Slovakia `#4a6a96`, Croatia `#917299`, NL `#ae7519`, Chile `#a02f16`,
Indian Ocean takeover `#e29f3f`, India `#aa85a8`, Pakistan `#e9964c`, Canada `#984a2c`.
Appearance: **white silhouette flash 3–4 frames → colour over 10–16 frames**, neighbours staggered 0.1 s
(R1 0.6–1.4, R2 0.8–2.0, R4 0.8–1.8). Territory changes: noisy growth fronts (R3 Sea of Japan 12.6–13.8,
Indian Ocean as a soft circle growing 28.6–29.6), shrinking from every border (R1), recolour of a whole
country (R4 Belgium/Paris), flag-textured countries with cloth ripple (R5 Italy flag over the USA 22.4–23.0,
R7 merged flags 3–10 s, Australia 35.2 s). Props on the map (Eiffel tower, Taj Mahal, pyramid, pizza / sushi
textures, fire particles over Argentina R2 36.2–38.8, ice R2 17.2–20.4).

**Flag characters.** Flag rectangle 3:2 with thick black outline (≈4.5 % of flag height), big white googly eyes
with black pupils, black brows, small mouth, thin black noodle arms from the sides, soft drop shadow, subtle
cloth wave. Size: 0.12–0.18 w on wide maps, up to 0.40 w on close-ups (they grow slightly with zoom), 0.07–
0.09 w on the globe. Pinned to the country (billboard). Expressions seen: neutral, happy, bored/half-lid,
shocked (O mouth), angry, sad, nervous (sweat), celebrating (arms up). Pop-in with overshoot 0→1.12→1 in ~6 f.
Dialogue shown as small bold white sans text with dark outline above the flag + a thin tick line, typed in.

**Character scenes.** 1–2 per video, 2–5 s, at story climaxes: pub (R1), Christmas dinner (R2), beach (R3),
pyramids (R4), Vatican (R5). Painted chibi characters (big head, gumdrop body, no legs, thick outline, rosy
cheeks, national costume) standing on a photographic background, eye level, characters at 50–95 % height.
Entry: zoom-through the speaking flag with radial blur (R1 18.0–18.6: 15 frames), exit: radial blur back
to the map. Characters animate with small squash, blinks, mouth flaps, head tilts.

**Typography.** Captions: white Lexend-like geometric sans SemiBold, em ≈ 2.7 % of height, centred at
80.5 % height (y 677–697 of 854), soft dark halo, no box, 1–3 words per chunk, hard swaps.
R1 HUD counter: serif (Playfair-like) "DAY 98" tracked caps (y 73–91), clock "08:57" tiny (y 100–109),
big bold number (cap y 132–162), "countries left" (y 167–178), centred at top.
Map labels and dialogue: bold white sans with dark outline; geographic labels serif when used.

**Audio** (all seven identical master): integrated −14.6 LUFS, true peak −0.5…−1.0 dBTP (R5 +0.3), LRA 1.8–3.9 LU
(heavily compressed), near-mono (side −23…−25 dB vs mid), spectrum: sub<60 Hz −22…−25 dB, low −6…−8, mid −1.6…−2.4,
air −7…−9 dB. Music: one bright, plucky, busy bed in every video (same tonal centre C / E♭ in all seven,
centroid ≈ 2.6 kHz, ~5 onsets/s), sits under the voice, audible in gaps (gap RMS only 2–5 dB below overall).
SFX: a whoosh on every dive / pull-out (+10…+21 dB 2–9 kHz spike), pops on flag appearances, comedic
accents on reactions. Original music/SFX titles could NOT be identified (not claimed).

## 2. Per-video timelines (key events, seconds)

### R1 — shrinking countries (Day counter)
0.0 Europe satellite, camera already pushing in · 0.6–1.4 flags pop (CH first), countries flash/fill staggered ·
2.0–3.4 fast zoom to Switzerland (flag grows to 0.4 w, shocked) · 3.8–6.4 pan south along Italy, flags slide out of
frame · 6.8 Vatican tiny flag · 8.6 counter 198→197 · 9.4–10.0 whip back north · 11–13 Benelux, dialogue
"Am I next?", "Tomorrow." · 13.2–14.0 zoom out + pan to Britain, counter racing · 14–18 Britain shrinking,
flag grows · 18.0–18.6 zoom-through UK flag → pub scene · 18.8–22.2 pub (Scotland/England chars, "Where's
Scotland?!", "Gone. So's Wales.") · 22.4 whip/blur back to France–Spain · 22.6–27 both shrink, "After you?" ·
27.0–27.8 pull-out to globe (radial blur) · 28–37 globe: Canada, USA, Brazil flags, counter 6→2 · 37.6–38.9
globe turns to Russia, dive into Siberia · 39–45.4 orange triangle shrinking to a point, "I win!" counter →0.

### R2 — countries become their names
0–0.8 Europe push-in · 0.8–2.0 flags + fills pop · 2–9 Hungary flag eats neighbours (fills switch to
Hungary teal), counter-less · 11.2–13.8 Slovakia saved "Dessert?!" · 14.2–15.0 zoom out across Europe, pan to
Iceland (continuous) · 17.2–20.4 Iceland ice growth (white noisy front), sea freezes · 21.4–23 Greenland turns
green (colour sweep) · 24.4–26.4 dialogue "Can we swap back?" · 26.8–28.4 pull-out to globe, rotate south,
dive to Chile · 29.6–34 Chile → chili pepper prop shape · 35.4–38.8 Argentina flash → fire particles ·
39.0–40.6 pull-out, globe, dive back to Europe · 41–46 Hungary sees Turkey · 46.2–46.6 zoom-through → dinner
scene · 46.6–49.8 dinner characters, "Have you tried Greece?" / "I'm Hungary."

### R3 — seas belong to their namesakes
0–1.0 W Europe · 1.0–2.0 seas flash pale and fill · 2.8–4 Ireland flag pops · 5.2–7.6 Irish Sea fills green
with growth from Ireland · 8.4–9.2 Britain white flash → grey (owned) · 9.6–10.8 pull-out to globe, rotate to
Asia, dive (10.8) · 11.6–13.8 Sea of Japan red growth front · 14–17.6 Korea flag, "It's the East Sea!",
"Not anymore." · 17.8–18.8 pull-out/rotate/dive to Persian Gulf · 19–27 Iran vs Saudi floods, dialogue ·
27.4–33.8 globe: Indian Ocean grows as soft orange circle from India, Australia flag · 34–34.8 rotate to
Europe + dive · 35–38.6 English Channel red, France sad · 38.6–39.0 zoom-through → beach scene · 39–44.7 beach.

### R4 — stealing famous places
0.8–1.8 Europe fills pop · 2–7 NL/Germany, NL polder pulse · 7.0–7.6 Belgium white flash → yellow, takes Paris
(Eiffel prop moves) · 9.2–11.6 France "That's my capital!" · 11.8–13.4 fast whip pan with heavy directional blur
to Monaco · 13.4–17 Monaco coast close-up · 17.4–18.8 pull-out to globe, rotate east · 19–25.6 India/Pakistan,
Taj Mahal prop moves · 25.8–27.4 globe across the Pacific → Niagara (Canada red) · 30.2–31.8 globe to Africa ·
32–36.2 Egypt/Sudan, pyramid props fly · 36.2–36.6 zoom-through Sudan flag → desert scene with characters.

### R5 — belonging to namesakes
0–2.4 small globe grows 0.39→0.48 w while rotating to Scandinavia · 2.6–3.0 dive · 3–9 Sweden/Russia, longship
props · 10–20 Philippines/Spain via globe · 20–28 globe: USA flag-filled with Italian flag (cloth ripple) ·
28–30 Venezuela/Bolivia · 30–44 Vatican small flags multiply over saint-named countries, El Salvador ·
44.4–44.8 zoom-through → Vatican scene (Pope + Salvadoran) to the end.

### R6 — national dishes
0–0.8 globe grows, 0.8–1.2 dive to Europe · 1.2–9.8 countries become food textures (pizza Italy, cheese melts
into Switzerland) · 11–24 Japan/Korea sushi, chopsticks prop · 24.8–26.4 pull-out, globe across Pacific ·
26.6–30 Mexico taco folds over Guatemala · 30–43 USA burger, Hamburg.

### R7 — merge with same flag
0–2 globe grows · 2–10 flag-textured countries pop all over Europe/Africa, Chad+Romania merge into one big flag ·
10–30 globe holds/rotates, Ireland/Ivory Coast, NL/Luxembourg merges · 30–32 Monaco/Indonesia flags with faces ·
32.4–33.2 flag streams across the globe to Indonesia · 35–40 Australia flag fill, New Zealand tiny face ·
40–49.5 every flag pairs; Nepal ends it.

## 3. What the engine reproduces (and how) — see the system docs
CAMERA_SYSTEM.md (dives, flights, easing fitted to §1), MAP_RENDERING_SYSTEM.md (satellite grade fitted to the
measured colours, overlays, shrink/grow/flash/flag fill), CHARACTER_SYSTEM.md (flag characters, scenes),
VISUAL_STYLE_GUIDE.md (palette, type, layout), SOUND_DESIGN_GUIDE.md (mix targets, SFX roles).

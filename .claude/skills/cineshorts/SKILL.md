---
name: cineshorts
description: OLD v1 CineShorts style (kept on request only; the default is now cineshorts-v2). Make a cinematic 9:16 geography/history explainer Short in the user's CineShorts v1 style (the 10 references of 2026-12-16 - "Why is Chile so long", "Why the UK is 4 countries", Korea, Kaliningrad...) - continuous reference-eased camera with tilt/roll and drift, volumetric cloud wipes, glow words flying from the lens, serif map titles, label chips with hand-drawn arrows, hatched country fills, Roboto captions at 0.71 H. Use when the user asks for a "cinematic"/"new style"/"why ..." explainer short or says "CineShorts". Not for the "Imagine that every country..." GeoShorts (use the geoshorts skill).
---

# CineShorts

1. Read `cineshorts/REFERENCE_STYLE_BIBLE.md` (measured camera/type/transition/audio rules) first.
2. Projects live in `geoshorts/projects/<p>/` and use the shared globe engine plus `geoshorts/engine/web/cine.js`:
   `CEASE` easing (cine/punch/glide/whip/inout), `CineCaptions` + `chunkWords`, `glowWord`, `mapTitle`, `yearStamp`,
   `labelChip`, `counter`, `cloudWipe`, `haze`, `vignette`, `glowRing`. Hatched fills: `api.flags(['X-HATCH-RED'])` +
   `st.flagFill(...)`. Template: `geoshorts/projects/cinetest/timeline.js`.
3. Camera: every move 1.0-1.7 s on a word with `CEASE.cine`/`punch`, tilt 15-40 deg, roll +-3-8 deg, and an idle drift of
   at least 4 %/s zoom plus a slight pan (so the camera is moving 62-92 % of the time). Never cut between places: use a
   continuous move, `cloudWipe`, a whip or fly-through type.
4. Narration: the user's cloned voice at tempo 1.3 (~3.1 w/s), `voice.json` `{"tempo": 1.3}`. User rules still apply:
   script -> narration (user hears it) -> stills contact sheet -> OK -> render; 1080x1920 + a copy under 20 MB; quiet
   music (-35.5 dB) unless the user asks for the reference mix (~-12 dB bed).
5. QC: `python3 cineshorts/tools/qc_cine.py <video>` compares camera stats and caption placement with the reference
   ranges (it scores 8/8 on the references). Fix every failing metric, then re-render.
6. People and peg dolls come only from user-supplied images (REQUIRED_IMAGE_PROMPTS). Props and atmosphere come from the engine.

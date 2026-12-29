# SHOT LIST (technical): Dreams test

Columns: frames · source · technique · camera · VFX · SFX (each SFX sits on a visual event).
Engine: Python compositor (`src/`), float32 linear-light frames, rendered in parallel and encoded with FFmpeg.

| Shot | Frames | Sources | Technique | Camera | VFX | SFX |
|------|--------|---------|-----------|--------|-----|-----|
| 01 Hook | 0–72 | Mixkit 4257 (1080p, real eye), A002, A001 | Real footage → hi-res still hand-off inside motion blur | Macro push already moving at f0 (scale 1.00→1.10 by f40), ease-in acceleration from f47 to scale ×12 into the pupil | Pupil reflection with spherical refraction + moving specular, pupil dilation warp, radial zoom blur, exposure bloom on portal | f0 deep sub impact; f20 eyelid soft whoosh; f45→72 reversed swell + low riser into the portal |
| 02 City | 72–183 | A001 (+ depth layers) | 2.5D depth-sliced parallax (6 layers, inpainted) | Forward aerial dolly, roll +8°→−4°, bank; f158–175 roll toward 160° ("Think about it"); f175–183 dive at a lit window | Tower bend warp, procedural cloud sheets between cities, particles, directional motion blur | f72 portal burst (air whoosh + boom tail); f150 deep rumble during the roll; f178 whoosh into the window |
| 03a Corridor | 183–213 | A004 | Depth parallax | First-person dolly with speed ramp | Wall breathing warp, haze | soft room tone, footstep-free whoosh |
| 03b Platform | 213–236 | A005 | Depth parallax | Fast forward, roll 2° | Fluorescent flicker, mist | distant electrical hum, whoosh |
| 03c Street | 236–257 | A006 | Depth parallax | Slower (ramp down), tilt up 3° | Twinkling stars, mist | wind tone |
| 03d Door | 257–276 | A007, A007B, A008 | Keyed opening + 3D hinged door plane | Push through doorway | Light wedge on floor, dust, bloom | door creak (short), airy swell |
| 04 Portraits | 276–345 | A009 split into 6 cards | 3D cards in perspective | Lateral truck + 6° orbit, rack focus | Depth of field by card depth, light leaks, paper texture | camera shutter ×2, soft paper flutter, portal whoosh on "known" |
| 05 Brain | 345–443 | Mixkit 31411 (4K), A010 | Footage push → radial x-ray wipe → still with procedural neural light | Push to head, then slow orbit + push into a pathway | Neural pulses along traced paths, labels with leader lines, scan line | low heartbeat-free hum, soft neural ticks on pulses, label tick on "brain" |
| 06 Doorways | 443–657 | A011 + A008, A013, A014, A016, Mixkit 3299 (4K) | Keyed doorway masks, per-world parallax | Dolly + roll; fly-through two doorways (f517–565); pull back f584+ | Light spill from openings, reflections, mist, particles; door lights dim on "evidence" | airy portal hum per doorway, two portal whooshes, subtle drop on "no scientific evidence" |
| 07 Split | 657–740 | Mixkit 3111 (4K), A016 aligned | Homography-aligned plates, animated split mask | Arc 6° (2.5D shear) | Light seam, floating lights, time freeze f703+ | ambience fade to near silence; heartbeat f716, f731 |
| 08 Doors + loop | 740–900 | A017 + Mixkit 3111 + A001, A002, Mixkit 4257 (reversed) | Keyed openings; reverse of shot 01 | Slow push, focus pull L→R, push into dream door f828–870, pull out of pupil f870–900 | Light spill, final typography on floor, catchlight hand-off, eye close | final heartbeat f760; soft swell f828–870; reverse of the opening impact tail at f895 so the loop joins seamlessly |

## Captions
- Word-synced from `voiceover/narration_words.json`, max 2 lines, max ~5 words per line, off-white #F2EEE6, accent amber #E8B15A on key words
  (dreams, another version, places, people, brain, windows, alternate realities, no scientific evidence, imagine, choose).
- Position: centre at 64% of frame height (above platform UI, clear of the right-side buttons), safe width 1200 px.
- Integrated typography (not captions): "BRAIN ACTIVITY", "ILLUSTRATION", "SPECULATIVE IDEA — NOT SCIENTIFICALLY PROVEN", "WHICH LIFE WOULD YOU CHOOSE?".

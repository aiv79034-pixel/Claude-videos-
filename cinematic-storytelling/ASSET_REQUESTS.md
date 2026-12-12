# ASSET REQUESTS: "What If Dreams Are Alternate Realities?" (30 s test)

Free real footage covers the eye opening, the sleeping person, the ordinary bedroom and the foggy coastal city
(see `ASSET_MANIFEST.json`). Everything below could not be found at usable quality under a commercial licence
(Pexels, Pixabay, Unsplash and Poly Haven are blocked from this machine; most Mixkit dream/corridor/station clips are
"personal use only"). These are the images to generate with ChatGPT.

## How to send them back
1. Paste each prompt into ChatGPT (image generation) on its own. One image per prompt.
2. Choose **portrait** output, the largest size available (normally 1024 × 1536, i.e. 2:3).
   That is fine: every prompt keeps the subject inside the centre so I can crop to 9:16, and I upscale with an AI upscaler.
3. If an image comes out with text, a watermark, a border or the wrong background colour, regenerate it.
4. Send the images back here and write the ID next to each one (for example "A004"). Order does not matter.
5. Two prompts need a reference picture uploaded together with the prompt (A002, A016). The files are in
   `assets/generated/references/` and I have sent them to you as well.

Chroma rule used below: where I need to insert video or another image, the area is filled with flat pure green **#00FF00**.
Isolated objects are on flat pure magenta **#FF00FF**. Neither colour may appear anywhere else in the image.

## Summary

| ID | File | Shot | Time | What | Priority |
|----|------|------|------|------|----------|
| A001 | A001_dream_city.png | 01, 02, 08 | 1.0–6.1 s, 27–30 s | Impossible city with an upside-down city in the sky | Essential |
| A002 | A002_iris_macro.png | 01 | 1.5–2.4 s | Ultra-detailed iris and pupil, matches the footage eye | Essential |
| A004 | A004_endless_corridor.png | 03a | 6.1–7.1 s | Endless hotel corridor | Essential |
| A005 | A005_railway_platform.png | 03b | 7.1–7.85 s | Abandoned railway platform at night | Essential |
| A006 | A006_impossible_street.png | 03c | 7.85–8.55 s | Empty street at an impossible hour | Essential |
| A007 | A007_doorway_room.png | 03d | 8.55–9.2 s | Dark room with an empty doorway (green opening) | Essential |
| A007B | A007B_door_panel.png | 03d | 8.55–9.2 s | The door itself, isolated on magenta | Essential |
| A008 | A008_unfamiliar_landscape.png | 03d, 06 | 8.6–9.2 s, 15–19 s | Landscape seen through the doorway | Essential |
| A009 | A009_portraits_sheet.png | 04 | 9.2–11.5 s | Six fictional portrait prints on magenta | Essential |
| A010 | A010_brain_visualization.png | 05 | 12.9–14.75 s | Illustrative translucent brain | Essential |
| A011 | A011_doorway_void.png | 06 | 14.75–21.9 s | Vast void with five floating doorways (green openings) | Essential |
| A013 | A013_future_metropolis.png | 06 | 15–19 s | Calm futuristic metropolis (seen through a door) | Essential |
| A014 | A014_mountain_world.png | 06 | 15–19 s | Unfamiliar mountain landscape (through a door) | Essential |
| A016 | A016_bedroom_dream_version.png | 06, 07 | 17–24.6 s | Dream version of the real footage bedroom | Essential |
| A017 | A017_two_doors.png | 08 | 24.65–30 s | Two contrasting doors (green openings) | Essential |

Fog, clouds, particles, light leaks, neural light paths, portal edges, film grain and all typography are made procedurally
in code, so they are not requested.

---

## A001: Dream city

ASSET ID: A001
FILENAME: A001_dream_city.png
SCENE: Shot 01 (reflection inside the pupil), Shot 02 (main environment), Shot 08 (world behind the dream door)
TIMESTAMP: 00:01.0–00:06.1 and 00:27.0–00:30.0
PURPOSE: The "other version of your life". The first impossible world the viewer enters, and the same world they choose at the end (loop logic).
ASPECT RATIO: vertical portrait (2:3 or 9:16)
TARGET RESOLUTION: largest portrait size available (1024 × 1536 or more)
BACKGROUND TYPE: full environment

IMAGE GENERATION PROMPT:
```
Photorealistic cinematic aerial photograph of an impossible city at blue hour, vertical portrait format. The camera is high above a European-style city of tall stone and glass buildings, looking forward and slightly down along a wide central avenue that leads to the horizon. The upper third of the frame is filled with a second, complete city hanging UPSIDE DOWN from the sky: inverted rooftops, towers and streets pointing downward, softly lit, partly hidden by thin mist, so the two cities face each other like a mirror with a band of open sky and luminous clouds between them. Several tall towers in the lower city curve gently upward and bend toward the inverted city as if gravity is changing, smooth graceful curves, not broken. Many warm amber windows glow in both cities; the sky and atmosphere are deep midnight blue and muted teal with soft moonlight from the upper left. Realistic materials: weathered limestone, wet asphalt reflecting window light, glass with true reflections. Strong depth: dark rooftops and a balcony edge in the immediate foreground at the bottom of the frame, the avenue and bending towers in the middle ground, the inverted city and atmospheric haze in the background. Atmospheric perspective, light volumetric mist between the cities, gentle rim light on building edges. Shot on a full-frame cinema camera, 24mm lens, f/8, deep focus, natural film grain, subtle teal and amber colour grade, controlled highlights, no blown whites. Keep the central avenue and the vanishing point exactly in the horizontal centre of the image, and keep all important buildings inside the central 85% of the width. Mood: vast, quiet, beautiful, mysterious, believable. No people in focus, no text, no signs with readable words, no logos, no watermark, no frame or border, no neon, no sci-fi spaceships, no fantasy castles, no oversaturated colours, no plastic or video-game look, no lens flare.
```

ANIMATION PLAN:
- Depth map (Depth Anything) splits the plate into 5–6 layers; occluded areas are inpainted so layers can move.
- Shot 01: a small, barrel-distorted copy sits in the pupil as a reflection with refraction and a curved highlight.
- Shot 02: the camera bursts out of the pupil into this plate and flies forward down the avenue (dolly 1.0 → 1.6 scale on near layers,
  1.0 → 1.15 on the far layers), banks with a roll from +8° to −4°, foreground rooftops slide out of frame (strong parallax).
  The bending towers get an extra slow procedural bend warp (gravity changing). Procedural clouds drift between the two cities.
  On "Think about it" the whole frame rolls slowly toward 180° so the upside-down city becomes "down" for a moment.
- Exit: the camera dives toward one lit window; the window's rectangle becomes the vanishing point of the corridor (A004).
- Shot 08: plays inside the dream doorway of A017 and is the world we push into before the loop back to the eye.
DEPENDENCIES: none
PRIORITY: Essential

---

## A002: Iris macro (match the footage eye)

ASSET ID: A002
FILENAME: A002_iris_macro.png
SCENE: Shot 01
TIMESTAMP: 00:01.5–00:02.4
PURPOSE: Hi-res iris for the fast push into the pupil (the real clip is 1080p, too soft this close).
ASPECT RATIO: vertical portrait
TARGET RESOLUTION: largest portrait size available
BACKGROUND TYPE: full image
REFERENCE TO UPLOAD WITH THE PROMPT: `assets/generated/references/REF_A002_eye_iris_from_footage.jpg`

IMAGE GENERATION PROMPT:
```
Use the uploaded photo only as a reference for the eye colour and lighting. Create an extreme macro photograph of a single human iris and pupil, vertical portrait format, the iris perfectly centred and filling about 85% of the image width, the camera looking straight into the eye. The iris colour must match the reference: hazel with a golden amber ring around the pupil, olive green outer area and a thin dark limbal ring. Show ultra-fine realistic iris fibres, crypts and furrows radiating from the pupil, natural texture and tiny imperfections. The pupil is large, perfectly round, deep black and slightly glossy, about one third of the iris diameter. One small soft window-shaped catchlight at the upper right edge of the pupil only; keep the rest of the pupil clean and dark so a reflection can be added later. Thin out-of-focus edges of the eyelids and a few eyelashes visible at the very top and bottom of the frame, softly blurred. Lighting: soft, cool moonlight from the upper left with a gentle warm amber bounce from below. Shot with a 100mm macro lens at f/5.6, razor-sharp focus across the iris, natural skin-tone colour, subtle teal shadows, fine film grain, photorealistic, medical-photography level of detail. No reflection of a photographer or camera, no makeup, no coloured contact lens look, no text, no watermark, no border, no CGI or illustration look, no glowing effects, no oversaturation.
```

ANIMATION PLAN:
- Aligned and colour-matched to the last open-eye frames of the Mixkit clip; the switch happens inside a fast push with radial motion blur.
- The A001 reflection is composited into the pupil with a spherical refraction warp and a moving curved highlight.
- The pupil dilates slightly (radial warp of the iris fibres) as the camera accelerates; the pupil becomes the portal into Shot 02.
- Reused at the end (Shot 08) for the reverse move back out of the pupil into the loop.
DEPENDENCIES: A001 (for the reflection)
PRIORITY: Essential

---

## A004: Endless hotel corridor

ASSET ID: A004
FILENAME: A004_endless_corridor.png
SCENE: Shot 03a
TIMESTAMP: 00:06.1–00:07.1
PURPOSE: First unfamiliar dream place ("You've probably visited…").
ASPECT RATIO: vertical portrait
TARGET RESOLUTION: largest portrait size available
BACKGROUND TYPE: full environment

IMAGE GENERATION PROMPT:
```
Photorealistic cinematic photograph of an endless, perfectly symmetrical hotel corridor at night, vertical portrait format, one-point perspective with the vanishing point exactly in the centre of the image. Long patterned carpet in deep teal and muted gold, identical dark wooden doors on both sides repeating into the distance, warm amber wall sconces between the doors, a ceiling with soft recessed lights. The corridor seems to continue forever and fades into soft darkness and faint haze at the far end, with one door far away standing slightly open with cool pale light spilling out. Quiet, uncanny, dreamlike but completely realistic, like a still from a psychological thriller. Colour: deep midnight blue shadows, muted teal, warm amber practical light, natural contrast. Shot on a full-frame cinema camera, 21mm lens, eye level, f/4, slight atmospheric haze, subtle film grain, controlled highlights. No people, no text, no room numbers, no signs, no logos, no watermark, no border, no neon, no horror gore, no CGI or video-game look, no oversaturation, no fisheye distortion.
```

ANIMATION PLAN:
- Enters from the lit window of A001 (the window becomes the corridor's far end).
- First-person forward dolly toward the vanishing point with a slight speed ramp (fast, slow, fast); depth layers give real parallax to the side doors.
- Subtle procedural warp makes the corridor "breathe" (walls very slightly stretch away).
- Exit: infinite zoom into the far open door, whose light becomes the next shot (A005).
DEPENDENCIES: none
PRIORITY: Essential

---

## A005: Abandoned railway platform

ASSET ID: A005
FILENAME: A005_railway_platform.png
SCENE: Shot 03b
TIMESTAMP: 00:07.1–00:07.85
PURPOSE: Second dream place, on the word "places".
ASPECT RATIO: vertical portrait
TARGET RESOLUTION: largest portrait size available
BACKGROUND TYPE: full environment

IMAGE GENERATION PROMPT:
```
Photorealistic cinematic photograph of an empty, abandoned underground railway platform late at night, vertical portrait format, one-point perspective along the platform edge with the vanishing point in the centre of the image where the track disappears into a dark tunnel. Old ceramic wall tiles, a yellow safety line along the edge of the platform, empty benches, an old analogue station clock with no numbers readable, a few flickering fluorescent tubes, a thin layer of mist above the tracks, puddles reflecting the light. Far down the tunnel a soft warm glow suggests something approaching but nothing is visible. Lonely, silent, dreamlike, completely realistic. Colour: deep midnight blue and muted teal shadows, cold fluorescent light, a single warm amber light far away. Shot on a full-frame cinema camera, 24mm lens, eye level, f/4, natural film grain, atmospheric haze, controlled highlights. No people, no trains, no readable text, no station names, no signs, no logos, no graffiti words, no watermark, no border, no neon, no CGI or video-game look, no oversaturation.
```

ANIMATION PLAN:
- Emerges from the light of A004's open door (light-based transition).
- Fast forward dolly along the platform edge, slight camera roll (2–3°), fluorescent flicker done in code, mist layer drifting over the tracks.
- Exit: match cut on the vanishing point into A006.
DEPENDENCIES: none
PRIORITY: Essential

---

## A006: Street at an impossible hour

ASSET ID: A006
FILENAME: A006_impossible_street.png
SCENE: Shot 03c
TIMESTAMP: 00:07.85–00:08.55
PURPOSE: Third dream place ("in your dreams that you've…").
ASPECT RATIO: vertical portrait
TARGET RESOLUTION: largest portrait size available
BACKGROUND TYPE: full environment

IMAGE GENERATION PROMPT:
```
Photorealistic cinematic photograph of a quiet, completely empty city street at an impossible hour, vertical portrait format, camera at eye level in the middle of the street looking straight down its length, vanishing point in the centre of the image. The sky directly above is a deep starry night with a large pale moon, while at the far end of the street the horizon glows with a soft golden sunrise, as if night and dawn exist at the same time. Old apartment buildings line both sides with a few warm amber windows lit, street lamps still on, wet cobblestones reflecting both the moonlight and the golden horizon, a thin low mist over the ground. Silent, strange, beautiful, believable. Colour: deep midnight blue and teal above, warm amber and soft peach at the horizon, natural contrast. Shot on a full-frame cinema camera, 28mm lens, f/5.6, natural film grain, gentle atmospheric haze, controlled highlights. No people, no cars, no readable text, no shop signs, no logos, no watermark, no border, no neon, no CGI or video-game look, no oversaturation.
```

ANIMATION PLAN:
- Match cut from the A005 vanishing point; camera keeps moving forward, slower here (speed ramp down) so the viewer notices the impossible sky.
- Sky layer separated by depth: stars twinkle subtly, mist layer drifts; slight upward tilt of the camera to reveal the moon.
- Exit: whip-forward into A007.
DEPENDENCIES: none
PRIORITY: Essential

---

## A007: Dark room with an empty doorway

ASSET ID: A007
FILENAME: A007_doorway_room.png
SCENE: Shot 03d
TIMESTAMP: 00:08.55–00:09.2
PURPOSE: The door that opens onto an unfamiliar landscape ("never seen before").
ASPECT RATIO: vertical portrait
TARGET RESOLUTION: largest portrait size available
BACKGROUND TYPE: full environment, with the door opening filled pure green #00FF00

IMAGE GENERATION PROMPT:
```
Photorealistic cinematic photograph of a dark, quiet, old-fashioned room at night seen from the centre of the room, vertical portrait format, looking straight at a single tall doorway in the middle of the back wall, the doorway exactly centred horizontally and occupying about 40% of the image width and 55% of the image height. The wall is aged plaster in muted teal-grey with a simple wooden door frame and wooden floorboards leading to it. There is NO door in the frame: the entire inside of the doorway opening is filled with one flat, solid, pure chroma-key green colour (#00FF00) with perfectly sharp straight edges, no gradient, no shadow, no texture, no light falling from it. Soft cool moonlight from a window outside the frame on the left, faint warm amber glow from a lamp outside the frame on the right, dust visible in the air. Shot on a full-frame cinema camera, 35mm lens, f/4, natural film grain, realistic shadows. The pure green colour must appear ONLY inside the doorway opening and nowhere else in the picture; no green objects, no green tint. No people, no text, no watermark, no border, no neon, no CGI look.
```

ANIMATION PLAN:
- The green opening is keyed; A008 is placed behind it with its own parallax (deeper layer than the wall).
- The door panel (A007B) is mapped into the opening and swings open in true 3D perspective (hinge on the left), bright landscape light floods the floor (procedural light wedge + dust).
- Camera dollies forward through the doorway into the landscape, then the landscape shrinks into the next shot (photo portal into Shot 04).
DEPENDENCIES: A007B, A008
PRIORITY: Essential

## A007B: Door panel (isolated)

ASSET ID: A007B
FILENAME: A007B_door_panel.png
SCENE: Shot 03d
TIMESTAMP: 00:08.55–00:09.2
PURPOSE: The door that swings open inside A007.
ASPECT RATIO: vertical portrait
TARGET RESOLUTION: largest portrait size available
BACKGROUND TYPE: pure magenta #FF00FF

IMAGE GENERATION PROMPT:
```
Photorealistic photograph of a single old wooden interior door panel, seen perfectly straight on and flat, vertical portrait format, the door filling about 80% of the image height and centred, isolated on a flat, solid, pure magenta background (#FF00FF). The door is dark stained wood with four recessed panels, a slightly worn brass handle on the right side, subtle scratches and grain, lit by soft cool moonlight from the left with a faint warm amber edge light on the right. No door frame, no wall, no floor, no shadow on the background, perfectly clean sharp edges against the magenta, no magenta or pink colour spill on the door, no magenta anywhere on the door itself. No text, no watermark, no border, no CGI look.
```

ANIMATION PLAN: keyed, cleaned (despill), then rendered as a hinged 3D plane rotating 0° → 100° in A007.
DEPENDENCIES: A007
PRIORITY: Essential

---

## A008: Unfamiliar landscape (through the doorway)

ASSET ID: A008
FILENAME: A008_unfamiliar_landscape.png
SCENE: Shot 03d (behind the opening door), Shot 06 (inside one floating doorway)
TIMESTAMP: 00:08.6–00:09.2 and 00:15–00:19
PURPOSE: A place the viewer has "never seen before".
ASPECT RATIO: vertical portrait
TARGET RESOLUTION: largest portrait size available
BACKGROUND TYPE: full environment

IMAGE GENERATION PROMPT:
```
Photorealistic cinematic landscape photograph of an unfamiliar, dreamlike place, vertical portrait format: a vast, perfectly still shallow lake over white salt flats stretching to the horizon, mirroring the sky. Enormous smooth rock formations float silently above the water at different distances, their reflections visible below. The sky is a soft dawn gradient from pale peach and warm amber near the horizon to muted teal and deep blue at the top, with a large pale second moon low in the sky. A thin layer of mist lies on the water in the distance. The horizon sits at 45% of the image height and the composition is centred. Peaceful, vast, quiet, beautiful, totally believable. Shot on a full-frame camera, 24mm lens, f/8, deep focus, natural film grain, gentle atmospheric perspective, soft dreamlike pastel tones but natural, controlled highlights. No people, no animals, no buildings, no text, no watermark, no border, no fantasy castles, no neon, no oversaturation, no CGI or video-game look.
```

ANIMATION PLAN: background layer behind the A007 doorway and inside one A011 doorway; floating rocks separated by depth and drifting slowly; mist animated in code.
DEPENDENCIES: none
PRIORITY: Essential

---

## A009: Six portrait prints (people you've never met)

ASSET ID: A009
FILENAME: A009_portraits_sheet.png
SCENE: Shot 04
TIMESTAMP: 00:09.2–00:11.5
PURPOSE: A floating 2.5D collage of unfamiliar faces ("or met people you've never known").
ASPECT RATIO: vertical portrait
TARGET RESOLUTION: largest portrait size available
BACKGROUND TYPE: pure magenta #FF00FF

IMAGE GENERATION PROMPT:
```
Six separate old photographic prints laid out flat in a neat grid of 2 columns and 3 rows on a flat, solid, pure magenta background (#FF00FF), vertical portrait format, with generous empty magenta space between the prints so that no prints touch or overlap. Each print is a slightly faded vintage photograph with a thin white paper border, seen perfectly straight on, no curl, no shadows on the background. Each print shows a different fictional, anonymous person (not a real or famous person), head and shoulders portrait, calm neutral expression, looking slightly away from the camera, soft natural window light, realistic skin texture, film photography look: 1) an elderly man with a grey beard and a wool coat, 2) a young woman with curly dark hair in a pale blouse, 3) a middle-aged South Asian man in a white shirt, 4) a child of about ten in a yellow raincoat, 5) an East Asian woman in her thirties with a short bob haircut, 6) a young Black man in a dark knit sweater. Each portrait has a muted, slightly different colour cast (soft teal, warm amber, faded sepia) as if taken in different decades. No magenta or pink colour anywhere on the prints or people, no text, no handwriting, no dates, no watermark, no frame around the whole image, no famous faces.
```

ANIMATION PLAN:
- Keyed and split into six separate prints; each becomes a thin 3D card with a soft paper edge, floating at a different depth in a dark blue void.
- Lateral camera track with a slight orbit, rack focus from print to print (depth-of-field blur by depth), slow individual rotations, soft light leaks.
- On "known" one print turns to face the camera and flies into the lens; its image is replaced by the first frame of the real sleeping-person clip (photo portal into Shot 05).
DEPENDENCIES: Mixkit 31411 (already downloaded)
PRIORITY: Essential

---

## A010: Illustrative brain visualization

ASSET ID: A010
FILENAME: A010_brain_visualization.png
SCENE: Shot 05
TIMESTAMP: 00:12.9–00:14.75
PURPOSE: "…created by the brain." Clearly illustrative scientific visual.
ASPECT RATIO: vertical portrait
TARGET RESOLUTION: largest portrait size available
BACKGROUND TYPE: full image on near-black

IMAGE GENERATION PROMPT:
```
High-end scientific visualization of a human brain, seen from the left side in profile, floating in the centre of a deep near-black midnight-blue background, vertical portrait format, the brain occupying about 75% of the image width and centred. The brain is anatomically accurate (frontal, parietal, temporal and occipital lobes, cerebellum and brain stem clearly shaped) and rendered as a semi-translucent, glass-like material in muted teal and soft blue tones, with fine realistic folds (gyri and sulci). Inside the brain, faint delicate networks of thin neural pathways are visible, glowing very softly in pale teal with a few warm amber points, subtle and elegant, not neon. Soft rim light from the upper left, gentle volumetric haze around the brain, realistic depth of field, like a premium documentary or medical museum visualization. No labels, no text, no arrows, no charts, no human head or face, no skull, no blood, no watermark, no border, no rainbow colours, no cheap sci-fi hologram look, no lens flare, no oversaturation.
```

ANIMATION PLAN:
- Revealed from inside the sleeping man's head with a soft radial depth wipe (x-ray style), aligned to his head position.
- Slow orbit (2.5D: depth map + slight rotation shear) and push-in.
- Neural pathways illuminate in code: light pulses travel along paths traced from the image's ridges, in sequence, synced to "brain" (14.08 s).
- Labels: "BRAIN ACTIVITY" and "ILLUSTRATION" with thin animated leader lines (no data, no fake charts).
- Exit: camera dives into one glowing pathway; light threads stretch and become the misty void of Shot 06.
DEPENDENCIES: Mixkit 31411
PRIORITY: Essential

---

## A011: Void with floating doorways

ASSET ID: A011
FILENAME: A011_doorway_void.png
SCENE: Shot 06
TIMESTAMP: 00:14.75–00:21.9
PURPOSE: "Windows into alternate realities": several doorways, each showing a different world.
ASPECT RATIO: vertical portrait
TARGET RESOLUTION: largest portrait size available
BACKGROUND TYPE: full environment, door openings filled pure green #00FF00

IMAGE GENERATION PROMPT:
```
Photorealistic cinematic photograph of an enormous, calm, surreal space: a vast flat mirror-like floor of shallow still water extending to the horizon under a deep midnight-blue and muted teal sky with soft moonlight and thin mist, vertical portrait format. Five tall, simple, freestanding doorways float or stand at different distances and heights in this space: one large and close on the lower left, one medium on the right, one in the centre further away, one small and very far away near the horizon, and one floating high up in the upper part of the sky, slightly tilted. Each doorway is a plain, elegant frame of weathered pale stone with clean straight edges and no door. The entire inside of EVERY doorway opening is filled with one flat, solid, pure chroma-key green colour (#00FF00) with sharp edges, no gradient, no texture, no light. The doorways cast long soft reflections on the water. Gentle atmospheric perspective makes distant doorways hazier. Mood: vast, silent, mysterious, beautiful, believable. Shot on a full-frame camera, 28mm lens, f/8, natural film grain, controlled highlights. The pure green colour must appear ONLY inside the five doorway openings, nowhere else; the reflections of the openings in the water should be dark, not green. No people, no text, no watermark, no border, no neon, no fantasy castles, no CGI or video-game look, no oversaturation.
```

ANIMATION PLAN:
- The five green openings are keyed into separate masks; each gets a different world: A008 (salt-flat lake), A013 (metropolis),
  A014 (mountains), Mixkit 3299 (real foggy coastal city, moving footage) and A016 (dream bedroom).
- Each world moves with its own deeper parallax so the doorways feel like real windows; portal edges get a soft light spill onto the frame and water.
- Camera: slow forward dolly with subtle roll; on "windows into alternate realities" it flies through the coastal-city doorway and out through the metropolis doorway.
- On "There's no scientific evidence for it" the camera pulls back, the doorway lights dim slightly and the label
  "SPECULATIVE IDEA — NOT SCIENTIFICALLY PROVEN" appears.
DEPENDENCIES: A008, A013, A014, A016, Mixkit 3299
PRIORITY: Essential

---

## A013: Calm futuristic metropolis

ASSET ID: A013
FILENAME: A013_future_metropolis.png
SCENE: Shot 06 (inside a doorway, then flown through)
TIMESTAMP: 00:15–00:19
PURPOSE: One of the alternate realities.
ASPECT RATIO: vertical portrait
TARGET RESOLUTION: largest portrait size available
BACKGROUND TYPE: full environment

IMAGE GENERATION PROMPT:
```
Photorealistic cinematic photograph of a calm, elegant futuristic metropolis at golden hour, vertical portrait format, seen from a high terrace looking along a wide canal toward the city centre, vanishing point in the centre of the image. Tall slender towers of white stone, glass and living green gardens, curved bridges at several heights, quiet electric trams, trees along the canal, soft warm amber sunlight and long shadows, a pale teal sky with a few soft clouds. Realistic architecture that feels 50 years in the future but believable, clean and peaceful, not cyberpunk. Shot on a full-frame camera, 28mm lens, f/8, deep focus, natural film grain, gentle haze, controlled highlights, natural colours. No neon, no flying cars, no spaceships, no holograms, no readable text, no logos, no billboards, no people in focus, no watermark, no border, no CGI or video-game look, no oversaturation.
```

ANIMATION PLAN: world inside one A011 doorway with its own parallax; the camera flies out through it (scale and depth layers) before returning to the void.
DEPENDENCIES: A011
PRIORITY: Essential

---

## A014: Unfamiliar mountain world

ASSET ID: A014
FILENAME: A014_mountain_world.png
SCENE: Shot 06 (inside a doorway)
TIMESTAMP: 00:15–00:19
PURPOSE: One of the alternate realities.
ASPECT RATIO: vertical portrait
TARGET RESOLUTION: largest portrait size available
BACKGROUND TYPE: full environment

IMAGE GENERATION PROMPT:
```
Photorealistic cinematic landscape photograph of an unfamiliar mountain world, vertical portrait format: impossibly tall, narrow granite peaks rising out of a sea of clouds, a thin waterfall falling from one peak straight down into the clouds, a small warm-lit wooden cabin on a ledge far away, the sky a deep blue twilight with the faint band of the Milky Way and a soft amber glow along the horizon. Very large scale, quiet and majestic, completely believable. Shot on a full-frame camera, 35mm lens, f/8, deep focus, natural film grain, atmospheric perspective, natural muted colours with deep blue, teal and a touch of amber. No people, no text, no watermark, no border, no fantasy castles, no dragons, no neon, no oversaturation, no CGI or video-game look.
```

ANIMATION PLAN: world inside one A011 doorway; cloud sea animated slowly in code; deeper parallax than the door frame.
DEPENDENCIES: A011
PRIORITY: Essential

---

## A016: Dream version of the real bedroom

ASSET ID: A016
FILENAME: A016_bedroom_dream_version.png
SCENE: Shot 06 (inside a doorway), Shot 07 (reality split)
TIMESTAMP: 00:17–00:24.6
PURPOSE: The same room as the real footage, but as an extraordinary dream life. Must line up with the real footage for the split.
ASPECT RATIO: landscape 3:2 (same framing as the reference frame)
TARGET RESOLUTION: largest landscape size available (1536 × 1024)
BACKGROUND TYPE: full environment
REFERENCE TO UPLOAD WITH THE PROMPT: `assets/generated/references/REF_A016_bedroom_from_footage.jpg`

IMAGE GENERATION PROMPT:
```
Edit the uploaded photograph. Keep EXACTLY the same camera position, framing, perspective, room layout, bed, headboard, pillows, bedside tables, lamps, picture frame and window positions so the new image lines up perfectly with the original when placed on top of it. Transform it into a breathtaking dream version of the same room: the large window on the right now looks out onto the same impossible city with an upside-down city hanging in the sky, glowing with warm amber windows at blue hour; the picture on the wall shows a deep starry sky that seems to continue beyond its frame; the ceiling and the upper wall dissolve into soft clouds and drifting mist with moonlight coming through; small soft points of light float in the air like slow fireflies; the bed sheets glow faintly in moonlight; colours shift to deep midnight blue, muted teal and warm amber with soft pastel highlights. It must still look like a real photograph of the same room, photorealistic, natural film grain, controlled highlights. No people, no text, no watermark, no border, no neon, no cartoon or illustration look, no oversaturation.
```

ANIMATION PLAN:
- Aligned to the real Mixkit 3111 footage frame (feature matching + homography).
- Shot 07: a split runs diagonally through the room as an organic line of light; one side is the real moving footage (ordinary life),
  the other the dream version; the camera arcs and the line sweeps across. On "true" the floating lights and dust freeze while the camera keeps moving (time freeze).
- Shot 06: shown inside one floating doorway.
DEPENDENCIES: Mixkit 3111
PRIORITY: Essential

---

## A017: Two doors (the final choice)

ASSET ID: A017
FILENAME: A017_two_doors.png
SCENE: Shot 08
TIMESTAMP: 00:24.65–00:30.0
PURPOSE: The viewer chooses: ordinary life or the dream world. The dream door leads back into the loop.
ASPECT RATIO: vertical portrait
TARGET RESOLUTION: largest portrait size available
BACKGROUND TYPE: full environment, both door openings filled pure green #00FF00

IMAGE GENERATION PROMPT:
```
Photorealistic cinematic photograph of two doorways standing side by side in a vast, dark, misty space with a calm reflective floor, vertical portrait format, camera at eye level and centred between them. The LEFT doorway is an ordinary, plain, modern white-painted interior door frame, slightly smaller and lit by cool neutral light. The RIGHT doorway is a taller, elegant arch of pale weathered stone, softly lit with warm amber light at its edges, a few small points of light drifting near it. Both doorways have NO doors: the entire inside of each opening is filled with one flat, solid, pure chroma-key green colour (#00FF00) with sharp edges, no gradient, no texture, no light. The two doorways are about one door-width apart, together they occupy the central 70% of the image width, with their bottoms at about 70% of the image height. The upper part of the image is deep midnight blue haze, the floor reflects both doorways softly (the reflections of the openings are dark, not green). Mood: quiet, intimate, a moment of decision. Shot on a full-frame cinema camera, 35mm lens, f/4, natural film grain, gentle volumetric mist, controlled highlights. The pure green colour must appear ONLY inside the two openings. No people, no text, no signs, no watermark, no border, no neon, no CGI look, no oversaturation.
```

ANIMATION PLAN:
- Left opening: the real ordinary bedroom (Mixkit 3111 footage, neutral grade). Right opening: the dream city (A001), alive with drifting clouds.
- Light from each opening spills onto the floor and frame (procedural); slow push-in, focus shifting from the left door to the right.
- "WHICH LIFE WOULD YOU CHOOSE?" appears as integrated typography that sits on the misty floor between the doors.
- From 27.5 s the camera pushes into the dream doorway; its bright edge becomes the eye's catchlight; the camera pulls back out of the
  pupil (A002) and the eye closes (Mixkit 4257, reversed), landing on the closed-eye first frame: a seamless loop.
DEPENDENCIES: A001, A002, Mixkit 3111, Mixkit 4257
PRIORITY: Essential

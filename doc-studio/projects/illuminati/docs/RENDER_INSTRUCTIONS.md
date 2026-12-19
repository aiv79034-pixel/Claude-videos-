# Render instructions — The Illuminati

Requirements: Python 3 with numpy, opencv, pycairo, shapely, pyshp, scipy; FFmpeg; fonts from `doc-studio/assets/fonts`
installed in `~/.fonts` (`fc-cache -f`); EOX tiles download automatically on first map render (CC BY 4.0, cached,
git-ignored); depth map `cinematic-storytelling/cache/depth/IL_A02_forest_meeting.depth.png`
(regenerate with `src/tools/depth.py <image> --model base` in the ML venv). Textures (Poly Haven / ambientCG, CC0) are
git-ignored: re-download `black_walnut_veneer_02`, `dark_wooden_planks` (4K diffuse) and `Paper005` (4K) into
`assets/textures/`.

```bash
cd doc-studio/projects/illuminati/build
# QC stills (half resolution, identical framing)
PREVIEW=0.5 STILLS=/tmp/stills python3 film.py stills 1.5 12.2 45.5
# sound: score + SFX + stems + master (-14 LUFS, TP -1.5), cue sheet -> docs/SOUND_DESIGN_CUE_SHEET.csv
python3 sound.py
# picture (4 workers, ~25 min on 4 CPUs); a time range can be given: film.py render out.mp4 30 45
python3 film.py render ../renders/video.mp4
# mux + preview
ffmpeg -i ../renders/video.mp4 -i ../audio/illuminati_mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart ../final/ILLUMINATI_9x16_1080p.mp4
ffmpeg -i ../final/ILLUMINATI_9x16_1080p.mp4 -vf scale=540:960 -c:v libx264 -crf 26 -c:a aac -b:a 128k ../final/ILLUMINATI_preview_540p.mp4
```

Timeline edits: all picture events are in `film.py` (SEG = shot starts, TR = transitions) and are placed on the
narration's word timestamps (`narration/narration_words.json`); move the matching cue in `sound.py` when changing one.
Credit line for the description: *Satellite imagery: Sentinel-2 cloudless 2016 by EOX IT Services GmbH (contains
modified Copernicus Sentinel data 2016), CC BY 4.0. Archival images: public domain via Wikimedia Commons.*

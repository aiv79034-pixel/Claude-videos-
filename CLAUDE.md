# Geography Shorts studio: read this first

The active production system is **`geostudio/`** (built from scratch on 2026-12-08 from the director's 7
reference Shorts). The older `engine/`, `videos/`, `STYLE.md`, `PROMPTS.md` at the repo root belong to a retired
pipeline: do not use them for new videos.

When the director gives a topic, script or voice-over, produce the video with geostudio **without asking them to
re-explain the style**:

1. Read `geostudio/VISUAL_STYLE_GUIDE.md`, `CAMERA_SYSTEM.md`, `SOUND_DESIGN_GUIDE.md`, `CHARACTER_SYSTEM.md`,
   `QUALITY_CHECKLIST.md` (numbers there are measured on the references; see `REFERENCE_ANALYSIS.md`).
2. Fact-check the script (areas, names). Report any correction to the director; keep their wording otherwise.
3. Setup in a fresh container (data is gitignored):
   - `pip install opencv-python-headless scipy librosa soundfile pyloudnorm shapely skia-python fonttools cairosvg faster-whisper`
     (+ `apt-get install -y libegl1` for skia)
   - `cd geostudio && python3 tools/fetch_data.py borders && python3 tools/fetch_data.py base && python3 tools/fetch_data.py region europe -15 33 45 72 6`
   - flags: `npm pack country-flag-icons` -> copy `package/3x2/*.svg` to `geostudio/data/flags_svg/`
   - fonts: Google Fonts Roboto, Fredoka, Playfair Display into `geostudio/data/fonts/` + static instances (see git history)
   - music: `curl -o geostudio/data/music/mk_514.mp3 https://assets.mixkit.co/music/514/514.mp3`
   - voice: `python3 -m venv /home/user/ttsenv && /home/user/ttsenv/bin/pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu && /home/user/ttsenv/bin/pip install chatterbox-tts "setuptools<81" faster-whisper librosa praat-parselmouth`
4. New project: `geostudio/projects/<name>/script.txt` (one sentence/clause per line, numbers as words) ->
   `/home/user/ttsenv/bin/python geostudio/voice/narrate.py projects/<name>/script.txt projects/<name>/lines`
   -> `python3 -m engine.narration projects/<name>` (voice.wav + words.json) -> write `scene.py` (copy
   `projects/languages/scene.py`; key every event to a word with `at()`) -> stills -> preview render -> QC -> final.
5. Narrator voice = the director's cloned voice (`geostudio/voice/`), pace matched to the references (approved).
   Only the narrator speaks unless dialogue is requested; flag characters "speak" with silent text labels.
6. Anything that cannot be made at reference quality (dolls, scene backgrounds, props) -> add a prompt to
   `geostudio/REQUIRED_IMAGE_PROMPTS.md` for the director to generate in ChatGPT. Dolls come without mouth and
   arms; the engine animates mouth, arms and hands.
7. Never change the art direction without the director's approval. Never invent QC scores.
8. Delivery: 1080x1920, 30 fps, H.264 + AAC, file size well under 100 MB (send a ~40-80 MB encode; the Claude
   app fails to download ~125 MB files). The repo is PUBLIC: never push rendered videos or private material.
9. With EVERY delivered video, also give the director an SEO package (in chat, and saved as
   `geostudio/projects/<name>/SEO.md`): 3-4 title options + a recommended one (<= 70 chars, hook first, 1 emoji),
   YouTube description (hook, 2-3 line summary, verified facts used, question for comments, credits:
   NASA imagery + music, hashtags), comma-separated tags, a pinned-comment line, and the best thumbnail frame
   time. Facts in the SEO must match the (corrected) narration.

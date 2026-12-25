# HANDOFF — editorial video style (read this first in a new chat)

All work lives on branch **`claude/inspiring-goldberg-pxjz5i`** (check it out first: `git fetch origin claude/inspiring-goldberg-pxjz5i && git checkout claude/inspiring-goldberg-pxjz5i`).

## The approved house style ("Digital War" style)
Reference: the user's red-on-white kinetic-typography video. Proven example: `digitalwar/` (final video was approved).
- **Format:** 16:9, 1920x1080, 30 fps, H.264 + AAC, MP4.
- **Look:** off-white page `#FCF8FC`, everything red `#F0000C`. Nothing else (the user tried black/white+gold and white+red-on-black, then chose this original white-and-red look).
- **Small words:** Inter Display Medium Italic, ~60 px, pop in one by one exactly when spoken, spaced wide.
- **Key words:** Fraunces Black with SOFT=100 (`digitalwar/assets/fonts/Fraunces-Black-Soft.ttf`), tracking -0.045 em, ~200 px (numbers up to ~430 px). They arrive pale pink and turn red in ~0.3 s. Swaps in the same slot for lists/questions (e.g. "who did it?" -> "why did they do it?" -> "who benefits").
- **Image cards:** rows of three portrait cards (460x600) of REAL footage/photos, fading up from white above the text; small grey mono source line + photo credit under the cards.
- **Extras:** an icon pop like the reference's PDF icon (we used a red "CVE" file badge), a red motion-blur smear at section changes, a short end card.
- **Audio:** NO background music. Narration + sound effects only, like the reference: short bright swoosh when each big word lands (Mixkit 175 / 3115 alternating), light pop for numbers and swaps (3005), explainer pop for icons (2357), soft air whoosh when cards arrive (1489), fast whoosh on the red smear (1490). Master -14 LUFS, true peak under -1 dBTP measured on the AAC.
- **Always show stills (a storyboard contact sheet) BEFORE rendering the video** and wait for the user's OK.

## Pipeline (code in `digitalwar/src/`)
- `dw2.py` — the renderer for this style. Chunks are defined in the `CH` list (pre small words / big words / post small words / card group / smear / badge / huge); timings come from `audio/words.json`. Card sets in `CARDS`, credits in `CREDIT`, sources in `SOURCE`.
- `sfx_editorial.py <module>` — builds the SFX-only mix + master from the module's timeline automatically.
- Commands (from `digitalwar/src`):
  ```
  python3 dw2.py chunks                      # check chunk timings
  python3 dw2.py prep                        # cache card footage
  python3 dw2.py stills 2.1,6.6,...          # storyboard stills -> ../out/stills2
  python3 dw2.py render 0 690 & ... 690 1380 & ... 1380 2070   # 3 parallel processes -> ../out/frames2
  python3 sfx_editorial.py dw2               # -> ../out/dw2_master.wav
  ffmpeg -framerate 30 -i ../out/frames2/f%04d.png -i ../out/dw2_master.wav -map 0:v -map 1:a -c:v libx264 -crf 16 -pix_fmt yuv420p -c:a aac -b:a 320k out.mp4
  ```
- For a NEW script: copy `dw2.py` to a new module (e.g. `video2.py`), change `ROOT`/paths, rewrite `CH`, `CARDS`, `CREDIT`, `SOURCE`, `DUR`; keep everything else.
- Word timings: transcribe the narration with faster-whisper (`small.en`, `word_timestamps=True`) into `audio/words.json` as `[{"w","s","e"}]`.
- Needs: python3 with numpy, pillow, opencv; ffmpeg; faster-whisper (pip) for timings. Fonts Inter Display + JetBrains Mono are system fonts here; Fraunces is in the repo.

## Narration
- Best: the user's own recording (used directly, EQ + compression only). Last time the user sent the full narration as an MP3.
- Alternative: Chatterbox voice clone from the user's narration recording (`digitalwar/voice/narration_original.mp3`), which the user sent for exactly this purpose. Never clone anyone else's voice. Do not use the earlier "Lewis"/Kokoro voices (user found them robotic) or the old voicekit voice (too childlike).

## Assets and rules
- Free legitimate sources only; check every licence and log it in `docs/ASSETS_AND_LICENCES.md`. Mixkit video: only items whose page says `license: #videoFree`. Wikimedia photos via `https://commons.wikimedia.org/wiki/Special:FilePath/<file>?width=1600` (API is rate-limited from here); credit CC BY / CC BY-SA on screen. Pexels/Unsplash/Pixabay/Openverse are blocked from this environment.
- Facts: verify every claim with web search before putting it on screen; cite sources in small text; never fabricate screenshots/documents; label recreations.
- English narration only. Reply to the user in simple language (they write Hindi/Hinglish).
- Commit + push to the branch after each step; draft PR #4 already exists.

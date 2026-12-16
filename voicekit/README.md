# voicekit — my cloned narrator voice (Chatterbox, MIT)

`narrator_ref.wav` = 14 s of my own narration. `narrator.json` = calibrated settings
(exaggeration 0.7, cfg 0.5, temperature 0.8, tempo 1.19 = my real speaking pace).

## Use it in any new chat / machine (one command)
```bash
git clone --depth 1 --filter=blob:none --sparse -b claude/geography-animation-engine-4tq452 \
  https://github.com/aiv79034-pixel/Claude-videos-.git myvoice && cd myvoice && \
  git sparse-checkout set voicekit && bash voicekit/setup.sh
```
Then:
```bash
voiceenv/bin/python voicekit/say.py --text "Imagine that every country on Earth..." -o narration.wav
voiceenv/bin/python voicekit/say.py --file script.txt -o narration.wav   # one line per sentence
```
Notes: first run downloads the Chatterbox model (~2-3 GB) from Hugging Face. CPU works (~1-2 s of audio per
10-20 s). Only use this voice for my own narration.

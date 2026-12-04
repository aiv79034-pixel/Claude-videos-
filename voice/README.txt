NARRATOR VOICE KIT  (Chatterbox TTS, "Ethan" English male)
- ref_ethan.wav  : voice reference (5.7 s). Source: https://storage.googleapis.com/chatterbox-demo-samples/prompts/Ethan.wav
- sample_voice.wav : example output
- chatterbox_voice.py : generator (settings: exaggeration 0.5, cfg_weight 0.3, temperature 0.75, seed 1000+line)
Install:  python3 -m venv ttsenv && ttsenv/bin/pip install chatterbox-tts "setuptools<81"
Run:      ttsenv/bin/python chatterbox_voice.py script.txt lines/
Tip: write numbers as words ("nineteen forty"), one sentence per line. Check lines with Whisper; regenerate any garbled line with another seed.
Note: the reference clip has no published license; for full safety replace ref_ethan.wav with your own 10-s recording.

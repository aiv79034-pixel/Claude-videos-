# Narrator voice with Chatterbox
The recording itself is not stored here (it belongs to the channel owner).
- Approved (2026-12-27): `gen3.py full`, sample `n_b_70_30_1`: original Chatterbox model, reference = 24.6 to 37.4 s of the recording, exaggeration 0.7, cfg 0.3, temperature 0.8, seed 1; then a light tone match (`finish.py`, limit 4 dB). No time stretching: a stretched version sounded robotic.
- `judge.py`: likeness to the speaker, pitch, pitch movement, loudness movement and text check against the recording. Make several takes per line and keep the one closest to the recording.
- 2026-12-28: `say_qwen.py`: Qwen3-TTS 1.7B Base (Apache 2.0), cloned from 31.6 to 51.55 s of the same recording with its text, whole paragraphs at a time. Closer to the recording than the Chatterbox takes in `judge.py` (0.980 against 0.964) and every word right. Waiting for the owner's approval.

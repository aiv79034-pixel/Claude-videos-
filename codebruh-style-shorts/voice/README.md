# Narrator voice with Chatterbox
The recording itself is not stored here (it belongs to the channel owner).
- Approved (2026-12-27): `gen3.py full`, sample `n_b_70_30_1`: original Chatterbox model, reference = 24.6 to 37.4 s of the recording, exaggeration 0.7, cfg 0.3, temperature 0.8, seed 1; then a light tone match (`finish.py`, limit 4 dB). No time stretching: a stretched version sounded robotic.
- `judge.py`: likeness to the speaker, pitch, pitch movement, loudness movement and text check against the recording. Make several takes per line and keep the one closest to the recording.

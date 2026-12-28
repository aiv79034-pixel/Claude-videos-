# UCL narrator voice with Chatterbox (2026-12-28, waiting for the user's choice)
The recording stays out of this public repo (`projects/uclmap/audio/voice_src.wav`, local; upload `Ucl.mp3`).
Order: `refs.py` (cuts 11-14 s references at sentence ends) -> `gen.py ref,exaggeration,cfg,seed,text` -> `j2.py *.wav` (likeness, pitch, words) -> `pack.py` (light tone match, 4 dB, no stretching).
Run with `/home/user/cbenv/bin/python`, two processes with 2 threads each, about 70-90 s per line.
Results: the recording against itself 0.973 / 0.970. Best: reference `a` (9.28-22.18 s), exaggeration 0.5, cfg 0.5: 0.968 / 0.952 (sample A).
Closest melody: reference `d` (63.16-76.38 s), 0.7 / 0.3, seed 2: 0.955 / 0.944 (sample B). For a script: 3 takes per line, keep the best.

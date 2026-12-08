# Quality checklist (run before every delivery: `python3 tools/qc.py <video> [project_dir]`)

Automatic (tools/qc.py, measured; the report is stored next to the video):
- [ ] loudness -14.6 +/- 0.5 LUFS, true peak <= -1.0 dBTP
- [ ] voice-to-bed ratio in speech gaps 6-10 dB below speech
- [ ] narration pace 2.4-2.8 words/s overall
- [ ] map colour medians within 10 RGB levels of the reference (water (39,123,147), land (95,104,57))
- [ ] background gradient corners within 10 levels of (0,67,52) top / (0,28,56) bottom on globe shots
- [ ] camera: share of moving frames 0.4-0.7, longest static hold < 4 s, hard cuts only into character scenes
- [ ] caption position 78-82 % height, size 4.3-4.9 % width
- [ ] no black frames, no frozen frames, resolution/fps correct

Visual review (side-by-side contact sheets vs reference frames, `qc/compare_*.jpg`):
- [ ] globe looks photoreal (no plastic look), rim thin and cyan
- [ ] territories semi-transparent, relief visible, borders thin white
- [ ] every named place gets a visual action within +/- 0.3 s of the word
- [ ] flag characters readable, emotions match the line
- [ ] transitions are continuous flights; dives have radial blur
- [ ] SFX land on visual events; nothing random
- [ ] facts in the script verified (areas, names); corrections reported to the director
Scores are only given where a measurement or a side-by-side comparison exists; never invented.

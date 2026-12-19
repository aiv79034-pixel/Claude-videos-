# Reference audio: exact-source search (2026-12-19)

The user asked for exactly the same SFX and music as the references, from a professional library (Mixkit), and nothing
generated. This file records the search for exact sources.

## Method (scripts in `audio_tools/`)
1. **Separate the audio.** Demucs htdemucs split the first 60 s of C6, C7, C9 and C2 into stems. Everything except
   the vocals was summed into a "no voice" stem.
2. **SFX search.**
   - Fingerprinted all 3,400 Mixkit SFX IDs. These are the previews Mixkit serves for download: log-mel, 64 bands,
     hop 11.6 ms.
   - Candidate positions were found by normalised cross-correlation (NCC) on the log-mel.
   - Each candidate was then checked by sample-level waveform NCC. This is phase-coherent, so only the same
     recording scores high.
3. **Music search.**
   - Fingerprinted all 1,341 Mixkit music tracks (IDs 1–1499). Features were log-mel with the spectral tilt and
     per-frame loudness removed.
   - 14 reference chunks of 8 s each were matched against every track. A real match gives many chunks at a
     consistent track offset.

## Positive controls
- **SFX:** Mixkit #2763 mixed into the C6 stem at −18 dB → waveform NCC **0.956**, found at the exact offset.
- **Music:** Mixkit #615 mixed at −14 dB under the C6 stem → **10 of 14 chunks** at a consistent offset of 30.0 s.

## Results
- **C6 SFX:** best waveform NCC is 0.57. The distribution has median 0.07, p95 0.22 and p99 0.32, so there is no
  outlier. **Not Mixkit.**
- **Music, C6/C7/C9/C2:** at most 1 consistent chunk; a control match gives 10. **Not Mixkit.**
- **SFX for C7, C9, C2:** see the result files in the scratch run. Same conclusion unless updated here.

## Reference mix (integrated loudness of the demucs stems, first 60 s, LUFS)

| ref | vocals | drums | bass | other | mix |
|---|---|---|---|---|---|
| C6 | −17.7 | −32.0 | −16.8 | −46.5 | −17.1 |
| C7 | −14.6 | −30.1 | −41.5 | −38.8 | −14.5 |
| C9 | −15.2 | −19.6 | −40.0 | −33.1 | −14.9 |
| C2 | −14.9 | −30.4 | −41.7 | −29.7 | −14.6 |

So the music/SFX bed sits roughly 15–25 dB under the voice. C6's bed is a loud sub-bass drone (bass stem −16.8).
The master is about −14.5 LUFS.

Do not cut audio out of the reference videos; it belongs to their creators. The exact tracks can be used only if
their source is known and licensed, for example from the music credits in the YouTube description.

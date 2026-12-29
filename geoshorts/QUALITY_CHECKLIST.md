# QUALITY_CHECKLIST.md

Run after every render: `python3 tools/qc.py build/<p>/<p>_WxH.mp4 projects/<p> --pairs "t:R1:tref,..."`
→ `build/<p>/qc/QC_REPORT.md` + `qc/compare.jpg` (ours vs equivalent reference frames).

## Auto-measured (score = 100·(1 − err/tol), probes identical to the reference analysis)
| Category | Probe | Reference value | Tolerance |
|---|---|---|---|
| Map colour grade | mean ocean / vegetation RGB on map frames | 31/108/132 · 98/105/58 | 30 levels |
| Globe appearance | halo-disc radius/width, centre y, backdrop top/bottom colour | 0.552 w · 0.503 h · [0,66,51] · [0,29,57] | 25 |
| Typography | caption text band y, centre x (480×854 space) | 677–695 · 240 | 20 px |
| Camera rhythm | % time moving, moves / 10 s, median move | 24–42 % · 2.6–6.1 · 0.43–1.03 s | 1.5 range widths |
| Audio master | LUFS, true peak, LRA, side/mid | −14.6 · −0.5…−1 · 1.8–3.9 · −23…−25 dB | 40 pts |
| Caption sync | mean caption start − word start | < 50 ms | 250 ms |

## Visual / aural review (judged on compare.jpg and by watching; write the verdict, no invented numbers)
- [ ] Map realism: satellite detail sharp at every zoom (no texel blow-up, no LOD pop), fills keep terrain.
- [ ] Globe: rim, halo, limb shading, no plastic look; overlays stay glued during rotation.
- [ ] Camera: no stops > 1 sentence on maps, every move motivated, dives blurred, no jerks at key joins.
- [ ] Flags: correct designs and 3:2 shape, readable faces at size, expressions match the line.
- [ ] Characters: only user-supplied painted art; consistent scale, contact shadows.
- [ ] Transitions: no plain cuts between places; zoom-throughs hide the swap.
- [ ] Text: captions never cover the subject; counter only for running numbers; no typos.
- [ ] Sync: visuals land on the spoken word (±3 frames); SFX on events; no SFX on stressed words.
- [ ] Music: bed audible in gaps, never masks the voice; fades clean; no abrupt changes.
- [ ] Technical: 30 fps, exact resolution, no black frames/bars, no glitches, H.264 High + AAC.
Fail any → fix the cause → re-render → re-run QC. Deliver only when all pass.

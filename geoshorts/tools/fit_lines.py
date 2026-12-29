"""Place every narrator line at fixed times (voice.json "fit_times": [[t0, t1], ...]) — pitch-preserving time-stretch
of each raw line to its slot. Used to match a reference's timing 1:1 (side-by-side QC).
usage: python3 tools/fit_lines.py projects/<p>   (after narrate.py --post-only has written script_clean.txt)"""
import sys, os, json, subprocess, tempfile, numpy as np, soundfile as sf
P = sys.argv[1]; cfg = json.load(open(os.path.join(P, 'voice.json'))); slots = cfg['fit_times']
txt = [l.strip() for l in open(os.path.join(P, 'audio', 'script_clean.txt')) if l.strip()]
SR = 24000; total = slots[-1][1] + 0.6; out = np.zeros(int(total * SR), np.float32); spans = []
for i, (t0, t1) in enumerate(slots):
    src = os.path.join(P, 'audio', 'lines_raw', f'line_{i:02d}.wav')
    with tempfile.TemporaryDirectory() as td:
        a = os.path.join(td, 'a.wav')
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', src, '-af', 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse', '-ar', str(SR), '-ac', '1', a])
        d = sf.info(a).duration; f = min(1.35, max(0.75, d / (t1 - t0)))
        b = os.path.join(td, 'b.wav'); subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', a, '-af', f'atempo={f:.4f}', b])
        y, _ = sf.read(b, dtype='float32'); y = y / max(np.abs(y).max(), 1e-6) * 0.9
    s = int(t0 * SR); out[s:s + len(y)] += y[:len(out) - s]
    spans.append({'line': i, 'speaker': 'Narrator', 'text': txt[i], 't0': round(t0, 3), 't1': round(t0 + len(y) / SR, 3)})
    print(f'[{i}] raw {d:.2f}s -> slot {t1 - t0:.2f}s  tempo x{f:.2f}')
sf.write(os.path.join(P, 'audio', 'voice_raw.wav'), out, SR)
json.dump(spans, open(os.path.join(P, 'audio', 'lines.json'), 'w'), indent=1)

"""QC for a finished video. python qc.py <video.mp4> <script_master.json> <out_dir> [t1 t2 ...]
- contact sheet of frames (every transition you pass, else every 4 s), loudness (EBU R128), black-frame detection,
  Whisper word recovery of the narration (target 100 %)."""
import sys, os, json, re, subprocess, difflib, numpy as np, cv2
vid, script, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", vid], capture_output=True, text=True).stdout)
ts = [float(x) for x in sys.argv[4:]] or list(np.arange(1, dur, 4))
ims = []
for t in ts:
    p = os.path.join(out, f"t{t:06.2f}.jpg"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", vid, "-frames:v", "1", "-vf", "scale=480:-2", p])
    im = cv2.imread(p); cv2.putText(im, f"{t:.1f}", (6, 22), 0, 0.7, (0, 255, 255), 2); ims.append(im)
ims += [np.zeros_like(ims[0])] * ((4 - len(ims) % 4) % 4)
cv2.imwrite(os.path.join(out, "contact_sheet.jpg"), np.vstack([np.hstack(ims[i:i + 4]) for i in range(0, len(ims), 4)]))
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", vid, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
print([l.strip() for l in r[r.rindex("Summary:"):].splitlines() if l.strip().startswith(("I:", "Peak:", "LRA:"))])
b = subprocess.run(["ffmpeg", "-i", vid, "-vf", "blackdetect=d=0.3:pix_th=0.06", "-an", "-f", "null", "-"], capture_output=True, text=True).stderr
print("black:", re.findall(r"black_start:[0-9.]+ black_end:[0-9.]+", b))
from faster_whisper import WhisperModel
a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", vid, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
hyp = " ".join(s.text for s in WhisperModel("small.en", device="cpu", compute_type="int8").transcribe(a, beam_size=5)[0])
ref = " ".join(l.get("caption", l["text"]) for l in json.load(open(script))["lines"])
norm = lambda s: re.sub(r"[^a-z0-9 ]", " ", s.lower()).split()
R, Hh = norm(ref), norm(hyp); sm = difflib.SequenceMatcher(None, R, Hh); m = sum(x.size for x in sm.get_matching_blocks())
print(f"whisper recovered {m}/{len(R)}"); [print(op, R[a_:b_], Hh[c:d]) for op, a_, b_, c, d in sm.get_opcodes() if op != "equal"]

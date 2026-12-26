"""Assemble chosen takes into a fixed-length narration stem + timeline.
Usage (from project root): python3 src/audio/assemble_narration.py voiceover/script/narration_plan.json voiceover/narration
Outputs <out>.wav (48 kHz stereo, cleaned, -16 LUFS, TP < -1.5 dBTP), <out>_raw.wav and <out>_lines.json.
Processing: high-pass 70 Hz, gentle presence EQ, light de-ess, 2.5:1 compression, loudnorm (two-pass)."""
import sys, json, subprocess, numpy as np
plan = json.load(open(sys.argv[1])); out = sys.argv[2]; SR = plan["sr"]; pad = plan["pad"]
TEMPO = plan.get("tempo", 1.0)  # optional pitch-preserving tempo (keep within 1.00-1.07 so it stays natural)


def load(f):
    af = ["-af", f"atempo={TEMPO}"] if abs(TEMPO - 1.0) > 1e-3 else []
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, *af, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                                        capture_output=True, check=True).stdout, np.float32).copy()
def trim(a, thr_db=-42):
    env = np.convolve(np.abs(a), np.ones(SR // 100) / (SR // 100), "same")
    idx = np.where(env > 10 ** (thr_db / 20))[0]
    s, e = max(0, idx[0] - int(pad * SR)), min(len(a), idx[-1] + int(pad * SR))
    seg = a[s:e].copy(); f = int(0.01 * SR)
    seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
    return seg
buf = np.zeros(int(plan["total"] * SR), np.float32); t = 0.0; lines = []
for ln in plan["lines"]:
    seg = trim(load(ln["take"])); t += ln["gap_before"]; i = int(round(t * SR))
    if i + len(seg) > len(buf): sys.exit(f"overflow at {ln['id']}: narration longer than {plan['total']} s")
    buf[i:i + len(seg)] += seg; lines.append(dict(id=ln["id"], start=round(t, 3), end=round(t + len(seg) / SR, 3)))
    t += len(seg) / SR
raw = out + "_raw.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", raw], input=buf.tobytes(), check=True)
chain = "highpass=f=70,equalizer=f=250:t=q:w=1:g=-1.5,equalizer=f=3500:t=q:w=1.2:g=2,deesser=i=0.25,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2"
m = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", chain + ",loudnorm=I=-16:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"],
                   capture_output=True, text=True).stderr
j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
ln2 = (f"loudnorm=I=-16:TP=-1.5:LRA=9:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
       f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", chain + "," + ln2 + ",aresample=48000", "-ac", "2", "-t", str(plan["total"]), out + ".wav"], check=True)
json.dump(dict(total=plan["total"], lines=lines), open(out + "_lines.json", "w"), indent=1)
for l in lines: print(l)
print("speech ends", lines[-1]["end"], "| tail", round(plan["total"] - lines[-1]["end"], 2), "s")

"""Sound-design mixer: narration + SFX cue sheet -> mastered 48 kHz stereo WAV.

Cue sheet (JSON list), each cue:
  {"sfx": "1143", "at": 0.03, "align": "peak"|"onset"|"start", "gain": -6, "reverse": false,
   "fade_in": 0.0, "fade_out": 0.3, "dur": null, "src_from": 0.0, "lowpass": null, "pan": 0.0, "event": "why it's there"}
'at' is the timeline second where the chosen point of the sound lands ('peak' = loudest moment, 'onset' = first
audible moment, 'start' = first sample after src_from). Reversed sounds are aligned on their reversed peak, so a
reversed impact swells INTO 'at'.
Bus: SFX are ducked under the voice (up to duck_db, 30 ms attack / 250 ms release), then voice + SFX are limited
and loudness-normalised (two-pass EBU R128) to target LUFS with a true-peak ceiling.
"""
import json, subprocess, sys, os, numpy as np

SR = 48000


def load(path, sr=SR):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def env(a, win):
    m = np.abs(a).mean(1) if a.ndim == 2 else np.abs(a)
    return np.convolve(m, np.ones(win) / win, "same")


def lowpass(a, fc):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(4, fc, "low", fs=SR, output="sos"), a, axis=0).astype(np.float32)


def place_cue(bus, cue, sfx_dir):
    a = load(os.path.join(sfx_dir, f"mixkit_sfx_{cue['sfx']}.mp3"))
    a = a[int(cue.get("src_from", 0) * SR):]
    if cue.get("dur"): a = a[:int(cue["dur"] * SR)]
    if cue.get("reverse"): a = a[::-1].copy()
    if cue.get("lowpass"): a = lowpass(a, cue["lowpass"])
    e = env(a, 480)
    align = cue.get("align", "peak")
    ref = int(np.argmax(e)) if align == "peak" else (int(np.argmax(e > e.max() * 0.1)) if align == "onset" else 0)
    g = 10 ** (cue.get("gain", 0) / 20)
    fi, fo = int(cue.get("fade_in", 0) * SR), int(cue.get("fade_out", 0.05) * SR)
    if fi: a[:fi] *= np.linspace(0, 1, fi)[:, None]
    if fo: a[-fo:] *= np.linspace(1, 0, fo)[:, None]
    pan = cue.get("pan", 0.0); a = a * np.float32([min(1, 1 - pan), min(1, 1 + pan)])
    start = int(cue["at"] * SR) - ref
    s0, s1 = max(0, start), min(len(bus), start + len(a))
    if s1 > s0: bus[s0:s1] += a[s0 - start:s1 - start] * g


def mix(voice_path, cues_path, sfx_dir, out_path, duration=30.0, duck_db=5.0, target_lufs=-14.0, tp=-1.5, sfx_gain_db=0.0):
    n = int(duration * SR)
    voice = load(voice_path)[:n]; voice = np.pad(voice, ((0, n - len(voice)), (0, 0)))
    sfx = np.zeros((n, 2), np.float32)
    cues = json.load(open(cues_path))
    for c in cues:
        layer = np.zeros_like(sfx); place_cue(layer, c, sfx_dir)
        if "until" in c:
            u = int(c["until"] * SR); f = int(c.get("until_fade", 0.2) * SR)
            layer[u:] = 0; layer[max(0, u - f):u] *= np.linspace(1, 0, min(f, u))[:, None]
        sfx += layer
    # duck SFX under the voice
    ve = env(voice, int(0.05 * SR)); act = np.clip(ve / (ve.max() * 0.08), 0, 1)
    att, rel = 1 - np.exp(-1 / (0.03 * SR)), 1 - np.exp(-1 / (0.25 * SR)); sm = np.zeros_like(act); s = 0.0
    for i in range(0, len(act), 48):  # 1 ms steps
        x = act[i]; s += (x - s) * (att if x > s else rel) * 48; sm[i:i + 48] = s
    duck = 10 ** (-duck_db * np.clip(sm, 0, 1) / 20)
    sfx *= duck[:, None] * 10 ** (sfx_gain_db / 20)
    full = voice + sfx
    tmp = out_path + ".pre.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", tmp], input=full.astype(np.float32).tobytes(), check=True)
    chain = "alimiter=limit=0.89:attack=3:release=60:level=false"
    m = subprocess.run(["ffmpeg", "-hide_banner", "-i", tmp, "-af", f"{chain},loudnorm=I={target_lufs}:TP={tp}:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
    ln = (f"loudnorm=I={target_lufs}:TP={tp}:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
          f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", f"{chain},{ln},aresample=48000", "-ar", "48000", "-c:a", "pcm_s24le", "-t", str(duration), out_path], check=True)
    os.remove(tmp)
    # stems for QC
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", out_path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    summ = r[r.rindex("Summary:"):]
    return summ


if __name__ == "__main__":
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    print(mix(os.path.join(root, sys.argv[1]), os.path.join(root, sys.argv[2]), os.path.join(root, "assets", "sfx", "original"),
              os.path.join(root, sys.argv[3])))

"""Generate a narration line-by-line with Chatterbox, N takes per line, Whisper-QC each take.
Usage: python make_narration.py <script.json> <refdir> <outdir> [takes]
Writes outdir/<id>_t<k>.wav and outdir/takes.json (per-take duration, transcript, word error count).
Best take per line = fewest word errors, then the take closest to the median duration (avoids rushed/dragged reads)."""
import sys, json, re, os, time, numpy as np, torch, torchaudio as ta
from chatterbox.tts import ChatterboxTTS
from faster_whisper import WhisperModel
torch.set_num_threads(os.cpu_count())
spec = json.load(open(sys.argv[1])); refdir, out = sys.argv[2], sys.argv[3]
takes = int(sys.argv[4]) if len(sys.argv) > 4 else 3
os.makedirs(out, exist_ok=True)
v = spec["voice"]; ref = os.path.join(refdir, v["ref"] + ".wav")
tts = ChatterboxTTS.from_pretrained(device="cpu"); asr = WhisperModel("small.en", device="cpu", compute_type="int8")
norm = lambda s: re.sub(r"[^a-z' ]", " ", s.lower().replace("’", "'")).split()
def errors(ref_words, hyp_words):  # word-level edit distance
    d = list(range(len(hyp_words) + 1))
    for i, r in enumerate(ref_words, 1):
        p, d[0] = d[0], i
        for j, h in enumerate(hyp_words, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (r != h))
    return d[-1]
report = {}
for ln in spec["lines"]:
    res = []
    for k in range(takes):
        torch.manual_seed(1000 + k)
        w = tts.generate(ln["text"], audio_prompt_path=ref, exaggeration=v["exaggeration"],
                         cfg_weight=v["cfg_weight"], temperature=v["temperature"])
        f = f"{out}/{ln['id']}_t{k}.wav"; ta.save(f, w, tts.sr)
        a16 = ta.functional.resample(w, tts.sr, 16000)[0].numpy()
        hyp = " ".join(s.text for s in asr.transcribe(a16, language="en", beam_size=5)[0]).strip()
        e = errors(norm(ln["text"].replace("...", " ")), norm(hyp))
        res.append(dict(file=f, dur=round(w.shape[-1] / tts.sr, 3), err=e, asr=hyp))
        print(ln["id"], k, res[-1]["dur"], "err", e, "|", hyp, flush=True)
    med = float(np.median([r["dur"] for r in res]))
    best = min(res, key=lambda r: (r["err"], abs(r["dur"] - med)))
    report[ln["id"]] = dict(text=ln["text"], takes=res, best=best["file"])
json.dump(report, open(f"{out}/takes.json", "w"), indent=1)

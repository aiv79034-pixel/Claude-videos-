"""Generate several Chatterbox takes per line (Ethan reference), check each with Whisper, keep the best.
usage: python tts_takes.py lines.txt out_dir [takes=3]"""
import sys, os, json, re, torch, torchaudio as ta
torch.set_num_threads(os.cpu_count() or 2)
from chatterbox.tts import ChatterboxTTS
from faster_whisper import WhisperModel
REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'voice', 'ref_ethan.wav')
src, out = sys.argv[1], sys.argv[2]; takes = int(sys.argv[3]) if len(sys.argv) > 3 else 3
os.makedirs(out, exist_ok=True)
lines = [l.strip() for l in open(src) if l.strip()]
m = ChatterboxTTS.from_pretrained(device='cpu')
m.prepare_conditionals(REF, exaggeration=0.55)
wm = WhisperModel('small.en', device='cpu', compute_type='int8')
norm = lambda s: re.sub(r'[^a-z ]', '', s.lower().replace('-', ' ')).split()
def wer(a, b):
    a, b = norm(a), norm(b); d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (x != y))
    return d[len(b)] / max(1, len(a))
rep = json.load(open(f'{out}/report.json')) if os.path.exists(f'{out}/report.json') else {}
for i, t in enumerate(lines):
    for k in range(takes):
        key = f'{i:03d}_{k}'
        if key in rep: continue
        if k >= 2 and any(rep.get(f'{i:03d}_{j}', {}).get('wer', 1) == 0 for j in range(k)): break
        torch.manual_seed(1000 + 37 * i + 101 * k)
        w = m.generate(t, exaggeration=0.55, cfg_weight=0.35, temperature=0.7)
        f = f'{out}/{key}.wav'; ta.save(f, w, m.sr)
        a16 = ta.functional.resample(w, m.sr, 16000)[0].numpy().astype('float32')
        segs, _ = wm.transcribe(a16, beam_size=5, word_timestamps=True, language='en')
        words = [dict(w=x.word.strip(), s=x.start, e=x.end) for s in segs for x in s.words]
        txt = ' '.join(x['w'] for x in words)
        rep[key] = dict(line=i, text=t, heard=txt, wer=round(wer(t, txt), 3), dur=round(w.shape[-1] / m.sr, 2), words=words)
        json.dump(rep, open(f'{out}/report.json', 'w'), indent=1)
        print(key, rep[key]['wer'], rep[key]['dur'], txt, flush=True)

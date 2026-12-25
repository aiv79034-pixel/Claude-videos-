"""Whisper QC of narration takes: transcribe every take, score word accuracy vs script, list best take per line."""
import sys, os, re, json, glob, difflib
from faster_whisper import WhisperModel
script = [l.strip() for l in open(sys.argv[1]) if l.strip()]
dirs = sys.argv[2:]
m = WhisperModel('small.en', device='cpu', compute_type='int8')
norm = lambda s: re.sub(r"[^a-z' ]", ' ', s.lower()).split()
res = {}
for i, line in enumerate(script):
    for d in dirs:
        f = f'{d}/{i:03d}.wav'
        if not os.path.exists(f): continue
        segs, info = m.transcribe(f, language='en', beam_size=5)
        txt = ' '.join(s.text for s in segs).strip()
        sc = difflib.SequenceMatcher(None, norm(line), norm(txt)).ratio()
        res.setdefault(i, []).append({'take': f, 'text': txt, 'score': round(sc, 3), 'dur': round(info.duration, 2)})
        print(i, os.path.basename(d), round(sc, 3), round(info.duration, 2), txt, flush=True)
json.dump(res, open('qc.json', 'w'), indent=1)

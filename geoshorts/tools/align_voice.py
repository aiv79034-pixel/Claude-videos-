"""Supplied voice-over -> words.json (Whisper) + lines.json (script line spans), so captions.py and the
timeline work exactly as with synthesized narration.
usage: python3 tools/align_voice.py projects/<p>     (expects audio/voice_raw.wav + script.txt)
"""
import sys, os, json, re, difflib
import librosa
from faster_whisper import WhisperModel
P = sys.argv[1]
y, _ = librosa.load(os.path.join(P, 'audio', 'voice_raw.wav'), sr=16000)
m = WhisperModel('small.en', device='cpu', compute_type='int8')
segs, _ = m.transcribe(y, word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
wh = [{'w': w.word.strip(), 't0': round(w.start, 3), 't1': round(w.end, 3)} for s in segs for w in s.words]
json.dump(wh, open(os.path.join(P, 'audio', 'words.json'), 'w'), indent=1)
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())
lines = [l.strip() for l in open(os.path.join(P, 'script.txt')) if l.strip()]
toks = [(i, t) for i, l in enumerate(lines) for t in l.split()]
sm = difflib.SequenceMatcher(None, [norm(t) for _, t in toks], [norm(w['w']) for w in wh], autojunk=False)
tmap = {}
for b in sm.get_matching_blocks():
    for k in range(b.size): tmap[b.a + k] = wh[b.b + k]
spans = []
for i, l in enumerate(lines):
    idx = [k for k, (li, _) in enumerate(toks) if li == i]
    hit = [tmap[k] for k in idx if k in tmap]
    if not hit: raise SystemExit(f'line {i} not found in audio: {l}')
    spans.append({'line': i, 'text': l, 't0': hit[0]['t0'], 't1': hit[-1]['t1']})
json.dump(spans, open(os.path.join(P, 'audio', 'lines.json'), 'w'), indent=1)
print(' '.join(w['w'] for w in wh))
for s in spans: print('%6.2f %6.2f  %s' % (s['t0'], s['t1'], s['text']))
print('matched %d/%d script words' % (len(tmap), len(toks)))

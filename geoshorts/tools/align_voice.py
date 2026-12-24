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
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())
clean = os.path.join(P, 'audio', 'script_clean.txt')
lines = [re.sub(r'^Narrator:\s*', '', l.strip()) for l in open(clean if os.path.exists(clean) else os.path.join(P, 'script.txt')) if l.strip()]
prev = {s['line']: s for s in json.load(open(os.path.join(P, 'audio', 'lines.json')))} if os.path.exists(os.path.join(P, 'audio', 'lines.json')) else {}
# Synthesized narration (narrate.py wrote exact per-line spans): transcribe each line on its own, so one
# misheard line (sound tags, foreign words) can never shift its neighbours; keep the exact spans.
SYNTH = len(prev) == len(lines) and all('engine' in v and not v.get('aligned') for v in prev.values())
if SYNTH:
    wh = []
    for i in range(len(lines)):
        a0, a1 = max(prev[i]['t0'] - 0.05, 0), prev[i]['t1'] + 0.1
        segs, _ = m.transcribe(y[int(a0 * 16000):int(a1 * 16000)], word_timestamps=True, vad_filter=False)
        wh += [{'w': w.word.strip(), 't0': round(a0 + w.start, 3), 't1': round(min(a0 + w.end, a1), 3)} for s in segs for w in s.words]
else:
    segs, _ = m.transcribe(y, word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
    wh = [{'w': w.word.strip(), 't0': round(w.start, 3), 't1': round(w.end, 3)} for s in segs for w in s.words]
json.dump(wh, open(os.path.join(P, 'audio', 'words.json'), 'w'), indent=1)
toks = [(i, t) for i, l in enumerate(lines) for t in l.split()]
sm = difflib.SequenceMatcher(None, [norm(t) for _, t in toks], [norm(w['w']) for w in wh], autojunk=False)
tmap = {}
for b in sm.get_matching_blocks():
    for k in range(b.size): tmap[b.a + k] = wh[b.b + k]
spans = []
for i, l in enumerate(lines):
    idx = [k for k, (li, _) in enumerate(toks) if li == i]
    hit = [tmap[k] for k in idx if k in tmap]
    if not hit:
        if i in prev:      # filler-only lines ("Uhhh... [laugh]") -> keep the narration tool's own span
            spans.append(dict(prev[i])); continue
        raise SystemExit(f'line {i} not found in audio: {l}')
    sp = dict(prev.get(i, {})); sp.update({'line': i, 'text': l})
    if not SYNTH: sp.update({'t0': hit[0]['t0'], 't1': hit[-1]['t1'], 'aligned': True})
    spans.append(sp)
json.dump(spans, open(os.path.join(P, 'audio', 'lines.json'), 'w'), indent=1)
print(' '.join(w['w'] for w in wh))
for s in spans: print('%6.2f %6.2f  %s' % (s['t0'], s['t1'], s['text']))
print('matched %d/%d script words' % (len(tmap), len(toks)))

from faster_whisper import WhisperModel
import json
m = WhisperModel('base.en', device='cpu', compute_type='int8'); out = {}
for i in range(1, 11):
    segs, info = m.transcribe(f'C{i}.wav', word_timestamps=True, vad_filter=True)
    W = [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]
    out[f'C{i}'] = {'text': ' '.join(w[0] for w in W), 'words': W}
    sp = W[-1][2] - W[0][1] if W else 0
    print(f'C{i}', len(W), 'words', round(sp, 1), 's', round(len(W) / max(sp, 1), 2), 'w/s', flush=True)
json.dump(out, open('asr.json', 'w'))

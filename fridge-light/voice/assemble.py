"""Assemble narration from chosen takes with comedy pauses, normalise, and word-align with Whisper.
usage: python assemble.py qc.json  -> narration.wav (48 kHz mono), words.json, lines.json"""
import json, sys, re, numpy as np, soundfile as sf, subprocess, os
from faster_whisper import WhisperModel
HERE = os.path.dirname(os.path.abspath(__file__))
script = [l.strip() for l in open(f'{HERE}/script.txt') if l.strip()]
qc = json.load(open(sys.argv[1]))
override = json.load(open(f'{HERE}/take_choice.json')) if os.path.exists(f'{HERE}/take_choice.json') else {}
# silence after each line (s): beats before punchlines
PAUSE = [0.45, 0.3, 0.6, 0.85, 0.55, 0.95, 0.9, 0.8, 0.4, 0.3, 0.25, 1.2, 1.25, 0.65, 0.5, 1.2, 0.4, 2.2]
LEAD = 0.6
SR = 48000

def load(f):
    out = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-af', 'silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse',
                          '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(out, np.float32)

parts, lines, t = [np.zeros(int(LEAD * SR), np.float32)], [], LEAD
for i, line in enumerate(script):
    takes = qc[str(i)]
    best = override.get(str(i)) or max(takes, key=lambda x: (x['score'] >= 0.95, x['score'], -x['dur']))['take']
    a = load(best)
    lines.append({'i': i, 'text': line, 'start': round(t, 3), 'end': round(t + len(a) / SR, 3), 'take': best})
    parts += [a, np.zeros(int(PAUSE[i] * SR), np.float32)]
    t += len(a) / SR + PAUSE[i]
x = np.concatenate(parts)
sf.write(f'{HERE}/narration_raw.wav', x, SR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{HERE}/narration_raw.wav', '-af', 'highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,loudnorm=I=-16:TP=-1.5:LRA=9',
                '-ar', str(SR), f'{HERE}/narration.wav'], check=True)
os.remove(f'{HERE}/narration_raw.wav')
m = WhisperModel('small.en', device='cpu', compute_type='int8')
segs, _ = m.transcribe(f'{HERE}/narration.wav', language='en', word_timestamps=True, beam_size=5)
words = [{'w': re.sub(r"[^\w']", '', w.word).lower(), 'start': round(w.start, 3), 'end': round(w.end, 3)} for s in segs for w in s.words]
# attach line index by time
for w in words:
    w['line'] = next((l['i'] for l in lines if l['start'] - 0.15 <= w['start'] <= l['end'] + 0.15), -1)
json.dump(words, open(f'{HERE}/words.json', 'w'), indent=0)
json.dump({'duration': round(t, 3), 'lines': lines}, open(f'{HERE}/lines.json', 'w'), indent=1)
print('duration', round(t, 2), 'words', len(words))
for l in lines: print(l['i'], l['start'], l['end'], os.path.basename(os.path.dirname(l['take'])), l['text'])

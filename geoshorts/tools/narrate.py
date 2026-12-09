"""Narration builder: script.txt (one sentence/clause per line) -> voice.wav + words.json.

TTS: Kokoro-82M (Apache-2.0) via kokoro-onnx, voice blend calibrated to the reference narrator
(median F0 ~160 Hz, lively contour): 70 % am_eric + 30 % am_fenrir.
Pauses (measured in the references): 0.12 s after a comma-ending line, 0.22 s after a full stop/question.
Word timings: faster-whisper on the assembled track (the narration is the master timeline).

usage: /home/user/ttsenv/bin/python tools/narrate.py projects/<p>   (synth)  then
       python3 tools/narrate.py projects/<p> --align                 (whisper words)
"""
import sys, os, json
import numpy as np

P = sys.argv[1]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 24000

if '--align' not in sys.argv:
    from kokoro_onnx import Kokoro
    import soundfile as sf
    k = Kokoro(os.path.join(ROOT, 'data/tts/kokoro-v1.0.onnx'), os.path.join(ROOT, 'data/tts/voices-v1.0.bin'))
    cfg = json.load(open(os.path.join(P, 'voice.json'))) if os.path.exists(os.path.join(P, 'voice.json')) else {}
    voice = cfg.get('voice') or (0.7 * k.get_voice_style('am_eric') + 0.3 * k.get_voice_style('am_fenrir'))
    speed = cfg.get('speed', 1.04)
    lines = [l.strip() for l in open(os.path.join(P, 'script.txt')) if l.strip()]
    out, spans, t = [np.zeros(int(0.06 * SR), np.float32)], [], 0.06
    for i, line in enumerate(lines):
        a, sr = k.create(line, voice=voice, speed=cfg.get('speeds', {}).get(str(i), speed), lang='en-us')
        a = a.astype(np.float32)
        # trim leading/trailing silence
        e = np.abs(a) > 0.01
        idx = np.nonzero(e)[0]
        a = a[max(idx[0] - int(0.02 * SR), 0): idx[-1] + int(0.06 * SR)]
        if cfg.get('starts'):                      # anchor lines to scene windows (pad with room tone)
            st = cfg['starts'][i]
            if st > t: out.append(np.zeros(int((st - t) * SR), np.float32)); t = st
        spans.append({'line': i, 'text': line, 't0': round(t, 3), 't1': round(t + len(a) / SR, 3)})
        out.append(a); t += len(a) / SR
        if not cfg.get('starts'):
            gap = 0.12 if line.endswith(',') else 0.24
            out.append(np.zeros(int(gap * SR), np.float32)); t += gap
    y = np.concatenate(out)
    sf.write(os.path.join(P, 'audio', 'voice_raw.wav'), y, SR)
    json.dump(spans, open(os.path.join(P, 'audio', 'lines.json'), 'w'), indent=1)
    print('voice %.2f s' % (len(y) / SR))
else:
    from faster_whisper import WhisperModel
    import librosa
    y, _ = librosa.load(os.path.join(P, 'audio', 'voice_raw.wav'), sr=16000)
    m = WhisperModel('small.en', device='cpu', compute_type='int8')
    segs, _ = m.transcribe(y, word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
    words = [{'w': w.word.strip(), 't0': round(w.start, 3), 't1': round(w.end, 3)} for s in segs for w in s.words]
    json.dump(words, open(os.path.join(P, 'audio', 'words.json'), 'w'), indent=1)
    print(' '.join(w['w'] for w in words))
    print('n words', len(words), 'end %.2f' % words[-1]['t1'])

"""Narration builder: script.txt (one clause per line) -> audio/voice_raw.wav + audio/lines.json.

DEFAULT ENGINE = the user's own narrator voice, cloned with Chatterbox (MIT) from assets/voice/narrator_ref.wav
(14 s of the user's real narration). Settings calibrated on held-out lines (tools/voice_clone_eval.py) live in
assets/voice/narrator.json. Run with the Chatterbox venv:
    /home/user/cbenv/bin/python tools/narrate.py projects/<p>
then  python3 tools/narrate.py projects/<p> --align   (or tools/align_voice.py for word timings)

Natural delivery (measured on the user's recording: F0 variation 5.3 semitones, 3.6 words/s inside a line,
0.34 s median pause between sentences):
  * per-line emotion: base exaggeration from narrator.json, automatically +0.12 for '?' / '!' lines and for the
    final punchline, -0.08 for connector lines ("Meanwhile", "But", "Well", "So"); override with a tag at the start
    of a line: [calm] [neutral] [excited] [shocked] [punchline] [question] [whisper-ish]
  * pauses: 0.14 s after a line ending with ',', 0.34 s after '.', 0.40 s after '?'/'!', 0.55 s before a new topic
    (line starting with "Meanwhile"/"But"/"Now")
  * every line is checked with Whisper; if fewer than 85 % of its words come back, it is regenerated with a new seed
    (up to 4 takes, best take kept).
Engine "kokoro" (old TTS) is still available via projects/<p>/voice.json {"engine": "kokoro"} using ttsenv.
"""
import sys, os, json, re
import numpy as np

P = sys.argv[1]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cfg = json.load(open(os.path.join(P, 'voice.json'))) if os.path.exists(os.path.join(P, 'voice.json')) else {}
POST_ONLY = '--post-only' in sys.argv
NV = json.load(open(os.path.join(ROOT, 'assets/voice/narrator.json'))) if os.path.exists(os.path.join(ROOT, 'assets/voice/narrator.json')) else {}
TAGS = {'calm': -0.15, 'neutral': 0.0, 'excited': 0.18, 'shocked': 0.25, 'punchline': 0.15, 'question': 0.12, 'whisper-ish': -0.25}
norm = lambda s: re.sub(r'[^a-z0-9 ]', '', s.lower())


def parse(line):
    m = re.match(r'^\[([a-z\-]+)\]\s*', line)
    return (m.group(1), line[m.end():]) if m else (None, line)


def pause_after(text, nxt):
    if nxt and re.match(r'^(Meanwhile|But|Now)\b', nxt): return 0.55
    if text.endswith(','): return 0.14
    if text.endswith(('?', '!')): return 0.40
    return 0.34


def squeeze_pauses(a, sr, max_gap):
    """shorten silences inside a line (the clone lingers at commas; the narrator does not) to max_gap seconds."""
    hop = int(0.01 * sr)
    n = len(a) // hop
    rms = np.sqrt(np.mean(a[:n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    quiet = 20 * np.log10(rms) < -40
    keep = np.ones(len(a), bool); i = 0
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]: j += 1
            if i > 0 and j < n and (j - i) * 0.01 > max_gap:
                cut0 = (i + int(max_gap / 2 / 0.01)) * hop; cut1 = (j - int(max_gap / 2 / 0.01)) * hop
                keep[cut0:cut1] = False
            i = j
        else:
            i += 1
    return a[keep]


def word_match(a, b):
    import difflib
    A, B = norm(a).split(), norm(b).split()
    return difflib.SequenceMatcher(None, A, B).ratio()


def main():
    import soundfile as sf
    raw = [l.strip() for l in open(os.path.join(P, 'script.txt')) if l.strip()]
    lines = [parse(l) for l in raw]
    os.makedirs(os.path.join(P, 'audio'), exist_ok=True)
    engine = cfg.get('engine', 'chatterbox')
    if engine == 'kokoro':
        from kokoro_onnx import Kokoro
        k = Kokoro(os.path.join(ROOT, 'data/tts/kokoro-v1.0.onnx'), os.path.join(ROOT, 'data/tts/voices-v1.0.bin'))
        voice = 0.7 * k.get_voice_style('am_eric') + 0.3 * k.get_voice_style('am_fenrir')
        synth = lambda text, ex, seed: k.create(text, voice=voice, speed=cfg.get('speed', 1.0), lang='en-us')
        SR = 24000
    else:
        nv = json.load(open(os.path.join(ROOT, 'assets/voice/narrator.json')))
        ref = os.path.join(ROOT, cfg.get('ref', nv['ref']))
        SR = 24000
        synth = None
        if not POST_ONLY:
            import torch
            from chatterbox.tts import ChatterboxTTS
            from faster_whisper import WhisperModel
            model = ChatterboxTTS.from_pretrained(device='cpu'); SR = model.sr
            model.prepare_conditionals(ref, exaggeration=nv['exaggeration'])
            wm = WhisperModel('small.en', device='cpu', compute_type='int8')

            def synth(text, ex, seed):
                best = None
                for take in range(4):
                    torch.manual_seed(seed + 97 * take)
                    wav = model.generate(text, audio_prompt_path=ref, exaggeration=ex, cfg_weight=nv['cfg_weight'],
                                         temperature=nv.get('temperature', 0.8)).squeeze(0).numpy()
                    import librosa
                    y16 = librosa.resample(wav, orig_sr=SR, target_sr=16000)
                    heard = ' '.join(s.text for s in wm.transcribe(y16, vad_filter=False)[0])
                    m = word_match(text, heard)
                    print(f'    take {take}: match {m:.2f}  "{heard.strip()}"', flush=True)
                    if best is None or m > best[0]: best = (m, wav)
                    if m >= 0.85: break
                return best[1], SR

    base = cfg.get('exaggeration') if engine != 'kokoro' else 0
    if engine != 'kokoro' and base is None:
        base = json.load(open(os.path.join(ROOT, 'assets/voice/narrator.json')))['exaggeration']
    out, spans, t = [np.zeros(int(0.08 * SR), np.float32)], [], 0.08
    for i, (tag, text) in enumerate(lines):
        ex = base
        if tag in TAGS: ex += TAGS[tag]
        else:
            if text.endswith(('?', '!')): ex += 0.12
            if i == len(lines) - 1: ex += 0.12
            if re.match(r'^(Meanwhile|But|Well|So)\b', text): ex -= 0.08
        ex = float(np.clip(ex, 0.25, 1.2))
        print(f'[{i}] ex={ex:.2f} {text}', flush=True)
        rawp = os.path.join(P, 'audio', 'lines_raw', f'line_{i:02d}.wav')
        if POST_ONLY and os.path.exists(rawp):
            a, sr = sf.read(rawp, dtype='float32')
        else:
            a, sr = synth(text, ex, 1000 + i)
            os.makedirs(os.path.dirname(rawp), exist_ok=True); sf.write(rawp, np.asarray(a, np.float32), sr)
        a = np.asarray(a, np.float32)
        if engine != 'kokoro':
            a = squeeze_pauses(a, sr, cfg.get('max_inner_pause', NV.get('max_inner_pause', 0.14)))
        tempo = cfg.get('tempo', json.load(open(os.path.join(ROOT, 'assets/voice/narrator.json'))).get('tempo', 1.0) if engine != 'kokoro' else 1.0)
        if abs(tempo - 1.0) > 1e-3:      # pitch-preserving tempo match to the narrator's measured pace
            import subprocess, tempfile
            with tempfile.TemporaryDirectory() as td:
                sf.write(td + '/i.wav', a, sr)
                subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', td + '/i.wav', '-af', f'atempo={tempo}', td + '/o.wav'])
                a = sf.read(td + '/o.wav', dtype='float32')[0]
        idx = np.nonzero(np.abs(a) > 0.01)[0]
        a = a[max(idx[0] - int(0.02 * sr), 0): idx[-1] + int(0.08 * sr)]
        if cfg.get('starts'):
            st = cfg['starts'][i]
            if st > t: out.append(np.zeros(int((st - t) * sr), np.float32)); t = st
        spans.append({'line': i, 'text': text, 't0': round(t, 3), 't1': round(t + len(a) / sr, 3), 'exaggeration': round(ex, 2)})
        out.append(a); t += len(a) / sr
        if not cfg.get('starts'):
            g = pause_after(text, lines[i + 1][1] if i + 1 < len(lines) else None)
            out.append(np.zeros(int(g * sr), np.float32)); t += g
    y = np.concatenate(out)
    sf.write(os.path.join(P, 'audio', 'voice_raw.wav'), y, SR)
    # keep the clean text (tags removed) for alignment / captions
    open(os.path.join(P, 'audio', 'script_clean.txt'), 'w').write('\n'.join(t for _, t in lines) + '\n')
    json.dump(spans, open(os.path.join(P, 'audio', 'lines.json'), 'w'), indent=1)
    print('voice %.2f s' % (len(y) / SR))


if __name__ == '__main__':
    if '--align' in sys.argv:
        from faster_whisper import WhisperModel
        import librosa
        y, _ = librosa.load(os.path.join(P, 'audio', 'voice_raw.wav'), sr=16000)
        m = WhisperModel('small.en', device='cpu', compute_type='int8')
        segs, _ = m.transcribe(y, word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
        words = [{'w': w.word.strip(), 't0': round(w.start, 3), 't1': round(w.end, 3)} for s in segs for w in s.words]
        json.dump(words, open(os.path.join(P, 'audio', 'words.json'), 'w'), indent=1)
        print('n words', len(words), 'end %.2f' % words[-1]['t1'])
    else:
        main()

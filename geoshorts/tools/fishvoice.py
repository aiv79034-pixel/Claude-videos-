"""Fish Audio voices (user choice, 2026-12-17): narrator = the user's own voice cloned zero-shot from
assets/voice/fish_ref.wav (+ fish_ref.txt), characters = Fish library voices (reactions.json field "fish").

  python3 tools/fishvoice.py projects/<p> narrator [--only 0,3]   -> audio/lines_raw/line_XX.wav, then
        /home/user/cbenv/bin/python tools/narrate.py projects/<p> --post-only   (pacing, lines.json, voice_raw.wav)
  python3 tools/fishvoice.py projects/<p> chars [--only 2]         -> audio/reactions/r_XX.wav + reactions_voiced.json
        then python3 tools/assemble_voice.py projects/<p>

API key: ~/.secrets/fish_key (never in the repo). Model header: voice.json "fish_model" (default s1).
Narrator text goes through voice.json "respell" (times/years/hard names); captions keep the script spelling.
voice.json "fish_marks" {"<line>": "(excited) "} sets a line's Fish emotion markers; "fish_temp" (default 0.7) its variation.
Script tags map to Fish emotion markers: [excited] -> (excited), [curious]/[question] -> (curious), [punchline] -> (confident),
[shocked] -> (surprised), [calm] -> (relaxed). Reactions: "fish" = reference_id, optional "fish_say" text with markers.
Each take is checked with Whisper and retaken (max 3) if the words do not match.
"""
import sys, os, re, json, subprocess, tempfile, difflib
import urllib.request
import msgpack

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P, MODE = sys.argv[1], sys.argv[2]
ONLY = {int(x) for x in sys.argv[sys.argv.index('--only') + 1].split(',')} if '--only' in sys.argv else None
cfg = json.load(open(os.path.join(P, 'voice.json'))) if os.path.exists(os.path.join(P, 'voice.json')) else {}
KEY = (os.environ.get('FISH_API_KEY') or open(os.path.expanduser('~/.secrets/fish_key')).read()).strip()
MODEL = cfg.get('fish_model', 's1')
TAGMAP = {'excited': '(excited)', 'curious': '(curious)', 'question': '(curious)', 'punchline': '(confident)',
          'shocked': '(surprised)', 'calm': '(relaxed)'}


def tts(text, reference_id=None, ref=None, temperature=0.7):
    body = {'text': text, 'format': 'wav', 'sample_rate': 44100, 'normalize': True, 'latency': 'normal',
            'temperature': temperature, 'top_p': 0.7, 'chunk_length': 200}
    if reference_id: body['reference_id'] = reference_id
    if ref: body['references'] = [{'audio': open(ref[0], 'rb').read(), 'text': ref[1]}]
    req = urllib.request.Request('https://api.fish.audio/v1/tts', data=msgpack.packb(body), method='POST',
                                 headers={'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/msgpack', 'model': MODEL})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()


_wh = None
def heard(path):
    global _wh
    if _wh is None:
        from faster_whisper import WhisperModel
        _wh = WhisperModel('small.en', device='cpu', compute_type='int8')
    import numpy as np   # decode with ffmpeg (PyAV in this env rejects faster-whisper's open() arguments)
    pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout
    return ' '.join(s.text for s in _wh.transcribe(np.frombuffer(pcm, np.float32))[0]).strip()


norm = lambda s: re.findall(r"[a-z0-9']+", s.lower())
match = lambda a, b: difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()


def render(text, check, path, **kw):
    best = None
    for take in range(3):
        with tempfile.TemporaryDirectory() as td:
            raw = os.path.join(td, 'r.wav'); open(raw, 'wb').write(tts(text, **kw))
            out = os.path.join(td, 'o.wav')
            subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', 'highpass=f=60', '-ar', '24000', '-ac', '1', out])
            h = heard(out); sc = match(check, h)
            print(f'  take {take} match {sc:.2f}  "{h}"', flush=True)
            if best is None or sc > best[0]:
                best = (sc, open(out, 'rb').read())
            if sc >= 0.9: break
    open(path, 'wb').write(best[1]); return best[0]


def say_text(line):
    for k, v in cfg.get('respell', {}).items(): line = line.replace(k, v)
    return line


if MODE == 'narrator':
    ref = (os.path.join(ROOT, 'assets/voice/fish_ref.wav'), open(os.path.join(ROOT, 'assets/voice/fish_ref.txt')).read().strip())
    os.makedirs(os.path.join(P, 'audio', 'lines_raw'), exist_ok=True)
    lines = [l.split(':', 1)[1].strip() for l in open(os.path.join(P, 'script.txt')) if l.strip()]
    for i, l in enumerate(lines):
        if ONLY is not None and i not in ONLY: continue
        tags = re.findall(r'\[(\w+)\]', l); clean = re.sub(r'\[\w+\]\s*', '', l).strip()
        mark = ''.join(TAGMAP[t] + ' ' for t in tags if t in TAGMAP)
        mark = cfg.get('fish_marks', {}).get(str(i), mark)   # per-line emotion override, e.g. "(excited) "
        print(f'[{i}] {clean}', flush=True)
        render(mark + say_text(clean), clean, os.path.join(P, 'audio', 'lines_raw', f'line_{i:02d}.wav'), ref=ref, temperature=cfg.get('fish_temp', 0.7))
    print('NARRATOR DONE (now run narrate.py --post-only)')
else:
    spec = json.load(open(os.path.join(P, 'reactions.json')))['reactions']
    OUT = os.path.join(P, 'audio', 'reactions'); os.makedirs(OUT, exist_ok=True)
    meta = []
    for i, r in enumerate(spec):
        path = os.path.join(OUT, f'r_{i:02d}.wav')
        if not (ONLY is not None and i not in ONLY and os.path.exists(path)):
            print(f'[{i}] {r["country"]:10s} | {r["text"]}', flush=True)
            sc = render(r.get('fish_say', r['text']), r['text'], path, reference_id=r['fish'], temperature=0.8)
            with tempfile.TemporaryDirectory() as td:   # trim + level like charvoices.py
                t = os.path.join(td, 't.wav')
                subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', path, '-af',
                    'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,apad=pad_dur=0.12,loudnorm=I=-18:TP=-2',
                    '-ar', '24000', '-ac', '1', t])
                os.replace(t, path)
        dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path]))
        meta.append(dict(r, index=i, file=os.path.relpath(path, P), dur=round(dur, 2), engine='fish'))
    json.dump(meta, open(os.path.join(P, 'audio', 'reactions_voiced.json'), 'w'), indent=1, ensure_ascii=False)
    print('DONE', len(meta))

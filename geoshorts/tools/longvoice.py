"""Long narration with Chatterbox (user's narrator voice), resumable and parallel.
usage: cbenv/bin/python tools/longvoice.py projects/<p> prep                 script_long.md -> audio/chunks.json
       cbenv/bin/python tools/longvoice.py projects/<p> gen <k> <n>          chunks k, k+n, ... -> audio/chunks/NNN.wav (skips finished ones)
       cbenv/bin/python tools/longvoice.py projects/<p> join                 -> audio/voice_raw.wav + audio/chunks_timed.json
voice_long.json: {"ref", "exaggeration", "cfg_weight", "temperature", "respell": {"written": "spoken"}, "gap", "section_gap", "ref_tempo", "max_inner"}. The speed is never changed (user rule)."""
import sys, os, re, json, difflib
P, CMD = sys.argv[1], sys.argv[2]; A = os.path.join(P, 'audio'); C = os.path.join(A, 'chunks'); os.makedirs(C, exist_ok=True); V = json.load(open(os.path.join(P, 'voice_long.json')))
def spoken(t):
    for k, v in V.get('respell', {}).items(): t = re.sub(r'(?<!\w)' + re.escape(k) + r'(?!\w)', v, t)
    return t
def fast_ref():   # pace: play the REFERENCE clip faster, then the model speaks faster by itself; the narration is never stretched
    if V.get('ref_tempo', 1) == 1: return V['ref']
    f = os.path.join('build', f"_ref_{V['ref_tempo']}_{os.getpid()}.wav"); os.makedirs('build', exist_ok=True); import subprocess; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', V['ref'], '-af', f"atempo={V['ref_tempo']}", f], check=True); return f
if CMD == 'prep':
    out = []
    for sec in re.split(r'\n(?=## )', open(os.path.join(P, 'script_long.md')).read()):
        if not sec.startswith('## '): continue
        h, _, b = sec.partition('\n'); cur = ''
        for s in re.split(r'(?<=[.?!])\s+', ' '.join(b.split())):
            if cur and len(cur) + len(s) > 190: out.append([h[3:], cur]); cur = s
            else: cur = (cur + ' ' + s).strip()
        if cur:
            if len(cur) < 40 and out and out[-1][0] == h[3:]: out[-1][1] += ' ' + cur
            else: out.append([h[3:], cur])
    json.dump([dict(i=i, section=h, text=t, say=spoken(t)) for i, (h, t) in enumerate(out)], open(os.path.join(A, 'chunks.json'), 'w'), indent=1, ensure_ascii=False); print(len(out), 'chunks', max(len(t) for _, t in out), 'chars max')
elif CMD == 'gen':
    import numpy as np, torch, soundfile as sf, librosa
    from chatterbox.tts import ChatterboxTTS
    from faster_whisper import WhisperModel
    k, n = int(sys.argv[3]), int(sys.argv[4]); torch.set_num_threads(max(1, os.cpu_count() // n)); L = json.load(open(os.path.join(A, 'chunks.json')))[k::n]; m = None
    NUM = lambda s: re.sub(r'[^a-z ]', '', re.sub(r'\d+', ' ', s.lower().replace('-', ' '))).split()
    for c in L:
        f = os.path.join(C, f"{c['i']:03d}.wav")
        if os.path.exists(f): continue
        if m is None: m = ChatterboxTTS.from_pretrained(device='cpu'); w = WhisperModel('small.en', compute_type='int8', cpu_threads=max(1, os.cpu_count() // n)); m.prepare_conditionals(fast_ref(), exaggeration=V['exaggeration'])
        best = None; words = len(c['say'].split())
        for t in range(4):
            torch.manual_seed(V.get('seed', 1000) + c['i'] * 11 + t); a = m.generate(c['say'], exaggeration=V['exaggeration'], cfg_weight=V['cfg_weight'], temperature=V['temperature']).squeeze(0).numpy(); a = librosa.effects.trim(a, top_db=38, frame_length=1024, hop_length=256)[0]
            h = ' '.join(s.text for s in w.transcribe(librosa.resample(a, orig_sr=m.sr, target_sr=16000))[0]); r = difflib.SequenceMatcher(None, NUM(c['text']), NUM(h)).ratio(); rate = words / (len(a) / m.sr); sc = r - (0.15 if not 1.9 < rate < 4.4 else 0)
            if best is None or sc > best[0]: best = (sc, a, h, r, rate)
            if sc > V.get('ok', 0.93): break
        sf.write(f + '.tmp.wav', best[1], m.sr); json.dump(dict(match=round(best[3], 3), rate=round(best[4], 2), dur=round(len(best[1]) / m.sr, 2), heard=best[2], takes=t + 1), open(f[:-4] + '.json', 'w'), ensure_ascii=False); os.rename(f + '.tmp.wav', f); print(c['i'], round(best[3], 2), round(best[4], 2), t + 1, best[2][:90], flush=True)
    print('DONE part', k, flush=True)
else:
    import numpy as np, soundfile as sf
    L = json.load(open(os.path.join(A, 'chunks.json'))); out = []; t = 0.0; T = []
    def level(a, sr):   # loudness of the spoken parts (dB)
        f = int(0.03 * sr); e = np.sqrt(np.mean(a[:len(a) // f * f].reshape(-1, f) ** 2, 1)); return 20 * np.log10(np.sqrt(np.mean(e[e > e.max() * 0.1] ** 2)) + 1e-9)
    def tight(a, sr, mx):   # pauses inside a line longer than mx seconds are shortened (silence is cut, speech is never touched)
        f = int(0.01 * sr); e = np.sqrt(np.mean(a[:len(a) // f * f].reshape(-1, f) ** 2, 1)); q = e < e.max() * 0.03; out, i, k = [], 0, 0
        while k < len(q):
            if not q[k]: k += 1; continue
            j = k
            while j < len(q) and q[j]: j += 1
            if j < len(q) and (j - k) * 0.01 > mx: h = int(mx / 2 * sr); x, y = a[i:k * f + h].copy(), j * f - h; n = min(len(x), int(0.004 * sr)); x[-n:] *= np.linspace(1, 0, n); out.append(x); i = y
            k = j
        out.append(a[i:]); return np.concatenate(out)
    raw = [(tight(r[0], r[1], V.get('max_inner', 9)), r[1]) for r in (sf.read(os.path.join(C, f"{c['i']:03d}.wav"), dtype='float32') for c in L)]; lv = [level(*r) for r in raw]; mid = float(np.median(lv))
    for j, c in enumerate(L):
        a, sr = raw[j]; a = np.clip(a * 10 ** (np.clip(mid - lv[j], -4, 4) / 20), -0.98, 0.98); f = int(0.01 * sr); a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f); last = j + 1 < len(L) and L[j + 1]['section'] != c['section']; g = V['section_gap'] if last else V['gap']
        T.append({**c, 't0': round(t, 3), 't1': round(t + len(a) / sr, 3)}); out += [a, np.zeros(int(g * sr), 'float32')]; t += len(a) / sr + int(g * sr) / sr
    sf.write(os.path.join(A, 'voice_raw.wav'), np.concatenate(out), sr); json.dump(T, open(os.path.join(A, 'chunks_timed.json'), 'w'), indent=1, ensure_ascii=False); print('total', round(t, 1), 's')

"""Narration builder: script.txt -> audio/voice_raw.wav + audio/lines.json (+ audio/lines_raw/ cache).

VOICE = the user's own narrator voice, cloned with Chatterbox (MIT) from assets/voice/narrator_ref.wav; calibrated
settings in assets/voice/narrator.json (similarity 0.916 on unseen lines vs 0.901 between the user's own lines).
Run with the Chatterbox venv:   /home/user/cbenv/bin/python tools/narrate.py projects/<p> [--post-only]
Then word timings:              python3 tools/align_voice.py projects/<p>   (reads audio/script_clean.txt)

SCRIPT FORMAT (one utterance per line, blank lines ignored):
    Narrator: [curious] What if every country ...         (speaker prefix optional; default Narrator)
    USA: [gasps] Wait... WHERE'S MY COUNTRY?!
    Ireland: [hesitates] Uhhh... [awkward laugh]           (inline sound tags allowed)
  Lines may also be given in blocks:  "Narrator:" on its own line, then several utterance lines.
CHARACTERS = the same cloned voice with a per-speaker pitch offset (formant-preserving rubberband), so they sound
like different characters but clearly the same narrator. Offsets in voice.json "speakers" (defaults below).
DELIVERY TAGS -> engine:
  main model (calibrated, emotion via exaggeration): curious, excited, confused, nervously/nervous, calm, neutral,
    question, punchline, shocked*, whisper-ish
  Chatterbox-Turbo (same cloned voice, native sound tokens): gasps/gasp, chuckles/chuckle, laughs/laugh,
    awkward laugh, sighs/sigh, sarcastic, surprised/shocked, angry, scared/fear, crying, whispering, groan, cough,
    sniff, clear throat, happy
  * "shocked" uses Turbo [surprised] when the line is a character, main model +0.25 when narrator.
Pauses follow the narrator's measured rhythm (0.34 s after a sentence, 0.14 s after a comma line, 0.55 s before a
new topic), dialogue exchanges are tighter (0.26 s between different speakers). Every line is Whisper-checked and
re-generated (up to 4 takes) when < 85 % of the words come back. (The old Kokoro voice is retired.)
"""
import sys, os, json, re, subprocess, tempfile
import numpy as np

P = sys.argv[1]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cfg = json.load(open(os.path.join(P, 'voice.json'))) if os.path.exists(os.path.join(P, 'voice.json')) else {}
POST_ONLY = '--post-only' in sys.argv
RESPELL = cfg.get('respell', {})   # pronunciation help, synth text only (captions keep the real spelling)
def SAY(x):
    for k, v in RESPELL.items(): x = x.replace(k, v)
    return x
NV = json.load(open(os.path.join(ROOT, 'assets/voice/narrator.json')))
SPEAKERS = {'Narrator': 0.0, 'USA': 3.0, 'England': 2.0, 'Ireland': 4.0, 'Spain': 1.5, 'Portugal': -1.5,
            'Germany': -2.5, 'Scotland': -3.0, 'Russia': -4.0, 'France': 2.5, 'Italy': 1.0, 'China': -2.0, 'Japan': 3.5}
SPEAKERS.update(cfg.get('speakers', {}))
MAIN_TAGS = {'amused': 0.12, 'calm': -0.15, 'neutral': 0.0, 'curious': 0.08, 'excited': 0.28, 'confused': 0.15, 'nervously': -0.12,
             'nervous': -0.12, 'question': 0.12, 'punchline': 0.15, 'whisper-ish': -0.25}
TURBO_TAGS = {'gasps': '[gasp]', 'gasp': '[gasp]', 'chuckles': '[chuckle]', 'chuckle': '[chuckle]', 'laughs': '[laugh]',
              'laugh': '[laugh]', 'awkward laugh': '[chuckle]', 'sighs': '[sigh]', 'sigh': '[sigh]', 'sarcastic': '[sarcastic]',
              'surprised': '[surprised]', 'angry': '[angry]', 'scared': '[fear]', 'fear': '[fear]', 'crying': '[crying]',
              'whispering': '[whispering]', 'groan': '[groan]', 'groans': '[groan]', 'cough': '[cough]', 'sniff': '[sniff]',
              'clear throat': '[clear throat]', 'happy': '[happy]', 'hesitates': ''}
LANGS = {'it', 'fr', 'de', 'es', 'pt', 'ru', 'zh', 'ja', 'ko', 'hi', 'ar', 'nl', 'pl', 'tr', 'sv', 'el'}   # [it] etc -> multilingual model
norm = lambda s: re.sub(r'[^a-z0-9 ]', '', s.lower())
TAG_RE = re.compile(r'\[([a-z \-]+)\]', re.I)


def read_script():
    out, spk = [], 'Narrator'
    for raw in open(os.path.join(P, 'script.txt')):
        l = raw.strip()
        if not l: continue
        m = re.match(r'^([A-Z][A-Za-z .\'-]{0,30}):\s*(.*)$', l)
        if m:
            spk = m.group(1).strip()
            l = m.group(2).strip()
            if not l: continue          # block header line
        out.append((spk, l))
    return out


def plan(spk, line, i, n):
    """-> dict(engine, exaggeration, text_for_tts, clean_text, tags)"""
    tags = [t.lower() for t in TAG_RE.findall(line)]
    clean = re.sub(r'\s+', ' ', TAG_RE.sub('', line)).strip()
    lang = next((t for t in tags if t in LANGS), None)
    tags = [t for t in tags if t not in LANGS]
    lead_tag = tags[0] if tags and TAG_RE.match(line) else None
    is_char = spk != 'Narrator'
    turbo = not lang and (any(t in TURBO_TAGS for t in tags if t != 'hesitates') or (is_char and lead_tag == 'shocked'))
    if turbo:
        def rep(m):
            t = m.group(1).lower()
            if t == 'shocked': return '[surprised]'
            return TURBO_TAGS.get(t, '')
        text = re.sub(r'\s+', ' ', TAG_RE.sub(rep, line)).strip()
        return dict(engine='turbo', exaggeration=None, text=text, clean=clean, tags=tags)
    ex = NV['exaggeration']
    if lead_tag in MAIN_TAGS: ex += MAIN_TAGS[lead_tag]
    elif lead_tag == 'shocked': ex += 0.25
    else:
        if clean.endswith(('?', '!')): ex += 0.12
        if i == n - 1: ex += 0.12
        if re.match(r'^(Meanwhile|But|Well|So)\b', clean): ex -= 0.08
    if is_char: ex += 0.08                      # characters are a little more animated than the narrator
    return dict(engine='mtl' if lang else 'main', lang=lang, exaggeration=float(np.clip(ex, 0.25, 1.2)), text=clean, clean=clean, tags=tags)


def pause_after(cur, nxt):
    (s1, t1), nx = cur, nxt
    if nx is None: return 0.0
    s2, t2 = nx
    if s1 != s2: return 0.26 if (s1 != 'Narrator' and s2 != 'Narrator') else 0.32
    if re.match(r'^(Meanwhile|But|Now)\b', t2): return 0.55
    if t1.endswith(','): return 0.14
    if t1.endswith(('?', '!')): return 0.40
    return 0.34


def squeeze_pauses(a, sr, max_gap):
    hop = int(0.01 * sr); n = len(a) // hop
    rms = np.sqrt(np.mean(a[:n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    quiet = 20 * np.log10(rms) < -40
    keep = np.ones(len(a), bool); i = 0
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]: j += 1
            if i > 0 and j < n and (j - i) * 0.01 > max_gap:
                keep[(i + int(max_gap / 2 / 0.01)) * hop:(j - int(max_gap / 2 / 0.01)) * hop] = False
            i = j
        else:
            i += 1
    return a[keep]


def ffx(a, sr, af):
    import soundfile as sf
    with tempfile.TemporaryDirectory() as td:
        sf.write(td + '/i.wav', a, sr)
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', td + '/i.wav', '-af', af, td + '/o.wav'])
        return sf.read(td + '/o.wav', dtype='float32')[0]


def word_match(a, b):
    import difflib
    A = [w for w in norm(a).split() if not re.fullmatch(r'u+h+|u+m+|h+m+|a+h+', w)]
    B = [w for w in norm(b).split() if not re.fullmatch(r'u+h+|u+m+|h+m+|a+h+', w)]
    return difflib.SequenceMatcher(None, A, B).ratio() if A else 1.0


def main():
    import soundfile as sf
    script = read_script()
    n = len(script)
    plans = [plan(s, l, i, n) for i, (s, l) in enumerate(script)]
    os.makedirs(os.path.join(P, 'audio', 'lines_raw'), exist_ok=True)
    ref = os.path.join(ROOT, cfg.get('ref', NV['ref']))
    models = {}

    def get(kind):
        if kind not in models:
            import torch
            if kind == 'main':
                from chatterbox.tts import ChatterboxTTS
                m = ChatterboxTTS.from_pretrained(device='cpu'); m.prepare_conditionals(ref, exaggeration=NV['exaggeration'])
            elif kind == 'vc':
                from chatterbox.vc import ChatterboxVC
                m = ChatterboxVC.from_pretrained('cpu')
            elif kind == 'mtl':   # multilingual: real accent for foreign-language quips, same cloned voice
                from chatterbox.mtl_tts import ChatterboxMultilingualTTS
                m = ChatterboxMultilingualTTS.from_pretrained('cpu')
            elif kind == 'whisper_ml':
                from faster_whisper import WhisperModel
                m = WhisperModel('small', device='cpu', compute_type='int8')
            elif kind == 'turbo':
                from chatterbox.tts_turbo import ChatterboxTurboTTS
                m = ChatterboxTurboTTS.from_pretrained(device='cpu'); m.prepare_conditionals(ref)
            else:
                from faster_whisper import WhisperModel
                m = WhisperModel('small.en', device='cpu', compute_type='int8')
            models[kind] = m
        return models[kind]

    def synth(pl, seed):
        import torch, librosa
        best = None
        for take in range(4):
            torch.manual_seed(seed + 97 * take)
            if pl['engine'] == 'main':
                m = get('main')
                wav = m.generate(SAY(pl['text']), exaggeration=pl['exaggeration'], cfg_weight=NV['cfg_weight'], temperature=NV.get('temperature', 0.8))
            elif pl['engine'] == 'mtl':
                m = get('mtl')
                wav = m.generate(SAY(pl['text']), language_id=pl['lang'], audio_prompt_path=ref, exaggeration=pl['exaggeration'], cfg_weight=NV['cfg_weight'], temperature=NV.get('temperature', 0.8))
            else:
                m = get('turbo')
                wav = m.generate(SAY(pl['text']), temperature=0.8).squeeze(0).numpy()
                # pull the Turbo timbre back onto the narrator (voice conversion keeps the gasp/laugh/sigh delivery)
                import soundfile as _sf
                with tempfile.TemporaryDirectory() as td:
                    _sf.write(td + '/t.wav', wav, m.sr)
                    v = get('vc'); wav = v.generate(td + '/t.wav', target_voice_path=ref); m = v
            wav = wav.squeeze(0).numpy() if hasattr(wav, 'squeeze') and not isinstance(wav, np.ndarray) else np.asarray(wav).squeeze(); sr = m.sr
            w16 = librosa.resample(wav, orig_sr=sr, target_sr=16000)
            if pl['engine'] == 'mtl':   # check in its language and cut the model's trailing babble after the last word
                segs = list(get('whisper_ml').transcribe(w16, language=pl['lang'], word_timestamps=True)[0])
                heard = ' '.join(s.text for s in segs); ws = [x for g in segs for x in g.words]
                if ws: wav = wav[:int(min(len(wav) / sr, ws[-1].end + 0.12) * sr)]
            else:
                heard = ' '.join(s.text for s in get('whisper').transcribe(w16, vad_filter=False)[0])
            sc = word_match(pl['clean'], heard)
            print(f'    take {take} [{pl["engine"]}]: match {sc:.2f}  "{heard.strip()}"', flush=True)
            if best is None or sc > best[0]: best = (sc, wav, sr)
            if sc >= 0.85: break
        return best[1], best[2]

    SR = 24000
    out, spans, t = [np.zeros(int(0.08 * SR), np.float32)], [], 0.08
    for i, ((spk, line), pl) in enumerate(zip(script, plans)):
        print(f'[{i}] {spk:9s} {pl["engine"]:5s} ex={pl["exaggeration"]} | {pl["text"]}', flush=True)
        rawp = os.path.join(P, 'audio', 'lines_raw', f'line_{i:02d}.wav')
        if POST_ONLY and os.path.exists(rawp):
            a, sr = sf.read(rawp, dtype='float32')
        else:
            a, sr = synth(pl, 1000 + i); sf.write(rawp, np.asarray(a, np.float32), sr)
        a = np.asarray(a, np.float32)
        if sr != SR:
            import librosa; a = librosa.resample(a, orig_sr=sr, target_sr=SR)
        # narrator lines are tightened to the narrator's pace; character lines keep their dramatic "..." pauses
        a = squeeze_pauses(a, SR, cfg.get('max_inner_pause', NV.get('max_inner_pause', 0.12)) if spk == 'Narrator' else 0.45)
        tempo = cfg.get('tempo', NV.get('tempo', 1.0)) if pl['engine'] in ('main', 'mtl') else cfg.get('turbo_tempo', NV.get('turbo_tempo', 1.0))
        st = SPEAKERS.get(spk, 0.0)
        af = []
        if abs(st) > 1e-3: af.append(f'rubberband=pitch={2 ** (st / 12):.5f}:formant=preserved')
        if abs(tempo - 1) > 1e-3: af.append(f'atempo={tempo}')
        if af: a = ffx(a, SR, ','.join(af))
        idx = np.nonzero(np.abs(a) > 0.01)[0]
        a = a[max(idx[0] - int(0.02 * SR), 0): idx[-1] + int(0.08 * SR)]
        a = a / max(np.abs(a).max(), 1e-6) * 0.9
        spans.append({'line': i, 'speaker': spk, 'text': pl['clean'], 'tags': pl['tags'], 'engine': pl['engine'],
                      'pitch_st': st, 't0': round(t, 3), 't1': round(t + len(a) / SR, 3)})
        out.append(a); t += len(a) / SR
        g = pause_after((spk, pl['clean']), (script[i + 1][0], plans[i + 1]['clean']) if i + 1 < n else None)
        out.append(np.zeros(int(g * SR), np.float32)); t += g
    y = np.concatenate(out + [np.zeros(int(0.3 * SR), np.float32)])
    sf.write(os.path.join(P, 'audio', 'voice_raw.wav'), y, SR)
    open(os.path.join(P, 'audio', 'script_clean.txt'), 'w').write('\n'.join(p['clean'] for p in plans) + '\n')
    json.dump(spans, open(os.path.join(P, 'audio', 'lines.json'), 'w'), indent=1)
    print('voice %.2f s' % (len(y) / SR))


if __name__ == '__main__':
    main()

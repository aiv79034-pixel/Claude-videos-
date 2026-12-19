"""Character voices for flag-character reactions (natural, distinct from the narrator).

  projects/<p>/reactions.json -> projects/<p>/audio/reactions/r_XX.wav (+ reactions_voiced.json with durations)

Pipeline per character:
  1. Kokoro (Apache-2.0) voice `voice` speaks a neutral reference sentence -> assets/voice/kokoro_refs/<voice>.wav
     (this is the character's timbre; we never use the narrator clone for characters).
  2. Chatterbox (MIT) performs the line in that timbre:
       - sound tags [laugh] [chuckle] [gasp] [sigh] [sarcastic] [angry] ... -> Chatterbox-Turbo, then ChatterboxVC back
         onto the Kokoro reference (keeps the laugh/gasp, restores the voice);
       - language tag [es] [pt] [de] [fr] [it] ... -> Chatterbox multilingual (real accent);
       - otherwise -> Chatterbox main with an emotional exaggeration.
  3. Whisper check (+ retakes), trim leading silence and trailing babble, loudness-normalise.
usage: /home/user/cbenv/bin/python tools/charvoices.py projects/<p> [--only 3,5]
"""
import sys, os, re, json, subprocess, tempfile
import numpy as np, soundfile as sf

P = sys.argv[1]
ONLY = None
if '--only' in sys.argv: ONLY = {int(x) for x in sys.argv[sys.argv.index('--only') + 1].split(',')}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REFDIR = os.path.join(ROOT, 'assets', 'voice', 'kokoro_refs'); os.makedirs(REFDIR, exist_ok=True)
OUT = os.path.join(P, 'audio', 'reactions'); os.makedirs(OUT, exist_ok=True)
spec = json.load(open(os.path.join(P, 'reactions.json')))['reactions']
TURBO = {'laugh', 'laughs', 'chuckle', 'chuckles', 'gasp', 'gasps', 'sigh', 'sighs', 'sarcastic', 'surprised', 'angry', 'fear',
         'crying', 'whispering', 'groan', 'happy'}
TURBO_MAP = {'laughs': 'laugh', 'chuckles': 'chuckle', 'gasps': 'gasp', 'sighs': 'sigh'}
LANGS = {'es', 'pt', 'de', 'fr', 'it', 'ru', 'zh', 'ja', 'ko', 'hi', 'ar', 'nl', 'pl', 'tr', 'sv', 'el', 'no', 'da', 'fi'}
KLANG = {'e': 'es', 'p': 'pt-br', 'f': 'fr-fr', 'i': 'it', 'h': 'hi', 'j': 'ja', 'z': 'cmn', 'b': 'en-gb', 'a': 'en-us'}
REF_TEXT = {'es': 'Hola, esta es mi voz. Hablo con calma y claridad, como en una conversación normal con un amigo.',
            'pt-br': 'Olá, esta é a minha voz. Eu falo com calma e clareza, como numa conversa normal com um amigo.',
            None: 'Hello there, this is my voice. I speak calmly and clearly, just like in a normal conversation with a friend.'}
TAG_RE = re.compile(r'\[([a-z \-]+)\]', re.I)


def kokoro_ref(voice):
    path = os.path.join(REFDIR, voice + '.wav')
    if os.path.exists(path): return path
    lang = KLANG.get(voice[0], 'en-us')
    code = f"""
from kokoro_onnx import Kokoro
import soundfile as sf
k = Kokoro('{ROOT}/data/tts/kokoro-v1.0.onnx', '{ROOT}/data/tts/voices-v1.0.bin')
a, sr = k.create({json.dumps(REF_TEXT.get(lang, REF_TEXT[None]))}, voice='{voice}', speed=1.0, lang='{lang}')
sf.write('{path}', a, sr)
"""
    subprocess.check_call(['/home/user/ttsenv/bin/python', '-c', code])
    return path


models = {}
def get(kind):
    if kind in models: return models[kind]
    import torch
    if kind == 'main':
        from chatterbox.tts import ChatterboxTTS; m = ChatterboxTTS.from_pretrained(device='cpu')
    elif kind == 'turbo':
        from chatterbox.tts_turbo import ChatterboxTurboTTS; m = ChatterboxTurboTTS.from_pretrained(device='cpu')
    elif kind == 'vc':
        from chatterbox.vc import ChatterboxVC; m = ChatterboxVC.from_pretrained('cpu')
    elif kind == 'mtl':
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS; m = ChatterboxMultilingualTTS.from_pretrained('cpu')
    else:
        from faster_whisper import WhisperModel; m = WhisperModel('small', device='cpu', compute_type='int8')
    models[kind] = m
    return m


def norm(s): return re.sub(r'[^a-z0-9 ]', '', s.lower().replace('¡', '').replace('¿', ''))
def match(a, b):
    import difflib
    A, B = norm(a).split(), norm(b).split()
    return difflib.SequenceMatcher(None, A, B).ratio() if A else 1.0


def perform(r, seed):
    import torch, librosa
    ref = kokoro_ref(r['voice'])
    tags = [t.lower() for t in TAG_RE.findall(r['say'])]
    lang = next((t for t in tags if t in LANGS), None)
    clean = re.sub(r'\s+', ' ', TAG_RE.sub('', r['say'])).strip()
    turbo = not lang and any(t in TURBO for t in tags)
    best = None
    for take in range(4):
        torch.manual_seed(seed + 101 * take)
        if lang:
            m = get('mtl'); wav = m.generate(clean, language_id=lang, audio_prompt_path=ref, exaggeration=r.get('ex', 0.9), cfg_weight=0.5)
            sr = m.sr; eng = 'mtl'
        elif turbo:
            m = get('turbo')
            text = TAG_RE.sub(lambda mm: '[' + TURBO_MAP.get(mm.group(1).lower(), mm.group(1).lower()) + ']' if mm.group(1).lower() in TURBO else '', r['say'])
            m.prepare_conditionals(ref)
            w = m.generate(re.sub(r'\s+', ' ', text).strip(), temperature=0.8)
            with tempfile.TemporaryDirectory() as td:
                sf.write(td + '/t.wav', w.squeeze(0).numpy(), m.sr)
                v = get('vc'); wav = v.generate(td + '/t.wav', target_voice_path=ref); sr = v.sr
            eng = 'turbo+vc'
        else:
            m = get('main'); m.prepare_conditionals(ref, exaggeration=r.get('ex', 0.8))
            wav = m.generate(clean, exaggeration=r.get('ex', 0.8), cfg_weight=0.5, temperature=0.8); sr = m.sr; eng = 'main'
        wav = np.asarray(wav.squeeze(0).numpy() if hasattr(wav, 'numpy') else wav, np.float32).squeeze()
        w16 = librosa.resample(wav, orig_sr=sr, target_sr=16000)
        segs = list(get('whisper').transcribe(w16, language=lang or 'en', word_timestamps=True)[0])
        heard = ' '.join(s.text for s in segs); words = [x for g in segs for x in g.words]
        sc = match(clean, heard)
        if words:   # cut the model's trailing babble after the last real word (keeps a breath / laugh tail of 0.35 s)
            wav = wav[:int(min(len(wav) / sr, words[-1].end + 0.35) * sr)]
        print(f'  take {take} [{eng}] match {sc:.2f}  "{heard.strip()}"', flush=True)
        if best is None or sc > best[0]: best = (sc, wav, sr, eng)
        if sc >= 0.85: break
    return best


def finish(wav, sr, path):
    idx = np.nonzero(np.abs(wav) > 0.01)[0]
    if len(idx): wav = wav[max(0, idx[0] - int(0.02 * sr)): idx[-1] + int(0.12 * sr)]
    with tempfile.TemporaryDirectory() as td:
        sf.write(td + '/i.wav', wav, sr)
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', td + '/i.wav', '-af', 'highpass=f=70,loudnorm=I=-18:TP=-2', '-ar', '24000', '-ac', '1', path])
    return sf.info(path).duration


meta = []
for i, r in enumerate(spec):
    path = os.path.join(OUT, f'r_{i:02d}.wav')
    if ONLY is not None and i not in ONLY and os.path.exists(path):
        meta.append(dict(r, index=i, file=os.path.relpath(path, P), dur=sf.info(path).duration)); continue
    print(f'[{i}] {r["country"]:10s} {r["voice"]:9s} | {r["say"]}', flush=True)
    sc, wav, sr, eng = perform(r, 3000 + i)
    d = finish(wav, sr, path)
    meta.append(dict(r, index=i, file=os.path.relpath(path, P), dur=round(d, 2), engine=eng, match=round(sc, 2)))
json.dump(meta, open(os.path.join(P, 'audio', 'reactions_voiced.json'), 'w'), indent=1, ensure_ascii=False)
print('DONE', len(meta))

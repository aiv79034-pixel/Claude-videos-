"""Voice assembly, word timing (Whisper), synthesized SFX and a light plucked music bed.

  python -m engine.audio timing <dir>      lines/*.wav + script.txt -> voice.wav + timing.json
  (mixing is done by mix(video_dir, sfx_events) from the scene script)
"""
import json, os, sys, glob, re
import numpy as np
import soundfile as sf

SR = 44100


def _load(path):
    a, sr = sf.read(path, dtype='float32', always_2d=True)
    a = a.mean(1)
    if sr != SR:
        n = int(len(a) * SR / sr)
        a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)
    return a


def _trim(a, thr=0.012):
    idx = np.nonzero(np.abs(a) > thr)[0]
    if not len(idx):
        return a
    return a[max(0, idx[0] - int(0.03 * SR)): idx[-1] + int(0.08 * SR)]


def _trim_soft(a, thr=0.008, pre=0.12, post=0.22):
    """keep a little breath before/after the words (no hard clipped starts/ends)"""
    idx = np.nonzero(np.abs(a) > thr)[0]
    if not len(idx):
        return a
    a = a[max(0, idx[0] - int(pre * SR)): idx[-1] + int(post * SR)].copy()
    f = int(0.03 * SR)
    a[:f] *= np.linspace(0, 1, f)
    a[-int(0.08 * SR):] *= np.linspace(1, 0, int(0.08 * SR))
    return a


def _room_tone(n, seed=0):
    """very quiet pink-ish noise so gaps between lines never drop to digital silence"""
    rng = np.random.default_rng(seed)
    x = rng.normal(0, 1, n).astype(np.float32)
    y = np.cumsum(x) * 0.02
    y -= np.convolve(y, np.ones(2000) / 2000, mode='same')
    y = y / (np.abs(y).max() + 1e-6)
    return y * db(-58)


def assemble(d, lead=0.30, gap_stop=0.30, gap_comma=0.14, tail=0.8):
    """Concatenate lines/NNN.wav with natural pauses (soft trims, short overlaps) -> voice.wav."""
    lines = [l.strip() for l in open(os.path.join(d, 'script.txt')) if l.strip() and not l.startswith('[')]
    clips = [_trim_soft(_load(os.path.join(d, 'lines', f'{i:03d}.wav'))) for i in range(len(lines))]
    # level-match lines so no line suddenly jumps louder/softer
    rms = [np.sqrt((c ** 2).mean()) + 1e-6 for c in clips]
    target = np.median(rms)
    clips = [c * min(2.0, target / r) for c, r in zip(clips, rms)]
    total = int((lead + tail + sum(len(c) / SR + 0.4 for c in clips)) * SR)
    out = np.zeros(total, np.float32)
    t = lead
    spans = []
    for i, (text, a) in enumerate(zip(lines, clips)):
        s0 = int(t * SR)
        out[s0:s0 + len(a)] += a
        # spans mark the spoken part (soft trim added ~0.12 s before / 0.22 s after)
        spans.append((t + 0.10, t + len(a) / SR - 0.18, text))
        g = gap_stop if text[-1] in '.!?' else gap_comma
        t += len(a) / SR - 0.10 + g          # breaths overlap slightly -> continuous flow
    end = int((t + tail) * SR)
    v = out[:end]
    v = v + _room_tone(len(v))
    v = v / max(1e-6, np.abs(v).max()) * 0.89
    sf.write(os.path.join(d, 'voice.wav'), v, SR)
    return spans


def word_times(d, spans, model='base.en'):
    """Whisper word timestamps per line (offset into the assembled voice); proportional fallback."""
    words = []
    try:
        import whisper
        m = whisper.load_model(model)
    except Exception as e:
        print('whisper unavailable, proportional timing:', e)
        m = None
    for i, (t0, t1, text) in enumerate(spans):
        got = []
        if m is not None:
            a = _trim_soft(_load(os.path.join(d, 'lines', f'{i:03d}.wav')))
            a16 = np.interp(np.linspace(0, len(a) - 1, int(len(a) * 16000 / SR)), np.arange(len(a)), a).astype(np.float32)
            r = m.transcribe(a16, word_timestamps=True, language='en')
            for seg in r['segments']:
                for w in seg['words']:
                    got.append((t0 - 0.10 + max(0.0, float(w['start'])), t0 - 0.10 + float(w['end']), w['word'].strip()))
            print(i, repr(r['text']))
        ws = text.split()
        if len(got) > len(ws):
            got = got[:len(ws)]
        if len(got) == len(ws):
            # keep script spelling (numerals etc. are fixed in captions separately), whisper times
            got = [(a, b, w) for (a, b, _), w in zip(got, ws)]
        elif not got:
            L = sum(len(w) + 1 for w in ws)
            t = t0
            for w in ws:
                dt = (t1 - t0) * (len(w) + 1) / L
                got.append((t, t + dt, w))
                t += dt
        words.extend(got)
    return words


def timing(d):
    spans = assemble(d)
    words = word_times(d, spans)
    json.dump({'lines': spans, 'words': words}, open(os.path.join(d, 'timing.json'), 'w'), indent=1)
    print(json.dumps(spans, indent=1))
    return spans, words

# ---------------------------------------------------------------- SFX synthesis

def _env(n, a=0.005, r=0.2):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(r, 1e-4))
    return e.astype(np.float32)


def _lp(x, k):
    """cheap one-pole lowpass with per-sample coefficient array or scalar"""
    y = np.zeros_like(x)
    k = np.broadcast_to(np.asarray(k, np.float32), x.shape)
    acc = 0.0
    for i in range(len(x)):
        acc += k[i] * (x[i] - acc)
        y[i] = acc
    return y


def whoosh(dur=0.45, seed=0):
    n = int(dur * SR)
    rng = np.random.default_rng(seed)
    x = rng.normal(0, 1, n).astype(np.float32)
    t = np.linspace(0, 1, n)
    k = 0.02 + 0.25 * np.sin(np.pi * t) ** 2
    y = _lp(x, k) - _lp(x, k * 0.15)
    env = np.sin(np.pi * t) ** 1.6
    return (y * env / (np.abs(y * env).max() + 1e-6) * 0.8).astype(np.float32)


def pop(seed=0):
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    f = 900 * np.exp(-t * 30) + 380
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) * _env(n, 0.002, 0.035) * 0.7).astype(np.float32)


def slam():
    n = int(0.7 * SR)
    t = np.arange(n) / SR
    f = 110 * np.exp(-t * 6) + 42
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.002, 0.22)
    rng = np.random.default_rng(1)
    crack = _lp(rng.normal(0, 1, n).astype(np.float32), 0.35) * _env(n, 0.001, 0.05)
    y = body * 0.9 + crack * 0.6
    return (y / np.abs(y).max() * 0.9).astype(np.float32)


def ding():
    n = int(1.4 * SR)
    t = np.arange(n) / SR
    y = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in
            [(1318, .5, 3.0), (2637, .25, 5), (3951, .12, 7), (1975, .15, 4)])
    return (y * _env(n, 0.002, 2.0) / 1.0 * 0.6).astype(np.float32)


def swish_up():
    return whoosh(0.3, 5)[::-1].copy()


SFX = {'whoosh': whoosh, 'pop': pop, 'slam': slam, 'ding': ding, 'swish': swish_up}


def music(dur, bpm=104, seed=3):
    """Light plucked bed (I-V-vi-IV arpeggio in C), soft and bright."""
    n = int(dur * SR)
    out = np.zeros(n + SR * 2, np.float32)
    beat = 60 / bpm / 2
    chords = [[60, 64, 67, 72], [55, 59, 62, 67], [57, 60, 64, 69], [53, 57, 60, 65]]
    rng = np.random.default_rng(seed)
    i = 0
    t = 0.0
    while t < dur:
        ch = chords[(i // 8) % 4]
        note = ch[[0, 2, 1, 3, 2, 1, 3, 2][i % 8]] + (12 if i % 16 >= 12 else 0)
        f = 440 * 2 ** ((note - 69) / 12)
        m = int(0.5 * SR)
        tt = np.arange(m) / SR
        tone = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt) + 0.1 * np.sin(6 * np.pi * f * tt))
        tone *= np.exp(-tt * 7) * np.minimum(1, tt / 0.003)
        s = int(t * SR)
        out[s:s + m] += tone * (0.55 + 0.1 * rng.random())
        if i % 8 == 0:   # soft bass
            fb = f / 4
            mb = int(beat * 8 * SR)
            tb = np.arange(mb) / SR
            out[s:s + mb] += 0.35 * np.sin(2 * np.pi * fb * tb) * np.exp(-tb * 1.2)
        t += beat
        i += 1
    out = out[:n]
    fo = int(1.5 * SR)
    out[-fo:] *= np.linspace(1, 0, fo)
    return out / (np.abs(out).max() + 1e-6)


def db(x):
    return 10 ** (x / 20)


SFX_DIR = os.path.join(os.path.dirname(__file__), '..', 'assets', 'sfx')
SFX_FILES = {'pop': 'pop.mp3', 'impact': 'impact.mp3', 'ding': 'ding.mp3', 'pencil': 'pencil.mp3',
             'bubble': 'pop_bubble.mp3', 'plane': 'plane_flyby.mp3', 'waves': 'waves.mp3', 'boing': 'boing.mp3',
             'trombone': 'trombone.mp3', 'dig': 'dig.mp3', 'shovel': 'shovel_stab.mp3', 'rumble': 'rumble.mp3',
             'splash': 'splash.mp3', 'lava': 'lava.mp3', 'click': 'click.mp3', 'firewhoosh': 'fire_whoosh.mp3'}
BEDS = {'drone': 'drone_room_tone.mp3'}
MUSIC_FILE = 'music_secret_garden.mp3'


def _decode(path):
    import subprocess
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32).copy()
    return a / (np.abs(a).max() + 1e-6)


def mix(d, events, dur, out='mix.wav', music_db=-30, sfx_db=-24, music_start=0.0, mute=(), beds=(), duck_db=-9):
    """Voice on top; Mixkit music bed and SFX very quiet underneath (no transition sounds).
    events: [(t, 'pop'|'impact'|'ding'|'pencil')]. Run assets/sfx/get_mixkit.sh first."""
    v = _load(os.path.join(d, 'voice.wav'))
    n = int(dur * SR) + SR
    bus = np.zeros(n, np.float32)
    bus[:min(n, len(v))] += v[:n]
    mpath = os.path.join(SFX_DIR, MUSIC_FILE)
    if os.path.exists(mpath):
        m = _decode(mpath)[int(music_start * SR):][:n]
        fi, fo = int(0.6 * SR), int(1.8 * SR)
        m[:fi] *= np.linspace(0, 1, fi)
        end = min(len(m), int(dur * SR))
        m[end - fo:end] *= np.linspace(1, 0, fo)
        m[end:] = 0
        # mute windows: music fades out (1.2 s) and back in (1.5 s), e.g. for a somber passage
        g = np.ones(len(m), np.float32)
        tt = np.arange(len(m)) / SR
        for (a0, a1) in mute:
            down = np.clip((tt - (a0 - 1.2)) / 1.2, 0, 1)
            up = np.clip((tt - a1) / 1.5, 0, 1)
            g = np.minimum(g, np.maximum(db(duck_db), 1 - down + up))   # duck, never fully silent
        bus[:len(m)] += m * g * db(music_db)
    # ambient beds (e.g. a very quiet low drone), faded in/out over 1 s
    for (b0, b1, kind, bdb) in beds:
        p = os.path.join(SFX_DIR, BEDS[kind])
        if not os.path.exists(p):
            continue
        bsnd = _decode(p)
        L_ = int((b1 - b0) * SR)
        bsnd = np.resize(bsnd, L_)
        f = min(int(1.0 * SR), L_ // 3)
        bsnd[:f] *= np.linspace(0, 1, f)
        bsnd[-f:] *= np.linspace(1, 0, f)
        i0 = int(b0 * SR)
        e = min(n, i0 + L_)
        bus[i0:e] += bsnd[:e - i0] * db(bdb)
    cache = {}
    for ev in events:
        t, kind = ev[0], ev[1]
        off = ev[2] if len(ev) > 2 else 0.0
        if kind not in SFX_FILES:
            continue
        if kind not in cache:
            p = os.path.join(SFX_DIR, SFX_FILES[kind])
            cache[kind] = _decode(p) if os.path.exists(p) else np.zeros(1, np.float32)
        snd = cache[kind] * db(sfx_db + off)
        if len(snd) > 3 * SR:
            snd = snd[:3 * SR].copy()
            snd[-SR:] *= np.linspace(1, 0, SR)
        i = int(t * SR)
        if i < n:
            e = min(n, i + len(snd))
            bus[i:e] += snd[:e - i]
    peak = np.abs(bus).max()
    if peak > 0.98:
        bus *= 0.98 / peak
    sf.write(os.path.join(d, out), bus[:int(dur * SR)], SR)
    return os.path.join(d, out)


if __name__ == '__main__':
    if sys.argv[1] == 'timing':
        timing(sys.argv[2])

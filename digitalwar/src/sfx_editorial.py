"""Reusable sound design for the editorial red-on-white style: narration + sound effects only (no music), matched to the
reference's sound: a short airy rising swoosh as each big serif word lands, a light explainer pop for icons and numbers,
soft air whooshes when image cards arrive, a fast whoosh on the red smear.

    python3 sfx_editorial.py <module>      # e.g. dw2 -> ../out/<module>_sfx_mix.wav and ../out/<module>_master.wav
The module must expose CH (chunks with t0, big_w, cards, smear, badge, huge), END_T0, DUR, ROOT.
"""
import importlib
import os
import subprocess
import sys

import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SR = 48000
SFX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'sfx')
# (file, peak time inside the file)
SWOOSH = [('175.wav', 0.44), ('3115.wav', 0.09)]
POP = ('3005.wav', 0.01)
ICON = ('2357.wav', 0.22)
AIR = ('1489.wav', 0.70)
FAST = ('1490.wav', 0.70)
VO_AF = ('highpass=f=75,lowpass=f=15000,equalizer=f=250:t=q:w=1.2:g=-2,equalizer=f=3200:t=q:w=1.0:g=2,'
         'equalizer=f=7000:t=q:w=2.0:g=-1.5,acompressor=threshold=-30dB:ratio=3:attack=6:release=100:makeup=10,'
         'alimiter=limit=0.9')


def rd(path, af=None):
    cmd = ['ffmpeg', '-v', 'error', '-i', path]
    if af:
        cmd += ['-af', af]
    cmd += ['-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()


def db(d):
    return 10 ** (d / 20)


def build(mod_name, voice_path):
    D = importlib.import_module(mod_name)
    ns = int(D.DUR * SR)
    bus = np.zeros((ns, 2), np.float32)
    cache = {}

    def put(item, peak_at, gain_db, pan=0.0):
        name, pk = item
        if name not in cache:
            cache[name] = rd(os.path.join(SFX, name))
        x = cache[name]
        a = int((peak_at - pk) * SR)
        s0 = max(0, -a)
        a = max(0, a)
        b = min(ns, a + len(x) - s0)
        if b <= a:
            return
        gl, gr = np.cos((pan + 1) * np.pi / 4) * np.sqrt(2), np.sin((pan + 1) * np.pi / 4) * np.sqrt(2)
        seg = x[s0:s0 + b - a] * db(gain_db)
        bus[a:b, 0] += seg[:, 0] * gl
        bus[a:b, 1] += seg[:, 1] * gr

    log = []
    k = 0
    seen = set()
    for c in D.CH:
        g = c.get('cards')
        if g and g not in seen:                               # cards fade up: soft air whoosh
            seen.add(g)
            put(AIR, c['t0'] + 0.18, -27, pan=-0.15)
            log.append((c['t0'] + 0.18, 'air (cards)'))
        if c.get('smear'):                                     # red smear
            put(FAST, c['t0'] + 0.05, -21, pan=0.2)
            log.append((c['t0'] + 0.05, 'fast whoosh (smear)'))
        for disp, ts in c['big_w']:
            if c.get('huge') or len(c['big_w']) > 1:           # numbers and swaps: light pop + small swoosh
                put(POP, ts + 0.02, -17)
                log.append((ts, 'pop (' + disp + ')'))
            put(SWOOSH[k % 2], ts + 0.02, -24 if k % 2 == 0 else -22, pan=(-0.25 if k % 2 else 0.25))
            log.append((ts, 'swoosh (' + disp + ')'))
            k += 1
        if c.get('badge'):
            put(ICON, c['big_w'][0][1] + 0.5, -18, pan=0.35)
            log.append((c['big_w'][0][1] + 0.5, 'icon pop (badge)'))
    put(SWOOSH[0], D.END_T0 + 0.47, -22)
    put(FAST, D.END_T0 + 0.05, -24)
    voice = rd(voice_path, af=VO_AF)
    v = np.zeros((ns, 2), np.float32)
    v[:min(ns, len(voice))] = voice[:ns]
    v *= db(-1.0) / (np.abs(v).max() + 1e-9)
    mix = v + bus
    mix *= db(-1.5) / (np.abs(mix).max() + 1e-9)
    out = os.path.join(D.ROOT, 'out', f'{mod_name}_sfx_mix.wav')
    sf.write(out, mix, SR, subtype='PCM_24')
    return out, log


def master(mix_path, out_path):
    """-14 LUFS integrated, true peak checked after AAC encoding (high-pass at 28 Hz stops AAC overshoot)."""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', mix_path, '-af', 'loudnorm=print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    i_ = float(r.split('"input_i" : "')[1].split('"')[0])
    g = -14 - i_ + 0.1
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mix_path, '-af',
                    f'highpass=f=28:poles=2,volume={g:.2f}dB,alimiter=limit=0.7:attack=3:release=60:level=disabled,'
                    'aresample=192000,alimiter=limit=0.72:attack=1:release=40:level=disabled,aresample=48000',
                    '-c:a', 'pcm_s24le', out_path], check=True)
    return out_path


if __name__ == '__main__':
    mod = sys.argv[1]
    D = importlib.import_module(mod)
    voice = sys.argv[2] if len(sys.argv) > 2 else os.path.join(D.ROOT, 'audio', 'voice_raw.wav')
    mix, log = build(mod, voice)
    m = master(mix, os.path.join(D.ROOT, 'out', f'{mod}_master.wav'))
    for t, s in log:
        print(f'{t:6.2f}s  {s}')
    print('->', m)

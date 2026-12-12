"""Audio post: voice chain + SFX cue sheet + music bed with ducking + reference loudness master.

Targets measured on the 7 references (SOUND_DESIGN_GUIDE.md):
  integrated -14.6 LUFS, true peak <= -1.0 dBTP, LRA 2-4 LU, near-mono (side/mid -24 dB),
  music bed ~18 dB under the voice while speaking (ducked), rises ~6 dB in gaps, whoosh on every dive.

usage: python3 tools/mix.py projects/<p> build/<p>/cues.json out.wav [--music file --music-offset s]
"""
import sys, os, json, subprocess, argparse
import numpy as np, soundfile as sf
import pyloudnorm as pyln

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000
LIB = json.load(open(os.path.join(ROOT, 'assets', 'sfx', 'library.json')))


def decode(path, sr=SR):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(sr), '-'])
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def ffilter(x, af):
    p_in, p_out = '/tmp/_mix_in.wav', '/tmp/_mix_out.wav'
    sf.write(p_in, x, SR, subtype='FLOAT')
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', p_in, '-af', af, '-ar', str(SR), '-ac', '2', '-c:a', 'pcm_f32le', p_out])
    return sf.read(p_out, dtype='float32')[0]


def db(g):
    return 10 ** (g / 20)


def envelope(mono, att=0.015, rel=0.30):
    """peak follower (s) -> 0..1 speech activity"""
    a, r = np.exp(-1 / (att * SR)), np.exp(-1 / (rel * SR))
    x = np.abs(mono); e = np.zeros_like(x); v = 0.0
    # vectorise by blocks of 256 for speed
    blk = 256; out = np.zeros(len(x) // blk + 1, np.float32)
    for i in range(0, len(x), blk):
        pk = x[i:i + blk].max()
        v = pk + (v - pk) * (a ** blk if pk > v else r ** blk)
        out[i // blk] = v
    return np.repeat(out, blk)[:len(x)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project'); ap.add_argument('cues'); ap.add_argument('out')
    ap.add_argument('--music', default=os.path.join(ROOT, 'assets', 'music', 'Local_Forecast_-_Elevator.mp3'))
    ap.add_argument('--music-offset', type=float, default=12.0)
    ap.add_argument('--music-db', type=float, default=-35.5)   # user preference (2026-12): bed 15 dB below the old -20.5 default
    ap.add_argument('--duck-db', type=float, default=-6.5)
    ap.add_argument('--sfx-lufs', type=float, default=-31.0)   # SFX bus loudness (voice is -17): user feedback, SFX must stay in the background
    a = ap.parse_args()
    cues = json.load(open(a.cues)); dur = cues['duration'] + 0.35
    N = int(dur * SR)
    # ---------------- voice chain ----------------
    v = decode(os.path.join(a.project, 'audio', 'voice_raw.wav'))
    v = ffilter(v, 'highpass=f=85,lowpass=f=15500,equalizer=f=220:t=q:w=1.2:g=-2,equalizer=f=3200:t=q:w=1.0:g=2.5,'
                   'equalizer=f=9000:t=h:w=1:g=1.5,deesser=i=0.35:m=0.5:f=0.5,'
                   'acompressor=threshold=-21dB:ratio=3.2:attack=4:release=70:makeup=4dB,'
                   'acompressor=threshold=-10dB:ratio=6:attack=1:release=40')
    voice = np.zeros((N, 2), np.float32); voice[:min(N, len(v))] = v[:N]
    # normalise voice to a fixed working level (-17 LUFS) before balancing
    m = pyln.Meter(SR); voice *= db(-17 - m.integrated_loudness(voice))
    # ---------------- SFX ----------------
    sfx = np.zeros((N, 2), np.float32)
    cache = {}
    for c in cues['sfx']:
        role = LIB['roles'][c['s']]
        if role['file'] not in cache:
            cache[role['file']] = decode(os.path.join(ROOT, 'assets', 'sfx', 'mixkit', role['file']))
        x = cache[role['file']]
        x = x[int(role.get('trim', 0) * SR):]
        if role.get('max'): x = x[:int(role['max'] * SR)]
        fl = int(0.03 * SR); x = x.copy(); x[-fl:] *= np.linspace(1, 0, fl)[:, None]
        g = db(c['g'] + role.get('gain', 0))
        pan = c.get('pan', role.get('pan', 0.0))
        st = int((c['t'] + role.get('lead', 0)) * SR)
        if st >= N: continue
        st0 = max(st, 0); x = x[st0 - st:]
        n = min(len(x), N - st0)
        L, R = np.cos((pan + 1) * np.pi / 4) * np.sqrt(2), np.sin((pan + 1) * np.pi / 4) * np.sqrt(2)
        sfx[st0:st0 + n, 0] += x[:n, 0] * g * L
        sfx[st0:st0 + n, 1] += x[:n, 1] * g * R
    # SFX bus: gentle treble cut (no harsh highs), dip under the voice, fixed bus loudness well below the narrator
    if np.abs(sfx).max() > 0:
        sfx = ffilter(sfx, 'lowpass=f=7000:p=1,highpass=f=60')
        env_v = envelope(voice.mean(1))
        act_v = np.clip(env_v / (np.percentile(env_v[env_v > 1e-4], 60) + 1e-9), 0, 1)
        sfx *= db(-4.0 * act_v)[:, None]
        sl = m.integrated_loudness(sfx)
        if np.isfinite(sl): sfx *= db(a.sfx_lufs - sl)
    # ---------------- music bed + ducking ----------------
    mu = decode(a.music)[int(a.music_offset * SR):][:N]
    if len(mu) < N: mu = np.pad(mu, ((0, N - len(mu)), (0, 0)))
    fi, fo = int(0.25 * SR), int(0.9 * SR)
    mu[:fi] *= np.linspace(0, 1, fi)[:, None]; mu[-fo:] *= np.linspace(1, 0, fo)[:, None]
    mid, side = (mu[:, 0] + mu[:, 1]) / 2, (mu[:, 0] - mu[:, 1]) / 2
    mu = np.stack([mid + side * 0.35, mid - side * 0.35], 1)            # narrow image like the references
    mu = ffilter(mu, 'highpass=f=45,equalizer=f=2500:t=q:w=1.4:g=-2.5')  # carve space for the voice
    mu *= db(a.music_db - m.integrated_loudness(mu) - 17 + 17)
    env = envelope(voice.mean(1))
    act = np.clip(env / (np.percentile(env[env > 1e-4], 60) + 1e-9), 0, 1)
    mu *= db(a.duck_db * act)[:, None]
    # ---------------- sum + master ----------------
    mix = voice + sfx + mu
    # near-mono master like the references (side ~ -24 dB under mid)
    mid, side = (mix[:, 0] + mix[:, 1]) / 2, (mix[:, 0] - mix[:, 1]) / 2
    side *= 0.22
    mix = np.stack([mid + side, mid - side], 1).astype(np.float32)
    mix = ffilter(mix, 'alimiter=limit=0.89:attack=3:release=50:level=disabled')
    L = m.integrated_loudness(mix); mix *= db(-14.6 - L)
    mix = ffilter(mix, 'alimiter=limit=0.87:attack=2:release=40:level=disabled')    # ~ -1.2 dBTP ceiling
    mix *= db(-14.6 - m.integrated_loudness(mix))
    sf.write(a.out, mix, SR, subtype='PCM_24')
    # report
    up = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', a.out, '-af', 'ebur128=peak=true', '-f', 'null', '-'], stderr=subprocess.STDOUT)
    rep = subprocess.run(['ffmpeg', '-nostats', '-i', a.out, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    summ = rep[rep.rfind('Summary:'):]
    print(summ)
    stems = {'voice': voice, 'sfx': sfx, 'music': mu}
    for k, x in stems.items():
        print(k, 'LUFS %.1f' % m.integrated_loudness(x + 1e-9))


if __name__ == '__main__':
    main()

"""Pick the best take per line, trim silences, place lines with planned gaps, polish (EQ, de-ess, compression,
-14 LUFS) and write vo.wav + timing.json (line starts and word times).
usage: python3 assemble_vo.py project_dir"""
import sys, os, json, subprocess, numpy as np, soundfile as sf
P = sys.argv[1]; T = os.path.join(P, 'vo_takes')
rep = json.load(open(os.path.join(T, 'report.json')))
cfg = json.load(open(os.path.join(P, 'vo_plan.json')))   # {"lead":0.3, "gap":0.22, "after":{"3":0.9}, "tail":0.4, "pick":{"2":"002_0"}}
lines = [l.strip() for l in open(os.path.join(P, 'lines.txt')) if l.strip()]
SR = 24000
out, timing, t = [], dict(lines=[], words=[]), cfg.get('lead', 0.3)
out.append(np.zeros(int(t * SR), np.float32))
for i, txt in enumerate(lines):
    takes = {k: v for k, v in rep.items() if v['line'] == i}
    if str(i) in cfg.get('pick', {}):
        key = cfg['pick'][str(i)]
    else:
        key = min(takes, key=lambda k: (takes[k]['wer'], abs(len(txt.split()) / max(0.5, takes[k]['dur']) - 3.4)))
    a, sr = sf.read(os.path.join(T, key + '.wav'), dtype='float32')
    if a.ndim > 1: a = a.mean(1)
    assert sr == SR, sr
    # trim silence (20 ms frames below -45 dBFS), keep 40 ms margins
    fr = int(0.02 * SR); e = np.array([np.sqrt(np.mean(a[j:j + fr] ** 2) + 1e-12) for j in range(0, len(a), fr)])
    on = np.where(20 * np.log10(e) > -45)[0]
    s0 = max(0, on[0] * fr - int(0.04 * SR)); s1 = min(len(a), (on[-1] + 1) * fr + int(0.06 * SR))
    a = a[s0:s1]
    # fade edges
    n = int(0.01 * SR); a[:n] *= np.linspace(0, 1, n); a[-n:] *= np.linspace(1, 0, n)
    off = t - s0 / SR
    timing['lines'].append(dict(i=i, text=txt, take=key, t0=round(t, 3), t1=round(t + len(a) / SR, 3)))
    for w in takes[key]['words']:
        timing['words'].append(dict(w=w['w'], t0=round(w['s'] + off, 3), t1=round(w['e'] + off, 3), line=i))
    out.append(a); t += len(a) / SR
    g = cfg.get('after', {}).get(str(i), cfg.get('gap', 0.22))
    out.append(np.zeros(int(g * SR), np.float32)); t += g
out.append(np.zeros(int(cfg.get('tail', 0.4) * SR), np.float32))
raw = os.path.join(P, 'vo_raw.wav'); sf.write(raw, np.concatenate(out), SR)
timing['dur'] = round(t + cfg.get('tail', 0.4), 3)
ws = []
for x in timing['words']:      # whisper splits numbers like '43' ',000'
    if ws and x['w'].startswith(',') and x['line'] == ws[-1]['line']:
        ws[-1]['w'] += x['w']; ws[-1]['t1'] = x['t1']
    else:
        ws.append(x)
timing['words'] = ws
json.dump(timing, open(os.path.join(P, 'timing.json'), 'w'), indent=1)
# polish: rumble cut, gentle presence + air, de-ess, 2-stage compression, loudness -14 LUFS / -1.5 dBTP
af = ('highpass=f=75,equalizer=f=220:t=q:w=1.2:g=-1.5,equalizer=f=3200:t=q:w=1.0:g=2.0,'
      'highshelf=f=9000:g=1.5,deesser=i=0.35,acompressor=threshold=-20dB:ratio=3:attack=6:release=90:makeup=2,'
      'acompressor=threshold=-10dB:ratio=6:attack=2:release=50,loudnorm=I=-14:TP=-1.5:LRA=7')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', raw, '-af', af, '-ar', '48000', os.path.join(P, 'vo.wav')], check=True)
print('dur', timing['dur'], [(l['i'], l['take'], l['t0']) for l in timing['lines']])

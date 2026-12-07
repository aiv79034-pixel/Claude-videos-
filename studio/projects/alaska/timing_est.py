"""Estimated timing until the real voice exists: 3.4 words/s, +0.30 s after . ? !, +0.12 after , ...
Writes timing.json: lines [{text,t0,t1,words:[{w,t0,t1}]}]. Captions keep numerals; speech rate uses spoken words."""
import json, re, sys
SPOKEN = {'1867': 'eighteen sixty seven', '1700s': 'seventeen hundreds', '1850s': 'eighteen fifties',
          '7.2': 'seven point two', '1968': 'nineteen sixty eight'}
def syl(w):
    w = w.lower(); w = SPOKEN.get(w.strip('.,?!:;"'), w)
    return sum(max(1, len(re.findall(r'[aeiouy]+', x))) for x in w.split())
t = 0.15; out = []
for ln in open('script.txt').read().strip().split('\n'):
    ws = ln.split(); words = []
    for w in ws:
        d = 0.105 + 0.155 * syl(w)          # ~3.4 words/s on average
        if '...' in w: d += 0.35
        words.append(dict(w=w, t0=round(t, 3), t1=round(t + d, 3))); t += d
        if w[-1] in ',:' : t += 0.12
    out.append(dict(text=ln, t0=words[0]['t0'], t1=words[-1]['t1'], words=words)); t += 0.30
json.dump(dict(lines=out, dur=round(t + 0.6, 2)), open('timing.json', 'w'), indent=1)
print('duration %.1fs, %d words, %.2f w/s' % (t, sum(len(l['words']) for l in out), sum(len(l['words']) for l in out) / t))

"""Captions: script words aligned to Whisper word times -> reference-style chunks.

Reference rules (measured): 1-3 words per chunk (avg 2.4), break after punctuation, a chunk stays until the
next one starts (hard swap), max gap fill 0.6 s, keep sentence punctuation as written.
Writes projects/<p>/audio/captions.json and script_words.json (every script word with t0/t1).
usage: python3 tools/captions.py projects/<p>
"""
import sys, os, json, re, difflib

P = sys.argv[1]
lines = json.load(open(os.path.join(P, 'audio', 'lines.json')))
wh = json.load(open(os.path.join(P, 'audio', 'words.json')))
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())

sw = []
for L in lines:
    for tok in L['text'].split():
        sw.append({'w': tok, 'line': L['line'], 'lt0': L['t0'], 'lt1': L['t1']})
a = [norm(x['w']) for x in sw]
b = [norm(x['w']) for x in wh]
sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
for blk in sm.get_matching_blocks():
    for k in range(blk.size):
        sw[blk.a + k]['t0'] = wh[blk.b + k]['t0']; sw[blk.a + k]['t1'] = wh[blk.b + k]['t1']
# clamp to the line spans (synth timing is exact; whisper can drift) and interpolate unmatched words
for x in sw:
    if 't0' in x:
        x['t0'] = min(max(x['t0'], x['lt0']), x['lt1']); x['t1'] = min(max(x['t1'], x['t0'] + 0.05), x['lt1'])
for i, x in enumerate(sw):
    if 't0' not in x:
        j = i - 1
        prev = sw[j]['t1'] if j >= 0 and 't1' in sw[j] and sw[j]['line'] == x['line'] else x['lt0']
        k = i + 1
        while k < len(sw) and 't0' not in sw[k]: k += 1
        nxt = sw[k]['t0'] if k < len(sw) and sw[k]['line'] == x['line'] else x['lt1']
        n = k - i + 1
        x['t0'] = prev + (nxt - prev) * (1 / n) * 0.1; x['t1'] = prev + (nxt - prev) / n
# chunking
chunks, cur = [], []
def flush():
    if cur:
        chunks.append({'text': ' '.join(c['w'] for c in cur), 't0': cur[0]['t0'], 'line': cur[0]['line']})
        cur.clear()
for i, x in enumerate(sw):
    if cur and (x['line'] != cur[0]['line']): flush()
    cur.append(x)
    if re.search(r'[,.?!;:]$', x['w']) or len(cur) >= 3 or (len(cur) == 2 and len(''.join(c['w'] for c in cur)) > 16):
        flush()
flush()
for i, c in enumerate(chunks):
    end_line = max(x['t1'] for x in sw if x['line'] == c['line'])
    nxt = chunks[i + 1]['t0'] if i + 1 < len(chunks) else end_line + 0.6
    c['t1'] = round(min(nxt, max(end_line + 0.6, c['t0'] + 0.4)) if (i + 1 < len(chunks) and chunks[i + 1]['line'] != c['line']) else nxt, 3)
    c['t0'] = round(c['t0'] - 0.03, 3)   # appear a frame before the word
# merge flashes shorter than 0.3 s into the following chunk of the same line
i = 0
while i < len(chunks) - 1:
    c, n = chunks[i], chunks[i + 1]
    if c['t1'] - c['t0'] < 0.3 and n['line'] == c['line']:
        n['text'] = c['text'] + ' ' + n['text']; n['t0'] = c['t0']; chunks.pop(i)
    else:
        i += 1
json.dump(chunks, open(os.path.join(P, 'audio', 'captions.json'), 'w'), indent=1)
json.dump([{k: x[k] for k in ('w', 't0', 't1', 'line')} for x in sw], open(os.path.join(P, 'audio', 'script_words.json'), 'w'), indent=1)
for c in chunks: print('%6.2f %6.2f  %s' % (c['t0'], c['t1'], c['text']))

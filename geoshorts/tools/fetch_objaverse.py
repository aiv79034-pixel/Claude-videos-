"""Sketchfab models through the public Objaverse copy (Hugging Face); works when the Sketchfab API is down. CC-BY / CC0 only; credits go to assets/models/CREDITS.json.
usage: python3 tools/fetch_objaverse.py name=<uid> ...  -> build/models/<name>.glb     Search index: all 160 metadata files (name, tags, licence, animations, likes), see the skill."""
import sys, json, gzip, os, urllib.request, concurrent.futures as cf
B = 'https://huggingface.co/datasets/allenai/objaverse/resolve/main/'; C = 'build/_objaverse'; os.makedirs(C, exist_ok=True); os.makedirs('build/models', exist_ok=True)
def get(p):
    f = os.path.join(C, p.replace('/', '_'))
    if not os.path.exists(f): d = urllib.request.urlopen(B + p, timeout=300).read(); open(f + '.t', 'wb').write(d); os.rename(f + '.t', f)
    return f
P = json.load(gzip.open(get('object-paths.json.gz'))); CR = 'assets/models/CREDITS.json'; J = json.load(open(CR))
def one(a):
    n, u = a.split('=')
    try:
        p = P[u]; m = json.load(gzip.open(get('metadata/' + p.split('/')[1] + '.json.gz')))[u]
        if m['license'] not in ('by', 'cc0'): return n, None, 'licence ' + m['license']
        f = f'build/models/{n}.glb'
        if not os.path.exists(f): d = urllib.request.urlopen(B + p, timeout=600).read(); open(f + '.t', 'wb').write(d); os.rename(f + '.t', f)
        return n, dict(title=m['name'], author=m['user']['displayName'], license={'by': 'CC Attribution', 'cc0': 'CC0'}[m['license']], source='https://sketchfab.com/3d-models/' + u, uid=u), f"{os.path.getsize(f) >> 10} kB, animations {m.get('animationCount')}"
    except Exception as e: return n, None, repr(e)[:120]
for n, c, s in cf.ThreadPoolExecutor(4).map(one, sys.argv[1:]):
    print(n, s, c and c['title'], flush=True)
    if c: J[n] = c
json.dump(J, open(CR, 'w'), indent=1, ensure_ascii=False)

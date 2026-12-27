"""Download CC models from Sketchfab as .glb into build/models/ (not committed) and note author + licence in assets/models/CREDITS.json.
usage: python3 tools/fetch_models.py name=uid [name=uid ...]     (the API token is added by the proxy; no key in the code)"""
import sys, json, os, urllib.request, concurrent.futures as cf
API = 'https://api.sketchfab.com/v3/models/'; os.makedirs('build/models', exist_ok=True); CR = 'assets/models/CREDITS.json'
def get(u): return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'geo-shorts-tool'}), timeout=90))
def one(a):
    n, uid = a.split('='); f = f'build/models/{n}.glb'
    try:
        m = get(API + uid); d = get(API + uid + '/download')
        if not os.path.exists(f):
            open(f + '.tmp', 'wb').write(urllib.request.urlopen(d['glb']['url'], timeout=600).read()); os.rename(f + '.tmp', f)
        return n, dict(title=m['name'], author=m['user']['displayName'], license=m['license']['label'], source='https://sketchfab.com/3d-models/' + uid, uid=uid), os.path.getsize(f) >> 10
    except Exception as e: return n, None, repr(e)[:160]
C = json.load(open(CR))
with cf.ThreadPoolExecutor(5) as ex:
    for n, c, s in ex.map(one, sys.argv[1:]):
        print(n, s, c and (c['title'], c['license']))
        if c: C[n] = c
json.dump(C, open(CR, 'w'), indent=1, ensure_ascii=False)

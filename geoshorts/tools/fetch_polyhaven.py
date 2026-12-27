"""Poly Haven assets (CC0). usage: python3 tools/fetch_polyhaven.py model:<id>[=name] ... hdri:<id> ...   models -> build/models/<name>/ (gltf + textures, 2k), HDRIs -> build/hdri/<id>.hdr (4k)"""
import sys, json, os, urllib.request, concurrent.futures as cf
def get(u, t=90): return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'geo-shorts-tool'}), timeout=t).read()
def one(a):
    kind, r = a.split(':'); i, _, n = r.partition('='); n = n or i
    try:
        F = json.loads(get('https://api.polyhaven.com/files/' + i))
        if kind == 'hdri':
            f = f'build/hdri/{n}.hdr'
            if not os.path.exists(f): d = get(F['hdri']['4k']['hdr']['url'], 300); open(f + '.t', 'wb').write(d); os.rename(f + '.t', f)
        else:
            g = F['gltf']; g = g.get('2k', g[sorted(g)[0]])['gltf']; D = f'build/models/{n}'; os.makedirs(D, exist_ok=True); open(f'{D}/scene.gltf', 'wb').write(get(g['url']))
            for p, q in g['include'].items(): f = os.path.join(D, p); os.makedirs(os.path.dirname(f), exist_ok=True); os.path.exists(f) or open(f, 'wb').write(get(q['url'], 200))
        return 'ok ' + a
    except Exception as e: return f'FAILED {a} {e!r}'[:200]
os.makedirs('build/hdri', exist_ok=True)
with cf.ThreadPoolExecutor(5) as ex: [print(r, flush=True) for r in ex.map(one, sys.argv[1:])]

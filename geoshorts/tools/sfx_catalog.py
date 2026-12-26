"""Build the licensed SFX library from Mixkit category pages (Mixkit Sound Effects Free License:
free for commercial and personal use, no attribution required - https://mixkit.co/license/#sfxFree).

usage: python3 tools/sfx_catalog.py whoosh pop cartoon swoosh transition water clock impact magic ...
Downloads previews (the files Mixkit serves for download) to assets/sfx/mixkit/ and maintains
assets/sfx/mixkit/catalog.json with id, title, category, duration and source page per file.
"""
import sys, os, re, json, html, urllib.request, subprocess, concurrent.futures as cf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets', 'sfx', 'mixkit')
os.makedirs(OUT, exist_ok=True)
CAT = os.path.join(OUT, 'catalog.json')
cat = json.load(open(CAT)) if os.path.exists(CAT) else {}
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) geoshorts-asset-fetch'}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()


def slug(s):
    return re.sub(r'[^a-z0-9]+', '_', s.lower()).strip('_')[:50]


def parse(page, category):
    items = []
    for m in re.finditer(r'data-audio-player-preview-url-value="([^"]+)"\s+data-audio-player-item-id-value="(\d+)"', page):
        url, iid = m.group(1), m.group(2)
        tail = page[m.end(): m.end() + 6000]
        t = re.search(r'item-grid-card__title[^>]*>\s*([^<]+?)\s*<', tail)
        title = html.unescape(t.group(1)) if t else f'sfx {iid}'
        items.append({'id': iid, 'title': title, 'category': category, 'preview': url,
                      'page': f'https://mixkit.co/free-sound-effects/{category}/',
                      'license': 'Mixkit Sound Effects Free License (commercial use, no attribution required)'})
    return items


def dur(p):
    try:
        return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]).strip())
    except Exception:
        return None


def fetch(it):
    fn = f"{slug(it['title'])}_{it['id']}.mp3"
    p = os.path.join(OUT, fn)
    if not os.path.exists(p):
        open(p, 'wb').write(get(it['preview']))
    it['file'] = fn; it['duration'] = dur(p)
    return it


if __name__ == '__main__':
    for c in sys.argv[1:]:
        for page in [f'https://mixkit.co/free-sound-effects/{c}/', f'https://mixkit.co/free-sound-effects/{c}/?page=2']:
            try:
                items = parse(get(page).decode('utf8', 'ignore'), c)
            except Exception as e:
                print('page fail', page, e); continue
            with cf.ThreadPoolExecutor(8) as ex:
                for it in ex.map(fetch, items):
                    cat.setdefault(it['id'], it)
        print(c, sum(1 for v in cat.values() if v['category'] == c))
    json.dump(cat, open(CAT, 'w'), indent=1)
    print('total', len(cat))

"""Tiny Wikimedia Commons helper (search + download with licence info), polite retries."""
import json, time, urllib.request, urllib.parse, sys
UA = {'User-Agent': 'MapVideoStudio/1.0 (educational map videos; contact via repo)'}
def get(url, tries=8):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40).read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and i < tries - 1:
                time.sleep(3 * (i + 1)); continue
            raise
def api(**p):
    p.update(format='json'); return json.loads(get('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(p)))
def search(q, n=6, width=900):
    r = api(action='query', generator='search', gsrsearch='filetype:bitmap ' + q, gsrnamespace=6, gsrlimit=n,
            prop='imageinfo', iiprop='url|size|extmetadata', iiurlwidth=width)
    out = []
    for pg in sorted(r.get('query', {}).get('pages', {}).values(), key=lambda x: x['index']):
        ii = pg['imageinfo'][0]; em = ii.get('extmetadata', {})
        out.append(dict(title=pg['title'], w=ii['width'], h=ii['height'], lic=em.get('LicenseShortName', {}).get('value'),
                        artist=em.get('Artist', {}).get('value', '')[:80], thumb=ii.get('thumburl'), page=ii.get('descriptionurl')))
    return out

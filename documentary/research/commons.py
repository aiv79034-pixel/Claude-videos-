"""Polite Wikimedia Commons client: generic UA, 2 s spacing, exponential backoff on 429."""
import json, urllib.request, urllib.parse, time
UA = {"User-Agent": "DocEditTest/1.0 (archival research script)"}
_last = [0.0]
def api(**kw):
    kw["format"] = "json"
    for attempt in range(7):
        wait = 2.0 - (time.time() - _last[0])
        if wait > 0: time.sleep(wait)
        _last[0] = time.time()
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(
                "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(kw), headers=UA), timeout=30))
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
            time.sleep(10 * 2 ** attempt)
    raise RuntimeError("rate limited")

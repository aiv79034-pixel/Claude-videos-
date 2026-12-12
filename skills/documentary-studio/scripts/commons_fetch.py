"""Polite Wikimedia Commons search + download (public-domain/CC0/CC-BY archival images).
  python commons_fetch.py search "Adam Weishaupt portrait"          -> titles, size, licence
  python commons_fetch.py get "<File title without File:>" <out.jpg> [width]
Uses standard thumbnail widths (960/1280/1920) on upload.wikimedia.org - Commons rate-limits large originals (HTTP 429):
the script backs off and retries. Record every file in ASSET_LICENSES.csv. Avoid CC BY-SA in videos unless the user accepts share-alike."""
import sys, json, time, hashlib, urllib.parse, urllib.request
UA = {"User-Agent": "DocStudioArchive/1.0 (archival research script)"}


def api(**p):
    p.update(format="json")
    for k in range(6):
        try: return json.load(urllib.request.urlopen(urllib.request.Request("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(p), headers=UA), timeout=60))
        except Exception: time.sleep(15 * (k + 1))
    return {}


def search(q):
    d = api(action="query", generator="search", gsrsearch=q, gsrnamespace=6, gsrlimit=10, prop="imageinfo", iiprop="size|extmetadata", iiextmetadatafilter="LicenseShortName|DateTimeOriginal")
    for p in (d.get("query", {}).get("pages", {}) or {}).values():
        ii = p["imageinfo"][0]; m = ii.get("extmetadata", {})
        print(p["title"][5:], ii["width"], ii["height"], m.get("LicenseShortName", {}).get("value"))


def get(title, out, width=1280):
    n = title.replace(" ", "_"); h = hashlib.md5(n.encode()).hexdigest(); q = urllib.parse.quote(n)
    url = f"https://upload.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[:2]}/{q}/{width}px-{q}" if width else f"https://upload.wikimedia.org/wikipedia/commons/{h[0]}/{h[:2]}/{q}"
    for k in range(10):
        try:
            d = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
            if d[:4] == b"<!DO" or len(d) < 5000: raise Exception("html/too small")
            open(out, "wb").write(d); print("ok", out, len(d)); return
        except Exception as e:
            print("retry", e); time.sleep(30 * (k + 1))
            if "400" in str(e) and width: url = f"https://upload.wikimedia.org/wikipedia/commons/{h[0]}/{h[:2]}/{q}"; width = None  # smaller than thumb size


if __name__ == "__main__":
    if sys.argv[1] == "search": search(" ".join(sys.argv[2:]))
    else: get(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 1280)

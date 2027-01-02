"""Download third-party assets that the skill does not redistribute.
  python fetch_assets.py maps <workdir>            Natural Earth 10m countries (public domain) -> <workdir>/assets/maps/ne
  python fetch_assets.py sfx <project>             72 Mixkit SFX (+ 2 music tracks) -> <project>/assets/sfx/mixkit, assets/music
  python fetch_assets.py region <workdir> <name> [<country ISO-A3>]
                                                   admin-1 outline (state/province, e.g. 'Bayern' DEU) -> assets/maps/regions/<name>.geojson
Licences: Natural Earth = public domain; Mixkit = Mixkit Sound Effects Free License / Stock Music Free License (commercial OK, no
attribution) - downloaded per user from mixkit.co, never bundled."""
import sys, os, json, zipfile, io, re, urllib.request

SKILL = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
UA = {"User-Agent": "doc-studio-fetch/1.0"}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300).read()


def maps(work):
    d = os.path.join(work, "assets", "maps", "ne"); os.makedirs(d, exist_ok=True)
    if os.path.exists(os.path.join(d, "ne_10m_admin_0_countries.shp")): print("countries present"); return
    z = zipfile.ZipFile(io.BytesIO(get("https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_countries.zip")))
    z.extractall(d); print("Natural Earth countries ->", d)


def region(work, name, iso=None):
    import shapefile
    z = zipfile.ZipFile(io.BytesIO(get("https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_1_states_provinces.zip")))
    base = [n for n in z.namelist() if n.endswith(".shp")][0][:-4]
    r = shapefile.Reader(shp=io.BytesIO(z.read(base + ".shp")), dbf=io.BytesIO(z.read(base + ".dbf")), shx=io.BytesIO(z.read(base + ".shx")), encoding="utf-8", encodingErrors="replace")
    f = [x[0] for x in r.fields[1:]]
    for sr in r.iterShapeRecords():
        d = dict(zip(f, sr.record))
        if name.lower() in (str(d.get("name", "")).lower(), str(d.get("name_en", "")).lower()) and (iso is None or d.get("adm0_a3") == iso):
            out = os.path.join(work, "assets", "maps", "regions"); os.makedirs(out, exist_ok=True)
            p = os.path.join(out, re.sub(r"[^a-z0-9]+", "_", str(d.get("name_en") or name).lower()) + ".geojson")
            json.dump(sr.shape.__geo_interface__, open(p, "w")); print("region ->", p); return
    print("not found:", name)


def sfx(project):
    out = os.path.join(project, "assets", "sfx", "mixkit"); os.makedirs(out, exist_ok=True)
    man = json.load(open(os.path.join(SKILL, "assets", "mixkit_sfx_manifest.json")))
    for m in man:
        p = os.path.join(out, m["file"])
        if not os.path.exists(p):
            try: open(p, "wb").write(get(f"https://assets.mixkit.co/active_storage/sfx/{m['id']}/{m['id']}-preview.mp3"))
            except Exception as e: print("fail", m["title"], e)
    json.dump(man, open(os.path.join(out, "manifest.json"), "w"), indent=0)
    md = os.path.join(project, "assets", "music"); os.makedirs(md, exist_ok=True)
    for i, fn in [(671, "mixkit_piano_horror_671.mp3"), (184, "mixkit_vastness_184.mp3")]:
        p = os.path.join(md, fn)
        if not os.path.exists(p): open(p, "wb").write(get(f"https://assets.mixkit.co/music/{i}/{i}.mp3"))
    print("SFX + music ->", out, md)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "maps": maps(sys.argv[2])
    elif cmd == "sfx": sfx(sys.argv[2])
    elif cmd == "region": region(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)

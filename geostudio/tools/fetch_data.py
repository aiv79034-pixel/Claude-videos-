"""Download the base geographic data into geostudio/data (gitignored).

* NASA GIBS "BlueMarble_ShadedRelief_Bathymetry" (public domain, NASA Earth Observatory),
  EPSG:4326 tiles, 512 px. Level 4 = 18 deg/tile (global base 10240x5120),
  level 6 = 4.5 deg/tile (~1 km/px) for regional detail patches.
* Natural Earth admin-0 countries 10m + 50m (public domain).

Usage: python3 tools/fetch_data.py base            # global base texture
       python3 tools/fetch_data.py region NAME lon0 lat0 lon1 lat1 [level]
       python3 tools/fetch_data.py borders
"""
import concurrent.futures as cf
import io
import os
import sys
import urllib.request

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
GIBS = ("https://gibs.earthdata.nasa.gov/wmts/epsg4326/best/BlueMarble_ShadedRelief_Bathymetry/"
        "default/2004-08-01/500m/{z}/{y}/{x}.jpeg")
Image.MAX_IMAGE_PIXELS = None


def get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except Exception as e:  # network hiccup -> retry
            err = e
    raise err


def tile(z, y, x):
    return np.asarray(Image.open(io.BytesIO(get(GIBS.format(z=z, y=y, x=x)))).convert("RGB"))


def mosaic(z, lon0, lat0, lon1, lat1):
    span = 288.0 / 2 ** z
    x0, x1 = int((lon0 + 180) // span), int(np.ceil((lon1 + 180) / span))
    y0, y1 = int((90 - lat1) // span), int(np.ceil((90 - lat0) / span))
    out = np.zeros(((y1 - y0) * 512, (x1 - x0) * 512, 3), np.uint8)
    jobs = {}
    with cf.ThreadPoolExecutor(16) as ex:
        for y in range(y0, y1):
            for x in range(x0, x1):
                jobs[ex.submit(tile, z, y, x)] = (y, x)
        for f in cf.as_completed(jobs):
            y, x = jobs[f]
            out[(y - y0) * 512:(y - y0 + 1) * 512, (x - x0) * 512:(x - x0 + 1) * 512] = f.result()
    bbox = (-180 + x0 * span, 90 - y1 * span, -180 + x1 * span, 90 - y0 * span)
    return out, bbox


def main():
    os.makedirs(DATA, exist_ok=True)
    cmd = sys.argv[1]
    if cmd == "base":
        img, bbox = mosaic(4, -180, -90, 180, 90)
        img = img[:5120, :10240]  # level 4 grid extends past 180E / 90S
        Image.fromarray(img).save(os.path.join(DATA, "earth_base_10k.jpg"), quality=95)
        print("base", img.shape)
    elif cmd == "region":
        name, lon0, lat0, lon1, lat1 = sys.argv[2], *map(float, sys.argv[3:7])
        z = int(sys.argv[7]) if len(sys.argv) > 7 else 6
        img, bbox = mosaic(z, lon0, lat0, lon1, lat1)
        Image.fromarray(img).save(os.path.join(DATA, f"patch_{name}.jpg"), quality=94)
        open(os.path.join(DATA, f"patch_{name}.bbox"), "w").write(" ".join(map(str, bbox)))
        print(name, img.shape, bbox)
    elif cmd == "borders":
        for res in ["10m", "50m"]:
            url = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
                   f"ne_{res}_admin_0_countries.geojson")
            open(os.path.join(DATA, f"countries_{res}.geojson"), "wb").write(get(url))
            print("borders", res)


if __name__ == "__main__":
    main()

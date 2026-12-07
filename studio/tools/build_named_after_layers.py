import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import basemap, geo
R = {  # name: (lon0, lat1(top), lon1, lat0(bottom), z)
 'philippines': (112, 22, 130, 3, 7), 'nsa': (-84, 14, -56, -25, 6), 'europe': (-12, 62, 32, 34, 6),
 'mauritius_w': (52, -14, 64, -26, 8), 'mauritius': (57.2, -19.85, 57.95, -20.6, 11),
 'camerica': (-94, 18, -82, 9, 8), 'elsal': (-90.4, 14.6, -87.4, 12.9, 10), 'rome': (12.30, 42.0, 12.60, 41.80, 14)}
for n, (a, b, c, d, z) in R.items():
    t = time.time()
    L = basemap.layer('sat', geo.wx(a), geo.wy(b), geo.wx(a) + (c - a) / 360, geo.wy(d), z, n)
    print(n, L['img'].shape, round(time.time() - t, 1), flush=True)

import os, sys, math
from concurrent.futures import ProcessPoolExecutor
import art, shots
def one(a): p, who, f = a; art.face(p, art.LOOKS[who], 512).save(f)
def at(keys, t):
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if a <= t <= b: u = (t - a) / (b - a); return art.mix(art.params(x), art.params(y), u * u * (3 - 2 * u))
    return art.params(keys[0][1] if t < keys[0][0] else keys[-1][1])
if __name__ == "__main__":
    J = []
    for s, sh in shots.SHOTS.items():
        for who in sh["cast"]:
            d = f"{art.T}/{s}_{who}"; os.makedirs(d, exist_ok=True)
            for i in range(sh["n"]):
                t = i / shots.FPS; p = at(shots.FACES[s][who], t)
                for b in shots.BLINK.get(s, ()): k = max(0, 1 - abs(t - b) / .09); p["squint"] = max(p["squint"], .84 * k) if p["squint"] < .85 else p["squint"]
                J.append((p, who, f"{d}/{i+1:04d}.png"))
    seen = set()
    for L in shots.BG.values():
        for _, w, e in L:
            if (w, e) not in seen: seen.add((w, e)); d = f"{art.T}/bg_{w}_{e}"; os.makedirs(d, exist_ok=True); J.append((art.params(e), w, d + "/0001.png"))
    with ProcessPoolExecutor(6) as ex: list(ex.map(one, J, chunksize=8))
    print(len(J), "faces")

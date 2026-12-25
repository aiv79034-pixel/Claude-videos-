"""Ângulo do rosto contra a lente, quadro a quadro (regras 366-368; feita pelo revisor na 8ª passada do s20).

    python3 rosto_ang.py <pasta_do_grupo> [ator] [q0] [q1]

Lê o `pontos.json` (preparação com PONTOS="cabecas,...": a caixa do rosto de cada personagem), o `camera.json` e o
`quadros.json` da pasta. Imprime, por quadro: o ângulo entre a frente do rosto e a direção rosto -> câmera, o quanto o
rosto aponta abaixo da linha da câmera (vertical) e o desvio da pupila (`rosto.olhar`). Ao fim, avisa os quadros com o
rosto a menos de 30° da lente e a pupila a menos de 5 do centro ("encarando o público"; com os olhos fechados —
`palpebra` "feliz" ou piscada — não conta, regra 396) e com o rosto mais de 20°
abaixo da linha da câmera (a expressão vira: a sobrancelha levantada lê brava, o sorriso lê boca aberta, regra 367).
"""
import json
import math
import os
import sys


def sub(a, b):
    return [x - y for x, y in zip(a, b)]


def nrm(a):
    n = math.sqrt(sum(x * x for x in a)) or 1.0
    return [x / n for x in a]


def ang(a, b):
    return math.degrees(math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(nrm(a), nrm(b)))))))


def main():
    base = sys.argv[1]
    ator = sys.argv[2] if len(sys.argv) > 2 else None     # (plugin) sem nome: o primeiro ator do pontos.json
    cams = json.load(open(os.path.join(base, "camera.json")))
    P = json.load(open(os.path.join(base, "pontos.json")))
    if ator is None:
        chaves = {k.split(":")[0] for d in P.values() for k in d if k.endswith(":cabeca")}
        if not chaves:
            sys.exit("pontos.json sem cabeças: prepare com PONTOS=\"cabecas,...\"")
        ator = sorted(chaves)[0]
        print(f"[rosto] ator: {ator} (outros: {', '.join(sorted(chaves - {ator})) or 'nenhum'})")
    Q = json.load(open(os.path.join(base, "quadros.json")))[ator]
    qs = sorted(int(k) for k in P)
    q0 = int(sys.argv[3]) if len(sys.argv) > 3 else qs[0]
    q1 = int(sys.argv[4]) if len(sys.argv) > 4 else qs[-1]
    encara, baixo = [], []
    for q in range(q0, q1 + 1):
        d = P.get(str(q), {}).get(f"{ator}:cabeca")
        if not d or q >= len(cams) or not cams[q]:
            continue
        o, topo, s1, s2, f1, f2 = d
        meio = [(a + b) / 2 for a, b in zip(f1, f2)]
        para_cam = sub(cams[q]["pos"], meio)
        fa, fb = sub(f1, f2), sub(f2, f1)
        fr = fa if ang(fa, para_cam) < ang(fb, para_cam) else fb
        a = ang(fr, para_cam)
        v_f = math.degrees(math.atan2(fr[2], math.hypot(fr[0], fr[1])))
        v_c = math.degrees(math.atan2(para_cam[2], math.hypot(para_cam[0], para_cam[1])))
        ro = Q[q].get("rosto", {}) if q < len(Q) else {}
        ol = ro.get("olhar", [0, 0])
        ol = ol if isinstance(ol, (list, tuple)) else [0, 0]
        fechado = ro.get("palpebra") in ("feliz", 2) or float(ro.get("piscar") or 0) >= 0.5   # (regra 396)
        abaixo = v_c - v_f                                   # > 0: o rosto aponta abaixo da linha da câmera
        print(f"q{q}: rosto a {a:5.1f}° da lente, {abaixo:5.1f}° abaixo da linha da câmera, pupila {ol[0]:5.1f} {ol[1]:5.1f}")
        if a < 30 and math.hypot(ol[0], ol[1]) < 5 and not fechado:   # de olhos fechados não encara ninguém
            encara.append(q)
        if abaixo > 20:
            baixo.append(q)
    print(f"[rosto] encarando a lente (rosto < 30° e pupila < 5): {encara or 'nenhum'}")
    print(f"[rosto] rosto > 20° abaixo da linha da câmera: {baixo or 'nenhum'}")


if __name__ == "__main__":
    main()

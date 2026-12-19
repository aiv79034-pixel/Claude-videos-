"""Confere a câmera de um plano pela projeção ANTES de renderizar (regra 354): lê o `camera.json` e o `pontos.json` da
pasta do grupo (o `pontos.json` sai da preparação com PONTOS="obj1,obj2,maos" PONTOS_TRECHO="a,b") e diz, quadro a
quadro, se cada conjunto de pontos fica inteiro dentro (com a margem) ou inteiro fora do quadro 9:16.

    python3 conferir_camera.py <pasta_do_grupo> "carta_mao:dentro:0.08:92-137" "levi:mao.D:dentro:0.08:92-137" \
        "lampiao_base:fora:0:185-201"

Cada regra é `nome:modo:margem:a-b`: `nome` é a chave do pontos.json (objeto, ou "<ator>:mao.E"/"mao.D"), `modo`
dentro|fora|acima (acima: a caixa inteira acima da altura `margem`, ex. 0.59 para a faixa da legenda), `margem` em fração do quadro (0,08 = 8%), `a-b` os quadros (inclusive). Dentro: a caixa dos pontos
projetados a ≥ margem das 4 bordas. Fora: a caixa inteira além de uma borda (com a margem).
Saída: a pior folga de cada regra e os quadros que falham. Código de saída 1 se alguma falha.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from projetar import proj  # noqa: E402


def caixa(pts, cam):
    uv = []
    for p in pts:
        try:
            u, v = proj(p, cam["pos"], cam["olha"], cam["lente"])
        except ZeroDivisionError:
            continue
        uv.append((u, v))
    if not uv:
        return None
    us, vs = [a for a, _ in uv], [b for _, b in uv]
    return min(us), max(us), min(vs), max(vs)


def conferir(pasta, regras):
    cams = json.load(open(os.path.join(pasta, "camera.json")))
    pontos = json.load(open(os.path.join(pasta, "pontos.json")))
    falhou = False
    for r in regras:
        partes = r.split(":")
        if len(partes) == 5:                       # "levi:mao.D:dentro:0.08:92-137"
            nome, modo, marg, trecho = partes[0] + ":" + partes[1], partes[2], partes[3], partes[4]
        else:
            nome, modo, marg, trecho = partes
        m = float(marg)
        a, b = (int(x) for x in trecho.split("-"))
        pior, ruins = None, []
        for q in range(a, b + 1):
            pq = pontos.get(str(q), {})
            pts = pq.get(nome)
            if not pts or q >= len(cams) or not cams[q]:
                continue
            cx = caixa(pts, cams[q])
            if cx is None:
                continue
            u0, u1, v0, v1 = cx
            if modo == "dentro":
                folga = min(u0, 1 - u1, v0, 1 - v1)
                ok = folga >= m
            elif modo == "acima":                      # acima da faixa da legenda: a caixa inteira acima de `margem`
                folga = m - v1
                ok = folga >= 0
            else:
                folga = max(-u1, u0 - 1, -v1, v0 - 1)   # > 0: a caixa inteira além de uma borda
                ok = folga >= m
            pior = folga if pior is None else min(pior, folga)
            if not ok:
                ruins.append((q, round(folga * 100, 1)))
        estado = "ok" if not ruins else "FALHA"
        falhou |= bool(ruins)
        txt = f"{nome} {modo} ≥{m * 100:.0f}% q{a}-{b}: pior folga {pior * 100:.1f}% → {estado}" if pior is not None \
            else f"{nome}: sem pontos em q{a}-{b}"
        if ruins:
            txt += f" ({len(ruins)} quadros; ex.: {ruins[:6]})"
        print(txt)
    return falhou


if __name__ == "__main__":
    sys.exit(1 if conferir(sys.argv[1], sys.argv[2:]) else 0)

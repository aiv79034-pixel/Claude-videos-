"""Marca sozinho as juntas dos dedos nas vistas das mãos que o rig_base.py faz (`folha`), no lugar da marcação à mão.

    python3 marcar_maos.py <prefixo> [saia]       # ex.: picole_mae saia
lê   blender/base_anim/<prefixo>_mao_E.png, _mao_D.png (1000 px, mão clara sobre preto)
grava blender/base_anim/<prefixo>_maos.json   (o formato que rig_base.py lê: pulso + 4 pontos por dedo + vista)
      blender/base_anim/<prefixo>_maos_conferir.png   (as marcas por cima das duas vistas: OLHAR antes de montar)

Como acha (a pose A pede os cinco dedos separados, então a silhueta basta):
  1. silhueta da mão = o maior pedaço com cor de pele (manga e punho de camisa ficam de fora); o antebraço é o que
     encosta na borda da imagem (mão sem antebraço à vista: o lado estreito do eixo principal);
  2. punho = o ponto mais estreito entre o meio da mão e a borda, na direção do antebraço;
  3. pontas = os cinco máximos da distância ao centro da palma ao longo do contorno (fora do antebraço);
  4. vales = o ponto mais fundo do contorno entre duas pontas vizinhas;
  5. polegar = a ponta da ponta da fila com o vale mais perto do punho;
  6. base de cada dedo na reta punho -> ponta (indicador 52%, médio 50%, anelar 52%, mínimo 59%, polegar 36%);
     junta do meio a 43,7% e da ponta a 77,4% de base -> ponta (polegar 40,7% e 75,5%): proporções medidas nas
     16 mãos marcadas à mão do Levi, do menino e do policial; cada ponto é recentrado na largura do dedo quando a
     largura ali é de um dedo só;
  7. vista (palma ou costas) pelo lado em que o polegar fica (mão esquerda de palma: polegar à direita de quem olha
     do punho para os dedos).
Se a conferência mostrar ponto fora do dedo, corrigir à mão no JSON (as coordenadas são pixels da vista).
"""
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

BASE = Path(__import__("os").environ.get("DESENHO_BLENDER", Path(__file__).resolve().parents[1] / "blender")) / "base_anim"
DEDOS = ("Thumb", "Index", "Middle", "Ring", "Pinky")


MODO_SIL = {"modo": "pele"}


def silhueta(img):
    a = np.asarray(img.convert("RGB")).astype(float)
    soma = a.sum(axis=2) + 1.0
    rc, bc = a[..., 0] / soma, a[..., 2] / soma
    if MODO_SIL["modo"] == "pele":
        # pele (rosa, salmão, morena): vermelho dominante na cor sem o brilho; manga branca, azul ou cinza fica de fora
        m = ((a.max(axis=2) > 22) & (rc > 0.36) & (rc - bc > 0.06)).astype(np.uint8)
    else:
        m = (a.max(axis=2) > 22).astype(np.uint8)          # tudo o que não é fundo preto
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    m = (lab == k).astype(np.uint8)
    cont, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cheio = np.zeros_like(m)
    cv2.drawContours(cheio, cont, -1, 1, -1)
    return cheio, max(cont, key=cv2.contourArea)[:, 0, :].astype(float)


def largura(m, p, d, maxr=200):
    """Pontos da borda da silhueta a partir de p, nas duas direções perpendiculares a d; devolve (meio, largura)."""
    nrm = np.array([-d[1], d[0]])
    h, w = m.shape
    lados = []
    for s in (1, -1):
        r = 0
        while r < maxr:
            q = p + nrm * s * (r + 1)
            x, y = int(round(q[0])), int(round(q[1]))
            if not (0 <= x < w and 0 <= y < h) or not m[y, x]:
                break
            r += 1
        lados.append(r)
    meio = p + nrm * (lados[0] - lados[1]) / 2.0
    return meio, lados[0] + lados[1]


def marcar(img):
    m, c = silhueta(img)
    h, w = m.shape
    dist = cv2.distanceTransform(m, cv2.DIST_L2, 5)
    # antebraço: o que encosta na borda
    borda = np.zeros_like(m)
    borda[:6, :] = borda[-6:, :] = borda[:, :6] = borda[:, -6:] = 1
    ys, xs = np.nonzero(m & borda)
    if len(xs) == 0:
        # o antebraço não encosta na borda: ele é a ponta da silhueta mais longe do lado dos dedos (o eixo principal
        # da silhueta; os dedos ficam do lado mais largo e recortado)
        yy0, xx0 = np.nonzero(m)
        pts0 = np.stack([xx0, yy0], 1).astype(float)
        cen0 = pts0.mean(0)
        u, sv, vt = np.linalg.svd(pts0 - cen0, full_matrices=False)
        eixo0 = vt[0]
        with np.errstate(all='ignore'):
            proj = (pts0 - cen0) @ eixo0
        lado_a = pts0[proj > np.percentile(proj, 80)]
        lado_b = pts0[proj < np.percentile(proj, 20)]
        # o lado do antebraço é o mais estreito (menos espalhado na perpendicular)
        perp = np.array([-eixo0[1], eixo0[0]])
        larga_a = np.ptp(lado_a @ perp)
        larga_b = np.ptp(lado_b @ perp)
        toque = lado_a.mean(0) if larga_a < larga_b else lado_b.mean(0)
    else:
        toque = np.array([xs.mean(), ys.mean()])
    # centro da palma: o ponto mais "grosso" da silhueta longe do antebraço
    yy, xx = np.mgrid[0:h, 0:w]
    longe = np.hypot(xx - toque[0], yy - toque[1]) > 0.35 * max(h, w) * 0.5
    dd = np.where(longe, dist, 0)
    py, px = np.unravel_index(int(np.argmax(dd)), dd.shape)
    palma = np.array([px, py], float)
    raio_palma = float(dist[py, px])
    ante = toque - palma
    ante /= np.linalg.norm(ante)
    # punho: andando do meio da palma para o antebraço, o primeiro ponto em que a largura cai abaixo de 72% da
    # largura da palma (o antebraço é mais fino que a palma; o mais estreito de todos fica na borda da imagem)
    _, larg0 = largura(m, palma, ante, maxr=400)
    punho = None
    L = np.linalg.norm(toque - palma)
    for t in np.linspace(raio_palma * 0.6, min(L - 10, raio_palma * 3.0), 160):
        meio, larg = largura(m, palma + ante * t, ante, maxr=400)
        if 0 < larg < 0.72 * larg0:
            punho = meio
            break
    if punho is None or np.linalg.norm(punho - palma) > 1.4 * raio_palma:   # manga larga: a largura não cai
        punho, _ = largura(m, palma + ante * raio_palma * 1.0, ante, maxr=400)   # mediana das marcas à mão: 0,97 R
    # pontas: máximos da distância ao centro da palma ao longo do contorno, fora do antebraço
    v = c - palma
    r = np.hypot(v[:, 0], v[:, 1])
    with np.errstate(all='ignore'):
        ang_ante = np.degrees(np.arccos(np.clip((v @ ante) / np.maximum(r, 1e-6), -1, 1)))
    candidato = (ang_ante > 55) & (r > raio_palma * 1.25)
    n = len(c)
    pontas = []
    janela = 25
    for i in range(n):
        if not candidato[i]:
            continue
        viz = [(i + k) % n for k in range(-janela, janela + 1)]
        if r[i] >= max(r[j] for j in viz):
            pontas.append(i)
    # supressão: pontas a menos de 45 px uma da outra viram uma (fica a mais longe)
    pontas.sort(key=lambda i: -r[i])
    escolhidas = []
    for i in pontas:
        if all(np.linalg.norm(c[i] - c[j]) > 45 for j in escolhidas):
            escolhidas.append(i)
        if len(escolhidas) == 5:
            break
    if len(escolhidas) < 5:
        raise SystemExit(f"achei {len(escolhidas)} pontas de dedo (precisa 5): marcar à mão")
    # ordem ao longo do contorno, começando depois do antebraço
    ang = np.degrees(np.arctan2(v[escolhidas, 1], v[escolhidas, 0]))
    ref = math.degrees(math.atan2(ante[1], ante[0]))
    rel = [((a - ref) % 360) for a in ang]
    ordem = [escolhidas[k] for k in np.argsort(rel)]
    # vales entre pontas vizinhas: o ponto do contorno mais perto do centro da palma entre as duas
    vales = []
    for a, b in zip(ordem, ordem[1:]):
        if (b - a) % n > n / 2:
            a, b = b, a
        idx = [(a + k) % n for k in range(((b - a) % n) + 1)]
        j = min(idx, key=lambda k: r[k])
        vales.append(c[j])
    # polegar: a ponta da ponta da fila cujo vale fica mais perto do punho
    d0 = np.linalg.norm(vales[0] - punho)
    d1 = np.linalg.norm(vales[-1] - punho)
    if d1 < d0:
        ordem = ordem[::-1]
        vales = vales[::-1]
    pts = {nome: c[i] for nome, i in zip(DEDOS, ordem)}
    juntas = {}
    # proporções medidas nas 16 mãos marcadas à mão (Levi, menino, policial): base de cada dedo na reta
    # punho -> ponta; junta do meio e da ponta ao longo de base -> ponta
    FR_BASE = {"Index": 0.52, "Middle": 0.50, "Ring": 0.52, "Pinky": 0.59, "Thumb": 0.36}
    FR_JUNTA = {"dedo": (0.437, 0.774), "Thumb": (0.407, 0.755)}

    def recentrar(p, d, ref):
        """Põe o ponto no meio da largura do dedo, se a largura ali for de um dedo só (até 1,5x a da ponta)."""
        meio, lg = largura(m, p, d)
        return meio if 0 < lg <= 1.5 * ref else p

    for nome in DEDOS:
        tip = pts[nome]
        base = punho + (tip - punho) * FR_BASE[nome]
        d = tip - base
        d /= np.linalg.norm(d)
        _, ref = largura(m, base + (tip - base) * 0.85, d)
        a, b = FR_JUNTA["Thumb" if nome == "Thumb" else "dedo"]
        cadeia = [base if nome == "Thumb" else recentrar(base, d, ref)]
        for f in (a, b):
            cadeia.append(recentrar(base + (tip - base) * f, d, ref))
        cadeia.append(tip - d * 4.0)                      # a ponta fica 4 px para dentro da borda
        juntas[nome] = cadeia
    # vista: lado do polegar em relação ao eixo punho -> dedos
    eixo = juntas["Middle"][3] - punho
    lado_pol = juntas["Thumb"][3] - juntas["Pinky"][3]
    cruz = eixo[0] * lado_pol[1] - eixo[1] * lado_pol[0]
    return {"pulso": punho, "juntas": juntas, "cruz": float(cruz), "palma": palma, "vales": vales}


def main(prefixo, saia=False):
    saida = {"_leia": f"Juntas das mãos de {prefixo}, marcadas por marcar_maos.py sobre {prefixo}_mao_E/D.png "
                      "(1000 px). Cada dedo: base, junta do meio, junta da ponta, ponta."}
    folhas = []
    for lado in ("E", "D"):
        img = Image.open(BASE / f"{prefixo}_mao_{lado}.png")
        r = None
        for modo in ("pele", "claro"):                    # a pele separa a manga; se falhar, tudo o que não é preto
            MODO_SIL["modo"] = modo
            try:
                r = marcar(img)
                break
            except SystemExit as e:
                print(f"[maos] {prefixo} {lado}: modo {modo} falhou ({e})")
        if r is None:
            raise SystemExit(f"{prefixo} {lado}: marcar à mão")
        # esquerda de palma: cruz < 0 (y para baixo); direita de palma: cruz > 0
        if lado == "E":
            vista = "palma" if r["cruz"] < 0 else "costas"
        else:
            vista = "palma" if r["cruz"] > 0 else "costas"
        L = {"vista": vista, "pulso": [int(round(x)) for x in r["pulso"]]}
        for nome in DEDOS:
            L[nome] = [[int(round(p[0])), int(round(p[1]))] for p in r["juntas"][nome]]
        saida[lado] = L
        im = img.convert("RGB")
        dr = ImageDraw.Draw(im)
        px, py = L["pulso"]
        dr.ellipse((px - 10, py - 10, px + 10, py + 10), outline="red", width=4)
        cores = {"Thumb": "cyan", "Index": "yellow", "Middle": "lime", "Ring": "orange", "Pinky": "magenta"}
        for nome in DEDOS:
            p = L[nome]
            dr.line([tuple(q) for q in p], fill=cores[nome], width=4)
            for q in p:
                dr.ellipse((q[0] - 6, q[1] - 6, q[0] + 6, q[1] + 6), fill="red")
        for q in r["vales"]:
            dr.rectangle((q[0] - 5, q[1] - 5, q[0] + 5, q[1] + 5), outline="white", width=2)
        dr.text((20, 20), f"{prefixo} {lado} ({vista})", fill="white")
        folhas.append(im.resize((600, 600)))
    if saia:
        saida["saia"] = True
    json.dump(saida, open(BASE / f"{prefixo}_maos.json", "w"), indent=1)
    o = Image.new("RGB", (1200, 600))
    o.paste(folhas[0], (0, 0))
    o.paste(folhas[1], (600, 0))
    o.save(BASE / f"{prefixo}_maos_conferir.png")
    print(f"[maos] {prefixo}: E {saida['E']['vista']}, D {saida['D']['vista']} -> {prefixo}_maos.json "
          f"(conferir {prefixo}_maos_conferir.png)")


if __name__ == "__main__":
    main(sys.argv[1], len(sys.argv) > 2 and sys.argv[2] == "saia")

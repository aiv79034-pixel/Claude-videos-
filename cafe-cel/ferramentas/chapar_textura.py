"""Chapa a textura assada de um personagem da base (régua E2: "personagem chapado, não 3D pintado").

    python3 chapar_textura.py <nome> [--pele "#e98b96"] [--forca 0.6] [--nuca nuca.json] [--k 14]
Entra base_anim/desenho/<nome>_assada.png (o desenho aprovado projetado, 4096 px) e sai <nome>_chapada.png, que o
personagem.py usa no lugar da assada quando existe (e o rosto_base.py também, para as camadas do rosto baterem).

O que faz, na ordem (juiz-estilo-desenho, 04/12):
  1. suaviza guardando as bordas (mean shift a 2048 px) e reduz a 14 cores (k-means em Lab): o degradê pintado do
     Tripo vira bloco de cor lisa, como o desenho da referência;
  2. junta os tons de pele parecidos num só e puxa a pele para o rosa da referência (#e98b96 adulto, #e9a09a
     criança), com `--forca` (0 = não mexe);
  3. troca o rubor de aerógrafo por pontinhos (3-4 px no close), com a densidade do vermelho original;
  4. devolve o que é traço: todo pixel bem escuro, ou mais escuro que a vizinhança (linha, sarda, narina), volta
     como no original — o volume continua vindo do traço;
  5. `--nuca`: repinta com a pele o que ficou escuro na parte de trás do pescoço (mascara_uv.py ... nuca);
  6. o fundo do atlas (preto) e as bordas das ilhas ficam como estavam (sem costura nova).
Sai também <nome>_chapada_conferir.png (antes x depois, recortes).
"""
import argparse
import json
import os
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

BASE = Path(os.environ.get("DESENHO_BLENDER", Path(__file__).resolve().parents[1] / "blender")) / "base_anim" / "desenho"


def hex_bgr(h):
    h = h.lstrip("#")
    return np.array([int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16)], np.uint8)


def lab_de(bgr):
    return cv2.cvtColor(np.uint8([[bgr]]), cv2.COLOR_BGR2LAB)[0, 0].astype(np.float32)


def bgr_de(lab):
    return cv2.cvtColor(np.clip(np.float32([[lab]]), 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)[0, 0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("nome")
    ap.add_argument("--k", type=int, default=14)
    ap.add_argument("--pele", default="#e98b96")
    ap.add_argument("--forca", type=float, default=0.6)
    ap.add_argument("--nuca", default=None)
    ap.add_argument("--sem_rubor", action="store_true")
    a = ap.parse_args()
    img = cv2.imread(str(BASE / f"{a.nome}_assada.png"))
    H, W = img.shape[:2]
    rng = np.random.default_rng(7)
    lum = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.int16)
    ilha = img.max(2) > 12
    # ---- 1. suaviza e reduz as cores
    peq = cv2.resize(img, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    suave = cv2.pyrMeanShiftFiltering(peq, 7, 20)
    suave = cv2.resize(suave, (W, H), interpolation=cv2.INTER_LINEAR)
    lab = cv2.cvtColor(suave, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
    idx = np.flatnonzero(ilha.ravel())
    amostra = lab[rng.choice(idx, min(250000, len(idx)), replace=False)]
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.3)
    _, _, centros = cv2.kmeans(amostra, a.k, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    rot = np.full(H * W, 255, np.uint8)
    for i in range(0, len(idx), 600000):
        parte = lab[idx[i:i + 600000]]
        d = ((parte[:, None, :] - centros[None, :, :]) ** 2).sum(2)
        rot[idx[i:i + 600000]] = d.argmin(1).astype(np.uint8)
    rot = rot.reshape(H, W)
    med = cv2.medianBlur(rot, 5)
    dentro = cv2.erode(ilha.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    rot = np.where(dentro & (med != 255), med, rot)
    # ---- 2. pele: o maior grupo de tom de pele; os parecidos viram ele; tudo puxado para o rosa
    cont = np.bincount(rot[ilha].ravel(), minlength=a.k)[:a.k]
    hsv_c = [cv2.cvtColor(np.uint8([[bgr_de(c)]]), cv2.COLOR_BGR2HSV)[0, 0] for c in centros]
    # (v4: com S >= 25 e V >= 95 o colete marrom do Percy entrava como pele e tudo virou malva; fica a regra da v3)
    e_pele = [((h <= 14 or h >= 172) and 35 <= s <= 150 and v >= 120) for h, s, v in hsv_c]
    peles = [i for i in range(a.k) if e_pele[i]]
    if peles:
        principal = max(peles, key=lambda i: cont[i])
        alvo = lab_de(hex_bgr(a.pele))
        base_pele = centros[principal].copy()
        nova_pele = base_pele + a.forca * (alvo - base_pele)
        novos = centros.copy()
        juntou = []
        for i in peles:
            if np.linalg.norm(centros[i] - base_pele) < 38:      # a sombra pintada vira a mesma pele
                novos[i] = nova_pele
                juntou.append(i)
            else:
                novos[i] = centros[i] + a.forca * (alvo - base_pele)
        centros_saida = novos
    else:
        principal, juntou, centros_saida = None, [], centros
    paleta = np.array([bgr_de(c) for c in centros_saida] + [np.zeros(3, np.uint8)] * (256 - a.k), np.uint8)
    saida = paleta[rot]
    saida[~ilha] = img[~ilha]
    pele_m = np.isin(rot, juntou) & ilha
    cor_pele = paleta[principal] if principal is not None else None
    # ---- 3. rubor: vermelho cercado de pele vira pele com pontinhos
    n_rubor = 0
    if not a.sem_rubor and principal is not None:
        lab0 = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.int16)
        a_star = lab0[..., 1] - 128
        b_star = lab0[..., 2] - 128
        L0 = lab0[..., 0]
        dist = cv2.distanceTransform((~pele_m).astype(np.uint8), cv2.DIST_L2, 5)
        perto_pele = dist < 90                          # até 90 px de pele (o meio de uma bochecha vermelha grande)
        a_pele = np.median(a_star[pele_m]) if pele_m.any() else 20
        L_pele = np.median(L0[pele_m]) if pele_m.any() else 190
        # rubor: mais vermelho que a pele, quase tão claro quanto ela e rosado (o suéter cor de ferrugem é escuro e
        # alaranjado: b* > a*, e não entra)
        vermelho = (a_star > a_pele + 8) & (L0 > L_pele - 45) & (b_star <= a_star + 4) & perto_pele & ilha
        vermelho = cv2.morphologyEx(vermelho.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
        forca = np.clip((a_star - (a_pele + 9)) / 22.0, 0, 1)
        # a borda da mancha antiga também vira pele (senão fica um anel de outro rosa em volta dos pontinhos)
        borda = cv2.dilate(vermelho.astype(np.uint8), np.ones((13, 13), np.uint8)) > 0
        saida[borda & ilha & ~np.isin(rot, [r for r in range(a.k) if not e_pele[r]]) | vermelho] = cor_pele
        pontos = Image.new("L", (W, H), 0)
        dp = ImageDraw.Draw(pontos)
        ys, xs = np.nonzero(vermelho[::9, ::9])
        for y, x in zip(ys * 9, xs * 9):
            jx, jy = x + rng.uniform(-3, 3), y + rng.uniform(-3, 3)
            if rng.random() < 0.25 + 0.75 * forca[y, x]:
                r = rng.uniform(1.8, 2.8)
                dp.ellipse([jx - r, jy - r, jx + r, jy + r], fill=255)
                n_rubor += 1
        pm = (np.asarray(pontos) > 127) & ilha
        saida[pm] = hex_bgr("#d0654a")
    # ---- 4. o traço volta: escuro absoluto ou mais escuro que a vizinhança
    viz = cv2.medianBlur(lum.astype(np.uint8), 9).astype(np.int16)
    escuro = (lum < 72).astype(np.uint8)
    fino = (escuro > 0) & ~(cv2.morphologyEx(escuro, cv2.MORPH_OPEN, np.ones((11, 11), np.uint8)) > 0)
    traco = ilha & (fino | (lum < viz - 38))           # só linha fina e detalhe escuro (a roupa escura também chapa)
    saida[traco] = img[traco]
    # ---- 5. nuca: o escuro da parte de trás do pescoço vira pele
    n_nuca = 0
    if a.nuca and cor_pele is not None:
        polis = json.load(open(a.nuca))["poligonos"]
        mk = Image.new("L", (W, H), 0)
        dm = ImageDraw.Draw(mk)
        for p in polis:
            dm.polygon([(u * W, (1 - v) * H) for u, v in p], fill=255)
        mk = cv2.dilate(np.asarray(mk), np.ones((5, 5), np.uint8)) > 0
        escuro = mk & ilha & (lum < 110)
        saida[escuro] = cor_pele
        n_nuca = int(escuro.sum())
    cv2.imwrite(str(BASE / f"{a.nome}_chapada.png"), saida)
    # ---- conferência: recortes antes x depois (a cara e um pedaço do corpo)
    ys, xs = np.nonzero(pele_m[::8, ::8])
    if len(ys):
        cy, cx = int(np.median(ys)) * 8, int(np.median(xs)) * 8
    else:
        cy, cx = H // 2, W // 2
    rec = lambda im: cv2.resize(im[max(0, cy - 512):cy + 512, max(0, cx - 512):cx + 512], (512, 512))
    folha = np.hstack([cv2.resize(img, (1024, 1024)), cv2.resize(saida, (1024, 1024))])
    folha2 = np.hstack([rec(img), rec(saida)])
    cv2.imwrite(str(BASE / f"{a.nome}_chapada_conferir.png"), np.vstack([folha, cv2.resize(folha2, (2048, 1024))]))
    print(f"[chapar] {a.nome}: {a.k} cores, pele = grupo {principal} (juntou {juntou}) -> {a.pele} a {a.forca}; "
          f"{n_rubor} pontos de rubor; {int(traco.sum())} px de traço devolvidos; nuca {n_nuca} px")


if __name__ == "__main__":
    main()

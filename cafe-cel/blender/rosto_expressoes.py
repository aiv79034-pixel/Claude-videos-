"""Rosto 2D dos personagens da base (passo 2, python3): a partir da cara de frente (rosto/<nome>_frente.png, feita
por rosto_base.py) e de marcas aproximadas, acha o branco de cada olho, a íris, a sobrancelha e a boca, e desenha
as camadas de expressão no mesmo quadrado de 1024 px. A expressão neutra é o desenho aprovado (nada por cima); as
outras reaproveitam as formas do próprio desenho (a sobrancelha é a mesma, girada e movida), para continuar parecido.

Camadas (rosto/<nome>_<camada>.png, RGBA) e o que cada uma faz:
  branco     máscara do branco dos olhos (a pupila só aparece dentro dela)
  olhos      apaga a íris pintada (enche o branco) -> a pupila desenhada pode andar
  pupilas    íris + pupila + brilho na posição neutra (o shader desloca = olhar)
  meio       pálpebra de cima a meio olho (desconfiado / cansado)
  fechado    olho fechado (piscar): pele por cima e a linha dos cílios
  feliz      olho fechado em arco para cima, o "sorriso de olhos" (contente; regra 391): a pele por cima e o arco
  sobr_brava, sobr_triste, sobr_surpresa   apaga a sobrancelha pintada e põe a mesma, girada e movida
  boca_a, boca_o, boca_sorriso, boca_triste   bocas (fala e expressão); na barba, o pelo fica por cima

    python3 rosto_expressoes.py [nome ...]      # sem nome: todos de MARCAS; sai também rosto/<nome>_conferir.png
"""
import json
import math
import os
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

PASTA = Path(__file__).parent / "rosto"
# (16ª passada do s20, regra 389) as camadas pintadas à mão (o sorriso do Levi) ficam aqui e nunca são regravadas: o
# gerador lê delas o que deriva (o riso, o sorriso coberto) mesmo quando grava numa pasta de teste (R.PASTA)
PASTA_PINTADOS = Path(__file__).parent / "rosto"
N = 1024
TINTA = (36, 22, 20, 255)

# marcas aproximadas em px da cara de frente (1024): olhos, sobrancelhas, boca, um ponto de pele perto dos olhos;
# "pelo": cor da barba/bigode que fica por cima da boca (None = sem barba); "brancas": sobrancelha clara;
# "sobr_modo": como reconhecer a sobrancelha ("escura" = padrão; "cor" = castanho-avermelhada, longe da pele da testa;
# "branca" = cinza/branca com contorno escuro); "jan_sobr": meia largura e meia altura da janela da sobrancelha;
# "sobr_corta_olho": a sobrancelha achada encosta no olho (corta em cima do risco do olho); "expr_sobr": giro (graus)
# e subida (em alturas de sobrancelha, no máximo 36 px) de cada expressão, quando o padrão mexe demais
MARCAS = {
    "levi_jacob": {"olhos": [(347, 512), (597, 516)], "sobr": [(352, 420), (590, 420)], "boca": (472, 812),
                   "pele": (480, 300), "pelo": (40, 30, 28), "oculos": True, "olho_tam": (44, 19)},
    "levi_cliente": {"olhos": [(329, 479), (603, 479)], "sobr": [(315, 380), (626, 372)], "boca": (452, 735),
                     "pele": (460, 292), "pelo": None,
                     "expr_sobr": {"brava": (20, 0.5)}},       # a brava padrão (13°) não lia no piloto
    "levi_lenhador": {"olhos": [(320, 417), (631, 417)], "sobr": [(336, 364), (606, 362)], "boca": (466, 752),
                      "pele": (465, 470), "pelo": (170, 60, 30), "abertura": 0.8,
                      "sobr_modo": "cor", "jan_sobr": (130, 50), "sobr_corta_olho": True,
                      # (06/12, revisor 18ª passada, M2: a frente refeita depois da perda não tem a faixa clara da boca
                      # e o sorriso virou uma linha escura coberta pela barba) o sorriso de dentes, por cima do pelo
                      "sorriso_aberto": True, "sorriso_sobre_pelo": True},
    "levi_levi": {"olhos": [(329, 490), (603, 490)], "sobr": [(320, 448), (617, 438)], "boca": (500, 782),
                  "pele": (460, 380), "pelo": (35, 28, 28),
                  # (v9e, regra 389) "contente": a sobrancelha do desenho tem a ponta de dentro baixa (lê brava); meio
                  # levantada e com a ponta de dentro 5° acima, simétrica (a "surpresa" de 3/4 lia "esperto desconfiado")
                  "expr_sobr": {"contente": (-5, -0.55), "contente_alta": (-7, -1.05)},
                  # (11ª rodada, regra 400) as rugas verticais entre as sobrancelhas do desenho ficavam no "contente" e,
                  # com os olhos fechados e os dentes, a leitura cega leu "riso nervoso" ou "dor": a sobrancelha
                  # contente apaga a glabela (elipse cx, cy, rx, ry no quadrado de 1024)
                  # (17ª passada, regra 456) 17 px mais alta e mais comprida: cobre as marcas da textura em volta
                  "glabela": (467, 410, 54, 58),
                  # (12ª passada, regra 404) o vinco do canto de dentro de cada olho (dobra do desenho) sai do olho
                  # feliz: de 3/4 lia "olho apertado"; elipses (cx, cy, rx, ry) pintadas a partir da borda
                  "vinco_feliz": [(413, 484, 36, 15), (515, 480, 36, 18)],
                  # (16ª rodada, regras 426 e 435) o "beiço" do desenho (o arco rosa entre o bigode e a barba, de cantos
                  # para baixo) puxava todo quadro sem sorriso para o negativo: a caixa onde ele está, para as bocas
                  # "neutra" e "sorriso_fechado" (e o riso) o cobrirem com barba
                  "labio": (330, 735, 625, 865),
                  # (16ª passada, médio 3 e baixo 2) o sorriso fechado medido em px de tela e o riso/coberto do pintado
                  # (as dobras "( )" caíam em cima do bigode, preto no preto: ficam de fora)
                  # (17ª passada, médio 4, regra 453: com o lábio de 5-6 px e o gancho, a meia-lua leu "boca aberta,
                  # falando" com a cabeça baixa e "recorte colado" com ela erguida) lábio de 18 px no meio (~2,8 px a
                  # 540) e 6 px nas pontas, sem gancho
                  "sorriso_fechado": {"curva": 28, "larg": 1.95, "grosso": 12, "traco": 12, "gancho": 0},
                  "sorriso_pintado": True},
    "levi_magro": {"olhos": [(320, 439), (612, 439)], "sobr": [(315, 395), (603, 388)], "boca": (480, 746),
                   "pele": (380, 650), "pelo": None, "expr_sobr": {"surpresa": (0, -0.75)}},
    "levi_velho": {"olhos": [(338, 550), (631, 550)], "sobr": [(329, 505), (640, 505)], "boca": (520, 832),
                   "pele": (480, 470), "pelo": (225, 222, 215), "brancas": True, "jan_olho": (58, 18),
                   "palpebra_neutra": "meio", "sobr_modo": "branca", "jan_sobr": (120, 42),
                   "expr_sobr": {"brava": (9, 0.25), "triste": (-9, -0.25), "surpresa": (0, -0.55)}},
    # testes de 10 s da biblioteca do estilo (desenho_em_codigo/testes/): o picolé (1905) e o micro-ondas (1945)
    "picole_frank": {"olhos": [(330, 590), (644, 590)], "sobr": [(330, 456), (644, 456)], "boca": (490, 820),
                     "pele": (500, 360), "pelo": None, "sobr_modo": "cor", "jan_sobr": (110, 40),
                     "olho_tam": (44, 31), "sem_brilho": True},   # (v3) do tamanho da folha A; pupila de ponto
    "picole_mae": {"olhos": [(384, 496), (672, 496)], "sobr": [(408, 349), (656, 349)], "boca": (552, 840),
                   "pele": (528, 304), "pelo": None},
    "micro_percy": {"olhos": [(370, 446), (600, 446)], "sobr": [(350, 356), (630, 356)], "boca": (500, 776),
                    "pele": (500, 176), "pelo": None, "oculos": True, "olho_tam": (30, 14)},
    "micro_assistente": {"olhos": [(342, 406), (606, 406)], "sobr": [(336, 320), (606, 320)], "boca": (506, 620),
                         "pele": (496, 216), "pelo": None},
    # curta de 30 s: O vidro que não estilhaça (desenho_em_codigo/vidro/)
    "vidro_edouard": {"olhos": [(396, 682), (594, 684)], "sobr": [(390, 628), (602, 626)], "boca": (494, 888),
                      "pele": (495, 500), "pelo": None, "jan_olho": (64, 28), "jan_sobr": (95, 38),
                      "jan_boca": (42, 12), "olho_tam": (48, 22), "boca_larg": 1.65, "sorriso_aberto": True,
                      "expr_sobr": {"surpresa": (0, -0.95), "brava": (14, 0.45)}},
    # comparação Opus x Neon (comparacao_opus_x_neon/vidro/): os mesmos dois, gerados de novo com os prompts do Neon e
    # marcados aqui na nossa frente (rosto/opus_*_frente.png)
    "opus_edouard": {"olhos": [(378, 636), (588, 636)], "sobr": [(378, 578), (592, 575)], "boca": (488, 876),
                     "pele": (480, 460), "pelo": None, "jan_olho": (70, 30), "olho_tam": (52, 20),
                     "jan_sobr": (100, 36), "jan_boca": (62, 14), "palpebra_neutra": "meio",
                     # (prévia 6: a surpresa padrão mal subia a sobrancelha pesada do desenho)
                     "expr_sobr": {"surpresa": (0, -1.05), "contente": (-4, -0.45)},
                     "sorriso_largo": True},          # (revisor v2: o sorriso de traço sumia sob o bigode)
    "opus_henri": {"olhos": [(350, 428), (596, 428)], "sobr": [(338, 348), (622, 345)], "boca": (466, 702),
                   "pele": (560, 150), "pelo": None, "sobr_modo": "cor", "jan_olho": (60, 26), "olho_tam": (46, 18),
                   "jan_sobr": (110, 45), "jan_boca": (50, 12), "palpebra_neutra": "meio",
                   "expr_sobr": {"surpresa": (0, -1.0), "contente": (-4, -0.45)}},
    "vidro_henri": {"olhos": [(355, 412), (626, 412)], "sobr": [(346, 342), (642, 342)], "boca": (492, 748),
                    "pele": (495, 110), "pelo": None, "sobr_modo": "cor", "jan_olho": (72, 32),
                    "jan_sobr": (135, 52), "olho_tam": (54, 28), "boca_larg": 1.35,
                    "expr_sobr": {"surpresa": (0, -0.95), "brava": (15, 0.45)}},
}


def hsv(img):
    return cv2.cvtColor(img, cv2.COLOR_RGB2HSV).astype(np.float32)


def achar_olho(img, c, pele, jan=(78, 40), oculos=False):
    """Olho perto da marca: o que não é pele (branco + íris) num retângulo em volta da marca; a caixa dele dá a
    amêndoa; a íris é o escuro do meio (cor e tamanho)."""
    x0, y0 = max(c[0] - jan[0], 0), max(c[1] - jan[1], 0)
    x1, y1 = min(c[0] + jan[0], N), min(c[1] + jan[1], N)
    sub = img[y0:y1, x0:x1]
    H = hsv(sub)
    claro = (H[..., 2] > (170 if not oculos else 205)) & (H[..., 1] < (75 if not oculos else 40))
    claro = ndimage.binary_opening(claro, iterations=1)
    lab, n = ndimage.label(claro)
    if n == 0:
        return None
    pedacos = []
    for k in range(1, n + 1):
        ys, xs = np.nonzero(lab == k)
        if len(xs) < 12:
            continue
        d = math.hypot(xs.mean() + x0 - c[0], ys.mean() + y0 - c[1])
        if d < 0.9 * jan[0]:
            pedacos.append((k, xs, ys))
    if not pedacos:
        return None
    xs = np.concatenate([p[1] for p in pedacos])
    ys = np.concatenate([p[2] for p in pedacos])
    bx0, bx1 = xs.min(), xs.max()
    by0, by1 = ys.min(), ys.max()
    # íris: escuro dentro da faixa do branco (entre os cantos), perto da linha do meio
    faixa = np.zeros(claro.shape, bool)
    faixa[max(by0 - 6, 0):by1 + 6, bx0:bx1 + 1] = True
    escuro = faixa & (H[..., 2] < 105)
    escuro = ndimage.binary_opening(escuro, iterations=1)
    lab2, n2 = ndimage.label(escuro)
    iris = None
    if n2:
        cx_b = 0.5 * (bx0 + bx1)
        melhor, nota = 0, -1
        for k in range(1, n2 + 1):
            yy, xx = np.nonzero(lab2 == k)
            sc = len(xx) / (1 + abs(xx.mean() - cx_b) / 10)
            if sc > nota:
                melhor, nota = k, sc
        yy, xx = np.nonzero(lab2 == melhor)
        iris = (xx, yy)
    if iris is not None and len(iris[0]) > 10:
        xx, yy = iris
        iris_c = (xx.mean() + x0, yy.mean() + y0)
        iris_r = max(5.0, 0.5 * (np.percentile(xx, 95) - np.percentile(xx, 5)))
        cor_iris = tuple(int(v) for v in np.median(sub[yy, xx], 0))
        by0 = min(by0, yy.min())
        by1 = max(by1, yy.max())
    else:
        iris_c = (0.5 * (bx0 + bx1) + x0, 0.5 * (by0 + by1) + y0)
        iris_r = max(5.0, 0.35 * (by1 - by0))
        cor_iris = (60, 40, 30)
    cor_branco = tuple(int(v) for v in np.median(sub[ys, xs], 0))
    cx, cy = 0.5 * (bx0 + bx1) + x0, 0.5 * (by0 + by1) + y0
    a, b = max(0.5 * (bx1 - bx0), 14), max(0.5 * (by1 - by0), 7)
    return {"centro": (cx, cy), "a": a, "b": b, "iris_c": iris_c, "iris_r": min(iris_r, 1.15 * b),
            "cor_iris": cor_iris, "cor_branco": cor_branco}


def amendoa(c, a, b, incl=0.0, n=40):
    """Contorno de olho em amêndoa: arco de cima mais alto que o de baixo (como no desenho)."""
    cx, cy = c
    t = math.radians(incl)
    pts = [(-a * math.cos(u), -b * math.sin(u)) for u in np.linspace(0, math.pi, n + 1)]
    pts += [(a * math.cos(u), b * 0.8 * math.sin(u)) for u in np.linspace(0, math.pi, n + 1)[1:-1]]
    return [(cx + x * math.cos(t) - y * math.sin(t), cy + x * math.sin(t) + y * math.cos(t)) for x, y in pts]


def _alfa_suave(m, borda=7):
    """Alfa da área apagada com a borda esfumada (`borda` px): a cobertura some na pele de fora sem deixar anel em
    volta do olho e da boca (juiz e revisor, 04/12)."""
    d = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5)
    return (np.clip(d / float(borda), 0.0, 1.0) * 255).astype(np.uint8)


def inpintar(img, m, r=7):
    return cv2.inpaint(img, m.astype(np.uint8) * 255, r, cv2.INPAINT_TELEA)


def tom_de_sobr(img, pele, modo, pele_testa=None):
    """Pixels com cara de sobrancelha na imagem toda (ver "sobr_modo" nas MARCAS)."""
    f = img.astype(np.float32)
    lum = f.mean(2)
    if modo == "cor":
        pt = np.array(pele_testa if pele_testa is not None else pele, np.float32)
        return (np.linalg.norm(f - pt, axis=2) > 85) & (lum < pt.mean() - 40)
    if modo == "branca":
        H = hsv(img)
        return (H[..., 1] < 95) | (H[..., 2] < 120)
    return lum < np.array(pele, np.float32).mean() * 0.55


def pele_da_testa(img, marcas_sobr):
    """Cor da pele em volta das sobrancelhas (saturada e clara), para os modos que comparam com ela."""
    amostras = []
    for c in marcas_sobr:
        x0, y0, x1, y1 = max(c[0] - 150, 0), max(c[1] - 70, 0), min(c[0] + 150, N), min(c[1] + 70, N)
        sub = img[y0:y1, x0:x1]
        H = hsv(sub)
        # (v3: a pele chapada rosa tem saturação ~89; com o corte em 90 a "pele da testa" virava a cor do cabelo)
        ok = (H[..., 1] > 55) & (H[..., 1] < 120) & (H[..., 2] > 170)
        amostras.append(sub[ok].reshape(-1, 3))
    tudo = np.concatenate(amostras, 0) if amostras else np.zeros((0, 3))
    return tuple(int(v) for v in np.median(tudo, 0)) if len(tudo) > 50 else None


def achar_sobr(img, c, pele, jan=(100, 32), modo="escura", pele_testa=None, y_max=None):
    """Sobrancelha: o pedaço com cara de sobrancelha mais perto da marca (escura; castanha; ou clara no velho)."""
    x0, y0 = max(c[0] - jan[0], 0), max(c[1] - jan[1], 0)
    x1, y1 = min(c[0] + jan[0], N), min(c[1] + jan[1], N)
    m = tom_de_sobr(img[y0:y1, x0:x1], pele, modo, pele_testa)
    if y_max is not None:
        m[max(int(y_max) - y0, 0):, :] = False         # não desce no olho
    m = ndimage.binary_opening(m, iterations=1 if modo == "escura" else 2)   # tira ruga e risco fino
    lab, n = ndimage.label(m)
    if n == 0:
        return None
    melhor, nota = 0, -1
    for kk in range(1, n + 1):
        yy, xx = np.nonzero(lab == kk)
        d = math.hypot(xx.mean() - (c[0] - x0), yy.mean() - (c[1] - y0))
        sc = len(xx) / (1 + d / 20)
        if sc > nota:
            melhor, nota = kk, sc
    masc = ndimage.binary_fill_holes(ndimage.binary_closing(lab == melhor, iterations=2))
    # corta o que passa da elipse da sobrancelha (mecha de cabelo grudada na ponta, risco da testa entre as duas)
    yy, xx = np.indices(masc.shape)
    masc &= ((xx - (c[0] - x0)) / (0.85 * jan[0])) ** 2 + ((yy - (c[1] - y0)) / jan[1]) ** 2 < 1.0
    if y_max is not None:
        masc[max(int(y_max) - y0, 0):, :] = False
    full = np.zeros((N, N), bool)
    full[y0:y1, x0:x1] = masc
    if not full.any():
        return None
    ys, xs = np.nonzero(full)
    cor = tuple(int(v) for v in np.median(img[full], 0))
    return {"masc": full, "centro": (xs.mean(), ys.mean()), "cor": cor,
            "caixa": (xs.min(), ys.min(), xs.max(), ys.max())}


def rgba(m, cor, alfa=255):
    out = np.zeros((N, N, 4), np.uint8)
    out[m] = list(cor[:3]) + [alfa]
    return out


def suavizar_alfa(arr, r=1.2):
    a = arr[..., 3].astype(np.float32)
    a = cv2.GaussianBlur(a, (0, 0), r)
    arr[..., 3] = np.clip(a, 0, 255).astype(np.uint8)
    return arr


def mascara_pelo(img, cor_pelo, perto, tol=60):
    """Pelo (bigode/barba) perto da boca: cor parecida com a do pelo -> fica por cima das bocas."""
    if cor_pelo is None:
        return np.zeros((N, N), bool)
    d = np.linalg.norm(img.astype(np.float32) - np.array(cor_pelo, np.float32), axis=2)
    m = (d < tol) & perto
    return ndimage.binary_opening(m, iterations=1)


def transformar_mascara(m, ang, dx, dy, centro, esc=1.0):
    M = cv2.getRotationMatrix2D((float(centro[0]), float(centro[1])), ang, esc)
    M[0, 2] += dx
    M[1, 2] += dy
    return cv2.warpAffine(m.astype(np.uint8) * 255, M, (N, N), flags=cv2.INTER_LINEAR) > 127


def achar_boca(img, c, pele, jan=(110, 30)):
    """Linha/lábio pintado perto da marca: o que difere da pele (mais escuro ou mais vermelho)."""
    x0, y0 = max(c[0] - jan[0], 0), max(c[1] - jan[1], 0)
    x1, y1 = min(c[0] + jan[0], N), min(c[1] + jan[1], N)
    sub = img[y0:y1, x0:x1].astype(np.float32)
    d = np.linalg.norm(sub - np.array(pele, np.float32), axis=2)
    m = ndimage.binary_opening(d > 48, iterations=1)
    lab, n = ndimage.label(m)
    if n == 0:
        return None
    tam = ndimage.sum(m, lab, range(1, n + 1))
    k = 1 + int(np.argmax(tam))
    ys, xs = np.nonzero(lab == k)
    full = np.zeros((N, N), bool)
    full[ys + y0, xs + x0] = True
    return {"masc": full, "centro": (xs.mean() + x0, ys.mean() + y0), "meia": 0.5 * (xs.max() - xs.min())}


def camadas(nome, mk):
    base = np.asarray(Image.open(PASTA / f"{nome}_frente.png").convert("RGB")).copy()
    pele = tuple(int(v) for v in base[mk["pele"][1] - 3:mk["pele"][1] + 4, mk["pele"][0] - 3:mk["pele"][0] + 4]
                 .reshape(-1, 3).mean(0))
    saida = {}
    info = {"olhos": [], "sobr": [], "pele": pele}
    # ---- olhos achados primeiro (só a posição): a cobertura da sobrancelha não pode cobrir o olho desenhado
    olhos_achados = []
    for c in mk["olhos"]:
        o = achar_olho(base, c, pele, jan=mk.get("jan_olho", (78, 40)), oculos=mk.get("oculos", False))
        if o is None and mk.get("olho_tam"):
            # (v3) atrás dos óculos, na pele chapada, o branco não se acha: o olho vai na marca, do tamanho dado
            o = {"centro": c, "a": 1.0, "b": 1.0, "iris_c": c, "iris_r": 5.0, "cor_branco": (246, 240, 230),
                 "cor_iris": (60, 40, 30)}
        if o is not None and mk.get("olho_tam"):
            o["a0"], o["b0"] = o["a"], o["b"]       # o achado (o apagado cobre o olho pintado inteiro: sem halo)
            o["a"], o["b"] = mk["olho_tam"]
            o["centro"] = (c[0], c[1] - 4)
            o["iris_c"] = (c[0], c[1] - 2)
            o["iris_r"] = 0.62 * mk["olho_tam"][1]
            o["cor_branco"] = (246, 240, 230)
        if o is not None:
            o["b"] *= mk.get("abertura", 1.0)
        if o is None:
            print(f"  {nome}: olho em {c} não achado")
            continue
        olhos_achados.append(o)
        info["olhos"].append(o)
    # o que a camada dos olhos desenha por cima (amêndoa, riscos e a asinha), igual ao desenho mais abaixo: a
    # cobertura da sobrancelha (que vai por cima de tudo) não pode esconder isso; o resto ela pode cobrir
    olho_prot = np.zeros((N, N), bool)
    topos = []
    for o in olhos_achados:
        cx, cy = o["centro"]
        lado = -1 if cx < N / 2 else 1
        incl = mk.get("inclina", 4) * lado
        a, b = o["a"] * 1.04, o["b"] * 1.12
        cont = amendoa((cx, cy), a, b, incl)
        w_sup = max(4, int(b * 0.42))
        e = Image.new("L", (N, N), 0)
        de = ImageDraw.Draw(e)
        de.polygon(cont, fill=255)
        de.line(cont[:41], fill=255, width=w_sup, joint="curve")
        de.line(cont[40:] + [cont[0]], fill=255, width=max(2, w_sup // 3), joint="curve")
        ex, ey = cont[0] if lado < 0 else cont[40]
        de.line([(ex, ey), (ex + lado * a * 0.18, ey - b * 0.35)], fill=255, width=max(3, w_sup // 2))
        olho_prot |= ndimage.binary_dilation(np.asarray(e) > 0, iterations=2)
        topos.append((cx, cy - b - w_sup - 3))
    # ---- sobrancelhas (antes do apagado dos olhos: ele não pode comer a sobrancelha)
    sobr = []
    modo_s = mk.get("sobr_modo", "escura")
    pele_testa = pele_da_testa(base, mk["sobr"]) if modo_s != "escura" else None
    for c in mk["sobr"]:
        perto = [t for x, t in topos if abs(x - c[0]) < 150]
        y_max = min(perto) if (perto and mk.get("sobr_corta_olho")) else None
        sb = achar_sobr(base, c, pele, jan=mk.get("jan_sobr", (100, 32)), modo=modo_s, pele_testa=pele_testa,
                        y_max=y_max)
        if sb is None:
            print(f"  {nome}: sobrancelha em {c} não achada")
            continue
        if y_max is not None:
            # o corte reto no olho vira borda redonda (senão a sobrancelha que se mexe sai com um degrau embaixo)
            sb["masc"] = ndimage.binary_opening(sb["masc"], structure=np.ones((3, 3)), iterations=3)
        sobr.append(sb)
        info["sobr"].append({k: v for k, v in sb.items() if k != "masc"})
    m_sobr = np.zeros((N, N), bool)
    for sb in sobr:
        m_sobr |= sb["masc"]
    # ---- olhos: apaga o olho pintado (com as pálpebras) e desenha a amêndoa limpa, do tamanho do achado
    m_apaga = np.zeros((N, N), bool)
    for o in olhos_achados:
        e = Image.new("L", (N, N), 0)
        cx, cy = o["centro"]
        aa, bb = max(o["a"], o.get("a0", 0)), max(o["b"], o.get("b0", 0))
        ImageDraw.Draw(e).ellipse([cx - 1.32 * aa, cy - 2.1 * bb, cx + 1.32 * aa, cy + 1.9 * bb], fill=255)
        m_apaga |= np.asarray(e) > 0
    m_apaga &= ~ndimage.binary_dilation(m_sobr, iterations=2)
    fonte = base.copy()
    fonte[ndimage.binary_dilation(m_sobr, iterations=3)] = pele    # o preenchimento não puxa a cor da sobrancelha
    sem_olhos = inpintar(fonte, m_apaga, 11)
    sem_olhos = np.where(m_apaga[..., None], cv2.GaussianBlur(sem_olhos, (0, 0), 2.0), sem_olhos)
    olhos = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    branco = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    pup = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    meio = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    fech = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    feliz = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    arcos_feliz = []
    a_ap = np.zeros((N, N, 4), np.uint8)
    a_ap[m_apaga] = np.concatenate([sem_olhos[m_apaga], _alfa_suave(m_apaga)[m_apaga][:, None]], 1)
    olhos = Image.alpha_composite(olhos, Image.fromarray(a_ap, "RGBA"))
    do, db, dp = ImageDraw.Draw(olhos), ImageDraw.Draw(branco), ImageDraw.Draw(pup)
    for o in olhos_achados:
        cx, cy = o["centro"]
        lado = -1 if cx < N / 2 else 1
        incl = mk.get("inclina", 4) * lado           # canto de fora um pouco mais alto, como no desenho
        a, b = o["a"] * 1.04, o["b"] * 1.12
        cont = amendoa((cx, cy), a, b, incl)
        do.polygon(cont, fill=tuple(o["cor_branco"]) + (255,))
        db.polygon(cont, fill=(255, 255, 255, 255))
        w_sup = max(4, int(b * 0.42))
        do.line(cont[:41], fill=TINTA, width=w_sup, joint="curve")
        do.line(cont[40:] + [cont[0]], fill=TINTA, width=max(2, w_sup // 3), joint="curve")
        # risco do canto de fora (a "asinha" do desenho)
        ex, ey = cont[0] if lado < 0 else cont[40]
        do.line([(ex, ey), (ex + lado * a * 0.18, ey - b * 0.35)], fill=TINTA, width=max(3, w_sup // 2))
        (ix, iy), r = o["iris_c"], o["iris_r"] * mk.get("iris", 1.0)
        dp.ellipse([ix - r, iy - r, ix + r, iy + r], fill=tuple(o["cor_iris"]) + (255,))
        rp = r * 0.55
        dp.ellipse([ix - rp, iy - rp, ix + rp, iy + rp], fill=(16, 10, 10, 255))
        rb = max(2.0, r * 0.26)
        if not mk.get("sem_brilho"):
            dp.ellipse([ix - r * 0.38 - rb, iy - r * 0.42 - rb, ix - r * 0.38 + rb, iy - r * 0.42 + rb],
                       fill=(252, 250, 244, 255))
        # pálpebras (pele do apagado por cima da amêndoa)
        mm = Image.new("L", (N, N), 0)
        ImageDraw.Draw(mm).polygon(amendoa((cx, cy), a * 1.16, b * 1.5, incl), fill=255)
        mm = ndimage.binary_dilation(np.asarray(mm) > 0, iterations=max(2, w_sup // 2 + 1)) & m_apaga
        cima = mm & (np.indices((N, N))[0] < cy + b * 0.05)
        for msk, im in ((mm, fech), (cima, meio)):
            arr = np.zeros((N, N, 4), np.uint8)
            arr[msk] = np.concatenate([sem_olhos[msk], np.full((msk.sum(), 1), 255, np.uint8)], 1)
            im.alpha_composite(Image.fromarray(arr, "RGBA"))
        d_f, d_m = ImageDraw.Draw(fech), ImageDraw.Draw(meio)
        cil = [(cx - a + 2 * a * t, cy + b * 0.25 + b * 0.35 * math.sin(math.pi * t) + incl * 0.0) for t in np.linspace(0, 1, 26)]
        d_f.line(cil, fill=TINTA, width=w_sup, joint="curve")
        pal = [(cx - a * 1.02 + 2.04 * a * t, cy + b * 0.05 - b * 0.12 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 26)]
        d_m.line(pal, fill=TINTA, width=w_sup, joint="curve")
        # (v9e, regra 391) o "sorriso de olhos": as pontas embaixo e o meio em cima (o fechado do piscar curva para
        # baixo e lê "dormindo"); o arco sobe 0,9 da altura do olho e tem 2,8 vezes o traço da pálpebra (com 1,6 dava 1,3-2 px no plano médio a 540 e sumia a 0,5x; regra 397)
        # (12ª passada, baixo 5, regra 404: de 3/4 a tampa deixava à vista o vinco escuro do canto de dentro e o arco
        # tinha falhas de 1-2 px) a tampa vai 7 px além para o lado do nariz (a faixa nova pintada a partir da borda)
        # e o arco é um traço cheio, com um círculo a cada ponto
        lado_nariz = 1 if cx < N / 2 else -1
        mm_f = mm | np.roll(mm, 7 * lado_nariz, axis=1)
        mm_f = ndimage.binary_dilation(mm_f, iterations=2) & ~ndimage.binary_dilation(m_sobr, iterations=2)
        faixa = mm_f & ~mm
        cor_f = np.where(mm[..., None], sem_olhos, inpintar(sem_olhos, faixa, 7))
        arr = np.zeros((N, N, 4), np.uint8)
        arr[mm_f] = np.concatenate([cor_f[mm_f], np.full((mm_f.sum(), 1), 255, np.uint8)], 1)
        feliz.alpha_composite(Image.fromarray(arr, "RGBA"))
        arco = [(cx - a * 1.02 + 2.04 * a * t, cy + b * 0.38 - b * 0.88 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 120)]
        arcos_feliz.append((arco, int(w_sup * 2.8)))      # o traço vai por cima do vinco apagado (depois do laço)
    if mk.get("vinco_feliz"):                          # (regra 404) apaga os vincos de dentro, só no olho feliz
        mv = Image.new("L", (N, N), 0)
        for (vx, vy, vrx, vry) in mk["vinco_feliz"]:
            ImageDraw.Draw(mv).ellipse([vx - vrx, vy - vry, vx + vrx, vy + vry], fill=255)
        m_v = (np.asarray(mv) > 0) & ~ndimage.binary_dilation(m_sobr, iterations=2)
        cor_v = inpintar(sem_olhos, m_v, 9)
        arr = np.zeros((N, N, 4), np.uint8)
        arr[m_v] = np.concatenate([cor_v[m_v], _alfa_suave(m_v, 5)[m_v][:, None]], 1)
        feliz.alpha_composite(Image.fromarray(arr, "RGBA"))
    d_fz = ImageDraw.Draw(feliz)
    for arco, w_f in arcos_feliz:
        d_fz.line(arco, fill=TINTA, width=w_f, joint="curve")
        for x, y in arco:
            d_fz.ellipse([x - w_f / 2, y - w_f / 2, x + w_f / 2, y + w_f / 2], fill=TINTA)
    saida["olhos"] = np.asarray(olhos)
    saida["branco"] = np.asarray(branco)
    saida["pupilas"] = np.asarray(pup)
    saida["meio"] = np.asarray(meio)
    saida["fechado"] = np.asarray(fech)
    saida["feliz"] = np.asarray(feliz)
    # ---- sobrancelhas de expressão: apaga (cobre com a pele de perto) e põe a mesma forma girada/movida
    if sobr:
        lum0 = base.astype(np.float32).mean(2)
        olho_perto = ndimage.binary_dilation(m_apaga, iterations=2)
        if modo_s == "escura":
            tom_sobr = lum0 < np.array(pele, np.float32).mean() * 0.62
        else:
            tom_sobr = tom_de_sobr(base, pele, modo_s, pele_testa)
        # cabelo: manchas grandes da cor da sobrancelha que não são ela (na têmpora a ponta da sobrancelha encosta
        # no cabelo, e a cobertura não pode borrar o cabelo)
        # cabelo é o que sobe acima das sobrancelhas ou passa das pontas de fora (a sombra do olho com o risco do
        # nariz também é grande, mas fica embaixo: não é cabelo)
        topo_s = min(sb["caixa"][1] for sb in sobr) - 30
        esq_s = min(sb["caixa"][0] for sb in sobr) - 40
        dir_s = max(sb["caixa"][2] for sb in sobr) + 40
        yy_, xx_ = np.indices((N, N))
        longe_cab = (yy_ < topo_s) | (xx_ < esq_s) | (xx_ > dir_s)
        lab0, n0 = ndimage.label(tom_sobr & ~ndimage.binary_dilation(m_sobr, iterations=3))
        cabelo = np.zeros((N, N), bool)
        if n0:
            tam0 = ndimage.sum(np.ones((N, N)), lab0, range(1, n0 + 1))
            fora = ndimage.sum(longe_cab, lab0, range(1, n0 + 1))
            grandes = [k + 1 for k in range(n0) if tam0[k] > 4000 and fora[k] > 1500]
            if grandes:
                cabelo = np.isin(lab0, grandes)
        # apaga a sobrancelha do desenho com folga (o traço fino da ponta ficava como fantasma por cima da nova):
        # o que tem a cor da sobrancelha na caixa alargada também sai (a ponta de dentro passa da elipse do achado)
        apaga_s = ndimage.binary_dilation(m_sobr, iterations=11)
        for sb in sobr:
            x0, y0, x1, y1 = sb["caixa"]
            cx0, cy0, cx1, cy1 = max(x0 - 34, 0), max(y0 - 12, 0), min(x1 + 34, N), min(y1 + 12, N)
            sub = (tom_sobr & ~cabelo & ~olho_perto & ~olho_prot & ~ndimage.binary_dilation(m_sobr, iterations=3))[cy0:cy1, cx0:cx1]
            lab_c, n_c = ndimage.label(sub)
            borda_c = set(np.unique(np.concatenate([lab_c[0], lab_c[-1], lab_c[:, 0], lab_c[:, -1]]))) - {0}
            soltos = np.isin(lab_c, [k for k in range(1, n_c + 1) if k not in borda_c])
            caixa = np.zeros((N, N), bool)
            caixa[cy0:cy1, cx0:cx1] = soltos
            apaga_s |= ndimage.binary_dilation(caixa, iterations=4)
        # a ponta da sobrancelha que passa da elipse do achado (rabo de fora, ponta de dentro) e continua grudada
        # nela: o que tem a cor dela e está ligado a ela, até 40 px (16 nos modos de cor, em que os riscos da testa
        # também têm a cor da sobrancelha), sai também; nunca abaixo do topo do olho
        perm = tom_sobr & ~cabelo & ~olho_prot
        for (tx, ty) in topos:
            perm[int(max(ty, 0)):, int(max(tx - 140, 0)):int(min(tx + 140, N))] = False
        cauda = ndimage.binary_dilation(m_sobr, iterations=40 if modo_s == "escura" else 16, mask=perm | m_sobr)
        apaga_s |= ndimage.binary_dilation(cauda, iterations=4) & ~olho_prot
        # halo claro em volta da sobrancelha do desenho (sobra do realce da projeção): entra no apagado inteiro,
        # senão a borda da cobertura passa por ele e fica um contorno claro em volta da sobrancelha nova
        perto_s = ndimage.binary_dilation(apaga_s, iterations=8) & ~olho_perto & ~cabelo
        longe_s = ndimage.binary_dilation(apaga_s, iterations=20) & ~ndimage.binary_dilation(apaga_s, iterations=10)
        longe_s &= ~olho_perto & ~ndimage.binary_dilation(cabelo, iterations=3) & ~tom_sobr
        ref = float(np.median(lum0[longe_s])) if longe_s.any() else float(np.mean(pele))
        cor_ref = np.median(base[longe_s].astype(np.float32), 0) if longe_s.any() else np.array(pele, np.float32)
        halo = perto_s & (lum0 > ref + 4) & ~apaga_s
        apaga_s |= ndimage.binary_dilation(halo, iterations=3) & ~cabelo & ~olho_perto
        apaga_s = ndimage.binary_fill_holes(ndimage.binary_closing(apaga_s, iterations=3)) & ~cabelo & ~olho_prot
        # cor da cobertura: média lisa da pele boa em volta (sem halo, sem olho, sem cabelo, sem traço), puxada para
        # dentro pela média ponderada; perto da testa vale a testa, perto da pálpebra vale a pálpebra
        anel = ndimage.binary_dilation(apaga_s, iterations=24) & ~ndimage.binary_dilation(apaga_s, iterations=3)
        boa = anel & ~olho_perto & ~ndimage.binary_dilation(cabelo, iterations=3) & ~tom_sobr
        # pele boa pela cor (o brilho só deixava passar a mistura de halo com cabelo, que acinzentava a cobertura)
        boa &= np.linalg.norm(base.astype(np.float32) - cor_ref, axis=2) < 18
        # borda macia: o remendo some na pele em volta (sem contorno); o cabelo fica intacto
        alfa_s = cv2.GaussianBlur(ndimage.binary_dilation(apaga_s, iterations=2).astype(np.float32), (0, 0), 3.0)
        alfa_s = np.clip(alfa_s * 1.6, 0, 1)
        # perto do cabelo a cobertura vai sumindo conforme o pixel do desenho se parece com o cabelo: a borda
        # antisserrilhada do cabelo continua a do desenho (corte seco deixava a borda em degraus)
        viz = ndimage.binary_dilation(cabelo, iterations=6) & ~ndimage.binary_dilation(m_sobr, iterations=2)
        if cabelo.any() and viz.any():
            perto_cab = cabelo & ndimage.binary_dilation(apaga_s, iterations=24)
            cor_cab = np.median(base[perto_cab if perto_cab.any() else cabelo].astype(np.float32), 0)
            bf = base.astype(np.float32)
            d_cab = np.linalg.norm(bf - cor_cab, axis=2)
            d_pel = np.linalg.norm(bf - cor_ref, axis=2)
            f = np.clip((d_cab / (d_cab + d_pel + 1e-6) - 0.3) / 0.45, 0, 1)
            f = cv2.GaussianBlur(f.astype(np.float32), (0, 0), 0.7)
            alfa_s[viz] *= f[viz]
        alfa_s[cabelo] = 0.0
        alfa_s *= 1.0 - cv2.GaussianBlur(olho_prot.astype(np.float32), (0, 0), 1.0)   # o olho desenhado fica
        # média ponderada em três escalas, misturadas sem degrau (a troca seca de escala fazia um disco claro):
        # perto da pele boa vale a escala fina; longe, a mais larga
        bf = base.astype(np.float32)
        cheio = None
        for sig in (24.0, 12.0, 6.0):
            w = cv2.GaussianBlur(boa.astype(np.float32), (0, 0), sig)
            c = cv2.GaussianBlur(bf * boa[..., None], (0, 0), sig) / np.maximum(w, 1e-6)[..., None]
            if cheio is None:
                cheio = np.where((w > 1e-4)[..., None], c, np.array(cor_ref, np.float32))
            else:
                t = np.clip(w / 0.25, 0, 1)[..., None]
                cheio = t * c + (1 - t) * cheio
        zona_s = alfa_s > 0.01                      # a cor lisa vale também na borda macia (passa aos poucos)
        sem_sobr = bf.copy()
        sem_sobr[zona_s] = cheio[zona_s]
        sem_sobr = np.clip(sem_sobr, 0, 255).astype(np.uint8)
        if os.environ.get("ROSTO_DEBUG"):
            dbg = base.copy()
            dbg[apaga_s] = (dbg[apaga_s] * 0.5 + np.array([0, 0, 255]) * 0.5).astype(np.uint8)
            dbg[m_sobr] = (0, 255, 0)
            dbg[cabelo] = (255, 0, 0)
            dbg[olho_prot] = (255, 255, 0)
            dbg[boa] = (dbg[boa] * 0.6 + np.array([255, 255, 255]) * 0.4).astype(np.uint8)
            Image.fromarray(np.concatenate([dbg, (np.stack([alfa_s] * 3, 2) * 255).astype(np.uint8)], 1)).save(
                PASTA / f"{nome}_debug_sobr.png")
        altura = min(36, max(sb["caixa"][3] - sb["caixa"][1] for sb in sobr))   # sobrancelha grande não voa
        expr = {"brava": (13, 0.35), "triste": (-13, -0.35), "surpresa": (0, -1.15), "contente": (-5, -0.55),
                "contente_alta": (-7, -1.05)}
        expr.update(mk.get("expr_sobr", {}))
        glab = mk.get("glabela")
        if glab:                                   # (regra 400) a testa lisa entre as sobrancelhas, só no "contente"
            gx, gy, grx, gry = glab
            mg = Image.new("L", (N, N), 0)
            ImageDraw.Draw(mg).ellipse([gx - grx, gy - gry, gx + grx, gy + gry], fill=255)
            m_glab = np.asarray(mg) > 0
            sem_glab = inpintar(sem_sobr, m_glab, 13)
            a_glab = _alfa_suave(m_glab)
        for nm, (giro, sobe) in expr.items():
            arr = np.zeros((N, N, 4), np.uint8)
            zona = alfa_s > 0.01
            arr[zona, :3] = sem_sobr[zona]
            arr[zona, 3] = np.clip(alfa_s[zona] * 255, 0, 255).astype(np.uint8)
            if glab and nm.startswith("contente"):
                arr[m_glab, :3] = sem_glab[m_glab]
                arr[m_glab, 3] = np.maximum(arr[m_glab, 3], a_glab[m_glab])
            for sb in sobr:
                lado = -1 if sb["centro"][0] < N / 2 else 1
                # ângulo positivo = anti-horário na tela; brava: a ponta de dentro (perto do nariz) desce
                M = cv2.getRotationMatrix2D((float(sb["centro"][0]), float(sb["centro"][1])), giro * lado, 1.0)
                M[1, 2] += sobe * altura
                cor_nova = cv2.warpAffine(base, M, (N, N), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                a = cv2.warpAffine(sb["masc"].astype(np.float32), M, (N, N), flags=cv2.INTER_LINEAR)
                a = np.clip(cv2.GaussianBlur(a, (0, 0), 0.6) * 1.15, 0, 1)[..., None]   # borda lisa
                rgb = arr[..., :3].astype(np.float32)
                A = arr[..., 3:4].astype(np.float32) / 255.0
                sai_a = a + A * (1 - a)                       # "por cima", com alfa reto
                sai = (cor_nova.astype(np.float32) * a + rgb * A * (1 - a)) / np.maximum(sai_a, 1e-6)
                arr[..., :3] = np.clip(sai, 0, 255).astype(np.uint8)
                arr[..., 3] = np.clip(sai_a[..., 0] * 255, 0, 255).astype(np.uint8)
            saida[f"sobr_{nm}"] = arr
    # ---- bocas
    bx, by = mk["boca"]
    bc = achar_boca(base, (bx, by), pele, mk.get("jan_boca", (110, 30))) if mk.get("pelo") is None else None
    if bc is not None:
        bx, by = int(bc["centro"][0]), int(bc["centro"][1])
    larg = (bc["meia"] if bc is not None else (52 if mk.get("pelo") else 60)) * mk.get("boca_larg", 1.0)
    perto = np.zeros((N, N), bool)
    perto[max(by - 100, 0):by + 6, max(bx - 170, 0):bx + 170] = True
    pelo = mascara_pelo(base, mk.get("pelo"), perto)
    if bc is not None:
        apaga_b = ndimage.binary_dilation(bc["masc"], iterations=6)
        sem_boca = inpintar(base, apaga_b, 9)
    else:
        apaga_b = np.zeros((N, N), bool)
        sem_boca = base

    def boca(desenho, sobre_pelo=False):
        arr0 = np.zeros((N, N, 4), np.uint8)
        arr0[apaga_b] = np.concatenate([sem_boca[apaga_b], _alfa_suave(apaga_b)[apaga_b][:, None]], 1)
        im = Image.fromarray(arr0, "RGBA")
        desenho(ImageDraw.Draw(im))
        arr = np.asarray(im).copy()
        if not sobre_pelo:
            arr[pelo] = 0                                   # o bigode fica por cima
        return arr

    def aberta(d, ab, w, arred=False):
        forma = [(bx + w * math.cos(u), by + ab * 0.35 + ab * math.sin(u) * (0.45 if math.sin(u) < 0 else 1.0))
                 for u in np.linspace(0, 2 * math.pi, 56)]
        d.polygon(forma, fill=(92, 24, 32, 255))
        if not arred:
            topo = min(y for _, y in forma)
            d.polygon([(x, min(y, topo + ab * 0.28)) for x, y in forma if y < by + ab * 0.35], fill=(246, 240, 228, 255))
        lingua = [(bx + w * 0.55 * math.cos(u), by + ab * 0.9 + ab * 0.32 * math.sin(u)) for u in np.linspace(0, math.pi, 20)]
        d.polygon(lingua, fill=(196, 88, 96, 255))
        d.line(forma + [forma[0]], fill=TINTA, width=5, joint="curve")

    def curva(d, k):
        pts = [(bx - larg + 2 * larg * t, by + k * 9 - k * 18 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 30)]
        d.line(pts, fill=TINTA, width=6, joint="curve")
        for x, y in (pts[0], pts[-1]):
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=TINTA)
    def sorriso_d(d):
        w = larg * 1.18
        h_s = 32
        topo = [(bx - w + 2 * w * t, by - 4 + 4 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 20)]
        baixo = [(bx + w - 2 * w * t, by - 4 + h_s * math.sin(math.pi * t)) for t in np.linspace(0, 1, 26)]
        forma = topo + baixo
        d.polygon(forma, fill=(250, 244, 234, 255))
        d.line(forma + [forma[0]], fill=TINTA, width=5, joint="curve")

    def sorriso_largo(d):
        """(Opus) Sorriso aberto em meia-lua para quem tem bigode: miolo escuro, os dentes de cima numa faixa e o
        contorno de tinta; desenhado abaixo do bigode para aparecer (o sorriso de traço sumia sob o bigode 3D)."""
        w = larg * 1.25
        prof = 34
        cima = [(bx - w + 2 * w * t, by - 3 + 6 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 24)]
        baixo = [(bx + w - 2 * w * t, by + 3 + prof * math.sin(math.pi * t) ** 0.9) for t in np.linspace(0, 1, 30)]
        forma = cima + baixo
        d.polygon(forma, fill=(92, 24, 32, 255))
        dentes = cima + [(bx + w * 0.86 - 2 * w * 0.86 * t, by + 3 + 11 * math.sin(math.pi * t)) for t in
                         np.linspace(0, 1, 24)]
        d.polygon(dentes, fill=(248, 242, 230, 255))
        d.line(forma + [forma[0]], fill=TINTA, width=5, joint="curve")

    saida["boca_a"] = boca(lambda d: aberta(d, ab=30, w=larg * 0.85))
    saida["boca_o"] = boca(lambda d: aberta(d, ab=26, w=larg * 0.45, arred=True))
    saida["boca_sorriso"] = boca(sorriso_largo if mk.get("sorriso_largo") else
                                 (sorriso_d if mk.get("sorriso_aberto") else (lambda d: curva(d, -1))),
                                 sobre_pelo=bool(mk.get("sorriso_sobre_pelo")))
    saida["boca_triste"] = boca(lambda d: curva(d, 1))

    # (14ª passada do s20, regra 420) o riso aberto: o sorriso esticado 1,75 vez para baixo a partir do alto dos dentes
    # (a boca mais aberta, o mesmo desenho). O do Levi saiu assim do sorriso pintado à mão (`rosto/levi_levi_boca_sorriso.png`,
    # que não se regrava, regra 389); o "a" dele tinha ~5 px a 540 e não lia riso
    nao_gravar = set()
    if mk.get("sorriso_pintado") and (PASTA_PINTADOS / f"{nome}_boca_sorriso.png").exists():
        saida["boca_sorriso"] = np.asarray(Image.open(PASTA_PINTADOS / f"{nome}_boca_sorriso.png").convert("RGBA")).copy()
        nao_gravar.add("boca_sorriso")
    saida["boca_riso"] = riso_de_sorriso(saida["boca_sorriso"])

    if mk.get("labio"):
        # (16ª rodada, regras 426 e 435) o lábio do desenho de cantos para baixo sai (pintado com a barba de volta) e
        # entra um lábio desenhado: reto (neutra) ou de pontas para cima (o sorriso fechado, o rosto que se ilumina antes
        # do riso). O riso também cobre o lábio velho (a ponta rosa cruzava os dentes)
        lx0, ly0, lx1, ly1 = mk["labio"]
        f_ = base.astype(np.int32)
        rosa_m = np.zeros((N, N), bool)
        rosa_m[ly0:ly1, lx0:lx1] = ((f_[..., 0] > 170) & (f_[..., 0] - f_[..., 2] > 55))[ly0:ly1, lx0:lx1]
        rosa_0 = ndimage.binary_opening(rosa_m, iterations=1)
        miolo = ndimage.binary_erosion(rosa_0, iterations=3)
        cor_lab = tuple(int(v) for v in np.median(base[miolo if miolo.any() else rosa_0], axis=0))
        # (com 4 px de folga a pintura puxava o rosa da borda e ficava um fantasma do arco, avermelhado) 9 px de folga, e o
        # preenchimento puxado metade para a cor mediana da barba em volta
        rosa_m = ndimage.binary_dilation(rosa_0, iterations=9)
        anel = ndimage.binary_dilation(rosa_m, iterations=6) & ~rosa_m
        cor_barba = np.median(base[anel], axis=0)
        sem_lab = inpintar(base, rosa_m, 15).astype(np.float32)
        sem_lab[rosa_m] = sem_lab[rosa_m] * 0.5 + cor_barba * 0.5
        sem_lab = np.clip(sem_lab, 0, 255).astype(np.uint8)

        def tampa_labio():
            arr0 = np.zeros((N, N, 4), np.uint8)
            arr0[rosa_m] = np.concatenate([sem_lab[rosa_m], _alfa_suave(rosa_m, 4)[rosa_m][:, None]], 1)
            return Image.fromarray(arr0, "RGBA")

        def labio(curva, w_, grosso=20, traco=8, gancho=0, dobra=None):
            """curva 0: lábio reto (neutra); curva > 0: as pontas sobem `curva` px (sorriso fechado). `gancho`: o traço
            sobe mais esse tanto de px em cada ponta, curvando para fora (o canto do sorriso pintado à mão); `dobra`:
            (dx, dy, alto) as dobras "( )" das bochechas, arcos curtos fora de cada ponta."""
            im_ = tampa_labio()
            d_ = ImageDraw.Draw(im_)
            yc = by + 6
            ts = np.linspace(0, 1, 40)
            topo = [(bx - w_ + 2 * w_ * t, yc - curva + curva * math.sin(math.pi * t) * 1.0) for t in ts]
            fundo = [(x, y + 6 + grosso * math.sin(math.pi * t)) for (x, y), t in zip(topo[::-1], ts[::-1])]
            d_.polygon(topo + fundo, fill=cor_lab + (255,))
            d_.line(topo, fill=TINTA, width=traco, joint="curve")          # (fino, sumia a 540)
            r_ = traco / 2
            for x, y in (topo[0], topo[-1]):
                d_.ellipse([x - r_, y - r_, x + r_, y + r_], fill=TINTA)
            for lado, (x0, y0) in ((-1, topo[0]), (1, topo[-1])):
                if gancho:
                    gp = [(x0 + lado * gancho * 0.35 * math.sin(math.pi / 2 * u), y0 - gancho * u) for u in np.linspace(0, 1, 12)]
                    d_.line(gp, fill=TINTA, width=traco, joint="curve")
                    xe, ye = gp[-1]
                    d_.ellipse([xe - r_, ye - r_, xe + r_, ye + r_], fill=TINTA)
                if dobra:
                    dx, dy, alto = dobra
                    cx_, cy_ = x0 + lado * dx, y0 + dy
                    arco = [(cx_ + lado * alto * 0.30 * math.sin(math.pi * u), cy_ - alto / 2 + alto * u) for u in np.linspace(0, 1, 14)]
                    d_.line(arco, fill=TINTA, width=max(6, traco - 2), joint="curve")
                    for xe, ye in (arco[0], arco[-1]):
                        d_.ellipse([xe - 3, ye - 3, xe + 3, ye + 3], fill=TINTA)
            return np.asarray(im_)

        saida["boca_neutra"] = labio(0, larg * 1.5)
        # (16ª passada, médio 3, regras 438 e 439: com as pontas a 16 px, o lábio de 26 e o traço de 8 px na textura, a
        # 540 o sorriso fechado tinha 2-3 px e leu "meio sorriso, ironia") medido em px de TELA: neste plano há ~6,5 px de
        # textura por px a 540, então as pontas sobem 40 (6 px), o lábio tem 32 (5 px), o traço 13 (2 px), com o gancho do
        # canto do sorriso pintado
        f_lab = mk.get("sorriso_fechado", {})
        saida["boca_sorriso_fechado"] = labio(f_lab.get("curva", 16), larg * f_lab.get("larg", 1.9),
                                              grosso=f_lab.get("grosso", 20), traco=f_lab.get("traco", 8),
                                              gancho=f_lab.get("gancho", 0), dobra=f_lab.get("dobra"))
        riso_im = tampa_labio()
        riso_im.alpha_composite(Image.fromarray(np.ascontiguousarray(saida["boca_riso"]), "RGBA"))
        saida["boca_riso"] = np.asarray(riso_im)
        # (16ª passada, baixo 2: o sorriso de dentes pintado à mão não cobre o beiço, e as "asas" rosa apareciam embaixo
        # das pontas, sumindo e voltando a cada troca com o riso) o mesmo sorriso, com a tampa do lábio por baixo
        cob_im = tampa_labio()
        cob_im.alpha_composite(Image.fromarray(np.ascontiguousarray(saida["boca_sorriso"]), "RGBA"))
        saida["boca_sorriso_coberto"] = np.asarray(cob_im)
    for k, arr in saida.items():
        if k in nao_gravar:                                 # (regra 389) o pintado à mão não se regrava
            continue
        Image.fromarray(np.ascontiguousarray(arr), "RGBA").save(PASTA / f"{nome}_{k}.png")
    ordem = ["olhos", "pupilas", "meio", "fechado", "feliz", "sobr_brava", "sobr_triste", "sobr_surpresa", "sobr_contente",
             "sobr_contente_alta",
             "boca_a", "boca_o", "boca_sorriso", "boca_triste", "boca_riso", "boca_neutra", "boca_sorriso_fechado",
             "boca_sorriso_coberto"]
    json.dump({"camadas": [k for k in ordem if k in saida], "mascara_pupila": "branco", "pele": pele,
               "palpebra_neutra": mk.get("palpebra_neutra"),
               "olhos": [{"centro": o["centro"], "a": o["a"], "b": o["b"]} for o in olhos_achados]},
              open(PASTA / f"{nome}_camadas.json", "w"), ensure_ascii=False,
              default=lambda v: [float(x) for x in v] if isinstance(v, (tuple, list, np.ndarray)) else float(v))
    conferir(nome, base, saida)
    print(f"[rosto] {nome}: {len(olhos_achados)} olhos, {len(sobr)} sobrancelhas, boca {'achada' if bc else 'pela marca'}"
          f", pele {pele}")


def riso_de_sorriso(arr, k=1.75):
    """(15ª passada do s20, regras 420 e 428) o riso aberto a partir de uma camada de sorriso: os dentes e o traço de cima
    ficam do tamanho do sorriso; abaixo da última linha dos dentes, a boca cresce `k` vezes para baixo e o miolo vira o
    escuro da boca, com uma língua menor e mais escura embaixo (esticar a camada inteira leu "mostrando a língua")."""
    arr = np.asarray(arr)
    a = arr[..., 3] > 10
    if not a.any():
        return arr
    ys, xs = np.where(a)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    lum = arr[..., :3].astype(np.int32).mean(axis=2)
    brancos = np.where(((lum > 215) & a).any(axis=1))[0]
    yd = int(brancos.max()) + 1 if len(brancos) else (y0 + y1) // 2      # a linha logo abaixo dos dentes
    im = Image.fromarray(np.ascontiguousarray(arr), "RGBA")
    baixo = im.crop((x0 - 2, yd, x1 + 3, y1 + 2))
    alto_novo = max(1, int(baixo.height * k))
    baixo = np.asarray(baixo.resize((baixo.width, alto_novo), Image.LANCZOS)).copy()
    lb = baixo[..., :3].astype(np.int32).mean(axis=2)
    miolo = (baixo[..., 3] > 10) & (lb >= 80)
    baixo[miolo, :3] = (92, 24, 32)                               # o escuro da boca
    hh, ww = baixo.shape[:2]
    yy, xx = np.mgrid[0:hh, 0:ww]
    lingua = (((xx - ww / 2) / (ww * 0.24)) ** 2 + ((yy - hh * 0.78) / (hh * 0.2)) ** 2) <= 1.0
    baixo[lingua & miolo, :3] = (168, 66, 78)                     # a língua menor e mais escura
    out = np.zeros_like(arr)
    out[:yd] = arr[:yd]
    y_fim = min(out.shape[0], yd + hh)
    reg = out[yd:y_fim, x0 - 2:x0 - 2 + ww]
    src = baixo[:y_fim - yd]
    m = src[..., 3] > 0
    reg[m] = src[m]
    return out


def compor(base, saida, nomes, desloc=(0, 0)):
    out = Image.fromarray(base).convert("RGBA")
    for nm in nomes:
        arr = saida[nm]
        if nm == "pupilas":
            im = Image.fromarray(arr, "RGBA")
            im = im.transform(im.size, Image.AFFINE, (1, 0, -desloc[0], 0, 1, -desloc[1]))
            arr2 = np.asarray(im).copy()
            arr2[..., 3] = (arr2[..., 3].astype(np.float32) * (saida["branco"][..., 3] / 255.0)).astype(np.uint8)
            out = Image.alpha_composite(out, Image.fromarray(arr2, "RGBA"))
        else:
            out = Image.alpha_composite(out, Image.fromarray(arr, "RGBA"))
    return out.convert("RGB")


def conferir(nome, base, saida):
    """Folha de conferência: neutro (desenho), olhar para os lados, piscar, meio, sobrancelhas e bocas."""
    casos = [("desenho aprovado", []), ("neutro", ["olhos", "pupilas"]), ("olha p/ esquerda", ["olhos", "pupilas"], (-12, 0)),
             ("olha p/ direita", ["olhos", "pupilas"], (12, 0)), ("fechado", ["olhos", "pupilas", "fechado"]),
             ("desconfiado", ["olhos", "pupilas", "meio"]), ("bravo", ["olhos", "pupilas", "sobr_brava", "boca_triste"]),
             ("triste", ["olhos", "pupilas", "sobr_triste", "boca_triste"]),
             ("surpreso", ["olhos", "pupilas", "sobr_surpresa", "boca_o"]),
             ("fala A", ["olhos", "pupilas", "boca_a"]), ("sorriso", ["olhos", "pupilas", "boca_sorriso"]),
             ("fala O", ["olhos", "pupilas", "boca_o"]),
             ("contente", ["olhos", "pupilas", "feliz", "sobr_contente", "boca_sorriso"])]
    tiles = []
    for caso in casos:
        rot, nomes = caso[0], caso[1]
        des = caso[2] if len(caso) > 2 else (0, 0)
        im = compor(base, saida, nomes, des).crop((140, 200, 884, 944)).resize((300, 300))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 300, 18], fill=(0, 0, 0))
        d.text((4, 3), rot, fill=(255, 255, 255))
        tiles.append(im)
    folha = Image.new("RGB", (300 * 6, 300 * ((len(tiles) + 5) // 6)))
    for i, t in enumerate(tiles):
        folha.paste(t, ((i % 6) * 300, (i // 6) * 300))
    folha.save(PASTA / f"{nome}_conferir.png")


if __name__ == "__main__":
    nomes = sys.argv[1:] or list(MARCAS)
    for nm in nomes:
        camadas(nm, MARCAS[nm])

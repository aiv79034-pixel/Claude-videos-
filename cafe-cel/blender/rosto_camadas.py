"""Rosto 2D sobre a cabeça 3D, passo 2: desenha as camadas do rosto na projeção de frente (1024 px = o quadrado
de rosto_mapa.py), no traço da referência (tinta #141016, cor chapada).
Para cada personagem:
  <n>_olhos.png      apaga os olhos pintados (pele) e desenha o branco do olho com contorno
  <n>_branco.png     máscara do branco (as pupilas só aparecem dentro dela)
  <n>_pupilas.png    pupilas na posição neutra (o shader desloca)
  <n>_fechado.png    pálpebras fechadas (piscar)
  <n>_boca.png       boca aberta (grito), apagando a boca pintada
python3 rosto_camadas.py"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

PASTA = Path(__file__).parent / "rosto"
N = 1024
TINTA = (20, 16, 22, 255)
BRANCO = (246, 240, 228, 255)

PERSONAGENS = {
    # olhos: centro (x, y) em px da projeção, meia largura, meia altura, inclinação (graus, + = canto de fora sobe)
    "policial": {"olhos": [((348, 548), 50, 17, -10), ((624, 548), 50, 17, 10)], "pupila": 10,
                 "pele_em": (300, 610), "boca": None, "espessura": 7},
    "menino": {"olhos": [((378, 497), 44, 20, 0), ((586, 493), 44, 20, 0)], "pupila": 9,
               "pele_em": (420, 610), "boca": ((470, 688), 52, 34), "espessura": 6, "cabelo_na_frente": True},
    # menino refeito em pose A (29/11/2026): projeção de rosto_mapa.py sobre tripo_recebidos/menino_rig_apose.glb
    "menino2": {"olhos": [((380, 558), 46, 20, 0), ((597, 562), 46, 20, 0)], "pupila": 9,
                "pele_em": (480, 680), "boca": ((478, 736), 50, 32), "espessura": 6, "cabelo_na_frente": True},
}


def amendoa(c, a, b, incl, n=40):
    """Contorno de olho em amêndoa: arco de cima mais alto que o de baixo."""
    cx, cy = c
    t = math.radians(incl)
    pts = []
    for i in range(n + 1):
        u = math.pi * i / n
        x, y = -a * math.cos(u), -b * math.sin(u)             # arco de cima
        pts.append((x, y))
    for i in range(1, n):
        u = math.pi * i / n
        x, y = a * math.cos(u), b * 0.75 * math.sin(u)        # arco de baixo, mais raso
        pts.append((x, y))
    out = []
    for x, y in pts:
        out.append((cx + x * math.cos(t) - y * math.sin(t), cy + x * math.sin(t) + y * math.cos(t)))
    return out


def tinta_linha(dr, pts, w, fechar=False):
    seq = pts + ([pts[0]] if fechar else [])
    dr.line(seq, fill=TINTA, width=w, joint="curve")
    for x, y in (seq[0], seq[-1]):
        dr.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=TINTA)


def camadas(nome, cfg):
    base = Image.open(PASTA / f"{nome}_frente.png").convert("RGB")
    pele = base.getpixel(cfg["pele_em"]) + (255,)
    w = cfg["espessura"]
    olhos = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    branco = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    pupilas = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    fechado = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    do, db, dp, df = (ImageDraw.Draw(x) for x in (olhos, branco, pupilas, fechado))
    for (c, a, b, incl) in cfg["olhos"]:
        # apaga o olho pintado com pele, um pouco maior que o olho novo
        do.ellipse([c[0] - a * 1.35, c[1] - b * 1.9, c[0] + a * 1.35, c[1] + b * 1.7], fill=pele)
        contorno = amendoa(c, a, b, incl)
        do.polygon(contorno, fill=BRANCO)
        db.polygon(contorno, fill=(255, 255, 255, 255))
        tinta_linha(do, contorno[:41], int(w * 1.3))           # pálpebra de cima mais grossa
        tinta_linha(do, contorno[40:] + [contorno[0]], max(2, w // 2))
        r = cfg["pupila"]
        dp.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=TINTA)
        # fechado: pele por cima do olho todo e a linha dos cílios em curva para baixo
        df.ellipse([c[0] - a * 1.35, c[1] - b * 1.9, c[0] + a * 1.35, c[1] + b * 1.7], fill=pele)
        cilios = []
        for i in range(21):
            u = i / 20
            x = -a + 2 * a * u
            y = b * 0.45 * math.sin(math.pi * u)
            t = math.radians(incl)
            cilios.append((c[0] + x * math.cos(t) - y * math.sin(t), c[1] + x * math.sin(t) + y * math.cos(t)))
        tinta_linha(df, cilios, int(w * 1.3))
    if cfg.get("cabelo_na_frente"):
        # mecha de cabelo grossa na frente do olho: escuro largo (o traço fino do olho some na abertura morfológica)
        cinza = base.convert("L")
        escuro = cinza.point(lambda v: 255 if v < 45 else 0)
        mecha = escuro.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.MaxFilter(11))
        # só conta como cabelo o escuro ligado à cabeleira (a íris pintada é uma mancha solta e não entra)
        ImageDraw.floodfill(mecha, (512, 120), 128)
        livre = mecha.point(lambda v: 0 if v == 128 else 255)
        for img in (olhos, pupilas, fechado):
            a = img.getchannel("A")
            img.putalpha(Image.composite(a, Image.new("L", a.size, 0), livre))
    olhos.save(PASTA / f"{nome}_olhos.png")
    branco.filter(ImageFilter.MinFilter(3)).save(PASTA / f"{nome}_branco.png")
    pupilas.save(PASTA / f"{nome}_pupilas.png")
    fechado.save(PASTA / f"{nome}_fechado.png")
    if cfg["boca"]:
        (bx, by), ba, bb = cfg["boca"]
        boca = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        dbo = ImageDraw.Draw(boca)
        dbo.ellipse([bx - ba * 1.25, by - bb * 0.9, bx + ba * 1.25, by + bb * 0.9], fill=pele)   # apaga a boca pintada
        forma = [(bx + ba * math.cos(u) * (1 - 0.15 * math.sin(u)), by + bb * 0.75 * math.sin(u) + (6 if math.sin(u) > 0 else 0))
                 for u in [2 * math.pi * k / 48 for k in range(48)]]
        dbo.polygon(forma, fill=(110, 30, 40, 255))
        dbo.polygon([(x, min(y, by - bb * 0.35)) for x, y in forma if y < by], fill=(246, 240, 228, 255))  # dentes de cima
        lingua = [(bx + ba * 0.55 * math.cos(u), by + bb * 0.45 + bb * 0.22 * math.sin(u)) for u in [math.pi * k / 20 for k in range(21)]]
        dbo.polygon(lingua, fill=(214, 96, 104, 255))
        tinta_linha(dbo, forma, w, fechar=True)
        boca.save(PASTA / f"{nome}_boca.png")
    print("camadas de", nome, "pele", pele[:3])


if __name__ == "__main__":
    for nome, cfg in PERSONAGENS.items():
        camadas(nome, cfg)

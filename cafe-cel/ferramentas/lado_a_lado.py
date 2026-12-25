"""Folha de conferência NOSSO x REFERÊNCIA: cada quadro nosso ao lado do quadro da referência mais parecido em
tipo de plano (o que o juiz-estilo-desenho olha). A regra é comparar com a referência, nunca com o Levi.

    python3 lado_a_lado.py <saida.png> <nosso1.png>:<tipo> [<nosso2.png>:<tipo> ...]
tipos (quadros de estilo/referencia/quadros/): close, close_extremo, medio, geral, ots (por cima do ombro),
inserto, mao, perfil, contra (contra-plongée), noite, exterior, dois
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
REF = os.environ.get("DESENHO_REFERENCIA", os.path.join(AQUI, "..", "referencia", "quadros"))   # a SUA referência (quadros PNG)
# (plugin) a SUA referência: um quadro por tipo de plano em DESENHO_REFERENCIA, com o nome do tipo (close.png, medio.png...)
TIPOS = {t: f"{t}.png" for t in ("close", "close_extremo", "medio", "geral", "ots", "inserto", "mao", "perfil", "contra",
                                  "noite", "exterior", "dois")}


def main(saida, pares):
    w, h = 360, 640
    fnt = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22)
    o = Image.new("RGB", (2 * w, len(pares) * h), "black")
    for i, par in enumerate(pares):
        nosso, tipo = par.rsplit(":", 1)
        for k, (f, rot) in enumerate(((nosso, "nosso"), (os.path.join(REF, TIPOS[tipo]), f"referência ({tipo})"))):
            im = Image.open(f).convert("RGB").resize((w, h))
            d = ImageDraw.Draw(im)
            d.rectangle((0, 0, w, 30), fill="black")
            d.text((6, 4), rot if k else os.path.basename(f), fill="yellow", font=fnt)
            o.paste(im, (k * w, i * h))
    o.save(saida)
    print("[lado_a_lado]", saida)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])

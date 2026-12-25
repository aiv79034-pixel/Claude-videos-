#!/usr/bin/env python3
"""Folhas da leitura cega: os quadros de um trecho, 1 a cada N, a 540 px de largura, sem legenda, numerados em sequência,
em duas folhas (o leitor cego recebe SÓ estas folhas).

    python3 folha_cega.py <pasta_dos_quadros> <q0> <q1> [passo=6] [saida=<pasta>/cega] [largura=540] [colunas=4]

Os quadros são `q000.png`, `q001.png`... (a saída do render). A 24 q/s, passo 6 = 1 quadro a cada 1/4 s. Quadro pequeno
demais (200 px) esconde o rosto: a leitura cega precisa ver a boca e os olhos.
"""
import os
import sys

from PIL import Image, ImageDraw


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    base, q0, q1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    passo = int(sys.argv[4]) if len(sys.argv) > 4 else 6
    sai = sys.argv[5] if len(sys.argv) > 5 else os.path.join(base, "cega")
    w = int(sys.argv[6]) if len(sys.argv) > 6 else 540
    cols = int(sys.argv[7]) if len(sys.argv) > 7 else 4
    os.makedirs(sai, exist_ok=True)
    qs = list(range(q0, q1 + 1, passo))
    if qs[-1] != q1:
        qs.append(q1)
    ims = [Image.open(os.path.join(base, f"q{q:03d}.png")).convert("RGB") for q in qs]
    h = int(ims[0].height * w / ims[0].width)
    metade = (len(ims) + 1) // 2
    for k, lote in enumerate((ims[:metade], ims[metade:])):
        if not lote:
            continue
        rows = (len(lote) + cols - 1) // cols
        folha = Image.new("RGB", (cols * w, rows * (h + 26)), "white")
        d = ImageDraw.Draw(folha)
        for i, im in enumerate(lote):
            n = i + 1 + k * metade
            x, y = (i % cols) * w, (i // cols) * (h + 26)
            folha.paste(im.resize((w, h)), (x, y + 26))
            d.text((x + 6, y + 6), str(n), fill=(0, 0, 0))
        folha.save(os.path.join(sai, f"cega_{k + 1}.png"))
    with open(os.path.join(sai, "quadros.txt"), "w") as f:            # o mapa número -> quadro (para o revisor, não para o leitor)
        f.write("\n".join(f"{i + 1}: q{q}" for i, q in enumerate(qs)) + "\n")
    print(f"{len(ims)} quadros em {sai}/cega_1.png e cega_2.png (mapa em quadros.txt: não mande ao leitor)")


if __name__ == "__main__":
    main()

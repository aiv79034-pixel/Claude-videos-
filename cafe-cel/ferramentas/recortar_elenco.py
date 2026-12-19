"""Recorta cada personagem da folha de elenco (fundo cinza liso) em um PNG próprio, na ordem da esquerda para a
direita, com margem: a entrada da pose A (prompts/02_pose_A.md).

    python3 recortar_elenco.py <folha.png> <pasta_saida> nome1 nome2 ...
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def main(folha, saida, nomes):
    im = Image.open(folha).convert("RGB")
    A = np.asarray(im).astype(int)
    h, w, _ = A.shape
    fundo = np.median(A[5:40, 5:40].reshape(-1, 3), axis=0)
    dif = np.abs(A - fundo).sum(axis=2) > 40
    ativo = dif.sum(axis=0) > 3
    blocos, ini = [], None
    for x in range(w):
        if ativo[x] and ini is None:
            ini = x
        if not ativo[x] and ini is not None:
            if x - ini > 40:
                blocos.append((ini, x))
            ini = None
    if len(blocos) != len(nomes):
        raise SystemExit(f"achei {len(blocos)} personagens, mas foram dados {len(nomes)} nomes: {blocos}")
    Path(saida).mkdir(parents=True, exist_ok=True)
    for nome, (x0, x1) in zip(nomes, blocos):
        ys = np.nonzero(dif[:, x0:x1].sum(axis=1) > 2)[0]
        m = 40
        caixa = (max(0, x0 - m), max(0, ys.min() - m), min(w, x1 + m), min(h, ys.max() + m))
        im.crop(caixa).save(Path(saida) / f"corte_{nome}.png")
        print(f"[recorte] {nome}: {caixa}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])

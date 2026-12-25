"""Monta as folhas de contato da revisão (python3 + PIL), a partir do manifesto que o revisar_animacao.py grava.
    python3 folhas_revisao.py <pasta>/revisao"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw


def montar(out, larg=180):
    man = json.load(open(os.path.join(out, "manifesto.json")))
    marcados = set(man["marcados"])
    cada = man["cada"]
    for t in man["tomadas"]:
        tiles = []
        for q in t["quadros"]:
            arq = os.path.join(out, "rapidos", f"q{q:04d}.png")
            if not os.path.exists(arq):
                continue
            im = Image.open(arq).convert("RGB").resize((larg, int(larg * 16 / 9)))
            d = ImageDraw.Draw(im)
            if any(abs(q - m) <= cada // 2 for m in marcados):
                d.rectangle([0, 0, im.width - 1, im.height - 1], outline=(255, 40, 40), width=4)
            d.rectangle([0, 0, 46, 14], fill=(0, 0, 0))
            d.text((3, 2), f"q{q}", fill=(255, 220, 120))
            tiles.append(im)
        if not tiles:
            continue
        cols = min(8, len(tiles))
        linhas = math.ceil(len(tiles) / cols)
        folha = Image.new("RGB", (cols * larg, linhas * tiles[0].height + 20), (20, 20, 24))
        ImageDraw.Draw(folha).text((4, 4), f"tomada {t['k']}: {t['nome']} ({t['ini']}-{t['fim']})", fill=(255, 255, 255))
        for i, im in enumerate(tiles):
            folha.paste(im, ((i % cols) * larg, 20 + (i // cols) * im.height))
        folha.save(os.path.join(out, f"folha_{t['k']}_{t['tipo']}_{t['tamanho']}.png"))
    print("[folhas]", len(man["tomadas"]), "folhas em", out)


if __name__ == "__main__":
    montar(sys.argv[1])

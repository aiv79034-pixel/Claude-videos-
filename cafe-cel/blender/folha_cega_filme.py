"""Folhas da leitura cega do filme inteiro: só o "uso" de cada grupo, na ordem da montagem (levi_montar.SEQ), 1 quadro
a cada 8 (1/3 s), sem legenda, numerados em sequência, em 3 partes. O agente da leitura cega vê só estas folhas.

    python3 folha_cega_filme.py [pasta_de_saida]      # padrão: render_tripo/leitura_cega/
"""
import os
import sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import levi_montar as M
import levi_linha as LL
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "render_tripo", "levi_filme")
SAI = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "render_tripo", "leitura_cega")
os.makedirs(SAI, exist_ok=True)
fs = []
for g in M.SEQ:
    a, b = LL.GRUPOS[g]["uso"]
    for q in range(a, b):
        f = os.path.join(BASE, g, f"q{q:03d}.png")
        if os.path.exists(f):
            fs.append(f)
sel = fs[::8]
partes = 3
por = (len(sel) + partes - 1) // partes
for k in range(partes):
    lote = sel[k * por:(k + 1) * por]
    ims = [Image.open(f).convert("RGB") for f in lote]
    w = 200
    h = int(ims[0].height * w / ims[0].width)
    cols = 8
    rows = (len(ims) + cols - 1) // cols
    out = Image.new("RGB", (cols * w, rows * (h + 16)), "white")
    d = ImageDraw.Draw(out)
    for i, im in enumerate(ims):
        x, y = (i % cols) * w, (i // cols) * (h + 16)
        out.paste(im.resize((w, h)), (x, y + 16))
        d.text((x + 3, y + 2), str(k * por + i + 1), fill="black")
    caminho = os.path.join(SAI, f"cega9e_parte{k + 1}.png")
    out.save(caminho)
    print(caminho, len(lote), out.size)
print("quadros no filme:", len(fs), "na folha:", len(sel))

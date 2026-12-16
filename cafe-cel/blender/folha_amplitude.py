"""Folha do teste de amplitude: cada pose com o nome e as medidas da pele (vermelho = reprovado).
python3 folha_amplitude.py <pasta> [colunas=5]"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

pasta = sys.argv[1]
cols = int(sys.argv[2]) if len(sys.argv) > 2 else 5
med = json.load(open(os.path.join(pasta, "medidas.json")))
fonte = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 20)
fonte_p = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 16)
ims = []
for i, m in enumerate(med):
    im = Image.open(os.path.join(pasta, f"p{i:02d}.png")).convert("RGB")
    d = ImageDraw.Draw(im)
    ruim = m.get("rasgo", 0) > 40 or bool(m["limite"])
    cor = (210, 30, 30) if ruim else (20, 140, 40)
    d.rectangle([0, 0, im.width, 58], fill=(255, 255, 255))
    d.text((8, 4), m["pose"], fill=(0, 0, 0), font=fonte)
    d.text((8, 32), f"rasgo: {m.get('rasgo', 0)} arestas  (pior {m['estica_max']:.1f}x perto de {m['pior_osso']})",
           fill=cor, font=fonte_p)
    d.rectangle([0, 0, im.width - 1, im.height - 1], outline=cor, width=4)
    ims.append(im)
w, h = ims[0].size
linhas = (len(ims) + cols - 1) // cols
folha = Image.new("RGB", (w * cols, h * linhas), (255, 255, 255))
for i, im in enumerate(ims):
    folha.paste(im, ((i % cols) * w, (i // cols) * h))
folha.save(os.path.join(pasta, "folha_amplitude.png"))
print("folha", os.path.join(pasta, "folha_amplitude.png"))

"""Monta o piloto refeito de "O rebite" (grupo p1 de levi_linha.py: planos 1 a 8 do refino v2) com a narração em
legenda (a voz ainda não existe; nada de TTS), a cartela "Reno, Nevada" e o som sintetizado, em ganho fixo.

O que muda em relação ao piloto v1 (levi_piloto_montar.py), pelo diagnóstico do refino v2 (levi/refino_v2.md):
  - o filme abre já com imagem (o v1 abria com meio segundo de preto: "no feed parece que não carregou");
  - a legenda fica SEMPRE no mesmo lugar, na faixa segura do celular: centro a 66% da altura (acima do nome,
    da descrição e dos botões de baixo), largura até 76% e um pouco para a esquerda (os botões da direita), numa
    caixa escura translúcida; até 17 caracteres por segundo (conferido aqui);
  - som de cada ação que a imagem mostra: o rolo correndo, o rangido e o sino da porta, a rua enquanto a porta
    está aberta, os passos dela, o pano sacudido, o tapa da calça no balcão, os dois toques do dedo e as moedas.

    python3 levi_piloto_v2_montar.py            # render_tripo/levi_piloto_v2.mp4 e ../levi/video/piloto_v2.mp4
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI.parent / "kit"))
sys.path.insert(0, str(AQUI))
import som as SOM  # noqa: E402
import levi_linha as LL  # noqa: E402
import levi_piloto_montar as LP  # noqa: E402

FPS = 24
G = LL.GRUPOS["p1"]
N = G["uso"][1]
PASTA = AQUI / "render_tripo" / "levi_filme" / "p1"
SAIDA = AQUI / "render_tripo" / "levi_piloto_v2_montagem"
FINAL = AQUI / "render_tripo" / "levi_piloto_v2.mp4"
DESTINO = AQUI.parent / "levi" / "video" / "piloto_v2.mp4"
# faixa segura da legenda (fração do quadro)
LEG_Y, LEG_X, LEG_LARG = 0.66, 0.47, 0.76
CPS_MAX = 17.0


def conferir_legendas():
    ruins = []
    for a, b, t in G["legendas"]:
        cps = len(t) / ((b - a) / FPS)
        if cps > CPS_MAX + 0.05:
            ruins.append(f"{t!r}: {cps:.1f} c/s")
    if ruins:
        raise SystemExit("[montar] legenda rápida demais: " + "; ".join(ruins))


def legendar():
    SAIDA.mkdir(parents=True, exist_ok=True)
    w, h = Image.open(PASTA / "q000.png").size
    f_leg = ImageFont.truetype(LP.FONTE, int(h * 0.030))
    f_cart = ImageFont.truetype(LP.FONTE_CARTELA, int(h * 0.042))
    lh = int(h * 0.038)
    for q in range(N):
        im = Image.open(PASTA / f"q{q:03d}.png").convert("RGBA")
        camada = Image.new("RGBA", im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(camada)
        for a, b, txt in G["legendas"]:
            if a <= q < b:
                linhas = LP._quebrar(txt, f_leg, w * LEG_LARG - 2 * int(h * 0.018), d)
                larg = max(d.textlength(ln, font=f_leg) for ln in linhas)
                cx, cy = w * LEG_X, h * LEG_Y
                alt = lh * len(linhas)
                pad_x, pad_y = int(h * 0.018), int(h * 0.011)
                d.rounded_rectangle([cx - larg / 2 - pad_x, cy - alt / 2 - pad_y, cx + larg / 2 + pad_x,
                                     cy + alt / 2 + pad_y], radius=int(h * 0.012), fill=(14, 10, 14, 118))
                for i, ln in enumerate(linhas):
                    y = cy - alt / 2 + lh * (i + 0.5)
                    d.text((cx, y), ln, font=f_leg, fill=(250, 246, 236, 255), anchor="mm",
                           stroke_width=max(1, int(h * 0.0018)), stroke_fill=(20, 16, 22, 255))
        for q0, q1, txt in G.get("cartelas", []):
            if q0 <= q < q1:
                k = min(1.0, (q - q0) / 8, (q1 - q) / 8)
                y = int(h * 0.11)
                d.text((w / 2, y), txt, font=f_cart, fill=(244, 232, 205, int(255 * k)), anchor="mm",
                       stroke_width=max(2, int(h * 0.004)), stroke_fill=(24, 18, 22, int(255 * k)))
                lw = d.textlength(txt, font=f_cart) * 0.5
                d.line([(w / 2 - lw, y + h * 0.032), (w / 2 + lw, y + h * 0.032)],
                       fill=(224, 96, 62, int(230 * k)), width=max(2, int(h * 0.003)))
        Image.alpha_composite(im, camada).convert("RGB").save(SAIDA / f"q{q:03d}.png")
    print(f"[montar] {N} quadros legendados ({N / FPS:.1f} s)")


# ---------------------------------------------------------------- sons
def rolo(vels, seed=0):
    """O rolo de lona correndo no balcão: ronco grave de madeira com o volume pela velocidade do rolo
    (vels: m/quadro, um por quadro) e um baque macio a cada volta (a emenda do pano)."""
    dur = len(vels) / FPS
    base = SOM._banda(SOM.ruido(dur + 0.2, seed), 70, 420)
    env = np.interp(np.arange(len(base)) / SOM.SR, np.arange(len(vels)) / FPS, np.array(vels) / max(max(vels), 1e-6))
    out = base * env
    s, prox = 0.0, 0.25                              # volta = 2 pi 0,08 m
    for q, v in enumerate(vels):
        s += v
        if s >= prox:
            b = SOM.baque(seed + q) * 0.25
            i = int(q / FPS * SOM.SR)
            out[i:i + len(b)] += b[: len(out) - i]
            prox += 0.5
    return SOM._norm(out)


def pano(seed=0):
    """Pano sacudido: um sopro de ruído médio, rápido."""
    d = 0.32
    t = SOM._t(d)
    n = SOM._banda(SOM.ruido(d, seed), 250, 2600) * np.clip(t / 0.03, 0, 1) * np.exp(-t / 0.09)
    return SOM._norm(n)


def tapa(seed=0):
    """A calça embolada batida no balcão: o baque da madeira e o estalo do pano."""
    d = 0.35
    t = SOM._t(d)
    estalo = SOM._banda(SOM.ruido(d, seed), 400, 6000) * np.exp(-t / 0.035)
    b = SOM.baque(seed)
    n = max(len(b), len(estalo))
    return SOM._norm(np.pad(b, (0, n - len(b))) + 0.8 * np.pad(estalo, (0, n - len(estalo))))


def toque(seed=0):
    """O dedo batendo na lona (abafado pelo pano)."""
    return SOM._norm(SOM._passa_baixa(SOM.toc(seed), 1800))


def passos(mx, nivel=-26):
    quadros = json.load(open(PASTA / "quadros.json"))
    fr = quadros["cliente"]
    ant = None
    for q, f in enumerate(fr):
        ap = (f.get("passo") or {}).get("apoio")
        if ap and ant and ap != ant:
            a, b = max(q - 2, 0), min(q + 2, len(fr) - 1)
            vel = np.hypot(fr[b]["raiz"][0] - fr[a]["raiz"][0], fr[b]["raiz"][1] - fr[a]["raiz"][1]) / max(b - a, 1)
            # lá fora (atrás da parede) não se ouve; acima de 12 cm/q é o pulo da elipse no corte, não passo
            if 0.012 < vel < 0.12 and fr[q]["raiz"][0] < 3.7:
                mx.por(q / FPS, LP.passo_madeira(q), nivel)
        ant = ap


def mixar(wav):
    dur = N / FPS
    mx = SOM.Mixagem(dur + 1)
    sala = SOM.signal.sosfilt(SOM.signal.butter(2, 120, btype="high", fs=SOM.SR, output="sos"), SOM.sala(dur + 0.5, 1))
    mx.por(0, SOM._norm(sala), -31)
    for ev in G["sons"]:
        tipo = ev[0]
        if tipo == "relogio":
            for k in range(int(ev[1] / FPS), int(ev[2] / FPS)):
                mx.por(0.4 + k, LP.tique(k, 2700 if k % 2 == 0 else 2300), -31)
        elif tipo == "rolo":
            arq = PASTA / "p1_rolo.json"
            s = json.load(open(arq)) if arq.exists() else None
            if s:
                vels = [max(s[q + 1] - s[q], 0.0) for q in range(len(s) - 1)][: ev[2] + 10]
                mx.por(0, rolo(vels, 3), -22)
        elif tipo == "rangido":
            mx.por(ev[1] / FPS, SOM.rangido(2, 0.55), -21)
        elif tipo == "sininho":
            mx.por(ev[1] / FPS, SOM.sininho(3), -14)
        elif tipo == "rua":
            a, b = ev[1], ev[2]
            r = SOM.cidade((b - a) / FPS + 0.3, 5)
            rampa = np.clip(np.minimum(np.arange(len(r)) / (0.4 * SOM.SR), (len(r) - np.arange(len(r))) / (0.3 * SOM.SR)),
                            0, 1)
            mx.por(a / FPS, r * rampa, ev[3] if len(ev) > 3 else -28)
        elif tipo == "passos":
            passos(mx)
        elif tipo == "pano":
            mx.por(ev[1] / FPS, pano(ev[1]), -23)
        elif tipo == "tapa":
            mx.por(ev[1] / FPS, tapa(7), -11)
        elif tipo == "toc_leve":
            mx.por(ev[1] / FPS, toque(ev[1]), -22)
        elif tipo == "moeda":
            k = ev[1] % 7
            f0 = 2150 + 250 * (k % 3)
            mx.por(ev[1] / FPS, SOM.moeda(10 + k, f0), -16)
            mx.por((ev[1] + 4) / FPS, SOM.moeda(20 + k, f0 * 1.04) * 0.35, -19)
    mx.salvar(wav, dur)


def juntar(so_video, wav, final):
    """Ganho fixo (sem voz o loudnorm dinâmico subia e baixava o ambiente): limitador só nos transientes, 6 dB
    abaixo do pico medido, e ganho até -2 dBTP no PCM (o AAC sobe ~0,5 dB)."""
    pre = "acompressor=threshold=-22dB:ratio=3.5:attack=4:release=150"

    def medir(cadeia):
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(wav), "-af", cadeia + ",loudnorm=print_format=json",
                            "-f", "null", "-"], capture_output=True, text=True)
        return json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr, re.S).group(0))
    pico = float(medir(pre)["input_tp"])
    limite = 10 ** ((pico - 6.0) / 20)
    pre = pre + f",alimiter=limit={limite:.4f}:attack=1:release=60:level=disabled"
    m = medir(pre)
    af = pre + f",volume={-2.0 - float(m['input_tp']):.2f}dB"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(so_video), "-i", str(wav), "-c:v", "copy", "-af", af,
                    "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest", str(final)], check=True)
    print(f"[montar] som: pico {pico:.1f} dBTP -> limitador {pico - 6:.1f}; ganho {-2.0 - float(m['input_tp']):.1f} dB")


def main():
    conferir_legendas()
    legendar()
    so_video = SAIDA.parent / "levi_piloto_v2_sem_som.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(SAIDA / "q%03d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", str(so_video)], check=True)
    wav = SAIDA.parent / "levi_piloto_v2_som.wav"
    mixar(wav)
    juntar(so_video, wav, FINAL)
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(FINAL, DESTINO)
    print(f"[montar] {FINAL} e {DESTINO}")


if __name__ == "__main__":
    main()

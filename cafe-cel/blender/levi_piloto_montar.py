"""Monta o piloto de "O rebite": quadros renderizados + legenda da narração (a voz ainda não existe; nada de TTS)
+ cartela "Reno, Nevada" + som sintetizado (kit/som.py) -> mp4 a -14 LUFS.

    python3 levi_piloto_montar.py render_tripo/levi_piloto      # sai render_tripo/levi_piloto.mp4 e ../levi/video/piloto.mp4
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
import som as SOM  # noqa: E402

FPS = 24
N = 390
NARRACAO = [  # (quadro inicial, quadro final, texto, altura da legenda) — levi/planos.md, planos 1 a 7; a legenda
    # troca no corte (não um quadro depois) e fica mais baixa onde há mão na cintura ou rosto perto da borda
    (6, 62, "Você deve estar usando uma coisa que eu inventei.", 0.80),
    (62, 118, "Só que ela tem o nome de outro homem.", 0.88),
    (118, 180, "Eu me chamo Jacob Davis. Era alfaiate em Reno.", 0.80),
    (180, 228, "Um dia entrou na loja uma mulher.", 0.80),
    (228, 298, "O marido dela era grandalhão e acabava com toda calça.", 0.90),
    (298, 331, "Ela queria uma bem forte.", 0.84),
    (331, 365, "E pagou três dólares adiantado.", 0.80),
]
FADE = 12
COM_VOZ = False             # a narração ainda não existe (nada de TTS): o som é só de efeitos
CARTELA = (118, 180, "Reno, Nevada")
FONTE = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONTE_CARTELA = "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"


def _quebrar(txt, fonte, larg, draw):
    """Quebra pela largura; um "\n" no texto força a troca de linha (v9e: "Pouco depois, / a patente saiu.", sem a
    palavra sozinha na 2ª linha)."""
    linhas = []
    for parte in txt.split("\n"):
        atual = ""
        for p in parte.split():
            t = (atual + " " + p).strip()
            if draw.textlength(t, font=fonte) <= larg:
                atual = t
            else:
                linhas.append(atual)
                atual = p
        linhas.append(atual)
    return linhas


def legendar(pasta, saida):
    saida.mkdir(exist_ok=True)
    w, h = Image.open(pasta / "q000.png").size
    f_leg = ImageFont.truetype(FONTE, int(h * 0.032))
    f_cart = ImageFont.truetype(FONTE_CARTELA, int(h * 0.042))
    for q in range(N):
        im = Image.open(pasta / f"q{q:03d}.png").convert("RGB")
        d = ImageDraw.Draw(im)
        for a, b, txt, alt in NARRACAO:
            if a <= q < b:
                linhas = _quebrar(txt, f_leg, w * 0.84, d)
                lh = int(h * 0.04)
                y0 = int(h * alt) - lh * (len(linhas) - 1) // 2
                for i, ln in enumerate(linhas):
                    d.text((w / 2, y0 + i * lh), ln, font=f_leg, fill=(250, 246, 236), anchor="mm",
                           stroke_width=max(2, int(h * 0.004)), stroke_fill=(20, 16, 22))
        q0, q1, txt = CARTELA
        if q0 <= q < q1:
            a = min(1.0, (q - q0) / 8, (q1 - q) / 8)
            camada = Image.new("RGBA", im.size, (0, 0, 0, 0))
            dc = ImageDraw.Draw(camada)
            y = int(h * 0.11)
            dc.text((w / 2, y), txt, font=f_cart, fill=(244, 232, 205, int(255 * a)), anchor="mm",
                    stroke_width=max(2, int(h * 0.004)), stroke_fill=(24, 18, 22, int(255 * a)))
            lw = d.textlength(txt, font=f_cart) * 0.5
            dc.line([(w / 2 - lw, y + h * 0.032), (w / 2 + lw, y + h * 0.032)], fill=(224, 96, 62, int(230 * a)),
                    width=max(2, int(h * 0.003)))
            im = Image.alpha_composite(im.convert("RGBA"), camada).convert("RGB")
        if q < FADE:                                         # abre do preto
            im = Image.blend(Image.new("RGB", im.size, (0, 0, 0)), im, q / FADE)
        im.save(saida / f"q{q:03d}.png")


def passo_madeira(seed=0):
    t = SOM._t(0.16)
    baque = np.sin(2 * np.pi * np.cumsum(np.interp(t, [0, 0.04], [150, 85])) / SOM.SR) * SOM._env(len(t), 0.002, 0.04)
    clique = SOM._banda(SOM.ruido(0.16, seed), 700, 3500) * SOM._env(len(t), 0.0008, 0.012)
    return SOM._norm(baque + 0.55 * clique)


def tique(seed=0, f=2600):
    t = SOM._t(0.05)
    return SOM._norm(np.sin(2 * np.pi * f * t) * SOM._env(len(t), 0.0005, 0.006)
                     + 0.4 * SOM._banda(SOM.ruido(0.05, seed), 2000, 6000) * SOM._env(len(t), 0.0005, 0.003))


def mixar(pasta, wav):
    dur = N / FPS
    mx = SOM.Mixagem(dur + 1)
    # tom de sala baixo e sem grave (a -24 dB virou um ronco que engolia o sininho e as moedas)
    sala = SOM.signal.sosfilt(SOM.signal.butter(2, 120, btype="high", fs=SOM.SR, output="sos"), SOM.sala(dur + 0.5, 1))
    mx.por(0, SOM._norm(sala), -31)
    for k in range(int(dur)):                                     # relógio de parede: tic-tac baixinho
        mx.por(0.4 + k, tique(k, 2700 if k % 2 == 0 else 2300), -31)
    q_porta = 147
    mx.por(q_porta / FPS, SOM.rangido(2, 0.55), -20)
    mx.por((q_porta + 2) / FPS, SOM.sininho(3), -14)
    rua = SOM.cidade(4.0, 5)
    rampa = np.clip(np.minimum(np.arange(len(rua)) / (0.3 * SOM.SR), (len(rua) - np.arange(len(rua))) / (1.2 * SOM.SR)), 0, 1)
    mx.por(q_porta / FPS, rua * rampa, -27)
    # passos dela: quando o pé de apoio troca (o pé que pousa)
    quadros = json.load(open(pasta / "quadros.json"))
    fr = quadros["cliente"]
    ant = None
    for q, f in enumerate(fr):
        ap = (f.get("passo") or {}).get("apoio")
        if ap and ant and ap != ant:
            # só passo de caminhada (os passinhos do giro no lugar não fazem barulho: ela está parada)
            a, b = max(q - 2, 0), min(q + 2, len(fr) - 1)
            vel = np.hypot(fr[b]["raiz"][0] - fr[a]["raiz"][0], fr[b]["raiz"][1] - fr[a]["raiz"][1]) / max(b - a, 1)
            if vel > 0.012:
                mx.por(q / FPS, passo_madeira(q), -27)
        ant = ap
    # as três moedas: o tim quando cada uma bate no balcão (4 quadros depois de começar a cair) e o quique
    for k, (q0, f0) in enumerate(((336, 2150), (346, 2400), (356, 2650))):
        mx.por((q0 + 4) / FPS, SOM.moeda(10 + k, f0), -15)
        mx.por((q0 + 8) / FPS, SOM.moeda(20 + k, f0 * 1.04) * 0.35, -18)
    mx.salvar(wav, dur)


def main(pasta):
    pasta = Path(pasta)
    leg = pasta / "legendado"
    legendar(pasta, leg)
    so_video = pasta.parent / (pasta.name + "_sem_som.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(leg / "q%03d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", str(so_video)], check=True)
    wav = pasta.parent / (pasta.name + "_som.wav")
    mixar(pasta, wav)
    final = pasta.parent / (pasta.name + ".mp4")
    pre = "acompressor=threshold=-22dB:ratio=3.5:attack=4:release=150"
    if COM_VOZ:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(wav), "-af", pre + ",loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
                            "-f", "null", "-"], capture_output=True, text=True)
        m = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr, re.S).group(0))
        af = (pre + f",loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
              f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    else:
        # sem voz o loudnorm caía no modo dinâmico (o ambiente subia nos 5 s de abertura e baixava sozinho):
        # limitador só nos transientes, 6 dB abaixo do pico MEDIDO (fixo em 0,3 ele nem tocava: a mixagem já tinha
        # pico de -13 dBTP), e depois ganho fixo até o pico a -1,5 dBTP: plano do começo ao fim, ~-18 LUFS
        def medir(cadeia):
            r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(wav), "-af", cadeia + ",loudnorm=print_format=json",
                                "-f", "null", "-"], capture_output=True, text=True)
            return json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr, re.S).group(0))
        pico = float(medir(pre)["input_tp"])
        limite = 10 ** ((pico - 6.0) / 20)
        pre = pre + f",alimiter=limit={limite:.4f}:attack=1:release=60:level=disabled"
        m = medir(pre)
        af = pre + f",volume={-1.5 - float(m['input_tp']):.2f}dB"
        print(f"[montar] sem voz: pico {pico:.1f} dBTP, limitador em {pico - 6:.1f} dB, depois {m['input_tp']} dBTP")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(so_video), "-i", str(wav), "-c:v", "copy", "-af", af,
                    "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest", str(final)], check=True)
    destino = AQUI.parent / "levi" / "video"
    destino.mkdir(parents=True, exist_ok=True)
    shutil.copy2(final, destino / "piloto.mp4")
    print(f"[montar] {final} e {destino / 'piloto.mp4'}")


if __name__ == "__main__":
    main(sys.argv[1])

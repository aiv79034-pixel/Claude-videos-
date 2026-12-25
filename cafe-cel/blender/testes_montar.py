"""Monta os dois testes de 10 s (testes_linha.py): junta os grupos de cada teste, põe a legenda NO ESTILO DA
REFERÊNCIA e o som sintetizado (nada de TTS: a narração é só legenda até haver a voz do autor).

Legenda da referência de estilo (medida na régua, skills/camera-e-luz/references): letra arredondada e grossa, amarela
(~#d6be14), contorno escuro e sombra curta, 2 a 4 palavras por vez, centrada, a ~79% da altura. É diferente da
caixa escura do piloto do Levi (66%): aqui o alvo é a referência.

Passagem entre a noite e a manhã do picolé: chicote de câmera (a mira sobe no fim da noite e desce do céu no começo
da manhã, testes_filme.CHICOTE_*) com borrão de movimento e um sopro; nada de clarão nem fade (régua E7).
Acabamento de cada quadro: desfoque de profundidade pelas máscaras (render_tripo/testes/<grupo>/mascara/, régua E5),
brilho das luzes (E4), grão leve (E10) e a legenda em Futura Bold com sombra dura (E8).

    python3 testes_montar.py [picole|micro]       # sem argumento, os dois
Saída: ../testes/<teste>/video/teste_<teste>.mp4
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI.parent / "kit"))
sys.path.insert(0, str(AQUI))
import som as SOM  # noqa: E402
import testes_linha as TL  # noqa: E402

FPS = 24
FONTE = "/System/Library/Fonts/Supplemental/Futura.ttc"     # Futura Bold (índice 2): geométrica, "a" de um andar
FONTE_INDICE = 2
AMARELO = (214, 190, 20, 255)
CONTORNO = (26, 20, 10, 255)
SOMBRA = (18, 14, 8, 255)
LEG_Y = 0.80
LEG_LARG = 0.86
TRACKING = -0.03            # espaço entre letras (fração do corpo)
ESPACO = 0.22               # espaço entre palavras (fração do corpo): apertado como na referência


def fonte(tam):
    return ImageFont.truetype(FONTE, tam, index=FONTE_INDICE)


def _largura(txt, f, tam):
    """Largura da linha com o tracking e o espaço apertado (desenhada letra a letra)."""
    total = 0.0
    for k, palavra in enumerate(txt.split()):
        if k:
            total += ESPACO * tam
        for ch in palavra:
            total += f.getlength(ch) + TRACKING * tam
        total -= TRACKING * tam
    return total


def _quebrar(txt, f, larg, tam):
    palavras, linhas, atual = txt.split(), [], ""
    for p in palavras:
        t = (atual + " " + p).strip()
        if _largura(t, f, tam) <= larg or not atual:
            atual = t
        else:
            linhas.append(atual)
            atual = p
    if atual:
        linhas.append(atual)
    return linhas


def _escrever(d, x0, y, txt, f, tam, cor, contorno, esp):
    x = x0
    for k, palavra in enumerate(txt.split()):
        if k:
            x += ESPACO * tam
        for ch in palavra:
            d.text((x, y), ch, font=f, fill=cor, anchor="ls", stroke_width=esp, stroke_fill=contorno)
            x += f.getlength(ch) + TRACKING * tam


def legenda(im, txt, idade):
    """Legenda da referência (régua E8): Futura Bold amarela, contorno escuro de ~5 px e sombra dura curta (sem
    desfoque), 2-4 palavras, a 80% da altura. `idade` = quadros desde que o pedaço entrou: os 2 primeiros crescem de
    92% a 100% (o pulinho da referência)."""
    w, h = im.size
    esc = min(1.0, 0.92 + 0.04 * idade)
    tam = int(h * 0.037 * esc)            # (medido: a caixa alta da referência tem ~45 px a 1080)
    f = fonte(tam)
    camada = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    linhas = _quebrar(txt, f, w * LEG_LARG, tam)
    lh = int(h * 0.043 * esc)
    esp = max(3, int(round(w * 0.0037)))            # ~4 px a 1080
    sb = max(2, int(round(w * 0.0042)))             # sombra ~4-5 px para baixo e para a direita
    base0 = h * LEG_Y - lh * len(linhas) / 2 + lh * 0.78
    for i, ln in enumerate(linhas):
        x0 = (w - _largura(ln, f, tam)) / 2
        y = base0 + lh * i
        _escrever(d, x0 + sb, y + sb, ln, f, tam, SOMBRA, SOMBRA, esp)
    for i, ln in enumerate(linhas):
        x0 = (w - _largura(ln, f, tam)) / 2
        y = base0 + lh * i
        _escrever(d, x0, y, ln, f, tam, AMARELO, CONTORNO, esp)
    return Image.alpha_composite(im, camada)


# ---------------------------------------------------------------- acabamento do quadro (régua E4, E5, E7, E10)
def brilho(arr, limiar=0.78, raio=40, forca=0.35):
    """Brilho das luzes (janela, lua, porta acesa): o que passa de `limiar` (luminância) é borrado e somado em modo
    tela. (v4: pela média do RGB a janela pêssego ficava em 0,77 e nada acendia; pela luminância ela dá 0,80.)"""
    lum = (0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]) / 255.0
    m = np.clip((lum - limiar) / (1 - limiar), 0, 1)[..., None] * arr
    k = int(raio * arr.shape[1] / 1080) | 1
    b = cv2.GaussianBlur(m.astype(np.float32), (0, 0), k / 2.0) * forca
    return 255 - (255 - arr) * (255 - b) / 255


def borrao_vertical(arr, px):
    """Borrão de movimento do chicote (régua E7): média de cópias deslocadas na vertical, `px` a 1080 de largura."""
    n = max(2, int(px * arr.shape[1] / 1080))
    return cv2.blur(arr.astype(np.float32), (1, n), borderType=cv2.BORDER_REFLECT)   # contínuo (12 cópias = degraus)


def desfoque(arr, masc, modo, raio):
    """Desfoque de profundidade por máscara (régua E5; o desfoque do Eevee não borra o traço do Freestyle).
    modo "fundo": nítido o que está na máscara (dilatada para levar o contorno), o resto borrado sem vazar a cor de
    quem está na frente; modo "frente": a máscara (quem está colado na lente) borra e espalha por cima do fundo."""
    r = max(1.0, raio * arr.shape[1] / 1080)
    m = (masc > 127).astype(np.uint8)
    if modo == "fundo":
        m = cv2.dilate(m, np.ones((7, 7), np.uint8))
        fora = (1 - m).astype(np.float32)[..., None]
        num = cv2.GaussianBlur(arr * fora, (0, 0), r)
        den = cv2.GaussianBlur(fora[..., 0], (0, 0), r)[..., None]
        fundo = num / np.maximum(den, 1e-3)
        a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5)[..., None]
        return arr * a + fundo * (1 - a)
    dentro = cv2.dilate(m, np.ones((13, 13), np.uint8)).astype(np.float32)   # leva o contorno e as pontas
    num = cv2.GaussianBlur(arr * dentro[..., None], (0, 0), r)
    den = cv2.GaussianBlur(dentro, (0, 0), r)[..., None]
    frente = num / np.maximum(den, 1e-3)
    a = np.clip(den * 1.6, 0, 1)
    return arr * (1 - a) + frente * a


def filete(arr, luz, cor=(224, 96, 62), largura=5, forca=0.85):
    """Filete laranja-avermelhado na borda da mancha de luz (régua E3), do lado aceso, desenhado pela máscara de luz
    (testes_filme "luz"): só onde a borda é sombra projetada (não em canto de objeto, que já tem traço, nem em volta de
    personagem, janela ou céu, que estão em holdout)."""
    a = luz[..., 3] > 127
    aceso = (luz[..., 0] > 127) & a
    k = max(3, int(largura * arr.shape[1] / 1080)) | 1
    nucleo = cv2.erode(aceso.astype(np.uint8), np.ones((k, k), np.uint8)) > 0
    banda = aceso & ~nucleo
    banda &= cv2.erode(a.astype(np.uint8), np.ones((k + 2, k + 2), np.uint8)) > 0
    lum = arr.mean(2)
    tinta = cv2.dilate((lum < 70).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    banda &= ~tinta
    m = cv2.GaussianBlur(banda.astype(np.float32), (0, 0), 0.8)[..., None] * forca
    return arr * (1 - m) + np.array(cor, np.float32) * m


def grao(arr, q, sigma=3.0):
    rng = np.random.default_rng(1000 + q)
    g = rng.normal(0, sigma, arr.shape[:2]).astype(np.float32)[..., None]
    return arr + g


def legendar(teste, saida):
    saida.mkdir(parents=True, exist_ok=True)
    for f in saida.glob("q*.png"):
        f.unlink()
    k = 0
    for gi, g in enumerate(TL.TESTES[teste]["grupos"]):
        G = TL.GRUPOS[g]
        pasta = AQUI / "render_tripo" / "testes" / g
        dof = {q: (modo, raio) for (a, b, modo, raio) in G.get("desfoque", []) for q in range(a, b)}
        for q in range(G["n"]):
            arr = np.asarray(Image.open(pasta / f"q{q:03d}.png").convert("RGB")).astype(np.float32)
            lp = pasta / "luz" / f"l{q:03d}.png"
            if lp.exists():
                lz = np.asarray(Image.open(lp).convert("RGBA"))
                if lz.shape[:2] != arr.shape[:2]:
                    lz = cv2.resize(lz, (arr.shape[1], arr.shape[0]), interpolation=cv2.INTER_NEAREST)
                arr = filete(arr, lz)
            if q in dof:
                mp = pasta / "mascara" / f"m{q:03d}.png"
                if mp.exists():
                    mk = np.asarray(Image.open(mp).convert("RGBA"))[..., 3]
                    if mk.shape != arr.shape[:2]:
                        mk = cv2.resize(mk, (arr.shape[1], arr.shape[0]))
                    arr = desfoque(arr, mk, *dof[q])
            if q in G.get("borrao", {}):
                arr = borrao_vertical(arr, G["borrao"][q])
            arr = brilho(arr)
            arr = grao(arr, k)
            im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
            for a0, b0, txt in G["legendas"]:
                if a0 <= q < b0:
                    im = legenda(im, txt, q - a0)
            im.convert("RGB").save(saida / f"q{k:03d}.png")
            k += 1
    cart = TL.TESTES[teste].get("cartela")
    if cart:
        nome, anos, nq = cart
        wh = Image.open(saida / "q000.png").size
        for i in range(nq):
            cartela_quadro(i, nome, anos, wh, k).save(saida / f"q{k:03d}.png")
            k += 1
    print(f"[montar] {teste}: {k} quadros legendados ({k / FPS:.1f} s)")
    return k


AZUL_JEANS = np.array([70, 100, 138], np.float32)


def cartela_quadro(i, nome, anos, wh, k):
    """(06/12) O fecho em código (o mesmo do micro-ondas de IA): fundo azul-jeans com vinheta e grão, o nome em
    amarelo (a letra da legenda, maior) e os anos embaixo; o texto entra no quadro 4 com o pulinho da legenda."""
    W, H = wh
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.47) / (H * 0.75)) ** 2)
    arr = AZUL_JEANS[None, None, :] * (1.06 - 0.32 * np.clip(r, 0, 1) ** 2)[..., None]
    arr = np.clip(grao(arr, 9000 + k), 0, 255).astype(np.uint8)
    im = Image.fromarray(arr).convert("RGBA")
    idade = i - 4
    if idade < 0:
        return im.convert("RGB")
    esc = min(1.0, 0.92 + 0.04 * idade)
    camada = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    for txt, tam_rel, y_rel in ((nome, 0.062, 0.475), (anos, 0.036, 0.545)):
        tam = int(H * tam_rel * esc)
        f = fonte(tam)
        esp = max(3, int(round(W * 0.0037 * tam_rel / 0.037)))
        sb = max(2, int(round(W * 0.0042 * tam_rel / 0.037)))
        x0 = (W - _largura(txt, f, tam)) / 2
        y = H * y_rel
        _escrever(d, x0 + sb, y + sb, txt, f, tam, SOMBRA, SOMBRA, esp)
        _escrever(d, x0, y, txt, f, tam, AMARELO, CONTORNO, esp)
    return Image.alpha_composite(im, camada).convert("RGB")


# ---------------------------------------------------------------- sons sintetizados (nada gravado, nada de voz)
def grilos(dur, seed=0):
    rng = np.random.default_rng(seed)
    t = SOM._t(dur)
    out = np.zeros_like(t)
    for k in range(int(dur * 2.2)):
        t0 = rng.uniform(0, dur - 0.3)
        f0 = rng.uniform(3800, 4600)
        i0 = int(t0 * SOM.SR)
        n = int(0.22 * SOM.SR)
        tt = np.arange(n) / SOM.SR
        trem = (np.sin(2 * np.pi * 28 * tt) > 0).astype(float)
        out[i0:i0 + n] += np.sin(2 * np.pi * f0 * tt) * trem * np.exp(-tt / 0.12)[: n] * 0.4
    return SOM._norm(out)


def tilintar(seed=0):
    """O palito batendo no vidro: um tlim curto e agudo."""
    return SOM._norm(SOM.moeda(seed, 3200) * 0.6)


def geada(dur, seed=0):
    """A geada subindo no vidro: um chiado fino e frio que cresce."""
    t = SOM._t(dur)
    n = SOM._banda(SOM.ruido(dur, seed), 5000, 11000) * np.clip(t / dur, 0, 1) ** 1.5
    return SOM._norm(n)


def gelo(seed=0):
    """O picolé saindo do copo: o estalo seco do gelo descolando."""
    d = 0.25
    t = SOM._t(d)
    estalo = SOM._banda(SOM.ruido(d, seed), 900, 7000) * np.exp(-t / 0.02)
    tc = SOM.toc(seed) * 0.4
    n = max(len(estalo), len(tc))
    return SOM._norm(np.pad(estalo, (0, n - len(estalo))) + np.pad(tc, (0, n - len(tc))))


def chicote(seed=0):
    """O chicote de câmera: um sopro curto que sobe (ruído com o filtro subindo), 0,35 s."""
    d = 0.35
    t = SOM._t(d)
    n = SOM.ruido(d, seed)
    partes = []
    for i, (f0, f1) in enumerate(((300, 900), (600, 1800), (1200, 3600), (2400, 7000))):
        seg = slice(int(len(t) * i / 4), int(len(t) * (i + 1) / 4))
        partes.append(SOM._banda(n[seg], f0, f1))
    w = np.concatenate(partes)
    env = np.sin(np.pi * np.clip(t[: len(w)] / d, 0, 1)) ** 1.5
    return SOM._norm(w * env)


def pegajoso(seed=0):
    d = 0.4
    t = SOM._t(d)
    return SOM._norm(SOM._banda(SOM.ruido(d, seed), 150, 900) * np.clip(t / 0.05, 0, 1) * np.exp(-t / 0.14))


def papel(seed=0):
    d = 0.5
    t = SOM._t(d)
    rng = np.random.default_rng(seed)
    env = np.zeros_like(t)
    for k in range(9):
        i = int(rng.uniform(0, 0.42) * SOM.SR)
        n = int(0.03 * SOM.SR)
        env[i:i + n] += np.exp(-np.arange(n) / (0.008 * SOM.SR))
    return SOM._norm(SOM._banda(SOM.ruido(d, seed), 1500, 9000) * env)


def pipocas(dur, seed=0):
    """Os estouros: rajada que acelera e depois rareia."""
    rng = np.random.default_rng(seed)
    t = SOM._t(dur)
    out = np.zeros_like(t)
    n = 48
    for k in range(n):
        u = rng.beta(1.6, 2.4)
        i = int(u * (dur - 0.1) * SOM.SR)
        p = SOM.toc(seed + k) * rng.uniform(0.5, 1.0)
        p = SOM._banda(p, 500, 7000) if len(p) > 50 else p
        out[i:i + len(p)] += p[: len(out) - i]
    return SOM._norm(out)


def acorde(dur=2.4, seed=0):
    """O acorde da cartela: dó maior aberto, ataque macio e cauda longa (piano abafado)."""
    t = SOM._t(dur)
    x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / (1.1 - 0.15 * k))
            for k, (f, a) in enumerate([(130.8, 0.8), (196.0, 0.6), (261.6, 0.5), (329.6, 0.35), (392.0, 0.25)]))
    env = np.clip(t / 0.02, 0, 1)
    return SOM._norm(x * env)


def mixar(teste, wav, n):
    dur = n / FPS
    mx = SOM.Mixagem(dur + 1)
    off = 0
    for g in TL.TESTES[teste]["grupos"]:
        G = TL.GRUPOS[g]
        for ev in G["sons"]:
            tipo = ev[0]
            t0 = (off + ev[1]) / FPS
            if tipo == "noite":
                mx.por(t0, grilos((ev[2] - ev[1]) / FPS, 2), -30)
            elif tipo == "mexer":
                for q in range(ev[1], ev[2], 7):
                    mx.por((off + q) / FPS, tilintar(q), -24)
            elif tipo == "geada":
                mx.por(t0, geada((ev[2] - ev[1]) / FPS, 4), -30)
            elif tipo == "manha":
                mx.por(t0, SOM.passaros((ev[2] - ev[1]) / FPS, 3), -27)
            elif tipo == "gelo":
                mx.por(t0, gelo(5), -18)
            elif tipo == "sorriso":
                mx.por(t0, SOM.brilho_som(6), -24)
            elif tipo == "zumbido":
                mx.por(t0, SOM.zumbido((ev[2] - ev[1]) / FPS, 7), -29)
            elif tipo == "chicote":
                mx.por(t0, chicote(11), -20)
            elif tipo == "pegajoso":
                mx.por(t0, pegajoso(8), -21)
            elif tipo == "papel":
                mx.por(t0, papel(9), -22)
            elif tipo == "pipocas":
                mx.por(t0, pipocas((ev[2] - ev[1]) / FPS, 10), -15)
            elif tipo == "pousa":                    # (v8) o copo encostando no corrimão
                mx.por(t0, tilintar(3), -20)
            elif tipo == "alavanca":                 # (v8) o estalo da alavanca ligando a máquina
                mx.por(t0, SOM._norm(SOM._banda(SOM.toc(12), 150, 3500)), -14)
            elif tipo == "mordida":                  # (06/12) a mordida no gelo: um estalo seco e curto
                mx.por(t0, gelo(14), -22)
        off += G["n"]
    cart = TL.TESTES[teste].get("cartela")
    if cart:
        mx.por(off / FPS + 0.05, acorde(), -19)
    mx.salvar(wav, dur)


def juntar(so_video, wav, final, alvo=-16.0):
    """Som final em -16 LUFS e pico de -1,5 dBTP nos dois testes (v3: o picolé saía em -23,5 e o micro em -20,9;
    o ganho só pelo pico deixava os dois desiguais)."""
    pre = "acompressor=threshold=-22dB:ratio=3.5:attack=4:release=150"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(wav), "-af",
                        pre + f",loudnorm=I={alvo}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr, re.S).group(0))
    filtro = (pre + f",loudnorm=I={alvo}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
              f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(so_video), "-i", str(wav), "-c:v", "copy", "-af",
                    filtro, "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest", str(final)], check=True)
    r2 = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(final), "-af", "loudnorm=print_format=json", "-f", "null",
                         "-"], capture_output=True, text=True)
    m2 = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', r2.stderr, re.S).group(0))
    print(f"[montar] som: {float(m['input_i']):.1f} LUFS medidos -> {float(m2['input_i']):.1f} LUFS, pico "
          f"{float(m2['input_tp']):.1f} dBTP")


def main(teste):
    saida = AQUI / "render_tripo" / "testes" / f"{teste}_montagem"
    n = legendar(teste, saida)
    so_video = saida.parent / f"{teste}_sem_som.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(saida / "q%03d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "21", "-preset", "slow", "-tune", "grain",
                    str(so_video)], check=True)                 # (crf 17 com grão dava ~60 MB em 10 s)
    wav = saida.parent / f"{teste}_som.wav"
    mixar(teste, wav, n)
    final = saida.parent / f"teste_{teste}.mp4"
    juntar(so_video, wav, final)
    destino = AQUI.parent / "testes" / teste / "video" / f"teste_{teste}.mp4"
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(final, destino)
    print(f"[montar] {destino}")


if __name__ == "__main__":
    for t in (sys.argv[1:] or list(TL.TESTES)):
        main(t)

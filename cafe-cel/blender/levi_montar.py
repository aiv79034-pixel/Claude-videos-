"""Monta "O rebite" inteiro: o piloto (planos 1-8) e os grupos de levi_linha.py (planos 9-29), com a narração em
legenda (a voz ainda não existe; nada de TTS), as cartelas, o clarão do brilho, o corte para o preto no fim e o
som sintetizado (kit/som.py + os sons daqui), em ganho fixo (sem voz: ~-18 LUFS, pico -1,5 dBTP).

    python3 levi_montar.py                 # render_tripo/levi_filme.mp4 e ../levi/video/corte_completo.mp4
    python3 levi_montar.py --so-som        # refaz só o som (os quadros legendados já existem)
Os quadros vêm de render_tripo/levi_piloto/ (piloto) e render_tripo/levi_filme/<grupo>/ (o `uso` de cada grupo).
"""
import json
import re
import zlib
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
import levi_piloto_v2_montar as LP2  # noqa: E402

FPS = 24
PILOTO = AQUI / "render_tripo" / "levi_piloto"
GRUPOS = AQUI / "render_tripo" / "levi_filme"
SAIDA = AQUI / "render_tripo" / "levi_filme_montagem"
FINAL = AQUI / "render_tripo" / "levi_filme.mp4"
DESTINO = AQUI.parent / "levi" / "video" / "corte_completo.mp4"
# (v9) o filme é o piloto refeito (grupo p1, aprovado em 04/12) e os grupos dos planos 9-29; a legenda fica SEMPRE no
# mesmo lugar do piloto v2 (faixa segura do celular, caixa escura translúcida: LP2.LEG_Y/LEG_X/LEG_LARG)
SEQ = ["p1"] + LL.ORDEM


# ---------------------------------------------------------------- linha do tempo global
def linha_do_tempo():
    """[(arquivo do quadro, grupo, quadro local)] e o início global de cada grupo."""
    quadros, inicio = [], {}
    for g in SEQ:
        a, b = LL.GRUPOS[g]["uso"]
        inicio[g] = len(quadros) - a                    # global = inicio[g] + local
        quadros += [(GRUPOS / g / f"q{q:03d}.png", g, q) for q in range(a, b)]
    return quadros, inicio


def eventos_de_texto(inicio):
    legendas, cartelas = [], []
    for g in SEQ:
        G, o = LL.GRUPOS[g], inicio[g]
        for (a, b, t) in G.get("legendas", []):
            legendas.append((o + a, o + b, t))
        for (a, b, t) in G.get("cartelas", []):
            cartelas.append((o + a, o + b, t))
    return legendas, cartelas


def cortes(inicio):
    """Início global de cada tomada (para a conferência de movimento do vídeo)."""
    cs = []
    for g in SEQ:
        for (_, a, b, _) in LL.GRUPOS[g]["tomadas"]:
            cs.append(inicio[g] + max(a, LL.GRUPOS[g]["uso"][0]))
    return sorted(set(cs))


def conferir_legendas():
    ruins = []
    for g in SEQ:
        for a, b, t in LL.GRUPOS[g].get("legendas", []):
            cps = len(t) / ((b - a) / FPS)
            if cps > LP2.CPS_MAX + 0.05:
                ruins.append(f"{g} {t!r}: {cps:.1f} c/s")
    if ruins:
        print("[montar] AVISO legenda rápida: " + "; ".join(ruins))


def _entardecer(im, u):
    """Tom de fim de tarde (u de 0 a 1): o azul cai, o vermelho sobe um pouco e uma luz laranja por cima."""
    if u <= 0:
        return im
    arr = np.asarray(im).astype(np.float32)
    arr[..., 0] *= 1 + 0.05 * u
    arr[..., 1] *= 1 - 0.05 * u
    arr[..., 2] *= 1 - 0.26 * u
    arr = arr * (1 - 0.10 * u) + np.array((255, 150, 70), np.float32) * 0.10 * u
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


# ---------------------------------------------------------------- quadros com legenda
def legendar():
    quadros, inicio = linha_do_tempo()
    legendas, cartelas = eventos_de_texto(inicio)
    conferir_legendas()
    SAIDA.mkdir(parents=True, exist_ok=True)
    for velho in SAIDA.glob("q*.png"):
        velho.unlink()
    w, h = Image.open(quadros[0][0]).size                       # o tamanho do piloto (render cheio)
    f_leg = ImageFont.truetype(LP.FONTE, int(h * 0.030))
    f_cart = ImageFont.truetype(LP.FONTE_CARTELA, int(h * 0.042))
    lh = int(h * 0.038)
    clarao_g = {inicio["r10"] + LL.GRUPOS["r10"]["clarao"]} if "clarao" in LL.GRUPOS["r10"] else set()
    tarde = {g: (inicio[g] + LL.GRUPOS[g]["entardece"][0], inicio[g] + LL.GRUPOS[g]["entardece"][1])
             for g in SEQ if "entardece" in LL.GRUPOS[g]}
    n = len(quadros)
    for gq, (arq, g, q) in enumerate(quadros):
        im = Image.open(arq).convert("RGB")
        if im.size != (w, h):
            im = im.resize((w, h), Image.LANCZOS)
        if g in tarde:
            a0, a1 = tarde[g]
            u = min(max((gq - a0) / max(a1 - a0, 1), 0.0), 1.0)
            im = _entardecer(im, u * u * (3 - 2 * u))
        for c in clarao_g:                                        # o brilho passa para o plano seguinte
            k = {c - 2: 0.35, c - 1: 0.75, c: 0.9, c + 1: 0.55, c + 2: 0.2}.get(gq)
            if k:
                im = Image.blend(im, Image.new("RGB", im.size, (255, 251, 236)), k)
        im = im.convert("RGBA")
        camada = Image.new("RGBA", im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(camada)
        for a, b, txt in legendas:
            if a <= gq < b:
                linhas = LP._quebrar(txt, f_leg, w * LP2.LEG_LARG - 2 * int(h * 0.018), d)
                larg = max(d.textlength(ln, font=f_leg) for ln in linhas)
                cx, cy = w * LP2.LEG_X, h * LP2.LEG_Y
                alt = lh * len(linhas)
                pad_x, pad_y = int(h * 0.018), int(h * 0.011)
                d.rounded_rectangle([cx - larg / 2 - pad_x, cy - alt / 2 - pad_y, cx + larg / 2 + pad_x,
                                     cy + alt / 2 + pad_y], radius=int(h * 0.012), fill=(14, 10, 14, 118))
                for i, ln in enumerate(linhas):
                    y = cy - alt / 2 + lh * (i + 0.5)
                    d.text((cx, y), ln, font=f_leg, fill=(250, 246, 236, 255), anchor="mm",
                           stroke_width=max(1, int(h * 0.0018)), stroke_fill=(20, 16, 22, 255))
        for q0, q1, txt in cartelas:
            if q0 <= gq < q1:
                k = min(1.0, (gq - q0) / 8, (q1 - gq) / 8)
                y = int(h * 0.11)
                d.text((w / 2, y), txt, font=f_cart, fill=(244, 232, 205, int(255 * k)), anchor="mm",
                       stroke_width=max(2, int(h * 0.004)), stroke_fill=(24, 18, 22, int(255 * k)))
                lw = d.textlength(txt, font=f_cart) * 0.5
                d.line([(w / 2 - lw, y + h * 0.032), (w / 2 + lw, y + h * 0.032)],
                       fill=(224, 96, 62, int(230 * k)), width=max(2, int(h * 0.003)))
        Image.alpha_composite(im, camada).convert("RGB").save(SAIDA / f"q{gq:04d}.png")
    # o preto do fim com a cartela (refino v2: "Jacob Davis (1831–1908)" sobre o preto, com o acorde)
    nome, datas = getattr(LL, "CARTELA_FINAL", ("Jacob Davis", "(1831–1908)"))
    f_nome = ImageFont.truetype(LP.FONTE_CARTELA, int(h * 0.046))
    f_data = ImageFont.truetype(LP.FONTE_CARTELA, int(h * 0.030))
    for k in range(LL.PRETO_FINAL):
        im = Image.new("RGB", (w, h), (0, 0, 0))
        a = min(1.0, max(0.0, (k - 8) / 12), (LL.PRETO_FINAL - 1 - k) / 10)
        if a > 0:
            d = ImageDraw.Draw(im)
            cor = tuple(int(c * a) for c in (244, 232, 205))
            d.text((w / 2, h * 0.47), nome, font=f_nome, fill=cor, anchor="mm")
            d.text((w / 2, h * 0.525), datas, font=f_data, fill=tuple(int(c * a) for c in (200, 186, 160)),
                   anchor="mm")
        im.save(SAIDA / f"q{n + k:04d}.png")
    print(f"[montar] {n} quadros + {LL.PRETO_FINAL} de preto ({(n + LL.PRETO_FINAL) / FPS:.1f} s)")
    return n + LL.PRETO_FINAL


# ---------------------------------------------------------------- sons daqui
def rua(dur, seed=0):
    return SOM._norm(SOM._banda(SOM.ruido(dur, seed), 80, 600))


def _junto(*sons):
    n = max(len(x) for x in sons)
    return [np.pad(x, (0, n - len(x))) for x in sons]


def martelada(seed=0):
    t = SOM._t(0.4)
    metal = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, d in ((2900, 0.03), (4300, 0.02), (1700, 0.05)))
    b, m, c = _junto(SOM.baque(seed), metal, SOM.toc(seed))
    return SOM._norm(b * 0.9 + 0.55 * m + 0.4 * c)


def moeda_girando(dur, seed=0):
    """A moeda que gira sozinha até deitar: estalos de metal cada vez mais rápidos e o tremidinho final."""
    out = np.zeros(int((dur + 0.5) * SR_()))
    rng = np.random.default_rng(seed)
    t, k = 0.0, 0
    while t < dur:
        u = t / dur
        taxa = 7 + 38 * u ** 2
        tt = SOM._t(0.03)
        ping = sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.008) for f in (2300, 3650, 5100))
        i = int(t * SR_())
        out[i:i + len(ping)] += ping * (0.35 + 0.65 * u) * rng.uniform(0.7, 1.0)
        t += 1.0 / taxa
        k += 1
    fim = SOM.moeda(seed, 2400)[: int(0.4 * SR_())] * 0.5
    i = int(dur * SR_())
    out[i:i + len(fim)] += fim[: len(out) - i]
    return SOM._norm(out)


def SR_():
    return SOM.SR


def pena(dur, seed=0):
    """A pena riscando o papel: chiado agudo em traços curtos."""
    out = np.zeros(int(dur * SR_()))
    rng = np.random.default_rng(seed)
    t = 0.0
    while t < dur - 0.05:
        d = rng.uniform(0.05, 0.16)
        n = SOM._banda(SOM.ruido(d, int(rng.integers(1e6))), 2500, 7500) * np.sin(np.pi * SOM._t(d) / d) ** 1.5
        i = int(t * SR_())
        out[i:i + len(n)] += n[: len(out) - i] * rng.uniform(0.5, 1.0)
        t += d + rng.uniform(0.01, 0.05)
    return SOM._norm(out)


def papel(seed=0):
    out = np.zeros(int(0.6 * SR_()))
    for k, (a, d) in enumerate(((0.0, 0.18), (0.16, 0.26))):
        n = SOM._banda(SOM.ruido(d, seed + k), 700, 5000) * np.sin(np.pi * SOM._t(d) / d) ** 2
        i = int(a * SR_())
        out[i:i + len(n)] += n * (1.0 if k else 0.6)
    return SOM._norm(out)


def armazem(dur, seed=0):
    base = SOM._passa_baixa(SOM.ruido(dur, seed), 380)
    return SOM._norm(base + 0.25 * SOM._banda(SOM.ruido(dur, seed + 1), 300, 1200))


def maquinas(dur, seed=0):
    """Máquinas de costura de pedal ao longe: o tic-tic-tic da agulha de três máquinas fora de fase."""
    out = np.zeros(int(dur * SR_()))
    for m, (taxa, fase) in enumerate(((11.0, 0.0), (13.5, 0.03), (9.5, 0.07))):
        t = fase
        while t < dur - 0.02:
            tt = SOM._t(0.012)
            c = SOM._banda(SOM.ruido(0.012, m * 1000 + int(t * 100)), 900, 3500) * np.exp(-tt / 0.003)
            i = int(t * SR_())
            out[i:i + len(c)] += c
            t += 1.0 / taxa
    return SOM._norm(out)


def tesoura(seed=0):
    out = np.zeros(int(0.35 * SR_()))
    for k, a in enumerate((0.0, 0.14)):
        d = 0.07
        n = SOM._banda(SOM.ruido(d, seed + k), 2500, 8000) * np.exp(-SOM._t(d) / 0.025)
        i = int(a * SR_())
        out[i:i + len(n)] += n
    return SOM._norm(out)


def carimbo(seed=0):
    t = SOM._t(0.35)
    madeira = np.sin(2 * np.pi * 760 * t) * np.exp(-t / 0.03)
    b, m = _junto(SOM.baque(seed), madeira)
    return SOM._norm(b + 0.5 * m)


def acorde(dur=3.2):
    """O acorde final (dó maior, aberto): cordas suaves e um piano por cima."""
    t = SOM._t(dur)
    notas = (130.81, 196.0, 261.63, 329.63, 392.0, 523.25)
    cordas = sum(np.sin(2 * np.pi * f * (1 + dt) * t) for f in notas for dt in (-0.002, 0.002))
    env_c = np.clip(t / 0.35, 0, 1) * np.clip((dur - t) / 1.4, 0, 1)
    piano = sum(sum(np.sin(2 * np.pi * f * h * t) / h ** 1.4 for h in range(1, 6)) for f in notas[2:]) * \
        np.exp(-t / 1.1) * np.clip(t / 0.004, 0, 1)
    return SOM._norm(SOM._passa_baixa(0.55 * cordas * env_c + 0.45 * piano, 5000))


def passos_do_grupo(mx, g, o, nivel=-27):
    """Passo quando o pé de apoio troca e a raiz está andando (como no piloto)."""
    p = GRUPOS / g / "quadros.json"
    if not p.exists():
        return
    quadros = json.load(open(p))
    a, b = LL.GRUPOS[g]["uso"]
    for nome, fr in quadros.items():
        ant = None
        for q, f in enumerate(fr):
            ap = (f.get("passo") or {}).get("apoio")
            if ap and ant and ap != ant and a <= q < b:
                i0, i1 = max(q - 2, 0), min(q + 2, len(fr) - 1)
                vel = np.hypot(fr[i1]["raiz"][0] - fr[i0]["raiz"][0], fr[i1]["raiz"][1] - fr[i0]["raiz"][1]) / max(i1 - i0, 1)
                if vel > 0.012:
                    mx.por((o + q) / FPS, LP.passo_madeira(q + len(nome)), nivel)
            ant = ap


# ---------------------------------------------------------------- mixagem
def mixar(n_total, wav):
    _, inicio = linha_do_tempo()
    dur = n_total / FPS
    mx = SOM.Mixagem(dur + 2)
    # o piloto refeito inteiro, com a mesma mixagem do piloto v2 aprovado
    wav_piloto = SAIDA.parent / "levi_piloto_v2_som_para_filme.wav"
    LP2.mixar(wav_piloto)
    import wave
    with wave.open(str(wav_piloto)) as wf:
        pil = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float64) / 32000
    mx.por(0, pil[: int(LL.GRUPOS["p1"]["uso"][1] / FPS * SOM.SR)], 0.0)
    sala_hp = lambda d, s: SOM._norm(SOM.signal.sosfilt(SOM.signal.butter(2, 120, btype="high", fs=SOM.SR, output="sos"),
                                                     SOM.sala(d, s)))
    for g in LL.ORDEM:
        G, o = LL.GRUPOS[g], inicio[g]
        a_uso, b_uso = G["uso"]
        t0, t1 = (o + a_uso) / FPS, (o + b_uso) / FPS
        # tom de sala de cada lugar (baixo, sem grave), com 3 quadros de cruzamento
        if G["cenario"] in ("alfaiataria", "escritorio"):
            mx.por(t0, sala_hp(t1 - t0 + 0.15, zlib.crc32(g.encode()) % 97), -31)
        for ev in G.get("sons", []):
            tipo = ev[0]
            if tipo == "relogio":
                a, b = ev[1], ev[2]
                k0 = int(np.ceil((o + a) / FPS - 0.4))
                for k in range(k0, int((o + b) / FPS)):
                    tk = 0.4 + k
                    if (o + a) / FPS <= tk < (o + b) / FPS:
                        mx.por(tk, LP.tique(k, 2700 if k % 2 == 0 else 2300), -31)
            elif tipo == "zunido":
                mx.por((o + ev[1]) / FPS - 0.12, SOM.whoosh(0.22, 3, sobe=False), -24)
            elif tipo == "toc":
                mx.por((o + ev[1]) / FPS, martelada(5), -12)
            elif tipo == "toc_leve":
                mx.por((o + ev[1]) / FPS, martelada(6), -24)
            elif tipo == "ting":
                mx.por((o + ev[1]) / FPS, SOM.brilho_som(7), -16)
            elif tipo == "sininho":
                mx.por((o + ev[1]) / FPS, SOM.sininho(11), -15)
            elif tipo == "rua":
                a, b = ev[1], ev[2]
                nivel = ev[3] if len(ev) > 3 else -28
                d = (b - a) / FPS
                r = rua(d + 0.2, 13 + a)
                rampa = np.clip(np.minimum(np.arange(len(r)) / (0.08 * SOM.SR), (len(r) - np.arange(len(r))) / (0.1 * SOM.SR)), 0, 1)
                mx.por((o + a) / FPS, r * rampa, nivel)
            elif tipo == "cascos":
                a, b = ev[1], ev[2]
                mx.por((o + a) / FPS, SOM.cascos((b - a) / FPS, 0.34, 17), -30)
            elif tipo == "passos":
                passos_do_grupo(mx, g, o)
            elif tipo == "moeda_girando":
                a, b = ev[1], ev[2]
                mx.por((o + a) / FPS, moeda_girando((b - a) / FPS, 19), -19)
            elif tipo == "pena":
                a, b = ev[1], ev[2]
                mx.por((o + a) / FPS, pena((b - a) / FPS, 23 + a), -24)
            elif tipo == "papel":
                mx.por((o + ev[1]) / FPS, papel(29), -21)
            elif tipo == "escritorio":
                a, b = ev[1], ev[2]
                d = (b - a) / FPS
                r = SOM._norm(SOM._passa_baixa(rua(d + 0.2, 31), 300))
                mx.por((o + a) / FPS, r, -32)
            elif tipo == "gaivota":
                mx.por((o + ev[1]) / FPS, SOM.gaivota(37), -33)
            elif tipo == "armazem":
                a, b = ev[1], ev[2]
                mx.por((o + a) / FPS, armazem((b - a) / FPS + 0.15, 41 + a), -31)
            elif tipo == "maquinas":
                a, b = ev[1], ev[2]
                mx.por((o + a) / FPS, maquinas((b - a) / FPS), -33)
            elif tipo == "tesoura":
                mx.por((o + ev[1]) / FPS, tesoura(43), -27)
            elif tipo == "carimbo":
                mx.por((o + ev[1]) / FPS, carimbo(47), -13)
            elif tipo == "acorde":
                mx.por((o + ev[1]) / FPS, acorde(3.2), -15)
            elif tipo == "pano":
                mx.por((o + ev[1]) / FPS, LP2.pano(ev[1]), -24)
            elif tipo == "tapa":
                mx.por((o + ev[1]) / FPS, LP2.tapa(ev[1]), -16)
            elif tipo == "rangido":
                mx.por((o + ev[1]) / FPS, SOM.rangido(3, 0.45), -24)
    mx.salvar(wav, dur)


def normalizar_e_juntar(so_video, wav, final):
    pre = "acompressor=threshold=-22dB:ratio=3.5:attack=4:release=150"

    def medir(cadeia):
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(wav), "-af", cadeia + ",loudnorm=print_format=json",
                            "-f", "null", "-"], capture_output=True, text=True)
        return json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr, re.S).group(0))
    pico = float(medir(pre)["input_tp"])
    limite = 10 ** ((pico - 6.0) / 20)
    pre = pre + f",alimiter=limit={limite:.4f}:attack=1:release=60:level=disabled"
    m = medir(pre)
    # alvo -2,0 dBTP no PCM: o AAC sobe ~0,5 dB no pico verdadeiro (saía -0,95 com alvo -1,5)
    af = pre + f",volume={-2.0 - float(m['input_tp']):.2f}dB"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(so_video), "-i", str(wav), "-c:v", "copy", "-af", af,
                    "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest", str(final)], check=True)
    m2 = medir("anull")
    print(f"[montar] som: pico {pico:.1f} -> limitador {pico - 6:.1f} dB, saída ~{m2['input_i']} LUFS antes do ganho")


def main():
    so_som = "--so-som" in sys.argv
    if so_som:
        n_total = len(list(SAIDA.glob("q*.png")))
    else:
        n_total = legendar()
    so_video = SAIDA.parent / "levi_filme_sem_som.mp4"
    if not so_som or not so_video.exists():
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(SAIDA / "q%04d.png"),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", str(so_video)], check=True)
    wav = SAIDA.parent / "levi_filme_som.wav"
    mixar(n_total, wav)
    normalizar_e_juntar(so_video, wav, FINAL)
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(FINAL, DESTINO)
    _, inicio = linha_do_tempo()
    json.dump({"cortes": cortes(inicio), "inicio": inicio}, open(SAIDA.parent / "levi_filme_cortes.json", "w"))
    print(f"[montar] {FINAL} e {DESTINO}; cortes em render_tripo/levi_filme_cortes.json")


if __name__ == "__main__":
    main()

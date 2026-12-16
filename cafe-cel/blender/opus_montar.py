"""Monta "O vidro que não estilhaça" (Opus): junta os dois grupos (opus_linha.FILME), aplica o acabamento no estilo da
referência e mixa o som sintetizado (nada de TTS: a narração é só legenda, como no vídeo do Neon).

Usa as peças da montagem do projeto (testes_montar: legenda Futura Bold amarela com contorno e sombra dura a 80% da
altura e o pulinho, desfoque de profundidade por máscara, borrão do chicote, filete na borda da luz, brilho das luzes,
grão, e a mixagem em -16 LUFS / -1,5 dBTP) e acrescenta os feixes de luz 2D (opus_linha "feixes") e os sons desta
história (o esbarrão, o vidro que racha, a martelada, o espanto, o acorde do fim).

    python3 opus_montar.py            # saída: ../video/vidro_opus_30s.mp4
"""
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import opus_linha as TL  # noqa: E402
import som as SOM  # noqa: E402
import testes_montar as TM  # noqa: E402

FPS = 24
VIDEO = AQUI.parent / "video"


# ---------------------------------------------------------------- feixes de luz (raios de sol na poeira)
def feixes(arr, forca, q, cor=(255, 214, 168)):
    """Três faixas largas e macias descendo da esquerda alta (o lado da janela) em ~32°, com a borda de cima mais forte
    e a de baixo apagando; pontinhos de poeira derivando dentro delas. `forca` 0..0,2 (opus_linha)."""
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ang = np.radians(32.0)
    u = xx * np.cos(ang) + yy * np.sin(ang)            # ao longo do feixe
    v = -xx * np.sin(ang) + yy * np.cos(ang)           # através
    m = np.zeros((h, w), np.float32)
    for c, larg, k in ((0.10, 0.07, 1.0), (0.26, 0.045, 0.7), (0.40, 0.09, 0.55)):
        vc = (c - 0.25) * w + 0.012 * w * np.sin(q / 37.0 + c * 9)
        m += k * np.exp(-((v - vc) / (larg * w)) ** 2)
    m *= np.clip(1.15 - u / (1.25 * max(w, h)), 0, 1) ** 1.6
    rng = np.random.default_rng(77)
    pts = rng.uniform(0, 1, (70, 2))
    for i, (px, py) in enumerate(pts):
        x = int(((px + q * 0.0009 * (1 + i % 3)) % 1.0) * w)
        y = int(((py + q * 0.0006 * (1 + i % 2)) % 1.0) * h)
        if 0 <= x < w and 0 <= y < h and m[y, x] > 0.35:
            r = max(1, int(w / 540))
            cv2.circle(m, (x, y), r, float(m[y, x] * 2.4), -1)
    m = cv2.GaussianBlur(m, (0, 0), w / 540.0)
    luz = np.array(cor, np.float32)[None, None, :] * (m * forca)[..., None]
    return 255 - (255 - arr) * (255 - luz) / 255


def legendar(saida):
    saida.mkdir(parents=True, exist_ok=True)
    for f in saida.glob("q*.png"):
        f.unlink()
    k = 0
    for g in TL.FILME["grupos"]:
        G = TL.GRUPOS[g]
        pasta = AQUI / "render_tripo" / "opus" / g
        dof = {q: (modo, raio) for (a, b, modo, raio) in G.get("desfoque", []) for q in range(a, b)}
        fx = {q: f for (a, b, f) in G.get("feixes", []) for q in range(a, b)}
        for q in range(G["n"]):
            arr = np.asarray(Image.open(pasta / f"q{q:03d}.png").convert("RGB")).astype(np.float32)
            lp = pasta / "luz" / f"l{q:03d}.png"
            if lp.exists():
                lz = np.asarray(Image.open(lp).convert("RGBA"))
                if lz.shape[:2] != arr.shape[:2]:
                    lz = cv2.resize(lz, (arr.shape[1], arr.shape[0]), interpolation=cv2.INTER_NEAREST)
                arr = TM.filete(arr, lz)
            if q in dof:
                mp = pasta / "mascara" / f"m{q:03d}.png"
                if mp.exists():
                    mk = np.asarray(Image.open(mp).convert("RGBA"))[..., 3]
                    if mk.shape != arr.shape[:2]:
                        mk = cv2.resize(mk, (arr.shape[1], arr.shape[0]))
                    arr = TM.desfoque(arr, mk, *dof[q])
            if q in fx:
                arr = feixes(arr, fx[q], k)
            if q in G.get("borrao", {}):
                arr = TM.borrao_vertical(arr, G["borrao"][q])
            arr = TM.brilho(arr)
            arr = TM.grao(arr, k)
            im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
            for leg in G["legendas"]:
                a0, b0, txt = leg[:3]
                if a0 <= q < b0:
                    # (regra 481) legenda fora das mãos que contam a ação: altura própria quando o trecho pede
                    TM.LEG_Y = leg[3] if len(leg) > 3 else 0.80
                    im = TM.legenda(im, txt, q - a0)
                    TM.LEG_Y = 0.80
            im.convert("RGB").save(saida / f"q{k:03d}.png")
            k += 1
    print(f"[montar] {k} quadros legendados ({k / FPS:.1f} s)")
    return k


# ---------------------------------------------------------------- sons desta história (sintetizados)
def tlim(seed=0, f0=2900, dur=0.5):
    """Vidro encostando: um tlim curto com dois parciais desafinados."""
    t = SOM._t(dur)
    x = (np.sin(2 * np.pi * f0 * t) + 0.6 * np.sin(2 * np.pi * f0 * 2.76 * t)) * np.exp(-t / 0.09)
    return SOM._norm(x)


def racha(seed=0, forte=1.0):
    """O vidro que racha e não se solta: um estalo seco, uma crepitação fina que corre (as trincas) e um tlim."""
    rng = np.random.default_rng(seed)
    d = 0.7
    t = SOM._t(d)
    out = SOM._banda(SOM.ruido(d, seed), 1800, 9500) * np.exp(-t / 0.012) * 1.4
    for k in range(int(26 * forte)):
        i = int(rng.uniform(0.0, 0.32) ** 1.5 * SOM.SR)
        n = int(0.004 * SOM.SR)
        clique = SOM._banda(SOM.ruido(0.004, seed + k), 2500, 11000)[:n] * rng.uniform(0.2, 0.7)
        out[i:i + n] += clique[: len(out) - i]
    tl = tlim(seed, 3400, 0.5) * 0.35
    out[: len(tl)] += tl
    return SOM._norm(out)


def martelada(seed=0):
    """Martelo na chapa sobre os calços: o baque grave e seco, junto com a racha."""
    b = SOM.baque(seed)
    r = racha(seed + 1, forte=1.4) * 0.8
    n = max(len(b), len(r))
    return SOM._norm(np.pad(b, (0, n - len(b))) + np.pad(r, (0, n - len(r))))


def passo(seed=0):
    return SOM._norm(SOM._passa_baixa(SOM.baque(seed), 900) * 0.6)


def pega_cabo(seed=0):
    return SOM._norm(SOM._banda(SOM.toc(seed), 200, 2500))


def espanto(seed=0):
    """O "olha de novo" do Henri: um apito curto que sobe (desenho animado), baixinho."""
    d = 0.28
    t = SOM._t(d)
    f = 600 + 1400 * (t / d) ** 1.4
    x = np.sin(2 * np.pi * np.cumsum(f) / SOM.SR) * np.sin(np.pi * t / d) ** 1.2
    return SOM._norm(x)


def ergue(seed=0):
    w = SOM.whoosh(0.30, seed, sobe=True) * 0.6
    tl = tlim(seed + 3, 2400, 0.4) * 0.4
    n = max(len(w), len(tl))
    return SOM._norm(np.pad(w, (0, n - len(w))) + np.pad(tl, (0, n - len(tl))))


def mixar(wav, n):
    dur = n / FPS
    mx = SOM.Mixagem(dur + 1)
    off = 0
    for g in TL.FILME["grupos"]:
        G = TL.GRUPOS[g]
        for ev in G["sons"]:
            tipo = ev[0]
            t0 = (off + ev[1]) / FPS
            if tipo == "sala":
                mx.por(t0, SOM.sala((ev[2] - ev[1]) / FPS, 4 + off), -31)
            elif tipo == "esbarra":
                mx.por(t0, tlim(1, 2600, 0.45), -19)
                mx.por(t0, SOM.toc(2) * 0.5, -22)
            elif tipo == "susto":
                mx.por(t0, SOM.susto(3 + ev[1]), -21)
            elif tipo == "vidro_racha":
                mx.por(t0, racha(5), -12)
            elif tipo == "passo_leve":
                mx.por(t0, passo(6), -24)
            elif tipo == "pega_vidro":
                mx.por(t0, tlim(7 + ev[1], 3100, 0.3), -23)
            elif tipo == "brilho":
                mx.por(t0, SOM.brilho_som(8 + ev[1]), -24)
            elif tipo == "pousa_vidro":
                mx.por(t0, SOM.toc(9) * 0.6, -21)
                mx.por(t0, tlim(10 + ev[1], 2200, 0.4), -22)
            elif tipo == "chicote":
                mx.por(t0, TM.chicote(11), -19)
            elif tipo == "pega_martelo":
                mx.por(t0, pega_cabo(12), -21)
            elif tipo == "martelada_vidro":
                mx.por(t0, martelada(13), -9)
            elif tipo == "espanto":
                mx.por(t0, espanto(14), -24)
            elif tipo == "ergue_chapa":
                mx.por(t0, ergue(15), -22)
            elif tipo == "acorde_final":
                mx.por(t0, TM.acorde(dur=3.2), -19)
        off += G["n"]
    mx.salvar(wav, dur)


def main():
    saida = AQUI / "render_tripo" / "opus" / "montagem"
    n = legendar(saida)
    so_video = saida.parent / "opus_sem_som.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(saida / "q%03d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "21", "-preset", "slow", "-tune", "grain",
                    "-movflags", "+faststart", str(so_video)], check=True)
    wav = saida.parent / "opus_som.wav"
    mixar(wav, n)
    final = saida.parent / "vidro_opus_30s.mp4"
    TM.juntar(so_video, wav, final)
    VIDEO.mkdir(parents=True, exist_ok=True)
    shutil.copy2(final, VIDEO / "vidro_opus_30s.mp4")
    print(f"[montar] {VIDEO / 'vidro_opus_30s.mp4'}")


if __name__ == "__main__":
    main()

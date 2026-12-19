"""Monta "Coffee, Now" (freakclips): o grupo cafe_agora renderizado em "dois" (quadros pares, cada um duas vezes),
o acabamento do estilo (filete, desfoque por máscara, feixes, brilho, grão, legenda amarela no terço de baixo), a
marca freakclips, a narração do autor (../audio30/voice.wav) e música e efeitos do Mixkit (../som), música baixa e
abaixada sob a voz.

    python3 cafe_montar.py            # saída: ../video/coffee_now_freakclips.mp4
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import cafe_linha as TL  # noqa: E402
import opus_montar as OM  # noqa: E402
import testes_montar as TM  # noqa: E402

TM.FONTE = "/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf"
TM.FONTE_INDICE = 0
TM.TRACKING = 0.0
TM.ESPACO = 0.30
FPS = 24
RAIZ = AQUI.parent
MARCA = str(RAIZ / "fontes" / "Pacifico-Regular.ttf")


def marca(im, q, n):
    """freakclips: pequena no alto o tempo todo; no fim (último 1,6 s) grande, no meio-alto."""
    w, h = im.size
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(MARCA, int(h * 0.026))
    txt = "freakclips"
    tw = d.textlength(txt, font=f)
    x, y = w - tw - w * 0.05, h * 0.035
    d.text((x + 2, y + 2), txt, font=f, fill=(18, 14, 8, 150))
    d.text((x, y), txt, font=f, fill=(255, 214, 90, 215))
    fim = n - 38
    if q >= fim:
        u = min(1.0, (q - fim) / 8.0)
        f2 = ImageFont.truetype(MARCA, int(h * 0.075 * (0.85 + 0.15 * u)))
        tw = d.textlength(txt, font=f2)
        x, y = (w - tw) / 2, h * 0.12
        a = int(255 * u)
        for dx, dy in ((5, 6), (4, 5)):
            d.text((x + dx, y + dy), txt, font=f2, fill=(18, 14, 8, int(a * 0.8)))
        d.text((x, y), txt, font=f2, fill=(255, 214, 90, a), stroke_width=4, stroke_fill=(26, 20, 10, a))
    return im


def quadros(saida):
    saida.mkdir(parents=True, exist_ok=True)
    for f in saida.glob("q*.png"):
        f.unlink()
    g = TL.FILME["grupos"][0]
    G = TL.GRUPOS[g]
    n = G["n"]
    pasta = AQUI / "render_tripo" / "cafe" / g
    dof = {q: (modo, raio) for (a, b, modo, raio) in G.get("desfoque", []) for q in range(a, b)}
    fx = {q: f for (a, b, f) in G.get("feixes", []) for q in range(a, b)}
    cache = {}
    for q in range(n):
        s = q - (q % 2)                               # em dois
        if s not in cache:
            cache.clear()
            arr = np.asarray(Image.open(pasta / f"q{s:03d}.png").convert("RGB")).astype(np.float32)
            arr = cv2.resize(arr, (1080, 1920), interpolation=cv2.INTER_CUBIC)
            if s in dof:
                mp = pasta / "mascara" / f"m{s:03d}.png"
                if mp.exists():
                    mk = np.asarray(Image.open(mp).convert("RGBA"))[..., 3]
                    mk = cv2.resize(mk, (arr.shape[1], arr.shape[0]))
                    arr = TM.desfoque(arr, mk, *dof[s])
            if s in fx:
                arr = OM.feixes(arr, fx[s], s)
            arr = TM.brilho(arr)
            cache[s] = arr
        arr = TM.grao(cache[s].copy(), q)
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        for leg in G["legendas"]:
            a0, b0, txt = leg[:3]
            if a0 <= q < b0:
                TM.LEG_Y = leg[3] if len(leg) > 3 else 0.80
                im = TM.legenda(im, txt, q - a0)
                TM.LEG_Y = 0.80
        im = marca(im, q, n)
        im.convert("RGB").save(saida / f"q{q:03d}.png")
    print(f"[montar] {n} quadros ({n / FPS:.1f} s)")
    return n


SR = 48000


def rd(f):
    with tempfile.TemporaryDirectory() as td:
        subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-ar", str(SR), "-ac", "2", td + "/a.wav"])
        x, _ = sf.read(td + "/a.wav", dtype="float32")
    return x if x.ndim == 2 else np.stack([x, x], 1)


def db(d):
    return 10 ** (d / 20)


# (arquivo, quadro, dB, duração máx. s)
EFEITOS = [("sfx_110", 140, -20, None),            # "Now."
           ("sfx_1830", 284, -14, None),           # o botão
           ("sfx_2686", 304, -15, None),           # a máquina agonizando
           ("sfx_3201", 334, -17, None),
           ("sfx_2826", 404, -20, 6.2),            # o café caindo
           ("sfx_1061", 470, -12, None), ("sfx_1061", 482, -12, None), ("sfx_1061", 494, -12, None),
           ("sfx_2209", 600, -22, None),           # o pânico
           ("sfx_92", 652, -21, None)]             # trombone no fim


def mixar(wav, n):
    dur = n / FPS
    N_ = int(dur * SR)
    mix = np.zeros((N_, 2), np.float32)
    voz = rd(RAIZ / "audio30" / "voice.wav")
    v = np.zeros((N_, 2), np.float32)
    v[:min(N_, len(voz))] = voz[:N_]
    e = np.abs(v[:, 0])
    win = int(0.05 * SR)
    env = np.convolve(e, np.ones(win) / win, "same")
    env /= env.max() + 1e-9
    act = (env > 0.04).astype(np.float32)
    rel = int(0.3 * SR)
    act = np.clip(np.convolve(act, np.ones(rel) / rel, "same") * 3, 0, 1)
    mu = rd(RAIZ / "som" / "musica_m613.mp3")
    m = np.zeros((N_, 2), np.float32)
    m[:min(N_, len(mu))] = mu[:N_]
    t = np.arange(N_) / SR
    g = db(-27) * (1 - act * (1 - db(-6)))
    g *= np.clip(t / 0.6, 0, 1) * np.clip((dur - t) / 1.5, 0, 1)
    # o silêncio total (T9): a música some enquanto o café cai e volta no relógio
    s0, s1 = 392 / FPS, 470 / FPS
    g *= np.clip(np.maximum((s0 - t) / 0.4, (t - s1) / 0.6), 0, 1)
    mix += m * g[:, None]
    for nome, q, ganho, lim in EFEITOS:
        x = rd(RAIZ / "som" / f"{nome}.mp3")
        if lim:
            x = x[:int(lim * SR)]
        k = np.ones(len(x), np.float32)
        fd = int(0.08 * SR)
        k[-fd:] = np.linspace(1, 0, fd)
        a = int(q / FPS * SR)
        b = min(N_, a + len(x))
        mix[a:b] += x[:b - a] * k[:b - a, None] * db(ganho)
    mix += v
    mix = mix / (np.abs(mix).max() + 1e-9) * db(-1.0)
    sf.write(str(wav), mix, SR, subtype="PCM_24")
    vr = np.sqrt(np.mean(v[:, 0] ** 2))
    mr = np.sqrt(np.mean((m[:, 0] * g) ** 2)) + 1e-9
    print("[montar] voz/música RMS dB", round(20 * np.log10(vr / mr), 1))


def main():
    saida = AQUI / "render_tripo" / "cafe" / "montagem"
    n = quadros(saida)
    so_video = saida.parent / "cafe_sem_som.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(saida / "q%03d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "slow", "-tune", "grain",
                    "-movflags", "+faststart", str(so_video)], check=True)
    wav = saida.parent / "cafe_som.wav"
    mixar(wav, n)
    final = saida.parent / "coffee_now_freakclips.mp4"
    TM.juntar(so_video, wav, final)
    (RAIZ / "video").mkdir(parents=True, exist_ok=True)
    shutil.copy2(final, RAIZ / "video" / final.name)
    print(f"[montar] {RAIZ / 'video' / final.name}")


if __name__ == "__main__":
    main()

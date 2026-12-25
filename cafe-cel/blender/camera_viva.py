"""Câmera de operador do refino v2 (o autor: "câmera nunca morta", "movimento em curva in/out", "corte com a câmera
andando"). Cada tomada é um caminho por pontos-chave com velocidade quase constante (curva só no começo e no fim
da SEQUÊNCIA, nunca em cada tomada) e um balanço de mão suave por cima (soma de senos lentos, horizonte reto).

    import camera_viva as CV
    CV.trilha(cams, a, b, [p0, p1], [o0, o1], lente=40, nome="T1", entra=0.0, sai=0.0)
    CV.balanco(cams, 0, n, graus=0.3, cm=1.2, semente=3)

`entra`/`sai`: fração da tomada usada para acelerar/frear (0 = já entra andando e sai andando: o corte acontece com
a câmera em movimento). Medido no v1: quase toda tomada saía de 0 e voltava a 0 cm/q, cara de máquina.
"""
import math

from mathutils import Vector


def _catmull(pts, u):
    """Ponto na curva de Catmull-Rom que passa por `pts` (u de 0 a 1 no comprimento dos trechos)."""
    if len(pts) == 1:
        return Vector(pts[0])
    n = len(pts) - 1
    x = min(max(u, 0.0), 1.0) * n
    i = min(int(x), n - 1)
    t = x - i
    p0 = Vector(pts[max(i - 1, 0)])
    p1 = Vector(pts[i])
    p2 = Vector(pts[i + 1])
    p3 = Vector(pts[min(i + 2, n)])
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def _tempo(u, entra, sai):
    """Velocidade constante no meio; rampa suave (seno) só nas pontas pedidas. Integral normalizada."""
    if entra <= 0 and sai <= 0:
        return u
    import numpy as np
    xs = np.linspace(0, 1, 401)
    v = np.ones_like(xs)
    if entra > 0:
        m = xs < entra
        v[m] = np.sin(0.5 * np.pi * xs[m] / entra) ** 2 * 0.85 + 0.15
    if sai > 0:
        m = xs > 1 - sai
        v[m] = np.minimum(v[m], np.sin(0.5 * np.pi * (1 - xs[m]) / sai) ** 2 * 0.85 + 0.15)
    s = np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2)])
    s /= s[-1]
    return float(np.interp(u, xs, s))


def trilha(cams, a, b, posicoes, alvos, lente=40.0, nome="", entra=0.0, sai=0.0, lente_fim=None):
    """Câmera da tomada [a, b): passa pelas `posicoes` olhando para os `alvos` (listas do mesmo tamanho ou alvo
    único), velocidade constante exceto nas rampas `entra`/`sai`."""
    lente_fim = lente if lente_fim is None else lente_fim
    alvos = alvos if isinstance(alvos, (list, tuple)) and len(alvos) and hasattr(alvos[0], "__len__") else [alvos]
    for q in range(a, b):
        u = (q - a) / max(b - a - 1, 1)
        w = _tempo(u, entra, sai)
        pos = _catmull(posicoes, w)
        olha = _catmull(alvos, w)
        cams[q] = {"q": q, "pos": list(pos), "olha": list(olha), "lente": lente + (lente_fim - lente) * w,
                   "tomada": nome}
    return cams


def balanco(cams, a, b, graus=0.3, cm=1.2, semente=0):
    """Balanço de mão: a mira oscila `graus` e a câmera `cm`, por soma de senos lentos (0,3 a 1,1 Hz), sem rolar o
    horizonte (o 'cima' continua Z). Contínuo entre tomadas (a fase é do quadro global)."""
    fs = [(0.31, 0.0), (0.53, 1.7), (0.83, 4.1), (1.07, 2.3)]
    for q in range(a, b):
        c = cams[q]
        if c is None:
            continue
        t = q / 24.0
        pos, olha = Vector(c["pos"]), Vector(c["olha"])
        d = olha - pos
        dist = max(d.length, 0.05)
        f = d.normalized()
        dir_x = f.cross(Vector((0, 0, 1)))
        dir_x = dir_x.normalized() if dir_x.length > 1e-6 else Vector((1, 0, 0))
        dir_y = dir_x.cross(f).normalized()
        nx = sum(math.sin(2 * math.pi * fr * t + ph + semente) for fr, ph in fs) / len(fs)
        ny = sum(math.sin(2 * math.pi * fr * t + 2 * ph + semente * 1.7) for fr, ph in fs) / len(fs)
        px = sum(math.sin(2 * math.pi * fr * 0.7 * t + 3 * ph + semente * 0.6) for fr, ph in fs) / len(fs)
        ang = math.radians(graus)
        olha = olha + dir_x * (math.tan(ang) * dist * nx * 1.6) + dir_y * (math.tan(ang) * dist * ny * 1.6)
        pos = pos + dir_x * (cm / 100.0 * px * 1.6)
        c["pos"], c["olha"] = list(pos), list(olha)
    return cams


def velocidades(cams, a, b):
    """cm/quadro da câmera em [a, b) (conferência: na sequência não pode voltar a zero no corte)."""
    out = []
    for q in range(a + 1, b):
        out.append((Vector(cams[q]["pos"]) - Vector(cams[q - 1]["pos"])).length * 100)
    return out

"""Mola amortecida resolvida pela fórmula exata (sem passo de integração): o resultado é o mesmo a 24, 30 ou 60 q/s
e não explode com mola dura. Serve para o acompanhamento (overlap / follow-through) da cabeça, do pescoço, do
antebraço e da mão no movimento.Cena (passe "acompanhamento"). Sem Blender: roda com python3 puro.

    import mola_exata as ME
    w0, zeta = ME.parametros(meia_vida=0.05, excesso=0.10)       # assenta pela metade em 50 ms, passa 10% num degrau
    resto = ME.acompanhamento(serie_graus, fps=24, meia_vida=0.05, excesso=0.10)   # o que somar na junta

Por que exata: a mola antiga (molas.py) anda por Euler com dt = 1/24 s. Com rigidez 520 isso dá w0·dt ≈ 0,95, perto
do limite de estabilidade (2): o mesmo personagem balança diferente a 24 e a 60 q/s, e é preciso dividir o quadro em
passos. Aqui o alvo é tratado como reta entre dois quadros e a mola é resolvida analiticamente nesse trecho.

Por que "acompanhamento" e não a mola pura: a mola pura atrasa tudo (uma junta girando a 270°/s fica 13° para trás).
As poses-chave já têm o atraso desenhado (ATRASO no movimento.py: a cabeça chega 3 quadros depois do quadril). O que
falta é a física: o arrasto no começo de um gesto rápido e o "passa e assenta" no fim, maiores quando o gesto é
rápido e nulos quando é lento. Por isso devolvemos só o resto da mola com o atraso de regime compensado:
    resto = x − alvo + (2ζ/w0)·velocidade_do_alvo
Em velocidade constante o resto é zero; ele aparece só quando a junta acelera ou freia.

    python3 mola_exata.py            # autoteste: mesma curva em 24, 30 e 60 q/s; a mola de Euler diverge
"""
import math


def parametros(meia_vida=0.05, excesso=0.10):
    """(w0, zeta) da mola. meia_vida: segundos para a oscilação cair pela metade. excesso: quanto a junta passa do
    ponto num degrau (0 = amortecimento crítico, sem passar)."""
    if excesso <= 1e-6:
        zeta = 1.0
    else:
        ln = math.log(excesso)
        zeta = -ln / math.sqrt(math.pi ** 2 + ln ** 2)
    w0 = math.log(2.0) / (zeta * max(meia_vida, 1e-4))
    return w0, zeta


def de_rigidez(k, c):
    """Converte a mola antiga (rigidez k, amortecimento c, massa 1) para (w0, zeta)."""
    w0 = math.sqrt(k)
    return w0, c / (2.0 * w0)


def passo(x, v, g0, g1, w0, zeta, dt):
    """Avança a mola exatamente por dt com o alvo indo em linha reta de g0 a g1. Devolve (x, v)."""
    gv = (g1 - g0) / dt
    lag = 2.0 * zeta / w0 * gv                     # atraso de regime para alvo em velocidade constante
    y0 = x - (g0 - lag)                            # desvio da solução particular
    y1 = v - gv
    a = zeta * w0
    if abs(zeta - 1.0) < 1e-6:
        e = math.exp(-w0 * dt)
        y = e * (y0 + (y1 + w0 * y0) * dt)
        yv = e * (y1 - w0 * (y1 + w0 * y0) * dt)
    elif zeta < 1.0:
        wd = w0 * math.sqrt(1.0 - zeta * zeta)
        e = math.exp(-a * dt)
        cs, sn = math.cos(wd * dt), math.sin(wd * dt)
        y = e * (y0 * cs + (y1 + a * y0) / wd * sn)
        yv = e * (y1 * cs - (a * y1 + w0 * w0 * y0) / wd * sn)
    else:
        s = math.sqrt(zeta * zeta - 1.0)
        r1, r2 = -w0 * (zeta - s), -w0 * (zeta + s)
        c1 = (y1 - r2 * y0) / (r1 - r2)
        c2 = y0 - c1
        e1, e2 = math.exp(r1 * dt), math.exp(r2 * dt)
        y = c1 * e1 + c2 * e2
        yv = c1 * r1 * e1 + c2 * r2 * e2
    return y + (g1 - lag), yv + gv


def seguir(serie, fps=24.0, meia_vida=0.05, excesso=0.10):
    """A posição da mola em cada quadro, perseguindo `serie` (o alvo, um número por quadro). Começa em repouso
    relativo: sem tranco no primeiro quadro."""
    if len(serie) < 2:
        return list(serie)
    w0, zeta = parametros(meia_vida, excesso)
    dt = 1.0 / fps
    gv0 = (serie[1] - serie[0]) / dt
    x, v = serie[0] - 2.0 * zeta / w0 * gv0, gv0
    out = [x]
    for i in range(1, len(serie)):
        x, v = passo(x, v, serie[i - 1], serie[i], w0, zeta, dt)
        out.append(x)
    return out


def acompanhamento(serie, fps=24.0, meia_vida=0.05, excesso=0.10):
    """O resto da mola com o atraso de regime compensado: arrasto quando a junta acelera, passa-e-assenta quando ela
    freia, zero em velocidade constante ou parada. Somar na série original."""
    n = len(serie)
    if n < 3:
        return [0.0] * n
    w0, zeta = parametros(meia_vida, excesso)
    x = seguir(serie, fps, meia_vida, excesso)
    k = 2.0 * zeta / w0 * fps                      # (2ζ/w0)·velocidade, com a velocidade em graus por quadro
    out = []
    for i in range(n):
        if 0 < i < n - 1:
            vel = (serie[i + 1] - serie[i - 1]) * 0.5
        elif i == 0:
            vel = serie[1] - serie[0]
        else:
            vel = serie[-1] - serie[-2]
        out.append(x[i] - serie[i] + k * vel)
    return out


def inercia(x0, v0, T):
    """Inércia quíntica (Bollo, GDC 2016): um desvio x0 com velocidade v0 que some em T sem passar do zero.
    Devolve f(t) para 0 <= t <= T (f(0)=x0, f'(0)=v0 ajustado, f(T)=f'(T)=f''(T)=0). Unidades livres (quadros)."""
    if abs(x0) < 1e-9:
        return lambda t: 0.0
    sinal = 1.0 if x0 > 0 else -1.0
    x0, v0 = abs(x0), v0 * sinal
    if v0 > 0:                                      # andando para longe do zero: zera (senão passa do ponto)
        v0 = 0.0
    if v0 < 0:
        T = min(T, -5.0 * x0 / v0)
    T = max(T, 1e-3)
    a0 = (-8.0 * v0 * T - 20.0 * x0) / (T * T)
    a0 = max(a0, 0.0)
    A = -(a0 * T * T + 6.0 * v0 * T + 12.0 * x0) / (2.0 * T ** 5)
    B = (3.0 * a0 * T * T + 16.0 * v0 * T + 30.0 * x0) / (2.0 * T ** 4)
    C = -(3.0 * a0 * T * T + 12.0 * v0 * T + 20.0 * x0) / (2.0 * T ** 3)

    def f(t):
        if t >= T:
            return 0.0
        return sinal * (((((A * t + B) * t + C) * t + a0 / 2.0) * t + v0) * t + x0)
    return f


# ---------------------------------------------------------------- autoteste
def _euler(serie, fps, k, c):
    dt = 1.0 / fps
    x, v, out = serie[0], 0.0, []
    for g in serie:
        v += ((g - x) * k - v * c) * dt
        x += v * dt
        out.append(x)
    return out


def _autoteste():
    def alvo(t):                                     # gesto rápido: 0 -> 60° em 0,25 s (quíntica) e para
        u = min(max(t / 0.25, 0.0), 1.0)
        return 60.0 * u ** 3 * (u * (6 * u - 15) + 10)
    k, c = 300.0, 16.0                               # a mola do antebraço em molas.py
    w0, zeta = de_rigidez(k, c)
    meia = math.log(2) / (zeta * w0)
    exc = math.exp(-zeta * math.pi / math.sqrt(1 - zeta * zeta))
    print(f"mola do antebraço (k={k:.0f}, c={c:.0f}): w0={w0:.1f} rad/s, zeta={zeta:.2f}, "
          f"meia-vida={meia * 1000:.0f} ms, excesso={exc * 100:.0f}%")
    tempos = [0.10, 0.20, 0.30, 0.40, 0.50]
    print("t (s)   exata24 exata30 exata60 | euler24 euler60")
    curvas = {}
    for fps in (24, 30, 60):
        n = int(0.6 * fps) + 1
        s = [alvo(i / fps) for i in range(n)]
        curvas[("e", fps)] = (fps, seguir(s, fps, meia, exc))
        curvas[("u", fps)] = (fps, _euler(s, fps, k, c))
    for t in tempos:
        lin = [curvas[("e", f)][1][round(t * f)] for f in (24, 30, 60)]
        eul = [curvas[("u", f)][1][round(t * f)] for f in (24, 60)]
        print(f"{t:.2f}   " + " ".join(f"{x:7.2f}" for x in lin) + " | " + " ".join(f"{x:7.2f}" for x in eul))
    pior_e = max(abs(curvas[("e", 24)][1][round(t * 24)] - curvas[("e", 60)][1][round(t * 60)]) for t in tempos)
    pior_u = max(abs(curvas[("u", 24)][1][round(t * 24)] - curvas[("u", 60)][1][round(t * 60)]) for t in tempos)
    print(f"maior diferença 24 x 60 q/s (o alvo amostrado em cada fps): exata {pior_e:.2f}°, Euler {pior_u:.2f}°")
    # o mesmo alvo (os quadros de 24 q/s ligados por reta) andado em 1 passo por quadro ou em 4: a exata não muda
    s24 = [alvo(i / 24) for i in range(15)]
    fino = []
    for i in range(len(s24) - 1):
        fino += [s24[i] + (s24[i + 1] - s24[i]) * j / 4 for j in range(4)]
    fino.append(s24[-1])
    e1, e4 = seguir(s24, 24, meia, exc), seguir(fino, 96, meia, exc)[::4]
    u1, u4 = _euler(s24, 24, k, c), _euler(fino, 96, k, c)[::4]
    d_e = max(abs(a - b) for a, b in zip(e1, e4))
    d_u = max(abs(a - b) for a, b in zip(u1, u4))
    print(f"mesmo alvo em 1 ou 4 passos por quadro: exata {d_e:.6f}°, Euler {d_u:.2f}°")
    f = inercia(10.0, 2.0, 6)
    print("inércia (desvio 10°, some em 6 quadros):", " ".join(f"{f(t):.2f}" for t in range(8)))
    return pior_e, pior_u


if __name__ == "__main__":
    _autoteste()

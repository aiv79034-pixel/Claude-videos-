"""Kit de ações simples (base de animação): cada ação devolve, quadro a quadro, a parte da pose que ela controla
(ângulos em pose_quadro.py), já com as regras de animação do ANIMACAO.md embutidas. As ações se somam em camadas:
o corpo (parado ou andando), os braços (gesto), a cabeça e o rosto (olhar, piscar, boca).

    linha = Linha(n_quadros)
    linha.camada(parado(n))                       # respiração e o peso que deriva
    linha.camada(passos(...), de=10)              # passo curto a partir do quadro 10
    linha.camada(gesto("aponta", "D"), de=40)
    linha.camada(olhar(-25, 0), de=30)
    pose = linha.pose(q)                          # {"juntas", "maos", "rosto": {...}, "passo": {...}}

Regras embutidas (números do ANIMACAO.md, 24 q/s):
  - passo de 12 quadros; quadril com a coxa: +22° no contato, −14° no fim do apoio; joelho 5° no contato, 15° na
    carga, 60° no balanço; pé dobra para cima no meio do apoio e empurra na saída; quadril gira ±4° e o peito o
    contrário; braço balança ao contrário da perna, 2 quadros atrasado;
  - o pé de apoio fica preso no chão (trava do pé: quem anda é a raiz, não o pé) — feito na hora de aplicar;
  - gesto: antecipação (10 a 20% ao contrário, 4 a 6 quadros), ida rápida, passa do ponto 8% e assenta em ~8 quadros;
    ombro lidera, cotovelo 1 quadro depois, mão 2 a 3 depois;
  - olhar: o olho salta em 3 quadros, a cabeça vem 3 quadros depois e o peito 2 depois da cabeça;
    piscar: 2 fechando, 1 fechado, 3 abrindo, e pisca quando o olhar muda;
  - ninguém congela: respiração de 3,6 s e o peso deriva de 1 a 2%.
"""
import math

from pose_quadro import _suave  # noqa: F401

FPS = 24.0


def _liso(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def _passa(t, excesso=0.08):
    """Vai de 0 a 1 rápido, passa do ponto `excesso` e assenta (mola amortecida)."""
    t = min(max(t, 0.0), 1.0)
    if t < 0.45:
        u = t / 0.45
        return (1 + excesso) * (1 - (1 - u) ** 3)
    u = (t - 0.45) / 0.55
    return 1 + excesso * math.cos(u * math.pi * 1.5) * math.exp(-3.0 * u)


def _curva(pontos, p):
    """Curva periódica por pontos (fase 0..1 -> valor), Catmull-Rom fechada."""
    p = p % 1.0
    n = len(pontos)
    for k in range(n):
        p0, v0 = pontos[k]
        p1, v1 = pontos[(k + 1) % n]
        if p1 <= p0:
            p1 += 1.0
        pp = p if p >= p0 else p + 1.0
        if p0 <= pp <= p1:
            t = (pp - p0) / (p1 - p0)
            va = pontos[(k - 1) % n][1]
            vb = pontos[(k + 2) % n][1]
            t2, t3 = t * t, t * t * t
            return 0.5 * ((2 * v0) + (-va + v1) * t + (2 * va - 5 * v0 + 4 * v1 - vb) * t2 +
                          (-va + 3 * v0 - 3 * v1 + vb) * t3)
    return pontos[0][1]


# curvas de um ciclo (2 passos) para a perna esquerda; a direita é a mesma meio ciclo depois
COXA = [(0.0, 22), (0.12, 18), (0.30, 4), (0.55, -14), (0.72, 4), (0.88, 20)]
JOELHO = [(0.0, 5), (0.10, 15), (0.38, 5), (0.58, 35), (0.72, 60), (0.88, 25), (0.97, 6)]
TORNOZELO = [(0.0, 4), (0.08, -8), (0.30, 6), (0.48, 10), (0.60, -18), (0.75, 2), (0.92, 6)]


class Linha:
    """Soma de camadas de ação, quadro a quadro."""

    def __init__(self, n):
        self.n = n
        self.camadas = []

    def camada(self, acao, de=0):
        self.camadas.append((de, acao))
        return self

    def pose(self, q):
        juntas, maos, rosto, passo = {}, {}, {}, None
        for de, acao in self.camadas:
            r = acao(q - de)
            if not r:
                continue
            for k, v in r.get("juntas", {}).items():
                if k in juntas:
                    juntas[k] = [a + b for a, b in zip(juntas[k], v)]
                else:
                    juntas[k] = list(v)
            for lado, m in r.get("maos", {}).items():
                maos.setdefault(lado, {}).update(m)
            rosto.update(r.get("rosto", {}))
            if r.get("passo"):
                passo = r["passo"]
        return {"juntas": juntas, "maos": maos, "rosto": rosto, "passo": passo}


# ---------------------------------------------------------------- corpo
def parado(n, semente=0.0, braco=-36, intensidade=1.0):
    """Pausa viva: respiração (3,6 s), o peso deriva, braços soltos ao lado do corpo (relativo à pose A)."""
    def f(q):
        if q < 0 or q >= n:
            return None
        t = q / FPS
        resp = math.sin(2 * math.pi * t / 3.6 + semente)
        der = math.sin(2 * math.pi * t / 7.3 + 1.3 * semente)
        i = intensidade
        return {"juntas": {
            "coluna1": [0.8 * resp * i, 0.6 * der * i, 0], "peito": [1.2 * resp * i, 0, 0],
            "pescoco": [-0.6 * resp * i, 0, 0.8 * der * i],
            "braco.E": [2 + 0.8 * resp * i, braco, 0], "braco.D": [2 + 0.8 * resp * i, braco, 0],
            "antebraco.E": [12, 0, 0], "antebraco.D": [12, 0, 0],
            "coxa.E": [0, 2 * der * i, 0], "coxa.D": [0, -2 * der * i, 0]},
            "maos": {"E": {"fecha": 0.25}, "D": {"fecha": 0.25}}}
    return f


def passos(n_passos, quadros_por_passo=12, tamanho=1.0, sai_com="E", balanco=1.0):
    """Passo curto: começa com o peso indo para o pé de apoio (4 quadros), anda n passos e assenta (8 quadros).
    `tamanho` escala a passada (0,6 = passo curto e cauteloso). A trava do pé acontece na hora de aplicar."""
    ciclo = 2 * quadros_por_passo
    q_ini, q_and = 4, n_passos * quadros_por_passo
    total = q_ini + q_and + 8
    fase0 = 0.0 if sai_com == "E" else 0.5

    def f(q):
        if q < 0 or q >= total:
            return None
        if q < q_ini:                                   # antecipação: o quadril vai para o pé de apoio
            a = _liso(q / q_ini)
            lado = 3 * a if sai_com == "E" else -3 * a
            # o pé de apoio já fica preso (senão o quadril que vai para o lado arrasta os dois pés)
            return {"juntas": {"quadril": [0, lado, 0]}, "passo": {"apoio": sai_com, "fase": 0.0}}
        if q >= q_ini + q_and:                          # assenta: a perna de trás chega e o corpo para
            u = _liso((q - q_ini - q_and) / 8)
            p = fase0 + q_and / ciclo
            k = 1 - u
        else:
            p = fase0 + (q - q_ini) / ciclo
            k = _liso((q - q_ini) / 8.0)                # o primeiro passo cresce do zero (sem pulo)
        s = tamanho * k
        pe = {}
        for perna, desloc in (("E", 0.0), ("D", 0.5)):
            pp = p + desloc
            pe[f"coxa.{perna}"] = [s * _curva(COXA, pp), 0, 0]
            pe[f"canela.{perna}"] = [5 * k + s * (_curva(JOELHO, pp) - 5), 0, 0]
            pe[f"pe.{perna}"] = [s * _curva(TORNOZELO, pp), 0, 0]
        osc = math.cos(2 * math.pi * p)                 # +1 com a perna esquerda à frente
        atraso = math.cos(2 * math.pi * (p - 2.0 / ciclo))   # braço 2 quadros atrasado
        pe["quadril"] = [0, -3 * s * math.sin(2 * math.pi * 2 * p) * 0.5, 4 * s * osc]
        if q < q_ini + 6:                               # a inclinação da antecipação sai em 6 quadros, não de uma vez
            resto = 3 * (1 - _liso((q - q_ini) / 6.0)) * (1 if sai_com == "E" else -1)
            pe["quadril"][1] += resto
        pe["peito"] = [3 * s, 0, -4 * s * osc]
        pe["cabeca"] = [-1.5 * s, 0, 0]
        pe["braco.E"] = [-14 * s * balanco * atraso, 0, 0]
        pe["braco.D"] = [14 * s * balanco * atraso, 0, 0]
        pe["antebraco.E"] = [8 * s * balanco * max(0, -atraso), 0, 0]
        pe["antebraco.D"] = [8 * s * balanco * max(0, atraso), 0, 0]
        apoio = "E" if (p % 1.0) < 0.5 else "D"
        return {"juntas": pe, "passo": {"apoio": apoio, "fase": p % 1.0}}
    f.total = total
    return f


def virar_corpo(graus, quadros=10):
    """Gira o tronco (o peito vai primeiro, o quadril 2 quadros depois); a raiz gira junto na cena."""
    def f(q):
        if q < 0:
            return None
        u = _liso(q / quadros)
        u2 = _liso((q - 2) / quadros)
        return {"juntas": {"peito": [0, 0, graus * 0.35 * u], "coluna2": [0, 0, graus * 0.25 * u],
                           "quadril": [0, 0, graus * 0.4 * u2]}}
    return f


# ---------------------------------------------------------------- braços
GESTOS = {
    # pose final de cada gesto (relativa à pose A, em cima do "parado"); mãos
    "aponta": ({"braco": [80, -20, 0], "antebraco": [10, 0, 0], "mao": [0, 0, 0]},
               {"fecha": 0.85, "polegar": 0.6}),
    "pare": ({"braco": [48, -16, 0], "antebraco": [40, 0, 25], "mao": [-60, 0, 0]},     # palma à frente do peito
             {"fecha": -0.1, "abre": 0.6, "polegar": 0.0}),
    "acena": ({"braco": [20, 60, 0], "antebraco": [95, 0, 0], "mao": [-10, 0, 0]},
              {"fecha": -0.1, "abre": 0.8, "polegar": 0.0}),
    "cintura": ({"braco": [-10, 5, 30], "antebraco": [100, 0, -30], "mao": [20, 0, 0]},
                {"fecha": 0.6, "polegar": 0.5}),
    "coca_cabeca": ({"braco": [60, 45, -20], "antebraco": [130, 0, 0], "mao": [10, 0, 0]},
                    {"fecha": 0.4, "polegar": 0.3}),
}


def gesto(nome, lado, ida=8, segura=24, volta=10, base_braco=-36):
    """Gesto de braço com antecipação, passar do ponto e assentar; o ombro lidera e a mão chega por último.
    Valores somados por cima do 'parado' (que deixa o braço baixado em `base_braco`)."""
    alvo, mao = GESTOS[nome]
    antecipa = 5
    total = antecipa + ida + segura + volta
    atrasos = {"braco": 0, "antebraco": 1, "mao": 3}
    baixa = {"braco": [2, base_braco, 0], "antebraco": [12, 0, 0], "mao": [0, 0, 0]}

    def f(q):
        if q < 0 or q >= total + 4:
            return None
        juntas = {}
        for parte, alvo_p in alvo.items():
            d = atrasos[parte]
            qq = q - d
            if qq < antecipa:                           # antecipação: 15% para o lado contrário
                w = -0.15 * _liso(qq / antecipa)
            elif qq < antecipa + ida + segura:
                w = _passa((qq - antecipa) / (ida + 8))
                if qq >= antecipa + ida + 8:            # segurando: deriva pequena (ninguém congela)
                    w = 1 + 0.02 * math.sin((qq - antecipa - ida) / 6.0)
            else:
                w = 1 - _liso((qq - antecipa - ida - segura) / volta)
            w = max(w, -0.15)
            juntas[f"{parte}.{lado}"] = [(a - b) * w for a, b in zip(alvo_p, baixa[parte])]
        u = min(max((q - antecipa) / ida, 0), 1)
        if q > antecipa + ida + segura:
            u = 1 - _liso((q - antecipa - ida - segura) / volta)
        m = {k: v * u + (0.25 if k == "fecha" else 0) * (1 - u) for k, v in mao.items()}
        return {"juntas": juntas, "maos": {lado: m}}
    f.total = total
    return f


# ---------------------------------------------------------------- cabeça e rosto
def olhar(giro, inclina=0.0, ate=None):
    """Olhar para um lado: o olho salta em 3 quadros (e pisca), a cabeça vem 3 quadros depois, o peito depois.
    `giro` + = para a esquerda do personagem (graus de cabeça); o olho anda na mesma direção."""
    def f(q):
        if q < 0:
            return None
        if ate is not None and q > ate:
            return None
        olho = _liso(q / 3)
        cab = _passa((q - 3) / 10, 0.06)
        pei = _liso((q - 5) / 12)
        piscar = 1.0 if 1 <= q <= 3 else (0.5 if q in (0, 4) else 0.0)
        return {"juntas": {"cabeca": [inclina * 0.6 * cab, 0, giro * 0.55 * cab],
                           "pescoco": [inclina * 0.4 * cab, 0, giro * 0.3 * cab],
                           "peito": [0, 0, giro * 0.15 * pei]},
                "rosto": {"olhar": (giro * 0.35 * olho, -inclina * 0.4 * olho), "piscar": piscar}}
    return f


def piscadas(n, inicio=12, media=70, semente=2):
    """Pisca de vez em quando (2 fechando, 1 fechado, 3 abrindo)."""
    import random
    rnd = random.Random(semente)
    momentos, t = [], inicio
    while t < n:
        momentos.append(t)
        t += int(media * (0.6 + 0.8 * rnd.random()))

    def f(q):
        for m in momentos:
            d = q - m
            if 0 <= d < 6:
                return {"rosto": {"piscar": (0.5, 1.0, 1.0, 0.66, 0.33, 0.0)[d]}}
        return None
    return f


def boca(abre=1.0, ate=None):
    def f(q):
        if q < 0 or (ate is not None and q > ate):
            return None
        return {"rosto": {"boca": abre * _liso(q / 3)}}
    return f

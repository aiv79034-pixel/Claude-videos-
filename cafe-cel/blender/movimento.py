"""Movimento sem bug (base de animação, jeito simples): atuação por poses-chave + camadas que entram e saem
suaves, caminhada até um ponto exato, giro no lugar com passinhos, olhar para alguém, fala, e um filtro final
(limites das juntas e velocidade máxima por junta) para nada pular de um quadro para o outro.

    import movimento as MV
    cena = MV.Cena(n=240)
    j = cena.ator(PG.Personagem(bcena, col, "jacob"), (0.0, 2.0), rumo=0)
    j.chave(0, "parado")
    j.chave(30, "apontar.D", dur=10)                 # chega na pose no quadro 30 (o ombro; a mão chega depois)
    j.chave(70, "parado", dur=14)
    j.andar_ate(80, (1.2, 2.6))                      # anda até o ponto (o número de passos sai da passada dele)
    j.virar(150, 90)                                 # gira 90° no lugar com dois passinhos
    j.olhar(20, outro, ate=120)                      # olha para o outro personagem (olho, cabeça, peito)
    j.falar(40, 36)                                  # boca abrindo e fechando por 36 quadros
    quadros = cena.preparar()                        # {nome: [quadro, ...]} pronto para gravar e renderizar

Regras (ANIMACAO.md, 24 q/s):
  - transição: quadril e pernas lideram, coluna +1 quadro, ombro +1, cotovelo +2, cabeça +3, mão +4;
    braço e cabeça passam 5% do ponto e assentam; pernas e quadril não passam (o pé não escorrega);
    braço que sobe mais de 25° antecipa 10% para baixo em 4 quadros;
  - expressão troca no meio da transição e pisca junto (o piscar esconde a troca);
  - camadas (respirar, olhar, fala) entram e saem em rampa de 6 quadros;
  - filtro: nenhuma junta passa do limite anatômico nem anda mais que VEL_MAX graus num quadro (o excesso é
    espalhado pelos quadros vizinhos, para a frente e para trás).
"""
import copy
import math
import random

import bpy
from mathutils import Quaternion, Vector

import acoes as A
import pose_quadro as PQ

FPS = 24
ATRASO = {"quadril": 0, "coxa": 0, "canela": 0, "pe": 0, "dedo_pe": 0, "coluna1": 0, "coluna2": 1, "peito": 1,
          "clavicula": 1, "braco": 1, "antebraco": 2, "pescoco": 2, "cabeca": 3, "mao": 4, "dedo": 4, "polegar": 4}
COM_MOLA = ("braco", "antebraco", "mao", "cabeca", "pescoco", "clavicula")
VEL_MAX = {"quadril": 6, "coluna1": 6, "coluna2": 6, "peito": 7, "pescoco": 10, "cabeca": 12, "clavicula": 6,
           "braco": 18, "antebraco": 22, "mao": 24, "coxa": 16, "canela": 22, "pe": 18, "dedo_pe": 10,
           "dedo": 26, "polegar": 26}
RAMPA = 6

# ---- 1.1 (regras 538-541, 546-548): transição quíntica, acompanhamento por mola exata e passe sem pulo. Ligados por padrão;
# o exemplo do vidro desliga os três para reproduzir o filme de 1.0 quadro a quadro (ANIM_NOVA=1 liga lá).
TRANSICAO = "quintica"     # "classica": smoothstep, com aceleração que salta no começo e no fim de cada transição
ACOMPANHAMENTO = True      # mola exata na cabeça, pescoço, clavícula, antebraço e mão (mola_exata.py)
SEM_PULO = True            # inércia quíntica onde sobrou um pulo de um quadro só (mola_exata.inercia)
# tipo de junta: (meia-vida em s, excesso num degrau). Mais curta = segue mais junto; mais excesso = passa mais.
# (regra 541) meia-vida de 25-35 ms: a mola de 50 ms (3,9 Hz) ficava abaixo da sacudida do riso (6 Hz, 4 quadros) e
# somava 3,9° numa sacudida de ±3°
# (regra 548) antebraço e mão mais longos (70 ms: assentam em 3-6 quadros); o riso e o aceno ficam fora pelo _vibrado
ACOMPANHA = {"cabeca": (0.045, 0.10), "pescoco": (0.04, 0.06), "clavicula": (0.05, 0.05),
             "antebraco": (0.07, 0.12), "mao": (0.07, 0.15)}
ACOMPANHA_MAX = 5.0        # graus: o acompanhamento nunca passa disso (gesto absurdo não vira chicote)
SEM_PULO_QUADROS = 6       # em quantos quadros o pulo é absorvido
SEM_PULO_ACEL = 9.0        # graus/q²: o mesmo limite da conferência (pulo_junta). Só isso: o "pico isolado acima de
                           # 4°/q²" pegava o começo de todo gesto e atrasava a cabeça (regra 546)
SEM_PULO_TRAVA = 2         # quadros: o pulo dá duas acelerações seguidas (+ e −); a segunda não dispara outra inércia
SEM_PULO_MAX = 12.0        # graus: o desvio que a inércia absorve nunca passa disso
VIBRADO_JANELA = 4         # quadros para cada lado: 2+ trocas de sentido aqui = movimento vibrado de propósito
PERNAS = ("quadril", "coxa", "canela", "pe", "dedo_pe")


def _liso(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def _liso5(t):
    """Quíntica (smootherstep): velocidade E aceleração zero nas pontas. A smoothstep (_liso) começa com aceleração
    6 e termina com -6: numa transição lenta, um tranco no primeiro e no último quadro (regra 538)."""
    t = min(max(t, 0.0), 1.0)
    return t * t * t * (t * (6 * t - 15) + 10)


QUINTICA_MIN = 14          # quadros: abaixo disso a quíntica é PIOR por quadro (regra 538)


def _curva(t, dur=None):
    """A curva da transição. (regra 538) A 24 q/s a quíntica só ganha da smoothstep em transição de 14 quadros ou
    mais: o solavanco por quadro cai 13% em 14, 29% em 20, 33% em 30. Em 3-10 quadros ela concentra o gesto no
    meio e dá 17-43% MAIS aceleração por quadro (dedos fechando em 3 quadros deram tranco de 11°/q² contra 8)."""
    if TRANSICAO == "quintica" and (dur is None or dur >= QUINTICA_MIN):
        return _liso5(t)
    return _liso(t)


def _mola(t, excesso=0.05):
    """0 -> 1 saindo devagar e chegando com pressa, passa `excesso` do ponto e assenta (sem tremer, sem largar
    de supetão: a velocidade começa em zero)."""
    t = min(max(t, 0.0), 1.0)
    if t < 0.65:
        u = t / 0.65
        return (1 + excesso) * (u * u * (3 - 2 * u))
    u = (t - 0.65) / 0.35
    return 1 + excesso * (1 - _liso(u))


def _hash_fixo(txt):
    """hash() do Python muda a cada execução (PYTHONHASHSEED): a fala e a respiração saíam diferentes entre a
    preparação e um render novo. crc32 é o mesmo sempre."""
    import zlib
    return zlib.crc32(str(txt).encode("utf-8"))


def _rampa(q, de, ate, r=RAMPA):
    """Peso de uma camada: 0 antes de `de`, sobe em r quadros, desce em r quadros até `ate`."""
    if q < de or (ate is not None and q > ate):
        return 0.0
    w = _curva((q - de) / r, r)
    if ate is not None:
        w = min(w, _curva((ate - q) / r, r))
    return w


def _tipo(nome):
    return PQ.tipo_de(nome)


def _soma(a, b, k=1.0):
    return [x + y * k for x, y in zip(a, b)]


class Atuacao:
    """O que um personagem faz no plano. Tudo em quadros do plano."""

    def __init__(self, cena, personagem, xy, rumo):
        self.cena, self.p = cena, personagem
        self.nome = personagem.nome
        self.xy0, self.rumo0 = tuple(xy), float(rumo)
        self.chaves = []          # (q, pose, dur, antecipa, mola, atraso)
        self.camadas = []         # (de, ate, fn) aditivas
        self.olhares = []         # (de, ate, alvo)
        self.caminhadas = []      # {"q", "ponto", ...}
        self.giros = []           # (q, graus, quadros)
        self.saltos = []          # (q, (dx, dy)): elipse de tempo num corte (a raiz pula nesse quadro)
        self.falas = []           # (q, dur, semente)
        self.respira = True
        self.camadas.append((0, None, A.piscadas(cena.n, inicio=10 + _hash_fixo(self.nome) % 20, media=64,
                                                  semente=_hash_fixo(self.nome) % 11)))

    # ---- o que o roteiro escreve
    def chave(self, q, pose, dur=12, antecipa=None, mola=True, atraso=True):
        """`atraso=False`: todas as juntas da transição andam juntas (sem a sobreposição ombro → cotovelo → mão).
        Use na mão que sai de perto de um objeto por um caminho justo: com o ombro na frente e o cotovelo 2 quadros
        atrás, o antebraço ainda esticado aponta para baixo e a mão afunda no meio do caminho (a cliente levantava a
        mão das moedas e ela descia 5 cm de novo no ar antes de sair do quadro, plano 7 do p1)."""
        p = self.p.resolvida(pose) if isinstance(pose, str) else copy.deepcopy(pose)
        self.chaves.append((int(q), p, int(dur), antecipa, mola, atraso))
        self.chaves.sort(key=lambda c: c[0])
        return self

    def andar_ate(self, q, ponto, ritmo=12, tamanho_max=1.1, balanco=1.0, elipse=None):
        """`balanco`: quanto os braços balançam (0,5 = pouco: saia longa, xale, mãos ocupadas).
        `elipse=(q_corte, metros)`: elipse de tempo num corte de plano. A caminhada é planejada até `metros` antes
        do ponto e, no quadro `q_corte` (o primeiro do plano seguinte), a raiz pula esses metros para a frente: o
        plano seguinte já começa perto da chegada (caminhada longa num quadro vertical não cabe em plano nenhum).
        A conferência não conta o pulo nesse quadro (é corte)."""
        self.caminhadas.append({"q": int(q), "ponto": tuple(ponto), "ritmo": int(ritmo), "tam_max": tamanho_max,
                                "balanco": balanco, "elipse": elipse})
        return self

    def virar(self, q, graus, quadros=14):
        self.giros.append((int(q), float(graus), int(quadros)))
        return self

    def olhar(self, q, alvo, ate=None, cruza=8, peito=1.0, tronco=False):
        """`alvo`: ponto (x, y, z), outra Atuacao (olha para a cabeça dela) ou função q -> ponto. `cruza`: quantos
        quadros a cabeça leva para chegar (e o olhar anterior para sair); 8 é virada rápida, 14 é levantar a cabeça
        devagar. `peito`: quanto o peito acompanha o giro (0 = nada: com as mãos chapadas num tampo, o giro do peito
        fazia as palmas escorregarem, regra 370). `tronco=True`: desconta a inclinação do tronco (coluna + peito) na
        cabeça — sem isso, com o tronco a 25° a cabeça para ~25° abaixo do alvo e a pupila volta ao centro como se
        tivesse chegado (regra 368)."""
        self.olhares.append((int(q), None if ate is None else int(ate), alvo, int(cruza), float(peito), bool(tronco)))
        return self

    def falar(self, q, dur, semente=None):
        sem = semente if semente is not None else len(self.falas) + 3 + (_hash_fixo(self.nome) % 7)
        self.falas.append((int(q), int(dur), sem))
        self.camadas.append((int(q), int(q) + int(dur), falar(int(dur), sem)))
        return self

    def camada(self, q, fn, ate=None):
        self.camadas.append((int(q), None if ate is None else int(ate), fn))
        return self

    def sem_vida(self, de, ate, rampa=6):
        """Tira a respiração e a camada de vida (tronco que troca o peso, braço que balança) de [de, ate), com rampa
        de `rampa` quadros: com as mãos chapadas num tampo, elas mexiam os braços e as palmas escorregavam 1,6-2,6 cm
        (s20, regra 370). A cabeça continua viva (olhares, aceno, rosto)."""
        self.sem_vida_trechos = getattr(self, "sem_vida_trechos", []) + [(int(de), int(ate), int(rampa))]
        return self

    def _peso_vida(self, q):
        w = 1.0
        for de, ate, r in getattr(self, "sem_vida_trechos", []):
            if de - r <= q <= ate + r:
                dentro = min(1.0, max(0.0, (q - (de - r)) / max(r, 1)), max(0.0, ((ate + r) - q) / max(r, 1)))
                w = min(w, 1.0 - _liso(dentro))
        return w

    def sem_piscar(self, de, ate):
        """Tira a piscada automática de [de, ate): olho fechado no auge de um gesto lê como careta (a cliente piscava
        no quadro 331 do p1, com a trouxa erguida). A camada 0 é sempre a das piscadas (posta no __init__)."""
        d0, a0, fn = self.camadas[0]
        self.camadas[0] = (d0, a0, lambda qq, fn=fn, d0=d0: None if de <= qq + d0 < ate else fn(qq))
        return self

    # ---- base: as poses-chave com sobreposição, antecipação e mola
    def base(self, q):
        if not self.chaves:
            return {"juntas": {}, "maos": {}, "rosto": {}}
        q0, p0 = self.chaves[0][0], self.chaves[0][1]
        juntas = {k: list(v) for k, v in PQ.expandir_maos(p0).items()}
        rosto = dict(p0.get("rosto", {}))
        contato = list(p0.get("contato", []))
        anterior = p0
        for (qk, pk, dur, antecipa, mola, com_atraso) in self.chaves[1:]:
            ja, jb = PQ.expandir_maos(anterior), PQ.expandir_maos(pk)
            ini = qk - dur
            for nome in set(ja) | set(jb):
                a = ja.get(nome, [0, 0, 0])
                b = jb.get(nome, [0, 0, 0])
                d = [y - x for x, y in zip(a, b)]
                if max(abs(x) for x in d) < 1e-6:
                    continue
                t = _tipo(nome)
                atraso = ATRASO.get(t, 2) if com_atraso else 0
                u = (q - ini - atraso) / max(dur, 1)
                if mola and t in COM_MOLA:
                    # (regra 548) a chave com mola continua com a _mola de 1.0 (chega em 65% e passa 5%); a mola
                    # exata soma por cima, proporcional à pressa. Trocar a _mola por uma curva que só chega deixou o
                    # braço parando seco (o revisor mediu mão 0,75° -> 0,06° de passa-do-ponto) e, chegando em 100%,
                    # atrasou o braço do martelo 30° e o pôs dentro do corpo
                    w = _mola(u)
                elif t in PERNAS:
                    # (regra 538) pernas e quadril ficam na smoothstep: a trava do pé foi afinada nela; com a
                    # quíntica, o pé de apoio escorregou 3 quadros no erguer do acidente
                    w = _liso(u)
                else:
                    w = _curva(u, dur)
                sobe = (t == "braco") and (d[0] > 25 or d[1] > 25)
                desl = q - ini - atraso
                if TRANSICAO == "quintica":
                    # (regra 539) a antecipação desce e volta ANTES do gesto: um sino de 6 quadros que termina, com
                    # velocidade zero, no quadro em que o gesto começa (a volta sobe em 3 quadros). A de 1.0 voltava
                    # a zero num quadro só; um sino dentro do gesto afundava o braço no meio dele (o Henri apontando
                    # no T13 desceu 3,4° a mais e voltou mais seco)
                    if (antecipa if antecipa is not None else sobe) and -6 <= desl < 0:
                        w = -0.10 * math.sin(math.pi * (desl + 6) / 6) ** 2
                elif (antecipa if antecipa is not None else sobe) and -4 <= desl < 0:
                    w = -0.10 * _liso((desl + 4) / 4)
                if w == 0.0:
                    continue
                juntas[nome] = _soma(juntas.get(nome, [0, 0, 0]), d, w)
                lado_j = nome[-1] if nome[-2:] in (".E", ".D") else None
                if t == "braco" and max(abs(x) for x in d) > 20 and 0 < u < 1 and lado_j not in pk.get("contato", []):
                    # arco: o meio do caminho passa por fora do corpo (sem atravessar a barriga/o quadril)
                    arco = math.sin(math.pi * min(max(u, 0.0), 1.0))
                    juntas[nome] = _soma(juntas[nome], [8.0, 14.0, 0.0], arco)
            if q >= ini + dur * 0.5:
                if pk.get("rosto") is not None:
                    rosto = dict(pk.get("rosto", {}))
                elif "boca" in rosto or "olhar" in rosto:
                    # pose sem rosto: a sobrancelha continua (expressão dura até mudar), a boca fecha (boca aberta
                    # parada fora da fala parecia travada: o Jacob ficou 40 quadros de boca aberta) e o desvio de
                    # olho da pose anterior sai (o "pensar" deixava os olhos 26° para o lado depois de soltar o
                    # queixo: o olhar seguinte somava em cima e ele olhava para fora do alvo)
                    rosto = {k: v for k, v in rosto.items() if k not in ("boca", "olhar")}
            if q >= ini + dur * 0.5:
                contato = list(pk.get("contato", []))
            anterior = pk
        return {"juntas": juntas, "maos": {}, "rosto": rosto, "contato": contato}

    def piscadas_de_troca(self):
        """Pisca quando a expressão troca (no meio de cada transição com rosto diferente)."""
        out = []
        ant = self.chaves[0][1].get("rosto", {}) if self.chaves else {}
        for (qk, pk, dur, *_) in self.chaves[1:]:
            r = pk.get("rosto", {})
            if r.get("sobrancelha", 0) != ant.get("sobrancelha", 0) or r.get("boca", 0) != ant.get("boca", 0):
                out.append(int(qk - dur * 0.5) - 1)
            ant = r
        return out

    # ---- camadas automáticas
    def aditivo(self, q):
        juntas, rosto, passo = {}, {}, None
        wv = self._peso_vida(q)                          # (regra 370) 0 nos trechos de `sem_vida`
        if self.respira and wv > 0:
            t = q / FPS
            sem = (_hash_fixo(self.nome) % 100) / 17.0
            resp = math.sin(2 * math.pi * t / 3.6 + sem)
            der = math.sin(2 * math.pi * t / 7.3 + 1.3 * sem)
            for k, v in {"coluna1": [0.7 * resp, 0.5 * der, 0], "peito": [1.0 * resp, 0, 0],
                         "pescoco": [-0.5 * resp, 0, 0.6 * der], "braco.E": [0.7 * resp, 0, 0],
                         "braco.D": [0.7 * resp, 0, 0]}.items():
                juntas[k] = _soma(juntas.get(k, [0, 0, 0]), v, wv)
        if getattr(self, "vida", True) and wv > 0:
            # camada de vida (refino v2: "gente parada como manequim"): a respiração sobe o ombro, o tronco troca o
            # peso devagar (de lado, sem mexer o quadril: o pé não escorrega), a cabeça nunca congela e o braço
            # balança pouco. Senos lentos com fase própria por personagem.
            t = q / FPS
            sem = (_hash_fixo(self.nome + "vida") % 100) / 13.0
            resp = math.sin(2 * math.pi * t / 3.6 + (_hash_fixo(self.nome) % 100) / 17.0)
            peso = math.sin(2 * math.pi * t / 4.7 + sem) + 0.35 * math.sin(2 * math.pi * t / 2.3 + 2 * sem)
            cab_x = math.sin(2 * math.pi * t / 3.1 + 1.3 * sem) + 0.5 * math.sin(2 * math.pi * t / 1.7 + sem)
            cab_z = math.sin(2 * math.pi * t / 4.1 + 2.1 * sem) + 0.4 * math.sin(2 * math.pi * t / 2.2 + 0.7 * sem)
            braco = math.sin(2 * math.pi * t / 5.3 + 0.9 * sem)
            for k, v in {"peito": [0.8 * resp, 0, 0], "clavicula.E": [0, 1.3 * resp, 0],
                         "clavicula.D": [0, 1.3 * resp, 0],
                         "coluna1": [0, 1.2 * peso, 0.5 * peso], "coluna2": [0, 0.8 * peso, 0],
                         "pescoco": [0, -0.9 * peso, 0], "cabeca": [0.9 * cab_x, 0, 1.4 * cab_z],
                         "braco.E": [0.9 * braco, 0.5 * braco, 0], "braco.D": [-0.8 * braco, 0.5 * braco, 0],
                         "antebraco.E": [1.2 * braco, 0, 0], "antebraco.D": [-1.0 * braco, 0, 0]}.items():
                juntas[k] = _soma(juntas.get(k, [0, 0, 0]), v, wv)
        for (de, ate, fn) in self.camadas:
            w = _rampa(q, de, ate)
            # (v9e, regra 335) o rosto vale de `de` a `ate` inclusive: com a rampa (peso 0 nas pontas) duas expressões
            # encadeadas deixavam um quadro sem rosto (a sobrancelha voltava à do desenho por 1 quadro no s20)
            no_trecho = q >= de and (ate is None or q <= ate)
            if w <= 0 and not no_trecho:
                continue
            r = fn(q - de) or {}
            if w > 0:
                for k, v in r.get("juntas", {}).items():
                    juntas[k] = _soma(juntas.get(k, [0, 0, 0]), v, w)
            if no_trecho:
                rosto.update(r.get("rosto", {}))
        return {"juntas": juntas, "rosto": rosto, "passo": passo}


class Cena:
    """Junta os personagens e prepara o plano quadro a quadro, em passadas:
    1) poses + caminhada com a trava do pé (a raiz anda) e giros; 2) olhares (dependem de onde cada um está);
    3) filtro de limites e velocidade; 4) aplica, confere pela câmera (se houver) e refina colisão."""

    def __init__(self, n, fps=FPS):
        self.n, self.fps = n, fps
        self.atores = []

    def ator(self, personagem, xy, rumo=0.0):
        a = Atuacao(self, personagem, xy, rumo)
        self.atores.append(a)
        personagem.colocar(xy, rumo)
        return a

    # ---- caminhada: quantos passos e de que tamanho para chegar no ponto
    def _passada(self, a, ritmo):
        """Mede (uma vez por personagem) quanto a raiz anda em n passos de tamanho 1, com a trava do pé."""
        chave = (a.nome, ritmo)
        if not hasattr(self, "_cache_passada"):
            self._cache_passada = {}
        if chave in self._cache_passada:
            return self._cache_passada[chave]
        ator = a.p.ator
        loc0, rot0 = ator.arm.location.copy(), ator.arm.rotation_quaternion.copy()
        medidas = {}
        for n_passos in (2, 4, 6):
            acao = A.passos(n_passos, quadros_por_passo=ritmo, tamanho=1.0)
            ator.arm.location, ator.arm.rotation_quaternion = loc0.copy(), rot0.copy()
            ator.plantado = None
            base = a.base(0)
            ini = ator.arm.location.copy()
            for q in range(acao.total):
                r = acao(q) or {}
                j = {k: list(v) for k, v in base["juntas"].items()}
                for k, v in r.get("juntas", {}).items():
                    j[k] = _soma(j.get(k, [0, 0, 0]), v)
                ator.aplicar({"juntas": j, "maos": base.get("maos", {})})
                ator.travar_pe(r.get("passo"))
            medidas[n_passos] = (ator.arm.location - ini).length
        ator.arm.location, ator.arm.rotation_quaternion = loc0, rot0
        ator.plantado = None
        self._cache_passada[chave] = medidas
        return medidas

    def _plano_caminhada(self, a, cam, xy_ini):
        dist = (Vector(cam["ponto"]) - Vector(xy_ini)).length
        med = self._passada(a, cam["ritmo"])
        # distância por passo depois do primeiro (o primeiro é menor): reta pelos pontos medidos
        por_passo = (med[6] - med[2]) / 4.0
        fixo = med[2] - 2 * por_passo
        melhor = None
        for n_passos in range(1, 14):
            d1 = fixo + n_passos * por_passo
            if d1 <= 1e-3:
                continue
            tam = dist / d1
            if 0.55 <= tam <= cam["tam_max"]:
                custo = abs(tam - 0.95)
                if melhor is None or custo < melhor[0]:
                    melhor = (custo, n_passos, tam)
        if melhor is None:
            n_passos = max(1, round((dist - fixo) / por_passo))
            tam = dist / max(fixo + n_passos * por_passo, 1e-3)
        else:
            _, n_passos, tam = melhor
        acao = A.passos(n_passos, quadros_por_passo=cam["ritmo"], tamanho=tam, balanco=cam.get("balanco", 1.0))
        acao.folga = self._folga_braco(a, acao)
        return acao, n_passos, tam, dist

    def _folga_braco(self, a, acao):
        """Quanto abrir cada braço durante a caminhada para o balanço não entrar no corpo (saia, barriga):
        testa 8 fases do ciclo com a pose de base e abre 4° por volta até sair."""
        import poses_prontas as PP
        conf = PP._conferencia(a.p.ator.arm, a.p.malha)
        ator = a.p.ator
        loc, rot = ator.arm.location.copy(), ator.arm.rotation_quaternion.copy()
        base = a.base(0)
        folga = {"E": 0.0, "D": 0.0}
        fases = [acao.total * k // 9 for k in range(1, 9)]
        for _ in range(10):
            ruins = set()
            for q in fases:
                r = acao(q) or {}
                j = {k: list(v) for k, v in base["juntas"].items()}
                for k, v in r.get("juntas", {}).items():
                    j[k] = _soma(j.get(k, [0, 0, 0]), v)
                for lado in ("E", "D"):
                    b = j.get(f"braco.{lado}", [0, 0, 0])
                    j[f"braco.{lado}"] = [b[0], b[1] + folga[lado], b[2]]
                ator.aplicar({"juntas": j})
                ruins |= PP.proprio_visivel(ator.arm, a.p.malha, j, 0.025)
            if not ruins:
                break
            for lado in ruins:
                folga[lado] = min(10.0, folga[lado] + 4.0)        # no máximo 10°: mais que isso vira braço duro em A
            if all(folga[l] >= 10.0 for l in ruins):
                break
        ator.arm.location, ator.arm.rotation_quaternion = loc, rot
        if any(folga.values()):
            print(f"[movimento] {a.nome}: braços abrem {folga} durante a caminhada (o balanço não entra no corpo)")
        return folga

    # ---- passadas
    def preparar(self, camera=None, conferir=True, refinar=True, avisar=print):
        import refinador
        n = self.n
        frames = {a.nome: [] for a in self.atores}
        planos = {}
        # 1) corpo + caminhada + giros (a raiz sai da trava do pé)
        for a in self.atores:
            ator = a.p.ator
            ator.plantado = None
            rumo = math.radians(a.rumo0)
            a.p.colocar(a.xy0, a.rumo0)
            eventos = []
            xy = Vector(a.xy0)
            a.saltos = []
            for cam in sorted(a.caminhadas, key=lambda c: c["q"]):
                direcao = Vector(cam["ponto"]) - xy
                cam_p = cam
                if cam.get("elipse") and direcao.length > 1e-4:
                    q_corte, metros = cam["elipse"]
                    u = direcao.normalized()
                    cam_p = dict(cam, ponto=tuple(Vector(cam["ponto"]) - u * metros))
                    a.saltos.append((int(q_corte), (u.x * metros, u.y * metros)))
                acao, n_passos, tam, dist = self._plano_caminhada(a, cam_p, xy)
                # rumo (giro em Z) que põe a frente do personagem (-Y local) na direção da caminhada
                rumo_alvo = math.atan2(direcao.x, -direcao.y) if direcao.length > 1e-4 else None
                eventos.append(("anda", cam["q"], acao, rumo_alvo, cam))
                avisar(f"[movimento] {a.nome}: anda {dist:.2f} m em {n_passos} passos de {tam:.2f} "
                       f"(quadros {cam['q']}-{cam['q'] + acao.total})" +
                       (f", elipse de {cam['elipse'][1]:.2f} m no corte do q{cam['elipse'][0]}" if cam_p is not cam
                        else ""))
                xy = Vector(cam["ponto"])
            saltos = dict(a.saltos)
            fins = [(ev[1], ev[1] + ev[2].total) for ev in eventos if ev[0] == "anda"]
            for (qg, graus, quadros) in a.giros:
                for (i0, i1) in fins:
                    if i0 <= qg < i1:
                        avisar(f"[movimento] {a.nome}: giro no quadro {qg} caía no meio da caminhada -> vai para {i1}")
                        qg = i1
                eventos.append(("gira", qg, graus, quadros))
            yaw = rumo
            yaw_alvo = rumo
            yaw_ini_giro = None
            pisc = set(a.piscadas_de_troca())
            planos[a.nome] = eventos
            for q in range(n):
                p = a.base(q)
                ad = a.aditivo(q)
                j = {k: list(v) for k, v in p["juntas"].items()}
                for k, v in ad["juntas"].items():
                    j[k] = _soma(j.get(k, [0, 0, 0]), v)
                passo = None
                # caminhadas
                for ev in eventos:
                    if ev[0] == "anda":
                        _, qa, acao, rumo_alvo, cam = ev
                        if qa <= q < qa + acao.total:
                            r = acao(q - qa) or {}
                            for k, v in r.get("juntas", {}).items():
                                j[k] = _soma(j.get(k, [0, 0, 0]), v)
                            passo = r.get("passo")
                            ativo = min(_liso((q - qa) / 6), _liso((qa + acao.total - q) / 6))
                            for lado, fo in getattr(acao, "folga", {}).items():
                                if fo:
                                    j[f"braco.{lado}"] = _soma(j.get(f"braco.{lado}", [0, 0, 0]), [0, fo, 0], ativo)
                            if rumo_alvo is not None:
                                # vira para o rumo da caminhada nos primeiros 2 passos (no máx. 7° por quadro)
                                yaw_alvo = rumo_alvo
                    elif ev[0] == "gira":
                        _, qg, graus, quadros = ev
                        acao = A.passos(2, quadros_por_passo=max(6, quadros // 2), tamanho=0.10)
                        # a janela cobre os passinhos inteiros (eram quadros+8 = 24 e os passinhos 28: no fim da
                        # janela as juntas e a altura da raiz zeravam de uma vez, dois trancos) e as juntas saem
                        # em rampa nos últimos 6 quadros
                        fim = qg + max(quadros + 8, acao.total)
                        if qg <= q < fim:
                            u = _liso((q - qg) / quadros)
                            if yaw_ini_giro is None or q == qg:
                                yaw_ini_giro = yaw if q == qg else yaw_ini_giro
                            yaw_alvo = yaw_ini_giro + math.radians(graus) * u
                            r = acao(q - qg) or {}
                            ativo = _liso((fim - q) / 6)
                            for k, v in r.get("juntas", {}).items():
                                j[k] = _soma(j.get(k, [0, 0, 0]), v, ativo)
                            passo = r.get("passo") or passo
                dif = (yaw_alvo - yaw + math.pi) % (2 * math.pi) - math.pi
                yaw += max(-math.radians(7), min(math.radians(7), dif))
                rosto = dict(p.get("rosto", {}))
                rosto.update(ad.get("rosto", {}))
                if any(0 <= q - b < 4 for b in pisc):
                    rosto["piscar"] = (0.6, 1.0, 1.0, 0.4)[min(3, min(q - b for b in pisc if 0 <= q - b < 4))]
                ator.arm.rotation_mode = "QUATERNION"
                ator.arm.rotation_quaternion = Quaternion((0, 0, 1), yaw)
                if q in saltos:                              # elipse: a raiz pula no corte e o pé replanta lá
                    ator.arm.location.x += saltos[q][0]
                    ator.arm.location.y += saltos[q][1]
                    ator.plantado = None
                ator.aplicar({"juntas": j, "maos": p.get("maos", {})})
                ator.travar_pe(passo)
                ator.aterrar()
                frames[a.nome].append({"q": q, "juntas": j, "maos": p.get("maos", {}), "rosto": rosto,
                                       "raiz": list(ator.arm.location), "rumo": list(ator.arm.rotation_quaternion),
                                       "passo": passo, "contato": p.get("contato", [])})
        # 1b) (desligado) alisar a raiz da caminhada tirava a parada de um quadro em cada contato, mas fazia o pé de
        # apoio escorregar 2-4 cm — pé escorregando é pior. Fica para quando a curva do passo for refeita.
        for a in (self.atores if getattr(self, "alisar_raiz", False) else []):
            fr = frames[a.nome]
            andando = [f.get("passo") is not None for f in fr]
            if not any(andando):
                continue
            import numpy as np
            xy = np.array([f["raiz"][:2] for f in fr], float)
            r = 4
            k = np.exp(-0.5 * (np.arange(-r, r + 1) / 1.2) ** 2)
            k /= k.sum()
            pad = np.pad(xy, ((r, r), (0, 0)), mode="edge")
            lis = np.stack([np.convolve(pad[:, i], k, mode="valid") for i in range(2)], 1)
            for i, f in enumerate(fr):
                if andando[i]:
                    f["raiz"] = [float(lis[i, 0]), float(lis[i, 1]), f["raiz"][2]]
        # 2) olhares (onde cada um está em cada quadro)
        for a in self.atores:
            if not a.olhares:
                continue
            # o olhar é somado à pose: um olhar sem fim e o seguinte se somavam (o Jacob olhava a lona E a frente e
            # ficava de cabeça baixa). Olhar sem `ate` termina quando o próximo começa, cruzando em 8 quadros.
            padrao = (None, None, None, 8, 1.0, False)
            ordem = sorted((tuple(o) + padrao[len(o):] for o in a.olhares), key=lambda o: o[0])
            olhares = []
            for i, (de, ate, alvo, cr, peito, tronco) in enumerate(ordem):
                sai = 8
                if ate is None and i + 1 < len(ordem):
                    sai = ordem[i + 1][3]                         # sai no ritmo em que o próximo entra
                    ate = ordem[i + 1][0] + sai
                olhares.append((de, ate, alvo, cr, sai, peito, tronco))

            def rampa2(q, de, ate, r_in, r_out):
                if q < de or (ate is not None and q > ate):
                    return 0.0
                w = _liso((q - de) / max(r_in, 1))
                if ate is not None:
                    w = min(w, _liso((ate - q) / max(r_out, 1)))
                return w
            for q in range(n):
                f = frames[a.nome][q]
                for (de, ate, alvo, cr, sai, peito, tronco) in olhares:
                    w = rampa2(q, de, ate, cr, sai)
                    w_olho = rampa2(q + 2, de, ate, max(4, cr // 2), max(4, sai // 2))   # o olho vai na frente
                    w_peito = rampa2(q - 4, de, ate, cr + 2, sai + 2) * peito          # o peito vem depois
                    if max(w, w_olho, w_peito) <= 0:
                        continue
                    ponto = self._ponto_alvo(alvo, q, frames)
                    if ponto is None:
                        continue
                    self._olhar_quadro(a, f, ponto, w, w_olho, w_peito, tronco=tronco)
        # 3) filtro: limites e velocidade máxima por junta; o passe sem pulo; e só então o acompanhamento (a mola
        # em cima de um pulo toca o pulo como sino: no acidente a cabeça somava 10° depois do q159)
        for a in self.atores:
            self._filtrar(frames[a.nome])
            if SEM_PULO:
                self._sem_pulo(a, frames[a.nome])
            if ACOMPANHAMENTO:
                self._acompanhamento(a, frames[a.nome])
                self._filtrar(frames[a.nome])
            self._suavizar_rosto(frames[a.nome])
        if conferir:
            frames = self.refinar(frames, None, refinar=refinar, avisar=avisar)
        return frames

    def refinar(self, frames, cams, refinar=True, avisar=print):
        """4) aplica, confere PELA CÂMERA do plano (o que não aparece não conta) e refina o que aparece:
        colisão entre eles e com o próprio corpo. A correção de um quadro vale para os vizinhos (sem pulo), passa
        de novo pelo filtro e uma conferência final vai para a revisão (self.relatorio)."""
        import refinador
        n = self.n

        def camera(q):
            if not cams or not cams[q]:
                return None
            return Vector(cams[q]["pos"])
        conferir = True
        relat = []
        deltas = []                                  # (ator, q, junta, delta) das correções do refinador
        for q in range(n):
            self._por_quadro(frames, q)
            if not conferir:
                continue
            antes = {a.nome: {k: list(v) for k, v in frames[a.nome][q]["juntas"].items()} for a in self.atores}
            cam_loc = camera(q)
            itens_total = []
            for a in self.atores:
                outros = [b.p.malha for b in self.atores if b is not a]
                rel = a.p.ator.conf.quadro(outros=outros, camera=cam_loc, passo=4, tolerar={"Head": 0.06},
                                           pose={"juntas": frames[a.nome][q]["juntas"]})
                cont = set(frames[a.nome][q].get("contato", []))
                # braço com a mão em algo (cintura, queixo, objeto): o refinador não mexe nele
                itens = [i for i in rel["itens"] if i["tipo"] != "contato" and not
                         (i.get("osso", "")[:4] in ("Left", "Righ") and ("E" if i["osso"].startswith("Left") else "D") in cont
                          and any(k in i.get("osso", "") for k in ("Arm", "Hand")))]
                rel = dict(rel, itens=itens)
                if itens and refinar:
                    ch = {"juntas": frames[a.nome][q]["juntas"], "maos": frames[a.nome][q]["maos"]}
                    F = Vector((0, -1, 0))
                    L = Vector((0, 0, 1)).cross(F)
                    feitos = refinador.corrigir(rel["itens"], ch, a.p.ator, F, L, fixo=False)
                    # braço que entrava em alguém: o refinador pede a mão num ponto fora; resolve em ângulos
                    for lado, al in (ch.pop("alcance", None) or {}).items():
                        if al.get("ponto") is None:
                            continue
                        alvo = Vector(al["ponto"]) + Vector(al.get("desvio", (0, 0, 0)))
                        angs, _ = PQ.alcancar(a.p.ator.arm, lado, alvo, pose=ch, iteracoes=300,
                                              evitar=[b.p.ator.bvh() for b in self.atores if b is not a],
                                              raio=al.get("raio", 0.075))
                        ch["juntas"].update(angs)
                    if feitos:
                        frames[a.nome][q]["refino"] = ch.get("refino", [])
                        loc = a.p.ator.arm.location.copy()
                        a.p.ator.aplicar(ch)
                        a.p.ator.arm.location = loc
                        bpy.context.view_layer.update()
                        rel = a.p.ator.conf.quadro(outros=outros, camera=cam_loc, passo=4, tolerar={"Head": 0.06})
                itens_total += [dict(i, ator=a.nome) for i in rel["itens"] if i["tipo"] != "contato"]
            relat.append({"q": q, "itens": itens_total})
            for a in self.atores:
                j = frames[a.nome][q]["juntas"]
                for k, v in j.items():
                    v0 = antes[a.nome].get(k, [0, 0, 0])
                    d = [x - y for x, y in zip(v, v0)]
                    if max(abs(x) for x in d) > 0.5:
                        deltas.append((a.nome, q, k, d))
        if deltas:
            # a correção de um quadro vale para os vizinhos (rampa de 8 quadros): sem pulo de um quadro só
            aplicado = {}
            for (nome, q, k, d) in deltas:
                for dq in range(-8, 9):
                    qq = q + dq
                    if not (0 <= qq < n):
                        continue
                    w = 1 - abs(dq) / 9
                    if TRANSICAO == "quintica":
                        # (regra 540) sino liso no lugar do triângulo: o triângulo tem bico no quadro corrigido e
                        # nas duas pontas (três trancos por correção). Smoothstep: em 9 quadros ela é mais lisa
                        # por quadro que a quíntica (regra 538)
                        w = _liso(w)
                    d = [max(-8.0, min(8.0, x)) for x in d]          # correção de colisão pequena (sem braço voando)
                    chave = (nome, qq, k)
                    cur = aplicado.get(chave, [0, 0, 0])
                    novo = [c if abs(c) >= abs(x * w) else x * w for c, x in zip(cur, d)]
                    aplicado[chave] = novo
            diretos = {(x[0], x[1], x[2]): x[3] for x in deltas}
            for (nome, qq, k), d in aplicado.items():
                v = frames[nome][qq]["juntas"].get(k, [0, 0, 0])
                ja = diretos.get((nome, qq, k))
                base = [a - b for a, b in zip(v, ja)] if ja else v
                frames[nome][qq]["juntas"][k] = [a + b for a, b in zip(base, d)]
            for a in self.atores:
                self._filtrar(frames[a.nome])
                if SEM_PULO:
                    self._sem_pulo(a, frames[a.nome])
            avisar(f"[movimento] {len(deltas)} correções do refinador espalhadas nos quadros vizinhos")
            # conferência final (o que vai para a revisão)
            relat = []
            for q in range(n):
                self._por_quadro(frames, q)
                itens_total = []
                for a in self.atores:
                    outros = [b.p.malha for b in self.atores if b is not a]
                    rel = a.p.ator.conf.quadro(outros=outros, camera=camera(q), passo=4, tolerar={"Head": 0.06})
                    itens_total += [dict(i, ator=a.nome) for i in rel["itens"] if i["tipo"] != "contato"]
                relat.append({"q": q, "itens": itens_total})
        self.relatorio = relat
        return frames

    def _ponto_alvo(self, alvo, q, frames):
        if isinstance(alvo, Atuacao):
            self._por_quadro(frames, q, so=[alvo])
            return alvo.p.ator.ponto("Head", 0.10)
        if callable(alvo):
            return Vector(alvo(q))
        return Vector(alvo)

    def _olhar_quadro(self, a, f, ponto, w, w_olho=None, w_peito=None, tronco=False):
        """Vira pescoço, cabeça e um pouco o peito para o ponto; o resto vai para as pupilas. `tronco`: a inclinação
        pedida à cabeça desconta a do tronco (coluna1 + coluna2 + peito), que já leva a cabeça para baixo."""
        ator = a.p.ator
        self._por_quadro({a.nome: [f]}, 0, so=[a], lista=True)
        cab = ator.ponto("Head", 0.08)
        d = Vector(ponto) - cab
        inv = Quaternion(f["rumo"]).to_matrix().inverted()
        dl = inv @ d
        frente = -dl.y if abs(dl.y) > 1e-6 else 1e-6
        giro = math.degrees(math.atan2(dl.x, frente))
        incl = math.degrees(math.atan2(dl.z, math.hypot(dl.x, frente)))
        giro = max(-100.0, min(100.0, giro))
        j = f["juntas"]
        incl_cab = incl
        if tronco:                                       # (regra 368) a cabeça está em cima de um tronco inclinado
            incl_cab = incl + sum(j.get(c, [0, 0, 0])[0] for c in ("coluna1", "coluna2", "peito"))
        partes = {"peito": (0.15, 0.0), "pescoco": (0.35, 0.4), "cabeca": (0.45, 0.6)}
        w_olho = w if w_olho is None else w_olho
        w_peito = w if w_peito is None else w_peito
        usado = 0.0
        for nome, (kg, kf) in partes.items():
            ww = w_peito if nome == "peito" else w
            v = j.get(nome, [0, 0, 0])
            lim = PQ.LIMITES[PQ.tipo_de(nome)]
            g = max(lim[2][0], min(lim[2][1], v[2] + giro * kg * ww)) - v[2]
            fl = max(lim[0][0], min(lim[0][1], v[0] - incl_cab * kf * ww)) - v[0]
            j[nome] = [v[0] + fl, v[1], v[2] + g]
            usado += g
        resto = giro * w_olho - usado
        r = f.setdefault("rosto", {})
        ox, oy = r.get("olhar", (0, 0)) if isinstance(r.get("olhar"), (list, tuple)) else (0, 0)
        # olhar_x positivo = pupila para a esquerda do personagem (medido); olhar_y positivo = para baixo
        r["olhar"] = (max(-24, min(24, ox + resto * 0.8)), max(-14, min(14, oy - incl * 0.3 * w)))

    # ---- 1.1: onde a mola e o passe sem pulo podem mexer
    def _mascara_mola(self, a, fr, rampa=5, cabeca_livre=False):
        """Peso 0..1 por quadro para "E" (braço esquerdo), "D" (braço direito) e "meio" (cabeça e pescoço).
        Zero (com rampa de `rampa` quadros) onde o gesto tem de ser exato: nas transições de chave com mola=False
        (contato, pressa) e 8 quadros depois delas; no braço que está em contato (`contato`); no braço em `sem_vida`
        (mãos chapadas num tampo). Ali a mão está num ponto medido: passar do ponto é entrar no objeto.
        `cabeca_livre`: a janela mola=False não trava a cabeça (o passe sem pulo: a cabeça nunca encosta em nada, e o
        pulo do q159 do acidente era o olhar trocando de alvo dentro de uma janela de pega)."""
        n = len(fr)
        zero = {k: [False] * n for k in ("E", "D", "meio")}
        for (qk, pk, dur, antecipa, mola, com_atraso) in a.chaves[1:]:
            if not mola:
                for q in range(max(0, qk - dur - 4), min(n, qk + 8)):
                    for k in (("E", "D") if cabeca_livre else zero):
                        zero[k][q] = True
        for q in range(n):
            if a._peso_vida(q) < 0.999:
                zero["E"][q] = zero["D"][q] = True
            for lado in fr[q].get("contato") or []:
                if lado in zero:
                    zero[lado][q] = True
        peso = {}
        for k, z in zero.items():
            dist = [rampa] * n
            ult = None
            for q in range(n):
                if z[q]:
                    ult = q
                if ult is not None:
                    dist[q] = min(dist[q], q - ult)
            ult = None
            for q in range(n - 1, -1, -1):
                if z[q]:
                    ult = q
                if ult is not None:
                    dist[q] = min(dist[q], ult - q)
            peso[k] = [_liso5(min(d, rampa) / rampa) for d in dist]
        return peso

    @staticmethod
    def _vibrado(s, janela=None, ampl=0.3):
        """Peso 0..1 por quadro: 0 onde a série troca de sentido 2+ vezes em ±`janela` quadros (riso sacudindo,
        aceno, fala, tremor de propósito). Ali a mola e o passe sem pulo não mexem: a sacudida do riso do T11 (4
        quadros por ida e volta) virou um borrão de 8° quando a mola e a inércia trataram cada pico como pulo."""
        janela = janela or VIBRADO_JANELA
        n = len(s)
        v = [0.0] + [s[i] - s[i - 1] for i in range(1, n)]
        troca = [0] * n
        for i in range(2, n):
            # as DUAS velocidades com força: o pulo (desce, sobe 11°, para) tem uma troca só; o riso vai e volta
            # ±3° a cada 2 quadros (com max(), o pulo do q159 do acidente contava duas trocas e ficava sem passe)
            if v[i] * v[i - 1] < 0 and min(abs(v[i]), abs(v[i - 1])) > ampl:
                troca[i] = 1
        zero = []
        for q in range(n):
            a, b = max(0, q - janela), min(n, q + janela + 1)
            zero.append(sum(troca[a:b]) >= 2)
        peso = [1.0] * n
        r = 3
        for q in range(n):
            if zero[q]:
                for k in range(max(0, q - r), min(n, q + r + 1)):
                    peso[k] = min(peso[k], _liso(abs(k - q) / r))
        return peso

    def _acompanhamento(self, a, fr):
        """(regra 541) Arrasto e passa-e-assenta físicos: cada eixo das juntas de ACOMPANHA segue a própria curva com
        a mola exata; soma-se só o resto (zero em velocidade constante). Gesto rápido passa mais; gesto lento quase
        nada. Fora de contato (máscara) e fora do movimento vibrado de propósito (_vibrado). Roda DEPOIS do passe
        sem pulo: em cima de um pulo, a mola toca o pulo como sino."""
        import mola_exata as ME
        n = len(fr)
        if n < 3:
            return
        mascara = self._mascara_mola(a, fr)
        nomes = sorted(set().union(*[set(f["juntas"]) for f in fr]))
        maior = 0.0
        for nome in nomes:
            t = _tipo(nome)
            if t not in ACOMPANHA:
                continue
            meia, exc = ACOMPANHA[t]
            lado = nome[-1] if nome[-2:] in (".E", ".D") else None
            w = mascara[lado or "meio"]
            serie = [list(f["juntas"].get(nome, [0, 0, 0])) for f in fr]
            for e in range(3):
                s = [v[e] for v in serie]
                vib = self._vibrado(s)
                resto = ME.acompanhamento(s, self.fps, meia, exc)
                for i in range(n):
                    r = max(-ACOMPANHA_MAX, min(ACOMPANHA_MAX, resto[i])) * w[i] * vib[i]
                    if abs(r) > 1e-3:
                        fr[i]["juntas"].setdefault(nome, [0.0, 0.0, 0.0])[e] += r
                        maior = max(maior, abs(r))
        a.acompanhamento_max = round(maior, 2)

    def _sem_pulo(self, a, fr):
        """(regra 541) Onde a série de uma junta dá um pulo de um quadro só (aceleração da PRÓPRIA série acima do
        limite da conferência, fora de movimento vibrado), a junta continua no ritmo que vinha e o desvio (até
        SEM_PULO_MAX) some em SEM_PULO_QUADROS quadros com a inércia quíntica, sem passar do ponto. A aceleração
        seguinte do mesmo pulo (SEM_PULO_TRAVA) não dispara outra. A detecção olha a série original, nunca a saída: olhando a
        saída, cada quadro disparava de novo, a velocidade antiga seguia para sempre e a cabeça do acidente chegou a
        −1.500° no fim da cena (regra 541). Pernas e quadril ficam de fora (a trava do pé manda); braço em contato e
        transições mola=False também (máscara), e o quadro de elipse (`saltos`)."""
        import mola_exata as ME
        n = len(fr)
        if n < 4:
            return
        mascara = self._mascara_mola(a, fr, cabeca_livre=True)
        saltos = {qs for qs, _ in getattr(a, "saltos", [])}
        nomes = sorted(set().union(*[set(f["juntas"]) for f in fr]))
        feitos = []
        for nome in nomes:
            t = _tipo(nome)
            if t in PERNAS:
                continue
            lado = nome[-1] if nome[-2:] in (".E", ".D") else None
            w = mascara[lado or "meio"]
            serie = [list(f["juntas"].get(nome, [0, 0, 0])) for f in fr]
            mudou = False
            for e in range(3):
                s = [v[e] for v in serie]
                ac = [0.0] + [s[i + 1] - 2 * s[i] + s[i - 1] for i in range(1, n - 1)] + [0.0]
                vib = self._vibrado(s)
                o = list(s)
                off, t0 = None, -10 ** 6
                for q in range(2, n - 1):
                    ativo = off is not None and q - t0 < SEM_PULO_TRAVA
                    a1 = ac[q - 1]                                   # aceleração da série original em q-1
                    livre = (w[q] >= 0.999 and w[q - 1] >= 0.999 and q not in saltos and q - 1 not in saltos
                             and vib[q - 1] >= 0.999)
                    if livre and not ativo and abs(a1) > SEM_PULO_ACEL:
                        d1 = o[q - 1] - o[q - 2]
                        x0 = max(-SEM_PULO_MAX, min(SEM_PULO_MAX, (o[q - 1] + d1) - s[q]))
                        off = ME.inercia(x0, d1 - (s[q + 1] - s[q]), SEM_PULO_QUADROS)
                        t0 = q
                        feitos.append((q - 1, nome, "xyz"[e], round(a1, 1)))
                    o[q] = s[q] + (off(q - t0) if off is not None else 0.0)
                o[n - 1] = s[n - 1] + (off(n - 1 - t0) if off is not None else 0.0)
                if any(abs(x - y) > 1e-4 for x, y in zip(o, s)):
                    mudou = True
                    for i in range(n):
                        serie[i][e] = o[i]
            if mudou:
                for f, v in zip(fr, serie):
                    f["juntas"][nome] = [round(x, 2) for x in v]
        a.sem_pulo_feitos = feitos
        if feitos:
            print(f"[movimento] {a.nome}: sem pulo em {len(feitos)} lugar(es): "
                  + ", ".join(f"q{q} {j}.{x} {v:+}" for q, j, x, v in feitos[:8]))

    def _filtrar(self, quadros):
        nomes = set()
        for f in quadros:
            nomes |= set(f["juntas"])
        for nome in nomes:
            t = _tipo(nome)
            lim = PQ.LIMITES.get(t)
            vmax = VEL_MAX.get(t, 14)
            serie = [list(f["juntas"].get(nome, [0, 0, 0])) for f in quadros]
            if lim:
                serie = [[min(max(x, lo), hi) for x, (lo, hi) in zip(v, lim)] for v in serie]
            for eixo in range(3):
                s = [v[eixo] for v in serie]
                for _ in range(3):                     # para a frente e para trás: espalha o excesso
                    for i in range(1, len(s)):
                        d = s[i] - s[i - 1]
                        if abs(d) > vmax:
                            s[i] = s[i - 1] + math.copysign(vmax, d)
                    for i in range(len(s) - 2, -1, -1):
                        d = s[i] - s[i + 1]
                        if abs(d) > vmax:
                            s[i] = s[i + 1] + math.copysign(vmax, d)
                for i, v in enumerate(serie):
                    v[eixo] = s[i]
            for f, v in zip(quadros, serie):
                if nome in f["juntas"] or any(abs(x) > 1e-6 for x in v):
                    f["juntas"][nome] = [round(x, 2) for x in v]

    def _suavizar_rosto(self, quadros):
        """O olhar das pupilas não salta mais que 6 px por quadro (fora do salto de olho de 3 quadros)."""
        ant = None
        for f in quadros:
            r = f.setdefault("rosto", {})
            o = tuple(r.get("olhar", (0, 0))) if isinstance(r.get("olhar"), (list, tuple)) else (0.0, 0.0)
            if ant is not None:
                o = tuple(a + max(-6, min(6, b - a)) for a, b in zip(ant, o))
            r["olhar"] = o
            ant = o

    def _por_quadro(self, frames, q, so=None, lista=False):
        for a in (so or self.atores):
            f = frames[a.nome][q] if not lista else frames[a.nome][0]
            ator = a.p.ator
            ator.arm.rotation_mode = "QUATERNION"
            ator.arm.rotation_quaternion = Quaternion(f["rumo"])
            ator.aplicar({"juntas": f["juntas"], "maos": f.get("maos", {})})
            ator.arm.location = Vector(f["raiz"])
            ator.rosto(f.get("rosto", {}))
        bpy.context.view_layer.update()

    def aplicar(self, frames, q):
        self._por_quadro(frames, q)


def falar(dur, semente=3, silabas_por_seg=5.0):
    """Camada de fala: a boca alterna A, O e fechada no ritmo de sílabas (2-3 quadros aberta, 1-2 fechada);
    os últimos 3 quadros fecham."""
    rnd = random.Random(semente)
    seq = []
    q = 0
    while q < dur - 3:
        aberta = rnd.choice((2, 3, 3))
        fechada = rnd.choice((1, 1, 2))
        forma = rnd.choice(("a", "a", "o"))
        seq += [forma] * aberta + [0] * fechada
        q += aberta + fechada
    seq = seq[:max(0, dur - 3)] + [0] * 3

    # a cabeça marca as sílabas abertas (aceno curto de 2,5°): a fala lê mesmo com a boca debaixo do bigode
    acentos = [i for i in range(1, len(seq)) if seq[i] and not seq[i - 1]][::2]

    def f(qq):
        if qq < 0 or qq >= len(seq):
            return None
        aceno = sum(2.5 * math.exp(-(qq - a0) / 3.0) for a0 in acentos if 0 <= qq - a0 < 9)
        return {"rosto": {"boca": seq[qq]}, "juntas": {"cabeca": [aceno, 0.0, 0.0]}}
    return f


def rumo_para(de, para):
    """Rumo em graus (o que Personagem.colocar e Atuacao.virar usam) para olhar de `de` para `para` (x, y)."""
    return math.degrees(math.atan2(para[0] - de[0], -(para[1] - de[1])))

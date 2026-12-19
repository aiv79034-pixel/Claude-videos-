"""Câmera do plano sem bug (base de animação, vertical 9:16): cada tomada diz QUEM, de QUE TAMANHO, de que LADO e
que MOVIMENTO; o enquadramento sai quadro a quadro, depois é alisado (a câmera não treme e abre ANTES de alguém
sair do quadro), e o plano inteiro é conferido nas regras de corte.

    import camera_plano as CP
    plano = CP.Plano(cena_mv, quadros, eixo=(jacob, cliente), lado=+1, limites=((-3.0, 3.0), (-3.5, 9.5), (0.3, 2.6)))
    plano.tomada(0, 60, "dois", [jacob, cliente], tamanho="geral", angulo=-20, movimento="aproxima")
    plano.tomada(60, 110, "sobre_ombro", [cliente, jacob], tamanho="medio")   # por cima do ombro da cliente
    plano.tomada(110, 150, "unico", [jacob], tamanho="close", angulo=-30, movimento="parado")
    cams = plano.resolver()          # [{"q", "pos", "olha", "lente", "tomada"}, ...]; plano.avisos: o que não deu

Tipos: "unico" (um personagem; ângulo em volta dele a partir de onde ele olha), "dois" (os dois no quadro, a câmera
do lado do eixo), "sobre_ombro" (atrás do ombro do primeiro, olhando o segundo).
Tamanhos (fração da altura do personagem que cabe na altura do quadro): geral 1.35, americano 0.72, medio 0.50,
close 0.26.  Movimentos: parado, aproxima, afasta, contorna, desliza, sobe, segue.

Regras que o resolver aplica e confere:
  - tudo que tem de aparecer (cabeças, e as mãos quando `maos=True`) fica na área segura (8% dos lados, 6% em cima e
    embaixo), com folga de cabeça e espaço para o lado em que o personagem olha;
  - o enquadramento é alisado: máximo móvel de 10 quadros + média gaussiana (σ = 5) — abre antes, sem tremer;
  - eixo de 180°: a câmera fica sempre do mesmo lado da linha entre os dois (aviso se uma tomada cruza);
  - corte: tomadas seguidas têm de mudar de tamanho ou girar 30° ou mais em volta do assunto (senão é "pulo");
    tomada com menos de 36 quadros (1,5 s) gera aviso;
  - oclusão: se o corpo de outro personagem fica entre a câmera e os olhos do assunto, a câmera sobe ou contorna
    até liberar;
  - colisão: a câmera fica dentro da sala (limites) e a 35 cm de qualquer personagem;
  - velocidade: a mira não gira mais que 4°/quadro e a câmera não anda mais que 9 cm/quadro dentro da tomada.
"""
import math

import numpy as np
from mathutils import Vector

Z = Vector((0, 0, 1))
TAMANHOS = {"geral": 1.35, "americano": 0.72, "medio": 0.50, "close": 0.26}
ORDEM = ["geral", "americano", "medio", "close"]
SENSOR_V = 36.0
ASPECTO = 9 / 16                          # largura / altura do quadro


def projetar(pos, olha, lente, p):
    """Ponto `p` -> (x, y, profundidade) no quadro: x, y de 0 a 1 (y para cima). Câmera com o 'cima' no Z."""
    f = (olha - pos).normalized()
    r = f.cross(Z)
    if r.length < 1e-6:
        r = Vector((1, 0, 0))
    r.normalize()
    u = r.cross(f)
    d = p - pos
    z = d.dot(f)
    if z <= 1e-4:
        return (0.5, 0.5, -1.0)
    meia_v = (SENSOR_V / 2) / lente
    meia_h = meia_v * ASPECTO
    x = 0.5 + d.dot(r) / z / (2 * meia_h)
    y = 0.5 + d.dot(u) / z / (2 * meia_v)
    return (x, y, z)


def _gauss(serie, sigma):
    if sigma <= 0 or len(serie) < 3:
        return list(serie)
    r = int(3 * sigma)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    a = np.array(serie, float)
    pad = np.pad(a, ((r, r),) + ((0, 0),) * (a.ndim - 1), mode="edge")
    if a.ndim == 1:
        return list(np.convolve(pad, k, mode="valid"))
    return [list(v) for v in np.stack([np.convolve(pad[:, i], k, mode="valid") for i in range(a.shape[1])], 1)]


def _max_movel(serie, r):
    a = np.array(serie, float)
    return [float(a[max(0, i - r):i + r + 1].max()) for i in range(len(a))]


class Tomada:
    def __init__(self, ini, fim, tipo, quem, tamanho="medio", angulo=None, altura=0.0, movimento="parado",
                 lente=None, maos=False, intensidade=1.0, nome=None):
        self.ini, self.fim, self.tipo, self.quem = int(ini), int(fim), tipo, list(quem)
        self.angulo_auto = angulo is None and tipo == "dois"
        self.tamanho, self.angulo, self.altura = tamanho, float(angulo or 0.0), float(altura)
        self.movimento, self.maos, self.k = movimento, maos, intensidade
        self.lente = lente or {"geral": 30.0, "americano": 38.0, "medio": 45.0, "close": 60.0}[tamanho]
        self.nome = nome or f"{tipo}:{tamanho}:{ini}"
        self.notas = []


class Plano:
    def __init__(self, cena_mv, quadros, eixo=None, lado=1, limites=None, margem=(0.08, 0.06)):
        self.mv, self.quadros = cena_mv, quadros
        self.eixo, self.lado = eixo, lado
        self.limites = limites
        self.margem = margem
        self.tomadas = []
        self.avisos = []
        self._pontos = None

    def tomada(self, *a, **k):
        t = Tomada(*a, **k)
        self.tomadas.append(t)
        return t

    # ---- pontos de cada personagem em cada quadro (uma passada pelos quadros)
    def pontos(self):
        if self._pontos is not None:
            return self._pontos
        pts = []
        for q in range(self.mv.n):
            self.mv.aplicar(self.quadros, q)
            d = {}
            for a in self.mv.atores:
                at = a.p.ator
                cab = at.ponto("Head")
                topo = at.ponto("head_end") if "head_end" in at.arm.pose.bones else cab + Z * 0.2
                fr = at.arm.matrix_world.to_3x3().normalized() @ Vector((0, -1, 0))
                fr.z = 0
                d[a.nome] = {"cabeca": cab + (topo - cab) * 0.35, "topo": topo, "peito": at.ponto("Spine01"),
                             "quadril": at.ponto("Hips"), "pe": (at.ponto_do_pe("E") + at.ponto_do_pe("D")) / 2,
                             "mao.E": at.ponto("LeftHand"), "mao.D": at.ponto("RightHand"),
                             "frente": fr.normalized() if fr.length > 1e-6 else Vector((0, -1, 0)),
                             "ossos": [(at.ponto(b), at.ponto(c)) for b, c in
                                       (("Hips", "Spine01"), ("Spine01", "neck"), ("neck", "Head"),
                                        ("LeftArm", "LeftForeArm"), ("RightArm", "RightForeArm"),
                                        ("LeftForeArm", "LeftHand"), ("RightForeArm", "RightHand"),
                                        ("LeftUpLeg", "LeftLeg"), ("RightUpLeg", "RightLeg"))],
                             "cotovelo.E": at.ponto("LeftForeArm"), "cotovelo.D": at.ponto("RightForeArm"),
                             "ponta.E": at.ponto("LeftHand") + (at.ponto("LeftHand") - at.ponto("LeftForeArm")).normalized() * 0.16,
                             "ponta.D": at.ponto("RightHand") + (at.ponto("RightHand") - at.ponto("RightForeArm")).normalized() * 0.16,
                             "altura": (topo.z - at.ponto_do_pe("E").z)}
            pts.append(d)
        self._pontos = pts
        return pts

    def _normal_eixo(self, P, a_nome, b_nome):
        """Lado da câmera: a normal da linha do eixo do PLANO (a mesma em todas as tomadas, qualquer que seja a
        ordem dos personagens na tomada)."""
        if self.eixo:
            e0, e1 = (a.nome for a in self.eixo)
        else:
            e0, e1 = a_nome, b_nome
        ex = P[e1]["peito"] - P[e0]["peito"]
        ex.z = 0
        ex = ex.normalized() if ex.length > 1e-4 else Vector((1, 0, 0))
        return Z.cross(ex) * self.lado

    # ---- uma tomada: câmera base de cada quadro
    def _base(self, t, q, pts):
        P = pts[q]
        quem = [a.nome for a in t.quem]
        s = P[quem[0]]
        alt = max(s["altura"], 0.5)
        u = min(max((q - t.ini) / max(t.fim - t.ini - 1, 1), 0.0), 1.0)
        u = u * u * (3 - 2 * u)
        h = TAMANHOS[t.tamanho] * alt
        dist = h / (2 * math.tan(math.atan((SENSOR_V / 2) / t.lente)))
        if t.tipo == "dois":
            b = P[quem[1]]
            alvo = (s["peito"] + b["peito"]) / 2
            if t.tamanho in ("medio", "close"):
                alvo = (s["cabeca"] + b["cabeca"]) / 2
            eixo = b["peito"] - s["peito"]
            eixo.z = 0
            sep = eixo.length
            eixo = eixo.normalized() if sep > 1e-4 else Vector((1, 0, 0))
            normal = self._normal_eixo(P, quem[0], quem[1])
            if t.angulo_auto:
                # no vertical, dois lado a lado ficam pequenos: a câmera vai para perto da linha entre eles (os dois
                # em profundidade), do lado do primeiro (ele fica mais perto da câmera)
                ang = math.radians(-50.0)
            else:
                ang = math.radians(t.angulo)
            direcao = normal * math.cos(ang) + eixo * math.sin(ang)
            dist = max(dist, sep * (0.9 if not t.angulo_auto else 0.55))
        elif t.tipo == "sobre_ombro":
            b = P[quem[1]]
            alvo = b["cabeca"] if t.tamanho in ("medio", "close") else b["peito"]
            eixo = b["peito"] - s["peito"]
            eixo.z = 0
            eixo = eixo.normalized() if eixo.length > 1e-4 else Vector((0, 1, 0))
            normal = self._normal_eixo(P, quem[0], quem[1])
            # atrás do ombro do primeiro, na altura da orelha dele, um pouco para o lado da câmera: o ombro e a
            # nuca dele ficam na borda do quadro, o rosto do outro no meio
            # fora da linha das cabeças (senão a cabeça do primeiro tampa o rosto do outro): 40 cm para o lado da
            # câmera e 1,2 m atrás do primeiro, na altura da orelha dele
            ombro = s["cabeca"] - Z * 0.05 + normal * 0.40 - eixo * 1.20
            direcao = (ombro - alvo)
            direcao.z = 0
            dist = max(direcao.length, dist)
            direcao = direcao.normalized()
            t._ombro_z = ombro.z
        else:
            alvo = s["cabeca"] if t.tamanho in ("medio", "close") else (s["peito"] if t.tamanho == "americano" else
                                                                         (s["quadril"] + s["cabeca"]) / 2)
            if t.tamanho == "medio":
                alvo = alvo - Z * (0.15 * TAMANHOS["medio"] * alt)       # olhos no terço de cima
            fr = s["frente"]
            ang = math.radians(t.angulo)
            lat = Z.cross(fr)
            direcao = fr * math.cos(ang) + lat * math.sin(ang)
            if self.eixo and self.eixo[0] is not None:
                e0, e1 = (a.nome for a in self.eixo)
                ex = P[e1]["peito"] - P[e0]["peito"]
                ex.z = 0
                if ex.length > 1e-4:
                    lado_cam = Z.cross(ex.normalized()).dot(direcao)
                    if lado_cam * self.lado < -0.05:          # cruzaria o eixo: espelha pela linha do eixo
                        nrm = Z.cross(ex.normalized())
                        direcao = direcao - 2 * nrm * direcao.dot(nrm)
                        if q == t.ini:
                            t.notas.append("ângulo espelhado para não cruzar o eixo")
        k = t.k
        alt_cam = t.altura
        lateral = 0.0
        if t.movimento == "aproxima":
            dist *= 1.0 - 0.16 * k * u
        elif t.movimento == "afasta":
            dist *= 0.86 + 0.16 * k * u
        elif t.movimento == "contorna":
            a2 = math.radians(14 * k) * (u - 0.5)
            direcao = Vector((direcao.x * math.cos(a2) - direcao.y * math.sin(a2),
                              direcao.x * math.sin(a2) + direcao.y * math.cos(a2), 0))
        elif t.movimento == "desliza":
            lateral = 0.30 * k * (u - 0.5)
        elif t.movimento == "sobe":
            alt_cam += 0.28 * k * (u - 0.3)
        direcao.z = 0
        direcao.normalize()
        if t.tipo == "sobre_ombro" and t.tamanho == "medio":
            alvo = alvo - Z * (0.12 * h)
        if t.tipo == "sobre_ombro" and getattr(t, "_ombro_z", None) is not None:
            alt_cam += (t._ombro_z - alvo.z)                          # câmera na altura da orelha do primeiro
            alt_cam += getattr(t, "_extra_alt", 0.0)
        return alvo, direcao, dist, alt_cam, lateral, h

    def _quadro(self, t, alvo, direcao, dist, alt_cam, lateral, m, desl):
        # o ajuste de enquadramento anda a câmera no plano do chão, mas no vertical quase só inclina (a câmera não
        # desce para pegar as mãos: ficava abaixo do ombro de quem está em primeiro plano)
        desl_cam = Vector((desl.x, desl.y, desl.z * 0.25))
        pos = alvo + direcao * dist * m + Z * alt_cam + direcao.cross(Z) * lateral + desl_cam
        olha = alvo + desl
        return pos, olha

    def _bases(self, t, pts, sigma=8.0):
        """A base (alvo, direção, distância...) de cada quadro da tomada, alisada no tempo: o peito de quem anda
        balança a cada passo e a câmera não pode balançar junto."""
        n = self.mv.n
        qs = list(range(t.ini, min(t.fim, n)))
        if t.tipo == "sobre_ombro" and not hasattr(t, "_extra_alt"):
            # cotovelo aberto (mão na cintura) do primeiro, do lado da câmera, vira um volume grande embaixo, no
            # meio do quadro: a câmera sobe 25 cm na tomada inteira (o cotovelo desce no quadro; 12 cm não bastou
            # com a lente 70: a manga ainda cobria um terço de baixo)
            q0, q1 = t.quem[0].nome, t.quem[1].nome
            fora = 0.0
            for q in qs:
                P = pts[q]
                nrm = self._normal_eixo(P, q0, q1)
                for k in ("cotovelo.E", "cotovelo.D"):
                    v = P[q0][k] - P[q0]["peito"]
                    v.z = 0
                    fora = max(fora, v.dot(nrm))
            t._extra_alt = 0.25 if fora > 0.25 else 0.0
            if t._extra_alt:
                t.notas.append(f"cotovelo do primeiro aberto para a câmera ({fora * 100:.0f} cm): câmera +25 cm")
        bs = [self._base(t, q, pts) for q in qs]
        alvos = _gauss([list(b[0]) for b in bs], sigma)
        dirs = _gauss([list(b[1]) for b in bs], sigma)
        dists = _gauss([b[2] for b in bs], sigma)
        out = {}
        for i, q in enumerate(qs):
            d = Vector(dirs[i])
            d.z = 0
            d = d.normalized() if d.length > 1e-6 else bs[i][1]
            out[q] = (Vector(alvos[i]), d, float(dists[i])) + tuple(bs[i][3:])
        return out

    def resolver(self):
        pts = self.pontos()
        n = self.mv.n
        cams = [None] * n
        mx, my = self.margem
        for t in self.tomadas:
            ms, ds = [], []
            bases = self._bases(t, pts)
            for q in range(t.ini, min(t.fim, n)):
                alvo, direcao, dist, alt_cam, lateral, h = bases[q]
                P = pts[q]
                req = []
                for a in t.quem:
                    s = P[a.nome]
                    req += [s["topo"], s["cabeca"]]
                    if t.tamanho in ("geral", "americano") or t.maos:
                        req += [s["mao.E"], s["mao.D"], s["ponta.E"], s["ponta.D"]]
                    if t.maos:                          # cotovelo aberto (mãos na cintura) não encosta na borda
                        req += [s["cotovelo.E"], s["cotovelo.D"]]
                    if t.tamanho == "geral":
                        req.append(s["pe"])
                if t.tipo == "sobre_ombro":
                    b2 = P[t.quem[1].nome]
                    req = [b2["topo"], b2["cabeca"]] + ([b2["mao.E"], b2["mao.D"], b2["ponta.E"], b2["ponta.D"]]
                                                        if t.maos else [])
                m, desl = 1.0, Vector()
                # espaço para onde o assunto olha: a mira vai um pouco para o lado do olhar (ele fica do outro)
                if t.tipo == "unico" and t.tamanho in ("americano", "medio", "close"):
                    f_cam = (alvo - (alvo + direcao * dist)).normalized()
                    dir_tela = f_cam.cross(Z).normalized()
                    lat = P[t.quem[0].nome]["frente"].dot(dir_tela)
                    desl = dir_tela * lat * 0.10 * h
                for _ in range(30):
                    pos, olha = self._quadro(t, alvo, direcao, dist, alt_cam, lateral, m, desl)
                    fora, puxa = 0, Vector()
                    for p in req:
                        x, y, z = projetar(pos, olha, t.lente, p)
                        if z <= 0 or not (mx < x < 1 - mx and my < y < 1 - my - 0.02):
                            fora += 1
                            puxa += (p - olha) * 0.18
                    if not fora:
                        break
                    desl += puxa / fora
                    desl.z = max(-0.6, min(0.6, desl.z))
                    m *= 1.05
                ms.append(m)
                ds.append(list(desl))
            # alisamento: abre antes de precisar e não treme
            ms = _gauss(_max_movel(ms, 10), 5)
            ds = _gauss(ds, 6)
            for i, q in enumerate(range(t.ini, min(t.fim, n))):
                alvo, direcao, dist, alt_cam, lateral, h = bases[q]
                pos, olha = self._quadro(t, alvo, direcao, dist, alt_cam, lateral, ms[i], Vector(ds[i]))
                cams[q] = {"q": q, "pos": pos, "olha": olha, "lente": t.lente, "tomada": t.nome}
            if max(ms) > 1.6:
                t.notas.append(f"enquadramento abriu até {int((max(ms) - 1) * 100)}% para caber tudo")
        self._ocluir_e_colidir(cams, pts)
        self._alisar_caminho(cams)
        self._limitar_velocidade(cams)
        self._conferir(cams, pts)
        return [dict(c, pos=list(c["pos"]), olha=list(c["olha"])) for c in cams]

    # ---- oclusão e colisão
    def _ocluido(self, pos, alvo, P, assunto):
        for nome, s in P.items():
            if nome == assunto:
                continue
            for (a, b) in s["ossos"]:
                r = 0.16 if (a - b).length > 0.15 else 0.11
                if _dist_segmentos(pos, alvo, a, b) < r:
                    return True
        return False

    def _ocluir_e_colidir(self, cams, pts):
        for t in self.tomadas:
            assunto = t.quem[1].nome if t.tipo == "sobre_ombro" else t.quem[0].nome
            subir, lado_s = [], []
            for q in range(t.ini, min(t.fim, len(cams))):
                c = cams[q]
                P = pts[q]
                olhos = P[assunto]["cabeca"]
                s, l = 0.0, 0.0
                if t.tipo == "sobre_ombro":
                    # por cima do ombro: o primeiro pode aparecer, mas não na frente do rosto de quem fala ->
                    # a câmera vai mais para o lado (até 60 cm)
                    nrm = self._normal_eixo(P, t.quem[0].nome, t.quem[1].nome)
                    while l < 0.60 and self._ocluido(c["pos"] + nrm * l, olhos, P, assunto):
                        l += 0.05
                    lado_s.append(list(nrm * l))
                else:
                    while s < 0.45 and self._ocluido(c["pos"] + Z * s, olhos, P, assunto):
                        s += 0.05
                    lado_s.append([0.0, 0.0, 0.0])
                subir.append(s)
            subir = _gauss(_max_movel(subir, 8), 4)
            lado_s = _gauss(lado_s, 6)
            if max(subir, default=0) > 0.01:
                t.notas.append(f"câmera subiu até {max(subir) * 100:.0f} cm para o outro não tampar o rosto")
            mx_l = max((Vector(v).length for v in lado_s), default=0)
            if mx_l > 0.01:
                t.notas.append(f"câmera foi {mx_l * 100:.0f} cm para o lado para o primeiro não tampar o rosto")
            for i, q in enumerate(range(t.ini, min(t.fim, len(cams)))):
                cams[q]["pos"] = cams[q]["pos"] + Z * subir[i] + Vector(lado_s[i])
        for c in cams:
            p = c["pos"]
            if self.limites:
                (x0, x1), (y0, y1), (z0, z1) = self.limites
                p = Vector((min(max(p.x, x0), x1), min(max(p.y, y0), y1), min(max(p.z, z0), z1)))
            P = pts[c["q"]]
            for s in P.values():
                for (a, b) in s["ossos"][:3]:
                    d, perto = _dist_ponto_segmento(p, a, b)
                    if d < 0.35:
                        empurra = (p - perto)
                        empurra.z = 0
                        if empurra.length > 1e-6:
                            p = p + empurra.normalized() * (0.35 - d)
            c["pos"] = p

    def _alisar_caminho(self, cams, sigma=3.0):
        """Último alisamento do caminho da câmera dentro de cada tomada (posição e mira): tira a gagueira de
        velocidade que os ajustes de enquadramento/oclusão deixam (±30% de um quadro para o outro)."""
        for t in self.tomadas:
            idx = [q for q in range(t.ini, min(t.fim, len(cams)))]
            if len(idx) < 5:
                continue
            ps = _gauss([list(cams[q]["pos"]) for q in idx], sigma)
            os_ = _gauss([list(cams[q]["olha"]) for q in idx], sigma)
            for q, p, o in zip(idx, ps, os_):
                cams[q]["pos"], cams[q]["olha"] = Vector(p), Vector(o)

    def _limitar_velocidade(self, cams, ang_max=4.0, vel_max=0.09, acel_max=0.012, acel_ang=0.35):
        for t in self.tomadas:
            idx = [q for q in range(t.ini, min(t.fim, len(cams)))]
            # aceleração: a velocidade de um quadro para o outro muda pouco (sem arrancada nem tranco)
            for i in range(2, len(idx)):
                a, b, c = cams[idx[i - 2]], cams[idx[i - 1]], cams[idx[i]]
                v0 = b["pos"] - a["pos"]
                v1 = c["pos"] - b["pos"]
                dv = v1 - v0
                if dv.length > acel_max:
                    c["pos"] = b["pos"] + v0 + dv.normalized() * acel_max
                f0 = (b["olha"] - b["pos"]).normalized() - (a["olha"] - a["pos"]).normalized()
                f1 = (c["olha"] - c["pos"]).normalized() - (b["olha"] - b["pos"]).normalized()
                df = f1 - f0
                lim = math.radians(acel_ang)
                if df.length > lim:
                    nova = ((b["olha"] - b["pos"]).normalized() + f0 + df.normalized() * lim).normalized()
                    c["olha"] = c["pos"] + nova * (c["olha"] - c["pos"]).length
            for i in range(1, len(idx)):
                a, b = cams[idx[i - 1]], cams[idx[i]]
                d = b["pos"] - a["pos"]
                if d.length > vel_max:
                    b["pos"] = a["pos"] + d.normalized() * vel_max
                fa = (a["olha"] - a["pos"]).normalized()
                fb = (b["olha"] - b["pos"]).normalized()
                ang = math.degrees(fa.angle(fb)) if fa.length and fb.length else 0
                if ang > ang_max:
                    k = ang_max / ang
                    nova = (fa * (1 - k) + fb * k).normalized()
                    dist = (b["olha"] - b["pos"]).length
                    b["olha"] = b["pos"] + nova * dist

    # ---- regras do plano inteiro
    def _conferir(self, cams, pts):
        mx, my = self.margem
        ant = None
        for t in self.tomadas:
            dur = t.fim - t.ini
            if dur < 36:
                self.avisos.append(f"tomada {t.nome}: só {dur} quadros (menos de 1,5 s)")
            fora = []
            for q in range(t.ini, min(t.fim, len(cams))):
                c = cams[q]
                P = pts[q]
                quem = [t.quem[1]] if t.tipo == "sobre_ombro" else t.quem
                for a in quem:
                    for parte in ("topo", "cabeca"):
                        x, y, z = projetar(c["pos"], c["olha"], c["lente"], P[a.nome][parte])
                        if z <= 0 or not (0.02 < x < 0.98 and 0.01 < y < 0.99):
                            fora.append((q, a.nome, parte))
            if fora:
                qs = sorted({f[0] for f in fora})
                self.avisos.append(f"tomada {t.nome}: cabeça sai do quadro em {len(qs)} quadros "
                                   f"({qs[0]}-{qs[-1]})")
            if t.tipo == "unico":
                # plano de um só: mão/cabeça do outro entrando pela borda (pisca na tela e parece defeito)
                intrusos = []
                for q in range(t.ini, min(t.fim, len(cams))):
                    for nome, s_ in pts[q].items():
                        if nome == t.quem[0].nome:
                            continue
                        for parte in ("mao.E", "mao.D", "ponta.E", "ponta.D", "cabeca"):
                            x, y, z = projetar(cams[q]["pos"], cams[q]["olha"], cams[q]["lente"], s_[parte])
                            if z > 0 and 0.0 < x < 1.0 and 0.0 < y < 1.0:
                                intrusos.append(q)
                                break
                if intrusos:
                    self.avisos.append(f"tomada {t.nome}: parte do outro personagem entra no quadro em "
                                       f"{len(set(intrusos))} quadros ({min(intrusos)}-{max(intrusos)})")
            if t.maos:
                maos_fora = []
                quem_m = [t.quem[1]] if t.tipo == "sobre_ombro" else t.quem
                for q in range(t.ini, min(t.fim, len(cams))):
                    for a in quem_m:
                        for parte in ("mao.E", "mao.D"):
                            x, y, z = projetar(cams[q]["pos"], cams[q]["olha"], cams[q]["lente"], pts[q][a.nome][parte])
                            if z <= 0 or not (0.02 < x < 0.98 and 0.01 < y < 0.99):
                                maos_fora.append(q)
                if maos_fora:
                    self.avisos.append(f"tomada {t.nome}: mão do gesto sai do quadro em {len(set(maos_fora))} quadros "
                                       f"({min(maos_fora)}-{max(maos_fora)})")
            if self.eixo:
                e0, e1 = (a.nome for a in self.eixo)
                for q in (t.ini, (t.ini + t.fim) // 2, min(t.fim, len(cams)) - 1):
                    P = pts[q]
                    ex = P[e1]["peito"] - P[e0]["peito"]
                    ex.z = 0
                    v = cams[q]["pos"] - P[e0]["peito"]
                    lado = ex.cross(v).z
                    if lado * self.lado < 0:
                        self.avisos.append(f"tomada {t.nome}: câmera do outro lado do eixo no quadro {q}")
                        break
            if ant is not None:
                q = t.ini
                s_ant = ant.quem[0].nome
                P = pts[q]
                alvo = P[s_ant]["cabeca"]
                va = cams[q - 1]["pos"] - alvo if cams[q - 1] else None
                vb = cams[q]["pos"] - alvo
                if va is not None:
                    va.z = vb.z = 0
                    giro = math.degrees(va.angle(vb)) if va.length > 1e-6 and vb.length > 1e-6 else 0
                    mesmo = ant.tamanho == t.tamanho
                    if mesmo and giro < 30:
                        self.avisos.append(f"corte {ant.nome} -> {t.nome}: mesmo tamanho e só {giro:.0f}° de giro "
                                           f"(pulo de corte; mude o tamanho ou gire 30°+)")
            ant = t
        for t in self.tomadas:
            for nt in t.notas:
                self.avisos.append(f"tomada {t.nome}: {nt}")


def _dist_ponto_segmento(p, a, b):
    ab = b - a
    t = 0.0 if ab.length_squared < 1e-12 else max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    q = a + ab * t
    return (p - q).length, q


def _dist_segmentos(p1, q1, p2, q2):
    """Menor distância entre dois segmentos (amostrado: suficiente para oclusão)."""
    melhor = 1e9
    for i in range(21):
        t = i / 20
        p = p1 + (q1 - p1) * t
        d, _ = _dist_ponto_segmento(p, p2, q2)
        melhor = min(melhor, d)
    return melhor

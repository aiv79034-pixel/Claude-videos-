"""Pegadas e objetos presos na mão (refino v8, regras 200-242): o objeto que alguém usa fica preso à mão do primeiro
ao último quadro, e a pose é medida pelo ponto que segura (a pinça ou o meio do punho fechado), não pela palma.

Referencial local das poses de alcance: +X = a esquerda do personagem, -Y = a frente, Z = altura do chão.

    import pegada as PG_
    PG_.registrar_ponto(pers, xy, rumo, "jacob_bate", "D", (-0.20, -0.28, 1.01), ponto=PG_.punho_mundo,
                        pega="punho", normal=(0.2, 0, -1))
    loc = PG_.prender(martelo, pers.arm, "RightHand")       # no quadro de referência
    PG_.seguir(martelo, pers.arm, "RightHand", loc)          # em todo quadro (por_quadro)
"""
import math
import os

import bpy
from mathutils import Matrix, Vector

import pose_quadro as PQ
import poses_prontas as PP

OSSO_MAO = {"E": "LeftHand", "D": "RightHand"}


def local_de(xy, rumo, p):
    """Ponto do mundo no referencial das poses de alcance (`xy` = onde fica o quadril, `rumo` em graus)."""
    r = math.radians(rumo)
    frente = Vector((math.sin(r), -math.cos(r)))
    esquerda = Vector((math.cos(r), math.sin(r)))
    d = Vector((p[0] - xy[0], p[1] - xy[1]))
    return [round(d.dot(esquerda), 4), round(-d.dot(frente), 4), round(p[2], 4)]


def mundo_de(xy, rumo, loc):
    """O inverso de local_de."""
    r = math.radians(rumo)
    frente = Vector((math.sin(r), -math.cos(r)))
    esquerda = Vector((math.cos(r), math.sin(r)))
    d = esquerda * loc[0] - frente * loc[1]
    return Vector((xy[0] + d.x, xy[1] + d.y, loc[2]))


def superficie_frente(pers, PX, rumo, pontos_xz, pose=None):
    """(regra 381) A frente da roupa (ou do corpo) do personagem: para cada (x_local, z) lança um raio de frente para
    trás contra as malhas dele (sem as peças da mão nova) na pose `pose` e devolve o y_local do primeiro toque (None
    se não toca). O alvo de uma mão no próprio corpo sai daqui, com a palma 1-1,5 cm para fora: com o alvo escolhido
    no olho, a mão do s20 ficava atrás da aba do casaco e sumia dentro dele."""
    from mathutils.bvhtree import BVHTree
    if pose:
        pers._cache.pop(pose, None)
        pers.pose(pose)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    malhas = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.get("mao_nova") or o.hide_render:
            continue
        p_ = o
        while p_ is not None and p_.type != "ARMATURE":
            p_ = p_.parent
        if p_ is pers.arm:
            malhas.append(o)
    arvores = [(o, BVHTree.FromObject(o, dg), o.matrix_world.inverted()) for o in malhas]
    out = []
    for x, z in pontos_xz:
        a = Vector(mundo_de(PX, rumo, (x, -1.0, z)))
        b = Vector(mundo_de(PX, rumo, (x, 0.6, z)))
        melhor = None
        for o, t, inv in arvores:
            a_, b_ = inv @ a, inv @ b
            d = b_ - a_
            hit = t.ray_cast(a_, d.normalized(), d.length)
            if hit[0] is not None:
                yl = local_de(PX, rumo, tuple(o.matrix_world @ hit[0]))[1]
                melhor = yl if melhor is None else min(melhor, yl)
        out.append(melhor)
    return out


def palma_ponto(arm, lado):
    """O meio da palma (para `registrar_ponto` de uma mão espalmada numa superfície)."""
    return PQ.palma_mundo(arm, lado)[0]


def registrar(nome, juntas=None, maos=None, alcance=None, rosto=None, base="parado"):
    """Pose nova em PP.POSES (o movimento só resolve alcance de pose com nome)."""
    p = {"descricao": nome, "juntas": dict(PP.POSES[base]["juntas"]) if base else {},
         "maos": dict(PP.POSES[base].get("maos", {})) if base else {}}
    p["juntas"].update(juntas or {})
    p["maos"].update(maos or {})
    if alcance:
        p["alcance"] = alcance
    if rosto:
        p["rosto"] = rosto
    PP.POSES[nome] = p
    return nome


def quadro_da_mao(arm, lado):
    """Referencial da palma no mundo: origem no meio da palma, Z = normal da palma, Y = para os dedos."""
    pb = arm.pose.bones[OSSO_MAO[lado]]
    c, n = PQ.palma_mundo(arm, lado)
    mw = arm.matrix_world
    y = (mw @ pb.tail - mw @ pb.head).normalized()
    y = (y - n * y.dot(n)).normalized()
    x = y.cross(n).normalized()
    m = Matrix((x, y, n)).transposed().to_4x4()
    m.translation = c
    return m


def pinca_mundo(arm, lado):
    """O ponto entre a ponta do polegar e a do indicador (onde a pinça segura)."""
    L = "Left" if lado == "E" else "Right"
    mw = arm.matrix_world
    return (mw @ arm.pose.bones[L + "HandIndex3"].tail + mw @ arm.pose.bones[L + "HandThumb3"].tail) / 2


def punho_mundo(arm, lado):
    """O meio do punho fechado (por onde passa um cabo): entre a palma e a segunda falange do médio."""
    L = "Left" if lado == "E" else "Right"
    mw = arm.matrix_world
    c, n = PQ.palma_mundo(arm, lado)
    m2 = mw @ arm.pose.bones[L + "HandMiddle2"].head
    return (c + m2) / 2 + n * 0.006


def pontas_mundo(arm, lado):
    """O meio das pontas do indicador, médio e anelar (osso; a pele fica ~9 mm além, regra 333), para MEDIR. Não use
    como `ponto=` de mão de apoio: o resolvedor deita a mão de lado para levar a ponta ao alvo (regra 344)."""
    L = "Left" if lado == "E" else "Right"
    mw = arm.matrix_world
    return sum((mw @ arm.pose.bones[L + d].tail for d in ("HandIndex3", "HandMiddle3", "HandRing3")), Vector()) / 3


def lado_polegar(arm, lado):
    """Direção (mundo, unitária) do lado do polegar ao longo do eixo do punho (o cabo sai por aqui)."""
    L = "Left" if lado == "E" else "Right"
    mw = arm.matrix_world
    m = quadro_da_mao(arm, lado)
    x = m.col[0].to_3d()
    pp = mw @ arm.pose.bones[L + "HandThumb1"].head
    return x if (pp - m.translation).dot(x) > 0 else -x


def registrar_ponto(pers, PX, rumo, nome, lado, alvo_local, ponto=pinca_mundo, pega="pinca", normal=None,
                    normal_local=None, peso_normal=0.5, juntas=None, maos_extra=None, voltas=5, alcance_extra=None,
                    rosto=None, base="parado", forca=1.0):
    """Pose com o PONTO QUE SEGURA no alvo (a pinça ou o meio do punho): o alcance mira a palma, então resolve, mede
    onde o ponto ficou e corrige a mira até 5 mm (sem isso o objeto ficava 12-26 cm longe dos dedos)."""
    alvo = list(alvo_local)
    mira = list(alvo_local)
    err = [0.0, 0.0, 0.0]
    for _ in range(voltas):
        alc = {"local": [round(v, 4) for v in mira], "peso_normal": peso_normal, "mira": True}
        if normal:
            alc["normal"] = list(normal)
        if normal_local:
            alc["normal_local"] = list(normal_local)
        maos = {lado: {"pega": pega, "forca": forca}}
        maos.update(maos_extra or {})
        alcs = {lado: alc}
        alcs.update(alcance_extra or {})
        registrar(nome, juntas=juntas, maos=maos, alcance=alcs, rosto=rosto, base=base)
        pers._cache.pop(nome, None)
        pers.pose(nome)
        bpy.context.view_layer.update()
        pin = local_de(PX, rumo, tuple(ponto(pers.arm, lado)))
        err = [a - b for a, b in zip(alvo, pin)]
        if max(abs(e) for e in err) < 0.005:
            break
        mira = [m + e for m, e in zip(mira, err)]
    e_ = max(abs(e) for e in err)
    print(f"[pegada] {nome}: erro final {e_ * 100:.1f} cm (mira {[round(v, 3) for v in mira]})")
    if e_ > 0.03:                                  # o que vale é o ponto que segura (a mira passa do alvo de propósito)
        print(f"[pegada] AVISO {nome}: o ponto da mão {lado} ficou a {e_ * 100:.0f} cm do alvo")
    return nome


DEDOS_NOMES = ("polegar", "indicador", "medio", "anelar", "minimo")


def com_mao(pers, nome, lado, pega, forca=1.0, abre=None, juntas=None):
    """A pose `nome` já resolvida (braço, tronco, cabeça iguais) com outra pegada na mão `lado`: para soltar um
    objeto sem mexer o braço (a mão abre no cabo e só depois sai; regra 343). `abre`: afastamento dos dedos (0 =
    juntos); `juntas`: ângulos que trocam por cima (ex.: {"mao.D": [22, 0, 0]}, o punho fletido da mão erguida,
    regra 349). Devolve um dict para `chave`."""
    import copy
    p = copy.deepcopy(pers.resolvida(nome) if isinstance(nome, str) else nome)   # nome ou pose já montada (encadear)
    p["juntas"] = {k: v for k, v in p.get("juntas", {}).items()
                   if not (k.endswith("." + lado) and k.split(".")[0].rstrip("123") in DEDOS_NOMES)}
    p["juntas"].update({k: list(v) for k, v in (juntas or {}).items()})
    m = {"pega": pega, "forca": forca}
    if abre is not None:
        m["abre"] = abre
    p.setdefault("maos", {})[lado] = m
    return p


def pega_juntas(lado, pega, forca=1.0):
    """Juntas dos dedos de uma pegada pronta (para uma camada por cima da pose)."""
    return dict(PQ.expandir_maos({"maos": {lado: {"pega": pega, "forca": forca}}}))


def osso_mundo(arm, osso):
    return arm.matrix_world @ arm.pose.bones[osso].matrix


def prender(obj, arm, osso):
    """Matriz do objeto no espaço do osso, no quadro atual (o quadro de referência da pegada)."""
    bpy.context.view_layer.update()
    return osso_mundo(arm, osso).inverted() @ obj.matrix_world


def seguir(obj, arm, osso, local):
    """Põe o objeto no lugar dele na mão (chamar em todo quadro, depois de aplicar a pose)."""
    obj.matrix_world = osso_mundo(arm, osso) @ local


def matriz_eixos(origem, x=None, y=None, z=None):
    """Matriz com a origem e dois eixos dados (o terceiro sai do produto vetorial); os eixos são ortogonalizados na
    ordem em que vêm (o primeiro dado manda)."""
    ex = Vector(x).normalized() if x is not None else None
    ey = Vector(y).normalized() if y is not None else None
    ez = Vector(z).normalized() if z is not None else None
    if ex is not None and ez is not None:
        ey = ez.cross(ex).normalized()
        ez = ex.cross(ey).normalized()
    elif ex is not None and ey is not None:
        ez = ex.cross(ey).normalized()
        ey = ez.cross(ex).normalized()
    elif ey is not None and ez is not None:
        ex = ey.cross(ez).normalized()
        ez = ex.cross(ey).normalized()
    m = Matrix((ex, ey, ez)).transposed().to_4x4()
    m.translation = Vector(origem)
    return m


def registrar_agachado(pers, nome, coxa, juntas=None, maos=None, rosto=None, base="parado", voltas=14):
    """Agachamento com os pés no lugar: dada a flexão da coxa (graus), acha a do joelho e a do tornozelo de cada perna
    que deixam o tornozelo na mesma posição para a frente (em relação ao quadril) e o pé chato. A altura vem sozinha:
    o movimento põe os pés no chão em todo quadro (`aterrar`), então a raiz desce com os joelhos."""
    arm = pers.arm

    def osso(n):
        return arm.matrix_world @ arm.pose.bones[n].head

    fwd = arm.matrix_world.to_3x3() @ Vector((0, -1, 0))
    fwd.z = 0
    fwd.normalize()
    pers._cache.pop(base, None)
    pers.pose(base)
    bpy.context.view_layer.update()
    ref = {}
    for l, L in (("E", "Left"), ("D", "Right")):
        a, t = osso(L + "Foot"), osso(L + "ToeBase")
        ref[l] = (a.dot(fwd), t.z - a.z)
    q = {l: [2.0 * coxa, coxa] for l in ("E", "D")}          # [joelho, tornozelo]

    def aplica(qq):
        jj = dict(juntas or {})
        for l in ("E", "D"):
            jj[f"coxa.{l}"] = [float(coxa), 0.0, 0.0]
            jj[f"canela.{l}"] = [round(qq[l][0], 2), 0.0, 0.0]
            jj[f"pe.{l}"] = [round(qq[l][1], 2), 0.0, 0.0]
        registrar(nome, juntas=jj, maos=maos, rosto=rosto, base=base)
        pers._cache.pop(nome, None)
        pers.pose(nome)
        bpy.context.view_layer.update()

    def res():
        out = {}
        for l, L in (("E", "Left"), ("D", "Right")):
            a, t = osso(L + "Foot"), osso(L + "ToeBase")
            out[l] = [a.dot(fwd) - ref[l][0], (t.z - a.z) - ref[l][1]]
        return out

    r0 = None
    for _ in range(voltas):
        aplica(q)
        r0 = res()
        if max(abs(v) for l in r0 for v in r0[l]) < 0.005:
            break
        J = {l: [[0.0, 0.0], [0.0, 0.0]] for l in q}
        for k in range(2):
            qp = {l: list(q[l]) for l in q}
            for l in qp:
                qp[l][k] += 2.0
            aplica(qp)
            r1 = res()
            for l in q:
                J[l][0][k] = (r1[l][0] - r0[l][0]) / 2.0
                J[l][1][k] = (r1[l][1] - r0[l][1]) / 2.0
        for l in q:
            (a, b), (c, d) = J[l]
            det = a * d - b * c
            if abs(det) < 1e-12:
                continue
            dx = -(d * r0[l][0] - b * r0[l][1]) / det
            dy = -(-c * r0[l][0] + a * r0[l][1]) / det
            q[l][0] += max(-15.0, min(15.0, dx))
            q[l][1] += max(-15.0, min(15.0, dy))
    aplica(q)
    r0 = res()
    print(f"[pegada] {nome}: coxa {coxa}, joelho E {q['E'][0]:.1f} D {q['D'][0]:.1f}, tornozelo E {q['E'][1]:.1f} "
          f"D {q['D'][1]:.1f}; erro {max(abs(v) for l in r0 for v in r0[l]) * 100:.1f} cm")
    return nome


def registrar_duas_pincas(pers, PX, rumo, nome, alvos, normais=None, pega="pinca", peso_normal=0.4, juntas=None,
                          voltas=6, rosto=None, base="parado", ponto=None):
    """As duas mãos segurando o mesmo objeto (papel pelas beiradas, calça pelo cós): corrige a mira das duas palmas
    juntas até as duas pinças ficarem a 5 mm dos alvos (locais)."""
    ponto = ponto or pinca_mundo
    mira = {l: list(v) for l, v in alvos.items()}
    err = {l: [0.0, 0.0, 0.0] for l in alvos}
    for _ in range(voltas):
        alc = {}
        for l in alvos:
            a = {"local": [round(v, 4) for v in mira[l]], "peso_normal": peso_normal, "mira": True}
            if normais and normais.get(l):
                a["normal_local"] = list(normais[l])
            alc[l] = a
        registrar(nome, juntas=juntas, maos={l: {"pega": pega} for l in alvos}, alcance=alc, rosto=rosto, base=base)
        pers._cache.pop(nome, None)
        pers.pose(nome)
        bpy.context.view_layer.update()
        pior = 0.0
        for l in alvos:
            pin = local_de(PX, rumo, tuple(ponto(pers.arm, l)))
            err[l] = [a - b for a, b in zip(alvos[l], pin)]
            pior = max(pior, max(abs(e) for e in err[l]))
        if pior < 0.005:
            break
        for l in alvos:
            mira[l] = [m + e for m, e in zip(mira[l], err[l])]
    print(f"[pegada] {nome}: erro final " + ", ".join(f"{l} {max(abs(e) for e in err[l]) * 100:.1f} cm" for l in alvos))
    for l in alvos:
        if max(abs(e) for e in err[l]) > 0.03:
            print(f"[pegada] AVISO {nome}: o ponto da mão {l} ficou a {max(abs(e) for e in err[l]) * 100:.0f} cm do alvo")
    return nome


def furo_punho(arm, lado):
    """(v9c) O furo do punho fechado, por onde passa um cabo: entre o meio da palma e o meio dos dedos dobrados (as três
    falanges dos quatro dedos). O `punho_mundo` (palma + 2ª falange do médio) ficava na frente dos dedos e o cabo do
    carimbo aparecia por cima deles no close (revisor v9, s24)."""
    L = "Left" if lado == "E" else "Right"
    mw = arm.matrix_world
    c, n = PQ.palma_mundo(arm, lado)
    pts = []
    for d in ("Index", "Middle", "Ring", "Pinky"):
        for k in (1, 2, 3):
            pb = arm.pose.bones.get(f"{L}Hand{d}{k}")
            if pb:
                pts.append(mw @ ((pb.head + pb.tail) / 2))
    dedos = sum(pts, Vector()) / max(len(pts), 1)
    return (c + dedos) / 2

DEDOS_PONTA = ("HandIndex3", "HandMiddle3", "HandRing3", "HandPinky3")


def medir_chapada(pers, lado, tampo):
    """Como a mão está sobre um tampo de altura `tampo`: a normal da palma (z = -1 é deitada), a altura do meio da palma
    e das pontas dos 4 dedos (osso; a pele fica ~5 mm além) acima do tampo, em metros."""
    L = PQ.LADOS[lado]
    c, n = PQ.palma_mundo(pers.arm, lado)
    pontas = [(pers.arm.matrix_world @ pers.arm.pose.bones[L + d].tail).z - tampo for d in DEDOS_PONTA]
    # (regra 371) o polegar à parte (não entra na nota da busca `chapar`, para não mudar o que ela já escolheu)
    pb = pers.arm.pose.bones.get(L + "HandThumb3")
    pol = (pers.arm.matrix_world @ pb.tail).z - tampo if pb else None
    return {"nz": n.z, "palma": c.z - tampo, "pontas": pontas, "polegar": pol}


def medir_pose(pers, nome, lado, tampo):
    """(regra 295) Aplica a pose registrada `nome` e imprime a medida da mão `lado` sobre o tampo ([medir])."""
    pers._cache.pop(nome, None)
    pers.pose(nome)
    bpy.context.view_layer.update()
    m = medir_chapada(pers, lado, tampo)
    pts = " ".join(f"{p * 100:.1f}" for p in m["pontas"])
    pol = f", polegar a {m['polegar'] * 100:.1f} cm" if m.get("polegar") is not None else ""
    print(f"[medir] {nome} {lado}: normal da palma z {m['nz']:.2f}, palma a {m['palma'] * 100:.1f} cm, pontas a {pts} cm "
          f"do tampo{pol}")
    return m


def _xy(v, y):
    """Lado da busca `chapar`: x (a mão na distância da busca) ou (x, dy) (a distância da busca + dy)."""
    return (v[0], y + v[1]) if isinstance(v, (tuple, list)) else (v, y)


def bracos_de(pers, nome, lados=("E", "D")):
    """Os ângulos resolvidos do braço (clavícula, braço, antebraço, mão) de uma pose registrada: para CONGELAR uma
    mão de apoio nas poses seguintes (passe em `juntas=` e tire a mão do alcance). Sem isso o resolvedor refaz a mão
    de apoio em cada pose, com outro erro, e ela escorrega entre as poses (r14: 4-6 cm)."""
    p = pers.resolvida(nome)
    return {k: list(v) for k, v in p["juntas"].items()
            if k.split(".")[0] in ("clavicula", "braco", "antebraco", "mao") and k.split(".")[-1] in lados}


def congelar_mao(pers, nome, de, lado):
    """(12ª passada do s20, regras 384 e 409) A mão de apoio `lado` da pose registrada `nome` passa a ter o braço, a
    pegada e os dedos da pose `de` (onde ela pousou) e sai do alcance: o resolvedor não refaz a mão parada em cada pose
    nova, então ela não escorrega entre as poses (s20: a esquerda andava 1,3 cm de q158 a q180, uma busca `chapar` por
    pose). Vale com o tronco igual nas duas poses."""
    src, dst = PP.POSES[de], PP.POSES[nome]
    dst["juntas"].update(bracos_de(pers, de, (lado,)))
    for k, v in src.get("juntas", {}).items():
        if k.endswith("." + lado) and k.split(".")[0].rstrip("123") in DEDOS_NOMES:
            dst["juntas"][k] = list(v)
    if lado in src.get("maos", {}):
        dst.setdefault("maos", {})[lado] = dict(src["maos"][lado])
    dst.get("alcance", {}).pop(lado, None)
    pers._cache.pop(nome, None)
    return nome


def palmas_local(pers, nome, PX, rumo, lados=("E", "D")):
    """O meio de cada palma da pose registrada `nome`, no referencial local (para prender as palmas com
    `registrar_ponto` numa pose nova do corpo: regra 401)."""
    pers._cache.pop(nome, None)
    pers.pose(nome)
    bpy.context.view_layer.update()
    return {l: local_de(PX, rumo, tuple(palma_ponto(pers.arm, l))) for l in lados}


def chapar(pers, PX, rumo, nome, tampo, lados, frentes=(-0.28, -0.32, -0.36), inclinacoes=((9, 8), (12, 10), (15, 12)),
           altura=0.024, forca=0.15, erguida=None, rosto=None, base="parado", juntas_extra=None, giros=(None,),
           flexoes=(-50, -65), giros_braco=(-55, -70, -85)):
    """Mãos chapadas num tampo: procura a inclinação do tronco e a distância à frente que deitam a palma com as
    pontas dos dedos encostando, medindo cada tentativa (normal da palma e altura das pontas), e registra a melhor.
    lados: {lado: x_local ou (x_local, dy)} das mãos chapadas (+x é a esquerda dele); erguida: {lado: (x, dy, z, forca)} uma mão
    erguida com a palma para baixo (antes do tapa), na mesma inclinação. Mão em pé nas pontas dos dedos, com a palma
    para a câmera, é o que sai quando a mesa está baixa e perto do corpo (s20, regra 296).
    Sementes (o resolvedor de alcance não estende o punho nem gira o braço sozinho): o punho a -50° e o braço girado
    -55 a -85° no ombro (s20: sem semente a palma parava a ~55° do chapado, normal z -0,6; com elas, normal z -0,96).
    Devolve (frente, inclinação, medidas) da escolhida."""
    melhor = None
    for incl, y, giro, flexao, gb in ((i, y, g, fx, b) for i in inclinacoes for y in frentes for g in giros
                                      for fx in flexoes for b in giros_braco):
        if True:
            # (v9e) a semente do resolvedor: o antebraço já girado e o punho já dobrado para trás (sem ela a palma
            # parava a ~55° do chapado: o resolvedor não estende o punho sozinho; diagnóstico com CHAPAR_DBG=1)
            juntas = {"coluna1": [incl[0], 0, 0], "coluna2": [incl[1], 0, 0]}
            for l in list(lados) + list(erguida or {}):     # a erguida também (sem semente ficava a 6 cm do alvo)
                if giro is not None:
                    juntas[f"antebraco.{l}"] = [35, 0, giro]
                if flexao is not None:
                    juntas[f"mao.{l}"] = [flexao, 0, 0]
                if gb is not None:                       # o braço girado no ombro (com ele esticado, gira a palma)
                    juntas[f"braco.{l}"] = [20, 0, gb]
            juntas.update(juntas_extra or {})
            maos = {l: {"pega": "aberta", "forca": forca} for l in lados}
            alc = {l: {"local": [_xy(v, y)[0], _xy(v, y)[1], tampo + altura], "normal_local": [0, 0, -1],
                       "peso_normal": 0.9} for l, v in lados.items()}
            for l, (x, dy, z, fz) in (erguida or {}).items():
                maos[l] = {"pega": fz} if isinstance(fz, str) else {"pega": "aberta", "forca": fz}
                alc[l] = {"local": [x, y + dy, z], "normal_local": [0, 0.15, -1], "peso_normal": 0.8, "gesto": True}
            registrar(nome, juntas=juntas, maos=maos, alcance=alc, rosto=rosto, base=base)
            pers._cache.pop(nome, None)
            pers.pose(nome)
            bpy.context.view_layer.update()
            nota, med = 0.02 * (incl[0] + incl[1]), {}
            for l, v in lados.items():
                m = medir_chapada(pers, l, tampo)
                c, _n = PQ.palma_mundo(pers.arm, l)
                cl = local_de(PX, rumo, tuple(c))
                m["erro"] = math.dist((cl[0], cl[1]), _xy(v, y)) + abs(c.z - tampo - altura)
                med[l] = m
                nota += 10 * max(0.0, 1 + m["nz"] - 0.08)                     # deitada: normal z ≤ -0,92
                for p in m["pontas"]:
                    # pele no tampo, sem afundar nem boiar (v9e: com 100 a busca aceitava pontas 4-7 cm no ar, r16)
                    nota += 300 * max(0.0, 0.004 - p) + 200 * max(0.0, p - 0.016)
                nota += 20 * m["erro"]
            for l, (x, dy, z, fz) in (erguida or {}).items():
                c, n = PQ.palma_mundo(pers.arm, l)
                cl = local_de(PX, rumo, tuple(c))
                med[l] = {"nz": n.z, "erro": math.dist((cl[0], cl[1], c.z), (x, y + dy, z))}
                nota += 3 * max(0.0, 1 + n.z - 0.3) + 20 * med[l]["erro"]
            if os.environ.get("CHAPAR_DBG"):
                cq = PQ.palma_mundo(pers.arm, next(iter(lados)))[0]
                ombro = pers.arm.matrix_world @ pers.arm.pose.bones[PQ.LADOS[next(iter(lados))] + "Arm"].head
                print(f"[chapar] {nome} incl {incl} frente {y} giro {giro} flexão {flexao} braço {gb}: nota {nota:.2f} | "
                      + " | ".join(f"{l} nz {m['nz']:.2f} erro {m['erro'] * 100:.1f}" for l, m in med.items())
                      + f" | palma ({cq.x:.2f},{cq.y:.2f},{cq.z:.2f}) ombro ({ombro.x:.2f},{ombro.y:.2f},{ombro.z:.2f})")
            if melhor is None or nota < melhor[0]:
                melhor = (nota, y, incl, med, giro, flexao, gb)
    nota, y, incl, med, giro, flexao, gb = melhor
    juntas = {"coluna1": [incl[0], 0, 0], "coluna2": [incl[1], 0, 0]}
    for l in list(lados) + list(erguida or {}):
        if giro is not None:
            juntas[f"antebraco.{l}"] = [35, 0, giro]
        if flexao is not None:
            juntas[f"mao.{l}"] = [flexao, 0, 0]
        if gb is not None:
            juntas[f"braco.{l}"] = [20, 0, gb]
    juntas.update(juntas_extra or {})
    maos = {l: {"pega": "aberta", "forca": forca} for l in lados}
    alc = {l: {"local": [_xy(v, y)[0], _xy(v, y)[1], tampo + altura], "normal_local": [0, 0, -1], "peso_normal": 0.9}
           for l, v in lados.items()}
    for l, (x, dy, z, fz) in (erguida or {}).items():
        maos[l] = {"pega": fz} if isinstance(fz, str) else {"pega": "aberta", "forca": fz}
        alc[l] = {"local": [x, y + dy, z], "normal_local": [0, 0.15, -1], "peso_normal": 0.8, "gesto": True}
    registrar(nome, juntas=juntas, maos=maos, alcance=alc, rosto=rosto, base=base)
    pers._cache.pop(nome, None)
    for l, m in med.items():
        pts = " ".join(f"{p * 100:.1f}" for p in m.get("pontas", []))
        pol = f", polegar a {m['polegar'] * 100:.1f} cm" if m.get("polegar") is not None else ""
        print(f"[medir] {nome} {l}: normal da palma z {m['nz']:.2f}, erro {m['erro'] * 100:.1f} cm"
              + (f", pontas a {pts} cm do tampo" if pts else "") + pol
              + f" (frente {y:.2f}, inclinação {incl}, giro {giro}, flexão {flexao}, braço {gb})")
    return y, incl, med

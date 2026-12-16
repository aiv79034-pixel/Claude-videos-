"""Pose por quadro (base de animação).

Cada quadro do plano é uma pose escrita: graus por junta em eixos anatômicos, a posição do quadril e a raiz.
Na hora do render nada é gerado: sem texto para movimento, sem IK, sem mola. O que está no arquivo é o que sai.

Convenção (graus, relativos à pose de descanso do rig, que é a pose em A com braços a ~45°):
    [flexao, lado, giro]
    flexao  + dobra para a frente: tronco e cabeça inclinam para a frente, braço e coxa sobem para a frente,
              cotovelo e joelho dobram, pé levanta a ponta, dedo fecha na direção da palma
    lado    + afasta do meio do corpo (braço abre, coxa abre); no tronco, pescoço e cabeça, + inclina para a
              esquerda do personagem
    giro    + gira para fora (braço, coxa); no tronco, pescoço e cabeça, + vira para a esquerda do personagem

Arquivo de um plano, um personagem (poses/<plano>/<personagem>.json):
    {"fps": 24, "rig": "base_anim/policial.blend",
     "quadros": [{"q": 0, "origem": "chave"|"auto"|"manual",
                  "raiz": {"pos": [x, y, z], "rumo": graus},
                  "quadril_pos": [lado, frente, cima],          # metros, no referencial do personagem
                  "juntas": {"braco.E": [f, l, g], ...},
                  "maos": {"E": {"fecha": 0..1, "polegar": 0..1, "abre": 0..1}},
                  "contatos": [{"de": "mao.D", "em": "menino", "max_cm": 1.5}],
                  "nota": "..."}, ...]}

`preencher` faz os intermediários entre as chaves e grava quadro por quadro; quadro marcado "manual" nunca é
sobrescrito. Depois cada quadro pode ser corrigido sozinho no próprio arquivo.
"""
import json
import math

from mathutils import Euler, Matrix, Quaternion, Vector

LADOS = {"E": "Left", "D": "Right"}
CORPO = {
    "quadril": "Hips", "coluna1": "Spine02", "coluna2": "Spine01", "peito": "Spine",
    "pescoco": "neck", "cabeca": "Head",
}
MEMBROS = {
    "clavicula": "Shoulder", "braco": "Arm", "antebraco": "ForeArm", "mao": "Hand",
    "coxa": "UpLeg", "canela": "Leg", "pe": "Foot", "dedo_pe": "ToeBase",
}
DEDOS = {"polegar": "Thumb", "indicador": "Index", "medio": "Middle", "anelar": "Ring", "minimo": "Pinky"}

# limites (graus): ((flexão), (lado), (giro)); fora disso a conferência acusa
LIMITES = {
    "quadril": ((-45, 90), (-30, 30), (-60, 60)),
    "coluna1": ((-20, 40), (-20, 20), (-25, 25)),
    "coluna2": ((-20, 40), (-20, 20), (-25, 25)),
    "peito": ((-20, 35), (-20, 20), (-25, 25)),
    "pescoco": ((-35, 45), (-30, 30), (-45, 45)),
    "cabeca": ((-35, 35), (-25, 25), (-45, 45)),
    "clavicula": ((-20, 20), (-15, 35), (-10, 10)),
    "braco": ((-60, 175), (-55, 130), (-90, 90)),
    "antebraco": ((0, 145), (-8, 8), (-90, 90)),
    "mao": ((-75, 75), (-30, 25), (-15, 15)),
    "coxa": ((-30, 125), (-25, 50), (-45, 45)),
    "canela": ((0, 150), (-5, 5), (-10, 10)),
    "pe": ((-45, 50), (-20, 20), (-15, 15)),          # (v9) até 50: agachamento de pé chato (regra 243)
    "dedo_pe": ((-30, 40), (-5, 5), (-5, 5)),
    "dedo": ((-15, 100), (-20, 20), (-10, 10)),
    "polegar": ((-30, 80), (-35, 35), (-30, 30)),
}
# fechar a mão (valor 1): base, meio, ponta
CURVA_FECHA = {"dedo": (76, 88, 52), "polegar": (25, 40, 55)}
# (04/12) a mão meio fechada em cascata, como a de verdade: o indicador fecha menos e o mínimo mais (todos iguais liam
# como garra)
CASCATA = {"indicador": 0.82, "medio": 1.0, "anelar": 1.1, "minimo": 1.2}
ABRE = {"Index": 10, "Middle": 0, "Ring": -8, "Pinky": -16}
# (04/12) pegadas prontas, por dedo (base, meio, ponta em graus; "abre" afasta os dedos na base; "polegar_lado"
# negativo leva o polegar para os dedos, a oposição, e positivo abre, nas duas mãos). Vêm da referência: mão de desenho pega com os dedos todos e o polegar do outro lado;
# "fecha" igual em todos os dedos lia como garra (o autor achou "as mãos estranhas"). Uso:
#     "maos": {"D": {"pega": "pinca"}}             ou {"pega": "cilindro", "forca": 0.8} (forca escala a curva)
PEGADAS = {
    # solta ao lado do corpo: curva leve em cascata
    "relaxada": {"indicador": (10, 16, 8), "medio": (14, 22, 10), "anelar": (18, 26, 12), "minimo": (22, 30, 14),
                 "polegar": (16, 12, 8), "abre": 0.2, "polegar_lado": -5},
    # aberta, dedos esticados e afastados (espanto, "pare", mostrar)
    "aberta": {"indicador": (-4, 2, 2), "medio": (-2, 2, 2), "anelar": (0, 4, 2), "minimo": (2, 6, 4),
               "polegar": (-6, 0, 0), "abre": 1.0, "polegar_lado": 16},
    # apoiada numa superfície (corrimão, tampo): dedos quase retos, a ponta acompanha
    "apoio": {"indicador": (8, 6, 4), "medio": (8, 6, 4), "anelar": (10, 8, 4), "minimo": (12, 10, 6),
              "polegar": (4, 4, 2), "abre": 0.35, "polegar_lado": 4},
    # pinça: polegar e indicador se encontram, os outros dobrados para dentro (palito, alça, ponta de barra)
    "pinca": {"indicador": (42, 52, 26), "medio": (60, 78, 44), "anelar": (68, 86, 50), "minimo": (74, 92, 54),
              "polegar": (40, 24, 18), "abre": 0.0, "polegar_lado": -30},
    # em volta de um cilindro (copo, rolo, cabo): todos os dedos dão a volta, o polegar fecha do outro lado
    "cilindro": {"indicador": (48, 58, 36), "medio": (52, 62, 38), "anelar": (56, 66, 40), "minimo": (60, 70, 42),
                 "polegar": (34, 22, 16), "abre": 0.0, "polegar_lado": -26},
    # punho fechado
    "punho": {"indicador": (86, 96, 58), "medio": (88, 98, 60), "anelar": (90, 98, 60), "minimo": (92, 98, 60),
              "polegar": (44, 40, 36), "abre": 0.0, "polegar_lado": -32},
    # aponta: o indicador esticado, os outros fechados, o polegar por cima do médio (o toque do dedo na lona)
    "aponta": {"indicador": (0, 4, 2), "medio": (86, 96, 58), "anelar": (90, 98, 60), "minimo": (92, 98, 60),
               "polegar": (40, 30, 20), "abre": 0.0, "polegar_lado": -26},
    # "vem cá" (os quatro dedos dobrados no meio, o polegar parado); a mão chama alternando com "aberta"
    "chama": {"indicador": (40, 70, 40), "medio": (44, 74, 42), "anelar": (48, 76, 42), "minimo": (52, 78, 44),
              "polegar": (22, 14, 10), "abre": 0.1, "polegar_lado": -8},
}


def osso_de(nome):
    """'braco.E' -> 'LeftArm'; 'medio2.D' -> 'RightHandMiddle2'; 'cabeca' -> 'Head'."""
    if nome in CORPO:
        return CORPO[nome]
    base, lado = nome.rsplit(".", 1)
    L = LADOS[lado]
    if base in MEMBROS:
        return L + MEMBROS[base]
    for pt, en in DEDOS.items():
        if base.startswith(pt):
            return f"{L}Hand{en}{base[len(pt):]}"
    raise KeyError(nome)


def tipo_de(nome):
    base = nome.split(".")[0]
    if base in LIMITES:
        return base
    if base.startswith("polegar"):
        return "polegar"
    for pt in DEDOS:
        if base.startswith(pt):
            return "dedo"
    return base.rstrip("0123456789")


def _sinais(nome):
    """(flexão, lado, giro) para o eixo interno do osso; o lado direito é espelhado."""
    t = tipo_de(nome)
    sf = -1.0 if t == "canela" else 1.0
    if "." not in nome:
        return sf, -1.0, 1.0
    if nome.endswith(".E"):
        return sf, 1.0, -1.0
    return sf, -1.0, 1.0


def quadro_anatomico(arm, osso):
    """Colunas (x, y, z) do quadro anatômico do osso no descanso, em espaço do esqueleto."""
    b = arm.data.bones[osso]
    y = (b.tail_local - b.head_local).normalized()
    z = Vector(b.get("eixo_z", (0.0, -1.0, 0.0)))
    z = (z - y * z.dot(y))
    if z.length < 1e-4:
        z = Vector((0, 0, 1)) - y * y.z
    z.normalize()
    x = y.cross(z).normalized()
    return Matrix((x, y, z)).transposed()


def rotacao_local(arm, nome, ang):
    osso = osso_de(nome)
    A = quadro_anatomico(arm, osso)
    sf, sl, sg = _sinais(nome)
    f, l, g = (math.radians(a) for a in ang)
    R = (Matrix.Rotation(sf * f, 3, "X") @ Matrix.Rotation(sl * l, 3, "Z") @ Matrix.Rotation(sg * g, 3, "Y"))
    Q = A @ R @ A.transposed()
    M = arm.data.bones[osso].matrix_local.to_3x3()
    return (M.transposed() @ Q @ M).to_quaternion()


def expandir_maos(pose):
    """'maos': {'E': {'fecha', 'polegar', 'abre'}} vira ângulos de dedo (só onde a junta não foi escrita)."""
    juntas = dict(pose.get("juntas", {}))
    for lado, m in pose.get("maos", {}).items():
        pg = PEGADAS.get(m.get("pega")) if isinstance(m.get("pega"), str) else None
        if pg:                                       # pegada pronta: ângulo por dedo
            fo = float(m.get("forca", 1.0))
            ab = float(m.get("abre", pg.get("abre", 0.0)))
            for pt, en in DEDOS.items():
                for k in (1, 2, 3):
                    nome = f"{pt}{k}.{lado}"
                    if nome in juntas:
                        continue
                    lado_g = ABRE.get(en, 0) * ab if k == 1 and pt != "polegar" else 0.0
                    if pt == "polegar" and k == 1:
                        lado_g = float(pg.get("polegar_lado", 0.0))
                    juntas[nome] = [pg[pt][k - 1] * fo, lado_g, 0.0]
            continue
        fe = float(m.get("fecha", 0.0))
        po = float(m.get("polegar", fe))
        ab = float(m.get("abre", 0.0))
        for pt, en in DEDOS.items():
            curva = CURVA_FECHA["polegar" if pt == "polegar" else "dedo"]
            v = po if pt == "polegar" else min(1.0, fe * CASCATA.get(pt, 1.0))
            for k in (1, 2, 3):
                nome = f"{pt}{k}.{lado}"
                if nome in juntas:
                    continue
                lado_g = ABRE.get(en, 0) * ab if k == 1 and pt != "polegar" else 0.0
                juntas[nome] = [curva[k - 1] * v, lado_g, 0.0]
    return juntas


def elevacao_braco(arm, lado, ang):
    """Quanto o braço está levantado (graus a partir de "para baixo"), sem contar a clavícula: pose A ~45°,
    horizontal 90°, para cima 180°."""
    osso = LADOS[lado] + "Arm"
    b = arm.data.bones[osso]
    A = quadro_anatomico(arm, osso)
    sf, sl, sg = _sinais(f"braco.{lado}")
    f, l, g = (math.radians(a) for a in ang)
    R = (Matrix.Rotation(sf * f, 3, "X") @ Matrix.Rotation(sl * l, 3, "Z") @ Matrix.Rotation(sg * g, 3, "Y"))
    d = (A @ R @ A.transposed()) @ (b.tail_local - b.head_local).normalized()
    d = (arm.matrix_world.to_3x3() @ d).normalized()
    return math.degrees(math.acos(max(-1.0, min(1.0, -d.z))))


def clavicula_auto(arm, lado, ang_braco, base=None):
    """Ritmo do ombro: acima da horizontal a clavícula sobe ~1/3 do que o braço sobe; braço muito à frente leva o
    ombro um pouco à frente. Somado ao que a pose escreveu na clavícula."""
    base = list(base or [0.0, 0.0, 0.0])
    elev = elevacao_braco(arm, lado, ang_braco)
    sobe = 0.25 * max(0.0, elev - 80.0)
    frente = 0.12 * max(0.0, ang_braco[0] - 60.0)
    lim = LIMITES["clavicula"]
    out = [base[0] + frente, base[1] + sobe, base[2]]
    return [min(max(v, lo), hi) for v, (lo, hi) in zip(out, lim)]


def _tem_auto_clavicula(arm, pose):
    return bool(arm.data.get("auto_clavicula")) and pose.get("auto_clavicula", True)


def _distribuir_giro(arm, juntas):
    """Giro do antebraço espalhado pelo antebraço (20% no osso, 70% no osso de giro perto do pulso, 100% na mão: a
    mão termina igual) e giro do braço desfeito em 60% perto do ombro. Só nos rigs com ossos de giro."""
    pbs = arm.pose.bones
    for lado, L in LADOS.items():
        fa = juntas.get(f"antebraco.{lado}")
        if fa and abs(fa[2]) > 1e-3 and L + "ForeArmTwist" in pbs:
            g = fa[2]
            sg = _sinais(f"antebraco.{lado}")[2]
            pbs[L + "ForeArm"].rotation_quaternion = rotacao_local(arm, f"antebraco.{lado}", [fa[0], fa[1], 0.2 * g])
            pbs[L + "ForeArmTwist"].rotation_quaternion = Quaternion((0, 1, 0), math.radians(sg * 0.5 * g))
            bf = arm.data.bones[L + "ForeArm"]
            bm = arm.data.bones[L + "Hand"]
            eixo = bm.matrix_local.to_3x3().transposed() @ (bf.tail_local - bf.head_local).normalized()
            q_add = Quaternion(eixo.normalized(), math.radians(sg * 0.8 * g))
            pbs[L + "Hand"].rotation_quaternion = q_add @ pbs[L + "Hand"].rotation_quaternion
            # a cabeça da mão do Meshy não fica no eixo do antebraço: com o giro espalhado ela sairia do lugar;
            # leva a mão para onde ela ficaria com o giro inteiro no antebraço
            rel = bf.matrix_local.inverted() @ bm.matrix_local
            h = rel.translation
            dh = Quaternion((0, 1, 0), math.radians(sg * 0.8 * g)) @ h - h
            pbs[L + "Hand"].location = rel.to_3x3().inverted() @ dh
        br = juntas.get(f"braco.{lado}")
        if br and abs(br[2]) > 1e-3 and L + "ArmTwist" in pbs:
            sg = _sinais(f"braco.{lado}")[2]
            pbs[L + "ArmTwist"].rotation_quaternion = Quaternion((0, 1, 0), math.radians(-0.6 * sg * br[2]))


def aplicar(arm, pose, referencial=None):
    """Põe a pose no esqueleto. `referencial`: matriz 3x3 (lado, frente, cima) do personagem para quadril_pos.
    Nos rigs novos (pesos pelo volume) também: clavícula automática e giro espalhado pelo antebraço."""
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
    juntas = expandir_maos(pose)
    if _tem_auto_clavicula(arm, pose):
        for lado in LADOS:
            br = juntas.get(f"braco.{lado}")
            if br:
                juntas[f"clavicula.{lado}"] = clavicula_auto(arm, lado, br, juntas.get(f"clavicula.{lado}"))
    for nome, ang in juntas.items():
        osso = osso_de(nome)
        if osso in arm.pose.bones:
            arm.pose.bones[osso].rotation_quaternion = rotacao_local(arm, nome, ang)
    if arm.data.get("giro_distribuido"):
        _distribuir_giro(arm, juntas)
    qp = pose.get("quadril_pos")
    if qp:
        R = referencial or Matrix(((1, 0, 0), (0, -1, 0), (0, 0, 1))).transposed()
        d_mundo = R @ Vector(qp)
        d_arm = arm.matrix_world.to_3x3().inverted() @ d_mundo
        b = arm.data.bones["Hips"]
        arm.pose.bones["Hips"].location = b.matrix_local.to_3x3().transposed() @ d_arm
    rz = pose.get("raiz")
    if rz:
        arm.rotation_mode = "XYZ"
        if "pos" in rz:
            arm.location = Vector(rz["pos"])
        if "rumo" in rz:
            arm.rotation_euler = Euler((0, 0, math.radians(rz["rumo"])), "XYZ")


def fora_do_limite(pose):
    erros = []
    for nome, ang in expandir_maos(pose).items():
        lim = LIMITES.get(tipo_de(nome))
        if not lim:
            continue
        for k, (a, (lo, hi)) in enumerate(zip(ang, lim)):
            if a < lo - 0.5 or a > hi + 0.5:
                erros.append(f"{nome} {('flexão', 'lado', 'giro')[k]} {a:.0f}° fora de [{lo}, {hi}]")
    return erros


# ---------------------------------------------------------------- intermediários
def _suave(t, curva):
    if curva == "linear":
        return t
    if curva == "entra":          # sai devagar, chega rápido
        return t * t * t
    if curva == "sai":            # sai rápido, chega devagar
        return 1 - (1 - t) ** 3
    if curva == "segura":         # fica na pose de saída (desenho em 2s/segurado)
        return 0.0
    return t * t * (3 - 2 * t)    # "suave"


def _mistura(a, b, t):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a + (b - a) * t
    if isinstance(a, list) and isinstance(b, list):
        return [_mistura(x, y, t) for x, y in zip(a, b)]
    if isinstance(a, dict) and isinstance(b, dict):
        return {k: _mistura(a.get(k, _zero_como(b[k])), b.get(k, _zero_como(a.get(k))), t)
                for k in set(a) | set(b) if k not in ("q", "origem", "nota", "contatos", "curva")}
    return a if t < 0.5 else b


def _zero_como(v):
    if isinstance(v, (int, float)):
        return 0.0
    if isinstance(v, list):
        return [_zero_como(x) for x in v]
    if isinstance(v, dict):
        return {k: _zero_como(x) for k, x in v.items()}
    return v


def preencher(chaves, total, existentes=None):
    """Quadros de 0 a total-1: chaves como estão, intermediários pela curva da chave de destino.
    Quadros 'manual' de `existentes` ficam como estão."""
    chaves = sorted(chaves, key=lambda c: c["q"])
    man = {q["q"]: q for q in (existentes or []) if q.get("origem") == "manual"}
    saida = []
    for q in range(total):
        if q in man:
            saida.append(man[q])
            continue
        antes = max((c for c in chaves if c["q"] <= q), key=lambda c: c["q"], default=chaves[0])
        depois = min((c for c in chaves if c["q"] >= q), key=lambda c: c["q"], default=chaves[-1])
        if antes["q"] == depois["q"]:
            p = json.loads(json.dumps(antes))
            p["origem"] = "chave" if antes["q"] == q else "auto"
        else:
            t = (q - antes["q"]) / (depois["q"] - antes["q"])
            p = _mistura(antes, depois, _suave(t, depois.get("curva", "suave")))
            p["origem"] = "auto"
        p["q"] = q
        if p["origem"] == "chave":
            p.setdefault("contatos", antes.get("contatos", []))
        saida.append(p)
    return saida


def ler(caminho):
    return json.load(open(caminho))


def gravar(caminho, dados):
    import os
    os.makedirs(os.path.dirname(caminho) or ".", exist_ok=True)
    with open(caminho, "w") as f:
        json.dump(dados, f, indent=1, ensure_ascii=False)


# ---------------------------------------------------------------- ajudante de alcance (só na hora de escrever)
def palma_local(arm, lado):
    """Centro da palma e normal da palma no espaço local do osso da mão (descanso)."""
    L = LADOS[lado]
    b = arm.data.bones[L + "Hand"]
    n_arm = Vector(b.get("eixo_z", (0, 0, 1))).normalized()
    centro = b.head_local + (b.tail_local - b.head_local) * 0.55 + n_arm * 0.025
    inv = b.matrix_local.inverted()
    return inv @ centro, (inv.to_3x3() @ n_arm).normalized()


def _fk_braco(arm, lado, angs, M_clav):
    """Matrizes de braço, antebraço e mão (espaço do esqueleto) a partir da clavícula já posta e dos ângulos."""
    L = LADOS[lado]
    nomes = [("braco", L + "Arm"), ("antebraco", L + "ForeArm"), ("mao", L + "Hand")]
    M = M_clav
    pai = arm.data.bones[L + "Shoulder"]
    saida = []
    for (nm, osso), ang in zip(nomes, angs):
        b = arm.data.bones[osso]
        q = rotacao_local(arm, f"{nm}.{lado}", ang)
        M = M @ (pai.matrix_local.inverted() @ b.matrix_local) @ q.to_matrix().to_4x4()
        saida.append(M)
        pai = b
    return saida


def _fk_mao(arm, lado, angs, M_clav):
    return _fk_braco(arm, lado, angs, M_clav)[2]


def alcancar(arm, lado, alvo, normal=None, pose=None, peso_normal=0.08, iteracoes=900, escala_mao=1.0, evitar=(),
             raio=0.075, evitar_proprio=None, peso_x0=1e-5, so_semente=False):
    """Ângulos de braço, antebraço e mão que põem o centro da palma em `alvo` (mundo), com a palma virada para
    `normal` (mundo), perto dos ângulos que a pose já tem. `evitar`: superfícies (BVHTree, em mundo) que o braço
    contorna (o braço passa por fora do outro personagem, a `raio` do eixo do osso). Devolve os ângulos para GRAVAR
    no quadro: na hora do render o que vale é o número escrito, não este cálculo."""
    import bpy
    pose = pose or {}
    aplicar(arm, pose)
    bpy.context.view_layer.update()
    L = LADOS[lado]
    from mathutils import Matrix as _Mx
    S_mao = _Mx.Diagonal((escala_mao, escala_mao, escala_mao, 1.0))
    M_clav = arm.pose.bones[L + "Shoulder"].matrix.copy()
    auto = _tem_auto_clavicula(arm, pose)
    if auto:                                # a clavícula depende do braço: refaz para cada tentativa
        b_cl = arm.data.bones[L + "Shoulder"]
        pai_cl = b_cl.parent
        M_pai = arm.pose.bones[pai_cl.name].matrix.copy() @ (pai_cl.matrix_local.inverted() @ b_cl.matrix_local)
        base_cl = pose.get("juntas", {}).get(f"clavicula.{lado}")

        def m_clav(ang_braco):
            q = rotacao_local(arm, f"clavicula.{lado}", clavicula_auto(arm, lado, ang_braco, base_cl))
            return M_pai @ q.to_matrix().to_4x4()
    mw = arm.matrix_world
    p_loc, n_loc = palma_local(arm, lado)
    j = pose.get("juntas", {})
    x0 = list(j.get(f"braco.{lado}", [40, -20, 0])) + list(j.get(f"antebraco.{lado}", [60, 0, 0]))[::2] + \
        list(j.get(f"mao.{lado}", [0, 0, 0]))[:2]
    lim = [LIMITES["braco"][0], LIMITES["braco"][1], LIMITES["braco"][2], LIMITES["antebraco"][0],
           LIMITES["antebraco"][2], LIMITES["mao"][0], LIMITES["mao"][1]]

    def angs(x):
        x = [min(max(v, lo), hi) for v, (lo, hi) in zip(x, lim)]       # nunca fora da faixa anatômica
        return [x[0:3], [x[3], 0.0, x[4]], [x[5], x[6], 0.0]]

    def clav_de(x):
        return m_clav(angs(x)[0]) if auto else M_clav

    def custo(x):
        Mb, Ma, Mm = _fk_braco(arm, lado, angs(x), clav_de(x))
        M = Mm @ S_mao
        p = mw @ (M @ p_loc)
        c = (p - alvo).length_squared * 100.0
        if evitar:
            ombro, cot, pul = (mw @ m.translation for m in (Mb, Ma, Mm))
            amostras = [(ombro + (cot - ombro) * t, raio) for t in (0.35, 0.7, 1.0)] + \
                       [(cot + (pul - cot) * t, raio * (1.0 - 0.45 * t)) for t in (0.35, 0.7)]
            for bvh in evitar:
                for q, r in amostras:
                    loc, nor, _, d = bvh.find_nearest(q, 0.5)
                    if loc is None:
                        continue
                    sd = (q - loc).dot(nor)
                    if sd < r:
                        c += 40.0 * (r - sd) ** 2
        if evitar_proprio is not None:          # cotovelo e antebraço por fora do próprio tronco
            ombro, cot, pul = (mw @ m.translation for m in (Mb, Ma, Mm))
            for q in (cot, cot + (pul - cot) * 0.4):
                loc, nor, _, d = evitar_proprio.find_nearest(q, 0.5)
                if loc is not None:
                    sd = (q - loc).dot(nor)
                    if sd < 0.05:
                        c += 40.0 * (0.05 - sd) ** 2
        if normal is not None:
            n = (mw.to_3x3() @ (M.to_3x3() @ n_loc)).normalized()
            c += peso_normal * (1.0 - n.dot(normal))
        for v, a, (lo, hi) in zip(x, x0, lim):
            c += peso_x0 * (v - a) ** 2
            if abs(v - lo) < 3 or abs(v - hi) < 3:            # encostado no limite: solução torta
                c += 0.002
            if v < lo:
                c += 0.01 * (lo - v) ** 2
            if v > hi:
                c += 0.01 * (v - hi) ** 2
        return c
    def nelder_mead(x_ini):
        n = len(x_ini)
        simp = [list(x_ini)] + [[x_ini[k] + (15.0 if k == i else 0.0) for k in range(n)] for i in range(n)]
        vals = [custo(s_) for s_ in simp]
        for _ in range(iteracoes):
            ordem = sorted(range(n + 1), key=lambda k: vals[k])
            simp = [simp[k] for k in ordem]
            vals = [vals[k] for k in ordem]
            c = [sum(simp[k][i] for k in range(n)) / n for i in range(n)]
            xr = [c[i] + (c[i] - simp[-1][i]) for i in range(n)]
            fr = custo(xr)
            if fr < vals[0]:
                xe = [c[i] + 2 * (c[i] - simp[-1][i]) for i in range(n)]
                fe = custo(xe)
                simp[-1], vals[-1] = (xe, fe) if fe < fr else (xr, fr)
            elif fr < vals[-2]:
                simp[-1], vals[-1] = xr, fr
            else:
                xc = [c[i] + 0.5 * (simp[-1][i] - c[i]) for i in range(n)]
                fc = custo(xc)
                if fc < vals[-1]:
                    simp[-1], vals[-1] = xc, fc
                else:
                    for k in range(1, n + 1):
                        simp[k] = [simp[0][i] + 0.5 * (simp[k][i] - simp[0][i]) for i in range(n)]
                        vals[k] = custo(simp[k])
        return simp[0], vals[0]

    # várias partidas (o braço que contorna o outro personagem tem mais de um caminho; uma partida só trava)
    partidas = [list(x0), [60, 20, 0, 60, 0, 0, 0], [80, -10, 0, 30, 0, 0, 0], [40, 40, -30, 80, 0, 0, 0],
                [100, 10, 20, 20, 0, 0, 0], [70, 30, -40, 50, -30, 0, 0]]
    if so_semente:                              # pose pronta: a semente já está perto; variações pequenas dela
        partidas = [list(x0)] + [[v + d * k for v, d in zip(x0, (8, 8, 8, 10, 10, 0, 0))] for k in (-1, 1)]
    melhor = None
    for xi in partidas:
        xf, vf = nelder_mead(xi)
        if melhor is None or vf < melhor[1]:
            melhor = (xf, vf)
    simp = [melhor[0]]
    x = [min(max(v, lo), hi) for v, (lo, hi) in zip(simp[0], lim)]
    M = _fk_mao(arm, lado, angs(x), clav_de(x)) @ S_mao
    erro = ((mw @ (M @ p_loc)) - alvo).length
    a = angs([round(v, 1) for v in x])
    return {f"braco.{lado}": a[0], f"antebraco.{lado}": a[1], f"mao.{lado}": a[2]}, erro


def palma_mundo(arm, lado):
    L = LADOS[lado]
    pb = arm.pose.bones[L + "Hand"]
    p_loc, n_loc = palma_local(arm, lado)
    M = arm.matrix_world @ pb.matrix
    return M @ p_loc, (M.to_3x3() @ n_loc).normalized()


# ---------------------------------------------------------------- do esqueleto para o arquivo
def angulos_locais(arm, nome, q_local):
    """Inverso de rotacao_local: quatérnio local do osso -> [flexão, lado, giro] (graus)."""
    osso = osso_de(nome)
    A = quadro_anatomico(arm, osso)
    M = arm.data.bones[osso].matrix_local.to_3x3()
    R = A.transposed() @ (M @ q_local.to_matrix() @ M.transposed()) @ A
    e = R.to_euler("YZX")                      # R = Rx(f) Rz(l) Ry(g)
    sf, sl, sg = _sinais(nome)
    return [round(math.degrees(e.x) / sf, 2), round(math.degrees(e.z) / sl, 2), round(math.degrees(e.y) / sg, 2)]


def _q_visual(arm, osso):
    """Rotação local do osso como aparece (com IK e restrições), relativa ao descanso dentro do pai."""
    pb = arm.pose.bones[osso]
    b = arm.data.bones[osso]
    if b.parent is None:
        base = b.matrix_local
    else:
        base = arm.pose.bones[b.parent.name].matrix @ (b.parent.matrix_local.inverted() @ b.matrix_local)
    return (base.inverted() @ pb.matrix).to_quaternion()


def ler_pose(arm, com_dedos=True):
    """A pose que está no esqueleto agora (manipulada à mão, com IK ou não) no formato dos arquivos de plano:
    {"juntas": {...}, "rosto": {...}, "quadril_pos": [...]}. Desfaz o que o aplicar faz sozinho (clavícula
    automática, giro espalhado no antebraço) para que aplicar(ler_pose()) devolva a mesma pose."""
    juntas = {}
    nomes = list(CORPO) + [f"{m}.{l}" for m in MEMBROS for l in LADOS]
    if com_dedos:
        nomes += [f"{d}{k}.{l}" for d in DEDOS for k in (1, 2, 3) for l in LADOS]
    for nome in nomes:
        try:
            osso = osso_de(nome)
        except KeyError:
            continue
        if osso not in arm.pose.bones:
            continue
        juntas[nome] = angulos_locais(arm, nome, _q_visual(arm, osso))
    for lado, L in LADOS.items():
        # giro espalhado: o osso de giro guarda metade do giro; a mão traz 80% a mais em volta do antebraço
        if L + "ForeArmTwist" in arm.pose.bones and f"antebraco.{lado}" in juntas:
            qt = _q_visual(arm, L + "ForeArmTwist")
            t = math.degrees(2 * math.atan2(qt.y, qt.w)) if abs(qt.w) > 1e-6 else 0.0
            if abs(t) > 0.05:
                sg = _sinais(f"antebraco.{lado}")[2]
                g = t / (0.5 * sg)
                fa = juntas[f"antebraco.{lado}"]
                juntas[f"antebraco.{lado}"] = [fa[0], fa[1], round(g, 2)]
                bf, bm = arm.data.bones[L + "ForeArm"], arm.data.bones[L + "Hand"]
                eixo = bm.matrix_local.to_3x3().transposed() @ (bf.tail_local - bf.head_local).normalized()
                q_add = Quaternion(eixo.normalized(), math.radians(sg * 0.8 * g))
                juntas[f"mao.{lado}"] = angulos_locais(arm, f"mao.{lado}", q_add.inverted() @ _q_visual(arm, L + "Hand"))
        if _tem_auto_clavicula(arm, {}) and f"braco.{lado}" in juntas and f"clavicula.{lado}" in juntas:
            auto = clavicula_auto(arm, lado, juntas[f"braco.{lado}"], [0, 0, 0])
            c = juntas[f"clavicula.{lado}"]
            juntas[f"clavicula.{lado}"] = [round(c[0] - auto[0], 2), round(c[1] - auto[1], 2), c[2]]
    saida = {"juntas": juntas}
    pr = arm.pose.bones.get("controle_rosto")
    if pr is not None:
        saida["rosto"] = {"olhar": [float(pr.get("olhar_x", 0)), float(pr.get("olhar_y", 0))],
                          "piscar": float(pr.get("piscar", 0)), "boca": int(pr.get("boca", 0)),
                          "sobrancelha": int(pr.get("sobrancelha", 0)), "palpebra": int(pr.get("palpebra", 0))}
    return saida

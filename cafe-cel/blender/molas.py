"""Acompanhamento do corpo (overlap / follow-through) por mola amortecida, como "wiggle bones":
a ponta de cada osso escolhido persegue a ponta da pose animada com mola; o osso gira para a ponta com mola.
O quadril lidera; a cabeça, o pescoço e os antebraços chegam depois, passam um pouco e assentam.

    tab = molas.simular(cena, arm, tempos, MOLAS)   # tempos: tempo da ação em cada quadro de saída
    ...no quadro i, depois de cena.frame_set(...):  molas.aplicar(arm, tab[i])
"""
import bpy
from mathutils import Vector

# osso: (rigidez, amortecimento). Mais rigidez = chega antes; menos amortecimento = passa mais do ponto.
MOLAS = {
    "Spine": (520.0, 30.0),
    "neck": (380.0, 24.0),
    "Head": (260.0, 18.0),
    "LeftForeArm": (300.0, 16.0),
    "RightForeArm": (300.0, 16.0),
    "LeftHand": (240.0, 14.0),
    "RightHand": (240.0, 14.0),
}


def _ir(cena, t):
    cena.frame_set(int(t), subframe=t - int(t))
    bpy.context.view_layer.update()


def simular(cena, arm, tempos, molas=MOLAS, fps=24.0, raiz=None, trilha=None, alavanca=0.6):
    """Roda a mola do primeiro ao último quadro e devolve, por quadro, o giro extra (Quaternion no espaço do
    esqueleto) de cada osso. trilha: posição do objeto raiz por quadro, se ele anda (a mola sente o deslocamento)."""
    dt = 1.0 / fps
    ordem = [pb.name for pb in arm.pose.bones if pb.name in molas]      # pais antes dos filhos
    estado = {}
    tab = []
    for i, t in enumerate(tempos):
        if raiz is not None and trilha is not None:
            raiz.location = trilha[i]
        _ir(cena, t)
        mw = arm.matrix_world
        giros = {}
        for nome in ordem:
            pb = arm.pose.bones[nome]
            cab = mw @ pb.head
            alvo = cab + ((mw @ pb.tail) - cab).normalized() * alavanca   # ponta a 60 cm: não depende do osso
            if nome not in estado:
                estado[nome] = [alvo.copy(), Vector((0, 0, 0))]
            x, v = estado[nome]
            k, c = molas[nome]
            acc = (alvo - x) * k - v * c
            v = v + acc * dt
            x = x + v * dt
            # mantém o comprimento do osso
            x = cab + (x - cab).normalized() * (alvo - cab).length
            estado[nome] = [x, v]
            q_mundo = (alvo - cab).rotation_difference(x - cab)
            giros[nome] = (mw.to_quaternion().inverted() @ q_mundo @ mw.to_quaternion())
        tab.append(giros)
    return tab


def aplicar(arm, giros):
    """Soma o giro da mola na pose atual (chamar depois do frame_set de cada quadro)."""
    for pb in arm.pose.bones:
        q = giros.get(pb.name)
        if q is None:
            continue
        m = pb.matrix.copy()
        cab = m.translation.copy()
        rot = (q @ m.to_quaternion()).to_matrix().to_4x4()
        rot.translation = cab
        esc = m.to_scale()
        for k in range(3):
            rot.col[k][:3] = (Vector(rot.col[k][:3]) * esc[k])[:]
        pb.matrix = rot
        bpy.context.view_layer.update()


def simular_com(arm, n, por_pose, molas=MOLAS, fps=24.0, passos=4, alavanca=0.6):
    """Como simular(), mas a pose de cada quadro vem de uma função (pose feita por código, sem ação):
    por_pose(i) deixa o esqueleto na pose do quadro i. Cada quadro é dividido em `passos` (mola dura fica estável).
    A ponta que a mola persegue fica a `alavanca` metros na direção do osso: o efeito não depende do comprimento do
    osso (osso curto + subida rápida virava giro enorme; osso de 25 m do glTF não mexia nada)."""
    dt = 1.0 / fps / passos
    ordem = [pb.name for pb in arm.pose.bones if pb.name in molas]
    estado, tab, antes = {}, [], {}
    for i in range(n):
        por_pose(i)
        bpy.context.view_layer.update()
        mw = arm.matrix_world
        giros = {}
        for nome in ordem:
            pb = arm.pose.bones[nome]
            cab, cauda = mw @ pb.head, mw @ pb.tail
            alvo = cab + (cauda - cab).normalized() * alavanca
            if nome not in estado:
                estado[nome] = [alvo.copy(), Vector((0, 0, 0))]
                antes[nome] = (cab.copy(), alvo.copy())
            x, v = estado[nome]
            k, c = molas[nome]
            cab0, alvo0 = antes[nome]
            for p in range(1, passos + 1):
                u = p / passos
                cab_p, alvo_p = cab0.lerp(cab, u), alvo0.lerp(alvo, u)
                v = v + ((alvo_p - x) * k - v * c) * dt
                x = x + v * dt
                x = cab_p + (x - cab_p).normalized() * (alvo_p - cab_p).length
            antes[nome] = (cab.copy(), alvo.copy())
            estado[nome] = [x, v]
            q_mundo = (alvo - cab).rotation_difference(x - cab)
            giros[nome] = (mw.to_quaternion().inverted() @ q_mundo @ mw.to_quaternion())
        tab.append(giros)
    return tab

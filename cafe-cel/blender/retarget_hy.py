"""Passa um movimento gerado por texto (HY-Motion 1.0, esqueleto SMPL-H em FBX) para o rig do Meshy.

Retarget por direção: cada osso do Meshy aponta para onde aponta o segmento correspondente do SMPL, então a diferença
de pose de descanso (T no SMPL, A no Meshy) e de proporção (o policial é baixo e largo) não atrapalha. Quadril e coluna
usam um referencial inteiro (cima + linha do quadril/ombro) para guardar o giro; pescoço e cabeça usam o giro relativo
ao descanso. A altura do quadril é escalada pelo tamanho da perna e corrigida a cada quadro para o pé mais baixo ficar
no chão.

    fonte = Fonte(cena, "movimento_gerado/hy_agarrar_2.fbx", espelhar=True, quadro_frente=70)
    J = fonte.juntas(t)                    # t = quadro da fonte (30 q/s), aceita fração
    aplicar(arm, J, ancora, escala)        # ancora: onde fica o quadril (mundo) no quadro de referência
"""
import math

import bpy
from mathutils import Matrix, Vector

# osso do Meshy: (junta de onde sai, junta para onde aponta) no SMPL-H
SEGMENTOS = {
    "LeftShoulder": ("L_Collar", "L_Shoulder"),
    "LeftArm": ("L_Shoulder", "L_Elbow"),
    "LeftForeArm": ("L_Elbow", "L_Wrist"),
    "LeftHand": ("L_Wrist", "L_Middle1"),
    "RightShoulder": ("R_Collar", "R_Shoulder"),
    "RightArm": ("R_Shoulder", "R_Elbow"),
    "RightForeArm": ("R_Elbow", "R_Wrist"),
    "RightHand": ("R_Wrist", "R_Middle1"),
    "LeftUpLeg": ("L_Hip", "L_Knee"),
    "LeftLeg": ("L_Knee", "L_Ankle"),
    "LeftFoot": ("L_Ankle", "L_Foot"),
    "RightUpLeg": ("R_Hip", "R_Knee"),
    "RightLeg": ("R_Knee", "R_Ankle"),
    "RightFoot": ("R_Ankle", "R_Foot"),
}
# coluna: (de, para, peso do ombro na linha de lado: 0 = quadril, 1 = ombro)
COLUNA = {
    "Spine02": ("Spine1", "Spine2", 0.25),
    "Spine01": ("Spine2", "Spine3", 0.6),
    "Spine": ("Spine3", "Neck", 1.0),
}
GIRO_RELATIVO = ("neck", "Head")
FONTE_GIRO = {"neck": "Neck", "Head": "Head"}
PES = ("LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase")


def _trocar_lado(nome):
    if nome.startswith("L_"):
        return "R_" + nome[2:]
    if nome.startswith("R_"):
        return "L_" + nome[2:]
    return nome


def _referencial(cima, lado):
    y = cima.normalized()
    x = (lado - y * lado.dot(y)).normalized()
    z = x.cross(y)
    return Matrix((x, y, z)).transposed()          # colunas x, y, z


class Fonte:
    def __init__(self, cena, caminho, espelhar=True, quadro_frente=70, travar_rumo=False, direcao=None):
        antes = set(bpy.data.objects)
        fps = cena.render.fps
        bpy.ops.import_scene.fbx(filepath=caminho)
        cena.render.fps = fps
        novos = [o for o in bpy.data.objects if o not in antes]
        self.arm = next(o for o in novos if o.type == "ARMATURE")
        for o in novos:
            if o is not self.arm:
                bpy.data.objects.remove(o)
        self.arm.hide_render = True
        self.arm.hide_viewport = False
        self.cena = cena
        self.espelhar = espelhar
        self.acao = self.arm.animation_data.action
        # giro de descanso de pescoço e cabeça (mundo), para o giro relativo
        self.descanso = {}
        for n in FONTE_GIRO.values():
            b = self.arm.data.bones[n]
            self.descanso[n] = (self.arm.matrix_world.to_3x3().normalized() @ b.matrix_local.to_3x3()).normalized()
        # para onde a fonte olha no quadro de referência: gira tudo para esse olhar virar -y
        J = self._cru(quadro_frente)
        lado = (J["L_Hip"] - J["R_Hip"]) + (J["L_Shoulder"] - J["R_Shoulder"])
        frente = lado.cross(Vector((0, 0, 1)))
        frente.z = 0
        ang = math.atan2(frente.y, frente.x) - math.atan2(-1.0, 0.0)
        self.giro = Matrix.Rotation(-ang, 3, "Z")
        self.giro_ang = -ang
        pernas = []
        for s in ("L_", "R_"):
            pernas.append((J[s + "Hip"] - J[s + "Knee"]).length + (J[s + "Knee"] - J[s + "Ankle"]).length)
        self.perna = sum(pernas) / 2
        # rumo travado: a fonte anda na diagonal; tira a guinada lenta do quadril (média de 17 quadros) para o
        # personagem ficar de frente para onde a cena pede, mantendo o balanço do quadril na passada
        self.travar_rumo = travar_rumo
        f0, f1 = int(self.acao.frame_range[0]), int(self.acao.frame_range[1])
        cru = {}
        for f in range(f0, f1 + 1):
            Jf = self._cru(f)
            lado = Jf["L_Hip"] - Jf["R_Hip"]
            fr = lado.cross(Vector((0, 0, 1)))
            cru[f] = math.atan2(fr.y, fr.x) - math.atan2(-1.0, 0.0)
        self.rumo = {}
        for f in cru:
            viz = [cru[g] for g in range(f - 8, f + 9) if g in cru]
            self.rumo[f] = math.atan2(sum(math.sin(a) for a in viz), sum(math.cos(a) for a in viz))
        self.f0, self.f1 = f0, f1
        ang_d = 0.0
        if direcao is not None:
            ang_d = math.atan2(direcao.y, direcao.x) - math.atan2(-1.0, 0.0)
        self.D = Matrix.Rotation(ang_d, 3, "Z")
        print(f"[retarget] fonte {caminho}: virada {math.degrees(-ang):.1f} graus, perna {self.perna:.3f} m, "
              f"espelhada={espelhar}, rumo travado={travar_rumo}, direção {math.degrees(ang_d):.1f} graus")

    def quadril(self, t, t_ref):
        """Quanto o quadril andou de t_ref até t, já no rumo da cena (a fonte anda na diagonal; aqui vira frente)."""
        pa, pb_ = self._cru(t_ref)["Pelvis"], self._cru(t)["Pelvis"]
        Rz = Matrix.Rotation(-self._rumo_em(t_ref), 3, "Z") if self.travar_rumo else self.giro
        E = Matrix(((-1, 0, 0), (0, 1, 0), (0, 0, 1))) if self.espelhar else Matrix.Identity(3)
        return self.D @ E @ Rz @ (pb_ - pa)

    def _rumo_em(self, t):
        a = int(math.floor(t))
        a = min(max(a, self.f0), self.f1)
        b = min(a + 1, self.f1)
        u = min(max(t - a, 0.0), 1.0)
        ra, rb = self.rumo[a], self.rumo[b]
        d = math.atan2(math.sin(rb - ra), math.cos(rb - ra))
        return ra + d * u

    def _ir(self, t):
        self.cena.frame_set(int(t), subframe=t - int(t))

    def _cru(self, t):
        self._ir(t)
        bpy.context.view_layer.update()
        mw = self.arm.matrix_world
        return {pb.name: mw @ pb.head for pb in self.arm.pose.bones}

    def juntas(self, t):
        """Posições (mundo, já viradas para -y e espelhadas) e giros de pescoço/cabeça no quadro t da fonte."""
        self._ir(t)
        bpy.context.view_layer.update()
        mw = self.arm.matrix_world
        rot_mw = mw.to_3x3().normalized()
        E = Matrix(((-1, 0, 0), (0, 1, 0), (0, 0, 1))) if self.espelhar else Matrix.Identity(3)
        Rz = Matrix.Rotation(-self._rumo_em(t), 3, "Z") if self.travar_rumo else self.giro
        pel = mw @ self.arm.pose.bones["Pelvis"].head
        J = {}
        for pb in self.arm.pose.bones:
            p = self.D @ E @ (Rz @ ((mw @ pb.head) - pel) + pel)
            nome = _trocar_lado(pb.name) if self.espelhar else pb.name
            J[nome] = p
        giros = {}
        for n in FONTE_GIRO.values():
            pb = self.arm.pose.bones[n]
            R = (rot_mw @ pb.matrix.to_3x3()).normalized()
            delta = R @ self.descanso[n].inverted()
            giros[n] = (self.D @ E @ Rz @ delta @ E).normalized()   # virar: R delta; espelhar um giro: E R E
        J["_giros"] = giros
        return J


def _descanso_alvo(arm):
    return {b.name: b.matrix_local.copy() for b in arm.data.bones}


def perna_alvo(arm):
    mw = arm.matrix_world
    b = arm.data.bones
    tot = 0
    for s in ("Left", "Right"):
        tot += ((mw @ b[s + "UpLeg"].head_local) - (mw @ b[s + "Leg"].head_local)).length
        tot += ((mw @ b[s + "Leg"].head_local) - (mw @ b[s + "Foot"].head_local)).length
    return tot / 2


def aplicar(arm, J, J_ancora, ancora, escala, amortecer_xy=1.0, chao_pe=None):
    """Põe o esqueleto do Meshy na pose das juntas J.
    ancora: posição (mundo) do quadril quando a fonte está em J_ancora; o quadril anda escala x (J - J_ancora).
    chao_pe: altura (mundo) da cabeça do osso do pé no descanso; se dada, o pé mais baixo fica nela."""
    mw = arm.matrix_world
    M3 = mw.to_3x3()
    M3i = M3.inverted()
    mwi = mw.inverted()
    rest = _descanso_alvo(arm)

    def dir_arm(v):
        return (M3i @ v).normalized()

    giros = J["_giros"]
    pos_arm = {}            # matriz no espaço do esqueleto, por osso, já posta

    # quadril: referencial cima (Pelvis -> Spine1) + linha do quadril
    d = J["Pelvis"] - J_ancora["Pelvis"]
    d = Vector((d.x * amortecer_xy, d.y * amortecer_xy, d.z)) * escala
    p_quadril_mundo = ancora + d
    F_src = _referencial(dir_arm(J["Spine1"] - J["Pelvis"]), dir_arm(J["L_Hip"] - J["R_Hip"]))
    rb = rest["Hips"].to_3x3()
    lado_t = (rest["LeftUpLeg"].translation - rest["RightUpLeg"].translation)
    cima_t = rest["Spine02"].translation - rest["Hips"].translation
    if cima_t.length < 1e-6:
        cima_t = rb.col[1]
    F_tgt = _referencial(cima_t, lado_t)
    R = F_src @ F_tgt.inverted()
    m = (R @ rb).to_4x4()
    m.translation = mwi @ p_quadril_mundo
    pos_arm["Hips"] = m

    ordem = [b for b in arm.data.bones]                 # pais antes dos filhos
    for b in ordem:
        if b.name == "Hips":
            continue
        pai = b.parent
        if pai is None or pai.name not in pos_arm:
            continue
        # matriz do osso com giro zero, carregado pelo pai já posto
        m0 = pos_arm[pai.name] @ (rest[pai.name].inverted() @ rest[b.name])
        rot0 = m0.to_3x3()
        if b.name in COLUNA:
            a, c, w = COLUNA[b.name]
            lado = (J["L_Hip"] - J["R_Hip"]) * (1 - w) + (J["L_Shoulder"] - J["R_Shoulder"]) * w
            F_src = _referencial(dir_arm(J[c] - J[a]), dir_arm(lado))
            # o referencial do osso posto com giro zero, na mesma convenção
            lado_t = (rest["LeftUpLeg"].translation - rest["RightUpLeg"].translation) * (1 - w) + \
                     (rest["LeftArm"].translation - rest["RightArm"].translation) * w
            F_tgt = _referencial(rest[b.name].to_3x3().col[1], lado_t)
            Rb = F_src @ F_tgt.inverted()
            nova = Rb @ rest[b.name].to_3x3()
        elif b.name in GIRO_RELATIVO:
            G = giros[FONTE_GIRO[b.name]]
            Rw = mw.to_3x3().normalized()
            nova_mundo = G @ (Rw @ rest[b.name].to_3x3())
            nova = (Rw.inverted() @ nova_mundo)
        elif b.name in SEGMENTOS:
            a, c = SEGMENTOS[b.name]
            alvo = dir_arm(J[c] - J[a])
            atual = rot0.col[1].normalized()
            q = atual.rotation_difference(alvo)
            nova = q.to_matrix() @ rot0
        else:
            nova = rot0
        m = nova.normalized().to_4x4()
        m.translation = m0.translation
        pos_arm[b.name] = m

    # pé no chão: desce/sobe o quadril para o pé mais baixo ficar na altura de descanso
    if chao_pe is not None:
        zmin = min((mw @ pos_arm[n].translation).z for n in ("LeftFoot", "RightFoot") if n in pos_arm)
        dz_mundo = chao_pe - zmin
        dz_arm = M3i @ Vector((0, 0, dz_mundo))
        for n in pos_arm:
            pos_arm[n].translation += dz_arm

    # escreve como pose local (matrix_basis) de cada osso
    for b in ordem:
        if b.name not in pos_arm:
            continue
        pb = arm.pose.bones[b.name]
        pb.rotation_mode = "QUATERNION"
        if b.parent is None:
            basis = rest[b.name].inverted() @ pos_arm[b.name]
        else:
            basis = (rest[b.parent.name].inverted() @ rest[b.name]).inverted() @ pos_arm[b.parent.name].inverted() \
                @ pos_arm[b.name]
        loc, rot, _ = basis.decompose()
        pb.location = loc
        pb.rotation_quaternion = rot
        pb.scale = (1, 1, 1)
    return pos_arm


def _P():
    import plano_policial
    return plano_policial


def encurtar_ossos(arm):
    """O glTF do Meshy chega com ossos de dezenas de metros (só a direção vale). IK e molas usam o comprimento:
    cada osso passa a terminar na cabeça do filho que está na mesma linha, sem mudar a direção (a pele não muda)."""
    vl = bpy.context.view_layer
    antes = vl.objects.active
    vl.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for eb in arm.data.edit_bones:
        d = eb.tail - eb.head
        if d.length < 1e-6:
            continue
        d.normalize()
        comp = None
        for f in eb.children:
            v = f.head - eb.head
            if v.length > 1e-4 and v.normalized().dot(d) > 0.9:
                comp = v.dot(d) if comp is None else min(comp, v.dot(d))
        if comp is None:
            comp = min((eb.tail - eb.head).length, 8.0)      # ponta (mão, pé, cabeça): uns 8 cm
        rolo = eb.roll
        eb.tail = eb.head + d * comp
        eb.roll = rolo
    bpy.ops.object.mode_set(mode="OBJECT")
    vl.objects.active = antes


def preparar_alvo(cena, glb, col=None):
    raiz, arm, acao, col, malhas = _P().trazer_policial(cena, glb, col)
    encurtar_ossos(arm)
    if arm.animation_data:
        arm.animation_data.action = None
        for tr in list(arm.animation_data.nla_tracks):
            arm.animation_data.nla_tracks.remove(tr)
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
    bpy.context.view_layer.update()
    cab, frente = _P()._osso(arm, "Head"), _P()._osso(arm, "headfront")
    v = (arm.matrix_world @ frente.head_local) - (arm.matrix_world @ cab.head_local)
    raiz.rotation_euler.z += math.atan2(-1.0, 0.0) - math.atan2(v.y, v.x)
    bpy.context.view_layer.update()
    raiz.location.z -= _P()._pe_mais_baixo(cena, malhas)
    bpy.context.view_layer.update()
    return raiz, arm, col, malhas


def chao_do_pe(arm):
    mw = arm.matrix_world
    return min((mw @ arm.data.bones[n].head_local).z for n in ("LeftFoot", "RightFoot"))

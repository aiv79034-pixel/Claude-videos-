"""Câmera sempre em movimento (base de animação), com enquadramento automático para o vertical 9:16.

Cada tomada tem: tamanho (pela altura do personagem principal), ângulo em volta dele (regra dos 180°: todas do mesmo
lado), altura, movimento e a lista do que TEM de aparecer (cabeças, mãos). `enquadrar` confere em vários quadros da
tomada se tudo está dentro da área segura e, se não está, afasta a câmera e recentraliza até caber — sem ninguém
apontar o problema.

Regra do vertical: o quadro é estreito (37° de abertura horizontal numa 30 mm). Dois personagens só cabem juntos se
estão um atrás do outro em relação à câmera; de lado, um sai. Por isso o plano a dois é "em profundidade": a câmera
olha ao longo da linha entre eles (como na referência: o menino na frente, o policial atrás).

Tamanhos (fração da altura do personagem principal que cabe na altura do quadro):
    geral 1.35   americano 0.70   medio 0.48   close 0.24
Movimentos: aproxima, afasta, contorna (arco de 16°), desliza (0,35 m de lado), sobe (0,3 m), segue.
"""
import math

from mathutils import Vector

Z = Vector((0, 0, 1))
TAMANHOS = {"geral": 1.35, "americano": 0.70, "medio": 0.48, "close": 0.24}


def _liso(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


class Tomada:
    def __init__(self, ini, fim, tamanho, alvo, altura_ref, angulo=-30.0, altura=0.0, movimento="aproxima",
                 lente=40.0, intensidade=1.0, frente=Vector((0, -1, 0)), mostrar=()):
        """`alvo(q)`: ponto do personagem principal (olhos num close, peito num geral), em mundo.
        `altura_ref`: altura desse personagem (m). `angulo`: em volta dele a partir de onde ele olha (`frente`);
        negativo = lado direito dele. `mostrar`: funções q -> ponto que têm de aparecer no quadro."""
        self.ini, self.fim = ini, fim
        self.tamanho, self.alvo, self.href = tamanho, alvo, altura_ref
        self.angulo, self.altura, self.movimento = angulo, altura, movimento
        self.lente, self.k = lente, intensidade
        self.frente = frente.normalized()
        self.mostrar = list(mostrar)
        self.mult = 1.0                       # o enquadramento automático aumenta a distância
        self.desloc = Vector()                # e recentraliza o alvo
        self.notas = []

    def contem(self, q):
        return self.ini <= q < self.fim

    def em(self, q):
        u = _liso((q - self.ini) / max(self.fim - self.ini - 1, 1))
        vfov = 2 * math.atan(18.0 / self.lente)
        h = TAMANHOS[self.tamanho] * self.href
        dist = h / (2 * math.tan(vfov / 2)) * self.mult
        ang = math.radians(self.angulo)
        alt, lado_x, k = self.altura, 0.0, self.k
        if self.movimento == "aproxima":
            dist *= 1.0 - 0.18 * k * u
        elif self.movimento == "afasta":
            dist *= 0.85 + 0.18 * k * u
        elif self.movimento == "contorna":
            ang += math.radians(16 * k) * (u - 0.5)
        elif self.movimento == "desliza":
            lado_x = 0.35 * k * (u - 0.5)
        elif self.movimento == "sobe":
            alt += 0.30 * k * (u - 0.3)
        sujeito = self.alvo(q) + self.desloc
        f = self.frente
        lateral = Z.cross(f)
        direcao = f * math.cos(ang) + lateral * math.sin(ang)
        pos = sujeito + direcao * dist + Z * alt + direcao.cross(Z) * lado_x
        olha = sujeito - Z * (h * 0.15)       # o ponto principal no terço de cima
        t = q / 24.0
        pos += Vector((0.0015 * math.sin(2 * math.pi * 0.7 * t + 0.3), 0.001 * math.sin(2 * math.pi * 0.5 * t),
                       0.0012 * math.sin(2 * math.pi * 0.9 * t + 1.1)))
        return pos, olha, self.lente


def em(tomadas, q):
    for t in tomadas:
        if t.contem(q):
            return t.em(q)
    return tomadas[-1].em(q)


def enquadrar(tomada, cena, cam, por_quadro, margem=(0.10, 0.07), voltas=25):
    """Confere o que tem de aparecer em 3 quadros da tomada (começo, meio, fim) e, se algo sai da área segura,
    recentraliza o alvo na direção do que saiu e afasta 7% por volta. `por_quadro(q)` põe a cena no quadro q."""
    from bpy_extras.object_utils import world_to_camera_view
    import bpy
    amostras = [tomada.ini, (tomada.ini + tomada.fim) // 2, tomada.fim - 1]
    mx, my = margem
    for volta in range(voltas):
        fora_total, puxa = 0, Vector()
        for q in amostras:
            por_quadro(q)
            pos, olha, lente = tomada.em(q)
            cam.location = pos
            cam.rotation_mode = "XYZ"
            cam.rotation_euler = (olha - pos).to_track_quat("-Z", "Y").to_euler()
            cam.data.lens = lente
            bpy.context.view_layer.update()
            for f in tomada.mostrar:
                p = f(q)
                v = world_to_camera_view(cena, cam, p)
                if v.z <= 0 or not (mx < v.x < 1 - mx and my < v.y < 1 - my):
                    fora_total += 1
                    puxa += (p - (tomada.alvo(q) + tomada.desloc)) * 0.25
        if fora_total == 0:
            if volta:
                tomada.notas.append(f"enquadramento: afastou {int((tomada.mult - 1) * 100)}% e recentralizou "
                                    f"{tomada.desloc.length * 100:.0f} cm até tudo caber")
            return True
        tomada.desloc += puxa / max(fora_total, 1)
        tomada.mult *= 1.07
    tomada.notas.append("enquadramento: não coube tudo mesmo afastando; rever o ângulo")
    return False

"""API para manipular os personagens do Levi (e qualquer rig da base) por código, num plano.

    import personagem as PG
    j = PG.Personagem(cena, colecao, "jacob")            # base_anim/levi_jacob.blend, na altura do elenco, com rosto
    j.colocar((0.0, 2.0), rumo=0)                       # no chão, olhando para -Y (rumo em graus)
    j.pose("apontar.D")                                 # pose pronta (resolvida para o corpo dele)
    j.pose("parado", "apontar.D", t=0.4)                # meio-termo entre duas poses
    j.rosto(boca="a", sobrancelha="brava")              # expressão (o que não for dito volta ao neutro)
    j.olhar_para(outro.ponto("Head"))                   # pescoço + cabeça + pupilas viram para um ponto
    j.mao("D", fecha=0.8)                               # mão (fecha/abre/polegar) por cima da pose
    q = j.quadro()                                      # o quadro atual, pronto para o arquivo do plano
    j.aplicar_quadro(q)                                 # e de volta

Cada chamada escreve números no esqueleto: o que vai para o render é o que pose_quadro.aplicar põe (sem IK, sem
física). As poses prontas estão em poses_prontas.py; as expressões, em rosto.py (BOCAS, SOBRANCELHAS, PALPEBRAS).
"""
import copy
import math
import os

import bpy
from mathutils import Quaternion, Vector

import cena_base as CB
import pose_quadro as PQ
import poses_prontas as PP

# altura de cada um (m) e o arquivo da base
ELENCO = {
    "jacob": ("base_anim/levi_jacob.blend", 1.72),
    "cliente": ("base_anim/levi_cliente.blend", 1.60),
    "lenhador": ("base_anim/levi_lenhador.blend", 2.05),
    "levi": ("base_anim/levi_levi.blend", 1.70),
    "magro": ("base_anim/levi_magro.blend", 1.85),
    "velho": ("base_anim/levi_velho.blend", 1.50),
    # testes de 10 s da biblioteca do estilo (desenho_em_codigo/testes/)
    "picole_frank": ("base_anim/picole_frank.blend", 1.40),
    "picole_mae": ("base_anim/picole_mae.blend", 1.72),
    "micro_percy": ("base_anim/micro_percy.blend", 1.78),
    "micro_assistente": ("base_anim/micro_assistente.blend", 1.62),
    # curta de 30 s: O vidro que não estilhaça (desenho_em_codigo/vidro/)
    "vidro_edouard": ("base_anim/vidro_edouard.blend", 1.82),
    "vidro_henri": ("base_anim/vidro_henri.blend", 1.58),
    # comparação Opus x Neon (comparacao_opus_x_neon/vidro/): os mesmos dois, refeitos com os prompts do Neon
    "opus_edouard": ("base_anim/opus_edouard.blend", 1.82),
    "opus_henri": ("base_anim/opus_henri.blend", 1.58),
}
# (plugin) personagens novos sem mexer no código: blender/elenco.json = {"nome": ["base_anim/nome.blend", altura_m]}
_ELENCO_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "elenco.json")
if os.path.exists(_ELENCO_JSON):
    import json as _json
    ELENCO.update({k: tuple(v) for k, v in _json.load(open(_ELENCO_JSON)).items()})
# sombra do toon dos personagens novos (os do Levi têm a deles em cena_base): clara e fria, como a pele quase chapada
# da referência
SOMBRA_NOVOS = "#eceef6"          # (juiz 04/12: com #cfd3ea o rosto lia 3D pintado, com facetas lilás)


class Personagem:
    def __init__(self, cena, col, nome, altura=None, **kw):
        antes_das_maos = kw.pop("antes_das_maos", None)       # (v9) roda antes do corte da mão velha
        rig, alt = ELENCO.get(nome, (f"base_anim/{nome}.blend", None))
        if not nome.startswith("levi_") and nome not in ("jacob", "cliente", "lenhador", "levi", "magro", "velho"):
            kw.setdefault("sombra", SOMBRA_NOVOS)
        self.nome = nome
        self.ator = CB.Ator(cena, col, rig, nome, altura=altura or alt, **kw)
        self.arm, self.malha = self.ator.arm, self.ator.malha
        import mao_nova                               # (04/12) mão remodelada: palma e falanges limpas, presas aos ossos
        rosto_nome = os.path.splitext(os.path.basename(rig))[0]
        # (v9) quem mexe na malha por índice de vértice (a calça nova do lenhador) roda ANTES: o corte da mão velha
        # apaga vértices e os índices andam
        if antes_das_maos:
            antes_das_maos(self)
        self.maos = mao_nova.instalar(self.arm, self.malha, rosto_nome, col,
                                      sombra=kw.get("sombra") or ("#d2d5ea" if rosto_nome.startswith("levi_") else
                                                                  SOMBRA_NOVOS))
        if kw.get("sombra") == SOMBRA_NOVOS or nome in ("picole_frank", "picole_mae", "micro_percy", "micro_assistente"):
            import textura_chapada
            textura_chapada.trocar(self.malha, nome)       # elenco novo: a textura chapada (régua E2), se existir
            import os as _os
            if _os.environ.get("CONTRALUZ") == "1":
                textura_chapada.contraluz(self.malha)          # (em teste) faixa pêssego na borda acesa (régua E4)
        self._marcos = None
        self._cache = {}
        self.atual = {"juntas": {}, "maos": {}}
        self.expr = {}

    # ---- lugar
    def colocar(self, xy, rumo=0.0):
        self.ator.colocar(Vector((xy[0], xy[1], 0.0)), math.radians(rumo))
        self.ator.aterrar()

    @property
    def marcos(self):
        if self._marcos is None:
            self._marcos = PP.marcos(self.arm, self.malha)
        return self._marcos

    # ---- pose
    def resolvida(self, nome):
        if nome not in self._cache:
            loc, rot = self.arm.location.copy(), self.arm.rotation_quaternion.copy()
            self._cache[nome] = PP.resolver(self.arm, self.malha, nome, self.marcos)
            self.arm.location, self.arm.rotation_quaternion = loc, rot
        return copy.deepcopy(self._cache[nome])

    def pose(self, a, b=None, t=0.0):
        """Pose pronta (nome), pose escrita (dict) ou meio-termo entre duas (t de 0 a 1)."""
        pa = self.resolvida(a) if isinstance(a, str) else copy.deepcopy(a)
        if b is not None:
            pb = self.resolvida(b) if isinstance(b, str) else copy.deepcopy(b)
            pa = PP.misturar(pa, pb, t)
        self.atual = pa
        self.ator.aplicar(pa)
        if pa.get("rosto"):
            self.rosto(**pa["rosto"])
        self.ator.aterrar()
        return pa

    def mao(self, lado, fecha=None, abre=None, polegar=None):
        m = self.atual.setdefault("maos", {}).setdefault(lado, {})
        for k, v in (("fecha", fecha), ("abre", abre), ("polegar", polegar)):
            if v is not None:
                m[k] = v
        self.ator.aplicar(self.atual)

    # ---- rosto
    def rosto(self, olhar=(0.0, 0.0), piscar=0.0, boca=0, sobrancelha=0, palpebra=None):
        self.expr = {"olhar": tuple(olhar), "piscar": piscar, "boca": boca, "sobrancelha": sobrancelha,
                     "palpebra": palpebra}
        self.ator.rosto(self.expr)

    def olhar_para(self, alvo, cabeca=0.7):
        """Vira pescoço e cabeça para `alvo` (mundo) até o limite e põe o resto nas pupilas."""
        cab = self.ator.ponto("Head", 0.08)
        d = (Vector(alvo) - cab)
        inv = self.arm.matrix_world.to_3x3().normalized().inverted()
        dl = inv @ d                                     # no espaço do personagem (frente = -Y local do objeto)
        frente = -dl.y if abs(dl.y) > 1e-6 else 1e-6
        giro = math.degrees(math.atan2(dl.x, frente))   # + = para a esquerda dele
        incl = math.degrees(math.atan2(dl.z, math.hypot(dl.x, frente)))
        j = self.atual.setdefault("juntas", {})
        g_c = max(-45, min(45, giro * cabeca * 0.55))
        g_p = max(-45, min(45, giro * cabeca * 0.45))
        f = max(-30, min(30, -incl * cabeca))
        j["pescoco"] = [f * 0.4, 0.0, g_p]
        j["cabeca"] = [f * 0.6, 0.0, g_c]
        resto_g = giro - (g_c + g_p)
        resto_f = -incl - f
        self.ator.aplicar(self.atual)
        ex = dict(self.expr) if self.expr else {}
        ex["olhar"] = (max(-24, min(24, resto_g * 0.8)), max(-14, min(14, resto_f * 0.6)))   # + = esquerda dele
        self.rosto(**{k: v for k, v in ex.items()})

    # ---- quadro (para o arquivo do plano)
    def quadro(self):
        q = PQ.ler_pose(self.arm)
        q["raiz"] = {"pos": list(self.arm.location), "rumo_quat": list(self.arm.rotation_quaternion)}
        q["rosto"] = {k: (list(v) if isinstance(v, tuple) else v) for k, v in self.expr.items()}
        return q

    def aplicar_quadro(self, q):
        if "raiz" in q:
            self.arm.location = Vector(q["raiz"]["pos"])
            if "rumo_quat" in q["raiz"]:
                self.arm.rotation_mode = "QUATERNION"
                self.arm.rotation_quaternion = Quaternion(q["raiz"]["rumo_quat"])
        self.atual = {"juntas": q.get("juntas", {}), "maos": q.get("maos", {})}
        self.ator.aplicar(self.atual)
        if q.get("rosto"):
            self.rosto(**{k: (tuple(v) if k == "olhar" else v) for k, v in q["rosto"].items()})

    def ponto(self, osso, acima=0.0):
        return self.ator.ponto(osso, acima)

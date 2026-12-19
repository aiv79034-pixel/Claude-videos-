"""Motor de "O vidro que não estilhaça" refeito pelo Opus 5.5 (comparação com o Neon): cada grupo de opus_linha.py é
uma cena preparada (movimento, câmera, conferência) e renderizada sozinha, no mesmo molde do motor do projeto
(testes_filme.py: preparar / render / mascara / luz). A encenação, as câmeras e os objetos por quadro são nossos.

    blender --factory-startup -b -P opus_filme.py -- <grupo> preparar [pct]
    blender --factory-startup -b -P opus_filme.py -- <grupo> render a:b|q1,q2 [pct]
    blender --factory-startup -b -P opus_filme.py -- <grupo> mascara a:b [pct]
    blender --factory-startup -b -P opus_filme.py -- <grupo> luz a:b [pct]
    SEM_REVISAO=1 ... preparar      (sem a conferência longa; imprime as medidas)
Grupos: opus_acidente, opus_teste (pastas render_tripo/opus/<grupo>/). Montagem: opus_montar.py.

Princípio (regras 143-145, 156, 200-209 do catálogo): o objeto segue a mão MEDIDA no quadro preparado, nunca uma
animação à parte. Por isso os lugares do frasco (onde a mão esbarra, onde a mão o pega no chão, onde ele pousa) saem
das poses já preparadas (`_medidas_acidente`), e as câmeras de inserto miram esses pontos.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camera_plano as CP  # noqa: E402
import camera_viva as CV  # noqa: E402
import cena_base as CB  # noqa: E402
import kit_blender as K  # noqa: E402
import movimento as MV  # noqa: E402
import opus_cenario as OC  # noqa: E402
import cafe_linha as TL  # noqa: E402
import opus_objetos as OO  # noqa: E402
import pegada as PGd  # noqa: E402
import personagem as PG  # noqa: E402
import pose_quadro as PQ  # noqa: E402
import poses_prontas as PP  # noqa: E402
import revisar_animacao as RA  # noqa: E402

# (1.1) o exemplo reproduz o filme de 1.0 quadro a quadro: a transição quíntica, o acompanhamento por mola exata e o
# passe sem pulo (regras 538-541, 546-548) ficam desligados aqui. ANIM_NOVA=1 liga os três (comparação A×B na skill).
if not os.environ.get("ANIM_NOVA"):
    MV.TRANSICAO, MV.ACOMPANHAMENTO, MV.SEM_PULO = "classica", False, False

args = sys.argv[sys.argv.index("--") + 1:]
GRUPO, MODO = args[0], args[1]
FAIXA = args[2] if MODO in ("render", "mascara", "luz") else None
PCT = int(args[-1]) if args[-1].isdigit() else 40
G = TL.GRUPOS[GRUPO]
N = G["n"]
SAIDA = os.path.join(AQUI, "render_tripo", "cafe", GRUPO)
TOM = {t[3]: (t[1], t[2], t[0]) for t in G["tomadas"]}
local_de, mundo_de = PGd.local_de, PGd.mundo_de


def _liso(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def _chicote(cams, a, b, graus):
    """Passagem de chicote (régua E7): nos quadros [a, b) a mira sobe `graus[k]` (a montagem borra no sentido do
    movimento, opus_linha "borrao")."""
    for k, q in enumerate(range(a, b)):
        if q >= len(cams) or cams[q] is None:
            continue
        pos, olha = Vector(cams[q]["pos"]), Vector(cams[q]["olha"])
        d = olha - pos
        h = d.xy.length
        e = math.atan2(d.z, h) + math.radians(graus[k])
        L = d.length
        nd = Vector((d.x / h * math.cos(e) * L, d.y / h * math.cos(e) * L, math.sin(e) * L))
        cams[q]["olha"] = list(pos + nd)


def _tremor(cams, a, b, cm=1.4, graus=1.2, semente=5):
    """Tremor do impacto (o "tremor" da estrela cel): a câmera sacode forte no quadro do golpe e assenta em b-a
    quadros (seno amortecido nos dois eixos da tela)."""
    for q in range(a, min(b, len(cams))):
        c = cams[q]
        if c is None:
            continue
        u = (q - a) / max(b - a, 1)
        amp = (1 - u) ** 2
        pos, olha = Vector(c["pos"]), Vector(c["olha"])
        f = (olha - pos).normalized()
        dx = f.cross(Vector((0, 0, 1))).normalized()
        dy = dx.cross(f).normalized()
        s = math.sin(2 * math.pi * (q - a) / 3.0 + semente)
        s2 = math.cos(2 * math.pi * (q - a) / 2.5 + 2 * semente)
        dist = (olha - pos).length
        olha = olha + (dx * s * 0.6 + dy * s2) * math.tan(math.radians(graus)) * dist * amp
        pos = pos + (dx * s2 * 0.5 + dy * s) * cm / 100 * amp
        c["pos"], c["olha"] = list(pos), list(olha)


def expressao(a, q, ate=None, **rosto):
    a.camada(q, lambda qq, r=dict(rosto): {"rosto": r}, ate=ate)


def registrar(nome, juntas=None, maos=None, alcance=None, rosto=None, base="parado"):
    return PGd.registrar(nome, juntas=juntas, maos=maos, alcance=alcance, rosto=rosto, base=base)


def _sem_colisao(o):
    for x in [o] + list(o.children_recursive):
        x["sem_colisao"] = True


def _filhos(o):
    return [o] + list(o.children_recursive)


def _ir(ctx, q, objetos=True):
    """Põe a cena no quadro q (poses e, se pedido, objetos), para medir."""
    ctx["cmv"].aplicar(ctx["quadros"], q)
    bpy.context.view_layer.update()
    if objetos and "por_quadro" in E:
        E["por_quadro"](q, ctx, ctx.get("at"))
        bpy.context.view_layer.update()


def _cabeca(ctx, nome, q):
    """O meio do rosto de `nome` no quadro q (um pouco acima do osso da cabeça, para mirar o close)."""
    _ir(ctx, q, objetos=False)
    at = ctx["p"][nome].ator
    cab = at.ponto("Head")
    topo = at.ponto("head_end") if "head_end" in at.arm.pose.bones else cab + Vector((0, 0, 0.2))
    return cab + (topo - cab) * 0.35


def _frente(ctx, nome, q):
    _ir(ctx, q, objetos=False)
    fr = ctx["p"][nome].arm.matrix_world.to_3x3().normalized() @ Vector((0, -1, 0))
    fr.z = 0
    return fr.normalized()


def _pele_dentro(malha, obj, folga=0.0):
    """Vértices da pele (malha deformada) dentro da caixa de `obj` e a maior profundidade (cm) (regra 143)."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = malha.evaluated_get(dg).to_mesh()
    inv = obj.matrix_world.inverted()
    xs = [v.co for v in obj.data.vertices]
    lo = Vector((min(c.x for c in xs), min(c.y for c in xs), min(c.z for c in xs)))
    hi = Vector((max(c.x for c in xs), max(c.y for c in xs), max(c.z for c in xs)))
    n, prof = 0, 0.0
    mw = malha.matrix_world
    for v in me.vertices:
        c = inv @ (mw @ v.co)
        d = min(c.x - lo.x, hi.x - c.x, c.y - lo.y, hi.y - c.y, c.z - lo.z, hi.z - c.z)
        if d > folga:
            n += 1
            prof = max(prof, d)
    malha.evaluated_get(dg).to_mesh_clear()
    return n, prof * 100


def _slerp_dir(a, b, u):
    a, b = Vector(a).normalized(), Vector(b).normalized()
    return a.slerp(b, min(max(u, 0.0), 1.0)) if (a - b).length > 1e-6 else a


def _mat_dir(origem, z, x_ref):
    """Matriz com +Z = `z` e +X o mais perto de `x_ref` (ortogonalizado)."""
    z = Vector(z).normalized()
    x = Vector(x_ref) - z * Vector(x_ref).dot(z)
    if x.length < 1e-6:
        x = z.orthogonal()
    x.normalize()
    y = z.cross(x).normalized()
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = Vector(origem)
    return m


# ===================================================================== CENA 1: o acidente (T1-T7)
# Édouard atrás da bancada, de frente para a sala (rumo 0), escrevendo no caderno; o balão à esquerda dele (perto da
# ponta direita da bancada, para quem olha da sala) e o vidro de reagente na ponta. Ele estica a mão esquerda para o
# reagente com pressa e o dorso da mão bate no balão (q38): o balão tomba, rola devagar até a beira (enquanto o close
# mostra o susto) e cai no chão livre depois da ponta (q87). No T4 ele dá um passo até lá, agacha e pega o balão pelo
# gargalo com a esquerda (q160); no T5 vira para a janela e gira o balão na luz (a ideia); no T6 o macro mostra a
# película; no T7 ele pousa o balão na bancada (q316) e a câmera sobe no chicote.
ED_A = (0.62, 2.10)                  # atrás da bancada (borda de trás em y = 1,82), no meio do caderno; (4ª prévia)
#                                      mais perto da ponta: um passo só até o balão caído (com dois, o passo não
#                                      terminava antes do agachamento e ele parava dentro da quina da bancada)
ED_A2 = (1.05, 1.98)                 # depois do passo: além da quina da bancada (0,95; 1,82), perto do balão caído
# (3ª prévia) ele agacha na direção do passo (o balão para onde a mão chega, então não precisa girar: o giro no meio
# do agachamento embolava as pernas); RUMO_A2 = o rumo do passo, calculado em preparar
RUMO_LUZ = 0.0                       # T5/T6: de frente para a sala, a janela à direita dele (luz de lado no rosto)
RUMO_POUSA = -60.0                   # T7: a quina da bancada na frente e à esquerda dele (leitura cega v2: a mão
#                                      esquerda cruzava o corpo para pousar à direita)
CADERNO = (0.60, 1.58)               # meio da lombada (girado 180°: ele lê de frente)
REAGENTE = (0.915, 1.20)             # (revisor v2) na ponta, perto da beira da frente: fora da coluna do balão na tela              # (revisor v1) fora do caminho do balão rolando (estava dentro dele)
LINHA_ESCRITA = ((0.592, 1.600), (0.500, 1.600))   # a linha da página da direita que ele escreve (q2-q30)
Z_PAPEL = 0.92 + 0.0125
Q_ESCREVE = (2, 30)
Q_OLHA_REAGENTE, Q_ALCANCA, Q_ESBARRA = 27, 41, 38
Q_BORDA, Q_CHAO = 77, 87
Q_PASSO = 126                        # (revisor v1) o passo acaba antes do agachamento (pernas em X)
Q_PEGA = 160
Q_POUSA = 316
POUSO = (0.82, 1.70)                 # onde o balão é pousado na bancada no T7 (o centro, de pé)
POUSA_DZ = 0.050                     # correção medida da altura da pinça no pouso (o fundo no tampo)


def _giro_punho(q):
    """Quanto o punho esquerdo gira o balão (graus): vai e volta duas vezes no T5 e uma vez devagar no macro."""
    if q < 196:
        return 0.0
    if q < 252:
        env = min(1.0, (q - 196) / 8.0)
        return 24.0 * env * math.sin(2 * math.pi * (q - 196) / 28.0)
    return 24.0 * math.sin(2 * math.pi * (q - 252) / 92.0)


def _sem_traco(ctx, objs, ligar=True):
    """(100%, macro) as trincas vão para a coleção sem traço (efeitos): com o traço do cenário em volta de cada uma,
    a 100% elas viravam palitos pretos grossos no macro.
    (v3, regra 529) SÓ no macro T6 (acidente_por_quadro): a correção entrou depois do render das outras tomadas e só o
    T6 foi refeito; o v2 e a leitura cega viram T3, T4 e T5 com a trinca de traço grosso. Ligada no grupo todo, o render
    seguinte mudava três tomadas que ninguém revisou (no T4 a trinca fina some a 1080)."""
    ef = ctx["info"]["efeitos"]
    orig = ctx.setdefault("trincas_col", {})
    for o in objs:
        if o.name not in orig:
            orig[o.name] = [c_.name for c_ in o.users_collection]
        quer = [ef] if ligar else [bpy.data.collections[n] for n in orig[o.name]]
        if set(o.users_collection) == set(quer):
            continue
        for c_ in list(o.users_collection):
            c_.objects.unlink(o)
        for c_ in quer:
            c_.objects.link(o)


def acidente_objetos(ctx):
    col = ctx["col"]
    bz = ctx["info"]["marcas"]["bancada_z"]
    f = OO.frasco(col, "frasco")
    _sem_colisao(f["pai"])
    ctx["frasco"] = f
    _sem_traco(ctx, f["rachaduras"], ligar=False)        # (regra 529) guarda as coleções; liga só no T6
    c = OO.caderno(col, "caderno")
    c["pai"].location = (CADERNO[0], CADERNO[1], bz)
    c["pai"].rotation_euler = (0, 0, math.radians(180 + 4))
    _sem_colisao(c["pai"])
    ctx["caderno"] = c
    # a linha que ele escreve agora: cresce atrás da pena (regra 248: a tinta só onde o bico já passou)
    tinta = OO._m("linha_viva_tinta", "#1b1d33", "#2a2c48")
    lv = OO.P.caixa("linha_viva", (0, 0, 0), (1.0, 0.0022, 0.0006), tinta, col)
    lv["sem_colisao"] = True
    ctx["linha_viva"] = lv
    pen = OO.caneta(col, "caneta")
    _sem_colisao(pen["pai"])
    ctx["caneta"] = pen
    r = OO.frasco_reagente(col, "reagente")
    r["pai"].location = (REAGENTE[0], REAGENTE[1], bz)
    _sem_colisao(r["pai"])
    ctx["reagente"] = r
    est = OO.estrela(col, "estrela_chao", tam=0.075)
    OO.mostrar(est["pai"], False)
    ctx["estrela"] = est
    ctx["brilho"] = OO.OL.brilho(col, "brilho_frasco", tam=0.030)
    # vidraria nas prateleiras do fundo
    for k, z in enumerate((1.25 + 0.0175, 1.70 + 0.0175)):
        for o in OO.vidraria(col, (-2.10, OC.FUNDO - 0.20), z, n=7, semente=3 + k, nome=f"vidraria{k}"):
            _sem_colisao(o)


def acidente_roteiro(cmv, ctx):
    ed_p = ctx["p"]["opus_edouard"]
    ae = cmv.ator(ed_p, ED_A, rumo=0.0)
    bz = ctx["info"]["marcas"]["bancada_z"]
    L = lambda p: local_de(ED_A, 0.0, p)          # noqa: E731
    # ---- poses (corpo inteiro em toda chave: nada de "parado" no meio da ação de um braço)
    tronco_esc = {"coluna1": [9, 0, 0], "coluna2": [6, 0, 0], "pescoco": [4, 0, 0], "cabeca": [2, 0, 0]}
    apoio_E = {"local": L((0.67, 1.56, bz + 0.032)), "normal": [0, 0, -1], "peso_normal": 0.8}   # palma no caderno
    (x0, y0), (x1, y1) = LINHA_ESCRITA
    for k, (u, dz) in enumerate(((0.0, 0.006), (0.5, 0.025), (1.0, 0.035))):    # dz: medido (pena no papel)
        x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
        PGd.registrar_ponto(ed_p, ED_A, 0.0, f"a_escreve{k}", "D", L((x + 0.004, y - 0.006, Z_PAPEL + dz)),
                            pega="pinca", normal_local=[0.25, 0.35, -1.0], peso_normal=0.35, juntas=tronco_esc,
                            maos_extra={"E": {"pega": "apoio"}}, alcance_extra={"E": apoio_E})
    # o alcance com pressa: a mão esquerda aberta vai até o lado do reagente, passando pelo lugar do balão
    juntas_alc = {"coluna1": [16, 0, 0], "coluna2": [10, 0, 0], "peito": [0, 0, 12], "pescoco": [4, 0, 8],
                  "cabeca": [6, 0, 10], "clavicula.E": [0, 4, 0]}
    registrar("a_alcanca", juntas=juntas_alc, maos={"E": {"pega": "aberta"}, "D": {"pega": "pinca"}},
              alcance={"E": {"local": [0.07, -0.50, 1.00], "normal_local": [-0.2, 0.0, -1.0], "peso_normal": 0.4},
                       "D": {"local": L((x1 + 0.004, y1 + 0.028, Z_PAPEL + 0.03)), "normal_local": [0.25, 0.35, -1],
                             "peso_normal": 0.35}})
    # o susto: encolhe, as duas mãos sobem abertas (a caneta na direita), os ombros sobem
    # (revisor v1) o recuo da mão depois do esbarrão: ela toca e sai (esbarrão lê pela saída, regra 487)
    registrar("a_recua", juntas=juntas_alc, maos={"E": {"pega": "relaxada"}, "D": {"pega": "pinca"}},
              alcance={"E": {"local": [0.10, -0.38, 1.08], "normal_local": [-0.2, 0.0, -1.0], "peso_normal": 0.4},
                       "D": {"local": L((x1 + 0.004, y1 + 0.028, Z_PAPEL + 0.03)), "normal_local": [0.25, 0.35, -1],
                             "peso_normal": 0.35}})
    registrar("a_susto", juntas={"coluna1": [-2, 0, 0], "coluna2": [-5, 0, 0], "clavicula.E": [0, 9, 0],
                                 "clavicula.D": [0, 9, 0], "pescoco": [0, 0, 0], "cabeca": [-4, 0, 0]},
              maos={"E": {"pega": "aberta"}, "D": {"pega": "pinca"}},
              alcance={"E": {"local": [0.33, -0.24, 1.14], "normal_local": [0.35, -1, 0.15], "peso_normal": 0.4},
                       "D": {"local": [-0.33, -0.24, 1.14], "normal_local": [-0.35, -1, 0.15], "peso_normal": 0.4}})
    # vendo o balão rolar para a beira: o corpo inclina para lá, a mão esquerda meio esticada (não alcança)
    registrar("a_ve_rolar", juntas={"coluna1": [6, 0, 0], "coluna2": [4, -4, 0], "peito": [0, -3, 10],
                                    "clavicula.D": [0, 5, 0]},
              maos={"E": {"pega": "aberta"}, "D": {"pega": "pinca"}},
              alcance={"E": {"local": [0.22, -0.24, 1.22], "normal_local": [0.3, -1, -0.3], "peso_normal": 0.4},
                       "D": {"local": [-0.17, -0.26, 1.18], "normal_local": [-0.3, -1, 0.1], "peso_normal": 0.4}})
    # a careta antes do estouro: encolhe, ombros sobem, a mão direita (com a caneta) perto do peito
    # (3ª prévia: a mão esquerda subia na frente da boca, regra 33) as mãos ficam na altura do peito, abertas
    registrar("a_careta", juntas={"coluna1": [4, 0, 0], "coluna2": [2, 0, 0], "clavicula.E": [0, 11, 0],
                                  "clavicula.D": [0, 11, 0], "pescoco": [10, 0, 0], "cabeca": [8, 0, -6]},
              maos={"E": {"pega": "aberta"}, "D": {"pega": "pinca"}},
              alcance={"E": {"local": [0.30, -0.26, 1.00], "normal_local": [0.3, -1, 0.0], "peso_normal": 0.4},
                       "D": {"local": [-0.20, -0.24, 1.12], "normal_local": [-0.2, -1, 0.1], "peso_normal": 0.4}})
    # parado depois do estouro, a caneta já largada no caderno (fora de quadro, no inserto): braços soltos
    registrar("a_largou", juntas={"coluna1": [5, 0, 0], "pescoco": [10, 0, 0], "cabeca": [10, 0, 0],
                                  "braco.D": [8, -68, 0], "braco.E": [8, -68, 0]},
              maos={"E": {"pega": "relaxada"}, "D": {"pega": "relaxada"}})
    # agachado junto do balão (no referencial do passo: ED_A2, RUMO_A2); a mão esquerda no gargalo é medida depois
    # (o balão para onde a mão chega, _medidas_acidente)
    agach = {"coluna1": [24, 0, 0], "coluna2": [14, 0, 0], "peito": [4, 0, 0], "pescoco": [4, 0, 0],
             "cabeca": [4, 0, 0], "braco.D": [8, -50, 0], "antebraco.D": [30, 0, -75]}
    PGd.registrar_agachado(ed_p, "a_agachado_base", 74, juntas=agach,
                           maos={"E": {"pega": "aberta"}, "D": {"pega": "relaxada"}})
    # a pinça no gargalo, medida com o corpo agachado (registrar_ponto usa a pose, que desce a raiz: o alcance é
    # resolvido na altura certa; resolvido em pé, a mão parava 14 cm acima do chão)
    PGd.registrar_ponto(ed_p, ED_A, 0.0, "a_agachado", "E", [0.10, -0.40, 0.095], pega="pinca",
                        normal_local=[0.1, -0.2, -1.0], peso_normal=0.4, juntas=agach,
                        maos_extra={"D": {"pega": "relaxada"}}, base="a_agachado_base")
    ctx["pose_agachado"] = ed_p.resolvida("a_agachado")
    # (1ª prévia) de volta em pé, no lugar: senão TODAS as poses resolvidas depois saíam com a raiz baixa do
    # agachamento e as mãos subiam acima da cabeça (o susto, o balão erguido)
    ed_p.pose("parado")
    ed_p.colocar(ED_A, rumo=0.0)
    # de pé com o balão pendurado na pinça, na frente e à esquerda do peito (olhando para ele)
    registrar("a_ergue", juntas={"coluna1": [5, 0, 0], "pescoco": [10, 0, 0], "cabeca": [10, 0, 6]},
              maos={"E": {"pega": "pinca"}, "D": {"pega": "relaxada"}},
              alcance={"E": {"local": [0.34, -0.20, 1.18], "normal_local": [0.2, -0.3, -1], "peso_normal": 0.4}})
    # T5: virado para a janela, o balão erguido na luz ao lado do rosto (regra 174: ao lado, nunca na frente)
    # (conferência v2) a mão direita apoiada na quina da bancada (pendurada, os dedos entravam no corpo dela)
    apoio_D5 = {"local": local_de(ED_A2, RUMO_LUZ, (0.86, 1.72, bz + 0.040)), "normal": [0, 0, -1], "peso_normal": 1.0}
    registrar("a_na_luz", juntas={"coluna1": [-3, 0, 0], "coluna2": [-2, 0, 0], "pescoco": [-2, 0, 8],
                                  "cabeca": [-4, 0, 12], "braco.E": [60, 25, 0]},
              maos={"E": {"pega": "pinca"}, "D": {"pega": "apoio"}},
              alcance={"E": {"local": [0.26, -0.30, 1.44], "normal_local": [0.2, -0.2, -1], "peso_normal": 0.4}, "D": apoio_D5})
    registrar("a_na_luz2", juntas={"coluna1": [-3, 0, 0], "coluna2": [-2, 0, 0], "pescoco": [-2, 0, 4],
                                   "cabeca": [-4, 0, 12], "braco.E": [60, 25, 0]},
              maos={"E": {"pega": "pinca"}, "D": {"pega": "apoio"}},
              alcance={"E": {"local": [0.27, -0.31, 1.45], "normal_local": [0.2, -0.2, -1], "peso_normal": 0.4}, "D": apoio_D5})
    # T7: pousa na bancada (rumo RUMO_POUSA): a pinça acima do lugar, o fundo do balão no tampo
    pz = bz + 0.004 + ctx["frasco"]["raio"] + 0.80 * ctx["frasco"]["gargalo"] + POUSA_DZ
    pouso_l = local_de(ED_A2, RUMO_POUSA, (POUSO[0], POUSO[1], pz))
    juntas_p = {"coluna1": [12, 0, 0], "coluna2": [6, 0, 0], "pescoco": [2, 0, 0], "cabeca": [4, 0, 0]}
    # (revisor v1, regra 364) a mão direita apoiada no tampo do pouso até o fim (pendurada, virava toco na bancada)
    apoio_D = {"local": local_de(ED_A2, RUMO_POUSA, (0.86, 1.68, bz + 0.040)), "normal": [0, 0, -1],
               "peso_normal": 1.0}
    solto_D = {"braco.D": [8, -68, 0], "antebraco.D": [20, 0, -75]}
    registrar("a_pousa", juntas=dict(juntas_p, **solto_D), maos={"E": {"pega": "pinca"}, "D": {"pega": "relaxada"}},
              alcance={"E": {"local": pouso_l, "normal_local": [0.1, -0.2, -1], "peso_normal": 0.4}})
    registrar("a_solta", juntas=dict(juntas_p, **solto_D), maos={"E": {"pega": "relaxada"}, "D": {"pega": "relaxada"}},
              alcance={"E": {"local": [pouso_l[0], pouso_l[1], pouso_l[2] + 0.04], "normal_local": [0.1, -0.2, -1],
                             "peso_normal": 0.4}})
    # a mão esquerda fica apoiada no tampo ao lado do balão enquanto ele decide (não sobe sem motivo)
    apoio_E7 = {"local": [pouso_l[0] + 0.10, pouso_l[1] + 0.10, bz + 0.040], "normal": [0, 0, -1], "peso_normal": 1.0}
    registrar("a_decide", juntas={"coluna1": [6, 0, 0], "coluna2": [2, 0, 0], "pescoco": [0, 0, 0],
                                  "cabeca": [-2, 0, 0], **solto_D},
              maos={"E": {"pega": "apoio"}, "D": {"pega": "relaxada"}}, alcance={"E": apoio_E7})
    # ---- Édouard: o tempo
    ae.chave(0, "a_escreve0")
    ae.chave(14, "a_escreve1", dur=12, antecipa=False, mola=False)
    ae.chave(Q_ESCREVE[1], "a_escreve2", dur=14, antecipa=False, mola=False)
    ae.chave(Q_ESBARRA + 1, "a_alcanca", dur=7, antecipa=True, atraso=False, mola=False)   # pressa: chega no esbarrão
    ae.chave(Q_ESBARRA + 5, "a_recua", dur=4, antecipa=False, mola=False, atraso=False)     # e sai do balão
    ae.chave(56, "a_ve_rolar", dur=10)
    ae.chave(66, "a_susto", dur=8)
    ae.chave(82, "a_careta", dur=6, antecipa=False)
    ae.chave(Q_PASSO - 8, "a_largou", dur=12)
    ae.andar_ate(Q_PASSO, ED_A2, ritmo=12, tamanho_max=0.9, balanco=0.15)
    ae.chave(Q_PEGA, ctx["pose_agachado"], dur=10, antecipa=False, atraso=False)
    ae.chave(Q_PEGA + 3, ctx["pose_agachado"], dur=3, antecipa=False, mola=False, atraso=False)
    ae.chave(182, "a_ergue", dur=18)
    ae.chave(212, "a_na_luz", dur=16)
    ae.chave(250, "a_na_luz2", dur=30, antecipa=False, mola=False)
    ae.chave(Q_POUSA, "a_pousa", dur=16, atraso=False)
    ae.chave(Q_POUSA + 6, "a_solta", dur=5, antecipa=False, mola=False, atraso=False)
    ae.chave(338, "a_decide", dur=14)
    # (revisor v1) girar o balão é o punho que gira (o antebraço roda em fase com o balão, regra 67)
    ae.camada(196, lambda qq: {"juntas": {"antebraco.E": [0, 0, _giro_punho(qq + 196)]}}, ate=300)
    # giros: depois do passo, para o balão; no T5, para a janela; no T7, para a bancada
    ae.virar(176, RUMO_LUZ - ctx["rumo_passo"], quadros=16)     # (revisor v1) vira ainda no T4: o T5 abre de frente
    ae.virar(300, RUMO_POUSA - RUMO_LUZ, quadros=12)
    # ---- olhar (o olho primeiro; regra 167: olhar o que está na mão com cabeça + pescoço ≤ 30°)
    nib = lambda q: ctx.get("pena_q", {}).get(q, Vector((0.35, 1.60, Z_PAPEL)))      # noqa: E731
    ae.olhar(-10, lambda q: nib(q) + Vector((0, 0, 0.20)), cruza=6, tronco=True)   # regra 167: o resto é olho
    ae.olhar(Q_OLHA_REAGENTE, Vector((REAGENTE[0], REAGENTE[1], bz + 0.08)), cruza=5, tronco=True)
    fr = lambda q: ctx.get("olhar_frasco", {}).get(q, Vector((0.7, 1.7, 1.0)))        # noqa: E731
    ae.olhar(Q_ESBARRA + 2, lambda q: fr(q) + Vector((0, 0, 0.35)), cruza=4, tronco=True)
    ae.olhar(Q_PASSO + 2, lambda q: fr(q) + Vector((0, 0, 0.60)), cruza=8, tronco=True)   # (regra 501) o resto é olho
    ae.olhar(186, lambda q: fr(q) + Vector((0, 0, 0.40)), cruza=8, tronco=True)
    ae.olhar(Q_POUSA - 14, Vector((POUSO[0], POUSO[1], bz + 0.40)), cruza=8, tronco=True)   # o resto é olho
    ae.olhar(336, Vector((ED_A2[0] - 0.60, ED_A2[1] - 1.45, 1.80)), cruza=14)        # a decisão: para perto da lente
    # ---- rosto
    expressao(ae, 0, ate=Q_ESBARRA, sobrancelha="brava", boca=0)                    # concentrado
    ae.sem_piscar(Q_ESBARRA, Q_ESBARRA + 14)
    expressao(ae, Q_ESBARRA + 1, ate=55, sobrancelha="surpresa", boca="o", palpebra="aberta")
    expressao(ae, 56, ate=78, sobrancelha="surpresa", boca="o", palpebra="aberta")
    expressao(ae, 79, ate=Q_PASSO, sobrancelha="brava", boca="triste", piscar=1.0)  # a careta, olhos apertados
    expressao(ae, Q_PASSO + 1, ate=164, sobrancelha="triste", boca=0)               # preocupado, vai até lá
    expressao(ae, 165, ate=214, sobrancelha="surpresa", boca=0, palpebra="aberta")  # não quebrou?
    expressao(ae, 215, ate=223, sobrancelha="surpresa", boca="o", palpebra="aberta")
    # (revisor v1, regra 491) personagem de pálpebra pesada: "aberta" em toda expressão positiva (lia tédio)
    expressao(ae, 224, ate=Q_POUSA - 16, sobrancelha="contente_alta", boca="sorriso", palpebra="aberta")   # a ideia
    expressao(ae, Q_POUSA - 15, ate=333, sobrancelha="contente", boca="sorriso", palpebra="aberta")
    expressao(ae, 334, ate=345, sobrancelha="contente_alta", boca="sorriso", palpebra="aberta")
    expressao(ae, 346, ate=N, sobrancelha="contente", boca="sorriso", palpebra="feliz")      # (regras 391, 410)
    ae.sem_piscar(244, 254)
    ctx["at"] = {"opus_edouard": ae}
    return ctx["at"]


def _medidas_acidente(ctx, quadros):
    """Mede nas poses preparadas: a pena (onde escreve), o ponto da mão esquerda no esbarrão e no gargalo (q160), e
    põe o balão nesses pontos: começa de pé onde a mão vai bater, cai e para onde a mão o pega."""
    cmv = ctx["cmv"]
    ed = ctx["p"]["opus_edouard"]
    arm = ed.arm
    f = ctx["frasco"]
    r, garg = f["raio"], f["gargalo"]
    bz = ctx["info"]["marcas"]["bancada_z"]
    # a pena em cada quadro em que escreve (e um pouco além: o olhar vai na pena)
    pena = {}
    for q in range(0, Q_ALCANCA + 1):
        cmv.aplicar(quadros, q)
        bpy.context.view_layer.update()
        pena[q] = _pena_matriz(arm)
    ctx["pena_mat"] = pena
    ctx["pena_q"] = {q: m @ Vector((0, 0, 0)) for q, m in pena.items()}
    # o esbarrão: o lado do mínimo da mão esquerda no quadro Q_ESBARRA; o balão fica ali, encostado
    cmv.aplicar(quadros, Q_ESBARRA)
    bpy.context.view_layer.update()
    mw = arm.matrix_world
    mao = mw @ arm.pose.bones["LeftHand"].head
    minimo = mw @ arm.pose.bones["LeftHandPinky1"].head
    cmv.aplicar(quadros, Q_ESBARRA - 2)
    bpy.context.view_layer.update()
    mao_ant = mw @ arm.pose.bones["LeftHandPinky1"].head
    vel = (minimo - mao_ant)
    vel.z = 0
    # (2ª prévia) a mão chega voltando um pouco para o corpo (a mola): o empurrão que conta é o da chegada, da
    # direita para a esquerda dele (+X), um pouco para a frente
    empurra = Vector((1.0, -0.18, 0.0)).normalized()
    toque = (mao + minimo) / 2
    c0 = Vector((toque.x, toque.y, bz + r)) + empurra * (r * 0.95 + 0.016)    # (a mão entrava 1,8 cm no balão)
    lim = Vector((OC.BANCADA["x"][1] - r - 0.02, OC.BANCADA["y"][1] - r - 0.02, 0))
    if c0.x > lim.x or c0.y > lim.y:                  # (regra 485) o limite não mexe no objeto: avisa (a pose muda)
        print(f"[medir] AVISO esbarrão: o balão nasceria fora do tampo ({c0.x:.3f}, {c0.y:.3f}); mude a pose a_alcanca")
    c0.x = min(c0.x, lim.x)
    c0.y = min(c0.y, lim.y)
    ctx["frasco_ini"] = c0
    ctx["empurra"] = empurra
    print(f"[medir] esbarrão: a mão passa a z = {toque.z:.3f} (o meio do balão a {bz + r:.3f}); empurra para "
          f"({empurra.x:.2f}, {empurra.y:.2f}); o balão começa em ({c0.x:.3f}, {c0.y:.3f})")
    # o gargalo no quadro da pega: a pinça da esquerda
    cmv.aplicar(quadros, Q_PEGA)
    bpy.context.view_layer.update()
    pin = PGd.pinca_mundo(arm, "E")
    pe = Vector(ED_A2) if True else None
    dir_h = Vector((pe.x - pin.x, pe.y - pin.y, 0.0))
    dir_h = dir_h.normalized() if dir_h.length > 1e-4 else Vector((-1, 0, 0))
    k = 0.80 * garg
    e = math.asin(max(0.0, min(0.5, (pin.z - r) / k)))
    centro = Vector((pin.x, pin.y, r)) - dir_h * (math.cos(e) * k)
    ctx["frasco_repouso"] = centro
    ctx["gargalo_dir"] = (dir_h * math.cos(e) + Vector((0, 0, math.sin(e)))).normalized()
    print(f"[medir] pega: a pinça a z = {pin.z:.3f} (o gargalo deitado pede {r:.3f}-{r + 0.5 * k:.3f}); "
          f"elevação do gargalo {math.degrees(e):.0f}°; o balão para em ({centro.x:.3f}, {centro.y:.3f})")
    # caminho do balão em cada quadro (para por_quadro) e onde ele está de fato (na mão depois da pega: o olhar)
    ctx["frasco_q"] = {q: _frasco_centro(ctx, q) for q in range(N)}
    ctx["olhar_frasco"] = dict(ctx["frasco_q"])
    for q in range(Q_PEGA, N):
        cmv.aplicar(quadros, q)
        bpy.context.view_layer.update()
        if q <= Q_POUSA:
            ctx["olhar_frasco"][q] = PGd.pinca_mundo(arm, "E") - Vector((0, 0, 0.8 * garg))
        else:
            ctx["olhar_frasco"][q] = ctx["olhar_frasco"][Q_POUSA]


def _pena_matriz(arm):
    """A caneta na pinça da direita: o corpo sai entre o polegar e o indicador e passa por cima dos nós dos dedos; a
    pena (origem) 2,6 cm além da pinça."""
    mw = arm.matrix_world
    pin = PGd.pinca_mundo(arm, "D")
    nos = mw @ arm.pose.bones["RightHandIndex1"].head
    eixo = (nos - pin).normalized() + Vector((0, 0, 0.55))
    eixo.normalize()
    ponta = pin - eixo * 0.026
    m = _mat_dir(ponta, eixo, Vector((1, 0, 0)))
    return m


def _frasco_centro(ctx, q):
    """Onde está o meio do balão no quadro q (sem a mão): parado, tombando, rolando, caindo e no chão."""
    c0 = ctx["frasco_ini"]
    R = ctx["frasco_repouso"]
    r = ctx["frasco"]["raio"]
    bz = ctx["info"]["marcas"]["bancada_z"]
    borda_x = OC.BANCADA["x"][1]
    if q <= Q_ESBARRA:
        return c0.copy()
    if q < Q_ESBARRA + 7:                         # tomba (o meio desce um pouco e anda para o lado do empurrão)
        u = _liso((q - Q_ESBARRA) / 7)
        return c0 + ctx["empurra"] * 0.07 * u + Vector((0, 0, -0.004 * math.sin(math.pi * u)))
    tomb = c0 + ctx["empurra"] * 0.07
    beira = Vector((borda_x + 0.01, tomb.y + (R.y - tomb.y) * 0.25, bz + r))
    if q < Q_BORDA:                               # rola devagar até a beira (freando um pouco, depois a beira)
        u = (q - Q_ESBARRA - 7) / (Q_BORDA - Q_ESBARRA - 7)
        s = u ** 1.35
        return tomb.lerp(beira, s)
    impacto = Vector((R.x + (beira.x - R.x) * 0.10, R.y + (beira.y - R.y) * 0.10, r))   # (revisor v1) no quadro
    if q < Q_CHAO:                                # cai (z com t², anda o que vinha rolando)
        t = (q - Q_BORDA) / (Q_CHAO - Q_BORDA)
        p = beira.lerp(impacto, t)
        p.z = beira.z - (beira.z - r) * t * t
        return p
    d = q - Q_CHAO                                # no chão: quica e rola até onde a mão vai pegar
    pulo = {1: 0.016, 2: 0.020, 3: 0.012, 4: 0.004, 6: 0.003}.get(d, 0.0)
    u = 1.0 - (1.0 - min(1.0, d / 18.0)) ** 2
    p = impacto.lerp(R, u)
    p.z = r + pulo
    return p


def _frasco_giro(ctx, q, cams=None):
    """A orientação do balão (matriz 3x3): em pé; tomba para o lado do empurrão; rola; cai girando; no chão com o
    gargalo para o lado do Édouard e a estrela das rachaduras (o +X local) para a câmera do inserto."""
    up = Vector((0, 0, 1))
    emp = ctx["empurra"]
    deitado = (emp + Vector((0, 0, 0.12))).normalized()          # gargalo deitado para o lado do empurrão
    gd = ctx["gargalo_dir"]
    cam3 = ctx.get("cam3_pos")
    R = ctx["frasco_repouso"]
    xr = (cam3 - R) if cam3 is not None else Vector((1, -1, 0))
    xr.z = max(xr.z, 0.0)
    if q <= Q_ESBARRA:
        z, x = up, Vector((1, 0, 0))
    elif q < Q_ESBARRA + 7:
        u = _liso((q - Q_ESBARRA) / 7)
        z, x = _slerp_dir(up, deitado, u), Vector((0, 0, -1)).lerp(Vector((1, 0, 0)), 1 - u)
    elif q < Q_CHAO:
        u = (q - Q_ESBARRA - 7) / (Q_CHAO - Q_ESBARRA - 7)
        # rolando: o corpo gira em volta do gargalo (o +X roda) e o gargalo vai virando para o do repouso
        z = _slerp_dir(deitado, gd, u ** 2)
        ang = u * 5.0 * math.pi
        base = z.orthogonal().normalized()
        x = Matrix.Rotation(ang, 3, z) @ base
    else:
        z, x = gd, xr
        if q < Q_CHAO + 18:                       # o rolar no chão termina com a estrela para a câmera
            u = (q - Q_CHAO) / 18.0
            base = z.orthogonal().normalized()
            ang0 = 5.0 * math.pi
            x_rol = Matrix.Rotation(ang0, 3, z) @ base
            x = x_rol.lerp(xr - z * xr.dot(z), _liso(u))
    m = _mat_dir((0, 0, 0), z, x)
    return m.to_3x3()


def acidente_por_quadro(q, ctx, at):
    f = ctx["frasco"]
    _sem_traco(ctx, f["rachaduras"], ligar=252 <= q < 298)     # (regra 529) trinca sem traço só no macro T6
    pai, r, garg = f["pai"], f["raio"], f["gargalo"]
    ed = ctx["p"]["opus_edouard"]
    arm = ed.arm
    s = OO.ESC_FRASCO
    S = Matrix.Diagonal((s, s, s, 1.0))
    if Q_PEGA <= q < Q_POUSA + 1:
        # na pinça: pendurado pelo gargalo (vertical no mundo, regra 148), balançando ao sair do chão
        pin = PGd.pinca_mundo(arm, "E")
        gd = ctx["gargalo_dir"]
        u = (q - Q_PEGA) / 16.0
        if u < 1.0:
            z = _slerp_dir(gd, Vector((0, 0, 1)), _liso(u))
        else:
            bal = math.radians(9) * math.exp(-(q - Q_PEGA - 16) / 10.0) * math.sin((q - Q_PEGA - 16) / 3.2)
            z = Matrix.Rotation(bal, 3, "X") @ Vector((0, 0, 1))
        giro = math.radians(_giro_punho(q)) if 196 <= q <= 300 else 0.0   # o balão roda com o punho
        cam = ctx["cams"][q] if ctx.get("cams") and ctx["cams"][q] else None
        xr = (Vector(cam["pos"]) - pin) if cam else Vector((0, -1, 0))
        if q < Q_PEGA + 16 and ctx.get("cam3_pos") is not None:     # (revisor v2) sem estalo das trincas na pega
            x_chao = _frasco_giro(ctx, Q_PEGA - 1) @ Vector((1, 0, 0))
            xr = x_chao.lerp(xr.normalized(), _liso((q - Q_PEGA) / 16.0))
        x = Matrix.Rotation(giro, 3, z) @ (xr - z * xr.dot(z))
        centro = pin - z * (0.80 * garg)
        m = _mat_dir(centro, z, x)
    elif q > Q_POUSA:
        m = ctx.get("pousado")
        if m is None:
            m = Matrix.Identity(4)
    else:
        c = ctx["frasco_q"][q] if "frasco_q" in ctx else _frasco_centro(ctx, q)
        m = Matrix.Translation(c) @ _frasco_giro(ctx, q).to_4x4()
    pai.matrix_world = m @ S
    if q == Q_POUSA:
        ctx["pousado"] = m.copy()
    for o, ml in f.get("brilhos", []):            # o reflexo fica virado para o mundo (só anda com o balão)
        o.matrix_world = Matrix.Translation(m.translation) @ S @ ml
    cam = ctx["cams"][q] if ctx.get("cams") and ctx["cams"][q] else None
    cp = Vector(cam["pos"]) if cam else None
    for o, nl in f["rachaduras_n"]:
        vis = q >= Q_CHAO
        if vis and cp is not None and 252 <= q < 298:   # (regra 492) no macro a de trás não aparece (fora dele
            #                                            sumiam todas quando a estrela ficava de costas: leitura cega)
            nw = (m.to_3x3() @ nl).normalized()
            vis = nw.dot((cp - m.translation).normalized()) > -0.05
        o.hide_render = not vis
    # a caneta: na pinça até ele largar (no inserto, fora de quadro); depois deitada no caderno
    pen = ctx["caneta"]["pai"]
    if q < 100:
        pen.matrix_world = _pena_matriz(arm)
    else:
        bz = ctx["info"]["marcas"]["bancada_z"]
        pen.matrix_world = _mat_dir((CADERNO[0] + 0.06, CADERNO[1] + 0.05, Z_PAPEL + 0.0062),
                                    Vector((-0.94, 0.34, 0.0)), Vector((0, 0, 1)))
    # a linha viva: do começo até onde a pena já passou
    lv = ctx["linha_viva"]
    (x0, y0), (x1, y1) = LINHA_ESCRITA
    feito = 0.0
    for qq in range(0, min(q, Q_ESCREVE[1]) + 1):
        p = ctx.get("pena_q", {}).get(qq)
        if p is not None and abs(p.z - Z_PAPEL) < 0.012:
            feito = max(feito, min(1.0, max(0.0, (x0 - p.x) / (x0 - x1))))
    comp = max(0.002, (x0 - x1) * feito)
    lv.matrix_world = Matrix.Translation((x0 - comp / 2, y0, Z_PAPEL + 0.0004)) @ Matrix.Diagonal(
        (comp, 1.0, 1.0, 1.0))
    # a estrela do impacto (3 quadros) virada para a câmera
    est = ctx["estrela"]
    vis = Q_CHAO <= q < Q_CHAO + 4
    OO.mostrar(est["pai"], vis)
    if vis and ctx.get("cams") and ctx["cams"][q]:
        R = ctx["frasco_q"][Q_CHAO]
        cp = Vector(ctx["cams"][q]["pos"])
        esc = (0.75, 1.15, 1.0, 0.7)[q - Q_CHAO]
        ponto = R + (cp - R).normalized() * 0.07 + Vector((0, 0, 0.01))
        OO.virar_para(est["pai"], ponto, cp, giro=17 * (q - Q_CHAO), escala=esc)


def acidente_brilhos(ctx, cams):
    """O brilho de desenho no vidro (q224 no T5 e q268 no macro): acende no lado do balão virado para a luz."""
    b = ctx["brilho"]
    sol = ctx["info"]["marcas"]["sol"]
    for q0 in (224, 268):
        c = ctx["frasco_q"].get(q0) if q0 < Q_PEGA else None
        _ir(ctx, q0)
        c = ctx["frasco"]["pai"].matrix_world.translation.copy()
        cam = Vector(cams[q0]["pos"])
        ponto = c - sol * ctx["frasco"]["raio"] * 0.8 + (cam - c).normalized() * 0.02
        OO.OL.brilhar(b, ponto, q0, cam, dur=12, pico=1.25, giro=45)


CAM_A = {
    # T1 geral: da sala, à direita, na altura do peito, chegando devagar num arco (ele da cintura para cima atrás da
    # bancada, o caderno, o balão e o reagente à direita; atrás dele a vidraria e a janela dos telhados)
    # (revisor v1) de frente para a ponta da bancada: o empurrão cruza a tela e o reagente fica ao lado do balão
    1: {"pos": [(0.90, 0.10, 1.45), (0.85, 0.45, 1.40)], "olha": [(0.74, 1.80, 1.20), (0.76, 1.76, 1.18)],
        "lente": (24.0, 28.0)},
}


def acidente_camera(cmv, quadros, at, ctx):
    pl = CP.Plano(cmv, quadros, limites=ctx["info"]["limites"])
    cams = [None] * N
    ctx["cmv"], ctx["quadros"] = cmv, quadros
    _medidas_acidente(ctx, quadros)
    R = ctx["frasco_repouso"]
    CAM = dict(CAM_A)
    # T2 close do susto: do lado para onde ele olha (o balão à esquerda dele, regra 29), abaixo dos olhos (regra 25)
    h2 = _cabeca(ctx, "opus_edouard", 70)
    c2 = h2 + Vector((0.30, -0.66, -0.44))       # bem abaixo dos olhos: ele olha o balão rolando (regra 25)
    CAM[2] = {"pos": [tuple(c2), tuple(c2 + Vector((-0.03, 0.06, 0.0)))],
              "olha": [tuple(h2 + Vector((0.05, 0, -0.07))), tuple(h2 + Vector((0.04, 0, -0.08)))],
              "lente": (34.0, 37.0)}
    # T3 inserto rente ao chão: de trás e da direita do balão (a câmera perpendicular ao gargalo, que aponta para o
    # Édouard); atrás do balão fica a ponta da bancada, azul (o vidro claro lê) e não as pernas dele
    gd = ctx["gargalo_dir"]
    perp = Vector((-gd.y, gd.x, 0.0)).normalized()
    if perp.y < 0:
        perp = -perp
    # (revisor v1) mira o impacto (onde nasce a estrela) no começo; (juiz v1) mais alta, olhando o chão, não a parede
    # (juiz v2, E54: de cima o balão deitado lia frigideira) rente ao chão, de 3/4 para a boca, lente mais longa
    d3 = (perp * 0.75 + gd * 0.45).normalized()
    d3.z = 0
    d3.normalize()
    c3 = R + d3 * 0.62 + Vector((0, 0, 0.13))
    ctx["cam3_pos"] = c3
    imp = ctx["frasco_q"][Q_CHAO]
    CAM[3] = {"pos": [tuple(c3 + d3 * 0.06 + Vector((0, 0, 0.03))), tuple(c3)],
              "olha": [tuple(imp + Vector((0, 0, 0.07))), tuple(R + gd * 0.03 + Vector((0, 0, 0.035)))],
              "lente": (36.0, 40.0)}
    # T4 médio 3/4: da sala e da direita, baixo; no começo mira o chão entre ele e o balão, no fim sobe com ele
    # (4ª prévia: de frente a ponta da bancada tapava ele agachado) da direita da sala, a ponta da bancada fica atrás
    m4 = Vector(((ED_A2[0] + R.x) / 2, (ED_A2[1] + R.y) / 2, 0.0))
    # (revisor v1) a pega no chão com folga da borda de baixo; a mira só sobe depois da pega (regra 495)
    cx4 = min(2.30, m4.x + 1.05)
    CAM[4] = {"pos": [(cx4, m4.y - 1.30, 0.48), (cx4 - 0.05, m4.y - 1.18, 0.42), (cx4 - 0.08, m4.y - 1.10, 0.55),
                      (cx4 - 0.15, m4.y - 1.00, 1.05)],
              "olha": [tuple(m4 + Vector((-0.10, 0.10, 0.85))), tuple(m4 + Vector((-0.10, 0.10, 0.42))),
                       tuple(m4 + Vector((-0.10, 0.10, 0.55))), tuple(m4 + Vector((-0.12, 0.12, 1.25)))],
              "lente": (21.0, 24.0)}
    # T5 close da ideia: de frente e um pouco do lado da janela (a luz de lado no rosto), na altura do peito olhando
    # para cima: o rosto no terço de cima, o balão na frente do peito acima da legenda
    h5 = _cabeca(ctx, "opus_edouard", 232)
    f5 = _frente(ctx, "opus_edouard", 232)
    esq5 = Vector((-f5.y, f5.x, 0))             # a esquerda dele (onde está o balão; ele olha para lá, regra 29)
    # (prévia 7: do lado do balão, ele ficava entre a lente e o rosto) de frente, na altura do queixo: o rosto em
    # cima, o balão embaixo e à direita do quadro, sem cruzar o rosto
    # (montagem v2: com o braço estendido o balão saía pela borda direita) a mira entre o rosto e o balão, mais aberta
    c5 = h5 + f5 * 1.20 + esq5 * 0.16 + Vector((0, 0, -0.16))
    CAM[5] = {"pos": [tuple(c5 + f5 * 0.06), tuple(c5)],
              "olha": [tuple(h5 + esq5 * 0.26 + Vector((0, 0, -0.24)))] * 2, "lente": (25.0, 27.0)}
    # T6 macro da película: do lado oposto à janela, olhando para a janela através do balão (o vidro e a película
    # contra a luz, as rachaduras escuras); a mão só no alto do quadro
    _ir(ctx, 275)
    fc = ctx["frasco"]["pai"].matrix_world.translation.copy()
    racha = (ctx["frasco"]["pai"].matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    arm = ctx["p"]["opus_edouard"].arm
    mw = arm.matrix_world
    pb = arm.pose.bones
    corpo = [mw @ pb["LeftForeArm"].head, mw @ pb["LeftHand"].head]
    for t in (0.25, 0.5, 0.75):
        corpo.append(corpo[0].lerp(corpo[1], t))
    corpo += [mw @ pb[f"LeftHand{d}3"].tail for d in ("Thumb", "Index", "Middle", "Ring", "Pinky") if f"LeftHand{d}3" in pb]
    corpo += [mw @ pb[b_].head for b_ in ("RightForeArm", "RightHand") if b_ in pb]       # (revisor v2) a mão direita
    tronco = [mw @ pb[b_].head for b_ in ("Spine01", "Spine", "neck", "Head") if b_ in pb]
    sol = ctx["info"]["marcas"]["sol"]
    contra = Vector((sol.x, sol.y, 0)).normalized()
    melhor = None
    for lente6, dist6 in ((60.0, 0.40), (70.0, 0.36), (80.0, 0.34), (90.0, 0.32)):   # (revisor v2) a que não cumpre cai
      meia_v = math.degrees(math.atan(18.0 / lente6)) + 5.0
      if melhor is not None and melhor[2] >= melhor[5]:
          break
      melhor = None
    # (revisor v1, regra 493) o braço, os dedos e o cotovelo fora da meia-abertura vertical + 5°; (juiz v1, E49) a
    # janela atrás (contraluz) e a estrela das rachaduras virada para a lente
      for da in range(-40, 41, 5):
        for el in (-8, -4, 0, 4, 8):
            d = Matrix.Rotation(math.radians(da), 3, "Z") @ contra
            d = Vector((d.x, d.y, math.tan(math.radians(el)))).normalized()
            c = fc + d * dist6
            v = (fc - c).normalized()
            pior = 99.0
            for b_ in corpo:
                w = b_ - c
                ang = math.degrees(v.angle(w)) if w.length > 1e-6 else 0
                atras = w.length > dist6 + 0.02 and ang < 8
                pior = min(pior, 90 if atras else ang)
            longe = min((c - t).length for t in tronco)
            fundo = -v.dot(-contra)
            frente = d.dot(racha)
            nota = min(pior, meia_v) * 2 + 30 * fundo + 12 * frente + (0 if longe > 0.27 else -40)
            nota -= 0 if pior >= meia_v else 200
            if melhor is None or nota > melhor[0]:
                melhor = (nota, c, pior, longe, lente6, meia_v)
    c6, lente6 = melhor[1], melhor[4]
    print(f"[camera] T6: lente {lente6:.0f}, braço a {melhor[2]:.0f}° da mira (pede {melhor[5]:.0f}°), tronco a "
          f"{melhor[3] * 100:.0f} cm")
    CAM[6] = {"pos": [tuple(c6 + (c6 - fc).normalized() * 0.05), tuple(c6 - (c6 - fc).normalized() * 0.02)],
              "olha": [tuple(fc + Vector((0, 0, 0.015)))] * 2, "lente": (lente6, lente6 - 2)}
    # T7 médio: da sala, do lado da janela, ele pousa o balão na bancada (o rosto à vista); depois o chicote
    m7 = Vector((POUSO[0], POUSO[1], 1.05)).lerp(Vector((ED_A2[0], ED_A2[1], 1.30)), 0.42)
    # (juiz v1) mais baixa e mais perto: o rosto no pouso e menos tampo vazio
    CAM[7] = {"pos": [tuple(m7 + Vector((-0.50, -1.25, -0.20))), tuple(m7 + Vector((-0.42, -1.08, -0.18)))],
              "olha": [tuple(m7 + Vector((0.12, 0.08, -0.06))), tuple(m7 + Vector((0, 0, 0.02)))], "lente": (27.0, 31.0)}
    tam = {1: "geral", 2: "close", 3: "close", 4: "medio", 5: "close", 6: "close", 7: "medio"}
    for plano, (a, b, nome) in sorted(TOM.items(), key=lambda kv: kv[1][0]):
        c = CAM[plano]
        if plano not in (3, 6):
            pl.tomada(a, b, "unico", [at["opus_edouard"]], tamanho=tam[plano], lente=c["lente"][0], nome=nome)
        CV.trilha(cams, a, b, c["pos"], c["olha"], lente=c["lente"][0], lente_fim=c["lente"][1], nome=nome)
    CV.balanco(cams, 0, N, graus=0.3, cm=1.0, semente=7)
    _tremor(cams, Q_CHAO, Q_CHAO + 7, cm=1.6, graus=1.4)
    _chicote(cams, 353, 360, [2.0, 5.0, 10.0, 17.0, 25.0, 33.0, 40.0])
    ctx["cams"] = cams
    acidente_brilhos(ctx, cams)
    return pl, cams


def acidente_medir(ctx, at):
    ed = ctx["p"]["opus_edouard"]
    f = ctx["frasco"]
    for q in (Q_ESBARRA - 1, Q_ESBARRA, Q_ESBARRA + 1, Q_PEGA - 1, Q_PEGA, Q_PEGA + 4, Q_POUSA - 1, Q_POUSA):
        _ir(ctx, q)
        n, prof = 0, 0.0
        for mm in [ed.malha] + [o for o in bpy.data.objects if o.get("mao_nova") and "opus_edouard" in o.name]:
            a_, b_ = _pele_dentro(mm, bpy.data.objects["frasco_corpo"])
            n, prof = n + a_, max(prof, b_)
        pin = PGd.pinca_mundo(ed.arm, "E")
        c = f["pai"].matrix_world.translation
        print(f"[medir] q{q}: pele no balão {n} vértices ({prof:.1f} cm); pinça-meio {(pin - c).length * 100:.1f} cm")
    for q in (0, 4, 8, 14, 20, 24, 30):
        p = ctx["pena_q"][q]
        print(f"[medir] q{q}: pena a {(p.z - Z_PAPEL) * 100:+.1f} cm do papel em ({p.x:.3f}, {p.y:.3f})")
    _ir(ctx, Q_POUSA)
    c = f["pai"].matrix_world.translation
    print(f"[medir] pouso: fundo do balão a {(c.z - ctx['frasco']['raio'] - OC.BANCADA['z']) * 100:+.1f} cm do tampo")


def _sem_trinca(objs):
    """(juiz v2) as trincas ficam fora do contorno de herói: com ele cada trinca ganhava 6 px e virava palito."""
    return [o for o in objs if not any(k in o.name for k in ("_racha", "_ramo", "_anel"))]


def acidente_heroi(ctx):
    return (_sem_trinca(_filhos(ctx["frasco"]["pai"])) + _filhos(ctx["caneta"]["pai"]) +
            _filhos(ctx["reagente"]["pai"]))


def acidente_foco(q, ctx):
    obs = _filhos(ctx["frasco"]["pai"]) + _filhos(ctx["estrela"]["pai"])
    if TOM[3][0] <= q < TOM[3][1]:               # (juiz v2) o chão onde ele bate entra no foco
        obs += [o for o in bpy.data.objects if o.name == "chao"]
    if q < TOM[3][0] or q >= TOM[4][0]:
        obs += _filhos(ctx["p"]["opus_edouard"].arm) + _filhos(ctx["caneta"]["pai"])
    if 190 <= q < 252:                            # o close: o rosto e o balão nítidos
        pass
    if 252 <= q < 298:                            # o macro: só o balão e a mão (o rosto borra atrás)
        obs = _filhos(ctx["frasco"]["pai"])
    if q >= 298:
        obs += _filhos(ctx["caderno"]["pai"]) + [o for o in bpy.data.objects if o.name.startswith("bancada_tampo")]
    return obs


# ===================================================================== CENA 2: o teste (T8-T14)
# Hora dourada. Édouard atrás da bancada (rumo 0) com a chapa laminada nas duas mãos; os calços e o martelo deitado já
# estão no tampo. Henri na ponta direita da bancada, de lado para ele (rumo -62), cético. Édouard assenta a chapa nos
# calços (q28), pega o martelo (q82) e ergue; close do pânico do Henri; o golpe (q160) racha a chapa em estrela e ela
# não se despedaça; a mão esquerda testa (q190); o Henri olha de novo (q218); Édouard ergue a chapa inteira para o
# Henri (q258), que aponta; no close final ele apresenta o vidro para a câmera e sorri.
ED_B = (0.30, 2.10)
HE_B = (1.42, 1.78)
RUMO_HE = -62.0
CALCOS = ((0.17, 1.58), (0.43, 1.58))
CHAPA_C = Vector((0.30, 1.58, 0.92 + 0.05 + 0.0045))      # o meio da chapa assentada nos calços
MARTELO_PIVO = Vector((0.0, 1.74, 0.92 + 0.016))           # a ponta do cabo (o pivô do martelo do projeto)
Q_ASSENTA, Q_SOLTA_CHAPA = 28, 31
Q_PEGA_MARTELO = 82
Q_GOLPE = 160
Q_TESTA = 194                                               # (revisor v4: a mão paira antes de encostar)
Q_LARGA_MARTELO = 214
Q_PEGA_CHAPA = 252
Q_INCLINA = (300, 318)                                      # a chapa vira de pé (de frente para a câmera) no T14
RUMO_MOSTRA = 48.0                                          # T13: ele vira para o Henri com a chapa erguida


MARTELO_DEITADO = {}


def _martelo_deitado():
    """O martelo deitado no tampo. (revisor v1, regras 281 e 501) Ele é posto do jeito que a mão o pega: o cabo
    deitado ao longo do furo do punho (do mínimo para o indicador), a ponta do cabo 7,5 cm além do mínimo e a cabeça
    além do indicador, de lado. Calculado no roteiro (teste_roteiro) a partir da pose da pega."""
    if "m" in MARTELO_DEITADO:
        return MARTELO_DEITADO["m"].copy()
    m = Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))).to_4x4()     # colunas: x local -> +Y, y local -> +Z, z local -> +X
    m.translation = MARTELO_PIVO
    return m


def teste_objetos(ctx):
    col = ctx["col"]
    bz = ctx["info"]["marcas"]["bancada_z"]
    ch = OO.chapa(col, "chapa")
    _sem_colisao(ch["pai"])
    ch["pai"].matrix_world = Matrix.Translation(CHAPA_C)
    ctx["chapa"] = ch
    for k, (o, (x, y)) in enumerate(zip(OO.calcos(col, "calco"), CALCOS)):
        o.location = (x, y, bz)
        o["sem_colisao"] = True
    mt = OO.martelo(col, "martelo")
    _sem_colisao(mt["pivo"])
    mt["pivo"].matrix_world = _martelo_deitado()
    ctx["martelo"] = mt
    est = OO.estrela(col, "estrela_chapa", tam=0.065)
    OO.mostrar(est["pai"], False)
    ctx["estrela"] = est
    g = OO.gota(col, "gota", tam=0.032)          # (a 0,020 ela tinha ~15 px a 40%)
    OO.mostrar(g["pai"], False)
    ctx["gota"] = g
    ctx["brilho"] = OO.OL.brilho(col, "brilho_chapa", tam=0.034)
    # o caderno e o balão rachado da primeira cena continuam na bancada (continuidade), longe da ação
    c = OO.caderno(col, "caderno")
    c["pai"].location = (-0.55, 1.48, bz)
    c["pai"].rotation_euler = (0, 0, math.radians(180 - 8))
    _sem_colisao(c["pai"])
    f = OO.frasco(col, "frasco")
    f["pai"].location = (-0.80, 1.66, bz + f["raio"])
    for o in f["rachaduras"]:
        o.hide_render = False
    _sem_colisao(f["pai"])
    for k, z in enumerate((1.25 + 0.0175, 1.70 + 0.0175)):
        for o in OO.vidraria(col, (-2.10, OC.FUNDO - 0.20), z, n=7, semente=3 + k, nome=f"vidraria{k}"):
            _sem_colisao(o)
    # (juiz T11 v3, E62) bandeira só de sombra no inserto (a "trapaça" de set; a luz continua vindo da janela): o tampo
    # do primeiro plano todo aceso deixava o quadro laranja (38-41% aceso, 25% de azuis). Plano a 10 cm do tampo; com
    # o sol da hora dourada (0,88; 0,32; -0,20) a sombra anda h*(4,4; 1,6) = (+0,44; +0,16): cobre o tampo de y 1,08 a
    # 1,42 e deixa acesos a frente da chapa, os calços e as mãos (y >= 1,45). Numa coleção só dela, fora das coleções de
    # tinta (visible_camera = False não tira o traço do Freestyle), e ligada só no T11 (teste_por_quadro).
    cb = bpy.data.collections.new("bandeira_sem_traco")
    ctx["cena"].collection.children.link(cb)
    alt = 0.10
    sol = ctx["info"]["marcas"]["sol"]
    sx, sy = sol.x / -sol.z, sol.y / -sol.z
    # o contorno da SOMBRA no tampo (x, y); a bandeira é ele deslocado de -h*(sx, sy). (revisor v3, achado 2) com a borda
    # reta em y = 1,42 sobrava, à frente da chapa (x 0,26-0,52), uma lasca de tampo aceso de 1 a 5 cm até a sombra da
    # própria chapa (y ~1,47): uma cunha aguda com filete dos dois lados ao lado de um vidro "sem caco". À direita de
    # x = 0,20 a borda vai a y = 1,50 e encosta na sombra da chapa; o degrau fica embaixo da chapa. Os calços (frente em
    # y ~1,55) e a mão no vidro ficam fora (5 cm de folga); a faixa acesa à esquerda da chapa continua.
    contorno = [(-1.00, 1.02), (1.00, 1.02), (1.00, 1.50), (0.20, 1.50), (0.20, 1.42), (-1.00, 1.42)]
    vs = [(x - sx * alt, y - sy * alt, bz + alt) for x, y in contorno]
    me = bpy.data.meshes.new("bandeira_t11")
    me.from_pydata(vs, [], [list(range(len(vs)))])
    me.update()
    mb = bpy.data.materials.new("bandeira_t11")
    me.materials.append(mb)
    ban = bpy.data.objects.new("bandeira_t11", me)
    cb.objects.link(ban)
    ban.modifiers.new("espessura", "SOLIDIFY").thickness = 0.004
    ban.visible_camera = bool(os.environ.get("BANDEIRA_VER"))     # depuração: mostrar a bandeira na câmera
    ban.visible_diffuse = False
    ban.visible_glossy = False
    ban.visible_transmission = False
    ban.visible_volume_scatter = False
    ban.visible_shadow = True
    ban["sem_colisao"] = True
    ban.hide_render = True
    ban.hide_viewport = True        # fora dos raios e da conferência (o raio da gota do T10 parava nela); o render a vê
    ctx["bandeira"] = ban


def _que_nao(qq, periodo=14, amp=13.0, ciclos=2.0):
    """Balançar a cabeça (cético): giro da cabeça e do pescoço em seno, com entrada e saída suaves."""
    dur = periodo * ciclos
    env = math.sin(math.pi * min(max(qq / dur, 0.0), 1.0))
    g = amp * env * math.sin(2 * math.pi * qq / periodo)
    return {"juntas": {"cabeca": [0.0, 0.0, g], "pescoco": [0.0, 0.0, 0.45 * g]}}


def _recuo(qq, dur=8, amp=-9.0):
    """O tranco do susto: cabeça e tronco vão para trás e voltam (double-take, pânico)."""
    u = min(max(qq / dur, 0.0), 1.0)
    w = math.sin(math.pi * u) if u < 1 else 0.0
    return {"juntas": {"cabeca": [amp * w, 0, 0], "pescoco": [0.6 * amp * w, 0, 0], "coluna2": [0.4 * amp * w, 0, 0]}}


def _golpe_nivelado(pers, base, rel, face_l, alvo_face, z_min_punho, rotulo, partidas_extra=()):
    """(revisor v3 do T11, regra 510) Braço direito que bate com o martelo de cabo DEITADO: os mesmos 7 ângulos do
    `alcancar` (braço 3, antebraço flexão e giro, mão flexão e desvio) e a mesma cinemática, mas o custo é a face do
    martelo em `alvo_face`, o cabo sem subir nem descer, a face olhando para baixo e o furo do punho acima de
    `z_min_punho`. Parte da pose `base` (nome ou dict já resolvido) e devolve o dict para `chave`."""
    import copy
    arm = pers.arm
    pose = copy.deepcopy(pers.resolvida(base) if isinstance(base, str) else base)
    pers.pose(pose)                               # (pelo personagem: a raiz no chão, como no render)
    bpy.context.view_layer.update()
    mw = arm.matrix_world
    j = pose.get("juntas", {})
    Mh = mw @ arm.pose.bones["RightHand"].matrix
    furo_l = Mh.inverted() @ PGd.furo_punho(arm, "D")              # o punho fechado não muda: o furo vai com a mão
    auto = PQ._tem_auto_clavicula(arm, pose)
    b_cl = arm.data.bones["RightShoulder"]
    pai_cl = b_cl.parent
    M_pai = arm.pose.bones[pai_cl.name].matrix.copy() @ (pai_cl.matrix_local.inverted() @ b_cl.matrix_local)
    M_fixa = arm.pose.bones["RightShoulder"].matrix.copy()
    base_cl = j.get("clavicula.D")

    def m_clav(br):
        if not auto:
            return M_fixa
        q = PQ.rotacao_local(arm, "clavicula.D", PQ.clavicula_auto(arm, "D", br, base_cl))
        return M_pai @ q.to_matrix().to_4x4()
    LIM = PQ.LIMITES
    lim = [LIM["braco"][0], LIM["braco"][1], LIM["braco"][2], LIM["antebraco"][0], LIM["antebraco"][2],
           LIM["mao"][0], LIM["mao"][1]]
    x0 = list(j.get("braco.D", [40, -20, 0])) + list(j.get("antebraco.D", [60, 0, 0]))[::2] + \
        list(j.get("mao.D", [0, 0, 0]))[:2]

    def angs(x):
        x = [min(max(v, lo), hi) for v, (lo, hi) in zip(x, lim)]
        return [x[0:3], [x[3], 0.0, x[4]], [x[5], x[6], 0.0]]

    def medir(x):
        a_ = angs(x)
        Mm = mw @ PQ._fk_braco(arm, "D", a_, m_clav(a_[0]))[2]
        M = Mm @ rel
        h = -(M.to_3x3().col[0]).normalized()
        fd = -(M.to_3x3().col[2]).normalized()
        return M @ face_l, h, fd, Mm @ furo_l
    # o raio da face no mundo (a face torta bate com a borda). (A escala vem da matriz do martelo NO MUNDO: a `rel`
    # carrega a escala do esqueleto e dava metros, regra 514.)
    _M0 = mw @ arm.pose.bones["RightHand"].matrix @ rel
    r_face = 0.017 * _M0.to_3x3().col[1].length

    alvo = [alvo_face.copy()]

    def custo(x):
        fc, h, fd, pu = medir(x)
        c = (fc - alvo[0]).length_squared * 100.0 + 1.0 * h.z ** 2 + 0.5 * (1.0 + fd.z)
        if pu.z < z_min_punho:
            c += 200.0 * (z_min_punho - pu.z) ** 2
        for v, a0, (lo, hi) in zip(x, x0, lim):
            c += 1e-5 * (v - a0) ** 2
            if abs(v - lo) < 3 or abs(v - hi) < 3:
                c += 0.002
            if v < lo:
                c += 0.01 * (lo - v) ** 2
            if v > hi:
                c += 0.01 * (v - hi) ** 2
        return c

    def nelder_mead(xi, it=700):
        n = len(xi)
        simp = [list(xi)] + [[xi[k] + (15.0 if k == i else 0.0) for k in range(n)] for i in range(n)]
        vals = [custo(s_) for s_ in simp]
        for _ in range(it):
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
                fc_ = custo(xc)
                if fc_ < vals[-1]:
                    simp[-1], vals[-1] = xc, fc_
                else:
                    for k in range(1, n + 1):
                        simp[k] = [simp[0][i] + 0.5 * (simp[k][i] - simp[0][i]) for i in range(n)]
                        vals[k] = custo(simp[k])
        return simp[0], vals[0]
    fc0, h0, fd0, pu0 = medir(x0)
    fc_real = (PGd.osso_mundo(arm, "RightHand") @ rel) @ face_l
    print(f"[golpe] {rotulo} partida: x0 {[round(v, 1) for v in x0]}, face pela conta a {(fc0 - alvo_face).length * 100:.1f} "
          f"cm do alvo, na cena a {(fc_real - alvo_face).length * 100:.1f} cm; conta x cena {(fc0 - fc_real).length * 100:.1f} cm; "
          f"raiz {tuple(round(v, 3) for v in arm.location)}")
    melhor = None
    bases = [x0]
    for pe in partidas_extra:                     # outra pose já resolvida (ex.: o punho posto no lugar do cabo deitado)
        jj = (pers.resolvida(pe) if isinstance(pe, str) else pe).get("juntas", {})
        bases.append(list(jj.get("braco.D", [40, -20, 0])) + list(jj.get("antebraco.D", [60, 0, 0]))[::2] +
                     list(jj.get("mao.D", [0, 0, 0]))[:2])
    partidas = []
    for b0 in bases:
        partidas += [b0] + [[v + d for v, d in zip(b0, dd)] for dd in ((10, 0, 0, -20, 0, 0, 25),
                                                                       (0, 0, 30, 0, 40, 20, -20),
                                                                       (-10, 0, -30, 10, -40, -20, 20))]
    for k, xi in enumerate(partidas):
        xf, vf = nelder_mead(xi)
        print(f"[golpe] {rotulo} partida {k}: custo {custo(xi):.3f} -> {vf:.3f}")
        if melhor is None or vf < melhor[1]:
            melhor = (xf, vf)
    fc, h, fd, pu = medir(melhor[0])
    print(f"[golpe] {rotulo} 1ª etapa: face a {(fc - alvo_face).length * 100:.1f} cm, cabo z {h.z:+.2f}, face para baixo "
          f"{math.degrees(fd.angle(Vector((0, 0, -1)))):.0f}°, punho z {pu.z:.3f}; raio da face {r_face * 100:.1f} cm")
    for _ in range(2):                            # a face torta bate com a borda: o alvo sobe o que a borda desce
        fc, h, fd, pu = medir(melhor[0])
        alvo[0] = alvo_face + Vector((0, 0, r_face * math.sqrt(max(0.0, 1.0 - fd.z ** 2))))
        melhor = nelder_mead(melhor[0], it=400)
    x = [round(min(max(v, lo), hi), 1) for v, (lo, hi) in zip(melhor[0], lim)]
    fc, h, fd, pu = medir(x)
    baixo = fc.z - r_face * math.sqrt(max(0.0, 1.0 - fd.z ** 2))
    print(f"[golpe] {rotulo}: borda da face {(baixo - alvo_face.z) * 100:+.1f} cm do alvo, centro a "
          f"{Vector((fc.x - alvo_face.x, fc.y - alvo_face.y)).length * 100:.1f} cm no tampo, cabo z {h.z:+.2f} "
          f"({math.degrees(math.asin(max(-1, min(1, h.z)))):+.0f}°), face para baixo "
          f"{math.degrees(fd.angle(Vector((0, 0, -1)))):.0f}°, punho z {pu.z:.3f} (mín {z_min_punho:.3f}), "
          f"ângulos {x}")
    a_ = angs(x)
    pose["juntas"]["braco.D"], pose["juntas"]["antebraco.D"], pose["juntas"]["mao.D"] = a_[0], a_[1], a_[2]
    return pose


_BRACO = ("braco", "antebraco", "mao", "clavicula")


def _troca_braco(pers, pose, de, lado):
    """A pose `pose` com o braço e a mão `lado` (ângulos, dedos e pegada) tirados de `de` (nomes ou dicts resolvidos):
    para juntar, numa chave, uma mão que faz uma coisa e a outra que faz outra (revisor v4 do T11)."""
    import copy
    p = copy.deepcopy(pers.resolvida(pose) if isinstance(pose, str) else pose)
    q = pers.resolvida(de) if isinstance(de, str) else de
    suf = "." + lado

    def do_braco(k):
        if not k.endswith(suf):
            return False
        b = k.split(".")[0]
        return b in _BRACO or b.rstrip("123") in PGd.DEDOS_NOMES
    p["juntas"] = {k: v for k, v in p.get("juntas", {}).items() if not do_braco(k)}
    p["juntas"].update({k: copy.deepcopy(v) for k, v in q.get("juntas", {}).items() if do_braco(k)})
    if lado in q.get("maos", {}):
        p.setdefault("maos", {})[lado] = copy.deepcopy(q["maos"][lado])
    return p


def _polegar_no_cabo(pose):
    """(revisor v4 do T11, regra 518) O polegar fechado por cima do cabo: com o polegar da pegada `punho` em pé, a
    câmera via o dorso e a 50% a mão lia aberta, com o martelo pendurado embaixo."""
    # (revisor v5) o (60, -45) passava do limite do rig (-35) e a ponta ficava em gancho para cima ("joinha" a 50%).
    # Na bancada (opus_bancada_polegar.py) o polegar deste rig não alcança o indicador por cima; no plano, o polegar
    # dobrado por baixo do cabo (POLEGAR_TESTE, 3 candidatos lado a lado) foi o único que leu punho fechado.
    pose["juntas"]["polegar1.D"] = [70.0, -35.0, -30.0]
    pose["juntas"]["polegar2.D"] = [80.0, 0.0, 0.0]
    pose["juntas"]["polegar3.D"] = [80.0, 0.0, 0.0]
    return pose


def teste_roteiro(cmv, ctx):
    ed_p, he_p = ctx["p"]["opus_edouard"], ctx["p"]["opus_henri"]
    ae = cmv.ator(ed_p, ED_B, rumo=0.0)
    ah = cmv.ator(he_p, HE_B, rumo=RUMO_HE)
    bz = ctx["info"]["marcas"]["bancada_z"]
    L = lambda p: local_de(ED_B, 0.0, p)            # noqa: E731
    W2 = OO.CHAPA[0] / 2 + 0.006
    borda = lambda z, y=CHAPA_C.y: {"E": L((CHAPA_C.x + W2, y, z)), "D": L((CHAPA_C.x - W2, y, z))}   # noqa: E731
    nrm = {"E": [0.6, -0.1, -0.6], "D": [-0.6, -0.1, -0.6]}
    tronco_mesa = {"coluna1": [12, 0, 0], "coluna2": [7, 0, 0], "pescoco": [6, 0, 0], "cabeca": [8, 0, 0]}
    # ---- Édouard (a pinça das duas mãos nas bordas da chapa)
    PGd.registrar_duas_pincas(ed_p, ED_B, 0.0, "b_mostra", borda(1.10, CHAPA_C.y + 0.10), normais=nrm,
                              juntas={"coluna1": [4, 0, 0], "pescoco": [8, 0, 0], "cabeca": [8, 0, 0]})
    PGd.registrar_duas_pincas(ed_p, ED_B, 0.0, "b_assenta", borda(CHAPA_C.z), normais=nrm, juntas=tronco_mesa)
    apoio_E = {"local": L((0.52, 1.66, bz + 0.040)), "normal": [0, 0, -1], "peso_normal": 1.0}
    # (revisor v3 do T11) no T11 a mão esquerda espera no tampo ao lado da chapa: no lugar do T9 (x 0,52) os dedos
    # deitavam sobre a beira da chapa, que fica 6 cm acima do tampo (pele dentro do vidro em q150-q179)
    apoio_E11 = {"local": L((0.58, 1.74, bz + 0.040)), "normal": [0, 0, -1], "peso_normal": 1.0}   # (alcançável)
    registrar("b_solta", juntas=tronco_mesa, maos={"E": {"pega": "aberta"}, "D": {"pega": "aberta"}},
              alcance={"E": {"local": [v + d for v, d in zip(borda(CHAPA_C.z + 0.07)["E"], (0.03, 0.02, 0))],
                             "normal_local": nrm["E"], "peso_normal": 0.3},
                       "D": {"local": [v + d for v, d in zip(borda(CHAPA_C.z + 0.07)["D"], (-0.03, 0.02, 0))],
                             "normal_local": nrm["D"], "peso_normal": 0.3}})
    registrar("b_espera", juntas={"coluna1": [5, 0, 0], "pescoco": [4, 0, 0]},
              maos={"E": {"pega": "apoio"}, "D": {"pega": "relaxada"}}, alcance={"E": apoio_E})
    # o martelo: o furo do punho no meio do cabo (regra 281), o cabo 1,7 cm acima do tampo (a cabeça não entra nele)
    # (prévia 8: com o cabo em (0, 1,67) a cabeça caía no calço) o cabo mais à direita dele, a cabeça longe da chapa
    cabo = Vector((-0.10, 1.70, bz + 0.018))
    tronco_pega = dict(tronco_mesa, cabeca=[0, 0, 0])
    PGd.registrar_ponto(ed_p, ED_B, 0.0, "b_pega_martelo", "D", L(tuple(cabo)), ponto=PGd.furo_punho, pega="punho",
                        normal_local=[0.4, 0.0, -1.0], peso_normal=0.35, juntas=tronco_pega,
                        maos_extra={"E": {"pega": "apoio"}}, alcance_extra={"E": apoio_E})
    ed_p.pose("b_pega_martelo")
    bpy.context.view_layer.update()
    arm_ = ed_p.arm
    mwa = arm_.matrix_world
    furo = PGd.furo_punho(arm_, "D")
    eixo = (mwa @ arm_.pose.bones["RightHandIndex1"].head) - (mwa @ arm_.pose.bones["RightHandPinky1"].head)
    eixo.z = 0
    eixo.normalize()
    # x local do martelo = -eixo do cabo (a cabeça fica em -X local); z local (a cabeça em pé) = deitado de lado
    xl = -eixo
    yl = Vector((0, 0, 1))
    zl = xl.cross(yl).normalized()
    mdeit = Matrix((xl, yl, zl)).transposed().to_4x4()
    mdeit.translation = Vector((furo.x, furo.y, bz + 0.017)) - eixo * 0.075
    MARTELO_DEITADO["m"] = mdeit
    print(f"[medir] martelo deitado: cabo para ({eixo.x:.2f}, {eixo.y:.2f}); cabeça em "
          f"{tuple(round(v, 3) for v in (mdeit @ Vector((-0.30, 0, 0))))}")
    rel = PGd.osso_mundo(ed_p.arm, "RightHand").inverted() @ _martelo_deitado()
    # (revisor v2) pairando aberta 5 cm acima do cabo antes de fechar
    PGd.registrar_ponto(ed_p, ED_B, 0.0, "b_paira_martelo", "D", L(tuple(cabo + Vector((0, 0, 0.05))) ),
                        ponto=PGd.furo_punho, pega="punho", normal_local=[0.4, 0.0, -1.0], peso_normal=0.35,
                        juntas=tronco_pega, maos_extra={"E": {"pega": "apoio"}}, alcance_extra={"E": apoio_E})
    # a passagem: o mesmo punho, o cabo 15 cm acima do tampo (o giro do martelo leva 14+ quadros, regra 501)
    furo_alto = lambda arm, lado: PGd.furo_punho(arm, lado)          # noqa: E731
    PGd.registrar_ponto(ed_p, ED_B, 0.0, "b_levanta", "D", L(tuple(cabo + Vector((0, 0, 0.15))) ), ponto=furo_alto,
                        pega="punho", normal_local=[0.6, 0.0, -0.8], peso_normal=0.3, juntas=tronco_pega,
                        maos_extra={"E": {"pega": "apoio"}}, alcance_extra={"E": apoio_E})
    ctx["martelo_rel"] = rel
    face_l = ctx["martelo"]["face_local"]
    face = lambda arm, lado: (PGd.osso_mundo(arm, "RightHand") @ rel) @ face_l          # noqa: E731
    registrar("b_ergue", juntas={"coluna1": [2, 0, 0], "pescoco": [6, 0, 0], "cabeca": [8, 0, 0]},
              maos={"D": {"pega": "punho"}, "E": {"pega": "apoio"}},
              alcance={"D": {"local": [-0.42, -0.30, 1.28], "normal_local": [0.9, 0.0, -0.2], "peso_normal": 0.3},
                       "E": apoio_E})                 # (prévia 8: a cabeça do martelo cruzava o queixo)
    registrar("b_arma", juntas={"coluna1": [-2, 0, 0], "coluna2": [-3, 0, 0], "pescoco": [4, 0, 0],
                                "cabeca": [8, 0, 0]},
              maos={"D": {"pega": "punho"}, "E": {"pega": "apoio"}},
              alcance={"D": {"local": [-0.30, -0.18, 1.72], "normal_local": [0.9, 0.0, 0.2], "peso_normal": 0.3},
                       "E": apoio_E11})               # (revisor v3: com apoio_E2 a mão ficava na borda do inserto)
    golpe = CHAPA_C + Vector((ctx["chapa"]["centro_golpe"].x, ctx["chapa"]["centro_golpe"].y, 0.0055))
    ctx["golpe"] = golpe
    mira_golpe = golpe + Vector((0, 0, 0.002))      # (medido com a pega pelo furo: a face chega na mira)
    # (revisor v3 do T11, regra 510) o golpe com o CABO NIVELADO: com a face mirada direto, o punho caía 4 cm abaixo
    # da face do vidro, atrás da beira de trás, os dedos 2 cm dentro do tampo e o cabo cortando a quina da chapa. O
    # alcance do projeto não controla o ângulo do cabo (a palma pedida quase não muda o resultado), então a pose sai da
    # mesma cinemática do braço com outro custo: a face no ponto do golpe, o cabo deitado, a face para baixo e o punho
    # acima da chapa (`_golpe_nivelado`).
    PGd.registrar_ponto(ed_p, ED_B, 0.0, "b_golpe", "D", L(tuple(mira_golpe)), ponto=face, pega="punho",
                        normal_local=[0.9, 0.0, -0.3], peso_normal=0.2, juntas=tronco_mesa,
                        maos_extra={"E": {"pega": "apoio"}}, alcance_extra={"E": apoio_E11})
    topo_chapa = CHAPA_C.z + OO.CHAPA[2] / 2
    # a partida boa: o furo do punho onde ele fica com o cabo deitado (8 cm acima da face, 22 cm para o lado dele)
    rumo_h = Vector((golpe.x - 0.18, golpe.y - 1.74, 0.0)).normalized()
    punho_deitado = mira_golpe - rumo_h * 0.225 + Vector((0, 0, 0.082))
    PGd.registrar_ponto(ed_p, ED_B, 0.0, "b_golpe_punho", "D", L(tuple(punho_deitado)), ponto=PGd.furo_punho,
                        pega="punho", normal_local=[0.9, 0.0, -0.3], peso_normal=0.6, juntas=tronco_mesa,
                        maos_extra={"E": {"pega": "apoio"}}, alcance_extra={"E": apoio_E11})
    pose_golpe = _golpe_nivelado(ed_p, "b_golpe", rel, face_l, mira_golpe, topo_chapa + 0.045, "golpe",
                                 partidas_extra=("b_golpe_punho",))
    pose_sobe = _golpe_nivelado(ed_p, pose_golpe, rel, face_l, golpe + Vector((0, 0, 0.12)), topo_chapa + 0.16,
                                "sobe")
    # (revisor v4 do T11, regra 519) depois do golpe o martelo só se desloca, de cabo deitado, para o alto à esquerda
    # e fica ali, inteiro no quadro, enquanto a outra mão testa (a troca para b_depois girava o antebraço 79° e o
    # martelo cruzava a borda em 3 quadros; saindo de lado ele cruzaria em 1-2). Ele sai no close do Henri (T12).
    # (revisor v5) a 0,22 de altura e 6 cm mais perto do peito a cabeça vinha para a lente (2x maior, o canto fora da
    # borda esquerda) e o antebraço entrava 7 cm no colete
    pose_fora = _golpe_nivelado(ed_p, pose_sobe, rel, face_l, golpe + Vector((-0.12, 0.0, 0.16)), topo_chapa + 0.17,
                                "fora")
    for p_ in (pose_golpe, pose_sobe, pose_fora):
        _polegar_no_cabo(p_)
    # (revisor v2) depois do uso o martelo vai em pé junto ao ombro e sai pelo alto do inserto (pendurado, a mão não
    # alcançava a coxa e a cabeça afundava no tampo)
    martelo_baixo = {"local": [-0.30, -0.12, 1.40], "normal_local": [0.9, 0.0, 0.0], "peso_normal": 0.3}
    registrar("b_depois", juntas=tronco_mesa, maos={"D": {"pega": "punho"}, "E": {"pega": "aberta"}},
              alcance={"D": martelo_baixo,
                       "E": {"local": L((CHAPA_C.x + 0.10, CHAPA_C.y + 0.03, CHAPA_C.z + 0.10)),
                             "normal_local": [0, 0, -1], "peso_normal": 0.6}})
    # a mão que testa: espalmada e reta (os dedos não curvam para dentro do vidro), a palma 2,2 cm acima da face
    # (revisor v2) a palma presa no alvo pela medida (3,5 cm acima da face, deitada), dedos retos
    # (revisor v3 do T11, regra 513) a palma sobe de 3 em 3 mm até nenhuma ponta de dedo ficar dentro do vidro (o anelar
    # e o mínimo apareciam claros através dele, q185-q198)
    vidros_ = [o for o in bpy.data.objects if o.name.startswith("chapa_vidro")]
    malhas_ = [ed_p.malha] + [o for o in bpy.data.objects if o.get("mao_nova") and "opus_edouard" in o.name]
    sobe_ = 0.0
    for _ in range(9):
        PGd.registrar_ponto(ed_p, ED_B, 0.0, "b_testa", "E", L((CHAPA_C.x + 0.07, CHAPA_C.y + 0.02,
                                                               CHAPA_C.z + 0.0045 + 0.035 + sobe_)),
                            ponto=PGd.palma_ponto, pega="aberta", normal_local=[0, 0, -1], peso_normal=1.0,
                            juntas=tronco_mesa, maos_extra={"D": {"pega": "punho"}}, alcance_extra={"D": martelo_baixo})
        bpy.context.view_layer.update()
        n_ = sum(_pele_dentro(mm, v)[0] for mm in malhas_ for v in vidros_)
        print(f"[testa] palma +{sobe_ * 100:.1f} cm: {n_} vértices dentro do vidro")
        if n_ == 0:
            break
        sobe_ += 0.003
    # (revisor v4 do T11) a mesma mão 5 cm acima do toque: ela chega pairando e só então desce (ia direto do apoio
    # ao contato e arrastava os dedos pela beira da chapa)
    PGd.registrar_ponto(ed_p, ED_B, 0.0, "b_paira_testa", "E", L((CHAPA_C.x + 0.07, CHAPA_C.y + 0.02,
                                                                 CHAPA_C.z + 0.0045 + 0.035 + sobe_ + 0.05)),
                        ponto=PGd.palma_ponto, pega="aberta", normal_local=[0, 0, -1], peso_normal=1.0,
                        juntas=tronco_mesa, maos_extra={"D": {"pega": "punho"}}, alcance_extra={"D": martelo_baixo})
    # (revisor v4 do T11) antes de ir para cima do vidro a mão esquerda sobe reto do tampo, ao lado da chapa (do apoio
    # direto para a pairada ela cortava a quina da chapa em q175-q180)
    registrar("b_ergue_E11", juntas=tronco_mesa, maos={"E": {"pega": "relaxada"}, "D": {"pega": "punho"}},
              alcance={"E": {"local": L((0.56, 1.72, bz + 0.15)), "normal": [0, 0, -1], "peso_normal": 0.6},
                       "D": martelo_baixo})
    registrar("b_testa_sai", juntas=tronco_mesa, maos={"D": {"pega": "punho"}, "E": {"pega": "relaxada"}},
              alcance={"D": martelo_baixo,
                       "E": {"local": L((CHAPA_C.x + 0.10, CHAPA_C.y + 0.08, CHAPA_C.z + 0.13)),
                             "normal_local": [0, 0, -1], "peso_normal": 0.6}})
    # (revisor v1) sem martelo: as duas mãos apoiadas no tampo (penduradas, entravam nele no corte do T13)
    registrar("b_mao_vazia", juntas={"coluna1": [6, 0, 0]}, maos={"E": {"pega": "apoio"}, "D": {"pega": "apoio"}},
              alcance={"E": {"local": L((0.52, 1.68, bz + 0.040)), "normal": [0, 0, -1], "peso_normal": 1.0},
                       "D": {"local": L((0.04, 1.70, bz + 0.040)), "normal": [0, 0, -1], "peso_normal": 1.0}})
    # a chapa erguida para o Henri (na frente do peito) e de pé para a câmera no fim
    # (revisor v1, regra 495) a pinça 2,2 cm para dentro da borda e a mão virada como a chapa vai estar
    Wc = OO.CHAPA[0] / 2 - 0.022
    PGd.registrar_duas_pincas(ed_p, ED_B, 0.0, "b_ergue_chapa", {"E": [Wc, -0.40, 1.22], "D": [-Wc, -0.40, 1.22]},
                              normais={"E": [0.8, -0.1, -0.35], "D": [-0.8, -0.1, -0.35]},
                              juntas={"coluna1": [-2, 0, 0], "pescoco": [4, 0, 0], "cabeca": [6, 0, 0]})
    PGd.registrar_duas_pincas(ed_p, ED_B, 0.0, "b_apresenta", {"E": [Wc, -0.36, 1.20], "D": [-Wc, -0.36, 1.20]},
                              normais={"E": [0.9, -0.1, 0.0], "D": [-0.9, -0.1, 0.0]},
                              juntas={"coluna1": [-3, 0, 0], "pescoco": [-2, 0, 0], "cabeca": [-2, 0, 0]})
    # (Édouard volta em pé no lugar: as poses medidas mexem na raiz)
    ed_p.pose("parado")
    ed_p.colocar(ED_B, rumo=0.0)
    ae.chave(0, "b_mostra")
    ae.chave(Q_ASSENTA, "b_assenta", dur=20, antecipa=False, mola=False, atraso=False)
    ae.chave(Q_ASSENTA + 3, "b_assenta", dur=3, antecipa=False, mola=False, atraso=False)
    ae.chave(Q_SOLTA_CHAPA + 7, "b_solta", dur=7, antecipa=False, mola=False, atraso=False)
    ae.chave(52, "b_espera", dur=14)
    ae.chave(Q_PEGA_MARTELO - 6, PGd.com_mao(ed_p, "b_paira_martelo", "D", "aberta"), dur=12, antecipa=False,
             atraso=False)
    ae.chave(Q_PEGA_MARTELO, "b_pega_martelo", dur=6, antecipa=False, mola=False, atraso=False)
    ae.chave(Q_PEGA_MARTELO + 2, "b_pega_martelo", dur=2, antecipa=False, mola=False, atraso=False)
    ae.chave(96, "b_levanta", dur=10, antecipa=False, atraso=False)
    ae.chave(114, "b_ergue", dur=16, atraso=False)
    ae.chave(152, "b_arma", dur=12, antecipa=True)
    ae.chave(Q_GOLPE, pose_golpe, dur=5, antecipa=False, mola=False, atraso=False)
    ae.chave(Q_GOLPE + 2, pose_golpe, dur=2, antecipa=False, mola=False, atraso=False)
    ae.chave(170, pose_sobe, dur=8, antecipa=False, mola=False, atraso=False)
    # (revisor v4 do T11) a passagem: o martelo sai de lado (só translação) e a mão esquerda chega pairando sobre o
    # vidro; depois desce (8 q), segura até o q202 e sai meio fechada. O martelo fica fora do quadro até o fim do T11.
    passagem = _troca_braco(ed_p, pose_fora, "b_paira_testa", "E")
    testa = _troca_braco(ed_p, "b_testa", pose_fora, "D")
    testa_sai = _troca_braco(ed_p, "b_testa_sai", pose_fora, "D")
    ergue_e = _troca_braco(ed_p, PP.misturar(pose_sobe, pose_fora, 0.375), "b_ergue_E11", "E")
    ae.chave(176, ergue_e, dur=6, antecipa=False, mola=False, atraso=False)
    ae.chave(186, passagem, dur=10, antecipa=False, mola=False, atraso=False)
    ae.chave(Q_TESTA, testa, dur=8, antecipa=False, mola=False, atraso=False)
    ae.chave(202, testa, dur=8, antecipa=False, mola=False, atraso=False)
    ae.chave(210, testa_sai, dur=8, antecipa=False, mola=False, atraso=False)
    ae.chave(234, "b_mao_vazia", dur=14)
    ae.chave(Q_PEGA_CHAPA, "b_assenta", dur=12, antecipa=False, atraso=False)
    ae.chave(Q_PEGA_CHAPA + 2, "b_assenta", dur=2, antecipa=False, mola=False, atraso=False)
    ae.chave(266, "b_ergue_chapa", dur=12)
    ae.chave(Q_INCLINA[1], "b_apresenta", dur=18)
    # (regra 370) nos contatos com a chapa e com o cabo a respiração e a troca de peso param (as mãos escorregavam
    # 2-7 cm: a chapa pulava ao assentar e ao ser pega, o martelo pulava para a mão)
    for de, ate in ((14, 44), (68, 92), (148, 168), (182, 200), (240, 262)):
        ae.sem_vida(de, ate)
    ae.virar(262, RUMO_MOSTRA - 15, quadros=14)
    ae.virar(298, -(RUMO_MOSTRA - 15) - 6, quadros=14)
    chapa_c = lambda q: ctx.get("chapa_q", {}).get(q, CHAPA_C)       # noqa: E731
    ae.olhar(-10, chapa_c, cruza=8, tronco=True, peito=0.0)
    ae.olhar(44, ah, cruza=10)
    # (revisor v1, regra 500) alvos altos: com o cabelo alto o rosto some antes do limite de graus
    ae.olhar(66, lambda q: _martelo_deitado().translation + Vector((0, -0.12, 0.32)), cruza=8, tronco=True, peito=0.0)
    ae.olhar(110, lambda q: CHAPA_C + Vector((0, 0, 0.45)), cruza=8, tronco=True, peito=0.0)
    ae.olhar(208, ah, cruza=10)
    ae.olhar(240, lambda q: chapa_c(q) + Vector((0, 0, 0.12)), cruza=8, tronco=True, peito=0.0)
    ae.olhar(270, ah, cruza=10)
    ae.olhar(306, Vector((0.20, 0.86, 1.48)), cruza=10)                         # a lente do close final
    expressao(ae, 0, ate=40, sobrancelha=0, boca=0)
    # (revisor v1, regra 498) "sorriso_fechado" não existe nas camadas do Édouard: cai na boca do desenho
    expressao(ae, 41, ate=62, sobrancelha="contente", boca="sorriso", palpebra="aberta")   # seguro de si
    expressao(ae, 63, ate=208, sobrancelha="brava", boca=0, olhar=(0, 14))               # concentrado no golpe
    expressao(ae, 209, ate=262, sobrancelha="contente", boca="sorriso", palpebra="aberta")
    expressao(ae, 263, ate=305, sobrancelha="contente", boca="sorriso", palpebra="aberta")
    # (revisor v1) o fim: sorriso que aparece sob o bigode ("riso") e os olhos em arco (regras 391 e 397)
    expressao(ae, 306, ate=317, sobrancelha="contente", boca="sorriso", palpebra="aberta")
    expressao(ae, 318, ate=319, sobrancelha="contente", boca="sorriso", palpebra="meio")
    expressao(ae, 320, ate=N, sobrancelha="contente", boca="riso", palpebra="feliz")
    # (revisor v2) dois balanços de riso de 8 quadros: o orgulho que ri, não o rosto parado de olhos fechados
    ae.camada(322, lambda qq: {"juntas": {"cabeca": [6.0 * math.sin(2 * math.pi * qq / 8.0) ** 2, 0, 0],
                                          "pescoco": [2.5 * math.sin(2 * math.pi * qq / 8.0) ** 2, 0, 0]}}, ate=338)
    ae.sem_piscar(Q_GOLPE - 6, Q_GOLPE + 4)
    # ---- Henri
    pens = PP.POSES["pensar.D"]
    # (prévia 7: a mão no queixo lia "comendo") cético de mãos na cintura, cabeça para trás
    mc = PP.POSES["maos_na_cintura"]
    registrar("h_cetico", juntas={**{k: list(v) for k, v in mc["juntas"].items()}, "cabeca": [-4, 0, 6],
                                  "coluna1": [-4, 0, 0]},
              maos=dict(mc["maos"]), alcance={k: dict(v) for k, v in mc["alcance"].items()})
    registrar("h_alarme", juntas={"coluna1": [-1, 0, 0], "coluna2": [-2, 0, 0], "clavicula.E": [0, 8, 0],
                                  "clavicula.D": [0, 8, 0]},
              maos={"E": {"pega": "aberta"}, "D": {"pega": "aberta"}},
              alcance={"E": {"local": [0.30, -0.32, 1.06], "normal_local": [0.3, -1, 0.1], "peso_normal": 0.4},
                       "D": {"local": [-0.30, -0.32, 1.06], "normal_local": [-0.3, -1, 0.1], "peso_normal": 0.4}})
    registrar("h_olha", juntas={"coluna1": [8, 0, 0], "coluna2": [4, 0, 0], "pescoco": [6, 0, 0]},
              maos={"E": {"pega": "relaxada"}, "D": {"pega": "relaxada"}})
    # (revisor v1) a pegada "aponta" (um dedo só) e o giro do antebraço menor (a manga furava)
    registrar("h_aponta", juntas={"coluna1": [2, 0, 0], "braco.D": [74, -30, 0], "antebraco.D": [14, 0, -20]},
              maos={"E": {"pega": "relaxada"}, "D": {"pega": "aponta"}})
    registrar("h_aponta_passa", juntas={"coluna1": [1, 0, 0], "braco.D": [40, -34, 0], "antebraco.D": [40, 0, -30]},
              maos={"E": {"pega": "relaxada"}, "D": {"pega": "aponta"}})
    ah.chave(0, "h_cetico")
    ah.chave(92, "h_alarme", dur=12)
    ah.chave(200, "h_olha", dur=14)
    ah.chave(258, "h_aponta_passa", dur=8)
    ah.chave(268, "h_aponta", dur=10)
    ah.chave(304, "h_olha", dur=16)
    ah.virar(256, -90.0 - RUMO_HE, quadros=12)
    ah.camada(26, lambda qq: _que_nao(qq, periodo=16, amp=16.0, ciclos=2.0), ate=26 + 32)
    ah.camada(116, lambda qq: _recuo(qq, dur=10, amp=-5.0), ate=128)
    ah.camada(220, lambda qq: _recuo(qq, dur=8, amp=-10.0), ate=230)
    ah.olhar(-10, chapa_c, cruza=8, tronco=True)
    ah.olhar(60, lambda q: MARTELO_PIVO + Vector((0, -0.15, 0.08)), cruza=8, tronco=True)
    ah.olhar(100, lambda q: ctx.get("martelo_q", {}).get(q, Vector((0.05, 1.85, 1.35))), cruza=6)
    ah.olhar(204, lambda q: CHAPA_C + Vector((0, 0, 0.10)), cruza=6, tronco=True)
    ah.olhar(209, ae, cruza=5)                                                  # o "olha de novo": desvia...
    ah.olhar(219, lambda q: CHAPA_C + Vector((0, 0, 0.10)), cruza=3, tronco=True)   # ...e volta num tranco
    ah.olhar(258, lambda q: chapa_c(q), cruza=8)
    expressao(ah, 0, ate=90, sobrancelha="brava", boca="triste")                 # cético
    expressao(ah, 91, ate=113, sobrancelha="triste", boca=0)                     # preocupado
    expressao(ah, 114, ate=150, sobrancelha="surpresa", boca="a", palpebra="aberta", olhar=(0, -10))   # pânico
    expressao(ah, 151, ate=209, sobrancelha="triste", boca="triste")
    expressao(ah, 209, ate=218, sobrancelha="brava", boca=0)
    expressao(ah, 219, ate=262, sobrancelha="surpresa", boca="a", palpebra="aberta")   # espanto (regra 497)
    expressao(ah, 263, ate=290, sobrancelha="surpresa", boca="a", palpebra="aberta")
    expressao(ah, 291, ate=N, sobrancelha="contente", boca="sorriso")
    ah.falar(266, 20)
    ah.sem_piscar(114, 130)
    ah.sem_piscar(219, 235)
    ctx["at"] = {"opus_edouard": ae, "opus_henri": ah}
    return ctx["at"]


def _medidas_teste(ctx, quadros):
    """O martelo segue a mão a partir da pega; a chapa segue as duas pinças fora do tampo (q < Q_SOLTA_CHAPA e
    q >= Q_PEGA_CHAPA). Guarda onde estão (para os olhares e as câmeras)."""
    cmv = ctx["cmv"]
    ed = ctx["p"]["opus_edouard"]
    ctx["chapa_q"], ctx["martelo_q"] = {}, {}
    for q in range(N):
        cmv.aplicar(quadros, q)
        bpy.context.view_layer.update()
        ctx["chapa_q"][q] = _chapa_matriz(ctx, q).translation.copy()
        if Q_PEGA_MARTELO <= q < Q_LARGA_MARTELO:
            ctx["martelo_q"][q] = ((PGd.osso_mundo(ed.arm, "RightHand") @ ctx["martelo_rel"]) @
                                   ctx["martelo"]["face_local"])


def _inclina(q):
    """(revisor v1) A chapa vira em dois tempos: 35° no T13 (a face rachada para o Henri e para a câmera; deitada ela
    era um risco fino) e de pé (72°) no T14. As poses das mãos (b_ergue_chapa, b_apresenta) são resolvidas com a mão
    virada assim (regra 495)."""
    if q < 268:
        return 0.0
    if q < 300:
        return math.radians(35.0) * _liso((q - 268) / 16.0)
    return math.radians(35.0 + 37.0 * _liso((q - 300) / 18.0))


def _chapa_matriz(ctx, q):
    """A chapa nas mãos: o meio entre as duas pinças, o +X de uma pinça à outra, a face de cima inclinada para a
    frente dele por `_inclina`; deitada nos calços entre Q_SOLTA_CHAPA e Q_PEGA_CHAPA."""
    if Q_SOLTA_CHAPA <= q < Q_PEGA_CHAPA:
        return Matrix.Translation(CHAPA_C)
    arm = ctx["p"]["opus_edouard"].arm
    pe, pd = PGd.pinca_mundo(arm, "E"), PGd.pinca_mundo(arm, "D")
    c = (pe + pd) / 2
    x = pe - pd
    x.z = 0
    x = x.normalized() if x.length > 1e-6 else Vector((1, 0, 0))
    z0 = Vector((0, 0, 1))
    y0 = z0.cross(x).normalized()
    m = Matrix((x, y0, z0)).transposed().to_4x4() @ Matrix.Rotation(_inclina(q), 4, "X")
    m.translation = c
    return m


def teste_por_quadro(q, ctx, at):
    ch = ctx["chapa"]
    ch["pai"].matrix_world = _chapa_matriz(ctx, q)
    # as trincas crescem do ponto do golpe em 4 quadros (os raios de dentro para fora, depois os anéis)
    for o in ch["rachaduras"]:
        nm = o.name
        if "_anel" in nm:
            o.hide_render = q < Q_GOLPE + 3
        else:
            s = int(nm.split("_racha")[1].split("_")[1])
            o.hide_render = q < Q_GOLPE + s
    ed = ctx["p"]["opus_edouard"]
    # (revisor v4 do T11) com a lente de 26,5 mm a mão do Henri entrava pela borda direita do inserto: ele sai da
    # câmera no T11 (a sombra fica)
    # (visible_camera = False não basta: o traço do Freestyle desenhava o contorno dele na borda)
    if os.environ.get("POLEGAR_TESTE") and 144 <= q < 206:      # depuração: "f,l,g;f;f" troca só o polegar direito
        _ps = [[float(v) for v in t.split(",")] for t in os.environ["POLEGAR_TESTE"].split(";")]
        for k_, a_ in enumerate(_ps):
            a_ = (a_ + [0.0, 0.0])[:3]
            b_ = ed.arm.pose.bones[f"RightHandThumb{k_ + 1}"]
            b_.rotation_mode = "QUATERNION"
            b_.rotation_quaternion = PQ.rotacao_local(ed.arm, f"polegar{k_ + 1}.D", a_)
        bpy.context.view_layer.update()
    if "bandeira" in ctx:                            # (juiz T11 v3, E62) a sombra do primeiro plano só no inserto
        ctx["bandeira"].hide_render = not (144 <= q < 206) or bool(os.environ.get("SEM_BANDEIRA"))
    he_objs = _filhos(ctx["p"]["opus_henri"].arm)
    if "he_vis0" not in ctx:                         # o estado de cada peça dele fora do T11 (guardado uma vez)
        ctx["he_vis0"] = {o.name: o.hide_render for o in he_objs}
    no_t11 = 144 <= q < 206
    for o in he_objs:
        o.hide_render = True if no_t11 else ctx["he_vis0"].get(o.name, o.hide_render)
    mt = ctx["martelo"]["pivo"]
    if Q_PEGA_MARTELO <= q < Q_LARGA_MARTELO:
        mt.matrix_world = PGd.osso_mundo(ed.arm, "RightHand") @ ctx["martelo_rel"]
    elif q >= Q_LARGA_MARTELO:                       # largado no tampo, à direita (fora de quadro, no close do Henri)
        m = _martelo_deitado()
        m.translation = MARTELO_PIVO + Vector((-0.30, -0.10, 0.0))
        mt.matrix_world = m
    else:
        mt.matrix_world = _martelo_deitado()
    est = ctx["estrela"]
    vis = Q_GOLPE <= q < Q_GOLPE + 4
    OO.mostrar(est["pai"], vis)
    cams = ctx.get("cams")
    if vis and cams and cams[q]:
        cp = Vector(cams[q]["pos"])
        g = ctx["golpe"]
        OO.virar_para(est["pai"], g + (cp - g).normalized() * 0.05, cp, giro=21 * (q - Q_GOLPE),
                      escala=(0.8, 1.2, 1.0, 0.65)[q - Q_GOLPE])
    # a gota de suor do Henri (T10): nasce na têmpora do lado da câmera e escorre
    gt = ctx["gota"]
    vis_g = 120 <= q < 144
    OO.mostrar(gt["pai"], vis_g)
    if vis_g and cams and cams[q]:
        he = ctx["p"]["opus_henri"]
        cab = he.ator.ponto("Head")
        topo = he.ator.ponto("head_end") if "head_end" in he.arm.pose.bones else cab + Vector((0, 0, 0.2))
        cp = Vector(cams[q]["pos"])
        fr = (cp - cab)
        fr.z = 0
        fr.normalize()
        lado = Vector((fr.y, -fr.x, 0))
        u = (q - 120) / 23.0
        # (revisor v1, regra 496) a têmpora do lado da câmera, achada por um raio da câmera até a pele, 1 cm na frente
        alvo = cab + (topo - cab) * 0.80 + lado * 0.10 + fr * 0.07 - Vector((0, 0, 0.05 * u * u))   # a têmpora
        OO.mostrar(gt["pai"], False)              # o raio não pode bater na própria gota (ela fugia para a lente)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        p = alvo
        for _t in range(6):                       # (revisor v2) só vale o acerto na pele do Henri
            hit, loc, nrm, _i, ob, _mx = bpy.context.scene.ray_cast(dg, cp, (alvo - cp).normalized())
            if hit and ob is not None and (ob == he.malha or ob.parent == he.arm or ob.get("ator") == he.nome):
                p = loc + nrm * 0.008
                break
            alvo = alvo.lerp(cab + (topo - cab) * 0.7, 0.25)
        OO.mostrar(gt["pai"], True)
        OO.virar_para(gt["pai"], p, cp, escala=min(1.0, (q - 119) / 3.0))


def teste_brilhos(ctx, cams):
    b = ctx["brilho"]
    _ir(ctx, 322)
    c = ctx["chapa"]["pai"].matrix_world
    cam = Vector(cams[322]["pos"])
    p = c @ Vector((-0.07, 0.05, 0.006))
    OO.OL.brilhar(b, p + (cam - p).normalized() * 0.01, 322, cam, dur=14, pico=1.3, giro=45)


CAM_B = {
    # T8 dois em profundidade: da sala e da direita, o Henri mais perto (à direita), o Édouard atrás com a chapa
    # (revisor v1) do lado esquerdo da sala: o rosto do Henri a ~57° (de trás do ombro dele o cético não lia)
    8: {"pos": [(0.55, -0.25, 1.60), (0.62, -0.05, 1.56)], "olha": [(0.82, 1.94, 1.12), (0.82, 1.93, 1.10)],
        "lente": (24.0, 25.0)},
    # T9 médio do Édouard: da sala, da esquerda dele... (o lado do martelo), a altura do peito
    9: {"pos": [(-0.40, 0.70, 1.30), (-0.30, 0.82, 1.34)], "olha": [(0.18, 1.96, 1.02), (0.16, 1.96, 1.12)],
        "lente": (24.0, 26.0)},
    # T11 inserto da chapa: de cima e da sala, a 20°+ de queda (regra 34); o martelo entra pela direita do quadro
    # (leitura A×B: do lado esquerdo dele o inserto pulava o eixo do T9 e o martelo parecia trocar de mão) do lado
    # direito dele, o do martelo e o da câmera do T9
    11: {"pos": [(0.04, 1.10, 1.34), (0.06, 1.13, 1.32)], "olha": [(0.31, 1.60, 0.98), (0.31, 1.60, 0.98)],
         "lente": (26.5, 27.0)},             # (revisor v3: com 30->33 mm os cantos da chapa saíam pelas bordas)
    # T13 dois de perfil com a janela do fundo entre eles (a bancada embaixo)
    13: {"pos": [(0.92, -0.35, 1.52), (0.88, -0.28, 1.50)], "olha": [(0.88, 2.35, 1.26), (0.86, 2.35, 1.26)],
         "lente": (24.0, 24.0)},
}


def teste_camera(cmv, quadros, at, ctx):
    pl = CP.Plano(cmv, quadros, limites=ctx["info"]["limites"])
    cams = [None] * N
    ctx["cmv"], ctx["quadros"] = cmv, quadros
    _medidas_teste(ctx, quadros)
    CAM = dict(CAM_B)
    # T10 e T12 close do Henri: na frente dele, do lado para onde ele olha (a chapa), abaixo dos olhos
    for plano, qm in ((10, 130), (12, 226)):
        h = _cabeca(ctx, "opus_henri", qm)
        f = _frente(ctx, "opus_henri", qm)
        dirh = Vector((-f.y, f.x, 0)) * -1           # a direita dele (o lado da chapa)
        # (revisor v1) T10 na altura dos olhos e mirando o rosto (de baixo o nariz tapava um olho); T12 como estava
        dz, oz = (0.08, 0.0) if plano == 10 else (-0.02, -0.05)
        c = h + f * 0.80 + dirh * 0.16 + Vector((0, 0, dz))
        CAM[plano] = {"pos": [tuple(c + f * 0.05), tuple(c)], "olha": [tuple(h + Vector((0, 0, oz)))] * 2,
                      "lente": (33.0, 36.0)}
    # T14 close final: de frente para ele, a chapa de pé na frente do peito, o rosto em cima
    h = _cabeca(ctx, "opus_edouard", 336)
    f = _frente(ctx, "opus_edouard", 336)
    c = h + f * 1.20 + Vector((0, 0, -0.12))      # (revisor v1) mais longe: mãos e chapa com folga das bordas
    CAM[14] = {"pos": [tuple(c + f * 0.10), tuple(c)], "olha": [tuple(h + Vector((0, 0, -0.30)))] * 2,
               "lente": (28.0, 30.0)}
    tam = {8: "medio", 9: "medio", 10: "close", 11: "close", 12: "close", 13: "medio", 14: "close"}
    quem = {8: ["opus_henri", "opus_edouard"], 9: ["opus_edouard"], 10: ["opus_henri"], 11: [], 12: ["opus_henri"],
            13: ["opus_edouard", "opus_henri"], 14: ["opus_edouard"]}
    for plano, (a, b, nome) in sorted(TOM.items(), key=lambda kv: kv[1][0]):
        c = CAM[plano]
        if quem[plano]:
            tipo = "dois" if len(quem[plano]) == 2 else "unico"
            pl.tomada(a, b, tipo, [at[n] for n in quem[plano]], tamanho=tam[plano], lente=c["lente"][0], nome=nome)
        CV.trilha(cams, a, b, c["pos"], c["olha"], lente=c["lente"][0], lente_fim=c["lente"][1], nome=nome)
    CV.balanco(cams, 0, N, graus=0.3, cm=1.0, semente=13)
    _tremor(cams, Q_GOLPE, Q_GOLPE + 8, cm=1.8, graus=1.6)
    _chicote(cams, 0, 6, [34.0, 24.0, 14.0, 7.0, 3.0, 1.0])       # desce do alto (continua o chicote da cena 1)
    ctx["cams"] = cams
    teste_brilhos(ctx, cams)
    return pl, cams


def teste_medir(ctx, at):
    ed = ctx["p"]["opus_edouard"]
    for q in (Q_ASSENTA - 1, Q_ASSENTA, Q_SOLTA_CHAPA, Q_PEGA_CHAPA, Q_PEGA_CHAPA + 1):
        _ir(ctx, q)
        pe, pd = PGd.pinca_mundo(ed.arm, "E"), PGd.pinca_mundo(ed.arm, "D")
        m = ctx["chapa"]["pai"].matrix_world
        W = OO.CHAPA[0] / 2
        be, bd = m @ Vector((W, 0, 0)), m @ Vector((-W, 0, 0))
        print(f"[medir] q{q}: pinças-bordas E {(pe - be).length * 100:.1f} cm, D {(pd - bd).length * 100:.1f} cm; "
              f"chapa a z = {m.translation.z:.3f} (assentada {CHAPA_C.z:.3f})")
    for q in (Q_PEGA_MARTELO - 1, Q_PEGA_MARTELO):
        _ir(ctx, q)
        pu = PGd.furo_punho(ed.arm, "D")
        cabo = _martelo_deitado() @ Vector((-0.075, 0, 0))
        print(f"[medir] q{q}: furo do punho - cabo {(pu - cabo).length * 100:.1f} cm")
    for q in (Q_GOLPE - 1, Q_GOLPE, Q_GOLPE + 1):
        _ir(ctx, q)
        fc = (PGd.osso_mundo(ed.arm, "RightHand") @ ctx["martelo_rel"]) @ ctx["martelo"]["face_local"]
        print(f"[medir] q{q}: face do martelo a {(fc - ctx['golpe']).length * 100:.1f} cm do ponto do golpe "
              f"(z {fc.z:.3f} x chapa {ctx['golpe'].z:.3f})")
    _ir(ctx, Q_TESTA)
    c, n = PQ.palma_mundo(ed.arm, "E")
    print(f"[medir] q{Q_TESTA}: palma esquerda a {(c.z - CHAPA_C.z - 0.0045) * 100:.1f} cm da face da chapa")
    vidros = [o for o in bpy.data.objects if o.name.startswith("chapa_vidro")]
    malhas = [ed.malha] + [o for o in bpy.data.objects if o.get("mao_nova") and "opus_edouard" in o.name]
    # (revisor v3 do T11) quadro a quadro no inserto inteiro (a cada 3 de q176 pulava o golpe), e o martelo também
    martelo_m = [o for o in _filhos(ctx["martelo"]["pivo"]) if o.type == "MESH"]
    for q in range(150, 179):
        _ir(ctx, q)
        n_m = sum(_pele_dentro(o, v)[0] for o in martelo_m for v in vidros)
        n_c = sum(_pele_dentro(o, bpy.data.objects[nm])[0] for o in martelo_m
                  for nm in ("bancada_tampo",) if nm in bpy.data.objects)
        if n_m or n_c:
            print(f"[medir] q{q}: martelo dentro da chapa {n_m} vértices, dentro do tampo {n_c}")
    for q in list(range(150, 207)) + list(range(252, 360, 9)):
        _ir(ctx, q)
        n_, prof = 0, 0.0
        for mm in malhas:                         # (revisor v2) a mão nova é objeto à parte
            for v in vidros:
                a_, b_ = _pele_dentro(mm, v)
                n_, prof = n_ + a_, max(prof, b_)
        if n_:
            print(f"[medir] q{q}: pele dentro da chapa {n_} vértices ({prof:.1f} cm)")
    _ir(ctx, 330)
    m = ctx["chapa"]["pai"].matrix_world
    inc = math.degrees(math.acos(max(-1, min(1, (m.to_3x3() @ Vector((0, 0, 1))).z))))
    print(f"[medir] q330: a chapa inclinada {inc:.0f}° (de pé = 90°)")


def teste_heroi(ctx):
    # (juiz v2) a chapa sai do contorno de herói (a moldura preta de 6 px lia tablet); fica o traço fino do cenário
    return _filhos(ctx["martelo"]["pivo"])


def teste_foco(q, ctx):
    obs = _filhos(ctx["chapa"]["pai"]) + _filhos(ctx["martelo"]["pivo"]) + _filhos(ctx["estrela"]["pai"])
    if 62 <= q < 114:
        obs += _filhos(ctx["p"]["opus_edouard"].arm)
    if 114 <= q < 144 or 206 <= q < 244:
        obs = _filhos(ctx["p"]["opus_henri"].arm) + _filhos(ctx["gota"]["pai"])
    if 144 <= q < 206:
        obs += [o for o in bpy.data.objects if o.name.startswith("calco")] + _filhos(ctx["p"]["opus_edouard"].arm)
        # (juiz T11 v3, E60) no inserto visto de cima o tampo inteiro entra no foco: borrado, a mancha de luz perdia a
        # borda dura e o filete, e os calços flutuavam nítidos sobre um tampo desfocado
        if "bancada_tampo" in bpy.data.objects:
            obs.append(bpy.data.objects["bancada_tampo"])
    if q >= 306:
        obs += _filhos(ctx["p"]["opus_edouard"].arm)
    return obs


# ===================================================================== "Coffee, Now" (cafe_agora)
# Édouard atrás da bancada (ED_B), Henri ao lado dele (HE_C), também atrás da bancada. A cafeteira no tampo, à direita
# do Édouard (à esquerda na tela), com um botão vermelho grande em cima. Rumos do Édouard (giros relativos):
# 0 (para a sala) -> +45 ("Now", para o Henri) -> -30 (aponta a cafeteira) -> +30 (encara) -> -30 (aperta) -> +45.
CAFE_XY = (-0.12, 1.60)
HE_C = (1.02, 2.12)
RUMO_HC = -70.0
CF_RUMOS = [(132, 45.0, 10), (168, -75.0, 12), (206, 60.0, 8), (240, -60.0, 10), (530, 75.0, 10)]
Q_APERTA = 284
CF_GOTA = ((498, 528), (606, 720))


def _bz(ctx):
    return ctx["info"]["marcas"]["bancada_z"]


def _cafe_off(ctx):
    return Vector(ctx.get("cafe_off", (0.0, 0.0, 0.0)))


def _botao_pt(ctx):
    x, y = CAFE_XY
    return Vector((x + 0.06, y - 0.03, _bz(ctx) + 0.43 + 0.022)) + _cafe_off(ctx)


def _ponta_indicador(arm, lado):
    nm = ("Right" if lado == "D" else "Left") + "HandIndex3"
    return arm.matrix_world @ arm.pose.bones[nm].tail


def cafe_objetos(ctx):
    col = ctx["col"]
    bz = _bz(ctx)
    m_corpo = OO.OL._m("cafeteira_corpo", "#7a2a2c", "#c0483e")
    m_escuro = OO.OL._m("cafeteira_escuro", "#1e2232", "#3a3f58")
    m_metal = OO.OL._m("cafeteira_metal", "#6f7a96", "#c9d2e4")
    m_xic = OO.OL._m("cafeteira_xicara", "#b9c3dc", "#fbf4ea")
    m_bot = OO.OL._m("cafeteira_botao", "#a3161c", "#f0402e")
    m_cafe = OO.OL._m("cafeteira_cafe", "#2a160e", "#5a3320")
    x, y = CAFE_XY
    P_ = OO.P
    pai = bpy.data.objects.new("cafeteira", None)
    col.objects.link(pai)
    pai.location = (x, y, bz)
    loc = lambda a, b, c: (x + a, y + b, bz + c)     # noqa: E731
    pecas = [
        P_.caixa("cafeteira_base", loc(0, 0, 0.02), (0.30, 0.26, 0.04), m_escuro, col),
        P_.caixa("cafeteira_costas", loc(0, 0.08, 0.22), (0.30, 0.10, 0.40), m_corpo, col),
        P_.caixa("cafeteira_topo", loc(0, -0.01, 0.38), (0.30, 0.28, 0.10), m_corpo, col),
        P_.caixa("cafeteira_painel", loc(-0.07, -0.152, 0.385), (0.10, 0.006, 0.05), m_escuro, col),
        P_.caixa("cafeteira_bico", loc(0, -0.06, 0.315), (0.06, 0.06, 0.04), m_metal, col),
        P_.caixa("cafeteira_grelha", loc(0, -0.04, 0.045), (0.20, 0.16, 0.01), m_metal, col),
        OO.OL._cil("cafeteira_xicara", loc(0, -0.05, 0.05), loc(0, -0.05, 0.13), 0.042, m_xic, col, 24),
        OO.OL._cil("cafeteira_botao_aro", loc(0.06, -0.03, 0.43), loc(0.06, -0.03, 0.438), 0.042, m_escuro, col, 24),
    ]
    for o in pecas:
        mw = o.matrix_world.copy()
        o.parent = pai
        o.matrix_world = mw
        o["sem_colisao"] = True
    bot = OO.OL._cil("cafeteira_botao", (0, 0, 0), (0, 0, 0.02), 0.032, m_bot, col, 24)
    bot.parent = pai
    bot.location = (0.06, -0.03, 0.432)
    bot["sem_colisao"] = True
    jato = OO.OL._cil("cafeteira_jato", (0, 0, 0), (0, 0, -1.0), 0.010, m_cafe, col, 12)
    OO.OL._assar(jato)                                  # a origem no topo: a escala z estica para baixo
    jato.parent = pai
    jato.location = (0.0, -0.06, 0.295)
    jato["sem_colisao"] = True
    ctx["cafeteira"], ctx["botao"], ctx["jato"] = pai, bot, jato
    tap = P_.caixa("cafeteira_tapete", (x, y, bz + 0.005), (0.34, 0.30, 0.01), m_escuro, col)
    tap["sem_colisao"] = True
    tap.hide_render = True
    ctx["tapete"] = tap
    # o ponteiro dos segundos do relógio da parede (QX = 1,75 em opus_cenario)
    QX, QY, QZ = 1.75, OC.FUNDO - 0.125, 2.42
    piv = bpy.data.objects.new("relogio_segundos", None)
    col.objects.link(piv)
    piv.location = (QX, QY, QZ)
    m_seg = OO.OL._m("relogio_seg_mat", "#a3161c", "#e0402e")
    sp = P_.caixa("relogio_segundos_haste", (QX, QY, QZ + 0.055), (0.006, 0.004, 0.13), m_seg, col)
    mw = sp.matrix_world.copy()
    sp.parent = piv
    sp.matrix_world = mw
    ctx["segundos"] = piv
    g = OO.gota(col, "gota", tam=0.032)
    OO.mostrar(g["pai"], False)
    ctx["gota"] = g
    for k, z in enumerate((1.25 + 0.0175, 1.70 + 0.0175)):
        for o in OO.vidraria(col, (-2.10, OC.FUNDO - 0.20), z, n=7, semente=3 + k, nome=f"vidraria{k}"):
            _sem_colisao(o)
    c = OO.caderno(col, "caderno")
    c["pai"].location = (0.62, 1.40, bz)
    c["pai"].rotation_euler = (0, 0, math.radians(180 - 8))
    _sem_colisao(c["pai"])


def cafe_roteiro(cmv, ctx):
    ed_p, he_p = ctx["p"]["opus_edouard"], ctx["p"]["opus_henri"]
    ae = cmv.ator(ed_p, ED_B, rumo=0.0)
    ah = cmv.ator(he_p, HE_C, rumo=RUMO_HC)
    bz = _bz(ctx)
    x, y = CAFE_XY
    maquina = Vector((x, y, bz + 0.30))
    botao = _botao_pt(ctx)
    # ---- Édouard
    registrar("c_apoio", juntas={"coluna1": [6, 0, 0]}, maos={"E": {"pega": "apoio"}, "D": {"pega": "apoio"}},
              alcance={"E": {"local": local_de(ED_B, 0.0, (0.50, 1.70, bz + 0.040)), "normal": [0, 0, -1],
                             "peso_normal": 1.0},
                       "D": {"local": local_de(ED_B, 0.0, (0.12, 1.72, bz + 0.040)), "normal": [0, 0, -1],
                             "peso_normal": 1.0}})
    registrar("c_firme", juntas={"coluna1": [-2, 0, 0], "pescoco": [2, 0, 0]},
              maos={"E": {"pega": "relaxada"}, "D": {"pega": "relaxada"}})
    ombro = Vector((ED_B[0], ED_B[1], 1.42))
    alvo_dedo = ombro + (maquina + Vector((0, 0, 0.15)) - ombro).normalized() * 0.58
    registrar("c_aponta", juntas={"coluna1": [4, 0, 0], "pescoco": [4, 0, 0]},
              maos={"E": {"pega": "relaxada"}, "D": {"pega": "aponta"}},
              alcance={"D": {"local": local_de(ED_B, -30.0, tuple(alvo_dedo)), "normal_local": [0, 0, -1],
                             "peso_normal": 0.3}})
    tronco_aperta = {"coluna1": [14, 0, 0], "coluna2": [6, 0, 0], "pescoco": [4, 0, 0]}
    L30 = lambda p: local_de(ED_B, -30.0, tuple(p))       # noqa: E731
    PGd.registrar_ponto(ed_p, ED_B, -30.0, "c_paira", "D", L30(botao + Vector((0, 0, 0.09))),
                        ponto=_ponta_indicador, pega="aponta", normal_local=[0, 0, -1], peso_normal=0.3,
                        juntas=tronco_aperta, maos_extra={"E": {"pega": "relaxada"}})
    PGd.registrar_ponto(ed_p, ED_B, -30.0, "c_aperta", "D", L30(botao + Vector((0, 0, -0.004))),
                        ponto=_ponta_indicador, pega="aponta", normal_local=[0, 0, -1], peso_normal=0.3,
                        juntas=tronco_aperta, maos_extra={"E": {"pega": "relaxada"}})
    ed_p.pose("parado")
    ed_p.colocar(ED_B, rumo=0.0)
    ae.chave(0, "c_apoio")
    ae.chave(100, "c_firme", dur=12)
    ae.chave(176, "c_aponta", dur=12)
    ae.chave(198, "c_aponta", dur=4)
    ae.chave(214, "c_firme", dur=12)
    ae.chave(254, "c_paira", dur=12)
    ae.chave(Q_APERTA, "c_aperta", dur=26, antecipa=False, mola=False, atraso=False)
    ae.chave(Q_APERTA + 8, "c_aperta", dur=8, antecipa=False, mola=False, atraso=False)
    ae.chave(302, "c_paira", dur=8, antecipa=False, atraso=False)
    ae.chave(318, "c_firme", dur=14)
    ae.sem_vida(0, 96)
    ae.sem_vida(262, 300)
    for q0, d, n in CF_RUMOS:
        ae.virar(q0, d, quadros=n)
    ae.olhar(-10, ah, cruza=10)
    ae.olhar(98, Vector((0.30, 0.60, 1.62)), cruza=8)                  # para a lente do close (T2)
    ae.olhar(134, ah, cruza=6)
    ae.olhar(170, maquina, cruza=8, tronco=True)
    ae.olhar(208, ah, cruza=6)
    ae.olhar(242, botao, cruza=10, tronco=True)
    ae.olhar(304, maquina, cruza=8, tronco=True)
    ae.olhar(362, ah, cruza=8)
    ae.olhar(394, maquina, cruza=10, tronco=True)
    ae.olhar(532, ah, cruza=8)
    expressao(ae, 0, ate=100, sobrancelha="contente", boca="sorriso", palpebra="aberta")
    expressao(ae, 101, ate=360, sobrancelha="brava", boca=0, palpebra="aberta")
    expressao(ae, 361, ate=392, sobrancelha=0, boca=0, palpebra="meio")              # "That's normal."
    expressao(ae, 393, ate=528, sobrancelha="brava", boca=0, palpebra="aberta")
    expressao(ae, 529, ate=557, sobrancelha="contente", boca="riso", palpebra="feliz")
    expressao(ae, 558, ate=N, sobrancelha="contente_alta", boca="sorriso", palpebra="aberta")
    ae.falar(138, 8)                                                     # "Now."
    ae.falar(560, 26)                                                    # "Same time tomorrow?"
    ae.camada(366, lambda qq: {"juntas": {"cabeca": [7.0 * math.sin(2 * math.pi * qq / 10.0) ** 2, 0, 0]}},
              ate=386)
    ae.sem_piscar(206, 240)
    ae.sem_piscar(400, 462)
    # ---- Henri
    registrar("h_acena", juntas={"coluna1": [-2, 0, 0], "cabeca": [-3, 0, 4]},
              maos={"E": {"pega": "aberta"}, "D": {"pega": "relaxada"}},
              alcance={"E": {"local": [0.48, -0.30, 1.16], "normal_local": [0.2, -0.4, 1.0], "peso_normal": 0.4}})
    registrar("h_olha", juntas={"coluna1": [6, 0, 0], "coluna2": [3, 0, 0], "pescoco": [4, 0, 0]},
              maos={"E": {"pega": "relaxada"}, "D": {"pega": "relaxada"}})
    registrar("h_alarme", juntas={"coluna1": [-1, 0, 0], "coluna2": [-2, 0, 0], "clavicula.E": [0, 8, 0],
                                  "clavicula.D": [0, 8, 0]},
              maos={"E": {"pega": "aberta"}, "D": {"pega": "aberta"}},
              alcance={"E": {"local": [0.30, -0.32, 1.06], "normal_local": [0.3, -1, 0.1], "peso_normal": 0.4},
                       "D": {"local": [-0.30, -0.32, 1.06], "normal_local": [-0.3, -1, 0.1], "peso_normal": 0.4}})
    ah.chave(0, "h_olha")
    ah.chave(14, "h_acena", dur=12)
    ah.camada(26, lambda qq: {"juntas": {"antebraco.E": [0, 0, 14.0 * math.sin(2 * math.pi * qq / 12.0)]}},
              ate=26 + 36)
    ah.chave(84, "h_olha", dur=14)
    ah.chave(308, "h_alarme", dur=8)
    ah.chave(366, "h_olha", dur=16)
    ah.olhar(-10, ae, cruza=8)
    ah.olhar(172, maquina, cruza=8, tronco=True)
    ah.olhar(210, ae, cruza=6)
    ah.olhar(250, botao, cruza=8, tronco=True)
    ah.olhar(310, maquina, cruza=6, tronco=True)
    ah.olhar(362, ae, cruza=8)
    ah.olhar(394, maquina, cruza=10, tronco=True)
    ah.olhar(498, ae, cruza=6)
    ah.camada(308, lambda qq: _recuo(qq, dur=10, amp=-9.0), ate=320)
    ah.camada(604, lambda qq: _recuo(qq, dur=10, amp=-10.0), ate=616)
    ah.falar(22, 40)                                                     # "Let's grab coffee sometime!"
    expressao(ah, 0, ate=134, sobrancelha="contente", boca="sorriso", palpebra="aberta")
    expressao(ah, 135, ate=166, sobrancelha="surpresa", boca="o", palpebra="aberta")
    expressao(ah, 167, ate=303, sobrancelha="triste", boca="triste")
    expressao(ah, 304, ate=360, sobrancelha="surpresa", boca="a", palpebra="aberta")
    expressao(ah, 361, ate=496, sobrancelha="triste", boca="triste")
    expressao(ah, 497, ate=596, sobrancelha="surpresa", boca="o", palpebra="aberta")
    expressao(ah, 597, ate=N, sobrancelha="surpresa", boca="o", palpebra="aberta")
    ah.sem_piscar(498, 528)
    ah.sem_piscar(600, 690)
    ctx["at"] = {"opus_edouard": ae, "opus_henri": ah}
    return ctx["at"]


def cafe_por_quadro(q, ctx, at):
    off = _cafe_off(ctx)
    bz = _bz(ctx) + off.z
    x, y = CAFE_XY[0] + off.x, CAFE_XY[1] + off.y
    pai = ctx["cafeteira"]
    if "tapete" in ctx:
        ctx["tapete"].hide_render = off.z < 0.002
        ctx["tapete"].location = (x, y, _bz(ctx) + off.z / 2)
        ctx["tapete"].scale.z = max(off.z, 0.001) / 0.01
    if 304 <= q < 356:                                   # a agonia: chacoalha, mais forte no meio
        u = (q - 304) / 52.0
        amp = math.sin(math.pi * u) ** 0.6
        pai.location = (x + 0.004 * amp * math.sin(q * 2.9), y + 0.003 * amp * math.sin(q * 3.7 + 1), bz)
        pai.rotation_euler = (math.radians(1.2 * amp * math.sin(q * 4.3)), 0,
                              math.radians(1.6 * amp * math.sin(q * 3.1 + 2)))
    else:
        pai.location = (x, y, bz)
        pai.rotation_euler = (0, 0, 0)
    ctx["botao"].location.z = 0.432 - (0.009 if Q_APERTA <= q < Q_APERTA + 12 else 0.0)
    jt = ctx["jato"]
    on = 404 <= q < 556
    jt.hide_render = not on
    if on:
        jt.scale.z = 0.165 * min(1.0, (q - 403) / 5.0)
    sg = ctx["segundos"]
    sg.rotation_euler = (0, math.radians(18 + 6 * (q // 12)), 0)
    cams = ctx.get("cams")
    gt = ctx["gota"]
    faixa = next(((a, b) for a, b in CF_GOTA if a <= q < b), None)
    OO.mostrar(gt["pai"], faixa is not None)
    if faixa and cams and cams[q]:
        he = ctx["p"]["opus_henri"]
        cab = he.ator.ponto("Head")
        topo = he.ator.ponto("head_end") if "head_end" in he.arm.pose.bones else cab + Vector((0, 0, 0.2))
        cp = Vector(cams[q]["pos"])
        fr = (cp - cab)
        fr.z = 0
        fr.normalize()
        lado = Vector((fr.y, -fr.x, 0))
        u = min(1.0, (q - faixa[0]) / 40.0)
        lado_k = 0.17 if q < 596 else 0.24
        alvo = cab + (topo - cab) * 0.95 + lado * lado_k + fr * 0.03 - Vector((0, 0, 0.07 * u * u))
        OO.mostrar(gt["pai"], False)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        p = alvo
        for _t in range(6):
            hit, loc, nrm, _i, ob, _mx = bpy.context.scene.ray_cast(dg, cp, (alvo - cp).normalized())
            if hit and ob is not None and (ob == he.malha or ob.parent == he.arm or ob.get("ator") == he.nome):
                p = loc + nrm * 0.008
                break
            alvo = alvo.lerp(cab + (topo - cab) * 0.7, 0.25)
        OO.mostrar(gt["pai"], True)
        OO.virar_para(gt["pai"], p, cp, escala=min(1.0, (q - faixa[0] + 1) / 3.0))


def _cams_fixas(ctx):
    bt = _botao_pt(ctx)
    return {
        1: {"pos": [(0.62, -0.12, 1.55), (0.66, 0.08, 1.52)], "olha": [(0.66, 2.05, 1.34), (0.66, 2.05, 1.32)],
            "lente": (26.0, 27.5)},
        4: {"pos": [(0.35, -0.75, 1.60), (0.37, -0.60, 1.56)], "olha": [(0.45, 1.85, 1.15), (0.45, 1.85, 1.15)],
            "lente": (24.0, 25.0)},
        6: {"pos": [tuple(bt + Vector((-0.30, -0.52, 0.22))), tuple(bt + Vector((-0.26, -0.44, 0.19)))],
            "olha": [tuple(bt + Vector((0.04, 0.10, 0.06)))] * 2, "lente": (28.0, 31.0)},
        7: {"pos": [(0.30, -0.10, 1.50), (0.32, 0.05, 1.48)], "olha": [(0.34, 1.85, 1.20), (0.34, 1.85, 1.20)],
            "lente": (23.0, 24.0)},
        9: {"pos": [(0.15, 0.15, 1.30), (0.17, 0.27, 1.29)], "olha": [(0.32, 1.85, 1.28), (0.32, 1.85, 1.28)],
            "lente": (18.0, 19.0)},
        10: {"pos": [(1.66, 2.25, 2.32), (1.68, 2.32, 2.34)], "olha": [(1.75, 2.88, 2.42)] * 2,
             "lente": (34.0, 40.0)},
    }


def cafe_camera(cmv, quadros, at, ctx):
    pl = CP.Plano(cmv, quadros, limites=ctx["info"]["limites"])
    cams = [None] * N
    ctx["cmv"], ctx["quadros"] = cmv, quadros
    CAM = _cams_fixas(ctx)
    for plano, qm, dist, lat, lentes in ((2, 114, 0.95, 0.00, (32.0, 36.0)), (3, 150, 0.80, 0.10, (34.0, 40.0)),
                                        (8, 376, 0.90, 0.08, (32.0, 35.0))):
        h = _cabeca(ctx, "opus_edouard", qm)
        f = _frente(ctx, "opus_edouard", qm)
        lado = Vector((-f.y, f.x, 0))
        c = h + f * dist + lado * lat + Vector((0, 0, -0.03))
        CAM[plano] = {"pos": [tuple(c + f * 0.06), tuple(c)], "olha": [tuple(h + Vector((0, 0, -0.08)))] * 2,
                      "lente": lentes}
    # na linha dos olhares (o ponto de vista do outro), puxada para o lado da sala
    for plano, quem_, outro, qm, dist, lentes in ((5, "opus_edouard", "opus_henri", 222, 0.95, (36.0, 42.0)),
                                                 (11, "opus_henri", "opus_edouard", 512, 0.95, (34.0, 39.0)),
                                                 (12, "opus_edouard", "opus_henri", 562, 1.00, (32.0, 36.0)),
                                                 (13, "opus_henri", "opus_edouard", 650, 1.00, (32.0, 40.0))):
        h = _cabeca(ctx, quem_, qm)
        o_ = _cabeca(ctx, outro, qm)
        d = o_ - h
        d.z = 0
        d.normalize()
        dd = (d * 0.75 + Vector((0, -1, 0)) * 0.55).normalized()
        c = h + dd * dist + Vector((0, 0, -0.02))
        CAM[plano] = {"pos": [tuple(c + dd * 0.10), tuple(c)], "olha": [tuple(h + Vector((0, 0, -0.12)))] * 2,
                      "lente": lentes}
    tam = {1: "medio", 2: "close", 3: "close", 4: "geral", 5: "close", 6: "close", 7: "medio", 8: "close",
           9: "medio", 10: "close", 11: "close", 12: "close", 13: "close"}
    quem = {1: ["opus_henri", "opus_edouard"], 2: ["opus_edouard"], 3: ["opus_edouard"],
            4: ["opus_edouard", "opus_henri"], 5: ["opus_edouard"], 6: [], 7: ["opus_edouard", "opus_henri"],
            8: ["opus_edouard"], 9: ["opus_edouard", "opus_henri"], 10: [], 11: ["opus_henri"],
            12: ["opus_edouard"], 13: ["opus_henri"]}
    for plano, (a, b, nome) in sorted(TOM.items(), key=lambda kv: kv[1][0]):
        c = CAM[plano]
        if quem[plano]:
            tipo = "dois" if len(quem[plano]) == 2 else "unico"
            pl.tomada(a, b, tipo, [at[n] for n in quem[plano]], tamanho=tam[plano], lente=c["lente"][0], nome=nome)
        CV.trilha(cams, a, b, c["pos"], c["olha"], lente=c["lente"][0], lente_fim=c["lente"][1], nome=nome)
    CV.balanco(cams, 0, N, graus=0.3, cm=1.0, semente=13)
    _tremor(cams, 138, 144, cm=0.8, graus=0.7)
    _tremor(cams, Q_APERTA, Q_APERTA + 8, cm=1.2, graus=1.0)
    _tremor(cams, 306, 356, cm=0.6, graus=0.5)
    ctx["cams"] = cams
    return pl, cams


def cafe_medir(ctx, at):
    ed = ctx["p"]["opus_edouard"]
    bt = _botao_pt(ctx)
    for q in (Q_APERTA - 10, Q_APERTA, Q_APERTA + 6):
        _ir(ctx, q)
        d = _ponta_indicador(ed.arm, "D")
        print(f"[medir] q{q}: ponta do indicador a {(d - bt).length * 100:.1f} cm do botão (dz {(d.z - bt.z) * 100:.1f})")


def cafe_heroi(ctx):
    return _filhos(ctx["cafeteira"])


def cafe_foco(q, ctx):
    if 240 <= q < 300:
        return _filhos(ctx["cafeteira"]) + _filhos(ctx["p"]["opus_edouard"].arm)
    if 462 <= q < 496:
        return [o for o in bpy.data.objects if o.name.startswith("relogio")]
    if 496 <= q < 528 or q >= 596:
        return _filhos(ctx["p"]["opus_henri"].arm) + _filhos(ctx["gota"]["pai"])
    return _filhos(ctx["p"]["opus_edouard"].arm)


# ===================================================================== montagem da cena
ESPEC = {
    "cafe_agora": {"elenco": ["opus_edouard", "opus_henri"], "objetos": cafe_objetos, "roteiro": cafe_roteiro,
                   "camera": cafe_camera, "por_quadro": cafe_por_quadro, "foco": cafe_foco, "heroi": cafe_heroi,
                   "medir": cafe_medir},
    "opus_acidente": {"elenco": ["opus_edouard"], "objetos": acidente_objetos, "roteiro": acidente_roteiro,
                      "camera": acidente_camera, "por_quadro": acidente_por_quadro, "foco": acidente_foco,
                      "heroi": acidente_heroi, "medir": acidente_medir, "pre_medir": _medidas_acidente},
    "opus_teste": {"elenco": ["opus_edouard", "opus_henri"], "objetos": teste_objetos, "roteiro": teste_roteiro,
                   "camera": teste_camera, "por_quadro": teste_por_quadro, "foco": teste_foco, "heroi": teste_heroi,
                   "medir": teste_medir, "pre_medir": _medidas_teste},
}
E = ESPEC[GRUPO]


def texto_roteiro():
    linhas = [f'"O vidro que não estilhaça", cena "{GRUPO}" ({N} quadros a 24 q/s; refeito pelo Opus para comparar com o '
              f'Neon).']
    for nome, a, b, plano in G["tomadas"]:
        leg = [l_[2] for l_ in G.get("legendas", []) if a <= l_[0] < b]
        linhas.append(f"{nome} (quadros {a}-{b})" + (f' — legenda: "{" / ".join(leg)}"' if leg else ""))
    linhas.append("Regras: nada de pé escorregando, braço atravessando corpo ou cenário, mergulho de braço, cabeça "
                  "cortada, câmera pulando ou atravessando objeto, rosto congelado; objeto na mão segue a pinça; "
                  "a legenda (amarela, no terço de baixo, 74-84% da altura) não cobre rosto nem a ação.")
    return "\n".join(linhas)


def montar(cena):
    nome_cen, kw = G["cenario"]
    col, pers, cam, info = getattr(OC, nome_cen)(cena, PCT, **kw)
    ctx = {"cena": cena, "col": col, "pers": pers, "cam": cam, "info": info, "p": {}}
    for nome in E["elenco"]:
        ctx["p"][nome] = PG.Personagem(cena, pers, nome)
    for nome_p, pp in ctx["p"].items():          # (juiz v2) sombra do toon mais clara: sem a emenda no meio do rosto
        # (só na malha do corpo: nas mãos novas a rampa É a cor da pele, e elas ficaram brancas como luvas)
        for o in [pp.malha]:
            for sl in getattr(o, "material_slots", []):
                if sl.material and sl.material.node_tree:
                    for n_ in sl.material.node_tree.nodes:
                        if n_.type == "VALTORGB":
                            n_.color_ramp.elements[0].color = K.lin("#f3f4f9")
    CB.P.PCT = PCT
    CB.P.ESP_CENARIO = 3.0
    CB.P.MIN_COMPRIMENTO = 8.0
    CB.tinta(cena, pers, col)
    E["objetos"](ctx)
    _tinta_heroi(cena, E["heroi"](ctx))
    return ctx


def _tinta_heroi(cena, objs):
    """O objeto principal leva o contorno do personagem (6 px; regra do juiz v3)."""
    heroi = bpy.data.collections.new("objetos_heroi")
    cena.collection.children.link(heroi)
    for o in objs:
        if o.type == "MESH" and o.name not in heroi.objects:
            heroi.objects.link(o)
    fs = cena.view_layers[0].freestyle_settings
    ls = fs.linesets.new("objeto_fora")
    ls.select_by_visibility = True
    ls.select_by_edge_types = True
    ls.select_by_collection = True
    ls.collection = heroi
    for t in ("silhouette", "border", "crease", "contour", "external_contour"):
        setattr(ls, "select_" + t, t == "contour")
    ls.linestyle = bpy.data.linestyles.new("tinta_objeto_fora")
    ls.linestyle.color = K.lin("#141016")[:3]
    ls.linestyle.thickness = 6.0 * PCT / 100
    ls.linestyle.caps = "ROUND"


def _salvar(nome, obj):
    os.makedirs(SAIDA, exist_ok=True)
    json.dump(obj, open(os.path.join(SAIDA, nome), "w"),
              default=lambda o: list(o) if hasattr(o, "__iter__") else str(o))


def _rumo_passo(ctx):
    d = Vector(ED_A2) - Vector(ED_A)
    return math.degrees(math.atan2(d.x, -d.y))


def preparar():
    cena = K.limpar()
    ctx = montar(cena)
    ctx["rumo_passo"] = _rumo_passo(ctx)
    os.makedirs(os.path.join(SAIDA, "revisao"), exist_ok=True)
    cmv = MV.Cena(N)
    at = E["roteiro"](cmv, ctx)
    if os.environ.get("SO_POSES"):                # depuração: os ângulos dos braços de cada chave
        for nome_a, a_ in at.items():
            for (qk, pk, *_r) in a_.chaves:
                j = pk.get("juntas", {})
                print(f"[pose] {nome_a} q{qk}: " + "  ".join(
                    f"{k}={[round(v) for v in j[k]]}" for k in ("braco.E", "antebraco.E", "mao.E", "braco.D",
                                                                "antebraco.D", "mao.D") if k in j))
        return
    quadros = cmv.preparar(conferir=False)
    if "pre_medir" in E:
        # (5ª prévia) os olhares que miram objetos medidos (a pena, o balão) só existem depois da primeira passada:
        # sem a segunda, ele olhava para o ponto de reserva (no agachamento olhava para trás, no T5 para o chão)
        ctx["cmv"], ctx["quadros"] = cmv, quadros
        E["pre_medir"](ctx, quadros)
        quadros = cmv.preparar(conferir=False)
    pl, cams = E["camera"](cmv, quadros, at, ctx)
    quadros = cmv.refinar(quadros, cams)
    ctx["quadros"] = quadros
    for a in pl.avisos:
        print("[camera]", a)
    _salvar("quadros.json", quadros)
    _salvar("camera.json", cams)
    _salvar("ctx.json", _ctx_json(ctx))
    E["medir"](ctx, at)
    if os.environ.get("SEM_REVISAO"):
        print(f"[opus] {GRUPO}: preparado sem a conferência (SEM_REVISAO)")
        return
    pq = (lambda q: E["por_quadro"](q, ctx, at))
    RA.revisar(cmv, quadros, cams, pl, SAIDA, roteiro=texto_roteiro(), por_quadro=pq)


def _ctx_json(ctx):
    out = {}
    for k in ("frasco_ini", "frasco_repouso", "gargalo_dir", "empurra", "cam3_pos", "cafe_off"):
        if k in ctx:
            out[k] = list(ctx[k])
    if "pena_mat" in ctx:
        out["pena_mat"] = {str(q): [list(r) for r in m] for q, m in ctx["pena_mat"].items()}
    if "pousado" in ctx:
        out["pousado"] = [list(r) for r in ctx["pousado"]]
    return out


def _ctx_ler(ctx):
    d = json.load(open(os.path.join(SAIDA, "ctx.json")))
    for k in ("frasco_ini", "frasco_repouso", "gargalo_dir", "empurra", "cam3_pos", "cafe_off"):
        if k in d:
            ctx[k] = Vector(d[k])
    if "pena_mat" in d:
        ctx["pena_mat"] = {int(q): Matrix(m) for q, m in d["pena_mat"].items()}
        ctx["pena_q"] = {q: m @ Vector((0, 0, 0)) for q, m in ctx["pena_mat"].items()}
    if "pousado" in d:
        ctx["pousado"] = Matrix(d["pousado"])


def render():
    cena = K.limpar()
    ctx = montar(cena)
    ctx["rumo_passo"] = _rumo_passo(ctx)
    cmv = MV.Cena(N)
    at = E["roteiro"](cmv, ctx)
    quadros = json.load(open(os.path.join(SAIDA, "quadros.json")))
    for nome, fr in quadros.items():
        for f in fr:
            f["rosto"] = {k: (tuple(v) if k == "olhar" else v) for k, v in f.get("rosto", {}).items()}
    ctx["cmv"], ctx["quadros"] = cmv, quadros
    cams = json.load(open(os.path.join(SAIDA, "camera.json")))
    ctx["cams"] = cams
    _ctx_ler(ctx)
    if "frasco_repouso" in ctx:
        ctx["frasco_q"] = {q: _frasco_centro(ctx, q) for q in range(N)}
    if GRUPO == "opus_acidente":
        # o pouso precisa do quadro Q_POUSA calculado antes (a matriz do balão pousado)
        if "pousado" not in ctx:
            _ir(ctx, Q_POUSA)
        acidente_brilhos(ctx, cams)
    if GRUPO == "opus_teste":
        teste_brilhos(ctx, cams)
    if "," in FAIXA:
        lista = [int(x) for x in FAIXA.split(",")]
    else:
        a, b = (int(x) for x in FAIXA.split(":"))
        lista = list(range(a, min(b, N)))
    cam = ctx["cam"]
    mascara = MODO == "mascara"
    if mascara:
        faixas = G.get("desfoque", [])
        lista = [q for q in lista if any(a <= q < b for (a, b, *_r) in faixas)]
        cena.render.film_transparent = True
        cena.render.use_freestyle = False
        cena.render.image_settings.color_mode = "RGBA"
        cena.eevee.taa_render_samples = 4
        branco = bpy.data.materials.new("mascara_branca")
        branco.use_nodes = True
        bn = branco.node_tree
        for nd in list(bn.nodes):
            bn.nodes.remove(nd)
        em = bn.nodes.new("ShaderNodeEmission")
        em.inputs[0].default_value = (1, 1, 1, 1)
        bn.links.new(em.outputs[0], bn.nodes.new("ShaderNodeOutputMaterial").inputs[0])
        bpy.context.view_layer.material_override = branco
        os.makedirs(os.path.join(SAIDA, "mascara"), exist_ok=True)
    luz = MODO == "luz"
    if luz:
        cena.render.film_transparent = True
        cena.render.use_freestyle = False
        cena.render.image_settings.color_mode = "RGBA"
        cena.eevee.taa_render_samples = 4
        ml = bpy.data.materials.new("mascara_luz")
        ml.use_nodes = True
        ln = ml.node_tree
        for nd in list(ln.nodes):
            ln.nodes.remove(nd)
        dif = ln.nodes.new("ShaderNodeBsdfDiffuse")
        dif.inputs[0].default_value = (1, 1, 1, 1)
        s2r = ln.nodes.new("ShaderNodeShaderToRGB")
        bw = ln.nodes.new("ShaderNodeRGBToBW")
        gt = ln.nodes.new("ShaderNodeMath")
        gt.operation = "GREATER_THAN"
        gt.inputs[1].default_value = 0.05
        em = ln.nodes.new("ShaderNodeEmission")
        ln.links.new(dif.outputs[0], s2r.inputs[0])
        ln.links.new(s2r.outputs[0], bw.inputs[0])
        ln.links.new(bw.outputs[0], gt.inputs[0])
        ln.links.new(gt.outputs[0], em.inputs[0])
        ln.links.new(em.outputs[0], ln.nodes.new("ShaderNodeOutputMaterial").inputs[0])
        bpy.context.view_layer.material_override = ml
        pers_objs = set(ctx["pers"].all_objects)

        def sem_luz_propria(o):
            for sl in getattr(o, "material_slots", []):
                if sl.material and sl.material.node_tree and \
                        any(n.type == "BSDF_DIFFUSE" for n in sl.material.node_tree.nodes):
                    return False
            return True
        pequenos = ("frasco", "reagente", "caderno", "caneta", "linha_viva", "chapa", "calco", "martelo",
                    "vidraria", "estrela", "gota", "brilho")
        for o in cena.objects:
            if o.type in ("MESH", "CURVE", "FONT"):
                o.is_holdout = o in pers_objs or sem_luz_propria(o) or o.name.startswith(pequenos)
        os.makedirs(os.path.join(SAIDA, "luz"), exist_ok=True)
    visivel0 = {o.name: o.hide_render for o in cena.objects}
    # o balão pousado precisa da matriz do quadro do pouso, mesmo renderizando só quadros depois dele
    if GRUPO == "opus_acidente" and any(q > Q_POUSA for q in lista) and "pousado" not in ctx:
        cmv.aplicar(quadros, Q_POUSA)
        bpy.context.view_layer.update()
        E["por_quadro"](Q_POUSA, ctx, at)
    for q in lista:
        if mascara:
            for o in cena.objects:
                o.hide_render = visivel0.get(o.name, o.hide_render)
        cena.frame_set(q)
        cmv.aplicar(quadros, q)
        bpy.context.view_layer.update()
        E["por_quadro"](q, ctx, at)
        cc = cams[q]
        if os.environ.get("CAM_FIXA"):            # depuração: "x,y,z;x,y,z;lente" (posição; mira; lente)
            a_, b_, c_ = os.environ["CAM_FIXA"].split(";")
            cc = {"pos": [float(v) for v in a_.split(",")], "olha": [float(v) for v in b_.split(",")],
                  "lente": float(c_)}
        CB.por_camera(cam, Vector(cc["pos"]), Vector(cc["olha"]), cc["lente"])
        if mascara:
            foco = set(E["foco"](q, ctx))
            for o in cena.objects:
                if o.type in ("MESH", "CURVE", "FONT"):
                    o.is_holdout = o not in foco
        bpy.context.view_layer.update()
        nome_q = (os.path.join(SAIDA, "mascara", f"m{q:03d}.png") if mascara else
                  os.path.join(SAIDA, "luz", f"l{q:03d}.png") if luz else
                  os.path.join(os.environ.get("SAIDA_RENDER", SAIDA), f"q{q:03d}.png"))
        cena.render.filepath = nome_q
        bpy.ops.render.render(write_still=True)
        print(f"[opus] {GRUPO} quadro {q}")


def ajustar():
    """A cafeteira segue a mão medida: a ponta do indicador no quadro do aperto define onde fica o botão (sem
    preparar de novo). Refaz a câmera do inserto (T6) e grava ctx.json / camera.json."""
    cena = K.limpar()
    ctx = montar(cena)
    cmv = MV.Cena(N)
    at = E["roteiro"](cmv, ctx)
    quadros = json.load(open(os.path.join(SAIDA, "quadros.json")))
    for nome, fr in quadros.items():
        for f in fr:
            f["rosto"] = {k: (tuple(v) if k == "olhar" else v) for k, v in f.get("rosto", {}).items()}
    ctx["cmv"], ctx["quadros"] = cmv, quadros
    cmv.aplicar(quadros, Q_APERTA)
    bpy.context.view_layer.update()
    ponta = _ponta_indicador(ctx["p"]["opus_edouard"].arm, "D")
    bt0 = _botao_pt(ctx)
    alvo = ponta + Vector((0, 0, -0.006))                 # o botão afunda 9 mm: o dedo encosta e empurra
    off = alvo - bt0
    off.z = max(0.0, off.z)
    ctx["cafe_off"] = off
    print(f"[medir] ponta em {tuple(round(v, 3) for v in ponta)}; cafeteira desloca {tuple(round(v, 3) for v in off)}")
    cams = json.load(open(os.path.join(SAIDA, "camera.json")))
    bt = _botao_pt(ctx)
    CAMF = _cams_fixas(ctx)
    for plano in (6, 7, 9):
        a, b, nome = TOM[plano]
        c = CAMF[plano]
        novos = [None] * N
        CV.trilha(novos, a, b, c["pos"], c["olha"], lente=c["lente"][0], lente_fim=c["lente"][1], nome=nome)
        CV.balanco(novos, a, b, graus=0.3, cm=1.0, semente=13)
        if plano == 6:
            _tremor(novos, Q_APERTA, Q_APERTA + 8, cm=1.2, graus=1.0)
        if plano == 7:
            _tremor(novos, 306, 356, cm=0.6, graus=0.5)
        for q in range(a, b):
            cams[q] = novos[q]
    _salvar("camera.json", cams)
    d = json.load(open(os.path.join(SAIDA, "ctx.json")))
    d["cafe_off"] = list(off)
    _salvar("ctx.json", d)
    for q in (Q_APERTA - 10, Q_APERTA, Q_APERTA + 6):
        cmv.aplicar(quadros, q)
        bpy.context.view_layer.update()
        dd = _ponta_indicador(ctx["p"]["opus_edouard"].arm, "D")
        print(f"[medir] q{q}: ponta do indicador a {(dd - bt).length * 100:.1f} cm do botão")


if MODO == "ajustar":
    ajustar()
elif MODO == "preparar":
    preparar()
else:
    render()

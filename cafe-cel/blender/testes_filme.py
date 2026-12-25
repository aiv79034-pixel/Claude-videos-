"""Os dois testes de 10 s da biblioteca do estilo (testes_linha.py): o picolé (varanda, 1905) e o micro-ondas
(laboratório, 1945). Mesmo motor do "O rebite" (levi_filme.py): cada grupo é uma cena preparada (movimento, câmera,
conferência, folhas) e renderizada sozinha.

    blender --factory-startup -b -P testes_filme.py -- <grupo> preparar [pct]
    blender --factory-startup -b -P testes_filme.py -- <grupo> render a:b|q1,q2 [pct]
    blender --factory-startup -b -P testes_filme.py -- <grupo> mascara a:b [pct]   # máscaras do desfoque (E5)
    blender --factory-startup -b -P testes_filme.py -- <grupo> luz a:b [pct]       # máscara de luz do filete (E3)
    SEM_REVISAO=1 ... preparar      teste rápido (sem a conferência longa; imprime as medidas da cena)
Grupos: picole_noite, picole_manha, micro (pastas render_tripo/testes/<grupo>/). Montagem: testes_montar.py.

Como um teste novo se escreve (o molde da biblioteca, estilo/workflow.md):
  1. testes_linha.py: tomadas (quadros), legendas em pedaços de 2-4 palavras, sons;
  2. aqui: MARCAS (onde cada um fica), POSES de alcance medidas para a marca (registrar), o roteiro (chave, olhar,
     camada, falar), as câmeras de cada tomada (posição, mira, lente no começo e no fim) e os objetos por quadro;
  3. preparar com SEM_REVISAO, olhar os quadros de conferência e as medidas, ajustar; depois preparar com a
     conferência, renderizar, montar, revisor-animacao e juiz-estilo-desenho.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camera_plano as CP  # noqa: E402
import camera_viva as CV  # noqa: E402
import cena_base as CB  # noqa: E402
import cenario_testes as CT  # noqa: E402
import kit_blender as K  # noqa: E402
import movimento as MV  # noqa: E402
import objetos_testes as OT  # noqa: E402
import personagem as PG  # noqa: E402
import pose_quadro as PQ  # noqa: E402
import poses_prontas as PP  # noqa: E402
import revisar_animacao as RA  # noqa: E402
import testes_linha as TL  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
GRUPO, MODO = args[0], args[1]
FAIXA = args[2] if MODO in ("render", "mascara", "luz") else None
PCT = int(args[-1]) if args[-1].isdigit() else 40
G = TL.GRUPOS[GRUPO]
N = G["n"]
SAIDA = os.path.join(AQUI, "render_tripo", "testes", GRUPO)
TOM = {t[3]: (t[1], t[2], t[0]) for t in G["tomadas"]}


def _liso(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def _chicote(cams, a, b, graus):
    """Passagem de chicote (régua E7): nos quadros [a, b) a mira sobe `graus[k]` (a montagem borra no sentido do
    movimento, testes_linha "borrao"). Gira a direção da câmera para cima em volta do eixo da direita dela."""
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


def expressao(a, q, ate=None, **rosto):
    a.camada(q, lambda qq, r=dict(rosto): {"rosto": r}, ate=ate)


def piscar(a, q):
    a.camada(q, lambda qq: {"rosto": {"piscar": 1.0}}, ate=q + 3)


def local_de(xy, rumo, p):
    """Ponto do mundo no referencial das poses de alcance: +X = a esquerda do personagem, -Y = a frente, Z = altura
    do chão (o chão de todos os cenários é z = 0). `xy` = onde fica o quadril; `rumo` em graus (MV.rumo_para)."""
    r = math.radians(rumo)
    frente = Vector((math.sin(r), -math.cos(r)))
    esquerda = Vector((math.cos(r), math.sin(r)))
    d = Vector((p[0] - xy[0], p[1] - xy[1]))
    return [round(d.dot(esquerda), 3), round(-d.dot(frente), 3), round(p[2], 3)]


def registrar(nome, juntas=None, maos=None, alcance=None, rosto=None, base="parado"):
    """Pose nova do teste em PP.POSES (o movimento só resolve alcance de pose com nome)."""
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
    L = "Left" if lado == "E" else "Right"
    pb = arm.pose.bones[L + "Hand"]
    c, n = PQ.palma_mundo(arm, lado)
    mw = arm.matrix_world
    y = (mw @ pb.tail - mw @ pb.head).normalized()
    y = (y - n * y.dot(n)).normalized()
    x = y.cross(n).normalized()
    m = Matrix((x, y, n)).transposed().to_4x4()
    m.translation = c
    return m


def _mostrar(o, vis):
    for x in [o] + list(o.children_recursive):
        x.hide_render = not vis
        x.hide_viewport = not vis


def _sem_colisao(o):
    for x in [o] + list(o.children_recursive):
        x["sem_colisao"] = True


def _dedos(lado, v, polegar=False):
    """Juntas dos dedos fechando `v` (0-1) por cima da pose (as camadas só somam juntas e rosto); com `polegar` o
    polegar fecha junto (sem ele, no fim do ciclo sobrava o polegar para cima: "joinha")."""
    j = {}
    for pt in PQ.DEDOS:
        if pt == "polegar":
            if polegar:
                for k in (1, 2, 3):
                    j[f"polegar{k}.{lado}"] = [PQ.CURVA_FECHA["polegar"][k - 1] * v, 0.0, 0.0]
            continue
        for k in (1, 2, 3):
            j[f"{pt}{k}.{lado}"] = [PQ.CURVA_FECHA["dedo"][k - 1] * v, 0.0, 0.0]
    return j


def _ir(ctx, at, q):
    """Põe a cena no quadro q (poses + objetos), para medir."""
    ctx["cmv"].aplicar(ctx["quadros"], q)
    bpy.context.view_layer.update()
    if "por_quadro" in E:
        E["por_quadro"](q, ctx, at)
        bpy.context.view_layer.update()


def _pele_dentro(malha, obj, folga=0.0):
    """Quantos vértices da pele (malha deformada) ficam dentro do objeto (pela caixa do objeto, no espaço dele) e a
    maior profundidade (cm). Mede o que a conferência não mede: pele x objeto solto (regra 143)."""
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


def medir(ctx, at):
    """As medidas de pega e de contato de cada grupo (impressas no log; ver regras 143-145)."""
    fn = globals().get(GRUPO + "_medir")
    if fn:
        fn(ctx, at)


# ===================================================================== pegas pela pinça (v8)
def _pinca_mundo(arm, lado):
    """O ponto entre a ponta do polegar e a do indicador (onde a pinça segura)."""
    L = "Left" if lado == "E" else "Right"
    mw = arm.matrix_world
    pi_ = mw @ arm.pose.bones[L + "HandIndex3"].tail
    pp_ = mw @ arm.pose.bones[L + "HandThumb3"].tail
    return (pi_ + pp_) / 2


def registrar_pinca(pers, PX, rumo, nome, lado, alvo_local, pega="pinca", normal=None, normal_local=None,
                    peso_normal=0.5, juntas=None, maos_extra=None, voltas=4, alcance_extra=None):
    """(v8) Pose com a PINÇA (entre a ponta do polegar e a do indicador) no alvo, não a palma: o alcance mira a palma,
    então resolve, mede onde a pinça ficou e corrige a mira (até 5 mm). Sem isso o papel do doce e a boca do saco
    ficavam 12 a 26 cm longe dos dedos e o objeto pulava para a mão."""
    alvo = list(alvo_local)
    mira = list(alvo_local)
    err = [0.0, 0.0, 0.0]
    for _ in range(voltas):
        alc = {"local": [round(v, 4) for v in mira], "peso_normal": peso_normal}
        if normal:
            alc["normal"] = normal
        if normal_local:
            alc["normal_local"] = normal_local
        maos = {lado: {"pega": pega}}
        maos.update(maos_extra or {})
        alcs = {lado: alc}
        alcs.update(alcance_extra or {})
        registrar(nome, juntas=juntas, maos=maos, alcance=alcs)
        pers._cache.pop(nome, None)
        pers.pose(nome)
        bpy.context.view_layer.update()
        pin = local_de(PX, rumo, tuple(_pinca_mundo(pers.arm, lado)))
        err = [a - b for a, b in zip(alvo, pin)]
        if max(abs(e) for e in err) < 0.005:
            break
        mira = [m + e for m, e in zip(mira, err)]
    print(f"[pinca] {nome}: erro final {max(abs(e) for e in err) * 100:.1f} cm (mira {[round(v, 3) for v in mira]})")
    return nome


# ===================================================================== o picolé: noite (planos 1-3)
# (v8, 04/12) refeito pela leitura cega da v7 e pelo autor ("as animações não foram tão refinadas, os objetos não foram
# tão bem feitos e as mãos ficaram estranhas"): a mão esquerda segura o copo por baixo (pegada de cilindro), a direita
# belisca a ponta do palito 7 cm acima da borda e mexe (as duas mãos não se empilham mais num bolo rosa); ele fica no
# corrimão, no lugar onde deixa o copo; a mãe tem um plano só dela (sem a orelha gigante na frente); o inserto mostra a
# mão deixando o copo no corrimão e depois a neve caindo e a geada subindo no copo e no corrimão.
FRANK_N = (1.60, 0.42)                       # no corrimão, ao lado de onde o copo fica (o mesmo lugar da manhã)
FRANK_N_RUMO = -20.0                         # em 3/4 para a câmera do T1, olhando o quintal
MAE = (-0.05, 1.80)                          # na soleira da porta (as costas no vão aceso)
COPO_CORRIMAO = Vector((1.75, 0.06, 0.855 + 0.055))       # o copo deixado no corrimão (meio do vidro; topo do trilho
#                                                           a 0,855)
PALITO_TOPO = 0.125                          # a ponta de cima do palito em pé, acima do meio do copo (= de manhã)
Q_SOLTA_PALITO, Q_POE, Q_SOLTA_COPO, Q_SAI = 92, 106, 111, 122   # Q_SAI = o corte para a noite (T3b)


def picole_noite_objetos(ctx):
    col = ctx["col"]
    c = OT.copo_refresco(col, "copo")
    _sem_colisao(c["pai"])
    ctx["copo"] = c
    ctx["flocos"] = OT.flocos(ctx["info"]["efeitos"], n=40)
    ctx["geada_trilho"] = OT.geada_corrimao(col, COPO_CORRIMAO + Vector((0, 0, -0.055 + 0.003)))


def _centro_copo(arm, c):
    """O copo na mão esquerda: o meio do vidro a um raio + dedo da palma, na direção da normal (os dedos por fora)."""
    M = quadro_da_mao(arm, "E")
    return M.translation + M.col[2].to_3d() * (c["raio"] + 0.028)


def picole_noite_roteiro(cmv, ctx):
    pf, pm = ctx["p"]["picole_frank"], ctx["p"]["picole_mae"]
    c = ctx["copo"]
    af = cmv.ator(pf, FRANK_N, rumo=FRANK_N_RUMO)
    am = cmv.ator(pm, MAE, rumo=MV.rumo_para(MAE, FRANK_N))
    am.chave(0, "parado")
    J = {"cabeca": [6, 0, 0], "pescoco": [4, 0, 0]}
    copo_E = {"local": [0.06, -0.22, 0.99], "normal": "dentro", "peso_normal": 0.5}
    # 1) só a mão do copo, para saber onde o copo fica; 2) a pinça direita na ponta do palito em pé, 7 cm acima
    # da borda (o palito vai do fundo do copo até a pinça)
    registrar("t_frank_copo_so", juntas=J, maos={"E": {"pega": "cilindro"}, "D": {"pega": "relaxada"}},
              alcance={"E": copo_E})
    pf._cache.pop("t_frank_copo_so", None)
    pf.pose("t_frank_copo_so")
    bpy.context.view_layer.update()
    cen = _centro_copo(pf.arm, c)
    topo = cen + Vector((0, 0, PALITO_TOPO))
    l_topo = local_de(FRANK_N, FRANK_N_RUMO, tuple(topo))
    registrar_pinca(pf, FRANK_N, FRANK_N_RUMO, "t_frank_copo", "D", l_topo, normal_local=[0, 0, -1], peso_normal=0.3,
                    juntas=J, maos_extra={"E": {"pega": "cilindro"}}, alcance_extra={"E": copo_E})
    # 3) o copo vai para o corrimão (o meio do vidro em COPO_CORRIMAO) e a mão abre e sobe
    pf._cache.pop("t_frank_copo", None)
    pf.pose("t_frank_copo")
    bpy.context.view_layer.update()
    M = quadro_da_mao(pf.arm, "E")
    desl = (M.translation - _centro_copo(pf.arm, c))            # da palma ao meio do copo (no mundo, nesta pose)
    l_poe = local_de(FRANK_N, FRANK_N_RUMO, tuple(COPO_CORRIMAO + desl))
    n_l = local_de((0, 0), FRANK_N_RUMO, tuple(M.col[2].to_3d()))      # a normal da palma (para o copo), local
    for nome_p, dz, fora, pega in (("t_frank_poe_alto.E", 0.06, 0.0, "cilindro"), ("t_frank_poe.E", 0.0, 0.0, "cilindro"),
                                   ("t_frank_solta.E", 0.03, 0.03, "relaxada"), ("t_frank_sobe.E", 0.05, 0.16, "relaxada")):
        registrar(nome_p, juntas={"cabeca": [12, 0, 0], "pescoco": [6, 0, 0], "coluna1": [6, 0, 0]},
                  maos={"E": {"pega": pega}, "D": {"pega": "relaxada"}},
                  alcance={"E": {"local": [l_poe[0] - n_l[0] * fora, l_poe[1] - n_l[1] * fora, l_poe[2] + dz],
                                 "normal": "dentro", "peso_normal": 0.5}})
    registrar("t_frank_sai", juntas={"cabeca": [0, 0, 0]}, maos={"E": {"pega": "relaxada"}, "D": {"pega": "relaxada"}})
    af.chave(0, "t_frank_copo")
    # mexe: a mão direita faz um círculo pequeno (o palito segue a pinça; o pé fica no fundo do copo)
    af.camada(0, lambda qq: {"juntas": {"mao.D": [10.0 * math.sin(2 * math.pi * qq / 14.0), 0.0,
                                                   10.0 * math.cos(2 * math.pi * qq / 14.0)]}}, ate=84)
    expressao(af, 0, ate=150, sobrancelha=0)
    af.olhar(-10, local_para_mundo(FRANK_N, FRANK_N_RUMO, (0.0, -1.5, 1.05)), cruza=8)   # mexe olhando o quintal
    af.olhar(44, am, cruza=10)                                              # a mãe chamou: olha a porta
    expressao(af, 62, ate=150, sobrancelha="triste")                       # "ah, mãe..."
    # (fora de quadro no T2) solta o palito em pé, vira para o corrimão e deixa o copo; no inserto se vê a mão
    af.chave(Q_SOLTA_PALITO, "t_frank_copo_so", dur=6, antecipa=False)
    af.olhar(94, COPO_CORRIMAO, cruza=8)
    af.chave(Q_POE - 4, "t_frank_poe_alto.E", dur=8, antecipa=False)
    af.chave(Q_POE, "t_frank_poe.E", dur=4, antecipa=False, mola=False)
    af.chave(Q_SOLTA_COPO, "t_frank_solta.E", dur=6, antecipa=False, mola=False)   # (dedos abrindo sem tranco)
    af.chave(Q_SOLTA_COPO + 6, "t_frank_sobe.E", dur=6, antecipa=False, mola=False)  # recua por cima do corrimão
    #                                     (v8b: subindo aberta, a mão lia aceno; recua para ele, meio fechada)
    af.chave(Q_SOLTA_COPO + 16, "t_frank_sai", dur=8, antecipa=False)
    # (v8) depois de soltar, vira e sai para a porta; (v8b) ele some no corte do T3 para a noite (sem sumir no meio do
    # plano com meio quadro ocupado)
    af.olhar(Q_SOLTA_COPO + 6, Vector((-0.05, 1.80, 1.20)), cruza=6)      # a cabeça vira para a porta antes do corpo
    af.andar_ate(Q_SOLTA_COPO + 12, (1.05, 0.95), ritmo=10, balanco=0.6)
    # a mãe chama: a mão direita estendida para ele na frente do peito, palma para cima, e os dedos "vem cá" (abre e
    # dobra duas vezes); depois indica a porta com a cabeça
    # (v8: dedos dobrando com a palma de frente liam "joinha"; o "vem cá" agora é o antebraço inteiro: a mão vai
    # aberta na direção dele e volta para o peito com os dedos dobrados, duas vezes)
    registrar("t_mae_vem_fora.D", juntas={"cabeca": [-3, 0, 0]}, maos={"D": {"pega": "chama", "forca": 0.7}},
              alcance={"D": {"local": [-0.16, -0.46, 1.14], "normal": "cima", "peso_normal": 0.7}})
    registrar("t_mae_vem_dentro.D", juntas={"cabeca": [-3, 0, 0]}, maos={"D": {"pega": "chama", "forca": 1.1}},
              alcance={"D": {"local": [-0.13, -0.36, 1.00], "normal": "dentro", "peso_normal": 0.4}})
    # (v8b, revisor: o T2 abria no meio da subida e a mão passava pela testa, pelo olho e pela bochecha) a subida
    # acontece ANTES do corte, no fundo do T1 (ela chama; ele olha no q44), por uma pose de passagem baixa ao lado do
    # corpo; no T2 a mão já está na frente, e só vai e volta
    registrar("t_mae_passa.D", juntas={"cabeca": [-3, 0, 0]}, maos={"D": {"pega": "chama", "forca": 0.6}},
              alcance={"D": {"local": [-0.26, -0.20, 0.92], "normal": "dentro", "peso_normal": 0.3}})
    am.chave(34, "t_mae_passa.D", dur=10, mola=False, atraso=False)
    am.chave(46, "t_mae_vem_fora.D", dur=12, antecipa=False, mola=False, atraso=False)
    for k, q_ in enumerate((64, 72)):
        am.chave(q_, "t_mae_vem_dentro.D" if k % 2 == 0 else "t_mae_vem_fora.D", dur=8, antecipa=False, mola=False,
                 atraso=False)
    # e entra em casa (vira de costas para ele no fim do plano): "todo mundo para dentro"
    am.chave(86, "parado", dur=8, antecipa=False)
    am.virar(90, 150, quadros=12)
    am.falar(40, 34)
    expressao(am, 0, ate=50, sobrancelha=0)
    expressao(am, 50, ate=150, sobrancelha="brava")
    am.olhar(-10, af, cruza=10)
    am.olhar(86, Vector((-0.6, 2.6, 1.5)), cruza=8)                     # "pra dentro!" (a cabeça indica a casa)
    return {"picole_frank": af, "picole_mae": am}


def _pega_juntas(lado, pega, forca=1.0):
    """Juntas dos dedos de uma pegada pronta (camada por cima da pose)."""
    return {k: v for k, v in PQ.expandir_maos({"maos": {lado: {"pega": pega, "forca": forca}}}).items()}


def _palito_entre(c, pe, topo, acima=0.012):
    """O palito sai do fundo do copo (pe) e passa 1,2 cm da pinça (topo)."""
    d = topo - pe
    L = d.length
    comp = c.get("palito_comp", 0.19)
    if L < 0.02:
        return L
    dirn = d.normalized()
    vis = min(comp, L + acima)
    m = dirn.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((1.0, 1.0, vis / comp, 1.0))
    m.translation = pe + dirn * vis / 2
    c["palito"].matrix_world = m
    return L


# câmera de cada plano (todas do lado do quintal da linha menino-mãe)
CAM_PN = {
    # T1 geral do quintal, na altura do olho dele: o menino no corrimão (o copo e as duas mãos acima do trilho) e a
    # mãe pequena na porta acesa, ao fundo
    1: {"pos": [(2.05, -0.62, 1.12), (2.02, -0.56, 1.12)], "olha": [(1.15, 1.10, 1.06), (1.16, 1.10, 1.07)],
        "lente": (26.0, 27.0)},
    # T2 a mãe sozinha, do lugar dele (a cabeça dele fica fora do quadro: na v7 a orelha enorme na frente lia como
    # "um ovo"); a mão chamando na frente do peito
    2: {"pos": [(0.86, 0.72, 1.20), (0.84, 0.74, 1.21)], "olha": [(-0.05, 1.80, 1.22), (-0.05, 1.80, 1.23)],
        "lente": (36.0, 38.0)},          # (v8b) o olhar dela sai à direita da lente, para onde ele está no T1
    # T3 inserto do quintal: o copo no corrimão com a casa atrás; a mão dele pousa o copo e sai; depois a neve e a
    # geada (os 4 últimos quadros sobem: chicote para a manhã)
    3: {"pos": [(1.90, -0.56, 0.94), (1.89, -0.54, 0.945)], "olha": [(1.75, 0.08, 0.90), (1.75, 0.08, 0.905)],
        "lente": (46.0, 47.0)},          # baixa: a mão e o copo (a cabeça dele fica acima do quadro)
    # (v8b) T3b, depois do corte (ele sai no corte, não some no meio do plano): de dentro da varanda para o quintal, o
    # copo no corrimão com a lua e as casas atrás, a neve caindo e a geada subindo; no fim, o chicote para a manhã
    4: {"pos": [(1.80, 0.53, 0.98), (1.79, 0.50, 0.985)], "olha": [(1.77, -0.94, 0.83), (1.765, -0.94, 0.835)],
        "lente": (45.0, 46.0)},
}
CHICOTE_PN = (146, 150, [3.0, 8.0, 16.0, 26.0])    # quadros e quanto a mira sobe (graus): a passagem para a manhã


def picole_noite_camera(cmv, quadros, at, ctx):
    pl = CP.Plano(cmv, quadros, limites=ctx["info"]["limites"])
    cams = [None] * N
    tam = {1: "geral", 2: "medio", 3: "close", 4: "close"}
    quem = {1: ["picole_frank"], 2: ["picole_mae"], 3: ["picole_frank"], 4: []}   # (v8b: T3a na conferência)
    for plano, (a, b, nome) in sorted(TOM.items(), key=lambda kv: kv[1][0]):
        c = CAM_PN[plano]
        if quem[plano]:
            pl.tomada(a, b, "unico", [at[n] for n in quem[plano]], tamanho=tam[plano], lente=c["lente"][0], nome=nome)
        CV.trilha(cams, a, b, c["pos"], c["olha"], lente=c["lente"][0], lente_fim=c["lente"][1], nome=nome)
    CV.balanco(cams, 0, N, graus=0.3, cm=1.0, semente=5)
    _chicote(cams, *CHICOTE_PN)
    return pl, cams


def picole_noite_por_quadro(q, ctx, at):
    c = ctx["copo"]
    pf, pm = ctx["p"]["picole_frank"], ctx["p"]["picole_mae"]
    rumo = pf.arm.matrix_world.to_euler().z
    pouso = _cache_noite(ctx)
    if q < Q_SOLTA_COPO:                     # na mão esquerda, em pé (até pousar no corrimão)
        cen = _centro_copo(pf.arm, c)
        if q >= Q_PODE_DESCER:               # (v8b) na descida a base nunca entra no trilho
            cen.z = max(cen.z, COPO_CORRIMAO.z)
        if q >= Q_POE:
            cen = pouso.copy()               # (v8b) onde a mão deixou (saltava ~6 cm para a marca: regra 156)
        m = Matrix.Rotation(rumo, 4, "Z")
        m.translation = cen
        c["pai"].matrix_world = m
        bpy.context.view_layer.update()
        pe = c["pai"].matrix_world @ Vector((0.0, 0.0, -c["altura"] / 2 + 0.012))
        if q < Q_SOLTA_PALITO:
            _palito_entre(c, pe, _pinca_mundo(pf.arm, "D"))
        else:
            _palito_entre(c, pe, cen + Vector((0, 0, PALITO_TOPO)), acima=0.0)
    else:                                    # no corrimão: em pé, o palito em pé no meio
        m = Matrix.Rotation(rumo, 4, "Z")
        m.translation = pouso
        c["pai"].matrix_world = m
        bpy.context.view_layer.update()
        pe = c["pai"].matrix_world @ Vector((0.0, 0.0, -c["altura"] / 2 + 0.012))
        _palito_entre(c, pe, pouso + Vector((0, 0, PALITO_TOPO)), acima=0.0)
    # o frio: a neve cai e a geada sobe no copo e no corrimão a noite toda (depois que ele entra)
    OT.geada_em(c, _liso((q - Q_SAI) / 22.0))
    OT.geada_corrimao_em(ctx["geada_trilho"], _liso((q - Q_SAI) / 24.0))
    OT.flocos_em(ctx["flocos"], q, Q_SAI, (1.45, 2.10, -0.50, -0.06, 0.86, 1.25))   # (fora do telhado)
    _mostrar(pf.malha, q < Q_SAI)            # (o menino entrou: a passagem de tempo do inserto)
    for o in getattr(pf, "maos", []):
        o.hide_render = q >= Q_SAI
    _mostrar(pm.malha, q < 100)
    for o in getattr(pm, "maos", []):
        o.hide_render = q >= 100


Q_PODE_DESCER = 96


def _cache_noite(ctx):
    """Onde o copo pousa: o meio do vidro onde a mão o deixa no Q_POE, com a base no topo do trilho."""
    if "pn_cache" in ctx:
        return ctx["pn_cache"]
    cmv, quadros = ctx.get("cmv"), ctx.get("quadros")
    if not cmv or not quadros:
        return COPO_CORRIMAO.copy()
    cmv.aplicar(quadros, Q_POE)
    bpy.context.view_layer.update()
    cen = _centro_copo(ctx["p"]["picole_frank"].arm, ctx["copo"])
    pouso = Vector((cen.x, cen.y, COPO_CORRIMAO.z))
    print(f"[medir] picolé noite: o copo pousa a {(pouso - COPO_CORRIMAO).length * 100:.1f} cm da marca")
    ctx["pn_cache"] = pouso
    q_atual = bpy.context.scene.frame_current
    cmv.aplicar(quadros, q_atual)
    bpy.context.view_layer.update()
    return pouso


def picole_noite_medir(ctx, at):
    c = ctx["copo"]
    pf = ctx["p"]["picole_frank"]
    for q in (0, 7, 14, 30, 47, 80, 90, 96, 104, 106, 108):
        _ir(ctx, at, q)
        cen = c["pai"].matrix_world.translation
        pin = _pinca_mundo(pf.arm, "D")
        topo = cen + Vector((0, 0, c["altura"] / 2))
        n, pr = _pele_dentro(pf.malha, c["palito"])
        n2, pr2 = _pele_dentro(pf.malha, c["liquido"])
        print(f"[medir] picolé noite q{q}: copo {[round(v, 3) for v in cen]}; pinça D acima da borda "
              f"{(pin.z - topo.z) * 100:.1f} cm, ao lado {(pin.xy - topo.xy).length * 100:.1f} cm; pele no palito {n} "
              f"({pr:.1f} cm), no copo {n2} ({pr2:.1f} cm)")


# ===================================================================== o picolé: manhã (planos 4-5)
# (v8) a mão direita firma o copo gelado no corrimão (pegada de cilindro) e a esquerda belisca a ponta do palito e
# puxa: o refresco sai inteiro, no formato do copo, e o copo fica VAZIO (leitura cega v7: "o copo continua cheio").
# O olhar fica no palito durante a pega (sem piscar); no close ele segura o picolé pendurado pela ponta do palito na
# frente do rosto e gira de leve para olhar.
FRANK_M = (1.72, 0.40)                       # (v8) bem na frente do copo: a mão direita firmava o copo cruzando
FRANK_M_RUMO = 0.0                           # o corpo (pele esticada no ombro, q26-34)
Q_VIRA0, Q_VIRA1 = 31, 40                    # o picolé vira na mão (gelo para cima) enquanto a mão desce para o peito


def _topo_palito_manha():
    return COPO_CORRIMAO + Vector((0.0, 0.0, PALITO_TOPO))


def local_para_mundo(xy, rumo, l):
    """Inverso de local_de: ponto local das poses -> mundo."""
    r = math.radians(rumo)
    frente = Vector((math.sin(r), -math.cos(r)))
    esquerda = Vector((math.cos(r), math.sin(r)))
    p = Vector(xy) + esquerda * l[0] - frente * l[1]
    return Vector((p.x, p.y, l[2]))


def picole_manha_objetos(ctx):
    col = ctx["col"]
    c = OT.copo_refresco(col, "copo")
    c["liquido"].hide_render = True          # o refresco virou o picolé (que está dentro do copo até ele puxar)
    c["palito"].hide_render = True
    p = OT.picole(col, "picole")
    for o in (c["pai"], p["pai"]):
        _sem_colisao(o)
    g = OT.geada_corrimao(col, COPO_CORRIMAO + Vector((0, 0, -0.055 + 0.003)))
    OT.geada_corrimao_em(g, 1.0, teto=0.45)        # (o copo branco de geada sumia no corrimão branco)
    ctx["copo"], ctx["picole"], ctx["geada_trilho"] = c, p, g


def picole_manha_roteiro(cmv, ctx):
    pf = ctx["p"]["picole_frank"]
    af = cmv.ator(pf, FRANK_M, rumo=FRANK_M_RUMO)
    topo = _topo_palito_manha()
    l_topo = local_de(FRANK_M, FRANK_M_RUMO, tuple(topo))
    # a mão direita no copo, do lado dele (a palma virada para o copo)
    lado_d = Vector((-1.0, 0.0, 0.0))                       # a direita dele (de frente para -Y)
    l_copo_D = local_de(FRANK_M, FRANK_M_RUMO, tuple(COPO_CORRIMAO + lado_d * (0.035 + 0.034) + Vector((0, 0, 0.032))))
    copo_D = {"local": list(l_copo_D), "normal": "dentro", "peso_normal": 0.6}
    J = {"cabeca": [16, 0, 0], "pescoco": [8, 0, 0], "coluna2": [6, 0, 0]}    # a cabeça desce para o copo
    for nome_p, alvo_l, pega in (("t_frank_pairar.E", (l_topo[0], l_topo[1], l_topo[2] + 0.045), "relaxada"),
                                 ("t_frank_pega.E", (l_topo[0], l_topo[1], l_topo[2] - 0.006), "pinca"),
                                 ("t_frank_puxa.E", (l_topo[0] + 0.06, l_topo[1], l_topo[2] + 0.115), "pinca")):
        registrar_pinca(pf, FRANK_M, FRANK_M_RUMO, nome_p, "E", alvo_l, pega=pega, normal="baixo", peso_normal=0.3,
                        juntas=J, maos_extra={"D": {"pega": "cilindro"}}, alcance_extra={"D": copo_D})
    # (v8) depois de puxar, vira o picolé (gelo para cima, como se segura picolé) e segura o palito com a mão fechada
    # na frente do peito; pendurado pela ponta, na altura do olho, lia "rato pelo rabo" e o braço ia acima da cabeça
    registrar_pinca(pf, FRANK_M, FRANK_M_RUMO, "t_frank_mostra.E", "E", (0.21, -0.26, 0.93), pega="punho",
                    normal="dentro", peso_normal=0.4, juntas={"cabeca": [6, 0, 0]},
                    maos_extra={"D": {"pega": "cilindro"}}, alcance_extra={"D": copo_D})
    # começa com a mão esquerda apoiada no corrimão (vindo de baixo ela atravessava o corrimão no q6)
    l_apoio = local_de(FRANK_M, FRANK_M_RUMO, (COPO_CORRIMAO.x + 0.15, COPO_CORRIMAO.y + 0.02, 0.89))
    registrar("t_frank_copo_so.D", juntas=J, maos={"E": {"pega": "apoio"}, "D": {"pega": "cilindro"}},
              alcance={"D": copo_D, "E": {"local": list(l_apoio), "normal": "baixo", "peso_normal": 0.5}})
    af.chave(0, "t_frank_copo_so.D")
    af.chave(10, "t_frank_pairar.E", dur=8, antecipa=False)
    af.chave(16, "t_frank_pega.E", dur=6, antecipa=False, mola=False, atraso=False)   # (dedos fechando sem tranco)
    af.chave(30, "t_frank_puxa.E", dur=12, antecipa=False, mola=False, atraso=False)
    af.chave(Q_VIRA1 + 2, "t_frank_mostra.E", dur=12, antecipa=False, atraso=False)
    # no close ele gira o picolé de leve (o punho), olhando (até o corte para o T6: o giro para no corte)
    af.camada(52, lambda qq: {"juntas": {"mao.E": [0.0, 0.0, 14.0 * math.sin(2 * math.pi * (qq - 52) / 30.0)]}},
              ate=N)
    # (06/12, 15 s) T6: ergue o picolé ao lado do rosto e o admira, sorrindo. (A mordida não leu: a cabeça descia por
    # cima do punho e o gelo ficava dentro do rosto; de lado só se via o punho no queixo.)
    # (revisor 06/12) a pinça a 1,07 m e 3 cm à frente deixava o palito entre o nariz e o olho: 10 cm para o lado e
    # 9 cm mais baixa, a cabeça sem subir o queixo
    registrar_pinca(pf, FRANK_M, FRANK_M_RUMO, "t_frank_ergue.E", "E", (0.29, -0.10, 0.98), pega="punho",
                    normal="dentro", peso_normal=0.4, juntas={"cabeca": [4, 0, 0]},
                    maos_extra={"D": {"pega": "cilindro"}}, alcance_extra={"D": copo_D})
    # (06/12) no T6 ele NÃO ergue o picolé: erguido, de qualquer lado, o braço não chegava ao lado da cara e o gelo caía
    # na frente do olho (3 tentativas); fica na altura do peito, girando, e ele sorri (regra 449/447)
    af.olhar(-10, topo + Vector((0, 0, 0.02)), cruza=8)                  # o palito (sem piscar na pega)
    ponto = local_para_mundo(FRANK_M, FRANK_M_RUMO, (0.21, -0.26, 1.06))
    af.olhar(32, ponto, cruza=10)                                         # o picolé na mão
    af.olhar(118, local_para_mundo(FRANK_M, FRANK_M_RUMO, (0.90, -1.20, 1.35)), cruza=12)   # ergue os olhos, contente
    #                                                                          (37° fora da lente: não encara a câmera)
    af.olhar(146, ponto, cruza=12)                                                          # e volta ao picolé
    expressao(af, 0, ate=30, sobrancelha=0)
    expressao(af, 30, ate=58, sobrancelha="surpresa", boca="o")
    expressao(af, 58, ate=105, sobrancelha="surpresa", boca="a")       # (v8b) alegria de boca aberta (o "sorriso"
    #                                                                      ondulado lia "ih", receio)
    expressao(af, 105, ate=120, sobrancelha="surpresa", boca="a")
    expressao(af, 120, ate=N, sobrancelha="contente", boca="sorriso")
    ctx["q_pega"] = 16
    return {"picole_frank": af}


CAM_PM = {
    # T4 do quintal, um pouco abaixo: o menino no corrimão da cintura para cima, o copo gelado com o palito e as duas
    # mãos (a direita no copo, a esquerda puxando); nos 4 primeiros quadros a mira desce do céu (chicote)
    # (v8b) da esquerda dele: a mão que puxa fica do lado da lente, não na frente do rosto (da direita, a mão subia
    # na frente do olho: "parece que coça a cabeça")
    4: {"pos": [(1.46, -0.52, 1.34), (1.46, -0.49, 1.34)], "olha": [(1.74, 0.26, 1.04), (1.75, 0.26, 1.05)],
        "lente": (28.0, 29.0)},          # (v8b) da direita e um pouco acima: a mão que pega fica abaixo do rosto
    #                                      (da esquerda o braço tapava o rosto inteiro; na altura da mão, o punho no olho)
    # T5 close: o rosto e o picolé pendurado na frente do queixo
    # (v8b) do mesmo lado do T4 (sem o copo pular de lado no corte) e mais aberto: o picolé inteiro no quadro (na
    # beira direita ele saía cortado)
    5: {"pos": [(1.66, -0.24, 1.18), (1.66, -0.22, 1.18)], "olha": [(1.90, 0.42, 1.10), (1.90, 0.42, 1.11)],
        "lente": (23.0, 24.0)},          # (revisor 06/12: com o close mais longo, a 26 mm o gelo saía pela borda direita)          # (v8b) close do mesmo lado do T4, 1,5 vez maior (sem pulo), rosto e picolé
    #                                      a ~14% das bordas
    # (06/12) T6 o picolé erguido: plano médio de frente, do quintal (o corrimão embaixo), mais aberto que o close (o
    # tamanho muda no corte); o gelo 29 cm para o lado do rosto. (Da esquerda dele, o lado da mão, tudo o que ele erguia
    # caía na frente da cara.)
    6: {"pos": [(1.92, -0.70, 1.06), (1.91, -0.64, 1.06)], "olha": [(1.86, 0.30, 1.06), (1.86, 0.30, 1.07)],
        "lente": (26.0, 27.0)},
}
CHICOTE_PM = (0, 4, [26.0, 16.0, 8.0, 3.0])


def picole_manha_camera(cmv, quadros, at, ctx):
    pl = CP.Plano(cmv, quadros, limites=ctx["info"]["limites"])
    cams = [None] * N
    for plano, (a, b, nome) in sorted(TOM.items(), key=lambda kv: kv[1][0]):
        c = CAM_PM[plano]
        pl.tomada(a, b, "unico", [at["picole_frank"]], tamanho="medio" if plano == 4 else "close",
                  lente=c["lente"][0], nome=nome)
        CV.trilha(cams, a, b, c["pos"], c["olha"], lente=c["lente"][0], lente_fim=c["lente"][1], nome=nome)
    CV.balanco(cams, 0, N, graus=0.3, cm=1.0, semente=6)
    _chicote(cams, *CHICOTE_PM)
    return pl, cams


def _cache_manha(ctx):
    """O deslocamento entre a pinça e a ponta do palito no quadro da pega (o picolé sai do copo sem pulo); aviso alto
    se a pinça estiver a mais de 1,5 cm da ponta (regra 144)."""
    if "pm_cache" in ctx:
        return ctx["pm_cache"]
    cmv, quadros = ctx["cmv"], ctx["quadros"]
    cmv.aplicar(quadros, ctx["q_pega"])
    bpy.context.view_layer.update()
    pf = ctx["p"]["picole_frank"]
    pin = _pinca_mundo(pf.arm, "E")
    topo = _topo_palito_manha()
    erro = (pin - topo).length
    if erro > 0.015:
        print(f"[medir] AVISO picolé manhã: a pinça pega a {erro * 100:.1f} cm da ponta do palito (máx. 1,5)")
    ctx["pm_cache"] = {"desloc": topo - pin, "erro": erro}
    q_atual = bpy.context.scene.frame_current
    cmv.aplicar(quadros, q_atual)
    bpy.context.view_layer.update()
    return ctx["pm_cache"]


def picole_manha_por_quadro(q, ctx, at):
    c, p = ctx["copo"], ctx["picole"]
    c["pai"].matrix_world = Matrix.Translation(COPO_CORRIMAO)
    OT.geada_em(c, 1.0)
    cc = _cache_manha(ctx)
    pf = ctx["p"]["picole_frank"]
    if q <= ctx["q_pega"]:
        p["pai"].matrix_world = Matrix.Translation(_topo_palito_manha())
    else:
        # na pinça (o palito na vertical); entre Q_VIRA0 e Q_VIRA1 vira 180° em volta do Y (de frente para a lente) e
        # fica de gelo para cima, com a ponta do palito dentro da mão fechada; gira com o punho em volta do palito
        pin = _pinca_mundo(pf.arm, "E") + cc["desloc"] * max(0.0, 1.0 - (q - ctx["q_pega"]) / 6.0)
        M = quadro_da_mao(pf.arm, "E")
        giro = math.atan2(M.col[1].y, M.col[1].x)
        th = -math.pi * _liso((q - Q_VIRA0) / (Q_VIRA1 - Q_VIRA0))   # (v8b) para fora: girando para o
        #                                                                   outro lado o gelo varria o copo
        p["pai"].matrix_world = (Matrix.Translation(pin) @ Matrix.Rotation(th, 4, "Y") @
                                 Matrix.Rotation(giro, 4, "Z") @ Matrix.Translation((0, 0, 0.012 * th / math.pi)))


def picole_manha_medir(ctx, at):
    pf, p = ctx["p"]["picole_frank"], ctx["picole"]
    print(f"[medir] picolé manhã: erro da pega (pinça x ponta do palito) {_cache_manha(ctx)['erro'] * 100:.1f} cm")
    for q in (10, 15, 20, 30, 40, 50, 60, 80):
        _ir(ctx, at, q)
        pin = _pinca_mundo(pf.arm, "E")
        topo = p["pai"].matrix_world.translation
        cab = pf.ator.ponto("Head", 0.08)
        bloco = p["bloco"].matrix_world.translation
        n, pr = _pele_dentro(pf.malha, p["bloco"])
        print(f"[medir] picolé manhã q{q}: pinça E -> ponta do palito {(pin - topo).length * 100:.1f} cm; gelo -> "
              f"cabeça {(bloco - cab).length * 100:.0f} cm (gelo a {bloco.z:.2f} m); pele no gelo {n} ({pr:.1f} cm)")


# ===================================================================== o micro-ondas (planos 1-5)
# (v8, 04/12) refeito pela leitura cega da v7 e pelo autor ("não dá para entender o que a pessoa está fazendo ali, não
# está claro que ferramenta ela está utilizando, e a forma como ela pega os objetos também não dá para identificar"):
# uma ação clara por plano, cada objeto visto antes de ser usado e nunca sumindo da mão.
#   T1 Percy puxa a alavanca da máquina do radar; a válvula acende e o prato solta ondas "(((".
#   T2 as ondas passam por ele; ele sente o bolso (o papel vermelho do doce à mostra desde o T1), bate a mão espalmada
#      e tira o doce pelo papel: mole, pendurado, pingando. Olha o doce e olha o prato: entendeu.
#   T3 deixa o doce no tampo (fica lá), pega o saco de milho (a espiga desenhada) pela boca enrolada e põe na frente
#      do prato.
#   T4 inserto: as ondas batem no saco, ele estufa, a boca abre e a pipoca estoura.
#   T5 Percy ri, com as mãos abertas, a pipoca voando na frente dele.
SACO_ALCA = 0.17 + 0.020                     # da base do saco até o meio da palma que belisca a boca enrolada
SACO_AJUSTE = (0.032, -0.054, 0.007)         # (local) o que a pinça erra na pega do saco no movimento (o olhar e o
#                                              tronco mexem o ombro), medido por micro_medir
BOLSO_Y = -0.125                             # (local) a frente do peito na altura do bolso (medida por micro_medir)
BOLSO = (0.13, 1.06)                         # (local x, z) o bolso de baixo do colete (v8: o do peito a pinça não
#                                              alcançava, ficava 14 cm dentro do peito); o papel do doce aparece em cima
BOLSO_Y_BAIXO = -0.20                        # (local) a frente da barriga na altura do bolso (medida por micro_medir)
ALAV_OFF, ALAV_ON = 140.0, 20.0              # ângulo da alavanca (graus em volta do X): desligada / ligada
Q_LIGA = 24                                  # a alavanca chega em cima: a válvula acende e as ondas começam


def _bolso_colete(ctx):
    """(v8b, revisor: o doce ficava colado por fora do colete, sem bolso) uma aba de bolso na cor do colete na frente
    da metade de baixo do doce. (v9: presa ao osso só uma vez, ela ficava no ar quando ele se mexia, "o retângulo
    marrom solto"; agora segue o osso do tronco em todo quadro, com o deslocamento medido no quadro da pega.)"""
    cc = _cache_micro(ctx)
    ap = ctx["p"]["micro_percy"]
    arm = ap.arm
    osso = next((n for n in ("Spine1", "Spine", "Spine2", "Hips") if n in arm.pose.bones), None)
    if not ctx.get("bolso_obj"):
        mat = OT._m("bolso_colete", "#4e3424", "#86603f")      # (v9) na cor do colete: escuro lia mancha de chocolate
        o = OT.P.caixa("bolso_colete", (0, 0, 0), (0.085, 0.008, 0.06), mat, ctx["col"])
        o["sem_colisao"] = True
        ctx["bolso_obj"] = o
    o = ctx["bolso_obj"]
    if osso and "bolso_local" in cc:
        Mb = arm.matrix_world @ arm.pose.bones[osso].matrix
        o.matrix_world = Mb @ cc["bolso_local"]


def micro_objetos(ctx):
    col = ctx["col"]
    b = OT.barra_embrulhada(col, "barra")
    s = OT.saco_espiga(col, "saco")
    pp = OT.pipocas(col, n=40)
    ond = OT.ondas(ctx["info"]["efeitos"], n=4)
    for o in [b["pai"], s["pai"]] + [d["pai"] for d in pp]:
        _sem_colisao(o)
    ctx.update({"barra": b, "saco": s, "pipocas": pp, "ondas": ond, "alavanca": ctx["info"]["alavanca"]})


def _bola_alavanca(ctx, ang):
    """Onde fica o centro da bola vermelha com a alavanca em `ang` graus."""
    piv = ctx["info"]["marcas"]["alavanca"]
    a = math.radians(ang)
    return piv + Vector((0.016, -math.sin(a) * 0.215, math.cos(a) * 0.215))


def micro_roteiro(cmv, ctx):
    M = ctx["info"]["marcas"]
    PX = M["percy"]
    rumo_p = 180.0                                            # de frente para a bancada (+Y)
    bz = M["bancada_z"]
    SACO0 = Vector((PX[0] + 0.45, 1.47, bz + 0.002))          # o saco espera no tampo, à direita dele
    pp_ = ctx["p"]["micro_percy"]
    ap = cmv.ator(pp_, PX, rumo=rumo_p)
    alvo = M["milho"]
    # ---- T1: a alavanca. A palma fica do lado de fora da bola (a bola entre a palma e a lateral da máquina)
    for nome_p, ang, dx, pega in (("t_percy_alav_pairar.E", ALAV_OFF, 0.075, "relaxada"),
                                  ("t_percy_alav_off.E", ALAV_OFF, 0.040, "cilindro"),
                                  ("t_percy_alav_on.E", ALAV_ON, 0.040, "cilindro"),
                                  ("t_percy_alav_solta.E", ALAV_ON, 0.10, "relaxada")):
        bola = _bola_alavanca(ctx, ang) + Vector((dx, 0.0, 0.0))
        if nome_p == "t_percy_alav_solta.E":          # solta para fora do gabinete (descendo rente, os dedos entravam
            bola = _bola_alavanca(ctx, ang) + Vector((0.14, -0.10, -0.05))   # 3 cm na quina, q42)
        registrar(nome_p, juntas={"cabeca": [4, 0, 0], "coluna1": [4, 0, 0]},
                  maos={"E": {"pega": pega, "forca": 1.15 if pega == "cilindro" else 1.0}},
                  alcance={"E": {"local": local_de(PX, rumo_p, tuple(bola)), "normal_local": [1, 0, 0],
                                 "peso_normal": 0.7}})
    # ---- T2: o bolso e o doce
    bx, bzz = BOLSO
    registrar("t_percy_bate_bolso.E", juntas={"cabeca": [0, 0, 0]}, maos={"E": {"pega": "apoio"}},
              alcance={"E": {"local": [bx, BOLSO_Y_BAIXO - 0.035, bzz - 0.03], "normal_local": [0, 1, 0],
                             "peso_normal": 0.6}})
    registrar("t_percy_bate_bolso2.E", juntas={"cabeca": [0, 0, 0]}, maos={"E": {"pega": "apoio"}},
              alcance={"E": {"local": [bx, BOLSO_Y_BAIXO - 0.075, bzz - 0.02], "normal_local": [0, 1, 0],
                             "peso_normal": 0.6}})
    # o papel do doce: de cabeça para baixo no bolso, a ponta do papel 4 cm acima da boca do bolso (BOLSO z)
    # (a mão de cima, de palma para baixo, não chega: a pinça fica 10 cm na frente do peito; de lado, sim)
    melhor = None
    for nl in ([-1.0, 0.0, 0.0], [-0.7, 0.6, 0.0], [0.0, 1.0, 0.0], [-0.6, 0.3, -0.6], [0.0, 0.0, -1.0]):
        registrar_pinca(pp_, PX, rumo_p, "t_percy_belisca.E", "E", (bx, BOLSO_Y_BAIXO - 0.012, bzz + 0.055),
                        normal_local=nl, peso_normal=0.5, juntas={"cabeca": [0, 0, 0]})
        e = (Vector(local_de(PX, rumo_p, tuple(_pinca_mundo(pp_.arm, "E")))) -
             Vector((bx, BOLSO_Y_BAIXO - 0.012, bzz + 0.055))).length
        if melhor is None or e < melhor[0]:
            melhor = (e, nl, dict(PP.POSES["t_percy_belisca.E"]))
    PP.POSES["t_percy_belisca.E"] = melhor[2]
    pp_._cache.pop("t_percy_belisca.E", None)
    pp_.pose("t_percy_belisca.E")
    bpy.context.view_layer.update()
    pin0 = local_de(PX, rumo_p, tuple(_pinca_mundo(pp_.arm, "E")))     # onde o papel do doce fica no bolso
    print(f"[pinca] bolso: melhor normal {melhor[1]} com erro {melhor[0] * 100:.1f} cm; doce em {pin0}")
    # a mão espalmada bate em cima do bolso, no próprio doce (v8: 8,5 cm abaixo do papel a mão ficava no ar na
    # frente da barriga e lia "mão descendo"), duas vezes
    for nome_b, dy in (("t_percy_bate_bolso.E", 0.0), ("t_percy_bate_bolso2.E", -0.035)):
        registrar(nome_b, juntas={"cabeca": [0, 0, 0]}, maos={"E": {"pega": "apoio"}},
                  alcance={"E": {"local": [pin0[0], pin0[1] - 0.03 + dy, pin0[2] - 0.035], "normal_local": [0, 1, 0],
                                 "peso_normal": 0.6}})
        pp_._cache.pop(nome_b, None)
    registrar_pinca(pp_, PX, rumo_p, "t_percy_barra.E", "E", (0.27, -0.36, 1.36), normal="baixo", peso_normal=0.3,
                    juntas={"cabeca": [0, 0, 0]})
    # ---- T3: o doce vai para o tampo (à esquerda dele, deitado), o saco vai para a frente do prato
    registrar_pinca(pp_, PX, rumo_p, "t_percy_barra_mesa.E", "E", (0.24, -0.30, bz + 0.13), normal="baixo",
                    peso_normal=0.3, juntas={"cabeca": [6, 0, 0], "coluna1": [6, 0, 0]})
    registrar_pinca(pp_, PX, rumo_p, "t_percy_barra_solta.E", "E", (0.24, -0.28, bz + 0.17), pega="aberta",
                    normal="baixo", peso_normal=0.3, juntas={"cabeca": [6, 0, 0], "coluna1": [6, 0, 0]})
    l_saco0 = local_de(PX, rumo_p, (SACO0.x, SACO0.y, bz + SACO_ALCA))
    l_alvo = local_de(PX, rumo_p, (alvo.x, alvo.y, bz + SACO_ALCA))
    sa = SACO_AJUSTE
    for nome_p, alvo_l, pega in (("t_percy_saco_pairar.D", (l_saco0[0] + sa[0], l_saco0[1] + sa[1],
                                                            l_saco0[2] + sa[2] + 0.04), "relaxada"),
                                 ("t_percy_saco_pega.D", (l_saco0[0] + sa[0], l_saco0[1] + sa[1], l_saco0[2] + sa[2]),
                                  "pinca"),
                                 ("t_percy_saco_alto.D", (l_alvo[0], l_alvo[1], l_alvo[2] + 0.07), "pinca"),
                                 ("t_percy_saco_pousa.D", (l_alvo[0], l_alvo[1], l_alvo[2]), "pinca"),
                                 ("t_percy_saco_abre.D", (l_alvo[0], l_alvo[1], l_alvo[2] + 0.02), "aberta"),
                                 ("t_percy_saco_sobe.D", (l_alvo[0] - 0.05, l_alvo[1] + 0.12, l_alvo[2] + 0.22),
                                  "relaxada")):
        registrar_pinca(pp_, PX, rumo_p, nome_p, "D", alvo_l, pega=pega, normal_local=[0, 0, -1], peso_normal=0.3,
                        juntas={"cabeca": [6, 0, 0], "coluna1": [6, 0, 0], "coluna2": [4, 0, 0]},
                        maos_extra={"E": {"pega": "relaxada"}})
    # ---- T5: as mãos abertas na altura do peito, palmas para a frente e para cima ("olha isso!")
    registrar("t_percy_riso", juntas={"coluna1": [-6, 0, 0], "cabeca": [-4, 0, 0]},
              maos={"E": {"pega": "aberta"}, "D": {"pega": "aberta"}},
              alcance={"E": {"local": [0.27, -0.20, 1.30], "normal_local": [0.3, -1, 0.6], "peso_normal": 0.4},
                       "D": {"local": [-0.27, -0.20, 1.30], "normal_local": [-0.3, -1, 0.6], "peso_normal": 0.4}})
    registrar("t_percy_riso2", juntas={"coluna1": [-8, 0, 0], "cabeca": [-8, 0, 0]},
              maos={"E": {"pega": "aberta"}, "D": {"pega": "aberta"}},
              alcance={"E": {"local": [0.29, -0.18, 1.36], "normal_local": [0.3, -1, 0.7], "peso_normal": 0.4},
                       "D": {"local": [-0.29, -0.18, 1.36], "normal_local": [-0.3, -1, 0.7], "peso_normal": 0.4}})
    registrar("t_percy_parado", maos={"E": {"pega": "relaxada"}, "D": {"pega": "relaxada"}})
    # ---- Percy
    ap.chave(0, "t_percy_alav_pairar.E")
    ap.chave(8, "t_percy_alav_off.E", dur=8, antecipa=False)
    ap.chave(Q_LIGA, "t_percy_alav_on.E", dur=14, antecipa=False, mola=False)
    ap.chave(42, "t_percy_parado", dur=16, antecipa=False)        # (v8b) solta e desce direto, sem parar no ar
    ap.olhar(-10, _bola_alavanca(ctx, ALAV_OFF), cruza=8)
    ap.olhar(Q_LIGA + 2, M["valvula"], cruza=8)
    ap.olhar(40, M["prato"], cruza=10)
    expressao(ap, 0, ate=Q_LIGA, sobrancelha=0)
    expressao(ap, Q_LIGA + 2, ate=58, sobrancelha=0, boca="sorriso")
    # T2: sente (olha o peito), bate a mão espalmada, belisca o papel e puxa o doce para fora
    ap.olhar(60, local_para_mundo(PX, rumo_p, (0.13, -0.60, 1.10)), cruza=8)
    expressao(ap, 60, ate=90, sobrancelha="brava")
    # (v8) sem a batida no bolso: espalmada contra a barriga a mão não chega (ficava no ar perto do tampo); ele olha,
    # franze a testa e vai direto com a pinça no papel do doce
    ap.chave(80, "t_percy_belisca.E", dur=12, antecipa=False)
    ap.chave(94, "t_percy_barra.E", dur=12, antecipa=False)
    ap.olhar(88, local_para_mundo(PX, rumo_p, (0.27, -0.40, 1.28)), cruza=8)   # o doce mole pendurado
    expressao(ap, 92, ate=104, sobrancelha="surpresa", boca="o")
    ap.olhar(104, M["prato"], cruza=8)                                         # olha o prato: foi a máquina
    expressao(ap, 104, ate=126, sobrancelha="surpresa", boca=0)
    # T3: o doce para o tampo, o saco para a frente do prato
    # (cada chave é o corpo inteiro: uma chave "parado" no meio puxava o braço do saco para baixo; v8 q128 a pinça
    # caía 17 cm. As poses do saco já têm o braço esquerdo solto, e as transições não se sobrepõem)
    # (dedos abrindo e fechando em 5-6 quadros: com 3-4 a conferência acusava pulo de junta nos dedos)
    ap.chave(118, "t_percy_barra_mesa.E", dur=8, antecipa=False)
    ap.chave(124, "t_percy_barra_solta.E", dur=6, antecipa=False, mola=False)
    ap.chave(132, "t_percy_saco_pairar.D", dur=8, antecipa=False)
    ap.chave(137, "t_percy_saco_pega.D", dur=5, antecipa=False, mola=False, atraso=False)
    ap.chave(144, "t_percy_saco_alto.D", dur=7, antecipa=False, mola=False, atraso=False)
    ap.chave(150, "t_percy_saco_pousa.D", dur=6, antecipa=False, mola=False, atraso=False)
    ap.chave(155, "t_percy_saco_abre.D", dur=5, antecipa=False, mola=False, atraso=False)
    ap.chave(163, "t_percy_saco_sobe.D", dur=8, antecipa=False, mola=False, atraso=False)
    ap.chave(175, "t_percy_parado", dur=12)
    ap.olhar(112, local_para_mundo(PX, rumo_p, (0.24, -0.30, bz + 0.05)), cruza=6)
    ap.olhar(126, SACO0 + Vector((0, 0, 0.30)), cruza=8)
    ap.olhar(141, alvo + Vector((0, 0, 0.30)), cruza=8)
    expressao(ap, 126, ate=200, sobrancelha=0)
    # T5: o estouro (no inserto ele espera, com o olhar no saco), depois o riso
    ap.chave(206, "t_percy_riso", dur=8)
    ap.chave(222, "t_percy_riso2", dur=10)
    ap.chave(236, "t_percy_riso", dur=10)
    expressao(ap, 200, ate=210, sobrancelha="surpresa", boca="o")
    # (revisor 06/12) com a cabeça 26-32° para baixo o nariz tapava a boca e a "surpresa" vista de cima lia brava: no
    # riso ele levanta a cabeça para a frente (ao lado da lente), boca de riso, sobrancelha contente
    ap.olhar(208, local_para_mundo(PX, rumo_p, (0.40, -1.50, 1.62)), cruza=8)
    expressao(ap, 210, ate=256, sobrancelha="contente", boca="riso")
    # (06/12, 15 s) T6: as mãos descem, o tronco vai um pouco para trás e ele olha o alto da máquina, contente
    registrar("t_percy_olha_alto", juntas={"coluna1": [-6, 0, 0], "coluna2": [-3, 0, 0]},
              maos={"E": {"pega": "relaxada"}, "D": {"pega": "relaxada"}})
    ap.chave(272, "t_percy_olha_alto", dur=16)
    ap.olhar(258, Vector((-1.05, 1.85, 1.90)), cruza=14, tronco=True)     # o topo do gabinete
    expressao(ap, 256, ate=N, sobrancelha="contente", boca="sorriso")
    ctx["q_pega_saco"], ctx["q_pousa"], ctx["q_solta_saco"] = 137, 150, 155
    ctx["q_belisca"], ctx["q_solta_barra"] = 80, 124
    ctx["q_estufa"], ctx["q_abre"], ctx["q_estoura"] = 164, 174, 176
    ctx["saco0"] = SACO0
    ctx["PX"], ctx["rumo_p"] = PX, rumo_p
    return {"micro_percy": ap}


# câmeras: atrás da bancada (do lado da parede do fundo), de onde se vê o rosto de quem fica de frente para ela
CAM_MI = {
    # T1 de trás e da direita: a máquina inteira (painel de trás aceso, a lateral com a alavanca e o aviso, o prato) e
    # o Percy da cintura para cima puxando a alavanca; o tampo só no pé do quadro
    1: {"pos": [(0.70, 2.95, 1.62), (0.65, 2.89, 1.60)], "olha": [(-0.62, 1.50, 1.28), (-0.60, 1.50, 1.29)],
        "lente": (25.0, 26.0)},
    # T2 médio do Percy (da cintura para cima), o prato na beira esquerda soltando as ondas na direção dele
    2: {"pos": [(0.32, 2.45, 1.48), (0.30, 2.41, 1.48)], "olha": [(-0.54, 1.30, 1.28), (-0.54, 1.30, 1.29)],
        "lente": (26.0, 27.5)},
    # T3 de trás, mais alto e da direita: o prato à esquerda, o doce no tampo, o saco vindo da direita para a boca
    3: {"pos": [(1.06, 2.04, 1.22), (1.03, 2.02, 1.22)], "olha": [(-0.36, 1.48, 1.06), (-0.36, 1.48, 1.06)],
        "lente": (24.0, 25.0)},          # (v8b) da direita, baixa e 30° do T2: sem pulo de corte e sem rosto de cima
    # T4 inserto: o saco na frente, o prato atrás de boca para a lente (as ondas vêm na direção do saco)
    # (v8) de lado para o feixe: o prato à esquerda, os arcos "(((" atravessando, o saco à direita
    4: {"pos": [(0.62, 2.12, 1.46), (0.60, 2.11, 1.45)], "olha": [(-0.32, 1.74, 1.02), (-0.31, 1.73, 1.03)],
        "lente": (28.0, 30.0)},          # (v8b) mais longe: o saco e o prato inteiros no quadro (perto, o saco
    #                                      ficava cortado na beira e o prato saía pelo outro lado)
    # T5 médio de frente: o riso, a pipoca voando entre ele e a lente
    5: {"pos": [(0.10, 2.40, 1.60), (0.10, 2.34, 1.60)], "olha": [(-0.38, 1.16, 1.44), (-0.38, 1.16, 1.45)],
        "lente": (28.0, 29.0)},          # (v8b) na altura do olho: de baixo, o nariz tampava a boca do riso
    # (06/12) T6 de baixo e da direita, mais aberto que o T1: a máquina inteira e ele ao lado olhando para o alto dela
    # (revisor) a mira sobe com o olhar dele, do Percy até o alto da máquina (a altura tem de se ver)
    6: {"pos": [(0.85, 2.95, 1.05), (0.82, 2.92, 1.02)], "olha": [(-0.70, 1.50, 1.30), (-0.85, 1.70, 1.78)],
        "lente": (20.0, 19.0)},
}


def micro_camera(cmv, quadros, at, ctx):
    pl = CP.Plano(cmv, quadros, limites=ctx["info"]["limites"])
    cams = [None] * N
    ctx["cmv"], ctx["quadros"] = cmv, quadros
    saco = _cache_micro(ctx)["saco_no_tampo"]
    ctx.pop("mi_cache", None)
    alvo = ctx["info"]["marcas"]["milho"]
    dx, dy = saco.x - alvo.x, saco.y - alvo.y
    print(f"[camera] saco pousa a ({dx * 100:+.1f}, {dy * 100:+.1f}) cm da marca: inserto acompanha")
    CAM = {k: {kk: (list(vv) if kk == "lente" else [tuple(p) for p in vv]) for kk, vv in c.items()}
           for k, c in CAM_MI.items()}
    for kk in ("pos", "olha"):
        CAM[4][kk] = [(p[0] + dx, p[1] + dy, p[2]) for p in CAM[4][kk]]
    tam = {1: "geral", 2: "medio", 3: "medio", 4: "close", 5: "medio", 6: "geral"}
    quem = {1: ["micro_percy"], 2: ["micro_percy"], 3: ["micro_percy"], 4: [], 5: ["micro_percy"], 6: ["micro_percy"]}
    for plano, (a, b, nome) in sorted(TOM.items(), key=lambda kv: kv[1][0]):
        c = CAM[plano]
        if quem[plano]:
            pl.tomada(a, b, "unico", [at[n] for n in quem[plano]], tamanho=tam[plano], lente=c["lente"][0], nome=nome)
        CV.trilha(cams, a, b, c["pos"], c["olha"], lente=c["lente"][0], lente_fim=c["lente"][1], nome=nome)
    CV.balanco(cams, 0, N, graus=0.3, cm=1.0, semente=8)
    ctx["cams"] = cams
    return pl, cams


def _cache_micro(ctx):
    """Onde o saco fica pousado (onde a mão o deixou, com a base no tampo) e o deslocamento palma -> boca na pega;
    onde o doce fica no tampo (onde a mão o soltou)."""
    if "mi_cache" in ctx:
        return ctx["mi_cache"]
    cmv, quadros = ctx["cmv"], ctx["quadros"]
    ap = ctx["p"]["micro_percy"]
    out = {}
    bz = ctx["info"]["marcas"]["bancada_z"]
    cmv.aplicar(quadros, ctx["q_pega_saco"])
    bpy.context.view_layer.update()
    c0 = _pinca_mundo(ap.arm, "D")
    s0 = ctx["saco0"]
    out["desloc"] = Vector((s0.x - c0.x, s0.y - c0.y, s0.z - (c0.z - SACO_ALCA)))
    out["erro_pega"] = out["desloc"].length
    cmv.aplicar(quadros, ctx["q_pousa"])
    bpy.context.view_layer.update()
    c = _pinca_mundo(ap.arm, "D")
    out["saco_no_tampo"] = Vector((c.x + out["desloc"].x, c.y + out["desloc"].y, bz + 0.002))
    out["erro_pouso"] = (c.z - SACO_ALCA + out["desloc"].z) - bz
    cmv.aplicar(quadros, ctx["q_belisca"])            # o doce espera no bolso exatamente onde a pinça vai pegar
    bpy.context.view_layer.update()
    out["pin_bolso"] = _pinca_mundo(ap.arm, "E")
    out["rumo_bolso"] = ap.arm.matrix_world.to_euler().z
    osso_b = next((n for n in ("Spine1", "Spine", "Spine2", "Hips") if n in ap.arm.pose.bones), None)
    if osso_b:                                        # (v9) o bolso no espaço do osso do tronco, neste quadro
        rz = out["rumo_bolso"]
        frente = Vector((math.sin(rz), -math.cos(rz), 0.0))
        pos = out["pin_bolso"] + frente * 0.014 + Vector((0, 0, -0.050))
        Mw = Matrix.Translation(pos) @ Matrix.Rotation(math.atan2(-frente.x, frente.y), 4, "Z")
        Mb = ap.arm.matrix_world @ ap.arm.pose.bones[osso_b].matrix
        out["bolso_local"] = Mb.inverted() @ Mw
    cmv.aplicar(quadros, ctx["q_solta_barra"] - 1)
    bpy.context.view_layer.update()
    pb = _pinca_mundo(ap.arm, "E")
    rumo_b = ap.arm.matrix_world.to_euler().z
    out["barra_pendurada"] = (Matrix.Translation(pb) @ Matrix.Rotation(rumo_b - math.pi, 4, "Z") @
                              Matrix.Rotation(math.pi, 4, "X") @ Matrix.Translation((0, 0, 0.02)) @
                              Matrix.Diagonal((1.4, 1.4, 1.4, 1.0)))
    out["barra_no_tampo"] = Vector((pb.x, pb.y, bz + 0.012))
    out["rumo"] = rumo_b
    ctx["mi_cache"] = out
    q_atual = bpy.context.scene.frame_current
    cmv.aplicar(quadros, q_atual)
    bpy.context.view_layer.update()
    return out


def micro_por_quadro(q, ctx, at):
    cc = _cache_micro(ctx)
    _bolso_colete(ctx)
    ap = ctx["p"]["micro_percy"]
    b, s = ctx["barra"], ctx["saco"]
    mk = ctx["info"]["marcas"]
    bz = mk["bancada_z"]
    # a alavanca segue a mão entre a pega e a soltura (a bola não escorrega da palma); antes desligada, depois ligada
    alav = ctx["alavanca"]
    if q < 8:
        ang = ALAV_OFF
    elif q >= Q_LIGA:
        ang = ALAV_ON
    else:
        c, _ = PQ.palma_mundo(ap.arm, "E")
        d = c - mk["alavanca"]
        ang = math.degrees(math.atan2(-d.y, d.z))
        ang = min(max(ang, ALAV_ON), ALAV_OFF)
    alav["pivo"].rotation_euler = (math.radians(ang), 0, 0)
    # válvula e janelinhas: apagadas até a alavanca subir, depois acesas com um tremor leve
    luz = 0.12 if q < Q_LIGA else min(1.0, 0.12 + (q - Q_LIGA) / 4) * (0.92 + 0.08 * math.sin(q * 1.7))
    for nd in ctx["info"]["tubo_mat"].node_tree.nodes:
        if nd.type == "EMISSION":
            nd.inputs["Strength"].default_value = luz
    # ondas: do prato, defasadas; a câmera do quadro decide o plano dos arcos
    cams = ctx.get("cams")
    cam_pos = Vector(cams[q]["pos"]) if cams and cams[q] else Vector((0.4, 2.5, 1.4))
    # no T2 a frente de onda vai até o bolso dele (o doce derrete); no resto, até o lugar do saco; no T5 não (o prato
    # fica fora do quadro e os arcos sobravam na frente do riso)
    if 56 <= q < 112:
        alvo_o = cc["pin_bolso"]
    else:
        alvo_o = cc["saco_no_tampo"] + Vector((0, 0, 0.09))
    eixo_o = (alvo_o - mk["boca_onda"])
    OT.ondas_em(ctx["ondas"], q, Q_LIGA + 2, mk["boca_onda"], eixo_o.normalized(), cam_pos, periodo=18,
                alcance=max(eixo_o.length - 0.06, 0.15), r0=0.05, r1=0.13, ligado=q < 206)
    # o doce: no bolso com o papel vermelho para cima (à mostra desde o começo); da pinça até o tampo; no tampo depois
    _mostrar(ap.arm, not (160 <= q < 206))          # no inserto ele fica fora (o braço entrava pela borda; v8)
    rumo = ap.arm.matrix_world.to_euler().z
    mole = min(1.0, max(0.0, (q - 30) / 50.0))
    if q < ctx["q_belisca"]:
        # de cabeça para baixo (o doce dentro do bolso, o papel para fora), onde a pinça vai pegar no q_belisca
        m = (Matrix.Translation(cc["pin_bolso"]) @ Matrix.Rotation(rumo - math.pi, 4, "Z") @
             Matrix.Rotation(math.pi, 4, "X"))
        b["pai"].matrix_world = m @ Matrix.Translation((0, 0, 0.02)) @ Matrix.Diagonal((1.4, 1.4, 1.4, 1.0))
        OT.barra_mole(b, 0.0, q)
        for sg in b["segs"]:
            sg["seg"].hide_render = True                  # o doce está dentro do bolso
        for pg in b["pingos"]:
            pg.hide_render = True
    elif q < ctx["q_solta_barra"]:
        pin = _pinca_mundo(ap.arm, "E")
        # pendurada pela pinça: o papel na mão, o doce caindo mole para baixo, a face larga para a câmera do T2
        m = Matrix.Translation(pin) @ Matrix.Rotation(rumo - math.pi, 4, "Z") @ Matrix.Rotation(math.pi, 4, "X")
        b["pai"].matrix_world = m @ Matrix.Translation((0, 0, 0.02)) @ Matrix.Diagonal((1.4, 1.4, 1.4, 1.0))
        for sg in b["segs"]:
            sg["seg"].hide_render = False
        OT.barra_mole(b, mole, q)
    else:
        # deitada no tampo onde a mão soltou (o papel e o doce mole espalhado), sem pingos novos
        m = (Matrix.Translation(cc["barra_no_tampo"]) @ Matrix.Rotation(cc["rumo"] - math.pi * 0.85, 4, "Z") @
             Matrix.Rotation(math.pi / 2, 4, "X")) @ Matrix.Diagonal((1.4, 1.4, 1.4, 1.0))
        u = _liso((q - ctx["q_solta_barra"]) / 5.0)          # (v8b) deita em 5 quadros, de pendurado a deitado
        b["pai"].matrix_world = cc["barra_pendurada"].lerp(m, u)
        for sg in b["segs"]:
            sg["seg"].hide_render = False
        OT.barra_mole(b, 1.0, 0)
        for pg in b["pingos"]:
            pg.hide_render = True
    # o saco: espera no tampo à direita, vai na pinça, fica onde a mão deixou; estufa, abre e estoura
    if q < ctx["q_pega_saco"]:
        s["pai"].matrix_world = Matrix.Translation(ctx["saco0"])
    elif q < ctx["q_pousa"]:
        c = _pinca_mundo(ap.arm, "D")
        pos = c + Vector((0, 0, -SACO_ALCA)) + cc["desloc"]
        pos.z = max(pos.z, bz)
        s["pai"].matrix_world = Matrix.Translation(pos)
    else:
        pos = cc["saco_no_tampo"].copy()
        if q >= ctx["q_estufa"]:
            k = q - ctx["q_estufa"]
            tre = min(1.0, k / 10.0)
            pos += Vector((0.004 * tre * math.sin(k * 2.7), 0.003 * tre * math.cos(k * 3.1), 0.0))
        s["pai"].matrix_world = Matrix.Translation(pos)
    est = min(1.0, max(0.0, (q - ctx["q_estufa"]) / 10.0))
    abre = min(1.0, max(0.0, (q - ctx["q_abre"]) / 4.0))
    OT.saco_estufa(s, est, abre)
    boca = cc["saco_no_tampo"] + Vector((0, 0, s["altura"] + 0.01))
    OT.pipoca_em(ctx["pipocas"], q, ctx["q_estoura"], 50, boca, bz, tampo=mk["bancada_x"] + mk["bancada_y"])


def PX_MI(ctx):
    return ctx["PX"]


def micro_medir(ctx, at):
    ap = ctx["p"]["micro_percy"]
    PX, rumo = ctx["PX"], ctx["rumo_p"]
    s = ctx["saco"]
    _ir(ctx, at, 0)
    dg = bpy.context.evaluated_depsgraph_get()
    for lx, lz in ((0.10, 1.30), (0.13, 1.06), (0.13, 1.10)):
        o = local_para_mundo(PX, rumo, (lx, -0.6, lz))
        d = local_para_mundo(PX, rumo, (lx, 0.0, lz)) - o
        ok, pos, nor, idx, ob, mat = bpy.context.scene.ray_cast(dg, o, d.normalized())
        if ok:
            print(f"[medir] micro: corpo em x {lx} z {lz}: frente a y local {local_de(PX, rumo, pos)[1]} ({ob.name})")
    for q in (0, 8, 16, Q_LIGA, 34):
        _ir(ctx, at, q)
        c, n = PQ.palma_mundo(ap.arm, "E")
        bola = _bola_alavanca(ctx, math.degrees(ctx["alavanca"]["pivo"].rotation_euler.x))
        print(f"[medir] micro q{q}: palma E -> bola da alavanca {(c - bola).length * 100:.1f} cm "
              f"(palma {[round(v, 3) for v in c]}, bola {[round(v, 3) for v in bola]})")
    for q in (72, 80, 94, 104, 118, 123):
        _ir(ctx, at, q)
        pin = _pinca_mundo(ap.arm, "E")
        print(f"[medir] micro q{q}: pinça E local {local_de(PX, rumo, pin)}")
    cc = _cache_micro(ctx)
    dl = cc["desloc"]
    print(f"[medir] micro: erro da pega do saco (pinça x boca) {dl.length * 100:.1f} cm; somar ao SACO_AJUSTE (local) "
          f"{local_de((0, 0), ctx['rumo_p'], (dl.x, dl.y, dl.z))}")
    for q in (132, 137, 144, 150, 155, 163):
        _ir(ctx, at, q)
        c = _pinca_mundo(ap.arm, "D")
        base = s["pai"].matrix_world.translation
        np_, pr = _pele_dentro(ap.malha, s["corpo"])
        print(f"[medir] micro q{q}: pinça D z {c.z:.3f}, base do saco z {base.z:.3f}; pinça -> boca do saco "
              f"{(c - base - Vector((0, 0, SACO_ALCA))).length * 100:.1f} cm; pele dentro do saco {np_} ({pr:.1f} cm)")
    print(f"[medir] micro: erro do pouso {cc['erro_pouso'] * 100:+.1f} cm; saco no tampo "
          f"{[round(v, 3) for v in cc['saco_no_tampo']]}, marca {[round(v, 3) for v in ctx['info']['marcas']['milho']]}")
    perto = 0
    for q in range(176, 240, 4):
        _ir(ctx, at, q)
        cab = ap.ator.ponto("Head", 0.0)
        for d in ctx["pipocas"]:
            o = d["pai"]
            if o.hide_render:
                continue
            p = o.matrix_world.translation
            if abs(p.x - PX[0]) < 0.25 and abs(p.y - PX[1]) < 0.22 and p.z < cab.z + 0.15:
                perto += 1
    print(f"[medir] micro: pipocas dentro do corpo do Percy (caixa 50 x 44 cm): {perto}")


# ===================================================================== o que fica nítido (ou borra) em cada plano
def _filhos(o):
    return [o] + list(o.children_recursive)


def picole_noite_heroi(ctx):
    return [x for x in _filhos(ctx["copo"]["pai"]) if "geada" not in x.name]


def picole_manha_heroi(ctx):
    return _filhos(ctx["picole"]["pai"]) + [x for x in _filhos(ctx["copo"]["pai"]) if "geada" not in x.name]


def micro_heroi(ctx):
    return (_filhos(ctx["saco"]["pai"]) + _filhos(ctx["barra"]["pai"]) + _filhos(ctx["alavanca"]["pai"]) +
            [o for o in bpy.data.objects if o.name.startswith(("prato", "corneta2", "gabinete", "valvula"))])


def _apoio(*prefixos):
    return [o for o in bpy.data.objects if o.name.startswith(prefixos)]


def picole_noite_foco(q, ctx):
    if 54 <= q < 100:                         # a mãe sozinha (nítida); o resto borra atrás
        return _filhos(ctx["p"]["picole_mae"].arm)
    obs = _filhos(ctx["copo"]["pai"]) + _apoio("corrimao", "poste", "geada_trilho")   # inserto: copo e corrimão
    if q < Q_SOLTA_COPO + 4:                     # (v8b) a mão que pousa o copo em foco junto com ele (juiz)
        obs += _filhos(ctx["p"]["picole_frank"].arm)
    return obs


def picole_manha_foco(q, ctx):
    return (_filhos(ctx["p"]["picole_frank"].arm) + _filhos(ctx["picole"]["pai"]) + _filhos(ctx["copo"]["pai"]) +
            _apoio("corrimao", "poste", "balaustre"))


def micro_foco(q, ctx):
    obs = _filhos(ctx["saco"]["pai"]) + [x for d in ctx["pipocas"] for x in _filhos(d["pai"])]
    obs += _filhos(ctx["barra"]["pai"])          # (v8b) o doce no tampo inteiro nítido (costura no inserto, juiz)
    obs += _apoio("bancada_tampo", "prato", "corneta2")
    if q < 160:                                  # (v8b) planos médios: o Percy nítido, o fundo borra
        obs += _filhos(ctx["p"]["micro_percy"].arm) + _filhos(ctx["alavanca"]["pai"])
    if q >= 200:
        obs += _filhos(ctx["p"]["micro_percy"].arm)
    return obs



# ===================================================================== vidro (06/12): a abertura de "O vidro que não estilhaçou"
# Paris, 1903: Édouard examina um balão de vidro erguido contra a luz, ele escorrega da mão, racha no chão e não se
# despedaça; no plano seguinte (elipse: já o pegou do chão) ele segura o balão rachado na palma e olha a película por
# dentro; a ideia. Henri, o ajudante, ao lado. A queda é física (soltou no Q_VIDRO_SOLTA, bate no chão no Q_VIDRO_CHAO).
# Uma ação por plano; a máquina de radar do laboratório (de 1945) sai de cena.
# (2º teste, 06/12) 1º teste: o balão na altura da boca lia "bebendo" e a mão aberta da soltura tapava o rosto; o
# inserto mirava o ponto da soltura e não onde o balão para (ele ficava num canto, o sapato dominava); o plano "de
# baixo" não tinha o balão e deixava os dois cortados nas bordas; o close final tinha o rosto embaixo e o alto vazio.
Q_VIDRO_SOLTA, Q_VIDRO_CHAO, Q_VIDRO_PEGA = 122, 136, 226
ED_MARCA, HE_MARCA = (-0.36, 1.02), (0.52, 1.12)   # (a 0,60 m o braço esquerdo dele entrava 3-7 cm no Henri;
# com o braço solto aberto 10°, a mão esquerda caía na mão do Henri no T1 e lia "de mãos dadas": braço padrão, o Henri
# 10 cm mais longe e a câmera do T1 mais de frente — as duas mãos a 7° na tela, não 4,7°)
VIDRO_ESCONDE = ("alavanca", "aviso", "botao", "corneta", "gabinete", "gaveta", "grade", "janelinha", "mostrador",
                 "ponteiro", "prato", "valvula")
VI_ERGUE = [-0.30, -0.24, 1.70]       # T1: a palma direita erguida acima da cabeça (o balão contra a luz, fora do rosto)
# (leitura cega 06/12: na altura do olho, visto da câmera do T1 o olhar dele para o balão ia na direção da lente e lia
# "olha para a frente, não para o frasco"; acima da cabeça ele olha para cima)
VI_SEGURA = [-0.20, -0.36, 1.27]      # T4: a mão direita segura o gargalo na frente e à direita, abaixo do queixo; o
                                      # balão pendurado embaixo (3º teste: a palma "para cima" saiu virada para baixo,
                                      # o balão embaixo da mão e os dedos na frente do rosto)
VI_GARGALO = 0.083                    # do meio do balão até onde a mão pega o gargalo
VI_ROLA = 0.04                        # no chão o balão rola 4 cm para trás (em volta do gargalo), as rachaduras para a frente
# (o braço solto do Édouard: a base "parado" abaixa 40° a partir do repouso, mas o rig dele repousa mais aberto e o
# braço ficava a ~40° do corpo, com a mão na mão do Henri no T1; "braco.E" -68 deixa o braço caído ao lado do corpo)


def vidro_objetos(ctx):
    for o in bpy.data.objects:
        if o.name.startswith(VIDRO_ESCONDE):
            o.hide_render = True
            o.hide_viewport = True
    col = ctx["col"]
    f = OT.frasco(col, "frasco")
    _sem_colisao(f["pai"])
    ctx["frasco"] = f
    # vidraria de época na prateleira do fundo (sem as rachaduras)
    prat = bpy.data.objects.get("prateleira")
    if prat is not None:
        bb = [prat.matrix_world @ Vector(v) for v in prat.bound_box]
        zt = max(v.z for v in bb)
        cx = sum(v.x for v in bb) / 8.0
        cy = sum(v.y for v in bb) / 8.0
        for k, dx in enumerate((-0.55, -0.30, 0.25, 0.50)):
            g = OT.frasco(col, f"vidraria{k}", rachaduras=False)
            g["pai"].location = (cx + dx, cy, zt + g["raio"])
            g["pai"].scale = (0.8 + 0.15 * (k % 2),) * 3
            _sem_colisao(g["pai"])


def vidro_roteiro(cmv, ctx):
    # de frente para a sala (-Y), de costas para a bancada e a prateleira de vidraria: a câmera do lado da sala vê o
    # rosto, as mãos e o chão
    rumo = 0.0
    ed_p, he_p = ctx["p"]["vidro_edouard"], ctx["p"]["vidro_henri"]
    ae = cmv.ator(ed_p, ED_MARCA, rumo=rumo)
    ah = cmv.ator(he_p, HE_MARCA, rumo=rumo)
    r = ctx["frasco"]["raio"]
    registrar("t_ed_examina.D", juntas={"coluna1": [-3, 0, 0], "braco.E": [8, -68, 0], "antebraco.E": [20, 0, -75]},
              maos={"D": {"pega": "cilindro", "forca": 0.85}, "E": {"pega": "relaxada"}},
              alcance={"D": {"local": VI_ERGUE, "normal_local": [1, 0, 0.35], "peso_normal": 0.5}})
    registrar("t_ed_solta.D", juntas={"coluna1": [-3, 0, 0], "braco.E": [8, -68, 0], "antebraco.E": [20, 0, -75]},
              maos={"D": {"pega": "aberta"}, "E": {"pega": "relaxada"}},
              alcance={"D": {"local": [VI_ERGUE[0] - 0.02, VI_ERGUE[1], VI_ERGUE[2] + 0.02], "normal_local": [1, 0, 0.35],
                             "peso_normal": 0.5}})
    registrar("t_ed_susto", juntas={"coluna1": [-4, 0, 0]},
              maos={"E": {"pega": "aberta"}, "D": {"pega": "aberta"}},
              alcance={"E": {"local": [0.22, -0.24, 1.28], "normal_local": [0.2, -1, 0.3], "peso_normal": 0.4},
                       "D": {"local": [-0.22, -0.24, 1.28], "normal_local": [-0.2, -1, 0.3], "peso_normal": 0.4}})
    registrar("t_ed_olha", juntas={"coluna1": [8, 0, 0], "coluna2": [4, 0, 0], "braco.E": [8, -68, 0], "antebraco.E": [20, 0, -75], "braco.D": [8, -68, 0], "antebraco.D": [20, 0, -75]},
              maos={"E": {"pega": "relaxada"}, "D": {"pega": "relaxada"}})
    # T4: segura o balão rachado pelo gargalo, pendurado, na frente do peito; T5: a mão desceu (fora do close)
    registrar("t_ed_mostra.D", juntas={"coluna1": [4, 0, 0], "braco.E": [8, -68, 0], "antebraco.E": [20, 0, -75]},
              maos={"D": {"pega": "cilindro", "forca": 1.0}, "E": {"pega": "relaxada"}},
              alcance={"D": {"local": VI_SEGURA, "normal_local": [1, 0, 0], "peso_normal": 0.5}})
    registrar("t_ed_ideia", juntas={"coluna1": [-3, 0, 0], "braco.E": [8, -68, 0], "antebraco.E": [20, 0, -75]},
              maos={"D": {"pega": "cilindro", "forca": 1.0}, "E": {"pega": "relaxada"}},
              alcance={"D": {"local": [VI_SEGURA[0] - 0.02, VI_SEGURA[1] + 0.10, 1.02], "normal_local": [1, 0, 0],
                             "peso_normal": 0.5}})
    registrar("t_he_parado", juntas={"coluna1": [6, 0, 0]}, maos={"E": {"pega": "relaxada"}, "D": {"pega": "relaxada"}})
    registrar("t_he_olha", juntas={"coluna1": [10, 0, 0], "coluna2": [4, 0, 0]},
              maos={"E": {"pega": "relaxada"}, "D": {"pega": "relaxada"}})
    # ---- Édouard
    ae.chave(0, "t_ed_examina.D")
    ae.chave(Q_VIDRO_SOLTA, "t_ed_solta.D", dur=3, antecipa=False, mola=False, atraso=False)
    ae.chave(Q_VIDRO_SOLTA + 9, "t_ed_susto", dur=7, antecipa=False)
    ae.chave(170, "t_ed_olha", dur=18)
    # elipse no corte T3 -> T4 (o T3 só mostra o chão e o sapato): já pegou o balão e o segura na palma
    ae.chave(Q_VIDRO_PEGA, "t_ed_mostra.D", dur=1, antecipa=False, mola=False, atraso=False)
    ae.chave(Q_VIDRO_PEGA + 1, "t_ed_mostra.D", dur=1, antecipa=False, mola=False, atraso=False)
    # no corte T4 -> T5 a mão já desceu (o close não mostra; o gargalo na borda de baixo lia como um tubo solto)
    ae.chave(TOM[5][0], "t_ed_ideia", dur=1, antecipa=False, mola=False, atraso=False)
    ae.chave(TOM[5][0] + 1, "t_ed_ideia", dur=1, antecipa=False, mola=False, atraso=False)
    erguido = local_para_mundo(ED_MARCA, rumo, (VI_ERGUE[0] + 0.05, VI_ERGUE[1], VI_ERGUE[2] + 0.02))
    na_palma = local_para_mundo(ED_MARCA, rumo, (VI_SEGURA[0] + 0.024, VI_SEGURA[1], VI_SEGURA[2] - VI_GARGALO))
    # na queda ele olha o chão à frente, não o pé (com a cabeça a 60° o cabelo cobria o rosto no fim do T2)
    chao_frente = local_para_mundo(ED_MARCA, rumo, (-0.20, -1.90, 0.45))
    chao = local_para_mundo(ED_MARCA, rumo, (VI_ERGUE[0] + 0.07, VI_ERGUE[1] - 0.02 + VI_ROLA, r))
    ae.olhar(-10, erguido, cruza=8)
    ae.olhar(Q_VIDRO_SOLTA + 2, chao_frente, cruza=10)
    ae.olhar(Q_VIDRO_PEGA - 4, na_palma, cruza=2)
    ae.olhar(TOM[5][0], local_para_mundo(ED_MARCA, rumo, (0.90, -0.80, 2.00)), cruza=12)   # a ideia: para cima, de lado
    expressao(ae, 0, ate=Q_VIDRO_SOLTA, sobrancelha=0, boca=0)
    expressao(ae, Q_VIDRO_SOLTA + 1, ate=150, sobrancelha="surpresa", boca="o")
    expressao(ae, 151, ate=303, sobrancelha="surpresa", boca=0)
    # (leitura cega: sobrancelha de surpresa com o sorriso de dentes olhando para o alto lia "sem graça"; a ideia é a
    # sobrancelha que sobe na decisão e o sorriso fechado)
    expressao(ae, 304, ate=N, sobrancelha="contente_alta", boca="sorriso_fechado")
    # ---- Henri: olha o balão na mão do Édouard, vira com o barulho e olha o balão no chão, depois o da palma
    ah.chave(0, "t_he_parado")
    ah.chave(176, "t_he_olha", dur=18)
    ah.olhar(-10, erguido, cruza=8)
    ah.olhar(Q_VIDRO_CHAO + 3, chao, cruza=8)
    ah.olhar(Q_VIDRO_PEGA - 4, na_palma, cruza=2)
    expressao(ah, 0, ate=Q_VIDRO_CHAO + 2, sobrancelha=0, boca=0)
    expressao(ah, Q_VIDRO_CHAO + 3, ate=N, sobrancelha="surpresa", boca="o")
    ctx["vidro_chao"] = chao
    return {"vidro_edouard": ae, "vidro_henri": ah}


CAM_VI = {
    # T1 da sala, à frente e à direita dele: os dois (o Édouard na frente, o Henri ao lado, um pouco atrás), o balão
    # erguido à esquerda do quadro, a bancada e a vidraria atrás
    1: {"pos": [(-0.85, -0.68, 1.50), (-0.80, -0.64, 1.50)], "olha": [(-0.04, 1.08, 1.40), (-0.04, 1.08, 1.41)],
        "lente": (26.0, 27.0)},
    # T2 médio do Édouard, de frente, um pouco abaixo dos olhos, da cintura para cima: a mão abre ao lado da cabeça e
    # o balão cai pelo quadro inteiro até sair por baixo (o corte para o T3 é na ação: ele entra por cima e bate)
    2: {"pos": [(-0.62, 0.02, 1.22), (-0.61, 0.05, 1.22)], "olha": [(-0.49, 1.00, 1.45), (-0.49, 1.00, 1.45)],
        "lente": (25.0, 25.5)},
    # T3 (rente ao chão) e T4 (a palma) saem do balão (vidro_camera); T5 o rosto do Édouard (a ideia), os olhos a um
    # terço do alto
    5: {"pos": [(-0.30, 0.40, 1.50), (-0.30, 0.45, 1.50)], "olha": [(-0.36, 1.02, 1.43), (-0.36, 1.02, 1.43)],
        "lente": (36.0, 38.0)},
}


def _vidro_repouso(ctx):
    """Onde o centro do balão para no chão (deitado, depois de quicar e rolar): vidro_por_quadro e as câmeras."""
    p0 = _vidro_soltura(ctx)
    r = ctx["frasco"]["raio"]
    return Vector((p0.x + 0.02, p0.y - 0.04 + VI_ROLA, r))


def vidro_camera(cmv, quadros, at, ctx):
    pl = CP.Plano(cmv, quadros, limites=ctx["info"]["limites"])
    cams = [None] * N
    ctx["cmv"], ctx["quadros"] = cmv, quadros
    R = _vidro_repouso(ctx)
    print(f"[camera] vidro: o balão para em ({R.x:.2f}, {R.y:.2f})")
    CAM = dict(CAM_VI)
    # T3 inserto rente ao chão, da frente e da direita, mirando o balão parado (o gargalo vai para +X: a mira anda
    # 3,5 cm para o lado dele); entra devagar (32 -> 38 mm)
    # (3º teste) rente ao chão (3,5 cm acima do meio do balão): atrás dele fica o chão do fundo e a parede, azuis
    # (de cima, o balão âmbar sumia na mancha pêssego de luz do piso)
    alvo3 = R + Vector((0.02, 0.0, 0.025))
    CAM[3] = {"pos": [tuple(R + Vector((0.15, -0.33, 0.035))), tuple(R + Vector((0.13, -0.29, 0.035)))],
              "olha": [tuple(alvo3)] * 2, "lente": (30.0, 36.0)}
    # T4 o balão rachado na mão: da frente e da direita dele, um pouco abaixo do queixo; o balão embaixo, à esquerda,
    # o rosto em cima olhando para ele (a mão fica abaixo do queixo, fora do rosto)
    F = local_para_mundo(ED_MARCA, 0.0, (VI_SEGURA[0] + 0.024, VI_SEGURA[1], VI_SEGURA[2] - VI_GARGALO))
    olho = Vector((ED_MARCA[0], ED_MARCA[1] - 0.07, 1.53))
    c4 = F + Vector((-0.28, -0.46, 0.10))
    alvo4 = F.lerp(olho, 0.42)
    frente = (alvo4 - c4).normalized()
    CAM[4] = {"pos": [tuple(c4), tuple(c4 + frente * 0.05)], "olha": [tuple(alvo4)] * 2, "lente": (28.0, 31.0)}
    tam = {1: "medio", 2: "medio", 3: "close", 4: "close", 5: "close"}
    quem = {1: ["vidro_edouard", "vidro_henri"], 2: ["vidro_edouard"], 3: [], 4: ["vidro_edouard"],
            5: ["vidro_edouard"]}
    for plano, (a, b, nome) in sorted(TOM.items(), key=lambda kv: kv[1][0]):
        c = CAM[plano]
        if quem[plano]:
            tipo = "dois" if len(quem[plano]) == 2 else "unico"
            pl.tomada(a, b, tipo, [at[n] for n in quem[plano]], tamanho=tam[plano], lente=c["lente"][0], nome=nome)
        CV.trilha(cams, a, b, c["pos"], c["olha"], lente=c["lente"][0], lente_fim=c["lente"][1], nome=nome)
    CV.balanco(cams, 0, N, graus=0.3, cm=1.0, semente=11)
    ctx["cams"] = cams
    return pl, cams


def _vidro_soltura(ctx):
    """Onde o balão está (centro) no quadro da soltura: o ponto de partida da queda."""
    if "vidro_solta" in ctx:
        return ctx["vidro_solta"]
    cmv, quadros = ctx["cmv"], ctx["quadros"]
    ed = ctx["p"]["vidro_edouard"]
    q_atual = bpy.context.scene.frame_current
    cmv.aplicar(quadros, Q_VIDRO_SOLTA)
    bpy.context.view_layer.update()
    c, n = PQ.palma_mundo(ed.arm, "D")
    r = ctx["frasco"]["raio"]
    ctx["vidro_solta"] = c + n.normalized() * (r + 0.012)
    cmv.aplicar(quadros, q_atual)
    bpy.context.view_layer.update()
    return ctx["vidro_solta"]


def vidro_por_quadro(q, ctx, at):
    f = ctx["frasco"]
    pai, r = f["pai"], f["raio"]
    ed = ctx["p"]["vidro_edouard"]
    if q < Q_VIDRO_SOLTA:                        # na mão erguida: o corpo encostado na palma, em pé
        c, n = PQ.palma_mundo(ed.arm, "D")
        p = c + n.normalized() * (r + 0.012)
        giro = Matrix.Identity(4)
    elif q >= Q_VIDRO_PEGA:                      # (elipse) pendurado pelo gargalo na mão, as rachaduras para a câmera
        c, n = PQ.palma_mundo(ed.arm, "D")
        nh = Vector((n.x, n.y, 0.0))
        nh = nh.normalized() if nh.length > 1e-6 else Vector((1, 0, 0))
        p = c + nh * 0.024 - Vector((0, 0, VI_GARGALO))
        cams = ctx.get("cams")
        cam = cams[q] if cams and q < len(cams) and cams[q] else None
        alvo = Vector(cam["pos"]) if cam else p + Vector((0, -1, 0))
        v = alvo - p
        giro = Matrix.Rotation(math.atan2(v.y, v.x), 4, "Z")      # +X local (o meio da estrela) para a câmera
    else:
        p0 = _vidro_soltura(ctx)
        z_chao = r
        dur = Q_VIDRO_CHAO - Q_VIDRO_SOLTA
        if q < Q_VIDRO_CHAO:                     # a queda: z cai com t², gira até deitar, anda 4 cm para a frente
            t = (q - Q_VIDRO_SOLTA) / dur
            p = Vector((p0.x + 0.02 * t, p0.y - 0.04 * t, p0.z - (p0.z - z_chao) * t * t))
            giro = Matrix.Rotation(math.radians(78) * t * t, 4, "Y")
        else:                                    # no chão: quica, rola 4 cm em volta do gargalo e para deitado
            d = q - Q_VIDRO_CHAO
            pulo = {1: 0.012, 2: 0.016, 3: 0.009, 5: 0.003}.get(d, 0.0)
            u = min(1.0, d / 14.0)
            rola = VI_ROLA * (1.0 - (1.0 - u) ** 2)
            p = Vector((p0.x + 0.02, p0.y - 0.04 + rola, z_chao + pulo))
            ang = math.radians(78 + (6 if d in (1, 2, 3) else 0))
            giro = Matrix.Rotation(-rola / r, 4, "X") @ Matrix.Rotation(ang, 4, "Y")
    pai.matrix_world = Matrix.Translation(p) @ giro
    for o, m in f.get("brilhos", []):            # o reflexo fica virado para o mundo (só anda com o balão)
        o.matrix_world = Matrix.Translation(p) @ m
    for o in f["rachaduras"]:
        o.hide_render = q < Q_VIDRO_CHAO


def vidro_medir(ctx, at):
    p0 = _vidro_soltura(ctx)
    print(f"[medir] vidro: soltura a {p0.z:.2f} m do chão, queda de {Q_VIDRO_CHAO - Q_VIDRO_SOLTA} quadros "
          f"({(Q_VIDRO_CHAO - Q_VIDRO_SOLTA) / 24.0:.2f} s; física pede {math.sqrt(2 * max(p0.z - 0.045, 0.01) / 9.8):.2f} s)")


def vidro_heroi(ctx):
    return _filhos(ctx["frasco"]["pai"])


def vidro_foco(q, ctx):
    obs = _filhos(ctx["frasco"]["pai"])
    t2, t3 = TOM[2][0], TOM[3][0]
    if q < t3 or q >= Q_VIDRO_PEGA:
        obs += _filhos(ctx["p"]["vidro_edouard"].arm)
    if q < t2:
        obs += _filhos(ctx["p"]["vidro_henri"].arm)
    return obs

# ===================================================================== montagem da cena
ESPEC = {
    "picole_noite": {"elenco": ["picole_frank", "picole_mae"], "objetos": picole_noite_objetos,
                     "roteiro": picole_noite_roteiro, "camera": picole_noite_camera,
                     "por_quadro": picole_noite_por_quadro, "sombra": "#dfe2f2", "foco": picole_noite_foco, "heroi": picole_noite_heroi},
    "picole_manha": {"elenco": ["picole_frank"], "objetos": picole_manha_objetos, "roteiro": picole_manha_roteiro,
                     "camera": picole_manha_camera, "por_quadro": picole_manha_por_quadro, "foco": picole_manha_foco, "heroi": picole_manha_heroi},
    "micro": {"elenco": ["micro_percy"], "objetos": micro_objetos, "roteiro": micro_roteiro,
              "camera": micro_camera, "por_quadro": micro_por_quadro, "foco": micro_foco, "heroi": micro_heroi},
    "vidro": {"elenco": ["vidro_edouard", "vidro_henri"], "objetos": vidro_objetos, "roteiro": vidro_roteiro,
              "camera": vidro_camera, "por_quadro": vidro_por_quadro, "foco": vidro_foco, "heroi": vidro_heroi},
}
E = ESPEC[GRUPO]


def texto_roteiro():
    linhas = [f'Teste "{GRUPO}" da biblioteca do estilo ({N} quadros a 24 q/s; desenho_em_codigo/testes/).']
    for nome, a, b, plano in G["tomadas"]:
        leg = [t for (x, y, t) in G.get("legendas", []) if a <= x < b]
        linhas.append(f"{nome} (quadros {a}-{b})" + (f' — legenda: "{" / ".join(leg)}"' if leg else ""))
    linhas.append("Regras: nada de pé escorregando, braço atravessando corpo ou cenário, mergulho de braço, cabeça "
                  "cortada, câmera pulando ou atravessando objeto, rosto congelado; objeto na mão segue a palma; "
                  "a legenda (amarela, no terço de baixo, 74-84% da altura) não cobre rosto nem a ação.")
    return "\n".join(linhas)


def montar(cena):
    nome_cen, kw = G["cenario"]
    col, pers, cam, info = getattr(CT, nome_cen)(cena, PCT, **kw)
    ctx = {"cena": cena, "col": col, "pers": pers, "cam": cam, "info": info, "p": {}}
    for nome in E["elenco"]:
        kw_p = {"sombra": E["sombra"]} if E.get("sombra") else {}
        ctx["p"][nome] = PG.Personagem(cena, pers, nome, **kw_p)
    # a espessura da tinta segue a porcentagem do render (plano_policial.PCT ficava em 50: todo render a 100% saía com
    # o traço pela metade, 3 px de contorno em vez de 6; achado do juiz-estilo-desenho em 04/12, regra 142)
    CB.P.PCT = PCT
    CB.P.ESP_CENARIO = 3.0                   # mais traço no cenário, como a referência (juiz 04/12)
    CB.P.MIN_COMPRIMENTO = 8.0               # sem pintas de traço piscando no rosto (regra 177)
    CB.tinta(cena, pers, col)
    if "objetos" in E:
        E["objetos"](ctx)
    if "heroi" in E:
        _tinta_heroi(cena, E["heroi"](ctx))
    return ctx


def _tinta_heroi(cena, objs):
    """O objeto principal do plano leva o contorno do personagem (6 px; o aro do relógio do 030.5s tem 6 px e o copo
    e o saco saíam com os 3 px do cenário; juiz v3)."""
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


def _gravar_pontos(ctx, cmv, quadros, at, E):
    """(regra 354) PONTOS="obj1,obj2,maos" e PONTOS_TRECHO="a,b[,passo]": grava em SAIDA/pontos.json, por quadro, os
    cantos (mundo) de cada objeto e das peças de malha dele e as pontas dos 5 dedos de cada personagem ("maos"), para
    conferir uma câmera pela projeção ANTES de renderizar (`estilo/ferramentas/conferir_camera.py`)."""
    nomes = [n.strip() for n in os.environ["PONTOS"].split(",") if n.strip()]
    tr = [int(v) for v in os.environ.get("PONTOS_TRECHO", f"0,{N}").split(",")]
    a, b, passo = tr[0], min(tr[1], N), (tr[2] if len(tr) > 2 else 1)
    pq = (lambda q: E["por_quadro"](q, ctx, at)) if "por_quadro" in E else None

    def escondido(o):
        while o is not None:
            if o.hide_render:
                return True
            o = o.parent
        return False
    out = {}
    for q in range(a, b, passo):
        bpy.context.scene.frame_set(q)
        cmv.aplicar(quadros, q)
        bpy.context.view_layer.update()
        if pq:
            pq(q)
            bpy.context.view_layer.update()
        d = {}
        for nm in nomes:
            if nm == "maos":
                for a_ in cmv.atores:
                    arm = a_.p.ator.arm
                    for lado, L in (("E", "Left"), ("D", "Right")):
                        # as pontas dos 5 dedos, os nós do indicador e do mínimo e o pulso: a mão inteira (só as
                        # pontas davam 10% de folga com a mão a 4-7% da borda na imagem)
                        pts = [list(arm.matrix_world @ arm.pose.bones[L + dd].tail)
                               for dd in ("HandThumb3", "HandIndex3", "HandMiddle3", "HandRing3", "HandPinky3")
                               if L + dd in arm.pose.bones]
                        pts += [list(arm.matrix_world @ arm.pose.bones[L + dd].head)
                                for dd in ("HandIndex1", "HandPinky1", "Hand", "HandThumb1", "HandThumb2")
                                if L + dd in arm.pose.bones]                  # (regra 371: o polegar inteiro)
                        d[f"{a_.nome}:mao.{lado}"] = pts
                continue
            if nm == "cotovelos":                  # (14ª passada, regra 422) o cotovelo e a manga: a junta e 7 cm em volta
                for a_ in cmv.atores:
                    arm = a_.p.ator.arm
                    for lado, L in (("E", "Left"), ("D", "Right")):
                        if L + "ForeArm" not in arm.pose.bones:
                            continue
                        c_ = arm.matrix_world @ arm.pose.bones[L + "ForeArm"].head
                        d[f"{a_.nome}:cotovelo.{lado}"] = [list(c_ + Vector(v) * 0.07) for v in
                                                           ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
                continue
            if nm == "cabecas":                    # a caixa do rosto: o osso da cabeça e 9 cm para cada lado
                for a_ in cmv.atores:
                    arm = a_.p.ator.arm
                    if "Head" not in arm.pose.bones:
                        continue
                    # (regra 372) só a rotação e a posição do osso: com a escala do esqueleto (0,01 no Tripo) a
                    # caixa saía com 2,2 mm em vez de 22 cm
                    M0 = arm.matrix_world @ arm.pose.bones["Head"].matrix
                    M = Matrix.Translation(M0.translation) @ M0.to_quaternion().to_matrix().to_4x4()
                    d[f"{a_.nome}:cabeca"] = [list(M @ Vector(v)) for v in
                                              ((0, 0, 0), (0, 0.22, 0), (0.09, 0.10, 0), (-0.09, 0.10, 0),
                                               (0, 0.10, 0.09), (0, 0.10, -0.09))]
                continue
            o = bpy.data.objects.get(nm)
            if o is None:
                continue
            pts = []
            for p_ in [o] + list(o.children_recursive):
                if p_.type == "MESH" and not escondido(p_):
                    pts += [list(p_.matrix_world @ Vector(k)) for k in p_.bound_box]
            d[nm] = pts
        out[q] = d
    _salvar("pontos.json", out)
    print(f"[pontos] {len(out)} quadros em pontos.json: {', '.join(nomes)}")


def preparar():
    cena = K.limpar()
    ctx = montar(cena)
    os.makedirs(os.path.join(SAIDA, "revisao"), exist_ok=True)
    cmv = MV.Cena(N)
    at = E["roteiro"](cmv, ctx)
    quadros = cmv.preparar(conferir=False)
    pl, cams = E["camera"](cmv, quadros, at, ctx)
    quadros = cmv.refinar(quadros, cams)
    for a in pl.avisos:
        print("[camera]", a)
    _salvar("quadros.json", quadros)
    _salvar("camera.json", cams)
    _salvar("ctx.json", {k: ctx[k] for k in ("q_pega", "q_barra", "q_pousa", "q_estoura") if k in ctx})
    ctx["cmv"], ctx["quadros"] = cmv, quadros
    # (plugin) PONTOS="obj1,maos,cabecas,cotovelos" PONTOS_TRECHO="a,b": os pontos reais para medir sem renderizar
    # (ferramentas/conferir_camera.py, rosto_ang.py); sem PONTOS, apaga o pontos.json de uma preparação velha
    if os.environ.get("PONTOS"):
        _gravar_pontos(ctx, cmv, quadros, at, E)
    elif os.path.exists(os.path.join(SAIDA, "pontos.json")):
        os.remove(os.path.join(SAIDA, "pontos.json"))
        print("[pontos] pontos.json velho apagado (prepare com PONTOS=... para medir)")
    medir(ctx, at)
    if os.environ.get("SEM_REVISAO"):
        print(f"[testes] {GRUPO}: preparado sem a conferência (SEM_REVISAO)")
        return
    pq = (lambda q: E["por_quadro"](q, ctx, at)) if "por_quadro" in E else None
    RA.revisar(cmv, quadros, cams, pl, SAIDA, roteiro=texto_roteiro(), por_quadro=pq)


def render():
    cena = K.limpar()
    ctx = montar(cena)
    cmv = MV.Cena(N)
    at = E["roteiro"](cmv, ctx)
    quadros = json.load(open(os.path.join(SAIDA, "quadros.json")))
    for nome, fr in quadros.items():
        for f in fr:
            f["rosto"] = {k: (tuple(v) if k == "olhar" else v) for k, v in f.get("rosto", {}).items()}
    ctx["cmv"], ctx["quadros"] = cmv, quadros
    cams = json.load(open(os.environ.get("CAMERA_JSON", os.path.join(SAIDA, "camera.json"))))
    ctx["cams"] = cams                          # (v8) as ondas do radar viram o plano para a câmera do quadro
    if "," in FAIXA:
        lista = [int(x) for x in FAIXA.split(",")]
    else:
        a, b = (int(x) for x in FAIXA.split(":"))
        lista = list(range(a, min(b, N)))
    cam = ctx["cam"]
    mascara = MODO == "mascara"
    if mascara:
        # máscara do desfoque (régua E5): só o que fica nítido (ou o que borra na frente), em Workbench, fundo
        # transparente, sem traço; a montagem usa o alfa (testes_linha "desfoque")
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
        # máscara de luz para o filete (régua E3): branco onde o sol bate, preto na sombra; personagens e o que é
        # emissão/transparente (céu, janelas, lua, vidro) em "holdout" (alfa 0: o filete não contorna nada disso)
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
        pequenos = ("pipoca", "saco", "copo", "picole", "barra")    # filete só em superfície grande (regra 189)
        for o in cena.objects:
            if o.type in ("MESH", "CURVE", "FONT"):
                o.is_holdout = o in pers_objs or sem_luz_propria(o) or o.name.startswith(pequenos)
        os.makedirs(os.path.join(SAIDA, "luz"), exist_ok=True)
    visivel0 = {o.name: o.hide_render for o in cena.objects}
    for q in lista:
        if mascara:                          # cada quadro parte da visibilidade original (o foco muda de plano a plano)
            for o in cena.objects:
                o.hide_render = visivel0.get(o.name, o.hide_render)
        cena.frame_set(q)
        cmv.aplicar(quadros, q)
        if "por_quadro" in E:
            bpy.context.view_layer.update()
            E["por_quadro"](q, ctx, at)
        cc = cams[q]
        CB.por_camera(cam, Vector(cc["pos"]), Vector(cc["olha"]), cc["lente"])
        if mascara:
            # o que não é foco vira "holdout" (recorta o foco onde passa na frente, como a profundidade faria);
            # (v3 escondia: o foco aparecia inteiro mesmo atrás de outra coisa e o apoio borrava)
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
        print(f"[testes] {GRUPO} quadro {q}")


if MODO == "preparar":
    preparar()
else:
    render()                                 # "render", "mascara" ou "luz"

"""Conferência automática de uma animação da base (o "olho" que roda antes do subagente revisor-animacao).

Chamado no fim da preparação de um plano (dentro do Blender), com a cena do movimento.py, os quadros e a câmera:

    import revisar_animacao as RA
    RA.revisar(cena_mv, quadros, cams, plano, pasta, roteiro="o que cada tomada deveria mostrar")

Mede quadro a quadro e grava <pasta>/revisao/:
  revisao.json         medidas, a lista de problemas (quadro, categoria, gravidade, onde, o que medir) e o resumo
  folha_<k>_<tomada>.png   folha de contato de cada tomada (1 a cada 3 quadros, pela câmera do plano), com os
                       quadros problemáticos de borda vermelha e o número do quadro
  quadro_<q>.png       os piores quadros maiores (para olhar de perto)
  roteiro.md           o que o plano pretende (para o revisor comparar com o que aparece)

Categorias: pe_escorrega, pulo_junta, pulo_raiz, atravessa, atravessa_cenario, proprio, pele, limite, camera_dentro, camera_pulo,
cabeca_fora, regra_camera. Gravidade: alta (aparece e quebra a cena), media (aparece), baixa (detalhe).
"""
import json
import math
import os

import bpy
from mathutils import Vector

import camera_plano as CP
import medir_pele as MP
import movimento as MV
import pose_quadro as PQ

LIMIAR = {"pe_apoio_cm": 2.0, "pe_parado_cm": 0.5, "pulo_grau": 9.0, "raiz_cm": 9.0, "rumo_grau": 8.0,
          "atravessa_cm": 1.5, "pele_cm2": 60.0, "camera_cm": 25.0, "camera_pulo_cm": 15.0, "mira_grau": 6.0,
          "camera_tranco_cm": 1.5, "camera_tranco_grau": 0.6, "cabeca_grau": 35.0}


def _problema(lista, q, cat, grav, onde, medida, sugestao=""):
    lista.append({"q": int(q), "categoria": cat, "gravidade": grav, "onde": onde, "medida": medida,
                  "sugestao": sugestao})


def _no_quadro(p, cam):
    """Onde o ponto `p` cai no quadro 9:16 da câmera {pos, olha, lente} (0..1, 0,0 = alto à esquerda)."""
    pos, olha = Vector(cam["pos"]), Vector(cam["olha"])
    fr = (olha - pos).normalized()
    di = fr.cross(Vector((0, 0, 1)))
    di = di.normalized() if di.length > 1e-6 else Vector((1, 0, 0))
    ci = di.cross(fr)
    d = p - pos
    zc = d.dot(fr)
    if zc <= 1e-4:
        return -1.0, -1.0
    tv = 18.0 / cam.get("lente", 35.0)
    th = tv * 9 / 16
    return (1 + (d.dot(di) / zc) / th) / 2, (1 - (d.dot(ci) / zc) / tv) / 2


def _pecas_das_maos(cena_mv):
    """{ator: [(peca, lado)]}: a palma e as falanges da mão nova (`mao_nova`) de cada personagem."""
    out = {}
    for a in cena_mv.atores:
        arm = a.p.ator.arm
        for o in bpy.data.objects:
            if o.get("mao_nova") and o.type == "MESH":
                p = o
                while p is not None and p.type != "ARMATURE":
                    p = p.parent
                if p is arm:
                    lado = "E" if "_E" in o.name else "D"
                    out.setdefault(a.nome, []).append((o, lado))
    return out


def _objetos_perto(cena_mv):
    """Malhas que não são de personagem, cenário nem efeito, a menos de 1,5 m de alguém no quadro 0: os objetos que uma
    mão pode furar (carta, tampa, caixa, pilha, ferramenta)."""
    import mathutils
    centros = [a.p.ator.arm.matrix_world.translation.copy() for a in cena_mv.atores]
    out = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.get("mao_nova") or _escondido(o):
            continue
        cols = {c.name for c in o.users_collection}
        if any(n.startswith(("efeitos", "cenario", "paredes", "luz", "ceu", "chao")) for n in cols):
            continue
        p = o
        while p is not None and p.type != "ARMATURE":
            p = p.parent
        if p is not None:
            continue
        c = o.matrix_world @ mathutils.Vector([sum(v[i] for v in o.bound_box) / 8 for i in range(3)])
        if any((c - m).length < 1.5 for m in centros):
            out.append(o)
    return out


def _verts_mundo(o, dg):
    if o.modifiers:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        vs = [ev.matrix_world @ v.co for v in me.vertices]
        ev.to_mesh_clear()
        return vs
    return [o.matrix_world @ v.co for v in o.data.vertices]


def pele_contra_objetos(cena_mv, quadros, por_quadro, n, passo=2, limite=0.006):
    """(regra 286) Pele da mão contra objeto: em cada quadro (de `passo` em `passo`), quanto as peças da mão entram
    nos objetos perto (malha fechada: o vértice do lado de dentro; folha fina: a peça dos dois lados do plano).
    Devolve {(ator, lado, objeto): [(q, fundo_m)]} só com o que passa de `limite`."""
    from mathutils.bvhtree import BVHTree
    maos = _pecas_das_maos(cena_mv)
    objs = _objetos_perto(cena_mv)
    if not maos or not objs:
        return {}
    res = {}
    for q in range(0, n, passo):
        cena_mv.aplicar(quadros, q)
        if por_quadro:
            por_quadro(q)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        caixas = []
        for o in objs:
            if _escondido(o):
                continue
            cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
            lo = Vector([min(c[i] for c in cs) - 0.03 for i in range(3)])
            hi = Vector([max(c[i] for c in cs) + 0.03 for i in range(3)])
            dims = sorted(o.dimensions)
            caixas.append((o, lo, hi, dims[0] < 0.006))
        if not caixas:
            continue
        # os vértices das mãos neste quadro, por (ator, lado); depois um BVH por objeto só quando há mão perto
        vmao = {}
        for ator, pecas in maos.items():
            for peca, lado in pecas:
                vmao.setdefault((ator, lado), []).extend(_verts_mundo(peca, dg))
        for o, lo, hi, fina in caixas:
            grupos = {k: [v for v in vs if all(lo[i] <= v[i] <= hi[i] for i in range(3))] for k, vs in vmao.items()}
            grupos = {k: vs for k, vs in grupos.items() if vs}
            if not grupos:
                continue
            bvh = BVHTree.FromObject(o, dg)
            inv = o.matrix_world.inverted()
            for (ator, lado), perto in grupos.items():
                fundo = 0.0
                if fina:
                    pos, neg = 0.0, 0.0
                    for v in perto:
                        loc, nrm, _i, d = bvh.find_nearest(inv @ v, 0.02)
                        if loc is None:
                            continue
                        s_ = (inv @ v - loc).dot(nrm)
                        pos, neg = max(pos, s_), min(neg, s_)
                    if pos > 0.001 and neg < -0.001:          # (regra 333) folha fina: qualquer furo de 1 mm
                        fundo = min(pos, -neg)
                else:
                    for v in perto:
                        loc, nrm, _i, d = bvh.find_nearest(inv @ v, 0.03)
                        if loc is not None and (inv @ v - loc).dot(nrm) < 0:
                            fundo = max(fundo, d)
                if fundo > (0.001 if fina else limite):
                    chave = (ator, lado, _raiz(o).name)
                    lst = res.setdefault(chave, [])
                    if lst and lst[-1][0] == q:
                        lst[-1] = (q, max(lst[-1][1], fundo))
                    else:
                        lst.append((q, fundo))
    return res


def _escondido(o):
    while o is not None:
        if o.hide_render:
            return True
        o = o.parent
    return False


def _raiz(o):
    while o.parent is not None and o.parent.type != "ARMATURE":
        o = o.parent
    return o


def _objetos_que_andam(cena_mv, quadros, cams, por_quadro, n):
    """(regras 293 e 339) Os objetos que mudam de lugar ou giram ao longo do grupo (presos à mão, puxados, tampas), sem
    os dos personagens (filhos de esqueleto) e sem os efeitos: [(objeto, [malhas]), ...]. Amostra os quadros EM ORDEM
    (o `por_quadro` guarda estado: fora de ordem a puxada do r14 não rodava), mede o centro da caixa no mundo (pega o
    que só gira, como a tampa do r16) e agrupa cada malha pelo ancestral mais alto que também anda (o carimbo do s24
    era medido junto com a "patente", que nunca sai)."""
    if not (por_quadro and cams):
        return []
    try:
        amostras = list(range(0, n, 3)) + ([n - 1] if (n - 1) % 3 else [])
        pos = {}
        for qa in amostras:
            cena_mv.aplicar(quadros, qa)
            por_quadro(qa)
            bpy.context.view_layer.update()
            for o in bpy.data.objects:
                if o.type not in ("MESH", "EMPTY") or any(c.name.startswith("efeitos") for c in o.users_collection):
                    continue
                p = o
                while p is not None and p.type != "ARMATURE":
                    p = p.parent
                if p is not None:
                    continue
                if o.type == "MESH":
                    c = o.matrix_world @ Vector([sum(v[i] for v in o.bound_box) / 8 for i in range(3)])
                else:
                    c = o.matrix_world.translation.copy()
                pos.setdefault(o.name, []).append(c)
        anda = {nm for nm, ls in pos.items() if len(ls) == len(amostras) and max((v - ls[0]).length for v in ls) > 0.02}
        grupos = {}
        for nm in anda:
            o = bpy.data.objects[nm]
            if o.type != "MESH":
                continue
            topo = o
            while topo.parent is not None and topo.parent.name in anda:
                topo = topo.parent
            grupos.setdefault(topo.name, []).append(nm)
        cena_mv.aplicar(quadros, 0)
        if grupos:
            print(f"[revisao] saída de quadro medida em: {', '.join(list(grupos)[:12])}")
        return list(grupos.items())[:24]
    except Exception as e:
        print(f"[revisao] AVISO: medida de saída de quadro desligada ({e})")
        return []


def _saidas_de_quadro(nome, serie):
    """Da série (q, visível, fração dentro do quadro, tomada): objeto que cruza a borda em menos de 5 quadros, que
    some ou aparece de repente com boa parte dentro do quadro (na mesma tomada)."""
    out = []
    ult_dentro = None                                     # último quadro com o objeto quase todo dentro
    for i, (q, vis, fr, tom) in enumerate(serie):
        if i and serie[i - 1][3] != tom:
            ult_dentro = None
        if vis and fr >= 0.75:
            ult_dentro = q
        if i:
            q0, vis0, fr0, tom0 = serie[i - 1]
            if tom0 == tom and vis0 and not vis and fr0 >= 0.25:
                out.append((q, "some_no_quadro", "alta", nome, f"some com {fr0 * 100:.0f}% dentro do quadro",
                            "sair do quadro antes de esconder / largar o objeto onde fica"))
            if tom0 == tom and vis and not vis0 and fr >= 0.25:
                out.append((q, "aparece_no_quadro", "media", nome, f"aparece com {fr * 100:.0f}% dentro do quadro",
                            "entrar pela borda ou já estar no quadro desde o começo da tomada"))
        if vis and fr == 0 and ult_dentro is not None and q - ult_dentro < 5:
            out.append((q, "saida_rapida", "media", nome, f"atravessa a borda em {q - ult_dentro} quadros "
                        f"(q{ult_dentro}-{q})", "saída de 5 quadros ou mais, sem mola no trecho da borda"))
            ult_dentro = None
        elif fr == 0:
            ult_dentro = None
    return out


def cabeca_baixa(fr, limite=35.0):
    """Trechos de quadros com cabeça + pescoço (flexão) acima de `limite` graus: [[(q, ângulo), ...], ...]."""
    corridas, atual = [], []
    for q, f in enumerate(fr):
        j = f.get("juntas", {})
        ang = j.get("cabeca", [0, 0, 0])[0] + j.get("pescoco", [0, 0, 0])[0]
        if ang > limite:
            atual.append((q, ang))
        elif atual:
            corridas.append(atual)
            atual = []
    if atual:
        corridas.append(atual)
    return corridas


def assunto_coberto(cena_mv, quadros, cams, por_quadro, assuntos, n, passo=2):
    """(regra 345) O que o plano revela (a moeda na caixa, o selo, a carta) não fica atrás de um corpo. `assuntos`:
    [(de, ate, objeto, nome)]. De `passo` em `passo` quadros, raios da câmera a 9 pontos do objeto (o centro e os
    cantos da caixa dele encolhida a 60%) contra as malhas dos personagens (corpo, mão nova, óculos). Devolve
    [(q, nome, fração coberta, quem cobre)]. A conferência de pulo e de pele não vê um antebraço inteiro na frente da
    moeda (r16 T17: limpa com a moeda coberta o plano todo)."""
    from mathutils.bvhtree import BVHTree
    corpos = []
    for a in cena_mv.atores:
        arm = a.p.ator.arm
        for o in bpy.data.objects:
            if o.type != "MESH" or _escondido(o):
                continue
            p = o
            while p is not None and p.type != "ARMATURE":
                p = p.parent
            if p is arm:
                corpos.append((a.nome, o))
    out = []
    for de, ate, obj, nome in assuntos or []:
        for q in range(max(0, int(de)), min(n, int(ate)), passo):
            c = cams[q] if cams and q < len(cams) else None
            if not c:
                continue
            bpy.context.scene.frame_set(q)
            cena_mv.aplicar(quadros, q)
            bpy.context.view_layer.update()
            if por_quadro:
                por_quadro(q)
                bpy.context.view_layer.update()
            if _escondido(obj):
                continue
            dg = bpy.context.evaluated_depsgraph_get()
            cs = [obj.matrix_world @ Vector(k) for k in obj.bound_box]
            cen = sum(cs, Vector()) / 8
            pts = [cen] + [cen + (k - cen) * 0.6 for k in cs]
            pos = Vector(c["pos"])
            arvores = [(quem, o, BVHTree.FromObject(o, dg), o.matrix_world.inverted()) for quem, o in corpos]
            cobertos, quem_cobre = 0, set()
            for pt in pts:
                for quem, o, bvh, inv in arvores:
                    a_, b_ = inv @ pos, inv @ pt
                    d = b_ - a_
                    hit = bvh.ray_cast(a_, d.normalized(), d.length * 0.98)
                    if hit[0] is not None:
                        cobertos += 1
                        quem_cobre.add(quem)
                        break
            fr = cobertos / len(pts)
            if fr > 0.34:
                out.append((q, nome, fr, ", ".join(sorted(quem_cobre))))
    return out


def _bvh_cenario():
    """Um BVH só com os móveis e paredes do cenário (coleções "cenario" e "paredes_sem_traco"), sem chão, teto,
    rua e luz; devolve (bvh, nome do objeto de cada face)."""
    from mathutils.bvhtree import BVHTree
    pula = ("chao", "teto", "rua", "calcada", "luz", "ceu", "viga", "anteparo", "moeda", "casa_em_frente")
    verts, faces, donos = [], [], []
    dg = bpy.context.evaluated_depsgraph_get()
    for nome_col in ("cenario", "paredes_sem_traco"):
        colc = bpy.data.collections.get(nome_col)
        if colc is None:
            continue
        for o in colc.all_objects:
            if o.type != "MESH" or o.hide_render or o.name.startswith(pula) or o.get("sem_colisao"):
                continue                      # sem_colisao: objeto de cena que a mão pega ou empurra (rolo, calça)
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            mw = o.matrix_world
            base = len(verts)
            verts.extend(mw @ v.co for v in me.vertices)
            for pl in me.polygons:
                faces.append([base + i for i in pl.vertices])
                donos.append(o.name)
            ev.to_mesh_clear()
    if not faces:
        return None, []
    return BVHTree.FromPolygons(verts, faces), donos


def revisar(cena_mv, quadros, cams, plano, pasta, roteiro="", pele=True, folhas=True, cada=3, por_quadro=None,
            assuntos=None):
    out = os.path.join(pasta, "revisao")
    os.makedirs(out, exist_ok=True)
    n = cena_mv.n
    probs = []
    # ---- juntas e raiz: pulos entre quadros
    for a in cena_mv.atores:
        fr = quadros[a.nome]
        nomes = set()
        for f in fr:
            nomes |= set(f["juntas"])
        for nome in nomes:
            serie = [f["juntas"].get(nome, [0, 0, 0]) for f in fr]
            for q in range(1, n - 1):
                for e in range(3):
                    d1 = serie[q][e] - serie[q - 1][e]
                    d2 = serie[q + 1][e] - serie[q][e]
                    acel = d2 - d1
                    if abs(acel) > LIMIAR["pulo_grau"] and abs(d2) > 0.6 * MV.VEL_MAX.get(PQ.tipo_de(nome), 14):
                        _problema(probs, q, "pulo_junta", "media", f"{a.nome}:{nome}",
                                  f"{abs(acel):.0f}°/q² ({serie[q - 1][e]:.0f}→{serie[q][e]:.0f}→{serie[q + 1][e]:.0f})",
                                  "transição mais longa ou mola menor nessa junta")
                        break
        # caminhada aos trancos: a raiz quase para (menos de 30% da velocidade mediana daquele trecho) no meio de
        # uma caminhada. Cada trecho de passos conta sozinho; virar no lugar (passinhos, raiz quase parada, mediana
        # abaixo de 1 cm/q) não é caminhada
        andando = [q for q in range(1, n) if fr[q].get("passo") and fr[q - 1].get("passo")]
        trechos, atual = [], []
        for q in andando:
            if atual and q != atual[-1] + 1:
                trechos.append(atual)
                atual = []
            atual.append(q)
        if atual:
            trechos.append(atual)
        for tr in trechos:
            if len(tr) <= 12:
                continue
            vel = {q: (Vector(fr[q]["raiz"][:2] + [0]) - Vector(fr[q - 1]["raiz"][:2] + [0])).length for q in tr}
            med = sorted(vel.values())[len(vel) // 2]
            if med < 0.01:
                continue
            for q in tr[4:-6]:
                if vel[q] < 0.3 * med:
                    _problema(probs, q, "caminhada_tranco", "media", a.nome,
                              f"a raiz quase para ({vel[q] * 100:.1f} cm/q contra {med * 100:.1f} de mediana)",
                              "conferir a trava do pé na troca de apoio")
        saltos = {qs for qs, _ in getattr(a, "saltos", [])}   # elipse de tempo num corte: o pulo é de propósito
        for q in range(1, n):
            r0, r1 = Vector(fr[q - 1]["raiz"]), Vector(fr[q]["raiz"])
            dr = (r1 - r0)
            dr.z = 0
            if dr.length * 100 > LIMIAR["raiz_cm"] and q not in saltos:
                _problema(probs, q, "pulo_raiz", "alta", a.nome, f"raiz andou {dr.length * 100:.0f} cm num quadro",
                          "caminhada com mais passos / ritmo menor")
            from mathutils import Quaternion
            ang = math.degrees(Quaternion(fr[q - 1]["rumo"]).rotation_difference(Quaternion(fr[q]["rumo"])).angle)
            if ang > LIMIAR["rumo_grau"]:
                _problema(probs, q, "pulo_raiz", "media", a.nome, f"girou {ang:.0f}° num quadro", "giro mais longo")
            lim = PQ.fora_do_limite({"juntas": fr[q]["juntas"]})
            if lim:
                _problema(probs, q, "limite", "media", a.nome, "; ".join(lim[:2]), "trazer a junta para a faixa")
    # ---- pés, pele, colisão e câmera: quadro a quadro com o esqueleto posto
    bases = {a.nome: MP.Base(a.p.malha, a.p.ator.arm) for a in cena_mv.atores} if pele else {}
    pele0 = {}                                   # pele já esticada na pose do quadro 0 (base de cada corpo)
    if pele:
        cena_mv.aplicar(quadros, 0)
        for a in cena_mv.atores:
            pele0[a.nome] = bases[a.nome].medir()["rasgada_cm2"]
    # espaço de cada um (raio no chão): ~17% da altura (ombro a ombro com os braços soltos)
    alturas = {}
    if plano:
        P0 = plano.pontos()[0]
        alturas = {k: v["altura"] for k, v in P0.items()}
    raio = {a.nome: 0.17 * alturas.get(a.nome, 1.7) for a in cena_mv.atores}
    pes_ant = {}
    rosto_esc = {}
    medidas = []
    moveis, quadro_obj = _objetos_que_andam(cena_mv, quadros, cams, por_quadro, n), {}
    bvh_c, donos_c = _bvh_cenario()            # braço/mão/cabeça atravessando móvel ou parede (o batente da porta)
    import cena_base as CB
    for q in range(n):
        cena_mv.aplicar(quadros, q)
        mq = {"q": q}
        if bvh_c is not None and q % 2 == 0:
            for a in cena_mv.atores:
                arm = a.p.ator.arm
                pts = {}
                for L, lado in (("Left", "E"), ("Right", "D")):
                    if L + "Hand" not in arm.pose.bones:
                        continue
                    cot, pul = CB.osso_mundo(arm, L + "ForeArm"), CB.osso_mundo(arm, L + "Hand")
                    ponta = CB.osso_mundo(arm, L + "Hand", cauda=True)
                    ponta = pul + (ponta - pul).normalized() * 0.09
                    pts.update({f"cotovelo.{lado}": cot, f"antebraco.{lado}": (cot + pul) / 2, f"pulso.{lado}": pul,
                                f"dedos.{lado}": ponta})
                if "Head" in arm.pose.bones:
                    pts["cabeca"] = CB.osso_mundo(arm, "Head") + Vector((0, 0, 0.1))
                for parte, pt in pts.items():
                    loc, nrm, idx, dist = bvh_c.find_nearest(pt, 0.05)
                    if loc is not None and (pt - loc).dot(nrm) < 0 and dist > 0.01:
                        _problema(probs, q, "atravessa_cenario", "alta", f"{a.nome}:{parte}",
                                  f"{dist * 100:.0f} cm dentro de {donos_c[idx]}",
                                  "afastar o caminho/a marca do móvel ou mudar a pose do braço")
        # (regra 290) o rosto no quadro mas virado para baixo, longe da câmera: cabeça + pescoço acima de 25° e o rosto
        # a mais de 75° da direção da câmera (só os graus enganavam: com a câmera baixa, 50° ainda mostram o rosto)
        cq = cams[q] if cams and q < len(cams) else None
        if cq:
            for a in cena_mv.atores:
                arm = a.p.ator.arm
                j = quadros[a.nome][q].get("juntas", {})
                flex = j.get("cabeca", [0, 0, 0])[0] + j.get("pescoco", [0, 0, 0])[0]
                total = flex + j.get("coluna1", [0, 0, 0])[0] + j.get("coluna2", [0, 0, 0])[0]
                if flex <= 25 or "Head" not in arm.pose.bones:
                    continue
                pb = arm.pose.bones["Head"]
                frente_rep = pb.bone.matrix_local.to_3x3().inverted() @ Vector((0, -1, 0))
                frente = ((arm.matrix_world @ pb.matrix).to_3x3() @ frente_rep).normalized()
                cab = arm.matrix_world @ pb.head + frente * 0.08
                u, v = _no_quadro(cab, cq)
                if not (0.05 <= u <= 0.95 and 0.05 <= v <= 0.95):
                    continue
                ang = math.degrees(frente.angle((Vector(cq["pos"]) - cab).normalized()))
                # (v9e, regra 366) debruçado sobre a mesa (cabeça + pescoço + tronco acima de 50°), o rosto some já a
                # ~55° da câmera: o alto da cabeça e o cabelo tampam (s20 q190-q201, a 58°, passou com o limite de 75°)
                limite = 52 if total > 50 else 75
                if limite < ang < 125:                   # acima de 125° a câmera está atrás (por cima do ombro)
                    rosto_esc.setdefault(a.nome, []).append((q, ang, flex))
        for a in cena_mv.atores:
            f = quadros[a.nome][q]
            at = a.p.ator
            pes = {"E": at.ponto_do_pe("E"), "D": at.ponto_do_pe("D")}
            if a.nome in pes_ant and q not in {qs for qs, _ in getattr(a, "saltos", [])}:
                ap = (f.get("passo") or {}).get("apoio")
                # o pé que acabou de pousar (no quadro anterior era o do ar) ainda termina o passo: escorregar é o
                # pé de apoio andar entre dois quadros em que ele já era o apoio
                ap_ant = (quadros[a.nome][q - 1].get("passo") or {}).get("apoio") if q else None
                for lado, p in pes.items():
                    d = (p - pes_ant[a.nome][lado])
                    d.z = 0
                    cm = d.length * 100
                    if ap == lado and ap_ant == lado and cm > LIMIAR["pe_apoio_cm"]:
                        _problema(probs, q, "pe_escorrega", "alta", f"{a.nome}:pé {lado}",
                                  f"pé de apoio escorregou {cm:.1f} cm", "conferir a trava do pé")
                    elif ap is None and not f.get("passo") and cm > LIMIAR["pe_parado_cm"]:
                        ant_passo = quadros[a.nome][q - 1].get("passo") if q else None
                        if not ant_passo:
                            _problema(probs, q, "pe_escorrega", "alta", f"{a.nome}:pé {lado}",
                                      f"pé parado andou {cm:.1f} cm (sem passo)",
                                      "a pose mexe a perna sem passo: use andar_ate/virar, não pose de perna")
            pes_ant[a.nome] = pes
            if pele:
                m = bases[a.nome].medir()
                mq[f"pele_{a.nome}"] = round(m["rasgada_cm2"], 1)
                if m["rasgada_cm2"] - pele0.get(a.nome, 0) > LIMIAR["pele_cm2"]:
                    _problema(probs, q, "pele", "media", a.nome,
                              f"{m['rasgada_cm2']:.0f} cm² de pele esticada >2x perto de {tuple(round(x, 2) for x in m['pior'])}",
                              "pose mais suave nessa junta (braço acima da cabeça, agachar) ou outra pose")
        nomes_at = [a.nome for a in cena_mv.atores]
        for i in range(len(nomes_at)):
            for k2 in range(i + 1, len(nomes_at)):
                ra = Vector(quadros[nomes_at[i]][q]["raiz"])
                rb = Vector(quadros[nomes_at[k2]][q]["raiz"])
                d = (ra - rb)
                d.z = 0
                minimo = raio[nomes_at[i]] + raio[nomes_at[k2]] + 0.30
                if d.length < minimo and q % 6 == 0:
                    _problema(probs, q, "perto_demais", "media", f"{nomes_at[i]}/{nomes_at[k2]}",
                              f"{d.length * 100:.0f} cm entre eles (mínimo {minimo * 100:.0f} cm para gesto)",
                              "afastar as marcas no chão")
        c = cams[q] if cams and cams[q] else None
        if c:
            pos = Vector(c["pos"])
            P = plano.pontos()[q] if plano else None
            if P:
                for nome, s in P.items():
                    for (a0, b0) in s["ossos"][:3]:
                        d, _ = CP._dist_ponto_segmento(pos, a0, b0)
                        if d * 100 < LIMIAR["camera_cm"]:
                            _problema(probs, q, "camera_dentro", "alta", nome, f"câmera a {d * 100:.0f} cm do corpo",
                                      "afastar a câmera / outro ângulo")
                            break
            if q > 1 and cams[q - 2] and cams[q - 1] and cams[q - 2].get("tomada") == c.get("tomada") == cams[q - 1].get("tomada"):
                # tranco: a velocidade da câmera muda de repente (o revisor pegou isso no T0 da prova v1)
                pa, pb = Vector(cams[q - 2]["pos"]), Vector(cams[q - 1]["pos"])
                acel = ((pos - pb) - (pb - pa)).length * 100
                fa = (Vector(cams[q - 2]["olha"]) - pa).normalized()
                fb = (Vector(cams[q - 1]["olha"]) - pb).normalized()
                fc = (Vector(c["olha"]) - pos).normalized()
                acel_ang = math.degrees(((fc - fb) - (fb - fa)).length)
                if acel > LIMIAR["camera_tranco_cm"] or acel_ang > LIMIAR["camera_tranco_grau"]:
                    _problema(probs, q, "camera_tranco", "alta", c["tomada"],
                              f"câmera muda de velocidade de repente ({acel:.1f} cm/q², mira {acel_ang:.2f}°/q²)",
                              "alisar a base da tomada / limitar a aceleração")
            if q and cams[q - 1] and cams[q - 1].get("tomada") == c.get("tomada"):
                p0 = Vector(cams[q - 1]["pos"])
                if (pos - p0).length * 100 > LIMIAR["camera_pulo_cm"]:
                    _problema(probs, q, "camera_pulo", "alta", c["tomada"],
                              f"câmera andou {(pos - p0).length * 100:.0f} cm num quadro", "movimento mais lento")
                f0 = (Vector(cams[q - 1]["olha"]) - p0).normalized()
                f1 = (Vector(c["olha"]) - pos).normalized()
                ang = math.degrees(f0.angle(f1)) if f0.length and f1.length else 0
                if ang > LIMIAR["mira_grau"]:
                    _problema(probs, q, "camera_pulo", "media", c["tomada"], f"mira girou {ang:.0f}° num quadro",
                              "movimento mais lento")
        if moveis and cams and q < len(cams) and cams[q]:
            try:
                por_quadro(q)
                bpy.context.view_layer.update()
                for raiz, malhas in moveis:
                    obs = [bpy.data.objects.get(m) for m in malhas]
                    obs = [o for o in obs if o is not None]
                    if not obs:
                        continue
                    cantos = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
                    uv = [_no_quadro(c, cams[q]) for c in cantos]
                    dentro = sum(1 for u, v in uv if 0 <= u <= 1 and 0 <= v <= 1) / len(uv)
                    vis = any(not _escondido(o) for o in obs)
                    quadro_obj.setdefault(raiz, []).append((q, vis, dentro, cams[q].get("tomada")))
            except Exception as e:                       # a medida nunca derruba a preparação
                print(f"[revisao] AVISO: medida de saída de quadro parou no q{q} ({e})")
                moveis = []
        medidas.append(mq)
    for it in getattr(cena_mv, "relatorio", []):
        for i in it["itens"]:
            if i.get("fundo", 0) * 100 >= LIMIAR["atravessa_cm"]:
                cat = "proprio" if i["tipo"] == "proprio" else "atravessa"
                _problema(probs, it["q"], cat, "alta" if i.get("fundo", 0) > 0.04 else "media",
                          f"{i.get('ator')}:{i.get('osso')}", f"{i.get('fundo', 0) * 100:.0f} cm dentro de {i.get('outro', 'si')}",
                          "afastar os personagens / outra pose de braço")
    for av in (plano.avisos if plano else []):
        grave = "sai do quadro" in av or "outro lado do eixo" in av
        nota = ("abriu" in av or "espelhado" in av or "subiu" in av)
        _problema(probs, 0, "cabeca_fora" if "sai do quadro" in av else "regra_camera",
                  "alta" if grave else ("baixa" if nota else "media"), "câmera", av)
    for nome, serie in quadro_obj.items():
        for prob in _saidas_de_quadro(nome, serie):
            _problema(probs, *prob)
    try:                                                 # (regra 286) pele contra objeto; nunca derruba a preparação
        pele_obj = pele_contra_objetos(cena_mv, quadros, por_quadro, n)
        print(f"[revisao] pele x objeto medida ({len(pele_obj)} encontros acima de 6 mm)")
        for (ator, lado, obj), lst in pele_obj.items():
            trechos, atual = [], []
            for t in lst:
                if atual and t[0] - atual[-1][0] > 2:
                    trechos.append(atual)
                    atual = []
                atual.append(t)
            if atual:
                trechos.append(atual)
            for tr in trechos:
                qm, fm = max(tr, key=lambda t: t[1])
                _problema(probs, qm, "pele_objeto", "alta" if fm > 0.012 else "media", f"{ator}:mão {lado}",
                          f"{fm * 1000:.0f} mm dentro de {obj} (q{tr[0][0]}-{tr[-1][0]})",
                          "afastar a pega/o objeto, dobrar o dedo que fura, ou outra pose (regras 286, 317, 318)")
    except Exception as e:
        print(f"[revisao] AVISO: medida de pele x objeto parou ({e})")
    if assuntos:                                        # (regra 345) o que o plano revela, sem corpo na frente
        try:
            cob = assunto_coberto(cena_mv, quadros, cams, por_quadro, assuntos, n)
            print(f"[revisao] assunto coberto medido em: {', '.join(a[3] for a in assuntos)} ({len(cob)} quadros)")
            trechos, atual = [], []
            for t in cob:
                if atual and (t[0] - atual[-1][0] > 2 or t[1] != atual[-1][1]):
                    trechos.append(atual)
                    atual = []
                atual.append(t)
            if atual:
                trechos.append(atual)
            for tr in trechos:
                if len(tr) < 2:
                    continue
                qm, nm, fm, quem = max(tr, key=lambda t: t[2])
                _problema(probs, qm, "assunto_tampado", "alta", nm,
                          f"{fm * 100:.0f}% coberto por {quem} (q{tr[0][0]}-{tr[-1][0]})",
                          "a mão solta e sai; a câmera fora do braço que trabalha (regra 345)")
        except Exception as e:
            print(f"[revisao] AVISO: medida de assunto coberto parou ({e})")
    # (regras 167 e 379: a regra dizia "a conferência reprova cabeça + pescoço > 35°", mas a função nunca era chamada)
    for a in cena_mv.atores:
        for tr in cabeca_baixa(quadros[a.nome], LIMIAR["cabeca_grau"]):
            if len(tr) >= 4:
                qm, am = max(tr, key=lambda t: t[1])
                _problema(probs, qm, "cabeca_baixa", "baixa", a.nome,
                          f"cabeça + pescoço {am:.0f}° (q{tr[0][0]}-{tr[-1][0]})",
                          "alvo da cabeça 15-25 cm acima do objeto e o resto na pupila (regra 167); com o tronco "
                          "inclinado, olhar(..., tronco=True) (regra 368)")
    for nome, lst in rosto_esc.items():                 # um problema por trecho seguido
        trechos, atual = [], []
        for t in lst:
            if atual and t[0] != atual[-1][0] + 1:
                trechos.append(atual)
                atual = []
            atual.append(t)
        if atual:
            trechos.append(atual)
        for tr in trechos:
            if len(tr) < 4:
                continue
            qm, am, fm = max(tr, key=lambda t: t[1])
            _problema(probs, qm, "rosto_escondido", "media", nome,
                      f"o rosto a {am:.0f}° da câmera, cabeça + pescoço {fm:.0f}° (q{tr[0][0]}-{tr[-1][0]})",
                      "olhar com os olhos (expressao olhar=...), a mira da cabeça mais alta ou a câmera mais baixa")
    # resumo por categoria e por tomada
    resumo = {}
    for p in probs:
        resumo.setdefault(p["categoria"], 0)
        resumo[p["categoria"]] += 1
    ruins = sorted({p["q"] for p in probs if p["gravidade"] == "alta"})
    json.dump({"limiares": LIMIAR, "resumo": resumo, "quadros_graves": ruins, "problemas": probs,
               "medidas": medidas, "tomadas": [{"nome": t.nome, "ini": t.ini, "fim": t.fim, "tipo": t.tipo,
                                                 "tamanho": t.tamanho, "quem": [a.nome for a in t.quem]}
                                                for t in (plano.tomadas if plano else [])]},
              open(os.path.join(out, "revisao.json"), "w"), ensure_ascii=False, indent=1)
    open(os.path.join(out, "roteiro.md"), "w").write(roteiro or "(sem roteiro)")
    if folhas and cams:
        folhas_de_contato(cena_mv, quadros, cams, plano, out, {p["q"] for p in probs if p["gravidade"] != "baixa"},
                          cada, por_quadro=por_quadro)
    print(f"[revisao] {len(probs)} problemas: {resumo}; quadros graves: {ruins[:30]}")
    return probs


def folhas_de_contato(cena_mv, quadros, cams, plano, out, marcados, cada=3, por_quadro=None):
    """Renderiza rápido (Workbench com textura) 1 a cada `cada` quadros pela câmera do plano e os piores quadros
    maiores; a montagem das folhas (PIL) roda no python3 do sistema (folhas_revisao.py)."""
    import subprocess
    cena = bpy.context.scene
    cam = cena.camera
    r = cena.render
    antes = (r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, r.use_freestyle)
    r.engine = "BLENDER_WORKBENCH"
    cena.display.shading.light = "STUDIO"
    cena.display.shading.color_type = "TEXTURE"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 270, 480, 100
    r.use_freestyle = False
    pasta_q = os.path.join(out, "rapidos")
    os.makedirs(pasta_q, exist_ok=True)
    manifesto = {"cada": cada, "marcados": sorted(marcados), "tomadas": []}
    for k, t in enumerate(plano.tomadas if plano else []):
        qs = list(range(t.ini, min(t.fim, cena_mv.n), cada))
        for q in qs:
            _por_camera(cena_mv, quadros, cams, q, cam, por_quadro)
            r.filepath = os.path.join(pasta_q, f"q{q:04d}.png")
            bpy.ops.render.render(write_still=True)
        manifesto["tomadas"].append({"k": k, "nome": t.nome, "tipo": t.tipo, "tamanho": t.tamanho,
                                     "ini": t.ini, "fim": t.fim, "quadros": qs})
    r.resolution_x, r.resolution_y = 540, 960
    piores = sorted(marcados)[:12]
    for q in piores:
        _por_camera(cena_mv, quadros, cams, q, cam, por_quadro)
        r.filepath = os.path.join(out, f"quadro_{q:04d}.png")
        bpy.ops.render.render(write_still=True)
    manifesto["piores"] = piores
    json.dump(manifesto, open(os.path.join(out, "manifesto.json"), "w"))
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, r.use_freestyle = antes
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "folhas_revisao.py")
    subprocess.run(["python3", script, out], check=False)


def _por_camera(cena_mv, quadros, cams, q, cam, por_quadro=None):
    """Põe o quadro q como no render: as chaves dos objetos (porta, sino...), as poses e o que anda por quadro
    (por_quadro: objeto preso na mão). Sem isso a folha mostrava os objetos parados no quadro 0."""
    bpy.context.scene.frame_set(q)
    cena_mv.aplicar(quadros, q)
    if por_quadro:
        bpy.context.view_layer.update()
        por_quadro(q)
    c = cams[q]
    cam.location = Vector(c["pos"])
    cam.rotation_mode = "XYZ"
    cam.rotation_euler = (Vector(c["olha"]) - Vector(c["pos"])).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = c["lente"]
    bpy.context.view_layer.update()

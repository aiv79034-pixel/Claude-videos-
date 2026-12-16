"""Conferência de cada quadro (base de animação): o que a imagem não pode ter, medido na malha, quadro por quadro.

    c = Conferencia(arm, malha)                 # guarda o comprimento das arestas no descanso
    rel = c.quadro(outros=[malha_menino], contatos=[...], pose=pose)
    rel["ok"], rel["problemas"]                 # lista de frases curtas, em português

Mede:
  - atravessar: vértices de um personagem dentro do outro (mais fundo que 1,5 cm), por osso;
  - atravessar o próprio corpo: mão e antebraço dentro do tronco, cabeça ou pernas;
  - rasgo: aresta (de 3 mm ou mais no descanso) esticada mais de 2,5x ou encolhida a menos de 0,3x;
  - contato: a palma a mais de N cm da superfície que ela deveria tocar;
  - limite: junta fora da faixa anatômica (pose_quadro.LIMITES).
"""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import pose_quadro as PQ

CORPO_PROPRIO = ("Hips", "Spine", "neck", "Head", "UpLeg", "Leg")       # o que a mão não pode atravessar
MAO_BRACO = ("Hand", "ForeArm")


def _dominante(malha):
    """Osso que mais manda em cada vértice (só grupos que são ossos que deformam: o grupo 'juntas_suaves' da
    suavização não conta)."""
    nomes = [g.name for g in malha.vertex_groups]
    arm = malha.find_armature()
    ossos = {b.name for b in arm.data.bones if b.use_deform} if arm else set(nomes)
    validos = {i for i, n in enumerate(nomes) if n in ossos}
    dom = []
    for v in malha.data.vertices:
        gs = [g for g in v.groups if g.group in validos]
        dom.append(nomes[max(gs, key=lambda g: g.weight).group] if gs else "-")
    return dom


def _malha_mundo(obj, dg):
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    edges = np.array([tuple(e.vertices) for e in me.edges], dtype=np.int64)
    ev.to_mesh_clear()
    return verts, polys, edges


def _arestas(verts, edges):
    co = np.array([v[:] for v in verts])
    return np.linalg.norm(co[edges[:, 0]] - co[edges[:, 1]], axis=1)


class Conferencia:
    def __init__(self, arm, malha, nome="policial"):
        import bpy
        self.arm, self.malha, self.nome = arm, malha, nome
        self.dom = _dominante(malha)
        arm.data.pose_position = "REST"
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        v, _, e = _malha_mundo(malha, dg)
        self.L0 = _arestas(v, e)                      # em metros, no mundo (a escala do objeto não muda depois)
        self.edges = e
        arm.data.pose_position = "POSE"
        bpy.context.view_layer.update()

    def quadro(self, outros=(), contatos=(), pose=None, passo=2, tol=0.015, camera=None, tolerar=None,
               tol_proprio=0.035):
        """`camera`: posição da câmera (mundo). Com ela, o que a câmera não vê (atravessar nas costas do outro,
        aresta esticada atrás do corpo) sai como 'escondido' e não reprova o quadro.
        `tolerar`: {prefixo do osso: metros} — a mão que encosta de propósito (no ombro) pode afundar um pouco
        (pano, cabelo). Além das frases, devolve rel["itens"]: cada colisão com osso, profundidade e a direção que
        tira o osso de dentro (o refinador automático usa isso)."""
        import bpy
        dg = bpy.context.evaluated_depsgraph_get()
        verts, polys, edges = _malha_mundo(self.malha, dg)
        rel = {"problemas": [], "medidas": {}, "escondidos": [], "itens": []}
        tolerar = tolerar or {}

        def tol_de(osso):
            for k, v in tolerar.items():
                if osso.startswith(k):
                    return max(tol, v)
            return tol
        bvh_eu = BVHTree.FromPolygons(verts, polys) if camera is not None else None
        bvhs_outros = []
        for outro in outros:
            vb, pb, _ = _malha_mundo(outro, dg)
            bvhs_outros.append((outro, vb, pb, BVHTree.FromPolygons(vb, pb)))

        def visivel(p, barreiras, folga=0.012):
            if camera is None:
                return True
            d = p - camera
            dist = d.length
            if dist < 1e-6:
                return True
            d = d / dist
            for b in barreiras:
                hit = b.ray_cast(camera, d, dist - folga)
                if hit[0] is not None:
                    return False
            return True
        # rasgo
        L = _arestas(verts, edges)
        ok = self.L0 > 0.003          # lascas de menos de 3 mm da malha do Tripo esticam sem aparecer: fora da conta
        r = np.where(ok, L / np.maximum(self.L0, 1e-9), 1.0)
        ruins = np.where((r > 2.5) | (ok & (r < 0.3)))[0]
        barreiras = [bvh_eu] + [b for (_, _, _, b) in bvhs_outros] if camera is not None else []
        vis = [k for k in ruins if visivel((verts[edges[k][0]] + verts[edges[k][1]]) / 2, barreiras)]
        rel["medidas"]["estica_max"] = round(float(r.max()), 2)
        if len(vis) >= 15:                # menos que isso são lascas soltas da malha do Tripo, não aparecem
            pior = max(vis, key=lambda k: r[k])
            rel["problemas"].append(f"rasgo visível: {len(vis)} arestas (pior {r[pior]:.1f}x perto de "
                                    f"{self.dom[edges[pior][0]]})")
        if len(ruins) > len(vis):
            rel["escondidos"].append(f"rasgo escondido: {len(ruins) - len(vis)} arestas")
        # atravessar o outro personagem
        for outro, vb, pb, bvh in bvhs_outros:
            fundo, fundo_esc, empurra = {}, {}, {}
            for i in range(0, len(verts), passo):
                loc, nor, _, d = bvh.find_nearest(verts[i], 0.25)
                if loc is None:
                    continue
                s = (verts[i] - loc).dot(nor)
                osso = self.dom[i]
                if s < -tol_de(osso):
                    # visível se o ponto da superfície do outro onde entra aparece para a câmera
                    if visivel(loc, [bvh]):
                        fundo.setdefault(osso, []).append(-s)
                        empurra[osso] = empurra.get(osso, Vector()) + nor * (-s)
                    else:
                        fundo_esc.setdefault(osso, []).append(-s)
            nome_outro = outro.get('ator', outro.name)
            for osso, ds in sorted(fundo.items(), key=lambda x: -max(x[1])):
                if len(ds) >= 3:
                    rel["problemas"].append(f"atravessa o {nome_outro}: {osso} "
                                            f"({len(ds) * passo} vért., até {max(ds) * 100:.1f} cm)")
                    e = empurra[osso]
                    rel["itens"].append({"tipo": "atravessa", "outro": nome_outro, "osso": osso, "n": len(ds) * passo,
                                         "fundo": max(ds), "empurra": list(e.normalized()) if e.length else [0, 0, 1]})
            esc = sum(len(ds) for ds in fundo_esc.values())
            if esc >= 3:
                rel["escondidos"].append(f"encosta escondido no {outro.get('ator', outro.name)}: {esc * passo} vért. "
                                         f"(até {max(max(ds) for ds in fundo_esc.values()) * 100:.1f} cm)")
        # atravessar o próprio corpo (mão e antebraço contra tronco, cabeça e pernas)
        corpo = set(i for i, d in enumerate(self.dom) if any(k in d for k in CORPO_PROPRIO) and "Hand" not in d)
        pc = [p for p in polys if all(v in corpo for v in p)]
        if pc:
            bvh = BVHTree.FromPolygons(verts, pc)
            fundo, empurra, osso_de = {}, {}, {}
            for i in range(0, len(verts), passo):
                d = self.dom[i]
                if not any(k in d for k in MAO_BRACO):
                    continue
                loc, nor, _, dist = bvh.find_nearest(verts[i], 0.25)
                if loc is None:
                    continue
                s = (verts[i] - loc).dot(nor)
                if s < -tol_proprio:          # braço apoiado no corpo (gordo, casaco) afunda um pouco: normal
                    nome = d.replace("Left", "").replace("Right", "") + (".E" if "Left" in d else ".D")
                    if visivel(loc, [bvh_eu] if bvh_eu else []):
                        fundo.setdefault(nome, []).append(-s)
                        empurra[nome] = empurra.get(nome, Vector()) + nor * (-s)
                        osso_de[nome] = d
                    else:
                        rel["escondidos"].append(f"{nome} encosta no próprio corpo (escondido)")
            for osso, ds in fundo.items():
                if len(ds) >= 3:
                    rel["problemas"].append(f"entra no próprio corpo: {osso} (até {max(ds) * 100:.1f} cm)")
                    e = empurra[osso]
                    rel["itens"].append({"tipo": "proprio", "osso": osso_de[osso], "n": len(ds) * passo,
                                         "fundo": max(ds), "empurra": list(e.normalized()) if e.length else [0, 0, 1]})
            rel["escondidos"] = sorted(set(rel["escondidos"]))
        # contatos
        for c in contatos:
            alvo = c["superficie"]
            vb, pb, _ = _malha_mundo(alvo, dg)
            bvh = BVHTree.FromPolygons(vb, pb)
            p = c["ponto"]()
            loc, nor, _, d = bvh.find_nearest(p, 1.0)
            folga = (d if loc is not None else 1.0) - c.get("espessura", 0.0)
            rel["medidas"][f"contato {c['nome']}"] = round(folga * 100, 1)
            if folga * 100 > c.get("max_cm", 1.5):
                rel["problemas"].append(f"contato {c['nome']}: a palma está a {folga * 100:.1f} cm")
                rel["itens"].append({"tipo": "contato", "nome": c["nome"], "lado": c.get("lado"), "folga": folga})
        # limites
        if pose is not None:
            rel["problemas"] += [f"limite: {e}" for e in PQ.fora_do_limite(pose)]
        rel["ok"] = not rel["problemas"]
        return rel

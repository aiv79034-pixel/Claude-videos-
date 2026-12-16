"""Medida da pele que não depende da malha: para cada triângulo, quanto ele estica no sentido em que mais estica
(σ máx) e quanto encolhe no sentido em que mais encolhe (σ mín) entre o descanso e a pose. Soma a área (em cm², no
tamanho do mundo) dos triângulos que passam do limite: área rasgada (σ máx > 2) e área amassada (σ mín < 0,4).
Contar arestas punia a malha com mais arestas; a área é a mesma régua para qualquer malha.

    import medir_pele as MP
    base = MP.Base(malha)                 # na pose de descanso
    m = base.medir()                      # na pose atual: {"rasgada_cm2", "amassada_cm2", "pior": (x, y, z), ...}
"""
import bpy
import numpy as np


def _tri(malha):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = malha.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    tri = np.empty(len(me.loop_triangles) * 3, dtype=np.int64)
    me.loop_triangles.foreach_get("vertices", tri)
    tri = tri.reshape(-1, 3)
    mw = np.array(ev.matrix_world)
    ev.to_mesh_clear()
    co = co @ mw[:3, :3].T + mw[:3, 3]
    return co, tri


class Base:
    def __init__(self, malha, arm=None):
        self.malha = malha
        arm = arm or malha.find_armature()
        antes = arm.data.pose_position if arm else None
        if arm:
            arm.data.pose_position = "REST"
            bpy.context.view_layer.update()
        co, tri = _tri(malha)
        if arm:
            arm.data.pose_position = antes
            bpy.context.view_layer.update()
        self.tri = tri
        e1 = co[tri[:, 1]] - co[tri[:, 0]]
        e2 = co[tri[:, 2]] - co[tri[:, 0]]
        n = np.cross(e1, e2)
        self.area = 0.5 * np.linalg.norm(n, axis=1)
        ok = self.area > 1e-10
        # base ortonormal de cada triângulo no descanso (u ao longo de e1, v no plano)
        u = e1 / np.maximum(np.linalg.norm(e1, axis=1, keepdims=True), 1e-12)
        nn = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        v = np.cross(nn, u)
        P = np.stack([np.stack([(e1 * u).sum(1), (e1 * v).sum(1)], 1),
                      np.stack([(e2 * u).sum(1), (e2 * v).sum(1)], 1)], 2)        # 2x2: colunas = e1, e2
        det = P[:, 0, 0] * P[:, 1, 1] - P[:, 0, 1] * P[:, 1, 0]
        ok &= np.abs(det) > 1e-14
        inv = np.zeros_like(P)
        inv[:, 0, 0], inv[:, 1, 1] = P[:, 1, 1], P[:, 0, 0]
        inv[:, 0, 1], inv[:, 1, 0] = -P[:, 0, 1], -P[:, 1, 0]
        inv /= np.where(ok, det, 1.0)[:, None, None]
        self.inv, self.ok = inv, ok
        self.centro0 = co[tri].mean(1)

    def medir(self, rasga=2.0, amassa=0.4):
        co, tri = _tri(self.malha)
        if len(tri) != len(self.tri):
            raise RuntimeError("a malha mudou de topologia")
        e1 = co[tri[:, 1]] - co[tri[:, 0]]
        e2 = co[tri[:, 2]] - co[tri[:, 0]]
        D = np.stack([e1, e2], 2)                     # 3x2
        F = D @ self.inv                              # gradiente da deformação (3x2)
        G = np.einsum("nij,nik->njk", F, F)           # 2x2
        tr = G[:, 0, 0] + G[:, 1, 1]
        det = G[:, 0, 0] * G[:, 1, 1] - G[:, 0, 1] * G[:, 1, 0]
        disc = np.sqrt(np.maximum(tr * tr / 4 - det, 0))
        smax = np.sqrt(np.maximum(tr / 2 + disc, 0))
        smin = np.sqrt(np.maximum(tr / 2 - disc, 0))
        ok = self.ok
        rasg = ok & (smax > rasga)
        amas = ok & (smin < amassa)
        a = self.area * 1e4                          # m² -> cm²
        pior = int(np.argmax(np.where(ok, np.log(np.maximum(smax, 1e-6)) - np.log(np.maximum(smin, 1e-6)), -1)))
        return {"rasgada_cm2": float(a[rasg].sum()), "amassada_cm2": float(a[amas].sum()),
                "area_cm2": float(a[ok].sum()), "sigma_max": float(smax[ok].max()), "sigma_min": float(smin[ok].min()),
                "pior": [float(x) for x in co[tri[pior]].mean(0)], "tri_rasgados": int(rasg.sum()),
                "centros_rasgados": co[tri[rasg]].mean(1) if rasg.any() else np.zeros((0, 3))}

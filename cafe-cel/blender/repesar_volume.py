"""Juntas melhores: pesos pelo volume + ossos de giro + clavícula automática, num personagem da base.

    SUAVE=0 blender -b -P repesar_volume.py -- exportar levi_jacob   # base_anim/volume/levi_jacob_ossos.npz
    python3 pesos_volume.py base_anim/volume/levi_jacob_ossos.npz base_anim/volume/levi_jacob_pesos.npz \
        base_anim/volume/levi_jacob.json                          # (config opcional: saia, casaco, barba)
    SUAVE=0 blender -b -P repesar_volume.py -- importar levi_jacob   # grava os pesos, cria os ossos de giro

(SUAVE=0: sem o grupo "juntas_suaves" e o modificador de suavizar, que rig_base.carregar põe para o filme e não
podem entrar nos pesos nem ficar gravados no .blend; os dois passos também se recusam a rodar sem ele.)

O .blend de antes fica em base_anim/v2_desenho/. Depois: teste_amplitude.py e folha_amplitude.py.
Ossos novos: <Lado>ForeArmTwist (metade do antebraço perto do pulso, filho do antebraço) e <Lado>ArmTwist
(metade do braço perto do ombro, filho do braço). Não se escrevem na pose: pose_quadro.aplicar distribui o giro
do antebraço (20% no antebraço, 70% no osso de giro, 100% na mão) e desfaz 60% do giro do braço perto do ombro.
"""
import json
import os
import shutil
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_blender as K  # noqa: E402
import rig_base as RB  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
PASTA = os.path.join(AQUI, "base_anim", "volume")


def _carregar(nome):
    if os.environ.get("SUAVE") != "0":
        raise SystemExit("[volume] rode com SUAVE=0 (o grupo juntas_suaves não pode entrar nos pesos)")
    cena = K.limpar()
    arm, me, col = RB.carregar(cena, os.path.join(AQUI, "base_anim", f"{nome}.blend"))
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    return cena, arm, me


PERNA = [("UpLeg", "head"), ("UpLeg", "tail"), ("Leg", "tail"), ("Foot", "tail"), ("ToeBase", "tail")]


def simetrizar(arm, me, tol=0.02):
    """O Meshy às vezes erra uma junta de um lado só (o tornozelo direito do Jacob ficou 11 cm atrás do esquerdo).
    Para cada junta da perna: se os dois lados não são espelho um do outro, vale o lado mais perto do centro da
    malha ali, espelhado para o outro."""
    from mathutils import Vector
    mw = me.matrix_world
    V = np.array([tuple(mw @ v.co) for v in me.data.vertices])
    amw = arm.matrix_world
    inv = amw.inverted()

    def mundo(b, ponta):
        bb = arm.data.bones[b]
        return amw @ (bb.head_local if ponta == "head" else bb.tail_local)

    def erro(p):
        d = np.linalg.norm(V - np.array(p), axis=1)
        perto = V[d < 0.05]
        return np.linalg.norm(perto.mean(0) - np.array(p)) if len(perto) > 5 else 1.0

    trocas = {}
    for parte, ponta in PERNA:
        pl, pr = mundo("Left" + parte, ponta), mundo("Right" + parte, ponta)
        esp = Vector((-pl.x, pl.y, pl.z))
        if (pr - esp).length <= tol:
            continue
        if erro(pl) <= erro(pr):
            trocas[("Right" + parte, ponta)] = esp
        else:
            trocas[("Left" + parte, ponta)] = Vector((-pr.x, pr.y, pr.z))
    if not trocas:
        return []
    bpy.context.view_layer.objects.active = arm
    for o in bpy.context.view_layer.objects:
        o.select_set(o == arm)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    feitos = []
    for (osso, ponta), p in trocas.items():
        loc = inv @ p
        if ponta == "head":
            eb[osso].head = loc
        else:
            eb[osso].tail = loc
            for f in eb[osso].children:          # a junta é a cabeça do filho da perna também
                if f.name.replace("Left", "").replace("Right", "") in ("Leg", "Foot", "ToeBase"):
                    f.head = loc
        feitos.append(f"{osso}.{ponta}")
    bpy.ops.object.mode_set(mode="OBJECT")
    print(f"[volume] juntas espelhadas: {', '.join(feitos)}")
    return feitos


def cor_por_vertice(me):
    """Cor da textura assada em cada vértice (média dos cantos), 0-1: separa a roupa pela cor (ex.: o xale)."""
    img, uvn = None, None
    for m in me.data.materials:
        if not m or not m.node_tree:
            continue
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                img = n.image
                ent = n.inputs.get("Vector")
                if ent and ent.is_linked and ent.links[0].from_node.type == "UVMAP":
                    uvn = ent.links[0].from_node.uv_map or None
                break
        if img:
            break
    nv = len(me.data.vertices)
    if img is None:
        return np.zeros((nv, 3), np.float32)
    W_, H_ = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(H_, W_, 4)[..., :3]
    camada = me.data.uv_layers.get(uvn) if uvn else None
    camada = camada or next((u for u in me.data.uv_layers if u.active_render), me.data.uv_layers.active)
    nl = len(me.data.loops)
    uv = np.empty(nl * 2, np.float32)
    camada.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    vi = np.empty(nl, np.int64)
    me.data.loops.foreach_get("vertex_index", vi)
    x = np.clip((uv[:, 0] % 1.0) * W_, 0, W_ - 1).astype(np.int64)
    y = np.clip((uv[:, 1] % 1.0) * H_, 0, H_ - 1).astype(np.int64)
    c = px[y, x]
    soma = np.zeros((nv, 3), np.float64)
    np.add.at(soma, vi, c)
    cont = np.bincount(vi, minlength=nv).astype(np.float64)
    return (soma / np.maximum(cont, 1)[:, None]).astype(np.float32)


def exportar(nome):
    os.makedirs(PASTA, exist_ok=True)
    cena, arm, me = _carregar(nome)
    simetrizar(arm, me)
    mw = me.matrix_world
    V = np.array([tuple(mw @ v.co) for v in me.data.vertices], np.float32)
    me.data.calc_loop_triangles()
    T = np.array([tuple(t.vertices) for t in me.data.loop_triangles], np.int32)
    nomes, W = RB._ler_pesos(me)
    cor = cor_por_vertice(me)
    amw = arm.matrix_world
    ossos = [{"nome": b.name, "cabeca": list(amw @ b.head_local), "cauda": list(amw @ b.tail_local),
              "pai": b.parent.name if b.parent else None, "deforma": bool(b.use_deform)} for b in arm.data.bones]
    np.savez_compressed(os.path.join(PASTA, f"{nome}_ossos.npz"), V=V, T=T, grupos=np.array(nomes), W=W,
                        ossos=json.dumps(ossos), cor=cor)
    print(f"[volume] exportado {nome}: {len(V)} vértices, {len(T)} triângulos, {len(nomes)} grupos")


def criar_giros(arm):
    bpy.context.view_layer.objects.active = arm
    for o in bpy.context.view_layer.objects:
        o.select_set(o == arm)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    for L in ("Left", "Right"):
        for parte, meio in (("ForeArm", "fim"), ("Arm", "comeco")):
            pai = eb[L + parte]
            n = L + parte + "Twist"
            if n in eb:
                eb.remove(eb[n])
            b = eb.new(n)
            m = pai.head + (pai.tail - pai.head) * 0.5
            b.head, b.tail = (m, pai.tail.copy()) if meio == "fim" else (pai.head.copy(), m)
            b.roll = pai.roll
            b.parent = pai
            b.use_connect = False
            b.use_deform = True
    bpy.ops.object.mode_set(mode="OBJECT")
    for L in ("Left", "Right"):
        for parte in ("ForeArm", "Arm"):
            src = arm.data.bones[L + parte]
            dst = arm.data.bones[L + parte + "Twist"]
            for k in ("eixo_z", "direito"):
                if k in src:
                    dst[k] = src[k]


def importar(nome):
    cena, arm, me = _carregar(nome)
    dados = np.load(os.path.join(PASTA, f"{nome}_pesos.npz"))
    nomes = [str(n) for n in dados["grupos"]]
    W = dados["W"]
    simetrizar(arm, me)
    criar_giros(arm)
    RB._escrever_pesos(me, nomes, W, limite=8)        # sem corte em 4: o osso de giro é uma influência a mais
    for md in me.modifiers:
        if md.type == "ARMATURE":
            md.use_deform_preserve_volume = True
    arm.data["auto_clavicula"] = True
    arm.data["giro_distribuido"] = True
    arm.data["pesos"] = "volume"
    arm.data.pose_position = "POSE"
    destino = os.path.join(AQUI, "base_anim", f"{nome}.blend")
    v2 = os.path.join(AQUI, "base_anim", "v2_desenho")
    os.makedirs(v2, exist_ok=True)
    if not os.path.exists(os.path.join(v2, f"{nome}.blend")):
        shutil.copy2(destino, os.path.join(v2, f"{nome}.blend"))
    for o in list(bpy.data.objects):
        if o not in (arm, me):
            bpy.data.objects.remove(o)
    for lib in list(bpy.data.libraries):
        bpy.data.libraries.remove(lib)
    tmp = destino + ".novo.blend"
    RB.salvar(tmp)
    shutil.move(tmp, destino)
    print(f"[volume] {nome}: pesos pelo volume gravados, ossos de giro criados; antigo em base_anim/v2_desenho/")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    {"exportar": exportar, "importar": importar}[args[0]](args[1])

"""Ajustes do rosto 2D sobre a cabeça 3D que nasceram de revisões reais (regras em
skills/rosto-e-expressao/references/regras_rosto.md). Chame no começo da cena (depois de carregar o personagem):

    import rosto_ajustes as RA
    RA._sem_traco_boca(pers)            # o traço do bigode/boca 3D não corta a boca desenhada
    RA._boca_sem_rosa(pers)             # faces de baixo do bigode: sem o rosa do lábio e com a projeção do rosto
    RA._glabela_lisa(pers)              # testa lisa entre as sobrancelhas (normais e um tom só)

`pers` é um `personagem.Personagem` (usa `pers.malha` e `pers.arm`). Variáveis de ambiente de teste: S20_DIAG_BOCA=1
(pinta as faces candidatas de verde num render), S20_GLABELA_TIPO/REP/FATOR, S20_GLABELA_TOM=0, S20_BOCA_PROJETA=0.
"""
import math
import os

import bpy
from mathutils import Vector

def _mascara_cabeca(pers, peso=0.5):
    import numpy as np
    me = pers.malha.data
    gi = {g.name: g.index for g in pers.malha.vertex_groups}.get("Head")
    cab = np.zeros(len(me.vertices), bool)
    if gi is None:
        return cab
    for v in me.vertices:
        for g in v.groups:
            if g.group == gi and g.weight >= peso:
                cab[v.index] = True
                break
    return cab


def _raster_tri(mask, p0, p1, p2):
    """Marca na máscara (linhas de baixo para cima, como o `Image.pixels`) os pixels do triângulo em px."""
    import numpy as np
    H, W = mask.shape
    xs, ys = (p0[0], p1[0], p2[0]), (p0[1], p1[1], p2[1])
    x0, x1 = max(int(math.floor(min(xs))) - 1, 0), min(int(math.ceil(max(xs))) + 1, W - 1)
    y0, y1 = max(int(math.floor(min(ys))) - 1, 0), min(int(math.ceil(max(ys))) + 1, H - 1)
    if x1 < x0 or y1 < y0:
        return
    d = (p1[1] - p2[1]) * (p0[0] - p2[0]) + (p2[0] - p1[0]) * (p0[1] - p2[1])
    if abs(d) < 1e-12:
        return
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
    a = ((p1[1] - p2[1]) * (gx - p2[0]) + (p2[0] - p1[0]) * (gy - p2[1])) / d
    b = ((p2[1] - p0[1]) * (gx - p2[0]) + (p0[0] - p2[0]) * (gy - p2[1])) / d
    e = -0.05
    mask[y0:y1 + 1, x0:x1 + 1] |= (a >= e) & (b >= e) & (1 - a - b >= e)


def _sem_traco_boca(pers, caixa_uv=(0.36, 0.62, 0.15, 0.31)):
    """(13ª passada do s20, regras 399 e 416) as faces da cabeça cujo meio cai na região da boca no mapa "rosto" (u0, u1,
    v0, v1) ficam sem traço por dentro: o contorno do bigode 3D cortava os dentes do sorriso desenhado em "V". Só no
    grupo que chama (mexer no personagem refaria todos os planos dele, regra 297)."""
    import numpy as np
    me = pers.malha.data
    uvl = me.uv_layers.get("rosto")
    gi = {g.name: g.index for g in pers.malha.vertex_groups}.get("Head")
    if uvl is None or gi is None:
        print("[boca] sem mapa 'rosto' ou grupo 'Head': nada marcado")
        return 0
    cab = np.zeros(len(me.vertices), bool)
    for v in me.vertices:
        for g in v.groups:
            if g.group == gi and g.weight >= 0.5:
                cab[v.index] = True
                break
    u0, u1, v0, v1 = caixa_uv
    att = me.attributes.get("freestyle_face") or me.attributes.new("freestyle_face", "BOOLEAN", "FACE")
    n = 0
    for poly in me.polygons:
        if not all(cab[i] for i in poly.vertices):
            continue
        us = [uvl.data[li].uv for li in poly.loop_indices]
        cu = sum(u.x for u in us) / len(us)
        cv = sum(u.y for u in us) / len(us)
        if u0 <= cu <= u1 and v0 <= cv <= v1:
            att.data[poly.index].value = True
            n += 1
    me.update()
    print(f"[boca] {pers.malha.name}: {n} faces da boca sem traço por dentro")
    return n


def _boca_sem_rosa(pers, caixa_uv=(0.36, 0.62, 0.15, 0.31), folga=(0.010, 0.020, 0.010, 0.003)):
    """(16ª passada do s20, alto 1, regra 437) as faces da boca que NÃO entram na projeção de frente (UV "rosto" em -4: a
    parte de baixo do bigode, viradas para baixo) têm o rosa do lábio na textura do Tripo. Com a cabeça erguida elas
    aparecem, e o rosa riscava um "X" à esquerda da boca desenhada, por cima dos dentes. Os texels claros dessas faces
    viram a cor mediana da barba delas, na imagem EM MEMÓRIA (o arquivo não muda: só o grupo que chama, regra 297).
    A região é a caixa 3D das faces de frente da boca (a mesma caixa do mapa "rosto" do `_sem_traco_boca`), com folga
    (x, y, z abaixo, z acima) em metros, e só as faces viradas para baixo (normal z < -0,15); em cima a folga é pequena:
    as narinas (pele, viradas para baixo) ficam fora.
    S20_DIAG_BOCA=1 pinta os texels claros de verde e os escuros de azul, para achar a região num render."""
    import numpy as np
    ob = pers.malha
    me = ob.data
    uvr = me.uv_layers.get("rosto")
    uvo = next((u for u in me.uv_layers if u.name != "rosto" and u.active_render), None) or \
        next((u for u in me.uv_layers if u.name != "rosto"), None)
    if uvr is None or uvo is None:
        print("[boca] sem mapa 'rosto' ou UV da textura: nada pintado")
        return 0
    cab = _mascara_cabeca(pers)
    mw = ob.matrix_world
    u0, u1, v0, v1 = caixa_uv
    frente, fora = [], []
    for poly in me.polygons:
        if not all(cab[i] for i in poly.vertices):
            continue
        us = [uvr.data[li].uv for li in poly.loop_indices]
        cu = sum(u.x for u in us) / len(us)
        cv = sum(u.y for u in us) / len(us)
        if cu < -1.0:
            fora.append(poly.index)
        elif u0 <= cu <= u1 and v0 <= cv <= v1:
            frente.append(mw @ poly.center)
    if not frente:
        print("[boca] nenhuma face de frente na caixa: nada pintado")
        return 0
    lo = Vector([min(p[k] for p in frente) for k in range(3)])
    hi = Vector([max(p[k] for p in frente) for k in range(3)])
    fx, fy, fz0, fz1 = folga
    lo -= Vector((fx, fy, fz0))
    hi += Vector((fx, fy, fz1))
    # (diagnóstico com as cores: o "X" inteiro está nas faces viradas para baixo; as de lado, na borda da barba com a
    # bochecha, eram pele e escureciam a bochecha)
    sel = []
    for i in fora:
        c_ = mw @ me.polygons[i].center
        if all(lo[k] <= c_[k] <= hi[k] for k in range(3)) and \
                (mw.to_3x3() @ me.polygons[i].normal).normalized().z < -0.15:
            sel.append(i)
    # (17ª passada, médio 1, regra 452: pintadas da cor da barba, essas faces continuavam NA FRENTE da boca desenhada e
    # trocaram o "X" por um corte escuro que apagava o gancho do sorriso fechado e quebrava os dentes em degrau) elas
    # ganham também a projeção de frente (o UV "rosto" pela mesma conta do `rosto_mapa.projetar_rosto`, com o centro da
    # cabeça e o lado tirado dos UV que já existem): a boca 2D passa a ser desenhada nelas também, e fica inteira
    if sel and os.environ.get("S20_BOCA_PROJETA", "1") == "1":
        import rosto_mapa
        import numpy as np
        c0 = rosto_mapa.centro_cabeca(pers.arm)
        est = []
        for poly in me.polygons:
            if not all(cab[i] for i in poly.vertices):
                continue
            for li in poly.loop_indices:
                uv = uvr.data[li].uv
                if uv.x < -1.0 or abs(uv.x - 0.5) < 0.15:
                    continue
                co = mw @ me.vertices[me.loops[li].vertex_index].co
                est.append((co.x - c0.x) / (uv.x - 0.5))
            if len(est) > 400:
                break
        lado = float(np.median(est)) if est else 0.40
        for i in sel:
            for li in me.polygons[i].loop_indices:
                co = mw @ me.vertices[me.loops[li].vertex_index].co
                uvr.data[li].uv = ((co.x - c0.x) / lado + 0.5, (co.z - c0.z) / lado + 0.5)
        me.update()
        print(f"[boca] {len(sel)} faces de baixo do bigode com a projeção de frente (lado {lado:.3f} m, "
              f"de {len(est)} cantos)")
    # a imagem de cor do material (a maior que não é camada do rosto)
    por_img = {}
    for i in sel:
        poly = me.polygons[i]
        mat = ob.material_slots[poly.material_index].material if poly.material_index < len(ob.material_slots) else None
        if mat is None or not mat.node_tree:
            continue
        cand = [n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image is not None
                and "/rosto/" not in bpy.path.abspath(n.image.filepath or "").replace("\\", "/")]
        if not cand:
            continue
        img = max(cand, key=lambda im: im.size[0] * im.size[1])
        por_img.setdefault(img.name, (img, []))[1].append(i)
    diag = os.environ.get("S20_DIAG_BOCA") == "1"
    total = 0
    for nome_img, (img, faces) in por_img.items():
        W, H = img.size
        buf = np.empty(W * H * 4, np.float32)
        img.pixels.foreach_get(buf)
        px = buf.reshape(H, W, 4)
        mask = np.zeros((H, W), bool)
        for i in faces:
            poly = me.polygons[i]
            pts = [(uvo.data[li].uv.x * W, uvo.data[li].uv.y * H) for li in poly.loop_indices]
            for k in range(1, len(pts) - 1):
                _raster_tri(mask, pts[0], pts[k], pts[k + 1])
        for _ in range(2):                                    # 2 px a mais: a emenda das ilhas do UV
            m2 = mask.copy()
            m2[1:] |= mask[:-1]
            m2[:-1] |= mask[1:]
            m2[:, 1:] |= mask[:, :-1]
            m2[:, :-1] |= mask[:, 1:]
            mask = m2
        rgb = px[..., :3]
        claro = mask & (rgb.max(axis=2) > 0.38) & (rgb[..., 0] - rgb[..., 2] > 0.10)
        escuro = mask & (rgb.max(axis=2) < 0.30)
        barba = np.median(rgb[escuro], axis=0) if escuro.any() else np.array([49, 36, 34], np.float32) / 255.0
        if diag:
            px[claro, :3] = (0.0, 1.0, 0.0)
            px[escuro, :3] = (0.0, 0.2, 1.0)
        else:
            px[claro, :3] = barba
        img.pixels.foreach_set(px.ravel())
        img.update()
        total += int(claro.sum())
        print(f"[boca] {ob.name}: {len(faces)} faces fora da projeção sob o bigode, {int(mask.sum())} texels, "
              f"{int(claro.sum())} claros pintados com a barba {tuple(int(v * 255) for v in barba)} em {nome_img} "
              f"({W}x{H}){' [DIAG]' if diag else ''}")
    return total


def _glabela_lisa(pers, centro_px=(467, 425), raio_px=(62, 80), fator=1.5, repeticoes=20, borda=1.7):
    """(16ª passada do s20, médio 2, regra 442) as rugas verticais entre as sobrancelhas são da MALHA (o traço e o degrau
    da sombra do toon nos vincos), não da camada: a camada "contente" só limpa a pintura. Os vértices em volta da glabela
    (elipse no quadrado de 1024 do mapa "rosto": centro e raios em px, peso 1 dentro e caindo a 0 em `borda` raios)
    ganham um Laplacian Smooth que guarda o volume, antes do esqueleto, e as faces dali ficam sem traço por dentro. Só
    no grupo que chama. (Testado: o Smooth simples, 24 x 1,0 e até 6 x 0,5, afundava a glabela e abria buracos pretos;
    só tirar o traço não muda nada: as linhas são o degrau do toon nos vincos.)"""
    import numpy as np
    ob = pers.malha
    me = ob.data
    uvr = me.uv_layers.get("rosto")
    if uvr is None:
        print("[testa] sem mapa 'rosto': nada feito")
        return 0
    n = len(me.vertices)
    acc = np.zeros((n, 2))
    cnt = np.zeros(n)
    for li, lp in enumerate(me.loops):
        uv = uvr.data[li].uv
        if uv.x < -1.0:
            continue
        acc[lp.vertex_index] += (uv.x, uv.y)
        cnt[lp.vertex_index] += 1
    ok = cnt > 0
    uvv = np.zeros((n, 2))
    uvv[ok] = acc[ok] / cnt[ok][:, None]
    x = uvv[:, 0] * 1024.0
    y = (1.0 - uvv[:, 1]) * 1024.0
    d = np.sqrt(((x - centro_px[0]) / raio_px[0]) ** 2 + ((y - centro_px[1]) / raio_px[1]) ** 2)
    w = np.clip((borda - d) / (borda - 1.0), 0.0, 1.0) * ok * _mascara_cabeca(pers)
    vg = ob.vertex_groups.get("glabela_lisa") or ob.vertex_groups.new(name="glabela_lisa")
    for i in np.nonzero(w > 0.001)[0]:
        vg.add([int(i)], float(w[i]), "REPLACE")
    tipo = os.environ.get("S20_GLABELA_TIPO", "LAPLACIANSMOOTH")
    repeticoes = int(os.environ.get("S20_GLABELA_REP", repeticoes))
    fator = float(os.environ.get("S20_GLABELA_FATOR", fator))
    if repeticoes > 0:
        md = ob.modifiers.new("glabela_lisa", tipo)
        md.vertex_group = vg.name
        md.iterations = repeticoes
        if tipo == "SMOOTH":
            md.factor = fator
        else:                                                    # LAPLACIANSMOOTH: alisa sem encolher
            md.lambda_factor = fator
            md.lambda_border = 0.0
            md.use_volume_preserve = True
            md.use_normalized = True
        ob.modifiers.move(len(ob.modifiers) - 1, 0)              # antes do esqueleto (alisa na pose de descanso)
        # aplicado uma vez na malha (o Laplacian de 20 passadas em cada avaliação deixava a preparação 2,5 vezes mais
        # lenta); o mapa "rosto" e os pesos ficam
        try:
            with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
                bpy.ops.object.modifier_apply(modifier=md.name)
        except Exception as e_:                                  # (fica o modificador: o mesmo resultado, mais lento)
            print(f"[testa] não apliquei o alisamento ({e_}); fica como modificador")
    # (render da 17ª rodada: com os vértices alisados o degrau serrilhado da sombra ficava entre as sobrancelhas) a malha
    # do Tripo tem NORMAIS PERSONALIZADAS (atributo "custom_normal"), que guardam as rugas e mandam na sombra do toon:
    # na região, a normal de cada canto vira a do vértice da malha já alisada (misturada pelo peso)
    if os.environ.get("S20_GLABELA_NORMAIS", "1") == "1" and len(ob.modifiers) and ob.modifiers[0].name != "glabela_lisa":
        me.update()
        cn = [lp.vector.copy() for lp in me.corner_normals]
        vn = [v.vector.copy() for v in me.vertex_normals]
        novas = []
        trocadas = 0
        for li, lp in enumerate(me.loops):
            wv = float(w[lp.vertex_index])
            if wv > 0.001:
                n_ = (cn[li] * (1.0 - wv) + vn[lp.vertex_index] * wv).normalized()
                trocadas += 1
            else:
                n_ = cn[li]
            novas.append(n_[:])
        me.normals_split_custom_set(novas)
        me.update()
        print(f"[testa] {trocadas} cantos com a normal da malha alisada")
    # (17ª passada, médio 3, regra 456: alisada e sem traço, a glabela ainda desenhava o degrau do toon, uma mancha malva
    # em estrela que a v9 leu "machucado ou cicatriz") a região leva um tom só, o claro: o peso vai para um atributo do
    # vértice e, no material, a entrada da rampa do toon é o máximo entre a luz e esse peso
    if os.environ.get("S20_GLABELA_TOM", "1") == "1":
        at_ = me.attributes.get("glabela_peso") or me.attributes.new("glabela_peso", "FLOAT", "POINT")
        at_.data.foreach_set("value", w.astype(np.float32))
        n_mat = 0
        for slot in ob.material_slots:
            mat = slot.material
            if not mat or not mat.node_tree:
                continue
            nt = mat.node_tree
            s2r = next((n_ for n_ in nt.nodes if n_.type == "SHADERTORGB"), None)
            ramp = next((n_ for n_ in nt.nodes if n_.type == "VALTORGB" and n_.inputs[0].is_linked
                         and n_.inputs[0].links[0].from_node == s2r), None)
            if s2r is None or ramp is None:
                continue
            atn = nt.nodes.new("ShaderNodeAttribute")
            atn.attribute_type = "GEOMETRY"
            atn.attribute_name = "glabela_peso"
            mx_ = nt.nodes.new("ShaderNodeMath")
            mx_.operation = "MAXIMUM"
            nt.links.new(s2r.outputs[0], mx_.inputs[0])
            nt.links.new(atn.outputs["Fac"], mx_.inputs[1])
            nt.links.new(mx_.outputs[0], ramp.inputs[0])
            n_mat += 1
        print(f"[testa] tom claro fixo na glabela em {n_mat} material(is)")
    att = me.attributes.get("freestyle_face") or me.attributes.new("freestyle_face", "BOOLEAN", "FACE")
    nf = 0
    for poly in me.polygons:
        if all(w[i] > 0.5 for i in poly.vertices):
            att.data[poly.index].value = True
            nf += 1
    me.update()
    print(f"[testa] {ob.name}: {int((w > 0.001).sum())} vértices alisados na glabela ({int((w >= 0.999).sum())} com peso "
          f"1), {nf} faces sem traço; modificadores: {[m.name for m in ob.modifiers]}")
    return nf

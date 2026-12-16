"""Pesos pelo volume (python3, fora do Blender; o Blender não tem scipy). Passo do meio de repesar_volume.py.

Por que: o peso do Meshy/calor dava ao osso do braço metade do tronco, do xale e do casaco (braço para cima
levantava o lado do corpo inteiro) e ao osso da coxa a frente do casaco e da saia (agachar virava balão).

Como (parecido com o "geodesic voxel binding"):
  1. voxeliza a malha (casca + preenchimento de dentro), voxel = altura/150 (~1,1 cm)
  2. distância de cada osso do corpo até cada voxel ANDANDO POR DENTRO do volume (Dijkstra no grafo de voxels):
     o braço em pose A não alcança o tronco pelo ar da axila, só pelo ombro
  3. "lado da junta": ponto atrás do plano da junta (no sentido pai -> filho) ganha uma penalidade; o tronco
     medial ao ombro não é do braço, a coxa abaixo do quadril não é do quadril
  4. peso = exp(-(M_osso - M_melhor) / sigma), sigma ~ 0,35 x o raio local (junta grossa mistura mais)
  5. dedos: a mão nova é dividida entre a mão e os dedos na proporção dos pesos antigos (marcação das juntas)
  6. giro: antebraço e braço ganham um osso de giro (metade de perto do pulso / metade de perto do ombro)
  7. roupa solta (config): saia e aba de casaco seguem o quadril, com uma fração da perna ("perfil":
     "quadratico" = a perna puxa só perto da barra); xale (pela cor da textura) segue o tronco, não o antebraço
  8. barba: o que fica na frente do pescoço, longe do eixo dele, vai com a cabeça

    python3 pesos_volume.py <base_anim/desenho/x_ossos.npz> <saida.npz> [config.json]
"""
import json
import sys

import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

DEDOS = ("Thumb", "Index", "Middle", "Ring", "Pinky")
TRONCO = ("Hips", "Spine02", "Spine01", "Spine")
FORA = ("head_end", "headfront")


def e_dedo(n):
    return any(d in n for d in DEDOS)


def voxelizar(V, T, h):
    lo = V.min(0) - 4 * h
    dims = np.ceil((V.max(0) - lo) / h).astype(int) + 5
    casca = np.zeros(dims, bool)
    A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    emax = np.maximum.reduce([np.linalg.norm(A - B, axis=1), np.linalg.norm(B - C, axis=1),
                              np.linalg.norm(C - A, axis=1)])
    nsub = np.clip(np.ceil(emax / (0.5 * h)).astype(int), 1, 80)
    for n in np.unique(nsub):
        sel = nsub == n
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing="ij")
        m = (i + j) <= n
        u, v = i[m] / n, j[m] / n
        w = 1 - u - v
        for k0 in range(0, sel.sum(), 20000):
            a, b, c = A[sel][k0:k0 + 20000], B[sel][k0:k0 + 20000], C[sel][k0:k0 + 20000]
            P = a[:, None] * w[None, :, None] + b[:, None] * u[None, :, None] + c[:, None] * v[None, :, None]
            idx = np.floor((P.reshape(-1, 3) - lo) / h).astype(int)
            casca[idx[:, 0], idx[:, 1], idx[:, 2]] = True
    fechada = ndimage.binary_dilation(casca, iterations=1)
    lab, _ = ndimage.label(~fechada)
    borda = np.unique(np.concatenate([lab[0].ravel(), lab[-1].ravel(), lab[:, 0].ravel(), lab[:, -1].ravel(),
                                      lab[:, :, 0].ravel(), lab[:, :, -1].ravel()]))
    borda = borda[borda > 0]
    solido = ~np.isin(lab, borda)
    return solido, lo, dims


def grafo(solido, h):
    sidx = np.argwhere(solido)
    ids = -np.ones(solido.shape, np.int64)
    ids[tuple(sidx.T)] = np.arange(len(sidx))
    offs = [(dx, dy, dz) for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1) if (dx, dy, dz) > (0, 0, 0)]
    rs, cs, ws = [], [], []
    dims = np.array(solido.shape)
    for o in offs:
        nb = sidx + np.array(o)
        ok = (nb >= 0).all(1) & (nb < dims).all(1)
        a = np.nonzero(ok)[0]
        b = ids[tuple(nb[ok].T)]
        g = b >= 0
        rs.append(a[g])
        cs.append(b[g])
        ws.append(np.full(g.sum(), h * float(np.linalg.norm(o))))
    N = len(sidx)
    G = sparse.csr_matrix((np.concatenate(ws), (np.concatenate(rs), np.concatenate(cs))), shape=(N, N))
    return G, ids, sidx


def no_de(pts, lo, h, ids, perto):
    """Voxel sólido de cada ponto (o mais perto, se o ponto cair fora)."""
    idx = np.floor((pts - lo) / h).astype(int)
    idx = np.clip(idx, 0, np.array(ids.shape) - 1)
    near = perto[:, idx[:, 0], idx[:, 1], idx[:, 2]].T
    return ids[near[:, 0], near[:, 1], near[:, 2]]


def seg(P, a, b):
    d = b - a
    L = np.linalg.norm(d)
    t = ((P - a) @ d) / (L * L)
    q = a + np.clip(t, 0, 1)[:, None] * d
    return np.linalg.norm(P - q, axis=1), t, L


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


CADEIAS = {
    "tronco": ("Hips", "Spine02", "Spine01", "Spine", "neck", "Head"),
    "braco.E": ("LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand"),
    "braco.D": ("RightShoulder", "RightArm", "RightForeArm", "RightHand"),
    "perna.E": ("LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase"),
    "perna.D": ("RightUpLeg", "RightLeg", "RightFoot", "RightToeBase"),
}


def separar_por_fatias(M, V, solido, lo, h, corpo, por_nome, esc, rampa=0.08, modo="antigo"):
    """Separação anatômica: em cada fatia horizontal do volume, abaixo da axila o tronco e os braços são pedaços
    separados (e abaixo da virilha, as duas pernas). Vértice no pedaço do tronco não pode seguir o braço; no pedaço
    de uma perna, nem a outra perna nem o braço. Perto da altura em que os pedaços se juntam (axila, virilha) a
    proibição entra em rampa, para a junta não virar degrau."""
    fino = ndimage.binary_erosion(solido, iterations=1)       # volta a casca para o lugar (o fechamento engordou)
    _, perto = ndimage.distance_transform_edt(~fino, return_indices=True)
    nz = fino.shape[2]
    rot = np.zeros(fino.shape, np.int32)
    for k in range(nz):
        lab, n = ndimage.label(fino[:, :, k], structure=np.ones((3, 3), bool))
        rot[:, :, k] = np.where(lab > 0, lab + k * 10000, 0)
    # que pedaço cada cadeia atravessa em cada fatia
    passa = {c: {} for c in CADEIAS}
    for c, ossos in CADEIAS.items():
        for n in ossos:
            if n not in por_nome:
                continue
            a, b = np.array(por_nome[n]["cabeca"]), np.array(por_nome[n]["cauda"])
            L = np.linalg.norm(b - a)
            pts = a + np.linspace(0, 1, int(np.ceil(L / (0.3 * h))) + 2)[:, None] * (b - a)
            idx = np.clip(np.floor((pts - lo) / h).astype(int), 0, np.array(fino.shape) - 1)
            near = perto[:, idx[:, 0], idx[:, 1], idx[:, 2]].T
            for (i, j, k) in near:
                r = rot[i, j, k]
                if r:
                    passa[c].setdefault(k, set()).add(r)
    # altura em que tronco e braço (ou as duas pernas) se separam
    def separados(c1, c2, k):
        a, b = passa[c1].get(k, set()), passa[c2].get(k, set())
        return bool(a) and bool(b) and not (a & b)

    def z_da_fatia(k):
        return lo[2] + (k + 0.5) * h
    juncao = {}
    for c in ("braco.E", "braco.D"):
        ks = [k for k in passa[c] if separados("tronco", c, k)]
        juncao[c] = z_da_fatia(max(ks)) if ks else None
    ks = [k for k in passa["perna.E"] if separados("perna.E", "perna.D", k)]
    juncao["perna"] = z_da_fatia(max(ks)) if ks else None
    # pedaço de cada vértice
    idx = np.clip(np.floor((V - lo) / h).astype(int), 0, np.array(fino.shape) - 1)
    near = perto[:, idx[:, 0], idx[:, 1], idx[:, 2]].T
    kv = near[:, 2]
    rv = rot[near[:, 0], near[:, 1], near[:, 2]]
    ic = {n: k for k, n in enumerate(corpo)}
    col = {c: [ic[n] for n in ossos if n in ic] for c, ossos in CADEIAS.items()}
    F = {c: np.zeros(len(V)) for c in CADEIAS}
    proibidos = 0
    for vi in range(len(V)):
        k, r = kv[vi], rv[vi]
        if not r:
            continue
        dono = [c for c in CADEIAS if r in passa[c].get(k, ())]
        if not dono:
            continue                               # pedaço sem eixo (dedos, aba solta): fica com a distância
        for c in CADEIAS:
            if c in dono:
                continue
            if c.startswith("perna") and dono == ["tronco"]:
                continue                           # a pelve divide com as coxas (vinco da virilha, cinto)
            # quanto abaixo da junção (axila / virilha) o vértice está: perto dela a proibição entra devagar
            if c.startswith("braco"):
                zj = juncao.get(c)
            elif c.startswith("perna") and any(d.startswith("perna") for d in dono):
                zj = juncao.get("perna")
            else:
                zj = None
            f = 1.0 if zj is None else float(np.clip((zj - V[vi, 2]) / (rampa * esc), 0, 1))
            if f <= 0:
                continue
            M[vi, col[c]] += 0.5 * esc * f        # 50 cm (proporcional): na prática some
            F[c][vi] = max(F[c][vi], f)
            proibidos += 1
    # acima da axila os pedaços se juntam: a fronteira é a linha do vão da axila até a junta do ombro; o que fica
    # para dentro dela é tronco (o braço não leva), o que fica para fora é braço (a coluna não leva)
    for c, sinal, ombro in (("braco.E", 1, "LeftArm"), ("braco.D", -1, "RightArm")):
        zj = juncao.get(c)
        if zj is None or ombro not in por_nome:
            continue
        k = int((zj - lo[2]) / h)
        rt, rb = passa["tronco"].get(k, set()), passa[c].get(k, set())
        if not rt or not rb:
            continue
        xs_t = lo[0] + (np.argwhere(np.isin(rot[:, :, k], list(rt)))[:, 0] + 0.5) * h
        xs_b = lo[0] + (np.argwhere(np.isin(rot[:, :, k], list(rb)))[:, 0] + 0.5) * h
        x_vao = 0.5 * ((xs_t.max() if sinal > 0 else xs_t.min()) + (xs_b.min() if sinal > 0 else xs_b.max()))
        a = np.array(por_nome[ombro]["cabeca"])
        z0, z1 = zj, a[2]
        faixa = (V[:, 2] >= z0) & (V[:, 2] <= z1 + 0.02 * esc)
        u = np.clip((V[:, 2] - z0) / max(z1 - z0, 1e-3), 0, 1)
        x_fr = x_vao + (a[0] - x_vao) * u
        dentro = sinal * (x_fr - V[:, 0])           # > 0: para dentro da fronteira (tronco)
        larg = 0.05 * esc
        # degradê: logo abaixo da axila o lado do tronco ainda divide com o braço; 13 cm abaixo do ombro, não mais
        fundo = suave(z1 - 0.08 * esc, z1 - 0.20 * esc, V[:, 2])
        f_tronco = np.clip(dentro / larg, 0, 1) * faixa * fundo
        f_braco = np.clip(-dentro / (0.02 * esc), 0, 1) * faixa
        braco = [ic[n] for n in CADEIAS[c][1:] if n in ic]     # braço, antebraço, mão (a clavícula tem regra própria)
        tronco = [ic[n] for n in CADEIAS["tronco"][:4] if n in ic]
        M[:, braco] += (0.5 * esc * f_tronco)[:, None]
        M[:, tronco] += (0.5 * esc * f_braco)[:, None]
        F[c + ":sem_clav"] = np.maximum(F.get(c + ":sem_clav", 0), f_tronco)
        print(f"[volume] axila {c}: vão em x {x_vao:.3f} (z {zj:.2f}) até o ombro x {a[0]:.3f} (z {z1:.2f}); "
              f"{int((f_tronco > 0.5).sum())} vértices do tronco sem braço, {int((f_braco > 0.5).sum())} do braço sem coluna")
    # pernas: abaixo da junta do quadril, a perna de um lado não leva o que está do outro lado da linha do meio
    # (só no modo "volume": nos pesos antigos a virilha já divide liso, e a linha dura rasgava no chute)
    if modo == "volume" and "LeftUpLeg" in por_nome and "RightUpLeg" in por_nome:
        xm = 0.5 * (por_nome["LeftUpLeg"]["cabeca"][0] + por_nome["RightUpLeg"]["cabeca"][0])
        zq = max(por_nome["LeftUpLeg"]["cabeca"][2], por_nome["RightUpLeg"]["cabeca"][2])
        baixo = V[:, 2] < zq
        larg = 0.01 * esc
        for c, sinal in (("perna.E", 1), ("perna.D", -1)):
            outro_lado = np.clip(-sinal * (V[:, 0] - xm) / larg, 0, 1) * baixo
            M[:, col[c]] += (0.5 * esc * outro_lado)[:, None]
            F[c] = np.maximum(F[c], outro_lado)
    zs = ", ".join(f"{c} {z:.2f}" for c, z in juncao.items() if z is not None)
    print(f"[volume] fatias: junções em z ({zs}); {proibidos} pares vértice-cadeia proibidos")
    return M, F


def cirurgia(W_old, nomes_g, W_vol, corpo, F, V, kd, pares):
    """Pesos antigos (Meshy + mãos marcadas) como base: são lisos e funcionam onde não há roupa solta. Só se tira
    o peso que a separação anatômica proíbe (braço no lado do tronco, xale, casaco; perna do outro lado) e ele vai
    para os ossos permitidos na proporção dos pesos pelo volume. Depois, suaviza só a vizinhança do que mudou."""
    ig = {n: k for k, n in enumerate(nomes_g)}
    ic = {n: k for k, n in enumerate(corpo)}
    Wb = np.zeros((len(V), len(corpo)))
    for n, k in ic.items():
        if n in ig:
            Wb[:, k] = W_old[:, ig[n]]
        if n.endswith("Hand"):                    # a mão antiga inclui os dedos
            L = n[:-4]
            for m, j in ig.items():
                if m.startswith(L + "Hand") and e_dedo(m):
                    Wb[:, k] += W_old[:, j]
    tot = Wb.sum(1, keepdims=True)
    Wb = np.where(tot > 1e-6, Wb / np.maximum(tot, 1e-9), W_vol)
    if F is None:                                 # variante "só giro": os pesos antigos como estão
        print("[volume] sem cirurgia: pesos antigos mantidos (só os ossos de giro e as juntas espelhadas)")
        return Wb
    proib = np.zeros_like(Wb)
    for c, ossos in CADEIAS.items():
        for n in ossos:
            if n in ic:
                proib[:, ic[n]] = np.maximum(proib[:, ic[n]], F[c])
    for c in ("braco.E", "braco.D"):
        f = F.get(c + ":sem_clav")
        if f is not None:
            for n in CADEIAS[c][1:]:
                if n in ic:
                    proib[:, ic[n]] = np.maximum(proib[:, ic[n]], f)
    tirado = (Wb * proib).sum(1)
    Wn = Wb * (1 - proib)
    destino = W_vol * (1 - proib)
    sd = destino.sum(1, keepdims=True)
    destino = np.where(sd > 1e-6, destino / np.maximum(sd, 1e-9), 0)
    Wn += destino * tirado[:, None]
    mudou = np.abs(Wn - Wb).sum(1) > 0.05
    # suaviza a vizinhança do que mudou (3 passadas)
    zona = mudou.copy()
    for _ in range(2):
        z2 = zona.copy()
        z2[pares[:, 0]] |= zona[pares[:, 1]]
        z2[pares[:, 1]] |= zona[pares[:, 0]]
        zona = z2
    for _ in range(3):
        acc = Wn.copy()
        cnt = np.ones(len(V))
        np.add.at(acc, pares[:, 0], Wn[pares[:, 1]])
        np.add.at(acc, pares[:, 1], Wn[pares[:, 0]])
        np.add.at(cnt, pares[:, 0], 1)
        np.add.at(cnt, pares[:, 1], 1)
        Wn = np.where(zona[:, None], acc / cnt[:, None], Wn)
    print(f"[volume] cirurgia nos pesos antigos: {int(mudou.sum())} vértices mudaram "
          f"(peso proibido tirado: {tirado.sum():.0f} vértices-equivalente)")
    return Wn


def calcular(dados, cfg):
    V = dados["V"].astype(np.float64)
    T = dados["T"].astype(np.int64)
    nomes_g = list(dados["grupos"])
    W_old = dados["W"].astype(np.float64)
    ossos = json.loads(str(dados["ossos"]))
    H = float(V[:, 2].max() - V[:, 2].min())
    esc = H / 1.75
    h = H / 150
    por_nome = {o["nome"]: o for o in ossos}
    corpo = [o["nome"] for o in ossos if o["deforma"] and not e_dedo(o["nome"]) and o["nome"] not in FORA
             and "Twist" not in o["nome"]]
    print(f"[volume] {len(V)} vértices, altura {H:.2f} m, voxel {h * 100:.1f} cm, {len(corpo)} ossos do corpo")
    solido, lo, dims = voxelizar(V, T, h)
    G, ids, sidx = grafo(solido, h)
    _, perto = ndimage.distance_transform_edt(~solido, return_indices=True)
    print(f"[volume] {solido.sum()} voxels sólidos de {np.prod(dims)}; grafo com {G.nnz} arestas")
    nv = no_de(V, lo, h, ids, perto)
    centro_v = lo + (sidx[nv] + 0.5) * h
    resto = np.linalg.norm(V - centro_v, axis=1)
    M = np.full((len(V), len(corpo)), np.inf)
    E = np.zeros((len(V), len(corpo)))
    Mz = np.full((len(V), len(corpo)), np.inf)      # métrica do tronco: altura ao longo da coluna
    filhos = {n: [o["nome"] for o in ossos if o["pai"] == n and o["nome"] in corpo] for n in corpo}
    beta = cfg.get("beta", 1.3)
    for k, n in enumerate(corpo):
        o = por_nome[n]
        a, b = np.array(o["cabeca"]), np.array(o["cauda"])
        L = np.linalg.norm(b - a)
        npts = int(np.ceil(L / (0.4 * h))) + 1
        pts = a + np.linspace(0, 1, npts)[:, None] * (b - a)
        sem = np.unique(no_de(pts, lo, h, ids, perto))
        dist = dijkstra(G, directed=False, indices=sem, min_only=True, limit=0.9 * H)
        g = dist[nv] + resto
        e, t, _ = seg(V, a, b)
        E[:, k] = e
        g = np.minimum(g, 2.0 * e + 2 * h)          # pedaço solto (óculos, fita): sem caminho por dentro, vale a
        #                                             distância reta (o dobro, para o ar continuar pior que o corpo)
        if n in TRONCO:
            z = V[:, 2]
            Mz[:, k] = np.maximum(0, np.maximum(a[2] - z, z - b[2]))
        pen = np.zeros(len(V))
        pai = o["pai"]
        if pai in por_nome and pai in corpo and n != "Head":
            # lado da junta: atrás do plano da cabeça do osso, no sentido (cabeça do pai -> cabeça deste)
            nrm = a - np.array(por_nome[pai]["cabeca"])
            if np.linalg.norm(nrm) > 1e-4:
                nrm /= np.linalg.norm(nrm)
                pen += np.maximum(0, -((V - a) @ nrm))
        if "Shoulder" in n:                         # clavícula: abaixo da linha do ombro é peito/costas
            pen += np.maximum(0, (a[2] - 0.035 * esc) - V[:, 2])
        if len(filhos[n]) == 1:                     # além da junta do filho único (cotovelo, joelho, punho...)
            c = np.array(por_nome[filhos[n][0]]["cabeca"])
            nrm = c - a
            nrm /= np.linalg.norm(nrm)
            pen += np.maximum(0, (V - c) @ nrm)
        M[:, k] = g + beta * pen
    M, F = separar_por_fatias(M, V, solido, lo, h, corpo, por_nome, esc, modo=cfg.get("base", "antigo"))
    melhor = M.argmin(1)
    Mmin = M[np.arange(len(V)), melhor]
    e_best = E[np.arange(len(V)), melhor]
    sig = np.clip(0.30 * e_best, 0.008 * esc, 0.035 * esc)
    Wc = np.exp(-(M - Mmin[:, None]) / sig[:, None])
    Wc[~np.isfinite(Wc)] = 0
    # só mistura com os parentes do osso principal (pai e filhos; na coluna, avô e neto também): o braço não
    # entra no meio do peito, a clavícula não desce na barriga, o quadril não sobe no peito
    ic0 = {n: k for k, n in enumerate(corpo)}
    parentes = np.zeros((len(corpo), len(corpo)), bool)
    for k, n in enumerate(corpo):
        parentes[k, k] = True
        p = por_nome[n]["pai"]
        if p in ic0:
            parentes[k, ic0[p]] = parentes[ic0[p], k] = True
            pp = por_nome[p]["pai"]
            if n in TRONCO and p in TRONCO and pp in ic0 and pp in TRONCO:
                parentes[k, ic0[pp]] = parentes[ic0[pp], k] = True
    Wc *= parentes[melhor]
    # no tronco o peso segue a altura (o tronco é grosso e os ossos da coluna são curtos: pela distância 3D o peito
    # ficava com cinco ossos)
    no_tronco = np.isin(melhor, [ic0[n] for n in TRONCO if n in ic0])
    if no_tronco.any():
        it = [ic0[n] for n in TRONCO if n in ic0]
        comp = np.array([np.linalg.norm(np.array(por_nome[corpo[k]]["cauda"]) - np.array(por_nome[corpo[k]]["cabeca"]))
                         for k in it])
        sz = max(0.45 * float(np.median(comp)), 0.02 * esc)
        Wt = np.exp(-Mz[np.ix_(no_tronco, it)] / sz) * parentes[melhor[no_tronco]][:, it]
        Wc[np.ix_(no_tronco, it)] = Wt
    # até 4 ossos, sem migalha
    ordem = np.argsort(-Wc, 1)
    corte = np.zeros_like(Wc, bool)
    np.put_along_axis(corte, ordem[:, :4], True, 1)
    Wc = np.where(corte & (Wc > 0.02), Wc, 0)
    Wc /= Wc.sum(1, keepdims=True)
    # suaviza no espaço (pedaços soltos da malha do Tripo pegam o mesmo peso dos vizinhos)
    kd = cKDTree(V)
    pares = kd.query_pairs(1.5 * h, output_type="ndarray")
    for _ in range(3):
        acc = Wc.copy()
        cnt = np.ones(len(V))
        np.add.at(acc, pares[:, 0], Wc[pares[:, 1]])
        np.add.at(acc, pares[:, 1], Wc[pares[:, 0]])
        np.add.at(cnt, pares[:, 0], 1)
        np.add.at(cnt, pares[:, 1], 1)
        Wc = acc / cnt[:, None]
    ic = {n: k for k, n in enumerate(corpo)}
    zs = {n: np.array(por_nome[n]["cabeca"]) for n in corpo}
    if cfg.get("base", "antigo") == "antigo":
        Wc = cirurgia(W_old, nomes_g, Wc, corpo, F if cfg.get("cirurgia", True) else None, V, kd, pares)

    # barba (config): na frente do pescoço, longe do eixo, dentro da largura da barba -> cabeça; perto do queixo
    # vai inteira, na ponta (sobre o peito) só em parte (a barba dobra no queixo)
    bc = cfg.get("barba")
    if bc and "neck" in ic and "Head" in ic:
        a, b = zs["neck"], zs["Head"]
        e, t, _ = seg(V, a, b)
        frente = -(V[:, 1] - a[1])                      # o personagem olha para -Y
        z0 = V[:, 2].min() + bc["z_min"] * H
        meia = bc.get("meia_largura", 0.10) * esc
        faixa = (V[:, 2] > z0) & (V[:, 2] < b[2] + 0.03 * esc) & (np.abs(V[:, 0] - a[0]) < meia)
        perto_eixo = (V[:, 2] > a[2]) & (V[:, 2] < b[2]) & (np.abs(V[:, 0] - a[0]) < 0.12 * esc)
        r_pesc = np.percentile(e[perto_eixo], 15) if perto_eixo.any() else 0.05 * esc
        barba = faixa & (frente > 0.5 * r_pesc) & (e > 1.3 * r_pesc)
        if barba.any():
            fr = suave(1.3 * r_pesc, 1.8 * r_pesc, e[barba])
            fr *= 0.35 + 0.65 * suave(z0, z0 + 0.6 * (b[2] - z0), V[barba, 2])
            fr *= suave(meia, 0.7 * meia, np.abs(V[barba, 0] - a[0]))
            alvo = np.zeros(len(corpo))
            alvo[ic["Head"]] = 1.0
            Wc[barba] = Wc[barba] * (1 - fr[:, None]) + alvo * fr[:, None]
            print(f"[volume] barba: {int((fr > 0.3).sum())} vértices na frente do pescoço vão com a cabeça "
                  f"(raio do pescoço {r_pesc * 100:.1f} cm, de z {z0:.2f} para cima)")

    # roupa solta: saia / aba de casaco entre o quadril e a barra -> quadril, com uma fração da perna
    for chave in ("saia", "casaco"):
        rc = cfg.get(chave)
        if not rc:
            continue
        z_q = zs["Hips"][2]
        z_barra = V[:, 2].min() + rc["barra"] * H
        pernas = [ic[n] for n in corpo if "UpLeg" in n or n.endswith("Leg")]
        eixo = []
        for lado in ("Left", "Right"):
            for n in (lado + "UpLeg", lado + "Leg"):
                o = por_nome[n]
                eixo.append(seg(V, np.array(o["cabeca"]), np.array(o["cauda"]))[0])
        d_perna = np.min(eixo, 0)
        zona = (V[:, 2] > z_barra) & (V[:, 2] < z_q)
        if chave == "casaco":
            # raio da coxa em cada altura: a parte de dentro das pernas (entre os eixos) é calça, não casaco
            xL = np.array(por_nome["LeftUpLeg"]["cabeca"])[0]
            xR = np.array(por_nome["RightUpLeg"]["cabeca"])[0]
            meio, sep = (xL + xR) / 2, abs(xL - xR)
            dentro = zona & (np.abs(V[:, 0] - meio) < 0.3 * sep)
            zb = np.arange(z_barra - 0.15 * esc, z_q + 0.04, 0.04 * esc)
            rz = []
            for z1 in zb:
                sel = dentro & (np.abs(V[:, 2] - z1) < 0.03 * esc)
                rz.append(np.percentile(d_perna[sel], 30) if sel.sum() > 10 else np.nan)
            rz = np.array(rz)
            ok = np.isfinite(rz)
            if ok.sum() == 0:
                rz = np.full(len(zb), 0.07 * esc)
            else:
                rz = np.interp(zb, zb[ok], rz[ok])
            r_core = np.interp(V[:, 2], zb, rz) * rc.get("folga", 1.2)
            solto = suave(r_core, 1.3 * r_core, d_perna)
            r_core = float(np.median(rz))
        else:
            r_core = 0.0
            solto = np.ones(len(V))
        alt = np.clip((V[:, 2] - z_barra) / max(z_q - z_barra, 1e-3), 0, 1)
        if rc.get("perfil") == "quadratico":
            # a perna puxa a barra, mas no joelho já quase não (a reta esticava a saia no joelho a cada passo)
            f = rc.get("perna_cintura", 0.12) + (rc.get("perna_barra", 0.40) - rc.get("perna_cintura", 0.12)) * (1 - alt) ** 2
        else:
            f = rc.get("perna_barra", 0.45) * (1 - alt) + rc.get("perna_cintura", 0.15) * alt
        tira_frac = (1 - f) * solto * zona
        tira = Wc[:, pernas] * tira_frac[:, None]
        Wc[:, pernas] -= tira
        Wc[:, ic["Hips"]] += tira.sum(1)
        print(f"[volume] {chave}: {int((tira_frac > 0.05).sum())} vértices entre a barra (z {z_barra:.2f}) e o "
              f"quadril passam peso da perna para o quadril (raio da perna {r_core * 100:.1f} cm)")

    # xale (config, pela cor da textura): a parte que pende na frente segue o peito e o quadril, não o antebraço
    # nem a mão (mão na cintura puxava a ponta do xale através do pulso); perto do braço de cima ele ainda segue o
    # braço (o xale cai por cima do ombro)
    xc = cfg.get("xale")
    if xc and "cor" in dados.files:
        cor = dados["cor"].astype(np.float64)
        mx, mn = cor.max(1), cor.min(1)
        sat = (mx - mn) / np.maximum(mx, 1e-6)
        r_, g_, b_ = cor.T
        dlt = np.maximum(mx - mn, 1e-6)
        mat = np.where(mx == r_, ((g_ - b_) / dlt) % 6, np.where(mx == g_, (b_ - r_) / dlt + 2, (r_ - g_) / dlt + 4)) * 60
        mat = np.where(mat > 180, mat - 360, mat)
        zrel = (V[:, 2] - V[:, 2].min()) / H
        e_xale = ((np.abs(mat - xc.get("matiz", 0.0)) < xc.get("matiz_tol", 14)) & (sat > xc.get("sat_min", 0.65))
                  & (mx > xc.get("val_min", 0.15)) & (mx < xc.get("val_max", 0.7))
                  & (zrel > xc.get("z_min", 0.44)) & (zrel < xc.get("z_max", 0.89)))
        for L in ("Left", "Right"):                    # pele da mão com a mesma cor (unha, dobra) não é xale
            if L + "Hand" in por_nome:
                o = por_nome[L + "Hand"]
                dm, _, _ = seg(V, np.array(o["cabeca"]), np.array(o["cauda"]))
                e_xale &= dm > 0.05 * esc
        abaixo = [ic[n] for n in corpo if any(k in n for k in ("ForeArm", "Hand"))]
        cima = {L: ic[L + "Arm"] for L in ("Left", "Right") if L + "Arm" in ic}
        tronco = [ic[n] for n in TRONCO if n in ic]
        nV = len(V)
        # fração do peso de braço que sai, por vértice: antebraço/mão inteiro; braço de cima conforme a distância
        # ao osso (o xale que cai por cima do ombro ainda segue o braço) e tudo abaixo do cotovelo
        f_baixo = e_xale.astype(np.float64)
        f_cima = {}
        for L, kb in cima.items():
            o = por_nome[L + "Arm"]
            a, b = np.array(o["cabeca"]), np.array(o["cauda"])
            d, _, _ = seg(V, a, b)
            raio = xc.get("raio_braco", 0.07) * esc
            fr = suave(raio, 1.6 * raio, d)
            fr = np.maximum(fr, suave(b[2] + 0.02 * esc, b[2] - 0.04 * esc, V[:, 2]))   # abaixo do cotovelo
            f_cima[L] = fr * e_xale
        # o xale é a mesma superfície da manga: na emenda com pele/manga que segue o braço ele continua seguindo o
        # braço e passa para o tronco aos poucos (rampa de 6 cm pela malha); sem isso a emenda rasgava
        Ei = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], 0), 1), axis=0)
        Lw = np.linalg.norm(V[Ei[:, 0]] - V[Ei[:, 1]], axis=1) + 1e-9
        Gm = sparse.coo_matrix((np.r_[Lw, Lw], (np.r_[Ei[:, 0], Ei[:, 1]], np.r_[Ei[:, 1], Ei[:, 0]])),
                               shape=(nV, nV)).tocsr()
        braco_tot = Wc[:, abaixo].sum(1) + sum(Wc[:, kb] for kb in cima.values())
        ancora = ~e_xale & (braco_tot > 0.15)
        R = xc.get("rampa", 0.06) * esc
        if ancora.any():
            dist = dijkstra(Gm, indices=np.nonzero(ancora)[0], min_only=True, limit=R)
            rampa = suave(0.005 * esc, R, np.minimum(dist, R))
        else:
            rampa = np.ones(nV)
        # alisa as frações dentro do xale (vizinhos do xale e da emenda; a emenda fica em 0)
        Ab = sparse.coo_matrix((np.ones(2 * len(Ei)), (np.r_[Ei[:, 0], Ei[:, 1]], np.r_[Ei[:, 1], Ei[:, 0]])),
                               shape=(nV, nV)).tocsr()
        conta = (e_xale | ancora).astype(np.float64)
        def alisar(f, it=8):
            f = f * rampa * e_xale
            for _ in range(it):
                viz = Ab @ (f * conta)
                nviz = Ab @ conta
                media = np.where(nviz > 0, viz / np.maximum(nviz, 1e-9), f)
                f = np.where(e_xale, 0.5 * f + 0.5 * media, 0.0)
            return np.clip(f, 0, 1)
        # só abaixo de uma altura (a parte que pende), passando aos poucos
        if "z_teto" in xc:
            zt0, zt1 = xc["z_teto"]
            teto = suave(zt1, zt0, zrel)
            f_baixo = f_baixo * teto
            f_cima = {L: f * teto for L, f in f_cima.items()}
        it_al = xc.get("alisar", 8)
        f_baixo = alisar(f_baixo, it_al)
        f_cima = {L: alisar(f, it_al) for L, f in f_cima.items()}
        Wx = Wc.copy()
        tira = (Wx[:, abaixo] * f_baixo[:, None]).sum(1)
        Wx[:, abaixo] *= (1 - f_baixo)[:, None]
        for L, kb in cima.items():
            sai = Wx[:, kb] * f_cima[L]
            Wx[:, kb] -= sai
            tira += sai
        # o que saiu vai para o tronco, na proporção do tronco que o vértice já tinha (senão, peito/quadril pela altura)
        wt = Wx[:, tronco]
        st = wt.sum(1)
        z_cint = zs["Spine01"][2] if "Spine01" in ic else zs["Hips"][2]
        padrao = np.zeros((len(V), len(tronco)))
        k_peito = tronco.index(ic["Spine02"]) if "Spine02" in ic else 0
        k_quad = tronco.index(ic["Hips"]) if "Hips" in ic else 0
        acima = V[:, 2] > z_cint
        padrao[acima, k_peito] = 1.0
        padrao[~acima, k_quad] = 1.0
        prop = np.where((st > 1e-6)[:, None], wt / np.maximum(st, 1e-9)[:, None], padrao)
        Wx[:, tronco] += prop * tira[:, None]
        Wc = Wx
        print(f"[volume] xale: {int(e_xale.sum())} vértices pela cor; {int((tira > 0.05).sum())} passam peso do "
              f"braço para o tronco (total {tira.sum():.0f}); emenda com o braço: {int(ancora.sum())} vértices")

    # saída: grupos antigos (com os dedos) + giro
    saida = list(dict.fromkeys(nomes_g + corpo + [f"{L}{p}Twist" for L in ("Left", "Right")
                                                     for p in ("ForeArm", "Arm")]))
    io = {n: k for k, n in enumerate(saida)}
    W = np.zeros((len(V), len(saida)))
    for n in corpo:
        W[:, io[n]] = Wc[:, ic[n]]
    # dedos: a mão nova se divide como a antiga (mão + dedos)
    ig = {n: k for k, n in enumerate(nomes_g)}
    for L in ("Left", "Right"):
        grupo = [n for n in nomes_g if n == L + "Hand" or (n.startswith(L + "Hand") and e_dedo(n))]
        if not grupo:
            continue
        Wo = W_old[:, [ig[n] for n in grupo]]
        tot = Wo.sum(1)
        tem = tot > 1e-4
        mao = W[:, io[L + "Hand"]].copy()
        for j, n in enumerate(grupo):
            W[tem, io[n]] = mao[tem] * Wo[tem, j] / tot[tem]
    # giro: antebraço (metade do pulso) e braço (metade do ombro)
    for L in ("Left", "Right"):
        for parte, rampa in (("ForeArm", (0.15, 0.95, False)), ("Arm", (0.10, 0.75, True))):
            n = L + parte
            o = por_nome[n]
            _, t, _ = seg(V, np.array(o["cabeca"]), np.array(o["cauda"]))
            s = suave(rampa[0], rampa[1], t)
            if rampa[2]:
                s = 1 - s
            w = W[:, io[n]]
            W[:, io[n + "Twist"]] = w * s
            W[:, io[n]] = w * (1 - s)
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    sem = (W.sum(1) < 0.5).sum()
    print(f"[volume] pronto: {len(saida)} grupos, {sem} vértices sem peso")
    return saida, W.astype(np.float32)


if __name__ == "__main__":
    np.seterr(all="ignore")                     # o BLAS do macOS avisa à toa no matmul
    dados = np.load(sys.argv[1], allow_pickle=False)
    cfg = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {}
    saida, W = calcular(dados, cfg)
    np.savez_compressed(sys.argv[2], grupos=np.array(saida), W=W)

"""Passo do meio de pelo_branco.py (python3, fora do Blender: precisa do scipy). Escolhe os vértices do pelo
branco pelo PRÓPRIO DESENHO: cada vértice visível de frente cai num pixel do desenho aprovado (a mesma vista,
afim e fluxo da projeção: base_anim/desenho/<nome>_vista.json, _par.json, _fluxo.npy); onde o desenho é branco
(barba, bigode, cabelo do lado, sobrancelha) é pelo. Os vértices escondidos (as costas das pontas, embaixo da
barba) copiam o vizinho visível mais perto.

    python3 pelo_selecionar.py levi_velho      # lê base_anim/volume/levi_velho_pelo_in.npz, grava _pelo.npz
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

AQUI = Path(__file__).parent
DESENHOS = {"levi_velho": AQUI.parent / "levi" / "elenco" / "apose_velho.png"}


def main(nome):
    d = np.load(AQUI / "base_anim" / "volume" / f"{nome}_pelo_in.npz")
    V = d["V"]
    vi, face_de_loop, tot = d["vi"], d["face_de_loop"], d["tot"]
    q = json.load(open(AQUI / "rosto" / f"{nome}_quadro.json"))
    L, c = q["lado"], np.array(q["centro"])
    vista = json.load(open(AQUI / "base_anim" / "desenho" / f"{nome}_vista.json"))
    par = json.load(open(AQUI / "base_anim" / "desenho" / f"{nome}_par.json"))
    fl = np.load(AQUI / "base_anim" / "desenho" / f"{nome}_fluxo.npy").astype(np.float32)
    des = np.asarray(Image.open(DESENHOS[nome]).convert("RGB")).astype(np.float32) / 255
    W, H = vista["res"]
    ppm = max(W, H) / vista["escala"]
    px = W / 2 + (V[:, 0] - vista["cx"]) * ppm
    py = H / 2 - (V[:, 2] - vista["cz"]) * ppm
    # visível de frente: z-buffer dos vértices numa grade de 4 px (o mais da frente é o de menor y)
    g = 4
    gx = np.clip((px / g).astype(int), 0, W // g - 1)
    gy = np.clip((py / g).astype(int), 0, H // g - 1)
    prof = np.full((H // g, W // g), np.inf)
    np.minimum.at(prof, (gy, gx), V[:, 1])
    prof = ndimage.minimum_filter(prof, size=3)
    vis = V[:, 1] <= prof[gy, gx] + 0.012
    if "N" in d.files:                    # e virado para a frente (a borda do lado da cabeça passava no teste)
        vis &= d["N"][:, 1] < -0.15
    xi = np.clip(px.astype(int), 0, W - 1)
    yi = np.clip(py.astype(int), 0, H - 1)
    A = np.array(par["vista_para_desenho"])
    ux, uy = px + fl[yi, xi, 0], py + fl[yi, xi, 1]
    dx = np.clip((A[0, 0] * ux + A[0, 1] * uy + A[0, 2]).astype(int), 0, des.shape[1] - 1)
    dy = np.clip((A[1, 0] * ux + A[1, 1] * uy + A[1, 2]).astype(int), 0, des.shape[0] - 1)
    # cor do desenho num disquinho (3 px): o branco da barba tem riscos cinza finos no meio
    cd = np.zeros((len(V), 3))
    for ox, oy in ((0, 0), (3, 0), (-3, 0), (0, 3), (0, -3)):
        cd += des[np.clip(dy + oy, 0, des.shape[0] - 1), np.clip(dx + ox, 0, des.shape[1] - 1)]
    cd /= 5
    mx, mn = cd.max(1), cd.min(1)
    sat = (mx - mn) / np.maximum(mx, 1e-6)
    # (o fundo do desenho é um cinza claro parecido com o creme do pelo: na borda da silhueta o vértice pode cair
    # nele; isso só acontece longe da cabeça, e a região abaixo corta: embaixo e atrás é paletó)
    branco_d = (mx > 0.70) & (sat < 0.22)
    rel = (V - c) / L
    regiao = (np.abs(rel[:, 0]) < 0.62) & (rel[:, 2] > -1.05) & (rel[:, 2] < 0.18) & (rel[:, 1] < 0.55)
    regiao &= rel[:, 1] < 0.32            # atrás das orelhas o desenho não mostra (nuca e gola do paletó ficam)
    sem = vis & branco_d & regiao
    # escondidos (e de lado): a classe do visível mais perto (até 4 cm)
    idx_vis = np.nonzero(vis & regiao)[0]
    arv = cKDTree(V[idx_vis])
    esc = np.nonzero(~vis & regiao)[0]
    dist, j = arv.query(V[esc], k=1, distance_upper_bound=0.04)
    ok = np.isfinite(dist)
    sel = sem.copy()
    sel[esc[ok]] = sem[idx_vis[j[ok]]]
    # faces: maioria dos vértices; depois fecha buracos pequenos pela vizinhança
    nf = len(tot)
    fsel = np.bincount(face_de_loop, weights=sel[vi].astype(float), minlength=nf) >= 0.5 * tot
    regiao_f = np.bincount(face_de_loop, weights=regiao[vi].astype(float), minlength=nf) >= 0.5 * tot
    for _ in range(5):
        vs = np.zeros(len(V))
        np.add.at(vs, vi, fsel[face_de_loop].astype(float))
        frac_v = vs / np.maximum(np.bincount(vi, minlength=len(V)), 1)
        f_viz = np.bincount(face_de_loop, weights=frac_v[vi], minlength=nf) / tot
        fsel = (fsel | ((f_viz > 0.5) & regiao_f)) & ~(f_viz < 0.12)
    # frestas entre as pontas (viradas para o lado, longe de um vértice visível): face escura ou cinza encostada no
    # pelo também é pelo (pele não é marrom-escura; o paletó fica abaixo da barba, fora deste corte)
    cor = d["cor"].astype(np.float64)
    cmx, cmn = cor.max(1), cor.min(1)
    csat = (cmx - cmn) / np.maximum(cmx, 1e-6)
    escuro_v = (cmx < 0.42) | (csat < 0.28)
    escuro_f = np.bincount(face_de_loop, weights=escuro_v[vi].astype(float), minlength=nf) >= 0.67 * tot
    # só dentro do contorno da barba visto de frente (fechado ~1 cm) e não atrás dela: o paletó encosta na barba
    # (de lado e atrás) e também é marrom-escuro
    sv = np.zeros(len(V), bool)
    sv[vi[fsel[face_de_loop]]] = True
    cont = np.zeros((H // g, W // g), bool)
    cont[gy[sv], gx[sv]] = True
    cont = ndimage.binary_fill_holes(ndimage.binary_closing(cont, iterations=3))
    cont = ndimage.binary_erosion(cont, iterations=1)
    fundo_b = np.full((H // g, W // g), -np.inf)
    np.maximum.at(fundo_b, (gy[sv], gx[sv]), V[sv, 1])
    fundo_b = ndimage.maximum_filter(fundo_b, size=5)
    dentro_v = cont[gy, gx] & (V[:, 1] <= fundo_b[gy, gx] + 0.01)
    dentro_f = np.bincount(face_de_loop, weights=dentro_v[vi].astype(float), minlength=nf) >= tot - 0.01
    for _ in range(4):
        vs = np.zeros(len(V), bool)
        vs[vi[fsel[face_de_loop]]] = True
        toca = np.bincount(face_de_loop, weights=vs[vi].astype(float), minlength=nf) > 0
        fsel = fsel | (toca & escuro_f & regiao_f & dentro_f)
    sel = sel | np.isin(np.arange(len(V)), vi[fsel[face_de_loop]])
    # alisar só barba/bigode e o cabelo do lado (a sobrancelha é desenho da pele, não ponta)
    alisar = sel & ((rel[:, 2] < -0.16) | (np.abs(rel[:, 0]) > 0.26))
    np.savez_compressed(AQUI / "base_anim" / "volume" / f"{nome}_pelo.npz", sel=sel, fsel=fsel, alisar=alisar,
                        branco_d=branco_d, vis=vis)
    print(f"[pelo] {nome}: {int(vis.sum())} visíveis de frente, {int(sem.sum())} brancos no desenho, "
          f"{int(sel.sum())} vértices de pelo ({int(alisar.sum())} para alisar), {int(fsel.sum())} faces")


if __name__ == "__main__":
    main(sys.argv[1])

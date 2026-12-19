"""Matarazzo 27 inteiro no Blender: cabeça e corpo modelados por blocos, detalhes grudados na pele,
barba/rubor/raspado em textura, colete por região, partes rígidas presas num esqueleto para posar.
/Applications/Blender.app/Contents/MacOS/Blender -b -P matarazzo_bl.py -- <pasta_saida>
Gera corpo_0..3.png (frente, 3/4, perfil, costas) e rosto_0..2.png (closes)."""
import math
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import kit_blender as K  # noqa: E402

TEX = os.path.join(AQUI, "texturas")
PELE, PELE_SOMBRA = "#e98b96", "#d27682"
CREME, CREME_SOMBRA = "#f3e4c3", "#d8c6a2"
OCRE, OCRE_SOMBRA = "#c3ab31", "#a38f22"
CALCA, CALCA_SOMBRA = "#2d3e60", "#24324e"
TOMATE, TOMATE_SOMBRA = "#c8553f", "#a8452f"
SAPATO = "#1c1412"
BRANCO_OLHO, PRETO, BIGODE = "#c8d2e6", "#141016", "#3b2a22"


def materiais():
    m = dict(
        pele=K.material_desenho("pele", PELE, PELE_SOMBRA),
        pele_sombra=K.material_desenho("pele_sombra", PELE_SOMBRA, "#b9636f"),
        rosto=K.material_marcado("rosto", PELE, PELE_SOMBRA, [
            (os.path.join(TEX, "couro_marcas.png"), "cilindro", False),
            (os.path.join(TEX, "rosto_marcas.png"), "frente", True)]),
        creme=K.material_desenho("creme", CREME, CREME_SOMBRA),
        creme_tronco=K.material_marcado("creme_tronco", CREME, CREME_SOMBRA, [(os.path.join(TEX, "tronco_dobras.png"), "dobras", False)]),
        creme_manga=K.material_marcado("creme_manga", CREME, CREME_SOMBRA, [(os.path.join(TEX, "manga_dobras.png"), "dobras", False)]),
        ocre_colete=K.material_marcado("ocre_colete", OCRE, OCRE_SOMBRA, [(os.path.join(TEX, "tronco_dobras.png"), "dobras", False)]),
        calca_dobras=K.material_marcado("calca_dobras", CALCA, CALCA_SOMBRA, [(os.path.join(TEX, "calca_dobras.png"), "dobras", False)]),
        punho=K.material_desenho("punho", CREME_SOMBRA, "#c2b08c"),
        ocre=K.material_desenho("ocre", OCRE, OCRE_SOMBRA),
        calca=K.material_desenho("calca", CALCA, CALCA_SOMBRA),
        tomate=K.material_desenho("tomate", TOMATE, TOMATE_SOMBRA),
        sapato=K.material_desenho("sapato", SAPATO, "#0d0909"),
        branco=K.material_desenho("branco", BRANCO_OLHO),
        preto=K.material_desenho("preto", PRETO),
        bigode=K.material_desenho("bigode", BIGODE),
        botao=K.material_desenho("botao", "#533f3e"),
        sola=K.material_desenho("sola", "#533f3e", "#3d2e2d"),
    )
    return m


def cabeca(m):
    blocos = [
        ("e", (0, 0.06, 0.48), (0.76, 0.84, 0.98)),
        ("e", (0, -0.36, 0.06), (0.52, 0.34, 0.56)),
        ("e", (0, -0.55, 0.30), (0.54, 0.14, 0.11)),
        ("e", (-0.36, -0.44, -0.06), (0.17, 0.15, 0.13)), ("e", (0.36, -0.44, -0.06), (0.17, 0.15, 0.13)),
        ("e", (0, -0.20, -0.40), (0.54, 0.46, 0.42)),
        ("e", (-0.46, -0.06, -0.44), (0.16, 0.20, 0.22)), ("e", (0.46, -0.06, -0.44), (0.16, 0.20, 0.22)),
        ("e", (0, -0.47, -0.80), (0.25, 0.19, 0.17)),
        ("e", (0, -0.58, -0.55), (0.19, 0.08, 0.07)),
        ("c", (0, -0.64, 0.24), (0, -0.92, -0.22), 0.085, 0.10),
        ("e", (0, -0.84, 0.03), (0.09, 0.07, 0.09)),
        ("e", (0, -0.98, -0.28), (0.13, 0.12, 0.12)),
        ("e", (-0.12, -0.86, -0.33), (0.08, 0.07, 0.06)), ("e", (0.12, -0.86, -0.33), (0.08, 0.07, 0.06)),
        ("c", (0, 0.10, -0.55), (0, 0.14, -1.50), 0.42, 0.47),            # pescoço grosso
    ]
    cab = K.esculpir("cabeca", blocos, voxel=0.03, alisar=0.6, passos=14)
    K.uv_frente(cab)
    K.uv_cilindro(cab)
    K.vestir(cab, m["rosto"])
    det = []
    for x in (-0.22, 0.22):
        s = 1 if x > 0 else -1
        det += [K.grudar(f"olho{s}", cab, x, 0.12, (0.115, 0.05, 0.07), m["branco"], recuo=-0.012),
                K.grudar(f"pupila{s}", cab, x + 0.006 * s, 0.128, (0.026, 0.014, 0.028), m["preto"], recuo=0.035),
                K.grudar(f"palpebra{s}", cab, x, 0.17, (0.13, 0.055, 0.052), m["pele"], recuo=0.012, giro=-0.08 * s),
                K.grudar(f"cilio{s}", cab, x, 0.142, (0.12, 0.016, 0.013), m["preto"], recuo=0.055, giro=-0.08 * s),
                K.grudar(f"sobrancelha{s}", cab, x + 0.02 * s, 0.30, (0.16, 0.045, 0.04), m["preto"], recuo=0.01, giro=0.10 * s),
                K.grudar(f"narina{s}", cab, 0.07 * s, -0.37, (0.035, 0.025, 0.02), m["preto"], recuo=-0.005),
                K.grudar(f"bigode{s}", cab, 0.15 * s, -0.43, (0.21, 0.07, 0.08), m["bigode"], recuo=0.03, giro=0.38 * s)]
    det.append(K.grudar("boca", cab, 0, -0.585, (0.11, 0.018, 0.011), m["preto"], recuo=0.005))
    for s in (-1, 1):   # orelha: aba + concha mais escura por dentro (como a orelha desenhada da referência)
        det.append(K.vestir(K.peca(f"orelha{s}", [("e", (0.72 * s, 0.14, -0.06), (0.06, 0.14, 0.22), (0.12, 0, -0.30 * s))]), m["pele"]))
        det.append(K.vestir(K.peca(f"concha{s}", [("e", (0.765 * s, 0.11, -0.07), (0.022, 0.085, 0.14), (0.12, 0, -0.30 * s))]),
                            m["pele_sombra"]))
    return cab, [d for d in det if d]


# posições de repouso das juntas (unidades da cabeça; pés em z ≈ -8,6)
OMBRO = (1.02, 0.08, -1.80)
COTOVELO = (1.12, 0.10, -3.05)
PULSO = (1.16, 0.02, -4.10)
QUADRIL = (0.42, 0.0, -4.05)
JOELHO = (0.44, 0.0, -6.20)
TORNOZELO = (0.44, 0.06, -8.10)


def _sx(p, s):
    return (p[0] * s, p[1], p[2])


def _ao_longo(a, b, t, desvio=(0, 0, 0)):
    return tuple(a[i] + (b[i] - a[i]) * t + desvio[i] for i in range(3))


def corpo(m):
    partes = {}
    tronco = K.esculpir("tronco", [
        ("e", (0, 0.12, -1.58), (1.04, 0.42, 0.36)),       # trapézio
        ("e", (0, 0.0, -2.35), (0.92, 0.62, 0.95)),        # peito
        ("e", (0, -0.06, -3.25), (0.86, 0.66, 0.78)),      # barriga
    ], voxel=0.028, alisar=0.5, passos=10)
    K.uv_cilindro(tronco, -3.9, -1.2, "dobras")
    K.vestir(tronco, m["creme_tronco"])

    def no_colete(x, y, z):
        """Do peito à cintura, menos o decote em V; na frente a barra desce em duas pontas."""
        decote = y < -0.1 and z > -2.75 and abs(x) < 0.46 * (z + 2.75) / 0.8
        barra = -3.62
        if y < -0.1:
            barra = -3.55 - 0.26 * max(0.0, 1 - abs(abs(x) - 0.2) / 0.3)
        return barra < z < -1.95 and not decote
    partes["tronco"] = tronco
    colete = K.casca("colete", tronco, no_colete, m["ocre_colete"], espessura=0.03, alisar_borda=10)
    K.uv_cilindro(colete, -3.9, -1.2, "dobras")
    partes["colete"] = colete
    quadril = K.esculpir("quadril", [("e", (0, 0.02, -3.95), (0.90, 0.62, 0.55))], voxel=0.04, alisar=0.4, passos=8)
    K.uv_cilindro(quadril, -8.35, -3.9, "dobras")
    partes["quadril"] = K.vestir(quadril, m["calca_dobras"])
    partes["gola"] = K.vestir(K.peca("gola", [("e", (-0.22, -0.24, -1.40), (0.24, 0.06, 0.14), (0.4, 0, 0.5)),
                                              ("e", (0.22, -0.24, -1.40), (0.24, 0.06, 0.14), (0.4, 0, -0.5))]), m["creme"])
    # lenço: volta no pescoço, nó e o triângulo caído
    volta = [("e", (0.47 * math.sin(a), 0.12 - 0.47 * math.cos(a), -1.40), (0.075, 0.075, 0.07)) for a in
             [i * 2 * math.pi / 14 for i in range(14)]]
    partes["lenco_volta"] = K.vestir(K.esculpir("lenco_volta", volta, voxel=0.022, alisar=0.4, passos=8), m["tomate"])
    partes["lenco"] = K.vestir(K.peca("lenco", [("e", (0, -0.47, -1.50), (0.14, 0.10, 0.10))]), m["tomate"])
    partes["lenco_pano"] = K.cone("lenco_pano", (0, -0.50, -1.55), (0.05, -0.62, -2.08), 0.32, (1.0, 0.16), m["tomate"])
    for s in (-1, 1):
        o, c, pu = _sx(OMBRO, s), _sx(COTOVELO, s), _sx(PULSO, s)
        braco = K.esculpir(f"braco{s}", [("e", o, (0.33, 0.33, 0.33)), ("c", o, c, 0.27, 0.21),
                                         ("e", _ao_longo(o, c, 0.42, (0, -0.06, 0)), (0.21, 0.2, 0.34)),   # bíceps
                                         ("e", c, (0.21, 0.21, 0.21))], voxel=0.032, alisar=0.45, passos=8)
        K.uv_cilindro(braco, -3.25, -1.55, "dobras", centro=(o[0], o[1]))
        partes[f"braco{s}"] = K.vestir(braco, m["creme_manga"])
        partes[f"punho{s}"] = K.vestir(K.peca(f"punho{s}", [("c", (c[0], c[1], c[2] + 0.16), (c[0], c[1], c[2] - 0.05), 0.255, 0.25)]),
                                       m["punho"])
        partes[f"ante{s}"] = K.vestir(K.esculpir(f"ante{s}", [
            ("e", c, (0.2, 0.2, 0.2)), ("c", c, pu, 0.2, 0.13),
            ("e", _ao_longo(c, pu, 0.28, (0.03 * s, -0.02, 0)), (0.2, 0.18, 0.36)),     # músculo do antebraço
            ("e", pu, (0.13, 0.11, 0.12))], voxel=0.028, alisar=0.45, passos=8), m["pele"])
        mx, my, mz = pu
        g = 1.18                                                                       # mão maior (desenho)

        def P(dx, dy, dz):
            return (mx + dx * g * s, my + dy * g, mz + dz * g)
        dedos = [("e", P(0, -0.01, -0.22), (0.155 * g, 0.09 * g, 0.2 * g)),
                 ("e", P(-0.11, -0.05, -0.34), (0.05 * g, 0.05 * g, 0.05 * g)),          # nós dos dedos
                 ("e", P(0.11, -0.05, -0.34), (0.05 * g, 0.05 * g, 0.05 * g))]
        for i, dx in enumerate((-0.105, -0.035, 0.035, 0.105)):
            L = (0.25, 0.29, 0.28, 0.22)[i]
            a = P(dx, -0.03, -0.37)
            b = P(dx * 1.05, -0.09, -0.37 - L * 0.5)
            cf = P(dx * 1.08, -0.16, -0.37 - L * 0.92)
            dedos += [("c", a, b, 0.056 * g, 0.051 * g), ("c", b, cf, 0.051 * g, 0.043 * g)]
        dedos += [("c", P(-0.14, -0.08, -0.16), P(-0.19, -0.2, -0.33), 0.062 * g, 0.05 * g)]   # polegar
        partes[f"mao{s}"] = K.vestir(K.esculpir(f"mao{s}", dedos, voxel=0.017, alisar=0.35, passos=6), m["pele"])
        q, j, t = _sx(QUADRIL, s), _sx(JOELHO, s), _sx(TORNOZELO, s)
        coxa = K.esculpir(f"coxa{s}", [("c", q, j, 0.37, 0.27), ("e", _ao_longo(q, j, 0.4, (0, -0.07, 0)), (0.31, 0.28, 0.62)),
                                       ("e", j, (0.27, 0.28, 0.27))], voxel=0.036, alisar=0.45, passos=8)
        K.uv_cilindro(coxa, -8.35, -3.9, "dobras", centro=(q[0], 0.0))
        partes[f"coxa{s}"] = K.vestir(coxa, m["calca_dobras"])
        canela = K.esculpir(f"canela{s}", [("e", j, (0.27, 0.28, 0.27)), ("c", j, t, 0.26, 0.21),
                                           ("e", _ao_longo(j, t, 0.3, (0, 0.07, 0)), (0.25, 0.25, 0.5))], voxel=0.034, alisar=0.45,
                             passos=8)
        K.uv_cilindro(canela, -8.35, -3.9, "dobras", centro=(q[0], 0.0))
        partes[f"canela{s}"] = K.vestir(canela, m["calca_dobras"])
        x = t[0]
        partes[f"pe{s}"] = K.vestir(K.esculpir(f"pe{s}", [("e", (x, -0.14, -8.40), (0.22, 0.45, 0.17)),       # gáspea
                                                          ("e", (x, -0.42, -8.44), (0.19, 0.2, 0.13)),        # bico
                                                          ("e", (x, 0.15, -8.42), (0.18, 0.17, 0.16))],       # calcanhar
                                               voxel=0.028, alisar=0.4, passos=8), m["sapato"])
        partes[f"sola{s}"] = K.vestir(K.peca(f"sola{s}", [("e", (x, -0.12, -8.555), (0.235, 0.5, 0.035)),
                                                          ("e", (x, 0.17, -8.53), (0.17, 0.15, 0.06))]), m["sola"])
    botoes = []
    for i, z in enumerate((-2.85, -3.10, -3.35)):
        b = K.grudar(f"botao{i}", partes["colete"], 0.0, z, (0.04, 0.02, 0.04), m["botao"], recuo=0.0)
        if b:
            botoes.append(b)
    for lado in (-1, 1):                                    # bolsos do colete (um risco com a borda)
        b = K.grudar(f"bolso{lado}", partes["colete"], 0.42 * lado, -3.15, (0.13, 0.014, 0.012), m["preto"], recuo=0.005,
                     giro=-0.12 * lado)
        if b:
            botoes.append(b)
    return partes, botoes


def montar_esqueleto(cab, detalhes, partes, botoes):
    ossos = [("raiz", (0, 0, -4.0), (0, 0, -3.2), None),
             ("coluna", (0, 0, -3.2), (0, 0, -1.7), "raiz"),
             ("pescoco", (0, 0.1, -1.7), (0, 0.1, -0.9), "coluna"),
             ("cabeca", (0, 0.1, -0.9), (0, 0.1, 0.6), "pescoco")]
    for s, lado in ((-1, "E"), (1, "D")):
        ossos += [(f"braco.{lado}", _sx(OMBRO, s), _sx(COTOVELO, s), "coluna"),
                  (f"ante.{lado}", _sx(COTOVELO, s), _sx(PULSO, s), f"braco.{lado}"),
                  (f"mao.{lado}", _sx(PULSO, s), (PULSO[0] * s, PULSO[1], PULSO[2] - 0.6), f"ante.{lado}"),
                  (f"coxa.{lado}", _sx(QUADRIL, s), _sx(JOELHO, s), "raiz"),
                  (f"canela.{lado}", _sx(JOELHO, s), _sx(TORNOZELO, s), f"coxa.{lado}"),
                  (f"pe.{lado}", _sx(TORNOZELO, s), (TORNOZELO[0] * s, -0.5, -8.5), f"canela.{lado}")]
    arm = K.esqueleto("esqueleto", ossos)
    K.prender(cab, arm, "cabeca")
    for d in detalhes:
        K.prender(d, arm, "cabeca")
    for n in ("tronco", "colete", "gola", "lenco", "lenco_pano", "lenco_volta"):
        K.prender(partes[n], arm, "coluna")
    for b in botoes:
        K.prender(b, arm, "coluna")
    K.prender(partes["quadril"], arm, "raiz")
    for s, lado in ((-1, "E"), (1, "D")):
        K.prender(partes[f"braco{s}"], arm, f"braco.{lado}")
        K.prender(partes[f"punho{s}"], arm, f"braco.{lado}")
        K.prender(partes[f"ante{s}"], arm, f"ante.{lado}")
        K.prender(partes[f"mao{s}"], arm, f"mao.{lado}")
        K.prender(partes[f"coxa{s}"], arm, f"coxa.{lado}")
        K.prender(partes[f"canela{s}"], arm, f"canela.{lado}")
        K.prender(partes[f"pe{s}"], arm, f"pe.{lado}")
        K.prender(partes[f"sola{s}"], arm, f"pe.{lado}")
    return arm


def construir():
    m = materiais()
    cab, det = cabeca(m)
    partes, botoes = corpo(m)
    arm = montar_esqueleto(cab, det, partes, botoes)
    return arm


if __name__ == "__main__":
    pasta = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/mat"
    os.makedirs(pasta, exist_ok=True)
    cena = K.limpar()
    arm = construir()
    # pose de repouso natural: braços um pouco abertos, cotovelos dobrados, cabeça levemente virada
    K.posar(arm, {"raiz": (0, 3, 4), "coluna": (0, -4, -4),
                  "coxa.E": (-7, 0, 0), "canela.E": (13, 0, 0), "pe.E": (-6, 0, 0),
                  "braco.E": (5, -7, 0), "braco.D": (-4, 8, 0), "ante.E": (18, 0, 0), "ante.D": (11, 0, 0),
                  "mao.E": (10, 0, 0), "cabeca": (4, 4, -6)})
    K.mover_osso(arm, "pescoco", (0, -0.18, 0))
    K.luz_sol(cena, rot=(50, 0, -40))
    K.tinta(cena, fora=6.0, dentro=3.0, vinco=140)
    fs = cena.view_layers[0].freestyle_settings
    for ls in fs.linesets:
        if ls.name == "dentro":
            ls.select_material_boundary = True
    K.fundo(cena, "#7c95c0")
    K.configurar_render(cena, pct=50)
    cam = K.camera(cena, alvo=(0, 0, -3.6), guinada=0, dist=40, lente=50)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 11.5
    for i, g in enumerate((0.0, 0.62, 1.5, math.pi)):
        K.camera(cena, alvo=(0, 0, -3.6), guinada=g, dist=40, lente=50)
        K.renderizar(cena, os.path.join(pasta, f"corpo_{i}.png"))
    cam.data.type = "PERSP"
    for i, (g, inc) in enumerate(((0.55, 0.04), (-0.5, -0.3), (1.45, 0.0))):
        K.camera(cena, alvo=(0, -0.1, -0.35), guinada=g, inclinacao=inc, dist=12, lente=85)
        K.renderizar(cena, os.path.join(pasta, f"rosto_{i}.png"))
    print("OK", pasta)

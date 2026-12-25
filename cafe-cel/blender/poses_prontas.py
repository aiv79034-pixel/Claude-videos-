"""Poses prontas (base de animação): uma biblioteca de poses do jeito simples (gestos, passo, olhar, expressão) que
serve para os seis personagens do Levi (e para qualquer rig da base).

Pose com a mão no corpo (mão na cintura, no queixo, segurando algo na frente) não é ângulo fixo: cada marco do
corpo (lado do quadril, queixo, barriga) é medido na malha do próprio personagem, preso a um osso, e o braço sai
do resolvedor de alcance (pose_quadro.alcancar). Assim a mesma pose serve na cliente (larga) e no magro.

    import poses_prontas as PP
    marcos = PP.marcos(arm, malha)                 # uma vez por personagem (pose de descanso)
    pose = PP.resolver(arm, malha, "pensar.D", marcos)     # {"juntas", "maos", "rosto"} pronta para gravar
    PQ.aplicar(arm, pose)
    PP.misturar(pose_a, pose_b, t)                 # meio-termo entre duas poses (para ir de uma a outra)
    PP.espelhar(pose)                              # a mesma pose com o outro braço (.D <-> .E)

Convenção dos ângulos: pose_quadro.py ([flexão, lado, giro], graus, a partir da pose A).
"""
import copy
import math

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import pose_quadro as PQ

# braços soltos: a palma virada para a coxa (antebraço girado para dentro), não para a frente como na pose A
BRACOS_BAIXOS = {"braco.E": [8, -40, 0], "braco.D": [8, -40, 0], "antebraco.E": [20, 0, -75],
                 "antebraco.D": [20, 0, -75]}
MAOS_SOLTAS = {"E": {"fecha": 0.35, "polegar": 0.25}, "D": {"fecha": 0.35, "polegar": 0.25}}
DEDO_APONTA = {f"{d}{k}.D": [0, 0, 0] for d in ("indicador",) for k in (1, 2, 3)}

POSES = {
    "parado": {"descricao": "em pé, braços soltos ao lado do corpo",
               "juntas": dict(BRACOS_BAIXOS), "maos": MAOS_SOLTAS},
    "mao_na_cintura.D": {"descricao": "mão direita na cintura, cotovelo para o lado",
                         "juntas": dict(BRACOS_BAIXOS, **{"braco.D": [-10, 40, 15], "antebraco.D": [95, 0, -75]}),
                         "maos": {"E": MAOS_SOLTAS["E"], "D": {"fecha": 0.35, "polegar": 0.1}},
                         "alcance": {"D": {"marco": "cintura.D", "fora": 0.03, "baixo": 0.09, "normal": "dentro",
                                           "peso_normal": 0.5}}},
    "maos_na_cintura": {"descricao": "as duas mãos na cintura (bravo, decidido): cotovelos para o lado",
                        # semente do braço aberta (40): com a mão mais baixa o cotovelo fechava (18°, não lia
                        # como mão na cintura); assim abre ~46°
                        "juntas": {"braco.E": [-10, 40, 15], "braco.D": [-10, 40, 15], "antebraco.E": [95, 0, -75],
                                   "antebraco.D": [95, 0, -75], "cabeca": [6, 0, 0]},
                        "maos": {"E": {"fecha": 0.35, "polegar": 0.1}, "D": {"fecha": 0.35, "polegar": 0.1}},
                        # a mão 9 cm abaixo da cintura (no alto do quadril) e 3 cm para fora: o antebraço sai de
                        # dentro do caimento do xale (na cliente, de ~450 vértices do xale dentro de cada antebraço
                        # para ~20; medido em busca de posição) e a mão alcança melhor (erro 3 cm em vez de 4-6)
                        "alcance": {"D": {"marco": "cintura.D", "fora": 0.03, "baixo": 0.09, "atras": 0.02,
                                          "normal": "dentro", "peso_normal": 0.5},
                                    "E": {"marco": "cintura.E", "fora": 0.03, "baixo": 0.09, "normal": "dentro",
                                          "peso_normal": 0.5}},
                        "rosto": {"sobrancelha": "brava"}},
    "apontar.D": {"descricao": "aponta para a frente com a direita (braço a 70°, não puxa a roupa)",
                  "juntas": {"braco.E": [8, -40, 0], "antebraco.E": [20, 0, -75], "braco.D": [70, -32, 0],
                             "antebraco.D": [15, 0, -40], **DEDO_APONTA},
                  "maos": {"E": MAOS_SOLTAS["E"], "D": {"fecha": 0.95, "polegar": 0.7}}},
    "acenar.D": {"descricao": "acena com a direita levantada",
                 "juntas": {"braco.E": [8, -40, 0], "antebraco.E": [15, 0, 0], "braco.D": [5, 70, 75],
                            "antebraco.D": [85, 0, 0], "mao.D": [0, 0, 0], "cabeca": [0, -6, 0]},
                 "maos": {"E": MAOS_SOLTAS["E"], "D": {"fecha": 0.0, "abre": 1.0}}, "rosto": {"boca": "sorriso"}},
    "acenar_baixo.D": {"descricao": "acena com a mão na altura do ombro (o braço não sobe acima de ~45°: com o "
                                    "acenar alto a manga da camisa virava balão no ombro)",
                       # lado 28 e o cotovelo mais para a frente (com 38 a manga chegava a 3% da borda; com 22 o
                       # antebraço entrava 5 cm no peito)
                       "juntas": {"braco.E": [8, -40, 0], "antebraco.E": [20, 0, -75], "braco.D": [36, 28, 70],
                                  "antebraco.D": [105, 0, 0], "mao.D": [0, 0, 0], "cabeca": [0, -6, 0]},
                       "maos": {"E": MAOS_SOLTAS["E"], "D": {"fecha": 0.0, "abre": 1.0}},
                       "rosto": {"boca": "sorriso"}},
    "pensar.D": {"descricao": "mão no queixo, o outro braço cruzado na barriga",
                 "juntas": {"braco.E": [20, -35, 20], "antebraco.E": [100, 0, 0], "braco.D": [30, -30, 15],
                            "antebraco.D": [130, 0, -30], "cabeca": [8, 5, 0]},
                 "maos": {"E": {"fecha": 0.4}, "D": {"fecha": 0.55, "polegar": 0.3}},
                 "alcance": {"D": {"marco": "queixo", "fora": 0.045, "baixo": 0.06, "normal": "cima"},
                             "E": {"marco": "barriga.D", "fora": 0.05, "normal": "dentro_frente"}},
                 "rosto": {"palpebra": "meio", "olhar": [26, -18]}},
    "segurar.frente": {"descricao": "segura algo na frente com as duas mãos (a calça, a carta)",
                       "juntas": dict(BRACOS_BAIXOS, **{"cabeca": [12, 0, 0]}),
                       "maos": {"E": {"fecha": 0.55, "polegar": 0.5}, "D": {"fecha": 0.55, "polegar": 0.5}},
                       "alcance": {"D": {"marco": "frente.D", "fora": 0.0, "normal": "dentro"},
                                   "E": {"marco": "frente.E", "fora": 0.0, "normal": "dentro"}},
                       "rosto": {"olhar": [0, 12]}},
    "ler.frente": {"descricao": "lê uma carta segurando com as duas mãos na frente do peito (a cabeça baixa pouco)",
                   "juntas": dict(BRACOS_BAIXOS, **{"cabeca": [8, 0, 0]}),
                   "maos": {"E": {"fecha": 0.5, "polegar": 0.55}, "D": {"fecha": 0.5, "polegar": 0.55}},
                   "alcance": {"D": {"marco": "leitura.D", "fora": 0.0, "normal": "dentro", "peso_normal": 0.3},
                               "E": {"marco": "leitura.E", "fora": 0.0, "normal": "dentro", "peso_normal": 0.3}},
                   "rosto": {"olhar": [0, 8]}},
    "maos_na_mesa": {"descricao": "as duas mãos apoiadas na mesa na frente dele (palma para baixo)",
                     "juntas": dict(BRACOS_BAIXOS, **{"cabeca": [10, 0, 0], "coluna2": [4, 0, 0]}),
                     "maos": {"E": {"fecha": 0.12, "polegar": 0.2}, "D": {"fecha": 0.12, "polegar": 0.2}},
                     "alcance": {"D": {"marco": "frente.D", "fora": 0.0, "baixo": 0.02, "normal": "baixo",
                                       "peso_normal": 0.4},
                                 "E": {"marco": "frente.E", "fora": 0.0, "baixo": 0.02, "normal": "baixo",
                                       "peso_normal": 0.4}},
                     "rosto": {"olhar": [0, 10]}},
    "mostrar.D": {"descricao": "mostra / explica com a palma da direita para cima, na frente da barriga",
                  "juntas": {"braco.E": [8, -40, 0], "antebraco.E": [20, 0, -75], "braco.D": [30, -28, 10],
                             "antebraco.D": [80, 0, 0], "mao.D": [-10, 0, 0], "cabeca": [0, 0, -8]},
                  "maos": {"E": MAOS_SOLTAS["E"], "D": {"fecha": 0.1, "abre": 0.6}}},     # a boca vem da fala
    "passo": {"descricao": "passo de caminhada (contato: esquerda na frente)",
              "juntas": {"coxa.E": [26, 0, 0], "canela.E": [8, 0, 0], "pe.E": [-6, 0, 0],
                         "coxa.D": [-16, 0, 0], "canela.D": [24, 0, 0], "pe.D": [10, 0, 0],
                         "braco.E": [-16, -40, 0], "antebraco.E": [18, 0, 0],
                         "braco.D": [22, -40, 0], "antebraco.D": [24, 0, 0], "coluna1": [0, 0, -5], "peito": [0, 0, 6]},
              "maos": MAOS_SOLTAS},
    "olha_lado.E": {"descricao": "vira a cabeça para a esquerda dele",
                    "juntas": dict(BRACOS_BAIXOS, **{"pescoco": [0, 0, 20], "cabeca": [4, 0, 16], "peito": [0, 0, 6]}),
                    "maos": MAOS_SOLTAS, "rosto": {"olhar": [14, 0]}},
    "surpreso": {"descricao": "susto: braços meio levantados, mãos abertas",
                 "juntas": {"braco.E": [30, 15, 0], "braco.D": [30, 15, 0], "antebraco.E": [72, 0, 0],
                            "antebraco.D": [72, 0, 0], "cabeca": [-8, 0, 0], "coluna2": [-6, 0, 0]},
                 "maos": {"E": {"fecha": 0.0, "abre": 1.0}, "D": {"fecha": 0.0, "abre": 1.0}},
                 "rosto": {"sobrancelha": "surpresa", "boca": "o"}},
    "triste": {"descricao": "ombros caídos, cabeça baixa",
               "juntas": dict(BRACOS_BAIXOS, **{"coluna1": [8, 0, 0], "coluna2": [8, 0, 0], "pescoco": [14, 0, 0],
                                                "cabeca": [10, 0, 0], "clavicula.E": [0, -8, 0],
                                                "clavicula.D": [0, -8, 0]}),
               "maos": {"E": {"fecha": 0.15}, "D": {"fecha": 0.15}},
               "rosto": {"sobrancelha": "triste", "boca": "triste", "olhar": [0, 10]}},
    # ---- refino v2 de "O rebite": mão num ponto do balcão (alvo "local": +X = a esquerda dele, -Y = a frente,
    # Z = altura do chão; origem embaixo do quadril). Cada uma foi medida para a marca do plano (levi_filme p1).
    "estender_lona.E": {"descricao": "debruçado no balcão: a direita espalmada no começo do tecido, a esquerda em "
                                     "cima e atrás do rolo de lona, pronta para empurrar o rolo para a esquerda dele",
                        "juntas": {"coluna1": [13, 0, 0], "coluna2": [12, 0, 0], "cabeca": [10, 0, 0]},
                        # v2h (revisor #3 + medida da regra 135): a esquerda espalmada EM CIMA do rolo (como quem
                        # empurra um rolo de massa). Por trás e na altura do eixo, o antebraço que vem do ombro passava
                        # por cima da parte de trás do rolo, abaixo do topo (4,7 cm dentro, q0-q8)
                        "maos": {"E": {"fecha": 0.2, "polegar": 0.2}, "D": {"fecha": 0.1, "polegar": 0.2}},
                        "alcance": {"D": {"local": [-0.10, -0.40, 0.945], "normal_local": [0, -0.2, -1],
                                          "peso_normal": 0.4},
                                    "E": {"local": [0.18, -0.41, 1.19], "normal_local": [0.2, 0, -1],
                                          "peso_normal": 0.6}},
                        "rosto": {"olhar": [0, 10]}},
    "empurrar_lona.E": {"descricao": "o mesmo, com a esquerda esticada: acabou de empurrar o rolo",
                        "juntas": {"coluna1": [13, 0, 0], "coluna2": [12, 0, 0], "cabeca": [10, 0, 0]},
                        # v2h: a mão termina o empurrão no alto (z 1,16): a 1,08 ela encostava no rolo que se afasta
                        "maos": {"E": {"fecha": 0.1, "polegar": 0.2}, "D": {"fecha": 0.1, "polegar": 0.2}},
                        "alcance": {"D": {"local": [-0.10, -0.40, 0.945], "normal_local": [0, -0.2, -1],
                                          "peso_normal": 0.4},
                                    "E": {"local": [0.38, -0.41, 1.16], "normal_local": [0.3, 0, -0.95],
                                          "peso_normal": 0.6}},
                        "rosto": {"olhar": [0, 10]}},
    "alisar_lona": {"descricao": "as duas mãos espalmadas no tecido estendido no balcão",
                    "juntas": {"coluna1": [12, 0, 0], "coluna2": [11, 0, 0], "cabeca": [9, 0, 0]},
                    "maos": {"E": {"fecha": 0.08, "polegar": 0.15}, "D": {"fecha": 0.08, "polegar": 0.15}},
                    # a palma 1,5 cm mais alta e mais deitada: com 0,945 e a normal inclinada os dedos entravam 2 cm no
                    # tampo (conferência do refino v2, achado 103)
                    # v2h: mais 1,5 cm (0,975): na câmera nova do plano 1 as mãos ficam no meio do quadro e os dedos
                    # ainda entravam 1-2 cm no tampo (q64-q66)
                    "alcance": {"D": {"local": [-0.10, -0.40, 0.975], "normal_local": [0, -0.05, -1], "peso_normal": 0.6},
                                "E": {"local": [0.25, -0.40, 0.975], "normal_local": [0, -0.05, -1], "peso_normal": 0.6}},
                    "rosto": {"olhar": [0, 10]}},
    "apoiado_balcao": {"descricao": "as mãos apoiadas perto da beira de trás do balcão, tronco quase reto",
                       "juntas": {"coluna1": [3, 0, 0], "coluna2": [3, 0, 0]},
                       "maos": {"E": {"pega": "apoio"}, "D": {"pega": "apoio"}},
                       # v2h: 2 cm mais alto (0,985): com a câmera nova do plano 6b as mãos dele ficam no meio do
                       # quadro e os dedos entravam 1-2 cm no tampo (q352-q372)
                       # v8 (leitura cega: "de braços abertos e cotovelos para fora, parado como um boneco"): as
                       # mãos mais perto uma da outra e do corpo, cotovelos para baixo
                       # v8b: a palma bem para baixo (com peso 0,6 a mão ficava de lado e, de trás, lia "joinha")
                       "alcance": {"D": {"local": [-0.15, -0.27, 0.985], "normal_local": [0.05, -0.02, -1],
                                         "peso_normal": 1.4},
                                   "E": {"local": [0.15, -0.27, 0.985], "normal_local": [-0.05, -0.02, -1],
                                         "peso_normal": 1.4}}},
    "trouxa.D": {"descricao": "a direita segura uma trouxa de pano na frente do quadril (cotovelo dobrado)",
                 "juntas": dict(BRACOS_BAIXOS),
                 "maos": {"E": {"fecha": 0.35, "polegar": 0.25}, "D": {"fecha": 0.8, "polegar": 0.65}},
                 "alcance": {"D": {"local": [-0.20, -0.28, 0.92], "normal": "dentro", "peso_normal": 0.3}}},
    "trouxa.E": {"descricao": "a esquerda segura uma trouxa de pano na frente do quadril (cotovelo dobrado; do lado "
                              "da câmera quando ela entra)",
                 "juntas": dict(BRACOS_BAIXOS),
                 "maos": {"E": {"fecha": 0.85, "polegar": 0.65}, "D": {"fecha": 0.35, "polegar": 0.25}},
                 "alcance": {"E": {"local": [0.21, -0.31, 0.93], "normal": "dentro", "peso_normal": 0.3}}},
    "mostrar_calca": {"descricao": "segura uma calça pelo cós com as duas mãos na frente do peito",
                      "juntas": {"cabeca": [-4, 0, 0]},
                      "maos": {"E": {"pega": "pinca"}, "D": {"pega": "pinca"}},
                      # v2f: 1,26 (não 1,30): na câmera por cima do ombro a mão do cós ficava na altura do queixo
                      # v8b: 1,12 (o cós ficava na altura da boca dela no por-cima-do-ombro, revisor v8)
                      "alcance": {"D": {"local": [-0.21, -0.34, 1.12], "normal_local": [0.25, -0.97, 0],
                                        "peso_normal": 0.3},
                                  "E": {"local": [0.21, -0.34, 1.12], "normal_local": [-0.25, -0.97, 0],
                                        "peso_normal": 0.3}}},
    # v2f: empurra para a frente em vez de subir (as mãos a 1,28 e 13 cm mais à frente que mostrar): a 1,40, e ainda
    # a 1,34, a mão esquerda ia parar na bochecha dela no plano 5 (quadros 283-294) e lia como quem coça a orelha
    "sacudir_calca": {"descricao": "o mesmo, mais à frente (mostra para quem está do outro lado), sem subir ao rosto",
                      "juntas": {"cabeca": [-6, 0, 0], "coluna2": [-3, 0, 0]},
                      "maos": {"E": {"pega": "pinca"}, "D": {"pega": "pinca"}},
                      "alcance": {"D": {"local": [-0.21, -0.45, 1.15], "normal_local": [0.25, -0.97, 0],
                                        "peso_normal": 0.3},
                                  "E": {"local": [0.21, -0.45, 1.15], "normal_local": [-0.25, -0.97, 0],
                                        "peso_normal": 0.3}}},
    # refino v2c: as poses do balcão medidas na marca em que ela para de fato (raiz da pose em x 0,163, y 3,195, de
    # frente para +Y): o montinho cai na frente dela, entre o rolo parado (beira em x 0,03) e a ponta do balcão
    # (x 0,40); o dedo e as moedas vão para a lona 11-14 cm à esquerda do rolo (antes encostavam no rolo e o rolo
    # tomava o inserto das moedas)
    "juntar_calca": {"descricao": "junta as mãos na frente do peito, embolando a calça pelo cós (vai virar trouxa)",
                     "juntas": {"cabeca": [2, 0, 0]},
                     "maos": {"E": {"pega": "cilindro"}, "D": {"pega": "cilindro"}},
                     "alcance": {"D": {"local": [-0.11, -0.34, 1.22], "normal_local": [0.7, -0.3, -0.6],
                                       "peso_normal": 0.3},
                                 "E": {"local": [0.11, -0.34, 1.22], "normal_local": [-0.7, -0.3, -0.6],
                                       "peso_normal": 0.3}}},
    "erguer_calca": {"descricao": "levanta a trouxa com as duas mãos juntas na frente do peito (vai bater no balcão)",
                     "juntas": {"cabeca": [-4, 0, 0], "coluna2": [-4, 0, 0]},
                     "maos": {"E": {"pega": "cilindro"}, "D": {"pega": "cilindro"}},
                     # as mãos juntas e só até 1,42 m: com 1,52 m e as mãos separadas o antebraço direito passava na
                     # frente do rosto (lia como quem enxuga o olho, quadro 318 do v2b)
                     "alcance": {"D": {"local": [-0.11, -0.32, 1.42], "normal_local": [0.8, -0.2, -0.55],
                                       "peso_normal": 0.3},
                                 "E": {"local": [0.11, -0.32, 1.42], "normal_local": [-0.8, -0.2, -0.55],
                                       "peso_normal": 0.3}}},
    "bater_calca": {"descricao": "as duas mãos em cima da trouxa que ela bateu no balcão, bem na frente dela",
                    "juntas": {"coluna1": [13, 0, 0], "coluna2": [12, 0, 0], "cabeca": [6, 0, 0]},
                    "maos": {"E": {"pega": "apoio"}, "D": {"pega": "apoio"}},
                    # o meio das mãos 8 cm à direita dela: com as mãos centradas o montinho entrava 2 cm no rolo e,
                    # rente ao balcão (plano 6), o rolo tapava a trouxa
                    # (a raiz da pose para em x 0,163, não 0,218: medido no teste rápido do v2c)
                    # v2d: as palmas a 1,04 (não 1,00): a trouxa de 12 cm fica no balcão achatada em ~10 cm
                    "alcance": {"D": {"local": [-0.18, -0.43, 1.04], "normal_local": [0, -0.2, -1], "peso_normal": 0.4},
                                "E": {"local": [0.02, -0.43, 1.04], "normal_local": [0, -0.2, -1],
                                      "peso_normal": 0.4}}},
    "tocar_lona.E": {"descricao": "a ponta do indicador esquerdo encosta na lona à esquerda do rolo; a direita na trouxa",
                     "juntas": dict({"coluna1": [14, 0, 0], "coluna2": [12, 0, 0], "cabeca": [6, 0, 0]},
                                    **{f"indicador{k}.E": [0, 0, 0] for k in (1, 2, 3)}),
                     "maos": {"E": {"pega": "aponta"}, "D": {"fecha": 0.15, "polegar": 0.2}},
                     "alcance": {"D": {"local": [-0.10, -0.45, 1.04], "normal_local": [0, -0.2, -1], "peso_normal": 0.4},
                                 "E": {"local": [0.46, -0.48, 1.01], "normal_local": [0, -0.35, -1],
                                       "peso_normal": 0.4}}},
    # v2h: depois do tapa a mão esquerda sobe reto da trouxa (acima da altura do rolo) antes de ir para o toque; indo
    # direto do tapa para o alto do toque, ela atravessava o rolo no q342
    "tocar_lona_sobe.E": {"descricao": "a mão esquerda sobe reto de cima da trouxa, acima da altura do rolo",
                          "juntas": {"coluna1": [13, 0, 0], "coluna2": [12, 0, 0], "cabeca": [6, 0, 0]},
                          "maos": {"E": {"fecha": 0.5, "polegar": 0.4}, "D": {"fecha": 0.15, "polegar": 0.2}},
                          "alcance": {"D": {"local": [-0.18, -0.43, 1.04], "normal_local": [0, -0.2, -1],
                                            "peso_normal": 0.4},
                                      "E": {"local": [0.04, -0.45, 1.24], "normal_local": [0, -0.2, -1],
                                            "peso_normal": 0.4}}},
    # v2h (revisor #6): o mesmo toque, com a mão 17 cm acima do ponto: a mão passa por cima do rolo e o dedo desce
    "tocar_lona_alto.E": {"descricao": "a mão esquerda por cima do ponto do toque, acima do rolo; a direita na trouxa",
                          "juntas": dict({"coluna1": [14, 0, 0], "coluna2": [12, 0, 0], "cabeca": [6, 0, 0]},
                                         **{f"indicador{k}.E": [0, 0, 0] for k in (1, 2, 3)}),
                          "maos": {"E": {"pega": "aponta"}, "D": {"fecha": 0.15, "polegar": 0.2}},
                          "alcance": {"D": {"local": [-0.10, -0.45, 1.04], "normal_local": [0, -0.2, -1],
                                            "peso_normal": 0.4},
                                      "E": {"local": [0.46, -0.48, 1.18], "normal_local": [0, -0.35, -1],
                                            "peso_normal": 0.4}}},
    "dar_moedas.E": {"descricao": "o punho esquerdo fechado (com as moedas) por cima da lona, palma para baixo",
                     "juntas": {"coluna1": [14, 0, 0], "coluna2": [12, 0, 0], "cabeca": [6, 0, 0]},
                     "maos": {"E": {"fecha": 0.85, "polegar": 0.6}, "D": {"fecha": 0.15, "polegar": 0.2}},
                     "alcance": {"D": {"local": [-0.10, -0.45, 1.04], "normal_local": [0, -0.2, -1], "peso_normal": 0.4},
                                 "E": {"local": [0.48, -0.47, 1.10], "normal_local": [0, -0.1, -1],
                                       "peso_normal": 0.4}}},
    "soltar_moedas.E": {"descricao": "o mesmo, com a mão aberta (as moedas caem)",
                        "juntas": {"coluna1": [14, 0, 0], "coluna2": [12, 0, 0], "cabeca": [6, 0, 0]},
                        "maos": {"E": {"fecha": 0.05, "polegar": 0.15, "abre": 0.3}, "D": {"fecha": 0.15, "polegar": 0.2}},
                        "alcance": {"D": {"local": [-0.10, -0.45, 1.04], "normal_local": [0, -0.2, -1],
                                          "peso_normal": 0.4},
                                    "E": {"local": [0.48, -0.47, 1.12], "normal_local": [0, -0.1, -1],
                                          "peso_normal": 0.4}}},
    # v2f: o inserto das moedas com a mão espalmada. Vista de cima, o punho fechado (dar/soltar_moedas) virava uma
    # bolha rosa com um buraco escuro entre o polegar e os dedos (quadro 390 do v2e). A mão vai à cintura no fim do
    # 6b (onde estão as moedas), vem espalmada até a beira da lona, pousa (as moedas embaixo dos dedos), recua e
    # volta à cintura: as moedas aparecem quando ela recua. Medido em scratchpad/teste_pose_moedas.py:
    # - sem semente o alcance devolvia a palma DE LADO (normal -0,97 em X, mão em pé "de caratê") em qualquer alvo à
    #   esquerda dela; com o antebraço partindo de -80° de giro a palma fica para baixo (normal z -0,90);
    # - a 40 cm para a esquerda e 46 à frente a mão ficava 6 cm curta e no ar; a 36/40 cm alcança (erro 2 cm) e a
    #   mão inteira fica 2 cm à esquerda do rolo, com os dedos na lona.
    "moedas_cintura.E": {"descricao": "a mão esquerda fechada de leve na frente da cintura (as moedas nela), acima da "
                                      "beira do balcão; a direita na trouxa",
                         "juntas": {"coluna1": [10, 0, 0], "coluna2": [8, 0, 0], "cabeca": [6, 0, 0]},
                         "maos": {"E": {"pega": "pinca"}, "D": {"fecha": 0.15, "polegar": 0.2}},
                         "alcance": {"D": {"local": [-0.10, -0.45, 1.04], "normal_local": [0, -0.2, -1],
                                           "peso_normal": 0.4},
                                     "E": {"local": [0.22, -0.22, 1.00], "normal": "dentro", "peso_normal": 0.3}}},
    # v2g (medido na cena, scratchpad/logs/prep_v2f2.log): no balcão a mão ficou 5 cm acima do pedido (a pele mais
    # baixa a 0,983 com a palma pedida a 0,975) e, vindo direto da cintura, passava 2 cm abaixo da pose ao chegar e
    # ao recuar (o ombro anda 1 quadro antes do cotovelo e 3 antes do punho). As moedas na ponta dos dedos ficavam
    # à vista ao aparecer (surgiam do nada). Agora: a mão para espalmada 6 cm acima ("pairar"), desce reto, fica,
    # sobe reto e sai; as moedas ficam na madeira, embaixo da palma, e o alvo da palma desce para 0,927 (a pele a
    # ~0,935, em cima das moedas).
    # v2g2: com 0,927 a mão parou 1,3 cm acima da madeira e a palma 3 cm (o alcance ficava 3 cm curto, os dedos
    # caídos): mais 4° de coluna, dedos quase retos (fecha 0,04) e o alvo a 0,915.
    # v2g3: o ponto do pouso 2 cm mais à esquerda (subindo, a lateral do polegar entrava 1 cm no rolo, q404) e, na
    # saída, a mão recua espalmada para trás e para cima antes de virar para a cintura (girando em cima do balcão, os
    # dedos entravam 2 cm no tampo, q406-408).
    # v2g4: saindo dos 6 cm direto para trás, a mão mergulhava 5 cm logo depois de subir (o ombro anda antes do
    # cotovelo) e lia como quem arrasta a mão por cima das moedas: agora ela sobe reto ~14 cm ("erguer") e só então
    # recua. Alvo do pouso a 0,905 (com 0,915 a pele parou ~8 mm acima das moedas).
    "pairar_moedas.E": {"descricao": "a mão esquerda espalmada, palma para baixo, 6 cm acima do ponto onde pousa as "
                                     "moedas (na frente da lona); a direita na trouxa",
                        "juntas": {"coluna1": [18, 0, 0], "coluna2": [16, 0, 0], "cabeca": [8, 0, 0],
                                   "antebraco.E": [60, 0, -80]},
                        "maos": {"E": {"pega": "pinca"}, "D": {"fecha": 0.15, "polegar": 0.2}},
                        "alcance": {"D": {"local": [-0.10, -0.45, 1.04], "normal_local": [0, -0.2, -1],
                                          "peso_normal": 0.4},
                                    "E": {"local": [0.38, -0.40, 1.02], "normal_local": [0, -0.05, -1],
                                          "peso_normal": 1.0}}},
    "erguer_moedas.E": {"descricao": "a mesma mão espalmada uns 14 cm acima do ponto do pouso (sobe reto e deixa "
                                     "as moedas à vista antes de recuar); a direita na trouxa",
                        "juntas": {"coluna1": [18, 0, 0], "coluna2": [16, 0, 0], "cabeca": [8, 0, 0],
                                   "antebraco.E": [60, 0, -80]},
                        "maos": {"E": {"fecha": 0.04, "polegar": 0.2}, "D": {"fecha": 0.15, "polegar": 0.2}},
                        "alcance": {"D": {"local": [-0.10, -0.45, 1.04], "normal_local": [0, -0.2, -1],
                                          "peso_normal": 0.4},
                                    "E": {"local": [0.38, -0.40, 1.045], "normal_local": [0, -0.05, -1],
                                          "peso_normal": 1.0}}},
    "pousar_moedas.E": {"descricao": "a mão esquerda espalmada no balcão, na frente da lona, palma para baixo (as "
                                     "moedas embaixo da palma); a direita na trouxa",
                        "juntas": {"coluna1": [18, 0, 0], "coluna2": [16, 0, 0], "cabeca": [8, 0, 0],
                                   "antebraco.E": [60, 0, -80]},
                        "maos": {"E": {"pega": "pinca"}, "D": {"fecha": 0.15, "polegar": 0.2}},
                        "alcance": {"D": {"local": [-0.10, -0.45, 1.04], "normal_local": [0, -0.2, -1],
                                          "peso_normal": 0.4},
                                    "E": {"local": [0.38, -0.40, 0.965], "normal_local": [0, -0.05, -1],
                                          "peso_normal": 1.0}}},
    "recuar_moedas.E": {"descricao": "a mão esquerda espalmada recuada para perto dela, acima da beira do balcão "
                                     "(sai do inserto sem girar em cima do tampo); a direita na trouxa",
                        "juntas": {"coluna1": [14, 0, 0], "coluna2": [12, 0, 0], "cabeca": [8, 0, 0],
                                   "antebraco.E": [60, 0, -80]},
                        "maos": {"E": {"fecha": 0.15, "polegar": 0.25}, "D": {"fecha": 0.15, "polegar": 0.2}},
                        "alcance": {"D": {"local": [-0.10, -0.45, 1.04], "normal_local": [0, -0.2, -1],
                                          "peso_normal": 0.4},
                                    "E": {"local": [0.28, -0.28, 1.04], "normal_local": [0, -0.05, -1],
                                          "peso_normal": 0.6}}},
}


def _malha_descanso(arm, malha):
    antes = arm.data.pose_position
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = malha.evaluated_get(dg)
    me = ev.to_mesh()
    vs = [ev.matrix_world @ v.co for v in me.vertices]
    pol = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    arm.data.pose_position = antes
    bpy.context.view_layer.update()
    return vs, pol


def _borda_do_tronco(vs, z, lado, x_lim, tronco=None):
    """Largura do tronco numa altura. Com `tronco` (índices dos vértices cujo osso principal é quadril/coluna):
    o |x| do percentil 92 só desses vértices — o braço encostado no corpo largo (cliente) não conta mais como
    tronco. Sem: o |x| antes do primeiro vão de 3 cm."""
    if tronco is not None:
        xs = sorted(abs(vs[i].x) for i in tronco if abs(vs[i].z - z) < 0.02 and (vs[i].x * lado) > 0)
        if len(xs) > 8:
            return xs[int(0.92 * (len(xs) - 1))]
    xs = sorted(abs(v.x) for v in vs if abs(v.z - z) < 0.015 and (v.x * lado) > 0 and abs(v.x) < x_lim)
    if not xs:
        return 0.15
    for a, b in zip(xs, xs[1:]):
        if b - a > 0.03:
            return a
    return xs[-1]


def marcos(arm, malha):
    """Marcos do corpo medidos na malha de descanso, cada um preso a um osso: {nome: (osso, deslocamento local)}.
    As contas são feitas no referencial do PERSONAGEM (origem no quadril, girado com ele): antes eram feitas em
    coordenadas absolutas, como se ele estivesse na origem olhando para -Y, e num plano com o personagem em outro
    lugar o raio que acha o queixo nem chegava nele (o alcance mirava 3 m longe: braço voando, mão solta)."""
    from mathutils import Matrix
    vs_m, pol = _malha_descanso(arm, malha)
    amw = arm.matrix_world
    quad = amw @ arm.data.bones["Hips"].head_local
    rot = amw.to_quaternion().to_matrix().to_4x4()
    T = Matrix.Translation(Vector((quad.x, quad.y, 0.0))) @ rot          # personagem -> mundo (sem escala)
    Ti = T.inverted()
    vs = [Ti @ v for v in vs_m]                                          # malha no referencial dele
    bvh = BVHTree.FromPolygons(vs, pol)

    def osso_mundo(n):                      # (no referencial do personagem)
        return Ti @ (amw @ arm.data.bones[n].head_local)

    def preso(osso, p):                     # p no referencial do personagem -> mundo -> osso
        b = arm.data.bones[osso]
        return osso, (b.matrix_local.inverted() @ (amw.inverted() @ (T @ p)))

    def frente(z, x=0.0):
        hit = bvh.ray_cast(Vector((x, -3.0, z)), Vector((0, 1, 0)), 6.0)
        return hit[0] if hit[0] is not None else Vector((x, -0.12, z))
    out = {}
    zq = osso_mundo("Hips").z
    x_lim = abs(osso_mundo("LeftArm").x) * 2.2
    dom = _conferencia(arm, malha).dom
    tronco = [i for i, d in enumerate(dom) if d in ("Hips", "Spine02", "Spine01", "Spine")]
    for lado, L, s in (("E", "Left", 1), ("D", "Right", -1)):
        xb = _borda_do_tronco(vs, zq, s, x_lim, tronco)
        out[f"quadril.{lado}"] = preso("Hips", Vector((s * xb, osso_mundo("Hips").y, zq)))
        zc = osso_mundo("Spine02").z                      # cintura (altura do cinto)
        xc = _borda_do_tronco(vs, zc, s, x_lim, tronco)
        out[f"cintura.{lado}"] = preso("Spine02", Vector((s * xc, osso_mundo("Spine02").y, zc)))
        zb = osso_mundo("Spine02").z
        fb = frente(zb, s * 0.05)
        out[f"barriga.{lado}"] = preso("Spine02", fb)
        fr = frente(zq + 0.04, s * 0.11)
        out[f"frente.{lado}"] = preso("Spine02", fr + Vector((0, -0.22, 0.02)))
        # leitura: na frente do peito, ~20 cm abaixo da base do pescoço e 28 cm à frente (carta para ler: com a
        # carta na altura do quadril a cabeça baixava tanto que a câmera só pegava o cabelo)
        zp = osso_mundo("neck").z - 0.20
        fp = frente(zp, s * 0.10)
        out[f"leitura.{lado}"] = preso("Spine02", fp + Vector((0, -0.28, 0.0)))
    zc = osso_mundo("Head").z + 0.005
    out["queixo"] = preso("Head", frente(zc))
    return out


def ponto(arm, marco):
    osso, off = marco
    return arm.matrix_world @ (arm.pose.bones[osso].matrix @ off)


NORMAIS = {"dentro": None, "cima": Vector((0, 0.3, 1)), "dentro_frente": None}


_CONF = {}


def _conferencia(arm, malha):
    """Conferência guardada por objeto (não por nome: as malhas do Tripo têm todas o mesmo nome e, de uma cena para
    a outra, o nome apontava para um objeto já apagado)."""
    import conferir_quadro as CQ
    chave = malha.as_pointer()
    c = _CONF.get(chave)
    try:
        ok = c is not None and c.malha.as_pointer() == chave and c.malha.name == malha.name
    except ReferenceError:
        ok = False
    if not ok:
        _CONF[chave] = CQ.Conferencia(arm, malha, malha.name)
    return _CONF[chave]


def bvh_tronco(arm, malha):
    """Superfície do tronco, quadril e pernas (sem os braços) na pose atual: o que o cotovelo e o antebraço não
    podem atravessar quando o braço vai a um alvo no corpo."""
    import conferir_quadro as CQ
    conf = _conferencia(arm, malha)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = malha.evaluated_get(dg)
    me = ev.to_mesh()
    vs = [ev.matrix_world @ v.co for v in me.vertices]
    corpo = [any(k in d for k in CQ.CORPO_PROPRIO) for d in conf.dom]
    pol = [tuple(pp.vertices) for pp in me.polygons if all(corpo[i] for i in pp.vertices)]
    ev.to_mesh_clear()
    return BVHTree.FromPolygons(vs, pol)


def proprio_visivel(arm, malha, juntas, tol=0.025, minimo=2):
    """Lados (E/D) em que o braço entra no próprio corpo DE UM JEITO QUE APARECE: vê de três câmeras (frente e os
    dois três-quartos, a 3 m, na altura do peito) e só conta se aparecer em pelo menos `minimo` delas. O antebraço
    debaixo da franja do xale não aparece de lugar nenhum: não é problema."""
    conf = _conferencia(arm, malha)
    peito = arm.matrix_world @ arm.pose.bones["Spine01"].head
    rot = arm.matrix_world.to_3x3().normalized()
    votos = {"E": 0, "D": 0}
    for ang in (-35, 0, 35):
        a = math.radians(ang)
        cam = peito + rot @ Vector((3.0 * math.sin(a), -3.0 * math.cos(a), 0.2))
        rel = conf.quadro(outros=[], pose={"juntas": juntas}, passo=3, camera=cam)
        lados = set()
        for it in rel["itens"]:
            if it["tipo"] == "proprio" and it.get("fundo", 0) > tol:
                lado = "E" if it["osso"].startswith("Left") else ("D" if it["osso"].startswith("Right") else None)
                if lado:
                    lados.add(lado)
        for l in lados:
            votos[l] += 1
    return {l for l, v in votos.items() if v >= minimo}


def afastar_do_corpo(arm, malha, p, lados_livres=("E", "D"), voltas=8, tol=0.025):
    """Braço sem alvo que entra no próprio corpo (antebraço dentro da saia, do quadril, da barriga): abre 5° e
    leva 2° à frente por volta até sair. Serve para corpo largo (cliente) sem ajustar pose por personagem."""
    for volta in range(voltas):
        PQ.aplicar(arm, p)
        bpy.context.view_layer.update()
        lados = proprio_visivel(arm, malha, p["juntas"], tol) & set(lados_livres)
        if not lados:
            return p
        for lado in lados:
            b = p["juntas"].get(f"braco.{lado}", [0, 0, 0])
            p["juntas"][f"braco.{lado}"] = [b[0] + 2, b[1] + 5, b[2]]
        p.setdefault("notas", []).append(f"braço {'/'.join(sorted(lados))} afastado do corpo (volta {volta + 1})")
    return p


# ajuste por personagem (corpo muito diferente do da cliente, em que as poses de alcance foram medidas)
AJUSTES = {
    # o lenhador (2,05 m, quadril largo): com a mão aberta 3 cm para fora os dedos entravam 6-13 cm no próprio
    # quadril. Punho fechado no lado do quadril (a pose de herói dele), um pouco para trás e mais para fora
    ("lenhador", "maos_na_cintura"): {"alcance": {"D": {"fora": 0.06, "baixo": 0.06, "atras": 0.04},
                                                  "E": {"fora": 0.06, "baixo": 0.06, "atras": 0.04}},
                                      "maos": {"D": {"fecha": 0.85, "polegar": 0.5},
                                               "E": {"fecha": 0.85, "polegar": 0.5}}},
    # o Jacob tem o rolo da fita métrica preso no lado esquerdo: com o braço caído (triste) o antebraço entrava 5 cm
    ("jacob", "triste"): {"juntas": {"braco.E": [8, -31, 0]}},
}


def resolver(arm, malha, nome, mc=None, base=None):
    """A pose `nome` pronta para este personagem: os alcances viram ângulos (gravados), o resto vai como está."""
    p = copy.deepcopy(POSES[nome] if base is None else base)
    ajuste = AJUSTES.get((malha.get("ator"), nome)) if base is None else None
    for lado, extra in ((ajuste or {}).get("alcance") or {}).items():
        if lado in p.get("alcance", {}):
            p["alcance"][lado].update(extra)
    for junta, valor in ((ajuste or {}).get("juntas") or {}).items():
        p.setdefault("juntas", {})[junta] = list(valor)
    for lado, extra in ((ajuste or {}).get("maos") or {}).items():
        p.setdefault("maos", {})[lado] = dict(p.get("maos", {}).get(lado, {}), **extra)
    mc = mc or marcos(arm, malha)
    p["juntas"] = dict(p.get("juntas", {}))
    p["maos"] = dict(p.get("maos", {}))
    alc = p.pop("alcance", {})
    if alc:
        PQ.aplicar(arm, p)
        bpy.context.view_layer.update()
        for lado, a in alc.items():
            s = 1 if lado == "E" else -1
            rot_p = arm.matrix_world.to_quaternion()
            if "local" in a:
                # alvo no referencial do personagem (refino v2: a mão num ponto do balcão, no rolo, na calça):
                # origem no chão embaixo do quadril, +X = a esquerda dele, -Y = a frente, Z = altura do chão
                from mathutils import Matrix as _Mx
                quad = arm.matrix_world @ arm.data.bones["Hips"].head_local
                T = _Mx.Translation(Vector((quad.x, quad.y, 0.0))) @ rot_p.to_matrix().to_4x4()
                alvo = T @ Vector(a["local"])
            else:
                alvo = ponto(arm, mc[a["marco"]])
                lateral = a["marco"].startswith(("quadril", "cintura"))
                fora = rot_p @ (Vector((s * a.get("fora", 0.03), 0, 0)) if lateral else Vector((0, -a.get("fora", 0.03), 0)))
                alvo = alvo + fora - Vector((0, 0, a.get("baixo", 0.0)))
                alvo = alvo + rot_p @ Vector((0, a.get("atras", 0.0), 0))   # + = para trás do personagem (frente é -Y)
                alvo = alvo + rot_p @ Vector((a.get("lado", 0.0), 0, 0))    # (v9e) + = para a esquerda dele
            normal = None                       # no referencial do personagem (girado com ele)
            if "normal_local" in a:             # para onde a palma olha, no referencial dele
                normal = rot_p @ Vector(a["normal_local"]).normalized()
            elif a.get("normal") == "dentro":
                normal = rot_p @ Vector((-s, 0, 0))
            elif a.get("normal") == "cima":
                normal = rot_p @ Vector((0, 0.25, 1)).normalized()
            elif a.get("normal") == "dentro_frente":
                normal = rot_p @ Vector((-s * 0.3, 0.7, 0.2)).normalized()
            elif a.get("normal") == "baixo":                  # palma virada para baixo (apoiada na mesa)
                normal = rot_p @ Vector((0, -0.2, -1)).normalized()
            angs, erro = PQ.alcancar(arm, lado, alvo, normal=normal, pose=p, peso_normal=a.get("peso_normal", 0.05),
                                     iteracoes=500,
                                     evitar_proprio=bvh_tronco(arm, malha), peso_x0=4e-4, so_semente=True)
            p["juntas"].update(angs)
            onde = a.get("marco", "ponto local")
            p.setdefault("notas", []).append(f"alcance {lado} em {onde}: erro {erro * 100:.1f} cm")
            if a.get("gesto") and erro > 0.025:
                # (v9e) mão no ar, sem contato (braços abertos, mão erguida antes do tapa): o alvo é um rumo, não um
                # ponto; o AVISO de 3 cm (regra 268) é para contato (apoio, pega, tapa). Regra 309.
                print(f"[poses] (gesto) {nome}: a mão {lado} ficou a {erro * 100:.0f} cm do alvo do gesto")
            elif a.get("mira") and erro > 0.025:
                # (v9e) mira de pegada.registrar_ponto: ela passa do alvo de propósito e é corrigida depois; o que vale
                # é o "[pegada] erro final" (antes isto saía como AVISO e confundia a revisão, regra 297)
                print(f"[poses] (mira) {nome}: a palma {lado} ficou a {erro * 100:.0f} cm da mira")
            elif erro > 0.06 or ("local" in a and erro > 0.025):   # mão longe do alvo: bug (marco errado, alvo inalcançável)
                aviso = f"[poses] AVISO {nome}: a mão {lado} ficou a {erro * 100:.0f} cm de {onde}"
                print(aviso)
                p.setdefault("avisos", []).append(aviso)
            PQ.aplicar(arm, p)
            bpy.context.view_layer.update()
    p["contato"] = sorted(alc)                   # braço com a mão em algo: o refinador não abre esse braço
    livres = tuple(l for l in ("E", "D") if l not in alc)
    if livres:
        p = afastar_do_corpo(arm, malha, p, livres)
    return p


def espelhar(pose):
    """A mesma pose com o outro lado (.E <-> .D; no tronco, inclina e gira para o outro lado)."""
    p = copy.deepcopy(pose)
    j = {}
    for k, v in pose.get("juntas", {}).items():
        if k.endswith(".E"):
            j[k[:-2] + ".D"] = list(v)
        elif k.endswith(".D"):
            j[k[:-2] + ".E"] = list(v)
        else:
            j[k] = [v[0], -v[1], -v[2]]
    p["juntas"] = j
    p["maos"] = {("D" if k == "E" else "E"): v for k, v in pose.get("maos", {}).items()}
    if "rosto" in p and "olhar" in p["rosto"]:
        p["rosto"]["olhar"] = [-p["rosto"]["olhar"][0], p["rosto"]["olhar"][1]]
    return p


def misturar(a, b, t):
    """Meio-termo entre duas poses (t de 0 a 1); expressões trocam na metade."""
    return PQ._mistura(a, b, t)

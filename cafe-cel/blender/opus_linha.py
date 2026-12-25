"""Linha do tempo de "O vidro que não estilhaça" refeito pelo Opus 5.5 (comparação com o Neon), em quadros a 24 q/s.

O que é IGUAL ao Neon (vidro_linha.py "PRO v5", o roteiro do vídeo final dele, v8): as 14 tomadas e onde cada uma
começa e termina, as legendas (texto e quadros), os sons (tipo e quadro), o borrão do chicote entre as duas cenas, as
faixas de desfoque e os feixes de luz. O que é NOSSO: a encenação, a câmera, os objetos e o cenário (opus_filme.py,
opus_cenario.py, opus_objetos.py), escritos sem abrir o código dele.

Dois grupos (cenas) de 360 quadros, preparados e renderizados sozinhos (opus_filme.py), montados por opus_montar.py.
As legendas, os sons e as tomadas estão em quadros DO GRUPO.

Fatos (desenho_em_codigo/vidro/fatos.md): Édouard Bénédictus (1878–1930); a queda do frasco em 1903 é o relato dele;
a patente francesa é de 1909; Henri é dramatização (nenhuma fonte cita o colega).
"""

FILME = {"grupos": ["opus_acidente", "opus_teste"], "titulo": "O vidro que não estilhaça"}

GRUPOS = {
    "opus_acidente": {
        "n": 360, "cenario": ("laboratorio_paris", {"hora": "tarde"}),
        "tomadas": [("T1 geral: Édouard anota no caderno, alcança apressado e esbarra no frasco", 0, 56, 1),
                    ("T2 close: o susto", 56, 84, 2),
                    ("T3 inserto no chão: o frasco cai, racha inteiro e não solta um caco", 84, 138, 3),
                    ("T4 médio 3/4: ele agacha, pega o frasco pelo gargalo e ergue", 138, 190, 4),
                    ("T5 close: a ideia (gira o frasco no feixe de sol e sorri)", 190, 252, 5),
                    ("T6 macro: a película seca por dentro do vidro", 252, 298, 6),
                    ("T7 médio: pousa o frasco e a câmera sobe no chicote", 298, 360, 7)],
        "legendas": [(0, 24, "Um dia, Bénédictus"), (24, 54, "derrubou um frasco"), (56, 82, "no laboratório."),
                     (88, 120, "O vidro rachou inteiro,"), (120, 138, "mas não soltou"), (166, 190, "um caco."),
                     (194, 222, "Por dentro, havia"), (222, 252, "uma película seca"), (256, 294, "de plástico."),
                     (304, 350, "Ele prensou esse filme")],
        "sons": [("sala", 0, 360), ("esbarra", 38), ("susto", 57), ("vidro_racha", 87), ("passo_leve", 144),
                 ("pega_vidro", 160), ("brilho", 224), ("brilho", 268), ("pousa_vidro", 316), ("chicote", 353)],
        "borrao": {354: 16, 355: 42, 356: 78, 357: 112, 358: 132, 359: 136},
        # (de, até, modo, raio em px a 1080) — máscaras de opus_filme "mascara"
        "desfoque": [(56, 84, "fundo", 14), (84, 138, "fundo", 8), (138, 190, "fundo", 8), (190, 252, "fundo", 13),
                     (252, 298, "fundo", 12),
                     (298, 354, "fundo", 8)],
        # feixes de luz 2D (raios de sol na poeira): (de, até, força)
        # (juiz v1) o feixe do T5 mais forte (0,05 do Neon era fraco para "o frasco no feixe de sol" com os nossos feixes)
        "feixes": [(0, 56, 0.13), (138, 190, 0.06), (190, 252, 0.10)],
    },
    "opus_teste": {
        "n": 360, "cenario": ("laboratorio_paris", {"hora": "dourada"}),
        "tomadas": [("T8 dois: Édouard assenta a chapa nos calços; Henri balança a cabeça, cético", 0, 62, 8),
                    ("T9 médio: Édouard pega o martelo deitado e ergue", 62, 114, 9),
                    ("T10 close: o pânico do Henri (gota de suor)", 114, 144, 10),
                    ("T11 inserto: a martelada; a chapa racha em estrela e a mão testa", 144, 206, 11),
                    ("T12 close: o Henri olha de novo (double-take)", 206, 244, 12),
                    ("T13 dois de perfil na janela: Édouard ergue a chapa inteira, Henri aponta", 244, 306, 13),
                    ("T14 close final: Édouard sorri apresentando o vidro", 306, 360, 14)],
        "legendas": [(8, 36, "entre duas chapas"), (36, 62, "de vidro."), (66, 110, "Bateu com o martelo."),
                     (162, 184, "Rachou de novo,"), (184, 206, "sem estilhaçar."), (208, 226, "Em 1909,"),
                     (226, 244, "patenteou"), (248, 276, "o vidro laminado."), (276, 306, "É o vidro que segura"),
                     (310, 356, "o para-brisa até hoje.")],
        "sons": [("sala", 0, 360), ("pousa_vidro", 28), ("pega_martelo", 82), ("susto", 118), ("martelada_vidro", 160),
                 ("pega_vidro", 194), ("espanto", 218), ("ergue_chapa", 258), ("acorde_final", 314), ("brilho", 322)],
        "borrao": {0: 130, 1: 92, 2: 52, 3: 24, 4: 10, 5: 4},
        "desfoque": [(62, 114, "fundo", 9), (114, 144, "fundo", 12), (144, 206, "fundo", 11), (206, 244, "fundo", 13),
                     (306, 360, "fundo", 10)],
        "feixes": [(6, 62, 0.08), (62, 114, 0.09), (244, 306, 0.14), (306, 360, 0.05)],
    },
}

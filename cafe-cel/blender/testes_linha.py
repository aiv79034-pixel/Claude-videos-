"""Linha do tempo dos dois testes de 10 s da biblioteca do estilo (desenho_em_codigo/testes/), em quadros a 24 q/s.

Cada grupo é uma cena preparada e renderizada sozinha (testes_filme.py); testes_montar.py junta os grupos de cada
teste com a legenda NO ESTILO DA REFERÊNCIA (amarela, grossa, contorno escuro, 2 a 4 palavras por vez, no terço de
baixo) e o som sintetizado. As legendas, os sons e as tomadas estão em quadros DO GRUPO.

Texto da narração: só o que a checagem confirmou (desenho_em_codigo/testes/fatos.md).
  - picolé: "Frank Epperson contava que, quando menino, deixou um refresco lá fora. De manhã, estava congelado no
    palito. Em 1924, ganhou a patente." ("contava": a noite de 1905 é só o relato dele; "deixou", não "esqueceu";
    sem "Popsicle", que é marca; a mãe na porta é dramatização nossa, nenhuma fonte cita)
  - micro-ondas: "Percy Spencer trabalhava com radar. Um dia, o doce no bolso derreteu. Ele testou pipoca:
    estourou. Em 1945, pediu a patente." ("o doce": não era chocolate; o ano é o da patente; o rapaz que vai
    buscar o milho está no relato de 1958)
"""

TESTES = {
    # "cartela": (nome, anos, quadros) — o fecho em código no fim da montagem (testes_montar), sem render
    "picole": {"grupos": ["picole_noite", "picole_manha"], "titulo": "O refresco que congelou",
               "cartela": ("Frank Epperson", "1894–1983", 45)},
    "micro": {"grupos": ["micro"], "titulo": "O doce que derreteu no bolso",
              "cartela": ("Percy Spencer", "1894–1970", 45)},
    "vidro": {"grupos": ["vidro"], "titulo": "O vidro que não estilhaçou"},
}

GRUPOS = {
    "picole_noite": {
        "n": 150, "cenario": ("varanda", {"hora": "noite"}),
        # (v8) ele mexe no corrimão (uma mão no copo, a outra no palito), a mãe chama num plano só dela, e o inserto
        # mostra a mão deixando o copo no corrimão e depois a neve e a geada
        "tomadas": [("T1 noite: o menino mexe o refresco no corrimão da varanda", 0, 54, 1),
                    ("T2 a mãe chama da porta: vem, pra dentro", 54, 100, 2),
                    ("T3 inserto: ele deixa o copo no corrimão e sai", 100, 122, 3),
                    ("T3b a noite: neve e geada no copo, de dentro da varanda", 122, 150, 4)],
        "legendas": [(0, 28, "Frank Epperson contava"), (28, 54, "que, quando menino,"),
                     (56, 84, "deixou um refresco"), (98, 120, "lá fora."), (124, 150, "De manhã,")],
        "sons": [("noite", 0, 150), ("mexer", 6, 84), ("pousa", 106), ("geada", 122, 146), ("chicote", 145)],
        "borrao": {146: 12, 147: 34, 148: 70, 149: 110},       # chicote para a manhã (testes_filme.CHICOTE_PN)
        # desfoque de profundidade (régua E5): (de, até, modo, raio em px a 1080) — máscaras de testes_filme "mascara"
        "desfoque": [(54, 100, "fundo", 12), (100, 150, "fundo", 12)],
    },
    "picole_manha": {
        # (06/12, 15 s) o close fica 0,6 s mais longo e entra o T6: ele ergue o picolé ao lado do rosto e o admira; a
        # cartela com o nome fecha (testes_montar, TESTES["picole"]["cartela"])
        "n": 165, "cenario": ("varanda", {"hora": "manha"}),
        "tomadas": [("T4 manhã: ele puxa o palito e o refresco sai congelado", 0, 45, 4),
                    ("T5 close: o picolé na mão, espanto e sorriso", 45, 105, 5),
                    ("T6 ele ergue o picolé ao lado do rosto e sorri", 105, 165, 6)],
        "legendas": [(0, 26, "estava congelado"), (26, 45, "no palito."), (50, 76, "Em 1924,"),
                     (76, 104, "ganhou a patente."), (108, 134, "Ele chamava de"), (134, 164, "Epsicle.")],
        "sons": [("manha", 0, 165), ("gelo", 20), ("sorriso", 62), ("sorriso", 132)],
        "borrao": {0: 110, 1: 70, 2: 34, 3: 12},
        "desfoque": [(0, 45, "fundo", 8), (45, 105, "fundo", 16), (105, 165, "fundo", 14)],
    },
    "micro": {
        "n": 315, "cenario": ("laboratorio", {}),
        # (v8) uma ação clara por plano (leitura cega da v7): liga a máquina, o doce derrete no bolso, o saco vai para
        # a frente do prato, o estouro, o riso
        "tomadas": [("T1 Percy puxa a alavanca: a máquina do radar liga e solta ondas", 0, 56, 1),
                    ("T2 as ondas passam por ele: tira do bolso o doce derretido e olha o prato", 56, 112, 2),
                    ("T3 deixa o doce no tampo e põe o saco de milho na frente do prato", 112, 160, 3),
                    ("T4 inserto: as ondas batem no saco, ele estufa e estoura", 160, 206, 4),
                    ("T5 Percy ri, a pipoca voando", 206, 256, 5),
                    # (06/12, 15 s) o fecho: de baixo, a máquina inteira e ele olhando para o alto dela; depois a cartela
                    ("T6 Percy olha o alto da máquina: o primeiro forno tinha 1,8 metro", 256, 315, 6)],
        "legendas": [(0, 28, "Percy Spencer"), (28, 56, "trabalhava com radar."), (62, 88, "Um dia, o doce"),
                     (88, 112, "no bolso derreteu."), (116, 150, "Ele testou pipoca:"), (176, 204, "estourou."),
                     (208, 230, "Em 1945,"), (230, 255, "pediu a patente."), (258, 272, "Em 1947,"), (272, 290, "o primeiro forno"),
                     (290, 314, "tinha 1,8 metro.")],
        "sons": [("alavanca", 22), ("zumbido", 24, 315), ("pegajoso", 86), ("papel", 137), ("papel", 168),
                 ("pipocas", 176, 226)],
        "desfoque": [(56, 160, "fundo", 8), (160, 206, "fundo", 14), (206, 256, "fundo", 7), (256, 315, "fundo", 5)],
    },
    # (06/12, refeito depois da perda dos arquivos) a abertura de 15 s de "O vidro que não estilhaçou": Paris, 1903, o
    # químico Édouard Bénédictus deixa cair um balão de vidro; ele racha mas não se despedaça (a película de colódio
    # seca por dentro segurou os cacos) — o começo do vidro laminado (patente de 1909). Uma ação por plano.
    "vidro": {
        "n": 360, "cenario": ("laboratorio", {}),
        # (2º teste) o corte T2 -> T3 é na ação: o balão sai por baixo do T2 e entra por cima do inserto e bate; o T4
        # é uma elipse (ele já pegou o balão do chão e o segura na palma: as rachaduras e a película)
        "tomadas": [("T1 Édouard examina um balão de vidro erguido contra a luz; Henri ao lado", 0, 110, 1),
                    ("T2 o balão escorrega da mão e cai; ele se assusta", 110, 132, 2),
                    ("T3 inserto: o balão bate no chão, racha e fica inteiro", 132, 226, 3),
                    ("T4 ele segura o balão rachado na palma e olha a película por dentro", 226, 300, 4),
                    ("T5 o rosto de Édouard: a ideia", 300, 360, 5)],
        "legendas": [(0, 30, "Paris, 1903."), (30, 62, "Édouard Bénédictus"), (62, 90, "era químico."),
                     (90, 110, "Um dia,"), (110, 140, "um balão caiu."), (146, 176, "Rachou..."),
                     (176, 226, "mas não estilhaçou."), (232, 264, "Por dentro, havia"),
                     (264, 300, "uma película seca."), (304, 332, "Era o começo"), (332, 360, "do vidro de segurança.")],
        "sons": [("manha", 0, 360), ("pousa", 136), ("gelo", 137), ("sorriso", 312)],
        "desfoque": [(0, 132, "fundo", 8), (132, 226, "fundo", 14), (226, 300, "fundo", 10), (300, 360, "fundo", 8)],
    },
}

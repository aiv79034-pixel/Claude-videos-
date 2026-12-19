"""Linha do tempo de "Coffee, Now" (freakclips): ~30 s, uma cena de 720 quadros a 24 q/s (renderizada em "dois":
os quadros pares, cada um mostrado duas vezes, como o desenho animado clássico).

Narração: a voz do autor (voicekit), ../audio30/voice.wav; as legendas saem de ../audio30/words.json.
Elenco: Édouard e Henri do exemplo do vidro, no laboratório (hora dourada). Henri convida "um café qualquer dia";
Édouard diz "Agora", leva à cafeteira, aperta o botão como se fosse uma bomba, a máquina agoniza, os dois esperam em
silêncio doze segundos, e ele sorri: "Mesma hora amanhã?". Henri sua.
"""

FILME = {"grupos": ["cafe_agora"], "titulo": "Coffee, Now"}

GRUPOS = {
    "cafe_agora": {
        "n": 720, "cenario": ("laboratorio_paris", {"hora": "dourada"}),
        "tomadas": [("T1 dois: Henri acena e convida, Édouard sorri", 0, 98, 1),
                    ("T2 close: Édouard fecha a cara", 98, 130, 2),
                    ("T3 close: Édouard vira para o Henri e diz 'agora'", 130, 162, 3),
                    ("T4 geral: Édouard aponta a cafeteira, Henri olha", 162, 206, 4),
                    ("T5 close: Édouard encara sem piscar", 206, 240, 5),
                    ("T6 inserto: o dedo desce devagar no botão vermelho", 240, 300, 6),
                    ("T7 médio: a cafeteira chacoalha, Henri recua", 300, 360, 7),
                    ("T8 close: Édouard calmo, acena que sim", 360, 392, 8),
                    ("T9 dois: os dois encaram o café caindo, em silêncio", 392, 462, 9),
                    ("T10 inserto: o ponteiro do relógio", 462, 496, 10),
                    ("T11 close: Henri sua", 496, 528, 11),
                    ("T12 close: Édouard sorri e pergunta", 528, 596, 12),
                    ("T13 close: Henri em pânico", 596, 720, 13)],
        "legendas": [(6, 30, "If a coworker says,"), (30, 63, "\"Let's grab coffee sometime,\""),
                     (63, 98, "most people say sure."), (102, 130, "That's a mistake."),
                     (133, 162, "Say, \"Now.\""), (166, 206, "Walk them to the machine."),
                     (210, 240, "Don't blink."), (244, 270, "Press the button slowly,"),
                     (270, 300, "like it's a bomb."), (308, 360, "The machine will make a noise like it's dying."),
                     (361, 392, "That's normal."), (395, 428, "Now stand there in total silence"),
                     (428, 462, "while it pours."), (467, 486, "Twelve seconds."),
                     (486, 528, "It will feel like a year."), (528, 560, "When it's done, smile and say,"),
                     (560, 596, "\"Same time tomorrow?\""), (598, 613, "They'll never say"),
                     (613, 650, "\"sometime\" again.")],
        "sons": [("sala", 0, 720), ("susto", 140), ("botao", 284), ("agonia", 304, 356), ("cafe", 404, 556),
                 ("tique", 470), ("tique", 482), ("tique", 494), ("espanto", 600), ("acorde_final", 640)],
        "borrao": {},
        "desfoque": [(98, 162, "fundo", 12), (206, 300, "fundo", 12), (360, 392, "fundo", 12),
                     (462, 720, "fundo", 12)],
        "feixes": [(0, 98, 0.10), (162, 206, 0.08), (392, 462, 0.10)],
    },
}

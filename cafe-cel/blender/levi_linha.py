"""Linha do tempo de "O rebite" depois do piloto (levi/planos.md, planos 9 a 29), em quadros a 24 q/s.

Cada grupo é uma cena preparada e renderizada sozinha (levi_filme.py); `uso` é o pedaço que entra no filme (antes
dele fica o embalo: quem já vem andando, a porta que já abriu). As legendas, as cartelas e os sons estão em
quadros DO GRUPO; levi_montar.py junta o piloto e os grupos nesta ordem.
"""

FPS = 24

GRUPOS = {
    # refino v2: o piloto refeito (planos 1 a 8 de levi/refino_v2.md), uma cena só na alfaiataria
    "p1": {"n": 448, "uso": (0, 448), "cenario": "alfaiataria",
           "tomadas": [("T1 Jacob desenrola a lona no balcão", 0, 72, 1),
                       ("T2 close: olha para nós, meio sorriso amargo", 72, 126, 2),
                       ("T3 a câmera recua: a alfaiataria; o sino toca, ele olha a porta", 126, 192, 3),
                       ("T4 ela entra com a calça embolada na mão", 192, 248, 4),
                       ("T5 por cima do ombro dele: ela mostra a calça rasgada e reclama", 248, 326, 5),
                       ("T6 da frente dela, de cima do tampo: ergue a trouxa e bate no balcão", 326, 346, 6),
                       ("T6b o dedo dela na lona; o Jacob olha", 346, 378, 6.5),
                       ("T7 inserto: a mão dela solta três moedas", 378, 424, 7),
                       ("T8 close: o Jacob olha as moedas, surpreso", 424, 448, 8)],
           "legendas": [(0, 72, "Você deve estar usando uma coisa que eu inventei."),
                        (72, 126, "Só que ela tem o nome de outro homem."),
                        (126, 192, "Eu me chamo Jacob Davis. Era alfaiate em Reno."),
                        (192, 248, "Um dia entrou na loja uma mulher."),
                        (248, 326, "O marido era grandalhão e acabava com toda calça."),
                        (326, 378, "Ela queria uma bem forte."),
                        (378, 424, "E pagou três dólares adiantado.")],
           "cartelas": [(196, 240, "Reno, Nevada")],      # v2h: no plano 4 (teto vazio); no 3 caía no letreiro
           # v2c: sons nos quadros da animação refeita (a calça abre no 258, sacode no 284, embola no 320; o tapa no
           # 338; o dedo encosta no 350 e no 358). v2g: a mão espalmada desce e pousa as moedas no balcão no ~392-393
           "sons": [("relogio", 0, 448), ("rolo", 6, 58), ("rangido", 175), ("sininho", 178), ("rua", 176, 448, -30),
                    ("passos", "cliente"), ("pano", 258), ("pano", 284), ("pano", 320), ("tapa", 338),
                    ("toc_leve", 350), ("toc_leve", 358), ("moeda", 392), ("moeda", 393), ("moeda", 395)]},
    "r09": {"n": 100, "uso": (8, 100), "cenario": "alfaiataria",
            "tomadas": [("T9 Jacob pensando, olha a mesa de trabalho", 8, 56, 9),
                        ("T9b o cobertor de cavalo com as correias rebitadas", 56, 100, 9.5)],
            "legendas": [(8, 100, "Eu tinha uns rebites de cobre que usava nos cobertores de cavalo.")],
            "sons": [("relogio", 8, 100), ("ting", 84)]},
    "r10": {"n": 94, "uso": (0, 94), "cenario": "alfaiataria",
            "tomadas": [("T10 o Jacob martela o canto do bolso", 0, 40, 10),
                        ("T10b close: o rebite batido e a mão dele", 40, 64, 10.5),
                        ("T11 o rebite brilha (macro)", 64, 94, 11)],
            "legendas": [(0, 64, "E prendi com eles os cantos dos bolsos.")],
            "sons": [("relogio", 0, 94), ("toc_leve", 14), ("zunido", 35), ("toc", 40), ("ting", 80)],
            "clarao": 94},                        # o pico do clarão no 1º quadro do plano seguinte
    "r12": {"n": 80, "uso": (8, 80), "cenario": "alfaiataria",
            "tomadas": [("T12 o rebite no quadril do grandalhão (corte casado)", 8, 17, 12),       # (v9e: 22 -> 17)
                        ("T12b ele se agacha e levanta; a mulher satisfeita", 17, 80, 12.5)],
            "legendas": [(8, 80, "A calça não rasgou.")],
            "sons": [("relogio", 8, 80), ("pano", 44), ("pano", 56)]},
    "r13": {"n": 62, "uso": (10, 62), "cenario": "alfaiataria",
            "tomadas": [("T13 o colega entra e aponta a calça do grandalhão", 10, 62, 13)],
            "legendas": [(10, 62, "Aí veio o colega dele.")],
            "sons": [("sininho", 10), ("rua", 10, 62), ("passos", "magro")]},
    "r14": {"n": 106, "uso": (28, 106), "cenario": "alfaiataria",
            # (v9e) a pilha 14 quadros mais longa: cada puxada dura 14 quadros (atravessava a borda em 2)
            "tomadas": [("T14 o velho entra", 28, 50, 14), ("T14b a pilha de calças diminui", 50, 106, 14.5)],
            "legendas": [(28, 106, "Depois outro. E outro.")],
            "sons": [("sininho", 28), ("sininho", 74), ("rua", 28, 50), ("passos", "velho"),
                     ("pano", 56), ("pano", 84)]},
    "r15": {"n": 64, "uso": (0, 64), "cenario": "alfaiataria",
            "tomadas": [("T15 de fora: o Jacob atrás do vidro com o letreiro, olha a rua", 0, 26, 15),
                        ("T15b do ponto de vista dele: a loja em frente com a calça copiada e o cartaz", 26, 64, 15.5)],
            "legendas": [(0, 64, "E os outros alfaiates começaram a me copiar.")],
            "sons": [("rua", 0, 64, -25), ("cascos", 4, 64)]},
    # (v9e, 5ª rodada: a mão larga a tampa e sai; o T17 ganhou 8 quadros para a moeda ficar ~20 sozinha)
    # (5ª passada, médio 4: o inserto abria com a mão no meio do alcance e a barba no canto) cortes em q48 e q98: o
    # T17 abre com o punho já na tampa, as legendas trocam no corte e a moeda ganha 4 quadros sozinha
    "r16": {"n": 128, "uso": (8, 128), "cenario": "alfaiataria",
            "tomadas": [("T16 por cima do ombro: o pedido de patente nas mãos dele", 8, 48, 16),
                        ("T17 a mão dele abre a caixa do dinheiro: uma moeda", 48, 98, 17),
                        ("T18 os ombros caem", 98, 128, 18)],
            # (v9e: 18,7 e 16,3 caracteres/s; a legenda pode atravessar o corte)
            "legendas": [(8, 48, "Eu precisava de uma patente."), (48, 98, "E não tinha dinheiro pra papelada.")],
            "sons": [("relogio", 8, 128), ("papel", 10), ("rangido", 52)]},
    "r19": {"n": 96, "uso": (0, 96), "cenario": "alfaiataria",
            # (v9e) um plano só: o inserto de cima (T19b) saiu, ficava atrás da cabeça dele; a frase em duas legendas
            # (3 linhas cobriam a carta), divididas pelo número de letras (16-17 caracteres por segundo)
            "tomadas": [("T19 o Jacob escreve a carta; a câmera chega no fardo do fornecedor", 0, 96, 19)],
            "legendas": [(0, 68, "Então escrevi pro homem que me vendia o tecido,"), (68, 96, "em San Francisco.")],
            "sons": [("relogio", 0, 96), ("pena", 6, 32), ("pena", 42, 70)]},
    # (v9e, 10ª passada: as duas mãos saem da mesa e vão para a barriga depois do tapa; 8 quadros a mais para as
    # passagens caberem sem pulo e o fim durar com o aceno)
    "s20": {"n": 210, "uso": (0, 210), "cenario": "escritorio",
            "tomadas": [("T20 San Francisco: a baía, o morro e a neblina pela janela", 0, 44, 20),
                        ("T20b o Levi desdobra a carta", 44, 92, 20.5),
                        ("T21 o Levi lê, se surpreende, pensa, sorri, bate na mesa e aceita", 92, 210, 21)],
            "legendas": [(44, 92, "O nome dele era Levi Strauss."),
                         # (v9e: 3 linhas cobriam a carta; com 2, as mãos) três legendas de uma linha cada
                         # (8ª passada: a legenda cobria a mão erguida em q171-q177) a frase termina no 170 e o
                         # "Ele aceitou." entra na batida; todas a ≤ 17 caracteres por segundo
                         (92, 118, "Propus: ele pagava"), (118, 133, "a papelada"),
                         (133, 170, "e a patente era dos dois."),
                         (178, 210, "Ele aceitou.")],
            "cartelas": [(4, 42, "San Francisco — 1872")],
            "sons": [("gaivota", 6), ("gaivota", 30), ("papel", 50), ("escritorio", 44, 210), ("papel", 146),
                     ("tapa", 180)]},
    "s23": {"n": 92, "uso": (26, 92), "cenario": "armazem",
            "tomadas": [("T23 o Jacob chega de mala no portão do galpão, admirado", 26, 48, 23),
                        ("T23b o galpão: as mesas, as vigas, os rolos (o olhar dele)", 48, 68, 23.3),
                        ("T23c o Levi de braços abertos", 68, 92, 23.6)],
            "legendas": [(26, 92, "E ainda me chamou pra cuidar da produção.")],
            "sons": [("armazem", 26, 92), ("passos", "jacob")]},
    # (v9e, 5ª rodada: a mão agora abre no cabo e sobe antes de sair; o close ganhou 8 quadros para o selo ficar ~10
    # quadros sozinho no fim, regra 73)
    "s24": {"n": 64, "uso": (0, 64), "cenario": "escritorio",
            "tomadas": [("T24 o Levi carimba a patente", 0, 28, 24), ("T24b o selo da patente", 28, 64, 24.5)],
            "legendas": [(0, 64, "Pouco depois,\na patente saiu.")],   # (5ª: sem "saiu." sozinho na 2ª linha)
            "sons": [("escritorio", 0, 64), ("carimbo", 28)]},
    "s25": {"n": 68, "uso": (6, 68), "cenario": "armazem", "entardece": (6, 68),
            "tomadas": [("T25 o Jacob na mesa de corte", 6, 68, 25)],
            "legendas": [(6, 52, "Fiquei lá até o fim da vida.")],
            "sons": [("armazem", 6, 68), ("maquinas", 6, 68), ("tesoura", 30)]},
    "s27": {"n": 48, "uso": (0, 48), "cenario": "fachada",
            "tomadas": [("T27 a placa na fachada", 0, 48, 27)],
            "legendas": [(0, 48, "A calça ficou com o nome dele.")],
            "sons": [("rua", 0, 48, -25), ("cascos", 0, 48), ("gaivota", 20)]},
    "s28": {"n": 62, "uso": (6, 62), "cenario": "armazem",
            "tomadas": [("T28 o Jacob olha o bolso da sua calça", 6, 62, 28)],
            "legendas": [(6, 62, "Mas olha o canto do bolso da sua calça.")],
            "sons": [("armazem", 6, 62)]},
    "s29": {"n": 86, "uso": (0, 84), "cenario": "jeans",
            "tomadas": [("T29 o rebite da calça de hoje", 0, 84, 29)],
            "legendas": [(0, 38, "O rebite é meu.")],
            "sons": [("ting", 30), ("acorde", 84)]},
}
ORDEM = ["r09", "r10", "r12", "r13", "r14", "r15", "r16", "r19", "s20", "s23", "s24", "s25", "s27", "s28", "s29"]
PRETO_FINAL = 72                                 # quadros de preto no fim (o acorde soa; a cartela)
CARTELA_FINAL = ("Jacob Davis", "(1831–1908)")    # sobre o preto (data conferida: Wikipedia; Levi Strauss & Co.)


def duracao():
    q = sum(GRUPOS[g]["uso"][1] - GRUPOS[g]["uso"][0] for g in ORDEM)
    return q, q / FPS


if __name__ == "__main__":
    q, s = duracao()
    print(f"planos 9-29: {q} quadros = {s:.1f} s; com o piloto (390) e o preto ({PRETO_FINAL}): "
          f"{(q + 390 + PRETO_FINAL) / FPS:.1f} s")
